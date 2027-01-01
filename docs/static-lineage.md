# Static lineage analysis

Oparel stores write-centred, reviewable lineage for complete SQL definitions. The same application
path accepts workfiles from a coding agent, a configured generation provider, or the optional local
SQLGlot adapter. Every result must satisfy Oparel's source-revision, write-coverage, target-evidence,
and review-state rules before it is persisted.

## Optional SQLGlot installation

SQLGlot is not a dependency of the base package and `import oparel` does not import it. Install the
capability explicitly, in the same spirit as optional local embeddings:

```bash
python -m pip install "git+https://github.com/oparel/oparel-hub.git#subdirectory=packages/lineage-sqlglot"
```

The extra uses the pure-Python SQLGlot package. Oparel constrains it to a tested minor line because
SQLGlot documents that minor releases may contain incompatible changes.

## Analyzer strategies

Build or refresh the canonical lineage document first:

```bash
oparel lineage build sales-etl --source imports/sales-etl.json
```

Run local static analysis only:

```bash
oparel lineage analyze sales-etl \
  --source imports/sales-etl.json \
  --analyzer sqlglot
```

Definitions SQLGlot cannot completely resolve remain visible as failures and stay retryable through
`lineage next`, a later provider run, or `auto`. Static-only mode never invokes a provider.

Run SQLGlot first and send only whole unresolved definitions to a configured provider:

```bash
oparel lineage analyze sales-etl \
  --source imports/sales-etl.json \
  --analyzer auto \
  --provider openrouter \
  --review-passes 1
```

The existing provider-only behavior remains the default for compatibility:

```bash
oparel lineage analyze sales-etl \
  --source imports/sales-etl.json \
  --provider openrouter
```

`auto` does not merge partial AST results with provider guesses. SQLGlot either produces a complete
workfile accepted by Oparel's coverage guard, or the provider receives the complete original
definition. Output reports `sqlglot_applied`, `fallback_definitions`, `provider_requests`, and
`unresolved_definitions` so the selected path is inspectable.

## Other analyzers

`--analyzer` accepts the name of every installed `oparel.lineage_analyzers` plugin. The Hub package
`oparel-connector-sqlfiles` brings `tsql`, which reads complete T-SQL procedures including control
flow, and `oparel-sqlfiles import`, which builds graph and lineage from a folder of exported files.
Results of every analyzer pass the same evidence and coverage checks.

## Column lineage

An analyzer may state the columns of a write, and of the rows a view, a function or a procedure
returns. The SQLGlot adapter does not do this yet; `tsql` does. Each column names its sources, the
lines of its expression, and whether the value is taken over (`copy`) or computed (`expression`):

```json
{"column": "Profit", "transform": "expression", "line_start": 41, "line_end": 43,
 "sources": [{"target": "Sales.InvoiceLines", "column": "LineProfit"}]}
```

| In the analysis | Meaning |
| --- | --- |
| `columns` is missing | Unknown. The trace continues with whole objects |
| `columns` is an empty list | Nothing is filled or returned |
| `column` is `null` | The object as a whole, such as `COUNT(*)`, or a name the analyzer could not place |
| `sources` is empty | A constant, a parameter or a value from the engine |

`columns` is accepted only from static analyzers. A proposal from a provider or a coding agent that
contains it is rejected. Every source must be among the sources of the same write. Documents with
columns, and overlays with removed connections, are stored as `oparel.lineage.v0.6`; all others
stay `v0.5`, which older versions can read.

A trace that starts at a table is the same with and without columns. A trace that starts at a column
follows columns:

```bash
oparel lineage upstream DWH.fact.Sales.Profit --graph DWH --lineage DWH
oparel lineage downstream DWH.staging.Sales.Profit --graph DWH --lineage DWH
```

The name may be short as long as only one object has it: `fact.Sales.Profit`, or `Sales[Profit]` as a
Power BI formula writes it. If several do, the command lists them.

A trace also starts or ends at a measure of a [connected semantic layer](contracts.md#connecting-a-layer-and-syncing-changes).
The layer says which columns a measure uses, so `oparel lineage upstream "Gross Margin %"` leads from the
report through the model and the warehouse to the source. An input that the layer could not place stays a
visible name, and a measure without columns depends on whole tables: on those that its DAX names, as in
`COUNTROWS(Sales)`, otherwise on its own. A field that only the layer computes is a step of its own, `DWH.fact.Sales.[Computed] net_double`.

`oparel lineage columns TABLE` is the other cut: all columns of one table, one step deep, with what each is
made of, by which rule, job and line of code, what uses it, and which columns nobody has explained yet.
A column that no other one feeds, such as a load time, is explained too; in JSON its entry has no `from`.

```bash
oparel lineage columns DWH.fact.Sales                       # what is known and what is open
oparel lineage columns DWH.fact.Sales --format json         # the same for an agent
oparel lineage columns DWH.fact.Sales --format csv > map.csv  # what was stated by hand, to edit
oparel lineage connect --file map.csv                       # confirm it, or save the changes
```

Where a step is known only for the whole table, the hop carries
`granularity_change: "field_to_object"` and the trace warns. Downstream, the trace names every
definition that reads the table without saying which column it uses, because "no further reader"
would otherwise be wrong. `oparel semantic impact` repeats this note.

The origins of a column are the columns its value is built from, including `CASE` conditions and
window clauses. Columns that only select rows, in `WHERE`, `JOIN ... ON` or `GROUP BY`, are not
origins. A change of such a column can still change the result, so check the table trace too.

## Correct lineage by hand

```bash
oparel lineage connect ERP.dbo.Orders DWH.staging.Orders --same-columns --via "Load tool"
oparel lineage connect DWH.staging.Orders.Net DWH.fact.Sales.Amount --note "Set by dynamic SQL."
oparel lineage disconnect DWH.dim.Customer.Name DWH.fact.Sales.Amount --note "Wrongly detected."
oparel lineage connect ERP.dbo.Lines.Qty DWH.fact.Sales.Net --transform expression \
  --note "round(Qty * Price, 2)" --code etl/load.py:237
oparel lineage connect --file mapping.csv --same-columns
oparel lineage edits                          # or: edits DWH.fact.Sales --draft
```

`connect` states that a table, view or column feeds another. `disconnect` takes a connection out of
every trace, whoever found it. They undo each other, so there is no separate command to delete.

- Edits are stored in a manual overlay (`manual`, or another with `--in NAME`), never in the
  analyzed lineage. They stay when the code is analyzed again.
- Between two tables, `--same-columns` connects every column to its namesake. Without it the columns
  stay unknown, and a column trace continues with the whole table. Once columns of a pair are named,
  only those count: a column with a source of its own no longer falls back to that table, while a column
  that nobody explained still does. Downstream, a column that nobody named keeps the warning that the
  table is read as a whole until every column of the other table is explained.
- Taking out two tables covers their columns. Taking out a column leaves the tables connected.
  Connecting the two tables again brings all their columns back, connecting one column only that one.
- Names are checked against all local graphs and lineages. A typo is an error with suggestions.
  `--allow-unknown` accepts a name from outside, such as a file.
- `--transform copy` or `expression` says whether the value is taken over or computed, `--note` how, and
  `--code FILE:LINE` where that is written. Traces and the browser show all three. Connecting the same
  columns again with another note, transform or place updates the connection.
- `--file` reads a CSV with the columns `source` and `target`, optionally `via`, `note`, `transform` and
  `code`. One wrong line means that nothing is saved, and all wrong lines are listed.
- An edit counts as reviewed. An agent uses `--draft`, and a person decides with
  `oparel lineage review`, or confirms the suggestion by connecting it without `--draft`.
- A trace limited with `--lineage` sees the edits only when the overlay is named as well.

The SDK has the same as `oparel.lineage.connect`, `connect_many`, `disconnect`, `edits` and `columns`.
`add-job` and `add-hop` remain for a documented job with its own evidence.

## Dialects and conservative scope

The first adapter slice recognizes `tsql`/`sqlserver`, `postgres`/`postgresql`, `duckdb`, and
`sqlite`. The lineage input's `language` selects the dialect. For a definition labeled only `sql`,
pass an explicit dialect:

```bash
oparel lineage analyze mixed-etl \
  --source imports/mixed-etl.json \
  --analyzer sqlglot \
  --dialect duckdb
```

The adapter currently handles physical reads, direct procedure calls, INSERT, UPDATE, DELETE,
MERGE, TRUNCATE, SELECT INTO, CTE paths, and resolvable local temporary-table paths. SQLGlot-derived
source roles remain `unknown`; Oparel does not turn syntax into unsupported business semantics.

Dynamic SQL (including `sp_executesql`), `CREATE TABLE AS SELECT`, parser failures, unsupported
statements, ambiguous dialects, missing physical source names, and incomplete write coverage are
explicit unresolved outcomes. SQLGlot parsing is treated as syntax evidence rather than proof that
a database engine would execute the statement. The adapter states no columns.

All accepted claims and write units remain `draft`. Analyzer name, adapter/SQLGlot version, dialect,
and evidence source are persisted with the analysis. Status output shows
the analyzer and dialect; human review remains separate.

## SDK

CLI and SDK call the same application use case:

```python
from oparel.sdk import Oparel

oparel = Oparel("/srv/agent/.oparel")
oparel.lineage.build("sales-etl", source="imports/sales-etl.json")

result = oparel.lineage.analyze(
    "sales-etl",
    source="imports/sales-etl.json",
    analyzer="auto",
    provider="openrouter",
)

print(result.sqlglot_applied)
print(result.fallback_definitions)
```

Use `analyzer="sqlglot"` without a provider for a fully local attempt. Use `analyzer="llm"` with a
provider for the previous provider-only path.

## Resolving tables against graphs

`lineage upstream`, `lineage find`, focuses and grounding match lineage references against the
graphs passed with `--graph`. A graph object answers to its stable ID, its label
(`main.orders`) and its catalog-qualified name (`warehouse.main.orders`). Scripts often omit the
default schema (`FROM orders`); such a bare name resolves to the graph object of that name only
when exactly one object in the selected graphs carries it. If the document names catalogs in its
fully qualified references, that object must also lie in one of them, because in a large selection
the only `sales` table can belong to an unrelated system. A document that names no catalog keeps the
match and the trace warns that it rests on the name alone. Otherwise the reference stays
`unresolved; external`, so a guess never joins two different tables.

An unresolved name is shared only as far as it can reach, with the same scopes as the browser
(see the table in [Where data comes from](browser.md#where-data-comes-from)). `#tmp` in two unrelated
documents is two references, so a trace that reaches one stops there, while definitions joined by a
step dependency or a call share theirs. Rejected statements, and statements outside the selected
`--state` values, join nothing. A qualified name such as `warehouse.staging.orders` stays one
reference across documents, but a bare `staging` does not: to chain two documents through a table,
qualify the name or select the graph that holds it.

In a trace, `reference` keeps the spelling from the document and `name` adds the scope (`#tmp · etl`),
which is what text output shows. The `id` is `external:<document>[/<definition>]:<name>`. A name that
exists in several scopes cannot start a trace: `ambiguous_lineage_reference` lists each one with its
id, and passing that id starts the trace there. Lineage search returns one entry per scope.

A saved focus keeps the members it was built with, and its revisions do not change with this rule. A
focus built before these scopes existed can still hold a false upstream until it is rebuilt.

When several objects share a name, only identity the referring document declares itself settles it,
in this order: its own definition of that name; the catalog of the enclosing definition, so
`dbo.DimGeography` inside `AdventureWorksDW.Integration.Load` means that catalog; then catalogs the
document names in its fully qualified references. Each must leave exactly one candidate, and the
trace warns about every reference settled by catalog. Another document's definition with a matching
bare name does not outrank several same-named objects.

Anything still ambiguous fails with `ambiguous_lineage_reference` and its candidates only when a trace
depends on it: when the trace starts there, reaches a definition that reads it, or reaches a candidate
that a write may have targeted. Elsewhere it does not affect the trace, and past `--max-hops` it
is reported as truncation. Selecting many graphs and lineages can still add hops, because each
selected document contributes its own claims; two versions of one pipeline both appear. Pass the
sources of one focus when only that one version should count.

## Privacy and execution boundary

The adapter parses only the definition content already supplied in the canonical local lineage
input. It executes no SQL and opens no database connection. Stored lineage contains hashes,
references, bounded analyzer provenance, and evidence line locations rather than a new copy of the
SQL text. Parser failures persist a stable safe code, not SQL fragments or parser context.
