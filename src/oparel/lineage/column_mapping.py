"""One table, column by column: what each column is made of, how, by which code, and what uses it.

A trace follows one column through every table. This is the other cut through the same network:
all columns of one table, one step deep. It is what a person checks against the code of a load and
what an agent fills in, so its rows are the rows that ``oparel lineage connect --file`` reads.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from oparel.compact import omit_empty
from oparel.lineage.column_network import is_by_hand
from oparel.lineage.contracts import LineageEvidence, LineageFailure
from oparel.lineage.traversal import LineageReference, Network, NetworkEdge, resolve_start

CSV_COLUMNS = ("source", "target", "via", "note", "transform", "code")


@dataclass(frozen=True, slots=True)
class ColumnStatement:
    """What one piece of code, or one person, says about where a column comes from.

    Without ``sources`` the value is made without any column, as by ``GETDATE()``.
    """

    column: LineageReference
    sources: tuple[LineageReference, ...]
    how: str | None
    rule: str | None
    via: str | None
    code: str | None
    state: str
    by_hand: bool

    def to_dict(self) -> dict[str, object]:
        return omit_empty({
            "by_hand": self.by_hand or None,
            "code": self.code,
            "column": self.column.name,
            "from": [item.reference for item in self.sources],
            "how": self.how,
            "rule": self.rule,
            "state": self.state,
            "via": self.via,
        })


@dataclass(frozen=True, slots=True)
class ColumnMapping:
    table: LineageReference
    columns: tuple[LineageReference, ...]
    statements: tuple[ColumnStatement, ...]
    # Column id -> the columns and measures that use it.
    used_by: dict[str, tuple[LineageReference, ...]] = field(default_factory=dict)
    # Tables that feed this one as a whole; a trace of a column nobody explained goes on there.
    whole: tuple[LineageReference, ...] = ()

    @property
    def open(self) -> tuple[LineageReference, ...]:
        """Columns nobody has explained yet."""
        told = {item.column.id for item in self.statements}
        return tuple(item for item in self.columns if item.id not in told)

    def to_dict(self) -> dict[str, object]:
        return omit_empty({
            "columns": len(self.columns),
            "mapping": [item.to_dict() for item in self.statements],
            "null_policy": "omitted",
            "open": [item.name for item in self.open],
            "open_from": [item.reference for item in self.whole] if self.open else None,
            "table": self.table.reference,
            "used_by": {
                item.name: [user.reference for user in self.used_by[item.id]]
                for item in self.columns if item.id in self.used_by
            },
        })

    def rows(self) -> tuple[tuple[str, ...], ...]:
        """For ``connect --file``: one row per source column."""
        return tuple(
            (
                source.reference, item.column.reference, item.via or "", item.rule or "",
                item.how or "", item.code or "",
            )
            for item in self.statements if item.by_hand for source in item.sources
        )


def column_mapping(network: Network, reference: str) -> ColumnMapping:
    node_id = resolve_start(network, reference)
    columns = network.columns
    table = columns.parents.get(node_id, node_id)
    names = [item for item, parent in columns.parents.items() if parent == table]
    if not names:
        raise LineageFailure(
            "lineage_has_no_columns",
            f"No column of {network.nodes[table].value.reference} is known.",
            hint="Name a table or view, or add the graph that lists its columns with --graph.",
            details={"param": "reference", "value": reference},
        )
    if table != node_id:
        names = [node_id]  # a column was named: only its row
    statements: list[ColumnStatement] = []
    for item in names:
        statements += _statements(network, item)
    used_by = {
        item: tuple(sorted(
            {edge.target_id: network.nodes[edge.target_id].value for edge in edges}.values(),
            key=lambda value: value.reference.casefold(),
        ))
        for item in names if (edges := columns.downstream(item))
    }
    whole = {
        edge.source_id: network.nodes[edge.source_id].value
        for edge in columns.coarse.get(table, ())
    } if table in columns.known else {
        edge.source_id: network.nodes[edge.source_id].value
        for edge in network.edges
        if edge.target_id == table and edge.source_id != table and edge.relation != "field_of"
    }
    return ColumnMapping(
        network.nodes[table].value,
        tuple(network.nodes[item].value for item in names),
        tuple(statements), used_by,
        tuple(sorted(whole.values(), key=lambda value: value.reference.casefold())),
    )


def _statements(network: Network, column: str) -> Iterable[ColumnStatement]:
    columns = network.columns
    groups: dict[tuple[object, ...], list[NetworkEdge]] = {}
    for edge in (
        *columns.settled.get(column, columns.into.get(column, ())),
        *columns.sourceless.get(column, ()),
    ):
        if columns.only_widens(edge):
            continue
        key = (
            edge.via_definition, edge.transform, edge.rule, code_place(edge.evidence), edge.state,
            is_by_hand(edge),  # what a person says of the same code is still theirs to export
        )
        groups.setdefault(key, []).append(edge)
    for edges in groups.values():
        first = edges[0]
        yield ColumnStatement(
            column=network.nodes[column].value,
            sources=tuple(
                network.nodes[item.source_id].value for item in edges
                if item.source_id != column
            ),
            how=first.transform, rule=first.rule, via=first.via_definition,
            code=code_place(first.evidence), state=first.state,
            by_hand=is_by_hand(first),
        )


def code_place(evidence: LineageEvidence | None) -> str | None:
    """``FILE:LINE`` or ``FILE:FIRST-LAST``, or the place in a model; None for a bare statement."""
    if evidence is None or evidence.reference.startswith("oparel:"):
        return None
    if evidence.source == "semantic_import":
        return evidence.reference
    lines = (
        str(evidence.line_start) if evidence.line_start == evidence.line_end
        else f"{evidence.line_start}-{evidence.line_end}"
    )
    path, separator, end = evidence.reference.rpartition(":")
    known = separator and end.replace("-", "").isdigit()
    return f"{path if known else evidence.reference}:{lines}"
