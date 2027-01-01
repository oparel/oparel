"""Semantic sync on isolated local state, including real CLI and read-back."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from oparel.cli import main
from oparel.runtime import OparelRuntime
from oparel.sdk import Oparel
from oparel.semantics.errors import SemanticFailure
from tests.test_semantic_bridge import FLAT_OSSIE_YAML, SNOWFLAKE_YAML, _build_retail_graph


class SyncTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.rt = OparelRuntime(self.root / ".oparel")
        _build_retail_graph(self.rt)
        self.api = Oparel(self.rt.root).semantic
        self.source = self.root / "sales.yaml"
        self.source.write_text("# preserve\n" + SNOWFLAKE_YAML)
        self.field = "model:jaffle_sf/dataset:orders/field:order_id"

    def cli(self, *args: str) -> dict:
        out = io.StringIO()
        with contextlib.chdir(self.root), contextlib.redirect_stdout(out):
            self.assertEqual(main([*args, "--format", "json"]), 0, out.getvalue())
        return json.loads(out.getvalue())

    def change_graph(
        self,
        *,
        add: bool = False,
        column: str = "tax_amount",
        comment: str = "",
        change_type: bool = False,
        drop: bool = False,
    ) -> None:
        graph = self.rt.graph_store().load("retail")
        nodes = []
        edges = list(graph.edges)
        for node in graph.nodes:
            if node.label == "order_total":
                if add:
                    new_id = node.id.replace("order_total", column)
                    nodes.append(
                        replace(
                            node,
                            id=new_id,
                            label=column,
                            metadata={
                                **node.metadata,
                                "name": column,
                                "comment": "Tax in EUR",
                            },
                        )
                    )
                    edges.extend(
                        replace(e, id=e.id.replace("order_total", column), target_id=new_id)
                        for e in graph.edges
                        if e.target_id == node.id
                    )
                if drop:
                    edges = [e for e in edges if e.target_id != node.id]
                    continue
                if change_type:
                    node = replace(node, metadata={**node.metadata, "data_type": "TEXT"})
            if node.label == "order_id" and comment:
                node = replace(node, metadata={**node.metadata, "technical_description": comment})
            nodes.append(node)
        self.rt.graph_store().save(replace(graph, nodes=tuple(nodes), edges=tuple(edges)))

    def test_preview_apply_repeat_and_porcelain(self) -> None:
        result = self.cli("semantic", "connect", self.source.name)
        self.assertEqual(result["format_name"], "snowflake")
        self.assertEqual(result["graph_name"], "retail")
        self.assertEqual(self.api.drift("sales")["changes"], [])
        self.change_graph(add=True, comment="Internal order reference")
        self.assertEqual(
            self.cli("status")["semantic_layers"][0]["changes"][0]["kind"], "new_physical_field"
        )
        self.assertTrue(self.cli("explore", "analytics.orders")["semantic_layers"][0]["metrics"])
        old = self.source.read_bytes()
        revision = self.api.load("sales").revision
        result = self.cli("semantic", "sync", "sales", "--dry-run")
        self.assertEqual(result, self.api.sync("sales").to_dict())
        self.assertEqual(result["items"][0]["count"], 2)
        self.assertEqual(old, self.source.read_bytes())
        self.assertEqual(revision, self.api.load("sales").revision)
        with self.assertRaises(SemanticFailure):
            self.api.sync("sales", apply=True)
        item = self.cli("semantic", "sync", "sales", "--apply", "--policy", "auto-safe")["items"][0]
        self.assertTrue(item["approval"].startswith("policy:auto-safe@"))
        self.assertTrue(
            self.rt.semantic_import_store().load_record("sales", "receipts", item["receipt"])
        )
        text = self.source.read_text()
        for term in (
            "# preserve",
            "Internal order reference",
            "tax_amount",
            "Tax in EUR",
            "SUM(order_total)",
        ):
            self.assertIn(term, text)
        self.assertNotIn("customer_id", text)
        self.assertEqual(self.api.sync("sales").items[0]["status"], "unchanged")
        self.assertFalse(self.api.drift("sales")["changes"])

    def test_missing_and_type_changes_have_metric_impact(self) -> None:
        self.api.connect(self.source)
        self.change_graph(change_type=True)
        result = self.api.drift("sales")
        self.assertTrue(result["affected_metrics"])
        self.assertEqual(result["changes"][0]["kind"], "type_changed")
        self.change_graph(drop=True, add=True)
        result = self.api.drift("sales")
        self.assertIn("missing_physical_field", [i["kind"] for i in result["changes"]])
        self.assertFalse(self.api.sync("sales").items[0]["additions"])
        self.api.run(mode="observe")
        self.assertTrue(self.api.drift("sales")["affected_metrics"])
        self.assertFalse(self.api.sync("sales").items[0]["additions"])

    def bind_later(self) -> None:
        """Connect a layer whose table name matches nothing and point it to the table afterwards."""
        self.source.write_text(
            self.source.read_text()
            .replace("table: orders\n", "table: orders_export\n")
            .replace("- name: order_id\n", "- name: order_id\n        data_type: int64\n", 1)
        )
        doc = self.api.connect(self.source, graph="retail").document
        dataset = doc.models[0].datasets[0]
        self.assertIsNone(dataset.graph_node_id)
        table = next(
            n for n in self.rt.graph_store().load("retail").nodes
            if n.type == "table" and n.label.endswith("orders")
        )
        doc = self.api.bind(
            "sales", target_id=dataset.id, graph_id=table.id, reason="Same table"
        ).document
        self.assertEqual(doc.models[0].datasets[0].graph_node_id, table.id)

    def test_binding_later_is_no_schema_change(self) -> None:
        self.bind_later()
        self.assertEqual(self.api.drift("sales")["changes"], [])
        self.change_graph(add=True, change_type=True)
        self.assertEqual(
            {(c["kind"], c["label"]) for c in self.api.drift("sales")["changes"]},
            {("new_physical_field", "orders.tax_amount"), ("type_changed", "orders.order_total")},
        )

    def test_connecting_again_keeps_omitted_columns_out(self) -> None:
        self.change_graph(add=True, column="internal_margin")
        self.bind_later()
        self.change_graph(add=True)
        for _ in range(2):
            self.api.connect(self.source, graph="retail")
            item = self.api.sync("sales", policy="auto-safe").items[0]
            self.assertEqual([a["name"] for a in item["additions"]], ["tax_amount"])

    def test_connecting_again_repairs_a_layer_bound_without_a_baseline(self) -> None:
        self.change_graph(add=True, column="internal_margin")
        with patch("oparel.semantics.drift.save_baseline"):
            self.bind_later()
        self.api.connect(self.source, graph="retail")
        self.assertEqual(self.api.drift("sales")["changes"], [])

    def test_ossie_and_scheduled_policy(self) -> None:
        self.source.write_text(FLAT_OSSIE_YAML)
        self.api.connect(self.source)
        self.change_graph(add=True)
        preview = self.api.run(mode="propose")
        self.assertEqual(preview.items[0]["count"], 1)
        self.assertNotIn("tax_amount", self.source.read_text())
        result = self.api.run(mode="apply", policy="auto-safe")
        self.assertEqual(result.items[0]["status"], "applied", result.items)
        self.assertIn("tax_amount", self.source.read_text())
        self.assertTrue(self.source.read_text().startswith("# Keep"))

    def test_conflict_collision_and_independent_changes(self) -> None:
        self.api.connect(self.source)
        self.api.edit("sales", self.field, {"description": "Draft"}, reason="label")
        self.api.edit(
            "sales",
            self.field.replace("order_id", "order_total"),
            {"synonyms": ["gross_sales", "Order ID"]},
            reason="alias",
        )
        self.source.write_text(
            self.source.read_text().replace(
                "expr: order_id", "expr: order_id\n        description: Owner"
            )
        )
        self.change_graph(add=True)
        result = self.api.sync("sales", apply=True, policy="auto-safe")
        self.assertEqual(
            {s["reason"] for s in result.items[0]["skipped"]}, {"conflict", "synonym_collision"}
        )
        text = self.source.read_text()
        self.assertIn("Owner", text)
        self.assertIn("tax_amount", text)
        self.assertNotIn("Draft", text)
        self.assertEqual(len(self.api.load("sales").edits), 2)

    def test_no_overwrites_or_unbound_auto_edits(self) -> None:
        self.source.write_text(
            SNOWFLAKE_YAML.replace(
                "expr: order_id", "expr: order_id\n        description: Original"
            )
        )
        self.api.connect(self.source)
        self.api.edit("sales", self.field, {"description": "Change"}, reason="label")
        self.assertEqual(
            self.api.sync("sales").items[0]["skipped"][0]["reason"], "existing_description"
        )
        self.api.bind("sales", unbound=True)
        self.assertEqual(self.api.sync("sales").items[0]["skipped"][0]["reason"], "unbound")
        preview = self.api.sync("sales", approval="owner").items[0]
        self.assertIn("Change", preview["diff"][0])
        self.assertNotIn("Change", self.source.read_text())
        self.api.sync("sales", apply=True, approval="owner")
        self.assertIn("Change", self.source.read_text())

    def test_mapping_roundtrips(self) -> None:
        self.change_graph(comment="Orders & returns")
        for file, text in (
            (
                "nested.json",
                '{"org":{"metrics":[{"name":"Sales","table":"analytics.orders"'
                ',"column":"order_id","extra":42}]}}',
            ),
            ("terms.csv", "name,table,column,description\nSales,analytics.orders,order_id,\n"),
            (
                "table.md",
                "# Keep\n|name|table|column|description|\n|---|---|---|---|\n"
                "|Sales|analytics.orders|order_id| |\n",
            ),
            (
                "front.md",
                "---\nname: Sales\ntable: analytics.orders\n"
                "column: order_id\ndescription: ''\n---\nKeep this body\n",
            ),
            (
                "empty.md",
                "---\nname: Sales\ntable: analytics.orders\n"
                "column: order_id\ndescription:\n---\nBody",
            ),
            (
                "glossary.xml",
                '<root><!-- Ü --><metric name="Sales" table="analytics.orders"'
                ' column="order_id"><description></description></metric></root>',
            ),
            (
                "attrs.xml",
                '<root><metric name="Sales" table="analytics.orders"'
                ' column="order_id" description=""/></root>',
            ),
        ):
            with self.subTest(file=file):
                source = self.root / file
                source.write_text(text)
                mapping = self.api.init_mapping(source)
                with self.assertRaises(SemanticFailure):
                    self.api.init_mapping(source)
                doc = self.api.connect(source).document
                self.assertEqual(doc.origin.path, mapping["path"])
                result = self.api.sync(doc.name, apply=True, policy="auto-safe")
                self.assertEqual(result.items[0]["status"], "applied", result.items)
                self.assertEqual(
                    self.api.load(doc.name).models[0].metrics[0].description, "Orders & returns"
                )
                self.assertFalse(self.api.sync(doc.name).items[0]["count"])
                self.assertIn(
                    "Orders &amp; returns" if file.endswith("xml") else "Orders & returns",
                    source.read_text(),
                )

    def test_limit_and_invalid_policy(self) -> None:
        self.api.connect(self.source)
        self.change_graph(add=True, comment="New")
        policy = self.rt.root / "semantic-policies" / "small.json"
        policy.parent.mkdir()
        original = self.source.read_bytes()
        for obj in (
            {"mode": "apply", "max_changes_per_run": 1},
            {"mode": "apply", "fill_missing_only": False},
            {"mode": "apply", "max_changes_per_run": True},
            {"mode": "apply", "allow_fields": ["expr"]},
        ):
            policy.write_text(json.dumps(obj))
            with self.assertRaises(SemanticFailure):
                self.api.sync("sales", apply=True, policy="small")
            self.assertEqual(original, self.source.read_bytes())

    def test_writeback_rollback(self) -> None:
        self.api.connect(self.source)
        original = self.source.read_bytes()
        before = self.api.load("sales")
        self.change_graph(add=True)
        with (
            patch("oparel.semantics.sync_application.read_import_source", return_value=before),
            self.assertRaises(SemanticFailure),
        ):
            self.api.sync("sales", apply=True, policy="auto-safe")
        self.assertEqual(original, self.source.read_bytes())
        self.assertEqual(before, self.api.load("sales"))

    def test_external_adapter_refusal_stale_and_readback(self) -> None:
        program = self.root / "adapter"
        program.write_text("""#!/usr/bin/env python3
import json
import sys
from pathlib import Path
request=json.load(sys.stdin)
root=Path(__file__).parent
remote=root/"remote"
method=request["method"]
args=request["params"]
if method=="capabilities":
    result={"methods":["read","verify","write"],"protocol":args["protocol"]}
elif method=="read":
    result={"content":remote.read_text()}
elif method=="verify":
    result={"verified":args["content"]!="invalid"}
else:
    remote.write_text(args["content"])
    result={"written":True}
print(json.dumps({"jsonrpc":"2.0","id":1,"result":result}))
""")
        program.chmod(0o700)
        local = self.root / "local.json"
        remote = self.root / "remote"
        remote.write_text("original")
        self.api.adapter("pull", program, local)
        local.write_text("invalid")
        with self.assertRaises(SemanticFailure) as error:
            self.api.adapter("push", program, local, approval="test")
        self.assertEqual(error.exception.code, "semantic_adapter_rejected")
        self.assertEqual(remote.read_text(), "original")
        local.write_text("valid")
        self.api.adapter("push", program, local, approval="test")
        self.assertEqual(remote.read_text(), "valid")
        remote.write_text("concurrent")
        with self.assertRaises(SemanticFailure) as error:
            self.api.adapter("push", program, local, approval="test")
        self.assertEqual(error.exception.code, "semantic_adapter_conflict")
        self.assertEqual(remote.read_text(), "concurrent")

    def test_real_refresh_restores_column_absent_at_connect(self) -> None:
        from oparel.demo import create_retail_demo

        create_retail_demo(path=self.rt.root / "demos/retail.sqlite")
        api = Oparel(self.rt.root).source
        api.configure(
            "local",
            connector="sqlite",
            config_reference="state:demos/retail.toml",
            namespace="main",
        )
        graph = api.build_graph("local", "physical").graph
        field = next(n for n in graph.nodes if n.label == "MONTH_NAME")
        self.rt.graph_store().save(
            replace(
                graph,
                nodes=tuple(n for n in graph.nodes if n != field),
                edges=tuple(e for e in graph.edges if e.target_id != field.id),
            )
        )
        self.source.write_text(
            "name: calendar\ntables:\n  - name: dates\n"
            "    base_table: {table: D_DATE}\n    dimensions: [{name: DATE_KEY}]\n"
        )
        self.api.connect(self.source, graph="physical")
        result = self.cli("refresh", "local")
        self.assertEqual(result["semantic_layers"][0]["changes"][0]["label"], "dates.MONTH_NAME")
        self.assertNotIn("MONTH_NAME", self.source.read_text())
        self.api.sync("sales", apply=True, policy="auto-safe")
        self.assertIn("MONTH_NAME", self.source.read_text())

    def test_mapping_addition_needs_explicit_allowance(self) -> None:
        path = self.root / "catalog.json"
        path.write_text('[{"name":"Sales","table":"analytics.orders","column":"order_id"}]')
        mapping = self.api.init_mapping(path)
        self.api.connect(path)
        self.change_graph(add=True)
        self.assertEqual(
            self.api.sync("catalog").items[0]["skipped"][0]["reason"], "unsupported_insertion"
        )
        mapping["mapping"]["write"]["add_fields"] = True
        Path(mapping["path"]).write_text(json.dumps(mapping["mapping"]))
        with self.assertRaises(SemanticFailure) as error:
            self.api.sync("catalog", apply=True, policy="auto-safe")
        self.assertEqual(error.exception.code, "semantic_mapping_changed")
        self.assertEqual(self.api.run().items[0]["status"], "failed")
        self.api.import_file(
            "catalog", source=mapping["path"], format_name="declarative", replace=True
        )
        item = self.api.sync("catalog", apply=True, policy="auto-safe").items[0]
        self.assertEqual(item["status"], "applied")
        self.assertEqual(json.loads(path.read_text())[1]["column"], "tax_amount")

    def test_batch_isolates_bad_origin_and_limit_is_global(self) -> None:
        for name in ("a", "b", "c"):
            path = self.root / f"{name}.yaml"
            path.write_text(SNOWFLAKE_YAML)
            self.api.connect(path)
        self.change_graph(comment="Changed")
        (self.root / "a.yaml").write_text("tables: [")
        policy = self.rt.root / "semantic-policies" / "one.json"
        policy.parent.mkdir()
        policy.write_text('{"mode":"apply","max_changes_per_run":1}')
        result = self.api.run(mode="apply", policy="one")
        self.assertEqual([x["status"] for x in result.items], ["failed", "applied", "failed"])
        self.assertEqual(result.items[2]["error"], "semantic_change_limit")
        self.assertEqual((self.root / "c.yaml").read_text(), SNOWFLAKE_YAML)
        self.assertIn("Changed", (self.root / "b.yaml").read_text())

    def test_source_race_prevents_publication(self) -> None:
        from oparel.semantics.sync_application import plan_semantic_refresh_use_case

        self.api.connect(self.source)
        self.change_graph(comment="Changed")

        def race(*args, **kwargs):
            result = plan_semantic_refresh_use_case(*args, **kwargs)
            self.source.write_text("# concurrent\n" + SNOWFLAKE_YAML)
            return result

        with (
            patch(
                "oparel.semantics.sync_application.plan_semantic_refresh_use_case", side_effect=race
            ),
            self.assertRaises(SemanticFailure) as error,
        ):
            self.api.sync("sales", apply=True, policy="auto-safe")
        self.assertEqual(error.exception.code, "stale_semantic_source")
        self.assertEqual(self.source.read_text(), "# concurrent\n" + SNOWFLAKE_YAML)

    def test_orphan_stays_local(self) -> None:
        self.api.connect(self.source)
        self.api.edit("sales", self.field, {"description": "Draft"}, reason="label")
        self.source.write_text(
            SNOWFLAKE_YAML.replace(
                "      - name: order_id\n        expr: order_id",
                "      - name: customer_id\n        expr: customer_id",
            )
        )
        item = self.api.sync("sales", apply=True, policy="auto-safe").items[0]
        self.assertEqual(item["skipped"][0]["reason"], "orphaned")
        self.assertNotIn("Draft", self.source.read_text())

    def test_ambiguous_format_and_unsafe_input(self) -> None:
        self.source.write_text("name: mixture\ntables: []\ndatasets: []\n")
        with self.assertRaises(SemanticFailure) as error:
            self.api.connect(self.source)
        self.assertEqual(error.exception.code, "semantic_format_unknown")
        xml = self.root / "bad.xml"
        xml.write_text('<!DOCTYPE root><root><item name="bad"/></root>')
        with self.assertRaises(SemanticFailure):
            self.api.init_mapping(xml)
        with self.assertRaises(SemanticFailure):
            self.api.policy("../outside")

    def test_receipt_failure_leaves_addition_retryable(self) -> None:
        from oparel.semantics.store import FileSemanticImportStore

        before = self.api.connect(self.source).document
        original = self.source.read_bytes()
        self.change_graph(add=True)
        save_record = FileSemanticImportStore.save_record
        for failure in ("receipts", "baselines"):

            def fail(store, name, kind, key, payload, failure=failure):
                if kind == failure:
                    raise OSError("disk full")
                return save_record(store, name, kind, key, payload)

            with (
                patch.object(FileSemanticImportStore, "save_record", fail),
                self.assertRaises(SemanticFailure),
            ):
                self.api.sync("sales", apply=True, policy="auto-safe")
            self.assertEqual(self.api.load("sales"), before)
            self.assertEqual(self.source.read_bytes(), original)
            self.assertFalse(self.rt.semantic_import_store().list_records("sales", "receipts"))
            self.assertEqual(self.api.sync("sales").items[0]["additions"][0]["name"], "tax_amount")

    def test_sync_uses_current_alias_and_keeps_source_edits(self) -> None:
        self.api.connect(self.source)
        self.change_graph(add=True)
        updated = SNOWFLAKE_YAML.replace(
            "    facts:",
            "    facts:\n      - name: tax\n        expr: tax_amount\n        description: Tax",
        )
        self.source.write_text(updated)
        result = self.api.sync("sales", apply=True, policy="auto-safe")
        self.assertEqual(result.items[0]["status"], "refreshed")
        self.assertEqual(self.source.read_text(), updated)

    def test_source_redefinition_does_not_inherit_the_previous_overlay(self) -> None:
        self.api.connect(self.source)
        self.api.edit("sales", self.field, {"description": "Order number"}, reason="owner")
        changed = SNOWFLAKE_YAML.replace("expr: order_id", "expr: customer_id")
        self.source.write_text(changed)
        with self.assertRaises(SemanticFailure) as error:
            self.api.sync("sales", apply=True, policy="auto-safe")
        self.assertEqual(error.exception.code, "semantic_overlay_target_changed")
        self.assertEqual(self.api.run().items[0]["status"], "failed")
        self.assertEqual(self.source.read_text(), changed)

    def test_read_only_file_and_racing_editor_are_preserved(self) -> None:
        from oparel.semantics.sync_application import write_source_files

        before = self.api.connect(self.source).document
        self.change_graph(comment="New")
        self.source.chmod(0o444)
        with self.assertRaises(SemanticFailure) as error:
            self.api.sync("sales", apply=True, policy="auto-safe")
        self.assertEqual(error.exception.code, "semantic_source_read_only")
        self.source.chmod(0o644)

        def race(doc, patch, **kwargs):
            if patch:
                self.source.write_text("# external\n" + SNOWFLAKE_YAML)
            write_source_files(doc, patch, **kwargs)

        with (
            patch("oparel.semantics.sync_application.write_source_files", side_effect=race),
            self.assertRaises(SemanticFailure),
        ):
            self.api.sync("sales", apply=True, policy="auto-safe")
        self.assertEqual(self.source.read_text(), "# external\n" + SNOWFLAKE_YAML)
        self.assertEqual(self.api.load("sales"), before)

    def test_new_fields_respect_pending_aliases(self) -> None:
        self.api.connect(self.source)
        self.api.edit("sales", self.field, {"synonyms": ["Tax amount"]}, reason="owner")
        self.change_graph(add=True)
        item = self.api.sync("sales").items[0]
        self.assertFalse(item["additions"])
        self.assertEqual(item["skipped"][0]["reason"], "synonym_collision")

    def test_batch_isolates_a_corrupted_import(self) -> None:
        self.api.connect(self.source)
        self.change_graph(comment="New")
        path = self.rt.semantic_import_store().path("broken")
        path.parent.mkdir()
        path.write_text("{")
        items = self.api.sync(apply=True, policy="auto-safe").items
        self.assertEqual([item["status"] for item in items], ["failed", "applied"])

    def test_xml_attributes_and_blank_csv_lines_survive_writeback(self) -> None:
        self.change_graph(comment="New")
        for file, text, expected in (
            (
                "test.xml",
                '<root><term name="A" table="analytics.orders" column="order_id">'
                '<description key="a>b"/></term></root>',
                '<description key="a>b">New</description>',
            ),
            (
                "data.csv",
                "name,table,column,description\r\n\r\nA,analytics.orders,order_id,\r\n",
                "\r\n\r\nA,analytics.orders,order_id,New\r\n",
            ),
        ):
            path = self.root / file
            path.write_bytes(text.encode())
            self.api.init_mapping(path)
            self.api.connect(path)
            self.api.sync(path.stem, apply=True, policy="auto-safe")
            self.assertIn(expected.encode(), path.read_bytes())

    def test_mapping_cannot_write_into_a_formula(self) -> None:
        path = self.root / "terms.json"
        path.write_text('[{"name":"Sales","table":"analytics.orders","column":"order_id"}]')
        mapping = self.api.init_mapping(path)
        mapping["mapping"]["fields"]["expression"] = "description"
        Path(mapping["path"]).write_text(json.dumps(mapping["mapping"]))
        with self.assertRaises(SemanticFailure) as error:
            self.api.connect(path)
        self.assertEqual(error.exception.code, "invalid_semantic_mapping")

    def test_empty_yaml_and_flow_mapping_accept_punctuation(self) -> None:
        self.change_graph(comment="Orders, returned [EUR]")
        for name, row in (
            ("blank", "- name: order_id\n        expr: order_id\n        description:"),
            ("flow", "- {name: order_id, expr: order_id, description: ''}"),
        ):
            path = self.root / (name + ".yaml")
            path.write_text(SNOWFLAKE_YAML.replace("- name: order_id\n        expr: order_id", row))
            self.api.connect(path)
            item = self.api.sync(name, apply=True, policy="auto-safe").items[0]
            self.assertEqual(item["status"], "applied")
            self.assertIn("Orders, returned [EUR]", path.read_text())

    def test_source_aggregation_never_inherits_a_column_comment(self) -> None:
        self.change_graph(comment="Physical order key")
        for name in ("explicit", "starter"):
            source = self.root / (name + ".json")
            rows = [
                {
                    "name": token,
                    "aggregation": token,
                    "table": "analytics.orders",
                    "column": "order_id",
                    "description": "",
                }
                for token in ("median", "stddev", "percentile_90", "sum")
            ]
            rows.append({"name": "Direct", "table": "analytics.orders", "column": "order_id"})
            source.write_text(json.dumps(rows))
            mapping = self.api.init_mapping(source)
            if name == "explicit":
                mapping["mapping"]["fields"]["aggregation"] = "aggregation"
                Path(mapping["path"]).write_text(json.dumps(mapping["mapping"]))
            doc = self.api.connect(source).document
            self.assertEqual(doc.models[0].metrics[0].source_aggregation, "median")
            self.assertIsNone(doc.models[0].metrics[0].aggregation)
            item = self.api.sync(name, apply=True, policy="auto-safe").items[0]
            self.assertEqual(item["count"], 1)
            rows[-1]["description"] = "Physical order key"
            self.assertEqual(json.loads(source.read_text()), rows)

    def test_unbindable_new_column_does_not_block_independent_edits(self) -> None:
        self.api.connect(self.source)
        self.change_graph(add=True, column="year", comment="Order number")
        self.change_graph(add=True)
        for apply in (False, True):
            item = self.api.sync("sales", apply=apply, policy="auto-safe").items[0]
            self.assertEqual([a["name"] for a in item["additions"]], ["tax_amount"])
            self.assertEqual(item["skipped"][0]["reason"], "unsupported_identifier")
            self.assertEqual(item["skipped"][0]["target_id"], "orders.year")
            self.assertEqual(item["count"], 2)
            self.assertEqual("Order number" in self.source.read_text(), apply)
            self.assertNotIn("year", self.source.read_text())

    def test_computed_physical_inputs_survive_observation(self) -> None:
        self.source.write_text(
            SNOWFLAKE_YAML.replace("expr: order_total", "expr: order_total * 2 + customer_id")
        )
        doc = self.api.connect(self.source).document
        computed = doc.models[0].datasets[0].fields[-1]
        self.assertIsNone(computed.graph_node_id)
        self.assertEqual(len(computed.dependencies), 2)
        self.assertFalse(self.api.drift("sales")["changes"])
        self.change_graph(change_type=True)
        drift = self.api.drift("sales")
        self.assertEqual([c["kind"] for c in drift["changes"]], ["type_changed"])
        self.assertEqual(drift["changes"][0]["before"], "NUMERIC")
        self.assertEqual(drift["changes"][0]["after"], "TEXT")
        self.assertEqual(drift["affected_metrics"], ["orders.total_revenue"])
        self.change_graph(drop=True, add=True)
        for observed in (False, True):
            if observed:
                self.api.run(mode="observe")
            drift = self.api.drift("sales")
            missing = [c for c in drift["changes"] if c["kind"] == "missing_physical_field"]
            self.assertEqual(len(missing), 1)
            self.assertEqual(missing[0]["target_id"], computed.id)
            self.assertTrue(missing[0]["node_id"].endswith("/order_total"))
            self.assertEqual(drift["affected_metrics"], ["orders.total_revenue"])
            item = self.api.sync("sales").items[0]
            self.assertFalse(item["additions"])
            self.assertEqual(item["skipped"][0]["reason"], "broken_binding")
        self.assertIsNone(self.api.load("sales").models[0].datasets[0].fields[-1].graph_node_id)
