"""Combine search and context within one active scope and retrieval selection."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from oparel.active_scope import ActiveScope
from oparel.context.application import compile_context_use_case, compile_workspace_context_use_case
from oparel.context.output import ContextResult
from oparel.errors import OparelError
from oparel.retrieval.application import (
    retrieval_index_status_use_case,
    retrieval_workspace_status_use_case,
)
from oparel.retrieval.search_application import search_graph_use_case, search_workspace_use_case
from oparel.retrieval.settings import snapshot_runtime
from oparel.runtime import OparelRuntime
from oparel.search import SearchResults


@dataclass(frozen=True, slots=True)
class VectorReadiness:
    ready: int
    total: int
    first_pending: str | None

    @property
    def available(self) -> bool:
        return self.total > 0 and self.ready == self.total


def vector_readiness_use_case(
    scope: ActiveScope | None,
    *,
    graphs: tuple[str, ...],
    systems: tuple[str, ...] = (),
    model_path: Path | None = None,
    runtime: OparelRuntime,
) -> VectorReadiness:
    """Use the same scope, freshness and model checks as index status."""
    if scope and scope.kind == "workspace":
        status = retrieval_workspace_status_use_case(
            scope.name, systems=systems, model_path=model_path, runtime=runtime,
        )
        pending = next(
            (f"{g['graph']}: {g['state']}" for g in status["graphs"] if not g["ready"]), None
        )
        return VectorReadiness(status["ready_graphs"], status["graph_count"], pending)

    ready = 0
    pending = None
    for name in graphs:
        graph = retrieval_index_status_use_case(name, model_path=model_path, runtime=runtime)
        if graph["ready"]:
            ready += 1
        elif pending is None:
            pending = f"{name}: {graph['state']}"
    return VectorReadiness(ready, len(graphs), pending)


def ask_use_case(
    scope: ActiveScope,
    query: str,
    *,
    systems: tuple[str, ...],
    limit: int,
    mode: str,
    model_path: Path | None,
    runtime: OparelRuntime,
) -> tuple[SearchResults, ContextResult, str | None]:
    """Keep lexical results on an unavailable automatic fallback and explain why."""
    runtime = snapshot_runtime(runtime, model_path=model_path)
    seed_limit = min(3, limit)

    def run(selected: str) -> tuple[SearchResults, ContextResult]:
        if scope.kind == "workspace":
            return (
                search_workspace_use_case(
                    scope.name, query, systems=systems, limit=limit,
                    mode=selected, model_path=model_path, runtime=runtime,
                ),
                compile_workspace_context_use_case(
                    scope.name, query, systems=systems, seed_limit=seed_limit, max_objects=limit,
                    mode=selected, model_path=model_path, runtime=runtime,
                ),
            )
        return (
            search_graph_use_case(
                scope.name, query, limit=limit, mode=selected,
                model_path=model_path, runtime=runtime,
            ),
            compile_context_use_case(
                scope.name, query, seed_limit=seed_limit, max_objects=limit,
                mode=selected, model_path=model_path, runtime=runtime,
            ),
        )

    search, context = run("lexical" if mode == "auto" else mode)
    if mode != "auto" or search.hits:
        return search, context, None

    try:
        indexes = vector_readiness_use_case(
            scope, graphs=(scope.name,), systems=systems, model_path=model_path, runtime=runtime,
        )
        if not indexes.available:
            reason = indexes.first_pending or "no searchable graphs"
            return search, context, (
                f"Vector fallback skipped ({indexes.ready}/{indexes.total} ready, {reason}). "
                "Check oparel index status."
            )
        vector_search, vector_context = run("vector")
    except OparelError as exc:
        return search, context, f"Vector fallback failed [{exc.code}]: {exc}"
    return vector_search, vector_context, None
