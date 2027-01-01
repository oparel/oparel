from __future__ import annotations

import json
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from oparel.focus.contracts import FocusDocument, FocusFailure, FocusHop, FocusMember, FocusSource
from oparel.focus.core import focus_graph_revision
from oparel.graph.revision import graph_revision
from oparel.graph.store import FileGraphStore
from oparel.object_families.store import FileObjectFamilyStore
from oparel.ui.backend import (
    OparelUIBackend,
)
from oparel.ui.contracts import (
    UIConfig,
    UIFailure,
)
from oparel.ui.payloads.families import (
    family_view_scope_revision_from_revisions,
)
from oparel.ui.payloads.graph import (
    browser_graph,
    browser_workspace,
)
from tests.test_object_families_ui import _family, _graph, _workspace


def _focus(graph, name, member_ids):
    nodes = graph.node_by_id()
    members = tuple(FocusMember(
        id=f"graph:{graph.name}:{identifier}", reference=nodes[identifier].label,
        name=nodes[identifier].label, kind="table", source=f"graph:{graph.name}",
        depth=index, reasons=("seed",) if not index else ("upstream",), origin=True,
    ) for index, identifier in enumerate(member_ids))
    return FocusDocument(
        name=name, seed=members[0].reference, seed_id=members[0].id, max_hops=12,
        states=("validated",),
        sources=(FocusSource("graph", graph.name, focus_graph_revision(graph)),),
        members=members,
        hops=tuple(FocusHop(
            id=f"hop-{index}", depth=index, source_id=member.id,
            target_id=members[0].id, relation="reads_from", state="validated", lineage=None,
        ) for index, member in enumerate(members[1:], start=1)),
        warnings=(), truncated=False,
    )


class FamilyFocusProjectionTests(TestCase):
    def test_focus_is_applied_before_collapse_and_hops_are_not_rewritten(self):
        graph = _graph(1000)
        family = _family(graph)
        focus = _focus(graph, "report", family.member_ids[:3])
        payload = browser_graph(
            graph, family_mode="confirmed_only", object_families=(family,),
            focus_documents=(focus,),
        )
        self.assertEqual(len(payload["objects"]), 1)
        item = payload["objects"][0]
        self.assertEqual(item["object_family"]["member_count"], 3)
        self.assertEqual(payload["object_families"]["collapsed_member_count"], 3)
        selection = payload["focus_selection"]
        self.assertEqual(selection["object_ids"], [item["id"]])
        self.assertEqual(selection["hidden_member_count"], 3)
        self.assertEqual(selection["hidden_edge_count"], 2)
        self.assertEqual(selection["edges"], [])
        self.assertEqual(selection["origins"], [])
        self.assertEqual(payload["edges"], [])
        serialized = json.dumps(payload)
        self.assertLess(len(serialized), 12000)
        for member_id in family.member_ids:
            self.assertNotIn(member_id, serialized)
        self.assertNotIn("sales_00000", serialized)

    def test_multiple_focuses_are_union_then_intersected_with_workspace(self):
        graph = _graph(8)
        family = _family(graph)
        first = _focus(graph, "first-report", family.member_ids[:4])
        second = _focus(graph, "second-cube", family.member_ids[3:])
        workspace, scope = _workspace(graph, family.member_ids[2:5])
        payload = browser_workspace(
            (graph,), scope, workspace=workspace, family_mode="confirmed_only",
            object_families=(family,), focus_documents=(first, second),
        )
        self.assertEqual(payload["objects"][0]["object_family"]["member_count"], 3)
        self.assertEqual(payload["scope"]["object_count"], 3)
        self.assertEqual(payload["focus_selection"]["hidden_member_count"], 3)
        member = payload["focus_selection"]["members"][0]
        self.assertEqual(member["focuses"], ["first-report", "second-cube"])
        self.assertNotIn("member_ids", json.dumps(payload))

    def test_unrelated_focus_cannot_make_family_visible_in_workspace(self):
        graph = _graph(5)
        family = _family(graph)
        workspace, scope = _workspace(graph, family.member_ids[:2])
        payload = browser_workspace(
            (graph,), scope, workspace=workspace, family_mode="confirmed_only",
            object_families=(family,),
            focus_documents=(_focus(graph, "outside", family.member_ids[2:]),),
        )
        self.assertEqual(payload["objects"], [])
        self.assertEqual(payload["scope"]["object_count"], 0)
        self.assertEqual(payload["focus_selection"]["members"], [])
        self.assertEqual(payload["focus_selection"]["hidden_member_count"], 0)

    def test_policy_does_not_change_with_focus_and_default_remains_exact(self):
        graph = _graph(4)
        family = replace(_family(graph), state="candidate", review=None)
        focus = _focus(graph, "report", family.member_ids[:2])
        base = browser_graph(graph)
        self.assertEqual(base, browser_graph(graph, focus_documents=()))
        payload = browser_graph(
            graph, family_mode="confirmed_only", object_families=(family,),
            focus_documents=(focus,),
        )
        self.assertEqual([item["type"] for item in payload["objects"]], ["table", "table"])
        exploratory = browser_graph(
            graph, family_mode="include_candidates", object_families=(family,),
            focus_documents=(focus,),
        )
        self.assertEqual(exploratory["objects"][0]["usage"], "exploratory_only")

    def test_scope_revision_is_order_independent_and_pins_source_and_focus(self):
        graph = _graph(4)
        family = _family(graph)
        first = _focus(graph, "first", family.member_ids[:2])
        second = _focus(graph, "second", family.member_ids[2:])

        def revision(source, *focuses):
            return family_view_scope_revision_from_revisions(
                {source.name: graph_revision(source)}, focuses,
            )

        pinned = revision(graph, first, second)
        self.assertEqual(pinned, revision(graph, second, first))
        self.assertNotEqual(pinned, revision(graph, first))
        self.assertNotEqual(pinned, revision(_graph(5), first, second))


class FamilyFocusBackendTests(TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.graph = _graph(12)
        self.family = _family(self.graph)
        self.focus = _focus(self.graph, "sales-report", self.family.member_ids[:4])
        self.other = _focus(self.graph, "sales-cube", self.family.member_ids[3:8])
        self.focuses = {self.focus.name: self.focus, self.other.name: self.other}
        self.graph_store = FileGraphStore(Path(self.temporary.name) / "graphs")
        family_store = FileObjectFamilyStore(Path(self.temporary.name) / "families")
        self.graph_store.save(self.graph)
        family_store.save(self.family)
        for target, value in (
            ("oparel.object_families.store.FileObjectFamilyStore", family_store),
            ("oparel.runtime.FileGraphStore", self.graph_store),
            ("oparel.runtime.FileGraphStore", self.graph_store),
        ):
            self.stack.enter_context(patch(target, return_value=value))
        self.stack.enter_context(patch(
            "oparel.ui.backend.list_focuses_use_case",
            side_effect=lambda runtime=None: tuple(self.focuses),
        ))
        self.stack.enter_context(patch(
            "oparel.ui.backend.load_focus_use_case",
            side_effect=lambda name, runtime=None: self.focuses[name],
        ))

    def _backend(self, *names, **target):
        return OparelUIBackend(UIConfig(
            **(target or {"graph": self.graph.name}), family_mode="confirmed_only", focuses=names,
        ))

    def test_a_configured_focus_counts_only_the_members_of_its_report(self):
        view = self._backend(self.focus.name).bootstrap()
        self.assertEqual(view["objects"][0]["object_family"]["member_count"], 4)

    def test_single_tables_keep_the_scope_around_a_focus(self):
        view = OparelUIBackend(UIConfig(
            graph=self.graph.name, focuses=(self.focus.name,),
        )).bootstrap()
        selection = view["focus_selection"]
        self.assertEqual(selection["focuses"], [self.focus.name])
        self.assertEqual(len(selection["object_ids"]), 4)
        self.assertEqual(len(view["objects"]), len(self.family.member_ids))

    def test_focuses_stay_inside_the_workspace_scope(self):
        workspace, scope = _workspace(self.graph, self.family.member_ids[2:6])
        with (
            patch("oparel.ui.backend.load_workspace_scope_use_case", return_value=(
                workspace, {self.graph.name: self.graph}, scope,
            )),
        ):
            view = self._backend(
                self.focus.name, self.other.name, workspace="estate",
            ).bootstrap()
        self.assertEqual(view["objects"][0]["object_family"]["member_count"], 4)

    def test_unknown_duplicate_and_stale_focus_are_visible_errors(self):
        for names, code in ((["unknown"], "focus_outside_scope"),
                            ([self.focus.name] * 2, "duplicate_focus")):
            with self.subTest(names=names), self.assertRaises(UIFailure) as raised:
                self._backend(*names).bootstrap()
            self.assertEqual(raised.exception.code, code)
        self.graph_store.save(_graph(13))
        with self.assertRaises(FocusFailure) as raised:
            self._backend(self.focus.name).bootstrap()
        self.assertEqual(raised.exception.code, "focus_stale")
