"""Lineage corrected by hand: connect, disconnect, and what happens on a new analysis."""

from __future__ import annotations

import io
import json
from contextlib import chdir, redirect_stderr, redirect_stdout
from dataclasses import replace
from unittest.mock import patch

from test_column_lineage import LOAD_FLOWS, ColumnLineageFixture, _analysis, _named

from oparel.cli import main
from oparel.lineage.contracts import LineageDocument, LineageFailure
from oparel.lineage.edits import LineageConnection
from oparel.runtime import OparelRuntime
from oparel.sdk import Oparel
from oparel.ui.payloads.lineage_flows import LineageFlowModel


class LineageEditTests(ColumnLineageFixture):
    def setUp(self) -> None:
        super().setUp()
        self.oparel = Oparel(self.root / ".oparel")
        self.store = OparelRuntime(self.root / ".oparel").lineage_store()
        self.store.save(self._document())

    def _sources(self, reference: str) -> list[tuple[str, str | None]]:
        trace = self.oparel.lineage.upstream(
            reference, lineages=self.oparel.lineage.list(), graphs=("dw",), max_hops=1,
        )
        return [
            (hop.source.reference, hop.via_definition) for hop in trace.hops
            if hop.relation != "field_of"
        ]

    def _all_sources(self, reference: str) -> set[str]:
        trace = self.oparel.lineage.upstream(
            reference, lineages=self.oparel.lineage.list(), graphs=("dw",),
        )
        return {hop.source.reference for hop in trace.hops}

    def _failure(self, *args: str, **options: object) -> str:
        action = self.oparel.lineage.disconnect if options.pop("cut", False) else (
            self.oparel.lineage.connect
        )
        with self.assertRaises(LineageFailure) as caught:
            action(*args, **options)
        return str(caught.exception)

    def _run(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with chdir(self.root), redirect_stdout(out), redirect_stderr(out):
            code = main(["lineage", *args])
        return code, out.getvalue()

    def test_a_removed_column_source_leaves_the_others(self) -> None:
        result = self.oparel.lineage.disconnect(
            "stage.Sales.Tax", "mart.Sales.Net", note="Not used any more.",
        )
        self.assertEqual([item.action for item in result.edits], ["disconnected"])
        self.assertEqual(
            self._sources("mart.Sales.Net"), [("DW.stage.Sales.Amount", "DW.etl.Load")],
        )
        self.assertEqual(self._sources("mart.Sales"), [("DW.stage.Sales", "DW.etl.Load")])
        down = self.oparel.lineage.trace(
            "stage.Sales.Tax", lineages=self.oparel.lineage.list(), graphs=("dw",),
            direction="down",
        )
        self.assertEqual(down.downstream, ())

    def test_a_removal_outlives_a_new_analysis(self) -> None:
        self.oparel.lineage.disconnect("stage.Sales.Tax", "mart.Sales.Net")
        self.store.save(self._document())
        self.assertEqual(len(self._sources("mart.Sales.Net")), 1)

    def test_a_removed_table_takes_its_columns_along(self) -> None:
        self.oparel.lineage.disconnect("stage.Sales", "mart.Sales")
        for reference in ("mart.Sales", "mart.Sales.Net", "mart.Sales.Orders"):
            self.assertEqual(self._sources(reference), [], reference)

    def test_one_column_comes_back_after_its_table_was_taken_out(self) -> None:
        lineage = self.oparel.lineage
        lineage.disconnect("stage.Sales", "mart.Sales")
        edit = lineage.connect("stage.Sales.Tax", "mart.Sales.Net").edits[0]
        self.assertEqual(edit.action, "connected")
        self.assertEqual(self._sources("mart.Sales.Net"), [("DW.stage.Sales.Tax", "by hand")])
        self.assertEqual(self._sources("mart.Sales.Amount"), [])
        again = lineage.connect("stage.Sales.Tax", "mart.Sales.Net")
        self.assertEqual((again.edits[0].action, again.documents), ("unchanged", ()))
        lineage.disconnect("stage.Sales.Tax", "mart.Sales.Net")
        self.assertEqual(self._sources("mart.Sales.Net"), [])

    def test_connecting_two_tables_brings_all_their_columns_back(self) -> None:
        lineage = self.oparel.lineage
        before = self._sources("mart.Sales.Net")
        for same_columns in (False, True):
            with self.subTest(same_columns=same_columns):
                lineage.disconnect("stage.Sales", "mart.Sales")
                edit = lineage.connect(
                    "stage.Sales", "mart.Sales", same_columns=same_columns,
                ).edits[0]
                self.assertEqual(edit.action, "restored")
                self.assertEqual(self._sources("mart.Sales.Net"), before)
                self.assertEqual(lineage.edits(), ())

    def test_a_view_is_cut_from_its_table(self) -> None:
        self.oparel.lineage.disconnect("mart.Sales", "mart.vSales")
        self.assertEqual(self._sources("mart.vSales.Result"), [])
        self.assertNotIn("DW.mart.Sales", self._all_sources("mart.vSales"))

    def test_one_column_is_cut_from_a_write_without_columns(self) -> None:
        """The trace showed the whole table here, so that is what a person can take out."""
        self.store.save(self._document(load=None))
        self.assertIn("DW.stage.Sales", self._all_sources("mart.Sales.Net"))
        self.oparel.lineage.disconnect("stage.Sales", "mart.Sales.Net")
        self.assertEqual(self._all_sources("mart.Sales.Net"), set())
        self.assertIn("DW.stage.Sales", self._all_sources("mart.Sales.Amount"))

    def test_one_column_is_cut_from_a_view_without_columns(self) -> None:
        """The trace leads through the code of the view, so the cut has to reach behind it."""
        self.store.save(self._apply(
            self._document(view=None), "mart.vSales (view)", _analysis(observations=[
                _named("mart.Sales", 2, operation="read"),
            ]),
        ))
        self.assertIn("DW.mart.Sales", self._all_sources("mart.vSales.Result"))
        self.oparel.lineage.connect("raw.Orders", "mart.vSales")
        self.oparel.lineage.disconnect("mart.Sales", "mart.vSales.Result")
        self.assertEqual(self._all_sources("mart.vSales.Result"), {"DW.raw.Orders"})
        self.assertIn("DW.mart.Sales", self._all_sources("mart.vSales"))
        self.oparel.lineage.connect("mart.Sales", "mart.vSales.Result")
        self.assertIn("DW.stage.Sales", self._all_sources("mart.vSales.Result"))

    def test_connect_and_disconnect_undo_each_other(self) -> None:
        lineage = self.oparel.lineage
        before = self._sources("mart.Sales.Net")
        lineage.disconnect("stage.Sales.Tax", "mart.Sales.Net")
        self.assertEqual(
            lineage.connect("stage.Sales.Tax", "mart.Sales.Net").edits[0].action, "restored",
        )
        self.assertEqual(self._sources("mart.Sales.Net"), before)
        lineage.connect("raw.Orders.Tax", "mart.Sales.Net")
        lineage.disconnect("raw.Orders.Tax", "mart.Sales.Net")
        self.assertEqual((self._sources("mart.Sales.Net"), lineage.edits()), (before, ()))
        overlay = lineage.load("manual")
        self.assertEqual((overlay.definitions, overlay.removals), ((), ()))

    def test_a_connection_carries_the_trace_on(self) -> None:
        self.oparel.lineage.connect(
            "raw.Orders.Amount", "mart.vSales.Result", via="Loader", note="Seen in the tool.",
        )
        self.assertIn(("DW.raw.Orders.Amount", "Loader"), self._sources("mart.vSales.Result"))
        self.assertIn(("DW.raw.Orders", "Loader"), self._sources("mart.vSales"))
        record = self.oparel.lineage.edits()[0]
        self.assertEqual(
            (record.kind, record.via, record.note, record.state, record.found),
            ("connection", ("Loader",), "Seen in the tool.", "validated", True),
        )

    def test_code_named_as_via_keeps_its_own_node(self) -> None:
        self.oparel.lineage.connect("raw.Orders.Amount", "mart.Sales.Net", via="DW.etl.Load")
        self.assertEqual(self.oparel.lineage.edits()[0].via, ("DW.etl.Load",))
        trace = self.oparel.lineage.upstream(
            "DW.etl.Load", lineages=self.oparel.lineage.list(), graphs=("dw",),
        )
        self.assertEqual(trace.start.kind, "procedure")

    def test_same_named_columns_of_two_tables(self) -> None:
        edit = self.oparel.lineage.connect(
            "raw.Orders", "mart.Sales", same_columns=True,
        ).edits[0]
        self.assertEqual((edit.columns, edit.columns_left), (
            ("Amount",), ("Net", "Loaded", "Orders"),
        ))
        self.assertIn(("DW.raw.Orders.Amount", "by hand"), self._sources("mart.Sales.Amount"))
        self.assertNotIn("DW.raw.Orders", dict(self._sources("mart.Sales.Net")))
        again = self.oparel.lineage.connect("raw.Orders", "mart.Sales", same_columns=True)
        self.assertEqual((again.edits[0].action, again.documents), ("unchanged", ()))
        self.assertIn("no column of the same name", self._failure(
            "raw.Orders", "mart.vSales", same_columns=True,
        ))

    def test_a_draft_stays_open_for_review(self) -> None:
        self.oparel.lineage.connect("raw.Orders", "mart.Sales", draft=True)
        item = self.oparel.lineage.reviews("manual")[0]
        self.assertEqual(item.state, "draft")
        self.oparel.lineage.decide("manual", item.id, decision="validate", reason="Right.")
        self.assertEqual(self.oparel.lineage.edits()[0].state, "validated")

    def test_a_draft_does_not_borrow_an_earlier_review(self) -> None:
        lineage = self.oparel.lineage
        lineage.connect("raw.Orders.Amount", "mart.Sales.Loaded")
        lineage.connect("raw.Orders.Tax", "mart.Sales.Orders", draft=True, note="Looks alike.")
        self.assertEqual(
            {item.target: (item.state, item.note) for item in lineage.edits()},
            {
                "DW.mart.Sales.Loaded": ("validated", "Connected by hand."),
                "DW.mart.Sales.Orders": ("draft", "Looks alike."),
            },
        )
        [item] = lineage.reviews("manual", states=frozenset({"draft"}))
        lineage.decide("manual", item.id, decision="validate", reason="Right.")
        lineage.connect("raw.Orders.Tax", "mart.Sales.Net", draft=True, note="Looks alike.")
        self.assertEqual(
            sorted(item.state for item in lineage.edits()), ["draft", "validated", "validated"],
        )

    def test_a_person_confirms_a_draft_by_connecting_it(self) -> None:
        lineage = self.oparel.lineage
        lineage.connect("raw.Orders.Tax", "mart.Sales.Orders", draft=True)
        lineage.connect("raw.Orders.Amount", "mart.Sales.Orders", draft=True)
        self.assertEqual(
            lineage.connect("raw.Orders.Tax", "mart.Sales.Orders").edits[0].action, "connected",
        )
        self.assertEqual(
            {item.source: item.state for item in lineage.edits()},
            {"DW.raw.Orders.Amount": "draft", "DW.raw.Orders.Tax": "validated"},
        )
        again = lineage.connect("raw.Orders.Tax", "mart.Sales.Orders", draft=True)
        self.assertEqual((again.edits[0].action, again.documents), ("unchanged", ()))

    def test_every_connection_keeps_its_own_note(self) -> None:
        lineage = self.oparel.lineage
        lineage.connect("raw.Orders", "mart.Sales", note="Whole.")
        lineage.connect("raw.Orders.Amount", "mart.Sales.Loaded")
        lineage.connect("raw.Orders.Tax", "mart.Sales.Orders", note="Second.")
        self.assertEqual(
            {(item.source, item.target): item.note for item in lineage.edits()},
            {
                ("DW.raw.Orders.Amount", "DW.mart.Sales.Loaded"): "Whole.",
                ("DW.raw.Orders.Tax", "DW.mart.Sales.Orders"): "Second.",
            },
        )
        whole = lineage.connect("raw.Orders", "mart.Sales")
        self.assertEqual((whole.edits[0].action, whole.documents), ("unchanged", ()))

    def test_names_are_checked_and_corrected(self) -> None:
        for args, options, message in (
            (("stage.Sales.Txa", "mart.Sales.Net"), {}, "stage.Sales has no column Txa. Did you"),
            (("stage.Sale", "mart.Sales"), {}, "Did you mean"),
            (("stage.Sales.Tax", "mart.Sales"), {}, "Name the column of DW.mart.Sales"),
            (("stage.Sales", "DW.etl.Load"), {}, "is code"),
            (("stage.Sales", "stage.Sales.Tax"), {}, "cannot feed itself"),
            (("raw.Orders.Tax", "mart.Sales.Net"), {"cut": True},
             "It is fed by: DW.stage.Sales.Amount, DW.stage.Sales.Tax."),
            (("stage.Sales", "mart.Sales"), {"overlay": "dw"}, "dw is analyzed lineage"),
        ):
            with self.subTest(message):
                self.assertIn(message, self._failure(*args, **options))
        self.assertEqual(self.oparel.lineage.list(), ("dw",))
        self.oparel.lineage.connect("s3://bucket/orders", "raw.Orders", allow_unknown=True)
        self.assertEqual(self._sources("raw.Orders"), [("s3://bucket/orders", "by hand")])
        self.oparel.lineage.disconnect("s3://bucket/orders", "raw.Orders")
        self.assertEqual(self.oparel.lineage.edits(), ())

    def test_a_list_is_saved_completely_or_not_at_all(self) -> None:
        good = LineageConnection("raw.Orders.Amount", "mart.Sales.Loaded")
        with self.assertRaisesRegex(LineageFailure, "2 of 3 edits cannot be applied"):
            self.oparel.lineage.connect_many((
                good, LineageConnection("raw.X", "mart.Sales"),
                LineageConnection("raw.Orders.Y", "mart.Sales.Net"),
            ))
        self.assertEqual(self.oparel.lineage.edits(), ())
        self.oparel.lineage.connect_many((
            good, LineageConnection("raw.Orders.Tax", "mart.Sales.Loaded"),
        ))
        self.assertEqual(len(self._sources("mart.Sales.Loaded")), 2)

    def test_a_removal_is_stored_in_a_manual_overlay_only(self) -> None:
        self.oparel.lineage.disconnect("stage.Sales", "mart.Sales")
        stored = json.loads(json.dumps(self.oparel.lineage.load("manual").to_dict()))
        self.assertEqual(stored["contract_version"], "oparel.lineage.v0.6")
        overlay = LineageDocument.from_dict(stored)
        self.assertEqual(overlay.to_dict(), stored)
        with self.assertRaisesRegex(LineageFailure, "Only a manual overlay"):
            self.store.save(replace(self._document(), removals=overlay.removals))

    def test_the_browser_data_shows_the_same_edits(self) -> None:
        def flows() -> set[tuple[str, str]]:
            objects = [
                {"id": node.id, "graph": "dw", "catalog": "DW", "kind": node.type,
                 "label": node.id.split("/", 1)[1].replace("/", "."),
                 "object_id": node.id,
                 "reference": node.id.split(":", 1)[1].replace("/", "."),
                 "fields": [
                     {"label": field.id.rsplit("/", 1)[1]} for field in self.graph.nodes
                     if field.metadata.get("object_id") == node.id
                 ]}
                for node in self.graph.nodes if node.type in {"table", "view"}
            ]
            model = LineageFlowModel(
                [self.oparel.lineage.load(name) for name in self.oparel.lineage.list()], objects,
            )
            return {
                (model.nodes[edge.source]["reference"], model.nodes[edge.target]["reference"])
                for edge in model.edges.values()
            }

        before = flows()
        self.oparel.lineage.disconnect("stage.Sales.Tax", "mart.Sales.Net")
        self.assertEqual(flows(), before)
        self.oparel.lineage.disconnect("stage.Sales", "mart.Sales")
        self.oparel.lineage.connect("raw.Orders", "mart.Sales")
        self.assertEqual(before - flows(), {("DW.stage.Sales", "DW.mart.Sales")})
        self.assertEqual(flows() - before, {("DW.raw.Orders", "DW.mart.Sales")})

    def test_command_line(self) -> None:
        self.assertEqual(self._run("edits"), (0, "No connection was made or taken out by hand.\n"))
        code, text = self._run("connect", "raw.Orders", "mart.Sales")
        self.assertEqual(code, 0)
        self.assertIn("Connected: DW.raw.Orders -> DW.mart.Sales", text)
        self.assertIn("Add --same-columns", text)
        table = self.root / "map.csv"
        table.write_text(
            "﻿Source;Target;Note\nraw.Orders.Tax;mart.Sales.Loaded;Tool\n\n", encoding="utf-8",
        )
        self.assertIn("Connected", self._run("connect", "--file", str(table), "--via", "ETL")[1])
        self.assertIn(
            "+ DW.raw.Orders.Tax -> DW.mart.Sales.Loaded  (via ETL; Tool)", self._run("edits")[1],
        )
        with patch("sys.stdin", io.StringIO("source,target\nstage.Sales,mart.Sales\n")):
            self.assertIn("Disconnected", self._run("disconnect", "--file", "-")[1])
        payload = json.loads(self._run("edits", "--format", "json")[1])
        self.assertEqual(
            sorted(item["kind"] for item in payload["edits"]),
            ["connection", "connection", "removal"],
        )
        for args, message in (
            (("connect", "raw.Orders"), "Give a source and a target"),
            (("connect", "a", "b", "--file", str(table)), "not both"),
            (("connect", "--file", str(self.root / "input.json")), "header line"),
        ):
            code, text = self._run(*args)
            self.assertNotEqual(code, 0)
            self.assertIn(message, text)

    def test_many_columns_of_a_pair_share_a_line(self) -> None:
        for column in ("Amount", "Net", "Loaded", "Orders"):
            self.oparel.lineage.connect("raw.Orders.Tax", f"mart.Sales.{column}")
        self.assertIn(
            "+ DW.raw.Orders -> DW.mart.Sales  (4 columns: ", self._run("edits")[1],
        )
        self.assertEqual(len(LOAD_FLOWS), 4)
