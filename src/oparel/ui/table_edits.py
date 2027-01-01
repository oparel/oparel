"""What a person settles on a table's page: its grain and where its columns point."""

from __future__ import annotations

from typing import Any

from oparel.annotations.application import (
    AnnotationReviewResult,
    dismiss_grain_use_case,
    state_grain_use_case,
)
from oparel.annotations.grain import grain_payload
from oparel.discovery.evidence import join_evidence_use_case
from oparel.graph.application import load_graph_use_case
from oparel.graph.contracts import GraphDocument, GraphEdge
from oparel.graph.revision import graph_revision
from oparel.relationships.application import (
    RelationshipChangeResult,
    confirm_relationship_use_case,
    decide_relationship_use_case,
)
from oparel.runtime import OparelRuntime
from oparel.ui._parse import optional_string, require_string, string_list
from oparel.ui.contracts import UIFailure
from oparel.ui.payloads._ids import browser_id
from oparel.ui.payloads.graph import edge_payload
from oparel.workspaces.application import (
    decide_workspace_relationship_use_case,
    load_workspace_use_case,
)


def save_grain(
    graph_name: str, payload: dict[str, Any], *, runtime: OparelRuntime | None
) -> dict[str, Any]:
    """An empty grain dismisses the open proposal; any text is a person's own statement."""
    reference = require_string(payload, "reference")
    reason = require_string(payload, "reason")
    grain = optional_string(payload.get("grain"))
    if grain is None:
        return _grain_answer(
            dismiss_grain_use_case(graph_name, reference, reason=reason, runtime=runtime)
        )
    return _grain_answer(
        state_grain_use_case(graph_name, reference, grain=grain, reason=reason, runtime=runtime)
    )


def save_relationship(
    graph_name: str, payload: dict[str, Any], *, runtime: OparelRuntime | None
) -> dict[str, Any]:
    """A join a person drew counts as confirmed, and may take the place of a suggestion."""
    replaces = optional_string(payload.get("replaces"))
    result = confirm_relationship_use_case(
        graph_name,
        from_references=string_list(payload, "from"),
        to_references=string_list(payload, "to"),
        reason=require_string(payload, "reason"),
        replaces=_edge(graph_name, replaces, runtime).id if replaces else None,
        runtime=runtime,
    )
    return _edge_answer(result, graph_name)


def decide_browser_relationship(
    graph_name: str, payload: dict[str, Any], *, runtime: OparelRuntime | None
) -> dict[str, Any]:
    edge = _edge(graph_name, require_string(payload, "id"), runtime)
    return _edge_answer(decide_relationship_use_case(
        graph_name,
        edge_id=edge.id,
        state=require_string(payload, "state"),
        reason=require_string(payload, "reason"),
        runtime=runtime,
    ), graph_name)


def decide_browser_workspace_relationship(
    workspace: str,
    payload: dict[str, Any],
    *,
    graph_names: tuple[str, ...],
    runtime: OparelRuntime | None,
) -> dict[str, Any]:
    """A join between two databases belongs to the workspace, not to one graph.

    There is no graph revision to compare, so the answer names the state it was given to.
    """
    prefix = f"workspace::{workspace}::"
    identifier = require_string(payload, "id")
    known = next((
        item for item in load_workspace_use_case(workspace, runtime=runtime).relationships
        if identifier == prefix + item.id
        and item.source.graph in graph_names and item.target.graph in graph_names
    ), None)
    if known is None:
        raise UIFailure("relationship_outside_scope", "This join is outside the UI scope.")
    if known.state != require_string(payload, "expected_state"):
        raise UIFailure(
            "stale_graph",
            "This join was decided after this page was loaded. Reload before saving.",
            status=409,
        )
    result = decide_workspace_relationship_use_case(
        workspace, identifier.removeprefix(prefix), state=require_string(payload, "state"),
        reason=require_string(payload, "reason"), runtime=runtime,
    )
    return {"id": identifier, "state": result.relationship.state}


def relationship_evidence(
    graph_name: str, identifier: str, *, runtime: OparelRuntime | None
) -> dict[str, Any]:
    """Row counts of earlier discovery runs for one join, or an empty list."""
    graph = load_graph_use_case(graph_name, runtime=runtime)
    edge = _find(graph, identifier)
    nodes = graph.node_by_id()

    def references(side: str, node_id: str) -> tuple[str, ...]:
        names = edge.metadata.get(f"{side}_fields") or [edge.metadata.get(f"{side}_field")]
        node = nodes[node_id]
        if node.type == "field":
            node = nodes[str(node.metadata["object_id"])]
        return tuple(f"{node.label}.{name}" for name in names)

    return {"evidence": list(join_evidence_use_case(
        graph_name,
        source_fields=references("from", edge.source_id),
        target_fields=references("to", edge.target_id),
        runtime=runtime,
    ))}


def _grain_answer(result: AnnotationReviewResult) -> dict[str, Any]:
    node = result.record.node
    names = frozenset(
        item.label for item in result.graph.nodes
        if item.type == "field" and item.metadata.get("object_id") == node.id
    )
    return {
        "grain": node.metadata.get("grain"),
        "grain_review": grain_payload(node, names),
        "revision": graph_revision(result.graph),
    }


def _edge_answer(result: RelationshipChangeResult, graph_name: str) -> dict[str, Any]:
    return {
        "edge": edge_payload(result.edge, result.graph.node_by_id(), graph_name),
        "revision": graph_revision(result.graph),
    }


def _edge(graph_name: str, identifier: str, runtime: OparelRuntime | None) -> GraphEdge:
    return _find(load_graph_use_case(graph_name, runtime=runtime), identifier)


def _find(graph: GraphDocument, identifier: str) -> GraphEdge:
    for edge in graph.edges:
        if edge.type in {"foreign_key", "relationship_candidate"} and (
            browser_id(graph.name, edge.id) == identifier
        ):
            return edge
    raise UIFailure("relationship_not_found", "This join no longer exists.", status=404)
