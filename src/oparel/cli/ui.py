"""`oparel ui`: serve the local browser."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from oparel.cli._args import Subcommands, add_scope_arguments


def register(subcommands: Subcommands) -> None:
    """Add the `ui` command group to the top-level parser."""
    ui = subcommands.add_parser(
        "ui",
        help="Open the optional local graph, lineage, and annotation browser.",
    )
    ui.add_argument("graph", nargs="?", help="Single local graph to inspect.")
    ui.add_argument("--workspace", help="Open a workspace across one or more graphs.")
    ui.add_argument(
        "--state-root",
        type=Path,
        help="Explicit private Oparel state root; defaults to .oparel in the current directory.",
    )
    add_scope_arguments(ui)
    ui.add_argument(
        "--lineage",
        action="append",
        dest="lineages",
        help="Lineage document to include; repeat for multiple documents.",
    )
    ui.add_argument(
        "--focus",
        action="append",
        dest="focuses",
        help="Open one saved report or cube focus; repeat to combine focuses.",
    )
    ui.add_argument(
        "--edit",
        action="store_true",
        help="Allow explicit changes to texts, grains, joins, and data flows.",
    )
    ui.add_argument("--port", type=int, default=0, help="Loopback port; 0 selects a free port.")
    ui.add_argument("--no-open", action="store_true", help="Do not open the browser automatically.")
    ui.add_argument("--families", choices=("confirmed_only", "include_candidates"))
    ui.add_argument(
        "--search-mode", choices=("lexical", "bm25", "vector", "hybrid"),
        default="bm25", help="Local metadata search mode; BM25 needs no model index.",
    )
    ui.add_argument("--model", type=Path, dest="model_path")
    ui.add_argument("--threads", type=int, dest="n_threads")
    ui.add_argument(
        "--anomaly",
        "--observe",
        dest="anomaly",
        action="store_true",
        help="Load opt-in observation & anomaly signals from .oparel/anomaly/ into the browser.",
    )
    ui.add_argument(
        "--anomaly-dir",
        type=Path,
        help="Explicit directory of <graph>.signals.json sidecars (implies --anomaly).",
    )



def dispatch(args: argparse.Namespace) -> int | None:
    """Run a parsed `ui` command; return ``None`` for other commands."""
    if args.command != "ui":
        return None
    from oparel.active_scope import resolve_active_scope
    from oparel.runtime import OparelRuntime
    from oparel.ui.contracts import (
        UIFailure,
    )
    from oparel.ui.server import (
        run_ui,
    )

    rt = OparelRuntime.local(args.state_root) if args.state_root is not None else None
    graph_name = args.graph
    workspace_name = args.workspace
    if graph_name is None and workspace_name is None:
        active = resolve_active_scope(runtime=rt, required=False)
        if active is not None:
            if active.kind == "workspace":
                workspace_name = active.name
            else:
                graph_name = active.name

    try:
        return run_ui(
            graph_name,
            workspace=workspace_name,
            systems=tuple(args.systems or ()),
            graphs=tuple(args.graphs or ()),
            areas=tuple(args.areas or ()),
            schemas=tuple(args.schemas or ()),
            zones=tuple(args.zones or ()),
            lineages=tuple(args.lineages or ()),
            focuses=tuple(args.focuses or ()),
            editable=args.edit,
            anomaly=bool(args.anomaly or args.anomaly_dir is not None),
            anomaly_dir=args.anomaly_dir,
            family_mode=args.families,
            search_mode=args.search_mode,
            model_path=args.model_path,
            n_threads=args.n_threads,
            port=args.port,
            open_browser=not args.no_open,
            runtime=rt,
        )
    except UIFailure as exc:
        print(f"error [{exc.code}]: {exc}", file=sys.stderr)
        return 2
