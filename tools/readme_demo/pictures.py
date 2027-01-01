"""Take the pictures of the README: the real browser over a small synthetic estate."""

from __future__ import annotations

import argparse
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

from oparel.connectors.contracts import (
    CatalogField,
    CatalogObject,
    CatalogRelationship,
    CatalogResult,
)
from oparel.graph.build import build_graph_from_catalog
from oparel.graph.contracts import GraphAnnotation, GraphDocument
from oparel.lineage.manual import add_manual_hop, add_manual_job, create_manual_lineage
from oparel.lineage.review import decide_lineage_item
from oparel.runtime import OparelRuntime
from oparel.ui.backend import OparelUIBackend
from oparel.ui.contracts import UIConfig
from oparel.ui.server import _Server
from oparel.workspaces.core import create_workspace, define_system

WORKSPACE = "demo"
LINEAGE = "demo-etl"

# table: (what it holds, its columns). A column that ends in _id points at the table it names.
SHOP = {
    "sales.orders": ("Orders placed in the shop.", "order_id customer_id order_date status"),
    "sales.order_items": ("Products of an order.", "order_id product_id quantity unit_price"),
    "sales.returns": ("Products a customer sent back.", "return_id order_id product_id quantity"),
    "sales.customers": ("People and companies that buy.", "customer_id country_id name segment"),
    "sales.countries": ("Countries the shop delivers to.", "country_id name currency"),
    "catalog.products": ("Products on sale.", "product_id category_id name list_price"),
    "catalog.categories": ("Groups of products.", "category_id name"),
    "catalog.suppliers": ("Companies that deliver products.", "supplier_id country_id name"),
}
FINANCE = {
    "ledger.payments": ("Payments received.", "payment_id invoice_id paid_on amount"),
    "ledger.invoices": ("Invoices sent to customers.", "invoice_id issued_on amount currency"),
    "ledger.refunds": ("Money paid back.", "refund_id invoice_id refunded_on amount"),
    "rates.exchange_rates": ("Daily rates to the euro.", "currency rate_date rate"),
}
WAREHOUSE = {
    "staging.stg_orders": ("Orders as delivered by the shop.", "order_id customer_id order_date"),
    "staging.stg_order_items": ("Order lines as delivered.", "order_id product_id quantity"),
    "staging.stg_customers": ("Customers as delivered.", "customer_id country name"),
    "staging.stg_products": ("Products as delivered.", "product_id category name"),
    "staging.stg_payments": ("Payments as delivered.", "payment_id order_id paid_on amount"),
    "core.dim_customer": ("Customers with their country.", "customer_id country name segment"),
    "core.dim_product": ("Products with their category.", "product_id category name"),
    "core.dim_date": ("One row per calendar day.", "date_id month quarter year"),
    "core.fact_sales": (
        "Sales by order line, in euro.",
        "sale_id customer_id product_id date_id quantity net_revenue",
    ),
    "core.fact_payments": ("Payments by day and order.", "payment_id order_id date_id amount"),
    "mart.sales_monthly": ("Revenue by month and country.", "month country revenue orders"),
    "mart.open_invoices": ("What customers still owe.", "customer_id amount days_open"),
}
REPORTS = {
    "report.sales_overview": ("Monthly revenue for management.", "month country revenue"),
    "report.receivables": ("Open invoices by customer.", "customer amount days_open"),
}
SYSTEMS = {"shop": SHOP, "finance": FINANCE, "warehouse": WAREHOUSE, "reports": REPORTS}
# job: (what it writes, what it reads, confirmed)
JOBS = {
    "load_orders": ("warehouse.staging.stg_orders", ("shop.sales.orders",), True),
    "load_items": ("warehouse.staging.stg_order_items", ("shop.sales.order_items",), True),
    "load_customers": (
        "warehouse.staging.stg_customers", ("shop.sales.customers", "shop.sales.countries"), True,
    ),
    "load_products": (
        "warehouse.staging.stg_products",
        ("shop.catalog.products", "shop.catalog.categories"), True,
    ),
    "load_payments": (
        "warehouse.staging.stg_payments",
        ("finance.ledger.payments", "finance.ledger.invoices"), True,
    ),
    "build_customers": (
        "warehouse.core.dim_customer", ("warehouse.staging.stg_customers",), True,
    ),
    "build_products": ("warehouse.core.dim_product", ("warehouse.staging.stg_products",), True),
    "build_sales": (
        "warehouse.core.fact_sales",
        ("warehouse.staging.stg_orders", "warehouse.staging.stg_order_items",
         "finance.rates.exchange_rates"), True,
    ),
    "build_payments": ("warehouse.core.fact_payments", ("warehouse.staging.stg_payments",), True),
    "build_month": (
        "warehouse.mart.sales_monthly",
        ("warehouse.core.fact_sales", "warehouse.core.dim_customer", "warehouse.core.dim_date"),
        True,
    ),
    "build_open": (
        "warehouse.mart.open_invoices",
        ("warehouse.core.fact_payments", "warehouse.core.dim_customer"), False,
    ),
    "publish_sales": (
        "reports.report.sales_overview", ("warehouse.mart.sales_monthly",), True,
    ),
    "publish_open": ("reports.report.receivables", ("warehouse.mart.open_invoices",), False),
}
MEANINGS = {
    "sale_id": "Number of the order line.", "customer_id": "The customer who placed the order.",
    "product_id": "The product that was sold.", "date_id": "Day of the order.",
    "quantity": "Pieces sold.",
}
DRAFTS = {"net_revenue": "Revenue in euro after discounts, without tax."}


def build_graph(name: str, tables: dict[str, tuple[str, str]]) -> GraphDocument:
    owners: dict[str, str] = {}
    for table, (_, columns) in tables.items():
        first = columns.split()[0]
        if table.split(".")[0] != "staging" and first.endswith("_id"):
            owners.setdefault(first, table)
    objects, relationships = [], []
    for table, (_, columns) in tables.items():
        schema, short = table.split(".")
        names = columns.split()
        key = (names[0],) if owners.get(names[0]) == table else ()
        objects.append(CatalogObject(schema, short, "table", tuple(
            CatalogField(
                column, position, _type_of(column), False, is_primary_key=column in key,
            )
            for position, column in enumerate(names, start=1)
        ), primary_key=key))
        for column in names:
            owner = owners.get(column)
            if owner and owner != table and schema != "staging":
                relationships.append(CatalogRelationship(
                    f"{short}_{column}", schema, short, (column,), *owner.split("."), (column,),
                ))
    graph = build_graph_from_catalog(name, CatalogResult(
        connector="demo", source_type="database", catalog=name, dialect="ansi",
        objects=tuple(objects), relationships=tuple(relationships),
    ))
    sales = next((node.id for node in graph.nodes if node.label == "core.fact_sales"), None)

    def annotate(node):
        if node.type == "table":
            meaning = GraphAnnotation(tables[node.label][0], state="validated")
            return replace(node, annotation=meaning)
        if sales is None or node.metadata.get("object_id") != sales:
            return node
        if node.label in DRAFTS:
            return replace(node, annotation=GraphAnnotation(DRAFTS[node.label], state="draft"))
        return replace(node, annotation=GraphAnnotation(MEANINGS[node.label], state="validated"))

    return replace(graph, nodes=tuple(annotate(node) for node in graph.nodes))


def _type_of(column: str) -> str:
    if column.endswith("_id") or column in {"quantity", "orders", "days_open", "year"}:
        return "integer"
    if column.endswith(("_date", "_on")):
        return "date"
    money = {"amount", "revenue", "net_revenue", "rate", "unit_price", "list_price"}
    return "decimal(18,2)" if column in money else "varchar"


def prepare_demo(runtime: OparelRuntime) -> None:
    """Write the estate with Oparel's own builders; no database and no model is involved."""
    graphs = {name: build_graph(name, tables) for name, tables in SYSTEMS.items()}
    workspace = create_workspace(WORKSPACE)
    for name, graph in graphs.items():
        runtime.graph_store().save(graph)
        workspace = define_system(workspace, name, graph_names=(name,), graphs=graphs)
    runtime.workspace_store().save(workspace)
    lineage = create_manual_lineage(LINEAGE)
    for job_name, (target, sources, confirmed) in JOBS.items():
        lineage, job = add_manual_job(
            lineage, kind="procedure", name=job_name, qualified_name=f"etl.{job_name}",
            language="sql", source_reference="synthetic-demo", description="Synthetic example.",
        )
        for source in sources:
            lineage, unit = add_manual_hop(
                lineage, job_reference=job.id, source=source, target=target, operation="insert",
                role="business_data", evidence_reference="synthetic-demo",
                reason="Synthetic example, not taken from a real system.",
            )
            if confirmed:
                lineage, _ = decide_lineage_item(
                    lineage, unit.id, decision="validate", reason="Synthetic example.",
                )
    runtime.lineage_store().save(lineage)


@contextmanager
def serve(runtime: OparelRuntime) -> Iterator[str]:
    backend = OparelUIBackend(
        UIConfig(workspace=WORKSPACE, lineages=(LINEAGE,), editable=True), runtime=runtime,
    )
    server = _Server(("127.0.0.1", 0), backend, "demo-token")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def table_page(backend: OparelUIBackend, label: str) -> str:
    objects = backend.bootstrap()["objects"]
    identifier = next(str(item["id"]) for item in objects if item["label"] == label)
    return f"/table/{quote(identifier, safe='')}"


def take(url: str, pages: dict[str, str], output: Path, chromium: Path | None) -> None:
    # Optional tooling belongs to this script, not to Oparel's runtime.
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chromium)
        context = browser.new_context(
            viewport={"width": 1280, "height": 720}, device_scale_factor=2, color_scheme="light",
            reduced_motion="reduce",
        )
        errors: list[str] = []
        for name, address in pages.items():
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"{url}#{address}", wait_until="networkidle")
            page.wait_for_timeout(1500)
            page.screenshot(path=str(output / name))
            page.close()
        browser.close()
        if errors:
            raise RuntimeError("Browser errors: " + "; ".join(errors))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--chromium", type=Path, help="Use this browser instead of Playwright's.")
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="oparel-readme-demo-") as temporary:
        runtime = OparelRuntime.local(Path(temporary) / ".oparel")
        prepare_demo(runtime)
        backend = OparelUIBackend(
            UIConfig(workspace=WORKSPACE, lineages=(LINEAGE,)), runtime=runtime,
        )
        pages = {
            "semantic-space.png": "/map",
            "report-lineage.png": table_page(backend, "report.sales_overview"),
            "oparel-field-annotation-inspector.png":
                f"{table_page(backend, 'core.fact_sales')}/details",
        }
        if args.prepare_only:
            print("Synthetic estate validated.")
            return
        args.output.mkdir(parents=True, exist_ok=True)
        with serve(runtime) as url:
            take(url, pages, args.output, args.chromium)
        for name in pages:
            print(f"{name}: {(args.output / name).stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
