from __future__ import annotations

import json
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from oparel.connectors.contracts import CatalogField, CatalogObject, CatalogResult
from oparel.graph.build import build_graph_from_catalog
from oparel.graph.contracts import GraphEdge
from oparel.graph.revision import physical_graph_revision
from oparel.graph.store import FileGraphStore
from oparel.object_families.contracts import (
    FamilyAttribute,
    FamilyField,
    ObjectFamily,
    ObjectFamilyFailure,
    review_family,
)
from oparel.object_families.store import FileObjectFamilyStore
from oparel.ui.backend import (
    OparelUIBackend,
)
from oparel.ui.contracts import (
    UIConfig,
)
from oparel.ui.payloads.graph import (
    browser_graph,
    browser_workspace,
)
from oparel.workspaces.contracts import WorkspaceDocument, WorkspaceSystem, Zone, ZoneMember
from oparel.workspaces.scope import ResolvedScope, ResolvedScopeObject, ScopeSelection


class ObjectFamilyPresentationTests(TestCase):
    def test_thousand_members_are_not_serialized_before_on_demand_resolution(self) -> None:
        graph = _graph(1_000)
        family = _family(graph)
        before = graph.to_dict()
        payload = browser_graph(graph, family_mode="confirmed_only", object_families=(family,))

        self.assertEqual(len(payload["objects"]), 1)
        self.assertEqual(payload["objects"][0]["type"], "object_family")
        self.assertEqual(payload["objects"][0]["primary_key"], [])
        self.assertEqual(payload["objects"][0]["object_family"]["member_count"], 1_000)
        self.assertEqual(payload["object_families"]["collapsed_member_count"], 1_000)
        self.assertEqual(payload["review"], [])
        encoded = json.dumps(payload)
        self.assertLess(len(encoded), 12_000)
        self.assertNotIn('"member_ids"', encoded)
        self.assertNotIn("sales_00000", encoded)
        self.assertNotIn(family.member_ids[0], encoded)
        self.assertEqual(graph.to_dict(), before)

    def test_off_is_exactly_the_existing_projection(self) -> None:
        graph = _graph()
        baseline = browser_graph(graph)
        self.assertEqual(browser_graph(graph, object_families=(_family(graph),)), baseline)
        self.assertNotIn("object_families", baseline)

    def test_review_policies_rejected_and_stale_do_not_hide_physical_objects(self) -> None:
        graph = _graph()
        reviewed = _family(graph)
        candidate = replace(reviewed, state="candidate", review=None)
        rejected = review_family(candidate, decision="reject", reason="not one family")
        stale = replace(reviewed, graph_revision="0" * 64)
        for family in (candidate, rejected, stale):
            with self.subTest(state=family.state, revision=family.graph_revision):
                payload = browser_graph(
                    graph, family_mode="confirmed_only", object_families=(family,)
                )
                self.assertEqual([item["type"] for item in payload["objects"]], ["table"] * 3)
        exploratory = browser_graph(
            graph, family_mode="include_candidates", object_families=(candidate,)
        )["objects"][0]
        self.assertEqual(exploratory["usage"], "exploratory_only")
        self.assertEqual(exploratory["object_family"]["evidence"]["level"], "schema_only")

    def test_invalid_schema_and_overlapping_families_fail_visibly(self) -> None:
        graph = _graph()
        family = _family(graph)
        invalid = replace(family, schema=(FamilyField("id", "text", False),))
        with self.assertRaises(ObjectFamilyFailure):
            browser_graph(graph, family_mode="confirmed_only", object_families=(invalid,))
        with self.assertRaises(ObjectFamilyFailure) as raised:
            browser_graph(
                graph, family_mode="confirmed_only",
                object_families=(family, replace(family, id="other", name="other")),
            )
        self.assertEqual(raised.exception.code, "object_family_overlap")

    def test_member_edges_are_counted_but_not_promoted_to_family_edges(self) -> None:
        graph = _graph()
        objects = [node for node in graph.nodes if node.type == "table"]
        graph = replace(
            graph,
            edges=(
                *graph.edges,
                GraphEdge("example-join", objects[0].id, objects[1].id, "foreign_key", {}),
            ),
        )
        payload = browser_graph(
            graph, family_mode="confirmed_only", object_families=(_family(graph),)
        )
        self.assertEqual(payload["edges"], [])
        self.assertEqual(
            payload["objects"][0]["object_family"]["hidden_details"]["physical_relationships"], 1
        )
        self.assertIn("Disable families", payload["object_families"]["notice"])

    def test_workspace_counts_and_metadata_do_not_leak_members_outside_scope(self) -> None:
        graph = _graph(8, namespaces=True)
        family = _family(graph)
        allowed = family.member_ids[:2]
        workspace, scope = _workspace(graph, allowed)
        # Workspace metadata itself may name members excluded by this scope.
        system = workspace.systems[0]
        workspace = replace(
            workspace,
            systems=(
                replace(
                    system,
                    zones=(
                        Zone(
                            name="selected",
                            members=tuple(
                                ZoneMember(graph.name, member_id) for member_id in family.member_ids
                            ),
                        ),
                    ),
                ),
            ),
        )
        payload = browser_workspace(
            (graph,),
            scope,
            workspace=workspace,
            family_mode="confirmed_only",
            object_families=(family,),
        )
        self.assertEqual(len(payload["objects"]), 1)
        item = payload["objects"][0]
        self.assertEqual(item["namespace"], "Logical families")
        self.assertEqual(item["object_family"]["member_count"], 2)
        self.assertEqual(payload["scope"]["object_count"], 2)
        self.assertNotIn("objects", payload["scope"])
        zone = payload["workspaces"][0]["systems"][0]["zones"][0]
        self.assertEqual(zone["members"], [])
        self.assertEqual(zone["collapsed_member_count"], 2)
        serialized = json.dumps(payload)
        for member_id in family.member_ids:
            self.assertNotIn(member_id, serialized)


class ObjectFamilyBackendTests(TestCase):
    def setUp(self) -> None:
        self.temporary = TemporaryDirectory()
        self.stack = ExitStack()
        self.graph = _graph(120)
        self.family = _family(self.graph)
        self.graph_store = FileGraphStore(Path(self.temporary.name) / "graphs")
        self.family_store = FileObjectFamilyStore(Path(self.temporary.name) / "families")
        self.graph_store.save(self.graph)
        self.family_store.save(self.family)
        for target, value in (
            ("oparel.object_families.store.FileObjectFamilyStore", self.family_store),
            ("oparel.runtime.FileGraphStore", self.graph_store),
            ("oparel.runtime.FileGraphStore", self.graph_store),
        ):
            self.stack.enter_context(patch(target, return_value=value))
        self.backend = OparelUIBackend(UIConfig(graph=self.graph.name))

    def tearDown(self) -> None:
        self.stack.close()
        self.temporary.cleanup()

    def test_default_does_not_touch_family_store_and_modes_do_not_mutate_backend(self) -> None:
        with patch.object(self.family_store, "list", side_effect=AssertionError("opt-in only")):
            default = self.backend.bootstrap()
        compact = self.backend.mutate("/api/families/view", {"mode": "confirmed_only"})
        self.assertEqual(len(default["objects"]), 120)
        self.assertEqual(len(compact["objects"]), 1)
        self.assertFalse(compact["editable"])
        for key in ("state_fingerprint", "hot_reload"):
            self.assertEqual(compact[key], default[key], "a page keeps noticing changes on disk")
        self.assertEqual(self.backend.bootstrap(), default)

def _graph(count=3, *, namespaces=False):
    return build_graph_from_catalog(
        "estate",
        CatalogResult(
            connector="test",
            source_type="database",
            catalog="Demo",
            dialect="sqlite",
            objects=tuple(
                CatalogObject(
                    namespace=f"tenant_{index % 2}" if namespaces else "sales",
                    name=f"sales_{index:05d}",
                    kind="table",
                    fields=(CatalogField("id", 1, "integer", False),),
                    primary_key=("id",),
                )
                for index in range(count)
            ),
        ),
    )


def _family(graph):
    candidate = ObjectFamily(
        graph_name=graph.name,
        graph_revision=physical_graph_revision(graph),
        id="sales-family",
        name="sales",
        member_ids=tuple(node.id for node in graph.nodes if node.type == "table"),
        schema=(FamilyField("id", "integer", False),),
        grain=("id", "partition"),
        attributes=(FamilyAttribute("partition", "object_name", "sales_"),),
        producer="test_harness",
    )
    return review_family(candidate, decision="approve", reason="test-only metadata review")


def _workspace(graph, allowed):
    nodes = graph.node_by_id()
    workspace = WorkspaceDocument(
        name="estate",
        systems=(
            WorkspaceSystem(
                name="analytics",
                graphs=(graph.name,),
                zones=(
                    Zone(
                        name="selected",
                        members=tuple(ZoneMember(graph.name, member_id) for member_id in allowed),
                    ),
                ),
            ),
        ),
    )
    scope = ResolvedScope(
        workspace=workspace.name,
        selection=ScopeSelection(),
        graph_names=(graph.name,),
        scope_hash="0" * 64,
        objects=tuple(
            ResolvedScopeObject(
                graph.name,
                "analytics",
                None,
                nodes[member_id].metadata["namespace"],
                member_id,
                nodes[member_id].label,
                nodes[member_id].type,
                ("analytics:selected",),
            )
            for member_id in allowed
        ),
    )
    return workspace, scope
