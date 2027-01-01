"""Connections a person took out: applied to every trace, whatever an analyzer finds later.

A removal of two objects also covers their columns. A removal that names a column covers only that
column. What a person connected by hand stays, because it is the more specific statement.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import replace
from typing import TYPE_CHECKING

from oparel.lineage.column_network import weaker_state, widened
from oparel.lineage.contracts import LineageDocument
from oparel.lineage.resolution import normalize_reference

if TYPE_CHECKING:
    from oparel.lineage.traversal import Network, NetworkEdge


def removed_pairs(
    documents: Iterable[LineageDocument], aliases: Mapping[str, tuple[str, ...]],
) -> frozenset[tuple[str, str]]:
    """Node pairs of all removals. A name that no longer exists removes nothing."""
    return frozenset(
        (source, target)
        for document in documents for item in document.removals
        for source in aliases.get(normalize_reference(item.source), ())
        for target in aliases.get(normalize_reference(item.target), ())
    )


def covered(
    pairs: Collection[tuple[str, str]], source: str, target: str, parents: Mapping[str, str],
) -> bool:
    return any(
        (left, right) in pairs
        for left in (source, parents.get(source)) for right in (target, parents.get(target))
    )


def without_removed(network: Network, documents: tuple[LineageDocument, ...]) -> Network:
    if not any(item.removals for item in documents):
        return network
    pairs = set(removed_pairs(documents, network.aliases()))
    parents = network.columns.parents
    by_hand = {item.name for item in documents if item.source_kind == "manual"}
    # A view is fed through its code, so the read of that code goes as well.
    pairs |= {
        (source, edge.source_id)
        for edge in network.edges if edge.relation == "materializes_as"
        for source, target in tuple(pairs) if target == edge.target_id
    }

    def stays(edge: NetworkEdge, target: str) -> bool:
        return (
            edge.lineage in by_hand or edge.relation == "field_of"
            or not covered(pairs, edge.source_id, target, parents)
        )

    def kept(edges: Iterable[NetworkEdge]) -> tuple[NetworkEdge, ...]:
        return tuple(edge for edge in edges if stays(edge, edge.target_id))

    def kept_by_node(
        values: Mapping[str, tuple[NetworkEdge, ...]],
    ) -> dict[str, tuple[NetworkEdge, ...]]:
        return {name: left for name, edges in values.items() if (left := kept(edges))}

    columns = network.columns
    left = replace(
        network,
        edges=kept(network.edges),
        columns=replace(
            columns,
            into=kept_by_node(columns.into),
            out_of=kept_by_node(columns.out_of),
            coarse=kept_by_node(columns.coarse),
            settled={name: kept(edges) for name, edges in columns.settled.items()},
        ),
    )
    return _with_cut_columns(left, {item for _, item in pairs if item in parents}, stays)


def _with_cut_columns(
    network: Network, cut: Collection[str], stays: Callable[[NetworkEdge, str], bool],
) -> Network:
    """Settle the edges into each cut column; the other columns of its object stay as they are."""
    columns = network.columns
    cut = [column for column in cut if column not in columns.settled]
    incoming: dict[str, list[NetworkEdge]] = {}
    for edge in network.edges:
        if edge.relation != "field_of":
            incoming.setdefault(edge.target_id, []).append(edge)
    ambiguities = dict(network.ambiguities)
    settled = {}
    for column in sorted(cut):
        parent = columns.parents[column]
        whole: Iterable[NetworkEdge] = columns.whole_into(column)
        # Objects whose unclear references the trace would have met on its way.
        passed = []
        if parent not in columns.known:
            whole = incoming.get(parent, ())
            passed.append(parent)
        edges: list[NetworkEdge] = []
        for edge in whole:
            code = incoming.get(edge.source_id, ()) if edge.relation == "materializes_as" else ()
            if all(stays(item, column) for item in code):
                edges.append(edge)
                continue
            # The code of a view reads the removed source for its other columns. So this column
            # gets the remaining reads directly instead of the code as a whole.
            passed.append(edge.source_id)
            edges.extend(
                replace(
                    item, id=f"{item.id}:{edge.id}", relation="derived_from",
                    state=weaker_state(item.state, edge.state),
                    via_definition=edge.via_definition,
                )
                for item in code
            )
        settled[column] = (
            *columns.into.get(column, ()),
            *(widened(edge, column) for edge in edges if stays(edge, column)),
        )
        unclear = {
            item for name in (column, *passed) for item in network.ambiguities.get(name, ())
        }
        if unclear:
            ambiguities[column] = tuple(
                sorted(unclear, key=lambda item: (item.reference.casefold(), item.lineage))
            )
    return replace(network, ambiguities=ambiguities, columns=replace(
        columns, settled={**columns.settled, **settled},
    ))
