"""One column from a measure of a report back to its source, for people and for agents."""

from __future__ import annotations

import io
import json
import threading
from contextlib import chdir, redirect_stderr, redirect_stdout
from dataclasses import replace
from shutil import rmtree
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from test_column_lineage import VIEW_FLOWS, ColumnLineageFixture, _analysis

from oparel.cli import main
from oparel.connectors.contracts import CatalogField, CatalogObject, CatalogResult
from oparel.graph.contracts import GraphDocument
from oparel.lineage.contracts import LineageDocument, LineageFailure
from oparel.lineage.manual import add_manual_hop, add_manual_job, create_manual_lineage
from oparel.lineage.traversal import DEFAULT_LINEAGE_STATES, build_network
from oparel.runtime import OparelRuntime
from oparel.sdk import Oparel
from oparel.ui.backend import OparelUIBackend
from oparel.ui.contracts import UIConfig
from oparel.ui.payloads.lineage_columns import browser_column_paths
from oparel.ui.server import _Server

SHARE = "DIVIDE(SUM(Sales[Net]), SUM(Sales[Amount]))"
MART = "dw::object:DW/mart/Sales"


class ColumnPathFixture(ColumnLineageFixture):
    """The warehouse of the column tests, with a report on ``mart.Sales`` and its measures."""

    def setUp(self) -> None:
        super().setUp()
        self.oparel = Oparel(self.root / ".oparel")
        OparelRuntime(self.root / ".oparel").lineage_store().save(self._document())
        fields = ("Net", "Amount", "[Measure] Share")
        self.oparel.graph.import_catalog("bi", CatalogResult(
            connector="powerbi", source_type="powerbi", catalog="Report", dialect="dax",
            objects=(CatalogObject("model", "Sales", "table", tuple(
                CatalogField(name=name, position=index, data_type="decimal", nullable=True)
                for index, name in enumerate(fields, 1)
            ), None, ()),), relationships=(),
        ))
        model = self.root / "report.bim"
        model.write_text(json.dumps({"name": "report", "compatibilityLevel": 1600, "model": {
            "tables": [{
                "name": "Sales",
                "columns": [{"name": name, "dataType": "decimal", "sourceColumn": name}
                            for name in ("Net", "Amount")],
                "measures": [
                    {"name": "Share", "expression": SHARE},
                    {"name": "Rows", "expression": "COUNTROWS(Sales)"},
                    {"name": "Lost", "expression": "SUM(Gone[Amount])"},
                ],
            }],
        }}))
        self.oparel.semantic.connect(model, graph="bi")

    def _run(self, *args: str, stdin: str = "") -> tuple[int, str]:
        out = io.StringIO()
        with (chdir(self.root), redirect_stdout(out), redirect_stderr(out),
              patch("sys.stdin", io.StringIO(stdin))):
            code = main(["lineage", *args])
        return code, out.getvalue()

    def _hops(self, reference: str, direction: str = "up") -> set[tuple[str, str, str | None]]:
        trace = self.oparel.lineage.trace(
            reference, lineages=self.oparel.lineage.list(), graphs=("dw", "bi"),
            direction=direction,
        )
        return {
            (hop.source.reference, hop.target.reference, hop.rule)
            for hop in (*trace.upstream, *trace.downstream)
        }

    def _layer(self, text: str) -> None:
        path = self.root / "sales.yml"
        path.write_text(text)
        self.oparel.semantic.connect(path, graph="dw")

    def _report(self) -> None:
        for name in ("Net", "Amount"):
            self.oparel.lineage.connect(f"DW.mart.Sales.{name}", f"Report.model.Sales.{name}")


class MeasureTests(ColumnPathFixture):
    def test_a_measure_is_traced_to_the_source_of_its_columns(self) -> None:
        self._report()
        hops = self._hops("Share")
        self.assertIn(
            ("Report.model.Sales.Net", "Report.model.Sales.[Measure] Share", SHARE), hops)
        ends = {source for source, _target, _rule in hops} - {target for _s, target, _r in hops}
        self.assertEqual(ends, {"DW.raw.Orders.Amount", "DW.raw.Orders.Tax"})

    def test_the_names_that_formulas_use_find_the_column(self) -> None:
        for name in ("Sales[Share]", "Sales.Share", "[Measure] Share"):
            with self.subTest(name=name):
                self.assertEqual(len(self._hops(name)), 2)

    def test_a_source_column_leads_down_to_the_measure(self) -> None:
        self._report()
        self.assertIn(
            "Report.model.Sales.[Measure] Share",
            {target for _source, target, _rule in self._hops("raw.Orders.Tax", "down")},
        )

    def test_a_measure_without_columns_depends_on_its_table(self) -> None:
        self.assertEqual({item[0] for item in self._hops("Rows")}, {"Report.model.Sales"})

    def test_a_measure_depends_on_the_tables_that_its_formula_names(self) -> None:
        formulas = {
            "Bought": "COUNTROWS(Orders)",
            "Quoted": "COUNTROWS ( FILTER ( 'Order Lines', TRUE() ) )",
            "Here": "COUNTROWS()",
            "Missing": "COUNTROWS(Gone)",
            "Deeper": "COUNTROWS(FILTER(Gone, TRUE()))",
            "Kept": 'VAR lines = ALL(orders) RETURN COUNTROWS(lines) // Sales',
            "Ratio": "DIVIDE(SUM(Sales[Net]), COUNTROWS(Orders))",
            "Mean": "DIVIDE(SUM(Sales[Net]), COUNTROWS(Sales))",
            "All": "CALCULATE(SUM(Sales[Net]), ALL(Orders))",
            "Nested": "DIVIDE(SUM(Sales[Net]), COUNTROWS(FILTER(Orders, TRUE())))",
            "Each": "SUMX(ALL(Orders), [Bought]) + SUM(Sales[Net])",
            "Asked": "IF(ISFILTERED(Orders), SUM(Sales[Net]))",
            "Whole": "COUNTROWS(CALCULATETABLE(ALL(Orders)))",
            "Freed": "CALCULATE([Bought], TREATAS({1, 2}, Sales[Net]), ALL(Orders))",
            "Returned": "VAR one = 1 RETURN [Bought] * one",
        }
        path = self.root / "counts.bim"
        path.write_text(json.dumps({
            "name": "counts", "compatibilityLevel": 1600, "model": {"tables": [
                {"name": "Sales", "columns": [
                    {"name": "Net", "dataType": "decimal", "sourceColumn": "Net"},
                ], "measures": [
                    {"name": name, "expression": text} for name, text in formulas.items()
                ]},
                {"name": "Orders", "columns": []}, {"name": "Order Lines", "columns": []},
            ]},
        }))
        self.oparel.graph.import_catalog("counts", CatalogResult(
            connector="powerbi", source_type="powerbi", catalog="Counts", dialect="dax",
            objects=tuple(
                CatalogObject("model", name, "table", tuple(
                    CatalogField(name=field, position=1, data_type="decimal", nullable=True)
                    for field in fields
                ), None, ())
                for name, fields in (("Sales", ("Net",)), ("Orders", ("Id",)))
            ), relationships=(),
        ))
        self.oparel.semantic.connect(path, graph="counts")
        net, orders = "Counts.model.Sales.Net", "Counts.model.Orders"
        found = {
            item.column.name: {source.reference for source in item.sources}
            for item in self.oparel.lineage.columns(
                "Counts.model.Sales", graphs=("counts",)).statements
        }
        self.assertEqual(found, {
            "Bought": {orders}, "Quoted": {"Order Lines"}, "Here": {"Counts.model.Sales"},
            "Missing": {"Gone"}, "Deeper": {"Gone"}, "Kept": {orders}, "Ratio": {net, orders},
            "Mean": {net}, "Returned": {"Counts.model.Sales.Bought"},
            "Whole": {orders}, "Freed": {net, "Counts.model.Sales.Bought"},
            "All": {net}, "Nested": {net, orders}, "Asked": {net},
            "Each": {net, orders, "Counts.model.Sales.Bought"},
        })

    def test_a_measure_that_reads_nothing_is_explained_by_its_formula(self) -> None:
        path = self.root / "fixed.bim"
        path.write_text(json.dumps({
            "name": "fixed", "compatibilityLevel": 1600, "model": {"tables": [{
                "name": "Sales", "columns": [], "measures": [{"name": "Goal", "expression": "1"}],
            }]},
        }))
        self.oparel.semantic.connect(path, graph="bi")
        self.assertEqual(self._hops("Goal"), set())
        said, = self.oparel.lineage.columns("Goal", graphs=("bi",)).statements
        self.assertEqual((said.sources, said.rule), ((), "1"))

    def test_an_input_that_the_model_does_not_have_stays_visible(self) -> None:
        self.assertEqual({item[0] for item in self._hops("Lost")}, {"Gone.Amount"})

    def test_a_short_name_of_several_columns_is_not_guessed(self) -> None:
        with self.assertRaises(LineageFailure) as caught:
            self._hops("Amount")
        self.assertGreater(len(caught.exception.details["candidates"]), 1)


    def test_a_field_that_only_the_layer_computes_is_a_step_of_its_own(self) -> None:
        self._layer("""cubes:
  - name: sales
    sql_table: mart.Sales
    dimensions:
      - {name: net_double, sql: "{CUBE}.Net * 2", type: number}
    measures:
      - {name: doubled, sql: "{sales.net_double}", type: sum}
""")
        hops = self._hops("sales.doubled")
        computed = "DW.mart.Sales.[Computed] net_double"
        self.assertIn(("DW.mart.Sales.Net", computed, "{CUBE}.Net * 2"), hops)
        self.assertIn(computed, {source for source, _target, _rule in hops})
        ends = {source for source, _target, _rule in hops} - {target for _s, target, _r in hops}
        self.assertEqual(ends, {"DW.raw.Orders.Amount", "DW.raw.Orders.Tax"})
        down = {target for _source, target, _rule in self._hops("mart.Sales.Net", "down")}
        self.assertIn("DW.mart.Sales.sales.doubled", down)

    def test_a_measure_named_like_a_column_leaves_the_column_alone(self) -> None:
        before = self._hops("DW.mart.Sales.Net")
        path = self.root / "same.bim"
        path.write_text(json.dumps({"name": "same", "compatibilityLevel": 1600, "model": {
            "tables": [{
                "name": "Sales",
                "columns": [{"name": "Amount", "dataType": "decimal", "sourceColumn": "Amount"}],
                "partitions": [{"name": "all", "source": {
                    "type": "query", "query": "select * from mart.Sales"}}],
                "measures": [{"name": "Net", "expression": "SUM(Sales[Amount])"}],
            }],
        }}))
        self.oparel.semantic.connect(path, graph="dw")
        self.assertTrue(before)
        self.assertEqual(self._hops("DW.mart.Sales.Net"), before)
        self.assertIn(
            ("DW.mart.Sales.Amount", "DW.mart.Sales.[Measure] Net", "SUM(Sales[Amount])"),
            self._hops("DW.mart.Sales.[Measure] Net"),
        )

    def test_two_imports_of_one_measure_both_count(self) -> None:
        path = self.root / "another.bim"
        path.write_text(json.dumps({
            "name": "another", "compatibilityLevel": 1600, "model": {"tables": [{
                "name": "Sales",
                "columns": [{"name": "Net", "dataType": "decimal", "sourceColumn": "Net"}],
                "measures": [{"name": "Share", "expression": "SUM(Sales[Net])"}],
            }]},
        }))
        self.oparel.semantic.connect(path, graph="bi")
        share = "Report.model.Sales.[Measure] Share"
        self.assertEqual(self._hops(share), {
            ("Report.model.Sales.Net", share, SHARE), ("Report.model.Sales.Amount", share, SHARE),
            ("Report.model.Sales.Net", share, "SUM(Sales[Net])"),
        })
        self.assertIn(
            share, {target for _s, target, _r in self._hops("Report.model.Sales.Amount", "down")})

        command = ("trace", share, "--graph", "dw", "--graph", "bi", "--format")

        def compact() -> tuple[object, dict[str, dict]]:
            answer = json.loads(self._run(*command, "json")[1])
            return answer["nodes"][share].get("rule"), {
                item["from"]: item for item in answer["edges"] if item["to"] == share
            }

        rule, edges = compact()
        self.assertIsNone(rule)
        self.assertEqual(edges["Report.model.Sales.Net"]["rules"], ["SUM(Sales[Net])", SHARE])
        self.assertEqual(edges["Report.model.Sales.Amount"]["rule"], SHARE)
        for text in ("= SUM(Sales[Net])", f"= {SHARE}"):
            self.assertIn(text, self._run(*command, "pretty")[1])

    def test_a_source_that_a_person_adds_to_a_measure_counts(self) -> None:
        self.oparel.lineage.connect("DW.raw.Orders.Tax", "Report.model.Sales.[Measure] Share")
        self.assertEqual(
            {item[0] for item in self._hops("Share")},
            {"DW.raw.Orders.Tax", "Report.model.Sales.Net", "Report.model.Sales.Amount"},
        )


METRIC = "DW.mart.Sales.sales.net_sales"


class MeasureInAReportTests(ColumnPathFixture):
    """A person states which report shows a measure that only the semantic layer has."""

    def setUp(self) -> None:
        super().setUp()
        self._layer(
            "name: sales\n"
            "tables:\n"
            "  - name: sales\n"
            "    base_table: {database: DW, schema: mart, table: Sales}\n"
            "    facts:\n"
            "      - {name: net, expr: Net, data_type: number}\n"
            "    metrics:\n"
            "      - {name: net_sales, expr: SUM(net)}\n"
        )

    def _ends(self, reference: str, direction: str) -> list[str]:
        trace = self.oparel.lineage.trace(
            reference, lineages=self.oparel.lineage.list(), graphs=("dw", "bi"),
            direction=direction,
        )
        return [item.reference for item in (trace.origins or trace.impacts)]

    def test_a_measure_feeds_a_column_of_a_report(self) -> None:
        self.oparel.lineage.connect(METRIC, "Report.model.Sales.Net")
        origins = ["DW.raw.Orders.Amount", "DW.raw.Orders.Tax"]
        self.assertEqual(self._ends("Report.model.Sales.Net", "up"), origins)
        self.assertEqual(self._ends("net_sales", "up"), origins)
        self.assertIn(
            (METRIC, "Report.model.Sales.Net", None), self._hops("raw.Orders.Tax", "down"),
        )

    def test_a_measure_feeds_a_report_that_no_graph_has(self) -> None:
        with self.assertRaises(LineageFailure) as caught:
            self.oparel.lineage.connect(METRIC, "Dashboard", allow_unknown=True)
        self.assertIn("is a measure. Name the column of Dashboard", str(caught.exception))
        figure = "Dashboard.Net sales"
        self.oparel.lineage.connect(METRIC, figure, allow_unknown=True)
        origins = ["DW.raw.Orders.Amount", "DW.raw.Orders.Tax"]
        self.assertEqual(self._ends(figure, "up"), origins)
        self.assertEqual(self._ends("net_sales", "up"), origins)
        self.assertEqual(self._ends("net_sales", "down"), [figure])
        again = self.oparel.lineage.connect(METRIC, figure)
        self.assertEqual(again.edits[0].action, "unchanged")
        undone = self.oparel.lineage.disconnect(METRIC, figure)
        self.assertEqual(undone.edits[0].action, "disconnected")
        self.assertEqual(self.oparel.lineage.edits(), ())

    def test_a_connection_saved_as_an_unknown_name_finds_the_measure(self) -> None:
        # Up to 0.1.0, `--allow-unknown` stored the measure as a name from outside. Every later
        # trace then found two nodes of this name and failed.
        runtime = OparelRuntime(self.root / ".oparel")
        document, job = add_manual_job(
            create_manual_lineage("manual"), kind="script", name="by hand",
            qualified_name="by hand", language="by hand", source_reference="oparel:manual",
            description="Connections that a person stated.",
        )
        document, _ = add_manual_hop(
            document, job_reference=job.id, source=METRIC, target="Dashboard",
            operation="insert", role="business_data", evidence_reference="oparel:manual",
            reason="Shown there.",
        )
        runtime.lineage_store().save(document)
        origins = ["DW.raw.Orders.Amount", "DW.raw.Orders.Tax"]
        self.assertEqual(self._ends("net_sales", "up"), origins)
        self.assertEqual(self._ends("Dashboard", "up"), origins)

    def test_the_browser_draws_the_report_behind_the_table_of_the_measure(self) -> None:
        self.oparel.lineage.connect(METRIC, "Dashboard.Net sales", allow_unknown=True)
        backend = OparelUIBackend(
            UIConfig(graph="dw", lineages=self.oparel.lineage.list()),
            runtime=OparelRuntime(self.root / ".oparel"),
        )
        flows = backend.read("/api/lineage/flows")
        labels = {node["id"]: node["reference"] for node in flows["nodes"]}
        self.assertIn(
            ("DW.mart.Sales", "Dashboard"),
            {(labels[edge["source"]], labels[edge["target"]]) for edge in flows["edges"]},
        )
        self.assertNotIn(METRIC, labels.values())

    def test_the_formula_of_a_measure_is_changed_in_its_model(self) -> None:
        with self.assertRaises(LineageFailure) as caught:
            self.oparel.lineage.disconnect("DW.mart.Sales.Net", METRIC)
        self.assertIn("semantic model", str(caught.exception))
        edit = self.oparel.lineage.connect("DW.mart.Sales.Net", METRIC)
        self.assertEqual(edit.edits[0].action, "unchanged")

    def test_a_measure_is_no_column_of_the_same_name(self) -> None:
        edit = self.oparel.lineage.connect("mart.Sales", "Report.model.Sales", same_columns=True)
        self.assertEqual(set(edit.edits[0].columns), {"Net", "Amount"})


class StatementTests(ColumnPathFixture):
    def test_a_named_column_no_longer_widens_to_the_whole_table(self) -> None:
        self.oparel.lineage.connect("DW.mart.Sales", "Report.model.Sales", overlay="refresh")
        self.assertIn("DW.mart.Sales", {item[0] for item in self._hops("Report.model.Sales.Net")})
        self.oparel.lineage.connect("DW.mart.Sales.Net", "Report.model.Sales.Net")
        sources = {item[0] for item in self._hops("Report.model.Sales.Net")}
        self.assertIn("DW.mart.Sales.Net", sources)
        self.assertNotIn("DW.mart.Sales", sources)
        self.assertIn(
            "DW.mart.Sales", {item[0] for item in self._hops("Report.model.Sales.Amount")})

    def test_a_source_column_that_nobody_named_keeps_its_warning(self) -> None:
        connect = self.oparel.lineage.connect

        def open_for(column: str) -> bool:
            trace = self.oparel.lineage.trace(
                f"DW.mart.Sales.{column}", lineages=self.oparel.lineage.list(),
                graphs=("dw", "bi"), direction="down",
            )
            return any("without saying which column" in item for item in trace.warnings)

        connect("DW.mart.Sales", "Report.model.Sales", overlay="refresh")
        self.assertTrue(open_for("Net") and open_for("Amount"))
        connect("DW.mart.Sales.Net", "Report.model.Sales.Net")
        self.assertFalse(open_for("Net"))
        self.assertTrue(open_for("Amount"))  # `Amount` of the report may still come from it
        connect("DW.raw.Orders.Amount", "Report.model.Sales.Amount")
        self.assertFalse(open_for("Amount"))

    def test_an_explained_column_does_not_fall_back_to_another_explained_pair(self) -> None:
        connect = self.oparel.lineage.connect
        connect("DW.mart.Sales", "Report.model.Sales", overlay="refresh")
        connect("DW.mart.Sales.Net", "Report.model.Sales.Net")
        amount = "Report.model.Sales.Amount"
        self.assertIn("DW.mart.Sales", {item[0] for item in self._hops(amount)})
        connect("DW.raw.Orders.Amount", amount)
        self.assertEqual({item[0] for item in self._hops(amount)}, {"DW.raw.Orders.Amount"})

    def test_a_statement_says_how_and_where(self) -> None:
        lineage = self.oparel.lineage
        lineage.connect(
            "raw.Orders.Tax", "mart.Sales.Loaded", via="Nightly", note="coalesce(Tax, 0)",
            transform="expression", code="jobs/load.py:12-14",
        )
        self.assertIn(
            ("DW.raw.Orders.Tax", "DW.mart.Sales.Loaded", "coalesce(Tax, 0)"),
            self._hops("mart.Sales.Loaded"),
        )
        found = lineage.columns("mart.Sales.Loaded", graphs=("dw",), lineages=lineage.list())
        said = next(item for item in found.statements if item.by_hand)
        self.assertEqual(
            (said.how, said.rule, said.via, said.code, said.state),
            ("expression", "coalesce(Tax, 0)", "Nightly", "jobs/load.py:12-14", "validated"),
        )
        again = lineage.connect("raw.Orders.Tax", "mart.Sales.Loaded", code="jobs/load.py:20")
        self.assertEqual(again.edits[0].action, "updated")
        said, = (item for item in lineage.columns("mart.Sales.Loaded").statements if item.by_hand)
        self.assertEqual(said.code, "jobs/load.py:20")
        with self.assertRaises(LineageFailure):
            lineage.connect("raw.Orders.Tax", "mart.Sales.Net", transform="magic")

    def test_two_sources_keep_how_each_of_them_is_used(self) -> None:
        lineage = self.oparel.lineage
        lineage.connect("raw.Orders.Tax", "mart.Sales.Loaded", transform="copy")
        lineage.connect("stage.Sales.Amount", "mart.Sales.Loaded", transform="expression")
        found = lineage.columns("mart.Sales.Loaded", graphs=("dw",), lineages=lineage.list())
        self.assertEqual(
            {(row[0], row[4]) for row in found.rows()},
            {(item.source, item.transform) for item in lineage.edits()},
        )

    def test_a_whole_table_can_be_the_source_of_one_column(self) -> None:
        lineage, amount = self.oparel.lineage, "Report.model.Sales.Amount"
        lineage.connect("DW.raw.Orders", amount, note="Number of orders", draft=True)
        found = lineage.columns(amount, graphs=("dw", "bi"), lineages=lineage.list())
        self.assertEqual(found.open, ())
        [row] = found.rows()
        self.assertEqual((row[0], row[1], row[3]), ("DW.raw.Orders", amount, "Number of orders"))
        network = build_network(
            tuple(OparelRuntime(self.root / ".oparel").lineage_store().load(name)
                  for name in lineage.list()),
            tuple(OparelRuntime(self.root / ".oparel").graph_store().load(name)
                  for name in ("dw", "bi")), DEFAULT_LINEAGE_STATES,
        )
        [edge] = browser_column_paths(network, "bi::object:Report/model/Sales")["edges"]
        self.assertEqual((edge["whole"], edge["rule"]), (False, "Number of orders"))

    def test_what_a_person_says_about_analyzed_code_stays_theirs(self) -> None:
        lineage = self.oparel.lineage
        lineage.connect(
            "DW.stage.Sales.Tax", "DW.mart.Sales.Amount", via="DW.etl.Load", transform="copy",
            code="etl.Load.sql:3", draft=True,
        )
        found = lineage.columns("mart.Sales.Amount", graphs=("dw",), lineages=lineage.list())
        self.assertEqual(
            {(item.by_hand, tuple(source.reference for source in item.sources))
             for item in found.statements},
            {(False, ("DW.stage.Sales.Amount",)), (True, ("DW.stage.Sales.Tax",))},
        )
        self.assertEqual([row[0] for row in found.rows()], ["DW.stage.Sales.Tax"])

    def test_two_columns_of_one_table_keep_how_each_of_them_is_used(self) -> None:
        lineage = self.oparel.lineage
        tax, amount = "DW.raw.Orders.Tax", "DW.raw.Orders.Amount"

        def stored() -> dict[str, str | None]:
            found = lineage.columns("mart.Sales.Loaded", graphs=("dw",), lineages=lineage.list())
            shown = {row[0]: row[4] for row in found.rows()}
            self.assertEqual(shown, {item.source: item.transform for item in lineage.edits()})
            return shown

        lineage.connect(tax, "mart.Sales.Loaded", transform="copy")
        lineage.connect(amount, "mart.Sales.Loaded", transform="expression")
        self.assertEqual(stored(), {tax: "copy", amount: "expression"})
        again = lineage.connect(amount, "mart.Sales.Loaded", transform="copy")
        self.assertEqual(again.edits[0].action, "updated")
        self.assertEqual(stored(), {tax: "copy", amount: "copy"})
        lineage.connect(tax, "mart.Sales.Loaded", transform="expression")
        self.assertEqual(stored(), {tax: "expression", amount: "copy"})
        lineage.disconnect(tax, "mart.Sales.Loaded")
        self.assertEqual(stored(), {amount: "copy"})

    def test_edits_are_listed_for_one_table_and_for_open_ones(self) -> None:
        lineage = self.oparel.lineage
        lineage.connect("DW.mart.Sales.Net", "Report.model.Sales.Net", draft=True)
        lineage.connect("raw.Orders.Tax", "mart.Sales.Loaded")
        self.assertEqual(len(lineage.edits()), 2)
        self.assertEqual(len(lineage.edits("Report.model.Sales")), 1)
        self.assertEqual(len(lineage.edits("mart.Sales", draft_only=True)), 1)


class ColumnsCommandTests(ColumnPathFixture):
    def test_all_columns_of_a_table_with_what_is_missing(self) -> None:
        self.oparel.lineage.connect("mart.Sales.Net", "Report.model.Sales.Net", draft=True)
        code, text = self._run("columns", "Report.model.Sales", "--format", "json")
        self.assertEqual(code, 0, text)
        payload = json.loads(text)
        self.assertEqual(payload["columns"], 5)  # with two measures that the graph does not list
        self.assertEqual(payload["open"], ["Amount"])
        by_name = {item["column"]: item for item in payload["mapping"]}
        self.assertEqual(by_name["Net"]["state"], "draft")
        self.assertEqual(by_name["Net"]["from"], ["DW.mart.Sales.Net"])
        self.assertEqual(by_name["Share"]["rule"], SHARE)
        self.assertEqual(
            payload["used_by"]["Net"], ["Report.model.Sales.[Measure] Share"])
        for form in ("text", "pretty"):
            code, text = self._run("columns", "Report.model.Sales", "--format", form)
            self.assertEqual(code, 0, text)
            self.assertIn("Amount", text)

    def test_a_value_that_no_column_feeds_is_not_open(self) -> None:
        found = self.oparel.lineage.columns("mart.Sales")
        self.assertNotIn("Loaded", [item.name for item in found.open])
        said, = (item for item in found.statements if item.column.name == "Loaded")
        self.assertEqual((said.sources, said.how), ((), "expression"))
        self.assertTrue(said.code and said.code.endswith(":4"), said.code)
        self.assertNotIn("from", said.to_dict())
        self.assertEqual(self._hops("mart.Sales.Loaded"), set())
        for form, text in (("text", "Loaded <- no column  = computed"), ("pretty", "no column")):
            with self.subTest(form=form):
                self.assertIn(text, self._run("columns", "mart.Sales", "--format", form)[1])

    def test_an_open_column_names_the_tables_that_may_fill_it(self) -> None:
        connect, columns = self.oparel.lineage.connect, self.oparel.lineage.columns
        connect("DW.mart.Sales", "Report.model.Sales", overlay="refresh")
        connect("DW.mart.Sales.Net", "Report.model.Sales.Net")
        found = columns("Report.model.Sales", graphs=("dw", "bi")).to_dict()
        self.assertEqual((found["open"], found["open_from"]), (["Amount"], ["DW.mart.Sales"]))

    def test_the_columns_are_listed_before_there_is_any_lineage(self) -> None:
        store = OparelRuntime(self.root / ".oparel").lineage_store()
        for name in store.list():
            rmtree(store.path(name).parent)
        for options in ({}, {"graphs": ("bi",)}):
            with self.subTest(options=options):
                found = self.oparel.lineage.columns("Report.model.Sales", **options)
                self.assertEqual([item.name for item in found.open], ["Net", "Amount"])
                self.assertIn(SHARE, {item.rule for item in found.statements})
        code, text = self._run("columns", "Report.model.Sales")
        self.assertEqual(code, 0, text)
        self.assertIn("Net <- ?  (nothing known)", text)
        with self.assertRaises(LineageFailure):
            self.oparel.lineage.trace("Report.model.Sales.Net", lineages=(), graphs=("bi",))

    def test_the_list_is_confirmed_by_reading_it_back(self) -> None:
        self.oparel.lineage.connect(
            "mart.Sales.Net", "Report.model.Sales.Net", draft=True, note="round(Net, 2)",
            transform="expression", code="load.py:3",
        )
        code, table = self._run("columns", "Report.model.Sales", "--format", "csv")
        self.assertEqual(code, 0, table)
        self.assertEqual(self._run("connect", "--file", "-", stdin=table)[0], 0)
        self.assertEqual(self.oparel.lineage.edits("Report.model.Sales", draft_only=True), ())
        said = self.oparel.lineage.columns("Report.model.Sales.Net").statements[0]
        self.assertEqual(
            (said.rule, said.how, said.code), ("round(Net, 2)", "expression", "load.py:3"))
        self.assertIn(
            "Nothing to change", self._run("connect", "--file", "-", stdin=table)[1])


class BrowserRouteTests(ColumnPathFixture):
    def setUp(self) -> None:
        super().setUp()
        self._report()
        self.oparel.workspace.create("shop")
        for name in ("dw", "bi"):
            self.oparel.workspace.define_system("shop", name, graphs=(name,))

    def _serve(self, *, editable: bool = True) -> None:
        folder = chdir(self.root)
        folder.__enter__()
        self.addCleanup(folder.__exit__, None, None, None)
        server = _Server(("127.0.0.1", 0), OparelUIBackend(
            UIConfig(workspace="shop", lineages=self.oparel.lineage.list(), editable=editable),
        ), "token")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.base = f"http://127.0.0.1:{server.server_port}"

    def _ask(self, path: str, body: dict[str, object] | None = None) -> dict:
        data = None if body is None else json.dumps(body).encode()
        headers = {"X-Oparel-Token": "token", "Content-Type": "application/json"}
        with urlopen(Request(self.base + path, data=data, headers=headers), timeout=10) as answer:
            return json.loads(answer.read())

    def _paths(self, table: str) -> dict:
        return self._ask(f"/api/lineage/columns?table={quote(table)}")

    def test_the_paths_of_a_table_run_both_ways(self) -> None:
        self._serve()
        paths = self._paths(MART)
        ends = {(paths["nodes"][edge["source"]]["reference"],
                 paths["nodes"][edge["target"]]["reference"]) for edge in paths["edges"]}
        self.assertIn(("DW.raw.Orders.Tax", "DW.stage.Sales.Tax"), ends)
        self.assertIn(("Report.model.Sales.Net", "Report.model.Sales.[Measure] Share"), ends)
        share = next(item for item in paths["nodes"].values() if item["kind"] == "measure")
        self.assertEqual(share["table"], "bi::object:Report/model/Sales")
        self.assertEqual(self._paths("dw::object:none")["nodes"], {})
        stamp, = paths["sourceless"]  # `Loaded` is filled, but by no column
        self.assertEqual(paths["nodes"][stamp["target"]]["reference"], "DW.mart.Sales.Loaded")
        self.assertNotIn(stamp["id"], {edge["id"] for edge in paths["edges"]})

    def test_a_path_that_goes_on_is_not_shown_as_its_start(self) -> None:
        def widened(document: LineageDocument, *graphs: GraphDocument) -> dict[str, list[str]]:
            network = build_network((document,), graphs, DEFAULT_LINEAGE_STATES)
            found = {}
            for table in ("mart/vSales", "mart/Sales", "raw/Orders"):
                paths = browser_column_paths(network, f"dw::object:DW/{table}")
                found |= {
                    network.nodes[key].value.reference: names
                    for key, names in paths["widened"].items()
                }
            return found

        self.assertEqual(widened(self._document(), self.graph), {})
        vague = widened(self._document(load=None), self.graph)
        self.assertEqual(vague["DW.mart.Sales.Net"], [])  # filled, but nobody knows from where
        self.assertNotIn("DW.raw.Orders.Tax", vague)
        copy = self._graph("copy")
        copy = replace(copy, edges=(), nodes=tuple(
            node for node in copy.nodes if node.id.endswith("DW/mart/Sales")
        ))
        view = self._apply(self._document(), "mart.vSales (view)", _analysis(columns=VIEW_FLOWS))
        self.assertEqual(
            widened(view, self.graph, copy)["DW.mart.vSales.Result"], ["mart.Sales"])

    def test_a_term_of_a_layer_names_its_measure_as_the_paths_do(self) -> None:
        self._layer("""cubes:
  - name: sales
    sql_table: mart.Sales
    measures:
      - {name: doubled, title: Twice, sql: "{CUBE}.Net * 2", type: sum}
""")
        self._serve()
        terms = {
            term["name"]: term["measure"]
            for layer in self._ask("/api/semantic/layers")["layers"] for term in layer["terms"]
        }
        self.assertEqual(
            (terms["Twice"], terms["Share"]),
            ({"name": "sales.doubled", "object_id": "object:DW/mart/Sales"},
             {"name": "Share", "object_id": "object:Report/model/Sales"}),
        )
        named = {(node["table"], node["column"]) for node in self._paths(MART)["nodes"].values()}
        self.assertIn((MART, "sales.doubled"), named)

    def test_a_shortened_answer_says_so_and_shows_both_ways(self) -> None:
        self._report()
        self._serve()
        self.assertFalse(self._paths(MART)["truncated"])
        with patch("oparel.ui.payloads.lineage_columns._LIMIT", 2):
            paths = self._paths(MART)
        self.assertTrue(paths["truncated"])
        own = {item for item, node in paths["nodes"].items() if node["table"] == MART}
        self.assertTrue(any(edge["target"] in own for edge in paths["edges"]))
        self.assertTrue(any(edge["source"] in own for edge in paths["edges"]))

    def test_the_formula_is_read_from_the_code_while_it_is_unchanged(self) -> None:
        self._serve()

        def rule() -> str | None:
            paths = self._paths(MART)
            return next(edge["rule"] for edge in paths["edges"]
                        if paths["nodes"][edge["target"]]["reference"] == "DW.mart.Sales.Net")

        self.assertIn("s.Amount - s.Tax", rule() or "")

    def test_a_person_confirms_and_removes_a_source(self) -> None:
        self.oparel.lineage.connect("raw.Orders.Tax", "mart.Sales.Loaded", draft=True)
        self._serve()

        def said() -> list[dict]:
            paths = self._paths(MART)
            return [edge for edge in paths["edges"] if edge["by_hand"]
                    and paths["nodes"][edge["target"]]["reference"] == "DW.mart.Sales.Loaded"]

        self.assertEqual([edge["state"] for edge in said()], ["draft"])
        answer = {"table": MART, "edges": [edge["id"] for edge in said()]}
        self._ask("/api/lineage/column", {**answer, "decision": "validate"})
        self.assertEqual([edge["state"] for edge in said()], ["validated"])
        answer["edges"] = [edge["id"] for edge in said()]
        self._ask("/api/lineage/column", {**answer, "decision": "reject"})
        self.assertEqual(said(), [])
        with self.assertRaises(HTTPError) as raised:
            self._ask("/api/lineage/column", {**answer, "decision": "validate"})
        self.assertEqual(raised.exception.code, 409)
        raised.exception.close()

    def test_what_an_analyzer_found_can_be_taken_out_and_put_back(self) -> None:
        self._serve()

        def sources() -> set[str]:
            paths = self._paths(MART)
            nodes = paths["nodes"]
            return {nodes[edge["source"]]["reference"] for edge in paths["edges"]
                    if nodes[edge["target"]]["reference"] == "DW.mart.Sales.Net"}

        paths = self._paths(MART)
        edge = next(item for item in paths["edges"]
                    if paths["nodes"][item["source"]]["reference"] == "DW.stage.Sales.Tax")
        self._ask("/api/lineage/column",
                  {"table": MART, "edges": [edge["id"]], "decision": "reject"})
        self.assertEqual(sources(), {"DW.stage.Sales.Amount"})
        ends = {"source": edge["source"], "target": edge["target"]}
        self._ask("/api/lineage/connect", {"table": MART, **ends})
        self.assertEqual(sources(), {"DW.stage.Sales.Amount", "DW.stage.Sales.Tax"})
        for wrong in ("graph:dw:object:DW/stage/Sales", "nothing"):
            with self.subTest(source=wrong), self.assertRaises(HTTPError) as raised:
                self._ask("/api/lineage/connect", {"table": MART, **ends, "source": wrong})
            self.assertEqual(raised.exception.code, 400)
            raised.exception.close()

    def test_an_answer_needs_edit_mode(self) -> None:
        self._serve(editable=False)
        edge = self._paths(MART)["edges"][0]
        for route, body in (
            ("column", {"edges": [edge["id"]], "decision": "validate"}),
            ("connect", {"source": edge["source"], "target": edge["target"]}),
        ):
            with self.subTest(route=route), self.assertRaises(HTTPError) as raised:
                self._ask(f"/api/lineage/{route}", {"table": MART, **body})
            self.assertEqual(raised.exception.code, 403)
            raised.exception.close()


class FirstConnectionTests(ColumnPathFixture):
    def test_a_first_connection_needs_no_analyzed_lineage(self) -> None:
        store = OparelRuntime(self.root / ".oparel").lineage_store()
        store.path("dw").unlink()
        with chdir(self.root):
            backend = OparelUIBackend(UIConfig(graph="dw", editable=True))
            answer = backend.mutate("/api/lineage/connect", {
                "table": MART, "source": "graph:dw:field:DW/stage/Sales/Tax",
                "target": "graph:dw:field:DW/mart/Sales/Net",
            })
        self.assertEqual([edge["state"] for edge in answer["edges"]], ["validated"])
