"""Connected semantic layers for the browser: what they describe and what a sync would write.

Everything is read from the stored imports and the shared sync use case. A write names the changes
the person was looking at and is refused when they are not the ones it would make.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from functools import cache, partial
from pathlib import PurePath
from typing import Any

from oparel.errors import OparelError
from oparel.graph.contracts import GraphDocument, GraphNode
from oparel.graph.revision import graph_revision
from oparel.runtime import OparelRuntime, resolve_runtime
from oparel.semantics.application import (
    list_semantic_imports_use_case,
    load_semantic_import_use_case,
    plan_semantic_refresh_use_case,
)
from oparel.semantics.contracts import SemanticImportDocument
from oparel.semantics.dependencies import metric_local_name
from oparel.semantics.drift import drift_use_case
from oparel.semantics.fingerprints import canonical_sha256
from oparel.semantics.model import (
    SemanticDataset,
    SemanticField,
    SemanticMetric,
    SemanticModel,
    model_targets,
    target_label,
)
from oparel.semantics.readers import FORMATS
from oparel.semantics.sync_application import sync_use_case

_WRITEBACK = {item.name: frozenset(item.writeback) for item in FORMATS}
# Fills blanks and adds new columns; it never replaces a text and never publishes a draft.
_POLICY = "auto-safe"
_Nodes = Callable[[], dict[str, GraphNode]]


def browser_semantic_layers(
    graph_names: Iterable[str], *, runtime: OparelRuntime | None
) -> dict[str, object]:
    """Every layer of the scope with its terms and the tables they stand on."""
    wanted = set(graph_names)
    store = resolve_runtime(runtime).graph_store()

    @cache
    def nodes(graph_name: str) -> dict[str, GraphNode]:
        return store.load(graph_name).node_by_id()

    layers = [
        _summary(document, runtime, partial(nodes, document.graph_name or ""))
        for document in list_semantic_imports_use_case(runtime=runtime)
        if document.graph_name in wanted
    ]
    return {"layers": layers}


def _summary(
    document: SemanticImportDocument, runtime: OparelRuntime | None, nodes: _Nodes
) -> dict[str, object]:
    drift, issue = _drift(document, runtime)
    broken = set(drift.get("affected_metrics", ()))
    unsure = set(drift.get("unknown_metrics", ()))
    return {
        "name": document.name,
        "graph": document.graph_name,
        "format": document.format_name,
        "file": PurePath(document.origin.path).name if document.origin else None,
        "writable": bool(document.origin and _WRITEBACK.get(document.format_name)),
        "issue": issue,
        "datasets": [
            {
                "id": dataset.id,
                "name": dataset.label or dataset.name,
                "description": dataset.description or "",
                "object_id": dataset.graph_node_id,
                "fields": len(dataset.fields),
            }
            for model in document.models
            for dataset in model.datasets
        ],
        "terms": [
            {
                "id": metric.id,
                "name": metric.label or metric_local_name(metric),
                "description": metric.description or "",
                "formula": metric.expressions[0].expression if metric.expressions else "",
                "object_ids": _tables_of(metric, model, nodes),
                "measure": _measure(metric, model),
                "broken": metric.name in broken,
                "unsure": metric.name in unsure,
            }
            for model in document.models
            for metric in model.metrics
        ],
        "breaks": sum(_breaks(item) for item in _changes(drift)),
    }


def _drift(
    document: SemanticImportDocument, runtime: OparelRuntime | None
) -> tuple[dict[str, Any], str | None]:
    try:
        return drift_use_case(document.name, runtime=runtime), None
    except OparelError as exc:
        return {}, str(exc)


def _changes(drift: dict[str, Any]) -> list[dict[str, Any]]:
    return list(drift.get("changes", ()))


def _breaks(change: dict[str, Any]) -> bool:
    return bool(change["kind"] != "new_physical_field")


def _measure(metric: SemanticMetric, model: SemanticModel) -> dict[str, str] | None:
    """The table a measure belongs to, and its name there: what the lineage of columns calls it."""
    owner = next((item for item in model.datasets if item.name == metric.dataset), None)
    if owner is None or owner.graph_node_id is None:
        return None
    return {"name": metric.name, "object_id": owner.graph_node_id}


def _tables_of(metric: SemanticMetric, model: SemanticModel, nodes: _Nodes) -> list[str]:
    """The tables under a metric: its own dataset and those of every column it is made of.

    A column is named by a field of the same layer or, in a glossary, by the column itself.
    """
    datasets = {item.name: item for item in model.datasets}
    owner = {field.id: item for item in model.datasets for field in item.fields}
    metrics = {item.id: item for item in model.metrics}
    found: dict[str, None] = {}
    queue, seen = [metric], {metric.id}
    while queue:
        current = queue.pop(0)
        sources = [datasets.get(current.dataset or "")]
        columns: list[str | None] = []
        for dependency in current.dependencies:
            field_owner = owner.get(dependency.target_id or "")
            sources.append(field_owner)
            if dependency.graph_node_id and not field_owner:
                columns.append(_object_of(nodes().get(dependency.graph_node_id)))
            other = metrics.get(dependency.target_id or "")
            if other and other.id not in seen:
                seen.add(other.id)
                queue.append(other)
        for dataset in sources:
            if dataset and dataset.graph_node_id:
                found.setdefault(dataset.graph_node_id)
        for table in columns:
            if table:
                found.setdefault(table)
    return list(found)


def browser_semantic_layer(
    name: str, graph: GraphDocument, *, runtime: OparelRuntime | None
) -> dict[str, object]:
    """One layer in detail: broken columns, what is ready to write, what waits, what it offers."""
    document = load_semantic_import_use_case(name, runtime=runtime)
    drift, issue = _drift(document, runtime)
    item: dict[str, Any] = {}
    moved = False
    if document.origin:
        try:
            # The file may have been edited since Oparel last read it. Its words of today count.
            refresh = plan_semantic_refresh_use_case(name, runtime=runtime)
            moved = refresh.document.snapshot.sha256 != document.snapshot.sha256
            document = refresh.document
            item = dict(sync_use_case(name, policy=_POLICY, runtime=runtime).items[0])
        except (OparelError, OSError) as exc:
            issue = str(exc)
    nodes = graph.node_by_id()
    targets = {target.id: target for _, target in model_targets(document.models)}
    ready = [
        {
            **_place(change["target_id"], document, nodes),
            "text": change["after"],
            "what": change["field"],
            "source": "database" if change["reason"].startswith("observed") else "oparel",
        }
        for change in item.get("changes", ())
    ] + [
        {
            "name": addition["name"],
            "object_id": _object_of(nodes.get(addition["node_id"])),
            "node_id": addition["node_id"],
            "text": addition["description"] or "",
            "what": "column",
            "source": "database",
            "data_type": addition["data_type"],
            "role": addition["role"].rstrip("s").replace("_", " "),
        }
        for addition in item.get("additions", ())
    ]
    planned = {change["target_id"] for change in item.get("changes", ())}
    waiting, offers = _open_texts(document, nodes, planned)
    return {
        "layer": _summary(document, runtime, lambda: nodes),
        "issue": issue,
        "moved": moved,
        "revision": graph_revision(graph),
        "plan": _plan(item),
        "limit": 25,
        "breaks": [
            {
                "kind": change["kind"],
                "column": change["label"].rsplit(".", 1)[-1],
                "object_id": _object_of(nodes.get(change["node_id"]))
                or _dataset_table(document, change),
                "before": change["before"],
                "after": change["after"],
                "terms": _terms_on(document, change, drift),
            }
            for change in _changes(drift)
            if _breaks(change)
        ],
        "ready": ready,
        "waiting": waiting,
        "offers": offers,
        "held": [
            {
                "name": getattr(
                    targets.get(row["target_id"]), "name", row["target_id"].rsplit(":", 1)[-1]
                ),
                "reason": row["reason"],
            }
            for row in item.get("skipped", ())
        ],
        "diff": list(item.get("diff", ())),
    }


def write_semantic_layer(
    name: str, plan: str, *, runtime: OparelRuntime | None
) -> dict[str, object]:
    """Write exactly the reviewed changes, or nothing."""
    item = sync_use_case(
        name, apply=True, policy=_POLICY, reviewed=plan, runtime=runtime
    ).items[0]
    return {"status": item["status"], "count": item["count"], "receipt": item.get("receipt")}


def _plan(item: dict[str, Any]) -> str | None:
    diff = item.get("diff")
    return canonical_sha256(diff) if diff else None


def _object_of(node: GraphNode | None) -> str | None:
    if node is None:
        return None
    owner = node.metadata.get("object_id") if node.type == "field" else node.id
    return owner if isinstance(owner, str) else None


def _place(
    target_id: str, document: SemanticImportDocument, nodes: dict[str, GraphNode]
) -> dict[str, object]:
    target = next(item for _, item in model_targets(document.models) if item.id == target_id)
    node = nodes.get(_bound(target) or "")
    return {
        "name": target_label(target) or target_id.rsplit(":", 1)[-1],
        "node_id": node.id if node else None,
        "object_id": _object_of(node),
    }


def _bound(target: object) -> str | None:
    """The one column or table a described element stands for; a calculation stands for none."""
    if isinstance(target, SemanticDataset | SemanticField):
        return target.graph_node_id
    if isinstance(target, SemanticMetric) and not (
        target.expressions or target.source_aggregation or target.filters
    ):
        nodes = {item.graph_node_id for item in target.dependencies}
        return nodes.pop() if len(nodes) == 1 else None
    return None


def _open_texts(
    document: SemanticImportDocument, nodes: dict[str, GraphNode], planned: set[str]
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Drafts the layer could use once a person confirms them, and texts Oparel could learn."""
    waiting: list[dict[str, object]] = []
    offers: list[dict[str, object]] = []
    allowed = _WRITEBACK.get(document.format_name, frozenset())
    seen: set[str] = set()
    for kind, target in model_targets(document.models):
        node = nodes.get(_bound(target) or "")
        if node is None or node.id in seen or target.id in planned:
            continue
        note = node.annotation
        draft = note.description.strip() if note and note.description else ""
        if note and note.state == "validated":
            continue
        row = {
            "name": target_label(target) or target.id.rsplit(":", 1)[-1],
            "node_id": node.id,
            "object_id": _object_of(node),
        }
        if target.description:
            # A comment that came from the database is not something new to learn.
            if target.description.strip() not in {draft, *_observed(node)}:
                seen.add(node.id)
                offers.append({**row, "text": target.description.strip(), "draft": draft})
        elif (
            draft
            and note is not None
            and note.state != "rejected"
            and "description" in allowed
            and (document.format_name != "declarative" or kind == "metric")
        ):
            seen.add(node.id)
            waiting.append({**row, "text": draft})
    return waiting, offers


def _observed(node: GraphNode) -> set[str]:
    texts = (node.metadata.get(key) for key in ("technical_description", "comment", "description"))
    return {text.strip() for text in texts if isinstance(text, str)}


def _dataset_table(document: SemanticImportDocument, change: dict[str, Any]) -> str | None:
    for model in document.models:
        for dataset in model.datasets:
            if change["target_id"] in {dataset.id, *(field.id for field in dataset.fields)}:
                return dataset.graph_node_id
    return None


def _terms_on(
    document: SemanticImportDocument, change: dict[str, Any], drift: dict[str, Any]
) -> list[str]:
    """The metrics that count on one changed column, directly or through another metric."""
    hit = {*drift.get("affected_metrics", ()), *drift.get("unknown_metrics", ())}
    metrics = [metric for model in document.models for metric in model.metrics]
    reached = {change["target_id"], change["node_id"]} - {None}
    names: list[str] = []
    for _ in metrics:
        found = [
            metric
            for metric in metrics
            if metric.id not in reached and any(
                d.target_id in reached or d.graph_node_id in reached for d in metric.dependencies
            )
        ]
        if not found:
            break
        reached.update(metric.id for metric in found)
        names.extend(
            metric.label or metric_local_name(metric) for metric in found if metric.name in hit
        )
    return names
