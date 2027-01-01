"""The paths of the columns of one table, for the explorer.

The page draws one column at a time, but a person tries several in a row. So one answer holds every
path that starts at a column of the table, and following another column needs no new request.
The edges are those of the command line: both read the same network.
"""

from __future__ import annotations

import hashlib
from collections import deque
from collections.abc import Callable, Iterable
from functools import cache
from pathlib import Path
from typing import Any

from oparel.lineage.column_mapping import code_place
from oparel.lineage.column_network import is_by_hand
from oparel.lineage.contracts import LineageDocument
from oparel.lineage.traversal import Network, NetworkEdge, upstream_of
from oparel.ui.payloads._ids import browser_id
from oparel.ui.payloads.lineage_source import definition_source

# For each direction, so that a long way up does not hide what a column is used for.
_LIMIT = 3000
_RULE_LINES = 12


def browser_column_paths(
    network: Network, table: str, *, code: Callable[[NetworkEdge], str | None] | None = None,
) -> dict[str, Any]:
    """``table`` is the id of the browser. Unknown tables have no columns and so no paths.
    ``code`` reads the expression of an edge that an analyzer found."""
    parents = network.columns.parents
    start = [item for item, parent in parents.items() if _table_id(network, parent) == table]
    into = upstream_of(network)
    edges: dict[str, NetworkEdge] = {}
    widened: dict[str, list[str]] = {}

    def widen(column: str, *, to_table: bool) -> None:
        """The trace of this column goes on with its whole table, or stops at a name that fits
        several objects. Either way this is not where its lineage starts."""
        nodes = [column]
        if to_table:
            nodes += [parents[column], *(
                edge.source_id for edge in into(parents[column])
                if edge.relation == "materializes_as"
            )]
        names = {item.reference for node in nodes for item in network.ambiguities.get(node, ())}
        if names or (to_table and into(parents[column])):
            widened[column] = sorted(names, key=str.casefold)

    def walk(following: Any, end: str) -> bool:
        """The nearest steps first; False when some are left out."""
        queue, seen, most = deque(start), set(start), len(edges) + _LIMIT
        while queue:
            if len(edges) >= most:
                return False
            node = queue.popleft()
            found = following(node)
            if following is into:
                widen(node, to_table=any(edge.relation == "field_of" for edge in found))
            for edge in found:
                if edge.relation == "field_of":
                    continue  # nothing is known about the column; the lineage of the table says it
                edges.setdefault(edge.id, edge)
                other = getattr(edge, end)
                if other not in seen and other in parents:
                    seen.add(other)
                    queue.append(other)
        return True

    whole = [walk(into, "source_id"), walk(network.columns.downstream, "target_id")]
    ids = {item for edge in edges.values() for item in (edge.source_id, edge.target_id)}
    readers = {
        item: list(names) for item in start
        if (names := network.columns.unseen_readers(item)) and item in ids
    }
    sourceless = [
        edge for item in sorted({*start, *ids})
        for edge in network.columns.sourceless.get(item, ())
    ]
    return {
        "edges": [_edge(network, edges[item], code) for item in sorted(edges)],
        "nodes": {
            item: _node(network, item)
            for item in sorted({*ids, *(edge.target_id for edge in sourceless)})
        },
        "readers": readers,
        # What fills a column without reading any: no line of the picture, but an answer to
        # where the column comes from.
        "sourceless": [_edge(network, edge, code) for edge in sourceless],
        "table": table,
        "truncated": not all(whole),
        # Columns that nothing explains although their table is filled, each with the names on
        # the way that fit several objects.
        "widened": widened,
    }


def code_reader(
    documents: Iterable[LineageDocument], *, roots: tuple[Path, ...],
) -> Callable[[NetworkEdge], str | None]:
    """Reads the lines behind an edge, as long as the file is still the one that was analyzed."""
    jobs = {
        (document.name, definition.qualified_name): (document, definition)
        for document in documents for definition in document.definitions
    }

    @cache
    def text(lineage: str, job: str) -> tuple[str, ...]:
        found = jobs.get((lineage, job))
        source = definition_source(*found, roots).text if found is not None else None
        return tuple((source or "").splitlines())

    def read(edge: NetworkEdge) -> str | None:
        place = edge.evidence
        if place is None or edge.transform != "expression" or not edge.lineage:
            return None
        lines = text(edge.lineage, edge.via_definition or "")[place.line_start - 1:place.line_end]
        if not lines or len(lines) > _RULE_LINES:
            return None
        return " ".join(line.strip() for line in lines).strip().rstrip(",") or None

    return read


def _edge(
    network: Network, edge: NetworkEdge, code: Callable[[NetworkEdge], str | None] | None,
) -> dict[str, Any]:
    by_hand = is_by_hand(edge)
    return {
        "by_hand": by_hand,
        "code": code_place(edge.evidence),
        "how": edge.transform,
        "id": edge.id,
        "job": edge.via_definition,
        "rule": edge.rule or (code(edge) if code is not None and not by_hand else None),
        "source": edge.source_id,
        "state": edge.state,
        "target": edge.target_id,
        "whole": network.columns.only_widens(edge),
    }


def _node(network: Network, node_id: str) -> dict[str, Any]:
    value = network.nodes[node_id].value
    parent = network.columns.parents.get(node_id)
    owner = network.nodes[parent].value if parent is not None else value
    return {
        "column": value.name if parent is not None else None,
        "kind": value.kind,
        "reference": value.reference,
        "table": _table_id(network, parent or node_id),
        "table_name": owner.name,
    }


def _table_id(network: Network, node_id: str) -> str:
    """As the lineage of tables calls it, so the page can join the two."""
    source = network.nodes[node_id].value.source
    if source.startswith("graph:"):
        graph = source.removeprefix("graph:")
        return browser_id(graph, node_id.removeprefix(f"graph:{graph}:"))
    if node_id.startswith("external:"):
        name = node_id.removeprefix("external:")
        return "lineage-ref::" + hashlib.sha256(name.encode()).hexdigest()[:20]
    return node_id
