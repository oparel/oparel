import json
import threading
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from oparel.cli import main
from oparel.connectors.contracts import CatalogField, CatalogObject, CatalogResult
from oparel.focus.contracts import (
    FocusDocument,
    FocusHop,
    FocusMember,
    FocusSource,
)
from oparel.focus.core import focus_graph_revision
from oparel.focus.store import FileFocusStore
from oparel.graph.build import build_graph_from_catalog
from oparel.graph.contracts import (
    AnnotationEvidence,
    AnnotationProvenance,
    GraphAnnotation,
    GraphEdge,
)
from oparel.graph.store import FileGraphStore
from oparel.lineage.manual import add_manual_hop, add_manual_job, create_manual_lineage
from oparel.lineage.store import FileLineageStore
from oparel.ui.backend import (
    OparelUIBackend,
)
from oparel.ui.contracts import (
    UIConfig,
    UIFailure,
)
from oparel.ui.payloads.focus import (
    browser_focus_selection,
)
from oparel.ui.payloads.graph import (
    browser_graph,
)
from oparel.ui.server import (
    _Server,
)
from oparel.workspaces.store import FileWorkspaceStore


class UIPresentationTests(TestCase):
    def test_focus_projection_combines_overlapping_report_paths(self) -> None:
        graph = _graph()
        first = _focus("executive-sales", graph, include_dimension=True)
        second = _focus("regional-sales", graph, include_dimension=True)

        selection = browser_focus_selection((second, first))

        self.assertEqual(len(selection["object_ids"]), 2)
        self.assertEqual(len(selection["edges"]), 1)
        self.assertEqual(
            selection["edges"][0]["focuses"],
            ["executive-sales", "regional-sales"],
        )
        fact = next(
            item for item in selection["members"] if item["reference"] == "DemoDW.mart.FactSales"
        )
        self.assertEqual(fact["focuses"], ["executive-sales", "regional-sales"])

    def test_browser_projection_nests_fields_and_keeps_only_object_relationships(self) -> None:
        graph = _graph()
        graph = replace(
            graph,
            nodes=tuple(
                replace(
                    node,
                    metadata={
                        **node.metadata,
                        "source_change": {
                            "from_revision": "a" * 64,
                            "reasons": ["field_type_changed"],
                        },
                    },
                )
                if node.label == "DateKey"
                else node
                for node in graph.nodes
            ),
        )

        payload = browser_graph(graph, editable=True, lineage_names=("sales-etl",))

        self.assertEqual(payload["graph"], "sales")
        self.assertTrue(payload["editable"])
        self.assertEqual(payload["lineages"], ["sales-etl"])
        self.assertEqual(
            [item["label"] for item in payload["objects"]],
            ["mart.DimDate", "mart.FactSales"],
        )
        fact = next(item for item in payload["objects"] if item["label"] == "mart.FactSales")
        self.assertEqual([item["label"] for item in fact["fields"]], ["DateKey", "SalesAmount"])
        self.assertEqual(fact["annotation"]["description"], "Sales by transaction line.")
        field_annotation = fact["fields"][0]["annotation"]
        self.assertEqual(field_annotation["description"], "Meaning of DateKey.")
        self.assertEqual(field_annotation["confidence"], 0.9)
        self.assertEqual(
            field_annotation["confidence_reason"],
            "Names and schema structure are explicit.",
        )
        self.assertEqual(field_annotation["evidence"][0]["source"], "object_name")
        self.assertEqual(field_annotation["provenance"]["source"], "agent")
        self.assertEqual(field_annotation["synonyms"], [])
        self.assertEqual(field_annotation["warnings"], [])
        self.assertEqual(fact["fields"][0]["reference"], "mart.FactSales.DateKey")
        self.assertEqual(
            fact["fields"][0]["source_change"]["reasons"],
            ["field_type_changed"],
        )
        self.assertEqual(len(payload["edges"]), 1)

    def test_cli_reports_an_invalid_ui_port_without_a_traceback(self) -> None:
        errors = StringIO()
        with redirect_stderr(errors):
            exit_code = main(["ui", "sales", "--port", "70000", "--no-open"])

        self.assertEqual(exit_code, 2)
        self.assertIn("error [invalid_port]", errors.getvalue())

    def test_cli_accepts_multiple_initial_focuses(self) -> None:
        with patch("oparel.ui.server.run_ui", return_value=0) as run:
            exit_code = main(
                [
                    "ui",
                    "sales",
                    "--focus",
                    "executive-sales",
                    "--focus",
                    "regional-sales",
                    "--no-open",
                ]
            )

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            run.call_args.kwargs["focuses"],
            ("executive-sales", "regional-sales"),
        )

    def test_browser_projection_includes_manual_jobs_and_reviewable_hops(self) -> None:
        document, definition = add_manual_job(
            create_manual_lineage("sales-manual"),
            kind="procedure",
            name="LoadSales",
            qualified_name="etl.LoadSales",
            language="tsql",
            source_reference="runbook:load-sales",
            description="Loads sales into the mart.",
        )
        document, hop = add_manual_hop(
            document,
            job_reference=definition.id,
            source="mart.StageSales",
            target="mart.FactSales",
            operation="insert",
            role="business_data",
            evidence_reference="runbook:load-sales",
            reason="Confirmed by the warehouse owner.",
        )

        payload = browser_graph(_graph(), lineage_documents=(document,), editable=True)

        self.assertEqual(payload["lineages"], ["sales-manual"])
        manual = payload["lineage_documents"][0]
        self.assertTrue(manual["manual"])
        self.assertEqual(manual["jobs"][0]["description"], "Loads sales into the mart.")
        self.assertEqual(manual["hops"][0]["item_id"], hop.id)
        self.assertEqual(manual["hops"][0]["state"], "draft")
        flows = payload["lineage_flows"]
        self.assertEqual(len(flows["edges"]), 1)
        process = flows["edges"][0]["processes"][0]
        self.assertEqual((process["operation"], process["role"]), ("insert", "business_data"))
        self.assertEqual(process["analyzer"], "manual")
        self.assertEqual(flows["processes"][0]["kind"], "procedure")
        self.assertFalse(any(item["kind"] == "procedure" for item in flows["nodes"]))


class UIBackendTests(TestCase):
    def setUp(self) -> None:
        self.temporary = TemporaryDirectory()
        root = Path(self.temporary.name)
        self.graph_store = FileGraphStore(root / "graphs")
        self.workspace_store = FileWorkspaceStore(root / "workspaces")
        self.lineage_store = FileLineageStore(root / "lineage")
        self.focus_store = FileFocusStore(root / "focus")
        self.graph_store.save(_graph())
        self.stack = ExitStack()
        self.stack.enter_context(
            patch("oparel.runtime.FileGraphStore", return_value=self.graph_store)
        )
        self.stack.enter_context(
            patch("oparel.runtime.FileWorkspaceStore", return_value=self.workspace_store)
        )
        self.stack.enter_context(
            patch("oparel.runtime.FileFocusStore", return_value=self.focus_store)
        )
        self.stack.enter_context(
            patch("oparel.runtime.FileLineageStore", return_value=self.lineage_store)
        )
        self.stack.enter_context(
            patch("oparel.runtime.FileGraphStore", return_value=self.graph_store)
        )
        self.backend = OparelUIBackend(UIConfig("sales", editable=True))

    def tearDown(self) -> None:
        self.stack.close()
        self.temporary.cleanup()

    def test_edit_validate_and_stale_revision_protection(self) -> None:
        before = self.backend.bootstrap()
        edited = self.backend.mutate(
            "/api/annotation/save",
            {
                "description": "Reviewed internet sales transaction lines.",
                "reason": "Confirmed with the warehouse owner.",
                "reference": "mart.FactSales",
                "revision": before["revision"],
            },
        )
        decided = self.backend.mutate(
            "/api/annotation/decision",
            {
                "include_fields": True,
                "reason": "Description and field meanings approved.",
                "reference": "mart.FactSales",
                "revision": edited["revision"],
                "state": "validated",
            },
        )

        self.assertEqual(decided["records"][0]["annotation"]["state"], "validated")
        stored = self.graph_store.load("sales")
        reviewed = [node for node in stored.nodes if node.annotation is not None]
        self.assertTrue(all(node.annotation.state == "validated" for node in reviewed))
        self.assertEqual(
            next(
                node for node in stored.nodes if node.label == "mart.FactSales"
            ).annotation.description,
            "Reviewed internet sales transaction lines.",
        )

        with self.assertRaises(UIFailure) as raised:
            self.backend.mutate(
                "/api/annotation/decision",
                {
                    "include_fields": False,
                    "reason": "Stale browser tab.",
                    "reference": "mart.FactSales",
                    "revision": before["revision"],
                    "state": "rejected",
                },
            )
        self.assertEqual(raised.exception.status, 409)

    def test_http_adapter_serves_assets_and_blocks_missing_session_token(self) -> None:
        server = _Server(("127.0.0.1", 0), self.backend, "test-token")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with urlopen(f"{base}/", timeout=3) as response:
                html = response.read().decode("utf-8")
                self.assertIn('content="test-token"', html)
                self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
            authorized = Request(f"{base}/api/bootstrap", headers={"X-Oparel-Token": "test-token"})
            with urlopen(authorized, timeout=3) as response:
                payload = json.load(response)
                self.assertEqual(payload["graph"], "sales")
            for headers in (
                {},
                {"X-Oparel-Token": "test-token", "Host": "attacker.invalid"},
            ):
                with self.subTest(headers=headers), self.assertRaises(HTTPError) as raised:
                    urlopen(Request(f"{base}/api/bootstrap", headers=headers), timeout=3)
                self.assertEqual(raised.exception.code, 403)
                raised.exception.close()
            request = Request(
                f"{base}/api/annotation/decision",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(HTTPError) as raised:
                urlopen(request, timeout=3)
            self.assertEqual(raised.exception.code, 403)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

    def test_workspace_bootstrap_qualifies_ids_across_multiple_graphs(self) -> None:
        self.graph_store.save(replace(_graph(), name="sales-copy"))
        errors = StringIO()
        output = StringIO()
        with redirect_stderr(errors), redirect_stdout(output):
            self.assertEqual(main(["workspace", "create", "enterprise"]), 0)
            self.assertEqual(
                main(
                    [
                        "workspace",
                        "system",
                        "define",
                        "enterprise",
                        "analytics",
                        "--graph",
                        "sales",
                        "--graph",
                        "sales-copy",
                    ]
                ),
                0,
            )
            self.assertEqual(
                main(
                    [
                        "workspace",
                        "relationship",
                        "add",
                        "enterprise",
                        "--from",
                        "sales:mart.FactSales.DateKey",
                        "--to",
                        "sales-copy:mart.DimDate.DateKey",
                        "--reason",
                        "Shared date dimension across graph snapshots.",
                        "--validated",
                    ]
                ),
                0,
            )
            self.assertEqual(
                main(
                    [
                        "workspace",
                        "area",
                        "define",
                        "enterprise",
                        "analytics",
                        "warehouse",
                        "--schema",
                        "sales:mart",
                        "--schema",
                        "sales-copy:mart",
                    ]
                ),
                0,
            )
        self.assertEqual(errors.getvalue(), "")

        payload = OparelUIBackend(UIConfig(workspace="enterprise")).bootstrap()

        self.assertEqual([item["name"] for item in payload["graphs"]], ["sales", "sales-copy"])
        self.assertEqual(len(payload["objects"]), 4)
        self.assertEqual(len({item["id"] for item in payload["objects"]}), 4)
        self.assertTrue(all("::object:" in item["id"] for item in payload["objects"]))
        self.assertEqual(payload["scope"]["workspace"], "enterprise")
        self.assertEqual(len(payload["revision"]), 64)
        cross_graph = [item for item in payload["edges"] if item["graph"] is None]
        self.assertEqual(len(cross_graph), 1)
        self.assertEqual(cross_graph[0]["metadata"]["state"], "validated")

def _graph():
    graph = build_graph_from_catalog(
        "sales",
        CatalogResult(
            connector="test",
            source_type="database",
            catalog="DemoDW",
            dialect="ansi",
            objects=(
                CatalogObject(
                    namespace="mart",
                    name="FactSales",
                    kind="table",
                    fields=(
                        CatalogField("DateKey", 1, "integer", False),
                        CatalogField("SalesAmount", 2, "decimal(18,2)", False),
                    ),
                ),
                CatalogObject(
                    namespace="mart",
                    name="DimDate",
                    kind="table",
                    fields=(CatalogField("DateKey", 1, "integer", False),),
                ),
            ),
        ),
    )
    object_id = next(node.id for node in graph.nodes if node.label == "mart.FactSales")
    annotated = []
    for node in graph.nodes:
        if node.id == object_id:
            annotated.append(
                replace(
                    node,
                    metadata={**node.metadata, "grain": "One row per sales transaction line."},
                    annotation=_annotation("Sales by transaction line."),
                )
            )
        elif node.type == "field" and node.metadata.get("object_id") == object_id:
            annotated.append(replace(node, annotation=_annotation(f"Meaning of {node.label}.")))
        else:
            annotated.append(node)
    graph = replace(graph, nodes=tuple(annotated))
    fact = next(node for node in graph.nodes if node.label == "mart.FactSales")
    date = next(node for node in graph.nodes if node.label == "mart.DimDate")
    return replace(
        graph,
        edges=(
            *graph.edges,
            GraphEdge(
                id="relationship",
                source_id=fact.id,
                target_id=date.id,
                type="foreign_key",
                metadata={"from_fields": ["DateKey"], "to_fields": ["DateKey"]},
            ),
        ),
    )


def _annotation(description: str) -> GraphAnnotation:
    return GraphAnnotation(
        description=description,
        confidence=0.9,
        confidence_reason="Names and schema structure are explicit.",
        evidence=(AnnotationEvidence(source="object_name", reference="fixture"),),
        provenance=AnnotationProvenance(source="agent"),
    )


def _focus(
    name: str,
    graph,
    *,
    include_dimension: bool,
) -> FocusDocument:
    fact = next(item for item in graph.nodes if item.label == "mart.FactSales")
    dimension = next(item for item in graph.nodes if item.label == "mart.DimDate")

    def member(node, *, depth: int, origin: bool) -> FocusMember:
        return FocusMember(
            id=f"graph:{graph.name}:{node.id}",
            reference=f"{graph.catalog}.{node.label}",
            name=str(node.metadata.get("name") or node.label),
            kind=node.type,
            source=f"graph:{graph.name}",
            depth=depth,
            reasons=("seed",) if depth == 0 else ("upstream:reads_from",),
            origin=origin,
            annotation_state=node.annotation.state if node.annotation else None,
        )

    fact_member = member(fact, depth=0, origin=not include_dimension)
    dimension_member = member(dimension, depth=1, origin=True)
    members = (fact_member, dimension_member) if include_dimension else (fact_member,)
    hops = (
        (
            FocusHop(
                id="dimension-to-fact",
                depth=1,
                source_id=dimension_member.id,
                target_id=fact_member.id,
                relation="reads_from",
                state="validated",
                lineage=None,
            ),
        )
        if include_dimension
        else ()
    )
    return FocusDocument(
        name=name,
        seed=fact_member.reference,
        seed_id=fact_member.id,
        max_hops=12,
        states=("validated",),
        sources=(FocusSource("graph", graph.name, focus_graph_revision(graph)),),
        members=members,
        hops=hops,
        warnings=(),
        truncated=False,
    )
