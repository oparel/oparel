from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from oparel.graph.contracts import GraphAnnotation
from oparel.sdk import Oparel
from oparel.ui.query_tools import (
    UIQueryFailure,
    UIQueryScope,
    query_scope_snapshot,
    search_metadata,
)
from oparel.workspaces.core import create_workspace, define_system
from tests.test_object_families import _graph as _family_graph
from tests.test_ui import _graph

# Patch targets: where the use cases look these names up.
LOCAL_EMBEDDING = "oparel.retrieval.application._create_local_embedder"
LOAD_PROVIDER = "oparel.annotations.application.load_provider"
LOAD_CONNECTOR = "oparel.connectors.application.load_connector"


class UIQueryToolsTests(TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.sdk = Oparel(Path(temporary.name) / ".oparel")
        self.graph = _graph()
        self.sdk.runtime.graph_store().save(self.graph)
        self.scope = UIQueryScope(graph=self.graph.name)

    def _request(self, scope=None, **updates):
        scope = scope or self.scope
        snapshot = query_scope_snapshot(scope, runtime=self.sdk.runtime)
        return {
            "query": "DateKey", "expected_revisions": snapshot["revisions"],
            "expected_scope_identity": snapshot["scope_identity"], **updates,
        }

    def _workspace(self):
        graph = _family_graph()
        self.sdk.runtime.graph_store().save(graph)
        workspace = define_system(
            create_workspace("estate"), "analytics", graph_names=(graph.name,),
            graphs={graph.name: graph},
        )
        self.sdk.runtime.workspace_store().save(workspace)
        return UIQueryScope(workspace="estate", systems=("analytics",), schemas=("commerce:sales",))

    def _change_graph(self):
        changed = replace(self.graph, nodes=tuple(
            replace(node, annotation=GraphAnnotation("Revised description", state="validated"))
            if node.type == "table" else node for node in self.graph.nodes
        ))
        self.sdk.runtime.graph_store().save(changed)

    def test_field_search_exactly_matches_sdk_and_returns_scope_identity(self):
        result = search_metadata(self.scope, {"query": "DateKey"}, runtime=self.sdk.runtime)
        self.assertEqual(result["results"], self.sdk.search.graph("sales", "DateKey").to_dict())
        self.assertEqual(len(result["results"]["hits"]), 2)
        self.assertTrue(all(hit["fields"] for hit in result["results"]["hits"]))
        self.assertEqual(result["scope"], {"mode": "graph", "graph": "sales"})
        self.assertIn("outer boundary", result["notice"])
        self.assertEqual(len(result["scope_identity"]), 64)

    def test_workspace_scope_matches_sdk_without_unselected_schema(self):
        scope = self._workspace()
        search = search_metadata(scope, {"query": "sale_id"}, runtime=self.sdk.runtime)
        self.assertEqual(search["results"], self.sdk.search.workspace(
            "estate", "sale_id", systems=("analytics",), schemas=("commerce:sales",),
        ).to_dict())
        encoded = json.dumps(search["results"])
        self.assertNotIn("sales_2023_12", encoded)
        self.assertNotIn("events_data", encoded)
        self.assertEqual(search["scope"]["selection"]["schemas"], ["commerce:sales"])

    def test_request_cannot_replace_scope_or_enable_execution(self):
        scope = self._workspace()
        forbidden = {
            "graph": "outside", "workspace": "outside", "graphs": ["outside"],
            "systems": [], "schemas": [], "zones": [], "areas": [], "namespace": "archive",
            "object_ids": [], "focuses": [], "mode": "hybrid", "model_path": "private.gguf",
            "provider": "remote", "raw_samples": True,
        }
        for key, value in forbidden.items():
            with self.subTest(key=key), self.assertRaises(UIQueryFailure) as error:
                search_metadata(
                    scope, self._request(scope, **{key: value}), runtime=self.sdk.runtime
                )
            self.assertEqual(error.exception.code, "invalid_query_request")
            self.assertEqual(error.exception.status, 400)

    def test_family_name_search_never_lists_the_members(self):
        graph = _family_graph()
        self.sdk.runtime.graph_store().save(graph)
        scope = UIQueryScope(graph="commerce")
        candidate = self.sdk.families.propose(
            "commerce", "revenue", name="revenue_history",
            members=("sales.sales_2024_01", "sales.sales_2024_02"), grain=("sale_id",),
        )
        ordinary = search_metadata(scope, {"query": "revenue_history"}, runtime=self.sdk.runtime)
        exploratory = search_metadata(
            scope, {"query": "revenue_history", "family_mode": "include_candidates"},
            runtime=self.sdk.runtime,
        )
        self.assertEqual(ordinary["results"]["hits"], [])
        hit = exploratory["results"]["hits"][0]
        self.assertEqual(hit["family"]["usage"], "exploratory_only")
        self.assertFalse(hit["family"]["executable"])
        self.assertNotIn("sales_2024", json.dumps(exploratory["results"]))
        self.sdk.families.review(
            "commerce", candidate.id, expected_revision=candidate.revision,
            decision="approve", reason="Synthetic schema review.",
        )
        self.assertTrue(search_metadata(
            scope, {"query": "revenue_history"}, runtime=self.sdk.runtime,
        )["results"]["hits"])

    def test_provider_connector_and_embedding_are_never_called(self):
        with (
            patch(LOAD_PROVIDER, side_effect=AssertionError("provider")),
            patch(LOAD_CONNECTOR, side_effect=AssertionError("connector")),
            patch(LOCAL_EMBEDDING, side_effect=AssertionError("embedding")),
            patch("socket.create_connection", side_effect=AssertionError("network")),
        ):
            self.assertTrue(search_metadata(
                self.scope, {"query": "DateKey"}, runtime=self.sdk.runtime,
            )["results"]["hits"])

    def test_workspace_revision_changes_even_without_object_scope_change(self):
        scope = self._workspace()
        before = query_scope_snapshot(scope, runtime=self.sdk.runtime)
        request = self._request(scope, query="sale_id")
        workspace = self.sdk.runtime.workspace_store().load("estate")
        self.sdk.runtime.workspace_store().save(replace(workspace, description="Changed workspace"))
        after = query_scope_snapshot(scope, runtime=self.sdk.runtime)
        self.assertEqual(before["scope"]["scope_hash"], after["scope"]["scope_hash"])
        self.assertEqual(before["revisions"], after["revisions"])
        self.assertNotEqual(before["scope_identity"], after["scope_identity"])
        with self.assertRaises(UIQueryFailure) as error:
            search_metadata(scope, request, runtime=self.sdk.runtime)
        self.assertEqual(error.exception.status, 409)

    def test_search_can_bind_to_expected_revision_and_rejects_stale_results(self):
        request = self._request()
        self._change_graph()
        with self.assertRaises(UIQueryFailure) as error:
            search_metadata(self.scope, request, runtime=self.sdk.runtime)
        self.assertEqual(error.exception.status, 409)

    def test_a_bound_search_requires_the_complete_revision_identity(self):
        for fields in ({"expected_revisions": {}}, {"expected_scope_identity": "old"}):
            with self.subTest(fields=fields), self.assertRaises(UIQueryFailure) as error:
                search_metadata(
                    self.scope, {"query": "DateKey", **fields}, runtime=self.sdk.runtime
                )
            self.assertEqual(error.exception.code, "query_revision_required")

    def test_invalid_queries_limits_and_policies_are_visible_without_echoing_values(self):
        for query in (None, [], "", " ", "sensitive-value" * 200):
            with (
                self.subTest(query_type=type(query).__name__),
                self.assertRaises(UIQueryFailure) as error,
            ):
                search_metadata(self.scope, {"query": query}, runtime=self.sdk.runtime)
            self.assertNotIn("sensitive-value", str(error.exception))
        for limit in (False, 0, 101, 1.5, "20"):
            with self.subTest(limit=limit), self.assertRaises(UIQueryFailure):
                search_metadata(
                    self.scope, {"query": "DateKey", "limit": limit}, runtime=self.sdk.runtime
                )
        for options in (
            {"reviewed_annotations_only": "true"}, {"smart": "yes"}, {"family_mode": "invented"},
        ):
            with self.subTest(options=options), self.assertRaises(UIQueryFailure):
                search_metadata(
                    self.scope, {"query": "DateKey", **options}, runtime=self.sdk.runtime
                )

    def test_server_scope_requires_one_valid_launch_target(self):
        for options in ({}, {"graph": "a", "workspace": "b"}, {"graph": 12},
                        {"graph": "a", "schemas": ("a:sales",)}, {"workspace": "a", "zones": []}):
            with self.subTest(options=options), self.assertRaises(UIQueryFailure):
                UIQueryScope(**options)
