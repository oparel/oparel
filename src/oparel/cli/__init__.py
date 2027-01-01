"""The ``oparel`` command line.

Every command group lives in its own module with the same two functions::

    def register(subcommands: Subcommands) -> None   # add the argparse subtree
    def dispatch(args: argparse.Namespace) -> int | None   # run it, or None if not ours

``_COMMAND_MODULES`` lists the groups in the order they appear in ``oparel --help``. Modules are
imported lazily on dispatch so single commands (especially ``oparel version``) do not pay to import
every domain package. Command modules only translate arguments into application use cases and
render the result; they hold no domain logic.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
from collections.abc import Sequence
from types import ModuleType

from oparel import __version__
from oparel.cli._terminal import FORMAT_ENVIRONMENT, preferred_format
from oparel.errors import OparelError

# Order defines `oparel --help-all` and `build_parser()`: (module_name, (subcommand_names...)).
_COMMAND_SPECS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("porcelain", ("use", "status", "ask", "explore", "refresh", "annotate")),
    ("package", ("package",)),
    ("bundle", ("bundle",)),
    ("sync", ("sync",)),
    ("demo", ("demo",)),
    ("workspace", ("workspace",)),
    ("source", ("source",)),
    ("connector", ("connector",)),
    ("hub", ("hub",)),
    ("knowledge", ("knowledge",)),
    ("provider", ("provider",)),
    ("model", ("model",)),
    ("index", ("index",)),
    ("graph", ("graph",)),
    ("observe", ("observe",)),
    ("ui", ("ui",)),
    ("mcp", ("mcp",)),
    ("lineage", ("lineage",)),
    ("semantic", ("semantic",)),
    ("entity", ("entity",)),
    ("discovery", ("discovery", "agent")),
    ("topology", ("topology",)),
    ("family", ("family",)),
    ("binding", ("binding",)),
    ("concept", ("concept",)),
    ("metric", ("metric",)),
    ("logical_join", ("logical-join",)),
    ("reference_mapping", ("reference-mapping",)),
    ("focus", ("focus",)),
    ("search", ("search",)),
    ("context", ("context",)),
    ("grounding", ("grounding",)),
    ("annotation", ("annotation",)),
    ("relationship", ("relationship",)),
    ("retrieval", ("retrieval",)),
)

_PORCELAIN_HELP = """usage: oparel [-h] [--help-all] [--version] <command> ...

Compile trusted analytics context for coding agents.

Everyday commands (Porcelain):
  use        Show, set, or clear the active workspace or graph scope
  status     Unified overview of active scope, graphs, annotations, and lineage
  ask        Search, compile context, and optionally trace lineage in one call
  explore    List objects or inspect one table/view with fields, joins, and lineage
  refresh    Refresh one or all bound source graphs and report schema changes
  annotate   Coverage, next tasks, and atomic batch edits on the active scope
  ui         Launch the local browser UI for inspecting graphs and lineage
  version    Print the installed Oparel version

Tip: Run `oparel <command> --help` for command options, or `oparel --help-all`
     to list all 40 command groups including advanced plumbing commands.
"""

_ALL_HELP_CATEGORIES: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    (
        "Everyday (Porcelain)",
        (
            ("use", "Show, set, or clear the active workspace or graph scope"),
            ("status", "Unified overview of active scope, graphs, annotations, and lineage"),
            ("ask", "Search, compile context, and optionally trace lineage in one call"),
            ("explore", "List objects or inspect one table/view with fields, joins, and lineage"),
            ("refresh", "Refresh one or all bound source graphs and report schema changes"),
            ("annotate", "Coverage, next tasks, and atomic batch edits on the active scope"),
            ("ui", "Launch the local browser UI"),
            ("version", "Print the installed Oparel version"),
        ),
    ),
    (
        "Catalog, Sources & Workspaces",
        (
            ("workspace", "Organize graphs into systems, areas, schemas, and zones"),
            ("source", "Manage private logical sources and connector-backed graphs"),
            ("graph", "Build, inspect, diff, and slice metadata graphs"),
            ("connector", "Probe, discover, or scaffold connectors directly"),
            ("observe", "Bounded read-only data profiling and pulse checks"),
            ("demo", "Create deterministic local demo warehouses"),
            ("hub", "Discover and install Oparel Hub extensions"),
        ),
    ),
    (
        "Lineage, Semantics & Modeling",
        (
            ("lineage", "Build, review, and trace SQL / PySpark / manual lineage"),
            ("semantic", "Import BI semantic models (Power BI / Tabular / DAX)"),
            ("annotation", "Low-level annotation planning, proposals, and review"),
            ("relationship", "Manage reviewed join relationships"),
            ("logical-join", "Manage logical join candidates across graphs"),
            ("metric", "Define and inspect scoped business metrics"),
            ("concept", "Manage semantic concepts"),
            ("entity", "Entity resolution and alias groups"),
            ("family", "Object family clustering"),
            ("topology", "Logical topology projections"),
            ("binding", "Semantic bindings"),
            ("reference-mapping", "Reference value mappings"),
        ),
    ),
    (
        "Retrieval, Context & Knowledge",
        (
            ("search", "Rank graph or workspace objects (lexical/bm25/vector/hybrid)"),
            ("context", "Compile deterministic context packets"),
            ("focus", "Create and manage reusable focus subsets"),
            ("knowledge", "Attach scoped markdown/text knowledge documents"),
            ("index", "Build and inspect retrieval indexes"),
            ("retrieval", "Configure embedding and rerank settings"),
            ("grounding", "Ground SQL queries against reviewed metadata"),
            ("discovery", "Agent discovery workflows (alias: agent)"),
        ),
    ),
    (
        "Governance, Packaging & Integrations",
        (
            ("mcp", "Serve Oparel tools over Model Context Protocol"),
            ("provider", "Configure LLM providers for batch annotation"),
            ("model", "Manage local embedding and rerank models"),
            ("package", "Pack, verify, and unpack portable .oparel snapshots"),
            ("bundle", "Build offline installation bundles"),
            ("sync", "Publish and apply signed metadata updates across sites"),
        ),
    ),
)


def _format_all_help() -> str:
    lines = [
        "usage: oparel [-h] [--help-all] [--version] <command> ...",
        "",
        "Compile trusted analytics context for coding agents.",
        "",
    ]
    for title, entries in _ALL_HELP_CATEGORIES:
        lines.append(f"{title}:")
        for cmd, desc in entries:
            lines.append(f"  {cmd:<18} {desc}")
        lines.append("")
    lines.append("Run `oparel <command> --help` for full options of any command.")
    return "\n".join(lines) + "\n"

_COMMAND_TO_MODULE: dict[str, str] = {
    command_name: module_name
    for module_name, command_names in _COMMAND_SPECS
    for command_name in command_names
}

_CONTEXT_SUBCOMMANDS = {
    "bootstrap", "build", "prefix", "brief", "diff", "impact", "expand", "-h", "--help",
}


def _load_command_module(module_name: str) -> ModuleType:
    return importlib.import_module(f"oparel.cli.{module_name}")


def _new_root_parser() -> tuple[
    argparse.ArgumentParser,
    argparse._SubParsersAction[argparse.ArgumentParser],
]:
    parser = argparse.ArgumentParser(
        prog="oparel",
        description="Compile trusted analytics context for coding agents.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subcommands = parser.add_subparsers(dest="command")
    subcommands.add_parser("version", help="Print the installed Oparel version.")
    return parser, subcommands


def build_parser() -> argparse.ArgumentParser:
    """Assemble the complete ``oparel`` argument parser."""
    parser, subcommands = _new_root_parser()
    for module_name, _ in _COMMAND_SPECS:
        _load_command_module(module_name).register(subcommands)
    return parser


def _report_error(exc: OparelError, *, output_format: str) -> None:
    """Write a failure to stderr; stdout stays empty so a pipe never reads half a result."""
    if output_format == "json":
        print(json.dumps(exc.to_dict(), ensure_ascii=False, sort_keys=True), file=sys.stderr)
        return
    if output_format == "pretty":
        from oparel.cli._pretty import render_error

        render_error(exc, sys.stderr)
        return
    print(f"error [{exc.code}]: {exc}", file=sys.stderr)
    if exc.hint:
        print(f"hint: {exc.hint}", file=sys.stderr)


def main(argv: Sequence[str] | None = None) -> int:
    """Run one ``oparel`` invocation and return its process exit status."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    # `oparel context GRAPH QUERY` is shorthand for `oparel context build GRAPH QUERY`.
    if arguments[:1] == ["context"] and arguments[1:2] and arguments[1] not in _CONTEXT_SUBCOMMANDS:
        arguments.insert(1, "build")

    if arguments == ["version"]:
        print(__version__)
        return 0
    if arguments == ["--version"]:
        print(f"oparel {__version__}")
        return 0
    if not arguments or arguments in (["-h"], ["--help"]):
        print(_PORCELAIN_HELP, end="")
        return 0
    if arguments == ["--help-all"]:
        print(_format_all_help(), end="")
        return 0

    configured = os.environ.get(FORMAT_ENVIRONMENT, "").strip()
    if configured and preferred_format() is None:
        print(
            f"warning: ignoring {FORMAT_ENVIRONMENT}={configured!r}; use 'text' or 'pretty'.",
            file=sys.stderr,
        )

    first = arguments[0] if arguments else None
    module_name = _COMMAND_TO_MODULE.get(first) if first is not None else None
    if module_name is not None:
        module = _load_command_module(module_name)
        parser, subcommands = _new_root_parser()
        module.register(subcommands)
        args = parser.parse_args(arguments)
        try:
            result: int | None = module.dispatch(args)
            if result is not None:
                return result
        except OparelError as exc:
            _report_error(exc, output_format=getattr(args, "format", "text"))
            return 2
        parser.print_help()
        return 0

    parser = build_parser()
    args = parser.parse_args(arguments)
    if args.command == "version":
        print(__version__)
        return 0
    parser.print_help()
    return 0
