"""The browser backend: one session's scope, its bootstrap payload and its API routes."""

from __future__ import annotations

import hashlib
import threading
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from oparel.annotations.application import (
    decide_annotation_use_case,
    edit_annotations_batch_use_case,
)
from oparel.anomaly_history import parse_pulse_days, pulse_overview
from oparel.anomaly_signals import load_anomaly_signals_for_graphs, resolve_anomaly_dir
from oparel.discovery.coverage_application import list_query_linked_coverages_use_case
from oparel.entity_resolution.application import (
    find_entity_resolution_candidates_for_graph_use_case,
)
from oparel.focus.application import list_focuses_use_case, load_focus_use_case
from oparel.focus.contracts import FocusDocument
from oparel.focus.core import require_current_focus
from oparel.graph.application import load_graph_use_case
from oparel.graph.contracts import GraphDocument
from oparel.graph.revision import graph_revision
from oparel.lineage.application import (
    decide_lineage_item_use_case,
    list_lineages_use_case,
    load_lineage_use_case,
    load_trace_measures,
)
from oparel.lineage.edit_application import edit_lineage_use_case
from oparel.lineage.edits import LineageConnection
from oparel.lineage.revision import lineage_revision
from oparel.lineage.traversal import DEFAULT_LINEAGE_STATES, Network, build_network
from oparel.object_families.application import (
    project_families_for_graphs_use_case,
)
from oparel.reference_mapping.application import (
    find_reference_mapping_candidates_for_graph_use_case,
)
from oparel.retrieval.settings import settings_path
from oparel.runtime import OparelRuntime, resolve_runtime
from oparel.semantics.application import (
    list_semantic_imports_use_case,
    load_semantic_import_use_case,
)
from oparel.topology.application import project_logical_topologies_for_graphs_use_case
from oparel.ui._parse import (
    optional_string,
    require_boolean,
    require_string,
)
from oparel.ui.contracts import UIConfig, UIFailure
from oparel.ui.payloads.focus import browser_focus_selection
from oparel.ui.payloads.graph import (
    browser_graph,
    browser_workspace,
)
from oparel.ui.payloads.lineage_columns import browser_column_paths, code_reader
from oparel.ui.payloads.lineage_flows import EXPLORER_EDGE_LIMIT, LineageFlowModel
from oparel.ui.query_tools import (
    UIQueryScope,
    search_metadata,
)
from oparel.ui.semantic_layers import (
    browser_semantic_layer,
    browser_semantic_layers,
    write_semantic_layer,
)
from oparel.ui.table_edits import (
    decide_browser_relationship,
    decide_browser_workspace_relationship,
    relationship_evidence,
    save_grain,
    save_relationship,
)
from oparel.workspaces.application import (
    list_workspaces_use_case,
    load_workspace_scope_use_case,
    load_workspace_use_case,
    resolve_workspace_scope_use_case,
)
from oparel.workspaces.scope import ResolvedScope


class OparelUIBackend:
    def __init__(self, config: UIConfig, *, runtime: OparelRuntime | None = None) -> None:
        self.config = config
        self.runtime = runtime
        self._anomaly_enabled = bool(config.anomaly or config.anomaly_dir is not None)
        self._auto_reload = bool(config.auto_reload)
        self._lineages = list(config.lineages)
        self._auto_discover_lineages = self._should_auto_discover_lineages(config.lineages)
        self._state_fingerprint: str | None = None
        self._reload_lock = threading.Lock()
        self._flow_objects: list[dict[str, Any]] | None = None
        self._flow_cache: tuple[object, LineageFlowModel] | None = None
        self._flow_lock = threading.Lock()
        self._column_cache: tuple[object, Network] | None = None
        self._column_lock = threading.Lock()
        self._pulse_scope: tuple[dict[tuple[str, str], dict[str, object]], tuple[str, ...]] | None
        self._pulse_scope = None
        self._pulse_lock = threading.Lock()

    def bootstrap(self) -> dict[str, Any]:
        return self._current_bootstrap(self.config.family_mode)

    def _current_bootstrap(self, family_mode: str | None) -> dict[str, Any]:
        """The view with the state on disk it was read from, so that a page can notice changes."""
        fingerprint, _changed = self._sync_disk_state()
        payload = self._bootstrap(family_mode)
        payload["state_fingerprint"] = fingerprint
        payload["hot_reload"] = self._auto_reload
        return payload

    def _bootstrap(self, family_mode: str | None) -> dict[str, Any]:
        names = self.config.focuses
        fallback_reason = "workspace_requires_full_projection"
        if (
            family_mode is not None
            and not self.config.workspace
            and not self._anomaly_enabled
        ):
            from oparel.ui.lazy_family_view import try_lazy_family_graph_view_use_case

            attempted = try_lazy_family_graph_view_use_case(
                self._single_graph(), family_mode=family_mode,
                workspaces=tuple(
                    load_workspace_use_case(name, runtime=self.runtime)
                    for name in list_workspaces_use_case(runtime=self.runtime)
                ),
                lineage_documents=tuple(
                    load_lineage_use_case(name, runtime=self.runtime)
                    for name in self._lineages
                ),
                editable=self.config.editable,
                has_focus=bool(names),
                runtime=self.runtime,
            )
            if attempted.payload is not None:
                payload = attempted.payload
                self._flow_objects = payload["objects"]
                return payload
            fallback_reason = attempted.fallback_reason or "full_projection_required"
        workspace = None
        scope = None
        if self.config.workspace:
            workspace, loaded_graphs, scope = load_workspace_scope_use_case(
                self.config.workspace, systems=self.config.systems,
                graphs=self.config.graphs, areas=self.config.areas,
                schemas=self.config.schemas, zones=self.config.zones,
                runtime=self.runtime,
            )
            graphs = tuple(loaded_graphs[name] for name in scope.graph_names)
        else:
            graph = load_graph_use_case(self._single_graph(), runtime=self.runtime)
            loaded_graphs = {graph.name: graph}
            graphs = (graph,)
        selected_focuses = self._selected_focus_documents(names, loaded_graphs) if names else ()
        documents = tuple(
            load_lineage_use_case(name, runtime=self.runtime) for name in self._lineages
        )
        anomaly_signals = (
            load_anomaly_signals_for_graphs(
                graphs,
                anomaly_dir=resolve_anomaly_dir(self.runtime, self.config.anomaly_dir),
            )
            if self._anomaly_enabled
            else None
        )
        if workspace is not None and scope is not None:
            families = (
                project_families_for_graphs_use_case(
                    graphs, mode=family_mode, runtime=self.runtime,
                )
                if family_mode is not None else None
            )
            logical_topology_projection = project_logical_topologies_for_graphs_use_case(
                graphs, runtime=self.runtime,
            ) if family_mode is not None else None
            semantic_imports = tuple(
                item
                for graph in graphs
                for item in list_semantic_imports_use_case(
                    graph_name=graph.name, runtime=self.runtime,
                )
            ) if family_mode is not None else ()
            payload = browser_workspace(
                graphs,
                scope,
                workspace=workspace,
                editable=self.config.editable,
                lineage_documents=documents,
                semantic_imports=semantic_imports,
                entity_resolution_matches=tuple(
                    match
                    for graph in graphs
                    for match in find_entity_resolution_candidates_for_graph_use_case(
                        graph, runtime=self.runtime,
                    )
                ) if family_mode is not None else (),
                query_linked_coverages=tuple(
                    coverage
                    for graph in graphs
                    for coverage in list_query_linked_coverages_use_case(
                        graph_name=graph.name, runtime=self.runtime,
                    )
                ) if family_mode is not None else (),
                logical_topologies=(
                    logical_topology_projection.documents if logical_topology_projection else ()
                ),
                logical_topology_stale_graphs=(
                    logical_topology_projection.stale_graphs if logical_topology_projection else ()
                ),
                reference_mapping_matches=tuple(
                    match
                    for graph in graphs
                    for match in find_reference_mapping_candidates_for_graph_use_case(
                        graph,
                        mode="confirmed_then_candidates",
                        runtime=self.runtime,
                    )
                ) if family_mode is not None else (),
                family_mode=family_mode,
                object_families=families.families if families else (),
                object_family_stale_graphs=families.stale_graphs if families else (),
                focus_documents=selected_focuses if family_mode is not None else (),
                anomaly_signals=anomaly_signals,
            )
        else:
            families = (
                project_families_for_graphs_use_case(
                    graphs, mode=family_mode, runtime=self.runtime,
                )
                if family_mode is not None else None
            )
            logical_topology_projection = project_logical_topologies_for_graphs_use_case(
                graphs, runtime=self.runtime,
            ) if family_mode is not None else None
            workspaces = tuple(
                load_workspace_use_case(name, runtime=self.runtime)
                for name in list_workspaces_use_case(runtime=self.runtime)
            )
            payload = browser_graph(
                graph,
                workspaces=workspaces,
                editable=self.config.editable,
                lineage_documents=documents,
                semantic_imports=(
                    list_semantic_imports_use_case(
                        graph_name=graph.name, runtime=self.runtime,
                    )
                    if family_mode is not None else ()
                ),
                entity_resolution_matches=find_entity_resolution_candidates_for_graph_use_case(
                    graph, runtime=self.runtime,
                ) if family_mode is not None else (),
                query_linked_coverages=list_query_linked_coverages_use_case(
                    graph_name=graph.name, runtime=self.runtime,
                ) if family_mode is not None else (),
                logical_topologies=(
                    logical_topology_projection.documents if logical_topology_projection else ()
                ),
                logical_topology_stale_graphs=(
                    logical_topology_projection.stale_graphs if logical_topology_projection else ()
                ),
                reference_mapping_matches=find_reference_mapping_candidates_for_graph_use_case(
                    graph,
                    mode="confirmed_then_candidates",
                    runtime=self.runtime,
                ) if family_mode is not None else (),
                family_mode=family_mode,
                object_families=families.families if families else (),
                object_family_stale_graphs=families.stale_graphs if families else (),
                focus_documents=selected_focuses if family_mode is not None else (),
                anomaly_signals=anomaly_signals,
            )
        if selected_focuses and family_mode is None:
            # The page keeps the rest of the scope as the surroundings of the focus.
            payload["focus_selection"] = browser_focus_selection(selected_focuses)
        if family_mode is not None:
            from oparel.ui.lazy_family_view import full_family_projection_storage

            payload["storage"] = full_family_projection_storage(fallback_reason)
        self._flow_objects = payload["objects"]
        return payload

    def mutate(self, route: str, payload: dict[str, Any]) -> Mapping[str, object]:
        if route == "/api/search":
            return self._search(payload)
        if route == "/api/families/view":
            return self._families_view(payload)
        self._require_editable()
        handler = _EDIT_ROUTES.get(route)
        if handler is not None:
            return handler(self, payload)
        raise UIFailure("route_not_found", "Unknown UI API route.", status=404)

    def _search(self, payload: dict[str, Any]) -> dict[str, Any]:
        scope = UIQueryScope(
            graph=self.config.graph, workspace=self.config.workspace,
            systems=self.config.systems, graphs=self.config.graphs,
            areas=self.config.areas, schemas=self.config.schemas, zones=self.config.zones,
            focuses=self.config.focuses, search_mode=self.config.search_mode,
            model_path=self._retrieval_model_path(), n_threads=self.config.n_threads,
        )
        return search_metadata(scope, payload, runtime=self.runtime)

    def _families_view(self, payload: dict[str, Any]) -> dict[str, Any]:
        mode = optional_string(payload.get("mode"))
        if mode not in {None, "confirmed_only", "include_candidates"}:
            raise UIFailure("invalid_object_family_mode", "Unsupported family policy.")
        return self._current_bootstrap(mode)

    def _lineage_flow_model(self) -> LineageFlowModel:
        """The joined flow for the current scope, rebuilt only when a source really changed."""
        if self._flow_objects is None:
            self.bootstrap()
        store = resolve_runtime(self.runtime).lineage_store()
        signatures = tuple(_file_signature(store.path(name)) for name in self._lineages)
        key = (id(self._flow_objects), signatures)
        with self._flow_lock:
            if self._flow_cache is None or self._flow_cache[0] != key:
                documents = tuple(
                    load_lineage_use_case(name, runtime=self.runtime) for name in self._lineages
                )
                self._flow_cache = (key, LineageFlowModel(documents, self._flow_objects or ()))
            return self._flow_cache[1]

    def _lineage_edge(self, edge_id: str) -> dict[str, Any]:
        if not edge_id:
            raise UIFailure("invalid_request", "Choose a lineage edge.")
        detail = self._lineage_flow_model().edge_detail(
            edge_id,
            roots=(Path.cwd(), resolve_runtime(self.runtime).root.parent),
        )
        if detail is None:
            raise UIFailure("lineage_edge_not_found", "This lineage edge is gone.", status=404)
        return {"editable": self.config.editable, **detail}

    def _column_network(self) -> Network:
        """The network the command line traces, for the current scope."""
        state = resolve_runtime(self.runtime)
        graphs, lineages = self._graph_names(), tuple(self._lineages)
        store, imports = state.lineage_store(), state.semantic_import_store()
        key = tuple(_file_signature(path) for path in (
            *(state.graph_store().path(name) for name in graphs),
            *(store.path(name) for name in lineages),
            *(imports.path(name) for name in imports.list()),
        )), graphs, lineages
        with self._column_lock:
            if self._column_cache is None or self._column_cache[0] != key:
                # Without any lineage the graphs still say which columns there are to connect.
                self._column_cache = (key, build_network(
                    tuple(store.load(name) for name in lineages),
                    tuple(state.graph_store().load(name) for name in graphs),
                    DEFAULT_LINEAGE_STATES,
                    load_trace_measures(graphs, runtime=self.runtime),
                ))
            return self._column_cache[1]

    def _column_paths(self, table: str) -> dict[str, Any]:
        return browser_column_paths(self._column_network(), table, code=code_reader(
            tuple(load_lineage_use_case(name, runtime=self.runtime) for name in self._lineages),
            roots=(Path.cwd(), resolve_runtime(self.runtime).root.parent),
        ))

    def _post_lineage_column(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Confirm or take out where one column comes from, as `oparel lineage connect` would."""
        wanted = payload.get("edges")
        if not isinstance(wanted, list) or not wanted or not all(
            isinstance(item, str) for item in wanted
        ):
            raise UIFailure("invalid_request", "Choose where the column comes from.")
        decision = require_string(payload, "decision")
        if decision not in {"validate", "reject"}:
            raise UIFailure("invalid_request", "Unsupported decision.")
        columns = self._column_network().columns
        known = {edge.id: edge for edges in columns.into.values() for edge in edges}
        if not set(wanted) <= known.keys():
            raise UIFailure(
                "stale_lineage", "This changed in the meantime. Open the column again.",
                status=409,
            )
        return self._edit_columns(payload, tuple(
            LineageConnection(known[item].source_id, known[item].target_id) for item in wanted
        ), disconnect=decision == "reject")

    def _post_lineage_connect(self, payload: dict[str, Any]) -> dict[str, Any]:
        """A person states which column another one is made from."""
        ends = require_string(payload, "source"), require_string(payload, "target")
        if not set(ends) <= self._column_network().columns.parents.keys():
            raise UIFailure("invalid_request", "Choose a column of a table in this scope.")
        return self._edit_columns(payload, (LineageConnection(*ends),))

    def _edit_columns(
        self, payload: dict[str, Any], connections: tuple[LineageConnection, ...],
        *, disconnect: bool = False,
    ) -> dict[str, Any]:
        table = require_string(payload, "table")
        saved = edit_lineage_use_case(connections, disconnect=disconnect, runtime=self.runtime)
        for document in saved.documents:
            if document.name not in self._lineages:  # the first edit by hand began a new overlay
                self._lineages.append(document.name)
        return self._column_paths(table)

    def _post_annotation_save(self, payload: dict[str, Any]) -> dict[str, Any]:
        """A text a person wrote or chose counts as confirmed, in one step."""
        graph_name = self._check_graph_revision(payload)
        result = edit_annotations_batch_use_case(
            graph_name,
            [{
                "target": require_string(payload, "reference"),
                "patch": {"description": require_string(payload, "description")},
            }],
            reason=require_string(payload, "reason"),
            validate=True,
            runtime=self.runtime,
        )
        return {
            "record": result.records[0].to_dict(), "revision": graph_revision(result.graph),
        }


    def _post_grain_save(self, payload: dict[str, Any]) -> dict[str, Any]:
        return save_grain(self._check_graph_revision(payload), payload, runtime=self.runtime)


    def _post_relationship_save(self, payload: dict[str, Any]) -> dict[str, Any]:
        return save_relationship(
            self._check_graph_revision(payload), payload, runtime=self.runtime
        )


    def _post_relationship_decision(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.config.workspace and payload.get("graph") is None:
            return decide_browser_workspace_relationship(
                self.config.workspace, payload, graph_names=self._graph_names(),
                runtime=self.runtime,
            )
        return decide_browser_relationship(
            self._check_graph_revision(payload), payload, runtime=self.runtime
        )


    def _layer_graph(self, name: str) -> str:
        document = load_semantic_import_use_case(name, runtime=self.runtime)
        if document.graph_name is None or document.graph_name not in self._graph_names():
            raise UIFailure(
                "semantic_import_outside_scope",
                f"Semantic import is outside the UI scope: {name}",
            )
        return document.graph_name


    def _post_semantic_sync(self, payload: dict[str, Any]) -> dict[str, object]:
        name = require_string(payload, "name")
        self._layer_graph(name)
        return write_semantic_layer(name, require_string(payload, "plan"), runtime=self.runtime)


    def _post_annotation_decision(self, payload: dict[str, Any]) -> dict[str, Any]:
        graph_name = self._check_graph_revision(payload)
        result = decide_annotation_use_case(
            graph_name,
            require_string(payload, "reference"),
            state=require_string(payload, "state"),
            reason=require_string(payload, "reason"),
            include_fields=require_boolean(payload, "include_fields", default=False),
            runtime=self.runtime,
        )
        return {
            "records": [record.to_dict() for record in result.records],
            "revision": graph_revision(result.graph),
        }


    def _post_lineage_decision(self, payload: dict[str, Any]) -> dict[str, Any]:
        result = decide_lineage_item_use_case(
            require_string(payload, "lineage"),
            require_string(payload, "item_id"),
            decision=require_string(payload, "decision"),
            reason=require_string(payload, "reason"),
            expected_revision=require_string(payload, "revision"),
            runtime=self.runtime,
        )
        answer: dict[str, Any] = {
            "item": result.item.to_dict(),
            "revision": lineage_revision(result.document),
        }
        edge = payload.get("edge")
        if isinstance(edge, str) and edge:
            # Asked here rather than by loading the edge: its removal is an outcome, not an error.
            answer["edge_exists"] = edge in self._lineage_flow_model().edges
        return answer


    def _focus_documents(self, graph_names: tuple[str, ...]) -> tuple[FocusDocument, ...]:
        """The saved focuses that need nothing outside these graphs."""
        documents = []
        for name in list_focuses_use_case(runtime=self.runtime):
            document = load_focus_use_case(name, runtime=self.runtime)
            required = {item.name for item in document.sources if item.kind == "graph"}
            if required and required <= set(graph_names):
                documents.append(document)
        return tuple(documents)

    def _selected_focus_documents(
        self, names: tuple[str, ...], graphs: Mapping[str, GraphDocument],
    ) -> tuple[FocusDocument, ...]:
        if len(names) != len(set(names)):
            raise UIFailure("duplicate_focus", "Select every focus at most once.")
        allowed = {item.name: item for item in self._focus_documents(tuple(graphs))}
        outside = sorted(set(names) - set(allowed))
        if outside:
            raise UIFailure(
                "focus_outside_scope",
                f"Focus is outside the UI scope: {', '.join(outside)}",
            )
        documents = tuple(allowed[name] for name in names)
        known = set(list_lineages_use_case(runtime=self.runtime))
        for document in documents:
            require_current_focus(document, graphs=dict(graphs), lineages={
                item.name: load_lineage_use_case(item.name, runtime=self.runtime)
                for item in document.sources if item.kind == "lineage" and item.name in known
            })
        return documents

    def read(
        self, route: str, query: Mapping[str, list[str]] | None = None,
    ) -> Mapping[str, object]:
        if route == "/api/lineage/edge":
            return self._lineage_edge((query or {}).get("id", [""])[0])
        if route == "/api/lineage/columns":
            return self._column_paths((query or {}).get("table", [""])[0])
        if route == "/api/bootstrap":
            return self.bootstrap()
        if route == "/api/lineage/flows":
            return self._lineage_flow_model().payload(limit=EXPLORER_EDGE_LIMIT)
        if route == "/api/semantic/layers":
            return browser_semantic_layers(self._graph_names(), runtime=self.runtime)
        if route == "/api/semantic/layer":
            name = (query or {}).get("name", [""])[0]
            graph = load_graph_use_case(self._layer_graph(name), runtime=self.runtime)
            return browser_semantic_layer(name, graph, runtime=self.runtime)
        if route == "/api/relationship/evidence":
            values = {key: item[0] for key, item in (query or {}).items()}
            return relationship_evidence(
                self._payload_graph(values), values.get("id", ""), runtime=self.runtime
            )
        if route == "/api/reload":
            fingerprint, changed = self._sync_disk_state()
            return {
                "auto_reload": self._auto_reload,
                "changed": changed,
                "fingerprint": fingerprint,
                "lineages": list(self._lineages),
            }
        if route == "/api/anomaly/pulse":
            return self._pulse((query or {}).get("days", [None])[0])
        raise UIFailure("route_not_found", "Unknown UI API route.", status=404)

    def _should_auto_discover_lineages(self, configured: tuple[str, ...]) -> bool:
        if not self._auto_reload:
            return False
        if not configured:
            return True
        try:
            existing = set(list_lineages_use_case(runtime=self.runtime))
        except Exception:
            return False
        return bool(existing) and set(configured) >= existing

    def _compute_disk_fingerprint(self) -> tuple[str, tuple[str, ...]]:
        rt = resolve_runtime(self.runtime)
        parts: list[str] = []
        if self.config.workspace:
            ws_path = rt.workspace_store().path(self.config.workspace)
            parts.append(f"ws:{self.config.workspace}:{_file_signature(ws_path)}")
            try:
                ws = load_workspace_use_case(self.config.workspace, runtime=self.runtime)
                graph_names = sorted({g for s in ws.systems for g in s.graphs})
            except Exception:
                graph_names = []
        else:
            graph_names = [self._single_graph()] if self.config.graph else []

        g_store = rt.graph_store()
        for gname in graph_names:
            parts.append(f"g:{gname}:{_file_signature(g_store.path(gname))}")

        l_store = rt.lineage_store()
        try:
            disk_lineages = list_lineages_use_case(runtime=self.runtime)
        except OSError:
            disk_lineages = tuple(self._lineages)
        active_lineages = (
            disk_lineages
            if self._auto_discover_lineages
            else tuple(name for name in self._lineages if name in set(disk_lineages))
        )
        for lname in active_lineages:
            parts.append(f"l:{lname}:{_file_signature(l_store.path(lname))}")

        sem_store = rt.semantic_import_store()
        try:
            sem_names = sem_store.list()
        except OSError:
            sem_names = ()
        for sname in sem_names:
            parts.append(f"s:{sname}:{_file_signature(sem_store.path(sname))}")

        digest = hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:16]
        return digest, active_lineages

    def _sync_disk_state(self) -> tuple[str, bool]:
        if not self._auto_reload:
            return (self._state_fingerprint or "", False)
        with self._reload_lock:
            fingerprint, active_lineages = self._compute_disk_fingerprint()
            changed = self._state_fingerprint is not None and fingerprint != self._state_fingerprint
            if changed or self._state_fingerprint is None:
                self._lineages = list(active_lineages)
                self._state_fingerprint = fingerprint
                if changed:
                    with self._flow_lock:
                        self._flow_cache = None
                    with self._pulse_lock:
                        self._pulse_scope = None
            return (fingerprint, changed)

    def _pulse(self, days: str | None) -> Mapping[str, object]:
        """Time series of the row counts; absent without ``--anomaly``."""
        if not self._anomaly_enabled:
            raise UIFailure("route_not_found", "Unknown UI API route.", status=404)
        objects, graph_names = self._pulse_objects()
        anomaly_dir = resolve_anomaly_dir(self.runtime, self.config.anomaly_dir)
        signals = load_anomaly_signals_for_graphs(
            tuple(load_graph_use_case(name, runtime=self.runtime) for name in graph_names),
            anomaly_dir=anomaly_dir,
        )
        return pulse_overview(anomaly_dir, objects, signals, days=parse_pulse_days(days))

    def _pulse_objects(
        self,
    ) -> tuple[dict[tuple[str, str], dict[str, object]], tuple[str, ...]]:
        """The physical objects of this session, also while families stand in for them."""
        with self._pulse_lock:
            if self._pulse_scope is None:
                payload = self._bootstrap(None)
                objects = {
                    (str(item["graph"]), str(item["object_id"])): {
                        "id": item.get("id"), "label": item.get("label"),
                        "type": item.get("type"),
                    }
                    for item in payload["objects"]
                    if item.get("graph") and item.get("object_id")
                    and item.get("type") in {"table", "view"}
                }
                self._pulse_scope = (objects, tuple(sorted({key[0] for key in objects})))
            return self._pulse_scope

    def _require_editable(self) -> None:
        if not self.config.editable:
            raise UIFailure(
                "read_only", "Restart Oparel UI with --edit to change data.", status=403
            )

    def _retrieval_model_path(self) -> Path | None:
        if settings_path(self.runtime).is_file() or (
            self.runtime is not None and self.runtime.retrieval_settings is not None
        ):
            return None
        return self.config.model_path


    def _check_graph_revision(self, payload: dict[str, Any]) -> str:
        graph_name = self._payload_graph(payload)
        expected = require_string(payload, "revision")
        current = graph_revision(load_graph_use_case(graph_name, runtime=self.runtime))
        if expected != current:
            raise UIFailure(
                "stale_graph",
                "The graph changed after this page was loaded. Reload before saving.",
                status=409,
            )
        return graph_name

    def _scope(self) -> ResolvedScope:
        if not self.config.workspace:
            raise UIFailure("workspace_required", "A workspace is required for scoped UI mode.")
        return resolve_workspace_scope_use_case(
            self.config.workspace,
            systems=self.config.systems,
            graphs=self.config.graphs,
            areas=self.config.areas,
            schemas=self.config.schemas,
            zones=self.config.zones,
            runtime=self.runtime,
        )

    def _graph_names(self) -> tuple[str, ...]:
        if self.config.workspace:
            return self._scope().graph_names
        return (self._single_graph(),)

    def _single_graph(self) -> str:
        if self.config.graph:
            return self.config.graph
        raise UIFailure(
            "ui_source_required",
            "Choose a graph or pass --workspace for a multi-graph view.",
        )

    def _payload_graph(self, payload: dict[str, Any]) -> str:
        value = optional_string(payload.get("graph"))
        names = self._graph_names()
        if value is None:
            if len(names) == 1:
                return names[0]
            raise UIFailure(
                "graph_required",
                "Choose the graph that owns the object before saving.",
            )
        if value not in names:
            raise UIFailure("graph_outside_scope", f"Graph is outside the UI scope: {value}")
        return value

def _file_signature(path: Path) -> tuple[int, int]:
    """Saves replace the file, so its time and size tell whether a document changed."""
    try:
        status = path.stat()
    except OSError:
        return (0, 0)
    return (status.st_mtime_ns, status.st_size)


# POST routes that change stored knowledge; they require the browser's edit mode.
_EDIT_ROUTES: dict[str, Callable[[OparelUIBackend, dict[str, Any]], Mapping[str, object]]] = {
    "/api/annotation/save": OparelUIBackend._post_annotation_save,
    "/api/annotation/grain": OparelUIBackend._post_grain_save,
    "/api/relationship/save": OparelUIBackend._post_relationship_save,
    "/api/relationship/decision": OparelUIBackend._post_relationship_decision,
    "/api/semantic/sync": OparelUIBackend._post_semantic_sync,
    "/api/annotation/decision": OparelUIBackend._post_annotation_decision,
    "/api/lineage/decision": OparelUIBackend._post_lineage_decision,
    "/api/lineage/column": OparelUIBackend._post_lineage_column,
    "/api/lineage/connect": OparelUIBackend._post_lineage_connect,
}
