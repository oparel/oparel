"""Connect local semantic sources and infer editable starter mappings."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from oparel.active_scope import resolve_active_scope
from oparel.runtime import OparelRuntime, resolve_runtime
from oparel.semantics.application import (
    SemanticImportResult,
    import_semantic_use_case,
    read_import_source,
)
from oparel.semantics.bindings import bind_semantic_models
from oparel.semantics.bridge_application import _bridge_lock
from oparel.semantics.declarative import MappingInput, read_rows
from oparel.semantics.drift import save_baseline
from oparel.semantics.errors import SemanticFailure
from oparel.semantics.glossary import invalid, json_selector
from oparel.semantics.readers import FORMATS, normalize_semantic_format
from oparel.semantics.source import read_semantic_source
from oparel.semantics.structured import load_structured_mapping


def init_mapping_use_case(path: Path) -> dict[str, object]:
    source = read_semantic_source(path, suffixes=frozenset())
    text = source.only_file(format_name="Glossary").content.lstrip("\ufeff")
    kind = {
        ".csv": "csv",
        ".json": "json",
        ".md": "markdown",
        ".markdown": "markdown",
        ".xml": "xml",
    }.get(path.suffix.lower())
    if not kind:
        raise invalid("Expected a CSV, JSON, XML or Markdown file.")
    selector = json_selector(text) if kind == "json" else ""
    delimiter = ","
    if kind == "csv":
        try:
            delimiter = (
                csv.Sniffer().sniff(text[:4096].replace("\r\n", "\n"), delimiters=",;\t|").delimiter
            )
        except csv.Error as exc:
            raise invalid("Cannot infer CSV delimiter. Supply a mapping.") from exc
    rows = read_rows(source, MappingInput(path.name, kind, delimiter, selector))
    if not rows:
        raise invalid("A starter mapping needs at least one row.")
    keys = {key.lstrip("@").lower(): key for key in rows[0]}

    def find(*aliases: str) -> str:
        return next((keys[k] for k in aliases if k in keys), "")

    label = find("name", "label", "metric", "title", "term", "kennzahl", "name_de")
    identity = find("id", "key", "code", "metric_id", "kennzahl_id") or label
    if not identity:
        raise invalid("Cannot infer identity. Supply a mapping with identity and fields.name.")
    fields = {
        "name": label or identity,
        "description": find("description", "definition", "desc", "comment", "beschreibung")
        or "description",
        "synonyms": find("synonyms", "aliases"),
        "expression": find("expression", "formula", "expr", "formel"),
        "aggregation": find("aggregation", "source_aggregation"),
        "unit": find("unit", "einheit"),
        "owner": find("owner"),
    }
    binding = {
        "object": find("table", "object", "table_name", "tabelle"),
        "field": find("column", "field", "column_name", "spalte"),
    }
    spec = {"file": path.name, "kind": kind}
    if selector:
        spec["selector"] = selector
    if kind == "csv":
        spec["delimiter"] = delimiter
    mapping = {
        "source_id": path.stem,
        "input": spec,
        "identity": [identity],
        "fields": {k: v for k, v in fields.items() if v},
        "binding": {k: v for k, v in binding.items() if v},
        "write": {"allow": ["description", "synonyms"]},
    }
    output = path.with_name(path.name + ".mapping.json")
    try:
        with output.open("x", encoding="utf-8") as handle:
            json.dump(mapping, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    except OSError as exc:
        raise SemanticFailure(
            "semantic_mapping_write_failed", f"Cannot create {output}: {exc.strerror}"
        ) from exc
    return {"path": str(output), "mapping": mapping, "rows": len(rows)}


def _detect(path: Path) -> str:
    suffixes = frozenset(s for fmt in FORMATS for s in fmt.suffixes)
    files = read_semantic_source(path, suffixes=suffixes).files
    if any(re.search(r"(?:^|[/.])mapping\.(?:ya?ml|json)$", f.path, re.I) for f in files):
        return "declarative"
    formats = set()
    for item in files:
        ext = Path(item.path).suffix.lower()
        if ext in {".yaml", ".yml", ".json"}:
            root = load_structured_mapping(
                item.content, error_code="semantic_format_unknown", label="Semantic source"
            )
            for fmt, signature in (
                ("apache-ossie", {"datasets", "semantic_model", "ontology"}),
                ("cube", {"cubes", "views"}),
                ("metricflow", {"semantic_models", "models"}),
                ("sml", {"object_type"}),
                ("snowflake", {"tables"}),
                ("model-bim", {"model"}),
            ):
                if signature.intersection(root):
                    formats.add(fmt)
        else:
            formats.update(f.name for f in FORMATS if ext in f.suffixes and f.name != "declarative")
    if len(formats) != 1:
        raise SemanticFailure(
            "semantic_format_unknown",
            "Cannot identify one semantic format.",
            hint="Use --source-format or run oparel semantic init-mapping FILE.",
        )
    return formats.pop()


def _graph(
    rt: OparelRuntime, path: Path, name: str, fmt: str, graph: str | None, workspace: str | None
) -> str:
    scope = resolve_active_scope(graph=graph, workspace=workspace, runtime=rt)
    assert scope
    if scope.kind == "graph":
        return scope.name
    ws = rt.workspace_store().load(scope.name)
    graphs = sorted({g for system in ws.systems for g in system.graphs})
    if len(graphs) == 1:
        return graphs[0]
    doc = read_import_source(name, path, fmt, None, ())
    candidates = []
    for g in graphs:
        models = bind_semantic_models(doc.models, rt.graph_store().load(g), [])
        ids = [d.graph_node_id for m in models for d in m.datasets]
        if ids and all(ids):
            candidates.append(g)
    if len(candidates) == 1:
        return candidates[0]
    raise SemanticFailure(
        "semantic_graph_ambiguous",
        f"Workspace {scope.name} has {len(candidates)} matching graphs.",
        hint="Pass --graph NAME or --unbound. Candidates: " + ", ".join(candidates[:8]),
    )


def connect_use_case(
    source: Path,
    *,
    name: str | None = None,
    format_name: str | None = None,
    graph: str | None = None,
    workspace: str | None = None,
    unbound: bool = False,
    runtime: OparelRuntime | None = None,
) -> SemanticImportResult:
    rt = resolve_runtime(runtime)
    if unbound and (graph or workspace):
        raise SemanticFailure("invalid_semantic_binding", "Choose --unbound or a scope.")
    sidecar = source.with_name(source.name + ".mapping.json") if source.name else None
    if not format_name and sidecar and sidecar.is_file():
        source = sidecar
    fmt = normalize_semantic_format(format_name) if format_name else _detect(source)
    stem = source.resolve().name.removesuffix(".mapping.json")
    name = name or re.sub("[^A-Za-z0-9_.-]+", "-", Path(stem).stem).strip("-._")
    with _bridge_lock(rt):
        store = rt.semantic_import_store()
        if store.exists(name):
            old = store.load(name)
            if unbound and old.graph_name:
                raise SemanticFailure(
                    "semantic_import_graph_mismatch",
                    "Use semantic bind --unbound to remove a binding.",
                )
            if not old.origin or old.origin.path != str(source.resolve()) or old.format_name != fmt:
                raise SemanticFailure(
                    "semantic_import_exists", f"Choose a distinct --name for {source.name}."
                )
        selected = None if unbound else _graph(rt, source, name, fmt, graph, workspace)
        result = import_semantic_use_case(
            name, source_path=source, format_name=fmt, graph_name=selected, runtime=rt
        )
        if selected:
            save_baseline(rt, result.document, rt.graph_store().load(selected))
        return result
