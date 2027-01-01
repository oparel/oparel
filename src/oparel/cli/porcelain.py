"""Everyday (Porcelain) CLI commands built over Oparel's plumbing use cases.

Commands provided:
- ``oparel use``      — view, set, or clear the active workspace/graph scope
- ``oparel status``   — single-command health & inventory overview
- ``oparel ask``      — unified search + bounded context (+ optional lineage trace)
- ``oparel explore``  — inspect objects, fields, joins, and lineage in one view
- ``oparel refresh``  — refresh bound source graph(s) and optionally rebuild indexes
- ``oparel annotate`` — active-scope wrapper for annotation status, next, and batch edits
"""

from __future__ import annotations

import argparse
import difflib
import json
import shlex
import sys
from pathlib import Path
from typing import Any

from oparel.active_scope import (
    ActiveScope,
    ActiveScopeFailure,
    clear_active_scope,
    detect_target_kind,
    resolve_active_scope,
    save_active_scope,
)
from oparel.annotations.application import (
    annotation_coverage_use_case,
    edit_annotations_batch_use_case,
    plan_annotations_use_case,
)
from oparel.annotations.contracts import AnnotationFailure
from oparel.annotations.coverage import AnnotationCoverage
from oparel.cli._args import Subcommands, add_format_argument
from oparel.cli._output import print_json
from oparel.cli._semantic_sync import print_layers
from oparel.context.ask_application import ask_use_case, vector_readiness_use_case
from oparel.errors import OparelError
from oparel.graph.application import list_graphs_use_case, load_graph_use_case
from oparel.graph.contracts import GraphDocument, GraphNode
from oparel.graph.reads import rebuild_graph_index_use_case
from oparel.lineage.application import list_lineages_use_case, load_lineage_use_case
from oparel.lineage.trace_application import trace_objects_use_case
from oparel.runtime import OparelRuntime, resolve_runtime
from oparel.semantics.drift import layer_summary_use_case, object_layers_use_case
from oparel.sources.application import list_sources_use_case, refresh_source_graph_use_case
from oparel.workspaces.application import list_workspaces_use_case, load_workspace_use_case

PORCELAIN_COMMANDS: tuple[str, ...] = (
    "use",
    "status",
    "ask",
    "explore",
    "refresh",
    "annotate",
)


def register(subcommands: Subcommands) -> None:
    """Register the six everyday porcelain commands on the root parser."""
    _register_use(subcommands)
    _register_status(subcommands)
    _register_ask(subcommands)
    _register_explore(subcommands)
    _register_refresh(subcommands)
    _register_annotate(subcommands)


def _add_active_scope_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--workspace", help="Override the active workspace for this command.")
    parser.add_argument("--graph", help="Override the active graph for this command.")


def _register_use(subcommands: Subcommands) -> None:
    use = subcommands.add_parser(
        "use",
        help="Show, set, or clear the active workspace or graph scope.",
    )
    use.add_argument("target", nargs="?", help="Workspace or graph name to activate.")
    use.add_argument("--workspace", help="Explicitly activate a workspace by name.")
    use.add_argument("--graph", help="Explicitly activate a graph by name.")
    use.add_argument("--clear", action="store_true", help="Clear the saved active scope.")
    add_format_argument(use)


def _register_status(subcommands: Subcommands) -> None:
    status = subcommands.add_parser(
        "status",
        help="Show a unified overview of active scope, graphs, annotations, and lineage.",
    )
    _add_active_scope_flags(status)
    status.add_argument(
        "--verbose",
        action="store_true",
        help="List every individual graph instead of grouping workspace graphs by system.",
    )
    add_format_argument(status)


def _register_ask(subcommands: Subcommands) -> None:
    ask = subcommands.add_parser(
        "ask",
        help="Search, compile context, and optionally trace lineage in one command.",
    )
    ask.add_argument("query", help="Analytical question or keywords to search for.")
    _add_active_scope_flags(ask)
    ask.add_argument(
        "--system",
        action="append",
        dest="systems",
        help="Restrict search/context to one or more workspace systems (repeatable).",
    )
    ask.add_argument("--limit", type=int, default=8, help="Maximum ranked objects (1–100).")
    ask.add_argument(
        "--mode",
        choices=("auto", "lexical", "bm25", "vector", "hybrid"),
        default="auto",
        help="Retrieval mode (default: auto — fast lexical with automatic vector fallback).",
    )
    ask.add_argument(
        "--model",
        type=Path,
        dest="model_path",
        help="Optional explicit local GGUF embedding model path for vector/hybrid search.",
    )
    ask.add_argument(
        "--trace",
        action="store_true",
        help="Trace the first three hits. JSON includes all returned origins and impacts.",
    )
    add_format_argument(ask)


def _register_explore(subcommands: Subcommands) -> None:
    explore = subcommands.add_parser(
        "explore",
        help="List objects or inspect one table/view with fields, joins, and lineage.",
    )
    explore.add_argument(
        "target",
        nargs="?",
        help="Optional object label (schema.table), graph:schema.table, or node ID.",
    )
    _add_active_scope_flags(explore)
    explore.add_argument(
        "--system",
        action="append",
        dest="systems",
        help="Filter to one or more workspace systems (repeatable; requires workspace scope).",
    )
    explore.add_argument("--namespace", "--schema", dest="namespace", help="Filter by schema.")
    explore.add_argument("--limit", type=int, default=40, help="Maximum objects to list.")
    add_format_argument(explore)


def _register_refresh(subcommands: Subcommands) -> None:
    refresh = subcommands.add_parser(
        "refresh",
        help="Refresh one or all bound source graphs and report schema changes.",
    )
    refresh.add_argument(
        "source",
        nargs="?",
        help="Optional logical source name; omit to refresh all bound sources.",
    )
    refresh.add_argument(
        "--rebuild-index",
        action="store_true",
        help="Rebuild selective graph indexes after refreshing.",
    )
    add_format_argument(refresh)


def _register_annotate(subcommands: Subcommands) -> None:
    annotate = subcommands.add_parser(
        "annotate",
        help="Check coverage, inspect next tasks, or apply batch annotations on the active scope.",
    )
    sub = annotate.add_subparsers(dest="annotate_command")

    ann_status = sub.add_parser("status", help="Show annotation coverage for the active scope.")
    _add_active_scope_flags(ann_status)
    add_format_argument(ann_status)

    ann_next = sub.add_parser(
        "next", help="List next pending annotation tasks for the active scope."
    )
    _add_active_scope_flags(ann_next)
    ann_next.add_argument("--object", dest="object_ref", help="Filter tasks to one object.")
    ann_next.add_argument("--limit", type=int, default=10, help="Maximum tasks to show.")
    add_format_argument(ann_next)

    ann_batch = sub.add_parser(
        "batch",
        help="Atomically edit (and optionally validate) annotations on the active graph.",
    )
    ann_batch.add_argument("--graph", help="Target graph (defaults to active graph).")
    ann_batch.add_argument(
        "--input",
        required=True,
        help="JSON file or '-' for stdin: list of {target, patch} items or {items: [...]}.",
    )
    ann_batch.add_argument("--reason", required=True, help="Audit reason recorded on every edit.")
    ann_batch.add_argument(
        "--validate",
        action="store_true",
        help="Mark every edited annotation in the batch as validated.",
    )
    add_format_argument(ann_batch)


def dispatch(args: argparse.Namespace) -> int | None:
    """Dispatch a porcelain command; return None if `args.command` is not ours."""
    handlers = {
        "use": _run_use,
        "status": _run_status,
        "ask": _run_ask,
        "explore": _run_explore,
        "refresh": _run_refresh,
        "annotate": _run_annotate,
    }
    handler = handlers.get(args.command)
    if handler is None:
        return None
    return handler(args)


def _coverage_summary(cov: AnnotationCoverage) -> dict[str, Any]:
    states_map = dict(cov.states)
    total = cov.objects
    missing = cov.unannotated_total
    annotated = cov.annotated
    validated = states_map.get("validated", 0)
    draft = states_map.get("draft", 0)
    pct = round((annotated / total) * 100.0, 1) if total else 100.0
    val_pct = round((validated / total) * 100.0, 1) if total else 100.0
    return {
        "total": total,
        "annotated": annotated,
        "validated": validated,
        "draft": draft,
        "missing": missing,
        "annotated_pct": pct,
        "validated_pct": val_pct,
    }


def _scope_graph_names(
    scope: ActiveScope | None,
    rt: OparelRuntime,
    *,
    systems: tuple[str, ...] = (),
) -> tuple[str, ...]:
    if scope is None:
        return list_graphs_use_case(runtime=rt)
    if scope.kind == "graph":
        if systems:
            raise ActiveScopeFailure(
                "workspace_scope_required",
                "--system requires a workspace scope, but active scope is a single graph.",
                hint="Pass `--workspace <name>` or run `oparel use <workspace>`.",
            )
        return (scope.name,)
    ws = load_workspace_use_case(scope.name, runtime=rt)
    wanted = {s.strip() for s in systems if s.strip()}
    if wanted:
        available = {s.name for s in ws.systems}
        unknown = sorted(wanted - available)
        if unknown:
            raise ActiveScopeFailure(
                "system_not_found",
                f"Unknown system(s) in workspace '{scope.name}': {', '.join(unknown)}.",
                hint="Available systems: " + ", ".join(sorted(available)),
            )
    ordered: list[str] = []
    seen: set[str] = set()
    for system in ws.systems:
        if wanted and system.name not in wanted:
            continue
        for gname in system.graphs:
            if gname not in seen:
                seen.add(gname)
                ordered.append(gname)
    return tuple(ordered)


def _format_ref_string(value: str) -> str:
    if value.startswith("object:"):
        rest = value[len("object:") :]
        parts = [p for p in rest.split("/") if p]
        if len(parts) >= 2:
            return ".".join(parts)
    return value


def _object_traces(
    scope: ActiveScope,
    objects: tuple[tuple[str, str], ...],
    runtime: OparelRuntime,
    warnings: list[str],
) -> dict[str, dict[str, list[str]]]:
    try:
        batch = trace_objects_use_case(
            objects, workspace=scope.name if scope.kind == "workspace" else None, runtime=runtime,
        )
    except OparelError as exc:
        warnings.append(f"Lineage unavailable [{exc.code}]: {exc}")
        return {}
    traces = {}
    for trace in batch.traces:
        traces[trace.query] = {
            "upstream": [_format_ref_string(r.reference) for r in trace.origins],
            "downstream": [_format_ref_string(r.reference) for r in trace.impacts],
        }
        warnings.extend(trace.warnings)
    for ref, failure in batch.failures:
        warnings.append(f"No trace for {ref} [{failure.code}]: {failure}")
    return traces


def _print_warnings(warnings: list[str]) -> None:
    for warning in warnings[:3]:
        print(f"Warning: {warning}", file=sys.stderr)
    if len(warnings) > 3:
        print(f"{len(warnings) - 3} more warnings. Use --format json for all.", file=sys.stderr)


def _trace_command(scope: ActiveScope, reference: str) -> str:
    return shlex.join([
        "oparel", "lineage", "trace", reference, f"--{scope.kind}", scope.name,
        "--direction", "both", "--view", "full",
    ])


def _run_use(args: argparse.Namespace) -> int:
    rt = resolve_runtime(None)
    if args.clear:
        removed = clear_active_scope(rt)
        clear_payload: dict[str, Any] = {"cleared": removed, "active": None}
        if args.format == "json":
            print_json(clear_payload)
        else:
            print("Active scope cleared." if removed else "No saved active scope to clear.")
        return 0

    if args.workspace or args.graph or args.target:
        if args.workspace and args.graph:
            raise ActiveScopeFailure(
                "conflicting_scope_flags",
                "Pass either --workspace or --graph, not both.",
            )
        if args.workspace:
            kind, name = "workspace", args.workspace
        elif args.graph:
            kind, name = "graph", args.graph
        else:
            kind = detect_target_kind(args.target, runtime=rt)
            name = args.target
        scope, path = save_active_scope(kind=kind, name=name, runtime=rt)
        if args.format == "json":
            print_json({"active": scope.to_dict(), "path": str(path)})
        else:
            print(f"Active {scope.kind}: {scope.name}")
            print(f"Saved: {path}")
        return 0

    current = resolve_active_scope(runtime=rt, required=False)
    workspaces = list_workspaces_use_case(runtime=rt)
    graphs = list_graphs_use_case(runtime=rt)
    status_payload: dict[str, Any] = {
        "active": current.to_dict() if current else None,
        "available": {"workspaces": list(workspaces), "graphs": list(graphs)},
    }
    if args.format == "json":
        print_json(status_payload)
        return 0
    if current:
        print(f"Active {current.kind}: {current.name} (from {current.source})")
    else:
        print("Active scope: none")
    print(f"Workspaces ({len(workspaces)}): {', '.join(workspaces) or '-'}")
    print(f"Graphs ({len(graphs)}): {', '.join(graphs) or '-'}")
    return 0


def _run_status(args: argparse.Namespace) -> int:
    rt = resolve_runtime(None)
    scope = resolve_active_scope(
        workspace=args.workspace,
        graph=args.graph,
        runtime=rt,
        required=False,
    )
    workspaces = list_workspaces_use_case(runtime=rt)
    all_graphs = list_graphs_use_case(runtime=rt)
    sources = list_sources_use_case(runtime=rt)
    lineages = list_lineages_use_case(runtime=rt)
    semantic_imports = rt.semantic_import_store().list()

    scoped_graph_names = _scope_graph_names(scope, rt)
    layers = layer_summary_use_case(scoped_graph_names, runtime=rt)
    graph_summaries: list[dict[str, Any]] = []
    total_objects = 0
    total_fields = 0
    total_edges = 0
    for gname in scoped_graph_names:
        g = load_graph_use_case(gname, runtime=rt)
        objs = sum(1 for n in g.nodes if n.type in {"table", "view"})
        flds = sum(1 for n in g.nodes if n.type == "field")
        total_objects += objs
        total_fields += flds
        total_edges += len(g.edges)
        graph_summaries.append(
            {
                "name": g.name,
                "connector": g.connector,
                "catalog": g.catalog,
                "objects": objs,
                "fields": flds,
                "edges": len(g.edges),
            }
        )

    coverage_dict: dict[str, Any] | None = None
    if scope is not None:
        cov = annotation_coverage_use_case(
            graph_name=scope.name if scope.kind == "graph" else None,
            workspace_name=scope.name if scope.kind == "workspace" else None,
            runtime=rt,
        )
        coverage_dict = _coverage_summary(cov)

    lineage_summaries: list[dict[str, Any]] = []
    for lname in lineages:
        doc = load_lineage_use_case(lname, runtime=rt)
        lineage_summaries.append(
            {"name": lname, "steps": len(doc.steps), "write_units": len(doc.write_units)}
        )

    next_actions: list[str] = []
    if scope is None and (workspaces or all_graphs):
        target_example = workspaces[0] if workspaces else all_graphs[0]
        next_actions.append(f"oparel use {target_example}")
    if coverage_dict and coverage_dict["missing"] > 0:
        next_actions.append("oparel annotate next")
    if scope is not None:
        next_actions.append('oparel ask "<your question>"')
        next_actions.append("oparel explore")
        next_actions.append("oparel ui")

    indexes = vector_readiness_use_case(scope, graphs=scoped_graph_names, runtime=rt)
    retrieval_summary = {
        "indexed_graphs": indexes.ready,
        "total_graphs": indexes.total,
        "vector_ready": indexes.available,
    }

    payload: dict[str, Any] = {
        "state_root": str(rt.root),
        "active_scope": scope.to_dict() if scope else None,
        "workspaces": list(workspaces),
        "graphs": graph_summaries,
        "totals": {
            "graphs": len(graph_summaries),
            "objects": total_objects,
            "fields": total_fields,
            "edges": total_edges,
            "sources": len(sources),
            "lineages": len(lineages),
            "semantic_imports": len(semantic_imports),
        },
        "retrieval": retrieval_summary,
        **({"semantic_layers": layers} if layers else {}),
        "annotation_coverage": coverage_dict,
        "lineages": lineage_summaries,
        "next_actions": next_actions,
    }
    if args.format == "json":
        print_json(payload)
        return 0

    scope_label = (
        f"{scope.kind}:{scope.name} ({scope.source})" if scope else "none (all local state)"
    )
    print(f"Oparel Status — {scope_label}")
    print(f"State root:  {rt.root}")
    print(
        f"Inventory:   {len(graph_summaries)} graphs · {total_objects} objects · "
        f"{total_fields} fields · {total_edges} edges"
    )
    print(
        f"Ecosystem:   {len(workspaces)} workspaces · {len(sources)} sources · "
        f"{len(lineages)} lineages · {len(semantic_imports)} semantic imports"
    )
    if layers:
        print("Semantic layers:")
        print_layers(layers)
    if scoped_graph_names:
        modes = "lexical · bm25" + (" · vector/hybrid" if indexes.available else "")
        print(f"Search:      {modes} ({indexes.ready}/{indexes.total} vector indexes ready)")
    if coverage_dict is not None:
        print(
            f"Annotations: {coverage_dict['annotated']}/{coverage_dict['total']} annotated "
            f"({coverage_dict['annotated_pct']}%), "
            f"{coverage_dict['validated']} validated ({coverage_dict['validated_pct']}%), "
            f"{coverage_dict['draft']} draft, {coverage_dict['missing']} missing"
        )
    if graph_summaries:
        if scope is not None and scope.kind == "workspace" and not getattr(args, "verbose", False):
            ws = load_workspace_use_case(scope.name, runtime=rt)
            by_name = {item["name"]: item for item in graph_summaries}
            print(
                f"Systems ({len(ws.systems)}; "
                f"pass --verbose for all {len(graph_summaries)} graphs):"
            )
            for system in ws.systems:
                sys_graphs = [by_name[g] for g in system.graphs if g in by_name]
                sys_objs = sum(int(g["objects"]) for g in sys_graphs)
                sys_flds = sum(int(g["fields"]) for g in sys_graphs)
                print(
                    f"  - {system.name}: {len(sys_graphs)} graph(s), "
                    f"{sys_objs} objects, {sys_flds} fields"
                )
        else:
            print("Graphs:")
            for item in graph_summaries:
                print(
                    f"  - {item['name']} [{item['connector']}] "
                    f"{item['objects']} objects, {item['fields']} fields"
                )
    if lineage_summaries:
        print("Lineages:")
        for item in lineage_summaries:
            print(f"  - {item['name']}: {item['steps']} steps, {item['write_units']} write units")
    if next_actions:
        print("Next:")
        for cmd in next_actions:
            print(f"  $ {cmd}")
    return 0


def _run_ask(args: argparse.Namespace) -> int:
    rt = resolve_runtime(None)
    scope = resolve_active_scope(workspace=args.workspace, graph=args.graph, runtime=rt)
    assert scope is not None

    systems = tuple(args.systems or ())
    _scope_graph_names(scope, rt, systems=systems)
    requested_mode = args.mode
    search_res, context_res, fallback_warning = ask_use_case(
        scope, args.query, systems=systems, limit=args.limit,
        mode=requested_mode, model_path=args.model_path, runtime=rt,
    )
    effective_mode = search_res.mode
    fallback_from = "lexical" if requested_mode == "auto" and effective_mode == "vector" else None
    warnings = list(search_res.warnings)
    if fallback_warning:
        warnings.append(fallback_warning)

    hits: list[dict[str, Any]] = []
    for item in search_res.hits[: args.limit]:
        hits.append(
            {
                "graph": item.source_graph or (scope.name if scope.kind == "graph" else ""),
                "label": item.label,
                "id": item.id,
                "type": item.type,
                "score": round(item.score, 3),
                "role": item.role,
                "state": item.annotation_state or "missing",
                "description": item.description,
            }
        )

    joins: list[dict[str, Any]] = []
    for join in context_res.joins:
        joins.append(
            {
                "kind": join.kind,
                "from_object": join.from_object,
                "to_object": join.to_object,
                "from_fields": list(join.from_fields),
                "to_fields": list(join.to_fields),
                "state": join.state,
            }
        )

    traces: dict[str, dict[str, list[str]]] = {}
    if args.trace and hits:
        if len(hits) > 3:
            warnings.append(f"Trace limited to the first 3 hits ({len(hits) - 3} omitted).")
        traces = _object_traces(
            scope, tuple((hit["graph"], hit["label"]) for hit in hits[:3]), rt, warnings,
        )

    payload: dict[str, Any] = {
        "scope": scope.to_dict(),
        "query": args.query,
        "mode": effective_mode,
        "fallback_from": fallback_from,
        "hits": hits,
        "context_objects": len(context_res.objects),
        "joins": joins,
        "traces": traces,
    }
    if warnings:
        payload["warnings"] = list(dict.fromkeys(warnings))
    if args.format == "json":
        print_json(payload)
        return 0

    _print_warnings(payload.get("warnings", []))
    header_parts = [f"{scope.kind}:{scope.name}"]
    if systems:
        header_parts.append(f"systems={','.join(systems)}")
    if fallback_from is not None:
        header_parts.append(f"mode=auto->{effective_mode}")
    elif requested_mode != "auto":
        header_parts.append(f"mode={effective_mode}")
    print(f"Ask [{'; '.join(header_parts)}] — {args.query!r}")
    if not hits:
        print("No matches found.")
        print(
            "Hint: Try broader English keywords, `--mode bm25`, "
            "or `oparel explore` to browse objects."
        )
        return 0
    top_score = max((float(h["score"]) for h in hits), default=0.0)
    print(f"Top matches ({len(hits)}), scores relative to the top hit:")
    for idx, hit in enumerate(hits, start=1):
        label = str(hit["label"])
        gname = str(hit["graph"])
        prefix = f"{gname}:" if gname and not label.startswith(f"{gname}:") else ""
        role = f", {hit['role']}" if hit["role"] else ""
        rel_pct = round((float(hit["score"]) / top_score) * 100) if top_score > 0 else 0
        print(
            f"  {idx}. {prefix}{label} "
            f"[{hit['type']}{role}; {hit['state']}] ({rel_pct}%)"
        )
        if hit["description"]:
            desc = str(hit["description"])
            print(f"     {desc[:110] + '…' if len(desc) > 110 else desc}")
    if joins:
        print(f"Relevant joins ({len(joins)}):")
        for j in joins[:10]:
            print(f"  - {j['from_object']} --[{j['kind']}]--> {j['to_object']}")
    if traces:
        print("Lineage:")
        for ref, tr_data in traces.items():
            up_str = _lineage_preview(tr_data["upstream"], 5)
            down_str = _lineage_preview(tr_data["downstream"], 5)
            print(f"  - {ref}")
            print(f"    upstream:   {up_str}")
            print(f"    downstream: {down_str}")
            if any(len(refs) > 5 for refs in tr_data.values()):
                print(f"    $ {_trace_command(scope, ref)}")
    return 0


def _lineage_preview(refs: list[str], limit: int) -> str:
    shown = ", ".join(refs[:limit]) or "none"
    return f"{shown} (+{len(refs) - limit} more)" if len(refs) > limit else shown


def _match_objects_in_graphs(
    target: str,
    graphs: list[GraphDocument],
    *,
    namespace: str | None = None,
) -> list[tuple[GraphDocument, GraphNode]]:
    needle = target.strip()
    explicit_graph: str | None = None
    if ":" in needle and not needle.startswith(("object:", "field:")):
        maybe_graph, rest = needle.split(":", 1)
        if any(g.name == maybe_graph for g in graphs):
            explicit_graph = maybe_graph
            needle = rest

    needle_cf = needle.casefold()
    ns_cf = namespace.strip().casefold() if namespace and namespace.strip() else None
    candidates: list[tuple[int, GraphDocument, GraphNode]] = []
    for g in graphs:
        if explicit_graph and g.name != explicit_graph:
            continue
        for node in g.nodes:
            if node.type not in {"table", "view"}:
                continue
            if ns_cf and not node.label.casefold().startswith(ns_cf + "."):
                continue
            if node.id == needle or node.label.casefold() == needle_cf:
                candidates.append((0, g, node))
            elif node.label.casefold().endswith("." + needle_cf):
                candidates.append((1, g, node))
            elif needle_cf in node.label.casefold():
                candidates.append((2, g, node))
    if not candidates:
        return []
    candidates.sort(key=lambda item: (item[0], item[1].name, item[2].label))
    best_rank = candidates[0][0]
    return [(g, node) for rank, g, node in candidates if rank == best_rank]


def _suggest_similar_objects(
    target: str,
    graphs: list[GraphDocument],
    *,
    namespace: str | None = None,
) -> list[str]:
    needle = target.strip().casefold()
    if ":" in needle and not needle.startswith("object:"):
        _, needle = needle.split(":", 1)
    norm_needle = needle.replace(".", "_")
    ns_cf = namespace.strip().casefold() if namespace and namespace.strip() else None
    pool: dict[str, str] = {}
    for g in graphs:
        for node in g.nodes:
            if node.type not in {"table", "view"}:
                continue
            if ns_cf and not node.label.casefold().startswith(ns_cf + "."):
                continue
            full = f"{g.name}:{node.label}"
            pool[node.label.casefold()] = full
            pool[node.label.casefold().replace(".", "_")] = full
            short = node.label.split(".")[-1].casefold()
            pool.setdefault(short, full)
    keys = list(pool.keys())
    close = difflib.get_close_matches(needle, keys, n=5, cutoff=0.45)
    if norm_needle != needle:
        close.extend(difflib.get_close_matches(norm_needle, keys, n=5, cutoff=0.45))
    suggestions: list[str] = []
    for key in close:
        full = pool[key]
        if full not in suggestions:
            suggestions.append(full)
        if len(suggestions) >= 3:
            break
    return suggestions


def _run_explore(args: argparse.Namespace) -> int:
    rt = resolve_runtime(None)
    scope = resolve_active_scope(workspace=args.workspace, graph=args.graph, runtime=rt)
    assert scope is not None
    graph_names = _scope_graph_names(scope, rt, systems=tuple(args.systems or ()))
    graphs = [load_graph_use_case(name, runtime=rt) for name in graph_names]

    if not args.target:
        rows: list[dict[str, Any]] = []
        ns_filter = args.namespace.casefold() if args.namespace else None
        for g in graphs:
            nodes_by_id = g.node_by_id()
            field_counts: dict[str, int] = {}
            for edge in g.edges:
                if edge.type == "contains":
                    tgt = nodes_by_id.get(edge.target_id)
                    if tgt is not None and tgt.type == "field":
                        field_counts[edge.source_id] = field_counts.get(edge.source_id, 0) + 1
            for node in g.nodes:
                if node.type not in {"table", "view"}:
                    continue
                if ns_filter and not node.label.casefold().startswith(ns_filter + "."):
                    continue
                ann = node.annotation
                rows.append(
                    {
                        "graph": g.name,
                        "label": node.label,
                        "id": node.id,
                        "type": node.type,
                        "fields": field_counts.get(node.id, 0),
                        "role": ann.role if ann else None,
                        "state": ann.state if ann else "missing",
                    }
                )
        total = len(rows)
        shown = rows[: args.limit]
        list_payload: dict[str, Any] = {"scope": scope.to_dict(), "total": total, "objects": shown}
        if args.format == "json":
            print_json(list_payload)
            return 0
        scope_parts = [f"{scope.kind}:{scope.name}"]
        if args.systems:
            scope_parts.append(f"systems={','.join(args.systems)}")
        if args.namespace:
            scope_parts.append(f"schema={args.namespace}")
        print(
            f"Explore [{'; '.join(scope_parts)}] — showing {len(shown)} of {total} objects"
        )
        for row in shown:
            role = f", {row['role']}" if row["role"] else ""
            print(
                f"  - {row['graph']}:{row['label']} [{row['type']}{role}; "
                f"{row['fields']} fields; {row['state']}]"
            )
        return 0

    matches = _match_objects_in_graphs(args.target, graphs, namespace=args.namespace)
    if not matches:
        suggestions = _suggest_similar_objects(args.target, graphs, namespace=args.namespace)
        hint = (
            f"Did you mean: {', '.join(suggestions)}?"
            if suggestions
            else "Run `oparel explore` to list available objects."
        )
        raise ActiveScopeFailure(
            "object_not_found",
            f"Object '{args.target}' was not found in {scope.kind} '{scope.name}'.",
            hint=hint,
        )
    graph, obj = matches[0]
    other_matches = [f"{g.name}:{n.label}" for g, n in matches[1:]]
    nodes_by_id = graph.node_by_id()
    fields: list[dict[str, Any]] = []
    relations: list[dict[str, Any]] = []
    for edge in graph.edges:
        if edge.type == "contains" and edge.source_id == obj.id:
            fld = nodes_by_id.get(edge.target_id)
            if fld is not None and fld.type == "field":
                f_ann = fld.annotation
                fields.append(
                    {
                        "name": fld.label,
                        "data_type": fld.metadata.get("data_type", ""),
                        "nullable": fld.metadata.get("nullable", True),
                        "primary_key": bool(fld.metadata.get("is_primary_key", False)),
                        "role": f_ann.role if f_ann else None,
                        "description": f_ann.description if f_ann else None,
                    }
                )
        elif edge.type != "contains" and (
            edge.source_id == obj.id or edge.target_id == obj.id
        ):
            other_id = edge.target_id if edge.source_id == obj.id else edge.source_id
            other = nodes_by_id.get(other_id)
            relations.append(
                {
                    "type": edge.type,
                    "direction": "out" if edge.source_id == obj.id else "in",
                    "other": other.label if other else other_id,
                }
            )

    warnings: list[str] = []
    traces = _object_traces(scope, ((graph.name, obj.label),), rt, warnings)
    lineage: dict[str, list[str]] = next(
        iter(traces.values()), {"upstream": [], "downstream": []},
    )
    upstream = lineage["upstream"]
    downstream = lineage["downstream"]

    ann = obj.annotation
    obj_info: dict[str, Any] = {
        "id": obj.id,
        "label": obj.label,
        "type": obj.type,
        "role": ann.role if ann else None,
        "state": ann.state if ann else "missing",
        "grain": obj.metadata.get("grain"),
        "description": ann.description if ann else None,
    }
    layers = object_layers_use_case(graph, obj.id, runtime=rt)
    detail_payload: dict[str, Any] = {
        "scope": scope.to_dict(),
        "graph": graph.name,
        "object": obj_info,
        "fields": fields,
        "relations": relations,
        "lineage": lineage,
        "other_matches": other_matches,
        **({"semantic_layers": layers} if layers else {}),
    }
    if warnings:
        detail_payload["warnings"] = warnings
    if args.format == "json":
        print_json(detail_payload)
        return 0

    _print_warnings(warnings)
    print(f"Object: {graph.name}:{obj.label} [{obj.type}; {obj_info['state']}]")
    if ann and ann.role:
        print(f"Role:   {ann.role}")
    if obj.metadata.get("grain"):
        print(f"Grain:  {obj.metadata['grain']}")
    if ann and ann.description:
        print(f"Desc:   {ann.description}")
    print(f"Fields ({len(fields)}):")
    for f in fields:
        pk = " PK" if f["primary_key"] else ""
        nn = "" if f["nullable"] else " NOT NULL"
        role = f" ({f['role']})" if f["role"] else ""
        print(f"  - {f['name']}: {f['data_type']}{pk}{nn}{role}")
    for layer in layers:
        print(f"Semantic layer: {layer['name']} · {layer['dataset']}")
        for key in ("fields", "metrics"):
            values = layer[key]
            if isinstance(values, list) and values:
                print(f"  {key}: " + ", ".join(values))
    if relations:
        print(f"Relations ({len(relations)}):")
        for r in relations[:15]:
            arrow = "->" if r["direction"] == "out" else "<-"
            print(f"  {arrow} [{r['type']}] {r['other']}")
    print(f"Lineage upstream ({len(upstream)}):   {_lineage_preview(upstream, 8)}")
    print(f"Lineage downstream ({len(downstream)}): {_lineage_preview(downstream, 8)}")
    if len(upstream) > 8 or len(downstream) > 8:
        print(f"  $ {_trace_command(scope, next(iter(traces)))}")
    if other_matches:
        shown_other = ", ".join(other_matches[:5])
        more = f" (+{len(other_matches) - 5} more)" if len(other_matches) > 5 else ""
        print(f"Other matches ({len(other_matches)}): {shown_other}{more}")
    return 0


def _run_refresh(args: argparse.Namespace) -> int:
    rt = resolve_runtime(None)
    source_names = (args.source,) if args.source else list_sources_use_case(runtime=rt)
    refreshed: list[dict[str, Any]] = []
    for sname in source_names:
        profile = rt.source_store().load(sname)
        for gname in profile.graphs:
            result = refresh_source_graph_use_case(sname, gname, runtime=rt)
            if args.rebuild_index:
                rebuild_graph_index_use_case(gname, runtime=rt)
            report = result.report
            refreshed.append(
                {
                    "source": sname,
                    "graph": gname,
                    "added": report.added_nodes,
                    "removed": report.removed_nodes,
                    "changed": len(report.changes),
                    "rebuilt_index": bool(args.rebuild_index),
                }
            )
    layers = layer_summary_use_case(tuple(r["graph"] for r in refreshed), runtime=rt)
    payload: dict[str, Any] = {"refreshed": refreshed, "count": len(refreshed)}
    if layers:
        payload["semantic_layers"] = layers
    if args.format == "json":
        print_json(payload)
        return 0
    if not refreshed:
        print("No bound source graphs found to refresh.")
        return 0
    print(f"Refreshed {len(refreshed)} graph(s):")
    for item in refreshed:
        print(
            f"  - {item['source']} -> {item['graph']}: "
            f"+{item['added']} added, -{item['removed']} removed, ~{item['changed']} changed"
        )
    if layers:
        print("Semantic drift:")
        print_layers(layers)
    return 0


def _run_annotate(args: argparse.Namespace) -> int:
    rt = resolve_runtime(None)
    cmd = getattr(args, "annotate_command", None)
    if cmd == "status" or cmd is None:
        scope = resolve_active_scope(
            workspace=getattr(args, "workspace", None),
            graph=getattr(args, "graph", None),
            runtime=rt,
        )
        assert scope is not None
        cov = annotation_coverage_use_case(
            graph_name=scope.name if scope.kind == "graph" else None,
            workspace_name=scope.name if scope.kind == "workspace" else None,
            runtime=rt,
        )
        summary = _coverage_summary(cov)
        cov_payload: dict[str, Any] = {"scope": scope.to_dict(), **summary}
        if getattr(args, "format", "text") == "json":
            print_json(cov_payload)
        else:
            print(f"Annotation Coverage [{scope.kind}:{scope.name}]")
            print(
                f"  {summary['annotated']}/{summary['total']} annotated "
                f"({summary['annotated_pct']}%) · {summary['validated']} validated · "
                f"{summary['draft']} draft · {summary['missing']} missing"
            )
        return 0

    if cmd == "next":
        scope = resolve_active_scope(
            workspace=args.workspace,
            graph=args.graph,
            runtime=rt,
        )
        assert scope is not None
        graph_names = _scope_graph_names(scope, rt)
        tasks_payload: list[dict[str, Any]] = []
        obj_filter = {args.object_ref} if args.object_ref else None
        remaining = args.limit
        for gname in graph_names:
            if remaining <= 0:
                break
            tasks = plan_annotations_use_case(
                gname, objects=obj_filter, limit=remaining, runtime=rt,
            )
            for task in tasks:
                tasks_payload.append(
                    {
                        "graph": task.graph_name,
                        "target": task.target_label,
                        "target_id": task.target_id,
                        "include_object": task.include_object,
                        "field_count": len(task.field_names),
                    }
                )
            remaining = args.limit - len(tasks_payload)
        if args.format == "json":
            print_json(
                {"scope": scope.to_dict(), "count": len(tasks_payload), "tasks": tasks_payload}
            )
        else:
            print(f"Pending annotation tasks [{scope.kind}:{scope.name}]: {len(tasks_payload)}")
            for item in tasks_payload:
                detail = (
                    "object + fields"
                    if item["include_object"]
                    else f"{item['field_count']} fields"
                )
                print(f"  - {item['graph']}:{item['target']} ({detail})")
        return 0

    if cmd == "batch":
        scope = resolve_active_scope(graph=args.graph, runtime=rt)
        assert scope is not None
        if scope.kind != "graph":
            raise ActiveScopeFailure(
                "graph_scope_required",
                f"Batch annotation edits require a graph scope, "
                f"but active scope is workspace '{scope.name}'.",
                hint="Pass `--graph <name>` or run `oparel use --graph <name>`.",
            )
        try:
            text = (
                sys.stdin.read()
                if args.input == "-"
                else Path(args.input).read_text(encoding="utf-8")
            )
            raw = json.loads(text)
        except (OSError, json.JSONDecodeError) as exc:
            raise AnnotationFailure(
                "invalid_annotation_patch",
                f"Could not read JSON input: {args.input}",
            ) from exc
        if isinstance(raw, list):
            items = raw
            validate_flag = bool(args.validate)
        elif isinstance(raw, dict) and isinstance(raw.get("items"), list):
            items = raw["items"]
            raw_val = raw.get("validate", False)
            if not isinstance(raw_val, bool):
                raise AnnotationFailure(
                    "invalid_annotation_patch",
                    "Batch edit field 'validate' must be a boolean.",
                )
            validate_flag = bool(args.validate or raw_val)
        else:
            raise AnnotationFailure(
                "invalid_annotation_patch",
                "Batch edit input must be a JSON list or an object with an 'items' list.",
            )
        result = edit_annotations_batch_use_case(
            scope.name, items, reason=args.reason, validate=validate_flag, runtime=rt,
        )
        if args.format == "json":
            print_json(
                {
                    "graph": scope.name,
                    "count": len(result.records),
                    "path": str(result.path),
                }
            )
        else:
            print(f"Updated {len(result.records)} annotation(s) in graph '{scope.name}'.")
        return 0

    return 0
