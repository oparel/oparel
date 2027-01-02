"""Use cases for lineage edits: load everything local, apply all edits, save the overlays."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from oparel.lineage.application import load_trace_measures
from oparel.lineage.contracts import LineageDocument, LineageFailure
from oparel.lineage.edits import (
    DEFAULT_OVERLAY,
    LineageConnection,
    LineageEdit,
    LineageEditor,
    LineageEditRecord,
    apply_edits,
)
from oparel.runtime import OparelRuntime, resolve_runtime


@dataclass(frozen=True, slots=True)
class LineageEditResult:
    edits: tuple[LineageEdit, ...]
    documents: tuple[LineageDocument, ...]
    paths: tuple[Path, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "edits": [item.to_dict() for item in self.edits],
            "lineages": [item.name for item in self.documents],
            "paths": [str(item) for item in self.paths],
        }


def edit_lineage_use_case(
    connections: Sequence[LineageConnection],
    *,
    disconnect: bool = False,
    same_columns: bool = False,
    draft: bool = False,
    allow_unknown: bool = False,
    overlay: str = DEFAULT_OVERLAY,
    graph_names: tuple[str, ...] = (),
    runtime: OparelRuntime | None = None,
) -> LineageEditResult:
    if not connections:
        raise LineageFailure("invalid_lineage_edit", "No connection was given.")
    state = resolve_runtime(runtime)
    editor = _editor(state, overlay=overlay, graph_names=graph_names)
    edits = apply_edits(
        editor, connections, disconnect=disconnect, same_columns=same_columns, draft=draft,
        allow_unknown=allow_unknown,
    )
    store = state.lineage_store()
    documents = editor.changed()
    return LineageEditResult(
        edits, documents, tuple(Path(str(store.save(item))) for item in documents),
    )


def list_lineage_edits_use_case(
    *, table: str | None = None, draft_only: bool = False, runtime: OparelRuntime | None = None,
) -> tuple[LineageEditRecord, ...]:
    editor = _editor(resolve_runtime(runtime))
    records = editor.records()
    if table is not None:
        wanted = editor.object_of(table)
        records = tuple(item for item in records if wanted in item.objects)
    return tuple(item for item in records if item.state == "draft" or not draft_only)


def _editor(
    state: OparelRuntime, *, overlay: str = DEFAULT_OVERLAY, graph_names: tuple[str, ...] = (),
) -> LineageEditor:
    lineages, graphs = state.lineage_store(), state.graph_store()
    # A source system often has a graph, but no lineage that would name it. So read every graph.
    names = graph_names or graphs.list()
    return LineageEditor(
        tuple(lineages.load(name) for name in lineages.list()),
        tuple(graphs.load(name) for name in names),
        overlay=overlay, imports=load_trace_measures(names, runtime=state),
    )
