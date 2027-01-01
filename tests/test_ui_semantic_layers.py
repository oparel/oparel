"""Semantic layers in the browser: what they show, what stays in Oparel and what gets written."""

from __future__ import annotations

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from oparel.annotations.contracts import AnnotationFailure
from oparel.graph.contracts import GraphAnnotation
from oparel.runtime import OparelRuntime
from oparel.sdk import Oparel
from oparel.semantics.errors import SemanticFailure
from oparel.ui.backend import OparelUIBackend
from oparel.ui.contracts import UIConfig, UIFailure
from oparel.ui.server import _ui_failure
from tests.test_semantic_bridge import SNOWFLAKE_YAML, _build_retail_graph

ORDERS = "object:retail/analytics/orders"


class SemanticLayerTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.runtime = OparelRuntime(self.root / ".oparel")
        _build_retail_graph(self.runtime)
        self.source = self.root / "sales.yaml"
        self.source.write_text(SNOWFLAKE_YAML)
        Oparel(self.runtime.root).semantic.connect(self.source)
        self.field = next(node.id for node in self._graph().nodes if node.label == "order_total")

    def _graph(self):
        return self.runtime.graph_store().load("retail")

    def _ui(self, *, editable: bool = True, graph: str = "retail") -> OparelUIBackend:
        return OparelUIBackend(UIConfig(graph=graph, editable=editable), runtime=self.runtime)

    def _layer(self, ui: OparelUIBackend | None = None):
        return (ui or self._ui()).read("/api/semantic/layer", {"name": ["sales"]})

    def _change(self, node_id: str, **values: object) -> None:
        graph = self._graph()
        nodes = tuple(
            replace(node, **values) if node.id == node_id else node for node in graph.nodes
        )
        self.runtime.graph_store().save(replace(graph, nodes=nodes))

    def _describe(self, state: str, text: str = "Order value with tax.") -> None:
        self._change(self.field, annotation=GraphAnnotation(description=text, state=state))

    def test_the_overview_leads_from_terms_to_their_tables(self) -> None:
        layer = self._ui().read("/api/semantic/layers")["layers"][0]
        self.assertEqual(
            (layer["name"], layer["format"], layer["file"], layer["writable"]),
            ("sales", "snowflake", "sales.yaml", True),
        )
        term = layer["terms"][0]
        self.assertEqual(
            (term["name"], term["formula"], term["broken"]),
            ("total_revenue", "SUM(order_total)", False),
        )
        self.assertEqual(term["object_ids"], [layer["datasets"][0]["object_id"]])
        self.assertNotIn(str(self.root), str(layer))

    def test_a_glossary_term_leads_to_every_table_its_columns_come_from(self) -> None:
        (self.root / "terms.csv").write_text(
            "id,name,object,field\nREV,Revenue,analytics.orders,order_total\n"
        )
        (self.root / "inputs.csv").write_text(
            "id,object,field\nREV,analytics.customers,segment\n"
        )
        mapping = self.root / "terms.csv.mapping.json"
        mapping.write_text(json.dumps({
            "source_id": "terms",
            "input": {"kind": "csv", "file": "terms.csv"},
            "identity": ["id"],
            "fields": {"name": "name"},
            "binding": {"object": "object", "field": "field"},
            "dependencies": {
                "input": {"kind": "csv", "file": "inputs.csv"},
                "metric": ["id"], "object": "object", "field": "field",
            },
        }))
        Oparel(self.runtime.root).semantic.connect(self.root / "terms.csv", name="terms")
        ui = self._ui()
        layers = {item["name"]: item for item in ui.read("/api/semantic/layers")["layers"]}
        for layer in (
            layers["terms"], ui.read("/api/semantic/layer", {"name": ["terms"]})["layer"],
        ):
            self.assertEqual(
                sorted(layer["terms"][0]["object_ids"]),
                ["object:retail/analytics/customers", ORDERS],
            )

    def test_a_draft_waits_until_a_person_confirms_it(self) -> None:
        self._describe("draft")
        ui = self._ui()
        layer = self._layer(ui)
        self.assertFalse(layer["moved"], "only the graph changed, not the file")
        self.assertEqual([row["name"] for row in layer["waiting"]], ["order_total"])
        self.assertFalse([row for row in layer["ready"] if row["name"] == "order_total"])
        ui.mutate(
            "/api/annotation/decision",
            {
                "graph": "retail",
                "revision": layer["revision"],
                "reference": self.field,
                "state": "validated",
                "reason": "Confirmed",
            },
        )
        layer = self._layer(ui)
        self.assertFalse(layer["waiting"])
        self.assertIn("Order value with tax.", [row["text"] for row in layer["ready"]])

    def test_a_rejected_text_does_not_come_back(self) -> None:
        self._describe("rejected")
        layer = self._layer()
        self.assertFalse(layer["waiting"])
        self.assertNotIn("Order value with tax.", [row["text"] for row in layer["ready"]])

    def test_own_words_are_saved_and_confirmed_in_one_step(self) -> None:
        self._describe("draft")
        ui = self._ui()
        payload = {
            "graph": "retail",
            "revision": self._layer(ui)["revision"],
            "reference": self.field,
            "description": "Total in euro.",
            "reason": "Own words",
        }
        ui.mutate("/api/annotation/save", payload)
        note = self._graph().node_by_id()[self.field].annotation
        self.assertEqual((note.description, note.state), ("Total in euro.", "validated"))
        with self.assertRaises(UIFailure) as raised:
            ui.mutate("/api/annotation/save", payload)
        self.assertEqual(raised.exception.code, "stale_graph")
        with self.assertRaises((AnnotationFailure, UIFailure)):
            ui.mutate(
                "/api/annotation/save",
                {**payload, "revision": self._layer(ui)["revision"], "description": " "},
            )

    def test_a_better_text_of_the_layer_is_offered_and_a_database_comment_is_not(self) -> None:
        self.source.write_text(
            SNOWFLAKE_YAML.replace(
                "expr: order_total\n", "expr: order_total\n        description: Gross value.\n", 1
            )
        )
        self._describe("draft")
        layer = self._layer()
        self.assertTrue(layer["moved"], "the file was edited after Oparel read it")
        self.assertEqual([row["text"] for row in layer["offers"]], ["Gross value."])
        node = self._graph().node_by_id()[self.field]
        self._change(self.field, metadata={**node.metadata, "comment": "Gross value."})
        self.assertFalse(self._layer()["offers"])
        self._change(self.field, metadata=node.metadata)
        self._describe("validated")
        self.assertFalse(self._layer()["offers"])

    def test_exactly_the_reviewed_changes_are_written(self) -> None:
        self._describe("validated")
        ui = self._ui()
        plan = self._layer(ui)["plan"]
        before = self.source.read_text()
        self._describe("validated", "Something else.")
        with self.assertRaises(SemanticFailure) as raised:
            ui.mutate("/api/semantic/sync", {"name": "sales", "plan": plan})
        failure = _ui_failure(raised.exception)
        self.assertEqual((failure.code, failure.status), ("stale_semantic_import", 409))
        self.assertEqual(self.source.read_text(), before)
        answer = ui.mutate("/api/semantic/sync", {"name": "sales", "plan": self._layer(ui)["plan"]})
        self.assertEqual(answer["status"], "applied")
        self.assertTrue(answer["receipt"])
        self.assertIn("Something else.", self.source.read_text())
        layer = self._layer(ui)
        self.assertEqual((layer["ready"], layer["plan"]), ([], None))

    def test_a_missing_column_names_the_terms_that_count_on_it(self) -> None:
        graph = self._graph()
        self.runtime.graph_store().save(
            replace(
                graph,
                nodes=tuple(node for node in graph.nodes if node.id != self.field),
                edges=tuple(
                    edge
                    for edge in graph.edges
                    if self.field not in (edge.source_id, edge.target_id)
                ),
            )
        )
        layer = self._layer()
        self.assertEqual(
            [(item["kind"], item["column"], item["terms"]) for item in layer["breaks"]],
            [("missing_physical_field", "order_total", ["total_revenue"])],
        )
        self.assertTrue(layer["layer"]["terms"][0]["broken"])
        self.assertTrue(layer["breaks"][0]["object_id"])

    def test_reading_never_writes_and_other_scopes_stay_closed(self) -> None:
        self._describe("validated")
        ui = self._ui(editable=False)
        plan = self._layer(ui)["plan"]
        for route, payload in (
            ("/api/semantic/sync", {"name": "sales", "plan": plan}),
            ("/api/annotation/save", {"graph": "retail"}),
        ):
            with self.subTest(route=route), self.assertRaises(UIFailure):
                ui.mutate(route, payload)
        self.assertEqual(self.source.read_text(), SNOWFLAKE_YAML)
        _build_retail_graph(self.runtime, "other")
        other = self._ui(graph="other")
        self.assertEqual(other.read("/api/semantic/layers"), {"layers": []})
        for call in (
            lambda: self._layer(other),
            lambda: other.mutate("/api/semantic/sync", {"name": "sales", "plan": plan}),
        ):
            with self.assertRaises(UIFailure) as raised:
                call()
            self.assertEqual(raised.exception.code, "semantic_import_outside_scope")

    def test_a_vanished_source_is_reported_and_the_rest_still_shows(self) -> None:
        self.source.unlink()
        layer = self._layer()
        self.assertTrue(layer["issue"])
        self.assertEqual(layer["ready"], [])
        self.assertEqual(len(layer["layer"]["terms"]), 1)


if __name__ == "__main__":
    unittest.main()
