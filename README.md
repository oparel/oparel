# Oparel

**One graph. From a single database to your entire data estate.**

An open-source, file-first operational graph for data engineers and AI agents.

```bash
uvx oparel demo
```

One command starts a complete demo: a synthetic retail data warehouse with metadata, annotations,
relationships and lineage. It opens in your browser. No account, no configuration, no API key.

![Tables of a shop, an ERP and a finance system on their way through staging and warehouse into the reports](https://raw.githubusercontent.com/oparel/oparel/main/docs/assets/semantic-space.png)

[![PyPI](https://img.shields.io/pypi/v/oparel)](https://pypi.org/project/oparel/)
[![Python](https://img.shields.io/pypi/pyversions/oparel)](https://pypi.org/project/oparel/)
[![CI](https://github.com/oparel/oparel/actions/workflows/ci.yml/badge.svg)](https://github.com/oparel/oparel/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[Website](https://oparel.dev) ·
[Guide](docs/guide.md) ·
[For AI agents](docs/ai-agents.md) ·
[Your own database](#your-own-database)

## One minute in the demo

Two tables are marked red. On November 30, `fact_sales` received 59 rows instead of the usual 78.
Why?

Click `fact_sales` and follow it to the left: one of its sources, `exchange_rates`, is red too. The rate
for the Swiss franc is missing, so the nightly load left out every order from Switzerland. To the
right are the reports that show too little revenue because of it.

The command line reads the same graph. In a second terminal:

```bash
cd oparel-demo
uvx oparel lineage downstream finance.exchange_rates --format pretty
uvx oparel lineage upstream reports.sales_overview.net_revenue --format pretty
uvx oparel ask "Which customers still owe us money?"
```

The demo is a normal folder: six SQLite databases, twelve SQL scripts, a semantic model and the graph
in `.oparel/`. The [user guide](docs/guide.md#1-quickstart-the-demo) describes what is in it and what else to try.

Without [uv](https://docs.astral.sh/uv/): `pip install oparel`, then `oparel demo`.

## Your own database

```bash
pip install oparel
export OPAREL_SQLITE_URL=sqlite:////absolute/path/to/shop.db
oparel source configure shop --connector sqlite
oparel source build shop shop
oparel ui shop
```

Oparel reads the structure: tables, columns, keys and declared relationships. Profiles and sample rows
are off until you allow them for a source. Everything it learns is stored in `.oparel/` in your project.

SQL Server works the same way with `oparel[sqlserver]`, `--connector sqlserver` and `OPAREL_SQLSERVER_URL`. [Oparel Hub](https://github.com/oparel/oparel-hub)
has connectors for more databases, file formats and semantic layers.

## The Oparel Graph

**A compact, composable file format for knowledge about
data systems.**

Each source can have its own independent graph. Combine
these subgraphs into larger workspaces, from a single
database to a distributed enterprise data landscape.

```text
Oparel Workspace
│
├── ERP Graph
├── CRM Graph
├── Data Warehouse Graph
└── Business Intelligence Graph
```

Together, they provide a reusable, navigable map of
your information systems.

| Knowledge | Question |
|---|---|
| Structure | What exists? |
| Semantics | What does it mean? |
| Relationships | How is it connected? |
| Lineage | Where does it come from? |
| Evolution | What has changed? |
| Anomalies | What looks unusual? |
| Evidence | How do we know? |

Store locally. Combine graphs. Refresh incrementally.
Retrieve only what you need.

No dedicated graph database or central server required.

## Keep your graph up to date

Run Oparel on demand or schedule it overnight alongside
your existing ETL pipelines.

- Discover new tables and columns.
- Detect schema changes.
- Refresh metadata incrementally.
- Annotate newly discovered objects.
- Monitor statistical deviations with `oparel observe`.

Preserve existing knowledge and review what changed
since the last run.

**Your data systems evolve. Your graph evolves with them.**

## Explore your data landscape

```bash
oparel ui
```

[The browser](docs/guide.md#4-browser-ui) opens on a map of your systems. Zoom in or search, and follow a table to
its sources, its meaning and its open questions.

### Data Engineering

- Explore undocumented databases and data warehouses.
- Trace SQL and table-level lineage.
- Understand ETL pipelines and stored procedure dependencies.
- Discover relationships across source systems.
- Perform impact analysis before changing a schema.
- Investigate unexpected changes in data quality.

### Data Governance

- Build a lightweight, searchable data catalog.
- Connect business terminology to physical data.
- Review semantic annotations and supporting evidence.
- Document competing metric definitions across systems.
- Trace business measures back to their original sources.
- Integrate knowledge from existing semantic layers.

### AI Agents

- Give coding agents persistent database context.
- Search metadata by technical name or business meaning.
- Retrieve relevant subgraphs within explicit token budgets.
- Identify what changed since the last refresh.
- Generate and review semantic annotations.
- Extend discovery through custom connectors.

## Follow a metric back to its source

*Where does the revenue figure in this report come from?*

![The revenue column of a report, traced back to quantity, price, discount and exchange rate](https://raw.githubusercontent.com/oparel/oparel/main/docs/assets/report-lineage.png)

Follow a measure through semantic models, SQL transformations,
ETL processes and stored procedures to its physical source
tables.

Inspect the evidence behind each connection and identify
gaps in existing knowledge.

Workflow dependencies and actual data flow remain distinct.

## Let agents build knowledge you can review

Oparel helps agents progressively enrich technical metadata
with descriptions, synonyms, business definitions and
relationship proposals.

![The columns of a table with their meaning; grey text is not confirmed yet](https://raw.githubusercontent.com/oparel/oparel/main/docs/assets/oparel-field-annotation-inspector.png)

Annotations can be generated automatically, reviewed by
humans and reused across projects, sessions and models.

Start with an undocumented database. Build institutional
knowledge over time.

## Investigate what changed overnight

*Why did net revenue decline in Germany yesterday?*

`oparel observe` adds aggregate-only historical observations
to your existing graphs: coverage, freshness, distribution
drift and measure conservation, without storing raw rows.

Combine these signals with metadata, relationships
and lineage to investigate unexpected changes and identify
potentially affected downstream reports.

Observed deviations provide starting points for investigation.
Root causes require supporting evidence.

## Built for coding agents

Use Oparel with Claude Code, Codex, Cursor or your own
agent harness through the CLI and Python SDK.

```bash
oparel agent setup codex
oparel ask "Where does net revenue come from?"
oparel context warehouse "net revenue by country"
```

Built-in lexical search, optional local embeddings and
graph traversal help agents retrieve focused context
from large information systems.

Ask questions like:

- Which tables contain customer information?
- How is net revenue defined across different systems?
- Which reports depend on this stored procedure?
- What changed overnight?
- Which upstream dependencies could explain this anomaly?

Agents can progressively discover, annotate and reuse
knowledge across sessions, projects and models.

Oparel provides the context. Your agent performs the analysis.

## From local to multi-cloud

Start with a single SQLite database or SQL Server warehouse.

Extend discovery to additional databases, cloud platforms,
semantic layers and orchestration systems through connectors
and importers.

Independent installations can publish approved metadata
to a central workspace, enabling distributed knowledge
management across on-premises, hybrid and multi-cloud
environments.

Source graphs remain independently maintainable.

Metadata synchronization is experimental and transfers
approved metadata without copying underlying business data.

## Extend Oparel

Every information system has its own conventions,
legacy applications and internal frameworks.

Agents and developers can implement additional connectors
and importers against Oparel's existing contracts.

Review, test and activate extensions as needed.

The graph grows with your information infrastructure.

## Design philosophy

**Oparel stores knowledge about an information system.
It does not reimplement that system.**

Existing SQL transformations, business rules, calculations
and semantic models remain authoritative.

Oparel describes and connects them into a reusable
representation that humans and agents can navigate.

- Local-first
- File-based and composable
- Incrementally maintainable
- Evidence-backed
- Model-independent
- Extensible through open contracts
- No mandatory third-party runtime dependencies in the core

## Ecosystem

| Project | Purpose |
|---|---|
| [Oparel](https://github.com/oparel/oparel) | Graph, metadata discovery, semantics, lineage and retrieval |
| [Oparel Hub](https://github.com/oparel/oparel-hub) | Connectors, importers and extensions |

Individual components have different maturity levels
and can be adopted independently where supported.

## Documentation

- [User guide](docs/guide.md) — demo walkthrough, connecting your own databases, everyday CLI commands, browser UI, lineage, observations, Hub extensions, and Python SDK
- [AI agents & MCP](docs/ai-agents.md) — `oparel mcp serve`, the 13 MCP tools, token budgets, client configs, and built-in discovery skill
- Run `oparel --help-all` or `oparel <command> --help` for the full command reference.

## License

Oparel is free and open source under the MIT License.

**Pre-alpha** · [Security](SECURITY.md) · [License](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
