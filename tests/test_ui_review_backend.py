from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from oparel.graph.contracts import GraphAnnotation
from oparel.sdk import Oparel
from oparel.ui.backend import (
    OparelUIBackend,
)
from oparel.ui.contracts import (
    UIConfig,
)
from oparel.workspaces.contracts import Area, SchemaReference
from tests.test_family_focus import _focus
from tests.test_object_families_ui import _family, _graph, _workspace


class ReviewViewBackendTests(TestCase):
    """What a session shows for review, against isolated persisted metadata."""

    def setUp(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name)
        old_directory = Path.cwd()
        os.chdir(self.project)
        self.addCleanup(os.chdir, old_directory)
        self.sdk = Oparel(self.project / ".oparel")
        graph = _graph(80)
        self.graph = replace(graph, nodes=tuple(
            replace(node, annotation=GraphAnnotation(description="Synthetic review proposal."))
            if node.type in {"table", "field"} else node for node in graph.nodes
        ))
        self.family = _family(self.graph)
        self.focus = _focus(self.graph, "test-report", self.family.member_ids[:3])
        self.sdk.runtime.graph_store().save(self.graph)
        self.sdk.runtime.object_family_store().save(self.family)
        self.sdk.runtime.focus_store().save(self.focus)

    def _save_scoped_workspace(self, member_ids):
        workspace, _scope = _workspace(self.graph, member_ids)
        system = replace(workspace.systems[0], areas=(Area(
            name="sales", schemas=(SchemaReference(self.graph.name, "sales"),),
        ),))
        workspace = replace(workspace, systems=(system,))
        self.sdk.runtime.workspace_store().save(workspace)
        return workspace

    def _focused(self, **target):
        return OparelUIBackend(UIConfig(**target, focuses=(self.focus.name,))).bootstrap()

    def test_a_focus_keeps_the_scope_as_its_surroundings(self):
        bootstrap = self._focused(graph=self.graph.name)

        self.assertEqual(len(bootstrap["objects"]), 80)
        selected = set(bootstrap["focus_selection"]["object_ids"])
        self.assertEqual({item["object_id"] for item in bootstrap["objects"]
                          if item["id"] in selected}, set(self.family.member_ids[:3]))

    def test_a_focus_does_not_widen_the_scope_of_a_workspace(self):
        workspace = self._save_scoped_workspace(self.family.member_ids[1:5])
        bootstrap = self._focused(workspace=workspace.name, zones=("analytics:selected",))

        self.assertEqual({item["object_id"] for item in bootstrap["objects"]},
                         set(self.family.member_ids[1:5]))
        self.assertEqual(bootstrap["review_summary"]["total_objects"], 4)

    def test_approved_table_with_draft_field_remains_pending(self):
        first_id = self.family.member_ids[0]
        changed = replace(self.graph, nodes=tuple(
            replace(node, annotation=replace(node.annotation, state="validated"))
            if node.id == first_id else node for node in self.graph.nodes
        ))
        self.sdk.runtime.graph_store().save(changed)
        bootstrap = OparelUIBackend(UIConfig(graph=self.graph.name)).bootstrap()
        record = next(item for item in bootstrap["review"] if item["object_id"] == first_id)

        self.assertEqual(record["state"], "validated")
        self.assertTrue(record["has_pending"])
        self.assertEqual(record["pending_table_count"], 0)
        self.assertEqual(record["pending_field_count"], 1)
        self.assertEqual(bootstrap["review_summary"]["pending_tables"], 79)
        self.assertEqual(bootstrap["review_summary"]["pending_fields"], 80)
        self.assertEqual(bootstrap["review_summary"]["review_objects"], 80)
