"""The loopback HTTP adapter of the browser: static assets, session token and JSON API."""

from __future__ import annotations

import json
import secrets
import sys
import threading
import webbrowser
from collections.abc import Callable, Mapping
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from oparel.annotations.contracts import AnnotationFailure
from oparel.anomaly_signals import AnomalySignalsError
from oparel.entity_resolution.contracts import EntityResolutionFailure
from oparel.focus.contracts import FocusFailure
from oparel.graph.contracts import GraphFailure
from oparel.knowledge.contracts import KnowledgeFailure
from oparel.lineage.contracts import LineageFailure
from oparel.logical_joins.contracts import LogicalJoinFailure
from oparel.metric_semantics import MetricSemanticsFailure
from oparel.metrics.contracts import MetricFailure
from oparel.object_bindings.contracts import ObjectBindingFailure
from oparel.object_families.contracts import ObjectFamilyFailure
from oparel.providers.contracts import ProviderFailure
from oparel.reference_mapping.contracts import ReferenceMappingFailure
from oparel.relationships.core import RelationshipFailure
from oparel.retrieval.contracts import RetrievalFailure
from oparel.runtime import OparelRuntime
from oparel.search import SearchFailure
from oparel.semantic_concepts.contracts import SemanticConceptFailure
from oparel.semantics.contracts import SemanticFailure
from oparel.topology.contracts import LogicalTopologyFailure
from oparel.topology.endpoint_contracts import LogicalEndpointFailure
from oparel.ui.backend import OparelUIBackend
from oparel.ui.contracts import UIConfig, UIFailure
from oparel.ui.query_tools import UIQueryFailure
from oparel.workspaces.contracts import WorkspaceFailure

_MAX_REQUEST_BYTES = 256 * 1024


_STATIC_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".woff2": "font/woff2",
}


_PAGE = "explorer/index.html"
_ASSETS = {
    f"explorer/{name}" for name in (
        "index.html", "explorer.css", "main.js", "model.js", "layout.js", "pack.js", "network.js",
        "camera.js", "map.js", "netmap.js", "arrange.js", "system.js", "semantics.js", "layer.js",
        "flow.js", "columns.js", "followed.js", "jobs.js", "parts.js", "details.js", "review.js",
        "alerts.js", "search.js", "motion.js", "saves.js", "dom.js", "inter-latin.woff2",
    )
}


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address: tuple[str, int], backend: OparelUIBackend, token: str) -> None:
        super().__init__(address, _Handler)
        self.backend = backend
        self.token = token

    def handle_error(self, request: Any, client_address: Any) -> None:
        # A tab that closes while its answer is on the way is nothing the terminal has to report.
        if not isinstance(sys.exception(), ConnectionError):
            super().handle_error(request, client_address)


class _Handler(BaseHTTPRequestHandler):
    server: _Server

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if not self._trusted_host():
            return
        if path.startswith("/api/"):
            if self._valid_token():
                self._api_read(path, parse_qs(urlparse(self.path).query))
            return
        self._static(path)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if not self._trusted_host() or not self._valid_token():
            return
        if self.headers.get_content_type() != "application/json":
            self._json_error(UIFailure("invalid_content_type", "Expected application/json."))
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0 or length > _MAX_REQUEST_BYTES:
                raise UIFailure("request_too_large", "UI request is too large.", status=413)
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise UIFailure("invalid_request", "UI request root must be an object.")
            self._json(HTTPStatus.OK, self.server.backend.mutate(path, payload))
        except Exception as exc:  # boundary maps known domain failures to JSON
            self._json_error(_ui_failure(exc))

    def log_message(self, format: str, *args: object) -> None:
        return

    def _trusted_host(self) -> bool:
        """Reject requests addressed to another host name (DNS rebinding) before any work."""
        port = self.server.server_port
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}"}
        if self.headers.get("Host", "") in allowed:
            return True
        self._json_error(UIFailure("untrusted_host", "Unexpected Host header.", status=403))
        return False

    def _valid_token(self) -> bool:
        """Every API request, read or write, carries the session token from index.html."""
        if secrets.compare_digest(self.headers.get("X-Oparel-Token", ""), self.server.token):
            return True
        self._json_error(UIFailure("invalid_session", "Invalid UI session token.", status=403))
        return False

    def _api_read(self, path: str, query: dict[str, list[str]]) -> None:
        try:
            self._json(HTTPStatus.OK, self.server.backend.read(path, query))
        except Exception as exc:
            self._json_error(_ui_failure(exc))

    def _static(self, path: str) -> None:
        name = path.removeprefix("/") or _PAGE
        if name not in _ASSETS:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        resource = files("oparel.ui").joinpath("static", *name.split("/"))
        try:
            body = resource.read_bytes()
        except FileNotFoundError:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        if name == _PAGE:
            body = body.replace(b"__OPAREL_TOKEN__", self.server.token.encode("ascii"))
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", _STATIC_TYPES[Path(name).suffix])
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", _content_security_policy())
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def _json_error(self, failure: UIFailure) -> None:
        self._json(failure.status, {"error": {"code": failure.code, "message": str(failure)}})

    def _json(self, status: int, payload: Mapping[str, object]) -> None:
        body = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)


def run_ui(
    graph: str | None,
    *,
    workspace: str | None = None,
    systems: tuple[str, ...] = (),
    graphs: tuple[str, ...] = (),
    areas: tuple[str, ...] = (),
    schemas: tuple[str, ...] = (),
    zones: tuple[str, ...] = (),
    lineages: tuple[str, ...] = (),
    focuses: tuple[str, ...] = (),
    editable: bool = False,
    family_mode: str | None = None,
    anomaly: bool = False,
    anomaly_dir: Path | None = None,
    auto_reload: bool = True,
    port: int = 0,
    open_browser: bool = True,
    search_mode: str = "lexical",
    model_path: Path | None = None,
    n_threads: int | None = None,
    runtime: OparelRuntime | None = None,
    on_ready: Callable[[str], None] | None = None,
) -> int:
    if port < 0 or port > 65535:
        raise UIFailure("invalid_port", "Port must be between 0 and 65535.")
    if bool(graph) == bool(workspace):
        raise UIFailure(
            "ui_source_required",
            "Choose exactly one graph or one --workspace.",
        )
    backend = OparelUIBackend(
        UIConfig(
            graph=graph,
            workspace=workspace,
            systems=systems,
            graphs=graphs,
            areas=areas,
            schemas=schemas,
            zones=zones,
            lineages=lineages,
            focuses=focuses,
            editable=editable,
            family_mode=family_mode,
            anomaly=anomaly,
            anomaly_dir=anomaly_dir,
            auto_reload=auto_reload,
            search_mode=search_mode,
            model_path=model_path,
            n_threads=n_threads,
        ),
        runtime=runtime,
    )
    try:
        backend.bootstrap()
    except AnomalySignalsError as exc:
        raise _ui_failure(exc) from exc
    server = _Server(("127.0.0.1", port), backend, secrets.token_urlsafe(32))
    address = f"http://127.0.0.1:{server.server_port}/"
    if on_ready is None:
        mode = "edit" if editable else "read-only"
        print(f"Oparel UI ({mode}): {address}")
        print("Press Ctrl+C to stop.")
    else:
        on_ready(address)
    if open_browser:
        threading.Timer(0.15, lambda: webbrowser.open(address)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def _ui_failure(exc: Exception) -> UIFailure:
    if isinstance(exc, UIFailure):
        return exc
    if isinstance(exc, UIQueryFailure):
        return UIFailure(exc.code, str(exc), status=exc.status)
    if isinstance(
        exc,
        (
            AnnotationFailure,
            AnomalySignalsError,
            EntityResolutionFailure,
            FocusFailure,
            GraphFailure,
            KnowledgeFailure,
            LineageFailure,
            LogicalTopologyFailure,
            ObjectFamilyFailure,
            ObjectBindingFailure,
            LogicalJoinFailure,
            SemanticConceptFailure,
            LogicalEndpointFailure,
            MetricFailure,
            MetricSemanticsFailure,
            ReferenceMappingFailure,
            RelationshipFailure,
            RetrievalFailure,
            ProviderFailure,
            SearchFailure,
            SemanticFailure,
            WorkspaceFailure,
        ),
    ):
        code = getattr(exc, "code", "ui_operation_failed")
        status = 409 if code in {
            "focus_stale",
            "stale_graph",
            "stale_lineage",
            "stale_semantic_import",
            "stale_workspace",
            "stale_logical_topology",
            "stale_reference_mapping_candidate",
            "logical_topology_graph_revision_mismatch",
            "logical_topology_graph_rebase_forbidden",
            "reference_mapping_graph_revision_mismatch",
            "reference_mapping_review_conflict",
            "object_family_graph_revision_mismatch",
            "stale_object_family",
            "stale_index",
            "index_policy_mismatch",
            "model_index_mismatch",
        } else 400
        if code.endswith("_not_found"):
            status = 404
        return UIFailure(code, str(exc), status=status)
    if isinstance(exc, (json.JSONDecodeError, UnicodeDecodeError, ValueError)):
        return UIFailure("invalid_request", "The UI request is invalid.")
    return UIFailure("ui_operation_failed", str(exc), status=500)


def _content_security_policy() -> str:
    return "; ".join((
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self' data:",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'none'",
        "frame-ancestors 'none'",
        "form-action 'self'",
    ))
