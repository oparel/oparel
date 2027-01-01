"""``oparel lineage connect|disconnect|edits``: correct lineage by hand."""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import replace
from pathlib import Path

from oparel.cli._args import Subcommands, add_format_argument
from oparel.cli._output import print_json
from oparel.lineage.column_network import UNEXPLAINED
from oparel.lineage.contracts import LineageFailure
from oparel.lineage.edit_application import (
    LineageEditResult,
    edit_lineage_use_case,
    list_lineage_edits_use_case,
)
from oparel.lineage.edits import (
    DEFAULT_OVERLAY,
    TRANSFORMS,
    LineageConnection,
    LineageEdit,
    LineageEditRecord,
)

_COLUMNS = ("source", "target", "via", "note", "transform", "code")
_SHOWN = 8
_GROUPED = 3  # more columns than this of one pair share a line


def register(commands: Subcommands) -> None:
    """Add the lineage edit commands to `oparel lineage`."""
    connect = commands.add_parser(
        "connect",
        help="State by hand that a table or column feeds another; undoes `disconnect`.",
    )
    _add_pair_arguments(connect)
    connect.add_argument(
        "--via", help="What moves the data, such as a tool or job. Shown in traces.",
    )
    connect.add_argument(
        "--transform", choices=TRANSFORMS,
        help="How the column gets its value: taken over unchanged, or computed.",
    )
    connect.add_argument(
        "--code", metavar="FILE:LINES",
        help="Where the value is made, such as load.py:237 or load.sql:12-18.",
    )
    connect.add_argument(
        "--same-columns", action="store_true",
        help="Also connect every column of the source to the target column of the same name.",
    )
    connect.add_argument(
        "--allow-unknown", action="store_true",
        help="Accept names that no graph or lineage has, such as a file or an API.",
    )
    connect.add_argument(
        "--draft", action="store_true",
        help="Leave the connection open for review. Use this for a suggestion of an agent.",
    )
    disconnect = commands.add_parser(
        "disconnect",
        help="Take a connection out of every trace, whoever found it; undoes `connect`.",
    )
    _add_pair_arguments(disconnect)
    edits = commands.add_parser("edits", help="List every connection made or taken out by hand.")
    edits.add_argument(
        "table", nargs="?", help="Only connections into or out of this table. Default: all.",
    )
    edits.add_argument(
        "--draft", action="store_true", help="Only suggestions that nobody has confirmed.",
    )
    add_format_argument(edits)


def _add_pair_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("source", nargs="?", help="Table, view or column that feeds the target.")
    parser.add_argument("target", nargs="?", help="Table, view or column that is fed.")
    parser.add_argument(
        "--file", type=Path,
        help="CSV with the columns source and target, optionally via, note, transform and code. "
        "`-` reads stdin.",
    )
    parser.add_argument(
        "--note", help="How the value is made, or why. Shown as the rule of a column.",
    )
    parser.add_argument(
        "--graph", action="append", dest="graphs",
        help="Look names up only in this graph; repeatable. Default: all graphs.",
    )
    parser.add_argument(
        "--in", dest="overlay", default=DEFAULT_OVERLAY, metavar="NAME",
        help=f"Manual lineage that stores the edit (default: {DEFAULT_OVERLAY}).",
    )
    add_format_argument(parser)


def dispatch(args: argparse.Namespace) -> int | None:
    """Run a parsed lineage edit command; return ``None`` for other commands."""
    handler = _HANDLERS.get(args.lineage_command)
    return handler(args) if handler is not None else None


def _run_connect(args: argparse.Namespace) -> int:
    _render(edit_lineage_use_case(
        _connections(
            args, via=args.via, transform=args.transform, code=args.code,
        ), same_columns=args.same_columns, draft=args.draft,
        allow_unknown=args.allow_unknown, overlay=args.overlay,
        graph_names=tuple(args.graphs or ()),
    ), output_format=args.format)
    return 0


def _run_disconnect(args: argparse.Namespace) -> int:
    _render(edit_lineage_use_case(
        _connections(args), disconnect=True, overlay=args.overlay,
        graph_names=tuple(args.graphs or ()),
    ), output_format=args.format)
    return 0


def _run_edits(args: argparse.Namespace) -> int:
    records = list_lineage_edits_use_case(table=args.table, draft_only=args.draft)
    if args.format == "json":
        print_json({"edits": [item.to_dict() for item in records]})
        return 0
    if not records:
        print("No connection was made or taken out by hand.")
    groups: dict[tuple[object, ...], list[LineageEditRecord]] = {}
    for item in records:
        groups.setdefault(
            (
                item.kind, item.objects, item.via, item.note, item.state, item.found, item.code,
            ), [],
        ).append(item)
    for items in groups.values():
        item = items[0]
        sign = "+" if item.kind == "connection" else "-"
        if len(items) > _GROUPED:
            source, target = item.objects
            names = ", ".join(value.target.removeprefix(f"{target}.") for value in items[:_SHOWN])
            more = f" and {len(items) - _SHOWN} more" if len(items) > _SHOWN else ""
            shown = [(source, target, f"{len(items)} columns: {names}{more}")]
        else:
            shown = [(value.source, value.target, "") for value in items]
        details = [
            *(f"via {name}" for name in item.via),
            *([] if item.note == UNEXPLAINED else [item.note]),
            *([item.code] if item.code else []),
            *([] if item.state == "validated" else [item.state]),
            *([] if item.found else ["a name is in no graph"]),
        ]
        for source, target, columns in shown:
            text = "; ".join([*([columns] if columns else []), *details])
            print(f"{sign} {source} -> {target}  ({text})")
    return 0


def _connections(
    args: argparse.Namespace, *, via: str | None = None, transform: str | None = None,
    code: str | None = None,
) -> tuple[LineageConnection, ...]:
    shared = LineageConnection("", "", via, args.note, transform, code)
    if args.file is not None:
        if args.source is not None:
            raise LineageFailure(
                "invalid_lineage_edit", "Give either a source and a target or --file, not both.",
            )
        return _read_file(args.file, shared)
    if args.source is None or args.target is None:
        raise LineageFailure("invalid_lineage_edit", "Give a source and a target, or --file.")
    return (replace(shared, source=args.source, target=args.target),)


def _read_file(path: Path, shared: LineageConnection) -> tuple[LineageConnection, ...]:
    """``shared`` says what a row leaves out."""
    try:
        text = sys.stdin.read() if str(path) == "-" else path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise LineageFailure("invalid_lineage_edit", f"Could not read {path}: {exc}") from exc
    header = text.lstrip().partition("\n")[0]
    delimiter = max(",;\t", key=header.count)
    reader = csv.DictReader(text.lstrip().splitlines(), delimiter=delimiter)
    names = {(name or "").strip().casefold(): name for name in reader.fieldnames or ()}
    if not {"source", "target"} <= names.keys():
        raise LineageFailure(
            "invalid_lineage_edit",
            f"{path} needs a header line with source and target; optional: "
            "via, note, transform, code.",
        )
    result = []
    for number, row in enumerate(reader, 2):
        source, target, via, note, transform, code = (
            (row.get(names[name]) or "").strip() if name in names else "" for name in _COLUMNS
        )
        if not source and not target:
            continue
        if not source or not target:
            raise LineageFailure(
                "invalid_lineage_edit", f"{path}, line {number}: source or target is missing.",
            )
        result.append(LineageConnection(
            source, target, via or shared.via, note or shared.note,
            transform.casefold() or shared.transform, code or shared.code,
        ))
    return tuple(result)


def _render(result: LineageEditResult, *, output_format: str) -> None:
    if output_format == "json":
        print_json(result.to_dict())
        return
    for edit in result.edits:
        print(f"{edit.action.capitalize()}: {edit.source} -> {edit.target}{_columns(edit)}")
    if not result.documents:
        print("Nothing to change.")
    for document in result.documents:
        print(f"Saved in manual lineage: {document.name}")
    if any(edit.same_columns for edit in result.edits if edit.action == "connected"):
        print("The columns stay unknown. Add --same-columns to connect those of the same name.")


def _columns(edit: LineageEdit) -> str:
    if not edit.columns:
        return ""
    text = f"  ({len(edit.columns)} columns"
    if edit.columns_left:
        more = len(edit.columns_left) - _SHOWN
        names = ", ".join(edit.columns_left[:_SHOWN]) + (f" and {more} more" if more > 0 else "")
        text += f"; not in the source: {names}"
    return text + ")"


_HANDLERS = {
    "connect": _run_connect,
    "disconnect": _run_disconnect,
    "edits": _run_edits,
}
