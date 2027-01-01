"""The search of the browser: a bounded, read-only adapter for the existing search use cases."""

from __future__ import annotations

import contextlib
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, TypedDict

from oparel.context.output import canonical_hash
from oparel.focus.application import load_focus_use_case
from oparel.retrieval.contracts import RetrievalFailure
from oparel.retrieval.search_application import (
    search_graph_use_case,
    search_workspace_use_case,
)
from oparel.retrieval.settings import load_settings, snapshot_runtime
from oparel.runtime import OparelRuntime, resolve_runtime
from oparel.search import SearchFilters, SearchResults
from oparel.workspaces.application import load_workspace_use_case, resolve_workspace_scope_use_case

_SCOPE_NOTICE = (
    "The server launch scope is the outer boundary. An explicit working scope can narrow "
    "the search. No source queries or LLM calls."
)
_EXPECTED_KEYS = frozenset({"expected_revisions", "expected_scope_identity"})
_MAX_SCOPE_OBJECTS = 5_000


class UIQueryFailure(RuntimeError):
    def __init__(self, code: str, message: str, *, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.status = status


class ScopeSelectors(TypedDict):
    """The workspace selectors every scoped use case accepts as keyword arguments."""

    systems: tuple[str, ...]
    graphs: tuple[str, ...]
    areas: tuple[str, ...]
    schemas: tuple[str, ...]
    zones: tuple[str, ...]
    focuses: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class UIQueryScope:
    """Server-owned launch selection, never constructed from a browser request."""

    graph: str | None = None
    workspace: str | None = None
    systems: tuple[str, ...] = ()
    graphs: tuple[str, ...] = ()
    areas: tuple[str, ...] = ()
    schemas: tuple[str, ...] = ()
    zones: tuple[str, ...] = ()
    focuses: tuple[str, ...] = ()
    search_mode: str = "lexical"
    model_path: Path | None = None
    n_threads: int | None = None

    def __post_init__(self) -> None:
        if bool(self.graph) == bool(self.workspace):
            raise UIQueryFailure("invalid_query_scope", "Choose one project query scope.")
        if any(
            value is not None and (not isinstance(value, str) or not value.strip())
            for value in (self.graph, self.workspace)
        ):
            raise UIQueryFailure("invalid_query_scope", "Invalid project query scope.")
        if self.search_mode not in {"lexical", "bm25", "vector", "hybrid"}:
            raise UIQueryFailure("invalid_query_scope", "Unsupported project search mode.")
        for key, values in self.selectors().items():
            if not isinstance(values, tuple) or any(
                not isinstance(value, str) or not value.strip() for value in values
            ):
                raise UIQueryFailure("invalid_query_scope", "Invalid project query selectors.")
            if self.graph and values and key != "focuses":
                raise UIQueryFailure(
                    "invalid_query_scope", "Query selectors require a workspace launch scope."
                )

    def selectors(self) -> ScopeSelectors:
        return {
            "systems": self.systems, "graphs": self.graphs, "areas": self.areas,
            "schemas": self.schemas, "zones": self.zones, "focuses": self.focuses,
        }


def query_scope_snapshot(
    scope: UIQueryScope, *, scope_objects: tuple[str, ...] = (),
    runtime: OparelRuntime | None = None,
) -> dict[str, Any]:
    """Expose exact source revisions without inventing a viewport selection contract."""
    if scope.workspace:
        resolved = resolve_workspace_scope_use_case(
            scope.workspace, **scope.selectors(), objects=scope_objects, runtime=runtime,
        )
        names = resolved.graph_names
        selection: dict[str, Any] = {
            "mode": "workspace", "workspace": scope.workspace,
            "selection": resolved.selection.to_dict(),
            "graphs": list(names), "scope_hash": resolved.scope_hash,
            "workspace_revision": canonical_hash(
                load_workspace_use_case(scope.workspace, runtime=runtime).to_dict()
            ),
        }
    else:
        assert scope.graph is not None
        names = (scope.graph,)
        selection = {"mode": "graph", "graph": scope.graph}
        if scope.focuses:
            selection["focuses"] = list(scope.focuses)
        if scope_objects:
            _graph_scope_ids(scope.graph, scope_objects, runtime=runtime)
            selection["objects"] = list(scope_objects)
    store = resolve_runtime(runtime).graph_store()
    revisions = {name: store.header(name).revision for name in names}
    for name in scope.focuses:
        revisions[f"focus:{name}"] = load_focus_use_case(name, runtime=runtime).revision
    return {
        "scope": selection,
        "revisions": revisions,
        "scope_identity": canonical_hash({"scope": selection, "revisions": revisions}),
        "notice": _SCOPE_NOTICE,
        "search": {"local": True, "mode": scope.search_mode},
    }


def search_metadata(
    scope: UIQueryScope, payload: dict[str, Any], *, runtime: OparelRuntime | None = None,
) -> dict[str, Any]:
    _request_keys(
        payload,
        {
            "query", "limit", "family_mode", "types", "roles", "required_fields",
            "scope_objects", "reviewed_annotations_only", "smart", "ask_provider",
        }
        | _EXPECTED_KEYS,
    )
    query = _query(payload)
    smart = payload.get("smart", False)
    ask_provider = payload.get("ask_provider", False)
    if not isinstance(smart, bool) or not isinstance(ask_provider, bool):
        raise UIQueryFailure("invalid_query_policy", "Smart search must be a boolean.")
    limit = _integer(payload, "limit", default=20, minimum=1, maximum=100)
    family_mode = payload.get("family_mode", "confirmed_only")
    if family_mode not in ("confirmed_only", "include_candidates"):
        raise UIQueryFailure("invalid_query_policy", "Unsupported family search policy.")
    filters = SearchFilters(
        types=_strings(payload, "types"),
        roles=_strings(payload, "roles"),
        required_fields=_strings(payload, "required_fields"),
    )
    reviewed = payload.get("reviewed_annotations_only", False)
    if not isinstance(reviewed, bool):
        raise UIQueryFailure("invalid_query_policy", "Reviewed annotations must be a boolean.")
    scope_objects = _scope_objects(payload)
    before = query_scope_snapshot(scope, scope_objects=scope_objects, runtime=runtime)
    _check_expected(payload, before, required=False)
    active, mode, withheld = runtime, scope.search_mode, _Withheld()
    if smart and not ask_provider:
        active, mode, withheld = _stay_local(scope, runtime)

    def run(mode: str) -> SearchResults:
        if scope.workspace:
            return search_workspace_use_case(
                scope.workspace, query, **scope.selectors(),
                limit=limit, mode=mode, model_path=scope.model_path,
                n_threads=scope.n_threads, family_mode=family_mode, filters=filters,
                scope_objects=scope_objects,
                validated_only=reviewed,
                runtime=active,
            )
        assert scope.graph is not None
        return search_graph_use_case(
            scope.graph, query, limit=limit, mode=mode,
            model_path=scope.model_path, n_threads=scope.n_threads,
            family_mode=family_mode, filters=filters, focuses=scope.focuses,
            validated_only=reviewed,
            scope_object_ids=_graph_scope_ids(
                scope.graph, scope_objects, runtime=runtime,
            ),
            runtime=active,
        )

    result = run(mode)
    extra: dict[str, Any] = {}
    if smart and not result.hits and mode in _WORD_MODES and _has_index(scope, before, active):
        # The same order as `oparel ask --mode auto`: words first, meaning when words find nothing.
        # A stale or incompatible index leaves the honest empty answer in place.
        provider = load_settings(active).embedding.provider
        if provider != "local" and not ask_provider:
            withheld = replace(withheld, embedding=provider)
        else:
            with contextlib.suppress(RetrievalFailure):
                result = run("vector")
                extra["fallback_from"] = mode
    if withheld != _Withheld():
        extra["withheld"] = withheld.to_dict()
    _check_unchanged(scope, before, runtime, scope_objects=scope_objects)
    return {**before, **extra, "results": result.to_dict()}


_WORD_MODES = frozenset({"lexical", "bm25"})


@dataclass(frozen=True, slots=True)
class _Withheld:
    """Providers a search left out, because nobody has agreed to send them the question."""

    embedding: str | None = None
    reranker: str | None = None

    def to_dict(self) -> dict[str, object]:
        # A reranker reads the descriptions of the candidates, an embedding only the question.
        providers = sorted({item for item in (self.embedding, self.reranker) if item})
        return {"providers": providers, "descriptions": self.reranker is not None}


def _stay_local(
    scope: UIQueryScope, runtime: OparelRuntime | None,
) -> tuple[OparelRuntime, str, _Withheld]:
    """The configured search without the parts that would send the question to a provider.

    The settings are pinned, so a change of the selection cannot reach the running request.
    """
    active = snapshot_runtime(runtime, model_path=scope.model_path)
    settings = load_settings(active)
    mode, withheld = scope.search_mode, _Withheld()
    if settings.embedding.provider != "local" and mode not in _WORD_MODES:
        withheld = replace(withheld, embedding=settings.embedding.provider)
        mode = "lexical"
    if settings.reranker is not None and settings.reranker.provider != "local":
        withheld = replace(withheld, reranker=settings.reranker.provider)
        active = replace(active, retrieval_settings=replace(settings, reranker=None))
    return active, mode, withheld


def _has_index(
    scope: UIQueryScope, snapshot: dict[str, Any], runtime: OparelRuntime | None,
) -> bool:
    index = resolve_runtime(runtime).retrieval_index()
    names = snapshot["scope"].get("graphs") or [scope.graph]
    return all(index.path(name).is_file() for name in names)


def _request_keys(payload: dict[str, Any], allowed: set[str] | frozenset[str]) -> None:
    if not isinstance(payload, dict) or set(payload) - allowed:
        raise UIQueryFailure(
            "invalid_query_request",
            "Unsupported query parameters. Project scope and execution mode are server-owned.",
        )


def _query(payload: dict[str, Any]) -> str:
    value = payload.get("query")
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 2_000:
        raise UIQueryFailure("invalid_query", "Query must contain between 1 and 2000 characters.")
    return value.strip()


def _integer(
    payload: dict[str, Any], key: str, *, default: int, minimum: int, maximum: int,
) -> int:
    value = payload.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise UIQueryFailure("invalid_query_budget", "Query limit is outside its allowed range.")
    return value


def _strings(
    payload: dict[str, Any], key: str, *, maximum: int = 100,
) -> tuple[str, ...]:
    value = payload.get(key, [])
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        raise UIQueryFailure("invalid_query_request", f"Invalid {key} selection.")
    if len(value) > maximum:
        raise UIQueryFailure("invalid_query_request", f"Too many {key} values.")
    return tuple(value)


def _scope_objects(payload: dict[str, Any]) -> tuple[str, ...]:
    return _strings(payload, "scope_objects", maximum=_MAX_SCOPE_OBJECTS)


def _graph_scope_ids(
    graph_name: str,
    references: tuple[str, ...],
    *,
    runtime: OparelRuntime | None,
) -> tuple[str, ...]:
    if not references:
        return ()
    object_ids: list[str] = []
    for reference in references:
        selected_graph, separator, object_id = reference.partition(":")
        if not separator or selected_graph != graph_name or not object_id:
            raise UIQueryFailure(
                "invalid_query_scope", "Working-scope object belongs to another graph."
            )
        object_ids.append(object_id)
    store = resolve_runtime(runtime).graph_store()
    graph = store.load(graph_name)
    known = {node.id for node in graph.nodes if node.type in {"table", "view"}}
    if set(object_ids) - known:
        raise UIQueryFailure("invalid_query_scope", "Working-scope object no longer exists.")
    return tuple(object_ids)


def _check_expected(
    payload: dict[str, Any], snapshot: dict[str, Any], *, required: bool,
) -> None:
    if not required and not (_EXPECTED_KEYS & payload.keys()):
        return
    revisions = payload.get("expected_revisions")
    identity = payload.get("expected_scope_identity")
    if (
        not isinstance(revisions, dict)
        or any(not isinstance(key, str) or not isinstance(value, str)
               for key, value in revisions.items())
        or not isinstance(identity, str) or not identity
    ):
        raise UIQueryFailure(
            "query_revision_required", "Reload the project scope first."
        )
    if revisions != snapshot["revisions"] or identity != snapshot["scope_identity"]:
        _stale()


def _check_unchanged(
    scope: UIQueryScope, before: dict[str, Any], runtime: OparelRuntime | None,
    *, scope_objects: tuple[str, ...] = (),
) -> None:
    if query_scope_snapshot(
        scope, scope_objects=scope_objects, runtime=runtime,
    )["scope_identity"] != before["scope_identity"]:
        _stale()


def _stale() -> None:
    raise UIQueryFailure(
        "stale_query_scope", "The project scope changed. Reload and search again.",
        status=409,
    )
