"""Measures and computed fields of a semantic layer as the last step of column lineage.

A semantic import knows which columns a measure uses, and the graph knows those columns. Joined
here, a trace that starts at a measure of a report runs through the model and the warehouse back
to the source, and a trace that starts at a source column ends at the measures that show it.

Nothing is guessed: an input that the import could not bind to a column stays an unresolved name.
A measure without a parsed input depends on whole tables: those that its DAX names
(``COUNTROWS(Sales)``), and its own one in a format where a measure counts the rows it stands on.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable
from typing import TYPE_CHECKING

from oparel.lineage.column_network import FIELD_TO_OBJECT, ColumnNetworkBuilder
from oparel.lineage.contracts import LineageEvidence
from oparel.semantics.dependencies import DAX, dax_tables
from oparel.semantics.model import SemanticMetric

if TYPE_CHECKING:
    from oparel.lineage.traversal import NetworkEdge
    from oparel.semantics.contracts import SemanticImportDocument
    from oparel.semantics.model import SemanticDataset, SemanticField

KIND = "measure"
# How a graph of a model marks a measure that it lists among the fields of a table.
_MARK = "[Measure] "
# The same for a field that only the semantic layer has. No column of the table is called so.
_COMPUTED = "[Computed] "


def add_measures(
    imports: Iterable[SemanticImportDocument],
    columns: ColumnNetworkBuilder,
    *,
    known: Callable[[str], bool],
    add_node: Callable[..., None],
    edge: Callable[..., NetworkEdge],
) -> None:
    """``known`` says whether the graphs have a node. ``add_node`` receives ``(node id, object
    node, name, import name, short names, kind)`` and updates the node when it exists."""
    for document in sorted(imports, key=lambda item: item.name):
        if document.graph_name is not None:
            _add_document(document, columns, known=known, add_node=add_node, edge=edge)


def _add_document(
    document: SemanticImportDocument, columns: ColumnNetworkBuilder, *,
    known: Callable[[str], bool], add_node: Callable[..., None], edge: Callable[..., NetworkEdge],
) -> None:
    def in_graph(item: str | None) -> str | None:
        node_id = f"graph:{document.graph_name}:{item}" if item is not None else None
        return node_id if node_id is not None and known(node_id) else None

    def unbound(reference: str) -> str:
        node_id = f"unbound:{document.name}:{reference}"
        add_node(node_id, None, reference, None, (), "unresolved")
        return node_id

    for model in document.models:
        nodes: dict[str, str] = {}
        owners: dict[str, tuple[SemanticDataset, str | None]] = {
            item.name: (item, in_graph(item.graph_node_id)) for item in model.datasets
        }
        computed: list[tuple[SemanticField | SemanticMetric, str | None, str | None]] = []
        for dataset, owner in owners.values():
            for field in dataset.fields:
                bound = in_graph(field.graph_node_id)
                if bound is None and not field.dependencies:
                    continue  # a column that the import could not place
                nodes[field.id] = bound or f"field:{document.name}:{field.id}"
                called = _spellings(dataset.name, field.name)
                if bound is None and not _taken(columns, owner, field.name):
                    called = (field.name, *called)
                add_node(
                    nodes[field.id], owner, None if bound else _COMPUTED + field.name,
                    document.name, called, "field",
                )
                if field.dependencies:
                    computed.append((field, dataset.name, owner))
        for metric in model.metrics:
            owner = owners[metric.dataset][1] if metric.dataset in owners else None
            listed = columns.column_of(owner, _MARK + metric.name) if owner is not None else None
            nodes[metric.id] = listed or f"measure:{document.name}:{metric.id}"
            add_node(
                nodes[metric.id], owner,
                _MARK + metric.name if _taken(columns, owner, metric.name) else metric.name,
                document.name, (metric.name, *_spellings(metric.dataset, metric.name)), KIND,
            )
            computed.append((metric, metric.dataset, owner))
        tables = {name.casefold(): node for name, (_dataset, node) in owners.items()}
        for item, home, owner in computed:
            target = nodes[item.id]
            rule = item.expressions[0].expression.strip() if item.expressions else None
            evidence = LineageEvidence(
                "semantic_import",
                f"{document.origin.path if document.origin else document.name}"
                f"#{item.source_reference}",
                rule or "Read from the semantic model.", 1, 1,
            )
            made_of: dict[str, NetworkEdge] = {}
            for dependency in item.dependencies:
                source = nodes.get(dependency.target_id or "") or in_graph(
                    dependency.graph_node_id,
                ) or unbound(dependency.reference)
                if source != target:
                    made_of[source] = edge(document.name, source, target, evidence, rule, None)
            dax = bool(item.expressions) and item.expressions[0].dialect == DAX
            whole = (
                [tables.get(name.casefold()) or unbound(name)
                 for name in _whole_tables(item, rule or "", tables, home)] if dax
                else [owner] if not item.dependencies and owner is not None else []
            )
            for source in whole:
                made_of[source] = edge(
                    document.name, source, target, evidence, rule, FIELD_TO_OBJECT,
                )
            if not made_of and not isinstance(item, SemanticMetric):
                continue  # a column of the table that only reads itself
            columns.add_computed(target, owner, made_of.values())
            if dax and not made_of:
                columns.add_sourceless(edge(document.name, target, target, evidence, rule, None))


def _whole_tables(
    item: SemanticField | SemanticMetric, expression: str, known: Collection[str],
    home: str | None,
) -> list[str]:
    """Tables that DAX needs as a whole: those of which no column is an input anyway."""
    read = [part.reference.casefold() for part in item.dependencies if part.kind != "metric"]
    return [
        name for name in dax_tables(expression, known, home)
        if not any(part.startswith(f"{name.casefold()}.") for part in read)
    ]


def _taken(columns: ColumnNetworkBuilder, owner: str | None, name: str) -> bool:
    """Whether the table has a column of this name. The column keeps it."""
    return owner is not None and columns.column_of(owner, name) is not None


def _spellings(table: str | None, name: str) -> tuple[str, ...]:
    """As formulas write a column, ``Sales[Amount]``, and as a path."""
    return () if table is None else (f"{table}[{name}]", f"{table}.{name}")
