"""Everyday semantic commands and short summaries shared with porcelain."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from shlex import quote
from typing import Any

from oparel.cli._args import add_format_argument
from oparel.cli._output import print_json
from oparel.semantics.adapter_bridge import adapter_use_case
from oparel.semantics.connect_application import connect_use_case, init_mapping_use_case
from oparel.semantics.drift import drift_use_case
from oparel.semantics.policy import policy_use_case
from oparel.semantics.sync_application import sync_use_case


def register(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    adapter = commands.add_parser(
        "adapter", help="Exchange a staging file with a trusted executable."
    )
    adapter.add_argument("action", choices=("pull", "push"))
    adapter.add_argument("program", type=Path, help="Trusted adapter executable path.")
    adapter.add_argument("path", type=Path)
    adapter.add_argument("--approval", help="Required approval for push.")
    add_format_argument(adapter)
    connect = commands.add_parser(
        "connect", help="Detect a semantic layer and bind it to the active graph or workspace."
    )
    connect.add_argument("source", type=Path)
    connect.add_argument("--name")
    connect.add_argument("--source-format", help="Override semantic format detection.")
    connect.add_argument("--unbound", action="store_true", help="Import without a graph.")
    sync = commands.add_parser(
        "sync",
        help="Preview semantic changes, or apply verified updates with explicit authorization.",
    )
    sync.add_argument("name", nargs="?", help="Defaults to all layers in the active scope.")
    mode = sync.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="Write and re-read approved changes.")
    mode.add_argument("--dry-run", action="store_true", help="Preview only (default).")
    auth = sync.add_mutually_exclusive_group()
    auth.add_argument("--policy", help="Named policy, e.g. auto-safe.")
    auth.add_argument("--approval", help="Preview manual edits or authorize them with --apply.")
    for command in (connect, sync):
        command.add_argument("--graph")
        command.add_argument("--workspace")
        add_format_argument(command)
    for name, help_text in (
        ("drift", "Show physical changes since connect."),
        ("policy", "Inspect a named policy."),
    ):
        parser = commands.add_parser(name, help=help_text)
        parser.add_argument("name")
        add_format_argument(parser)
    mapping = commands.add_parser(
        "init-mapping", help="Create a sibling mapping for CSV, JSON, XML or Markdown."
    )
    mapping.add_argument("source", type=Path)
    add_format_argument(mapping)


def _count(number: int, label: str) -> str:
    return f"{number} {label}" + ("" if number == 1 else "s")


def print_layers(layers: list[dict[str, Any]]) -> None:
    for layer in layers:
        changes = layer["changes"]
        print(
            f"  {layer['name']} · {_count(len(changes), 'schema change')} · "
            f"{_count(layer['conflicts'], 'conflict')} · "
            f"{len(layer['undocumented_target'])} undocumented"
        )
        for change in changes[:8]:
            types = " → ".join(v for v in (change["before"], change["after"]) if v)
            print(f"    {change['kind']}  {change['label']}  {types}".rstrip())
        if layer["affected_metrics"]:
            print("    Affected metrics: " + ", ".join(layer["affected_metrics"]))
        if layer["unknown_metrics"]:
            print("    Uncertain impact: " + ", ".join(layer["unknown_metrics"]))
        if changes or layer["conflicts"]:
            print(f"    $ oparel semantic sync {layer['name']}")


def _sync_lines(item: dict[str, Any], apply: bool, policy: str | None) -> None:
    print(f"{item['name']} · {item['status']}", end="")
    if item.get("error"):
        print(f" · {item['error']}  {item['message']}")
        return
    print(
        f" · {_count(len(item['changes']), 'documentation update')} · "
        f"{_count(len(item['additions']), 'new field')} · {len(item['skipped'])} skipped"
    )
    for change in item["drift"]:
        if change["kind"] != "new_physical_field":
            print(f"  ! {change['label']}  ({change['kind']})")
    for addition in item["additions"]:
        print(f"  + {addition['name']}  {addition['data_type']}  ({addition['role']})")
    for change in item["changes"][:12]:
        key = change["target_id"].rsplit("/", 1)[-1]
        print(f"  {key}  {change['field']}  ← {change['reason']}")
    for skip in item["skipped"][:12]:
        print(f"  ! {skip['target_id']}  {skip['field']}  ({skip['reason']})")
    if item.get("receipt"):
        print(f"  Verified by re-import · receipt {item['receipt']}")
    if not apply and item["diff"]:
        for diff in item["diff"]:
            print(diff.rstrip())
        if not policy or policy == "auto-safe":
            print(f"  $ oparel semantic sync {item['name']} --apply --policy auto-safe")


def dispatch(args: argparse.Namespace) -> int:
    cmd = args.semantic_command
    payload: dict[str, Any]
    if cmd == "adapter":
        payload = adapter_use_case(args.action, args.program, args.path, approval=args.approval)
    elif cmd == "connect":
        payload = connect_use_case(
            args.source,
            name=args.name,
            format_name=args.source_format,
            graph=args.graph,
            workspace=args.workspace,
            unbound=args.unbound,
        ).to_dict()
    elif cmd == "sync":
        payload = sync_use_case(
            args.name,
            apply=args.apply,
            policy=args.policy,
            approval=args.approval,
            graph=args.graph,
            workspace=args.workspace,
        ).to_dict()
    elif cmd == "drift":
        payload = drift_use_case(args.name)
    elif cmd == "policy":
        payload = policy_use_case(args.name).to_dict()
    else:
        payload = init_mapping_use_case(args.source)
    return _render(args, cmd, payload)


def _render(args: argparse.Namespace, cmd: str, payload: dict[str, Any]) -> int:
    if args.format == "json":
        print_json(payload)
    elif cmd == "connect":
        print(
            f"Connected {payload['name']} · {payload['format_name']} → "
            f"{payload['graph_name'] or 'unbound'}"
        )
        counts = [
            f"{v['bound']}/{_count(v['total'], k.removesuffix('s'))}"
            for k, v in payload["bindings"].items()
            if v["total"]
        ]
        counts.append(_count(payload["metrics"], "metric"))
        print("  " + " · ".join(counts))
        if payload["diagnostics"]:
            issues = _count(payload["diagnostics"], "diagnostic")
            print(f"  {issues} · oparel semantic show {payload['name']}")
        print(f"  $ oparel semantic sync {payload['name']}")
    elif cmd == "sync":
        if not payload["items"]:
            print("No connected layers in scope. Use oparel semantic connect FILE.")
        for item in payload["items"]:
            _sync_lines(item, args.apply, args.policy if not args.approval else "manual")
    elif cmd == "drift":
        print_layers([payload])
    elif cmd == "adapter":
        print(f"Verified {args.action} · {args.path} · {payload['sha256'][:12]}")
    elif cmd == "policy":
        print(json.dumps(payload, indent=2))
    else:
        print(f"Created {payload['path']} · {_count(payload['rows'], 'row')}")
        print(f"  $ oparel semantic connect {quote(payload['path'])}")
    return int(
        any(i["status"] == "failed" for i in payload.get("items", []))
        or payload.get("complete") is False
    )
