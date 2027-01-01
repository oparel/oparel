"""The page of one table: what a person can settle there, and what each answer changes."""

from __future__ import annotations

import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from oparel.annotations.application import propose_grain_use_case
from oparel.connectors.contracts import RelationshipPair
from oparel.discovery.evidence import join_evidence_use_case
from oparel.relationships.core import (
    RelationshipFailure,
    TransformedRelationshipProfile,
    add_manual_relationship_fields,
    add_transformed_profile_candidates,
)
from oparel.runtime import OparelRuntime
from oparel.sdk import Oparel
from oparel.ui.backend import OparelUIBackend
from oparel.ui.contracts import UIConfig, UIFailure
from tests.test_discovery import _graph, _observation_payload, _proposal

ORDERS, CUSTOMERS = "main.orders", "main.customers"


class TableDetailsTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.runtime = OparelRuntime(self.root / ".oparel")
        self.sdk = Oparel(self.runtime.root)
        self.runtime.graph_store().save(_graph())
        self.ui = OparelUIBackend(UIConfig(graph="warehouse", editable=True), runtime=self.runtime)

    def _table(self, label: str = ORDERS):
        return next(item for item in self.ui.bootstrap()["objects"] if item["label"] == label)

    def _post(self, route: str, **body: object):
        revision = body.pop("revision", None) or self.ui.bootstrap()["revision"]
        return self.ui.mutate(route, {
            "graph": "warehouse", "revision": revision, "reason": "In the browser", **body,
        })

    def _joins(self):
        return {
            (item["metadata"]["from_fields"][0], item["metadata"]["to_fields"][0]):
                item["metadata"]["state"]
            for item in self.ui.bootstrap()["edges"]
        }

    def test_a_measured_grain_is_offered_taken_and_no_longer_offered(self) -> None:
        propose_grain_use_case(
            "warehouse", ORDERS, fields=("order_id",), rows=12, distinct=12, reason="Counted",
            runtime=self.runtime,
        )
        offer = self._table()["grain_review"]
        self.assertEqual((offer["state"], offer["rows"], offer["fields"]),
                         ("proposed", 12, ["order_id"]))
        answer = self._post(
            "/api/annotation/grain", reference=self._table()["object_id"], grain=offer["text"],
        )
        self.assertEqual(answer["revision"], self.ui.bootstrap()["revision"])
        table = self._table()
        self.assertEqual((table["grain"], table["grain_review"]["state"], table["annotation"]),
                         ("one row per order_id", "validated", None))

    def test_an_empty_grain_turns_the_offer_down(self) -> None:
        propose_grain_use_case(
            "warehouse", ORDERS, fields=("tenant_key",), rows=12, distinct=11, reason="Counted",
            runtime=self.runtime,
        )
        answer = self._post(
            "/api/annotation/grain", reference=self._table()["object_id"], grain=None,
        )
        self.assertEqual((answer["grain"], answer["grain_review"]), (None, None))

    def test_a_drawn_join_is_confirmed_and_replaces_a_suggestion_in_one_save(self) -> None:
        wrong = self.sdk.relationship.add(
            "warehouse", source=f"{ORDERS}.customer_key", target=f"{CUSTOMERS}.customer_name",
            reason="A guess",
        ).edge
        answer = self._post(
            "/api/relationship/save", **{"from": [f"{ORDERS}.customer_key"]},
            to=[f"{CUSTOMERS}.customer_key"], replaces=f"warehouse::{wrong.id}",
        )
        self.assertEqual(answer["edge"]["metadata"]["state"], "validated")
        self.assertEqual(self._joins(), {
            ("customer_key", "customer_name"): "rejected",
            ("customer_key", "customer_key"): "validated",
        })
        self._post(
            "/api/relationship/save", **{"from": [f"{ORDERS}.customer_key"]},
            to=[f"{CUSTOMERS}.customer_name"],
        )
        self.assertEqual(self._joins()["customer_key", "customer_name"], "validated",
                         "a join that was turned down can come back")

    def test_a_failed_replacement_changes_nothing(self) -> None:
        before = self.ui.bootstrap()["revision"]
        with self.assertRaises(UIFailure):
            self._post(
                "/api/relationship/save", **{"from": [f"{ORDERS}.customer_key"]},
                to=[f"{CUSTOMERS}.customer_key"], replaces="warehouse::gone",
            )
        with self.assertRaises(RelationshipFailure):
            self._post(
                "/api/relationship/save", **{"from": [f"{ORDERS}.customer_key"]},
                to=[f"{CUSTOMERS}.nowhere"],
            )
        self.assertEqual(self.ui.bootstrap()["revision"], before)

    def test_columns_of_two_tables_never_confirm_a_suggestion(self) -> None:
        pairs = (f"{ORDERS}.customer_key", f"{ORDERS}.tenant_key")
        targets = (f"{CUSTOMERS}.customer_key", f"{CUSTOMERS}.tenant_key")
        graph, edge = add_manual_relationship_fields(
            self.runtime.graph_store().load("warehouse"), from_references=pairs,
            to_references=targets, reason="A guess", validated=False,
        )
        self.runtime.graph_store().save(graph)
        for wrong in ((pairs[0], targets[1]), (pairs[0], pairs[0]), (pairs[0],)):
            with self.subTest(source=wrong), self.assertRaises(RelationshipFailure):
                self._post("/api/relationship/save", **{"from": list(wrong)}, to=list(targets))
        self.assertEqual(self._joins(), {("customer_key", "customer_key"): "draft"})
        self._post("/api/relationship/save", **{"from": list(pairs)}, to=list(targets))
        self.assertEqual(self._joins(), {("customer_key", "customer_key"): "validated"})
        self.assertEqual(self.ui.bootstrap()["edges"][0]["id"], f"warehouse::{edge.id}")

    def test_whole_columns_never_confirm_a_join_over_a_part_of_them(self) -> None:
        profile = TransformedRelationshipProfile(
            pair=RelationshipPair("main", "orders", "customer_key", "main", "customers",
                                  "customer_key"),
            pattern="C-{digits_1:4}", component_index=1, component_start=2, component_length=4,
            pattern_sample_count=10, pattern_match_count=10, pattern_coverage=1.0,
            source_distinct_count=9, target_non_null_count=9, target_distinct_count=9,
            overlap_count=9, sample_row_limit=10,
        )
        store = self.runtime.graph_store()
        graph, (part,) = add_transformed_profile_candidates(store.load("warehouse"), (profile,))
        store.save(graph)
        body = {"from": [f"{ORDERS}.customer_key"]}
        for _time in range(2):
            answer = self._post(
                "/api/relationship/save", **body, to=[f"{CUSTOMERS}.customer_key"]
            )
            self.assertNotIn("transformation", answer["edge"]["metadata"])
        states = {item["id"]: item["metadata"]["state"] for item in self.ui.bootstrap()["edges"]}
        self.assertEqual(states, {
            f"warehouse::{part.id}": "draft", answer["edge"]["id"]: "validated",
        })

    def test_a_suggestion_is_confirmed_or_removed(self) -> None:
        edge = self.sdk.relationship.add(
            "warehouse", source=f"{ORDERS}.customer_key", target=f"{CUSTOMERS}.customer_key",
            reason="A guess",
        ).edge
        for state in ("validated", "rejected"):
            self._post("/api/relationship/decision", id=f"warehouse::{edge.id}", state=state)
            self.assertEqual(self._joins()["customer_key", "customer_key"], state)

    def test_a_join_between_two_databases_is_decided_inside_the_scope(self) -> None:
        self.runtime.graph_store().save(replace(_graph(), name="archive"))
        self.sdk.workspace.create("shop")
        self.sdk.workspace.define_system("shop", "sales", graphs=("warehouse", "archive"))
        join = self.sdk.workspace.add_relationship(
            "shop", source=f"warehouse:{ORDERS}.customer_key",
            target=f"archive:{CUSTOMERS}.customer_key", reason="A guess",
        ).relationship
        body = {
            "graph": None, "id": f"workspace::shop::{join.id}", "state": "validated",
            "reason": "In the browser", "expected_state": join.state,
        }
        narrow = UIConfig(workspace="shop", graphs=("warehouse",), editable=True)
        with self.assertRaises(UIFailure) as outside:
            OparelUIBackend(narrow, runtime=self.runtime).mutate(
                "/api/relationship/decision", body
            )
        self.assertEqual(outside.exception.code, "relationship_outside_scope")
        whole = OparelUIBackend(UIConfig(workspace="shop", editable=True), runtime=self.runtime)
        self.assertIn(body["id"], {item["id"] for item in whole.bootstrap()["edges"]})
        self.assertEqual(
            whole.mutate("/api/relationship/decision", body),
            {"id": body["id"], "state": "validated"},
        )
        self.assertEqual(self.sdk.workspace.relationships("shop")[0].state, "validated")
        with self.assertRaises(UIFailure) as stale:
            whole.mutate("/api/relationship/decision", {**body, "state": "rejected"})
        self.assertEqual((stale.exception.code, stale.exception.status), ("stale_graph", 409))
        self.assertEqual(self.sdk.workspace.relationships("shop")[0].state, "validated")
        again = {**body, "state": "rejected", "expected_state": "validated"}
        self.assertEqual(
            whole.mutate("/api/relationship/decision", again)["state"], "rejected"
        )

    def test_answers_need_edit_mode_and_the_current_graph(self) -> None:
        reader = OparelUIBackend(UIConfig(graph="warehouse"), runtime=self.runtime)
        for route in (
            "/api/annotation/grain", "/api/relationship/save", "/api/relationship/decision",
        ):
            with self.subTest(route=route):
                with self.assertRaises(UIFailure) as readonly:
                    reader.mutate(route, {"graph": "warehouse"})
                self.assertEqual(readonly.exception.status, 403)
                with self.assertRaises(UIFailure) as stale:
                    self._post(route, revision="0" * 64)
                self.assertEqual((stale.exception.code, stale.exception.status),
                                 ("stale_graph", 409))

    def _measure(self, run_id: str, name: str, comparison: str = "exact", *,
                 part: int | None = None, matched: int = 9, **fields: tuple[str, ...]) -> None:
        run = self.sdk.discovery.start("join_discovery", graph="warehouse", run_id=run_id).run
        proposal = _proposal(name, "join_discovery", comparison=comparison, **fields)
        if part is not None:
            segment = {"kind": "fixed_segment", "length": 4, "start": part}
            proposal["program"]["source_transforms"] = [[segment]]
        proposed = self.sdk.discovery.submit(
            run.id, expected_revision=run.revision, action="propose_candidate", payload=proposal,
        ).run
        payload = _observation_payload(name, f"{name}-support", phase="support")
        payload["observation"]["metrics"] |= {"coverage": matched / 10, "matched_count": matched}
        self.sdk.discovery.submit(
            run.id, expected_revision=proposed.revision, action="record_observation",
            payload=payload,
        )

    def test_two_recipes_of_the_same_kind_are_two_measurements(self) -> None:
        self._measure("run-1", "front", "normalized_exact", part=0, matched=9)
        self._measure("run-2", "back", "normalized_exact", part=4, matched=1)
        self._measure("run-3", "front-again", "normalized_exact", part=0, matched=8)
        for age, run_id in enumerate(("run-1", "run-2", "run-3"), start=1):
            os.utime(self.runtime.discovery_store().path(run_id), (age, age))
        evidence = join_evidence_use_case(
            "warehouse", source_fields=(f"{ORDERS}.customer_key",),
            target_fields=(f"{CUSTOMERS}.customer_key",), runtime=self.runtime,
        )
        self.assertEqual({item["run_id"]: item["matched"] for item in evidence},
                         {"run-2": 1, "run-3": 8})

    def test_what_an_agent_writes_is_shown_as_its_own(self) -> None:
        self.sdk.annotation.edit(
            "warehouse", f"{ORDERS}.customer_key", {"description": "Who ordered."},
            reason="Asked in the chat", source="agent", model="glm",
        )
        edge = self.sdk.relationship.add(
            "warehouse", source=f"{ORDERS}.customer_key", target=f"{CUSTOMERS}.customer_key",
            reason="Same values", origin="agent", provenance={"model": "glm"},
        ).edge
        self.assertEqual(
            (edge.metadata["origin"], edge.metadata["provenance"]), ("agent", {"model": "glm"})
        )
        field = next(
            item for item in self._table()["fields"] if item["label"] == "customer_key"
        )["annotation"]
        self.assertEqual(
            (field["state"], field["provenance"]["source"], field["provenance"]["model"]),
            ("draft", "agent", "glm"),
        )
        with self.assertRaisesRegex(RelationshipFailure, "agent, human"):
            self.sdk.relationship.add(
                "warehouse", source=f"{ORDERS}.tenant_key", target=f"{CUSTOMERS}.tenant_key",
                reason="Same values", origin="robot",
            )

    def test_a_measurement_is_found_however_its_columns_were_written(self) -> None:
        self._measure("run-1", "loud", source_fields=("MAIN.ORDERS.CUSTOMER_KEY",),
                      target_fields=("Main.Customers.Customer_Key",))
        self._measure(
            "run-2", "pair", source_fields=(f"{ORDERS}.tenant_key", f"{ORDERS}.CUSTOMER_KEY"),
            target_fields=(f"{CUSTOMERS}.tenant_key", f"{CUSTOMERS}.customer_key"),
        )

        def measured(*names: str) -> list[object]:
            return [item["run_id"] for item in join_evidence_use_case(
                "warehouse", source_fields=tuple(f"{ORDERS}.{name}" for name in names),
                target_fields=tuple(f"{CUSTOMERS}.{name}" for name in names), runtime=self.runtime,
            )]

        self.assertEqual(measured("customer_key"), ["run-1"])
        self.assertEqual(measured("customer_key", "tenant_key"), ["run-2"])
        self.assertEqual(measured("tenant_key"), [])
        self.assertEqual(join_evidence_use_case(
            "warehouse", source_fields=(f"{ORDERS}.tenant_key", f"{ORDERS}.customer_key"),
            target_fields=(f"{CUSTOMERS}.None",), runtime=self.runtime,
        ), ())

    def test_a_join_shows_how_much_of_it_was_measured(self) -> None:
        self._measure("run-9", "older")
        self._measure("run-1", "plain")
        self._measure("run-2", "cleaned", "normalized_exact")
        os.utime(self.runtime.discovery_store().path("run-9"), (1, 1))
        broken = self.runtime.discovery_store().path("run-3")
        broken.parent.mkdir()
        broken.write_text("{}")
        edge = self.sdk.relationship.add(
            "warehouse", source=f"{ORDERS}.customer_key", target=f"{CUSTOMERS}.customer_key",
            reason="A guess",
        ).edge
        answer = self.ui.read("/api/relationship/evidence", {
            "graph": ["warehouse"], "id": [f"warehouse::{edge.id}"],
        })["evidence"]
        self.assertEqual(
            [(item["transforms"], item["matched"], item["evaluated"], item["run_id"])
             for item in answer],
            [([], 9, 10, "run-1"), (["casefold", "trim"], 9, 10, "run-2")],
        )
        self.assertEqual(join_evidence_use_case(
            "warehouse", source_fields=(f"{ORDERS}.tenant_key",),
            target_fields=(f"{CUSTOMERS}.tenant_key",), runtime=self.runtime,
        ), ())
        with self.assertRaises(UIFailure):
            self.ui.read("/api/relationship/evidence", {"graph": ["other"], "id": ["x"]})


if __name__ == "__main__":
    unittest.main()
