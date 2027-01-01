"""The grain of a table: a measured proposal, a person's answer, and what survives a refresh."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from oparel.annotations.application import (
    dismiss_grain_use_case,
    edit_annotation_use_case,
    propose_grain_use_case,
    state_grain_use_case,
)
from oparel.annotations.apply import apply_annotation_proposal
from oparel.annotations.contracts import AnnotationFailure, AnnotationProposalEnvelope
from oparel.annotations.grain import confirmed_grain, grain_payload
from oparel.annotations.tasks import annotation_task_for_target
from oparel.cli import main
from oparel.context.compiler import compile_context
from oparel.graph.contracts import GraphAnnotation
from oparel.graph.refresh import refresh_graph
from oparel.retrieval.documents import build_retrieval_documents
from oparel.runtime import OparelRuntime
from oparel.search import describe_search_results, search_graph
from tests.test_semantic_bridge import _build_retail_graph

COLUMNS = frozenset({"order_id", "order_total", "region", "customer_id"})


class GrainReviewTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.runtime = OparelRuntime(self.root / ".oparel")
        _build_retail_graph(self.runtime)

    def _graph(self):
        return self.runtime.graph_store().load("retail")

    def _orders(self):
        return next(node for node in self._graph().nodes if node.label.endswith("orders"))

    def _names(self) -> frozenset[str]:
        orders = self._orders().id
        return frozenset(
            node.label for node in self._graph().nodes if node.metadata.get("object_id") == orders
        )

    def _propose(self, *fields: str, rows: int = 739, distinct: int = 739):
        return propose_grain_use_case(
            "retail", self._orders().label, fields=fields, rows=rows, distinct=distinct,
            reason="Counted by a discovery run", runtime=self.runtime,
        )

    def _state(self, grain: str):
        return state_grain_use_case(
            "retail", self._orders().label, grain=grain, reason="Written in the browser",
            runtime=self.runtime,
        )

    def _describe(self, state: str) -> None:
        graph, orders = self._graph(), self._orders()
        annotation = GraphAnnotation(description="Orders of the shop.", state=state)
        self.runtime.graph_store().save(replace(graph, nodes=tuple(
            replace(node, annotation=annotation) if node.id == orders.id else node
            for node in graph.nodes
        )))

    def _payload(self):
        return grain_payload(self._orders(), self._names())

    def _shown_to_validated(self, graph):
        context = compile_context(graph, "orders", annotation_states=frozenset({"validated"}))
        return next(item.grain for item in context.objects if item.id == self._orders().id)

    def test_a_proposal_does_not_change_the_grain_until_a_person_takes_it(self) -> None:
        names = sorted(self._names())[:2]
        before = self._orders().metadata.get("grain")
        self._propose(*names)
        self.assertEqual(self._orders().metadata.get("grain"), before)
        offer = self._payload()
        self.assertEqual(
            (offer["state"], offer["text"], offer["rows"]),
            ("proposed", f"one row per {names[0]} and {names[1]}", 739),
        )
        self._state(offer["text"])
        self.assertEqual(self._orders().metadata["grain"], offer["text"])
        self.assertEqual(
            self._payload(), {"state": "validated", "distinct": 739, "fields": names, "rows": 739}
        )

    def test_a_confirmed_grain_leaves_the_description_a_draft(self) -> None:
        self._describe("draft")
        self._state("one row per order")
        self.assertEqual(self._orders().annotation.state, "draft")
        self.assertTrue(confirmed_grain(self._orders(), self._names()))
        context = compile_context(
            self._graph(), "orders", annotation_states=frozenset({"validated"}),
        )
        orders = next(item for item in context.objects if item.label.endswith("orders"))
        self.assertEqual((orders.description, orders.grain), (None, "one row per order"))

    def test_a_later_edit_by_someone_else_reopens_the_grain(self) -> None:
        self._describe("validated")
        self._state("one row per order")
        edit_annotation_use_case(
            "retail", self._orders().label, {"grain": "one row per day"}, reason="Agent",
            runtime=self.runtime,
        )
        self.assertFalse(confirmed_grain(self._orders(), self._names()))
        self.assertIsNone(self._payload())

    def test_an_open_offer_makes_the_grain_a_draft_for_every_reader(self) -> None:
        graph, orders = self._graph(), self._orders()
        self.runtime.graph_store().save(replace(graph, nodes=tuple(
            replace(node, metadata={**node.metadata, "grain": "one row per wombat"})
            if node.id == orders.id else node for node in graph.nodes
        )))
        self._describe("validated")

        def shown(states: frozenset[str]) -> tuple[bool, ...]:
            graph = self._graph()
            context = compile_context(graph, "orders", annotation_states=states)
            found = search_graph(graph, "wombat", annotation_states=states)
            described = describe_search_results(
                graph, search_graph(graph, "orders", annotation_states=states),
                annotation_states=states,
            )
            documents = build_retrieval_documents(graph, annotation_states=states)
            return (
                any(item.grain for item in context.objects if item.id == orders.id),
                bool(found.hits),
                any(item.grain for item in described.hits if item.id == orders.id),
                any("wombat" in item.text for item in documents),
            )

        validated, drafts = frozenset({"validated"}), frozenset({"draft", "validated"})
        self.assertEqual(shown(validated), (True,) * 4, "confirmed with the whole annotation")
        self._propose(sorted(self._names())[0])
        self.assertEqual(shown(validated), (False,) * 4)
        self.assertEqual(shown(drafts), (True,) * 4)
        self._state("one row per wombat")
        self._describe("draft")
        self.assertEqual(shown(validated), (True,) * 4)

    def test_a_person_has_the_last_word(self) -> None:
        name, other = sorted(self._names())[:2]
        self._propose(name)
        dismiss_grain_use_case(
            "retail", self._orders().label, reason="Not a key", runtime=self.runtime
        )
        self.assertIsNone(self._payload())
        self._propose(name)
        self.assertIsNone(self._payload(), "the same columns are not offered twice")
        self._propose(other)
        self.assertEqual(self._payload()["fields"], [other])
        self._state("one row per order")
        with self.assertRaisesRegex(AnnotationFailure, "already confirmed"):
            self._propose(other)

    def test_a_better_measurement_may_ask_again(self) -> None:
        name = sorted(self._names())[0]
        self._propose(name, distinct=700)
        dismiss_grain_use_case(
            "retail", self._orders().label, reason="Not unique", runtime=self.runtime
        )
        self._propose(name)
        self.assertEqual(self._payload()["state"], "proposed")

    def test_a_proposal_names_real_columns_and_possible_counts(self) -> None:
        name = sorted(self._names())[0]
        for fields, counts in (
            ((), {}), (("nowhere",), {}), ((name, name), {}), ((name,), {"rows": 1, "distinct": 2}),
        ):
            with self.subTest(fields=fields, counts=counts), self.assertRaises(AnnotationFailure):
                self._propose(*fields, **counts)
        with self.assertRaises(AnnotationFailure):
            propose_grain_use_case(
                "retail", self._orders().label + "." + name, fields=(name,), rows=1, distinct=1,
                reason="x", runtime=self.runtime,
            )

    def test_a_refresh_keeps_the_answer_and_drops_it_when_a_key_column_is_gone(self) -> None:
        name = sorted(self._names())[0]
        self._propose(name)
        self._state(self._payload()["text"])
        graph, orders = self._graph(), self._orders()
        plain = replace(graph, nodes=tuple(
            replace(node, annotation=None, metadata={
                key: value for key, value in node.metadata.items() if not key.startswith("grain")
            }) for node in graph.nodes
        ))
        kept, _report = refresh_graph(graph, plain)
        self.assertTrue(confirmed_grain(kept.node_by_id()[orders.id], self._names()))
        without = replace(plain, nodes=tuple(
            node for node in plain.nodes
            if node.label != name or node.metadata.get("object_id") != orders.id
        ), edges=())
        # Also without any description the answer is gone with its column.
        undescribed, _report = refresh_graph(self._graph(), without)
        self.assertIsNone(self._shown_to_validated(undescribed))
        self._describe("draft")
        less, _report = refresh_graph(self._graph(), without)
        self.runtime.graph_store().save(less)
        self.assertEqual(self._orders().metadata["grain"], f"one row per {name}")
        self.assertEqual(self._payload(), {"state": "reopened"})
        self.assertIsNone(
            self._shown_to_validated(less), "a key without its column is no longer confirmed"
        )
        self._propose(sorted(self._names())[0])
        self.assertEqual(self._payload()["state"], "proposed", "and may be measured again")
        dismiss_grain_use_case("retail", orders.label, reason="Not a key", runtime=self.runtime)
        self._describe("validated")
        self.assertEqual(self._payload(), {"state": "reopened"})
        self.assertIsNone(
            self._shown_to_validated(self._graph()), "turning an offer down confirms nothing"
        )

    def _describe_by_agent(self) -> None:
        graph, orders = self._graph(), self._orders()
        task = annotation_task_for_target(graph, orders.id, mode="full")
        text = {"confidence": 0.9, "confidence_reason": "Name.", "role": "fact",
                "evidence": [{"source": "field_name", "reference": "id"}],
                "synonyms": [], "tags": [], "warnings": []}
        envelope = AnnotationProposalEnvelope.from_dict({
            "annotation": {
                **text, "description": "Orders of the shop.", "grain": "one row per customer",
                "fields": [
                    {**text, "description": f"{name}.", "name": name, "role": "attribute",
                     "semantic_type": "text"} for name in task.field_names
                ],
            },
            "mode": "full", "target_id": orders.id, "task_id": task.id,
        })
        self.runtime.graph_store().save(apply_annotation_proposal(graph, envelope, source="agent"))

    def test_a_description_by_an_agent_leaves_a_confirmed_grain_alone(self) -> None:
        self._describe_by_agent()
        self.assertEqual(self._orders().metadata["grain"], "one row per customer")
        self._state("one row per order line")
        self._describe_by_agent()
        self.assertEqual(self._orders().metadata["grain"], "one row per order line")
        self.assertTrue(confirmed_grain(self._orders(), self._names()))

    def test_saving_the_same_words_again_keeps_the_measured_columns(self) -> None:
        name = sorted(self._names())[0]
        self._propose(name)
        for _time in range(2):
            self._state(f"one row per {name}")
            self.assertEqual(self._payload()["fields"], [name])
        self.assertFalse(confirmed_grain(self._orders(), self._names() - {name}))
        self._state(f"one row per {name}, without returns")
        self.assertNotIn("fields", self._payload(), "other words were not measured")

    def test_a_key_written_by_hand_is_reopened_when_one_of_its_columns_is_gone(self) -> None:
        name, other = sorted(self._names())[:2]
        self._state(f"one row per {name} and {other}")
        self.assertEqual(self._payload(), {"state": "validated", "fields": [name, other]})
        self.assertFalse(confirmed_grain(self._orders(), self._names() - {other}))
        self._state(f"one row per {name} and day")
        self.assertEqual(self._payload(), {"state": "validated"})

    def test_the_command_line_offers_a_grain(self) -> None:
        name = sorted(self._names())[0]
        output = io.StringIO()
        with (
            mock.patch(
                "oparel.annotations.application.resolve_runtime", return_value=self.runtime
            ),
            contextlib.redirect_stdout(output),
        ):
            code = main([
                "annotation", "propose-grain", "retail", self._orders().label, "--field", name,
                "--rows", "10", "--distinct", "10", "--reason", "Counted", "--format", "json",
            ])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["grain_review"]["fields"], [name])


if __name__ == "__main__":
    unittest.main()
