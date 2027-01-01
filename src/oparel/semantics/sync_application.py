"""Preview, verify and optionally publish one scoped batch of semantic updates."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from contextlib import nullcontext
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from oparel.active_scope import resolve_active_scope
from oparel.errors import OparelError
from oparel.graph.contracts import GraphDocument
from oparel.runtime import OparelRuntime, resolve_runtime
from oparel.semantics.additions import Addition, extend_fields
from oparel.semantics.application import (
    carry_local_state,
    plan_semantic_refresh_use_case,
    read_import_source,
)
from oparel.semantics.bridge_application import _bridge_lock, check_refresh_targets
from oparel.semantics.contracts import SemanticImportDocument
from oparel.semantics.drift import changes, save_baseline
from oparel.semantics.errors import SemanticFailure
from oparel.semantics.fingerprints import canonical_sha256, target_binding, target_definition
from oparel.semantics.model import SemanticField, SemanticMetric, model_targets, target_label
from oparel.semantics.policy import SemanticBridgePolicy, policy_use_case, select_edits
from oparel.semantics.readers import read_semantic_import
from oparel.semantics.source import SemanticSourceBundle, SemanticSourceFile
from oparel.semantics.writeback import (
    WritebackProposal,
    build_proposal,
    file_sha256,
    snapshot_files,
    unified_diff,
    write_source_files,
)


@dataclass(frozen=True, slots=True)
class SyncResult:
    mode: str
    policy: str | None
    items: tuple[dict[str, object], ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "mode": self.mode,
            "policy": self.policy,
            "items": list(self.items),
            "count": len(self.items),
        }


def _verify(
    doc: SemanticImportDocument,
    graph: GraphDocument | None,
    files: dict[str, str],
    proposal: WritebackProposal,
    added: list[Addition],
) -> SemanticImportDocument:
    bundle = SemanticSourceBundle(tuple(SemanticSourceFile(k, v) for k, v in files.items()))
    parsed = read_semantic_import(
        doc.name,
        graph=graph,
        source=bundle,
        format_name=doc.format_name,
        overrides=doc.binding_overrides,
        origin=doc.origin,
    )
    error = SemanticFailure(
        "semantic_writeback_unverified",
        "An unexpected definition, diagnostic, binding or documentation change blocked sync.",
    )
    if not parsed.complete or Counter(d.code for d in parsed.diagnostics) - Counter(
        d.code for d in doc.diagnostics
    ):
        raise error
    before = {t.id: t for _, t in model_targets(doc.models)}
    after = {t.id: t for _, t in model_targets(parsed.models)}
    allowed = {a.target_id for a in added} | {a.metric_id for a in added if a.metric_id}
    if set(after) - set(before) != allowed or not set(before) <= set(after):
        raise error
    updates = {(c.target_id, c.field): c.after for c in proposal.changes}
    for key, t in before.items():
        current = after[key]
        if (
            target_definition(t) != target_definition(current)
            or target_binding(t) != target_binding(current)
            or target_label(t) != target_label(current)
            or current.description != updates.get((key, "description"), t.description)
            or current.synonyms != updates.get((key, "synonyms"), t.synonyms)
        ):
            raise error
    for addition in added:
        field = after[addition.target_id]
        if (
            not isinstance(field, SemanticField)
            or field.graph_node_id != addition.node_id
            or len(field.expressions) != 1
            or field.expressions[0].expression != addition.name
        ):
            raise error
        if addition.metric_id:
            metric = after[addition.metric_id]
            if (
                not isinstance(metric, SemanticMetric)
                or metric.name != addition.name
                or metric.label != addition.name
                or metric.description != addition.description
                or metric.expressions
                or metric.source_aggregation
                or metric.filters
                or metric.synonyms
                or metric.grain
                or metric.unit
                or metric.owner
                or len(metric.dependencies) != 1
                or metric.dependencies[0].graph_node_id != addition.node_id
            ):
                raise error
        elif field.description != addition.description or field.data_type != addition.data_type:
            raise error
    if (
        not added
        and parsed.fingerprints()["definition_sha256"] != doc.fingerprints()["definition_sha256"]
    ):
        raise error
    return parsed


def added_bindings(doc: SemanticImportDocument, merged: SemanticImportDocument) -> bool:
    return len(model_targets(merged.models)) > len(model_targets(doc.models))


def _check_inputs(
    rt: OparelRuntime,
    old: SemanticImportDocument,
    doc: SemanticImportDocument,
    graph: GraphDocument | None,
) -> None:
    if graph and graph != rt.graph_store().load(graph.name):
        raise SemanticFailure("stale_semantic_graph", "The graph changed during sync.")
    if (
        rt.semantic_import_store().load(doc.name) != old
        or plan_semantic_refresh_use_case(doc.name, runtime=rt).document != doc
    ):
        raise SemanticFailure("stale_semantic_source", "The import or source changed during sync.")


def _publish(
    rt: OparelRuntime,
    old: SemanticImportDocument,
    doc: SemanticImportDocument,
    expected: SemanticImportDocument,
    graph: GraphDocument | None,
    patch: dict[str, str],
    item: dict[str, object],
) -> None:
    store = rt.semantic_import_store()
    assert doc.origin
    path = Path(doc.origin.path)
    _check_inputs(rt, old, doc, graph)
    originals = snapshot_files(doc)
    receipt = canonical_sha256([doc.revision, expected.revision, datetime.now(UTC).isoformat()])[
        :20
    ]
    item["receipt"] = receipt
    merged = None
    receipt_path = None
    try:
        write_source_files(doc, patch)
        readback = read_import_source(doc.name, path, doc.format_name, graph, doc.binding_overrides)
        if readback != expected:
            raise SemanticFailure(
                "semantic_writeback_unverified", "Source did not match the verified patch."
            )
        merged, _, _ = carry_local_state(doc, readback)
        if store.load(doc.name) != old:
            raise SemanticFailure("stale_semantic_import", "The import changed during publication.")
        store.save(merged)
        receipt_path = store.save_record(
            doc.name,
            "receipts",
            receipt,
            {
                **item,
                "before": old.revision,
                "after": merged.revision,
                "recorded_at": datetime.now(UTC).isoformat(),
            },
        )
        if graph and added_bindings(doc, merged):
            save_baseline(rt, merged, graph)
    except Exception:
        import hashlib

        # A concurrent editor's text is never replaced during compensation.
        restore = {
            p: originals[p]
            for p, v in patch.items()
            if file_sha256(doc, p) == hashlib.sha256(v.encode()).hexdigest()
        }
        if receipt_path:
            receipt_path.unlink(missing_ok=True)
        write_source_files(doc, restore, expected=patch)
        if merged is not None and store.load(doc.name) == merged:
            store.save(old)
        raise


def _one(
    rt: OparelRuntime,
    old: SemanticImportDocument,
    policy: SemanticBridgePolicy,
    approval: str | None,
    manual: bool,
    remaining: int,
    reviewed: str | None = None,
) -> dict[str, object]:
    plan = plan_semantic_refresh_use_case(old.name, runtime=rt)
    doc = plan.document
    if not doc.complete:
        raise SemanticFailure("semantic_incomplete", "Incomplete source. Previous import retained.")
    graph = rt.graph_store().load(doc.graph_name) if doc.graph_name else None
    nodes = graph.node_by_id() if graph else {}
    check_refresh_targets(old, doc)
    drift = changes(rt, doc, graph) if graph else []
    selected, skips = select_edits(doc, nodes, policy, manual=manual)
    proposal = build_proposal(selected)
    skips.extend(proposal.skipped)
    files = snapshot_files(doc)
    files.update(proposal.patched)
    added = extend_fields(
        doc,
        files,
        drift,
        nodes,
        policy,
        skips,
        limit=remaining - len(proposal.changes) if approval else None,
    )
    original = snapshot_files(doc)
    patch = {k: v for k, v in files.items() if original[k] != v}
    total = len(added) + len(proposal.changes)
    edits = {e.target_id: e for e in selected.edits}
    item: dict[str, object] = {
        "name": doc.name,
        "graph_name": doc.graph_name,
        "format_name": doc.format_name,
        "drift": [asdict(d) for d in drift],
        "changes": [{**c.to_dict(), "reason": edits[c.target_id].reason} for c in proposal.changes],
        "additions": [asdict(a) for a in added],
        "skipped": [s.to_dict() for s in skips],
        "count": total,
        "diff": [unified_diff(k, original[k], v) for k, v in patch.items()],
        "source_changes": plan.changes.to_dict() if plan.changes else None,
        "dropped": list(plan.dropped),
        "status": "preview"
        if patch
        else "skipped"
        if skips
        else "refresh_pending"
        if plan.changed
        else "unchanged",
    }
    if reviewed is not None and canonical_sha256(item["diff"]) != reviewed:
        raise SemanticFailure(
            "stale_semantic_import",
            "The layer or the graph changed after the preview. Look at the changes again.",
        )
    if total > remaining and approval:
        raise SemanticFailure(
            "semantic_change_limit",
            f"{total} updates exceed the remaining run budget of {remaining}.",
        )
    if patch:
        expected = _verify(doc, graph, files, proposal, added)
        if approval:
            item.update(approval=approval, status="applied")
            _publish(rt, old, doc, expected, graph, patch, item)
    elif approval and plan.changed:
        _check_inputs(rt, old, doc, graph)
        rt.semantic_import_store().save(doc)
        if not skips:
            item["status"] = "refreshed"
    return item


def sync_use_case(
    name: str | None = None,
    *,
    apply: bool = False,
    policy: str | None = None,
    approval: str | None = None,
    graph: str | None = None,
    workspace: str | None = None,
    names: Sequence[str] = (),
    reviewed: str | None = None,
    runtime: OparelRuntime | None = None,
) -> SyncResult:
    """Preview or apply. With `reviewed`, the hash of the diff a person saw, nothing else passes."""
    rt = resolve_runtime(runtime)
    if approval is not None and (
        not approval.strip() or policy is not None or approval.strip().startswith("policy:")
    ):
        raise SemanticFailure(
            "invalid_semantic_approval",
            "Use a nonempty approval without a policy or reserved policy prefix.",
        )
    rules = policy_use_case(policy if policy is not None else "propose", runtime=rt)
    if apply and not approval and rules.mode != "apply":
        raise SemanticFailure(
            "semantic_approval_required",
            "Use --apply with --policy auto-safe or explicit --approval.",
        )
    if rules.mode == "observe":
        raise SemanticFailure(
            "invalid_semantic_policy", "For observation use semantic run --mode observe."
        )
    authorization = (
        approval.strip()
        if approval and apply
        else f"policy:{policy}@{canonical_sha256(rules.to_dict())}"
        if apply
        else None
    )
    wanted = {name} if name is not None else set(names)
    remaining = rules.max_changes_per_run
    items = []
    with _bridge_lock(rt) if apply else nullcontext():
        store = rt.semantic_import_store()
        allowed = None
        if not wanted or workspace or graph:
            scope = resolve_active_scope(workspace=workspace, graph=graph, runtime=rt)
            assert scope
            allowed = (
                {scope.name}
                if scope.kind == "graph"
                else {g for s in rt.workspace_store().load(scope.name).systems for g in s.graphs}
            )
        for key in sorted(wanted) if wanted else store.list():
            try:
                doc = store.load(key)
                if allowed is not None and doc.graph_name not in allowed:
                    if not wanted:
                        continue
                    raise SemanticFailure(
                        "semantic_import_not_found", "No such import in the requested scope."
                    )
                item = _one(rt, doc, rules, authorization, bool(approval), remaining, reviewed)
                count = item["count"]
                assert isinstance(count, int)
                remaining -= count
            except (OparelError, OSError) as exc:
                if name:
                    if isinstance(exc, OparelError):
                        raise
                    raise SemanticFailure("semantic_sync_failed", str(exc)) from exc
                item = {
                    "name": key,
                    "status": "failed",
                    "error": getattr(exc, "code", "semantic_sync_failed"),
                    "message": str(exc),
                }
            items.append(item)
    return SyncResult("apply" if apply else "preview", policy, tuple(items))
