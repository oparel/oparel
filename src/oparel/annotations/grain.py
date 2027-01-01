"""What one row of a table stands for: proposed with a measurement, stated by a person.

The grain text stays in ``metadata["grain"]``, where every reader already looks for it. Next to it
``metadata["grain_review"]`` keeps the measured columns and the decision, because the text of a
table and its grain are confirmed separately.
"""

from __future__ import annotations

from dataclasses import replace

from oparel.annotations.contracts import AnnotationFailure
from oparel.annotations.review import AnnotationReviewRecord, resolve_annotation_target
from oparel.annotations.states import annotation_is_visible
from oparel.graph.contracts import GraphDocument, GraphNode

GRAIN_REVIEW_KEY = "grain_review"
_MAX_GRAIN_FIELDS = 8


def propose_grain(
    graph: GraphDocument,
    reference: str,
    *,
    fields: tuple[str, ...],
    rows: int,
    distinct: int,
    reason: str,
) -> tuple[GraphDocument, AnnotationReviewRecord]:
    """Offer measured key columns. A person's own grain and an earlier refusal both stand."""
    node, resolved = _table(graph, reference)
    names = _field_names(graph, node, fields)
    if isinstance(rows, bool) or isinstance(distinct, bool) or not 0 <= distinct <= rows:
        raise AnnotationFailure(
            "invalid_grain_proposal", "Distinct rows must lie between 0 and the number of rows."
        )
    if not reason.strip():
        raise AnnotationFailure("missing_review_reason", "A grain proposal requires a reason.")
    review = _review(node)
    if confirmed_grain(node, frozenset(_labels(graph, node).values())):
        raise AnnotationFailure(
            "grain_already_confirmed",
            f"A person already confirmed what one row of {resolved} is.",
        )
    proposal = {
        "distinct": distinct, "fields": list(names), "reason": reason.strip(), "rows": rows,
        "state": "proposed",
    }
    if _own_words(node):
        proposal["grain"] = review["grain"]
    refused = review.get("state") == "rejected" and review.get("fields") == list(names)
    better = distinct == rows and review.get("distinct") != review.get("rows")
    if refused and not better:
        # Asking again needs a better measurement than the one that was turned down.
        return graph, AnnotationReviewRecord(resolved, node)
    return _replace(graph, node, resolved, {GRAIN_REVIEW_KEY: proposal})


def state_grain(
    graph: GraphDocument,
    reference: str,
    *,
    grain: str,
    reason: str,
) -> tuple[GraphDocument, AnnotationReviewRecord]:
    """A person says what one row is; the state of the table's description does not change."""
    node, resolved = _table(graph, reference)
    text = " ".join(grain.split())
    if not text or not reason.strip():
        raise AnnotationFailure("invalid_grain", "A grain and a reason must not be empty.")
    review = _review(node)
    labels = _labels(graph, node)
    # The same words about the same columns keep their measurement, however often they are saved.
    measured = (
        _measurement(review, frozenset(labels.values()))
        if text == grain_text(review.get("fields")) else {}
    ) or _named_fields(text, labels)
    return _replace(graph, node, resolved, {
        "grain": text,
        GRAIN_REVIEW_KEY: {
            **measured, "grain": text, "reason": reason.strip(), "source": "human",
            "state": "validated",
        },
    })


def dismiss_grain(
    graph: GraphDocument, reference: str, *, reason: str
) -> tuple[GraphDocument, AnnotationReviewRecord]:
    """Turn the open proposal down; the same columns are not offered again."""
    node, resolved = _table(graph, reference)
    review = _review(node)
    if review.get("state") != "proposed":
        raise AnnotationFailure(
            "grain_proposal_not_found", f"No grain proposal is open for {resolved}."
        )
    if not reason.strip():
        raise AnnotationFailure("missing_review_reason", "A review decision requires a reason.")
    return _replace(graph, node, resolved, {
        GRAIN_REVIEW_KEY: {**review, "reason": reason.strip(), "state": "rejected"},
    })


def grain_text(fields: object) -> str:
    """``one row per A, B and C``, or an empty text without columns."""
    names = [str(item) for item in fields] if isinstance(fields, (list, tuple)) else []
    if not names:
        return ""
    return f"one row per {' and '.join(filter(None, (', '.join(names[:-1]), names[-1])))}"


def confirmed_grain(node: GraphNode, field_names: frozenset[str]) -> bool:
    """Whether a person stated the grain as it reads now, over columns that still exist.

    A later edit by anyone reopens it, and so does a refresh that removes a measured column.
    """
    review = _review(node)
    return (
        review.get("state") == "validated"
        and review.get("grain") == node.metadata.get("grain")
        and (not review.get("fields") or bool(_measurement(review, field_names)))
    )


def keeps_grain(graph: GraphDocument, node: GraphNode) -> bool:
    """Whether a person's answer stands, so that no proposal and no import may replace it."""
    return confirmed_grain(node, grain_field_names(graph, node))


def visible_grain(
    node: GraphNode, field_names: frozenset[str], states: frozenset[str]
) -> str | None:
    """The grain for a reader who asks for these annotation states.

    A review of its own decides: a confirmed grain always shows, and an open offer makes the text a
    draft. Without one the grain shares the state of the annotation it was written with.
    """
    text = node.metadata.get("grain")
    if not isinstance(text, str) or not text:
        return None
    review = grain_payload(node, field_names)
    if review is None:
        # Written together with the annotation, or older than any review.
        shown = node.annotation is None or annotation_is_visible(node.annotation, states)
    else:
        shown = review["state"] == "validated" or "draft" in states
    return text if shown else None


def grain_field_names(graph: GraphDocument, node: GraphNode) -> frozenset[str]:
    """The columns a grain review is checked against; none are needed without a review."""
    return frozenset(_labels(graph, node).values()) if _review(node) else frozenset()


def grain_payload(node: GraphNode, field_names: frozenset[str]) -> dict[str, object] | None:
    """The decision for a reader, without a proposal whose columns no longer exist.

    ``reopened`` says that a person wrote these words and that they no longer count as confirmed.
    ``None`` leaves the grain to the annotation it was written with.
    """
    review = _review(node)
    found = _measurement(review, field_names)
    if confirmed_grain(node, field_names):
        return {"state": "validated", **found}
    if review.get("state") == "proposed" and found:
        return {"state": "proposed", "text": grain_text(found["fields"]), **found}
    return {"state": "reopened"} if _own_words(node) else None


def _own_words(node: GraphNode) -> bool:
    """Whether the grain still reads as a person stated it, apart from the annotation."""
    stated = _review(node).get("grain")
    return bool(stated) and stated == node.metadata.get("grain")


def _measurement(review: dict[str, object], field_names: frozenset[str]) -> dict[str, object]:
    fields = review.get("fields")
    if not isinstance(fields, list) or not fields or not set(fields) <= field_names:
        return {}
    return {key: review[key] for key in ("distinct", "fields", "rows") if key in review}


def _named_fields(text: str, labels: dict[str, str]) -> dict[str, object]:
    """The columns of a grain that names nothing but columns, for example a declared key."""
    parts = text.removeprefix("one row per ").replace(" and ", ", ").split(", ")
    fields = [labels.get(part.casefold(), "") for part in parts]
    return {"fields": fields} if all(fields) and grain_text(fields) == text else {}


def _review(node: GraphNode) -> dict[str, object]:
    value = node.metadata.get(GRAIN_REVIEW_KEY)
    return dict(value) if isinstance(value, dict) else {}


def _table(graph: GraphDocument, reference: str) -> tuple[GraphNode, str]:
    node, resolved = resolve_annotation_target(graph, reference)
    if node.type not in {"table", "view"}:
        raise AnnotationFailure("invalid_grain_target", "Only a table or view has a grain.")
    return node, resolved


def _labels(graph: GraphDocument, node: GraphNode) -> dict[str, str]:
    return {
        item.label.casefold(): item.label for item in graph.nodes
        if item.type == "field" and item.metadata.get("object_id") == node.id
    }


def _field_names(
    graph: GraphDocument, node: GraphNode, fields: tuple[str, ...]
) -> tuple[str, ...]:
    known = _labels(graph, node)
    names = tuple(known.get(item.strip().casefold(), "") for item in fields)
    if not 1 <= len(names) <= _MAX_GRAIN_FIELDS or not all(names) or len(set(names)) != len(names):
        raise AnnotationFailure(
            "invalid_grain_proposal",
            f"A grain needs one to {_MAX_GRAIN_FIELDS} different columns of {node.label}.",
        )
    return names


def _replace(
    graph: GraphDocument, node: GraphNode, reference: str, changes: dict[str, object]
) -> tuple[GraphDocument, AnnotationReviewRecord]:
    updated = replace(node, metadata={**node.metadata, **changes})
    nodes = tuple(updated if item.id == node.id else item for item in graph.nodes)
    return replace(graph, nodes=nodes), AnnotationReviewRecord(reference, updated)
