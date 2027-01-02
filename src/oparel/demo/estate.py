"""The retail estate behind ``oparel demo``: real SQLite files and a finished graph over them.

Everything goes through the same use cases as the command line, so the result is an ordinary
state directory: it can be refreshed, traced, reviewed and edited like any other.
"""

from __future__ import annotations

import json
import shutil
import sqlite3
import tomllib
from collections.abc import Callable, Iterator
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

from oparel.active_scope import save_active_scope
from oparel.annotations.application import edit_annotations_batch_use_case
from oparel.annotations.review import edit_annotation
from oparel.atomic import write_atomic
from oparel.connectors.catalog import load_catalog_result
from oparel.demo.pipeline import WORKFLOW, PackagedAnalyzer, lineage_input, resource, scripts
from oparel.demo.rows import AS_OF, fill_sources
from oparel.demo.warehouse import DemoFailure
from oparel.graph.application import import_catalog_use_case
from oparel.graph.contracts import AnnotationProvenance, GraphDocument
from oparel.lineage.analysis_application import run_static_lineage_use_case
from oparel.lineage.application import build_lineage_use_case
from oparel.lineage.edit_application import edit_lineage_use_case
from oparel.lineage.edits import LineageConnection
from oparel.lineage.review import decide_lineage_item
from oparel.observe.application import (
    observe_run_use_case,
    observe_set_policy_use_case,
    observe_set_source_policy_use_case,
)
from oparel.relationships.application import add_relationship_use_case
from oparel.runtime import OparelRuntime
from oparel.semantics.connect_application import connect_use_case
from oparel.sources.application import build_source_graph_use_case, configure_source_use_case
from oparel.workspaces.application import (
    add_workspace_relationship_use_case,
    create_workspace_use_case,
    define_workspace_system_use_case,
)

WORKSPACE = "retail"
MODEL = "retail"
DEFAULT_DIRECTORY = "oparel-demo"
# Written first and completed last. It says that this folder belongs to the demo, and whether the
# demo in it is whole.
_MARKER = Path(".oparel") / "demo.json"
_VERSION = 1
_SOURCES = ("shop", "erp", "finance")
_LAYERS = ("staging", "warehouse", "marts")
_REASON = "Part of the synthetic demo."
_SYSTEMS = {
    "shop": "Online shop: customers, products and orders.",
    "erp": "Purchasing and stock, with the short German names of an old ERP.",
    "finance": "Invoices, payments and exchange rates.",
    "staging": "Nightly copies of the three source systems.",
    "warehouse": "Dimensions and facts in euro.",
    "marts": "Tables made for one question each.",
    "reports": "What people look at.",
}
# The last script stays unreviewed, so that the demo has something to confirm.
_UNREVIEWED = "12_supply_marts.sql"
_JOINS = {
    "erp": (
        ("main.LAG_BST.ART_NO", "main.ART_MST.ART_NO", True),
        ("main.LAG_BST.LAG_CD", "main.LAG_MST.LAG_CD", True),
        ("main.LAG_BEW.ART_NO", "main.ART_MST.ART_NO", False),
        ("main.LAG_BEW.LAG_CD", "main.LAG_MST.LAG_CD", False),
    ),
}
_JOINS_BETWEEN = (
    ("shop:main.products.sku", "erp:main.ART_MST.ART_NO", True,
     "Shop and ERP use one article number."),
    ("finance:main.invoices.customer_no", "shop:main.customers.customer_no", True,
     "Finance invoices under the customer number of the shop."),
    ("finance:main.invoices.order_id", "shop:main.orders.order_id", True,
     "One invoice for each completed order."),
    ("finance:main.budgets.country_code", "shop:main.countries.country_code", True,
     "Budgets are planned for the countries of the shop."),
    ("erp:main.LIF_MST.LND_CD", "shop:main.countries.country_code", False,
     "Same codes, but suppliers also come from countries the shop does not know."),
)
# What each report shows: columns of a mart, columns of the warehouse, or measures of the model.
_REPORTS = {
    "sales_overview": {
        "month": "marts.sales_monthly.month", "country": "marts.sales_monthly.country",
        "net_revenue": "marts.sales_monthly.net_revenue",
        "orders": "marts.sales_monthly.orders",
        "average_order_value": "warehouse.main.fact_sales.Average order value",
    },
    "margin_by_product": {
        "month": "marts.product_performance.month",
        "category": "marts.product_performance.category",
        "sku": "marts.product_performance.sku",
        "net_revenue": "marts.product_performance.net_revenue",
        "gross_margin_pct": "warehouse.main.fact_sales.Gross margin %",
    },
    "returns_watch": {
        "reason": "warehouse.fact_returns.reason_code",
        "return_rate": "warehouse.main.fact_sales.Return rate",
    },
    "customer_segments": {
        "segment": "marts.customer_value.segment",
        "customers": "marts.customer_value.customer_no",
        "lifetime_revenue": "marts.customer_value.lifetime_revenue",
    },
    "receivables": {
        "country": "marts.open_receivables.country",
        "open_amount": "marts.open_receivables.open_amount",
        "overdue_amount": "marts.open_receivables.overdue_amount",
    },
    "purchasing": {
        "supplier_name": "marts.supplier_performance.supplier_name",
        "quarter": "marts.supplier_performance.quarter",
        "fill_rate": "marts.supplier_performance.fill_rate",
        "late_lines": "marts.supplier_performance.late_lines",
    },
    "stock_alerts": {
        "sku": "marts.stock_cover.sku",
        "available_quantity": "marts.stock_cover.available_quantity",
        "days_of_cover": "marts.stock_cover.days_of_cover",
    },
}
_REPORT_FORMULAS = {"customers": "COUNT(customer_no)"}
_UNREVIEWED_REPORTS = frozenset({"purchasing", "stock_alerts"})


@dataclass(frozen=True, slots=True)
class DemoEstate:
    """Where the demo is and what it holds."""

    directory: Path
    created: bool
    workspace: str
    systems: int
    tables: int
    columns: int
    scripts: int
    measures: int

    @property
    def state_root(self) -> Path:
        return self.directory / ".oparel"

    @property
    def as_of(self) -> str:
        """The last day in the data; checks for unusual values need it."""
        return str(AS_OF)

    def to_dict(self) -> dict[str, object]:
        return {
            "as_of": self.as_of, "columns": self.columns, "created": self.created,
            "directory": str(self.directory), "measures": self.measures, "scripts": self.scripts,
            "state_root": str(self.state_root), "systems": self.systems, "tables": self.tables,
            "workspace": self.workspace,
        }


def prepare_demo_use_case(
    directory: Path,
    *,
    reset: bool = False,
    progress: Callable[[str], None] | None = None,
) -> DemoEstate:
    """Open the demo in a folder, and build it there first if it is missing.

    A folder with other files is never touched. An existing demo keeps everything that was changed
    in it, unless ``reset`` asks for a new one.
    """
    directory = directory.expanduser().resolve()
    marker = _read_marker(directory)
    if marker is None and directory.exists() and (
        not directory.is_dir() or any(directory.iterdir())
    ):
        raise DemoFailure(
            "demo_directory_in_use",
            f"{directory} has other files in it.",
            hint="Choose a new folder with --dir.",
        )
    if marker is not None and marker.get("counts") and not reset:
        _write_connections(directory)
        return _estate(directory, marker["counts"], created=False)
    try:
        if marker is not None:
            _remove_demo(directory)
        return _build(directory, progress or (lambda _message: None))
    except (OSError, sqlite3.Error) as exc:
        raise DemoFailure(
            "demo_create_failed", f"Could not create the demo in {directory}: {exc}",
        ) from exc


def _estate(directory: Path, counts: dict[str, int], *, created: bool) -> DemoEstate:
    return DemoEstate(directory=directory, created=created, workspace=WORKSPACE, **counts)


def _read_marker(directory: Path) -> dict[str, Any] | None:
    try:
        marker = json.loads((directory / _MARKER).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return marker if isinstance(marker, dict) and marker.get("demo") == "retail" else None


def _write_marker(directory: Path, counts: dict[str, int] | None) -> None:
    (directory / _MARKER).parent.mkdir(parents=True, exist_ok=True)
    write_atomic(
        directory / _MARKER,
        json.dumps({"counts": counts, "demo": "retail", "version": _VERSION}, indent=2) + "\n",
        prefix=".demo-",
    )


def _remove_demo(directory: Path) -> None:
    """Only what the demo itself puts there; other files in the folder stay."""
    for name in (".oparel", "databases", "etl", "model"):
        shutil.rmtree(directory / name, ignore_errors=True)


def _build(directory: Path, progress: Callable[[str], None]) -> DemoEstate:
    _write_marker(directory, None)
    runtime = OparelRuntime.local(directory / ".oparel")
    progress("Creating six SQLite databases and running the nightly load")
    _write_files(directory)
    _create_databases(directory / "databases")
    progress("Reading their structure into graphs")
    graphs = _read_structure(directory, runtime)
    progress("Adding meaning and joins")
    for name in graphs:
        _describe(name, runtime)
    _connect_systems(runtime)
    progress("Following the data through the SQL scripts")
    _trace_scripts(directory, runtime)
    model = connect_use_case(
        directory / "model" / f"{MODEL}.bim", name=MODEL, graph="warehouse", runtime=runtime,
    ).document
    _connect_reports(runtime)
    progress("Looking for anything unusual in the data")
    _observe(runtime)
    save_active_scope(kind="workspace", name=WORKSPACE, runtime=runtime)
    counts = {
        "systems": len(graphs),
        "tables": sum(_count(graph, "table", "view") for graph in graphs.values()),
        "columns": sum(_count(graph, "field") for graph in graphs.values()),
        "scripts": len(scripts()),
        "measures": sum(len(item.metrics) for item in model.models),
    }
    _write_marker(directory, counts)
    return _estate(directory, counts, created=True)


def _observe(runtime: OparelRuntime) -> None:
    """One check of the data on its last day. Weekly purchasing and the marts are only counted."""
    for source in ("erp", "marts"):
        observe_set_source_policy_use_case(source=source, max_level="pulse", runtime=runtime)
    observe_set_policy_use_case(
        graph="finance", object_id="object:finance/main/exchange_rates", level="standard",
        runtime=runtime,
    )
    # New invoices are unpaid by nature, so their amounts say nothing about the last day.
    observe_set_policy_use_case(
        graph="warehouse", object_id="object:warehouse/main/fact_receivables", level="watch",
        runtime=runtime,
    )
    observe_run_use_case(workspace=WORKSPACE, as_of=str(AS_OF), runtime=runtime)


def _count(graph: GraphDocument, *types: str) -> int:
    return sum(1 for node in graph.nodes if node.type in types)


def _write_files(directory: Path) -> None:
    """The scripts and the model as files, so that every command of the docs can read them."""
    files = {f"etl/{name}": content for name, content in scripts().items()}
    files[f"etl/{WORKFLOW}.json"] = json.dumps(lineage_input(), indent=2) + "\n"
    files[f"model/{MODEL}.bim"] = resource(f"{MODEL}.bim")
    files["model/reports.json"] = resource("reports.json")
    for name, content in files.items():
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def _create_databases(folder: Path) -> None:
    folder.mkdir()
    for name in (*_SOURCES, *_LAYERS):
        with closing(sqlite3.connect(folder / f"{name}.sqlite")) as connection:
            connection.executescript(resource(f"schema/{name}.sql"))
    with closing(sqlite3.connect(":memory:")) as connection:
        for name in (*_SOURCES, *_LAYERS):
            connection.execute(f"ATTACH DATABASE ? AS {name}", (str(folder / f"{name}.sqlite"),))
        fill_sources(connection)
        connection.commit()
        for script in scripts().values():
            connection.executescript(script)
        connection.commit()


def _write_connections(directory: Path) -> None:
    """Addresses are absolute, so they are written again when the folder was moved or copied."""
    for name in (*_SOURCES, *_LAYERS):
        config = directory / ".oparel" / "connections" / f"{name}.toml"
        address = quote((directory / "databases" / f"{name}.sqlite").as_posix(), safe="/:")
        content = f'[sqlite]\nurl = "sqlite:///{address}"\ndefault_database = "{name}"\n'
        if not config.is_file() or config.read_text(encoding="utf-8") != content:
            config.parent.mkdir(parents=True, exist_ok=True)
            write_atomic(config, content, prefix=".connection-")


def _read_structure(directory: Path, runtime: OparelRuntime) -> dict[str, GraphDocument]:
    _write_connections(directory)
    graphs = {}
    for name in (*_SOURCES, *_LAYERS):
        configure_source_use_case(
            name, connector="sqlite", config_reference=f"state:connections/{name}.toml",
            namespace="main", enrichment_permissions=("aggregates", "small_domains"),
            runtime=runtime,
        )
        graphs[name] = build_source_graph_use_case(name, name, runtime=runtime).graph
    # Reports are no database. Their fields come from a file.
    graphs["reports"] = import_catalog_use_case(
        "reports", load_catalog_result(directory / "model" / "reports.json"), runtime=runtime,
    ).graph
    return graphs


def _describe(name: str, runtime: OparelRuntime) -> None:
    confirmed: list[dict[str, Any]] = []
    proposed: list[dict[str, Any]] = []
    for target, patch, state in _meanings(name):
        (proposed if state == "draft" else confirmed).append({"target": target, "patch": patch})
    edit_annotations_batch_use_case(
        name, confirmed, reason=_REASON, validate=True, runtime=runtime)

    def propose(graph: GraphDocument) -> GraphDocument:
        for item in proposed:
            graph, _ = edit_annotation(
                graph, item["target"], item["patch"], reason=_REASON,
                provenance=AnnotationProvenance(source="agent"),
            )
        return graph

    runtime.graph_store().update(name, propose)


def _meanings(name: str) -> Iterator[tuple[str, dict[str, Any], str]]:
    for table, entry in tomllib.loads(resource(f"meaning/{name}.toml")).items():
        state = entry.get("state", "validated")
        patch = {"description": entry["text"]}
        patch.update({key: entry[key] for key in ("role", "grain", "synonyms") if key in entry})
        yield f"main.{table}", patch, state
        for column, text in entry.get("columns", {}).items():
            yield (
                f"main.{table}.{column}", {"description": text},
                "draft" if column in entry.get("draft", ()) else state,
            )


def _connect_systems(runtime: OparelRuntime) -> None:
    for graph, joins in _JOINS.items():
        for source, target, confirmed in joins:
            add_relationship_use_case(
                graph, from_reference=source, to_reference=target, reason=_REASON,
                validated=confirmed, origin="human" if confirmed else "agent", runtime=runtime,
            )
    create_workspace_use_case(
        WORKSPACE, description="A synthetic retail company, from shop to report.", runtime=runtime)
    for name, description in _SYSTEMS.items():
        define_workspace_system_use_case(
            WORKSPACE, name, graph_names=(name,), description=description, runtime=runtime)
    for source, target, confirmed, reason in _JOINS_BETWEEN:
        add_workspace_relationship_use_case(
            WORKSPACE, source_reference=source, target_reference=target, reason=reason,
            validated=confirmed, runtime=runtime,
        )


def _trace_scripts(directory: Path, runtime: OparelRuntime) -> None:
    source = directory / "etl" / f"{WORKFLOW}.json"
    build_lineage_use_case(WORKFLOW, source_path=source, runtime=runtime)
    result = run_static_lineage_use_case(
        WORKFLOW, source_path=source, analyzer=PackagedAnalyzer(), runtime=runtime)
    if result.unresolved_definitions:
        raise DemoFailure(
            "demo_create_failed",
            f"No lineage for {', '.join(result.unresolved_definitions)}; "
            "run tools/demo_lineage.py.",
        )
    document = result.document
    names = {item.id: item.name for item in document.definitions}
    for unit in document.write_units:
        if names[unit.definition_id] != _UNREVIEWED:
            document, _ = decide_lineage_item(
                document, unit.id, decision="validate", reason=_REASON)
    runtime.lineage_store().save(document)


def _connect_reports(runtime: OparelRuntime) -> None:
    for draft in (False, True):
        edit_lineage_use_case(
            [
                LineageConnection(
                    source, f"reports.{report}.{column}", via="Report refresh",
                    note=_REPORT_FORMULAS.get(column),
                    transform="expression" if column in _REPORT_FORMULAS else "copy",
                )
                for report, columns in _REPORTS.items()
                if (report in _UNREVIEWED_REPORTS) is draft
                for column, source in columns.items()
            ],
            draft=draft, runtime=runtime,
        )
