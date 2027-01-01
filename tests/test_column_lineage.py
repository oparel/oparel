"""Column flows: stored only when known, and followed column by column."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest import TestCase

from oparel.connectors.contracts import CatalogField, CatalogObject, CatalogResult
from oparel.graph.contracts import GraphDocument
from oparel.lineage.contracts import LineageDocument, LineageFailure, LineageReview
from oparel.lineage.core import apply_definition_proposal, build_lineage
from oparel.lineage.directions import trace_lineage
from oparel.lineage.source import LineageInput, load_lineage_input
from oparel.lineage.tasks import lineage_task
from oparel.lineage.traversal import trace_upstream
from oparel.runtime import OparelRuntime
from oparel.sdk import Oparel

LOAD = """CREATE PROCEDURE etl.Load AS
INSERT mart.Sales (Amount, Net, Loaded, Orders)
SELECT s.Amount,
       s.Amount - s.Tax, 1, COUNT(*)
FROM stage.Sales s"""
STAGE = """CREATE PROCEDURE etl.Stage AS
INSERT stage.Sales (Amount, Tax)
SELECT o.Amount, o.Tax FROM raw.Orders o
EXEC ('INSERT mart.Extra SELECT Tax FROM raw.Orders')"""
VIEW = """CREATE VIEW mart.vSales AS
SELECT f.Net AS Result FROM mart.Sales f"""


def _flow(column: str, line: int, *sources: tuple[str, str | None], copy: bool = True) -> dict:
    return {
        "column": column, "line_end": line, "line_start": line,
        "sources": [{"column": name, "target": target} for target, name in sources],
        "transform": "copy" if copy else "expression",
    }


LOAD_FLOWS = [
    _flow("Amount", 3, ("stage.Sales", "Amount")),
    _flow("Net", 4, ("stage.Sales", "Amount"), ("stage.Sales", "Tax"), copy=False),
    _flow("Loaded", 4, copy=False),
    _flow("Orders", 4, ("stage.Sales", None), copy=False),
]
STAGE_FLOWS = [
    _flow("Amount", 3, ("raw.Orders", "Amount")), _flow("Tax", 3, ("raw.Orders", "Tax")),
]
VIEW_FLOWS = [_flow("Result", 2, ("mart.Sales", "Net"))]


def _named(target: str, line: int, **more: Any) -> dict[str, Any]:
    return {"line_end": line, "line_start": line, "reason": "Named.", "target": target, **more}


def _write(target: str, source: str, line: int, columns: list[dict] | None) -> dict[str, Any]:
    write = _named(
        target, 2, operation="insert", warnings=[],
        sources=[_named(source, line, role="unknown", via=[])],
    )
    return write if columns is None else {**write, "columns": columns}


def _analysis(**more: Any) -> dict[str, Any]:
    return {
        "excluded_writes": [], "observations": [], "summary": "Read.", "warnings": [],
        "writes": [], **more,
    }


class ColumnLineageFixture(TestCase):
    """`raw.Orders -> stage.Sales -> mart.Sales -> mart.vSales` with columns, and its graph."""

    def setUp(self) -> None:
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self._input()
        self.graph = self._graph("dw")

    def _input(self) -> LineageInput:
        definitions = [
            {
                "content": content, "external_id": name, "kind": kind, "language": "tsql",
                "name": name, "qualified_name": f"DW.{name}", "source_reference": f"{name}.sql",
            }
            for name, kind, content in (
                ("etl.Load", "procedure", LOAD), ("etl.Stage", "procedure", STAGE),
                ("mart.vSales (view)", "query", VIEW),
            )
        ]
        path = self.root / "input.json"
        path.write_text(json.dumps({
            "definitions": definitions, "format_version": "oparel.lineage-input.v0.2",
            "materializations": [{
                "definition_id": "mart.vSales (view)", "mode": "view",
                "source_reference": "v.sql", "target": "mart.vSales",
            }],
            "observations": [],
            "source": {"kind": "test", "name": "DW", "reference": "input.json"},
            "workflow": {"external_id": "w", "name": "w", "steps": [
                {"definition_id": item["external_id"], "depends_on": [],
                 "external_id": item["external_id"], "name": item["name"]}
                for item in definitions
            ]},
        }))
        return load_lineage_input(path)

    def _graph(self, name: str) -> GraphDocument:
        tables = {
            ("raw", "Orders", "table"): ("Amount", "Tax"),
            ("stage", "Sales", "table"): ("Amount", "Tax"),
            ("mart", "Sales", "table"): ("Amount", "Net", "Loaded", "Orders"),
            ("mart", "vSales", "view"): ("Result",),
        }
        oparel = Oparel(self.root / ".oparel")
        oparel.graph.import_catalog(name, CatalogResult(
            connector="test", source_type="sqlserver", catalog="DW", dialect="tsql",
            objects=tuple(
                CatalogObject(schema, table, kind, tuple(
                    CatalogField(name=column, position=index, data_type="int", nullable=True)
                    for index, column in enumerate(columns, 1)
                ), None, ())
                for (schema, table, kind), columns in tables.items()
            ),
            relationships=(),
        ))
        return oparel.graph.load(name)

    def _document(
        self, *, load: list[dict] | None = LOAD_FLOWS, stage: list[dict] | None = STAGE_FLOWS,
        view: list[dict] | None = VIEW_FLOWS,
    ) -> LineageDocument:
        document = build_lineage("dw", self.source)
        returned = {} if view is None else {"columns": view}
        for name, analysis in (
            ("etl.Load", _analysis(writes=[_write("mart.Sales", "stage.Sales", 5, load)])),
            ("etl.Stage", _analysis(writes=[_write("stage.Sales", "raw.Orders", 3, stage)])),
            ("mart.vSales (view)", _analysis(
                observations=[_named("mart.Sales", 2, operation="read")], **returned,
            )),
        ):
            document = self._apply(document, name, analysis)
        return document

    def _apply(
        self, document: LineageDocument, name: str, analysis: dict, *, static: bool = True,
    ) -> LineageDocument:
        definition = self.source.definition_by_external_id()[name]
        return apply_definition_proposal(
            document, definition,
            {
                "analysis": analysis, "definition_id": definition.id,
                "task_id": lineage_task(document, definition).id,
            },
            analyzer="words", static=static,
        )


class ColumnLineageTests(ColumnLineageFixture):
    def _up(self, reference: str, document: LineageDocument) -> list[tuple[str, str, str | None]]:
        trace = trace_upstream((document,), (self.graph,), reference)
        return [
            (hop.target.reference, hop.source.reference, hop.granularity_change)
            for hop in trace.hops
        ]

    def test_a_column_follows_columns_through_every_step(self) -> None:
        trace = trace_upstream((self._document(),), (self.graph,), "mart.vSales.Result")
        self.assertEqual(
            [(hop.depth, hop.target.reference, hop.source.reference, hop.transform)
             for hop in trace.hops],
            [
                (1, "DW.mart.vSales.Result", "DW.mart.Sales.Net", "copy"),
                (2, "DW.mart.Sales.Net", "DW.stage.Sales.Amount", "expression"),
                (2, "DW.mart.Sales.Net", "DW.stage.Sales.Tax", "expression"),
                (3, "DW.stage.Sales.Amount", "DW.raw.Orders.Amount", "copy"),
                (3, "DW.stage.Sales.Tax", "DW.raw.Orders.Tax", "copy"),
            ],
        )
        self.assertEqual(
            [item.reference for item in trace.origins],
            ["DW.raw.Orders.Amount", "DW.raw.Orders.Tax"],
        )
        net = trace.hops[1]
        assert net.evidence is not None
        self.assertEqual(net.evidence.reference, "etl.Load.sql:4-4")
        self.assertFalse([item for item in trace.warnings if "widens" in item])

    def test_a_table_trace_stays_a_table_trace(self) -> None:
        for direction in ("up", "down"):
            with_columns, without = (
                trace_lineage((document,), (self.graph,), "stage.Sales", direction=direction)
                for document in (self._document(), self._document(load=None, stage=None, view=None))
            )
            self.assertEqual(with_columns.upstream, without.upstream)
            self.assertEqual(with_columns.downstream, without.downstream)

    def test_a_constant_ends_at_its_column_and_a_count_at_the_table(self) -> None:
        document = self._document()
        self.assertEqual(self._up("mart.Sales.Loaded", document), [])
        self.assertEqual(self._up("mart.Sales.Orders", document)[0], (
            "DW.mart.Sales.Orders", "DW.stage.Sales", "field_to_object",
        ))
        trace = trace_upstream((document,), (self.graph,), "mart.Sales.Orders")
        self.assertTrue([item for item in trace.warnings if "widens from a column" in item])

    def test_a_write_without_columns_falls_back_to_its_objects(self) -> None:
        """Known steps stay exact; only the unknown one widens."""
        document = self._document(stage=None)
        self.assertEqual(self._up("mart.Sales.Amount", document)[:2], [
            ("DW.mart.Sales.Amount", "DW.stage.Sales.Amount", None),
            ("DW.stage.Sales.Amount", "DW.stage.Sales", "field_to_object"),
        ])
        both = self._apply(document, "etl.Load", _analysis(writes=[
            _write("mart.Sales", "stage.Sales", 5, LOAD_FLOWS),
        ]))
        unit = next(item for item in both.write_units if item.target == "mart.Sales")
        second = replace(unit, id="second", columns=None)
        mixed = replace(both, write_units=(*both.write_units, second))
        self.assertEqual(self._up("mart.Sales.Amount", mixed)[:2], [
            ("DW.mart.Sales.Amount", "DW.stage.Sales", "field_to_object"),
            ("DW.mart.Sales.Amount", "DW.stage.Sales.Amount", None),
        ])

    def test_downstream_names_code_that_hides_its_columns(self) -> None:
        named = [item for item in LOAD_FLOWS if item["column"] != "Orders"]
        exact = trace_lineage(
            (self._document(load=named),), (self.graph,), "raw.Orders.Tax", direction="down",
        )
        self.assertEqual([item.reference for item in exact.impacts], ["DW.mart.vSales.Result"])
        self.assertFalse([item for item in exact.warnings if "incomplete" in item])

        vague = trace_lineage(
            (self._document(load=None),), (self.graph,), "raw.Orders.Tax", direction="down",
        )
        self.assertEqual([item.reference for item in vague.impacts], ["DW.stage.Sales.Tax"])
        self.assertIn(
            "Downstream may be incomplete: DW.etl.Load reads DW.stage.Sales without saying which "
            "column is used.", vague.warnings,
        )

    def test_a_count_and_dynamic_sql_leave_the_column_open(self) -> None:
        counted = trace_lineage(
            (self._document(),), (self.graph,), "stage.Sales.Tax", direction="down",
        )
        self.assertTrue([item for item in counted.warnings if "DW.etl.Load reads" in item])

        document = self._apply(self._document(), "etl.Stage", _analysis(
            columns=[], writes=[_write("stage.Sales", "raw.Orders", 3, STAGE_FLOWS)],
            excluded_writes=[
                _named("mart.Extra", 4, operation="insert", disposition="dynamic_sql"),
            ],
            observations=[_named("raw.Orders", 3, operation="read")],
        ))
        dynamic = trace_lineage((document,), (self.graph,), "raw.Orders.Tax", direction="down")
        self.assertTrue([item for item in dynamic.warnings if "DW.etl.Stage reads" in item])

    def test_a_rejected_read_carries_no_column(self) -> None:
        document = self._document()
        rejected = replace(document, claims=tuple(
            replace(item, state="rejected") for item in document.claims
        ))
        self.assertEqual(self._up("mart.vSales.Result", rejected), [])

    def test_a_read_rejected_under_another_name_carries_no_column(self) -> None:
        document = self._document()
        [read] = document.claims
        other = replace(read, target="DW.mart.Sales", state="rejected")
        self.assertEqual(
            self._up("mart.vSales.Result", replace(document, claims=(other,))), [],
        )
        # The same table is read twice, and only one of the reads was turned down.
        both = replace(document, claims=(read, replace(other, id="other")))
        self.assertEqual(self._up("mart.vSales.Result", both)[0][1], "DW.mart.Sales.Net")

    def test_an_unnamed_read_with_two_candidates_is_reported(self) -> None:
        document = self._apply(
            self._document(), "mart.vSales (view)", _analysis(columns=VIEW_FLOWS),
        )
        copy = self._graph("copy")
        copy = replace(copy, edges=(), nodes=tuple(
            node for node in copy.nodes if node.id.endswith("DW/mart/Sales")
        ))
        with self.assertRaises(LineageFailure) as caught:
            trace_upstream((document,), (self.graph, copy), "mart.vSales.Result")
        self.assertEqual(caught.exception.code, "ambiguous_lineage_reference")
        self.assertIn("ambiguous: mart.Sales", str(caught.exception))
        confirmed = trace_upstream(
            (document,), (self.graph, copy), "mart.vSales.Result",
            states=frozenset({"validated"}),
        )
        self.assertEqual([hop.relation for hop in confirmed.hops], ["field_of"])

    def test_columns_no_graph_lists_are_still_followed(self) -> None:
        trace = trace_upstream((self._document(),), (), "mart.vSales.Result")
        self.assertEqual(
            [item.reference for item in trace.origins], ["raw.Orders.Amount", "raw.Orders.Tax"],
        )

    def test_a_column_no_graph_lists_widens_to_its_object(self) -> None:
        """Without a graph the trace must go on where a write states no columns."""
        trace = trace_upstream((self._document(stage=None),), (), "mart.Sales.Amount")
        self.assertEqual(
            [(hop.target.reference, hop.source.reference) for hop in trace.hops],
            [
                ("mart.Sales.Amount", "stage.Sales.Amount"),
                ("stage.Sales.Amount", "stage.Sales"),
                ("stage.Sales", "raw.Orders"),
            ],
        )
        down = trace_lineage((self._document(),), (), "raw.Orders", direction="down")
        self.assertFalse([hop for hop in down.downstream if hop.relation == "field_of"])

    def test_an_unnamed_read_obeys_the_state_filter(self) -> None:
        """The analyzer states a source column, but no read that a person could confirm."""
        document = self._apply(
            self._document(), "mart.vSales (view)", _analysis(columns=VIEW_FLOWS),
        )
        document = replace(document, materializations=tuple(
            replace(item, state="validated", reviews=(LineageReview("validate", "Checked."),))
            for item in document.materializations
        ))
        self.assertEqual(self._up("mart.vSales.Result", document)[0][1], "DW.mart.Sales.Net")
        trace = trace_upstream(
            (document,), (self.graph,), "mart.vSales.Result", states=frozenset({"validated"}),
        )
        self.assertEqual(trace.hops, ())

    def test_rows_of_a_procedure_reach_the_table_that_stores_them(self) -> None:
        document = self._apply(self._document(), "etl.Stage", _analysis(
            observations=[_named("raw.Orders", 3, operation="read")],
            writes=[], excluded_writes=[
                _named("stage.Sales", 2, operation="insert", disposition="unresolved"),
            ],
            columns=[_flow("Total", 3, ("raw.Orders", "Amount"))],
        ))
        unit = next(item for item in document.write_units if item.target == "mart.Sales")
        called = replace(unit.sources[0], target="etl.Stage")
        flow = replace(unit.columns[0], sources=(  # type: ignore[index]
            replace(unit.columns[0].sources[0], target="etl.Stage", column="Total"),  # type: ignore[index]
        ))
        document = replace(document, write_units=(
            replace(unit, sources=(called,), columns=(flow,)),
        ))
        self.assertEqual(self._up("mart.Sales.Amount", document), [
            ("DW.mart.Sales.Amount", "DW.etl.Stage.Total", None),
            ("DW.etl.Stage.Total", "DW.raw.Orders.Amount", None),
        ])
        self.assertEqual(
            self._up("DW.etl.Stage.Total", document),
            [("DW.etl.Stage.Total", "DW.raw.Orders.Amount", None)],
        )

    def test_a_measure_is_affected_by_the_columns_behind_it(self) -> None:
        cube = self.root / "sales.cube.yaml"
        cube.write_text("""cubes:
  - name: sales
    sql_table: mart.Sales
    dimensions:
      - {name: net_value, sql: "{CUBE}.Net", type: number}
    measures:
      - {name: gross, sql: "{CUBE}.Amount", type: sum}
      - {name: net, sql: "{CUBE}.Net", type: sum}
""")
        oparel = Oparel(self.root / ".oparel")
        oparel.semantic.import_file("cube", source=cube, graph="dw", format_name="cube")
        store = OparelRuntime(self.root / ".oparel").lineage_store()

        def metrics(document: LineageDocument) -> tuple[dict[str, str], str]:
            store.save(document)
            impact = oparel.semantic.impact(graph="dw", fields=("raw.Orders.Tax",))
            return {
                item.name.split(".")[-1]: item.bucket
                for item in impact.items if item.kind == "metric"
            }, impact.digest()

        named = [item for item in LOAD_FLOWS if item["column"] != "Orders"]
        found, digest = metrics(self._document(load=named))
        self.assertEqual(found, {"gross": "not_affected", "net": "affected"})
        self.assertNotIn("Note:", digest)
        _found, digest = metrics(self._document())
        self.assertIn("Note: Downstream may be incomplete: DW.etl.Load reads", digest)

    def test_the_contract_version_rises_only_with_columns(self) -> None:
        plain = self._document(load=None, stage=None, view=None).to_dict()
        self.assertEqual(plain["contract_version"], "oparel.lineage.v0.5")
        self.assertNotIn("columns", json.dumps(plain))
        document = self._document()
        stored = json.loads(json.dumps(document.to_dict()))
        self.assertEqual(stored["contract_version"], "oparel.lineage.v0.6")
        self.assertEqual(LineageDocument.from_dict(stored).to_dict(), stored)

    def test_only_a_static_analyzer_may_state_columns(self) -> None:
        document = build_lineage("dw", self.source)
        analysis = _analysis(writes=[_write("mart.Sales", "stage.Sales", 5, LOAD_FLOWS)])
        with self.assertRaisesRegex(LineageFailure, "static analyzers only"):
            self._apply(document, "etl.Load", analysis, static=False)

    def test_a_flow_needs_a_source_of_its_write_and_real_lines(self) -> None:
        document = build_lineage("dw", self.source)
        for flow, message in (
            (_flow("Amount", 3, ("raw.Orders", "Amount")), "not among the sources"),
            (_flow("Amount", 99, ("stage.Sales", "Amount")), "outside the source"),
            ({**_flow("Amount", 3), "transform": "guess"}, "transform"),
        ):
            with self.subTest(message), self.assertRaisesRegex(LineageFailure, message):
                self._apply(document, "etl.Load", _analysis(
                    writes=[_write("mart.Sales", "stage.Sales", 5, [flow])],
                ))
        with self.assertRaisesRegex(LineageFailure, "duplicate"):
            self._apply(document, "etl.Load", _analysis(writes=[
                _write("mart.Sales", "stage.Sales", 5, [_flow("a", 3), _flow("A", 3)]),
            ]))
