# Oparel Guide

Oparel is a local, file-first operational graph for data systems. It records structure, business meaning,
relationships, lineage, and aggregate observations in `.oparel/` so engineers and AI agents can navigate
a database or an entire multi-system estate without a central catalog server.

## 1. Quickstart: The Demo

Run one command to generate a synthetic retail company in `./oparel-demo` and open it in the browser:

```bash
uvx oparel demo
```

Without [uv](https://docs.astral.sh/uv/), install from PyPI and run directly:

```bash
pip install oparel
oparel demo
```

No account, database credentials, API key, or network connection is needed after installation. Running
`oparel demo` a second time reopens the same folder with any edits you made.

| Option | Effect |
| --- | --- |
| `--dir DIR` | Create or open the demo in a different directory (refuses non-empty unrelated folders). |
| `--reset` | Rebuild the demo from scratch. |
| `--no-open` | Start the local browser UI and print its URL without opening a browser tab. |
| `--no-ui` | Generate the demo estate and exit without starting the UI server. |
| `--port PORT` | Bind the browser UI to a fixed loopback port. |

### What is inside `oparel-demo/`

Seven systems (64 tables across 6 SQLite databases, 12 executable SQL ETL scripts, 1 semantic model with
9 measures, and aggregate observations):

| System | Tables | Content |
| --- | ---: | --- |
| `shop` | 11 | Customers, products, and orders of an online shop |
| `erp` | 9 | Purchasing and stock using legacy short German table names (`LAG_BST`, `ART_MST`, ...) |
| `finance` | 7 | Invoices, payments, and daily exchange rates |
| `staging` | 15 | Nightly staging copies of the three source systems |
| `warehouse` | 9 | Conformed dimensions and euro facts (`fact_sales`, `fact_returns`, ...) |
| `marts` | 6 | Analytical marts (`sales_monthly`, `customer_value`, ...) |
| `reports` | 7 | Reporting outputs (`sales_overview`, `margin_by_product`, ...) |

### One-minute investigation

Two tables are flagged in red: `warehouse.fact_sales` received 59 rows on November 30 instead of the
usual 78. Follow its upstream lineage to `finance.exchange_rates`: the Swiss franc rate was missing for
three days, so the nightly load silently dropped Swiss orders.

Run the same investigation from the terminal inside `oparel-demo/`:

```bash
oparel status
oparel observe digest --workspace retail --as-of 2026-11-30
oparel lineage downstream finance.exchange_rates --format pretty
oparel lineage upstream reports.sales_overview.net_revenue --format pretty
oparel ask "Which customers still owe us money?"
oparel explore LAG_BST
```

---

## 2. Connect Your Own Database

Oparel ships with built-in read-only connectors for **SQLite**, **SQL Server** (`oparel[sqlserver]`),
and **local files** (`files`). Everything Oparel discovers is stored locally in `.oparel/`.

```bash
pip install oparel
export OPAREL_SQLITE_URL=sqlite:////absolute/path/to/shop.db
oparel source configure shop --connector sqlite
oparel source check shop
oparel source probe shop
oparel source build shop shop
oparel ui shop
```

For SQL Server:

```bash
pip install "oparel[sqlserver]"
export OPAREL_SQLSERVER_URL="mssql://user:password@host:1433/database"
oparel source configure dwh --connector sqlserver
oparel source build dwh dwh
```

- **Read-only by default:** Connectors inspect catalog metadata (tables, columns, keys, declared foreign
  keys). Row profiling and sample rows stay off unless explicitly enabled per source.
- **No secrets in `.oparel/`:** Connection strings are resolved from environment variables or external
  config references, never written into graph files.

### Additional connectors via Oparel Hub

Install optional connectors, SQL lineage extractors, or local embedding backends from
[Oparel Hub](https://github.com/oparel/oparel-hub) (PostgreSQL, MySQL/MariaDB, ClickHouse, Oracle,
DuckDB, MongoDB, Spark/Iceberg, SQL files, SQLGlot lineage, llama.cpp embeddings):

```bash
oparel hub list
oparel hub install connector-postgres --extra binary --yes
oparel connector list
```

Installing a package never activates it implicitly; inspect manifests safely with `oparel connector list`
and `oparel connector check`.

---

## 3. Everyday CLI Workflow

Eight porcelain commands cover day-to-day navigation, refresh, and review. Run `oparel --help-all` or
`oparel <command> --help` for the full plumbing surface.

| Command | Purpose |
| --- | --- |
| `oparel use` | Show, set, or clear the active workspace or graph scope (saved in `.oparel/active.json`). |
| `oparel status` | Unified overview of graphs, objects, annotation coverage, search indexes, and lineages. |
| `oparel ask "<question>"` | Search by technical name or business meaning and compile focused context. |
| `oparel explore [object]` | List objects or inspect one table/view with fields, grain, joins, and lineage. |
| `oparel refresh` | Re-read bound sources incrementally and report added, changed, or removed schema objects. |
| `oparel annotate next` | Show what still needs descriptions, grain, or review, and apply atomic batch edits. |
| `oparel observe` | Collect and inspect aggregate-only freshness, volume, drift, and conservation signals. |
| `oparel ui` | Launch the local browser UI on loopback (`127.0.0.1`). |

### Workspaces

Combine multiple independent source graphs into one workspace so search, lineage, and the browser span
your whole estate:

```bash
oparel workspace list
oparel use --workspace retail
oparel status
```

---

## 4. Browser UI

```bash
oparel ui
```

The local browser UI binds to `127.0.0.1` only and stays **read-only by default**. Pass `--edit` to allow
confirming or editing descriptions, grain, joins, and data-flow connections directly in the UI.

- **Map:** Every system as a card and every table as a cell, colored by connections, documentation state,
  and active alerts. Switch between **Systems**, **Relations**, **Lineage**, and **Semantics**.
- **Table:** 360-degree view of a single table or column — upstream sources (`Built from`), schema, grain,
  meaning, semantic layer bindings, and downstream impact (`Feeds`).
- **Alerts:** Active observation findings (when `--anomaly` / `--observe` sidecars are present) with
  downstream affected tables.
- **Search (`/`):** Instant lookup across table names, columns, and semantic descriptions.

---

## 5. Annotations, Lineage & Observations

### Reviewed Annotations

Agents and engineers can propose table/column descriptions, business roles, grains, and joins as **drafts**
without overwriting human-validated metadata:

```bash
oparel annotate next
oparel annotation show warehouse main.fact_sales
oparel relationship list erp
```

Every annotation tracks provenance (`human` vs. `agent`) and review state (`draft`, `review_required`,
`validated`).

### Lineage (SQL, ETL & dbt)

Trace column- or table-level dependencies across scripts, stored procedures, semantic models, and dbt
manifests:

```bash
oparel lineage import-dbt analytics --manifest target/manifest.json
oparel lineage upstream reports.sales_overview.net_revenue --format pretty
oparel lineage downstream finance.exchange_rates --format pretty
oparel lineage trace warehouse.fact_sales --direction both --max-hops 3 --format pretty
```

For static SQL analysis on your own scripts, install `lineage-sqlglot` or `connector-sqlfiles` from
[Oparel Hub](https://github.com/oparel/oparel-hub), or connect edges manually with `oparel lineage connect`.
See `oparel lineage --help` for all subcommands.

### Observations (`oparel observe`)

`oparel observe` records aggregate-only statistical sketches (row counts, freshness, null rates, measure
conservation across lineage edges) without storing raw business rows. Combine observations with lineage to
locate root causes and downstream impact quickly.

---

## 6. Python SDK

The Python SDK calls the exact same application layer as the CLI and MCP server:

```python
from pathlib import Path
from oparel.sdk import Oparel, open_demo

client = Oparel(Path("./oparel-demo/.oparel"))
print(client.workspace.list())
print(client.graph.list())
hits = client.search.workspace("retail", "net revenue", limit=5)
```

Every failure raises a typed `oparel.errors.OparelError` subclass with machine-readable `code`, `message`,
and `hint`.

---

## 7. Packaging, Offline Installs & Metadata Sync

- **Portable packages (`oparel package --help`):** Export and import verified `.oparel` metadata snapshots
  without credentials, local vector indexes, or source rows.
- **Offline bundles (`oparel hub --help`):** Pre-download wheels and pinned model artifacts on a connected
  machine for air-gapped installation.
- **Metadata sync (`oparel sync --help`):** Experimental one-way publishing of approved metadata from
  distributed installations into a central workspace.

---

## 8. Design Philosophy

**Oparel stores knowledge about an information system. It does not reimplement that system.**

Existing SQL views, stored procedures, transformations, and semantic models remain the single source of
truth. Oparel describes them, connects their evidence and lineage, and stays dependency-light, local-first,
and read-only by default.

Next: [AI Agents & MCP Server](ai-agents.md) · [Project README](../README.md)
