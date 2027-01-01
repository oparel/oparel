"""Narrow additive patches for newly observed columns of an existing bound dataset."""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, replace

from oparel.graph.contracts import GraphNode
from oparel.semantics.contracts import SemanticImportDocument
from oparel.semantics.declarative import load_mapping
from oparel.semantics.dependencies import sole_column
from oparel.semantics.drift import Drift
from oparel.semantics.errors import SemanticFailure
from oparel.semantics.model import SemanticDataset, model_targets
from oparel.semantics.policy import SemanticBridgePolicy, description, normalized_term
from oparel.semantics.reader_support import target_id
from oparel.semantics.source import SemanticSourceBundle, SemanticSourceFile
from oparel.semantics.spans import (
    csv_header,
    insertion_point,
    line_column,
    parse_spans,
    render_csv_row,
    resolve_pointer,
)
from oparel.semantics.writeback import WritebackSkip


@dataclass(frozen=True, slots=True)
class Addition:
    target_id: str
    name: str
    node_id: str
    data_type: str
    role: str
    description: str | None
    metric_id: str | None = None


def _insert(
    text: str, dataset: SemanticDataset, group: str, entry: dict[str, object], json_source: bool
) -> str | None:
    root = parse_spans(text, json_source=json_source)
    parent = resolve_pointer(root, dataset.source_reference)
    if not parent or parent.kind != "mapping" or text.startswith("&", parent.start):
        return None
    sequence = parent.value_of(group)
    value = json.dumps(entry, ensure_ascii=False)
    if sequence is None:
        point = insertion_point(text, parent, json_style=json_source)
        if not point:
            return None
        pos = point.position
        addition = point.before + json.dumps(group) + ": [" + value + "]" + point.after
    elif sequence.kind != "sequence" or text.startswith("&", sequence.start):
        return None
    elif sequence.flow:
        pos = sequence.start + 1
        addition = value + (", " if sequence.items else "")
    else:
        pos = sequence.start
        if text[pos] != "-" or text[text.rfind("\n", 0, pos) + 1 : pos].strip():
            return None
        nl = "\r\n" if "\r\n" in text else "\n"
        indent = " " * line_column(text, pos)
        lines = [key + ": " + json.dumps(val, ensure_ascii=False) for key, val in entry.items()]
        addition = "- " + (nl + indent + "  ").join(lines) + nl + indent
    return text[:pos] + addition + text[pos:]


def _append_row(
    files: dict[str, str], dataset: SemanticDataset, field: Addition
) -> Addition | None:
    mapping = load_mapping(
        SemanticSourceBundle(tuple(SemanticSourceFile(k, v) for k, v in files.items()))
    )
    spec = mapping.input
    if not (
        mapping.add_fields
        and mapping.binding_object
        and mapping.binding_field
        and len(mapping.identity) == 1
    ):
        return None
    if mapping.binding_object in (
        mapping.identity[0],
        mapping.attributes["name"],
        mapping.binding_field,
    ):
        return None
    row = {
        mapping.identity[0]: field.name,
        mapping.attributes["name"]: field.name,
        mapping.binding_object: dataset.source,
        mapping.binding_field: field.name,
    }
    if "description" in mapping.attributes and "description" in mapping.write_allow:
        row[mapping.attributes["description"]] = field.description or ""
    else:
        field = replace(field, description=None)
    if any(
        key in row
        for attr, key in mapping.attributes.items()
        if attr not in {"name", "description"}
    ):
        return None
    text = files[spec.path]
    if spec.kind == "csv":
        header = csv_header(text.lstrip("\ufeff"), delimiter=spec.delimiter)
        if mapping.attributes.get("description") not in header and field.description is None:
            row.pop(mapping.attributes.get("description", ""), None)
        if not set(row) <= set(header):
            return None
        nl = "\r\n" if "\r\n" in text else "\n"
        files[spec.path] = (
            text
            + ("" if text.endswith("\n") else nl)
            + render_csv_row(
                [row.get(k, "") for k in header], delimiter=spec.delimiter, line_ending=nl
            )
        )
    elif spec.kind == "json":
        root = parse_spans(text, json_source=True)
        for key in (
            spec.selector[:-3].split(".")[1:]
            if spec.selector
            else (["rows"] if root.kind == "mapping" else [])
        ):
            child = root.child(key)
            if child is None:
                return None
            root = child
        pos = root.end - 1
        files[spec.path] = (
            text[:pos]
            + (", " if root.items else "")
            + json.dumps(row, ensure_ascii=False)
            + text[pos:]
        )
    else:
        return None
    return field


def extend_fields(
    doc: SemanticImportDocument,
    files: dict[str, str],
    drift: list[Drift],
    nodes: dict[str, GraphNode],
    policy: SemanticBridgePolicy,
    skips: list[WritebackSkip],
    *,
    limit: int | None = None,
) -> list[Addition]:
    datasets = {d.id: d for m in doc.models for d in m.datasets}
    added: list[Addition] = []
    blocked = {i.target_id.rsplit("/", 1)[0] for i in drift if i.kind == "missing_physical_field"}
    aliases = {normalized_term(s) for _, t in model_targets(doc.models) for s in t.synonyms}
    aliases.update(normalized_term(s) for edit in doc.edits for s in edit.synonyms)
    unresolved = {e.target_id for e in doc.edits if e.status != "active"}
    physical_names = (
        Counter(
            (n.metadata.get("object_id"), n.label.casefold())
            for n in nodes.values()
            if n.type == "field"
        )
        if any(i.kind == "new_physical_field" for i in drift)
        else Counter()
    )
    for change in drift:
        if change.kind != "new_physical_field" or not change.node_id:
            continue
        if limit is not None and len(added) > limit:
            raise SemanticFailure(
                "semantic_change_limit", "Updates exceed the remaining run budget."
            )
        node = nodes[change.node_id]
        d = datasets.get(change.target_id)
        code = "unsupported_insertion"
        if "additive_fields" not in policy.allow_fields or "field" not in policy.allow_target_kinds:
            code = "policy_excluded"
        elif (
            not d
            or d.id in blocked
            or d.id in unresolved
            or d.graph_node_id != node.metadata.get("object_id")
        ):
            code = "broken_binding"
        elif (
            not re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*", node.label)
            or sole_column(node.label) != node.label
        ):
            code = "unsupported_identifier"
        elif physical_names[d.graph_node_id, node.label.casefold()] != 1 or any(
            node.label.casefold() == f.name.casefold() for f in d.fields
        ):
            code = "ambiguous_identifier"
        elif d.id + "/" + target_id("field", node.label) in unresolved or (
            doc.format_name == "declarative"
            and d.id.split("/")[0] + "/" + target_id("metric", node.label) in unresolved
        ):
            code = "orphaned"
        elif normalized_term(node.label) in aliases:
            code = "synonym_collision"
        else:
            dtype = change.after or ""
            role = "dimensions"
            if re.match(r"^(date|time)", dtype, re.I):
                role = "time_dimensions"
            elif re.match(
                r"^(decimal|number|numeric|float|double|real|int|bigint)", dtype, re.I
            ) and not re.search(r"(^|_)(id|key|flag)$", node.label, re.I):
                role = "facts"
            evidence = description(node, policy) if "description" in policy.allow_fields else None
            desc = evidence[0] if evidence else None
            metric_id = (
                d.id.split("/")[0] + "/" + target_id("metric", node.label)
                if doc.format_name == "declarative"
                else None
            )
            field = Addition(
                d.id + "/" + target_id("field", node.label),
                node.label,
                node.id,
                dtype,
                role,
                desc,
                metric_id,
            )
            if doc.format_name == "declarative":
                field = replace(field, role="glossary")
                row = (
                    _append_row(files, d, field) if "metric" in policy.allow_target_kinds else None
                )
                if row:
                    added.append(row)
                    continue
            elif doc.format_name in {"snowflake", "apache-ossie"} and len(files) == 1:
                path = next(iter(files))
                entry: dict[str, object] = {"name": node.label}
                if doc.format_name == "snowflake":
                    entry.update(expr=node.label, data_type=dtype)
                else:
                    role = "fields"
                    field = replace(field, role=role)
                    entry.update(expression={"sql": node.label}, datatype=dtype)
                if desc:
                    entry["description"] = desc
                if dtype and not d.source_reference.startswith("/semantic_model/"):
                    updated = _insert(files[path], d, role, entry, path.lower().endswith(".json"))
                    if updated:
                        files[path] = updated
                        added.append(field)
                        continue
        skips.append(
            WritebackSkip(change.label, "additive_fields", code, "Column left out of the layer.")
        )
    return added
