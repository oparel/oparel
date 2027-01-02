"""Correct lineage by hand: connect two objects or columns, or take a connection out.

Edits live in a manual overlay, never in the analyzed document. They therefore survive a new
analysis, and ``connect`` and ``disconnect`` undo each other.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, replace
from difflib import get_close_matches
from typing import TYPE_CHECKING

from oparel.graph.contracts import GraphDocument
from oparel.lineage.column_network import NO_CODE, UNEXPLAINED
from oparel.lineage.contracts import (
    LineageColumnFlow,
    LineageColumnSource,
    LineageDocument,
    LineageEvidence,
    LineageFailure,
    LineageRemoval,
    LineageReview,
    LineageWriteSource,
    LineageWriteUnit,
    validate_lineage_document,
)
from oparel.lineage.manual import add_manual_job, create_manual_lineage, with_revision
from oparel.lineage.resolution import normalize_reference
from oparel.lineage.source import stable_id
from oparel.lineage.traversal import (
    DEFAULT_LINEAGE_STATES,
    build_network,
    resolve_start,
    trace_upstream_on,
)

if TYPE_CHECKING:
    from oparel.semantics.contracts import SemanticImportDocument

DEFAULT_OVERLAY = "manual"
_JOB = "by hand"
_SHOWN = 8
_CODE = re.compile(r"(.+):([0-9]+)(?:-([0-9]+))?")
# What an edit can come to, the one that says most first.
_ACTIONS = ("connected", "updated", "restored", "unchanged")
TRANSFORMS = ("copy", "expression")


@dataclass(frozen=True, slots=True)
class LineageConnection:
    """One requested edit. ``via`` names what moves the data, for people only."""

    source: str
    target: str
    via: str | None = None
    # How the value is made, such as ``round(quantity * unit_price, 2)``. Shown in traces.
    note: str | None = None
    transform: str | None = None  # `copy` or `expression`
    code: str | None = None  # where it is written: ``FILE:LINE`` or ``FILE:FIRST-LAST``


@dataclass(frozen=True, slots=True)
class LineageEdit:
    """What one edit did: ``connected``, ``updated``, ``disconnected``, ``restored`` or
    ``unchanged``."""

    action: str
    source: str
    target: str
    columns: tuple[str, ...] = ()
    # Columns of the target without a namesake in the source.
    columns_left: tuple[str, ...] = ()
    # Columns of the same name exist, but only the objects were connected.
    same_columns: int = 0

    def to_dict(self) -> dict[str, object]:
        return {
            "action": self.action,
            "columns": list(self.columns),
            "columns_left": list(self.columns_left),
            "same_columns": self.same_columns,
            "source": self.source,
            "target": self.target,
        }


@dataclass(frozen=True, slots=True)
class LineageEditRecord:
    """One stored edit of an overlay."""

    kind: str  # "connection" or "removal"
    source: str
    target: str
    via: tuple[str, ...]
    note: str
    state: str
    lineage: str
    # False when a name is in no graph and no analyzed lineage. Such a removal has no effect.
    found: bool
    # The two objects, to group the columns of one pair.
    objects: tuple[str, str]
    transform: str | None = None
    code: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "found": self.found,
            "kind": self.kind,
            "lineage": self.lineage,
            "note": self.note,
            "source": self.source,
            "source_object": self.objects[0],
            "state": self.state,
            "target": self.target,
            "target_object": self.objects[1],
            "transform": self.transform,
            "via": list(self.via),
        }


@dataclass(frozen=True, slots=True)
class _End:
    """An object, or one column of it."""

    reference: str
    column: str | None = None
    node_id: str | None = None
    kind: str = "unresolved"

    @property
    def label(self) -> str:
        return self.reference if self.column is None else f"{self.reference}.{self.column}"

    def covers(self, other: _End) -> bool:
        return self.reference.casefold() == other.reference.casefold() and (
            self.column is None
            or (other.column is not None and self.column.casefold() == other.column.casefold())
        )


class LineageEditor:
    """Applies edits to overlays. Names are checked against everything the caller loaded."""

    def __init__(
        self, documents: tuple[LineageDocument, ...], graphs: tuple[GraphDocument, ...],
        *, overlay: str = DEFAULT_OVERLAY, imports: tuple[SemanticImportDocument, ...] = (),
    ) -> None:
        """``imports`` make the measures of semantic layers known by name."""
        by_name = {item.name: item for item in documents}
        if overlay in by_name and by_name[overlay].source_kind != "manual":
            raise LineageFailure(
                "manual_overlay_required",
                f"{overlay} is analyzed lineage. Store edits in a manual overlay.",
                hint=f"Leave the overlay out to use {DEFAULT_OVERLAY!r}, or name another one.",
            )
        self._overlay = overlay
        self.overlays = {
            item.name: item for item in documents if item.source_kind == "manual"
        }
        self._before = dict(self.overlays)
        # Without the removals: an edit must see what it could take out or bring back.
        self._network = build_network(
            tuple(replace(item, removals=()) for item in documents), graphs,
            DEFAULT_LINEAGE_STATES, imports,
        )
        self._aliases = self._network.aliases()
        self._parents = self._network.columns.parents
        self._columns: dict[str, dict[str, str]] = {}
        self._column_ids: dict[tuple[str, str], str] = {}
        for node_id, parent in self._parents.items():
            if node_id in self._network.columns.computed:
                continue  # a measure is no column that another table could have as well
            name = self._column_name(node_id, parent)
            self._columns.setdefault(parent, {}).setdefault(name.casefold(), name)
            self._column_ids.setdefault((parent, name.casefold()), node_id)
        self._analyzed = self._analyzed_pairs()
        self._ends: dict[str, _End] = {}
        # The state of every connection made by hand; the confirmed one counts if there are two.
        self._linked: dict[tuple[str, str], str] = {}
        for item in self.overlays.values():
            for unit in item.write_units:
                for _source, left, right in self._links(unit):
                    if self._linked.get(_pair(left, right)) != "validated":
                        self._linked[_pair(left, right)] = unit.state

    def changed(self) -> tuple[LineageDocument, ...]:
        """The overlays to save, validated."""
        return tuple(
            _finished(item) for name, item in sorted(self.overlays.items())
            if item != self._before.get(name)
        )

    def connect(
        self, item: LineageConnection, *, same_columns: bool = False, draft: bool = False,
        allow_unknown: bool = False,
    ) -> LineageEdit:
        source = self._end(item.source, allow_unknown=allow_unknown)
        target = self._end(item.target, allow_unknown=allow_unknown)
        if target.kind in {"procedure", "query", "script"}:
            raise _failure(
                f"{target.label} is code. Connect the table it fills, and name the code with via."
            )
        if source.column is not None and target.node_id is None and target.column is None:
            target = self._column_outside(target)
        if source.covers(target) or target.covers(source):
            raise _failure(f"{source.label} cannot feed itself.")
        if source.column is not None and target.column is None:
            what = "measure" if source.kind == "measure" else "column"
            raise _failure(
                f"{source.label} is a {what}. Name the column of {target.label} it feeds."
            )
        if item.transform is not None and item.transform not in TRANSFORMS:
            raise _failure(f"transform is one of {', '.join(TRANSFORMS)}, not {item.transform}.")
        if item.transform is not None and target.column is None and not same_columns:
            raise _failure("Name a column of the target to say how its value is made.")
        if not same_columns:
            shared = 0
            if source.column is None and target.column is None:
                shared = len(self._names(source).keys() & self._names(target).keys())
            action = self._connect(source, target, item, draft=draft)
            return LineageEdit(action, source.label, target.label, same_columns=shared)
        if source.column is not None or target.column is not None:
            raise _failure("Same-named columns need two objects, not columns.")
        ours, theirs = self._names(source), self._names(target)
        pairs = [(ours[name], theirs[name]) for name in ours if name in theirs]
        if not pairs:
            raise _failure(f"{source.label} and {target.label} have no column of the same name.")
        # As without `same_columns`: connecting two objects takes back that they were disconnected,
        # also for columns without a namesake.
        actions = {"restored"} if self._restore(source, target) else set()
        actions.update(
            self._connect(
                replace(source, column=left, node_id=self._column_id(source, left)),
                replace(target, column=right, node_id=self._column_id(target, right)),
                replace(item, transform=item.transform or "copy"), draft=draft,
            )
            for left, right in pairs
        )
        return LineageEdit(
            next(name for name in _ACTIONS if name in actions),
            source.label, target.label,
            columns=tuple(right for _left, right in pairs),
            columns_left=tuple(value for name, value in theirs.items() if name not in ours),
        )

    def disconnect(self, item: LineageConnection) -> LineageEdit:
        source, target = self._stored_end(item.source), self._stored_end(item.target)
        taken = sum(
            self._drop_links(
                name, lambda left, right: source.covers(left) and target.covers(right),
            )
            for name in tuple(self.overlays)
        )
        if self._is_analyzed(source, target):
            if self._is_removed(source, target):
                action = "disconnected" if taken else "unchanged"
                return LineageEdit(action, source.label, target.label)
            self._remove(source, target, item.note)
        elif not taken and self._is_formula(source, target):
            raise _failure(
                f"{source.label} is part of the formula of {target.label}. "
                "Change it in the semantic model and refresh the import."
            )
        elif not taken:
            raise self._not_connected(source, target)
        return LineageEdit("disconnected", source.label, target.label)

    def records(self) -> tuple[LineageEditRecord, ...]:
        return tuple(sorted(
            self._stored(),
            key=lambda item: (item.lineage, item.target.casefold(), item.source.casefold()),
        ))

    def _stored(self) -> Iterator[LineageEditRecord]:
        for name, document in sorted(self.overlays.items()):
            jobs = {item.id: item.qualified_name for item in document.definitions}
            for unit in document.write_units:
                job = jobs[unit.definition_id]
                transforms = {
                    flow.column.casefold(): flow.transform for flow in unit.columns or ()
                    if flow.transform != "unknown"
                }
                for source, left, right in self._links(unit):
                    yield LineageEditRecord(
                        "connection", left.label, right.label,
                        source.via or (() if job == _JOB else (job,)),
                        source.evidence.reason, unit.state, name,
                        left.node_id is not None and right.node_id is not None,
                        (left.reference, right.reference),
                        transforms.get((right.column or "").casefold()),
                        code_of(source.evidence),
                    )
            for removal in document.removals:
                ends = self._end_of(removal.source), self._end_of(removal.target)
                yield LineageEditRecord(
                    "removal", removal.source, removal.target, (), removal.evidence.reason,
                    "validated", name, all(end.node_id is not None for end in ends),
                    (ends[0].reference, ends[1].reference),
                )

    # ---------- names ----------

    def object_of(self, reference: str) -> str:
        """The full name of a table, also from a short name or one of its columns."""
        try:
            return self._of_node(resolve_start(self._network, reference)).reference
        except LineageFailure:
            return self._stored_end(reference).reference

    def _end(self, reference: str, *, allow_unknown: bool = False) -> _End:
        exact = self._end_of(reference)
        if exact.node_id is not None:
            return exact
        try:
            return self._of_node(resolve_start(self._network, reference, exact_only=True))
        except LineageFailure as exc:
            if exc.code != "lineage_reference_not_found":
                raise
            owner, _, column = reference.rpartition(".")
            objects = self._aliases.get(normalize_reference(owner), ()) if owner else ()
            if len(objects) == 1 and self._columns.get(objects[0]):
                names = self._columns[objects[0]]
                near = get_close_matches(column.casefold(), names, n=3)
                raise LineageFailure(
                    "lineage_reference_not_found",
                    f"{owner} has no column {column}."
                    + (f" Did you mean {', '.join(names[key] for key in near)}?" if near else ""),
                    details={"param": "reference", "value": reference},
                ) from exc
            if allow_unknown and reference.strip():
                return _End(reference.strip())
            if exc.details.get("match") == "suffix":
                raise
            objects_by_name = {
                value.reference.casefold(): value.reference
                for key, node in self._network.nodes.items()
                if key not in self._parents and (value := node.value).kind != "unresolved"
            }
            near = get_close_matches(reference.casefold(), objects_by_name, n=3, cutoff=0.8)
            raise LineageFailure(
                "lineage_reference_not_found",
                f"No graph or lineage has {reference}."
                + (f" Did you mean {', '.join(objects_by_name[key] for key in near)}?"
                   if near else ""),
                hint="Look the name up with `oparel lineage find`, or accept a name from outside "
                "with --allow-unknown.",
                details={"param": "reference", "value": reference},
            ) from exc

    def _end_of(self, reference: str) -> _End:
        """A stored name. It stays usable when the object is gone."""
        if reference not in self._ends:
            nodes = self._aliases.get(normalize_reference(reference), ())
            self._ends[reference] = (
                self._of_node(nodes[0]) if len(nodes) == 1 else _End(reference)
            )
        return self._ends[reference]

    def _stored_end(self, reference: str) -> _End:
        """Also accepts a name that only an edit still knows, so that edit can be taken back."""
        try:
            return self._end(reference)
        except LineageFailure:
            wanted = normalize_reference(reference)
            for record in self.records():
                for name in (record.source, record.target):
                    if normalize_reference(name) == wanted:
                        return self._end_of(name)
            raise

    def _of_node(self, node_id: str) -> _End:
        value = self._network.nodes[node_id].value
        parent = self._parents.get(node_id)
        if parent is None or parent == node_id:  # a measure of no table stands for itself
            return _End(value.reference, None, node_id, value.kind)
        return _End(
            self._network.nodes[parent].value.reference, self._column_name(node_id, parent),
            node_id, "measure" if value.kind == "measure" else "field",
        )

    def _column_name(self, node_id: str, parent: str) -> str:
        """As references spell it. The name of a measure leaves out how its graph marks it."""
        nodes = self._network.nodes
        return nodes[node_id].value.reference.removeprefix(f"{nodes[parent].value.reference}.")

    def _column_outside(self, end: _End) -> _End:
        """``Executive dashboard.Revenue`` names a column when a column feeds it."""
        owner, _, column = end.reference.rpartition(".")
        if not owner.strip() or not column.strip():
            return end
        return _End(self._end_of(owner.strip()).reference, column.strip())

    def _names(self, end: _End) -> dict[str, str]:
        return self._columns.get(end.node_id or "", {})

    def _column_id(self, end: _End, column: str) -> str | None:
        return self._column_ids.get((end.node_id or "", column.casefold()))

    # ---------- what is known ----------

    def _analyzed_pairs(self) -> frozenset[tuple[str, str]]:
        """Every connection that did not come from a person."""
        network, manual = self._network, self.overlays
        code: dict[str, list[str]] = {}
        for edge in network.edges:
            if edge.relation == "materializes_as":
                code.setdefault(edge.source_id, []).append(edge.target_id)
        pairs = set()
        for edge in network.edges:
            if edge.lineage in manual or edge.relation == "field_of":
                continue
            if edge.relation == "derived_from":
                pairs.add((edge.source_id, edge.target_id))
            elif edge.relation == "reads_from":
                pairs |= {(edge.source_id, view) for view in code.get(edge.target_id, ())}
        pairs |= {
            (edge.source_id, edge.target_id)
            for edges in network.columns.into.values() for edge in edges
            if edge.lineage not in manual
        }
        return frozenset(pairs)

    def _is_analyzed(self, source: _End, target: _End) -> bool:
        if (source.node_id, target.node_id) in self._analyzed:
            return True
        # `T.y <- A`: a trace shows this where the code does not tell the columns.
        return source.column is None and target.column is not None and (
            source.node_id, self._parents.get(target.node_id or ""),
        ) in self._analyzed

    def _is_formula(self, source: _End, target: _End) -> bool:
        """Whether the semantic model itself makes the target of the source."""
        return any(
            edge.source_id == source.node_id and edge.lineage is None
            for edge in self._network.columns.settled.get(target.node_id or "", ())
        )

    def _is_removed(self, source: _End, target: _End) -> bool:
        """Also when the two objects were taken out and this is one of their columns."""
        return any(
            self._end_of(item.source).covers(source) and self._end_of(item.target).covers(target)
            for document in self.overlays.values() for item in document.removals
        )

    def _links(
        self, unit: LineageWriteUnit,
    ) -> Iterable[tuple[LineageWriteSource, _End, _End]]:
        target = self._end_of(unit.target)
        for source in unit.sources:
            end = self._end_of(source.target)
            if unit.columns is None:
                yield source, end, target
                continue
            for flow in unit.columns:
                for item in flow.sources:
                    if item.target.casefold() == source.target.casefold():
                        yield (
                            source,
                            end if item.column is None
                            else self._end_of(f"{end.reference}.{item.column}"),
                            self._end_of(f"{target.reference}.{flow.column}"),
                        )

    def _not_connected(self, source: _End, target: _End) -> LineageFailure:
        known: list[str] = []
        if target.node_id is not None:
            try:
                trace = trace_upstream_on(self._network, target.node_id, max_hops=1)
                known = sorted({hop.source.reference for hop in trace.hops})
            except LineageFailure:
                pass  # an ambiguous name on the way; the message works without the list
        more = f" and {len(known) - _SHOWN} more" if len(known) > _SHOWN else ""
        return LineageFailure(
            "lineage_not_connected",
            f"{source.label} does not feed {target.label} directly."
            + (f" It is fed by: {', '.join(known[:_SHOWN])}{more}." if known else ""),
            details={"candidates": known, "source": source.label, "target": target.label},
        )

    # ---------- changes ----------

    def _connect(
        self, source: _End, target: _End, item: LineageConnection, *, draft: bool,
    ) -> str:
        nothing_new = "restored" if self._restore(source, target) else "unchanged"
        if self._is_formula(source, target) or (
            (source.node_id, target.node_id) in self._analyzed
            and not self._is_removed(source, target)
        ):
            return nothing_new
        pair = _pair(source, target)
        held = self._linked.get(pair)
        if held == "validated" and draft:
            return nothing_new  # a suggestion changes nothing that a person confirmed
        action = "connected"
        if held == ("draft" if draft else "validated"):
            item, says_more = self._merged(pair, item)
            if not says_more:
                return nothing_new
            action = "updated"
        elif held is not None:
            item, _ = self._merged(pair, item)
        if held is not None:
            # A person now confirms what was a suggestion, or was turned down before.
            for name in tuple(self.overlays):
                self._drop_links(name, lambda left, right: _pair(left, right) == pair)
        document = self._own_overlay()
        via = (item.via or "").strip()
        jobs = {value.qualified_name.casefold(): value for value in document.definitions}
        # A trace shows `via` as the job. Code that lineage already knows keeps its own node.
        known = via.casefold() not in jobs and normalize_reference(via) in self._aliases
        name = _JOB if known or not via else via
        job = jobs.get(name.casefold())
        if job is None:
            document, job = add_manual_job(
                document, kind="script", name=name, qualified_name=name, language=NO_CODE,
                source_reference=document.source_reference,
                description="Connections that a person stated.",
            )
        state = "draft" if draft else "validated"
        same_objects = [
            unit for unit in document.write_units
            if unit.definition_id == job.id and unit.state == state
            and unit.target.casefold() == target.reference.casefold()
            and unit.sources[0].target.casefold() == source.reference.casefold()
        ]
        if target.column is None and same_objects:
            return nothing_new  # its columns are connected, which says more
        # Naming columns replaces the statement that the whole objects are connected.
        whole = next((unit for unit in same_objects if unit.columns is None), None)
        evidence = _evidence(
            document, item.note or (whole.evidence.reason if whole else None), UNEXPLAINED,
            code=item.code or (code_of(whole.evidence) if whole else None),
        )
        new = LineageWriteUnit(
            id="", definition_id=job.id, operation="insert", target=target.reference,
            state=state, evidence=evidence,
            sources=(LineageWriteSource(
                source.reference, "business_data", (via,) if known else (), evidence,
            ),),
            reviews=() if draft else (LineageReview("validate", evidence.reason),),
        )
        transform = item.transform or "unknown"
        # One unit holds what was stated in the same way. A suggestion must not inherit the
        # review of an earlier connection, nor one note stand for another, nor the way one source
        # of a column is used for the way of the next.
        unit = next((
            unit for unit in same_objects if unit.columns is not None
            and unit.evidence == evidence
            and unit.sources[0].via == new.sources[0].via
            and _transform_of(unit, target.column) in (None, transform)
        ), None) or replace(new, id=_free_id(document, new))
        if target.column is not None:
            unit = replace(unit, columns=_with_flow(
                unit.columns or (), target.column,
                LineageColumnSource(source.reference, source.column), transform, evidence,
            ))
        replaced = {unit.id} if whole is None else {unit.id, whole.id}
        self._store(replace(document, write_units=tuple(sorted(
            (*(value for value in document.write_units if value.id not in replaced), unit),
            key=lambda value: value.id,
        ))))
        if whole is not None:
            self._linked.pop(_pair(
                replace(source, column=None), replace(target, column=None),
            ), None)
        self._linked[pair] = state
        return action

    def _merged(
        self, pair: tuple[str, str], item: LineageConnection,
    ) -> tuple[LineageConnection, bool]:
        """``item`` with what is stored about the connection filled in, and whether it says more."""
        known = next(
            record for record in self._stored()
            if record.kind == "connection"
            and (record.source.casefold(), record.target.casefold()) == pair
        )
        held = LineageConnection(
            item.source, item.target, known.via[0] if known.via else None,
            None if known.note == UNEXPLAINED else known.note, known.transform, known.code,
        )
        merged = replace(
            item, via=item.via or held.via, note=item.note or held.note,
            transform=item.transform or held.transform, code=item.code or held.code,
        )
        return merged, merged != held

    def _remove(self, source: _End, target: _End, note: str | None) -> None:
        document = self._own_overlay()
        removal = LineageRemoval(
            stable_id("removal", "manual", f"{source.label}\n{target.label}".casefold()),
            source.label, target.label, _evidence(document, note, "Taken out by hand."),
        )
        # A removal of the objects says all that one of their columns said.
        left = (
            value for value in document.removals
            if not (
                source.covers(self._end_of(value.source))
                and target.covers(self._end_of(value.target))
            )
        )
        self._store(replace(
            document, removals=tuple(sorted((*left, removal), key=lambda value: value.id)),
        ))

    def _restore(self, source: _End, target: _End) -> bool:
        """Drop the removal of exactly this connection."""
        wanted = _pair(source, target)
        restored = False
        for document in tuple(self.overlays.values()):
            left = tuple(
                item for item in document.removals
                if (item.source.casefold(), item.target.casefold()) != wanted
            )
            if left != document.removals:
                self._store(replace(document, removals=left))
                restored = True
        return restored

    def _drop_links(self, name: str, unwanted: Callable[[_End, _End], bool]) -> int:
        document = self.overlays[name]
        units, dropped = [], 0
        for unit in document.write_units:
            gone = [
                (item, left, right) for item, left, right in self._links(unit)
                if unwanted(left, right)
            ]
            if not gone:
                units.append(unit)
                continue
            dropped += len(gone)
            for _item, left, right in gone:
                self._linked.pop(_pair(left, right), None)
            kept = _without(unit, gone)
            if kept is not None:
                units.append(kept)
        if dropped:
            self._store(replace(document, write_units=tuple(units)))
        return dropped

    def _own_overlay(self) -> LineageDocument:
        return self.overlays.get(self._overlay) or create_manual_lineage(self._overlay)

    def _store(self, document: LineageDocument) -> None:
        self.overlays[document.name] = document


def _pair(source: _End, target: _End) -> tuple[str, str]:
    return source.label.casefold(), target.label.casefold()


def code_of(evidence: LineageEvidence) -> str | None:
    """The code a person named for a connection, as they wrote it."""
    if evidence.reference.startswith("oparel:"):
        return None
    lines = (
        str(evidence.line_start) if evidence.line_start == evidence.line_end
        else f"{evidence.line_start}-{evidence.line_end}"
    )
    return f"{evidence.reference}:{lines}"


def _free_id(document: LineageDocument, unit: LineageWriteUnit) -> str:
    """A stable id. A review can change the state of a unit later, so its id may be taken."""
    taken = {item.id for item in document.write_units}
    text = "\n".join((
        unit.definition_id, unit.sources[0].target.casefold(), unit.target.casefold(),
        unit.state, unit.evidence.reason, *unit.sources[0].via,
        *filter(None, (code_of(unit.evidence),)),
    ))
    number = 1
    while (found := stable_id("write", "manual", f"{text}\n{number}")) in taken:
        number += 1
    return found


def _finished(document: LineageDocument) -> LineageDocument:
    """Without jobs that no longer connect anything, with its revision, and checked."""
    used = {item.definition_id for item in document.write_units}
    idle = {
        item.id for item in document.definitions
        if item.language == NO_CODE and item.id not in used
    }
    updated = with_revision(replace(
        document,
        definitions=tuple(item for item in document.definitions if item.id not in idle),
        steps=tuple(item for item in document.steps if item.definition_id not in idle),
        analyses=tuple(item for item in document.analyses if item.definition_id not in idle),
    ))
    validate_lineage_document(updated)
    return updated


def apply_edits(
    editor: LineageEditor, items: Sequence[LineageConnection], *, disconnect: bool = False,
    same_columns: bool = False, draft: bool = False, allow_unknown: bool = False,
) -> tuple[LineageEdit, ...]:
    """All edits or none: one failure lists every item that cannot be applied."""
    done: list[LineageEdit] = []
    failures: list[tuple[LineageConnection, LineageFailure]] = []
    for item in items:
        try:
            done.append(
                editor.disconnect(item) if disconnect else editor.connect(
                    item, same_columns=same_columns, draft=draft, allow_unknown=allow_unknown,
                )
            )
        except LineageFailure as exc:
            failures.append((item, exc))
    if len(items) == 1 and failures:
        raise failures[0][1]
    if failures:
        shown = [f"  {item.source} -> {item.target}: {exc}" for item, exc in failures[:20]]
        if len(failures) > 20:
            shown.append(f"  and {len(failures) - 20} more")
        raise LineageFailure(
            "invalid_lineage_edits",
            f"{len(failures)} of {len(items)} edits cannot be applied; nothing was saved.\n"
            + "\n".join(shown),
            details={"failures": [
                {"code": exc.code, "message": str(exc), "source": item.source,
                 "target": item.target}
                for item, exc in failures
            ]},
        )
    return tuple(done)


def _transform_of(unit: LineageWriteUnit, column: str | None) -> str | None:
    """How the unit fills a column, or None when it does not."""
    return next((
        flow.transform for flow in unit.columns or ()
        if flow.column.casefold() == (column or "").casefold()
    ), None)


def _with_flow(
    flows: tuple[LineageColumnFlow, ...], column: str, source: LineageColumnSource, transform: str,
    evidence: LineageEvidence,
) -> tuple[LineageColumnFlow, ...]:
    if not any(flow.column.casefold() == column.casefold() for flow in flows):
        return (*flows, LineageColumnFlow(
            column, (source,), transform, evidence.line_start, evidence.line_end,
        ))
    return tuple(
        replace(flow, sources=(*flow.sources, source))
        if flow.column.casefold() == column.casefold() else flow
        for flow in flows
    )


def _without(
    unit: LineageWriteUnit, gone: list[tuple[LineageWriteSource, _End, _End]],
) -> LineageWriteUnit | None:
    """The unit without these connections, or None when nothing is left of it."""
    if unit.columns is None:
        names = {id(source) for source, _left, _right in gone}
        sources = tuple(item for item in unit.sources if id(item) not in names)
        return replace(unit, sources=sources) if sources else None
    pairs = {
        (source.target.casefold(), (left.column or "").casefold(), (right.column or "").casefold())
        for source, left, right in gone
    }
    flows = []
    for flow in unit.columns:
        left_over = tuple(
            item for item in flow.sources
            if (item.target.casefold(), (item.column or "").casefold(), flow.column.casefold())
            not in pairs
        )
        if left_over:
            flows.append(replace(flow, sources=left_over))
    return replace(unit, columns=tuple(flows)) if flows else None


def _evidence(
    document: LineageDocument, note: str | None, default: str, *, code: str | None = None,
) -> LineageEvidence:
    reason = (note or "").strip() or default
    if code is None:
        return LineageEvidence("human", document.source_reference, reason, 1, 1)
    found = _CODE.fullmatch(code.strip())
    first, last = (int(found[2]), int(found[3] or found[2])) if found else (0, 0)
    if not found or not 0 < first <= last:
        raise _failure(f"Write the code as FILE:LINE or FILE:FIRST-LAST, not {code}.")
    return LineageEvidence("human", found[1], reason, first, last)


def _failure(message: str) -> LineageFailure:
    return LineageFailure("invalid_lineage_edit", message)
