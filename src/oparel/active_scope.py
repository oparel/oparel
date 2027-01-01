"""Persistent active workspace/graph scope for Oparel porcelain commands."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from oparel.errors import OparelError
from oparel.runtime import OparelRuntime, resolve_runtime

WORKSPACE_ENV = "OPAREL_WORKSPACE"
GRAPH_ENV = "OPAREL_GRAPH"
ACTIVE_SCOPE_FILENAME = "active.json"


class ActiveScopeFailure(OparelError):
    """Raised when an active workspace or graph scope cannot be resolved."""


@dataclass(frozen=True, slots=True)
class ActiveScope:
    """Resolved workspace or graph scope with provenance of how it was chosen."""

    kind: str  # "workspace" | "graph"
    name: str
    source: str  # "flag" | "env" | "active.json" | "auto"

    def to_dict(self) -> dict[str, str]:
        return {"kind": self.kind, "name": self.name, "source": self.source}


def active_scope_path(runtime: OparelRuntime | None = None) -> Path:
    return resolve_runtime(runtime).root / ACTIVE_SCOPE_FILENAME


def load_saved_scope(runtime: OparelRuntime | None = None) -> ActiveScope | None:
    """Read `.oparel/active.json` if present and valid; return None otherwise."""
    path = active_scope_path(runtime)
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ActiveScopeFailure(
            "invalid_active_scope",
            f"Could not read active scope file: {path}",
            hint="Run `oparel use --clear` to reset the active scope.",
        ) from exc
    if not isinstance(raw, dict):
        return None
    kind = raw.get("kind")
    name = raw.get("name")
    if kind in {"workspace", "graph"} and isinstance(name, str) and name.strip():
        return ActiveScope(kind=kind, name=name.strip(), source="active.json")
    return None


def save_active_scope(
    *,
    kind: str,
    name: str,
    runtime: OparelRuntime | None = None,
) -> tuple[ActiveScope, Path]:
    """Validate that `name` exists as `kind` and persist `.oparel/active.json`."""
    rt = resolve_runtime(runtime)
    clean_name = name.strip()
    if kind == "workspace":
        available = rt.workspace_store().list()
        if clean_name not in available:
            raise ActiveScopeFailure(
                "workspace_not_found",
                f"Workspace '{clean_name}' does not exist in {rt.root}.",
                hint=_available_hint(rt),
            )
    elif kind == "graph":
        available = rt.graph_store().list()
        if clean_name not in available:
            raise ActiveScopeFailure(
                "graph_not_found",
                f"Graph '{clean_name}' does not exist in {rt.root}.",
                hint=_available_hint(rt),
            )
    else:
        raise ActiveScopeFailure(
            "invalid_active_scope",
            f"Active scope kind must be 'workspace' or 'graph', got {kind!r}.",
        )
    path = active_scope_path(rt)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {"kind": kind, "name": clean_name}
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return ActiveScope(kind=kind, name=clean_name, source="active.json"), path


def clear_active_scope(runtime: OparelRuntime | None = None) -> bool:
    """Delete `.oparel/active.json` if present. Return True when a file was removed."""
    path = active_scope_path(runtime)
    if path.is_file():
        path.unlink()
        return True
    return False


def detect_target_kind(name: str, *, runtime: OparelRuntime | None = None) -> str:
    """Resolve whether `name` refers to a stored workspace or graph."""
    rt = resolve_runtime(runtime)
    clean = name.strip()
    is_workspace = clean in rt.workspace_store().list()
    is_graph = clean in rt.graph_store().list()
    if is_workspace and is_graph:
        raise ActiveScopeFailure(
            "ambiguous_scope_target",
            f"'{clean}' matches both a workspace and a graph.",
            hint=f"Specify `oparel use --workspace {clean}` or `oparel use --graph {clean}`.",
        )
    if is_workspace:
        return "workspace"
    if is_graph:
        return "graph"
    raise ActiveScopeFailure(
        "scope_target_not_found",
        f"No workspace or graph named '{clean}' exists in {rt.root}.",
        hint=_available_hint(rt),
    )


def resolve_active_scope(
    *,
    workspace: str | None = None,
    graph: str | None = None,
    runtime: OparelRuntime | None = None,
    required: bool = True,
) -> ActiveScope | None:
    """Resolve the active scope using priority: flags > env > active.json > single-item auto."""
    if workspace and graph:
        raise ActiveScopeFailure(
            "conflicting_scope_flags",
            "Pass either --workspace or --graph, not both.",
        )
    if workspace:
        return ActiveScope(kind="workspace", name=workspace.strip(), source="flag")
    if graph:
        return ActiveScope(kind="graph", name=graph.strip(), source="flag")

    env_ws = os.environ.get(WORKSPACE_ENV, "").strip()
    env_graph = os.environ.get(GRAPH_ENV, "").strip()
    if env_ws and env_graph:
        raise ActiveScopeFailure(
            "conflicting_scope_env",
            f"Both {WORKSPACE_ENV} and {GRAPH_ENV} are set.",
            hint=f"Unset one of {WORKSPACE_ENV} / {GRAPH_ENV}, or pass --workspace / --graph.",
        )
    if env_ws:
        return ActiveScope(kind="workspace", name=env_ws, source="env")
    if env_graph:
        return ActiveScope(kind="graph", name=env_graph, source="env")

    rt = resolve_runtime(runtime)
    saved = load_saved_scope(rt)
    if saved is not None:
        if saved.kind == "workspace" and saved.name in rt.workspace_store().list():
            return saved
        if saved.kind == "graph" and saved.name in rt.graph_store().list():
            return saved

    workspaces = rt.workspace_store().list()
    if len(workspaces) == 1:
        return ActiveScope(kind="workspace", name=workspaces[0], source="auto")
    graphs = rt.graph_store().list()
    if len(graphs) == 1:
        return ActiveScope(kind="graph", name=graphs[0], source="auto")

    if required:
        raise ActiveScopeFailure(
            "no_active_scope",
            "No active workspace or graph could be determined automatically.",
            hint=_available_hint(rt),
        )
    return None


def _available_hint(rt: OparelRuntime) -> str:
    workspaces = rt.workspace_store().list()
    graphs = rt.graph_store().list()
    parts: list[str] = []
    if workspaces:
        parts.append("workspaces: " + ", ".join(workspaces[:5]))
    if graphs:
        parts.append("graphs: " + ", ".join(graphs[:5]))
    if not parts:
        return "Create a demo or build a graph first (e.g. `oparel demo create retail-dwh`)."
    return "Run `oparel use <name>` or pass --workspace / --graph (" + "; ".join(parts) + ")."
