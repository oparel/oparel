"""The column level of a lineage network.

Column edges live beside the object edges instead of among them: a trace that starts at a table
stays a table trace, and one that starts at a column follows columns as far as they are known.

A column falls back to whole objects in two places, and each such hop says so with
``granularity_change="field_to_object"``: a write whose analysis states no columns, and a value
that depends on an object without naming a column (``COUNT(*)``, a scalar function).

Where a person named the columns of a pair of objects, the pair as a whole no longer counts for
the columns they named: another document often states the same pair without its columns.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING

from oparel.lineage.contracts import (
    LineageColumnFlow,
    LineageDefinition,
    LineageEvidence,
)

if TYPE_CHECKING:
    from oparel.lineage.traversal import NetworkEdge

FIELD_TO_OBJECT = "field_to_object"
# The reason of a connection by hand that nobody explained.
UNEXPLAINED = "Connected by hand."
# The language of a job that only stands for connections by hand.
NO_CODE = "by hand"


@dataclass(frozen=True, slots=True)
class ColumnNetwork:
    # Column node -> its object node, for graph fields and for columns only lineage knows.
    parents: Mapping[str, str] = field(default_factory=dict)
    into: Mapping[str, tuple[NetworkEdge, ...]] = field(default_factory=dict)
    out_of: Mapping[str, tuple[NetworkEdge, ...]] = field(default_factory=dict)
    # Objects with at least one write whose columns are known.
    known: frozenset[str] = frozenset()
    # Object -> edges of its writes without column information.
    coarse: Mapping[str, tuple[NetworkEdge, ...]] = field(default_factory=dict)
    # Object -> definitions that read it without saying which column feeds what, each with the
    # object it fills if that is known.
    coarse_readers: Mapping[str, tuple[tuple[str, str | None], ...]] = field(default_factory=dict)
    # Column -> all edges into it, for a column that a person cut from a source. It no longer
    # widens to its object, which would bring the source back.
    settled: Mapping[str, tuple[NetworkEdge, ...]] = field(default_factory=dict)
    # Object -> sources of which a person named the columns that feed it.
    named: Mapping[str, frozenset[str]] = field(default_factory=dict)
    # Objects with a column of which no person said where it comes from.
    unexplained: frozenset[str] = frozenset()
    # Column -> what fills it without reading any column (``GETDATE()``). These lead nowhere, so
    # no trace follows them: each starts and ends at the column.
    sourceless: Mapping[str, tuple[NetworkEdge, ...]] = field(default_factory=dict)
    # Measures and computed fields that only a semantic layer has: no columns of their table.
    computed: frozenset[str] = frozenset()

    def whole_into(self, node_id: str) -> tuple[NetworkEdge, ...]:
        """The writes into the object of a column that may fill the column too."""
        parent = self.parents.get(node_id, "")
        coarse = self.coarse.get(parent, ())
        named = self._named_for(node_id)
        return tuple(item for item in coarse if item.source_id not in named) if named else coarse

    def left_out(self, node_id: str) -> bool:
        """Whether a suggestion that names columns stands in for a statement about the objects."""
        said = [item for item in self.into.get(node_id, ()) if is_by_hand(item)]
        return len(self.whole_into(node_id)) < len(
            self.coarse.get(self.parents.get(node_id, ""), ())
        ) and all(item.state != "validated" for item in said)

    def only_widens(self, edge: NetworkEdge) -> bool:
        """Whether an edge into a column says no more than that the two tables are connected.

        Naming a whole table as the source of one column says more, even without saying how."""
        return edge.granularity_change == FIELD_TO_OBJECT and edge.transform is None and all(
            item.id != edge.id for item in self.into.get(edge.target_id, ())
        )

    def _named_for(self, node_id: str) -> frozenset[str]:
        if not any(is_by_hand(item) for item in self.into.get(node_id, ())):
            return frozenset()  # nobody said where this column comes from
        return self.named.get(self.parents.get(node_id, ""), frozenset())

    def upstream(
        self, node_id: str, edges: list[NetworkEdge], *, parent_ends: bool,
    ) -> list[NetworkEdge]:
        """The edges into a node; ``edges`` are its object-level ones.

        ``parent_ends`` says that nothing is known to fill the object of this column.
        """
        parent = self.parents.get(node_id)
        if parent is None:
            return edges
        settled = self.settled.get(node_id)
        if settled is None and parent in self.known:
            settled = (
                *self.into.get(node_id, ()),
                *(widened(item, node_id) for item in self.whole_into(node_id)),
            )
        if settled is not None:
            return [*(item for item in edges if item.relation != "field_of"), *settled]
        if parent_ends and node_id in self.out_of:
            # The column is where the known lineage starts; its table would say less.
            return [item for item in edges if item.relation != "field_of"]
        return edges

    def downstream(self, node_id: str) -> tuple[NetworkEdge, ...]:
        return self.out_of.get(node_id, ())

    def unseen_readers(self, node_id: str) -> tuple[str, ...]:
        """Definitions that read the object of this column, but not visibly the column.

        Where a person named columns of the pair, this ends for the columns they named, and for
        all once every column of the other object is explained: none of them widens any more.
        """
        parent = self.parents.get(node_id, "")
        told = {
            self.parents.get(edge.target_id)
            for edge in self.out_of.get(node_id, ()) if is_by_hand(edge)
        }
        return tuple(sorted({
            definition for definition, target in self.coarse_readers.get(parent, ())
            if target is None or parent not in self.named.get(target, ())
            or (target in self.unexplained and target not in told)
        }, key=str.casefold))


def widened(edge: NetworkEdge, column: str) -> NetworkEdge:
    """An edge into an object, as seen from one column of it."""
    return replace(
        edge, id=f"{edge.id}:field:{column}", target_id=column,
        granularity_change=FIELD_TO_OBJECT,
    )


def is_by_hand(edge: NetworkEdge) -> bool:
    return edge.evidence is not None and edge.evidence.source == "human"


def weaker_state(left: str, right: str) -> str:
    """Two facts together are only as sure as the weaker one."""
    order = ("rejected", "review_required", "draft", "validated")
    return min(left, right, key=order.index)


class ColumnNetworkBuilder:
    """Collects column flows while the object network is built."""

    def __init__(
        self,
        fields: Iterable[tuple[str, str, str]],
        add_node: Callable[[str, str, str], None],
    ) -> None:
        """``fields`` are ``(field node, object node, name)``; ``add_node`` receives
        ``(node id, object node, name)`` for a column that no graph lists."""
        self._parents: dict[str, str] = {}
        self._nodes: dict[tuple[str, str], str] = {}
        for node_id, parent, name in fields:
            self._parents[node_id] = parent
            self._nodes.setdefault((parent, name.casefold()), node_id)
        self._add_node = add_node
        self._into: dict[str, list[NetworkEdge]] = {}
        self._out_of: dict[str, list[NetworkEdge]] = {}
        self._known: set[str] = set()
        self._coarse: dict[str, list[NetworkEdge]] = {}
        # Source object -> the definitions that read it, with the object each of them fills.
        self._coarse_readers: dict[str, set[tuple[str, str | None]]] = {}
        self._settled: dict[str, list[NetworkEdge]] = {}
        self._named: dict[str, set[str]] = {}
        self._sourceless: dict[str, list[NetworkEdge]] = {}
        # Apart from the columns: a column of the same name keeps the name.
        self._computed: dict[tuple[str, str], str] = {}

    def name_computed(self, node_id: str, parent: str, name: str) -> None:
        """Lets a connection by hand name a value that only the semantic layer has."""
        self._computed.setdefault((parent, name.casefold()), node_id)

    def add_coarse(self, target: str, edges: Iterable[NetworkEdge]) -> None:
        """A write of which only the objects are known."""
        for edge in edges:
            self._coarse.setdefault(target, []).append(edge)
            if edge.via_definition is not None:
                self.read_coarsely(edge.source_id, edge.via_definition, target)

    def read_coarsely(self, source: str, definition: str, target: str | None = None) -> None:
        self._coarse_readers.setdefault(source, set()).add((definition, target))

    def column_of(self, parent: str, name: str) -> str | None:
        return self._nodes.get((parent, name.casefold()))

    def add_computed(self, node_id: str, parent: str | None, edges: Iterable[NetworkEdge]) -> None:
        """A value that a semantic layer computes; ``edges`` are everything it is made of there.
        A second import of the same model may have another formula for it, and both count."""
        if parent is not None:
            self._parents[node_id] = parent
        else:
            self._parents.setdefault(node_id, node_id)
        settled = self._settled.setdefault(node_id, [])
        for edge in edges:
            settled.append(edge)
            if edge.granularity_change is None:
                self._out_of.setdefault(edge.source_id, []).append(edge)

    def add_sourceless(self, statement: NetworkEdge) -> None:
        """A value that is made without any column."""
        self._sourceless.setdefault(statement.target_id, []).append(statement)

    def add_flows(
        self,
        target: str,
        flows: tuple[LineageColumnFlow, ...],
        definition: LineageDefinition,
        templates: Mapping[str, NetworkEdge],
        write: NetworkEdge | None,
    ) -> None:
        """``templates`` holds, per source name, the edge that a column edge specialises.

        A source without a template is left out: a review rejected it. ``write`` stands for the
        code as a whole and says it where a column has no source.
        """
        self._known.add(target)
        for flow in flows:
            target_id = self._node(target, flow.column)
            if not flow.sources and write is not None:
                self.add_sourceless(_specialised(write, target_id, target_id, flow, definition))
            for source in flow.sources:
                template = templates.get(source.target.casefold())
                if template is None:
                    continue
                if source.column is None:
                    source_id = template.source_id
                    self.read_coarsely(source_id, definition.qualified_name)
                else:
                    source_id = self._node(template.source_id, source.column)
                if source_id == target_id:
                    continue  # `SET total = total + x` adds no origin
                edge = replace(
                    _specialised(template, source_id, target_id, flow, definition),
                    granularity_change=FIELD_TO_OBJECT if source.column is None else None,
                )
                self._into.setdefault(target_id, []).append(edge)
                if source.column is not None and is_by_hand(edge):
                    self._named.setdefault(target, set()).add(template.source_id)
                if source.column is not None:
                    self._out_of.setdefault(source_id, []).append(edge)

    def build(self, *, unclear: Iterable[str], key: Callable[[NetworkEdge], object]) -> (
        ColumnNetwork
    ):
        """``unclear`` are objects with an ambiguous reference among their writes; their columns
        keep widening to the object, where the trace reports the ambiguity."""
        def ordered(
            values: dict[str, list[NetworkEdge]],
        ) -> dict[str, tuple[NetworkEdge, ...]]:
            return {
                name: tuple(sorted(items, key=key))  # type: ignore[arg-type]
                for name, items in values.items()
            }

        explained = {
            node for node, edges in self._into.items() if any(is_by_hand(edge) for edge in edges)
        }
        return ColumnNetwork(
            parents=self._parents,
            into=ordered(self._into),
            out_of=ordered(self._out_of),
            known=frozenset(self._known - set(unclear)),
            coarse=ordered(self._coarse),
            coarse_readers={
                name: tuple(sorted(items, key=lambda item: (item[0], item[1] or "")))
                for name, items in self._coarse_readers.items()
            },
            # What a person adds to a computed value counts next to its formula.
            settled=ordered({
                name: [*edges, *self._into.get(name, ())]
                for name, edges in self._settled.items()
            }),
            named={name: frozenset(items) for name, items in self._named.items()},
            unexplained=frozenset(
                parent for node, parent in self._parents.items()
                if node not in explained and node not in self._settled
            ),
            sourceless=ordered(self._sourceless),
            computed=frozenset(self._computed.values()),
        )

    def _node(self, parent: str, name: str) -> str:
        key = (parent, name.casefold())
        found = self._nodes.get(key) or self._computed.get(key)
        if found is not None:
            return found
        node_id = f"{parent}#column:{name.casefold()}"
        self._nodes[(parent, name.casefold())] = node_id
        self._parents[node_id] = parent
        self._add_node(node_id, parent, name)
        return node_id


def _specialised(
    template: NetworkEdge, source_id: str, target_id: str, flow: LineageColumnFlow,
    definition: LineageDefinition,
) -> NetworkEdge:
    """What an edge between objects says about one column."""
    return replace(
        template,
        id=f"{template.id}:column:{target_id}:{source_id}",
        source_id=source_id,
        target_id=target_id,
        relation="derived_from",
        via_definition=template.via_definition or definition.qualified_name,
        evidence=_flow_evidence(flow, definition, template),
        granularity_change=None,
        transform=None if flow.transform == "unknown" else flow.transform,
        rule=_rule(template),
    )


def _rule(template: NetworkEdge) -> str | None:
    """How a person says the value is made. Analyzed code speaks through its lines."""
    if not is_by_hand(template) or template.evidence is None:
        return None
    return None if template.evidence.reason == UNEXPLAINED else template.evidence.reason


def _flow_evidence(
    flow: LineageColumnFlow, definition: LineageDefinition, template: NetworkEdge,
) -> LineageEvidence:
    """The lines of the expression, which say more about a column than the FROM clause."""
    if template.evidence is not None and template.evidence.source == "human":
        return template.evidence
    return LineageEvidence(
        source=template.evidence.source if template.evidence is not None else "static",
        reference=f"{definition.source_reference}:{flow.line_start}-{flow.line_end}",
        reason=(
            "The value is taken over unchanged." if flow.transform == "copy"
            else "This expression computes the value."
        ),
        line_start=flow.line_start,
        line_end=flow.line_end,
    )
