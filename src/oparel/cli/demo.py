"""`oparel demo`: open a complete synthetic estate, or create single demo sources."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from oparel.cli._args import Subcommands, add_format_argument
from oparel.cli._output import print_json
from oparel.demo import DEFAULT_DIRECTORY, DemoEstate, create_demo_use_case, prepare_demo_use_case


def register(subcommands: Subcommands) -> None:
    """Add the `demo` command group to the top-level parser."""
    demo = subcommands.add_parser(
        "demo",
        help="Open a complete demo: a synthetic retail company, from shop to report.",
        description=(
            "Create a synthetic retail company in a folder and open it in the browser: six SQLite "
            "databases, their graphs, meanings, joins, lineage, a semantic model and one finding. "
            "It needs no account, no configuration and no model. A second call opens the same "
            "demo again."
        ),
    )
    demo.add_argument(
        "--dir", type=Path, default=Path(DEFAULT_DIRECTORY), dest="directory", metavar="DIR",
        help=f"Folder of the demo (default: ./{DEFAULT_DIRECTORY}). Other folders are not touched.",
    )
    demo.add_argument(
        "--reset", action="store_true",
        help="Build the demo in this folder again and lose the changes made in it.",
    )
    demo.add_argument("--port", type=int, default=0, help="Loopback port; 0 selects a free port.")
    demo.add_argument(
        "--no-open", action="store_true", help="Do not open the browser automatically.")
    demo.add_argument(
        "--no-ui", action="store_true", help="Create the demo and return, without the browser.")
    demo_commands = demo.add_subparsers(dest="demo_command")
    demo_create = demo_commands.add_parser(
        "create",
        help="Create a local demo source and its private connector configuration.",
    )
    demo_create.add_argument("name", choices=("retail-dwh",))
    demo_create.add_argument("--path", type=Path, help="SQLite target path.")
    demo_create.add_argument("--version", type=int, choices=(1, 2), default=1)
    demo_create.add_argument(
        "--force",
        action="store_true",
        help="Replace an existing demo database and configuration.",
    )
    add_format_argument(demo_create)


def dispatch(args: argparse.Namespace) -> int | None:
    """Run a parsed `demo` command; return ``None`` for other commands."""
    if args.command != "demo":
        return None
    if args.demo_command is None:
        return _open(args)
    result = create_demo_use_case(
        args.name,
        path=args.path,
        version=args.version,
        force=args.force,
    )
    if args.format == "json":
        print_json(result.to_dict())
    else:
        print(f"Created demo: {result.name} v{result.version}")
        print(f"Database: {result.database_path}")
        print(f"Connector config: {result.config_path}")
        print(f"Next: oparel connector probe sqlite --config {result.config_path}")
    return 0


def _open(args: argparse.Namespace) -> int:
    estate = prepare_demo_use_case(
        args.directory, reset=args.reset, progress=lambda message: print(f"  {message}"),
    )
    print(
        f"{'Created' if estate.created else 'Found'} a synthetic retail company in "
        f"{estate.directory}\n"
        f"  {estate.systems} systems, {estate.tables} tables, {estate.columns} columns, "
        f"{estate.scripts} SQL scripts, {estate.measures} measures"
    )
    _print_next(estate)
    if args.no_ui:
        return 0
    from oparel.runtime import OparelRuntime
    from oparel.ui.server import run_ui

    def ready(address: str) -> None:
        print(f"Open in your browser: {address}\nPress Ctrl+C to stop.", flush=True)

    return run_ui(
        None, workspace=estate.workspace, editable=True, anomaly=True, search_mode="bm25",
        port=args.port, open_browser=not args.no_open,
        runtime=OparelRuntime.local(estate.state_root), on_ready=ready,
    )


def _print_next(estate: DemoEstate) -> None:
    oparel = _command()
    here = Path.cwd()
    inside = estate.directory.is_relative_to(here)
    folder = estate.directory.relative_to(here) if inside else estate.directory
    print(f"""
The same graph on the command line, in a second terminal:
  cd {folder}
  {oparel} lineage upstream reports.sales_overview.net_revenue --format pretty
  {oparel} observe digest --workspace {estate.workspace} --as-of {estate.as_of}
  {oparel} ask "Which customers still owe us money?"
""")


def _command() -> str:
    """How the reader can call Oparel again: ``uvx`` leaves no command behind."""
    temporary = {"uv", "archive-v0"} <= set(Path(sys.prefix).resolve().parts)
    return "uvx oparel" if temporary else "oparel"
