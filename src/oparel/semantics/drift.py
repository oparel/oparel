"""Compare connected datasets to observed physical columns, independent of source edits."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace

from oparel.graph.contracts import GraphDocument
from oparel.runtime import OparelRuntime, resolve_runtime
from oparel.semantics.application import list_semantic_imports_use_case
from oparel.semantics.contracts import SemanticImportDocument
from oparel.semantics.errors import SemanticFailure
from oparel.semantics.fingerprints import canonical_sha256
from oparel.semantics.impact import ImpactStart, semantic_impact
from oparel.semantics.model import SemanticDataset, SemanticField, model_targets


@dataclass(frozen=True, slots=True)
class Drift:
    kind: str
    target_id: str
    label: str
    node_id: str | None = None
    before: str | None = None
    after: str | None = None


def _key(doc: SemanticImportDocument) -> str:
    return canonical_sha256(
        [doc.graph_name, doc.format_name, doc.origin.path if doc.origin else None]
    )


def _input_key(field: SemanticField, reference: str) -> str:
    # Dependency order may change when a formula is edited.
    return "input:" + canonical_sha256([field.id, reference])


def save_baseline(rt: OparelRuntime, doc: SemanticImportDocument, graph: GraphDocument) -> None:
    """Remember the physical columns a layer knows about.

    A table that is bound for the first time brings all of its columns, so the ones the layer
    leaves out stay out. A table that is already known only gains columns the layer now uses:
    any other column that appeared since is still a change to report.
    """
    store = rt.semantic_import_store()
    key = _key(doc)
    if not doc.complete:
        return
    owners = {d.graph_node_id for m in doc.models for d in m.datasets if d.graph_node_id}
    columns = {n.id: n for n in graph.nodes if n.type == "field"}
    fields = {
        k: str(node.metadata.get("data_type") or "")
        for k, node in columns.items()
        if node.metadata.get("object_id") in owners
    }
    refs: dict[str, str] = {}
    for _, target in model_targets(doc.models):
        if isinstance(target, SemanticDataset | SemanticField) and target.graph_node_id:
            refs[target.id] = target.graph_node_id
        if isinstance(target, SemanticField):
            for dep in target.dependencies:
                if dep.kind == "column" and dep.graph_node_id:
                    refs[_input_key(target, dep.reference)] = dep.graph_node_id
    if store.record_path(doc.name, "baselines", key).exists():
        previous = store.load_record(doc.name, "baselines", key)
        original = previous.get("fields")
        prior = previous.get("bindings")
        known = previous.get("owners")
        if (
            not isinstance(original, dict)
            or not isinstance(prior, dict)
            or not isinstance(known, list)
        ):
            raise SemanticFailure("invalid_semantic_baseline", "Invalid physical field baseline.")
        linked = set(refs.values())
        fields = {
            **{
                k: v
                for k, v in fields.items()
                if k in linked or columns[k].metadata.get("object_id") not in known
            },
            **original,
        }
        owners |= set(known)
        refs = {**prior, **refs}
    store.save_record(
        doc.name, "baselines", key, {"fields": fields, "owners": sorted(owners), "bindings": refs}
    )


def changes(rt: OparelRuntime, doc: SemanticImportDocument, graph: GraphDocument) -> list[Drift]:
    return _compare(rt, doc, graph)[0]


def _compare(
    rt: OparelRuntime, doc: SemanticImportDocument, graph: GraphDocument
) -> tuple[list[Drift], dict[str, str]]:
    store = rt.semantic_import_store()
    key = _key(doc)
    fields: dict[str, str] = {}
    owners: list[str] = []
    refs: dict[str, str] = {}
    if store.record_path(doc.name, "baselines", key).exists():
        data = store.load_record(doc.name, "baselines", key)
        raw, ids = data.get("fields"), data.get("owners")
        if (
            not isinstance(raw, dict)
            or not isinstance(ids, list)
            or not all(isinstance(v, str) for v in raw.values())
        ):
            raise SemanticFailure("invalid_semantic_baseline", "Invalid physical field baseline.")
        bindings = data.get("bindings")
        if not isinstance(bindings, dict) or not all(isinstance(v, str) for v in bindings.values()):
            raise SemanticFailure("invalid_semantic_baseline", "Invalid binding baseline.")
        refs = bindings
        fields = raw
        owners = ids
    nodes = graph.node_by_id()
    result = []
    for model in doc.models:
        for dataset in model.datasets:
            parent = dataset.graph_node_id or refs.get(dataset.id)
            if not parent:
                continue
            if parent not in nodes:
                result.append(Drift("missing_physical_object", dataset.id, dataset.name, parent))
                continue
            bound: set[str] = set()
            for f in dataset.fields:
                direct = f.graph_node_id or (refs.get(f.id) if not f.dependencies else None)
                inputs = {direct} if direct else set()
                for dep in f.dependencies:
                    if dep.kind == "column":
                        ref = dep.graph_node_id or refs.get(_input_key(f, dep.reference))
                        if ref:
                            inputs.add(ref)
                bound.update(inputs)
                label = dataset.name + "." + f.name
                for node_id in sorted(inputs):
                    if node_id not in nodes:
                        result.append(Drift("missing_physical_field", f.id, label, node_id))
                        continue
                    # A computed output type says nothing about the type of its inputs.
                    before = fields.get(node_id, f.data_type if node_id == direct else None)
                    after = str(nodes[node_id].metadata.get("data_type") or "")
                    if before and after and before.casefold() != after.casefold():
                        result.append(Drift("type_changed", f.id, label, node_id, before, after))
            if parent in owners and dataset.graph_node_id:
                for n in graph.nodes:
                    if (
                        n.type == "field"
                        and n.metadata.get("object_id") == parent
                        and n.id not in fields
                        and n.id not in bound
                    ):
                        result.append(
                            Drift(
                                "new_physical_field",
                                dataset.id,
                                dataset.name + "." + n.label,
                                n.id,
                                after=str(n.metadata.get("data_type") or ""),
                            )
                        )
    return result, refs


def _restore_field(field: SemanticField, lost: dict[str, str]) -> SemanticField:
    return replace(
        field,
        graph_node_id=field.graph_node_id
        or (lost.get(field.id) if not field.dependencies else None),
        dependencies=tuple(
            replace(dep, graph_node_id=lost.get(_input_key(field, dep.reference)))
            if dep.kind == "column" and not dep.graph_node_id
            else dep
            for dep in field.dependencies
        ),
    )


def drift_use_case(name: str, *, runtime: OparelRuntime | None = None) -> dict[str, object]:
    rt = resolve_runtime(runtime)
    doc = rt.semantic_import_store().load(name)
    items, refs = (
        _compare(rt, doc, rt.graph_store().load(doc.graph_name)) if doc.graph_name else ([], {})
    )
    starts = tuple(
        ImpactStart(
            i.node_id,
            "object" if i.kind == "missing_physical_object" else "field",
            i.label,
            "schema",
            i.kind,
            column_level=i.kind != "missing_physical_object",
        )
        for i in items
        if i.node_id
    )
    # Observation may already have cleared a lost binding. Restore it only in the
    # impact projection so a broken column can still explain the affected metric.
    missing_ids = {i.node_id for i in items if i.kind.startswith("missing_")}
    lost = {key: value for key, value in refs.items() if value in missing_ids}
    if lost:
        doc = replace(
            doc,
            models=tuple(
                replace(
                    m,
                    datasets=tuple(
                        replace(
                            d,
                            graph_node_id=lost.get(d.id, d.graph_node_id),
                            fields=tuple(_restore_field(f, lost) for f in d.fields),
                        )
                        for d in m.datasets
                    ),
                )
                for m in doc.models
            ),
        )
    impact = semantic_impact(doc.graph_name or "", (doc,), starts)
    missing = [
        t.id
        for k, t in model_targets(doc.models)
        if k in {"metric", "field", "dataset"}
        and not t.description
        and (doc.format_name != "declarative" or k == "metric")
    ]
    return {
        "name": name,
        "graph": doc.graph_name,
        "changes": [asdict(i) for i in items],
        "affected_metrics": [m.name for m in impact.bucket("affected") if m.kind == "metric"],
        "unknown_metrics": [m.name for m in impact.bucket("unknown") if m.kind == "metric"],
        "undocumented_target": missing,
        "conflicts": sum(e.status in {"conflict", "orphaned"} for e in doc.edits),
    }


def layer_summary_use_case(
    graphs: tuple[str, ...], *, runtime: OparelRuntime
) -> list[dict[str, object]]:
    return [
        drift_use_case(doc.name, runtime=runtime)
        for doc in list_semantic_imports_use_case(runtime=runtime)
        if doc.graph_name in graphs
    ]


def object_layers_use_case(
    graph: GraphDocument, object_id: str, *, runtime: OparelRuntime
) -> list[dict[str, object]]:
    layers: list[dict[str, object]] = []
    fields = {n.id for n in graph.nodes if n.metadata.get("object_id") == object_id}
    for doc in list_semantic_imports_use_case(graph_name=graph.name, runtime=runtime):
        for model in doc.models:
            for d in model.datasets:
                if d.graph_node_id == object_id:
                    layers.append(
                        {
                            "name": doc.name,
                            "dataset": d.name,
                            "fields": [f.name for f in d.fields if f.graph_node_id in fields],
                            "metrics": [
                                m.name
                                for m in model.metrics
                                if m.dataset == d.name
                                or any(dep.graph_node_id in fields for dep in m.dependencies)
                            ],
                        }
                    )
    return layers
