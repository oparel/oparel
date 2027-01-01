"""Opt-in authorization and deterministic selection of documentation changes."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import asdict, dataclass, replace

from oparel.graph.contracts import GraphNode
from oparel.runtime import OparelRuntime, resolve_runtime
from oparel.semantics.contracts import SemanticImportDocument, SemanticSourceEdit, review_states
from oparel.semantics.dependencies import metric_local_name
from oparel.semantics.errors import SemanticFailure
from oparel.semantics.model import (
    SemanticDataset,
    SemanticField,
    SemanticMetric,
    SemanticTarget,
    model_targets,
    target_label,
)
from oparel.semantics.writeback import WritebackSkip


@dataclass(frozen=True, slots=True)
class SemanticBridgePolicy:
    mode: str = "propose"
    fill_missing_only: bool = True
    allow_fields: tuple[str, ...] = ("description", "synonyms", "additive_fields")
    allow_target_kinds: tuple[str, ...] = ("dataset", "field", "metric")
    max_changes_per_run: int = 25
    require_unambiguous_binding: bool = True
    reject_synonym_collisions: bool = True
    allow_drafts: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            **asdict(self),
            "contract_version": "oparel.semantic_policy.v0.1",
            "allow_fields": list(self.allow_fields),
            "allow_target_kinds": list(self.allow_target_kinds),
        }

    @classmethod
    def from_dict(cls, data: object) -> SemanticBridgePolicy:
        base = cls().to_dict()
        error = SemanticFailure(
            "invalid_semantic_policy", "Invalid policy version, limit, field or safety setting."
        )
        if not isinstance(data, dict) or set(data) - set(base):
            raise error
        opts = {**base, **data}
        if opts.pop("contract_version") != base["contract_version"] or opts["mode"] not in (
            "observe",
            "propose",
            "apply",
        ):
            raise error
        for key in (
            "require_unambiguous_binding",
            "reject_synonym_collisions",
            "fill_missing_only",
        ):
            if opts[key] is not True:
                raise error
        if (
            type(opts["max_changes_per_run"]) is not int
            or opts["max_changes_per_run"] < 1
            or type(opts["allow_drafts"]) is not bool
        ):
            raise error
        for key, valid in (
            ("allow_fields", cls().allow_fields),
            ("allow_target_kinds", cls().allow_target_kinds),
        ):
            if not isinstance(opts[key], list) or any(v not in valid for v in opts[key]):
                raise error
            opts[key] = tuple(opts[key])
        return cls(**opts)


def policy_use_case(name: str, *, runtime: OparelRuntime | None = None) -> SemanticBridgePolicy:
    if name in ("observe", "propose", "auto-safe"):
        return SemanticBridgePolicy(mode="apply" if name == "auto-safe" else name)
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", name):
        raise SemanticFailure("invalid_semantic_policy", "Expected a local policy name.")
    path = resolve_runtime(runtime).root / "semantic-policies" / (name + ".json")
    try:

        def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
            obj = dict(pairs)
            if len(obj) != len(pairs):
                raise ValueError("Duplicate policy key")
            return obj

        return SemanticBridgePolicy.from_dict(
            json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
        )
    except (OSError, ValueError) as exc:
        raise SemanticFailure("invalid_semantic_policy", f"Cannot read policy {name}.") from exc


def description(node: GraphNode, policy: SemanticBridgePolicy) -> tuple[str, str] | None:
    for key in ("technical_description", "comment", "description"):
        value = node.metadata.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip(), "observed " + key.replace("_", " ")
    ann = node.annotation
    if (
        ann
        and ann.description
        and (ann.state == "validated" or (policy.allow_drafts and ann.state == "draft"))
    ):
        return ann.description.strip(), ann.state + " annotation"
    return None


def _binding(target: SemanticTarget, targets: dict[str, SemanticTarget]) -> str | None:
    if isinstance(target, SemanticDataset | SemanticField):
        return target.graph_node_id
    if isinstance(target, SemanticMetric) and target.dependencies:
        ids = set()
        for d in target.dependencies:
            other = targets.get(d.target_id or "")
            ref = d.graph_node_id or (
                other.graph_node_id if isinstance(other, SemanticField) else None
            )
            if not ref:
                return None
            ids.add(ref)
        if len(ids) == 1:
            return ids.pop()
    return None


def normalized_term(value: str) -> str:
    return re.sub(r"[\W_]+", "", value.casefold())


def select_edits(
    doc: SemanticImportDocument,
    nodes: dict[str, GraphNode],
    policy: SemanticBridgePolicy,
    *,
    manual: bool = False,
) -> tuple[SemanticImportDocument, list[WritebackSkip]]:
    targets = {t.id: t for _, t in model_targets(doc.models)}
    states = review_states(doc)
    overlays = {e.target_id: e for e in doc.edits}
    selected = []
    skipped: list[WritebackSkip] = []
    edit: SemanticSourceEdit | None
    for edit in doc.edits:
        if edit.status != "active":
            skipped.extend(
                WritebackSkip(edit.target_id, f, edit.status, "Resolve the overlay first.")
                for f in edit.fields
            )
    for model in doc.models:
        terms: dict[str, set[str]] = defaultdict(set)
        for _, target in model_targets((model,)):
            overlay = overlays.get(target.id)
            for term in (
                target.name,
                metric_local_name(target) if isinstance(target, SemanticMetric) else "",
                target_label(target) or "",
                *target.synonyms,
                *(overlay.synonyms if overlay else ()),
            ):
                terms[normalized_term(term)].add(target.id)
        for kind, target in model_targets((model,)):
            edit = overlays.get(target.id)
            ref = _binding(target, targets)
            node = nodes.get(ref or "")
            if edit and edit.status != "active":
                continue
            if (
                not edit
                and not target.description
                and node
                and (doc.format_name != "declarative" or kind == "metric")
            ):
                # Never turn the comment of an input into the definition of a calculation.
                if isinstance(target, SemanticMetric) and (
                    target.expressions
                    or target.source_aggregation
                    or target.aggregation
                    or target.filters
                ):
                    continue
                evidence = description(node, policy)
                if evidence:
                    edit = SemanticSourceEdit(
                        target.id,
                        ("description",),
                        evidence[0],
                        target.synonyms,
                        None,
                        target.synonyms,
                        evidence[1],
                    )
            if not edit:
                continue
            allowed = []
            for field in edit.fields:
                reason = ""
                if states[target.id] in ("rejected", "stale_review"):
                    reason = states[target.id]
                elif not manual and not node:
                    reason = "unbound"
                elif kind not in policy.allow_target_kinds or field not in policy.allow_fields:
                    reason = "policy_excluded"
                elif not manual and field == "description" and target.description:
                    reason = "existing_description"
                elif field == "synonyms":
                    if not manual and edit.synonyms[: len(target.synonyms)] != target.synonyms:
                        reason = "existing_synonyms"
                    elif any(
                        terms[normalized_term(s)] - {target.id}
                        for s in edit.synonyms
                        if s not in target.synonyms
                    ):
                        reason = "synonym_collision"
                if reason:
                    skipped.append(
                        WritebackSkip(target.id, field, reason, "Source left unchanged.")
                    )
                else:
                    allowed.append(field)
            if allowed:
                selected.append(replace(edit, fields=tuple(allowed)))
    return replace(doc, edits=tuple(selected)), skipped
