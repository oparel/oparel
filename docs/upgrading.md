# Upgrade notes

## After 0.0.6

`oparel ui` has one page, described in [The browser](browser.md). The previous page, its routes and the
experimental architecture map are gone:

- `--architecture-file` and `--architecture-edit` no longer exist. A landscape file stays untouched on
  disk; Oparel does not read it any more.
- The browser no longer writes zones, scoped metrics, manual lineage or edits of imported semantic
  models, builds no index, changes no search model and previews no agent context. Use
  `oparel workspace zone`, `oparel metric`, `oparel lineage`, `oparel semantic edit`, `oparel index`,
  `oparel retrieval configure` and `oparel context`; their SDK methods are unchanged.
- Stored graphs, lineage, reviews and indexes are read as before.

`oparel lineage upstream`, `downstream` and `trace` answer in three cases differently:

- A short name that only one object, column or measure has is traced. It was an error that named it.
  Several matches are still listed, and commands that write still need the full name.
- Measures of a connected semantic layer are part of the trace, up and down.
- Where a connection by hand names the columns, also as a suggestion, the trace of a column follows them and
  not the connection of the whole tables. For a suggestion it says so in `warnings`.

## From 0.0.3 to 0.0.4

JSON output is unchanged, but some flags and defaults are not.

- `search`, `context build`, `context prefix` and `grounding` take the workspace by name:
  `oparel search enterprise "revenue" --workspace` becomes
  `oparel search "revenue" --workspace enterprise`.
- `graph header`, `graph objects`, `graph slice` and `graph rebuild-index` print text by default;
  pass `--format json` for the previous output.
- `semantic import`, `list`, `show` and `edit` select their output with `--format` instead of
  `--output`; the input format of `semantic import` moved from `--format` to `--source-format`.

Existing retrieval indexes keep working; see their
[embedding input state](contracts.md#embedding-input).

[Documentation index](README.md)
