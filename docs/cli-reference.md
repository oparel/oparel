# Oparel CLI Reference

Command reference for the CLI shipped in this source tree. Regenerate with `python tools/generate_cli_reference.py`.

Syntax, choices, defaults, required flags, and mutually exclusive groups are generated from the CLI parser. The command notes describe behavior; the linked contracts define structured inputs and outputs. Resource names in examples must be replaced with resources in your environment.

**Coverage:** 231 executable commands in 42 groups.

## Reading this reference

- Uppercase names and `<placeholders>` denote values supplied by the caller. Examples assume the named local resources exist.
- Syntax uses brackets for optional arguments, braces for allowed alternatives, and `...` for variable-length input.
- “Not set” is the parser default `None`; a use case or provider profile may resolve an effective value later.
- `--format` is command-specific, not a global flag. Its default is listed for each command.
- Run `oparel GROUP COMMAND --help` for the help of the installed version. `oparel --version` and `oparel version` both report its version.
- The CLI uses local project state under `.oparel`. There is no global `--state-dir` option in this parser; the SDK accepts an explicit runtime/state root.

## Resource and execution model

A connector observes a source. A logical source names its configuration and policy. A graph stores technical objects and semantic claims. A workspace organizes multiple graphs. A focus is a saved upstream selection. Provider tasks propose knowledge; review changes its accepted state.

Search/context/grounding return metadata, not analytical query results. The harness executes analysis. Raw samples and profiles are separate observations; requesting them can read source data and produce ephemeral output. Review proposals and dependency claims independently.

Repeated values of a workspace scope facet form a union; different facets narrow the result. Graphs, systems, areas, schemas, and zones have explicit ownership rules. Read-only inspection can still build a local cache on supported paths.

## Exit status and errors

The main dispatcher returns 2 for recognized domain errors. With --format text it writes `error [code]: message` and, when known, `hint: ...` to stderr; with --format json it writes one `{"error": {...}}` object to stderr (code, message, retryable, optional hint and details) and leaves stdout empty. Retryable errors name the rejected parameter and the accepted values or a corrected `suggestion` in details. Argument parsing errors also normally use status 2. Successful operations normally return 0. Some operations use 1 for an incomplete/unknown outcome (for example context expansion omissions or unknown context impact). Inspect structured status and omissions, not only the exit code. This is not an exhaustive external-driver failure catalog.

## Human reading mode

Read commands with a human layout accept --format pretty: workspace show, graph header/objects/slice, lineage upstream/trace/downstream/batch, focus show, search, context build and annotation coverage. It draws titled sections, aligned tables and lineage trees from the same payload as the other formats, uses colour only on a terminal and never with NO_COLOR, falls back to ASCII on consoles that cannot encode box-drawing symbols, and follows the terminal width (COLUMNS overrides it). OPAREL_FORMAT=pretty makes it the default where a command would otherwise print text; JSON defaults and --format text stay unchanged. Errors print as a short block with the hint, suggestion and accepted values on stderr.

## Command index

[Structured results and errors](#structured-results-and-errors) · [Python SDK](#python-sdk) · [Contracts](contracts.md)

| Group | Commands | Purpose |
| --- | ---: | --- |
| [version](#version) | 1 | Identify the installed package when reporting an issue or reproducing a run. |
| [use](#use) | 1 | Show, set, or clear the default workspace or graph for everyday commands. |
| [status](#status) | 1 | Show a single-command overview of active scope, graphs, annotations, and lineage. |
| [ask](#ask) | 1 | Search, compile bounded context, and optionally trace lineage in one command. |
| [explore](#explore) | 1 | List objects or inspect one table/view with fields, joins, and lineage. |
| [refresh](#refresh) | 1 | Refresh one or all bound source graphs and report schema changes. |
| [annotate](#annotate) | 3 | Check coverage, inspect next tasks, or apply atomic batch edits on the active scope. |
| [package](#package) | 5 | Plan, pack, inspect, verify, and unpack portable metadata snapshots. |
| [bundle](#bundle) | 4 | Build an install bundle of Oparel and chosen hub packages for a computer without internet. |
| [sync](#sync) | 15 | Publish approved graph metadata from a site and take it over into a central state. |
| [demo](#demo) | 1 | Create a deterministic local source for learning and regression exercises. |
| [workspace](#workspace) | 12 | Organize independent source graphs into systems, areas, schema scopes, and overlapping object zones. |
| [source](#source) | 9 | Name a connection profile once and use it for discovery, graph creation, enrichment, and grounding. |
| [connector](#connector) | 7 | Call a connector directly, inspect its availability, or scaffold a new adapter. |
| [hub](#hub) | 5 | Discover, inspect, suggest, and explicitly install Oparel Hub extensions. |
| [knowledge](#knowledge) | 4 | Attach scoped business documentation for annotation tasks. |
| [provider](#provider) | 5 | Configure an optional structured-generation endpoint or create an adapter candidate. |
| [model](#model) | 2 | Manage optional local embedding and reranker model artifacts. |
| [index](#index) | 2 | Prepare and inspect rebuildable local retrieval indexes for a graph or workspace. |
| [graph](#graph) | 10 | Build, refresh, annotate, and inspect the technical and semantic snapshot of a source. |
| [observe](#observe) | 10 | Track coverage, freshness, distribution drift, and measure conservation without storing raw rows. |
| [ui](#ui) | 1 | Explore graph/workspace structure, lineage, and reviewable knowledge. |
| [mcp](#mcp) | 1 | Serve Oparel's metadata, retrieval, grounding, and lineage tools over MCP. |
| [lineage](#lineage) | 22 | Describe data dependencies, analyze definitions, trace upstream origins, and record observed executions. |
| [semantic](#semantic) | 20 | Import and inspect external semantic definitions and their bindings to graph objects. |
| [entity](#entity) | 6 | Inspect and review evidence that different representations may denote the same entity. |
| [discovery](#discovery) | 9 | Run a bounded hypothesis, observation, and decision protocol for joins, entities, and mappings. |
| [agent](#agent) | 1 | Install the supplied agent-facing resources into a supported target. |
| [topology](#topology) | 3 | Declare derived logical objects and their physical references. |
| [family](#family) | 10 | Group compatible physical objects under an explicitly reviewed logical family. |
| [binding](#binding) | 5 | Resolve caller selections to declared physical or family members. |
| [concept](#concept) | 4 | Describe semantic concepts, representations, and declared hierarchies. |
| [metric](#metric) | 7 | Describe existing measures per workspace, system, or zone with aggregation guardrails. |
| [logical-join](#logical-join) | 4 | Find and review discovered joins involving logical endpoints. |
| [reference-mapping](#reference-mapping) | 5 | Record and retrieve evidence about caller-owned field correspondences. |
| [focus](#focus) | 3 | Persist an upstream selection starting at one exact reference. |
| [search](#search) | 1 | Find graph anchors by technical names and business meaning. |
| [context](#context) | 7 | Build a bounded context packet, prepare a stable prefix, compare packets, or expand pinned metadata. |
| [grounding](#grounding) | 1 | Combine a context packet with source identity, dialects, and selected lineage information. |
| [annotation](#annotation) | 12 | Plan knowledge work, hand a task to the harness, apply a proposal, and review its meaning. |
| [relationship](#relationship) | 6 | Propose, probe, discover, and review physical field relationships. |
| [retrieval](#retrieval) | 3 | Select embedding and reranker models independently across local and HTTP providers. |

## version

**Version.** Identify the installed package when reporting an issue or reproducing a run.

Prints the package version. No graph or provider operation.

Example:

```bash
oparel version
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel version`](#oparel-version) | Print the installed Oparel version. |

### oparel version

Print the installed Oparel version.

**Syntax**

```text
oparel version [-h]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |

**Result:** Version text; no JSON document.

CLI entry point and delegated output renderers: [src/oparel/cli/__init__.py](../src/oparel/cli/__init__.py).

## use

**Active scope (Porcelain).** Show, set, or clear the default workspace or graph for everyday commands.

Saves the chosen workspace or graph in `.oparel/active.json`. Overridden by `--workspace`/`--graph` flags or `OPAREL_WORKSPACE`/`OPAREL_GRAPH`.

Example:

```bash
oparel use retail-dwh
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel use`](#oparel-use) | Show, set, or clear the active workspace or graph scope. |

### oparel use

Show, set, or clear the active workspace or graph scope.

**Syntax**

```text
oparel use [-h] [--workspace WORKSPACE] [--graph GRAPH] [--clear] [--format {text,json}]
                  [target]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `target` | text | optional; optional positional | not set | Workspace or graph name to activate. |
| `--workspace` | text | optional | not set | Explicitly activate a workspace by name. |
| `--graph` | text | optional | not set | Explicitly activate a graph by name. |
| `--clear` | flag | optional | `False` | Clear the saved active scope. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Current or newly saved active workspace/graph scope and its resolution source (flag, env, active.json, or auto).

CLI entry point and delegated output renderers: [src/oparel/cli/porcelain.py](../src/oparel/cli/porcelain.py).

## status

**Workspace status (Porcelain).** Show a single-command overview of active scope, graphs, annotations, and lineage.

Read-only summary combining workspace, graph inventory, annotation coverage, lineage counts, and suggested next commands. Vector readiness follows `index status` for the searchable scope, including model and freshness checks.

Example:

```bash
oparel status
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel status`](#oparel-status) | Show a unified overview of active scope, graphs, annotations, and lineage. |

### oparel status

Show a unified overview of active scope, graphs, annotations, and lineage.

**Syntax**

```text
oparel status [-h] [--workspace WORKSPACE] [--graph GRAPH] [--verbose] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--workspace` | text | optional | not set | Override the active workspace for this command. |
| `--graph` | text | optional | not set | Override the active graph for this command. |
| `--verbose` | flag | optional | `False` | List every individual graph instead of grouping workspace graphs by system. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Unified inventory of active scope, graphs, annotation coverage percentages, lineages, semantic imports, and suggested next commands.

CLI entry point and delegated output renderers: [src/oparel/cli/porcelain.py](../src/oparel/cli/porcelain.py).

## ask

**Unified ask (Porcelain).** Search, compile bounded context, and optionally trace lineage in one command.

Runs search and context compilation against the active workspace or graph, with optional `--trace` lineage for up to three hits. Auto tries vector search only after zero lexical hits and a successful index check. Text scores are relative to the top hit. Warnings explain skipped or failed fallbacks.

Example:

```bash
oparel ask "daily revenue" --trace
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel ask`](#oparel-ask) | Search, compile context, and optionally trace lineage in one command. |

### oparel ask

Search, compile context, and optionally trace lineage in one command.

**Syntax**

```text
oparel ask [-h] [--workspace WORKSPACE] [--graph GRAPH] [--system SYSTEMS] [--limit LIMIT]
                  [--mode {auto,lexical,bm25,vector,hybrid}] [--model MODEL_PATH] [--trace]
                  [--format {text,json}]
                  query
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `query` | text | required | not set | Analytical question or keywords to search for. |
| `--workspace` | text | optional | not set | Override the active workspace for this command. |
| `--graph` | text | optional | not set | Override the active graph for this command. |
| `--system` | text | optional; repeatable | not set | Restrict search/context to one or more workspace systems (repeatable). |
| `--limit` | int | optional | `8` | Maximum ranked objects (1–100). |
| `--mode` | text; `auto`, `lexical`, `bm25`, `vector`, `hybrid` | optional | `auto` | Retrieval mode (default: auto — fast lexical with automatic vector fallback). |
| `--model` | Path | optional | not set | Optional explicit local GGUF embedding model path for vector/hybrid search. |
| `--trace` | flag | optional | `False` | Trace the first three hits. JSON includes all returned origins and impacts. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Ranked matching objects, compiled join relationships, and optional upstream/downstream lineage traces for the active scope. Optional warnings include fallback and trace details.

CLI entry point and delegated output renderers: [src/oparel/cli/porcelain.py](../src/oparel/cli/porcelain.py).

## explore

**Object explorer (Porcelain).** List objects or inspect one table/view with fields, joins, and lineage.

Without a target, lists objects in the active scope. With a target, prints metadata, columns, relationships, and upstream/downstream lineage together.

Example:

```bash
oparel explore gold.daily_revenue
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel explore`](#oparel-explore) | List objects or inspect one table/view with fields, joins, and lineage. |

### oparel explore

List objects or inspect one table/view with fields, joins, and lineage.

**Syntax**

```text
oparel explore [-h] [--workspace WORKSPACE] [--graph GRAPH] [--system SYSTEMS]
                      [--namespace NAMESPACE] [--limit LIMIT] [--format {text,json}]
                      [target]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `target` | text | optional; optional positional | not set | Optional object label (schema.table), graph:schema.table, or node ID. |
| `--workspace` | text | optional | not set | Override the active workspace for this command. |
| `--graph` | text | optional | not set | Override the active graph for this command. |
| `--system` | text | optional; repeatable | not set | Filter to one or more workspace systems (repeatable; requires workspace scope). |
| `--namespace, --schema` | text | optional | not set | Filter by schema. |
| `--limit` | int | optional | `40` | Maximum objects to list. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Object listing for the active scope, or full metadata, fields, relations, and upstream/downstream lineage for one selected object.

CLI entry point and delegated output renderers: [src/oparel/cli/porcelain.py](../src/oparel/cli/porcelain.py).

## refresh

**Source refresh (Porcelain).** Refresh one or all bound source graphs and report schema changes.

Runs source refresh across bound graphs and optionally rebuilds selective graph indexes with `--rebuild-index`.

Example:

```bash
oparel refresh --rebuild-index
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel refresh`](#oparel-refresh) | Refresh one or all bound source graphs and report schema changes. |

### oparel refresh

Refresh one or all bound source graphs and report schema changes.

**Syntax**

```text
oparel refresh [-h] [--rebuild-index] [--format {text,json}] [source]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `source` | text | optional; optional positional | not set | Optional logical source name; omit to refresh all bound sources. |
| `--rebuild-index` | flag | optional | `False` | Rebuild selective graph indexes after refreshing. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Per-graph counts of added, removed, and changed objects after refreshing bound sources, plus index rebuild status.

CLI entry point and delegated output renderers: [src/oparel/cli/porcelain.py](../src/oparel/cli/porcelain.py).

## annotate

**Annotation workflow (Porcelain).** Check coverage, inspect next tasks, or apply atomic batch edits on the active scope.

Active-scope wrapper around annotation coverage, planning, and atomic batch editing without repeating workspace or graph arguments.

Example:

```bash
oparel annotate status
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel annotate status`](#oparel-annotate-status) | Show annotation coverage for the active scope. |
 | [`oparel annotate next`](#oparel-annotate-next) | List next pending annotation tasks for the active scope. |
 | [`oparel annotate batch`](#oparel-annotate-batch) | Atomically edit (and optionally validate) annotations on the active graph. |

### oparel annotate status

Show annotation coverage for the active scope.

**Syntax**

```text
oparel annotate status [-h] [--workspace WORKSPACE] [--graph GRAPH] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--workspace` | text | optional | not set | Override the active workspace for this command. |
| `--graph` | text | optional | not set | Override the active graph for this command. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Annotation coverage summary, pending annotation tasks, or atomic batch edit result for the active scope.

CLI entry point and delegated output renderers: [src/oparel/cli/porcelain.py](../src/oparel/cli/porcelain.py).

### oparel annotate next

List next pending annotation tasks for the active scope.

**Syntax**

```text
oparel annotate next [-h] [--workspace WORKSPACE] [--graph GRAPH] [--object OBJECT_REF]
                            [--limit LIMIT] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--workspace` | text | optional | not set | Override the active workspace for this command. |
| `--graph` | text | optional | not set | Override the active graph for this command. |
| `--object` | text | optional | not set | Filter tasks to one object. |
| `--limit` | int | optional | `10` | Maximum tasks to show. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Annotation coverage summary, pending annotation tasks, or atomic batch edit result for the active scope.

CLI entry point and delegated output renderers: [src/oparel/cli/porcelain.py](../src/oparel/cli/porcelain.py).

### oparel annotate batch

Atomically edit (and optionally validate) annotations on the active graph.

**Syntax**

```text
oparel annotate batch [-h] [--graph GRAPH] --input INPUT --reason REASON [--validate]
                             [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--graph` | text | optional | not set | Target graph (defaults to active graph). |
| `--input` | text | required | not set | JSON file or '-' for stdin: list of {target, patch} items or {items: [...]}. |
| `--reason` | text | required | not set | Audit reason recorded on every edit. |
| `--validate` | flag | optional | `False` | Mark every edited annotation in the batch as validated. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Annotation coverage summary, pending annotation tasks, or atomic batch edit result for the active scope.

CLI entry point and delegated output renderers: [src/oparel/cli/porcelain.py](../src/oparel/cli/porcelain.py).

## package

**Portable packages.** Plan, pack, inspect, verify, and unpack portable metadata snapshots.

Plan lists the selection; pack writes a deterministic .oparel file with scoped knowledge and explicitly selected lineage/global knowledge. Inspect reads its manifest, verify checks every document and checksum, and unpack writes only to a destination that does not exist.

Contract and workflow: [package-format.md](package-format.md).

Example:

```bash
oparel package inspect team.oparel
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel package pack`](#oparel-package-pack) | Create a deterministic package from local state. |
 | [`oparel package plan`](#oparel-package-plan) | Show the exact document selection before sharing. |
 | [`oparel package inspect`](#oparel-package-inspect) | Read the package manifest without extraction. |
 | [`oparel package verify`](#oparel-package-verify) | Verify checksums, contracts, and references. |
 | [`oparel package unpack`](#oparel-package-unpack) | Verify and unpack into a new state directory. |

### oparel package pack

Create a deterministic package from local state.

**Syntax**

```text
oparel package pack [-h] --state STATE --workspace WORKSPACE --output OUTPUT [--replace]
                           [--lineage LINEAGE] [--knowledge KNOWLEDGE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--state` | Path | required | not set | Oparel state root containing graphs/. |
| `--workspace` | text | required | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--output` | text | required | not set | New .oparel package path. |
| `--replace` | flag | optional | `False` | Replace an existing named definition/document where supported. |
| `--lineage` | text | optional; repeatable | `[]` | Include this lineage (repeatable). |
| `--knowledge` | text | optional; repeatable | `[]` | Include this knowledge document explicitly (repeatable). |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Package path, selected workspace, entry counts by kind, compressed and uncompressed sizes, package revision, verification state, and unpack destination when applicable.

CLI entry point and delegated output renderers: [src/oparel/cli/package.py](../src/oparel/cli/package.py).

### oparel package plan

Show the exact document selection before sharing.

**Syntax**

```text
oparel package plan [-h] --state STATE --workspace WORKSPACE [--lineage LINEAGE]
                           [--knowledge KNOWLEDGE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--state` | Path | required | not set | Selected review state. |
| `--workspace` | text | required | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--lineage` | text | optional; repeatable | `[]` | Include this lineage (repeatable). |
| `--knowledge` | text | optional; repeatable | `[]` | Include this knowledge document explicitly (repeatable). |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Package path, selected workspace, entry counts by kind, compressed and uncompressed sizes, package revision, verification state, and unpack destination when applicable.

CLI entry point and delegated output renderers: [src/oparel/cli/package.py](../src/oparel/cli/package.py).

### oparel package inspect

Read the package manifest without extraction.

**Syntax**

```text
oparel package inspect [-h] [--format {text,json}] path
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `path` | text | required | not set | Local input/output path for this command. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Package path, selected workspace, entry counts by kind, compressed and uncompressed sizes, package revision, verification state, and unpack destination when applicable.

CLI entry point and delegated output renderers: [src/oparel/cli/package.py](../src/oparel/cli/package.py).

### oparel package verify

Verify checksums, contracts, and references.

**Syntax**

```text
oparel package verify [-h] [--format {text,json}] path
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `path` | text | required | not set | Local input/output path for this command. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Package path, selected workspace, entry counts by kind, compressed and uncompressed sizes, package revision, verification state, and unpack destination when applicable.

CLI entry point and delegated output renderers: [src/oparel/cli/package.py](../src/oparel/cli/package.py).

### oparel package unpack

Verify and unpack into a new state directory.

**Syntax**

```text
oparel package unpack [-h] --destination DESTINATION [--format {text,json}] path
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `path` | text | required | not set | Local input/output path for this command. |
| `--destination` | text | required | not set | New state root; it must not already exist. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Package path, selected workspace, entry counts by kind, compressed and uncompressed sizes, package revision, verification state, and unpack destination when applicable.

CLI entry point and delegated output renderers: [src/oparel/cli/package.py](../src/oparel/cli/package.py).

## bundle

**Offline bundles.** Build an install bundle of Oparel and chosen hub packages for a computer without internet.

Without a subcommand, a dialog asks about the target computer and the parts to include. Plan downloads nothing. Build writes a ZIP of wheels with a hash-pinned requirements.lock and, on a matching machine, installs it offline as a test.

Contract and workflow: [offline-bundles.md](offline-bundles.md).

Example:

```bash
oparel bundle plan --target windows-x86_64-py3.12 --with sqlserver
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel bundle profile`](#oparel-bundle-profile) | Show the command that describes a target computer. |
 | [`oparel bundle components`](#oparel-bundle-components) | List what a bundle can contain. |
 | [`oparel bundle plan`](#oparel-bundle-plan) | Show what a build would download; downloads nothing. |
 | [`oparel bundle build`](#oparel-bundle-build) | Build a bundle without questions. |

### oparel bundle profile

Show the command that describes a target computer.

**Syntax**

```text
oparel bundle profile [-h] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** For profile, the command to run on the target; for components, each part with its origin and status; for plan, target, wheel tags and requirements; for build, the bundle path, size, packages with licenses, and whether it was installed or resolved.

CLI entry point and delegated output renderers: [src/oparel/cli/bundle.py](../src/oparel/cli/bundle.py).

### oparel bundle components

List what a bundle can contain.

**Syntax**

```text
oparel bundle components [-h] [--hub HUB] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--hub` | Path | optional | not set | Folder of a Oparel hub checkout. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** For profile, the command to run on the target; for components, each part with its origin and status; for plan, target, wheel tags and requirements; for build, the bundle path, size, packages with licenses, and whether it was installed or resolved.

CLI entry point and delegated output renderers: [src/oparel/cli/bundle.py](../src/oparel/cli/bundle.py).

### oparel bundle plan

Show what a build would download; downloads nothing.

**Syntax**

```text
oparel bundle plan [-h] [--hub HUB] [--recipe RECIPE] [--target TARGET] [--with COMPONENTS]
                          [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--hub` | Path | optional | not set | Folder of a Oparel hub checkout. |
| `--recipe` | Path | optional | not set | Recipe file from an earlier build. |
| `--target` | text | optional | not set | host, a pasted profile line, or e.g. windows-x86_64-py3.12, linux-x86_64-py3.12-glibc2.28. |
| `--with` | text | optional; repeatable | `[]` | Component ids, comma-separated or repeated (see `oparel bundle components`). |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** For profile, the command to run on the target; for components, each part with its origin and status; for plan, target, wheel tags and requirements; for build, the bundle path, size, packages with licenses, and whether it was installed or resolved.

CLI entry point and delegated output renderers: [src/oparel/cli/bundle.py](../src/oparel/cli/bundle.py).

### oparel bundle build

Build a bundle without questions.

**Syntax**

```text
oparel bundle build [-h] [--hub HUB] [--recipe RECIPE] [--target TARGET] [--with COMPONENTS]
                           [--output OUTPUT] [--replace] [--save-recipe SAVE_RECIPE]
                           [--test-install] [--oparel-from OPAREL_FROM] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--hub` | Path | optional | not set | Folder of a Oparel hub checkout. |
| `--recipe` | Path | optional | not set | Recipe file from an earlier build. |
| `--target` | text | optional | not set | host, a pasted profile line, or e.g. windows-x86_64-py3.12, linux-x86_64-py3.12-glibc2.28. |
| `--with` | text | optional; repeatable | `[]` | Component ids, comma-separated or repeated (see `oparel bundle components`). |
| `--output` | Path | optional | not set | Bundle .zip path (default: current folder). |
| `--replace` | flag | optional | `False` | Overwrite an existing bundle. |
| `--save-recipe` | Path | optional | not set | Also write the recipe to this file. |
| `--test-install` | flag | optional | `False` | When this computer matches the target, also install and import the bundle in a throwaway environment. This runs the downloaded packages' code here. |
| `--oparel-from` | Path | optional | not set | Use this Oparel wheel or source checkout instead of the release from PyPI. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** For profile, the command to run on the target; for components, each part with its origin and status; for plan, target, wheel tags and requirements; for build, the bundle path, size, packages with licenses, and whether it was installed or resolved.

CLI entry point and delegated output renderers: [src/oparel/cli/bundle.py](../src/oparel/cli/bundle.py).

## sync

**Metadata sync.** Publish approved graph metadata from a site and take it over into a central state.

Publish writes a .oparelpub file and advances the site's own counter. Plan changes nothing. Apply checks the file against local trust and history and activates it atomically; only the graph named in the trust entry is written. A signature proves the sender, and the trust entry alone decides what that sender may publish.

Contract and workflow: [sync.md](contracts.md).

Example:

```bash
oparel sync status --state central/.oparel
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel sync init`](#oparel-sync-init) | Give this site its publisher identity once. |
 | [`oparel sync stream-create`](#oparel-sync-stream-create) | Name one export of one graph. |
 | [`oparel sync stream-update`](#oparel-sync-stream-update) | Replace what a stream approves under a new profile version. |
 | [`oparel sync publish`](#oparel-sync-publish) | Write one .oparelpub file for a stream. |
 | [`oparel sync inspect`](#oparel-sync-inspect) | Verify and describe a file; no state involved. |
 | [`oparel sync trust-add`](#oparel-sync-trust-add) | Allow one stream to write one local graph. |
 | [`oparel sync trust-scope`](#oparel-sync-trust-scope) | Replace what a trusted stream may publish. |
 | [`oparel sync trust-key`](#oparel-sync-trust-key) | Accept one more signing key for a publisher. |
 | [`oparel sync revoke-key`](#oparel-sync-revoke-key) | Stop accepting a signing key in this state. |
 | [`oparel sync plan`](#oparel-sync-plan) | Show what applying a file would do; changes nothing. |
 | [`oparel sync apply`](#oparel-sync-apply) | Check a file and activate it atomically. |
 | [`oparel sync recover`](#oparel-sync-recover) | Finish activations a stopped process committed but did not complete. |
 | [`oparel sync inbox`](#oparel-sync-inbox) | Run one pass over a directory of delivered files, with the same checks. |
 | [`oparel sync status`](#oparel-sync-status) | Show each origin's age, receipt and failures. |
 | [`oparel sync prune`](#oparel-sync-prune) | Delete old revisions of a stream; the active view does not change. |

### oparel sync init

Give this site its publisher identity once.

**Syntax**

```text
oparel sync init [-h] [--state STATE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync stream-create

Name one export of one graph.

**Syntax**

```text
oparel sync stream-create [-h] --graph GRAPH --name NAME --namespace NAMESPACES
                                 [--annotations] [--technical-descriptions] [--state STATE]
                                 [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--namespace` | text | required; repeatable | not set | Approve this namespace for export (repeatable). |
| `--annotations` | flag | optional | `False` | Also publish annotations. |
| `--technical-descriptions` | flag | optional | `False` | Also publish descriptions read from the source; these are free text. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync stream-update

Replace what a stream approves under a new profile version.

**Syntax**

```text
oparel sync stream-update [-h] --name NAME --namespace NAMESPACES [--annotations]
                                 [--technical-descriptions] [--state STATE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--namespace` | text | required; repeatable | not set | Approve this namespace for export (repeatable). |
| `--annotations` | flag | optional | `False` | Also publish annotations. |
| `--technical-descriptions` | flag | optional | `False` | Also publish descriptions read from the source; these are free text. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync publish

Write one .oparelpub file for a stream.

**Syntax**

```text
oparel sync publish [-h] --stream STREAM --output OUTPUT [--observed-at OBSERVED_AT]
                           [--completeness {complete,partial}] [--signing-key SIGNING_KEY]
                           [--unsigned-dev] [--state STATE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--stream` | text | required | not set | Name of the stream to publish. |
| `--output` | Path | required | not set | New .oparelpub file path. |
| `--observed-at` | text | optional | not set | State the UTC read time yourself, ending in Z; default is this state's own record. |
| `--completeness` | text; `complete`, `partial` | optional | not set | State this together with --observed-at; a central state refuses partial files. |
| `--signing-key` | Path | optional | not set | Private key path, or its .pub file when the key is in an agent. It is not copied. |
| `--unsigned-dev` | flag | optional | `False` | Write an unsigned file. For local development only. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync inspect

Verify and describe a file; no state involved.

**Syntax**

```text
oparel sync inspect [-h] [--format {text,json}] path
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `path` | Path | required | not set | Local input/output path for this command. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync trust-add

Allow one stream to write one local graph.

**Syntax**

```text
oparel sync trust-add [-h] --publisher-id PUBLISHER_ID --stream-id STREAM_ID --graph-id
                             GRAPH_ID --local-graph LOCAL_GRAPH --workspace WORKSPACE --system
                             SYSTEM --namespace NAMESPACES [--allow-annotations]
                             [--allow-technical-descriptions] [--state STATE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--publisher-id` | text | required | not set | The publisher allowed to write. |
| `--stream-id` | text | required | not set | The one stream this entry allows. |
| `--graph-id` | text | required | not set | The source graph that stream carries. |
| `--local-graph` | text | required | not set | Central graph this stream may write. |
| `--workspace` | text | required | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--system` | text | required | not set | Workspace system holding that graph. |
| `--namespace` | text | required; repeatable | not set | Allow this namespace (repeatable). |
| `--allow-annotations` | flag | optional | `False` | Allow annotations. |
| `--allow-technical-descriptions` | flag | optional | `False` | Allow free-text descriptions read from the source. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync trust-scope

Replace what a trusted stream may publish.

**Syntax**

```text
oparel sync trust-scope [-h] --stream-id STREAM_ID --namespace NAMESPACES
                               [--allow-annotations] [--allow-technical-descriptions]
                               [--state STATE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--stream-id` | text | required | not set | The trusted stream to change. |
| `--namespace` | text | required; repeatable | not set | Allow this namespace (repeatable). |
| `--allow-annotations` | flag | optional | `False` | Allow annotations. |
| `--allow-technical-descriptions` | flag | optional | `False` | Allow free-text descriptions read from the source. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync trust-key

Accept one more signing key for a publisher.

**Syntax**

```text
oparel sync trust-key [-h] --publisher-id PUBLISHER_ID --public-key-file PUBLIC_KEY_FILE
                             [--not-after NOT_AFTER] [--state STATE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--publisher-id` | text | required | not set | The publisher using this key. |
| `--public-key-file` | Path | required | not set | OpenSSH Ed25519 public key file. |
| `--not-after` | text | optional | not set | Refuse this key after this UTC time, ending in Z. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync revoke-key

Stop accepting a signing key in this state.

**Syntax**

```text
oparel sync revoke-key [-h] --publisher-id PUBLISHER_ID --fingerprint FINGERPRINT
                              [--state STATE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--publisher-id` | text | required | not set | The publisher of the key. |
| `--fingerprint` | text | required | not set | The key's SHA256 fingerprint. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync plan

Show what applying a file would do; changes nothing.

**Syntax**

```text
oparel sync plan [-h] [--allow-unsigned-dev] [--accept-history-gap] [--state STATE]
                        [--format {text,json}]
                        path
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `path` | Path | required | not set | Local input/output path for this command. |
| `--allow-unsigned-dev` | flag | optional | `False` | Accept an unsigned file. For local development only. |
| `--accept-history-gap` | flag | optional | `False` | Accept a file whose history no longer reaches the active publication. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync apply

Check a file and activate it atomically.

**Syntax**

```text
oparel sync apply [-h] [--plan-id PLAN_ID] [--allow-unsigned-dev] [--accept-history-gap]
                         [--state STATE] [--format {text,json}]
                         path
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `path` | Path | required | not set | Local input/output path for this command. |
| `--plan-id` | text | optional | not set | Refuse if anything changed since this plan. |
| `--allow-unsigned-dev` | flag | optional | `False` | Accept an unsigned file. For local development only. |
| `--accept-history-gap` | flag | optional | `False` | Accept a file whose history no longer reaches the active publication. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync recover

Finish activations a stopped process committed but did not complete.

**Syntax**

```text
oparel sync recover [-h] [--state STATE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync inbox

Run one pass over a directory of delivered files, with the same checks.

**Syntax**

```text
oparel sync inbox [-h] --directory DIRECTORY [--min-age-seconds MIN_AGE_SECONDS]
                         [--allow-unsigned-dev] [--state STATE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--directory` | Path | required | not set | The directory to read. |
| `--min-age-seconds` | float | optional | `0` | Leave files younger than this for the next pass. |
| `--allow-unsigned-dev` | flag | optional | `False` | Accept unsigned files. For local development only. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync status

Show each origin's age, receipt and failures.

**Syntax**

```text
oparel sync status [-h] [--max-age-hours MAX_AGE_HOURS] [--state STATE]
                          [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--max-age-hours` | float | optional | not set | Mark an origin stale when its source read is older. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

### oparel sync prune

Delete old revisions of a stream; the active view does not change.

**Syntax**

```text
oparel sync prune [-h] --stream-id STREAM_ID [--state STATE] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--stream-id` | text | required | not set | The stream to clean up. |
| `--state` | Path | optional | `.oparel` | Oparel state root. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The publisher identity, stream or trust entry; for publish, the file, its publication ID and statement; for plan and apply, the action, sequence, object changes, affected central claims and warnings; for status, each origin's active publication, source age, receipt and last failure.

CLI entry point and delegated output renderers: [src/oparel/cli/sync.py](../src/oparel/cli/sync.py).

## demo

**Demo warehouse.** Create a deterministic local source for learning and regression exercises.

Creates a local SQLite database and its connector configuration. Replacing a demo with --force changes that demo source.

Contract and workflow: [retail-demo.md](retail-demo.md).

Example:

```bash
oparel demo create retail-dwh
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel demo create`](#oparel-demo-create) | Create a local demo source and its private connector configuration. |

### oparel demo create

Create a local demo source and its private connector configuration.

**Syntax**

```text
oparel demo create [-h] [--path PATH] [--version {1,2}] [--force] [--format {text,json}]
                          {retail-dwh}
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text; `retail-dwh` | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--path` | Path | optional | not set | SQLite target path. |
| `--version` | int; `1`, `2` | optional | `1` | Requested demo/model format version. |
| `--force` | flag | optional | `False` | Replace an existing demo database and configuration. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Created demo paths/configuration and version information. Existing demo replacement requires the command-specific force flag.

CLI entry point and delegated output renderers: [src/oparel/cli/demo.py](../src/oparel/cli/demo.py).

## workspace

**Workspace organization.** Organize independent source graphs into systems, areas, schema scopes, and overlapping object zones.

Definitions and relationship decisions persist workspace state. A define operation replaces its named definition; supply the complete desired membership. List/show/scope inspect that state.

Contract and workflow: [workspaces.md](contracts.md#workspaces-and-scopes).

Example:

```bash
oparel workspace scope enterprise --system warehouse --format json
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel workspace create`](#oparel-workspace-create) | Create an empty local workspace. |
 | [`oparel workspace list`](#oparel-workspace-list) | List local workspaces. |
 | [`oparel workspace show`](#oparel-workspace-show) | Show one workspace hierarchy. |
 | [`oparel workspace scope`](#oparel-workspace-scope) | Resolve systems, areas, schemas, graphs, and zones to graph objects. |
 | [`oparel workspace system define`](#oparel-workspace-system-define) | Create or replace a system graph assignment. |
 | [`oparel workspace area define`](#oparel-workspace-area-define) | Create or replace an area schema assignment. |
 | [`oparel workspace zone define`](#oparel-workspace-zone-define) | Create or replace an explicit zone membership. |
 | [`oparel workspace zone show`](#oparel-workspace-zone-show) | Resolve a zone to current graph objects and their areas. |
 | [`oparel workspace relationship add`](#oparel-workspace-relationship-add) | Add a human-authored cross-graph relationship candidate. |
 | [`oparel workspace relationship list`](#oparel-workspace-relationship-list) | List persisted workspace relationships. |
 | [`oparel workspace relationship validate`](#oparel-workspace-relationship-validate) | Validate a workspace relationship. |
 | [`oparel workspace relationship reject`](#oparel-workspace-relationship-reject) | Reject a workspace relationship. |

### oparel workspace create

Create an empty local workspace.

**Syntax**

```text
oparel workspace create [-h] [--description DESCRIPTION] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--description` | text | optional | not set | Description stored with this artifact. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

### oparel workspace list

List local workspaces.

**Syntax**

```text
oparel workspace list [-h] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

### oparel workspace show

Show one workspace hierarchy.

--depth index lists systems with graphs and counts, zones adds areas and zones with member counts; both print JSON on one line. --stats adds object counts and annotated_pct read from the graphs. full (default) is the stored document.

**Syntax**

```text
oparel workspace show [-h] [--depth {index,zones,full}] [--stats] [--system SYSTEMS]
                             [--format {text,json,pretty}]
                             name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--depth` | text; `index`, `zones`, `full` | optional | `full` | index: systems and counts; zones: plus areas and zones; full: the document (default). index and zones print JSON on one line. |
| `--stats` | flag | optional | `False` | With index or zones: add object counts and annotated_pct per system. |
| `--system` | text | optional; repeatable | not set | With index or zones: show only this system; repeatable. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

### oparel workspace scope

Resolve systems, areas, schemas, graphs, and zones to graph objects.

**Syntax**

```text
oparel workspace scope [-h] [--system SYSTEMS] [--graph GRAPHS] [--area AREAS]
                              [--schema SCHEMAS] [--zone ZONES] [--format {text,json}]
                              name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Workspace name. |
| `--system` | text | optional; repeatable | not set | Include a system; repeat to include multiple systems. |
| `--graph` | text | optional; repeatable | not set | Limit the scope to a graph; repeat to include multiple graphs. |
| `--area` | text | optional; repeatable | not set | Limit to an area (NAME or SYSTEM:NAME); repeat for a union. |
| `--schema` | text | optional; repeatable | not set | Limit to a schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Limit to a zone (NAME or SYSTEM:NAME); repeat for a union. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

### oparel workspace system define

Create or replace a system graph assignment.

**Syntax**

```text
oparel workspace system define [-h] --graph GRAPHS [--description DESCRIPTION]
                                      [--format {text,json}]
                                      workspace_name system_name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `workspace_name` | text | required | not set | Workspace name. |
| `system_name` | text | required | not set | System name within the workspace. |
| `--graph` | text | required; repeatable | not set | Graph names to include. |
| `--description` | text | optional | not set | Description stored with this artifact. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

### oparel workspace area define

Create or replace an area schema assignment.

**Syntax**

```text
oparel workspace area define [-h] --schema SCHEMAS [--description DESCRIPTION]
                                    [--format {text,json}]
                                    workspace_name system_name area_name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `workspace_name` | text | required | not set | Workspace name. |
| `system_name` | text | required | not set | System name within the workspace. |
| `area_name` | text | required | not set | Area name within the system. |
| `--schema` | text | required; repeatable | not set | Schema reference as GRAPH:NAMESPACE. |
| `--description` | text | optional | not set | Description stored with this artifact. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

### oparel workspace zone define

Create or replace an explicit zone membership.

A zone can span graphs and schemas inside one system. Its member schemas must already be assigned to areas. Supply the complete desired object list on every definition.

**Syntax**

```text
oparel workspace zone define [-h] --object OBJECTS [--description DESCRIPTION]
                                    [--format {text,json}]
                                    workspace_name system_name zone_name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `workspace_name` | text | required | not set | Workspace name. |
| `system_name` | text | required | not set | System name within the workspace. |
| `zone_name` | text | required | not set | Zone name within the system. |
| `--object` | text | required; repeatable | not set | Object reference as GRAPH:NAMESPACE.OBJECT. |
| `--description` | text | optional | not set | Description stored with this artifact. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

### oparel workspace zone show

Resolve a zone to current graph objects and their areas.

**Syntax**

```text
oparel workspace zone show [-h] [--format {text,json}] workspace_name system_name zone_name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `workspace_name` | text | required | not set | Workspace name. |
| `system_name` | text | required | not set | System name within the workspace. |
| `zone_name` | text | required | not set | Zone name within the system. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

### oparel workspace relationship add

Add a human-authored cross-graph relationship candidate.

**Syntax**

```text
oparel workspace relationship add [-h] --from SOURCE_REFERENCES --to TARGET_REFERENCES
                                         --reason REASON [--validated] [--format {text,json}]
                                         workspace_name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `workspace_name` | text | required | not set | Workspace name. |
| `--from` | text | required; repeatable | not set | Source field as GRAPH:NAMESPACE.OBJECT.FIELD; repeat in order for composite joins. |
| `--to` | text | required; repeatable | not set | Target field as GRAPH:NAMESPACE.OBJECT.FIELD; repeat in order for composite joins. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--validated` | flag | optional | `False` | Persist as human-validated instead of draft. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

### oparel workspace relationship list

List persisted workspace relationships.

**Syntax**

```text
oparel workspace relationship list [-h] [--format {text,json}] workspace_name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `workspace_name` | text | required | not set | Workspace name. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

### oparel workspace relationship validate

Validate a workspace relationship.

**Syntax**

```text
oparel workspace relationship validate [-h] --reason REASON [--format {text,json}]
                                              workspace_name relationship_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `workspace_name` | text | required | not set | Workspace name. |
| `relationship_id` | text | required | not set | Workspace relationship identifier. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

### oparel workspace relationship reject

Reject a workspace relationship.

**Syntax**

```text
oparel workspace relationship reject [-h] --reason REASON [--format {text,json}]
                                            workspace_name relationship_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `workspace_name` | text | required | not set | Workspace name. |
| `relationship_id` | text | required | not set | Workspace relationship identifier. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Workspace definition, resolved scope/zone, or relationship records according to the verb. Scope output identifies selected graph objects and its scope hash.

CLI entry point and delegated output renderers: [src/oparel/cli/workspace.py](../src/oparel/cli/workspace.py).

## source

**Logical sources.** Name a connection profile once and use it for discovery, graph creation, enrichment, and grounding.

Configure persists logical source settings; check/probe/discover have different purposes. Build/refresh update graphs. Enrich returns an ephemeral observation workfile, with persistence only for explicitly requested candidates. Source permissions independently govern aggregates, small domains, samples, and entity aliases.

Contract and workflow: [retail-demo.md](retail-demo.md).

Example:

```bash
oparel source check warehouse-prod
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel source configure`](#oparel-source-configure) | Create or explicitly replace a non-secret logical source profile. |
 | [`oparel source list`](#oparel-source-list) | List configured logical sources. |
 | [`oparel source show`](#oparel-source-show) | Show one logical source profile. |
 | [`oparel source check`](#oparel-source-check) | Check connector availability and whether the config reference resolves. |
 | [`oparel source probe`](#oparel-source-probe) | Resolve the private config reference and run a bounded read-only probe. |
 | [`oparel source discover`](#oparel-source-discover) | Discover source metadata through the configured connector. |
 | [`oparel source build`](#oparel-source-build) | Build a graph and bind it to this logical source. |
 | [`oparel source refresh`](#oparel-source-refresh) | Refresh a bound graph through this logical source. |
 | [`oparel source enrich`](#oparel-source-enrich) | Profile every graph object under the source enrichment policy. |

### oparel source configure

Create or explicitly replace a non-secret logical source profile.

**Syntax**

```text
oparel source configure [-h] --connector CONNECTOR [--config-ref CONFIG_REFERENCE]
                               [--database DATABASE] [--namespace NAMESPACE] [--graph GRAPHS]
                               [--allow-aggregates] [--allow-metadata-stats] [--allow-small-domains]
                               [--allow-raw-samples] [--allow-entity-aliases] [--replace]
                               [--format {text,json}]
                               name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--connector` | text | required | not set | Connector identifier. |
| `--config-ref` | text | optional | not set | env:VARIABLE or state:relative/path.toml; never a connection URL. |
| `--database` | text | optional | not set | Source database override. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--graph` | text | optional; repeatable | not set | Graph names to include. |
| `--allow-aggregates` | flag | optional | `False` | Permit bounded aggregate column profiles for this source. |
| `--allow-metadata-stats` | flag | optional | `False` | Permit zero-scan catalog, manifest, and file statistics for `oparel observe` (L0 pulse) without aggregate queries. |
| `--allow-small-domains` | flag | optional | `False` | Permit complete small-domain counts; requires aggregate permission. |
| `--allow-raw-samples` | flag | optional | `False` | Permit ephemeral raw samples of at most ten rows per object. |
| `--allow-entity-aliases` | flag | optional | `False` | Permit protected complete identity inspection and durable key groups. |
| `--replace` | flag | optional | `False` | Replace an existing named definition/document where supported. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Profile, availability/probe result, observed catalog, graph summary, or enrichment workfile according to the verb. Config references remain distinct from resolved credentials.

CLI entry point and delegated output renderers: [src/oparel/cli/source.py](../src/oparel/cli/source.py).

### oparel source list

List configured logical sources.

**Syntax**

```text
oparel source list [-h] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Profile, availability/probe result, observed catalog, graph summary, or enrichment workfile according to the verb. Config references remain distinct from resolved credentials.

CLI entry point and delegated output renderers: [src/oparel/cli/source.py](../src/oparel/cli/source.py).

### oparel source show

Show one logical source profile.

**Syntax**

```text
oparel source show [-h] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Profile, availability/probe result, observed catalog, graph summary, or enrichment workfile according to the verb. Config references remain distinct from resolved credentials.

CLI entry point and delegated output renderers: [src/oparel/cli/source.py](../src/oparel/cli/source.py).

### oparel source check

Check connector availability and whether the config reference resolves.

**Syntax**

```text
oparel source check [-h] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Profile, availability/probe result, observed catalog, graph summary, or enrichment workfile according to the verb. Config references remain distinct from resolved credentials.

CLI entry point and delegated output renderers: [src/oparel/cli/source.py](../src/oparel/cli/source.py).

### oparel source probe

Resolve the private config reference and run a bounded read-only probe.

**Syntax**

```text
oparel source probe [-h] [--database DATABASE] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--database` | text | optional | not set | Source database override. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Profile, availability/probe result, observed catalog, graph summary, or enrichment workfile according to the verb. Config references remain distinct from resolved credentials.

CLI entry point and delegated output renderers: [src/oparel/cli/source.py](../src/oparel/cli/source.py).

### oparel source discover

Discover source metadata through the configured connector.

**Syntax**

```text
oparel source discover [-h] [--database DATABASE] [--namespace NAMESPACE]
                              [--format {text,json}]
                              name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--database` | text | optional | not set | Source database override. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Profile, availability/probe result, observed catalog, graph summary, or enrichment workfile according to the verb. Config references remain distinct from resolved credentials.

CLI entry point and delegated output renderers: [src/oparel/cli/source.py](../src/oparel/cli/source.py).

### oparel source build

Build a graph and bind it to this logical source.

**Syntax**

```text
oparel source build [-h] [--database DATABASE] [--namespace NAMESPACE] [--format {text,json}]
                           name graph_name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `graph_name` | text | required | not set | Local graph name. |
| `--database` | text | optional | not set | Source database override. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Profile, availability/probe result, observed catalog, graph summary, or enrichment workfile according to the verb. Config references remain distinct from resolved credentials.

CLI entry point and delegated output renderers: [src/oparel/cli/source.py](../src/oparel/cli/source.py).

### oparel source refresh

Refresh a bound graph through this logical source.

**Syntax**

```text
oparel source refresh [-h] [--namespace NAMESPACE] [--annotate-new PROVIDER]
                             [--annotation-workers ANNOTATION_WORKERS]
                             [--annotation-model ANNOTATION_MODEL]
                             [--annotation-timeout ANNOTATION_TIMEOUT] [--format {text,json}]
                             name graph_name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `graph_name` | text | required | not set | Local graph name. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--annotate-new` | text | optional | not set | Annotate only object and field gaps introduced by this refresh. |
| `--annotation-workers` | int | optional | `1` | Parallel provider requests for newly introduced annotation gaps. |
| `--annotation-model` | text | optional | not set | Optional model override for the delta annotation batch. |
| `--annotation-timeout` | float | optional | `120.0` | Provider timeout in seconds for delta annotation requests. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Profile, availability/probe result, observed catalog, graph summary, or enrichment workfile according to the verb. Config references remain distinct from resolved credentials.

CLI entry point and delegated output renderers: [src/oparel/cli/source.py](../src/oparel/cli/source.py).

### oparel source enrich

Profile every graph object under the source enrichment policy.

Walks the bound graph and returns an ephemeral workfile. Authorized raw rows remain output rather than graph/context content. Persisting join candidates is explicit; zero candidates can be a valid result.

**Syntax**

```text
oparel source enrich [-h] [--profile-row-limit PROFILE_ROW_LIMIT]
                            [--sample-limit SAMPLE_LIMIT] [--persist-join-candidates]
                            [--format {text,json}]
                            name graph_name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `graph_name` | text | required | not set | Local graph name. |
| `--profile-row-limit` | int | optional | `10000` | Row budget for profiling. |
| `--sample-limit` | int | optional | `10` | Raw rows per object when allowed; maximum 10 (default: 10). |
| `--persist-join-candidates` | flag | optional | `False` | Persist aggregate transformed-join evidence, never sample rows. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Profile, availability/probe result, observed catalog, graph summary, or enrichment workfile according to the verb. Config references remain distinct from resolved credentials.

CLI entry point and delegated output renderers: [src/oparel/cli/source.py](../src/oparel/cli/source.py).

## connector

**Connectors.** Call a connector directly, inspect its availability, or scaffold a new adapter.

Probe/discover/profile/sample can read the external source. Scaffold writes an inactive candidate package; it does not implement or install it. Direct connector commands and named source policies are distinct interfaces.

Contract and workflow: [architecture.md](architecture.md).

Example:

```bash
oparel connector check sqlserver
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel connector list`](#oparel-connector-list) | List built-in and installed connectors and their availability. |
 | [`oparel connector check`](#oparel-connector-check) | Validate a connector and its dependencies. |
 | [`oparel connector probe`](#oparel-connector-probe) | Run a bounded read-only connection probe. |
 | [`oparel connector discover`](#oparel-connector-discover) | Read schemas, tables, views, and fields from a source. |
 | [`oparel connector scaffold`](#oparel-connector-scaffold) | Create an isolated connector candidate for an agent or human. |
 | [`oparel connector sample`](#oparel-connector-sample) | Explicitly read a bounded sample from one object. |
 | [`oparel connector profile`](#oparel-connector-profile) | Read bounded aggregate column profiles from one object. |

### oparel connector list

List built-in and installed connectors and their availability.

**Syntax**

```text
oparel connector list [-h] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Availability check, probe, canonical catalog, bounded sample/profile, or scaffold location according to the verb. Samples are ephemeral command output.

CLI entry point and delegated output renderers: [src/oparel/cli/connector.py](../src/oparel/cli/connector.py).

### oparel connector check

Validate a connector and its dependencies.

**Syntax**

```text
oparel connector check [-h] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Connector name, for example sqlserver. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Availability check, probe, canonical catalog, bounded sample/profile, or scaffold location according to the verb. Samples are ephemeral command output.

CLI entry point and delegated output renderers: [src/oparel/cli/connector.py](../src/oparel/cli/connector.py).

### oparel connector probe

Run a bounded read-only connection probe.

**Syntax**

```text
oparel connector probe [-h] [--config CONFIG] [--database DATABASE] [--format {text,json}]
                              name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Connector name, for example sqlserver. |
| `--config` | Path | optional | not set | Private TOML configuration file. |
| `--database` | text | optional | not set | Override the configured database. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Availability check, probe, canonical catalog, bounded sample/profile, or scaffold location according to the verb. Samples are ephemeral command output.

CLI entry point and delegated output renderers: [src/oparel/cli/connector.py](../src/oparel/cli/connector.py).

### oparel connector discover

Read schemas, tables, views, and fields from a source.

**Syntax**

```text
oparel connector discover [-h] [--config CONFIG] [--database DATABASE]
                                 [--namespace NAMESPACE] [--format {text,json}]
                                 name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Connector name, for example sqlserver. |
| `--config` | Path | optional | not set | Private TOML configuration file. |
| `--database` | text | optional | not set | Override the configured database. |
| `--namespace, --schema` | text | optional | not set | Limit discovery to one namespace or database schema. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Availability check, probe, canonical catalog, bounded sample/profile, or scaffold location according to the verb. Samples are ephemeral command output.

CLI entry point and delegated output renderers: [src/oparel/cli/connector.py](../src/oparel/cli/connector.py).

### oparel connector scaffold

Create an isolated connector candidate for an agent or human.

Produces CONNECTOR_TASK.md, an adapter package skeleton, a manifest, and reference notes. Implement probe/discover, test, review, and install the package before its entry point becomes available.

**Syntax**

```text
oparel connector scaffold [-h] [--output OUTPUT] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | New connector name, for example postgres. |
| `--output` | Path | optional | not set | Target directory (default: connector name). |

**Result:** Availability check, probe, canonical catalog, bounded sample/profile, or scaffold location according to the verb. Samples are ephemeral command output.

CLI entry point and delegated output renderers: [src/oparel/cli/connector.py](../src/oparel/cli/connector.py).

### oparel connector sample

Explicitly read a bounded sample from one object.

**Syntax**

```text
oparel connector sample [-h] --config CONFIG [--database DATABASE] --namespace NAMESPACE
                               --object OBJECT_NAME [--limit LIMIT] [--format {text,json}]
                               name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Connector name, for example sqlserver. |
| `--config` | Path | required | not set | Private TOML configuration. |
| `--database` | text | optional | not set | Override the configured database. |
| `--namespace, --schema` | text | required | not set | Namespace/schema filter. |
| `--object` | text | required | not set | Object name within the selected namespace. |
| `--limit` | int | optional | `3` | Maximum number of items for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Availability check, probe, canonical catalog, bounded sample/profile, or scaffold location according to the verb. Samples are ephemeral command output.

CLI entry point and delegated output renderers: [src/oparel/cli/connector.py](../src/oparel/cli/connector.py).

### oparel connector profile

Read bounded aggregate column profiles from one object.

**Syntax**

```text
oparel connector profile [-h] --config CONFIG [--database DATABASE] --namespace NAMESPACE
                                --object OBJECT_NAME [--row-limit ROW_LIMIT]
                                [--small-domain-limit SMALL_DOMAIN_LIMIT] [--include-values]
                                [--format {text,json}]
                                name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Connector name, for example sqlserver. |
| `--config` | Path | required | not set | Private TOML configuration. |
| `--database` | text | optional | not set | Override the configured database. |
| `--namespace, --schema` | text | required | not set | Namespace/schema filter. |
| `--object` | text | required | not set | Object name within the selected namespace. |
| `--row-limit` | int | optional | `10000` | Bound on source rows examined. |
| `--small-domain-limit` | int | optional | `20` | Maximum small-domain cardinality. |
| `--include-values` | flag | optional | `False` | Explicitly allow values for complete small domains in this ephemeral result. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Availability check, probe, canonical catalog, bounded sample/profile, or scaffold location according to the verb. Samples are ephemeral command output.

CLI entry point and delegated output renderers: [src/oparel/cli/connector.py](../src/oparel/cli/connector.py).

## hub

**Oparel Hub.** Discover, inspect, suggest, and explicitly install Oparel Hub extensions.

List, show, search, and suggest are read-only and never import plugin code. Install prints a dry-run plan by default and only executes package installation when `--yes` is explicitly passed.

Contract and workflow: [contracts.md](contracts.md).

Example:

```bash
oparel hub list --offline
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel hub list`](#oparel-hub-list) | List Oparel Hub extensions and their local installation status. |
 | [`oparel hub show`](#oparel-hub-show) | Show full metadata, security notes, and install command for one Hub extension. |
 | [`oparel hub search`](#oparel-hub-search) | Search Oparel Hub extensions by name, dialect, capability, or evidence. |
 | [`oparel hub suggest`](#oparel-hub-suggest) | Statically inspect a project directory and suggest matching Hub extensions. |
 | [`oparel hub install`](#oparel-hub-install) | Plan or execute installation of one verified Oparel Hub extension. |

### oparel hub list

List Oparel Hub extensions and their local installation status.

**Syntax**

```text
oparel hub list [-h] [--kind {connector,lineage,retrieval,importer}]
                       [--installed | --available] [--include-planned] [--hub-url HUB_URL]
                       [--offline] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--kind` | text; `connector`, `lineage`, `retrieval`, `importer` | optional | not set | Filter extensions by kind. |
| `--installed` | flag | optional | `False` | Show only extensions already installed in this environment. |
| `--available` | flag | optional | `False` | Show only extensions not yet installed in this environment. |
| `--include-planned` | flag | optional | `False` | Include planned (not yet installable) catalog entries. |
| `--hub-url` | text | optional | not set | Override the Hub catalog JSON URL or local file path (default: OPAREL_HUB_URL or official Hub). |
| `--offline` | flag | optional | `False` | Use the bundled offline Hub catalog snapshot without network access. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

Mutually exclusive: `--installed`, `--available`.

**Result:** Catalog extension listing, detailed metadata/config template, static project suggestions, or an install plan/result according to the verb.

CLI entry point and delegated output renderers: [src/oparel/cli/hub.py](../src/oparel/cli/hub.py).

### oparel hub show

Show full metadata, security notes, and install command for one Hub extension.

**Syntax**

```text
oparel hub show [-h] [--config-template] [--hub-url HUB_URL] [--offline]
                       [--format {text,json}]
                       name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Extension id, package name, or entry-point name (for example postgres or connector-postgres). |
| `--config-template` | flag | optional | `False` | Print only the minimal safe configuration or usage template. |
| `--hub-url` | text | optional | not set | Override the Hub catalog JSON URL or local file path (default: OPAREL_HUB_URL or official Hub). |
| `--offline` | flag | optional | `False` | Use the bundled offline Hub catalog snapshot without network access. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Catalog extension listing, detailed metadata/config template, static project suggestions, or an install plan/result according to the verb.

CLI entry point and delegated output renderers: [src/oparel/cli/hub.py](../src/oparel/cli/hub.py).

### oparel hub search

Search Oparel Hub extensions by name, dialect, capability, or evidence.

**Syntax**

```text
oparel hub search [-h] [--kind {connector,lineage,retrieval,importer}] [--include-planned]
                         [--hub-url HUB_URL] [--offline] [--format {text,json}]
                         query
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `query` | text | required | not set | Search term, for example postgres or lineage. |
| `--kind` | text; `connector`, `lineage`, `retrieval`, `importer` | optional | not set | Limit search results to one extension kind. |
| `--include-planned` | flag | optional | `False` | Include planned catalog entries in search results. |
| `--hub-url` | text | optional | not set | Override the Hub catalog JSON URL or local file path (default: OPAREL_HUB_URL or official Hub). |
| `--offline` | flag | optional | `False` | Use the bundled offline Hub catalog snapshot without network access. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Catalog extension listing, detailed metadata/config template, static project suggestions, or an install plan/result according to the verb.

CLI entry point and delegated output renderers: [src/oparel/cli/hub.py](../src/oparel/cli/hub.py).

### oparel hub suggest

Statically inspect a project directory and suggest matching Hub extensions.

**Syntax**

```text
oparel hub suggest [-h] [--path PATH] [--hub-url HUB_URL] [--online] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--path` | Path | optional | not set | Project directory to inspect (defaults to the current working directory). |
| `--hub-url` | text | optional | not set | Override the Hub catalog JSON URL or local file path. |
| `--online` | flag | optional | `False` | Fetch the live Hub catalog instead of using the bundled offline snapshot. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Catalog extension listing, detailed metadata/config template, static project suggestions, or an install plan/result according to the verb.

CLI entry point and delegated output renderers: [src/oparel/cli/hub.py](../src/oparel/cli/hub.py).

### oparel hub install

Plan or execute installation of one verified Oparel Hub extension.

**Syntax**

```text
oparel hub install [-h] [--extra EXTRA] [--dry-run] [--yes] [--hub-url HUB_URL] [--offline]
                          [--format {text,json}]
                          name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Extension id, package name, or entry-point name (for example connector-postgres). |
| `--extra` | text | optional | not set | Optional package extra declared by the extension (for example binary). |
| `--dry-run` | flag | optional | `False` | Print the resolved install plan without executing pip/uv. |
| `--yes` | flag | optional | `False` | Explicitly execute the package installation in the active Python environment. |
| `--hub-url` | text | optional | not set | Override the Hub catalog JSON URL or local file path (default: OPAREL_HUB_URL or official Hub). |
| `--offline` | flag | optional | `False` | Use the bundled offline Hub catalog snapshot without network access. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Catalog extension listing, detailed metadata/config template, static project suggestions, or an install plan/result according to the verb.

CLI entry point and delegated output renderers: [src/oparel/cli/hub.py](../src/oparel/cli/hub.py).

## knowledge

**Annotation documents.** Attach scoped business documentation for annotation tasks.

Add stores a knowledge document; list/show/resolve inspect documents or their resolved scope. Annotation must explicitly request scoped or named knowledge.

Contract and workflow: [sdk.md](#python-sdk).

Example:

```bash
oparel knowledge list
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel knowledge add`](#oparel-knowledge-add) | Import one local reference document into private Oparel state. |
 | [`oparel knowledge list`](#oparel-knowledge-list) | List registered knowledge without printing its content. |
 | [`oparel knowledge show`](#oparel-knowledge-show) | Show one registered document and its content. |
 | [`oparel knowledge resolve`](#oparel-knowledge-resolve) | Preview the exact bounded knowledge context for one object. |

### oparel knowledge add

Import one local reference document into private Oparel state.

**Syntax**

```text
oparel knowledge add [-h] --scope SCOPE [--title TITLE] [--state {draft,validated}]
                            [--workspace WORKSPACE] [--lineage-ref LINEAGE_REFS] [--replace]
                            [--format {text,json}]
                            id path
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `id` | text | required | not set | Artifact identifier. |
| `path` | Path | required | not set | Local input/output path for this command. |
| `--scope` | text | required | not set | global, system:NAME, graph:NAME, schema:GRAPH:NAMESPACE, or object:GRAPH:OBJECT |
| `--title` | text | optional | not set | Document title. |
| `--state` | text; `draft`, `validated` | optional | `draft` | Selected review state. |
| `--workspace` | text | optional | not set | Validate a system scope. |
| `--lineage-ref` | text | optional; repeatable | not set | Link to lineage:NAME, definition:LINEAGE:DEF, or step:LINEAGE:STEP; repeatable. |
| `--replace` | flag | optional | `False` | Replace an existing named definition/document where supported. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Knowledge document metadata/content, a document listing, or resolved scoped documents. Inspect omissions when a document budget applies.

CLI entry point and delegated output renderers: [src/oparel/cli/knowledge.py](../src/oparel/cli/knowledge.py).

### oparel knowledge list

List registered knowledge without printing its content.

**Syntax**

```text
oparel knowledge list [-h] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Knowledge document metadata/content, a document listing, or resolved scoped documents. Inspect omissions when a document budget applies.

CLI entry point and delegated output renderers: [src/oparel/cli/knowledge.py](../src/oparel/cli/knowledge.py).

### oparel knowledge show

Show one registered document and its content.

**Syntax**

```text
oparel knowledge show [-h] [--format {text,json}] id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `id` | text | required | not set | Artifact identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Knowledge document metadata/content, a document listing, or resolved scoped documents. Inspect omissions when a document budget applies.

CLI entry point and delegated output renderers: [src/oparel/cli/knowledge.py](../src/oparel/cli/knowledge.py).

### oparel knowledge resolve

Preview the exact bounded knowledge context for one object.

**Syntax**

```text
oparel knowledge resolve [-h] [--workspace WORKSPACE] [--mode {none,scoped}]
                                [--document DOCUMENTS] [--query QUERY]
                                [--max-characters MAX_CHARACTERS] [--format {text,json}]
                                graph object
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `object` | text | required | not set | Object reference. |
| `--workspace` | text | optional | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--mode` | text; `none`, `scoped` | optional | `scoped` | Mode for this command; allowed values are listed separately. |
| `--document` | text | optional; repeatable | not set | Knowledge document selection. |
| `--query` | text | optional | `` | Optional task or procedure terms to rank document sections under budget. |
| `--max-characters` | int | optional | `12000` | Character budget; not a tokenizer-based token limit. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Knowledge document metadata/content, a document listing, or resolved scoped documents. Inspect omissions when a document budget applies.

CLI entry point and delegated output renderers: [src/oparel/cli/knowledge.py](../src/oparel/cli/knowledge.py).

## provider

**Model providers.** Configure an optional structured-generation endpoint or create an adapter candidate.

Configure stores a private profile. Test makes a model request. Scaffold creates inactive adapter source files. A profile using an existing OpenAI-compatible adapter usually needs configuration rather than a new adapter implementation.

Contract and workflow: [architecture.md](architecture.md).

Example:

```bash
oparel provider list
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel provider list`](#oparel-provider-list) | List supported providers. |
 | [`oparel provider check`](#oparel-provider-check) | Show redacted provider configuration status. |
 | [`oparel provider configure`](#oparel-provider-configure) | Store provider configuration in the private user config. |
 | [`oparel provider test`](#oparel-provider-test) | Make one small structured-generation provider request. |
 | [`oparel provider scaffold`](#oparel-provider-scaffold) | Create an isolated provider-adapter candidate for review. |

### oparel provider list

List supported providers.

**Syntax**

```text
oparel provider list [-h] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Provider list/check, configured-profile acknowledgement, structured test result, or scaffold location. Configuration is private rather than graph metadata.

CLI entry point and delegated output renderers: [src/oparel/cli/provider.py](../src/oparel/cli/provider.py).

### oparel provider check

Show redacted provider configuration status.

**Syntax**

```text
oparel provider check [-h] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Provider list/check, configured-profile acknowledgement, structured test result, or scaffold location. Configuration is private rather than graph metadata.

CLI entry point and delegated output renderers: [src/oparel/cli/provider.py](../src/oparel/cli/provider.py).

### oparel provider configure

Store provider configuration in the private user config.

**Syntax**

```text
oparel provider configure [-h] [--adapter ADAPTER] [--from-env | --no-api-key]
                                 [--model MODEL] [--base-url BASE_URL]
                                 [--reasoning-effort {none,minimal,low,medium,high,xhigh}]
                                 [--structured-mode {json_schema,tool}]
                                 name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--adapter` | text | optional | not set | Adapter: openrouter, openai-compatible, or an installed oparel.providers entry point. |
| `--from-env` | flag | optional | `False` | Read the API key from a supported provider environment variable. |
| `--no-api-key` | flag | optional | `False` | Configure an unauthenticated endpoint, normally a loopback server. |
| `--model` | text | optional | not set | Default provider model. |
| `--base-url` | text | optional | not set | Provider API base URL. |
| `--reasoning-effort` | text; `none`, `minimal`, `low`, `medium`, `high`, `xhigh` | optional | not set | Default reasoning mode for this provider profile. |
| `--structured-mode` | text; `json_schema`, `tool` | optional | not set | Structured-output mechanism for OpenAI-compatible endpoints. |

Mutually exclusive: `--from-env`, `--no-api-key`.

**Result:** Provider list/check, configured-profile acknowledgement, structured test result, or scaffold location. Configuration is private rather than graph metadata.

CLI entry point and delegated output renderers: [src/oparel/cli/provider.py](../src/oparel/cli/provider.py).

### oparel provider test

Make one small structured-generation provider request.

**Syntax**

```text
oparel provider test [-h] [--timeout TIMEOUT] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--timeout` | float | optional | `120.0` | Timeout in seconds. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Provider list/check, configured-profile acknowledgement, structured test result, or scaffold location. Configuration is private rather than graph metadata.

CLI entry point and delegated output renderers: [src/oparel/cli/provider.py](../src/oparel/cli/provider.py).

### oparel provider scaffold

Create an isolated provider-adapter candidate for review.

Produces PROVIDER_TASK.md and an inactive package skeleton implementing StructuredProvider. Existing OpenAI-compatible endpoints can often use provider configure --adapter openai-compatible instead.

**Syntax**

```text
oparel provider scaffold [-h] [--output OUTPUT] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--output` | Path | optional | not set | Target directory (default: .oparel/providers/NAME). |

**Result:** Provider list/check, configured-profile acknowledgement, structured test result, or scaffold location. Configuration is private rather than graph metadata.

CLI entry point and delegated output renderers: [src/oparel/cli/provider.py](../src/oparel/cli/provider.py).

## model

**Local retrieval models.** Manage optional local embedding and reranker model artifacts.

Download fetches a pinned artifact. Status verifies the selected local file or a specific registry entry with `--name`. Selection is separate.

Contract and workflow: [local-retrieval.md](contracts.md#local-retrieval).

Example:

```bash
oparel model status --format json
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel model download`](#oparel-model-download) | Download and verify the recommended local embedding model. |
 | [`oparel model status`](#oparel-model-status) | Verify the active local GGUF or a named registry artifact. |

### oparel model download

Download and verify the recommended local embedding model.

**Syntax**

```text
oparel model download [-h] [--name NAME] [--target TARGET] [--force] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--name` | text | optional | `qwen3-embedding-0.6b-q4-k-m` | Name of the resource operated on by this command; see the command purpose. |
| `--target` | Path | optional | not set | Target object, field, or reference. |
| `--force` | flag | optional | `False` | Allow the command-specific forced replacement. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Download/status information for a local retrieval model artifact.

CLI entry point and delegated output renderers: [src/oparel/cli/model.py](../src/oparel/cli/model.py).

### oparel model status

Verify the active local GGUF or a named registry artifact.

**Syntax**

```text
oparel model status [-h] [--name NAME] [--model MODEL_PATH] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--name` | text | optional | not set | Check this pinned model instead of the selection. |
| `--model` | Path | optional | not set | Local embedding model path. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Download/status information for a local retrieval model artifact.

CLI entry point and delegated output renderers: [src/oparel/cli/model.py](../src/oparel/cli/model.py).

## index

**Retrieval indexes.** Prepare and inspect rebuildable local retrieval indexes for a graph or workspace.

Build updates only changed retrieval documents using the selected local or HTTP embedding model. A workspace build processes a bounded graph batch. Resume reuses a compatible checkpoint; model changes require full re-embedding, including a replacement at the recorded path. Preview the selected scope and model with `index status` before building. Check ready and remaining_graphs before searching.

Contract and workflow: [local-retrieval.md](contracts.md#local-retrieval).

Example:

```bash
oparel index status --workspace enterprise
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel index build`](#oparel-index-build) | Embed safe graph metadata into a rebuildable local SQLite index. |
 | [`oparel index status`](#oparel-index-status) | Inspect one retrieval index. |

### oparel index build

Embed safe graph metadata into a rebuildable local SQLite index.

Embeds only what changed. An older index keeps vectors of documents within 256 tokens and re-embeds longer ones; see the embedding input contract. A document over 2048 tokens embeds its beginning and is listed in truncated_documents; its fields stay whole.

**Syntax**

```text
oparel index build [-h] [--workspace WORKSPACE] [--system SYSTEMS] [--graph GRAPHS]
                          [--area AREAS] [--schema SCHEMAS] [--zone ZONES] [--model MODEL_PATH]
                          [--batch-size BATCH_SIZE] [--threads N_THREADS] [--max-graphs MAX_GRAPHS]
                          [--resume]
                          [--annotation-state {draft,validated,rejected,deferred,review_required}]
                          [--validated-only] [--format {text,json}]
                          [name]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | optional; optional positional | not set | Local graph name. |
| `--workspace` | text | optional | not set | Build pending graph indexes in a workspace. |
| `--system` | text | optional; repeatable | not set | Include a system; repeat to include multiple systems. |
| `--graph` | text | optional; repeatable | not set | Limit the scope to a graph; repeat to include multiple graphs. |
| `--area` | text | optional; repeatable | not set | Limit to an area (NAME or SYSTEM:NAME); repeat for a union. |
| `--schema` | text | optional; repeatable | not set | Limit to a schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Limit to a zone (NAME or SYSTEM:NAME); repeat for a union. |
| `--model` | Path | optional | not set | Local embedding model path. |
| `--batch-size` | int | optional | `16` | Documents per index progress batch; llama.cpp decodes each document separately. |
| `--threads` | int | optional | not set | Local model thread count. |
| `--max-graphs` | int | optional | `8` | Maximum pending workspace graphs to update in one run (default: 8). |
| `--resume` | flag | optional | `False` | Checkpoint completed embedding batches and resume a matching interrupted build. |
| `--annotation-state` | text; `draft`, `validated`, `rejected`, `deferred`, `review_required` | optional; repeatable | not set | Include semantic annotations in one or more review states. |
| `--validated-only` | flag | optional | `False` | Include only human-validated semantic annotations. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Index build/status information, including checkpoint compatibility when applicable.

CLI entry point and delegated output renderers: [src/oparel/cli/index.py](../src/oparel/cli/index.py).

### oparel index status

Inspect one retrieval index.

ready does not mean the vectors were verified: read embedding_input.state as well. A workspace status counts each graph separately, so a partial index is not reported as workspace coverage.

**Syntax**

```text
oparel index status [-h] [--workspace WORKSPACE] [--model MODEL_PATH] [--system SYSTEMS]
                           [--graph GRAPHS] [--area AREAS] [--schema SCHEMAS] [--zone ZONES]
                           [--annotation-state {draft,validated,rejected,deferred,review_required}]
                           [--validated-only] [--format {text,json}]
                           [name]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | optional; optional positional | not set | Local graph name. |
| `--workspace` | text | optional | not set | Inspect index coverage for a workspace. |
| `--model` | Path | optional | not set | Preview index status with a local GGUF override without building. |
| `--system` | text | optional; repeatable | not set | Include a system; repeat to include multiple systems. |
| `--graph` | text | optional; repeatable | not set | Limit the scope to a graph; repeat to include multiple graphs. |
| `--area` | text | optional; repeatable | not set | Limit to an area (NAME or SYSTEM:NAME); repeat for a union. |
| `--schema` | text | optional; repeatable | not set | Limit to a schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Limit to a zone (NAME or SYSTEM:NAME); repeat for a union. |
| `--annotation-state` | text; `draft`, `validated`, `rejected`, `deferred`, `review_required` | optional; repeatable | not set | Include semantic annotations in one or more review states. |
| `--validated-only` | flag | optional | `False` | Include only human-validated semantic annotations. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Index build/status information, including checkpoint compatibility when applicable.

CLI entry point and delegated output renderers: [src/oparel/cli/index.py](../src/oparel/cli/index.py).

## graph

**Source graphs.** Build, refresh, annotate, and inspect the technical and semantic snapshot of a source.

Build/import/refresh/annotate persist graph knowledge. Selective reads may bootstrap or rebuild a local cache; authoritative graph JSON remains the source of truth. The selective graph cache differs from the retrieval index.

Contract and workflow: [graph-storage.md](contracts.md#graph-storage-and-selective-reads).

Example:

```bash
oparel graph objects warehouse --limit 10 --format json
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel graph header`](#oparel-graph-header) | Selective graph header; graph.json stays authoritative. |
 | [`oparel graph objects`](#oparel-graph-objects) | Selective graph objects; graph.json stays authoritative. |
 | [`oparel graph slice`](#oparel-graph-slice) | Selective graph slice; graph.json stays authoritative. |
 | [`oparel graph rebuild-index`](#oparel-graph-rebuild-index) | Selective graph rebuild-index; graph.json stays authoritative. |
 | [`oparel graph build`](#oparel-graph-build) | Discover a source and persist its technical graph. |
 | [`oparel graph refresh`](#oparel-graph-refresh) | Rediscover technical structure while preserving reviewed knowledge. |
 | [`oparel graph import-catalog`](#oparel-graph-import-catalog) | Persist an already observed catalog without running discovery again. |
 | [`oparel graph list`](#oparel-graph-list) | List local graphs. |
 | [`oparel graph show`](#oparel-graph-show) | Show one local graph. |
 | [`oparel graph annotate`](#oparel-graph-annotate) | Run provider-backed annotation tasks, optionally in parallel. |

### oparel graph header

Selective graph header; graph.json stays authoritative.

**Syntax**

```text
oparel graph header [-h] [--format {text,json,pretty}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** A graph summary for build/show, change information for refresh, annotation progress/summary, or selective header/page/slice records. Selective results carry complete-source identity and read accounting.

CLI entry point and delegated output renderers: [src/oparel/cli/graph.py](../src/oparel/cli/graph.py).

### oparel graph objects

Selective graph objects; graph.json stays authoritative.

**Syntax**

```text
oparel graph objects [-h] [--format {text,json,pretty}] [--object OBJECT_IDS]
                            [--namespace NAMESPACE] [--revision REVISION] [--offset OFFSET]
                            [--limit LIMIT]
                            name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |
| `--object` | text | optional; repeatable | not set | Object label (main.orders) or stable ID; repeatable. |
| `--namespace` | text | optional | not set | Namespace/schema filter. |
| `--revision` | text | optional | not set | Revision pin for this operation. |
| `--offset` | int | optional | `0` | Pagination starting offset. |
| `--limit` | int | optional | `100` | Maximum number of items for this operation. |

**Result:** A graph summary for build/show, change information for refresh, annotation progress/summary, or selective header/page/slice records. Selective results carry complete-source identity and read accounting.

CLI entry point and delegated output renderers: [src/oparel/cli/graph.py](../src/oparel/cli/graph.py).

### oparel graph slice

Selective graph slice; graph.json stays authoritative.

Use exact object IDs from graph objects. The returned slice is a subset: preserve the complete source revision from its header rather than persisting the slice as the original graph. --view compact nests fields under their objects, drops containment and annotation audit fields (evidence, provenance, confidence_reason) and keeps all field metadata; --no-containment drops catalog/namespace nodes and contains edges from the full view as well.

**Syntax**

```text
oparel graph slice [-h] [--format {text,json,pretty}] --object OBJECT_IDS
                          [--namespace NAMESPACE] [--revision REVISION] [--no-containment]
                          [--view {full,compact}] [--budget-tokens N] [--cursor TOKEN]
                          name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |
| `--object` | text | required; repeatable | not set | Object label (main.orders) or stable ID; repeatable. |
| `--namespace` | text | optional | not set | Namespace/schema filter. |
| `--revision` | text | optional | not set | Revision pin for this operation. |
| `--no-containment` | flag | optional | `True` | Leave out catalog/namespace nodes and contains edges. |
| `--view` | text; `full`, `compact` | optional | `full` | full: the complete record (default). compact: each node once, edges as short rows, empty fields omitted; JSON is printed on one line. |
| `--budget-tokens` | int | optional | not set | Fit the compact JSON into about N tokens (4 characters each): evidence, then descriptions, then the last rows are dropped, and next.cursor returns the rest. |
| `--cursor` | text | optional | not set | Continue after the previous page: pass its next.cursor unchanged. |

**Result:** A graph summary for build/show, change information for refresh, annotation progress/summary, or selective header/page/slice records. Selective results carry complete-source identity and read accounting.

CLI entry point and delegated output renderers: [src/oparel/cli/graph.py](../src/oparel/cli/graph.py).

### oparel graph rebuild-index

Selective graph rebuild-index; graph.json stays authoritative.

**Syntax**

```text
oparel graph rebuild-index [-h] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** A graph summary for build/show, change information for refresh, annotation progress/summary, or selective header/page/slice records. Selective results carry complete-source identity and read accounting.

CLI entry point and delegated output renderers: [src/oparel/cli/graph.py](../src/oparel/cli/graph.py).

### oparel graph build

Discover a source and persist its technical graph.

**Syntax**

```text
oparel graph build [-h] --connector CONNECTOR [--config CONFIG] [--database DATABASE]
                          [--namespace NAMESPACE] [--format {text,json}]
                          name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Local graph name. |
| `--connector` | text | required | not set | Source connector name. |
| `--config` | Path | optional | not set | Private connector configuration. |
| `--database` | text | optional | not set | Override the configured database. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** A graph summary for build/show, change information for refresh, annotation progress/summary, or selective header/page/slice records. Selective results carry complete-source identity and read accounting.

CLI entry point and delegated output renderers: [src/oparel/cli/graph.py](../src/oparel/cli/graph.py).

### oparel graph refresh

Rediscover technical structure while preserving reviewed knowledge.

**Syntax**

```text
oparel graph refresh [-h] [--config CONFIG] [--namespace NAMESPACE] [--annotate-new PROVIDER]
                            [--annotation-workers ANNOTATION_WORKERS]
                            [--annotation-model ANNOTATION_MODEL]
                            [--annotation-timeout ANNOTATION_TIMEOUT] [--format {text,json}]
                            name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Existing local graph name. |
| `--config` | Path | optional | not set | Private connector configuration. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--annotate-new` | text | optional | not set | Annotate only object and field gaps introduced by this refresh. |
| `--annotation-workers` | int | optional | `1` | Parallel provider requests for newly introduced annotation gaps. |
| `--annotation-model` | text | optional | not set | Optional model override for the delta annotation batch. |
| `--annotation-timeout` | float | optional | `120.0` | Provider timeout in seconds for delta annotation requests. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** A graph summary for build/show, change information for refresh, annotation progress/summary, or selective header/page/slice records. Selective results carry complete-source identity and read accounting.

CLI entry point and delegated output renderers: [src/oparel/cli/graph.py](../src/oparel/cli/graph.py).

### oparel graph import-catalog

Persist an already observed catalog without running discovery again.

The input is a canonical CatalogResult JSON document produced by a caller/connector. It is not arbitrary catalog JSON, CSV, or a source connection configuration.

**Syntax**

```text
oparel graph import-catalog [-h] --source SOURCE [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | New local graph name. |
| `--source` | Path | required | not set | CatalogResult JSON produced by a trusted caller or connector discovery. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** A graph summary for build/show, change information for refresh, annotation progress/summary, or selective header/page/slice records. Selective results carry complete-source identity and read accounting.

CLI entry point and delegated output renderers: [src/oparel/cli/graph.py](../src/oparel/cli/graph.py).

### oparel graph list

List local graphs.

**Syntax**

```text
oparel graph list [-h] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** A graph summary for build/show, change information for refresh, annotation progress/summary, or selective header/page/slice records. Selective results carry complete-source identity and read accounting.

CLI entry point and delegated output renderers: [src/oparel/cli/graph.py](../src/oparel/cli/graph.py).

### oparel graph show

Show one local graph.

**Syntax**

```text
oparel graph show [-h] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** A graph summary for build/show, change information for refresh, annotation progress/summary, or selective header/page/slice records. Selective results carry complete-source identity and read accounting.

CLI entry point and delegated output renderers: [src/oparel/cli/graph.py](../src/oparel/cli/graph.py).

### oparel graph annotate

Run provider-backed annotation tasks, optionally in parallel.

Processes eligible objects through a provider. --object is repeatable; there is no --focus option. Translate a focus to per-graph object lists in the harness. Existing annotations are skipped unless --include-annotated is selected. --workers controls this annotation runner, not the lineage runner.

**Syntax**

```text
oparel graph annotate [-h] --provider PROVIDER [--namespace NAMESPACE] [--object OBJECTS]
                             [--limit LIMIT] [--workers WORKERS] [--retry RETRY]
                             [--retry-backoff RETRY_BACKOFF] [--skip-errors]
                             [--max-errors MAX_ERRORS] [--model MODEL] [--timeout TIMEOUT]
                             [--samples SAMPLES] [--profile-rows PROFILE_ROWS]
                             [--include-small-domain-values] [--config CONFIG] [--include-annotated]
                             [--dry-run] [--knowledge {none,scoped}]
                             [--knowledge-document KNOWLEDGE_DOCUMENTS]
                             [--knowledge-workspace KNOWLEDGE_WORKSPACE]
                             [--max-knowledge-characters MAX_KNOWLEDGE_CHARACTERS]
                             [--format {text,json}]
                             name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--provider` | text | required | not set | Configured provider profile. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--object` | text | optional; repeatable | not set | Selected object references. |
| `--limit` | int | optional | not set | Maximum number of items for this operation. |
| `--workers` | int | optional | `1` | Parallel worker count for this command. |
| `--retry` | int | optional | `0` | Additional retry/correction attempts. |
| `--retry-backoff` | float | optional | `2.0` | Retry backoff interval. |
| `--skip-errors` | flag | optional | `False` | Continue supported batch processing after item failures. |
| `--max-errors` | int | optional | not set | Error budget for the batch. |
| `--model` | text | optional | not set | Model override. |
| `--timeout` | float | optional | `120.0` | Timeout in seconds. |
| `--samples` | int | optional | `0` | Maximum requested sample rows; zero disables samples where supported. |
| `--profile-rows` | int | optional | `0` | Row budget for optional profiling. |
| `--include-small-domain-values` | flag | optional | `False` | Explicitly allow small-domain values in ephemeral annotation input. |
| `--config` | Path | optional | not set | Private connector configuration. |
| `--include-annotated` | flag | optional | `False` | Re-annotate complete objects instead of filling only missing annotations. |
| `--dry-run` | flag | optional | `False` | Plan/preview instead of applying this operation. |
| `--knowledge` | text; `none`, `scoped` | optional | `none` | Include no automatic documents (default) or resolve matching scopes. |
| `--knowledge-document` | text | optional; repeatable | not set | Include one document explicitly; repeat for more. |
| `--knowledge-workspace` | text | optional | not set | Workspace used to resolve system-scoped documents. |
| `--max-knowledge-characters` | int | optional | `12000` | Knowledge-document character budget. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** A graph summary for build/show, change information for refresh, annotation progress/summary, or selective header/page/slice records. Selective results carry complete-source identity and read accounting.

CLI entry point and delegated output renderers: [src/oparel/cli/graph.py](../src/oparel/cli/graph.py).

## observe

**Aggregate-only observation.** Track coverage, freshness, distribution drift, and measure conservation without storing raw rows.

Run executes bounded, change-gated observation across registered graphs and persists aggregate-only sketches in .oparel/observe/ plus sidecar signals for the Alerts of the browser. Digest, coverage, and policy inspect stored state without querying sources. Ignore suppresses a rule on one object; conserve declares a cross-layer measure or key-orphan invariant.

Contract and workflow: [contracts.md](contracts.md).

Example:

```bash
oparel observe digest --workspace enterprise
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel observe run`](#oparel-observe-run) | Run Stage 1 metadata pulse and change-gated Stage 2/3 sketches. |
 | [`oparel observe digest`](#oparel-observe-digest) | Render the compressed 4-axis digest (Coverage, Findings, Pulse). |
 | [`oparel observe coverage`](#oparel-observe-coverage) | Inspect Coverage Ledger (observed/degraded/blind with typed reasons). |
 | [`oparel observe ignore`](#oparel-observe-ignore) | Record an explained date window to suppress active alerts and clean baselines. |
 | [`oparel observe ignores`](#oparel-observe-ignores) | List recorded ignored date windows. |
 | [`oparel observe unignore`](#oparel-observe-unignore) | Remove recorded ignored date window(s) so findings surface again. |
 | [`oparel observe policy`](#oparel-observe-policy) | Inspect or update annotation-driven observation policy on a graph object. |
 | [`oparel observe source`](#oparel-observe-source) | Set source-wide observation defaults and the per-source cost budget. |
 | [`oparel observe conserve`](#oparel-observe-conserve) | Attach a cross-layer Measure Conservation rule to a downstream object. |
 | [`oparel observe unconserve`](#oparel-observe-unconserve) | Remove cross-layer Measure Conservation rule(s) from a downstream object. |

### oparel observe run

Run Stage 1 metadata pulse and change-gated Stage 2/3 sketches.

**Syntax**

```text
oparel observe run [-h] [--state-root STATE_ROOT] [--workspace WORKSPACE] [--system SYSTEMS]
                          [--graph GRAPHS] [--area AREAS] [--schema SCHEMAS] [--zone ZONES]
                          [--lookback-days LOOKBACK_DAYS] [--as-of AS_OF]
                          [--max-level {off,pulse,watch,standard,deep}] [--force-stage2]
                          [--include-draft-observe] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--state-root` | Path | optional | not set | Explicit private Oparel state root; defaults to .oparel in the current directory. |
| `--workspace` | text | optional | not set | Observe a workspace across one or more graphs. |
| `--system` | text | optional; repeatable | not set | Include a system; repeat to include multiple systems. |
| `--graph` | text | optional; repeatable | not set | Limit the scope to a graph; repeat to include multiple graphs. |
| `--area` | text | optional; repeatable | not set | Limit to an area (NAME or SYSTEM:NAME); repeat for a union. |
| `--schema` | text | optional; repeatable | not set | Limit to a schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Limit to a zone (NAME or SYSTEM:NAME); repeat for a union. |
| `--lookback-days` | int | optional | `7` | Recent window size in days. |
| `--as-of` | text | optional | not set | Replay or anchor observation date (YYYY-MM-DD). |
| `--max-level` | text; `off`, `pulse`, `watch`, `standard`, `deep` | optional | not set | Clamp observation intensity for this run. |
| `--force-stage2` | flag | optional | `False` | Bypass version-token change gate and refresh Stage 2 sketches. |
| `--include-draft-observe` | flag | optional | `False` | Allow unvalidated draft annotation intensity levels above watch. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Observation run summary with explicit coverage and cost accounting, digest of active findings, honest coverage ledger (observed, degraded, blind), resolved annotation policy, suppression acknowledgement, or conservation rule update.

CLI entry point and delegated output renderers: [src/oparel/cli/observe.py](../src/oparel/cli/observe.py).

### oparel observe digest

Render the compressed 4-axis digest (Coverage, Findings, Pulse).

**Syntax**

```text
oparel observe digest [-h] [--state-root STATE_ROOT] [--workspace WORKSPACE]
                             [--system SYSTEMS] [--graph GRAPHS] [--area AREAS] [--schema SCHEMAS]
                             [--zone ZONES] [--as-of AS_OF] [--include-notable] [--compact]
                             [--max-entries MAX_ENTRIES]
                             [--status {observed,degraded,blind,anomalous,active,static,empty}]
                             [--min-observed-pct PCT] [--format {text,brief,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--state-root` | Path | optional | not set | Explicit private Oparel state root; defaults to .oparel in the current directory. |
| `--workspace` | text | optional | not set | Observe a workspace across one or more graphs. |
| `--system` | text | optional; repeatable | not set | Include a system; repeat to include multiple systems. |
| `--graph` | text | optional; repeatable | not set | Limit the scope to a graph; repeat to include multiple graphs. |
| `--area` | text | optional; repeatable | not set | Limit to an area (NAME or SYSTEM:NAME); repeat for a union. |
| `--schema` | text | optional; repeatable | not set | Limit to a schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Limit to a zone (NAME or SYSTEM:NAME); repeat for a union. |
| `--as-of` | text | optional | not set | Evaluation date (YYYY-MM-DD). |
| `--include-notable` | flag | optional | `False` | Include below-threshold notable movements. |
| `--compact` | flag | optional | `False` | Return token-bounded digest (full findings & coverage, bounded pulse). |
| `--max-entries` | int | optional | not set | Maximum pulse entries to include in the response. |
| `--status` | text; `observed`, `degraded`, `blind`, `anomalous`, `active`, `static`, `empty` | optional | not set | Filter returned pulse entries by state or coverage status. |
| `--min-observed-pct` | float | optional | not set | Exit 1 when fewer than PCT percent of in-scope objects are observed (default: exit 1 only when nothing in scope is observed). |
| `--format` | text; `text`, `brief`, `json` | optional | `brief` | Output format (default: brief). |

**Result:** Observation run summary with explicit coverage and cost accounting, digest of active findings, honest coverage ledger (observed, degraded, blind), resolved annotation policy, suppression acknowledgement, or conservation rule update.

CLI entry point and delegated output renderers: [src/oparel/cli/observe.py](../src/oparel/cli/observe.py).

### oparel observe coverage

Inspect Coverage Ledger (observed/degraded/blind with typed reasons).

**Syntax**

```text
oparel observe coverage [-h] [--state-root STATE_ROOT] [--workspace WORKSPACE]
                               [--system SYSTEMS] [--graph GRAPHS] [--area AREAS] [--schema SCHEMAS]
                               [--zone ZONES] [--compact] [--max-entries MAX_ENTRIES]
                               [--status {observed,degraded,blind}] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--state-root` | Path | optional | not set | Explicit private Oparel state root; defaults to .oparel in the current directory. |
| `--workspace` | text | optional | not set | Observe a workspace across one or more graphs. |
| `--system` | text | optional; repeatable | not set | Include a system; repeat to include multiple systems. |
| `--graph` | text | optional; repeatable | not set | Limit the scope to a graph; repeat to include multiple graphs. |
| `--area` | text | optional; repeatable | not set | Limit to an area (NAME or SYSTEM:NAME); repeat for a union. |
| `--schema` | text | optional; repeatable | not set | Limit to a schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Limit to a zone (NAME or SYSTEM:NAME); repeat for a union. |
| `--compact` | flag | optional | `False` | Prioritize observed/degraded entries and cap returned rows (default 100). |
| `--max-entries` | int | optional | not set | Maximum coverage entries to include in the response. |
| `--status` | text; `observed`, `degraded`, `blind` | optional | not set | Filter returned coverage entries by status. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Observation run summary with explicit coverage and cost accounting, digest of active findings, honest coverage ledger (observed, degraded, blind), resolved annotation policy, suppression acknowledgement, or conservation rule update.

CLI entry point and delegated output renderers: [src/oparel/cli/observe.py](../src/oparel/cli/observe.py).

### oparel observe ignore

Record an explained date window to suppress active alerts and clean baselines.

**Syntax**

```text
oparel observe ignore [-h] [--state-root STATE_ROOT] --object OBJECTS --date DATE --reason
                             REASON [--metric METRIC] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--state-root` | Path | optional | not set | Explicit private Oparel state root; defaults to .oparel in the current directory. |
| `--object` | text | required; repeatable | not set | Object id to ignore; repeat for multiple objects. |
| `--date` | text | required | not set | Bucket date to ignore (YYYY-MM-DD). |
| `--reason` | text | required | not set | Human-readable explanation. |
| `--metric` | text | optional | not set | Optional single metric to ignore (default: all). |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Observation run summary with explicit coverage and cost accounting, digest of active findings, honest coverage ledger (observed, degraded, blind), resolved annotation policy, suppression acknowledgement, or conservation rule update.

CLI entry point and delegated output renderers: [src/oparel/cli/observe.py](../src/oparel/cli/observe.py).

### oparel observe ignores

List recorded ignored date windows.

**Syntax**

```text
oparel observe ignores [-h] [--state-root STATE_ROOT] [--object OBJECT_ID] [--date DATE]
                              [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--state-root` | Path | optional | not set | Explicit private Oparel state root; defaults to .oparel in the current directory. |
| `--object` | text | optional | not set | Filter by object id. |
| `--date` | text | optional | not set | Filter by bucket date (YYYY-MM-DD). |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Observation run summary with explicit coverage and cost accounting, digest of active findings, honest coverage ledger (observed, degraded, blind), resolved annotation policy, suppression acknowledgement, or conservation rule update.

CLI entry point and delegated output renderers: [src/oparel/cli/observe.py](../src/oparel/cli/observe.py).

### oparel observe unignore

Remove recorded ignored date window(s) so findings surface again.

**Syntax**

```text
oparel observe unignore [-h] [--state-root STATE_ROOT] [--id IGNORE_ID] [--object OBJECT_ID]
                               [--date DATE] [--metric METRIC] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--state-root` | Path | optional | not set | Explicit private Oparel state root; defaults to .oparel in the current directory. |
| `--id` | int | optional | not set | Specific ignore row id. |
| `--object` | text | optional | not set | Object id to unignore. |
| `--date` | text | optional | not set | Optional bucket date filter (YYYY-MM-DD). |
| `--metric` | text | optional | not set | Optional metric filter. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Observation run summary with explicit coverage and cost accounting, digest of active findings, honest coverage ledger (observed, degraded, blind), resolved annotation policy, suppression acknowledgement, or conservation rule update.

CLI entry point and delegated output renderers: [src/oparel/cli/observe.py](../src/oparel/cli/observe.py).

### oparel observe policy

Inspect or update annotation-driven observation policy on a graph object.

**Syntax**

```text
oparel observe policy [-h] [--state-root STATE_ROOT]
                             [--level {off,pulse,watch,standard,deep}]
                             [--cadence {daily,hourly,monthly,weekly}] [--time-field TIME_FIELD]
                             [--time-encoding {epoch_ms,epoch_s,iso8601_text,native_date,yyyy_mm_text,yyyymm_int,yyyymmdd_int}]
                             [--min-cohort-size MIN_COHORT_SIZE] [--draft] [--format {text,json}]
                             graph object_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Target graph name. |
| `object_id` | text | required | not set | Exact object node id. |
| `--state-root` | Path | optional | not set | Explicit private Oparel state root; defaults to .oparel in the current directory. |
| `--level` | text; `off`, `pulse`, `watch`, `standard`, `deep` | optional | not set | Observation intensity level. |
| `--cadence` | text; `daily`, `hourly`, `monthly`, `weekly` | optional | not set | Expected update cadence. |
| `--time-field` | text | optional | not set | Explicit semantic time field name. |
| `--time-encoding` | text; `epoch_ms`, `epoch_s`, `iso8601_text`, `native_date`, `yyyy_mm_text`, `yyyymm_int`, `yyyymmdd_int` | optional | not set | Explicit semantic time encoding; month encodings bucket on the month start. |
| `--min-cohort-size` | int | optional | not set | Minimum k-cohort size for quantiles/TVD. |
| `--draft` | flag | optional | `False` | Leave annotation in draft state instead of marking validated. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Observation run summary with explicit coverage and cost accounting, digest of active findings, honest coverage ledger (observed, degraded, blind), resolved annotation policy, suppression acknowledgement, or conservation rule update.

CLI entry point and delegated output renderers: [src/oparel/cli/observe.py](../src/oparel/cli/observe.py).

### oparel observe source

Set source-wide observation defaults and the per-source cost budget.

**Syntax**

```text
oparel observe source [-h] [--state-root STATE_ROOT]
                             [--default-level {off,pulse,watch,standard,deep}]
                             [--max-level {off,pulse,watch,standard,deep}]
                             [--cadence {daily,hourly,monthly,weekly}]
                             [--min-cohort-size MIN_COHORT_SIZE]
                             [--max-query-seconds MAX_QUERY_SECONDS]
                             [--max-source-seconds MAX_SOURCE_SECONDS]
                             [--max-stage2-objects MAX_STAGE2_OBJECTS] [--max-columns MAX_COLUMNS]
                             [--max-file-bytes MAX_FILE_BYTES] [--clear] [--format {text,json}]
                             source
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `source` | text | required | not set | Logical source name. |
| `--state-root` | Path | optional | not set | Explicit private Oparel state root; defaults to .oparel in the current directory. |
| `--default-level` | text; `off`, `pulse`, `watch`, `standard`, `deep` | optional | not set | Level for objects without an override. |
| `--max-level` | text; `off`, `pulse`, `watch`, `standard`, `deep` | optional | not set | Clamp every object of this source. |
| `--cadence` | text; `daily`, `hourly`, `monthly`, `weekly` | optional | not set | Default cadence. |
| `--min-cohort-size` | int | optional | not set | Default minimum k-cohort size for quantiles/TVD. |
| `--max-query-seconds` | float | optional | not set | Budget: one source query. |
| `--max-source-seconds` | float | optional | not set | Budget: whole source per run. |
| `--max-stage2-objects` | int | optional | not set | Budget: Stage 2 window objects per run. |
| `--max-columns` | int | optional | not set | Budget: sketched columns per object. |
| `--max-file-bytes` | int | optional | not set | Budget: largest file the files connector streams. |
| `--clear` | flag | optional | `False` | Drop the stored source policy before applying the given values. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Observation run summary with explicit coverage and cost accounting, digest of active findings, honest coverage ledger (observed, degraded, blind), resolved annotation policy, suppression acknowledgement, or conservation rule update.

CLI entry point and delegated output renderers: [src/oparel/cli/observe.py](../src/oparel/cli/observe.py).

### oparel observe conserve

Attach a cross-layer Measure Conservation rule to a downstream object.

**Syntax**

```text
oparel observe conserve [-h] --upstream UPSTREAM --upstream-field UPSTREAM_FIELD
                               --downstream-field DOWNSTREAM_FIELD [--grain {total,month,day}]
                               [--mode {exact,bounded_subset}] [--tolerance TOLERANCE]
                               [--state-root STATE_ROOT] [--format {text,json}]
                               graph downstream_object_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Downstream graph name. |
| `downstream_object_id` | text | required | not set | Downstream object node id. |
| `--upstream` | text | required | not set | Upstream object node id. |
| `--upstream-field` | text | required | not set | Upstream additive measure column. |
| `--downstream-field` | text | required | not set | Downstream aggregated measure column. |
| `--grain` | text; `total`, `month`, `day` | optional | `total` | Alignment grain. |
| `--mode` | text; `exact`, `bounded_subset` | optional | `exact` | Conservation mode. |
| `--tolerance` | float | optional | `0.001` | Relative ratio tolerance. |
| `--state-root` | Path | optional | not set | Explicit private Oparel state root; defaults to .oparel in the current directory. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Observation run summary with explicit coverage and cost accounting, digest of active findings, honest coverage ledger (observed, degraded, blind), resolved annotation policy, suppression acknowledgement, or conservation rule update.

CLI entry point and delegated output renderers: [src/oparel/cli/observe.py](../src/oparel/cli/observe.py).

### oparel observe unconserve

Remove cross-layer Measure Conservation rule(s) from a downstream object.

**Syntax**

```text
oparel observe unconserve [-h] [--upstream UPSTREAM] [--upstream-field UPSTREAM_FIELD]
                                 [--downstream-field DOWNSTREAM_FIELD] [--all]
                                 [--state-root STATE_ROOT] [--format {text,json}]
                                 graph downstream_object_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Downstream graph name. |
| `downstream_object_id` | text | required | not set | Downstream object node id. |
| `--upstream` | text | optional | not set | Filter by upstream object node id. |
| `--upstream-field` | text | optional | not set | Filter by upstream measure column. |
| `--downstream-field` | text | optional | not set | Filter by downstream measure column. |
| `--all` | flag | optional | `False` | Remove all conservation rules. |
| `--state-root` | Path | optional | not set | Explicit private Oparel state root; defaults to .oparel in the current directory. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Observation run summary with explicit coverage and cost accounting, digest of active findings, honest coverage ledger (observed, degraded, blind), resolved annotation policy, suppression acknowledgement, or conservation rule update.

CLI entry point and delegated output renderers: [src/oparel/cli/observe.py](../src/oparel/cli/observe.py).

## ui

**Browser.** Explore graph/workspace structure, lineage, and reviewable knowledge.

Starts a local browser server. --edit enables explicit mutations. Opening the UI does not itself run a connector or LLM. What is selected on the page does not constrain a context packet. [The browser](browser.md) describes its views, keys and routes.

Contract and workflow: [browser-workflows.md](contracts.md#browser-scope-and-review).

Example:

```bash
oparel ui --workspace enterprise --lineage sales-etl
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel ui`](#oparel-ui) | Open the optional local graph, lineage, and annotation browser. |

### oparel ui

Open the optional local graph, lineage, and annotation browser.

**Syntax**

```text
oparel ui [-h] [--workspace WORKSPACE] [--state-root STATE_ROOT] [--system SYSTEMS]
                 [--graph GRAPHS] [--area AREAS] [--schema SCHEMAS] [--zone ZONES]
                 [--lineage LINEAGES] [--focus FOCUSES] [--edit] [--port PORT] [--no-open]
                 [--families {confirmed_only,include_candidates}]
                 [--search-mode {lexical,bm25,vector,hybrid}] [--model MODEL_PATH]
                 [--threads N_THREADS] [--anomaly] [--anomaly-dir ANOMALY_DIR]
                 [graph]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | optional; optional positional | not set | Single local graph to inspect. |
| `--workspace` | text | optional | not set | Open a workspace across one or more graphs. |
| `--state-root` | Path | optional | not set | Explicit private Oparel state root; defaults to .oparel in the current directory. |
| `--system` | text | optional; repeatable | not set | Include a system; repeat to include multiple systems. |
| `--graph` | text | optional; repeatable | not set | Limit the scope to a graph; repeat to include multiple graphs. |
| `--area` | text | optional; repeatable | not set | Limit to an area (NAME or SYSTEM:NAME); repeat for a union. |
| `--schema` | text | optional; repeatable | not set | Limit to a schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Limit to a zone (NAME or SYSTEM:NAME); repeat for a union. |
| `--lineage` | text | optional; repeatable | not set | Lineage document to include; repeat for multiple documents. |
| `--focus` | text | optional; repeatable | not set | Open one saved report or cube focus; repeat to combine focuses. |
| `--edit` | flag | optional | `False` | Allow explicit changes to texts, grains, joins, and data flows. |
| `--port` | int | optional | `0` | Loopback port; 0 selects a free port. |
| `--no-open` | flag | optional | `False` | Do not open the browser automatically. |
| `--families` | text; `confirmed_only`, `include_candidates` | optional | not set | Family inclusion/display policy. |
| `--search-mode` | text; `lexical`, `bm25`, `vector`, `hybrid` | optional | `bm25` | Local metadata search mode; BM25 needs no model index. |
| `--model` | Path | optional | not set | Local embedding model path. |
| `--threads` | int | optional | not set | Local model thread count. |
| `--anomaly, --observe` | flag | optional | `False` | Load opt-in observation & anomaly signals from .oparel/anomaly/ into the browser. |
| `--anomaly-dir` | Path | optional | not set | Explicit directory of <graph>.signals.json sidecars (implies --anomaly). |

**Result:** Local server startup information; the process serves the browser until stopped.

CLI entry point and delegated output renderers: [src/oparel/cli/ui.py](../src/oparel/cli/ui.py).

## mcp

**MCP server.** Serve Oparel's metadata, retrieval, grounding, and lineage tools over MCP.

Requires an explicit --state-root (or OPAREL_STATE_ROOT) and the optional oparel[mcp] dependency. Defaults to the read-only meta profile; --profile meta-write adds draft annotation proposals while protecting reviewed state.

Contract and workflow: [mcp.md](contracts.md).

Example:

```bash
oparel mcp serve --state-root /path/to/.oparel --workspace enterprise
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel mcp serve`](#oparel-mcp-serve) | Run the Oparel MCP server bound to an explicit state root. |

### oparel mcp serve

Run the Oparel MCP server bound to an explicit state root.

**Syntax**

```text
oparel mcp serve [-h] [--state-root STATE_ROOT] [--transport {stdio,streamable-http}]
                        [--host HOST] [--port PORT] [--profile {meta,meta-write}]
                        [--workspace WORKSPACE]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--state-root` | Path | optional | not set | Explicit Oparel state directory (required unless OPAREL_STATE_ROOT is set; never falls back implicitly to CWD .oparel). |
| `--transport` | text; `stdio`, `streamable-http` | optional | `stdio` | MCP transport protocol (default: stdio). |
| `--host` | text | optional | `127.0.0.1` | Bind host for streamable-http transport (default: 127.0.0.1). |
| `--port` | int | optional | `8770` | Bind port for streamable-http transport (default: 8770). |
| `--profile` | text; `meta`, `meta-write` | optional | `meta` | Tool profile: read-only `meta` (default) or `meta-write` (adds draft annotations). |
| `--workspace` | text | optional | not set | Optional default workspace name for scoped search, context, and grounding calls. |

**Result:** Runs an MCP server over stdio or streamable-http until stopped. Tool responses are structured JSON with explicit truncation metadata and structured errors.

CLI entry point and delegated output renderers: [src/oparel/cli/mcp.py](../src/oparel/cli/mcp.py).

## lineage

**Static and runtime lineage.** Describe data dependencies, analyze definitions, trace upstream origins, and record observed executions.

Build consumes canonical input rather than extracting a scheduler itself. Analyze can use a provider, optional local SQLGlot, or SQLGlot with provider fallback; every path persists drafts. Next/apply supports harness-authored proposals. Runtime imports store caller observations separately from reusable static ETL definitions.

Contract and workflow: [static-lineage.md](static-lineage.md).

Example:

```bash
oparel lineage show sales-etl --view status --format json
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel lineage build`](#oparel-lineage-build) | Create or refresh lineage from a canonical input file. |
 | [`oparel lineage import-dbt`](#oparel-lineage-import-dbt) | Import declared dbt manifest v12 dependencies without SQL analysis. |
 | [`oparel lineage show`](#oparel-lineage-show) | Show the document, process, table, or coverage projection. |
 | [`oparel lineage import-runtime`](#oparel-lineage-import-runtime) | Import one immutable, sanitized runtime query run. |
 | [`oparel lineage show-runtime`](#oparel-lineage-show-runtime) | Show one sanitized runtime-lineage run. |
 | [`oparel lineage list-runtime`](#oparel-lineage-list-runtime) | List sanitized runtime-lineage runs. |
 | [`oparel lineage trace-runtime`](#oparel-lineage-trace-runtime) | Trace a successful runtime call to its graph-bound source inputs. |
 | [`oparel lineage next`](#oparel-lineage-next) | Return the next source-analysis task for the current coding agent. |
 | [`oparel lineage apply`](#oparel-lineage-apply) | Apply one coding-agent workfile as draft lineage. |
 | [`oparel lineage analyze`](#oparel-lineage-analyze) | Analyze complete definitions with a provider or optional local SQLGlot. |
 | [`oparel lineage review`](#oparel-lineage-review) | List or decide draft lineage items. |
 | [`oparel lineage find`](#oparel-lineage-find) | Find report, semantic, procedure, table, or field references. |
 | [`oparel lineage upstream`](#oparel-lineage-upstream) | Trace one reference backwards through all selected lineage documents. |
 | [`oparel lineage trace`](#oparel-lineage-trace) | Trace one reference upstream, downstream (impact) or both; compact by default. |
 | [`oparel lineage downstream`](#oparel-lineage-downstream) | Shortcut for `lineage trace REF --direction down`: what this reference feeds. |
 | [`oparel lineage columns`](#oparel-lineage-columns) | List the columns of one table: what fills each one, how, and where it is written. |
 | [`oparel lineage batch`](#oparel-lineage-batch) | Trace many references over one loaded network; one chain line per reference. |
 | [`oparel lineage connect`](#oparel-lineage-connect) | State by hand that a table or column feeds another; undoes `disconnect`. |
 | [`oparel lineage disconnect`](#oparel-lineage-disconnect) | Take a connection out of every trace, whoever found it; undoes `connect`. |
 | [`oparel lineage edits`](#oparel-lineage-edits) | List every connection made or taken out by hand. |
 | [`oparel lineage add-job`](#oparel-lineage-add-job) | Add a human-authored procedure or script to a manual lineage overlay. |
 | [`oparel lineage add-hop`](#oparel-lineage-add-hop) | Add a human-authored source-to-target hop through a manual job. |

### oparel lineage build

Create or refresh lineage from a canonical input file.

Requires canonical lineage input containing definitions and observations. SQL Agent order, nested procedure calls, and physical reads/writes are different evidence and must be represented accordingly.

**Syntax**

```text
oparel lineage build [-h] --source SOURCE [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--source` | Path | required | not set | Input source: file, logical source, or reference as specified by this command. See its linked contract. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage import-dbt

Import declared dbt manifest v12 dependencies without SQL analysis.

Imports model/source declarations from dbt manifest v12 through the same build/refresh path. No dbt installation, SQLGlot or provider is used. Catalog mappings are explicit; ephemeral models stay logical. This does not prove execution or column lineage. See dbt-lineage.md for capabilities, limits and tests.

**Syntax**

```text
oparel lineage import-dbt [-h] --manifest MANIFEST [--catalog-map FROM=TO]
                                 [--format {text,json}]
                                 name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--manifest` | Path | required | not set | Path to the dbt manifest v12 JSON artifact; read locally without running dbt. |
| `--catalog-map` | text | optional; repeatable | `[]` | Explicit database/catalog name mapping; repeat for multiple catalogs. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage show

Show the document, process, table, or coverage projection.

**Syntax**

```text
oparel lineage show [-h] [--view {document,process,status,tables}] [--format {text,json}]
                           name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--view` | text; `document`, `process`, `status`, `tables` | optional | `document` | Output projection. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage import-runtime

Import one immutable, sanitized runtime query run.

Requires a complete runtime-lineage input with exact graph revision and resolvable inputs. Imports are create-only. Successful execution does not validate a relationship or certify the caller's metrics.

**Syntax**

```text
oparel lineage import-runtime [-h] --source SOURCE [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | New local runtime-lineage name. |
| `--source` | Path | required | not set | Input source: file, logical source, or reference as specified by this command. See its linked contract. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage show-runtime

Show one sanitized runtime-lineage run.

**Syntax**

```text
oparel lineage show-runtime [-h] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage list-runtime

List sanitized runtime-lineage runs.

**Syntax**

```text
oparel lineage list-runtime [-h] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage trace-runtime

Trace a successful runtime call to its graph-bound source inputs.

**Syntax**

```text
oparel lineage trace-runtime [-h] [--format {text,json}] name call_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `call_id` | text | required | not set | Recorded runtime call identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage next

Return the next source-analysis task for the current coding agent.

**Syntax**

```text
oparel lineage next [-h] --source SOURCE name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--source` | Path | required | not set | Input source: file, logical source, or reference as specified by this command. See its linked contract. |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage apply

Apply one coding-agent workfile as draft lineage.

**Syntax**

```text
oparel lineage apply [-h] --source SOURCE --input INPUT [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--source` | Path | required | not set | Input source: file, logical source, or reference as specified by this command. See its linked contract. |
| `--input` | text | required | not set | Proposal JSON file or '-' for stdin. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage analyze

Analyze complete definitions with a provider or optional local SQLGlot.

The sqlglot strategy is local and provider-free. Auto runs SQLGlot first and sends each unresolved definition in full to the provider. Provider requests remain sequential per definition, followed by --review-passes audit requests; this is not a provider batch API. Compatible provider-cache entries can be reused. Failed work remains visible and every accepted result stays draft.

**Syntax**

```text
oparel lineage analyze [-h] --source SOURCE [--analyzer ANALYZER] [--provider PROVIDER]
                              [--dialect DIALECT] [--model MODEL] [--timeout TIMEOUT]
                              [--retry RETRY] [--review-passes REVIEW_PASSES] [--limit LIMIT]
                              [--definition DEFINITIONS] [--max-output-tokens MAX_OUTPUT_TOKENS]
                              [--reasoning-effort {none,minimal,low,medium,high,xhigh}]
                              [--format {text,json}]
                              name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--source` | Path | required | not set | Input source: file, logical source, or reference as specified by this command. See its linked contract. |
| `--analyzer` | text | optional | `llm` | llm (the provider), an installed static analyzer such as sqlglot, or auto (sqlglot, then the provider). |
| `--provider` | text | optional | not set | Configured provider profile. |
| `--dialect` | text | optional | not set | Explicit SQLGlot dialect for definitions whose language is ambiguous. |
| `--model` | text | optional | not set | Model override. |
| `--timeout` | float | optional | `180.0` | Timeout in seconds. |
| `--retry` | int | optional | `1` | Additional retry/correction attempts. |
| `--review-passes` | int | optional | `1` | Additional provider audit passes. |
| `--limit` | int | optional | not set | Maximum number of items for this operation. |
| `--definition` | text | optional; repeatable | not set | Analyze only this exact definition ID, external ID, name, or qualified name. |
| `--max-output-tokens` | int | optional | not set | Provider output-token bound. |
| `--reasoning-effort` | text; `none`, `minimal`, `low`, `medium`, `high`, `xhigh` | optional | not set | Provider reasoning-effort hint. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage review

List or decide draft lineage items.

**Syntax**

```text
oparel lineage review [-h] [--decision {validate,reject}] [--reason REASON]
                             [--state {draft,review_required,validated,rejected}]
                             [--format {text,json}]
                             name [item_id]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `item_id` | text | optional; optional positional | not set | Item identifier; omit only where listing is supported. |
| `--decision` | text; `validate`, `reject` | optional | not set | Review decision. |
| `--reason` | text | optional | not set | Human-readable reason for the decision or mutation. |
| `--state` | text; `draft`, `review_required`, `validated`, `rejected` | optional; repeatable | not set | Selected review state. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage find

Find report, semantic, procedure, table, or field references.

**Syntax**

```text
oparel lineage find [-h] [--lineage LINEAGES] [--graph GRAPHS] [--source SOURCES]
                           [--workspace WORKSPACE] [--no-auto-catalog] [--limit LIMIT]
                           [--mode {lexical,bm25,vector,hybrid}] [--model MODEL_PATH]
                           [--threads N_THREADS] [--format {text,json}]
                           query
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `query` | text | required | not set | Search or analytical question text. |
| `--lineage` | text | optional; repeatable | not set | Lineage document to read; repeatable. Default: all local lineage documents. |
| `--graph` | text | optional; repeatable | not set | Catalog graph to resolve references against; repeatable. |
| `--source` | text | optional; repeatable | not set | A lineage or graph name, classified automatically; force with lineage:/graph:. |
| `--workspace` | text | optional | not set | Add every graph of this workspace. |
| `--no-auto-catalog` | flag | optional | `True` | Without --lineage/--graph, do not add the graphs the lineage documents name. |
| `--limit` | int | optional | `20` | Maximum number of items for this operation. |
| `--mode` | text; `lexical`, `bm25`, `vector`, `hybrid` | optional | `lexical` | Mode for this command; allowed values are listed separately. |
| `--model` | Path | optional | not set | Local embedding model path. |
| `--threads` | int | optional | not set | Local model thread count. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage upstream

Trace one reference backwards through all selected lineage documents.

Same-named objects only stop a trace that depends on them. They are settled only by identity the referring document declares, and the trace warns when that happened; otherwise the error lists the candidates. --view compact lists each node once and each edge as one short row, omits empty fields and prints JSON on one line; see the compact projection in contracts.md. A lineage name passed as --graph (or a graph as --lineage) fails with invalid_graph_role / invalid_lineage_role and the corrected source lists.

**Syntax**

```text
oparel lineage upstream [-h] [--lineage LINEAGES] [--graph GRAPHS] [--source SOURCES]
                               [--workspace WORKSPACE] [--no-auto-catalog] [--max-hops MAX_HOPS]
                               [--state {draft,review_required,validated}] [--view {full,compact}]
                               [--budget-tokens N] [--cursor TOKEN] [--format {text,json,pretty}]
                               reference
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `reference` | text | required | not set | Exact reference to inspect or trace. |
| `--lineage` | text | optional; repeatable | not set | Lineage document to read; repeatable. Default: all local lineage documents. |
| `--graph` | text | optional; repeatable | not set | Catalog graph to resolve references against; repeatable. |
| `--source` | text | optional; repeatable | not set | A lineage or graph name, classified automatically; force with lineage:/graph:. |
| `--workspace` | text | optional | not set | Add every graph of this workspace. |
| `--no-auto-catalog` | flag | optional | `True` | Without --lineage/--graph, do not add the graphs the lineage documents name. |
| `--max-hops` | int | optional | `12` | Maximum traversal/expansion depth. |
| `--state` | text; `draft`, `review_required`, `validated` | optional; repeatable | not set | Selected review state. |
| `--view` | text; `full`, `compact` | optional | `full` | full: the complete record (default). compact: each node once, edges as short rows, empty fields omitted; JSON is printed on one line. |
| `--budget-tokens` | int | optional | not set | Fit the compact JSON into about N tokens (4 characters each): evidence, then descriptions, then the last rows are dropped, and next.cursor returns the rest. |
| `--cursor` | text | optional | not set | Continue after the previous page: pass its next.cursor unchanged. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage trace

Trace one reference upstream, downstream (impact) or both; compact by default.

Defaults to the compact view. Without --lineage it reads every local lineage document and, without --graph, the graphs their qualified references name; the resolution block says what was chosen. --direction down lists impacts (what the reference feeds); both marks downstream rows with dir=down. Freshness reports when each graph in the answer was last read; staleness stays unverified.

**Syntax**

```text
oparel lineage trace [-h] [--direction {up,down,both}] [--lineage LINEAGES] [--graph GRAPHS]
                            [--source SOURCES] [--workspace WORKSPACE] [--no-auto-catalog]
                            [--max-hops MAX_HOPS] [--state {draft,review_required,validated}]
                            [--view {compact,full}] [--budget-tokens N] [--cursor TOKEN]
                            [--format {text,json,pretty}]
                            reference
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `reference` | text | required | not set | Exact reference to inspect or trace. |
| `--direction` | text; `up`, `down`, `both` | optional | `up` | up (sources), down (impact) or both. |
| `--lineage` | text | optional; repeatable | not set | Lineage document to read; repeatable. Default: all local lineage documents. |
| `--graph` | text | optional; repeatable | not set | Catalog graph to resolve references against; repeatable. |
| `--source` | text | optional; repeatable | not set | A lineage or graph name, classified automatically; force with lineage:/graph:. |
| `--workspace` | text | optional | not set | Add every graph of this workspace. |
| `--no-auto-catalog` | flag | optional | `True` | Without --lineage/--graph, do not add the graphs the lineage documents name. |
| `--max-hops` | int | optional | `12` | Maximum traversal/expansion depth. |
| `--state` | text; `draft`, `review_required`, `validated` | optional; repeatable | not set | Selected review state. |
| `--view` | text; `compact`, `full` | optional | `compact` | compact (default): nodes once, short edge rows. full: complete JSON record. |
| `--budget-tokens` | int | optional | not set | Fit the compact JSON into about N tokens (4 characters each): evidence, then descriptions, then the last rows are dropped, and next.cursor returns the rest. |
| `--cursor` | text | optional | not set | Continue after the previous page: pass its next.cursor unchanged. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage downstream

Shortcut for `lineage trace REF --direction down`: what this reference feeds.

**Syntax**

```text
oparel lineage downstream [-h] [--lineage LINEAGES] [--graph GRAPHS] [--source SOURCES]
                                 [--workspace WORKSPACE] [--no-auto-catalog] [--max-hops MAX_HOPS]
                                 [--state {draft,review_required,validated}] [--view {compact,full}]
                                 [--budget-tokens N] [--cursor TOKEN] [--format {text,json,pretty}]
                                 reference
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `reference` | text | required | not set | Exact reference to inspect or trace. |
| `--lineage` | text | optional; repeatable | not set | Lineage document to read; repeatable. Default: all local lineage documents. |
| `--graph` | text | optional; repeatable | not set | Catalog graph to resolve references against; repeatable. |
| `--source` | text | optional; repeatable | not set | A lineage or graph name, classified automatically; force with lineage:/graph:. |
| `--workspace` | text | optional | not set | Add every graph of this workspace. |
| `--no-auto-catalog` | flag | optional | `True` | Without --lineage/--graph, do not add the graphs the lineage documents name. |
| `--max-hops` | int | optional | `12` | Maximum traversal/expansion depth. |
| `--state` | text; `draft`, `review_required`, `validated` | optional; repeatable | not set | Selected review state. |
| `--view` | text; `compact`, `full` | optional | `compact` | compact (default): nodes once, short edge rows. full: complete JSON record. |
| `--budget-tokens` | int | optional | not set | Fit the compact JSON into about N tokens (4 characters each): evidence, then descriptions, then the last rows are dropped, and next.cursor returns the rest. |
| `--cursor` | text | optional | not set | Continue after the previous page: pass its next.cursor unchanged. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage columns

List the columns of one table: what fills each one, how, and where it is written.

**Syntax**

```text
oparel lineage columns [-h] [--lineage LINEAGES] [--graph GRAPHS] [--source SOURCES]
                              [--workspace WORKSPACE] [--no-auto-catalog]
                              [--state {draft,review_required,validated}]
                              [--format {text,json,pretty,csv}]
                              reference
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `reference` | text | required | not set | Table, view or one column of it. |
| `--lineage` | text | optional; repeatable | not set | Lineage document to read; repeatable. Default: all local lineage documents. |
| `--graph` | text | optional; repeatable | not set | Catalog graph to resolve references against; repeatable. |
| `--source` | text | optional; repeatable | not set | A lineage or graph name, classified automatically; force with lineage:/graph:. |
| `--workspace` | text | optional | not set | Add every graph of this workspace. |
| `--no-auto-catalog` | flag | optional | `True` | Without --lineage/--graph, do not add the graphs the lineage documents name. |
| `--state` | text; `draft`, `review_required`, `validated` | optional; repeatable | not set | Selected review state. |
| `--format` | text; `text`, `json`, `pretty`, `csv` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage batch

Trace many references over one loaded network; one chain line per reference.

Builds the lineage network once for all references and prints one chain per reference (stored objects by distance, jobs counted in summary.jobs). A reference that cannot be traced is reported under errors and does not stop the others.

**Syntax**

```text
oparel lineage batch [-h] [--direction {up,down,both}] [--lineage LINEAGES] [--graph GRAPHS]
                            [--source SOURCES] [--workspace WORKSPACE] [--no-auto-catalog]
                            [--max-hops MAX_HOPS] [--state {draft,review_required,validated}]
                            [--format {text,json,pretty}]
                            REFERENCE [REFERENCE ...]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `references` | text | required; multiple values (+) | not set | Exact references to trace, one network for all. |
| `--direction` | text; `up`, `down`, `both` | optional | `up` | up (sources), down (impact) or both. |
| `--lineage` | text | optional; repeatable | not set | Lineage document to read; repeatable. Default: all local lineage documents. |
| `--graph` | text | optional; repeatable | not set | Catalog graph to resolve references against; repeatable. |
| `--source` | text | optional; repeatable | not set | A lineage or graph name, classified automatically; force with lineage:/graph:. |
| `--workspace` | text | optional | not set | Add every graph of this workspace. |
| `--no-auto-catalog` | flag | optional | `True` | Without --lineage/--graph, do not add the graphs the lineage documents name. |
| `--max-hops` | int | optional | `12` | Maximum traversal/expansion depth. |
| `--state` | text; `draft`, `review_required`, `validated` | optional; repeatable | not set | Selected review state. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage connect

State by hand that a table or column feeds another; undoes `disconnect`.

**Syntax**

```text
oparel lineage connect [-h] [--file FILE] [--note NOTE] [--graph GRAPHS] [--in NAME]
                              [--format {text,json}] [--via VIA] [--transform {copy,expression}]
                              [--code FILE:LINES] [--same-columns] [--allow-unknown] [--draft]
                              [source] [target]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `source` | text | optional; optional positional | not set | Table, view or column that feeds the target. |
| `target` | text | optional; optional positional | not set | Table, view or column that is fed. |
| `--file` | Path | optional | not set | CSV with the columns source and target, optionally via, note, transform and code. `-` reads stdin. |
| `--note` | text | optional | not set | How the value is made, or why. Shown as the rule of a column. |
| `--graph` | text | optional; repeatable | not set | Look names up only in this graph; repeatable. Default: all graphs. |
| `--in` | text | optional | `manual` | Manual lineage that stores the edit (default: manual). |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |
| `--via` | text | optional | not set | What moves the data, such as a tool or job. Shown in traces. |
| `--transform` | text; `copy`, `expression` | optional | not set | How the column gets its value: taken over unchanged, or computed. |
| `--code` | text | optional | not set | Where the value is made, such as load.py:237 or load.sql:12-18. |
| `--same-columns` | flag | optional | `False` | Also connect every column of the source to the target column of the same name. |
| `--allow-unknown` | flag | optional | `False` | Accept names that no graph or lineage has, such as a file or an API. |
| `--draft` | flag | optional | `False` | Leave the connection open for review. Use this for a suggestion of an agent. |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage disconnect

Take a connection out of every trace, whoever found it; undoes `connect`.

**Syntax**

```text
oparel lineage disconnect [-h] [--file FILE] [--note NOTE] [--graph GRAPHS] [--in NAME]
                                 [--format {text,json}]
                                 [source] [target]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `source` | text | optional; optional positional | not set | Table, view or column that feeds the target. |
| `target` | text | optional; optional positional | not set | Table, view or column that is fed. |
| `--file` | Path | optional | not set | CSV with the columns source and target, optionally via, note, transform and code. `-` reads stdin. |
| `--note` | text | optional | not set | How the value is made, or why. Shown as the rule of a column. |
| `--graph` | text | optional; repeatable | not set | Look names up only in this graph; repeatable. Default: all graphs. |
| `--in` | text | optional | `manual` | Manual lineage that stores the edit (default: manual). |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage edits

List every connection made or taken out by hand.

**Syntax**

```text
oparel lineage edits [-h] [--draft] [--format {text,json}] [table]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `table` | text | optional; optional positional | not set | Only connections into or out of this table. Default: all. |
| `--draft` | flag | optional | `False` | Only suggestions that nobody has confirmed. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage add-job

Add a human-authored procedure or script to a manual lineage overlay.

**Syntax**

```text
oparel lineage add-job [-h] --kind {procedure,script} --job-name JOB_NAME --qualified-name
                              QUALIFIED_NAME --language LANGUAGE --source-reference SOURCE_REFERENCE
                              --description DESCRIPTION [--format {text,json}]
                              name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Manual lineage overlay name; created if missing. |
| `--kind` | text; `procedure`, `script` | required | not set | Artifact/operation kind. |
| `--job-name` | text | required | not set | Job display name. |
| `--qualified-name` | text | required | not set | Fully qualified definition name. |
| `--language` | text | required | not set | Source language. |
| `--source-reference` | text | required | not set | Reference to the source evidence. |
| `--description` | text | required | not set | Description stored with this artifact. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

### oparel lineage add-hop

Add a human-authored source-to-target hop through a manual job.

**Syntax**

```text
oparel lineage add-hop [-h] --job JOB --source SOURCE --target TARGET --operation
                              {delete,insert,merge,select_into,truncate,update}
                              [--role {audit,business_data,control,deduplication,filter,lookup,unknown}]
                              --evidence-reference EVIDENCE_REFERENCE --reason REASON
                              [--line-start LINE_START] [--line-end LINE_END] [--format {text,json}]
                              name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Existing manual lineage overlay name. |
| `--job` | text | required | not set | Job ID or qualified name. |
| `--source` | text | required | not set | Input source: file, logical source, or reference as specified by this command. See its linked contract. |
| `--target` | text | required | not set | Target object, field, or reference. |
| `--operation` | text; `delete`, `insert`, `merge`, `select_into`, `truncate`, `update` | required | not set | Logical operation kind. |
| `--role` | text; `audit`, `business_data`, `control`, `deduplication`, `filter`, `lookup`, `unknown` | optional | `business_data` | Semantic role. |
| `--evidence-reference` | text | required | not set | Evidence identifier/reference. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--line-start` | int | optional | `1` | First evidence line. |
| `--line-end` | int | optional | `1` | Last evidence line. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** The selected lineage document/projection, provider-run result, task/proposal result, review list/decision, or upstream trace. The exact envelope depends on the verb and --view. next returns a task or a completed/no-task outcome.

CLI entry point and delegated output renderers: [src/oparel/cli/lineage.py](../src/oparel/cli/lineage.py).

## semantic

**Imported semantic models.** Import and inspect external semantic definitions and their bindings to graph objects.

Connect detects the layer and stores its physical baseline. Sync previews changes by default. Writing requires --apply with explicit approval or an apply policy. Imported values retain their own review state.

Contract and workflow: [semantic-imports.md](contracts.md#semantic-model-imports).

Example:

```bash
oparel semantic list
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel semantic adapter`](#oparel-semantic-adapter) | Exchange a staging file with a trusted executable. |
 | [`oparel semantic connect`](#oparel-semantic-connect) | Detect a semantic layer and bind it to the active graph or workspace. |
 | [`oparel semantic sync`](#oparel-semantic-sync) | Preview semantic changes, or apply verified updates with explicit authorization. |
 | [`oparel semantic drift`](#oparel-semantic-drift) | Show physical changes since connect. |
 | [`oparel semantic policy`](#oparel-semantic-policy) | Inspect a named policy. |
 | [`oparel semantic init-mapping`](#oparel-semantic-init-mapping) | Create a sibling mapping for CSV, JSON, XML or Markdown. |
 | [`oparel semantic formats`](#oparel-semantic-formats) | List supported semantic formats. |
 | [`oparel semantic import`](#oparel-semantic-import) | Import a semantic model (optionally bound to one Oparel graph). |
 | [`oparel semantic list`](#oparel-semantic-list) | List saved semantic imports. |
 | [`oparel semantic show`](#oparel-semantic-show) | Show one normalized semantic import. |
 | [`oparel semantic bind`](#oparel-semantic-bind) | Bind or rebind an import to a graph or override. |
 | [`oparel semantic edit`](#oparel-semantic-edit) | Overlay description or synonym corrections without changing the source snapshot. |
 | [`oparel semantic review`](#oparel-semantic-review) | Record a review state on an imported target. |
 | [`oparel semantic plan`](#oparel-semantic-plan) | Preview a three-way refresh from source origin. |
 | [`oparel semantic propose`](#oparel-semantic-propose) | Generate and verify a documentation writeback proposal for source files. |
 | [`oparel semantic apply`](#oparel-semantic-apply) | Apply a verified writeback proposal after explicit approval. |
 | [`oparel semantic export`](#oparel-semantic-export) | Export a normalized semantic import to another format with a loss report. |
 | [`oparel semantic compare`](#oparel-semantic-compare) | Compare two semantic imports format-neutrally. |
 | [`oparel semantic impact`](#oparel-semantic-impact) | Trace which imported metrics a field/object change or observe finding may touch. |
 | [`oparel semantic run`](#oparel-semantic-run) | Observe, preview or apply updates across semantic imports. |

### oparel semantic adapter

Exchange a staging file with a trusted executable.

**Syntax**

```text
oparel semantic adapter [-h] [--approval APPROVAL] [--format {text,json}]
                               {pull,push} program path
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `action` | text; `pull`, `push` | required | not set | Action permitted by the current run phase. |
| `program` | Path | required | not set | Trusted adapter executable path. |
| `path` | Path | required | not set | Local input/output path for this command. |
| `--approval` | text | optional | not set | Required approval for push. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic connect

Detect a semantic layer and bind it to the active graph or workspace.

**Syntax**

```text
oparel semantic connect [-h] [--name NAME] [--source-format SOURCE_FORMAT] [--unbound]
                               [--graph GRAPH] [--workspace WORKSPACE] [--format {text,json}]
                               source
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `source` | Path | required | not set | Input source: file, logical source, or reference as specified by this command. See its linked contract. |
| `--name` | text | optional | not set | Name of the resource operated on by this command; see the command purpose. |
| `--source-format` | text | optional | not set | Override semantic format detection. |
| `--unbound` | flag | optional | `False` | Import without a graph. |
| `--graph` | text | optional | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--workspace` | text | optional | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic sync

Preview semantic changes, or apply verified updates with explicit authorization.

**Syntax**

```text
oparel semantic sync [-h] [--apply | --dry-run] [--policy POLICY | --approval APPROVAL]
                            [--graph GRAPH] [--workspace WORKSPACE] [--format {text,json}]
                            [name]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | optional; optional positional | not set | Defaults to all layers in the active scope. |
| `--apply` | flag | optional | `False` | Write and re-read approved changes. |
| `--dry-run` | flag | optional | `False` | Preview only (default). |
| `--policy` | text | optional | not set | Named policy, e.g. auto-safe. |
| `--approval` | text | optional | not set | Preview manual edits or authorize them with --apply. |
| `--graph` | text | optional | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--workspace` | text | optional | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

Mutually exclusive: `--apply`, `--dry-run`.

Mutually exclusive: `--policy`, `--approval`.

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic drift

Show physical changes since connect.

**Syntax**

```text
oparel semantic drift [-h] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic policy

Inspect a named policy.

**Syntax**

```text
oparel semantic policy [-h] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic init-mapping

Create a sibling mapping for CSV, JSON, XML or Markdown.

**Syntax**

```text
oparel semantic init-mapping [-h] [--format {text,json}] source
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `source` | Path | required | not set | Input source: file, logical source, or reference as specified by this command. See its linked contract. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic formats

List supported semantic formats.

**Syntax**

```text
oparel semantic formats [-h] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic import

Import a semantic model (optionally bound to one Oparel graph).

**Syntax**

```text
oparel semantic import [-h] [--graph GRAPH] --source SOURCE [--source-format SEMANTIC_FORMAT]
                              [--replace] [--format {text,json}]
                              name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--graph` | text | optional | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--source` | Path | required | not set | Input source: file, logical source, or reference as specified by this command. See its linked contract. |
| `--source-format` | text | optional | `ossie` | Semantic input format. |
| `--replace` | flag | optional | `False` | Replace an existing named definition/document where supported. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic list

List saved semantic imports.

**Syntax**

```text
oparel semantic list [-h] [--graph GRAPH] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--graph` | text | optional | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic show

Show one normalized semantic import.

**Syntax**

```text
oparel semantic show [-h] [--include-source] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--include-source` | flag | optional | `False` | Include supported source details in output. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic bind

Bind or rebind an import to a graph or override.

**Syntax**

```text
oparel semantic bind [-h] [--graph GRAPH] [--unbound] [--target TARGET_ID] [--to GRAPH_ID]
                            [--keep-unbound] [--clear] [--reason REASON] [--revision REVISION]
                            [--format {text,json}]
                            name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--graph` | text | optional | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--unbound` | flag | optional | `False` | Detach the import from every graph. |
| `--target` | text | optional | not set | Target identifier. |
| `--to` | text | optional | not set | Graph node ID the --target is pinned to (scoped override). |
| `--keep-unbound` | flag | optional | `False` | Record that --target stays unbound in this graph. |
| `--clear` | flag | optional | `False` | Remove the override recorded for --target. |
| `--reason` | text | optional | not set | Human-readable reason for the decision or mutation. |
| `--revision` | text | optional | not set | Revision pin for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic edit

Overlay description or synonym corrections without changing the source snapshot.

**Syntax**

```text
oparel semantic edit [-h] --input INPUT --reason REASON [--revision REVISION]
                            [--format {text,json}]
                            name target_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `target_id` | text | required | not set | Target identifier. |
| `--input` | text | required | not set | Patch JSON file or '-' for stdin. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--revision` | text | optional | not set | Revision pin for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic review

Record a review state on an imported target.

**Syntax**

```text
oparel semantic review [-h] --state {validated,rejected,unreviewed} --reviewer REVIEWER
                              --reason REASON [--revision REVISION] [--format {text,json}]
                              name target_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `target_id` | text | required | not set | Target identifier. |
| `--state` | text; `validated`, `rejected`, `unreviewed` | required | not set | Selected review state. |
| `--reviewer` | text | required | not set | Identity recorded with the review. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--revision` | text | optional | not set | Revision pin for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic plan

Preview a three-way refresh from source origin.

**Syntax**

```text
oparel semantic plan [-h] [--source SOURCE] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--source` | Path | optional | not set | Input source: file, logical source, or reference as specified by this command. See its linked contract. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic propose

Generate and verify a documentation writeback proposal for source files.

**Syntax**

```text
oparel semantic propose [-h] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic apply

Apply a verified writeback proposal after explicit approval.

**Syntax**

```text
oparel semantic apply [-h] --proposal PROPOSAL --approval APPROVAL [--format {text,json}]
                             name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--proposal` | text | required | not set | Proposal ID returned by propose. |
| `--approval` | text | required | not set | Non-empty approval note recorded with the write. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic export

Export a normalized semantic import to another format with a loss report.

**Syntax**

```text
oparel semantic export [-h] --target-format {apache-ossie,cube,snowflake} [--output OUTPUT]
                              [--include-content] [--format {text,json}]
                              name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--target-format` | text; `apache-ossie`, `cube`, `snowflake` | required | not set | Format to export to. |
| `--output` | Path | optional | not set | Directory to write the exported files to. |
| `--include-content` | flag | optional | `False` | Include the exported file content in the printed payload. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic compare

Compare two semantic imports format-neutrally.

**Syntax**

```text
oparel semantic compare [-h] [--format {text,json}] left right
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `left` | text | required | not set | First comparison input. |
| `right` | text | required | not set | Second comparison input. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic impact

Trace which imported metrics a field/object change or observe finding may touch.

**Syntax**

```text
oparel semantic impact [-h] --graph GRAPH [--field FIELD] [--object OBJECT] [--from-observe]
                              [--as-of AS_OF] [--no-lineage] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--field` | text | optional; repeatable | `[]` | Changed column (schema.object.column or node ID); repeatable. |
| `--object` | text | optional; repeatable | `[]` | Changed object (schema.object or node ID); repeatable. |
| `--from-observe` | flag | optional | `False` | Add the objects of the latest observe digest as changed starts. |
| `--as-of` | text | optional | not set | Observe digest date for --from-observe. |
| `--no-lineage` | flag | optional | `False` | Do not widen the starts downstream through stored lineage. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

### oparel semantic run

Observe, preview or apply updates across semantic imports.

**Syntax**

```text
oparel semantic run [-h] [--workspace WORKSPACE] [--graph GRAPH] [--name NAME]
                           [--mode {observe,propose,apply}] [--policy POLICY] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--workspace` | text | optional | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--graph` | text | optional | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--name` | text | optional; repeatable | `[]` | Name of the resource operated on by this command; see the command purpose. |
| `--mode` | text; `observe`, `propose`, `apply` | optional | `observe` | Mode for this command; allowed values are listed separately. |
| `--policy` | text | optional | not set | Policy name for propose or apply mode. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Import, binding, policy, mapping or exchange details. Drift lists physical changes and affected metrics. Sync reports a diff, skipped changes and any apply receipt.

CLI entry point and delegated output renderers: [src/oparel/cli/semantic.py](../src/oparel/cli/semantic.py).

## entity

**Entity-resolution candidates.** Inspect and review evidence that different representations may denote the same entity.

Imports and reviews persist entity artifacts. Candidate retrieval is separate from trusted physical joins. Entity resolution is not an automatic merge of source records.

Contract and workflow: [entity-resolution-candidates.md](contracts.md#entity-resolution-candidates).

Example:

```bash
oparel entity --help
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel entity import`](#oparel-entity-import) | Import one sanitized, graph-bound candidate JSON document. |
 | [`oparel entity list`](#oparel-entity-list) | List stored candidates, including rejected review history. |
 | [`oparel entity show`](#oparel-entity-show) | Show one stored candidate. |
 | [`oparel entity find`](#oparel-entity-find) | Offer current confirmed rules or clearly labelled hypotheses. |
 | [`oparel entity resolve`](#oparel-entity-resolve) | Resolve one record key through protected same-object alias groups. |
 | [`oparel entity review`](#oparel-entity-review) | Record one explicit human approval or rejection. |

### oparel entity import

Import one sanitized, graph-bound candidate JSON document.

**Syntax**

```text
oparel entity import [-h] --source SOURCE [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--source` | text | required | not set | JSON path or '-' for stdin. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Sanitized entity candidate records, resolution results, or a review result. Candidate state and effective usage remain visible.

CLI entry point and delegated output renderers: [src/oparel/cli/entity.py](../src/oparel/cli/entity.py).

### oparel entity list

List stored candidates, including rejected review history.

**Syntax**

```text
oparel entity list [-h] [--graph GRAPH] [--state {candidate,reviewed,rejected}]
                          [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--graph` | text | optional | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--state` | text; `candidate`, `reviewed`, `rejected` | optional; repeatable | not set | Review-state selection. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Sanitized entity candidate records, resolution results, or a review result. Candidate state and effective usage remain visible.

CLI entry point and delegated output renderers: [src/oparel/cli/entity.py](../src/oparel/cli/entity.py).

### oparel entity show

Show one stored candidate.

**Syntax**

```text
oparel entity show [-h] [--format {text,json}] candidate_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `candidate_id` | text | required | not set | Candidate identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Sanitized entity candidate records, resolution results, or a review result. Candidate state and effective usage remain visible.

CLI entry point and delegated output renderers: [src/oparel/cli/entity.py](../src/oparel/cli/entity.py).

### oparel entity find

Offer current confirmed rules or clearly labelled hypotheses.

**Syntax**

```text
oparel entity find [-h] [--source-field SOURCE_FIELD] [--target-field TARGET_FIELD]
                          [--mode {confirmed_only,confirmed_then_candidates,include_candidates}]
                          [--format {text,json}]
                          graph
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--source-field` | text | optional | not set | Source field reference. |
| `--target-field` | text | optional | not set | Target field reference. |
| `--mode` | text; `confirmed_only`, `confirmed_then_candidates`, `include_candidates` | optional | `confirmed_then_candidates` | Mode for this command; allowed values are listed separately. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Sanitized entity candidate records, resolution results, or a review result. Candidate state and effective usage remain visible.

CLI entry point and delegated output renderers: [src/oparel/cli/entity.py](../src/oparel/cli/entity.py).

### oparel entity resolve

Resolve one record key through protected same-object alias groups.

**Syntax**

```text
oparel entity resolve [-h] --object OBJECT_REFERENCE --key KEY
                             [--mode {confirmed_only,confirmed_then_candidates,include_candidates}]
                             [--format {text,json}]
                             graph
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--object` | text | required | not set | Qualified object reference. |
| `--key` | text | required | not set | Declared key. |
| `--mode` | text; `confirmed_only`, `confirmed_then_candidates`, `include_candidates` | optional | `confirmed_then_candidates` | Mode for this command; allowed values are listed separately. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Sanitized entity candidate records, resolution results, or a review result. Candidate state and effective usage remain visible.

CLI entry point and delegated output renderers: [src/oparel/cli/entity.py](../src/oparel/cli/entity.py).

### oparel entity review

Record one explicit human approval or rejection.

**Syntax**

```text
oparel entity review [-h] --decision {approve,reject} --reason REASON [--revision REVISION]
                            [--format {text,json}]
                            candidate_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `candidate_id` | text | required | not set | Candidate identifier. |
| `--decision` | text; `approve`, `reject` | required | not set | Review decision. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--revision` | text | optional | not set | Revision pin for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Sanitized entity candidate records, resolution results, or a review result. Candidate state and effective usage remain visible.

CLI entry point and delegated output renderers: [src/oparel/cli/entity.py](../src/oparel/cli/entity.py).

## discovery

**Discovery runs.** Run a bounded hypothesis, observation, and decision protocol for joins, entities, and mappings.

The harness owns probes and data execution. Oparel owns revisioned run state and validates submitted evidence. next supplies allowed_actions; submit must use the current revision. Promotion and human validation are separate operations.

Contract and workflow: [discovery-runs.md](contracts.md#discovery-protocol).

Example:

```bash
oparel discovery next run-01 --format json
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel discovery start`](#oparel-discovery-start) | Start one bounded discovery run. |
 | [`oparel discovery next`](#oparel-discovery-next) | Get the current bounded agent task. |
 | [`oparel discovery submit`](#oparel-discovery-submit) | Submit one structured discovery action. |
 | [`oparel discovery advise`](#oparel-discovery-advise) | Ask the configured provider for metadata-only hypotheses. |
 | [`oparel discovery promote`](#oparel-discovery-promote) | Promote selected joins, an entity match, or a mapping into review. |
 | [`oparel discovery show`](#oparel-discovery-show) | Show one complete sanitized run document. |
 | [`oparel discovery list`](#oparel-discovery-list) | List stored discovery runs. |
 | [`oparel discovery find`](#oparel-discovery-find) | Retrieve selected or explicitly exploratory discovery candidates. |
 | [`oparel discovery coverage`](#oparel-discovery-coverage) | Record or show one aggregate-only query-linked coverage document. |

### oparel discovery start

Start one bounded discovery run.

**Syntax**

```text
oparel discovery start [-h] --graph GRAPH [--source SOURCES] [--question QUESTION]
                              [--preset {quick,balanced,deep}] [--probe-budget PROBE_BUDGET]
                              [--candidate-budget CANDIDATE_BUDGET]
                              [--advisor-provider ADVISOR_PROVIDER] [--logical-endpoints]
                              [--identity-inspection]
                              [--scope-mode {global_population,query_linked_slice}] [--id RUN_ID]
                              [--format {text,json}]
                              {joins,entities,mappings}
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `kind` | text; `joins`, `entities`, `mappings` | required | not set | Artifact/operation kind. |
| `--graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--source` | text | optional; repeatable | not set | Logical source selection. |
| `--question` | text | optional | not set | Goal of the run. |
| `--preset` | text; `quick`, `balanced`, `deep` | optional | `balanced` | Named budget preset. |
| `--probe-budget` | int | optional | not set | Discovery probe budget. |
| `--candidate-budget` | int | optional | not set | Discovery candidate budget. |
| `--advisor-provider` | text | optional | not set | Optional provider used for proposal advice. |
| `--logical-endpoints` | flag | optional | `False` | Opt in to revision-pinned logical join endpoints (v0.3). |
| `--identity-inspection` | flag | optional | `False` | Enable the protected, same-object key/label identity loop. |
| `--scope-mode` | text; `global_population`, `query_linked_slice` | optional | `global_population` | Declare global or question-linked entity-discovery coverage. |
| `--id` | text | optional | not set | Discovery or analysis run identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Revisioned run/task/action results, advice, promotion results, or coverage. next includes allowed actions; submit consumes the current revision. Read status before choosing the next action.

CLI entry point and delegated output renderers: [src/oparel/cli/discovery.py](../src/oparel/cli/discovery.py).

### oparel discovery next

Get the current bounded agent task.

**Syntax**

```text
oparel discovery next [-h] [--format {text,json}] run_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `run_id` | text | required | not set | Discovery or analysis run identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Revisioned run/task/action results, advice, promotion results, or coverage. next includes allowed actions; submit consumes the current revision. Read status before choosing the next action.

CLI entry point and delegated output renderers: [src/oparel/cli/discovery.py](../src/oparel/cli/discovery.py).

### oparel discovery submit

Submit one structured discovery action.

**Syntax**

```text
oparel discovery submit [-h] --expected-revision EXPECTED_REVISION
                               [--actor {coding_agent,human,provider}] --action
                               {complete_run,pause_run,propose_candidate,record_entity_group,record_entity_reflection,record_inventory_page,record_observation,register_identity_inventory,register_mapping_manifest,reject_candidate,resume_run,select_candidate}
                               --source SOURCE [--format {text,json}]
                               run_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `run_id` | text | required | not set | Discovery or analysis run identifier. |
| `--expected-revision` | text | required | not set | Exact current revision required for the write. |
| `--actor` | text; `coding_agent`, `human`, `provider` | optional | `coding_agent` | Actor identity for the operation. |
| `--action` | text; `complete_run`, `pause_run`, `propose_candidate`, `record_entity_group`, `record_entity_reflection`, `record_inventory_page`, `record_observation`, `register_identity_inventory`, `register_mapping_manifest`, `reject_candidate`, `resume_run`, `select_candidate` | required | not set | Action permitted by the current run phase. |
| `--source` | text | required | not set | Action JSON path or '-' for stdin. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Revisioned run/task/action results, advice, promotion results, or coverage. next includes allowed actions; submit consumes the current revision. Read status before choosing the next action.

CLI entry point and delegated output renderers: [src/oparel/cli/discovery.py](../src/oparel/cli/discovery.py).

### oparel discovery advise

Ask the configured provider for metadata-only hypotheses.

**Syntax**

```text
oparel discovery advise [-h] --expected-revision EXPECTED_REVISION [--count COUNT]
                               [--model MODEL] [--timeout TIMEOUT] [--format {text,json}]
                               run_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `run_id` | text | required | not set | Discovery or analysis run identifier. |
| `--expected-revision` | text | required | not set | Exact current revision required for the write. |
| `--count` | int | optional | `3` | Requested item count. |
| `--model` | text | optional | not set | Model override. |
| `--timeout` | float | optional | `120.0` | Timeout in seconds. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Revisioned run/task/action results, advice, promotion results, or coverage. next includes allowed actions; submit consumes the current revision. Read status before choosing the next action.

CLI entry point and delegated output renderers: [src/oparel/cli/discovery.py](../src/oparel/cli/discovery.py).

### oparel discovery promote

Promote selected joins, an entity match, or a mapping into review.

A promoted selected candidate enters the relevant review path. Completion/promotion is not human approval and does not execute or install a private matching implementation.

**Syntax**

```text
oparel discovery promote [-h] --candidate CANDIDATE_IDS --reason REASON
                                [--supersedes SUPERSEDES] [--format {text,json}]
                                run_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `run_id` | text | required | not set | Discovery or analysis run identifier. |
| `--candidate` | text | required; repeatable | not set | Selected candidate identifiers. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--supersedes` | text | optional | not set | Active equivalent self-entity candidate replaced by this evidence revision. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Revisioned run/task/action results, advice, promotion results, or coverage. next includes allowed actions; submit consumes the current revision. Read status before choosing the next action.

CLI entry point and delegated output renderers: [src/oparel/cli/discovery.py](../src/oparel/cli/discovery.py).

### oparel discovery show

Show one complete sanitized run document.

**Syntax**

```text
oparel discovery show [-h] [--format {text,json}] run_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `run_id` | text | required | not set | Discovery or analysis run identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Revisioned run/task/action results, advice, promotion results, or coverage. next includes allowed actions; submit consumes the current revision. Read status before choosing the next action.

CLI entry point and delegated output renderers: [src/oparel/cli/discovery.py](../src/oparel/cli/discovery.py).

### oparel discovery list

List stored discovery runs.

**Syntax**

```text
oparel discovery list [-h] [--graph GRAPH]
                             [--kind {join_discovery,entity_matching,reference_mapping}]
                             [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--graph` | text | optional | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--kind` | text; `join_discovery`, `entity_matching`, `reference_mapping` | optional | not set | Artifact/operation kind. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Revisioned run/task/action results, advice, promotion results, or coverage. next includes allowed actions; submit consumes the current revision. Read status before choosing the next action.

CLI entry point and delegated output renderers: [src/oparel/cli/discovery.py](../src/oparel/cli/discovery.py).

### oparel discovery find

Retrieve selected or explicitly exploratory discovery candidates.

**Syntax**

```text
oparel discovery find [-h] [--graph GRAPH]
                             [--kind {join_discovery,entity_matching,reference_mapping}]
                             [--include-exploratory] [--query QUERY] [--limit LIMIT]
                             [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--graph` | text | optional | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--kind` | text; `join_discovery`, `entity_matching`, `reference_mapping` | optional | not set | Artifact/operation kind. |
| `--include-exploratory` | flag | optional | `False` | Include exploratory candidates. |
| `--query` | text | optional | not set | Search or analytical question text. |
| `--limit` | int | optional | `20` | Maximum number of items for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Revisioned run/task/action results, advice, promotion results, or coverage. next includes allowed actions; submit consumes the current revision. Read status before choosing the next action.

CLI entry point and delegated output renderers: [src/oparel/cli/discovery.py](../src/oparel/cli/discovery.py).

### oparel discovery coverage

Record or show one aggregate-only query-linked coverage document.

**Syntax**

```text
oparel discovery coverage [-h] [--source SOURCE] [--format {text,json}] run_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `run_id` | text | required | not set | Discovery or analysis run identifier. |
| `--source` | text | optional | not set | Coverage JSON path or '-' for stdin; omit to show the stored document. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Revisioned run/task/action results, advice, promotion results, or coverage. next includes allowed actions; submit consumes the current revision. Read status before choosing the next action.

CLI entry point and delegated output renderers: [src/oparel/cli/discovery.py](../src/oparel/cli/discovery.py).

## agent

**Harness resources.** Install the supplied agent-facing resources into a supported target.

Setup writes the selected resources; it does not launch an analytical agent or grant database access.

Contract and workflow: [discovery-runs.md](contracts.md#discovery-protocol).

Example:

```bash
oparel agent setup --help
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel agent setup`](#oparel-agent-setup) | Install the Oparel discovery skill. |

### oparel agent setup

Install the Oparel discovery skill.

**Syntax**

```text
oparel agent setup [-h] [--target TARGET] [--force] [--format {text,json}] {codex}
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `agent` | text; `codex` | required | not set | Target agent integration. |
| `--target` | Path | optional | current directory | Target object, field, or reference. |
| `--force` | flag | optional | `False` | Allow the command-specific forced replacement. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Target agent, changed resource paths, and target directory.

CLI entry point and delegated output renderers: [src/oparel/cli/discovery.py](../src/oparel/cli/discovery.py).

## topology

**Logical topology.** Declare derived logical objects and their physical references.

Import and review persist logical metadata. These declarations do not execute extraction, transformation, or joins.

Contract and workflow: [logical-topology.md](contracts.md#logical-topology).

Example:

```bash
oparel topology --help
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel topology import`](#oparel-topology-import) | Import one strict graph-bound logical-topology document. |
 | [`oparel topology show`](#oparel-topology-show) | Show the current logical topology for one graph. |
 | [`oparel topology review`](#oparel-topology-review) | Record one human approval or rejection of a derived relation. |

### oparel topology import

Import one strict graph-bound logical-topology document.

**Syntax**

```text
oparel topology import [-h] --source SOURCE [--expected-revision EXPECTED_REVISION]
                              [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--source` | text | required | not set | JSON path or '-' for stdin. |
| `--expected-revision` | text | optional | not set | Exact current revision required for the write. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Logical topology document and review state. Import takes typed input.

CLI entry point and delegated output renderers: [src/oparel/cli/topology.py](../src/oparel/cli/topology.py).

### oparel topology show

Show the current logical topology for one graph.

**Syntax**

```text
oparel topology show [-h] [--format {text,json}] graph
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Logical topology document and review state. Import takes typed input.

CLI entry point and delegated output renderers: [src/oparel/cli/topology.py](../src/oparel/cli/topology.py).

### oparel topology review

Record one human approval or rejection of a derived relation.

**Syntax**

```text
oparel topology review [-h] --decision {approve,reject} --reason REASON --revision REVISION
                              [--format {text,json}]
                              graph relation_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `relation_id` | text | required | not set | Relation identifier. |
| `--decision` | text; `approve`, `reject` | required | not set | Review decision. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--revision` | text | required | not set | Revision pin for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Logical topology document and review state. Import takes typed input.

CLI entry point and delegated output renderers: [src/oparel/cli/topology.py](../src/oparel/cli/topology.py).

## family

**Object families.** Group compatible physical objects under an explicitly reviewed logical family.

Plan/proposal runs and review have separate effects. Provider runs create candidates; schema compatibility does not prove safe unions or disjoint rows. Member pages preserve physical identities.

Contract and workflow: [object-families.md](contracts.md#object-families).

Example:

```bash
oparel family --help
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel family plan`](#oparel-family-plan) | Plan bounded LLM family suggestions from schema only. |
 | [`oparel family run`](#oparel-family-run) | Generate unreviewed family candidates; never read rows. |
 | [`oparel family run-show`](#oparel-family-run-show) | Inspect aggregate proposal progress and failures. |
 | [`oparel family propose`](#oparel-family-propose) | Validate and store an explicit candidate family. |
 | [`oparel family list`](#oparel-family-list) | List summaries without member lists. |
 | [`oparel family show`](#oparel-family-show) | Show one family summary, including freshness. |
 | [`oparel family export`](#oparel-family-export) | Export a complete audit artifact. |
 | [`oparel family review`](#oparel-family-review) | Record a human review at a pinned revision. |
 | [`oparel family members`](#oparel-family-members) | Resolve a bounded page of physical members. |
 | [`oparel family import`](#oparel-family-import) | Import a strict candidate artifact. |

### oparel family plan

Plan bounded LLM family suggestions from schema only.

**Syntax**

```text
oparel family plan [-h] --provider PROVIDER [--model MODEL]
                          [--objects-per-batch OBJECTS_PER_BATCH]
                          [--max-input-chars MAX_INPUT_CHARS] [--max-objects MAX_OBJECTS]
                          [--format {text,json}]
                          graph run_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `run_id` | text | required | not set | Discovery or analysis run identifier. |
| `--provider` | text | required | not set | Configured provider profile. |
| `--model` | text | optional | not set | Model override. |
| `--objects-per-batch` | int | optional | `50` | Object budget per proposal batch. |
| `--max-input-chars` | int | optional | `40000` | Input character budget. |
| `--max-objects` | int | optional | `1000` | Maximum selected objects. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Plan/run result, family document/list, or revision-bound member page. export serializes the family document. Membership remains physical and schema compatibility is not a union guarantee.

CLI entry point and delegated output renderers: [src/oparel/cli/family.py](../src/oparel/cli/family.py).

### oparel family run

Generate unreviewed family candidates; never read rows.

**Syntax**

```text
oparel family run [-h] [--workers WORKERS] [--resume] [--timeout TIMEOUT]
                         [--format {text,json}]
                         run_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `run_id` | text | required | not set | Discovery or analysis run identifier. |
| `--workers` | int | optional | `1` | Parallel worker count for this command. |
| `--resume` | flag | optional | `False` | Resume a compatible checkpoint/run. |
| `--timeout` | float | optional | `120.0` | Timeout in seconds. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Plan/run result, family document/list, or revision-bound member page. export serializes the family document. Membership remains physical and schema compatibility is not a union guarantee.

CLI entry point and delegated output renderers: [src/oparel/cli/family.py](../src/oparel/cli/family.py).

### oparel family run-show

Inspect aggregate proposal progress and failures.

**Syntax**

```text
oparel family run-show [-h] [--format {text,json}] run_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `run_id` | text | required | not set | Discovery or analysis run identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Plan/run result, family document/list, or revision-bound member page. export serializes the family document. Membership remains physical and schema compatibility is not a union guarantee.

CLI entry point and delegated output renderers: [src/oparel/cli/family.py](../src/oparel/cli/family.py).

### oparel family propose

Validate and store an explicit candidate family.

**Syntax**

```text
oparel family propose [-h] --name NAME --member MEMBERS --grain GRAIN [--attribute ATTRIBUTE]
                             [--producer PRODUCER] [--format {text,json}]
                             graph family_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `family_id` | text | required | not set | Object-family identifier. |
| `--name` | text | required | not set | Family identifier: letters, numbers, dots, underscores and hyphens. |
| `--member` | text | required; repeatable | not set | Family member references. |
| `--grain` | text | required; repeatable | not set | Declared record grain. |
| `--attribute` | text | optional; repeatable | `[]` | JSON metadata attribute. |
| `--producer` | text | optional | `coding_agent` | Producer identity. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Plan/run result, family document/list, or revision-bound member page. export serializes the family document. Membership remains physical and schema compatibility is not a union guarantee.

CLI entry point and delegated output renderers: [src/oparel/cli/family.py](../src/oparel/cli/family.py).

### oparel family list

List summaries without member lists.

**Syntax**

```text
oparel family list [-h] [--format {text,json}] graph
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Plan/run result, family document/list, or revision-bound member page. export serializes the family document. Membership remains physical and schema compatibility is not a union guarantee.

CLI entry point and delegated output renderers: [src/oparel/cli/family.py](../src/oparel/cli/family.py).

### oparel family show

Show one family summary, including freshness.

**Syntax**

```text
oparel family show [-h] [--format {text,json}] graph family_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `family_id` | text | required | not set | Object-family identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Plan/run result, family document/list, or revision-bound member page. export serializes the family document. Membership remains physical and schema compatibility is not a union guarantee.

CLI entry point and delegated output renderers: [src/oparel/cli/family.py](../src/oparel/cli/family.py).

### oparel family export

Export a complete audit artifact.

**Syntax**

```text
oparel family export [-h] [--format {text,json}] graph family_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `family_id` | text | required | not set | Object-family identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Plan/run result, family document/list, or revision-bound member page. export serializes the family document. Membership remains physical and schema compatibility is not a union guarantee.

CLI entry point and delegated output renderers: [src/oparel/cli/family.py](../src/oparel/cli/family.py).

### oparel family review

Record a human review at a pinned revision.

**Syntax**

```text
oparel family review [-h] --decision {approve,reject} --reason REASON --revision REVISION
                            [--format {text,json}]
                            graph family_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `family_id` | text | required | not set | Object-family identifier. |
| `--decision` | text; `approve`, `reject` | required | not set | Review decision. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--revision` | text | required | not set | Revision pin for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Plan/run result, family document/list, or revision-bound member page. export serializes the family document. Membership remains physical and schema compatibility is not a union guarantee.

CLI entry point and delegated output renderers: [src/oparel/cli/family.py](../src/oparel/cli/family.py).

### oparel family members

Resolve a bounded page of physical members.

**Syntax**

```text
oparel family members [-h] --revision REVISION [--mode {confirmed_only,include_candidates}]
                             [--offset OFFSET] [--limit LIMIT] [--where WHERE]
                             [--namespace NAMESPACE] [--format {text,json}]
                             graph family_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `family_id` | text | required | not set | Object-family identifier. |
| `--revision` | text | required | not set | Revision pin for this operation. |
| `--mode` | text; `confirmed_only`, `include_candidates` | optional | `confirmed_only` | Mode for this command; allowed values are listed separately. |
| `--offset` | int | optional | `0` | Pagination starting offset. |
| `--limit` | int | optional | `50` | Maximum number of items for this operation. |
| `--where` | text | optional; repeatable | `[]` | Exact attribute NAME=VALUE. |
| `--namespace` | text | optional | not set | Namespace/schema filter. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Plan/run result, family document/list, or revision-bound member page. export serializes the family document. Membership remains physical and schema compatibility is not a union guarantee.

CLI entry point and delegated output renderers: [src/oparel/cli/family.py](../src/oparel/cli/family.py).

### oparel family import

Import a strict candidate artifact.

**Syntax**

```text
oparel family import [-h] --source SOURCE [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--source` | text | required | not set | JSON file or '-' for stdin. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Plan/run result, family document/list, or revision-bound member page. export serializes the family document. Membership remains physical and schema compatibility is not a union guarantee.

CLI entry point and delegated output renderers: [src/oparel/cli/family.py](../src/oparel/cli/family.py).

## binding

**Object-to-value bindings.** Resolve caller selections to declared physical or family members.

Bindings declare metadata routing. Private values supplied through supported stdin paths remain caller input rather than persisted graph values. Review and revision checks still apply.

Contract and workflow: [object-value-bindings.md](contracts.md#object-to-value-bindings).

Example:

```bash
oparel binding --help
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel binding import`](#oparel-binding-import) | Resolve caller selections to declared physical or family members. |
 | [`oparel binding find`](#oparel-binding-find) | Resolve caller selections to declared physical or family members. |
 | [`oparel binding show`](#oparel-binding-show) | Resolve caller selections to declared physical or family members. |
 | [`oparel binding review`](#oparel-binding-review) | Resolve caller selections to declared physical or family members. |
 | [`oparel binding resolve`](#oparel-binding-resolve) | Resolve caller selections to declared physical or family members. |

### oparel binding import

Resolve caller selections to declared physical or family members.

**Syntax**

```text
oparel binding import [-h] --source SOURCE [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--source` | text | required | not set | Candidate JSON path or '-' for stdin. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Binding metadata, review result, or resolved member/object references. Protected selections are not echoed as an ordinary catalog.

CLI entry point and delegated output renderers: [src/oparel/cli/binding.py](../src/oparel/cli/binding.py).

### oparel binding find

Resolve caller selections to declared physical or family members.

**Syntax**

```text
oparel binding find [-h] [--mode {confirmed_only,include_candidates}] [--format {text,json}]
                           graph
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--mode` | text; `confirmed_only`, `include_candidates` | optional | `confirmed_only` | Mode for this command; allowed values are listed separately. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Binding metadata, review result, or resolved member/object references. Protected selections are not echoed as an ordinary catalog.

CLI entry point and delegated output renderers: [src/oparel/cli/binding.py](../src/oparel/cli/binding.py).

### oparel binding show

Resolve caller selections to declared physical or family members.

**Syntax**

```text
oparel binding show [-h] [--format {text,json}] graph id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `id` | text | required | not set | Artifact identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Binding metadata, review result, or resolved member/object references. Protected selections are not echoed as an ordinary catalog.

CLI entry point and delegated output renderers: [src/oparel/cli/binding.py](../src/oparel/cli/binding.py).

### oparel binding review

Resolve caller selections to declared physical or family members.

**Syntax**

```text
oparel binding review [-h] --revision REVISION --decision {approve,reject} --reason REASON
                             [--format {text,json}]
                             graph id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `id` | text | required | not set | Artifact identifier. |
| `--revision` | text | required | not set | Revision pin for this operation. |
| `--decision` | text; `approve`, `reject` | required | not set | Review decision. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Binding metadata, review result, or resolved member/object references. Protected selections are not echoed as an ordinary catalog.

CLI entry point and delegated output renderers: [src/oparel/cli/binding.py](../src/oparel/cli/binding.py).

### oparel binding resolve

Resolve caller selections to declared physical or family members.

**Syntax**

```text
oparel binding resolve [-h] --revision REVISION --values-stdin [--limit LIMIT]
                              [--namespace NAMESPACE] [--mode {confirmed_only,include_candidates}]
                              [--format {text,json}]
                              graph id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `id` | text | required | not set | Artifact identifier. |
| `--revision` | text | required | not set | Revision pin for this operation. |
| `--values-stdin` | flag | required | `False` | Read an ephemeral JSON string array; never echo/persist it. |
| `--limit` | int | optional | `100` | Maximum number of items for this operation. |
| `--namespace` | text | optional | not set | Namespace/schema filter. |
| `--mode` | text; `confirmed_only`, `include_candidates` | optional | `confirmed_only` | Mode for this command; allowed values are listed separately. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Binding metadata, review result, or resolved member/object references. Protected selections are not echoed as an ordinary catalog.

CLI entry point and delegated output renderers: [src/oparel/cli/binding.py](../src/oparel/cli/binding.py).

## concept

**Semantic concepts.** Describe semantic concepts, representations, and declared hierarchies.

Import/review persist concept metadata. A hierarchy alone does not establish value equality, a join, or an analytically valid rollup.

Contract and workflow: [semantic-concepts.md](contracts.md#semantic-concepts).

Example:

```bash
oparel concept --help
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel concept import`](#oparel-concept-import) | Import a strict candidate concept document. |
 | [`oparel concept show`](#oparel-concept-show) | Export one complete concept audit document. |
 | [`oparel concept review`](#oparel-concept-review) | Record one revision-pinned human concept review. |
 | [`oparel concept find`](#oparel-concept-find) | Find current concepts with dependency review closure. |

### oparel concept import

Import a strict candidate concept document.

**Syntax**

```text
oparel concept import [-h] --source SOURCE [--expected-revision EXPECTED_REVISION]
                             [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--source` | text | required | not set | JSON file or '-' for stdin. |
| `--expected-revision` | text | optional | not set | Exact current revision required for the write. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Concept document, matching representations, or review result with current usage.

CLI entry point and delegated output renderers: [src/oparel/cli/concept.py](../src/oparel/cli/concept.py).

### oparel concept show

Export one complete concept audit document.

**Syntax**

```text
oparel concept show [-h] [--format {text,json}] graph
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Concept document, matching representations, or review result with current usage.

CLI entry point and delegated output renderers: [src/oparel/cli/concept.py](../src/oparel/cli/concept.py).

### oparel concept review

Record one revision-pinned human concept review.

**Syntax**

```text
oparel concept review [-h] --decision {approve,reject} --reason REASON --revision REVISION
                             [--format {text,json}]
                             graph concept_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `concept_id` | text | required | not set | Semantic concept identifier. |
| `--decision` | text; `approve`, `reject` | required | not set | Review decision. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--revision` | text | required | not set | Revision pin for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Concept document, matching representations, or review result with current usage.

CLI entry point and delegated output renderers: [src/oparel/cli/concept.py](../src/oparel/cli/concept.py).

### oparel concept find

Find current concepts with dependency review closure.

**Syntax**

```text
oparel concept find [-h] [--concept-id CONCEPT_ID] [--endpoint ENDPOINT]
                           [--mode {confirmed_only,confirmed_then_candidates,include_candidates}]
                           [--limit LIMIT] [--format {text,json}]
                           graph [query]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `query` | text | optional; optional positional | not set | Search or analytical question text. |
| `--concept-id` | text | optional | not set | Resolve this exact concept ID, without name matching. |
| `--endpoint` | text | optional | not set | Strict logical endpoint JSON; no source values. |
| `--mode` | text; `confirmed_only`, `confirmed_then_candidates`, `include_candidates` | optional | `confirmed_only` | Mode for this command; allowed values are listed separately. |
| `--limit` | int | optional | `20` | Maximum number of items for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Concept document, matching representations, or review result with current usage.

CLI entry point and delegated output renderers: [src/oparel/cli/concept.py](../src/oparel/cli/concept.py).

## metric

**Scoped metrics.** Describe existing measures per workspace, system, or zone with aggregation guardrails.

Metadata over the source measure: Oparel never calculates it. Competing definitions of one concept stay side by side; show, search, and context list all of them instead of picking one.

Contract and workflow: [scoped-metrics.md](contracts.md#scoped-metrics).

Example:

```bash
oparel metric --help
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel metric pin`](#oparel-metric-pin) | Describe one existing measure as a scoped metric. |
 | [`oparel metric list`](#oparel-metric-list) | List the scoped metrics of a workspace. |
 | [`oparel metric show`](#oparel-metric-show) | Every metric a term names, with guardrails; never picks one for you. |
 | [`oparel metric candidates`](#oparel-metric-candidates) | Fields annotated as measures that no metric describes yet. |
 | [`oparel metric check`](#oparel-metric-check) | Check metrics against current graphs and zones; exit 1 on errors. |
 | [`oparel metric review`](#oparel-metric-review) | Record one human approve or reject decision. |
 | [`oparel metric unpin`](#oparel-metric-unpin) | Remove one scoped metric. |

### oparel metric pin

Describe one existing measure as a scoped metric.

Binds field names of one existing table or view; the object must lie in the chosen scope. A pin starts as draft with operational authority. semi_additive needs --time-agg and --time-field, WEIGHTED_AVG needs --weight-field. --ratio-hint is text only.

**Syntax**

```text
oparel metric pin [-h] --workspace NAME [--system SYSTEM] [--zone ZONE] --object OBJECT_REF
                         --field FIELDS --name NAME --agg
                         {SUM,AVG,COUNT,COUNT_DISTINCT,MIN,MAX,LAST_NON_EMPTY,FIRST_NON_EMPTY,RATIO,WEIGHTED_AVG,NONE}
                         --additivity {additive,semi_additive,non_additive}
                         [--time-agg {SUM,AVG,COUNT,COUNT_DISTINCT,MIN,MAX,LAST_NON_EMPTY,FIRST_NON_EMPTY,RATIO,WEIGHTED_AVG,NONE}]
                         [--time-field TIME_FIELD] [--currency-field CURRENCY_FIELD]
                         [--weight-field WEIGHT_FIELD] [--unit UNIT] [--ratio-hint RATIO_HINT]
                         [--sign-convention SIGN_CONVENTION]
                         [--authority {canonical,operational,alternative,raw_input,deprecated}]
                         [--grain GRAIN] [--description DESCRIPTION] [--synonym SYNONYMS]
                         [--caveat CAVEATS] [--fanout-warning FANOUT_WARNINGS] [--concept CONCEPT]
                         [--id METRIC_ID] [--state {draft,validated}] [--replace]
                         [--expected-revision EXPECTED_REVISION] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--workspace` | text | required | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--system` | text | optional | not set | Limit to one system of the workspace. |
| `--zone` | text | optional | not set | Limit to one zone; needs --system when the zone name is not unique. |
| `--object` | text | required | not set | Table or view as GRAPH:NAMESPACE.OBJECT. |
| `--field` | text | required; repeatable | not set | Measure field on that object; repeat for ratios and composite measures. |
| `--name` | text | required | not set | Business name, e.g. 'Net revenue'. |
| `--agg` | text; `SUM`, `AVG`, `COUNT`, `COUNT_DISTINCT`, `MIN`, `MAX`, `LAST_NON_EMPTY`, `FIRST_NON_EMPTY`, `RATIO`, `WEIGHTED_AVG`, `NONE` | required | not set | Default aggregation. |
| `--additivity` | text; `additive`, `semi_additive`, `non_additive` | required | not set | Whether the measure may be summed across all dimensions, all but time, or none. |
| `--time-agg` | text; `SUM`, `AVG`, `COUNT`, `COUNT_DISTINCT`, `MIN`, `MAX`, `LAST_NON_EMPTY`, `FIRST_NON_EMPTY`, `RATIO`, `WEIGHTED_AVG`, `NONE` | optional | not set | Aggregation across time. |
| `--time-field` | text | optional | not set | Snapshot or date field (required for semi_additive). |
| `--currency-field` | text | optional | not set | Field that holds the currency of the amount. |
| `--weight-field` | text | optional | not set | Weight field (required when either aggregation is WEIGHTED_AVG). |
| `--unit` | text | optional | not set | Unit such as EUR, %, FTE or units. |
| `--ratio-hint` | text | optional | not set | How the source computes a ratio; text only, not run. |
| `--sign-convention` | text | optional | not set | How signs are stored, e.g. credits positive. |
| `--authority` | text; `canonical`, `operational`, `alternative`, `raw_input`, `deprecated` | optional | `operational` | Standing of this definition among others of the same concept. |
| `--grain` | text | optional | not set | Grain of the measure when it differs from the object's. |
| `--description` | text | optional | `` | Description stored with this artifact. |
| `--synonym` | text | optional; repeatable | `[]` | Other business name that refers to this metric; repeatable. |
| `--caveat` | text | optional; repeatable | `[]` | Known limitation shown as a guardrail; repeatable. |
| `--fanout-warning` | text | optional; repeatable | `[]` | Join that multiplies rows of this measure; repeatable. |
| `--concept` | text | optional | not set | Concept key shared across scopes (default: from --name). |
| `--id` | text | optional | not set | Metric ID (default: from scope and name). |
| `--state` | text; `draft`, `validated` | optional | `draft` | Selected review state. |
| `--replace` | flag | optional | `False` | Replace a metric with the same ID. |
| `--expected-revision` | text | optional | not set | Fail unless the workspace metrics are at it. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Metric listing, change with the new workspace revision, resolution with guardrails, check report, or measure candidates.

CLI entry point and delegated output renderers: [src/oparel/cli/metric.py](../src/oparel/cli/metric.py).

### oparel metric list

List the scoped metrics of a workspace.

**Syntax**

```text
oparel metric list [-h] --workspace NAME [--system SYSTEM] [--zone ZONE] [--concept CONCEPT]
                          [--authority {canonical,operational,alternative,raw_input,deprecated}]
                          [--state {draft,validated,rejected}] [--format {text,json,pretty}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--workspace` | text | required | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--system` | text | optional | not set | Limit to one system of the workspace. |
| `--zone` | text | optional | not set | Limit to one zone; needs --system when the zone name is not unique. |
| `--concept` | text | optional | not set | Only this concept key. |
| `--authority` | text; `canonical`, `operational`, `alternative`, `raw_input`, `deprecated` | optional | not set | Only metrics of this authority. |
| `--state` | text; `draft`, `validated`, `rejected` | optional; repeatable | not set | Review-state selection. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** Metric listing, change with the new workspace revision, resolution with guardrails, check report, or measure candidates.

CLI entry point and delegated output renderers: [src/oparel/cli/metric.py](../src/oparel/cli/metric.py).

### oparel metric show

Every metric a term names, with guardrails; never picks one for you.

**Syntax**

```text
oparel metric show [-h] --workspace NAME [--system SYSTEM] [--zone ZONE]
                          [--format {text,json,pretty}]
                          term
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `term` | text | required | not set | Metric ID, concept key, name or synonym. |
| `--workspace` | text | required | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--system` | text | optional | not set | Limit to one system of the workspace. |
| `--zone` | text | optional | not set | Limit to one zone; needs --system when the zone name is not unique. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** Metric listing, change with the new workspace revision, resolution with guardrails, check report, or measure candidates.

CLI entry point and delegated output renderers: [src/oparel/cli/metric.py](../src/oparel/cli/metric.py).

### oparel metric candidates

Fields annotated as measures that no metric describes yet.

**Syntax**

```text
oparel metric candidates [-h] --workspace NAME [--system SYSTEM] [--zone ZONE]
                                [--limit LIMIT] [--format {text,json,pretty}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--workspace` | text | required | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--system` | text | optional | not set | Limit to one system of the workspace. |
| `--zone` | text | optional | not set | Limit to one zone; needs --system when the zone name is not unique. |
| `--limit` | int | optional | `20` | Maximum number of items for this operation. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** Metric listing, change with the new workspace revision, resolution with guardrails, check report, or measure candidates.

CLI entry point and delegated output renderers: [src/oparel/cli/metric.py](../src/oparel/cli/metric.py).

### oparel metric check

Check metrics against current graphs and zones; exit 1 on errors.

Reports scope, object and field drift plus a changed object schema; exits 1 when the report has errors. Rejected metrics are skipped.

**Syntax**

```text
oparel metric check [-h] --workspace NAME [--format {text,json,pretty}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--workspace` | text | required | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** Metric listing, change with the new workspace revision, resolution with guardrails, check report, or measure candidates.

CLI entry point and delegated output renderers: [src/oparel/cli/metric.py](../src/oparel/cli/metric.py).

### oparel metric review

Record one human approve or reject decision.

**Syntax**

```text
oparel metric review [-h] --workspace NAME --decision {approve,reject} --reason REASON
                            --revision REVISION [--format {text,json}]
                            metric_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `metric_id` | text | required | not set | ID of the metric to review. |
| `--workspace` | text | required | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--decision` | text; `approve`, `reject` | required | not set | Review decision. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--revision` | text | required | not set | Workspace metrics revision you saw. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Metric listing, change with the new workspace revision, resolution with guardrails, check report, or measure candidates.

CLI entry point and delegated output renderers: [src/oparel/cli/metric.py](../src/oparel/cli/metric.py).

### oparel metric unpin

Remove one scoped metric.

**Syntax**

```text
oparel metric unpin [-h] --workspace NAME [--expected-revision EXPECTED_REVISION]
                           [--format {text,json}]
                           metric_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `metric_id` | text | required | not set | ID of the metric to remove. |
| `--workspace` | text | required | not set | Workspace identifier or mode switch; see the parameter syntax. |
| `--expected-revision` | text | optional | not set | Exact current revision required for the write. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Metric listing, change with the new workspace revision, resolution with guardrails, check report, or measure candidates.

CLI entry point and delegated output renderers: [src/oparel/cli/metric.py](../src/oparel/cli/metric.py).

## logical-join

**Logical joins.** Find and review discovered joins involving logical endpoints.

These are separate logical artifacts, not physical foreign keys. Effective usage depends on the endpoints and their review state.

Contract and workflow: [logical-join-discovery.md](contracts.md#logical-joins).

Example:

```bash
oparel logical-join --help
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel logical-join list`](#oparel-logical-join-list) | List audit summaries, including inactive records. |
 | [`oparel logical-join show`](#oparel-logical-join-show) | Show one full logical join audit artifact. |
 | [`oparel logical-join review`](#oparel-logical-join-review) | Record a revision-pinned human decision. |
 | [`oparel logical-join find`](#oparel-logical-join-find) | Find only current policy-eligible logical joins. |

### oparel logical-join list

List audit summaries, including inactive records.

**Syntax**

```text
oparel logical-join list [-h] [--graph GRAPH] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--graph` | text | optional | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Logical join records and effective review/usage state.

CLI entry point and delegated output renderers: [src/oparel/cli/logical_join.py](../src/oparel/cli/logical_join.py).

### oparel logical-join show

Show one full logical join audit artifact.

**Syntax**

```text
oparel logical-join show [-h] [--format {text,json}] join_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `join_id` | text | required | not set | Logical join identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Logical join records and effective review/usage state.

CLI entry point and delegated output renderers: [src/oparel/cli/logical_join.py](../src/oparel/cli/logical_join.py).

### oparel logical-join review

Record a revision-pinned human decision.

**Syntax**

```text
oparel logical-join review [-h] --decision {approve,reject} --reason REASON --revision
                                  REVISION [--format {text,json}]
                                  join_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `join_id` | text | required | not set | Logical join identifier. |
| `--decision` | text; `approve`, `reject` | required | not set | Review decision. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--revision` | text | required | not set | Revision pin for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Logical join records and effective review/usage state.

CLI entry point and delegated output renderers: [src/oparel/cli/logical_join.py](../src/oparel/cli/logical_join.py).

### oparel logical-join find

Find only current policy-eligible logical joins.

**Syntax**

```text
oparel logical-join find [-h] [--join-id JOIN_ID]
                                [--mode {confirmed_only,confirmed_then_candidates,include_candidates}]
                                [--limit LIMIT] [--format {text,json}]
                                graph
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--join-id` | text | optional | not set | Narrow to a current policy-eligible artifact ID. |
| `--mode` | text; `confirmed_only`, `confirmed_then_candidates`, `include_candidates` | optional | `confirmed_only` | Mode for this command; allowed values are listed separately. |
| `--limit` | int | optional | `20` | Maximum number of items for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Logical join records and effective review/usage state.

CLI entry point and delegated output renderers: [src/oparel/cli/logical_join.py](../src/oparel/cli/logical_join.py).

## reference-mapping

**Reference mappings.** Record and retrieve evidence about caller-owned field correspondences.

Private mapping values remain outside the artifact. Imports and reviews persist value-free metadata and evidence; a mapping does not itself execute data transformation.

Contract and workflow: [reference-mappings.md](contracts.md#reference-mappings).

Example:

```bash
oparel reference-mapping --help
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel reference-mapping import`](#oparel-reference-mapping-import) | Import one sanitized physical-field mapping candidate. |
 | [`oparel reference-mapping list`](#oparel-reference-mapping-list) | List mapping candidates and audit history. |
 | [`oparel reference-mapping show`](#oparel-reference-mapping-show) | Show one stored reference-mapping candidate. |
 | [`oparel reference-mapping find`](#oparel-reference-mapping-find) | Offer confirmed mappings or explicitly labelled candidates. |
 | [`oparel reference-mapping review`](#oparel-reference-mapping-review) | Record one explicit human approval or rejection. |

### oparel reference-mapping import

Import one sanitized physical-field mapping candidate.

**Syntax**

```text
oparel reference-mapping import [-h] --source SOURCE [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--source` | text | required | not set | JSON path or '-' for stdin. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Value-free mapping candidates, selected matches, or review result. Mapping rows are caller-owned.

CLI entry point and delegated output renderers: [src/oparel/cli/reference_mapping.py](../src/oparel/cli/reference_mapping.py).

### oparel reference-mapping list

List mapping candidates and audit history.

**Syntax**

```text
oparel reference-mapping list [-h] [--graph GRAPH] [--state {candidate,reviewed,rejected}]
                                     [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--graph` | text | optional | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--state` | text; `candidate`, `reviewed`, `rejected` | optional; repeatable | not set | Review-state selection. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Value-free mapping candidates, selected matches, or review result. Mapping rows are caller-owned.

CLI entry point and delegated output renderers: [src/oparel/cli/reference_mapping.py](../src/oparel/cli/reference_mapping.py).

### oparel reference-mapping show

Show one stored reference-mapping candidate.

**Syntax**

```text
oparel reference-mapping show [-h] [--format {text,json}] candidate_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `candidate_id` | text | required | not set | Candidate identifier. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Value-free mapping candidates, selected matches, or review result. Mapping rows are caller-owned.

CLI entry point and delegated output renderers: [src/oparel/cli/reference_mapping.py](../src/oparel/cli/reference_mapping.py).

### oparel reference-mapping find

Offer confirmed mappings or explicitly labelled candidates.

**Syntax**

```text
oparel reference-mapping find [-h] [--source-field SOURCE_FIELD]
                                     [--target-field TARGET_FIELD]
                                     [--mode {confirmed_only,confirmed_then_candidates,include_candidates}]
                                     [--format {text,json}]
                                     graph
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `graph` | text | required | not set | Graph name; for commands supporting --workspace, that flag changes the positional scope to a workspace. |
| `--source-field` | text | optional | not set | Source field reference. |
| `--target-field` | text | optional | not set | Target field reference. |
| `--mode` | text; `confirmed_only`, `confirmed_then_candidates`, `include_candidates` | optional | `confirmed_then_candidates` | Mode for this command; allowed values are listed separately. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Value-free mapping candidates, selected matches, or review result. Mapping rows are caller-owned.

CLI entry point and delegated output renderers: [src/oparel/cli/reference_mapping.py](../src/oparel/cli/reference_mapping.py).

### oparel reference-mapping review

Record one explicit human approval or rejection.

**Syntax**

```text
oparel reference-mapping review [-h] --decision {approve,reject} --reason REASON --revision
                                       REVISION [--format {text,json}]
                                       candidate_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `candidate_id` | text | required | not set | Candidate identifier. |
| `--decision` | text; `approve`, `reject` | required | not set | Review decision. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--revision` | text | required | not set | Revision pin for this operation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Value-free mapping candidates, selected matches, or review result. Mapping rows are caller-owned.

CLI entry point and delegated output renderers: [src/oparel/cli/reference_mapping.py](../src/oparel/cli/reference_mapping.py).

## focus

**Report and cube focus.** Persist an upstream selection starting at one exact reference.

Build stores a revision-bound focus. A single measure seed is not automatically the full report. Inspect warnings and truncation; refresh the focus after relevant source changes.

Contract and workflow: [family-focus.md](contracts.md#families-in-report-focus).

Example:

```bash
oparel focus list
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel focus build`](#oparel-focus-build) | Trace one seed upstream through explicitly selected sources. |
 | [`oparel focus show`](#oparel-focus-show) | Show one persisted focus snapshot. |
 | [`oparel focus list`](#oparel-focus-list) | List persisted focus snapshots. |

### oparel focus build

Trace one seed upstream through explicitly selected sources.

**Syntax**

```text
oparel focus build [-h] --seed SEED [--lineage LINEAGES] [--graph GRAPHS]
                          [--max-hops MAX_HOPS] [--state {draft,review_required,validated}]
                          [--format {text,json}]
                          name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--seed` | text | required | not set | Exact upstream-trace starting reference. |
| `--lineage` | text | optional; repeatable | not set | Lineage documents to include. |
| `--graph` | text | optional; repeatable | not set | Graph names to include. |
| `--max-hops` | int | optional | `12` | Maximum traversal/expansion depth. |
| `--state` | text; `draft`, `review_required`, `validated` | optional; repeatable | not set | Selected review state. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Saved focus/listing with seed, source revisions, members, hops, warnings, and truncation.

CLI entry point and delegated output renderers: [src/oparel/cli/focus.py](../src/oparel/cli/focus.py).

### oparel focus show

Show one persisted focus snapshot.

--view compact keys members by reference, merges repeated hops, drops self-loops and folds cycles; the stored snapshot is unchanged.

**Syntax**

```text
oparel focus show [-h] [--view {full,compact}] [--budget-tokens N] [--cursor TOKEN]
                         [--format {text,json,pretty}]
                         name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--view` | text; `full`, `compact` | optional | `full` | full: the complete record (default). compact: each node once, edges as short rows, empty fields omitted; JSON is printed on one line. |
| `--budget-tokens` | int | optional | not set | Fit the compact JSON into about N tokens (4 characters each): evidence, then descriptions, then the last rows are dropped, and next.cursor returns the rest. |
| `--cursor` | text | optional | not set | Continue after the previous page: pass its next.cursor unchanged. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** Saved focus/listing with seed, source revisions, members, hops, warnings, and truncation.

CLI entry point and delegated output renderers: [src/oparel/cli/focus.py](../src/oparel/cli/focus.py).

### oparel focus list

List persisted focus snapshots.

**Syntax**

```text
oparel focus list [-h] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Saved focus/listing with seed, source revisions, members, hops, warnings, and truncation.

CLI entry point and delegated output renderers: [src/oparel/cli/focus.py](../src/oparel/cli/focus.py).

## search

**Search.** Find graph anchors by technical names and business meaning.

Returns ranked metadata matches. BM25 does not require a local embedding model; vector/hybrid modes use the optional model and compatible indexes. Search results are not query results or proof of a join.

Contract and workflow: [local-retrieval.md](contracts.md#local-retrieval).

Example:

```bash
oparel search warehouse "customer revenue" --mode bm25
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel search`](#oparel-search) | Search graph metadata with lexical, BM25, vector, or hybrid retrieval. |

### oparel search

Search graph metadata with lexical, BM25, vector, or hybrid retrieval.

With --workspace: --exclude GLOB leaves out matching graphs, --diversity per_graph keeps at most --max-per-graph hits per graph (default 3) and counts the rest under diversity.omitted_by_graph, and --collapse-duplicates folds copies of the same object and columns from other graphs into the best hit's duplicates list. --role always filters; on sparsely annotated scopes a warning gives role_coverage_pct.

**Syntax**

```text
oparel search [-h] [--namespace NAMESPACE] [--limit LIMIT]
                     [--families {off,confirmed_only,include_candidates}]
                     [--mode {lexical,bm25,vector,hybrid}] [--model MODEL_PATH]
                     [--threads N_THREADS] [--bm25-weight BM25_WEIGHT] [--workspace NAME]
                     [--system SYSTEMS] [--graph GRAPHS] [--area AREAS] [--scope-schema SCHEMAS]
                     [--zone ZONES] [--scope-object SCOPE_OBJECTS] [--focus FOCUSES]
                     [--type {table,view}] [--role ROLES] [--has-field REQUIRED_FIELDS]
                     [--exclude GLOB] [--diversity {none,per_graph}] [--max-per-graph MAX_PER_GRAPH]
                     [--collapse-duplicates]
                     [--annotation-state {draft,validated,rejected,deferred,review_required}]
                     [--validated-only] [--view {full,compact}] [--no-inventory] [--budget-tokens N]
                     [--cursor TOKEN] [--format {text,json,pretty}]
                     [name] query
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | optional; optional positional | not set | Graph name; omit it with --workspace NAME. |
| `query` | text | required | not set | Words describing the required analytical objects. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--limit` | int | optional | `20` | Maximum number of items for this operation. |
| `--families` | text; `off`, `confirmed_only`, `include_candidates` | optional | `confirmed_only` | Include logical family-name hits; never expand members. |
| `--mode` | text; `lexical`, `bm25`, `vector`, `hybrid` | optional | `lexical` | Mode for this command; allowed values are listed separately. |
| `--model` | Path | optional | not set | Local embedding model path. |
| `--threads` | int | optional | not set | Local model thread count. |
| `--bm25-weight` | float | optional | not set | Hybrid BM25 weight; default 1.0. |
| `--workspace` | text | optional | not set | Use this workspace's resolved scope instead of a single graph. |
| `--system` | text | optional; repeatable | not set | System scope selection. |
| `--graph` | text | optional; repeatable | not set | Graph names to include. |
| `--area` | text | optional; repeatable | not set | Area scope selection. |
| `--scope-schema` | text | optional; repeatable | not set | Workspace schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Zone scope selection. |
| `--scope-object` | text | optional; repeatable | not set | Hard workspace boundary as GRAPH:OBJECT_ID; repeat for a union. |
| `--focus` | text | optional; repeatable | not set | Limit a workspace operation to a current saved focus; repeat for a union. |
| `--type` | text; `table`, `view` | optional; repeatable | not set | Physical object types used to filter candidates before ranking. |
| `--role` | text | optional; repeatable | not set | Documented semantic roles used to filter candidates before ranking. |
| `--has-field` | text | optional; repeatable | not set | Field names every candidate object must contain. |
| `--exclude` | text | optional; repeatable | not set | Leave out graphs whose name matches this glob (e.g. 'ddl-*'); repeatable. |
| `--diversity` | text; `none`, `per_graph` | optional | `none` | per_graph: at most --max-per-graph hits per graph (default 3); counts the rest. |
| `--max-per-graph` | int | optional | not set | Hits kept per graph with --diversity per_graph (default 3). |
| `--collapse-duplicates` | flag | optional | `False` | Fold hits with the same object and column names (any case or punctuation) into the best-ranked one, which lists them under duplicates. |
| `--annotation-state` | text; `draft`, `validated`, `rejected`, `deferred`, `review_required` | optional; repeatable | not set | Include semantic annotations in one or more review states. |
| `--validated-only` | flag | optional | `False` | Include only human-validated semantic annotations. |
| `--view` | text; `full`, `compact` | optional | `full` | full: the complete record (default). compact: JSON hits without the scope listing and inventory, empty fields omitted; JSON is printed on one line. |
| `--no-inventory` | flag | optional | `True` | Leave out the object inventory (counts by type and role) in either view. |
| `--budget-tokens` | int | optional | not set | Fit the compact JSON into about N tokens (4 characters each): evidence, then descriptions, then the last rows are dropped, and next.cursor returns the rest. |
| `--cursor` | text | optional | not set | Continue after the previous page: pass its next.cursor unchanged. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** Ranked metadata matches and selection information, not data rows.

CLI entry point and delegated output renderers: [src/oparel/cli/search.py](../src/oparel/cli/search.py).

## context

**Context compilation.** Build a bounded context packet, prepare a stable prefix, compare packets, or expand pinned metadata.

Build/prefix return graph-derived knowledge; the harness handles prompt placement and provider caching. Expand respects packet scope, revision, and budgets. Diff compares packets; impact assesses graph-change effects.

Contract and workflow: [context-contract.md](contracts.md#context-packets).

Example:

```bash
oparel context build warehouse "customer revenue" --mode bm25 --validated-only --format json
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel context expand`](#oparel-context-expand) | Expand pinned metadata using an existing context scope. |
 | [`oparel context build`](#oparel-context-build) | Compile bounded context from search and reviewed graph relationships. |
 | [`oparel context prefix`](#oparel-context-prefix) | Compile a query-independent graph or workspace scope for prompt caching. |
 | [`oparel context bootstrap`](#oparel-context-bootstrap) | Automatically pick full, focus, workspace_scope, or retrieval context under a token budget. |
 | [`oparel context brief`](#oparel-context-brief) | Summarize one saved context packet for a continuing conversation. |
 | [`oparel context diff`](#oparel-context-diff) | Validate and compare two serialized context packets. |
 | [`oparel context impact`](#oparel-context-impact) | Check whether one saved context packet is affected by the latest graph refresh. |

### oparel context expand

Expand pinned metadata using an existing context scope.

--requests takes a JSON file or - for stdin, never inline JSON, and the array holds 1-32 typed targets. Do not combine --requests - with --inputs-stdin: both would require stdin. Expansion returns exit code 1 when omissions are reported; inspect them rather than treating partial output as complete.

**Syntax**

```text
oparel context expand [-h] --packet PACKET --requests FILE [--inputs-stdin]
                             [--mode {confirmed_only,include_candidates}]
                             [--max-characters MAX_CHARACTERS] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--packet` | Path | required | not set | Existing context packet path. |
| `--requests` | text | required | not set | Path to a JSON file holding an array of 1-32 typed targets, or '-' for stdin. |
| `--inputs-stdin` | flag | optional | `False` | Private handle values, never saved. |
| `--mode` | text; `confirmed_only`, `include_candidates` | optional | `confirmed_only` | Mode for this command; allowed values are listed separately. |
| `--max-characters` | int | optional | `24000` | Character budget; not a tokenizer-based token limit. |
| `--format` | text; `text`, `json` | optional | `json` | Output format (default: json). |

**Result:** Context packet, metadata expansion, packet diff, or impact result. Inspect identities, budgets, and omissions; expand can return partial output with status 1.

CLI entry point and delegated output renderers: [src/oparel/cli/context.py](../src/oparel/cli/context.py).

### oparel context build

Compile bounded context from search and reviewed graph relationships.

The shorthand oparel context NAME QUERY is rewritten to this command. --validated-only filters semantic claims, not the entire physical inventory. An unchanged question is not sufficient for reuse after a graph or review revision changes.

**Syntax**

```text
oparel context build [-h] [--namespace NAMESPACE] [--seed-limit SEED_LIMIT]
                            [--max-objects MAX_OBJECTS] [--max-joins MAX_JOINS]
                            [--max-hops MAX_HOPS] [--max-fields-per-object MAX_FIELDS_PER_OBJECT]
                            [--max-characters MAX_CHARACTERS] [--mode {lexical,bm25,vector,hybrid}]
                            [--model MODEL_PATH] [--threads N_THREADS] [--bm25-weight BM25_WEIGHT]
                            [--workspace NAME] [--system SYSTEMS] [--graph GRAPHS] [--area AREAS]
                            [--scope-schema SCHEMAS] [--zone ZONES] [--scope-object SCOPE_OBJECTS]
                            [--focus FOCUSES] [--object OBJECT_IDS]
                            [--annotation-state {draft,validated,rejected,deferred,review_required}]
                            [--validated-only]
                            [--logical-hints {confirmed_only,confirmed_then_candidates,include_candidates}]
                            [--include-anomaly] [--anomaly-dir ANOMALY_DIR] [--brief]
                            [--format {text,json,pretty}]
                            [name] query
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | optional; optional positional | not set | Graph name; omit it with --workspace NAME. |
| `query` | text | required | not set | Analytical question or compact search query. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--seed-limit` | int | optional | `3` | Maximum retrieval seed count. |
| `--max-objects` | int | optional | `10` | Maximum selected objects. |
| `--max-joins` | int | optional | `12` | Maximum selected joins. |
| `--max-hops` | int | optional | `2` | Maximum traversal/expansion depth. |
| `--max-fields-per-object` | int | optional | `12` | Maximum fields per object. |
| `--max-characters` | int | optional | `24000` | Maximum canonical characters in the complete context payload. |
| `--mode` | text; `lexical`, `bm25`, `vector`, `hybrid` | optional | `lexical` | Mode for this command; allowed values are listed separately. |
| `--model` | Path | optional | not set | Local embedding model path. |
| `--threads` | int | optional | not set | Local model thread count. |
| `--bm25-weight` | float | optional | not set | Hybrid BM25 weight; default 1.0. |
| `--workspace` | text | optional | not set | Use this workspace's resolved scope instead of a single graph. |
| `--system` | text | optional; repeatable | not set | System scope selection. |
| `--graph` | text | optional; repeatable | not set | Graph names to include. |
| `--area` | text | optional; repeatable | not set | Area scope selection. |
| `--scope-schema` | text | optional; repeatable | not set | Workspace schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Zone scope selection. |
| `--scope-object` | text | optional; repeatable | not set | Hard workspace boundary as GRAPH:OBJECT_ID; repeat for a union. |
| `--focus` | text | optional; repeatable | not set | Limit a workspace operation to a current saved focus; repeat for a union. |
| `--object` | text | optional; repeatable | not set | Use an exact OBJECT_ID, or GRAPH:OBJECT_ID with --workspace; repeat as needed. |
| `--annotation-state` | text; `draft`, `validated`, `rejected`, `deferred`, `review_required` | optional; repeatable | not set | Include semantic annotations in one or more review states. |
| `--validated-only` | flag | optional | `False` | Include only human-validated semantic annotations. |
| `--logical-hints` | text; `confirmed_only`, `confirmed_then_candidates`, `include_candidates` | optional | not set | Include bounded logical hints for selected objects; disabled by default. |
| `--include-anomaly` | flag | optional | `False` | Attach opt-in anomaly signals from .oparel/anomaly/ to the dynamic packet. |
| `--anomaly-dir` | Path | optional | not set | Explicit directory of <graph>.signals.json sidecars (implies --include-anomaly). |
| `--brief` | flag | optional | `False` | Print only compact orientation, coverage, gaps, and continuity identity. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** Context packet, metadata expansion, packet diff, or impact result. Inspect identities, budgets, and omissions; expand can return partial output with status 1.

CLI entry point and delegated output renderers: [src/oparel/cli/context.py](../src/oparel/cli/context.py).

### oparel context prefix

Compile a query-independent graph or workspace scope for prompt caching.

Question-independent packet for an explicit graph/workspace scope. Keep its serialization unchanged for possible prompt-prefix reuse. Budgets can omit fields/objects even when a complete database was selected. Oparel does not guarantee a provider cache hit.

**Syntax**

```text
oparel context prefix [-h] [--namespace NAMESPACE] [--max-objects MAX_OBJECTS]
                             [--max-joins MAX_JOINS] [--max-fields-per-object MAX_FIELDS_PER_OBJECT]
                             [--max-characters MAX_CHARACTERS] [--workspace NAME] [--system SYSTEMS]
                             [--graph GRAPHS] [--area AREAS] [--scope-schema SCHEMAS] [--zone ZONES]
                             [--scope-object SCOPE_OBJECTS] [--focus FOCUSES]
                             [--annotation-state {draft,validated,rejected,deferred,review_required}]
                             [--validated-only]
                             [--logical-hints {confirmed_only,confirmed_then_candidates,include_candidates}]
                             [--brief] [--format {text,json}]
                             [name]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | optional; optional positional | not set | Graph name; omit it with --workspace NAME. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--max-objects` | int | optional | `2000` | Maximum selected objects. |
| `--max-joins` | int | optional | `5000` | Maximum selected joins. |
| `--max-fields-per-object` | int | optional | `200` | Maximum fields per object. |
| `--max-characters` | int | optional | `2000000` | Character budget; not a tokenizer-based token limit. |
| `--workspace` | text | optional | not set | Use this workspace's resolved scope instead of a single graph. |
| `--system` | text | optional; repeatable | not set | System scope selection. |
| `--graph` | text | optional; repeatable | not set | Graph names to include. |
| `--area` | text | optional; repeatable | not set | Area scope selection. |
| `--scope-schema` | text | optional; repeatable | not set | Workspace schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Zone scope selection. |
| `--scope-object` | text | optional; repeatable | not set | Hard workspace boundary as GRAPH:OBJECT_ID; repeat for a union. |
| `--focus` | text | optional; repeatable | not set | Limit a workspace operation to a current saved focus; repeat for a union. |
| `--annotation-state` | text; `draft`, `validated`, `rejected`, `deferred`, `review_required` | optional; repeatable | not set | Include semantic annotations in one or more review states. |
| `--validated-only` | flag | optional | `False` | Include only human-validated semantic annotations. |
| `--logical-hints` | text; `confirmed_only`, `confirmed_then_candidates`, `include_candidates` | optional | not set | Include bounded logical hints for selected objects; disabled by default. |
| `--brief` | flag | optional | `False` | Print only compact orientation, coverage, gaps, and continuity identity. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Context packet, metadata expansion, packet diff, or impact result. Inspect identities, budgets, and omissions; expand can return partial output with status 1.

CLI entry point and delegated output renderers: [src/oparel/cli/context.py](../src/oparel/cli/context.py).

### oparel context bootstrap

Automatically pick full, focus, workspace_scope, or retrieval context under a token budget.

**Syntax**

```text
oparel context bootstrap [-h] [--task TASK] [--budget-tokens BUDGET_TOKENS]
                                [--namespace NAMESPACE] [--mode {lexical,bm25,vector,hybrid}]
                                [--model MODEL_PATH] [--threads N_THREADS]
                                [--bm25-weight BM25_WEIGHT] [--workspace NAME] [--system SYSTEMS]
                                [--graph GRAPHS] [--area AREAS] [--scope-schema SCHEMAS]
                                [--zone ZONES] [--scope-object SCOPE_OBJECTS] [--focus FOCUSES]
                                [--annotation-state {draft,validated,rejected,deferred,review_required}]
                                [--validated-only]
                                [--logical-hints {confirmed_only,confirmed_then_candidates,include_candidates}]
                                [--include-anomaly] [--anomaly-dir ANOMALY_DIR]
                                [--format {text,json}]
                                [name]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | optional; optional positional | not set | Graph name; omit it with --workspace NAME. |
| `--task, --query` | text | optional | `` | Analytical task or search query; used when falling back to retrieval. |
| `--budget-tokens` | int | optional | `12000` | Target token budget for the initial bootstrapped context. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--mode` | text; `lexical`, `bm25`, `vector`, `hybrid` | optional | `bm25` | Mode for this command; allowed values are listed separately. |
| `--model` | Path | optional | not set | Local embedding model path. |
| `--threads` | int | optional | not set | Local model thread count. |
| `--bm25-weight` | float | optional | not set | Hybrid BM25 weight; default 1.0. |
| `--workspace` | text | optional | not set | Use this workspace's resolved scope instead of a single graph. |
| `--system` | text | optional; repeatable | not set | System scope selection. |
| `--graph` | text | optional; repeatable | not set | Graph names to include. |
| `--area` | text | optional; repeatable | not set | Area scope selection. |
| `--scope-schema` | text | optional; repeatable | not set | Workspace schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Zone scope selection. |
| `--scope-object` | text | optional; repeatable | not set | Hard workspace boundary as GRAPH:OBJECT_ID; repeat for a union. |
| `--focus` | text | optional; repeatable | not set | Limit a workspace operation to a current saved focus; repeat for a union. |
| `--annotation-state` | text; `draft`, `validated`, `rejected`, `deferred`, `review_required` | optional; repeatable | not set | Include semantic annotations in one or more review states. |
| `--validated-only` | flag | optional | `False` | Include only human-validated semantic annotations. |
| `--logical-hints` | text; `confirmed_only`, `confirmed_then_candidates`, `include_candidates` | optional | not set | Include bounded logical hints for selected objects; disabled by default. |
| `--include-anomaly` | flag | optional | `False` | Attach opt-in anomaly signals from .oparel/anomaly/. |
| `--anomaly-dir` | Path | optional | not set | Explicit directory of <graph>.signals.json sidecars (implies --include-anomaly). |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Context packet, metadata expansion, packet diff, or impact result. Inspect identities, budgets, and omissions; expand can return partial output with status 1.

CLI entry point and delegated output renderers: [src/oparel/cli/context.py](../src/oparel/cli/context.py).

### oparel context brief

Summarize one saved context packet for a continuing conversation.

**Syntax**

```text
oparel context brief [-h] [--format {text,json}] packet
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `packet` | Path | required | not set | Existing context packet path. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Context packet, metadata expansion, packet diff, or impact result. Inspect identities, budgets, and omissions; expand can return partial output with status 1.

CLI entry point and delegated output renderers: [src/oparel/cli/context.py](../src/oparel/cli/context.py).

### oparel context diff

Validate and compare two serialized context packets.

**Syntax**

```text
oparel context diff [-h] [--format {text,json}] left right
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `left` | Path | required | not set | First comparison input. |
| `right` | Path | required | not set | Second comparison input. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Context packet, metadata expansion, packet diff, or impact result. Inspect identities, budgets, and omissions; expand can return partial output with status 1.

CLI entry point and delegated output renderers: [src/oparel/cli/context.py](../src/oparel/cli/context.py).

### oparel context impact

Check whether one saved context packet is affected by the latest graph refresh.

An unknown impact is a distinct outcome; the main CLI returns exit code 1 for that result. Inspect the reported impact instead of assuming all non-error output proves compatibility.

**Syntax**

```text
oparel context impact [-h] --graph GRAPH [--format {text,json}] packet
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `packet` | Path | required | not set | Existing context packet path. |
| `--graph` | text | required | not set | Current local graph name. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Context packet, metadata expansion, packet diff, or impact result. Inspect identities, budgets, and omissions; expand can return partial output with status 1.

CLI entry point and delegated output renderers: [src/oparel/cli/context.py](../src/oparel/cli/context.py).

## grounding

**Source-aware grounding.** Combine a context packet with source identity, dialects, and selected lineage information.

Returns a grounding bundle. Registered logical sources contribute routing metadata without credentials. The harness still executes analytical queries.

Contract and workflow: [sdk.md](#python-sdk).

Example:

```bash
oparel grounding warehouse "customer revenue" --mode bm25 --format json
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel grounding`](#oparel-grounding) | Compile agent-ready context with source, dialect, and optional lineage identity. |

### oparel grounding

Compile agent-ready context with source, dialect, and optional lineage identity.

**Syntax**

```text
oparel grounding [-h] [--namespace NAMESPACE] [--lineage LINEAGES] [--source SOURCES]
                        [--trace TRACE_REFERENCE] [--lineage-limit LINEAGE_LIMIT]
                        [--lineage-mode {lexical,bm25,vector,hybrid}]
                        [--lineage-state {draft,review_required,validated}]
                        [--seed-limit SEED_LIMIT] [--max-objects MAX_OBJECTS]
                        [--max-joins MAX_JOINS] [--max-hops MAX_HOPS]
                        [--max-trace-hops MAX_TRACE_HOPS]
                        [--max-fields-per-object MAX_FIELDS_PER_OBJECT]
                        [--max-characters MAX_CHARACTERS] [--mode {lexical,bm25,vector,hybrid}]
                        [--model MODEL_PATH] [--threads N_THREADS] [--workspace NAME]
                        [--system SYSTEMS] [--graph GRAPHS] [--area AREAS] [--scope-schema SCHEMAS]
                        [--zone ZONES] [--scope-object SCOPE_OBJECTS] [--focus FOCUSES]
                        [--annotation-state {draft,validated,rejected,deferred,review_required}]
                        [--validated-only]
                        [--logical-hints {confirmed_only,confirmed_then_candidates,include_candidates}]
                        [--format {text,json}]
                        [name] query
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | optional; optional positional | not set | Graph name; omit it with --workspace NAME. |
| `query` | text | required | not set | Analytical question or compact search query. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--lineage` | text | optional; repeatable | not set | Lineage documents to include. |
| `--source` | text | optional; repeatable | not set | Select a logical execution source; repeat for multi-graph context. |
| `--trace` | text | optional | not set | Optional exact reference to trace. |
| `--lineage-limit` | int | optional | `8` | Maximum lineage matches. |
| `--lineage-mode` | text; `lexical`, `bm25`, `vector`, `hybrid` | optional | `bm25` | Lineage retrieval mode. |
| `--lineage-state` | text; `draft`, `review_required`, `validated` | optional; repeatable | not set | Allowed lineage review states. |
| `--seed-limit` | int | optional | `3` | Maximum retrieval seed count. |
| `--max-objects` | int | optional | `10` | Maximum selected objects. |
| `--max-joins` | int | optional | `12` | Maximum selected joins. |
| `--max-hops` | int | optional | `2` | Maximum traversal/expansion depth. |
| `--max-trace-hops` | int | optional | `12` | Maximum lineage-trace depth. |
| `--max-fields-per-object` | int | optional | `12` | Maximum fields per object. |
| `--max-characters` | int | optional | `24000` | Character budget; not a tokenizer-based token limit. |
| `--mode` | text; `lexical`, `bm25`, `vector`, `hybrid` | optional | `lexical` | Mode for this command; allowed values are listed separately. |
| `--model` | Path | optional | not set | Local embedding model path. |
| `--threads` | int | optional | not set | Local model thread count. |
| `--workspace` | text | optional | not set | Use this workspace's resolved scope instead of a single graph. |
| `--system` | text | optional; repeatable | not set | System scope selection. |
| `--graph` | text | optional; repeatable | not set | Graph names to include. |
| `--area` | text | optional; repeatable | not set | Area scope selection. |
| `--scope-schema` | text | optional; repeatable | not set | Workspace schema as GRAPH:NAMESPACE; repeat for a union. |
| `--zone` | text | optional; repeatable | not set | Zone scope selection. |
| `--scope-object` | text | optional; repeatable | not set | Hard workspace boundary as GRAPH:OBJECT_ID; repeat for a union. |
| `--focus` | text | optional; repeatable | not set | Limit a workspace operation to a current saved focus; repeat for a union. |
| `--annotation-state` | text; `draft`, `validated`, `rejected`, `deferred`, `review_required` | optional; repeatable | not set | Include semantic annotations in one or more review states. |
| `--validated-only` | flag | optional | `False` | Include only human-validated semantic annotations. |
| `--logical-hints` | text; `confirmed_only`, `confirmed_then_candidates`, `include_candidates` | optional | not set | Include bounded logical hints for selected objects; disabled by default. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Grounding bundle with stable and dynamic sections, source routing metadata, context, selected lineage, and hashes.

CLI entry point and delegated output renderers: [src/oparel/cli/grounding.py](../src/oparel/cli/grounding.py).

## annotation

**Annotation tasks and review.** Plan knowledge work, hand a task to the harness, apply a proposal, and review its meaning.

Plan/next do not invoke a generation provider. Optional samples/profiles can involve source reads. Apply writes a draft; validate/reject/defer and edit change reviewable knowledge. Table and field review must be considered separately.

Contract and workflow: [retail-demo.md](retail-demo.md).

Example:

```bash
oparel annotation plan --focus report-01 --format json
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel annotation plan`](#oparel-annotation-plan) | List annotation tasks without calling an API provider. |
 | [`oparel annotation next`](#oparel-annotation-next) | Return the next scoped annotation task as JSON for the coding agent. |
 | [`oparel annotation apply`](#oparel-annotation-apply) | Validate and apply one coding-agent proposal as a draft. |
 | [`oparel annotation list`](#oparel-annotation-list) | List object and field annotation proposals for review. |
 | [`oparel annotation coverage`](#oparel-annotation-coverage) | Annotation, role and grain coverage of a graph or workspace; what to annotate next. |
 | [`oparel annotation show`](#oparel-annotation-show) | Show one object or field annotation and its review history. |
 | [`oparel annotation edit`](#oparel-annotation-edit) | Create or update one bounded object or field annotation. |
 | [`oparel annotation edit-batch`](#oparel-annotation-edit-batch) | Atomically create or update multiple object and field annotations in one save. |
 | [`oparel annotation propose-grain`](#oparel-annotation-propose-grain) | Offer measured key columns as the grain of a table; a person decides on it. |
 | [`oparel annotation validate`](#oparel-annotation-validate) | Mark one annotation as validated by a human. |
 | [`oparel annotation reject`](#oparel-annotation-reject) | Mark one annotation as rejected by a human. |
 | [`oparel annotation defer`](#oparel-annotation-defer) | Mark one annotation as deferred by a human. |

### oparel annotation plan

List annotation tasks without calling an API provider.

Supply exactly one graph NAME or --focus FOCUS. The JSON plan includes count and tasks with graph_name, id, target, target_id, and context_documents.

**Syntax**

```text
oparel annotation plan [-h] [--focus FOCUS] [--namespace NAMESPACE] [--object OBJECTS]
                              [--limit LIMIT] [--include-annotated] [--knowledge {none,scoped}]
                              [--knowledge-document KNOWLEDGE_DOCUMENTS]
                              [--knowledge-workspace KNOWLEDGE_WORKSPACE]
                              [--max-knowledge-characters MAX_KNOWLEDGE_CHARACTERS]
                              [--format {text,json}]
                              [name]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | optional; optional positional | not set | Graph name. |
| `--focus` | text | optional | not set | Plan only objects reached by this focus. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--object` | text | optional; repeatable | not set | Selected object references. |
| `--limit` | int | optional | not set | Maximum number of items for this operation. |
| `--include-annotated` | flag | optional | `False` | Plan complete objects instead of filling only missing annotations. |
| `--knowledge` | text; `none`, `scoped` | optional | `none` | Include no automatic documents (default) or resolve matching scopes. |
| `--knowledge-document` | text | optional; repeatable | not set | Include one document explicitly; repeat for more. |
| `--knowledge-workspace` | text | optional | not set | Workspace used to resolve system-scoped documents. |
| `--max-knowledge-characters` | int | optional | `12000` | Knowledge-document character budget. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

### oparel annotation next

Return the next scoped annotation task as JSON for the coding agent.

Supply exactly one graph NAME or --focus FOCUS. The returned workfile is intended for the harness model. Use graph annotate for direct provider execution.

**Syntax**

```text
oparel annotation next [-h] [--focus FOCUS] [--namespace NAMESPACE] [--object OBJECTS]
                              [--include-annotated] [--samples SAMPLES]
                              [--profile-rows PROFILE_ROWS] [--include-small-domain-values]
                              [--config CONFIG] [--knowledge {none,scoped}]
                              [--knowledge-document KNOWLEDGE_DOCUMENTS]
                              [--knowledge-workspace KNOWLEDGE_WORKSPACE]
                              [--max-knowledge-characters MAX_KNOWLEDGE_CHARACTERS]
                              [--format {text,json}]
                              [name]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | optional; optional positional | not set | Graph name. |
| `--focus` | text | optional | not set | Return the next task inside this focus. |
| `--namespace, --schema` | text | optional | not set | Namespace/schema filter. |
| `--object` | text | optional; repeatable | not set | Selected object references. |
| `--include-annotated` | flag | optional | `False` | Return a complete-object task instead of a missing-only delta. |
| `--samples` | int | optional | `0` | Maximum requested sample rows; zero disables samples where supported. |
| `--profile-rows` | int | optional | `0` | Row budget for optional profiling. |
| `--include-small-domain-values` | flag | optional | `False` | Explicitly allow small-domain values in ephemeral annotation input. |
| `--config` | Path | optional | not set | Private connector configuration. |
| `--knowledge` | text; `none`, `scoped` | optional | `none` | Include no automatic documents (default) or resolve matching scopes. |
| `--knowledge-document` | text | optional; repeatable | not set | Include one document explicitly; repeat for more. |
| `--knowledge-workspace` | text | optional | not set | Workspace used to resolve system-scoped documents. |
| `--max-knowledge-characters` | int | optional | `12000` | Knowledge-document character budget. |
| `--format` | text; `text`, `json` | optional | `json` | Output format (default: json). |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

### oparel annotation apply

Validate and apply one coding-agent proposal as a draft.

**Syntax**

```text
oparel annotation apply [-h] --input INPUT name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--input` | text | required | not set | Proposal JSON file or '-' for stdin. |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

### oparel annotation list

List object and field annotation proposals for review.

**Syntax**

```text
oparel annotation list [-h] [--state {draft,validated,rejected,deferred,review_required}]
                              [--format {text,json}]
                              name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--state` | text; `draft`, `validated`, `rejected`, `deferred`, `review_required` | optional; repeatable | not set | Limit results to one or more review states. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

### oparel annotation coverage

Annotation, role and grain coverage of a graph or workspace; what to annotate next.

Counts objects by annotation state with annotated, role and grain coverage for one --graph or a --workspace (narrowed by --system), and lists unannotated objects by stored row_count, then label. Prints compact JSON on one line; --format pretty draws bars and tables.

**Syntax**

```text
oparel annotation coverage [-h] [--graph GRAPH_NAME] [--workspace WORKSPACE_NAME]
                                  [--system SYSTEMS] [--limit LIMIT] [--format {text,json,pretty}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--graph` | text | optional | not set | Local graph name. |
| `--workspace` | text | optional | not set | Workspace name. |
| `--system` | text | optional; repeatable | not set | System scope selection. |
| `--limit` | int | optional | `50` | Unannotated objects listed. |
| `--format` | text; `text`, `json`, `pretty` | optional | `text` | Output format (default: text). pretty: human layout; OPAREL_FORMAT=pretty makes it the default. |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

### oparel annotation show

Show one object or field annotation and its review history.

**Syntax**

```text
oparel annotation show [-h] [--format {text,json}] name target
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `target` | text | required | not set | Object, field, or stable node ID. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

### oparel annotation edit

Create or update one bounded object or field annotation.

**Syntax**

```text
oparel annotation edit [-h] --input INPUT --reason REASON [--format {text,json}] name target
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `target` | text | required | not set | Object, field, or stable node ID. |
| `--input` | text | required | not set | Patch JSON file or '-' for stdin. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

### oparel annotation edit-batch

Atomically create or update multiple object and field annotations in one save.

**Syntax**

```text
oparel annotation edit-batch [-h] --input INPUT --reason REASON [--validate]
                                    [--format {text,json}]
                                    name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `--input` | text | required | not set | JSON file or '-' for stdin: list of {target, patch} items or {items: [...]}. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--validate` | flag | optional | `False` | Mark every edited annotation in the batch as validated. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

### oparel annotation propose-grain

Offer measured key columns as the grain of a table; a person decides on it.

**Syntax**

```text
oparel annotation propose-grain [-h] --field FIELDS --rows ROWS --distinct DISTINCT --reason
                                       REASON [--format {text,json}]
                                       name target
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `target` | text | required | not set | Table or view. |
| `--field` | text | required; repeatable | not set | Key column; repeatable. |
| `--rows` | int | required | not set | Rows that were counted. |
| `--distinct` | int | required | not set | Different values of the key columns. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

### oparel annotation validate

Mark one annotation as validated by a human.

**Syntax**

```text
oparel annotation validate [-h] --reason REASON [--include-fields] [--format {text,json}]
                                  name target
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `target` | text | required | not set | Object, field, or stable node ID. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--include-fields` | flag | optional | `False` | Apply the decision to the selected table or view and to each of its fields that has a proposal; fields without a proposal stay unchanged. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

### oparel annotation reject

Mark one annotation as rejected by a human.

**Syntax**

```text
oparel annotation reject [-h] --reason REASON [--include-fields] [--format {text,json}]
                                name target
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `target` | text | required | not set | Object, field, or stable node ID. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--include-fields` | flag | optional | `False` | Apply the decision to the selected table or view and to each of its fields that has a proposal; fields without a proposal stay unchanged. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

### oparel annotation defer

Mark one annotation as deferred by a human.

**Syntax**

```text
oparel annotation defer [-h] --reason REASON [--include-fields] [--format {text,json}]
                               name target
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Name of the resource operated on by this command; see the command purpose. |
| `target` | text | required | not set | Object, field, or stable node ID. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--include-fields` | flag | optional | `False` | Apply the decision to the selected table or view and to each of its fields that has a proposal; fields without a proposal stay unchanged. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Task plan, next task, proposal application, review listing, or annotation record/change. An empty plan is successful and does not mean every field was human-approved.

CLI entry point and delegated output renderers: [src/oparel/cli/annotation.py](../src/oparel/cli/annotation.py).

## relationship

**Physical relationships.** Propose, probe, discover, and review physical field relationships.

Check/discover can query a source. Discovery candidates need separate validation. An inferred join is not ETL data flow; name similarity alone is not proof.

Contract and workflow: [retail-demo.md](retail-demo.md).

Example:

```bash
oparel relationship list warehouse
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel relationship add`](#oparel-relationship-add) | Add a human-defined relationship candidate. |
 | [`oparel relationship check`](#oparel-relationship-check) | Run one bounded aggregate probe for a selected field pair. |
 | [`oparel relationship discover`](#oparel-relationship-discover) | Search a bounded neighborhood around one object for possible joins. |
 | [`oparel relationship list`](#oparel-relationship-list) | List stored human and inferred relationship candidates. |
 | [`oparel relationship validate`](#oparel-relationship-validate) | Mark one inferred relationship as validated by a human. |
 | [`oparel relationship reject`](#oparel-relationship-reject) | Mark one inferred relationship as rejected by a human. |

### oparel relationship add

Add a human-defined relationship candidate.

**Syntax**

```text
oparel relationship add [-h] --from FROM_REFERENCE --to TO_REFERENCE --reason REASON
                               [--validated] [--format {text,json}]
                               name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Local graph name. |
| `--from` | text | required | not set | Source endpoint reference. |
| `--to` | text | required | not set | Target endpoint reference. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--validated` | flag | optional | `False` | Record the explicit validated state. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Relationship records, bounded pair-profile evidence, discovery candidates, or decision result. Validation is a separate explicit state change.

CLI entry point and delegated output renderers: [src/oparel/cli/relationship.py](../src/oparel/cli/relationship.py).

### oparel relationship check

Run one bounded aggregate probe for a selected field pair.

**Syntax**

```text
oparel relationship check [-h] --from FROM_REFERENCE --to TO_REFERENCE --config CONFIG
                                 [--row-limit ROW_LIMIT] [--format {text,json}]
                                 name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Local graph name. |
| `--from` | text | required | not set | Source endpoint reference. |
| `--to` | text | required | not set | Target endpoint reference. |
| `--config` | Path | required | not set | Path to private connector configuration. |
| `--row-limit` | int | optional | `10000` | Bound on source rows examined. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Relationship records, bounded pair-profile evidence, discovery candidates, or decision result. Validation is a separate explicit state change.

CLI entry point and delegated output renderers: [src/oparel/cli/relationship.py](../src/oparel/cli/relationship.py).

### oparel relationship discover

Search a bounded neighborhood around one object for possible joins.

**Syntax**

```text
oparel relationship discover [-h] --object OBJECT_REFERENCE [--field FIELD_NAME] --config
                                    CONFIG [--max-pairs MAX_PAIRS] [--row-limit ROW_LIMIT]
                                    [--min-source-coverage MIN_SOURCE_COVERAGE]
                                    [--min-overlap-count MIN_OVERLAP_COUNT]
                                    [--min-target-uniqueness MIN_TARGET_UNIQUENESS] [--dry-run]
                                    [--focus FOCUS] [--expand-one-hop] [--format {text,json}]
                                    name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Local graph name. |
| `--object` | text | required | not set | Qualified object reference. |
| `--field` | text | optional | not set | Field name within the selected object. |
| `--config` | Path | required | not set | Path to private connector configuration. |
| `--max-pairs` | int | optional | `20` | Candidate pair budget. |
| `--row-limit` | int | optional | `10000` | Bound on source rows examined. |
| `--min-source-coverage` | float | optional | `0.85` | Minimum sampled source coverage. |
| `--min-overlap-count` | int | optional | `3` | Minimum observed overlapping values. |
| `--min-target-uniqueness` | float | optional | `0.9` | Minimum sampled target uniqueness. |
| `--dry-run` | flag | optional | `False` | Plan/preview instead of applying this operation. |
| `--focus` | text | optional | not set | Restrict candidate pairs to objects reached by this focus. |
| `--expand-one-hop` | flag | optional | `False` | Also include objects connected by one observed foreign-key hop. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Relationship records, bounded pair-profile evidence, discovery candidates, or decision result. Validation is a separate explicit state change.

CLI entry point and delegated output renderers: [src/oparel/cli/relationship.py](../src/oparel/cli/relationship.py).

### oparel relationship list

List stored human and inferred relationship candidates.

**Syntax**

```text
oparel relationship list [-h] [--format {text,json}] name
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Local graph name. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Relationship records, bounded pair-profile evidence, discovery candidates, or decision result. Validation is a separate explicit state change.

CLI entry point and delegated output renderers: [src/oparel/cli/relationship.py](../src/oparel/cli/relationship.py).

### oparel relationship validate

Mark one inferred relationship as validated by a human.

**Syntax**

```text
oparel relationship validate [-h] --reason REASON [--format {text,json}] name edge_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Local graph name. |
| `edge_id` | text | required | not set | Relationship candidate ID. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Relationship records, bounded pair-profile evidence, discovery candidates, or decision result. Validation is a separate explicit state change.

CLI entry point and delegated output renderers: [src/oparel/cli/relationship.py](../src/oparel/cli/relationship.py).

### oparel relationship reject

Mark one inferred relationship as rejected by a human.

**Syntax**

```text
oparel relationship reject [-h] --reason REASON [--format {text,json}] name edge_id
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `name` | text | required | not set | Local graph name. |
| `edge_id` | text | required | not set | Relationship candidate ID. |
| `--reason` | text | required | not set | Human-readable reason for the decision or mutation. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Relationship records, bounded pair-profile evidence, discovery candidates, or decision result. Validation is a separate explicit state change.

CLI entry point and delegated output renderers: [src/oparel/cli/relationship.py](../src/oparel/cli/relationship.py).

## retrieval

**Retrieval model selection.** Select embedding and reranker models independently across local and HTTP providers.

Configure saves credential-free project choices without model calls or downloads. Models lists local artifacts or explicitly fetches a provider catalog. Settings reports the selection; reranking is off by default.

Contract and workflow: [local-retrieval.md](contracts.md#local-retrieval).

Example:

```bash
oparel retrieval settings --format json
```

 | Command | Purpose |
 | --- | --- |
 | [`oparel retrieval settings`](#oparel-retrieval-settings) | Show credential-free retrieval settings. |
 | [`oparel retrieval configure`](#oparel-retrieval-configure) | Save model selection; does not download or index. |
 | [`oparel retrieval models`](#oparel-retrieval-models) | List supported local models or fetch a provider catalog. |

### oparel retrieval settings

Show credential-free retrieval settings.

**Syntax**

```text
oparel retrieval settings [-h] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Credential-free embedding/reranker selection or a task-specific model catalog.

CLI entry point and delegated output renderers: [src/oparel/cli/retrieval.py](../src/oparel/cli/retrieval.py).

### oparel retrieval configure

Save model selection; does not download or index.

**Syntax**

```text
oparel retrieval configure [-h] [--embedding-provider EMBEDDING_PROVIDER]
                                  [--embedding-model EMBEDDING_MODEL]
                                  [--embedding-model-path EMBEDDING_MODEL_PATH]
                                  [--reranker-provider RERANKER_PROVIDER]
                                  [--reranker-model RERANKER_MODEL]
                                  [--reranker-model-path RERANKER_MODEL_PATH]
                                  [--rerank-depth RERANK_DEPTH] [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--embedding-provider` | text | optional | not set | local or a configured HTTP profile; none disables reranking. |
| `--embedding-model` | text | optional | not set | Model ID for embedding. |
| `--embedding-model-path` | text | optional | not set | Explicit local GGUF path. |
| `--reranker-provider` | text | optional | not set | local or a configured HTTP profile; none disables reranking. |
| `--reranker-model` | text | optional | not set | Model ID for reranker. |
| `--reranker-model-path` | text | optional | not set | Explicit local GGUF path. |
| `--rerank-depth` | int | optional | not set | Maximum candidates to rerank (1–100). |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Credential-free embedding/reranker selection or a task-specific model catalog.

CLI entry point and delegated output renderers: [src/oparel/cli/retrieval.py](../src/oparel/cli/retrieval.py).

### oparel retrieval models

List supported local models or fetch a provider catalog.

**Syntax**

```text
oparel retrieval models [-h] [--provider PROVIDER] [--task {embedding,reranker}]
                               [--format {text,json}]
```

**Arguments and options**

| Parameter | Type / accepted values | Required / repetition | Default | Meaning |
| --- | --- | --- | --- | --- |
| `-h, --help` | flag | optional | — | show this help message and exit |
| `--provider` | text | optional | `local` | Configured provider profile. |
| `--task` | text; `embedding`, `reranker` | optional | `embedding` | Requested retrieval model capability. |
| `--format` | text; `text`, `json` | optional | `text` | Output format (default: text). |

**Result:** Credential-free embedding/reranker selection or a task-specific model catalog.

CLI entry point and delegated output renderers: [src/oparel/cli/retrieval.py](../src/oparel/cli/retrieval.py).

## Practical sequences

### Discover and annotate a source

```bash
oparel source check warehouse-prod
oparel source build warehouse-prod warehouse
oparel annotation plan warehouse --format json
oparel graph annotate warehouse --provider openrouter --dry-run
oparel graph annotate warehouse --provider openrouter
oparel annotation list warehouse
oparel ui warehouse --edit
```

The source profile and provider must already exist. A successful provider run produces proposals; use the explicit review commands to accept knowledge.

### Analyze ETL and trace a report

```bash
oparel lineage build sales-etl --source imports/sales-etl.json
oparel lineage analyze sales-etl --source imports/sales-etl.json --provider openrouter --review-passes 1
oparel lineage show sales-etl --view status
oparel lineage review sales-etl
oparel focus build report-01 --seed "<measure-reference>" --lineage sales-etl --max-hops 40
oparel annotation plan --focus report-01 --format json
```

Prepare canonical lineage input first. Scheduler order alone is insufficient evidence for physical data flow.

### Retrieve and keep a stable prefix

```bash
oparel search warehouse "customer revenue" --mode bm25
oparel context build warehouse "customer revenue" --mode bm25 --validated-only --format json
oparel context prefix warehouse --validated-only --format json
```

The harness serializes and reuses the prefix and appends changing material separately. Validate budgets, omissions, and revisions before reuse.

### Extend Oparel through a contract

```bash
oparel connector scaffold example-source --output ./example-source
oparel provider scaffold example-provider --output ./example-provider
```

These commands generate inactive code candidates. Follow the generated task documents, implement the contract, test, review, and then install the chosen package. Configuration of a new endpoint using an existing provider adapter does not need a new scaffold.


## Structured results and errors

JSON rendering is command-specific. Inspect --format defaults: some workfile commands emit structured JSON directly, whereas progress and status can use separate output channels. The following contract guide supplies the complete worked input documents and their invariants; serializer links define the exact runtime shape, including conditional fields.

| Output / input | Contract or serializer |
| --- | --- |
| Observed catalog | [CatalogResult](../src/oparel/connectors/contracts.py) |
| Stored graph and annotation | [GraphDocument](../src/oparel/graph/contracts.py), [annotation records](../src/oparel/annotations/contracts.py) |
| Context packet | [Packet contract](contracts.md#context-packets), [serializer](../src/oparel/context/output.py) |
| Grounding bundle | [GroundingBundle](../src/oparel/context/grounding.py) |
| Static lineage input/output | [Input](../src/oparel/lineage/source.py), [stored records](../src/oparel/lineage/contracts.py) |
| Runtime lineage | [Complete input and version rules](contracts.md#runtime-lineage) |
| Compact lineage / focus view, CLI errors | [Compact projections and errors](contracts.md#compact-projections-and-errors) |
| Discovery proposals and observations | [Complete worked payloads](contracts.md#discovery-protocol) |
| Logical topology, mappings, entities and families | [Contracts and examples](contracts.md) |

### JSON example: annotation plan

For a graph with no eligible annotation tasks, `oparel annotation plan GRAPH --format json` emits:

```json
{"count": 0, "tasks": []}
```

Nonempty entries contain `graph_name`, `id`, `target`, `target_id`, and `context_documents`. Apply proposals to their owning graph; a workspace can contain identical target labels in different graphs.

### JSON example: context identity

This is a shape excerpt, not an importable packet. A complete packet has versioned stable/dynamic records and computed hashes:

```json
{"identity": {"stable_hash": "<sha256>", "dynamic_hash": "<sha256>", "packet_hash": "<sha256>"}}
```

Do not manufacture hashes or infer completeness from the presence of an identity. Validate the packet and inspect its omissions.

### Error recovery

| Failure category | Recovery |
| --- | --- |
| Missing resource/configuration | Check the local state root, resource name and private configuration; create/import the prerequisite first. |
| Invalid input or contract version | Use the complete contract shape and allowed fields. Do not silently rename or discard rejected fields. |
| Stale revision/index | Reload the current record; regenerate the dependent artifact/index and retry against its current revision. |
| Provider authentication/timeout/output | Correct the profile or endpoint, inspect the bounded retry policy, and resume only through the supported runner. |
| Scope, policy or review failure | Inspect the resolved scope and review state. Broader privileges or candidate inclusion are explicit choices. |
| Existing artifact | Use the documented refresh/replace workflow if available; create-only imports do not overwrite existing state. |

### Error code index

The entries below are generated from explicit domain Failure constructors in this source tree. The linked source gives the exact condition and message. Dynamically forwarded connector/provider codes are not a closed enum; clients should retain an unknown code and handle failure rather than assume this list exhausts every external system.

| Code | Defined at |
| --- | --- |
| `activation_blocked` | [sync/application.py](../src/oparel/sync/application.py#L424) |
| `activation_pending` | [sync/admin_application.py](../src/oparel/sync/admin_application.py#L203), [sync/application.py](../src/oparel/sync/application.py#L74) |
| `agent_setup_failed` | [oparel/agents.py](../src/oparel/agents.py#L59) |
| `agent_skill_exists` | [oparel/agents.py](../src/oparel/agents.py#L38) |
| `agent_skill_missing` | [oparel/agents.py](../src/oparel/agents.py#L48) |
| `ambiguous_connector` | [connectors/host.py](../src/oparel/connectors/host.py#L74), [connectors/host.py](../src/oparel/connectors/host.py#L283) |
| `ambiguous_lineage_analyzer` | [lineage/analyzers.py](../src/oparel/lineage/analyzers.py#L74) |
| `ambiguous_lineage_reference` | [lineage/traversal.py](../src/oparel/lineage/traversal.py#L1161), [lineage/traversal.py](../src/oparel/lineage/traversal.py#L1198) |
| `ambiguous_logical_joins` | [logical_joins/application.py](../src/oparel/logical_joins/application.py#L240) |
| `ambiguous_retrieval_plugin` | [retrieval/plugins.py](../src/oparel/retrieval/plugins.py#L145) |
| `ambiguous_scope` | [mcp/tools.py](../src/oparel/mcp/tools.py#L1279) |
| `ambiguous_scope_selector` | [workspaces/scope.py](../src/oparel/workspaces/scope.py#L306) |
| `ambiguous_scope_target` | [oparel/active_scope.py](../src/oparel/active_scope.py#L114) |
| `ambiguous_source` | [lineage/trace_application.py](../src/oparel/lineage/trace_application.py#L333) |
| `ambiguous_source_mapping` | [context/grounding_application.py](../src/oparel/context/grounding_application.py#L369) |
| `annotation_complete` | [annotations/tasks.py](../src/oparel/annotations/tasks.py#L122) |
| `annotation_not_found` | [annotations/review.py](../src/oparel/annotations/review.py#L368) |
| `annotation_sample_field_mismatch` | [annotations/tasks.py](../src/oparel/annotations/tasks.py#L274), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L279), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L295) |
| `annotation_sample_target_mismatch` | [annotations/tasks.py](../src/oparel/annotations/tasks.py#L250) |
| `batch_failed` | [annotations/runner.py](../src/oparel/annotations/runner.py#L103) |
| `budget_too_small` | [oparel/budget.py](../src/oparel/budget.py#L104) |
| `bundle_component_unknown` | [bundle/catalog.py](../src/oparel/bundle/catalog.py#L128) |
| `bundle_direct_reference` | [bundle/resolve.py](../src/oparel/bundle/resolve.py#L172) |
| `bundle_hub_clash` | [bundle/catalog.py](../src/oparel/bundle/catalog.py#L114) |
| `bundle_hub_invalid` | [bundle/catalog.py](../src/oparel/bundle/catalog.py#L68) |
| `bundle_hub_missing` | [bundle/catalog.py](../src/oparel/bundle/catalog.py#L64) |
| `bundle_hub_package` | [bundle/catalog.py](../src/oparel/bundle/catalog.py#L100), [bundle/catalog.py](../src/oparel/bundle/catalog.py#L105) |
| `bundle_local_source` | [bundle/builder.py](../src/oparel/bundle/builder.py#L129) |
| `bundle_marker_unknown` | [bundle/resolve.py](../src/oparel/bundle/resolve.py#L194) |
| `bundle_not_a_wheel` | [bundle/builder.py](../src/oparel/bundle/builder.py#L160) |
| `bundle_not_interactive` | [cli/bundle.py](../src/oparel/cli/bundle.py#L99) |
| `bundle_output_exists` | [bundle/application.py](../src/oparel/bundle/application.py#L58) |
| `bundle_output_folder` | [bundle/application.py](../src/oparel/bundle/application.py#L62) |
| `bundle_output_suffix` | [bundle/application.py](../src/oparel/bundle/application.py#L56) |
| `bundle_pip_unavailable` | [bundle/pip.py](../src/oparel/bundle/pip.py#L27), [bundle/resolve.py](../src/oparel/bundle/resolve.py#L277) |
| `bundle_profile_arch` | [bundle/targets.py](../src/oparel/bundle/targets.py#L119), [bundle/targets.py](../src/oparel/bundle/targets.py#L123) |
| `bundle_profile_invalid` | [bundle/targets.py](../src/oparel/bundle/targets.py#L62) |
| `bundle_profile_libc` | [bundle/targets.py](../src/oparel/bundle/targets.py#L86) |
| `bundle_profile_os` | [bundle/targets.py](../src/oparel/bundle/targets.py#L135) |
| `bundle_profile_python` | [bundle/targets.py](../src/oparel/bundle/targets.py#L68), [bundle/targets.py](../src/oparel/bundle/targets.py#L73) |
| `bundle_recipe_conflict` | [cli/bundle.py](../src/oparel/cli/bundle.py#L152) |
| `bundle_recipe_format` | [bundle/contracts.py](../src/oparel/bundle/contracts.py#L184) |
| `bundle_recipe_invalid` | [bundle/contracts.py](../src/oparel/bundle/contracts.py#L180), [bundle/contracts.py](../src/oparel/bundle/contracts.py#L189), [bundle/contracts.py](../src/oparel/bundle/contracts.py#L192) |
| `bundle_recipe_missing` | [bundle/application.py](../src/oparel/bundle/application.py#L77) |
| `bundle_resolve_conflict` | [bundle/resolve.py](../src/oparel/bundle/resolve.py#L119) |
| `bundle_resolve_incomplete` | [bundle/resolve.py](../src/oparel/bundle/resolve.py#L135) |
| `bundle_target_arch` | [bundle/contracts.py](../src/oparel/bundle/contracts.py#L51) |
| `bundle_target_glibc` | [bundle/targets.py](../src/oparel/bundle/targets.py#L180) |
| `bundle_target_invalid` | [bundle/targets.py](../src/oparel/bundle/targets.py#L154) |
| `bundle_target_machine` | [bundle/contracts.py](../src/oparel/bundle/contracts.py#L66) |
| `bundle_target_missing` | [bundle/contracts.py](../src/oparel/bundle/contracts.py#L113) |
| `bundle_target_os` | [bundle/contracts.py](../src/oparel/bundle/contracts.py#L49) |
| `bundle_target_python` | [bundle/contracts.py](../src/oparel/bundle/contracts.py#L54) |
| `bundle_target_required` | [cli/bundle.py](../src/oparel/cli/bundle.py#L162) |
| `bundle_target_version` | [bundle/contracts.py](../src/oparel/bundle/contracts.py#L60), [bundle/contracts.py](../src/oparel/bundle/contracts.py#L62), [bundle/contracts.py](../src/oparel/bundle/contracts.py#L64) |
| `bundle_version_mismatch` | [bundle/application.py](../src/oparel/bundle/application.py#L23) |
| `bundle_wheel_duplicate` | [bundle/resolve.py](../src/oparel/bundle/resolve.py#L248) |
| `bundle_wheel_metadata` | [bundle/resolve.py](../src/oparel/bundle/resolve.py#L246), [bundle/resolve.py](../src/oparel/bundle/resolve.py#L264) |
| `bundle_wheel_name` | [bundle/builder.py](../src/oparel/bundle/builder.py#L173) |
| `bundle_wheel_unsafe_path` | [bundle/builder.py](../src/oparel/bundle/builder.py#L214) |
| `catalog_not_found` | [connectors/catalog.py](../src/oparel/connectors/catalog.py#L51) |
| `change_report_conflict` | [graph/change_store.py](../src/oparel/graph/change_store.py#L26) |
| `change_report_not_found` | [graph/change_store.py](../src/oparel/graph/change_store.py#L52) |
| `change_report_save_failed` | [graph/change_store.py](../src/oparel/graph/change_store.py#L36) |
| `config_not_found` | [connectors/application.py](../src/oparel/connectors/application.py#L185), [connectors/application.py](../src/oparel/connectors/application.py#L194), [sources/application.py](../src/oparel/sources/application.py#L440) |
| `conflicting_annotation_filter` | [annotations/states.py](../src/oparel/annotations/states.py#L19) |
| `conflicting_annotation_samples` | [annotations/application.py](../src/oparel/annotations/application.py#L486) |
| `conflicting_scope_env` | [oparel/active_scope.py](../src/oparel/active_scope.py#L151) |
| `conflicting_scope_flags` | [oparel/active_scope.py](../src/oparel/active_scope.py#L139), [cli/porcelain.py](../src/oparel/cli/porcelain.py#L351) |
| `conflicting_workspace_scope` | [sdk/_scope.py](../src/oparel/sdk/_scope.py#L59), [sdk/_scope.py](../src/oparel/sdk/_scope.py#L79), [sdk/_scope.py](../src/oparel/sdk/_scope.py#L93) |
| `connection_failed` | [files/connector.py](../src/oparel/connectors/files/connector.py#L445), [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L61), [sqlite/observe.py](../src/oparel/connectors/sqlite/observe.py#L82), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L262), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L653) |
| `context_character_budget_too_small` | [context/compiler.py](../src/oparel/context/compiler.py#L507), [context/compiler.py](../src/oparel/context/compiler.py#L560) |
| `context_graph_mismatch` | [context/packets.py](../src/oparel/context/packets.py#L215) |
| `context_object_not_found` | [context/compiler.py](../src/oparel/context/compiler.py#L275) |
| `context_packet_hash_mismatch` | [context/packets.py](../src/oparel/context/packets.py#L162) |
| `context_packet_not_found` | [context/packets.py](../src/oparel/context/packets.py#L122) |
| `database_not_found` | [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L273) |
| `dbt_manifest_not_found` | [lineage/dbt.py](../src/oparel/lineage/dbt.py#L36) |
| `demo_create_failed` | [oparel/demo.py](../src/oparel/demo.py#L73) |
| `demo_exists` | [oparel/demo.py](../src/oparel/demo.py#L51) |
| `derived_relation_already_reviewed` | [topology/contracts.py](../src/oparel/topology/contracts.py#L639) |
| `derived_relation_not_found` | [topology/application.py](../src/oparel/topology/application.py#L126) |
| `discovery_action_not_allowed` | [discovery/actions.py](../src/oparel/discovery/actions.py#L124), [discovery/actions.py](../src/oparel/discovery/actions.py#L133), [discovery/actions.py](../src/oparel/discovery/actions.py#L182), [discovery/actions.py](../src/oparel/discovery/actions.py#L190), [discovery/actions.py](../src/oparel/discovery/actions.py#L293), [discovery/actions.py](../src/oparel/discovery/actions.py#L298), [discovery/actions.py](../src/oparel/discovery/actions.py#L322), [discovery/actions.py](../src/oparel/discovery/actions.py#L377), [discovery/actions.py](../src/oparel/discovery/actions.py#L385), [discovery/actions.py](../src/oparel/discovery/actions.py#L398), [discovery/advice.py](../src/oparel/discovery/advice.py#L64) |
| `discovery_aggregates_not_allowed` | [discovery/checks.py](../src/oparel/discovery/checks.py#L113) |
| `discovery_candidate_exists` | [discovery/actions.py](../src/oparel/discovery/actions.py#L251) |
| `discovery_candidate_not_found` | [discovery/actions.py](../src/oparel/discovery/actions.py#L440), [discovery/promotion.py](../src/oparel/discovery/promotion.py#L109) |
| `discovery_exists` | [discovery/application.py](../src/oparel/discovery/application.py#L147) |
| `discovery_failed` | [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L95), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L333) |
| `discovery_field_not_found` | [discovery/checks.py](../src/oparel/discovery/checks.py#L35), [discovery/checks.py](../src/oparel/discovery/checks.py#L52), [discovery/checks.py](../src/oparel/discovery/checks.py#L163) |
| `discovery_graph_revision_mismatch` | [discovery/checks.py](../src/oparel/discovery/checks.py#L67), [discovery/checks.py](../src/oparel/discovery/checks.py#L156), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L62) |
| `discovery_not_found` | [discovery/store.py](../src/oparel/discovery/store.py#L66) |
| `discovery_observation_exists` | [discovery/actions.py](../src/oparel/discovery/actions.py#L354) |
| `discovery_promotion_failed` | [discovery/promotion.py](../src/oparel/discovery/promotion.py#L174), [discovery/promotion.py](../src/oparel/discovery/promotion.py#L225), [entity_resolution/discovery.py](../src/oparel/entity_resolution/discovery.py#L271), [entity_resolution/discovery.py](../src/oparel/entity_resolution/discovery.py#L281), [entity_resolution/discovery.py](../src/oparel/entity_resolution/discovery.py#L297), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L95) |
| `discovery_provider_not_enabled` | [discovery/advice.py](../src/oparel/discovery/advice.py#L53) |
| `discovery_save_failed` | [discovery/store.py](../src/oparel/discovery/store.py#L57), [discovery/store.py](../src/oparel/discovery/store.py#L117) |
| `discovery_source_graph_mismatch` | [discovery/checks.py](../src/oparel/discovery/checks.py#L100), [discovery/checks.py](../src/oparel/discovery/checks.py#L151) |
| `discovery_source_not_found` | [cli/discovery.py](../src/oparel/cli/discovery.py#L184) |
| `duplicate_canonical_metric` | [metrics/contracts.py](../src/oparel/metrics/contracts.py#L364) |
| `duplicate_focus` | [ui/backend.py](../src/oparel/ui/backend.py#L514) |
| `duplicate_focus_source` | [focus/application.py](../src/oparel/focus/application.py#L162) |
| `duplicate_lineage_definition` | [lineage/analysis_application.py](../src/oparel/lineage/analysis_application.py#L451) |
| `duplicate_lineage_name` | [context/grounding_application.py](../src/oparel/context/grounding_application.py#L341) |
| `duplicate_metric_id` | [metrics/contracts.py](../src/oparel/metrics/contracts.py#L357) |
| `duplicate_source_name` | [context/grounding_application.py](../src/oparel/context/grounding_application.py#L350) |
| `embedding_failed` | [retrieval/index.py](../src/oparel/retrieval/index.py#L346), [retrieval/index.py](../src/oparel/retrieval/index.py#L353), [retrieval/index.py](../src/oparel/retrieval/index.py#L880), [retrieval/vectors.py](../src/oparel/retrieval/vectors.py#L103), [retrieval/vectors.py](../src/oparel/retrieval/vectors.py#L106), [retrieval/vectors.py](../src/oparel/retrieval/vectors.py#L108) |
| `embedding_input_too_long` | [retrieval/remote.py](../src/oparel/retrieval/remote.py#L150) |
| `empty_context_scope` | [context/compiler.py](../src/oparel/context/compiler.py#L347) |
| `empty_context_selection` | [context/compiler.py](../src/oparel/context/compiler.py#L258) |
| `empty_query` | [oparel/search.py](../src/oparel/search.py#L274) |
| `empty_refresh_observation` | [graph/application.py](../src/oparel/graph/application.py#L302) |
| `empty_semantic_proposal` | [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L128) |
| `enrichment_not_allowed` | [sources/application.py](../src/oparel/sources/application.py#L395) |
| `entity_alias_group_exists` | [discovery/identity.py](../src/oparel/discovery/identity.py#L467) |
| `entity_alias_group_required` | [discovery/actions.py](../src/oparel/discovery/actions.py#L334), [discovery/identity.py](../src/oparel/discovery/identity.py#L494) |
| `entity_aliases_not_allowed` | [discovery/checks.py](../src/oparel/discovery/checks.py#L124), [discovery/checks.py](../src/oparel/discovery/checks.py#L135), [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L430), [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L441) |
| `entity_resolution_already_reviewed` | [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L462) |
| `entity_resolution_exists` | [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L61) |
| `entity_resolution_field_not_found` | [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L450), [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L461), [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L474), [entity_resolution/projection.py](../src/oparel/entity_resolution/projection.py#L25) |
| `entity_resolution_graph_revision_mismatch` | [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L277) |
| `entity_resolution_not_found` | [entity_resolution/store.py](../src/oparel/entity_resolution/store.py#L59) |
| `entity_resolution_object_not_found` | [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L191), [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L292) |
| `entity_resolution_save_failed` | [entity_resolution/store.py](../src/oparel/entity_resolution/store.py#L49) |
| `entity_resolution_source_not_found` | [cli/entity.py](../src/oparel/cli/entity.py#L117) |
| `entity_resolution_supersede_required` | [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L387) |
| `entity_resolution_superseded` | [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L252) |
| `expansion_budget_too_small` | [expansion/application.py](../src/oparel/expansion/application.py#L133) |
| `expansion_outside_scope` | [expansion/projections.py](../src/oparel/expansion/projections.py#L161), [expansion/projections.py](../src/oparel/expansion/projections.py#L246), [expansion/projections.py](../src/oparel/expansion/projections.py#L266) |
| `expansion_policy_excluded` | [expansion/projections.py](../src/oparel/expansion/projections.py#L201), [expansion/projections.py](../src/oparel/expansion/projections.py#L221), [expansion/projections.py](../src/oparel/expansion/projections.py#L312) |
| `expansion_target_not_found` | [expansion/projections.py](../src/oparel/expansion/projections.py#L93) |
| `expected_logical_topology_revision_required` | [topology/application.py](../src/oparel/topology/application.py#L59), [topology/application.py](../src/oparel/topology/application.py#L99) |
| `expected_reference_mapping_revision_required` | [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L270) |
| `expired_signing_key` | [sync/authorization.py](../src/oparel/sync/authorization.py#L92) |
| `export_not_allowed` | [sync/export.py](../src/oparel/sync/export.py#L236) |
| `family_proposal_model_required` | [object_families/proposals.py](../src/oparel/object_families/proposals.py#L85) |
| `family_proposals_exist` | [object_families/proposals.py](../src/oparel/object_families/proposals.py#L78), [object_families/proposals.py](../src/oparel/object_families/proposals.py#L155) |
| `family_proposals_lock_failed` | [object_families/proposals.py](../src/oparel/object_families/proposals.py#L487) |
| `family_proposals_locked` | [object_families/proposals.py](../src/oparel/object_families/proposals.py#L481) |
| `family_proposals_not_found` | [object_families/proposals.py](../src/oparel/object_families/proposals.py#L173) |
| `family_proposals_save_failed` | [object_families/proposals.py](../src/oparel/object_families/proposals.py#L460) |
| `family_proposals_started` | [object_families/proposals.py](../src/oparel/object_families/proposals.py#L222) |
| `field_not_found` | [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L367), [relationships/core.py](../src/oparel/relationships/core.py#L236) |
| `focus_outside_scope` | [ui/backend.py](../src/oparel/ui/backend.py#L518) |
| `focus_save_failed` | [focus/store.py](../src/oparel/focus/store.py#L28) |
| `focus_stale` | [focus/application.py](../src/oparel/focus/application.py#L146), [focus/core.py](../src/oparel/focus/core.py#L118) |
| `grain_already_confirmed` | [annotations/grain.py](../src/oparel/annotations/grain.py#L41) |
| `grain_proposal_not_found` | [annotations/grain.py](../src/oparel/annotations/grain.py#L94) |
| `graph_busy` | [graph/store.py](../src/oparel/graph/store.py#L50) |
| `graph_cache_build_failed` | [graph/selective.py](../src/oparel/graph/selective.py#L464) |
| `graph_cache_changed_during_read` | [graph/selective.py](../src/oparel/graph/selective.py#L368) |
| `graph_changed_during_read` | [graph/selective.py](../src/oparel/graph/selective.py#L361), [graph/selective.py](../src/oparel/graph/selective.py#L384), [graph/selective.py](../src/oparel/graph/selective.py#L451), [ui/lazy_family_view.py](../src/oparel/ui/lazy_family_view.py#L93) |
| `graph_conflict` | [graph/application.py](../src/oparel/graph/application.py#L167), [graph/store.py](../src/oparel/graph/store.py#L66) |
| `graph_exists` | [graph/application.py](../src/oparel/graph/application.py#L83), [graph/store.py](../src/oparel/graph/store.py#L72) |
| `graph_in_multiple_systems` | [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L285) |
| `graph_mismatch` | [context/compiler.py](../src/oparel/context/compiler.py#L123) |
| `graph_name_mismatch` | [workspaces/core.py](../src/oparel/workspaces/core.py#L374) |
| `graph_not_found` | [oparel/active_scope.py](../src/oparel/active_scope.py#L81), [workspaces/core.py](../src/oparel/workspaces/core.py#L372), [workspaces/core.py](../src/oparel/workspaces/core.py#L429), [workspaces/core.py](../src/oparel/workspaces/core.py#L539), [workspaces/core.py](../src/oparel/workspaces/core.py#L587) |
| `graph_object_not_found` | [graph/reads.py](../src/oparel/graph/reads.py#L140), [graph/selective.py](../src/oparel/graph/selective.py#L162), [graph/selective.py](../src/oparel/graph/selective.py#L202) |
| `graph_outside_focus` | [relationships/application.py](../src/oparel/relationships/application.py#L127) |
| `graph_outside_scope` | [ui/backend.py](../src/oparel/ui/backend.py#L728), [workspaces/scope.py](../src/oparel/workspaces/scope.py#L101), [workspaces/scope.py](../src/oparel/workspaces/scope.py#L328) |
| `graph_outside_system` | [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L314), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L347) |
| `graph_outside_workspace` | [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L369) |
| `graph_required` | [ui/backend.py](../src/oparel/ui/backend.py#L723) |
| `graph_revision_mismatch` | [graph/selective.py](../src/oparel/graph/selective.py#L526) |
| `graph_save_failed` | [graph/store.py](../src/oparel/graph/store.py#L52), [graph/store.py](../src/oparel/graph/store.py#L100), [graph/store.py](../src/oparel/graph/store.py#L160) |
| `graph_scope_required` | [cli/porcelain.py](../src/oparel/cli/porcelain.py#L1035) |
| `history_gap` | [sync/merge.py](../src/oparel/sync/merge.py#L75) |
| `hub_extension_not_installable` | [hub/application.py](../src/oparel/hub/application.py#L119), [hub/application.py](../src/oparel/hub/application.py#L124), [hub/application.py](../src/oparel/hub/application.py#L129) |
| `hub_fetch_failed` | [hub/catalog.py](../src/oparel/hub/catalog.py#L263), [hub/catalog.py](../src/oparel/hub/catalog.py#L276), [hub/catalog.py](../src/oparel/hub/catalog.py#L284) |
| `hub_install_failed` | [hub/application.py](../src/oparel/hub/application.py#L171) |
| `identity_artifact_exists` | [discovery/identity.py](../src/oparel/discovery/identity.py#L425), [discovery/identity.py](../src/oparel/discovery/identity.py#L489) |
| `identity_inspection_budget_exceeded` | [discovery/identity.py](../src/oparel/discovery/identity.py#L416), [discovery/identity.py](../src/oparel/discovery/identity.py#L460), [discovery/identity.py](../src/oparel/discovery/identity.py#L484) |
| `identity_inventory_exists` | [discovery/identity.py](../src/oparel/discovery/identity.py#L404) |
| `identity_inventory_incomplete` | [discovery/identity.py](../src/oparel/discovery/identity.py#L455), [discovery/runs.py](../src/oparel/discovery/runs.py#L962) |
| `identity_inventory_required` | [discovery/identity.py](../src/oparel/discovery/identity.py#L412) |
| `identity_provider_orchestrator_required` | [discovery/advice.py](../src/oparel/discovery/advice.py#L58) |
| `identity_token_budget_exceeded` | [discovery/identity.py](../src/oparel/discovery/identity.py#L141) |
| `immutable_derived_relation` | [topology/application.py](../src/oparel/topology/application.py#L294), [topology/application.py](../src/oparel/topology/application.py#L307) |
| `immutable_semantic_concept` | [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L93), [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L104) |
| `inbox_not_found` | [sync/inbox.py](../src/oparel/sync/inbox.py#L40) |
| `incomplete_entity_evidence` | [entity_resolution/discovery.py](../src/oparel/entity_resolution/discovery.py#L58), [entity_resolution/discovery.py](../src/oparel/entity_resolution/discovery.py#L74), [entity_resolution/discovery.py](../src/oparel/entity_resolution/discovery.py#L145), [entity_resolution/discovery.py](../src/oparel/entity_resolution/discovery.py#L239) |
| `incomplete_entity_execution` | [entity_resolution/discovery.py](../src/oparel/entity_resolution/discovery.py#L63), [entity_resolution/discovery.py](../src/oparel/entity_resolution/discovery.py#L68) |
| `incomplete_family_proposal` | [object_families/proposals.py](../src/oparel/object_families/proposals.py#L291) |
| `incomplete_identity_validation` | [discovery/promotion.py](../src/oparel/discovery/promotion.py#L277) |
| `incomplete_query_linked_provenance` | [discovery/coverage.py](../src/oparel/discovery/coverage.py#L396), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L163) |
| `incomplete_reference_mapping_evidence` | [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L80), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L85), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L324), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L340) |
| `incomplete_reference_mapping_manifest` | [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L73) |
| `incomplete_snapshot` | [sync/merge.py](../src/oparel/sync/merge.py#L47) |
| `incomplete_write_coverage` | [lineage/core.py](../src/oparel/lineage/core.py#L828) |
| `index_build_failed` | [retrieval/index.py](../src/oparel/retrieval/index.py#L393) |
| `index_checkpoint_failed` | [retrieval/checkpoint.py](../src/oparel/retrieval/checkpoint.py#L56), [retrieval/checkpoint.py](../src/oparel/retrieval/checkpoint.py#L148) |
| `index_not_found` | [retrieval/index.py](../src/oparel/retrieval/index.py#L525) |
| `index_policy_mismatch` | [retrieval/index.py](../src/oparel/retrieval/index.py#L549), [retrieval/index.py](../src/oparel/retrieval/index.py#L567) |
| `invalid_action` | [mcp/metrics_tool.py](../src/oparel/mcp/metrics_tool.py#L18), [mcp/observe_tool.py](../src/oparel/mcp/observe_tool.py#L24), [mcp/tools.py](../src/oparel/mcp/tools.py#L1016), [mcp/tools.py](../src/oparel/mcp/tools.py#L1062), [mcp/tools.py](../src/oparel/mcp/tools.py#L1204) |
| `invalid_active_scope` | [oparel/active_scope.py](../src/oparel/active_scope.py#L47), [oparel/active_scope.py](../src/oparel/active_scope.py#L87) |
| `invalid_annotation_limit` | [annotations/application.py](../src/oparel/annotations/application.py#L121) |
| `invalid_annotation_mode` | [annotations/tasks.py](../src/oparel/annotations/tasks.py#L117) |
| `invalid_annotation_patch` | [annotations/application.py](../src/oparel/annotations/application.py#L248), [annotations/application.py](../src/oparel/annotations/application.py#L255), [annotations/application.py](../src/oparel/annotations/application.py#L261), [annotations/application.py](../src/oparel/annotations/application.py#L267), [annotations/application.py](../src/oparel/annotations/application.py#L279), [annotations/review.py](../src/oparel/annotations/review.py#L98), [annotations/review.py](../src/oparel/annotations/review.py#L104), [annotations/review.py](../src/oparel/annotations/review.py#L109), [annotations/review.py](../src/oparel/annotations/review.py#L111), [annotations/review.py](../src/oparel/annotations/review.py#L116), [annotations/review.py](../src/oparel/annotations/review.py#L121), [annotations/review.py](../src/oparel/annotations/review.py#L387), [annotations/review.py](../src/oparel/annotations/review.py#L398), [annotations/review.py](../src/oparel/annotations/review.py#L407), [cli/annotation.py](../src/oparel/cli/annotation.py#L469), [cli/annotation.py](../src/oparel/cli/annotation.py#L475), [cli/annotation.py](../src/oparel/cli/annotation.py#L498), [cli/porcelain.py](../src/oparel/cli/porcelain.py#L1049), [cli/porcelain.py](../src/oparel/cli/porcelain.py#L1060), [cli/porcelain.py](../src/oparel/cli/porcelain.py#L1066) |
| `invalid_annotation_review` | [annotations/review.py](../src/oparel/annotations/review.py#L317), [annotations/review.py](../src/oparel/annotations/review.py#L321), [annotations/review.py](../src/oparel/annotations/review.py#L327), [annotations/review.py](../src/oparel/annotations/review.py#L334), [annotations/review.py](../src/oparel/annotations/review.py#L340), [annotations/review.py](../src/oparel/annotations/review.py#L352) |
| `invalid_annotation_samples` | [annotations/tasks.py](../src/oparel/annotations/tasks.py#L197), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L211), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L217), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L232), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L243), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L262), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L267), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L284), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L289), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L302) |
| `invalid_annotation_scope` | [annotations/review.py](../src/oparel/annotations/review.py#L223), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L142), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L151), [cli/annotation.py](../src/oparel/cli/annotation.py#L203) |
| `invalid_annotation_state` | [annotations/review.py](../src/oparel/annotations/review.py#L197), [annotations/review.py](../src/oparel/annotations/review.py#L422), [annotations/states.py](../src/oparel/annotations/states.py#L29) |
| `invalid_annotation_target` | [annotations/review.py](../src/oparel/annotations/review.py#L73) |
| `invalid_argument` | [mcp/contracts.py](../src/oparel/mcp/contracts.py#L115), [mcp/contracts.py](../src/oparel/mcp/contracts.py#L121), [mcp/metrics_tool.py](../src/oparel/mcp/metrics_tool.py#L25), [mcp/metrics_tool.py](../src/oparel/mcp/metrics_tool.py#L36), [mcp/metrics_tool.py](../src/oparel/mcp/metrics_tool.py#L43), [mcp/metrics_tool.py](../src/oparel/mcp/metrics_tool.py#L54), [mcp/tools.py](../src/oparel/mcp/tools.py#L700), [mcp/tools.py](../src/oparel/mcp/tools.py#L714), [mcp/tools.py](../src/oparel/mcp/tools.py#L900), [mcp/tools.py](../src/oparel/mcp/tools.py#L1305), [mcp/tools.py](../src/oparel/mcp/tools.py#L1327), [mcp/tools.py](../src/oparel/mcp/tools.py#L1334) |
| `invalid_batch` | [annotations/runner.py](../src/oparel/annotations/runner.py#L44), [annotations/runner.py](../src/oparel/annotations/runner.py#L46) |
| `invalid_batch_size` | [retrieval/application.py](../src/oparel/retrieval/application.py#L112), [retrieval/index.py](../src/oparel/retrieval/index.py#L196), [retrieval/remote.py](../src/oparel/retrieval/remote.py#L158) |
| `invalid_binding_input` | [cli/binding.py](../src/oparel/cli/binding.py#L122) |
| `invalid_binding_limit` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L189) |
| `invalid_binding_scope` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L191), [object_bindings/application.py](../src/oparel/object_bindings/application.py#L196) |
| `invalid_binding_values` | [cli/binding.py](../src/oparel/cli/binding.py#L84), [object_bindings/application.py](../src/oparel/object_bindings/application.py#L185) |
| `invalid_bm25_weight` | [retrieval/ranking.py](../src/oparel/retrieval/ranking.py#L158), [retrieval/ranking.py](../src/oparel/retrieval/ranking.py#L168) |
| `invalid_bootstrap_target` | [context/bootstrap.py](../src/oparel/context/bootstrap.py#L165) |
| `invalid_budget` | [oparel/budget.py](../src/oparel/budget.py#L70), [oparel/budget.py](../src/oparel/budget.py#L80) |
| `invalid_budget_option` | [cli/_args.py](../src/oparel/cli/_args.py#L101), [mcp/tools.py](../src/oparel/mcp/tools.py#L1447), [mcp/tools.py](../src/oparel/mcp/tools.py#L1464) |
| `invalid_catalog` | [connectors/catalog.py](../src/oparel/connectors/catalog.py#L53), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L55), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L62), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L82), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L88), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L93), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L97), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L104), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L109), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L118), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L123), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L132), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L138), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L144), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L159), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L186), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L188), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L215), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L224), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L229), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L237), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L246), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L253), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L260), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L265), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L272), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L280), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L285), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L291), [connectors/catalog.py](../src/oparel/connectors/catalog.py#L297), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L292) |
| `invalid_change_report` | [graph/change_store.py](../src/oparel/graph/change_store.py#L58), [graph/change_store.py](../src/oparel/graph/change_store.py#L63), [graph/changes.py](../src/oparel/graph/changes.py#L46), [graph/changes.py](../src/oparel/graph/changes.py#L335), [graph/changes.py](../src/oparel/graph/changes.py#L343), [graph/refresh.py](../src/oparel/graph/refresh.py#L53), [graph/refresh.py](../src/oparel/graph/refresh.py#L55), [graph/refresh.py](../src/oparel/graph/refresh.py#L58), [graph/refresh.py](../src/oparel/graph/refresh.py#L129), [graph/refresh.py](../src/oparel/graph/refresh.py#L133), [graph/refresh.py](../src/oparel/graph/refresh.py#L511), [graph/refresh.py](../src/oparel/graph/refresh.py#L518) |
| `invalid_completeness` | [sync/publish_application.py](../src/oparel/sync/publish_application.py#L141), [sync/publish_application.py](../src/oparel/sync/publish_application.py#L145) |
| `invalid_config` | [connectors/application.py](../src/oparel/connectors/application.py#L70), [connectors/application.py](../src/oparel/connectors/application.py#L196), [connectors/application.py](../src/oparel/connectors/application.py#L220), [connectors/application.py](../src/oparel/connectors/application.py#L245), [connectors/application.py](../src/oparel/connectors/application.py#L259), [connectors/application.py](../src/oparel/connectors/application.py#L264), [connectors/application.py](../src/oparel/connectors/application.py#L280), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L34), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L40), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L45), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L67), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L71), [connectors/credentials.py](../src/oparel/connectors/credentials.py#L36), [connectors/credentials.py](../src/oparel/connectors/credentials.py#L52), [connectors/credentials.py](../src/oparel/connectors/credentials.py#L57), [connectors/credentials.py](../src/oparel/connectors/credentials.py#L69), [connectors/credentials.py](../src/oparel/connectors/credentials.py#L101), [connectors/host.py](../src/oparel/connectors/host.py#L121), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L646), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L719), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L725), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L731), [providers/config.py](../src/oparel/providers/config.py#L286), [providers/config.py](../src/oparel/providers/config.py#L289), [providers/config.py](../src/oparel/providers/config.py#L408) |
| `invalid_config_reference` | [sources/application.py](../src/oparel/sources/application.py#L432), [sources/application.py](../src/oparel/sources/application.py#L448), [sources/contracts.py](../src/oparel/sources/contracts.py#L192), [sources/contracts.py](../src/oparel/sources/contracts.py#L208) |
| `invalid_connector_name` | [connectors/authoring.py](../src/oparel/connectors/authoring.py#L22) |
| `invalid_content_type` | [ui/server.py](../src/oparel/ui/server.py#L99) |
| `invalid_context_budget` | [context/bootstrap.py](../src/oparel/context/bootstrap.py#L173), [context/compiler.py](../src/oparel/context/compiler.py#L427), [context/compiler.py](../src/oparel/context/compiler.py#L429), [context/compiler.py](../src/oparel/context/compiler.py#L431), [context/compiler.py](../src/oparel/context/compiler.py#L433), [context/compiler.py](../src/oparel/context/compiler.py#L435), [context/compiler.py](../src/oparel/context/compiler.py#L437), [context/compiler.py](../src/oparel/context/compiler.py#L442), [context/compiler.py](../src/oparel/context/compiler.py#L456), [context/compiler.py](../src/oparel/context/compiler.py#L461), [context/compiler.py](../src/oparel/context/compiler.py#L466), [context/compiler.py](../src/oparel/context/compiler.py#L471) |
| `invalid_context_expansion` | [cli/context_expand.py](../src/oparel/cli/context_expand.py#L47), [cli/context_expand.py](../src/oparel/cli/context_expand.py#L50), [expansion/contracts.py](../src/oparel/expansion/contracts.py#L179) |
| `invalid_context_packet` | [context/guidance.py](../src/oparel/context/guidance.py#L572), [context/guidance.py](../src/oparel/context/guidance.py#L624), [context/guidance.py](../src/oparel/context/guidance.py#L640), [context/guidance.py](../src/oparel/context/guidance.py#L673), [context/guidance.py](../src/oparel/context/guidance.py#L715), [context/guidance.py](../src/oparel/context/guidance.py#L723), [context/guidance.py](../src/oparel/context/guidance.py#L731), [context/guidance.py](../src/oparel/context/guidance.py#L739), [context/packets.py](../src/oparel/context/packets.py#L127), [context/packets.py](../src/oparel/context/packets.py#L132), [context/packets.py](../src/oparel/context/packets.py#L294), [context/packets.py](../src/oparel/context/packets.py#L304), [context/packets.py](../src/oparel/context/packets.py#L311), [context/packets.py](../src/oparel/context/packets.py#L317), [context/packets.py](../src/oparel/context/packets.py#L322), [context/packets.py](../src/oparel/context/packets.py#L351), [context/packets.py](../src/oparel/context/packets.py#L355), [context/packets.py](../src/oparel/context/packets.py#L369), [context/packets.py](../src/oparel/context/packets.py#L375) |
| `invalid_coverage_limit` | [annotations/application.py](../src/oparel/annotations/application.py#L578) |
| `invalid_coverage_scope` | [annotations/application.py](../src/oparel/annotations/application.py#L564), [annotations/application.py](../src/oparel/annotations/application.py#L571) |
| `invalid_cursor` | [oparel/budget.py](../src/oparel/budget.py#L128), [oparel/budget.py](../src/oparel/budget.py#L144) |
| `invalid_dbt_manifest` | [lineage/dbt.py](../src/oparel/lineage/dbt.py#L38), [lineage/dbt.py](../src/oparel/lineage/dbt.py#L358) |
| `invalid_dbt_mapping` | [cli/lineage.py](../src/oparel/cli/lineage.py#L426) |
| `invalid_demo_data` | [oparel/demo.py](../src/oparel/demo.py#L94) |
| `invalid_demo_version` | [oparel/demo.py](../src/oparel/demo.py#L45) |
| `invalid_discovery` | [cli/discovery.py](../src/oparel/cli/discovery.py#L188), [cli/discovery.py](../src/oparel/cli/discovery.py#L192), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L47), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L54), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L60), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L82), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L93), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L99), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L105), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L108), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L114), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L117), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L131), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L139), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L144), [discovery/_parse.py](../src/oparel/discovery/_parse.py#L156), [discovery/actions.py](../src/oparel/discovery/actions.py#L257), [discovery/actions.py](../src/oparel/discovery/actions.py#L274), [discovery/actions.py](../src/oparel/discovery/actions.py#L345), [discovery/advice.py](../src/oparel/discovery/advice.py#L42), [discovery/application.py](../src/oparel/discovery/application.py#L93), [discovery/application.py](../src/oparel/discovery/application.py#L95), [discovery/application.py](../src/oparel/discovery/application.py#L100), [discovery/application.py](../src/oparel/discovery/application.py#L106), [discovery/application.py](../src/oparel/discovery/application.py#L201), [discovery/application.py](../src/oparel/discovery/application.py#L219), [discovery/checks.py](../src/oparel/discovery/checks.py#L38), [discovery/checks.py](../src/oparel/discovery/checks.py#L56), [discovery/checks.py](../src/oparel/discovery/checks.py#L95), [discovery/programs.py](../src/oparel/discovery/programs.py#L52), [discovery/programs.py](../src/oparel/discovery/programs.py#L57), [discovery/programs.py](../src/oparel/discovery/programs.py#L145), [discovery/programs.py](../src/oparel/discovery/programs.py#L223), [discovery/programs.py](../src/oparel/discovery/programs.py#L276), [discovery/programs.py](../src/oparel/discovery/programs.py#L281), [discovery/programs.py](../src/oparel/discovery/programs.py#L285), [discovery/programs.py](../src/oparel/discovery/programs.py#L291), [discovery/programs.py](../src/oparel/discovery/programs.py#L297), [discovery/programs.py](../src/oparel/discovery/programs.py#L302), [discovery/programs.py](../src/oparel/discovery/programs.py#L306), [discovery/programs.py](../src/oparel/discovery/programs.py#L310), [discovery/programs.py](../src/oparel/discovery/programs.py#L314), [discovery/programs.py](../src/oparel/discovery/programs.py#L318), [discovery/programs.py](../src/oparel/discovery/programs.py#L324), [discovery/programs.py](../src/oparel/discovery/programs.py#L328), [discovery/programs.py](../src/oparel/discovery/programs.py#L338), [discovery/programs.py](../src/oparel/discovery/programs.py#L344), [discovery/programs.py](../src/oparel/discovery/programs.py#L349), [discovery/programs.py](../src/oparel/discovery/programs.py#L354), [discovery/programs.py](../src/oparel/discovery/programs.py#L360), [discovery/programs.py](../src/oparel/discovery/programs.py#L366), [discovery/programs.py](../src/oparel/discovery/programs.py#L372), [discovery/programs.py](../src/oparel/discovery/programs.py#L377), [discovery/programs.py](../src/oparel/discovery/programs.py#L382), [discovery/programs.py](../src/oparel/discovery/programs.py#L387), [discovery/programs.py](../src/oparel/discovery/programs.py#L395), [discovery/programs.py](../src/oparel/discovery/programs.py#L402), [discovery/programs.py](../src/oparel/discovery/programs.py#L408), [discovery/runs.py](../src/oparel/discovery/runs.py#L132), [discovery/runs.py](../src/oparel/discovery/runs.py#L139), [discovery/runs.py](../src/oparel/discovery/runs.py#L146), [discovery/runs.py](../src/oparel/discovery/runs.py#L156), [discovery/runs.py](../src/oparel/discovery/runs.py#L167), [discovery/runs.py](../src/oparel/discovery/runs.py#L276), [discovery/runs.py](../src/oparel/discovery/runs.py#L279), [discovery/runs.py](../src/oparel/discovery/runs.py#L313), [discovery/runs.py](../src/oparel/discovery/runs.py#L317), [discovery/runs.py](../src/oparel/discovery/runs.py#L321), [discovery/runs.py](../src/oparel/discovery/runs.py#L325), [discovery/runs.py](../src/oparel/discovery/runs.py#L329), [discovery/runs.py](../src/oparel/discovery/runs.py#L387), [discovery/runs.py](../src/oparel/discovery/runs.py#L394), [discovery/runs.py](../src/oparel/discovery/runs.py#L422), [discovery/runs.py](../src/oparel/discovery/runs.py#L426), [discovery/runs.py](../src/oparel/discovery/runs.py#L435), [discovery/runs.py](../src/oparel/discovery/runs.py#L442), [discovery/runs.py](../src/oparel/discovery/runs.py#L447), [discovery/runs.py](../src/oparel/discovery/runs.py#L453), [discovery/runs.py](../src/oparel/discovery/runs.py#L457), [discovery/runs.py](../src/oparel/discovery/runs.py#L461), [discovery/runs.py](../src/oparel/discovery/runs.py#L465), [discovery/runs.py](../src/oparel/discovery/runs.py#L472), [discovery/runs.py](../src/oparel/discovery/runs.py#L617), [discovery/runs.py](../src/oparel/discovery/runs.py#L621), [discovery/runs.py](../src/oparel/discovery/runs.py#L626), [discovery/runs.py](../src/oparel/discovery/runs.py#L675), [discovery/runs.py](../src/oparel/discovery/runs.py#L727), [discovery/runs.py](../src/oparel/discovery/runs.py#L734), [discovery/runs.py](../src/oparel/discovery/runs.py#L740), [discovery/runs.py](../src/oparel/discovery/runs.py#L744), [discovery/runs.py](../src/oparel/discovery/runs.py#L753), [discovery/runs.py](../src/oparel/discovery/runs.py#L759), [discovery/runs.py](../src/oparel/discovery/runs.py#L765), [discovery/runs.py](../src/oparel/discovery/runs.py#L774), [discovery/runs.py](../src/oparel/discovery/runs.py#L780), [discovery/runs.py](../src/oparel/discovery/runs.py#L788), [discovery/runs.py](../src/oparel/discovery/runs.py#L836), [discovery/runs.py](../src/oparel/discovery/runs.py#L841), [discovery/runs.py](../src/oparel/discovery/runs.py#L845), [discovery/runs.py](../src/oparel/discovery/runs.py#L855), [discovery/runs.py](../src/oparel/discovery/runs.py#L859), [discovery/runs.py](../src/oparel/discovery/runs.py#L867), [discovery/runs.py](../src/oparel/discovery/runs.py#L872), [discovery/runs.py](../src/oparel/discovery/runs.py#L883), [discovery/runs.py](../src/oparel/discovery/runs.py#L895), [discovery/runs.py](../src/oparel/discovery/runs.py#L900), [discovery/runs.py](../src/oparel/discovery/runs.py#L915), [discovery/runs.py](../src/oparel/discovery/runs.py#L922), [discovery/runs.py](../src/oparel/discovery/runs.py#L937), [discovery/runs.py](../src/oparel/discovery/runs.py#L944), [discovery/runs.py](../src/oparel/discovery/runs.py#L951), [discovery/store.py](../src/oparel/discovery/store.py#L70), [discovery/store.py](../src/oparel/discovery/store.py#L74), [discovery/store.py](../src/oparel/discovery/store.py#L77) |
| `invalid_discovery_id` | [discovery/store.py](../src/oparel/discovery/store.py#L102) |
| `invalid_discovery_promotion` | [discovery/promotion.py](../src/oparel/discovery/promotion.py#L59), [discovery/promotion.py](../src/oparel/discovery/promotion.py#L65), [discovery/promotion.py](../src/oparel/discovery/promotion.py#L76), [discovery/promotion.py](../src/oparel/discovery/promotion.py#L88), [discovery/promotion.py](../src/oparel/discovery/promotion.py#L114), [discovery/promotion.py](../src/oparel/discovery/promotion.py#L124), [discovery/promotion.py](../src/oparel/discovery/promotion.py#L197), [entity_resolution/discovery.py](../src/oparel/entity_resolution/discovery.py#L46), [entity_resolution/discovery.py](../src/oparel/entity_resolution/discovery.py#L51), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L52), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L57), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L67) |
| `invalid_enrichment_permission` | [sources/contracts.py](../src/oparel/sources/contracts.py#L74), [sources/contracts.py](../src/oparel/sources/contracts.py#L158) |
| `invalid_enrichment_policy` | [sources/contracts.py](../src/oparel/sources/contracts.py#L165), [sources/contracts.py](../src/oparel/sources/contracts.py#L172) |
| `invalid_entity_alias_evidence` | [discovery/identity.py](../src/oparel/discovery/identity.py#L473), [discovery/identity.py](../src/oparel/discovery/identity.py#L502) |
| `invalid_entity_alias_group` | [discovery/identity.py](../src/oparel/discovery/identity.py#L251), [discovery/identity.py](../src/oparel/discovery/identity.py#L257) |
| `invalid_entity_reflection` | [discovery/actions.py](../src/oparel/discovery/actions.py#L223) |
| `invalid_entity_resolution` | [cli/entity.py](../src/oparel/cli/entity.py#L122), [cli/entity.py](../src/oparel/cli/entity.py#L127), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L32), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L40), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L49), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L59), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L69), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L79), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L88), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L97), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L103), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L112), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L121), [entity_resolution/_parse.py](../src/oparel/entity_resolution/_parse.py#L127), [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L177), [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L284), [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L304), [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L318), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L138), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L147), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L152), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L162), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L208), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L305), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L322), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L334), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L342), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L350), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L355), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L385), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L393), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L403), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L409), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L420), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L434), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L439), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L447), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L54), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L59), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L65), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L262), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L290), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L347), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L357), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L378), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L394), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L399), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L404), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L420), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L426), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L437), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L442), [entity_resolution/store.py](../src/oparel/entity_resolution/store.py#L64), [entity_resolution/store.py](../src/oparel/entity_resolution/store.py#L69), [entity_resolution/store.py](../src/oparel/entity_resolution/store.py#L75) |
| `invalid_entity_resolution_id` | [entity_resolution/store.py](../src/oparel/entity_resolution/store.py#L97) |
| `invalid_entity_resolution_import` | [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L44) |
| `invalid_entity_resolution_mode` | [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L119), [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L172) |
| `invalid_entity_resolution_supersede` | [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L395) |
| `invalid_entrypoint` | [connectors/host.py](../src/oparel/connectors/host.py#L83), [connectors/host.py](../src/oparel/connectors/host.py#L167), [connectors/host.py](../src/oparel/connectors/host.py#L179), [connectors/host.py](../src/oparel/connectors/host.py#L206) |
| `invalid_expansion_input` | [cli/context_expand.py](../src/oparel/cli/context_expand.py#L88), [expansion/projections.py](../src/oparel/expansion/projections.py#L61), [expansion/projections.py](../src/oparel/expansion/projections.py#L173) |
| `invalid_expansion_stdin` | [cli/context_expand.py](../src/oparel/cli/context_expand.py#L42) |
| `invalid_family_proposals` | [object_families/proposal_contracts.py](../src/oparel/object_families/proposal_contracts.py#L33), [object_families/proposals.py](../src/oparel/object_families/proposals.py#L177) |
| `invalid_field_reference` | [workspaces/core.py](../src/oparel/workspaces/core.py#L581) |
| `invalid_focus` | [focus/contracts.py](../src/oparel/focus/contracts.py#L158), [focus/contracts.py](../src/oparel/focus/contracts.py#L173), [focus/contracts.py](../src/oparel/focus/contracts.py#L179), [focus/contracts.py](../src/oparel/focus/contracts.py#L181), [focus/contracts.py](../src/oparel/focus/contracts.py#L183), [focus/contracts.py](../src/oparel/focus/contracts.py#L189), [focus/contracts.py](../src/oparel/focus/contracts.py#L192), [focus/contracts.py](../src/oparel/focus/contracts.py#L196), [focus/contracts.py](../src/oparel/focus/contracts.py#L198), [focus/contracts.py](../src/oparel/focus/contracts.py#L201), [focus/contracts.py](../src/oparel/focus/contracts.py#L203), [focus/contracts.py](../src/oparel/focus/contracts.py#L210), [focus/contracts.py](../src/oparel/focus/contracts.py#L215), [focus/contracts.py](../src/oparel/focus/contracts.py#L253), [focus/contracts.py](../src/oparel/focus/contracts.py#L275), [focus/contracts.py](../src/oparel/focus/contracts.py#L289), [focus/contracts.py](../src/oparel/focus/contracts.py#L294), [focus/contracts.py](../src/oparel/focus/contracts.py#L300), [focus/contracts.py](../src/oparel/focus/contracts.py#L306), [focus/contracts.py](../src/oparel/focus/contracts.py#L312), [focus/contracts.py](../src/oparel/focus/contracts.py#L318), [focus/contracts.py](../src/oparel/focus/contracts.py#L324), [focus/store.py](../src/oparel/focus/store.py#L43), [focus/store.py](../src/oparel/focus/store.py#L45), [focus/store.py](../src/oparel/focus/store.py#L48) |
| `invalid_focus_name` | [focus/store.py](../src/oparel/focus/store.py#L60) |
| `invalid_focus_scope` | [relationships/application.py](../src/oparel/relationships/application.py#L116) |
| `invalid_grain` | [annotations/grain.py](../src/oparel/annotations/grain.py#L70) |
| `invalid_grain_proposal` | [annotations/grain.py](../src/oparel/annotations/grain.py#L34), [annotations/grain.py](../src/oparel/annotations/grain.py#L215) |
| `invalid_grain_target` | [annotations/grain.py](../src/oparel/annotations/grain.py#L198) |
| `invalid_graph` | [graph/contracts.py](../src/oparel/graph/contracts.py#L105), [graph/contracts.py](../src/oparel/graph/contracts.py#L107), [graph/contracts.py](../src/oparel/graph/contracts.py#L145), [graph/contracts.py](../src/oparel/graph/contracts.py#L147), [graph/contracts.py](../src/oparel/graph/contracts.py#L178), [graph/contracts.py](../src/oparel/graph/contracts.py#L229), [graph/contracts.py](../src/oparel/graph/contracts.py#L247), [graph/contracts.py](../src/oparel/graph/contracts.py#L251), [graph/contracts.py](../src/oparel/graph/contracts.py#L257), [graph/contracts.py](../src/oparel/graph/contracts.py#L265), [graph/contracts.py](../src/oparel/graph/contracts.py#L271), [graph/contracts.py](../src/oparel/graph/contracts.py#L279), [graph/contracts.py](../src/oparel/graph/contracts.py#L282), [graph/contracts.py](../src/oparel/graph/contracts.py#L289), [graph/selective.py](../src/oparel/graph/selective.py#L382), [graph/selective.py](../src/oparel/graph/selective.py#L561), [graph/store.py](../src/oparel/graph/store.py#L113), [graph/store.py](../src/oparel/graph/store.py#L115) |
| `invalid_graph_cache` | [graph/selective.py](../src/oparel/graph/selective.py#L602) |
| `invalid_graph_limit` | [retrieval/application.py](../src/oparel/retrieval/application.py#L354) |
| `invalid_graph_name` | [graph/change_store.py](../src/oparel/graph/change_store.py#L73), [graph/store.py](../src/oparel/graph/store.py#L87), [graph/store.py](../src/oparel/graph/store.py#L237), [retrieval/index.py](../src/oparel/retrieval/index.py#L781) |
| `invalid_graph_object` | [workspaces/core.py](../src/oparel/workspaces/core.py#L614) |
| `invalid_graph_page` | [graph/selective.py](../src/oparel/graph/selective.py#L268) |
| `invalid_graph_revision` | [graph/change_store.py](../src/oparel/graph/change_store.py#L75) |
| `invalid_graph_selection` | [graph/selective.py](../src/oparel/graph/selective.py#L147), [graph/selective.py](../src/oparel/graph/selective.py#L184), [graph/selective.py](../src/oparel/graph/selective.py#L189), [graph/selective.py](../src/oparel/graph/selective.py#L519), [graph/selective.py](../src/oparel/graph/selective.py#L521) |
| `invalid_grounding_limit` | [sdk/grounding.py](../src/oparel/sdk/grounding.py#L151) |
| `invalid_grounding_scope` | [sdk/grounding.py](../src/oparel/sdk/grounding.py#L62), [sdk/grounding.py](../src/oparel/sdk/grounding.py#L90), [sdk/grounding.py](../src/oparel/sdk/grounding.py#L101), [sdk/grounding.py](../src/oparel/sdk/grounding.py#L212), [sdk/grounding.py](../src/oparel/sdk/grounding.py#L218) |
| `invalid_hub_catalog` | [hub/catalog.py](../src/oparel/hub/catalog.py#L99), [hub/catalog.py](../src/oparel/hub/catalog.py#L104), [hub/catalog.py](../src/oparel/hub/catalog.py#L234), [hub/catalog.py](../src/oparel/hub/catalog.py#L239), [hub/catalog.py](../src/oparel/hub/catalog.py#L282), [hub/catalog.py](../src/oparel/hub/catalog.py#L291), [hub/catalog.py](../src/oparel/hub/catalog.py#L296), [hub/contracts.py](../src/oparel/hub/contracts.py#L33), [hub/contracts.py](../src/oparel/hub/contracts.py#L80) |
| `invalid_hub_extra` | [hub/application.py](../src/oparel/hub/application.py#L138) |
| `invalid_identity_candidate` | [discovery/runs.py](../src/oparel/discovery/runs.py#L969), [discovery/runs.py](../src/oparel/discovery/runs.py#L974), [discovery/runs.py](../src/oparel/discovery/runs.py#L985) |
| `invalid_identity_inspection` | [discovery/identity.py](../src/oparel/discovery/identity.py#L385), [discovery/identity.py](../src/oparel/discovery/identity.py#L525), [discovery/identity.py](../src/oparel/discovery/identity.py#L532), [discovery/identity.py](../src/oparel/discovery/identity.py#L540), [discovery/identity.py](../src/oparel/discovery/identity.py#L556), [discovery/identity.py](../src/oparel/discovery/identity.py#L564), [discovery/identity.py](../src/oparel/discovery/identity.py#L572), [discovery/identity.py](../src/oparel/discovery/identity.py#L580), [discovery/identity.py](../src/oparel/discovery/identity.py#L591), [discovery/identity.py](../src/oparel/discovery/identity.py#L599), [discovery/identity.py](../src/oparel/discovery/identity.py#L604), [discovery/identity.py](../src/oparel/discovery/identity.py#L629), [discovery/identity.py](../src/oparel/discovery/identity.py#L634), [discovery/identity.py](../src/oparel/discovery/identity.py#L642), [discovery/identity.py](../src/oparel/discovery/identity.py#L647), [discovery/identity.py](../src/oparel/discovery/identity.py#L655), [discovery/runs.py](../src/oparel/discovery/runs.py#L803), [discovery/runs.py](../src/oparel/discovery/runs.py#L812), [discovery/runs.py](../src/oparel/discovery/runs.py#L827) |
| `invalid_identity_inventory` | [discovery/checks.py](../src/oparel/discovery/checks.py#L166), [discovery/identity.py](../src/oparel/discovery/identity.py#L106), [discovery/identity.py](../src/oparel/discovery/identity.py#L131), [discovery/identity.py](../src/oparel/discovery/identity.py#L136) |
| `invalid_identity_inventory_page` | [discovery/identity.py](../src/oparel/discovery/identity.py#L187), [discovery/identity.py](../src/oparel/discovery/identity.py#L192), [discovery/identity.py](../src/oparel/discovery/identity.py#L421), [discovery/identity.py](../src/oparel/discovery/identity.py#L440), [discovery/identity.py](../src/oparel/discovery/identity.py#L446) |
| `invalid_index` | [retrieval/index.py](../src/oparel/retrieval/index.py#L297), [retrieval/index.py](../src/oparel/retrieval/index.py#L446), [retrieval/index.py](../src/oparel/retrieval/index.py#L533), [retrieval/index.py](../src/oparel/retrieval/index.py#L563), [retrieval/index.py](../src/oparel/retrieval/index.py#L638), [retrieval/index.py](../src/oparel/retrieval/index.py#L652), [retrieval/index.py](../src/oparel/retrieval/index.py#L763), [retrieval/index.py](../src/oparel/retrieval/index.py#L927), [retrieval/index.py](../src/oparel/retrieval/index.py#L933), [retrieval/vectors.py](../src/oparel/retrieval/vectors.py#L52), [retrieval/vectors.py](../src/oparel/retrieval/vectors.py#L54) |
| `invalid_index_checkpoint` | [retrieval/checkpoint.py](../src/oparel/retrieval/checkpoint.py#L86), [retrieval/checkpoint.py](../src/oparel/retrieval/checkpoint.py#L104), [retrieval/checkpoint.py](../src/oparel/retrieval/checkpoint.py#L124), [retrieval/index.py](../src/oparel/retrieval/index.py#L811), [retrieval/index.py](../src/oparel/retrieval/index.py#L831) |
| `invalid_index_namespace` | [retrieval/index.py](../src/oparel/retrieval/index.py#L179) |
| `invalid_knowledge` | [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L201), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L208), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L227), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L233), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L272), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L276), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L278), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L281), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L361), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L363), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L439), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L447), [knowledge/store.py](../src/oparel/knowledge/store.py#L56), [knowledge/store.py](../src/oparel/knowledge/store.py#L61) |
| `invalid_knowledge_budget` | [knowledge/core.py](../src/oparel/knowledge/core.py#L42) |
| `invalid_knowledge_evidence` | [annotations/apply.py](../src/oparel/annotations/apply.py#L177), [annotations/apply.py](../src/oparel/annotations/apply.py#L182) |
| `invalid_knowledge_id` | [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L356), [knowledge/store.py](../src/oparel/knowledge/store.py#L73) |
| `invalid_knowledge_lineage_ref` | [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L101), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L110), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L384), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L389), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L394) |
| `invalid_knowledge_mode` | [knowledge/core.py](../src/oparel/knowledge/core.py#L37) |
| `invalid_knowledge_scope` | [knowledge/application.py](../src/oparel/knowledge/application.py#L229), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L42), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L49), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L53), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L402), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L405), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L412), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L417), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L423), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L428), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L433) |
| `invalid_knowledge_source` | [knowledge/application.py](../src/oparel/knowledge/application.py#L64) |
| `invalid_knowledge_state` | [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L368) |
| `invalid_limit` | [retrieval/ranking.py](../src/oparel/retrieval/ranking.py#L63), [retrieval/search_application.py](../src/oparel/retrieval/search_application.py#L67), [retrieval/search_application.py](../src/oparel/retrieval/search_application.py#L149), [oparel/search.py](../src/oparel/search.py#L271) |
| `invalid_lineage` | [lineage/contracts.py](../src/oparel/lineage/contracts.py#L455), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L503), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L527), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L532), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L548), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L551), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L564), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L567), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L569), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L580), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L586), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L597), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L616), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L618), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L625), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L627), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L631), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L652), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L660), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L687), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L689), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L692), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L697), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L699), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L710), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L718), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L728), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L742), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L746), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L820), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L843), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L975), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L993), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L995), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1008), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1010), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1014), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1023), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1025), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1030), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1036), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1042), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1058), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1066), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1076), [lineage/contracts.py](../src/oparel/lineage/contracts.py#L1085), [lineage/core.py](../src/oparel/lineage/core.py#L890), [lineage/store.py](../src/oparel/lineage/store.py#L56), [lineage/store.py](../src/oparel/lineage/store.py#L58), [lineage/store.py](../src/oparel/lineage/store.py#L61) |
| `invalid_lineage_analysis_cache` | [lineage/analysis_application.py](../src/oparel/lineage/analysis_application.py#L547), [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L64), [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L70), [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L81), [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L89), [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L117), [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L126), [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L138), [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L143), [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L201), [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L212) |
| `invalid_lineage_analysis_failure` | [lineage/core.py](../src/oparel/lineage/core.py#L346) |
| `invalid_lineage_analyzer` | [lineage/analyzers.py](../src/oparel/lineage/analyzers.py#L85) |
| `invalid_lineage_batch` | [lineage/directions.py](../src/oparel/lineage/directions.py#L144) |
| `invalid_lineage_change` | [lineage/refresh.py](../src/oparel/lineage/refresh.py#L105), [lineage/refresh.py](../src/oparel/lineage/refresh.py#L107), [lineage/refresh.py](../src/oparel/lineage/refresh.py#L181), [lineage/refresh.py](../src/oparel/lineage/refresh.py#L185), [lineage/refresh.py](../src/oparel/lineage/refresh.py#L943), [lineage/refresh.py](../src/oparel/lineage/refresh.py#L949), [lineage/refresh.py](../src/oparel/lineage/refresh.py#L956), [lineage/refresh.py](../src/oparel/lineage/refresh.py#L962) |
| `invalid_lineage_change_report` | [lineage/change_store.py](../src/oparel/lineage/change_store.py#L57), [lineage/change_store.py](../src/oparel/lineage/change_store.py#L62) |
| `invalid_lineage_direction` | [lineage/directions.py](../src/oparel/lineage/directions.py#L323) |
| `invalid_lineage_edit` | [cli/lineage_edits.py](../src/oparel/cli/lineage_edits.py#L169), [cli/lineage_edits.py](../src/oparel/cli/lineage_edits.py#L174), [cli/lineage_edits.py](../src/oparel/cli/lineage_edits.py#L183), [cli/lineage_edits.py](../src/oparel/cli/lineage_edits.py#L189), [cli/lineage_edits.py](../src/oparel/cli/lineage_edits.py#L202), [lineage/edit_application.py](../src/oparel/lineage/edit_application.py#L47), [lineage/edits.py](../src/oparel/lineage/edits.py#L756) |
| `invalid_lineage_edits` | [lineage/edits.py](../src/oparel/lineage/edits.py#L682) |
| `invalid_lineage_input` | [lineage/source.py](../src/oparel/lineage/source.py#L148), [lineage/source.py](../src/oparel/lineage/source.py#L153), [lineage/source.py](../src/oparel/lineage/source.py#L173), [lineage/source.py](../src/oparel/lineage/source.py#L176), [lineage/source.py](../src/oparel/lineage/source.py#L188), [lineage/source.py](../src/oparel/lineage/source.py#L207), [lineage/source.py](../src/oparel/lineage/source.py#L210), [lineage/source.py](../src/oparel/lineage/source.py#L235), [lineage/source.py](../src/oparel/lineage/source.py#L251), [lineage/source.py](../src/oparel/lineage/source.py#L258), [lineage/source.py](../src/oparel/lineage/source.py#L274), [lineage/source.py](../src/oparel/lineage/source.py#L280), [lineage/source.py](../src/oparel/lineage/source.py#L299), [lineage/source.py](../src/oparel/lineage/source.py#L305), [lineage/source.py](../src/oparel/lineage/source.py#L312), [lineage/source.py](../src/oparel/lineage/source.py#L329), [lineage/source.py](../src/oparel/lineage/source.py#L337), [lineage/source.py](../src/oparel/lineage/source.py#L348), [lineage/source.py](../src/oparel/lineage/source.py#L354), [lineage/source.py](../src/oparel/lineage/source.py#L363), [lineage/source.py](../src/oparel/lineage/source.py#L368), [lineage/source.py](../src/oparel/lineage/source.py#L375), [lineage/source.py](../src/oparel/lineage/source.py#L381), [lineage/source.py](../src/oparel/lineage/source.py#L392), [lineage/source.py](../src/oparel/lineage/source.py#L397) |
| `invalid_lineage_limit` | [context/grounding_application.py](../src/oparel/context/grounding_application.py#L240) |
| `invalid_lineage_name` | [lineage/change_store.py](../src/oparel/lineage/change_store.py#L75), [lineage/store.py](../src/oparel/lineage/store.py#L79) |
| `invalid_lineage_proposal` | [cli/lineage.py](../src/oparel/cli/lineage.py#L272), [cli/lineage.py](../src/oparel/cli/lineage.py#L274), [lineage/core.py](../src/oparel/lineage/core.py#L232), [lineage/core.py](../src/oparel/lineage/core.py#L581), [lineage/core.py](../src/oparel/lineage/core.py#L668), [lineage/core.py](../src/oparel/lineage/core.py#L710), [lineage/core.py](../src/oparel/lineage/core.py#L715), [lineage/core.py](../src/oparel/lineage/core.py#L736), [lineage/core.py](../src/oparel/lineage/core.py#L759), [lineage/core.py](../src/oparel/lineage/core.py#L788), [lineage/core.py](../src/oparel/lineage/core.py#L794), [lineage/core.py](../src/oparel/lineage/core.py#L873), [lineage/core.py](../src/oparel/lineage/core.py#L943), [lineage/core.py](../src/oparel/lineage/core.py#L952), [lineage/core.py](../src/oparel/lineage/core.py#L961), [lineage/core.py](../src/oparel/lineage/core.py#L966), [lineage/core.py](../src/oparel/lineage/core.py#L975), [lineage/core.py](../src/oparel/lineage/core.py#L989), [lineage/core.py](../src/oparel/lineage/core.py#L994) |
| `invalid_lineage_review` | [cli/lineage.py](../src/oparel/cli/lineage.py#L245), [lineage/review.py](../src/oparel/lineage/review.py#L32), [lineage/review.py](../src/oparel/lineage/review.py#L52) |
| `invalid_lineage_revision` | [lineage/change_store.py](../src/oparel/lineage/change_store.py#L80) |
| `invalid_lineage_run` | [lineage/analysis_application.py](../src/oparel/lineage/analysis_application.py#L81), [lineage/analysis_application.py](../src/oparel/lineage/analysis_application.py#L234) |
| `invalid_lineage_search` | [lineage/traversal.py](../src/oparel/lineage/traversal.py#L236), [lineage/traversal.py](../src/oparel/lineage/traversal.py#L238) |
| `invalid_lineage_target` | [lineage/core.py](../src/oparel/lineage/core.py#L926) |
| `invalid_lineage_trace` | [lineage/traversal.py](../src/oparel/lineage/traversal.py#L467), [lineage/traversal.py](../src/oparel/lineage/traversal.py#L473) |
| `invalid_logical_endpoint` | [topology/endpoint_contracts.py](../src/oparel/topology/endpoint_contracts.py#L43), [topology/endpoint_contracts.py](../src/oparel/topology/endpoint_contracts.py#L51), [topology/endpoint_contracts.py](../src/oparel/topology/endpoint_contracts.py#L56), [topology/endpoint_contracts.py](../src/oparel/topology/endpoint_contracts.py#L77), [topology/endpoints.py](../src/oparel/topology/endpoints.py#L231) |
| `invalid_logical_endpoint_mode` | [topology/endpoints.py](../src/oparel/topology/endpoints.py#L229) |
| `invalid_logical_endpoint_schema` | [topology/endpoints.py](../src/oparel/topology/endpoints.py#L262) |
| `invalid_logical_hint_mode` | [context/hints_application.py](../src/oparel/context/hints_application.py#L46) |
| `invalid_logical_join` | [logical_joins/contracts.py](../src/oparel/logical_joins/contracts.py#L163), [logical_joins/contracts.py](../src/oparel/logical_joins/contracts.py#L215), [logical_joins/store.py](../src/oparel/logical_joins/store.py#L36), [logical_joins/store.py](../src/oparel/logical_joins/store.py#L38), [logical_joins/store.py](../src/oparel/logical_joins/store.py#L41) |
| `invalid_logical_join_endpoint` | [logical_joins/application.py](../src/oparel/logical_joins/application.py#L198) |
| `invalid_logical_join_limit` | [logical_joins/application.py](../src/oparel/logical_joins/application.py#L196) |
| `invalid_logical_join_mode` | [logical_joins/application.py](../src/oparel/logical_joins/application.py#L194) |
| `invalid_logical_join_path` | [logical_joins/store.py](../src/oparel/logical_joins/store.py#L19) |
| `invalid_logical_join_program` | [discovery/logical_program.py](../src/oparel/discovery/logical_program.py#L74) |
| `invalid_logical_join_promotion` | [logical_joins/application.py](../src/oparel/logical_joins/application.py#L90) |
| `invalid_logical_join_review` | [logical_joins/application.py](../src/oparel/logical_joins/application.py#L160) |
| `invalid_logical_topology` | [cli/topology.py](../src/oparel/cli/topology.py#L73), [cli/topology.py](../src/oparel/cli/topology.py#L78), [topology/contracts.py](../src/oparel/topology/contracts.py#L134), [topology/contracts.py](../src/oparel/topology/contracts.py#L156), [topology/contracts.py](../src/oparel/topology/contracts.py#L198), [topology/contracts.py](../src/oparel/topology/contracts.py#L217), [topology/contracts.py](../src/oparel/topology/contracts.py#L316), [topology/contracts.py](../src/oparel/topology/contracts.py#L327), [topology/contracts.py](../src/oparel/topology/contracts.py#L333), [topology/contracts.py](../src/oparel/topology/contracts.py#L341), [topology/contracts.py](../src/oparel/topology/contracts.py#L346), [topology/contracts.py](../src/oparel/topology/contracts.py#L370), [topology/contracts.py](../src/oparel/topology/contracts.py#L441), [topology/contracts.py](../src/oparel/topology/contracts.py#L461), [topology/contracts.py](../src/oparel/topology/contracts.py#L513), [topology/contracts.py](../src/oparel/topology/contracts.py#L525), [topology/contracts.py](../src/oparel/topology/contracts.py#L529), [topology/contracts.py](../src/oparel/topology/contracts.py#L534), [topology/contracts.py](../src/oparel/topology/contracts.py#L539), [topology/contracts.py](../src/oparel/topology/contracts.py#L549), [topology/contracts.py](../src/oparel/topology/contracts.py#L554), [topology/contracts.py](../src/oparel/topology/contracts.py#L559), [topology/contracts.py](../src/oparel/topology/contracts.py#L565), [topology/contracts.py](../src/oparel/topology/contracts.py#L574), [topology/contracts.py](../src/oparel/topology/contracts.py#L581), [topology/contracts.py](../src/oparel/topology/contracts.py#L589), [topology/contracts.py](../src/oparel/topology/contracts.py#L594), [topology/contracts.py](../src/oparel/topology/contracts.py#L600), [topology/contracts.py](../src/oparel/topology/contracts.py#L607), [topology/contracts.py](../src/oparel/topology/contracts.py#L612), [topology/contracts.py](../src/oparel/topology/contracts.py#L618), [topology/contracts.py](../src/oparel/topology/contracts.py#L624), [topology/contracts.py](../src/oparel/topology/contracts.py#L667), [topology/contracts.py](../src/oparel/topology/contracts.py#L700), [topology/contracts.py](../src/oparel/topology/contracts.py#L707), [topology/contracts.py](../src/oparel/topology/contracts.py#L715), [topology/contracts.py](../src/oparel/topology/contracts.py#L723), [topology/contracts.py](../src/oparel/topology/contracts.py#L728), [topology/contracts.py](../src/oparel/topology/contracts.py#L737), [topology/contracts.py](../src/oparel/topology/contracts.py#L751), [topology/contracts.py](../src/oparel/topology/contracts.py#L760), [topology/contracts.py](../src/oparel/topology/contracts.py#L769), [topology/contracts.py](../src/oparel/topology/contracts.py#L781), [topology/contracts.py](../src/oparel/topology/contracts.py#L786), [topology/contracts.py](../src/oparel/topology/contracts.py#L794), [topology/contracts.py](../src/oparel/topology/contracts.py#L802), [topology/contracts.py](../src/oparel/topology/contracts.py#L810), [topology/contracts.py](../src/oparel/topology/contracts.py#L815), [topology/contracts.py](../src/oparel/topology/contracts.py#L821), [topology/contracts.py](../src/oparel/topology/contracts.py#L826), [topology/store.py](../src/oparel/topology/store.py#L65), [topology/store.py](../src/oparel/topology/store.py#L70), [topology/store.py](../src/oparel/topology/store.py#L75) |
| `invalid_logical_topology_graph_name` | [topology/store.py](../src/oparel/topology/store.py#L97) |
| `invalid_logical_topology_import` | [topology/application.py](../src/oparel/topology/application.py#L277), [topology/application.py](../src/oparel/topology/application.py#L299) |
| `invalid_manifest` | [connectors/contracts.py](../src/oparel/connectors/contracts.py#L97), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L128), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L136), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L141), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L147), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L157), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L162), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L167), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L172), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L177), [connectors/host.py](../src/oparel/connectors/host.py#L92), [connectors/host.py](../src/oparel/connectors/host.py#L98), [connectors/host.py](../src/oparel/connectors/host.py#L105), [connectors/host.py](../src/oparel/connectors/host.py#L153), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L69) |
| `invalid_manual_hop` | [lineage/manual.py](../src/oparel/lineage/manual.py#L150), [lineage/manual.py](../src/oparel/lineage/manual.py#L155), [lineage/manual.py](../src/oparel/lineage/manual.py#L164) |
| `invalid_manual_job` | [lineage/manual.py](../src/oparel/lineage/manual.py#L62) |
| `invalid_manual_lineage` | [lineage/manual.py](../src/oparel/lineage/manual.py#L260) |
| `invalid_mcp_response` | [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L203), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L208), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L222), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L301), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L541), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L547), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L554), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L559), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L575), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L581), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L622), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L641), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L682), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L714), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L179), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L218), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L349), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L401), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L483), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L525) |
| `invalid_metric` | [metrics/application.py](../src/oparel/metrics/application.py#L76), [metrics/application.py](../src/oparel/metrics/application.py#L111), [metrics/application.py](../src/oparel/metrics/application.py#L319), [metrics/contracts.py](../src/oparel/metrics/contracts.py#L297) |
| `invalid_metric_binding` | [metrics/resolve.py](../src/oparel/metrics/resolve.py#L97) |
| `invalid_metric_limit` | [metrics/application.py](../src/oparel/metrics/application.py#L279) |
| `invalid_metric_semantics` | [oparel/metric_semantics.py](../src/oparel/metric_semantics.py#L112) |
| `invalid_metrics_document` | [metrics/store.py](../src/oparel/metrics/store.py#L25), [metrics/store.py](../src/oparel/metrics/store.py#L28), [metrics/store.py](../src/oparel/metrics/store.py#L52), [metrics/store.py](../src/oparel/metrics/store.py#L56), [metrics/store.py](../src/oparel/metrics/store.py#L58), [metrics/store.py](../src/oparel/metrics/store.py#L63) |
| `invalid_mode` | [mcp/tools.py](../src/oparel/mcp/tools.py#L276), [mcp/tools.py](../src/oparel/mcp/tools.py#L407), [mcp/tools.py](../src/oparel/mcp/tools.py#L503), [mcp/tools.py](../src/oparel/mcp/tools.py#L618), [mcp/tools.py](../src/oparel/mcp/tools.py#L846) |
| `invalid_model` | [retrieval/local.py](../src/oparel/retrieval/local.py#L72) |
| `invalid_model_bim` | [semantics/tabular.py](../src/oparel/semantics/tabular.py#L560) |
| `invalid_model_source` | [retrieval/local.py](../src/oparel/retrieval/local.py#L153) |
| `invalid_model_target` | [retrieval/local.py](../src/oparel/retrieval/local.py#L87) |
| `invalid_object_binding` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L61), [object_bindings/application.py](../src/oparel/object_bindings/application.py#L100), [object_bindings/contracts.py](../src/oparel/object_bindings/contracts.py#L132) |
| `invalid_object_binding_mode` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L272) |
| `invalid_object_binding_path` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L286) |
| `invalid_object_family` | [cli/family.py](../src/oparel/cli/family.py#L183), [cli/family.py](../src/oparel/cli/family.py#L187), [object_families/application.py](../src/oparel/object_families/application.py#L91), [object_families/application.py](../src/oparel/object_families/application.py#L109), [object_families/contracts.py](../src/oparel/object_families/contracts.py#L270), [object_families/store.py](../src/oparel/object_families/store.py#L51), [object_families/store.py](../src/oparel/object_families/store.py#L55), [object_families/store.py](../src/oparel/object_families/store.py#L60) |
| `invalid_object_family_command` | [cli/family.py](../src/oparel/cli/family.py#L148) |
| `invalid_object_family_filter` | [cli/family.py](../src/oparel/cli/family.py#L123), [object_families/application.py](../src/oparel/object_families/application.py#L365) |
| `invalid_object_family_import` | [object_families/application.py](../src/oparel/object_families/application.py#L188) |
| `invalid_object_family_mode` | [object_families/application.py](../src/oparel/object_families/application.py#L505), [ui/backend.py](../src/oparel/ui/backend.py#L314), [payloads/graph.py](../src/oparel/ui/payloads/graph.py#L162) |
| `invalid_object_family_page` | [object_families/application.py](../src/oparel/object_families/application.py#L348) |
| `invalid_object_family_path` | [object_families/store.py](../src/oparel/object_families/store.py#L98), [object_families/store.py](../src/oparel/object_families/store.py#L102), [object_families/store.py](../src/oparel/object_families/store.py#L109) |
| `invalid_object_family_scope` | [object_families/application.py](../src/oparel/object_families/application.py#L339), [object_families/application.py](../src/oparel/object_families/application.py#L344) |
| `invalid_object_reference` | [cli/_args.py](../src/oparel/cli/_args.py#L221), [context/application.py](../src/oparel/context/application.py#L454), [graph/reads.py](../src/oparel/graph/reads.py#L114), [workspaces/core.py](../src/oparel/workspaces/core.py#L533), [workspaces/scope.py](../src/oparel/workspaces/scope.py#L179) |
| `invalid_observation` | [graph/store.py](../src/oparel/graph/store.py#L132) |
| `invalid_package` | [packages/application.py](../src/oparel/packages/application.py#L260), [packages/archive.py](../src/oparel/packages/archive.py#L60), [packages/archive.py](../src/oparel/packages/archive.py#L72), [packages/archive.py](../src/oparel/packages/archive.py#L74), [packages/archive.py](../src/oparel/packages/archive.py#L113), [packages/archive.py](../src/oparel/packages/archive.py#L115), [packages/archive.py](../src/oparel/packages/archive.py#L191), [packages/archive.py](../src/oparel/packages/archive.py#L194), [packages/archive.py](../src/oparel/packages/archive.py#L199), [packages/archive.py](../src/oparel/packages/archive.py#L212), [sync/application.py](../src/oparel/sync/application.py#L348), [sync/envelope.py](../src/oparel/sync/envelope.py#L144), [sync/envelope.py](../src/oparel/sync/envelope.py#L146), [sync/envelope.py](../src/oparel/sync/envelope.py#L157), [sync/envelope.py](../src/oparel/sync/envelope.py#L180), [sync/envelope.py](../src/oparel/sync/envelope.py#L182), [sync/envelope.py](../src/oparel/sync/envelope.py#L185), [sync/envelope.py](../src/oparel/sync/envelope.py#L191), [sync/envelope.py](../src/oparel/sync/envelope.py#L220), [sync/envelope.py](../src/oparel/sync/envelope.py#L226), [sync/envelope.py](../src/oparel/sync/envelope.py#L230), [sync/envelope.py](../src/oparel/sync/envelope.py#L247), [sync/envelope.py](../src/oparel/sync/envelope.py#L252), [sync/envelope.py](../src/oparel/sync/envelope.py#L263), [sync/envelope.py](../src/oparel/sync/envelope.py#L266) |
| `invalid_package_document` | [packages/application.py](../src/oparel/packages/application.py#L287), [packages/application.py](../src/oparel/packages/application.py#L430), [packages/application.py](../src/oparel/packages/application.py#L443) |
| `invalid_package_json` | [packages/archive.py](../src/oparel/packages/archive.py#L160), [packages/archive.py](../src/oparel/packages/archive.py#L164), [packages/archive.py](../src/oparel/packages/archive.py#L169), [packages/archive.py](../src/oparel/packages/archive.py#L173), [packages/archive.py](../src/oparel/packages/archive.py#L175) |
| `invalid_package_manifest` | [packages/archive.py](../src/oparel/packages/archive.py#L97), [packages/archive.py](../src/oparel/packages/archive.py#L101), [packages/contracts.py](../src/oparel/packages/contracts.py#L73), [packages/contracts.py](../src/oparel/packages/contracts.py#L81), [packages/contracts.py](../src/oparel/packages/contracts.py#L83), [packages/contracts.py](../src/oparel/packages/contracts.py#L87), [packages/contracts.py](../src/oparel/packages/contracts.py#L137), [packages/contracts.py](../src/oparel/packages/contracts.py#L142), [packages/contracts.py](../src/oparel/packages/contracts.py#L145), [packages/contracts.py](../src/oparel/packages/contracts.py#L149), [packages/contracts.py](../src/oparel/packages/contracts.py#L156), [packages/contracts.py](../src/oparel/packages/contracts.py#L158), [packages/contracts.py](../src/oparel/packages/contracts.py#L160), [packages/contracts.py](../src/oparel/packages/contracts.py#L164), [packages/contracts.py](../src/oparel/packages/contracts.py#L168), [packages/contracts.py](../src/oparel/packages/contracts.py#L173), [packages/contracts.py](../src/oparel/packages/contracts.py#L183), [packages/contracts.py](../src/oparel/packages/contracts.py#L323), [packages/contracts.py](../src/oparel/packages/contracts.py#L329) |
| `invalid_package_path` | [packages/application.py](../src/oparel/packages/application.py#L77), [packages/contracts.py](../src/oparel/packages/contracts.py#L253), [packages/contracts.py](../src/oparel/packages/contracts.py#L259), [packages/contracts.py](../src/oparel/packages/contracts.py#L266), [packages/contracts.py](../src/oparel/packages/contracts.py#L276) |
| `invalid_package_references` | [packages/application.py](../src/oparel/packages/application.py#L453), [packages/application.py](../src/oparel/packages/application.py#L461), [packages/application.py](../src/oparel/packages/application.py#L475), [packages/application.py](../src/oparel/packages/application.py#L486) |
| `invalid_pair_budget` | [relationships/core.py](../src/oparel/relationships/core.py#L219) |
| `invalid_port` | [mcp/contracts.py](../src/oparel/mcp/contracts.py#L105), [ui/server.py](../src/oparel/ui/server.py#L199) |
| `invalid_profile` | [mcp/contracts.py](../src/oparel/mcp/contracts.py#L93) |
| `invalid_profile_row_limit` | [annotations/application.py](../src/oparel/annotations/application.py#L491), [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L218), [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L399), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L530), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L900), [sources/application.py](../src/oparel/sources/application.py#L253) |
| `invalid_proposal` | [annotations/apply.py](../src/oparel/annotations/apply.py#L75), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L87), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L116), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L119), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L126), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L132), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L137), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L143), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L170), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L187), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L191), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L206), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L214), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L220), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L229), [annotations/contracts.py](../src/oparel/annotations/contracts.py#L232), [cli/annotation.py](../src/oparel/cli/annotation.py#L302), [cli/annotation.py](../src/oparel/cli/annotation.py#L304), [mcp/tools.py](../src/oparel/mcp/tools.py#L1248) |
| `invalid_provider_adapter` | [providers/application.py](../src/oparel/providers/application.py#L62), [providers/config.py](../src/oparel/providers/config.py#L106), [providers/config.py](../src/oparel/providers/config.py#L198), [providers/config.py](../src/oparel/providers/config.py#L352), [providers/host.py](../src/oparel/providers/host.py#L61), [providers/host.py](../src/oparel/providers/host.py#L66) |
| `invalid_provider_config` | [providers/application.py](../src/oparel/providers/application.py#L90), [providers/config.py](../src/oparel/providers/config.py#L121), [providers/config.py](../src/oparel/providers/config.py#L161), [providers/config.py](../src/oparel/providers/config.py#L315), [providers/config.py](../src/oparel/providers/config.py#L361), [providers/config.py](../src/oparel/providers/config.py#L370), [providers/config.py](../src/oparel/providers/config.py#L379), [providers/config.py](../src/oparel/providers/config.py#L389), [providers/config.py](../src/oparel/providers/config.py#L419) |
| `invalid_provider_name` | [providers/authoring.py](../src/oparel/providers/authoring.py#L22), [providers/config.py](../src/oparel/providers/config.py#L342) |
| `invalid_provider_request` | [providers/openai_compatible.py](../src/oparel/providers/openai_compatible.py#L66), [providers/openai_compatible.py](../src/oparel/providers/openai_compatible.py#L74), [providers/openrouter.py](../src/oparel/providers/openrouter.py#L39), [providers/openrouter.py](../src/oparel/providers/openrouter.py#L47) |
| `invalid_provider_response` | [discovery/advice.py](../src/oparel/discovery/advice.py#L86), [discovery/advice.py](../src/oparel/discovery/advice.py#L94), [discovery/advice.py](../src/oparel/discovery/advice.py#L102), [providers/application.py](../src/oparel/providers/application.py#L123), [providers/openai_compatible.py](../src/oparel/providers/openai_compatible.py#L99), [providers/openrouter.py](../src/oparel/providers/openrouter.py#L78), [providers/openrouter.py](../src/oparel/providers/openrouter.py#L89), [providers/openrouter.py](../src/oparel/providers/openrouter.py#L108), [providers/openrouter.py](../src/oparel/providers/openrouter.py#L135), [providers/openrouter.py](../src/oparel/providers/openrouter.py#L140) |
| `invalid_public_key` | [sync/signing.py](../src/oparel/sync/signing.py#L34), [sync/signing.py](../src/oparel/sync/signing.py#L42), [sync/signing.py](../src/oparel/sync/signing.py#L46) |
| `invalid_publication` | [sync/contracts.py](../src/oparel/sync/contracts.py#L126), [sync/contracts.py](../src/oparel/sync/contracts.py#L138), [sync/contracts.py](../src/oparel/sync/contracts.py#L141), [sync/contracts.py](../src/oparel/sync/contracts.py#L189), [sync/contracts.py](../src/oparel/sync/contracts.py#L192), [sync/contracts.py](../src/oparel/sync/contracts.py#L199), [sync/contracts.py](../src/oparel/sync/contracts.py#L208), [sync/contracts.py](../src/oparel/sync/contracts.py#L212), [sync/contracts.py](../src/oparel/sync/contracts.py#L217), [sync/contracts.py](../src/oparel/sync/contracts.py#L220), [sync/contracts.py](../src/oparel/sync/contracts.py#L223) |
| `invalid_publication_path` | [sync/publish_application.py](../src/oparel/sync/publish_application.py#L131) |
| `invalid_query` | [ui/query_tools.py](../src/oparel/ui/query_tools.py#L260) |
| `invalid_query_budget` | [ui/query_tools.py](../src/oparel/ui/query_tools.py#L269) |
| `invalid_query_linked_coverage` | [discovery/coverage.py](../src/oparel/discovery/coverage.py#L122), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L318), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L330), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L382), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L391), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L403), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L409), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L416), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L421), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L432), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L436), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L450), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L457), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L466), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L471), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L485), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L492), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L500), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L512), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L520), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L525), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L533), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L541), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L549), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L558), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L567), [discovery/coverage.py](../src/oparel/discovery/coverage.py#L572), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L39), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L44), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L172), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L178), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L188), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L204), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L218), [discovery/store.py](../src/oparel/discovery/store.py#L132), [discovery/store.py](../src/oparel/discovery/store.py#L137), [discovery/store.py](../src/oparel/discovery/store.py#L146) |
| `invalid_query_policy` | [ui/query_tools.py](../src/oparel/ui/query_tools.py#L146), [ui/query_tools.py](../src/oparel/ui/query_tools.py#L150), [ui/query_tools.py](../src/oparel/ui/query_tools.py#L158) |
| `invalid_query_request` | [ui/query_tools.py](../src/oparel/ui/query_tools.py#L251), [ui/query_tools.py](../src/oparel/ui/query_tools.py#L280), [ui/query_tools.py](../src/oparel/ui/query_tools.py#L282) |
| `invalid_query_scope` | [ui/query_tools.py](../src/oparel/ui/query_tools.py#L66), [ui/query_tools.py](../src/oparel/ui/query_tools.py#L71), [ui/query_tools.py](../src/oparel/ui/query_tools.py#L73), [ui/query_tools.py](../src/oparel/ui/query_tools.py#L78), [ui/query_tools.py](../src/oparel/ui/query_tools.py#L80), [ui/query_tools.py](../src/oparel/ui/query_tools.py#L302), [ui/query_tools.py](../src/oparel/ui/query_tools.py#L310) |
| `invalid_reference_mapping` | [cli/reference_mapping.py](../src/oparel/cli/reference_mapping.py#L102), [cli/reference_mapping.py](../src/oparel/cli/reference_mapping.py#L107), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L359), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L81), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L97), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L106), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L178), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L270), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L311), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L360), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L370), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L378), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L384), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L394), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L434), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L441), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L449), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L458), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L466), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L474), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L479), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L487), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L499), [reference_mapping/store.py](../src/oparel/reference_mapping/store.py#L62), [reference_mapping/store.py](../src/oparel/reference_mapping/store.py#L67), [reference_mapping/store.py](../src/oparel/reference_mapping/store.py#L73) |
| `invalid_reference_mapping_id` | [reference_mapping/store.py](../src/oparel/reference_mapping/store.py#L95) |
| `invalid_reference_mapping_import` | [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L140) |
| `invalid_reference_mapping_mode` | [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L213) |
| `invalid_refresh_scope` | [graph/application.py](../src/oparel/graph/application.py#L201) |
| `invalid_relationship` | [context/compiler.py](../src/oparel/context/compiler.py#L762), [context/compiler.py](../src/oparel/context/compiler.py#L795), [context/compiler.py](../src/oparel/context/compiler.py#L806), [context/compiler.py](../src/oparel/context/compiler.py#L829) |
| `invalid_relationship_fields` | [relationships/core.py](../src/oparel/relationships/core.py#L179), [relationships/core.py](../src/oparel/relationships/core.py#L188), [relationships/core.py](../src/oparel/relationships/core.py#L195), [relationships/core.py](../src/oparel/relationships/core.py#L203), [workspaces/core.py](../src/oparel/workspaces/core.py#L215), [workspaces/core.py](../src/oparel/workspaces/core.py#L558), [workspaces/core.py](../src/oparel/workspaces/core.py#L564) |
| `invalid_relationship_origin` | [relationships/application.py](../src/oparel/relationships/application.py#L62) |
| `invalid_relationship_pair` | [relationships/core.py](../src/oparel/relationships/core.py#L80), [workspaces/core.py](../src/oparel/workspaces/core.py#L229) |
| `invalid_relationship_probe` | [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L213), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L525) |
| `invalid_relationship_state` | [relationships/core.py](../src/oparel/relationships/core.py#L440), [workspaces/core.py](../src/oparel/workspaces/core.py#L272) |
| `invalid_request` | [files/connector.py](../src/oparel/connectors/files/connector.py#L354), [files/connector.py](../src/oparel/connectors/files/connector.py#L361), [files/connector.py](../src/oparel/connectors/files/connector.py#L371), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L336), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L363), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L367), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L402), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L409), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L439), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L442), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L449), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L453), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L456), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L500), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L841), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L847), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L852), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L859), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L867), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L874), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L883), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L893), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L895), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L238), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L451), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L455), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L545), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L553), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L562), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L570), [connectors/observe_contracts.py](../src/oparel/connectors/observe_contracts.py#L573), [sqlite/observe.py](../src/oparel/connectors/sqlite/observe.py#L611), [sqlite/observe.py](../src/oparel/connectors/sqlite/observe.py#L644), [sqlserver/observe.py](../src/oparel/connectors/sqlserver/observe.py#L544), [sqlserver/observe.py](../src/oparel/connectors/sqlserver/observe.py#L578), [ui/_parse.py](../src/oparel/ui/_parse.py#L13), [ui/_parse.py](../src/oparel/ui/_parse.py#L21), [ui/_parse.py](../src/oparel/ui/_parse.py#L30), [ui/_parse.py](../src/oparel/ui/_parse.py#L37), [ui/backend.py](../src/oparel/ui/backend.py#L334), [ui/backend.py](../src/oparel/ui/backend.py#L376), [ui/backend.py](../src/oparel/ui/backend.py#L379), [ui/backend.py](../src/oparel/ui/backend.py#L395), [ui/server.py](../src/oparel/ui/server.py#L107), [ui/server.py](../src/oparel/ui/server.py#L305) |
| `invalid_rerank_candidate` | [retrieval/rerank.py](../src/oparel/retrieval/rerank.py#L62) |
| `invalid_response` | [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L276) |
| `invalid_retrieval_mode` | [retrieval/ranking.py](../src/oparel/retrieval/ranking.py#L61) |
| `invalid_retrieval_plugin` | [retrieval/plugins.py](../src/oparel/retrieval/plugins.py#L159) |
| `invalid_retrieval_response` | [retrieval/catalog.py](../src/oparel/retrieval/catalog.py#L40), [retrieval/remote.py](../src/oparel/retrieval/remote.py#L54), [retrieval/remote.py](../src/oparel/retrieval/remote.py#L70), [retrieval/remote.py](../src/oparel/retrieval/remote.py#L90), [retrieval/remote.py](../src/oparel/retrieval/remote.py#L94), [retrieval/remote.py](../src/oparel/retrieval/remote.py#L99), [retrieval/remote.py](../src/oparel/retrieval/remote.py#L119), [retrieval/remote.py](../src/oparel/retrieval/remote.py#L177), [retrieval/remote.py](../src/oparel/retrieval/remote.py#L186), [retrieval/remote.py](../src/oparel/retrieval/remote.py#L231) |
| `invalid_retrieval_settings` | [cli/retrieval.py](../src/oparel/cli/retrieval.py#L59), [cli/retrieval.py](../src/oparel/cli/retrieval.py#L116), [cli/retrieval.py](../src/oparel/cli/retrieval.py#L127), [retrieval/settings.py](../src/oparel/retrieval/settings.py#L32), [retrieval/settings.py](../src/oparel/retrieval/settings.py#L34), [retrieval/settings.py](../src/oparel/retrieval/settings.py#L41), [retrieval/settings.py](../src/oparel/retrieval/settings.py#L60), [retrieval/settings.py](../src/oparel/retrieval/settings.py#L62), [retrieval/settings.py](../src/oparel/retrieval/settings.py#L73), [retrieval/settings.py](../src/oparel/retrieval/settings.py#L97), [retrieval/settings.py](../src/oparel/retrieval/settings.py#L118), [retrieval/settings.py](../src/oparel/retrieval/settings.py#L183) |
| `invalid_retrieval_task` | [retrieval/catalog.py](../src/oparel/retrieval/catalog.py#L14) |
| `invalid_runtime_lineage` | [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L75), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L91), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L99), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L105), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L111), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L117), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L126), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L135), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L144), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L150), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L160), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L169), [lineage/_runtime_parse.py](../src/oparel/lineage/_runtime_parse.py#L178), [lineage/runtime.py](../src/oparel/lineage/runtime.py#L31), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L62), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L131), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L136), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L145), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L153), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L161), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L228), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L242), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L250), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L258), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L399), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L415), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L502), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L507), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L520), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L528), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L540), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L616), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L621), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L633), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L644), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L672), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L678), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L704), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L710), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L719), [lineage/runtime_inputs.py](../src/oparel/lineage/runtime_inputs.py#L724), [lineage/runtime_logical.py](../src/oparel/lineage/runtime_logical.py#L137), [lineage/runtime_logical.py](../src/oparel/lineage/runtime_logical.py#L151), [lineage/runtime_logical.py](../src/oparel/lineage/runtime_logical.py#L163), [lineage/runtime_logical.py](../src/oparel/lineage/runtime_logical.py#L168), [lineage/runtime_logical.py](../src/oparel/lineage/runtime_logical.py#L175), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L74), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L78), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L365), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L446), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L452), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L469), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L474), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L481), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L507), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L531), [lineage/runtime_store.py](../src/oparel/lineage/runtime_store.py#L81), [lineage/runtime_store.py](../src/oparel/lineage/runtime_store.py#L86), [lineage/runtime_store.py](../src/oparel/lineage/runtime_store.py#L92) |
| `invalid_runtime_lineage_graph` | [lineage/runtime_application.py](../src/oparel/lineage/runtime_application.py#L242) |
| `invalid_runtime_lineage_name` | [lineage/runtime_store.py](../src/oparel/lineage/runtime_store.py#L107) |
| `invalid_sample_limit` | [annotations/application.py](../src/oparel/annotations/application.py#L484), [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L110), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L357), [sources/application.py](../src/oparel/sources/application.py#L258) |
| `invalid_schema_reference` | [workspaces/core.py](../src/oparel/workspaces/core.py#L305), [workspaces/scope.py](../src/oparel/workspaces/scope.py#L323) |
| `invalid_scope` | [sync/contracts.py](../src/oparel/sync/contracts.py#L459), [sync/publish_application.py](../src/oparel/sync/publish_application.py#L66), [sync/publish_application.py](../src/oparel/sync/publish_application.py#L100) |
| `invalid_scope_target` | [cli/_args.py](../src/oparel/cli/_args.py#L235) |
| `invalid_search_diversity` | [workspaces/retrieval.py](../src/oparel/workspaces/retrieval.py#L104), [workspaces/retrieval.py](../src/oparel/workspaces/retrieval.py#L111) |
| `invalid_search_filter` | [oparel/search.py](../src/oparel/search.py#L59), [oparel/search.py](../src/oparel/search.py#L64) |
| `invalid_search_option` | [cli/search.py](../src/oparel/cli/search.py#L93), [mcp/tools.py](../src/oparel/mcp/tools.py#L432) |
| `invalid_semantic_adapter` | [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L87) |
| `invalid_semantic_approval` | [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L308) |
| `invalid_semantic_baseline` | [semantics/drift.py](../src/oparel/semantics/drift.py#L74), [semantics/drift.py](../src/oparel/semantics/drift.py#L111), [semantics/drift.py](../src/oparel/semantics/drift.py#L114) |
| `invalid_semantic_binding` | [semantics/application.py](../src/oparel/semantics/application.py#L202), [semantics/application.py](../src/oparel/semantics/application.py#L216), [semantics/application.py](../src/oparel/semantics/application.py#L545), [semantics/application.py](../src/oparel/semantics/application.py#L550), [semantics/application.py](../src/oparel/semantics/application.py#L575), [semantics/connect_application.py](../src/oparel/semantics/connect_application.py#L172) |
| `invalid_semantic_concept_mode` | [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L188) |
| `invalid_semantic_concept_query` | [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L142), [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L193), [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L214) |
| `invalid_semantic_concepts` | [cli/concept.py](../src/oparel/cli/concept.py#L120), [cli/concept.py](../src/oparel/cli/concept.py#L122), [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L68), [semantic_concepts/contracts.py](../src/oparel/semantic_concepts/contracts.py#L239), [semantic_concepts/store.py](../src/oparel/semantic_concepts/store.py#L41), [semantic_concepts/store.py](../src/oparel/semantic_concepts/store.py#L46), [semantic_concepts/store.py](../src/oparel/semantic_concepts/store.py#L52) |
| `invalid_semantic_concepts_import` | [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L98) |
| `invalid_semantic_concepts_path` | [semantic_concepts/store.py](../src/oparel/semantic_concepts/store.py#L66), [semantic_concepts/store.py](../src/oparel/semantic_concepts/store.py#L74), [semantic_concepts/store.py](../src/oparel/semantic_concepts/store.py#L79) |
| `invalid_semantic_edit` | [semantics/application.py](../src/oparel/semantics/application.py#L309), [semantics/application.py](../src/oparel/semantics/application.py#L314), [semantics/application.py](../src/oparel/semantics/application.py#L426), [semantics/application.py](../src/oparel/semantics/application.py#L431), [semantics/application.py](../src/oparel/semantics/application.py#L603), [semantics/application.py](../src/oparel/semantics/application.py#L612), [semantics/application.py](../src/oparel/semantics/application.py#L618) |
| `invalid_semantic_import` | [semantics/contracts.py](../src/oparel/semantics/contracts.py#L327), [semantics/contracts.py](../src/oparel/semantics/contracts.py#L351), [semantics/contracts.py](../src/oparel/semantics/contracts.py#L400), [semantics/contracts.py](../src/oparel/semantics/contracts.py#L402), [semantics/contracts.py](../src/oparel/semantics/contracts.py#L407), [semantics/contracts.py](../src/oparel/semantics/contracts.py#L418), [semantics/contracts.py](../src/oparel/semantics/contracts.py#L422), [semantics/contracts.py](../src/oparel/semantics/contracts.py#L622), [semantics/model.py](../src/oparel/semantics/model.py#L238), [semantics/model.py](../src/oparel/semantics/model.py#L525), [semantics/store.py](../src/oparel/semantics/store.py#L66), [semantics/store.py](../src/oparel/semantics/store.py#L71), [semantics/store.py](../src/oparel/semantics/store.py#L77) |
| `invalid_semantic_import_name` | [semantics/contracts.py](../src/oparel/semantics/contracts.py#L395) |
| `invalid_semantic_mapping` | [semantics/application.py](../src/oparel/semantics/application.py#L453), [semantics/application.py](../src/oparel/semantics/application.py#L464), [semantics/glossary.py](../src/oparel/semantics/glossary.py#L18) |
| `invalid_semantic_policy` | [semantics/policy.py](../src/oparel/semantics/policy.py#L48), [semantics/policy.py](../src/oparel/semantics/policy.py#L87), [semantics/policy.py](../src/oparel/semantics/policy.py#L101), [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L319) |
| `invalid_semantic_record` | [semantics/store.py](../src/oparel/semantics/store.py#L141) |
| `invalid_semantic_review` | [semantics/application.py](../src/oparel/semantics/application.py#L371), [semantics/application.py](../src/oparel/semantics/application.py#L376) |
| `invalid_semantic_snapshot` | [semantics/contracts.py](../src/oparel/semantics/contracts.py#L413) |
| `invalid_semantic_source` | [semantics/source.py](../src/oparel/semantics/source.py#L127) |
| `invalid_semantic_source_bundle` | [semantics/source.py](../src/oparel/semantics/source.py#L53) |
| `invalid_session` | [ui/server.py](../src/oparel/ui/server.py#L128) |
| `invalid_signature` | [sync/authorization.py](../src/oparel/sync/authorization.py#L67) |
| `invalid_small_domain_limit` | [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L404), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L905) |
| `invalid_source` | [sources/contracts.py](../src/oparel/sources/contracts.py#L93), [sources/contracts.py](../src/oparel/sources/contracts.py#L146), [sources/contracts.py](../src/oparel/sources/contracts.py#L148), [sources/contracts.py](../src/oparel/sources/contracts.py#L150), [sources/contracts.py](../src/oparel/sources/contracts.py#L152), [sources/contracts.py](../src/oparel/sources/contracts.py#L178), [sources/contracts.py](../src/oparel/sources/contracts.py#L217), [sources/contracts.py](../src/oparel/sources/contracts.py#L225), [sources/contracts.py](../src/oparel/sources/contracts.py#L231), [sources/store.py](../src/oparel/sources/store.py#L48), [sources/store.py](../src/oparel/sources/store.py#L50) |
| `invalid_source_name` | [sources/contracts.py](../src/oparel/sources/contracts.py#L141) |
| `invalid_stale_claim` | [graph/refresh.py](../src/oparel/graph/refresh.py#L408) |
| `invalid_sync_identity` | [sync/contracts.py](../src/oparel/sync/contracts.py#L70), [sync/store.py](../src/oparel/sync/store.py#L213) |
| `invalid_sync_name` | [sync/contracts.py](../src/oparel/sync/contracts.py#L76) |
| `invalid_sync_state` | [sync/store.py](../src/oparel/sync/store.py#L222), [sync/store.py](../src/oparel/sync/store.py#L231), [sync/store.py](../src/oparel/sync/store.py#L233) |
| `invalid_threshold` | [relationships/core.py](../src/oparel/relationships/core.py#L308), [relationships/core.py](../src/oparel/relationships/core.py#L310), [relationships/core.py](../src/oparel/relationships/core.py#L312) |
| `invalid_timestamp` | [sync/contracts.py](../src/oparel/sync/contracts.py#L83), [sync/contracts.py](../src/oparel/sync/contracts.py#L87) |
| `invalid_transport` | [mcp/contracts.py](../src/oparel/mcp/contracts.py#L99) |
| `invalid_url` | [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L683), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L694), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L713) |
| `invalid_vector_backend` | [retrieval/index.py](../src/oparel/retrieval/index.py#L669) |
| `invalid_view` | [mcp/tools.py](../src/oparel/mcp/tools.py#L1440) |
| `invalid_workspace` | [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L99), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L276), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L299), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L309), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L332), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L342), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L358), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L363), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L375), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L381), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L386), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L391), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L400), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L411), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L426), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L436), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L453), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L463), [workspaces/projection.py](../src/oparel/workspaces/projection.py#L95), [workspaces/store.py](../src/oparel/workspaces/store.py#L59), [workspaces/store.py](../src/oparel/workspaces/store.py#L64) |
| `invalid_workspace_depth` | [workspaces/overview.py](../src/oparel/workspaces/overview.py#L41) |
| `invalid_workspace_identifier` | [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L445) |
| `invalid_workspace_name` | [workspaces/store.py](../src/oparel/workspaces/store.py#L81) |
| `invalid_workspace_scope` | [cli/_args.py](../src/oparel/cli/_args.py#L239) |
| `invalid_write_coverage` | [lineage/core.py](../src/oparel/lineage/core.py#L850) |
| `knowledge_document_too_large` | [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L373) |
| `knowledge_exists` | [knowledge/application.py](../src/oparel/knowledge/application.py#L46) |
| `knowledge_graph_outside_workspace` | [knowledge/application.py](../src/oparel/knowledge/application.py#L346) |
| `knowledge_lineage_not_found` | [knowledge/application.py](../src/oparel/knowledge/application.py#L245), [knowledge/application.py](../src/oparel/knowledge/application.py#L259), [knowledge/application.py](../src/oparel/knowledge/application.py#L272) |
| `knowledge_not_found` | [knowledge/core.py](../src/oparel/knowledge/core.py#L49), [knowledge/store.py](../src/oparel/knowledge/store.py#L51) |
| `knowledge_save_failed` | [knowledge/store.py](../src/oparel/knowledge/store.py#L40) |
| `knowledge_scope_not_found` | [knowledge/application.py](../src/oparel/knowledge/application.py#L197), [knowledge/application.py](../src/oparel/knowledge/application.py#L222) |
| `knowledge_source_not_found` | [knowledge/application.py](../src/oparel/knowledge/application.py#L59) |
| `knowledge_workspace_required` | [knowledge/application.py](../src/oparel/knowledge/application.py#L189) |
| `lineage_analysis_cache_save_failed` | [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L188) |
| `lineage_change_report_conflict` | [lineage/change_store.py](../src/oparel/lineage/change_store.py#L26) |
| `lineage_change_report_not_found` | [lineage/change_store.py](../src/oparel/lineage/change_store.py#L52) |
| `lineage_change_report_save_failed` | [lineage/change_store.py](../src/oparel/lineage/change_store.py#L36) |
| `lineage_edge_not_found` | [ui/backend.py](../src/oparel/ui/backend.py#L340) |
| `lineage_has_no_columns` | [lineage/column_mapping.py](../src/oparel/lineage/column_mapping.py#L97) |
| `lineage_input_not_found` | [lineage/source.py](../src/oparel/lineage/source.py#L146) |
| `lineage_item_not_found` | [lineage/review.py](../src/oparel/lineage/review.py#L68) |
| `lineage_not_connected` | [lineage/edits.py](../src/oparel/lineage/edits.py#L439) |
| `lineage_not_found` | [lineage/application.py](../src/oparel/lineage/application.py#L354), [lineage/trace_application.py](../src/oparel/lineage/trace_application.py#L102) |
| `lineage_provider_required` | [lineage/analysis_application.py](../src/oparel/lineage/analysis_application.py#L236) |
| `lineage_reference_not_found` | [lineage/edits.py](../src/oparel/lineage/edits.py#L312), [lineage/edits.py](../src/oparel/lineage/edits.py#L328), [lineage/traversal.py](../src/oparel/lineage/traversal.py#L1121), [lineage/traversal.py](../src/oparel/lineage/traversal.py#L1135) |
| `lineage_refresh_mismatch` | [lineage/refresh.py](../src/oparel/lineage/refresh.py#L217) |
| `lineage_save_failed` | [lineage/store.py](../src/oparel/lineage/store.py#L41) |
| `lineage_source_changed` | [lineage/tasks.py](../src/oparel/lineage/tasks.py#L233) |
| `local_graph_exists` | [sync/application.py](../src/oparel/sync/application.py#L168) |
| `logical_endpoint_not_found` | [topology/endpoints.py](../src/oparel/topology/endpoints.py#L44), [topology/endpoints.py](../src/oparel/topology/endpoints.py#L87), [topology/endpoints.py](../src/oparel/topology/endpoints.py#L96), [topology/endpoints.py](../src/oparel/topology/endpoints.py#L122), [topology/endpoints.py](../src/oparel/topology/endpoints.py#L213), [topology/endpoints.py](../src/oparel/topology/endpoints.py#L245) |
| `logical_endpoint_policy_excluded` | [topology/endpoints.py](../src/oparel/topology/endpoints.py#L140), [topology/endpoints.py](../src/oparel/topology/endpoints.py#L281) |
| `logical_join_already_reviewed` | [logical_joins/application.py](../src/oparel/logical_joins/application.py#L158) |
| `logical_join_exists` | [logical_joins/application.py](../src/oparel/logical_joins/application.py#L119) |
| `logical_join_not_found` | [logical_joins/store.py](../src/oparel/logical_joins/store.py#L34) |
| `logical_join_review_conflict` | [logical_joins/application.py](../src/oparel/logical_joins/application.py#L172) |
| `logical_join_save_failed` | [logical_joins/store.py](../src/oparel/logical_joins/store.py#L51) |
| `logical_topology_cross_object_step` | [topology/application.py](../src/oparel/topology/application.py#L255) |
| `logical_topology_endpoint_not_found` | [topology/application.py](../src/oparel/topology/application.py#L234), [topology/application.py](../src/oparel/topology/application.py#L250) |
| `logical_topology_graph_rebase_forbidden` | [topology/application.py](../src/oparel/topology/application.py#L69) |
| `logical_topology_graph_revision_mismatch` | [topology/application.py](../src/oparel/topology/application.py#L225) |
| `logical_topology_not_found` | [topology/store.py](../src/oparel/topology/store.py#L60) |
| `logical_topology_passthrough_schema_mismatch` | [topology/application.py](../src/oparel/topology/application.py#L266) |
| `logical_topology_save_failed` | [topology/store.py](../src/oparel/topology/store.py#L47) |
| `logical_topology_source_not_found` | [cli/topology.py](../src/oparel/cli/topology.py#L68) |
| `manual_hop_exists` | [lineage/manual.py](../src/oparel/lineage/manual.py#L177) |
| `manual_job_exists` | [lineage/manual.py](../src/oparel/lineage/manual.py#L72) |
| `manual_overlay_required` | [lineage/edits.py](../src/oparel/lineage/edits.py#L149), [lineage/manual.py](../src/oparel/lineage/manual.py#L233) |
| `mapping_manifest_required` | [discovery/actions.py](../src/oparel/discovery/actions.py#L326) |
| `mcp_eof` | [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L192) |
| `mcp_io_failed` | [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L166), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L184) |
| `mcp_not_started` | [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L230) |
| `mcp_rpc_error` | [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L216) |
| `mcp_start_failed` | [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L111) |
| `mcp_timeout` | [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L461) |
| `metric_exists` | [metrics/application.py](../src/oparel/metrics/application.py#L134) |
| `metric_object_outside_scope` | [metrics/application.py](../src/oparel/metrics/application.py#L85) |
| `metric_scope_not_found` | [metrics/application.py](../src/oparel/metrics/application.py#L285) |
| `metric_zone_ambiguous` | [metrics/resolve.py](../src/oparel/metrics/resolve.py#L65) |
| `metrics_busy` | [metrics/store.py](../src/oparel/metrics/store.py#L39) |
| `metrics_save_failed` | [metrics/store.py](../src/oparel/metrics/store.py#L73) |
| `missing_annotation_review_reason` | [annotations/review.py](../src/oparel/annotations/review.py#L378) |
| `missing_api_key` | [cli/provider.py](../src/oparel/cli/provider.py#L120), [providers/application.py](../src/oparel/providers/application.py#L67), [providers/config.py](../src/oparel/providers/config.py#L126) |
| `missing_config` | [connectors/application.py](../src/oparel/connectors/application.py#L207) |
| `missing_database` | [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L689) |
| `missing_dependency` | [connectors/host.py](../src/oparel/connectors/host.py#L134), [connectors/host.py](../src/oparel/connectors/host.py#L147), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L483), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L493), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L827), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L240), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L297), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L362), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L440), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L538), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L638), [mcp/server.py](../src/oparel/mcp/server.py#L47) |
| `missing_embedding_backend` | [lineage/traversal.py](../src/oparel/lineage/traversal.py#L243), [retrieval/index.py](../src/oparel/retrieval/index.py#L80), [retrieval/index.py](../src/oparel/retrieval/index.py#L201), [retrieval/index.py](../src/oparel/retrieval/index.py#L287), [retrieval/ranking.py](../src/oparel/retrieval/ranking.py#L82) |
| `missing_focus_sources` | [focus/application.py](../src/oparel/focus/application.py#L34) |
| `missing_graph` | [mcp/tools.py](../src/oparel/mcp/tools.py#L707), [mcp/tools.py](../src/oparel/mcp/tools.py#L1048) |
| `missing_grounding_input` | [mcp/tools.py](../src/oparel/mcp/tools.py#L759) |
| `missing_lineage` | [mcp/tools.py](../src/oparel/mcp/tools.py#L859) |
| `missing_lineage_scope` | [context/grounding_application.py](../src/oparel/context/grounding_application.py#L245) |
| `missing_local_rag_dependency` | [retrieval/local.py](../src/oparel/retrieval/local.py#L45), [retrieval/plugins.py](../src/oparel/retrieval/plugins.py#L137) |
| `missing_name` | [mcp/tools.py](../src/oparel/mcp/tools.py#L967), [mcp/tools.py](../src/oparel/mcp/tools.py#L991) |
| `missing_object_ids` | [mcp/tools.py](../src/oparel/mcp/tools.py#L328), [mcp/tools.py](../src/oparel/mcp/tools.py#L338) |
| `missing_provider_adapter` | [providers/application.py](../src/oparel/providers/application.py#L56) |
| `missing_relationship_reason` | [relationships/core.py](../src/oparel/relationships/core.py#L124), [relationships/core.py](../src/oparel/relationships/core.py#L442), [workspaces/core.py](../src/oparel/workspaces/core.py#L210), [workspaces/core.py](../src/oparel/workspaces/core.py#L277) |
| `missing_review_reason` | [annotations/grain.py](../src/oparel/annotations/grain.py#L38), [annotations/grain.py](../src/oparel/annotations/grain.py#L98) |
| `missing_scope` | [mcp/tools.py](../src/oparel/mcp/tools.py#L1292) |
| `missing_sqlite_vec_dependency` | [retrieval/index.py](../src/oparel/retrieval/index.py#L731) |
| `missing_state_root` | [cli/mcp.py](../src/oparel/cli/mcp.py#L70) |
| `model_changed_during_hash` | [oparel/runtime.py](../src/oparel/runtime.py#L144) |
| `model_changed_during_load` | [retrieval/application.py](../src/oparel/retrieval/application.py#L422), [retrieval/application.py](../src/oparel/retrieval/application.py#L428), [retrieval/application.py](../src/oparel/retrieval/application.py#L434), [oparel/runtime.py](../src/oparel/runtime.py#L110), [oparel/runtime.py](../src/oparel/runtime.py#L118) |
| `model_checksum_mismatch` | [retrieval/local.py](../src/oparel/retrieval/local.py#L90), [retrieval/local.py](../src/oparel/retrieval/local.py#L118) |
| `model_download_failed` | [retrieval/local.py](../src/oparel/retrieval/local.py#L128) |
| `model_index_mismatch` | [lineage/traversal.py](../src/oparel/lineage/traversal.py#L369), [retrieval/index.py](../src/oparel/retrieval/index.py#L605), [retrieval/index.py](../src/oparel/retrieval/index.py#L679), [retrieval/index.py](../src/oparel/retrieval/index.py#L720), [retrieval/index.py](../src/oparel/retrieval/index.py#L726), [retrieval/vectors.py](../src/oparel/retrieval/vectors.py#L23) |
| `model_not_found` | [retrieval/local.py](../src/oparel/retrieval/local.py#L67) |
| `namespace_not_found` | [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L286) |
| `no_active_scope` | [oparel/active_scope.py](../src/oparel/active_scope.py#L177) |
| `no_profile_fields` | [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L468) |
| `no_sample_fields` | [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L124), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L384) |
| `object_binding_exists` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L73) |
| `object_binding_not_found` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L98) |
| `object_binding_policy_excluded` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L200) |
| `object_binding_review_final` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L117) |
| `object_binding_review_required` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L64) |
| `object_binding_save_failed` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L296) |
| `object_family_already_reviewed` | [object_families/contracts.py](../src/oparel/object_families/contracts.py#L258) |
| `object_family_attribute_mismatch` | [object_families/application.py](../src/oparel/object_families/application.py#L488), [object_families/application.py](../src/oparel/object_families/application.py#L495) |
| `object_family_exists` | [object_families/application.py](../src/oparel/object_families/application.py#L198) |
| `object_family_graph_revision_mismatch` | [object_families/application.py](../src/oparel/object_families/application.py#L149), [object_families/application.py](../src/oparel/object_families/application.py#L410) |
| `object_family_list_failed` | [object_families/store.py](../src/oparel/object_families/store.py#L75) |
| `object_family_member_not_found` | [object_families/application.py](../src/oparel/object_families/application.py#L103), [object_families/application.py](../src/oparel/object_families/application.py#L165), [topology/endpoints.py](../src/oparel/topology/endpoints.py#L183) |
| `object_family_not_found` | [cli/family.py](../src/oparel/cli/family.py#L105), [object_families/store.py](../src/oparel/object_families/store.py#L47) |
| `object_family_overlap` | [object_families/application.py](../src/oparel/object_families/application.py#L156), [object_families/application.py](../src/oparel/object_families/application.py#L210), [ui/lazy_family_view.py](../src/oparel/ui/lazy_family_view.py#L202), [payloads/families.py](../src/oparel/ui/payloads/families.py#L76) |
| `object_family_policy_excluded` | [object_families/application.py](../src/oparel/object_families/application.py#L355) |
| `object_family_save_failed` | [object_families/store.py](../src/oparel/object_families/store.py#L37) |
| `object_family_schema_mismatch` | [object_families/application.py](../src/oparel/object_families/application.py#L174), [object_families/application.py](../src/oparel/object_families/application.py#L423) |
| `object_family_schema_unavailable` | [object_families/application.py](../src/oparel/object_families/application.py#L463), [object_families/application.py](../src/oparel/object_families/application.py#L468), [topology/endpoints.py](../src/oparel/topology/endpoints.py#L194) |
| `object_family_source_unreadable` | [cli/family.py](../src/oparel/cli/family.py#L141) |
| `object_not_found` | [cli/porcelain.py](../src/oparel/cli/porcelain.py#L808), [files/connector.py](../src/oparel/connectors/files/connector.py#L165), [files/connector.py](../src/oparel/connectors/files/connector.py#L347), [files/connector.py](../src/oparel/connectors/files/connector.py#L558), [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L361), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L461), [workspaces/core.py](../src/oparel/workspaces/core.py#L544) |
| `object_outside_focus` | [relationships/core.py](../src/oparel/relationships/core.py#L225) |
| `object_outside_scope` | [context/application.py](../src/oparel/context/application.py#L459), [retrieval/search_application.py](../src/oparel/retrieval/search_application.py#L379), [retrieval/search_application.py](../src/oparel/retrieval/search_application.py#L415), [workspaces/scope.py](../src/oparel/workspaces/scope.py#L188) |
| `observation_failed` | [sync/publish_application.py](../src/oparel/sync/publish_application.py#L232) |
| `observation_missing` | [sync/publish_application.py](../src/oparel/sync/publish_application.py#L227) |
| `observe_failed` | [files/connector.py](../src/oparel/connectors/files/connector.py#L512), [files/connector.py](../src/oparel/connectors/files/connector.py#L569), [sqlite/observe.py](../src/oparel/connectors/sqlite/observe.py#L191), [sqlite/observe.py](../src/oparel/connectors/sqlite/observe.py#L392), [sqlite/observe.py](../src/oparel/connectors/sqlite/observe.py#L677), [sqlserver/observe.py](../src/oparel/connectors/sqlserver/observe.py#L197), [sqlserver/observe.py](../src/oparel/connectors/sqlserver/observe.py#L395), [sqlserver/observe.py](../src/oparel/connectors/sqlserver/observe.py#L613) |
| `overlapping_stream` | [sync/publish_application.py](../src/oparel/sync/publish_application.py#L210) |
| `package_checksum_mismatch` | [packages/application.py](../src/oparel/packages/application.py#L284) |
| `package_destination_exists` | [packages/application.py](../src/oparel/packages/application.py#L226), [packages/application.py](../src/oparel/packages/application.py#L248) |
| `package_exists` | [packages/application.py](../src/oparel/packages/application.py#L79), [packages/application.py](../src/oparel/packages/application.py#L128) |
| `package_extract_failed` | [packages/application.py](../src/oparel/packages/application.py#L253) |
| `package_not_found` | [packages/archive.py](../src/oparel/packages/archive.py#L43) |
| `package_read_failed` | [packages/archive.py](../src/oparel/packages/archive.py#L53), [packages/contracts.py](../src/oparel/packages/contracts.py#L290) |
| `package_snapshot_failed` | [packages/application.py](../src/oparel/packages/application.py#L198) |
| `package_source_missing` | [packages/application.py](../src/oparel/packages/application.py#L350), [packages/application.py](../src/oparel/packages/application.py#L409) |
| `package_source_read_failed` | [packages/application.py](../src/oparel/packages/application.py#L411) |
| `package_too_large` | [packages/application.py](../src/oparel/packages/application.py#L406), [packages/application.py](../src/oparel/packages/application.py#L415), [packages/archive.py](../src/oparel/packages/archive.py#L76), [packages/archive.py](../src/oparel/packages/archive.py#L108), [packages/archive.py](../src/oparel/packages/archive.py#L121), [packages/archive.py](../src/oparel/packages/archive.py#L182), [packages/archive.py](../src/oparel/packages/archive.py#L203), [packages/archive.py](../src/oparel/packages/archive.py#L206) |
| `package_write_failed` | [packages/application.py](../src/oparel/packages/application.py#L135) |
| `partial_refresh_scope` | [graph/application.py](../src/oparel/graph/application.py#L315) |
| `profile_read_only` | [mcp/tools.py](../src/oparel/mcp/tools.py#L116) |
| `profiling_failed` | [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L193), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L478), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L497), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L986) |
| `proposal_not_found` | [cli/annotation.py](../src/oparel/cli/annotation.py#L297) |
| `provider_http_error` | [providers/openai_compatible.py](../src/oparel/providers/openai_compatible.py#L92), [providers/openrouter.py](../src/oparel/providers/openrouter.py#L71) |
| `provider_not_configured` | [providers/config.py](../src/oparel/providers/config.py#L77), [providers/config.py](../src/oparel/providers/config.py#L153), [providers/config.py](../src/oparel/providers/config.py#L169), [providers/config.py](../src/oparel/providers/config.py#L257), [providers/host.py](../src/oparel/providers/host.py#L27) |
| `provider_unavailable` | [providers/openai_compatible.py](../src/oparel/providers/openai_compatible.py#L97), [providers/openrouter.py](../src/oparel/providers/openrouter.py#L76) |
| `publication_conflict` | [sync/merge.py](../src/oparel/sync/merge.py#L60), [sync/merge.py](../src/oparel/sync/merge.py#L69), [sync/merge.py](../src/oparel/sync/merge.py#L94), [sync/merge.py](../src/oparel/sync/merge.py#L103) |
| `publication_exists` | [sync/publish_application.py](../src/oparel/sync/publish_application.py#L133) |
| `publication_not_found` | [sync/envelope.py](../src/oparel/sync/envelope.py#L164) |
| `publication_write_failed` | [sync/publish_application.py](../src/oparel/sync/publish_application.py#L197) |
| `publisher_not_initialized` | [sync/publish_application.py](../src/oparel/sync/publish_application.py#L69), [sync/publish_application.py](../src/oparel/sync/publish_application.py#L151) |
| `query_linked_coverage_binding_mismatch` | [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L59), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L144), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L197) |
| `query_linked_coverage_exists` | [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L72) |
| `query_linked_coverage_not_found` | [discovery/store.py](../src/oparel/discovery/store.py#L127) |
| `query_linked_reference_not_found` | [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L127), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L139), [discovery/coverage_application.py](../src/oparel/discovery/coverage_application.py#L153) |
| `query_revision_required` | [ui/query_tools.py](../src/oparel/ui/query_tools.py#L327) |
| `raw_samples_not_allowed` | [sources/application.py](../src/oparel/sources/application.py#L263) |
| `read_only` | [ui/backend.py](../src/oparel/ui/backend.py#L667) |
| `reference_mapping_already_reviewed` | [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L409) |
| `reference_mapping_exists` | [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L155) |
| `reference_mapping_field_not_found` | [context/hints_application.py](../src/oparel/context/hints_application.py#L259), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L378), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L394), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L407), [payloads/logical.py](../src/oparel/ui/payloads/logical.py#L175), [payloads/logical.py](../src/oparel/ui/payloads/logical.py#L189) |
| `reference_mapping_graph_revision_mismatch` | [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L350), [payloads/logical.py](../src/oparel/ui/payloads/logical.py#L163) |
| `reference_mapping_not_found` | [reference_mapping/store.py](../src/oparel/reference_mapping/store.py#L57) |
| `reference_mapping_review_conflict` | [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L236), [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L292) |
| `reference_mapping_save_failed` | [reference_mapping/store.py](../src/oparel/reference_mapping/store.py#L44) |
| `reference_mapping_source_not_found` | [cli/reference_mapping.py](../src/oparel/cli/reference_mapping.py#L97) |
| `refresh_mismatch` | [graph/refresh.py](../src/oparel/graph/refresh.py#L157), [graph/refresh.py](../src/oparel/graph/refresh.py#L159) |
| `refresh_scope_mismatch` | [graph/application.py](../src/oparel/graph/application.py#L205), [graph/application.py](../src/oparel/graph/application.py#L325) |
| `relationship_exists` | [relationships/core.py](../src/oparel/relationships/core.py#L624), [workspaces/core.py](../src/oparel/workspaces/core.py#L238) |
| `relationship_field_not_found` | [workspaces/core.py](../src/oparel/workspaces/core.py#L451), [workspaces/projection.py](../src/oparel/workspaces/projection.py#L165) |
| `relationship_not_found` | [relationships/core.py](../src/oparel/relationships/core.py#L455), [ui/table_edits.py](../src/oparel/ui/table_edits.py#L164), [workspaces/core.py](../src/oparel/workspaces/core.py#L286) |
| `relationship_object_not_found` | [workspaces/core.py](../src/oparel/workspaces/core.py#L439) |
| `relationship_outside_scope` | [ui/table_edits.py](../src/oparel/ui/table_edits.py#L97) |
| `relationship_probe_failed` | [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L231), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L561), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L579) |
| `request_too_large` | [ui/server.py](../src/oparel/ui/server.py#L104) |
| `reranking_failed` | [retrieval/rerank.py](../src/oparel/retrieval/rerank.py#L89) |
| `retrieval_provider_failed` | [retrieval/remote.py](../src/oparel/retrieval/remote.py#L62), [retrieval/remote.py](../src/oparel/retrieval/remote.py#L66) |
| `retrieval_request_too_large` | [retrieval/remote.py](../src/oparel/retrieval/remote.py#L43) |
| `retrieval_settings_override` | [retrieval/settings.py](../src/oparel/retrieval/settings.py#L154) |
| `reviewed_annotation` | [annotations/apply.py](../src/oparel/annotations/apply.py#L94) |
| `reviewed_lineage_item` | [lineage/core.py](../src/oparel/lineage/core.py#L286) |
| `revoked_signing_key` | [sync/authorization.py](../src/oparel/sync/authorization.py#L90) |
| `route_not_found` | [ui/backend.py](../src/oparel/ui/backend.py#L299), [ui/backend.py](../src/oparel/ui/backend.py#L563), [ui/backend.py](../src/oparel/ui/backend.py#L637) |
| `runtime_call_not_evidence` | [lineage/runtime_application.py](../src/oparel/lineage/runtime_application.py#L96) |
| `runtime_call_not_found` | [lineage/runtime_application.py](../src/oparel/lineage/runtime_application.py#L91) |
| `runtime_graph_revision_mismatch` | [lineage/runtime_application.py](../src/oparel/lineage/runtime_application.py#L51) |
| `runtime_input_not_found` | [lineage/runtime_application.py](../src/oparel/lineage/runtime_application.py#L221) |
| `runtime_lineage_exists` | [lineage/runtime_store.py](../src/oparel/lineage/runtime_store.py#L30), [lineage/runtime_store.py](../src/oparel/lineage/runtime_store.py#L55) |
| `runtime_lineage_input_not_found` | [lineage/runtime.py](../src/oparel/lineage/runtime.py#L26) |
| `runtime_lineage_not_found` | [lineage/runtime_store.py](../src/oparel/lineage/runtime_store.py#L76) |
| `runtime_lineage_save_failed` | [lineage/runtime_store.py](../src/oparel/lineage/runtime_store.py#L66) |
| `sample_value_echoed` | [annotations/runner.py](../src/oparel/annotations/runner.py#L240) |
| `sampling_failed` | [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L143), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L408) |
| `scaffold_failed` | [connectors/authoring.py](../src/oparel/connectors/authoring.py#L40), [providers/authoring.py](../src/oparel/providers/authoring.py#L41) |
| `schema_in_multiple_areas` | [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L323) |
| `schema_not_found` | [workspaces/core.py](../src/oparel/workspaces/core.py#L388), [workspaces/scope.py](../src/oparel/workspaces/scope.py#L338) |
| `scope_namespace_missing` | [sync/export.py](../src/oparel/sync/export.py#L226) |
| `scope_target_not_found` | [oparel/active_scope.py](../src/oparel/active_scope.py#L123) |
| `secret_not_resolved` | [connectors/application.py](../src/oparel/connectors/application.py#L269), [connectors/credentials.py](../src/oparel/connectors/credentials.py#L76), [connectors/credentials.py](../src/oparel/connectors/credentials.py#L89), [connectors/credentials.py](../src/oparel/connectors/credentials.py#L93), [connectors/credentials.py](../src/oparel/connectors/credentials.py#L97) |
| `selected_objects_exceed_budget` | [context/compiler.py](../src/oparel/context/compiler.py#L260), [context/compiler.py](../src/oparel/context/compiler.py#L265), [context/compiler.py](../src/oparel/context/compiler.py#L309) |
| `semantic_adapter_conflict` | [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L119), [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L124), [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L134), [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L145) |
| `semantic_adapter_failed` | [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L54), [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L62), [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L166) |
| `semantic_adapter_rejected` | [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L141) |
| `semantic_adapter_unsupported` | [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L104) |
| `semantic_adapter_unverified` | [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L152) |
| `semantic_approval_required` | [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L91), [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L103), [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L314) |
| `semantic_bridge_busy` | [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L483) |
| `semantic_change_limit` | [semantics/additions.py](../src/oparel/semantics/additions.py#L176), [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L274) |
| `semantic_concept_already_reviewed` | [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L153) |
| `semantic_concept_not_found` | [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L151) |
| `semantic_concept_policy_excluded` | [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L112), [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L161) |
| `semantic_concepts_graph_revision_mismatch` | [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L338) |
| `semantic_concepts_not_found` | [semantic_concepts/store.py](../src/oparel/semantic_concepts/store.py#L36) |
| `semantic_concepts_rebase_forbidden` | [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L82) |
| `semantic_concepts_save_failed` | [semantic_concepts/store.py](../src/oparel/semantic_concepts/store.py#L25) |
| `semantic_concepts_source_not_found` | [cli/concept.py](../src/oparel/cli/concept.py#L57) |
| `semantic_edit_no_change` | [semantics/application.py](../src/oparel/semantics/application.py#L325) |
| `semantic_edit_not_found` | [semantics/application.py](../src/oparel/semantics/application.py#L301) |
| `semantic_edit_reason_required` | [semantics/application.py](../src/oparel/semantics/application.py#L296) |
| `semantic_format_unknown` | [semantics/connect_application.py](../src/oparel/semantics/connect_application.py#L125) |
| `semantic_graph_ambiguous` | [semantics/connect_application.py](../src/oparel/semantics/connect_application.py#L153) |
| `semantic_impact_empty` | [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L280) |
| `semantic_impact_target_not_found` | [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L243), [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L261) |
| `semantic_import_exists` | [semantics/application.py](../src/oparel/semantics/application.py#L107), [semantics/connect_application.py](../src/oparel/semantics/connect_application.py#L189) |
| `semantic_import_graph_mismatch` | [semantics/application.py](../src/oparel/semantics/application.py#L99), [semantics/connect_application.py](../src/oparel/semantics/connect_application.py#L184) |
| `semantic_import_not_found` | [semantics/store.py](../src/oparel/semantics/store.py#L61), [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L349) |
| `semantic_import_outside_scope` | [ui/backend.py](../src/oparel/ui/backend.py#L451) |
| `semantic_import_save_failed` | [semantics/store.py](../src/oparel/semantics/store.py#L51) |
| `semantic_import_unbound` | [semantics/application.py](../src/oparel/semantics/application.py#L208) |
| `semantic_incomplete` | [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L225) |
| `semantic_mapping_changed` | [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L413) |
| `semantic_mapping_write_failed` | [semantics/connect_application.py](../src/oparel/semantics/connect_application.py#L94) |
| `semantic_origin_unknown` | [semantics/application.py](../src/oparel/semantics/application.py#L509), [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L118), [semantics/writeback.py](../src/oparel/semantics/writeback.py#L157), [semantics/writeback.py](../src/oparel/semantics/writeback.py#L170), [semantics/writeback.py](../src/oparel/semantics/writeback.py#L179) |
| `semantic_overlay_target_changed` | [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L393) |
| `semantic_override_not_found` | [semantics/application.py](../src/oparel/semantics/application.py#L539) |
| `semantic_patch_not_found` | [semantics/application.py](../src/oparel/semantics/application.py#L421) |
| `semantic_record_save_failed` | [semantics/store.py](../src/oparel/semantics/store.py#L104) |
| `semantic_review_not_found` | [semantics/application.py](../src/oparel/semantics/application.py#L385) |
| `semantic_source_empty` | [semantics/source.py](../src/oparel/semantics/source.py#L92) |
| `semantic_source_not_found` | [semantics/source.py](../src/oparel/semantics/source.py#L87) |
| `semantic_source_read_failed` | [semantics/source.py](../src/oparel/semantics/source.py#L132) |
| `semantic_source_read_only` | [semantics/adapter_bridge.py](../src/oparel/semantics/adapter_bridge.py#L128), [semantics/writeback.py](../src/oparel/semantics/writeback.py#L322) |
| `semantic_source_too_large` | [semantics/application.py](../src/oparel/semantics/application.py#L469), [semantics/source.py](../src/oparel/semantics/source.py#L97), [semantics/source.py](../src/oparel/semantics/source.py#L113) |
| `semantic_sync_failed` | [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L360) |
| `semantic_target_not_found` | [semantics/application.py](../src/oparel/semantics/application.py#L394), [semantics/application.py](../src/oparel/semantics/application.py#L556), [semantics/contracts.py](../src/oparel/semantics/contracts.py#L539), [semantics/contracts.py](../src/oparel/semantics/contracts.py#L552), [semantics/contracts.py](../src/oparel/semantics/contracts.py#L566) |
| `semantic_writeback_overlap` | [semantics/spans.py](../src/oparel/semantics/spans.py#L151) |
| `semantic_writeback_unparsable` | [semantics/spans.py](../src/oparel/semantics/spans.py#L76), [semantics/spans.py](../src/oparel/semantics/spans.py#L81), [semantics/spans.py](../src/oparel/semantics/spans.py#L330) |
| `semantic_writeback_unverified` | [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L190), [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L72), [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L176), [semantics/writeback.py](../src/oparel/semantics/writeback.py#L266), [semantics/writeback.py](../src/oparel/semantics/writeback.py#L292) |
| `semantic_yaml_unavailable` | [semantics/export.py](../src/oparel/semantics/export.py#L614), [semantics/spans.py](../src/oparel/semantics/spans.py#L68), [semantics/structured.py](../src/oparel/semantics/structured.py#L54) |
| `signature_tool_missing` | [sync/signing.py](../src/oparel/sync/signing.py#L110) |
| `signing_key_missing` | [sync/signing.py](../src/oparel/sync/signing.py#L57) |
| `signing_key_required` | [sync/publish_application.py](../src/oparel/sync/publish_application.py#L135) |
| `small_domain_values_without_profile` | [annotations/application.py](../src/oparel/annotations/application.py#L496) |
| `source_config_not_resolved` | [sources/application.py](../src/oparel/sources/application.py#L427) |
| `source_exists` | [sources/application.py](../src/oparel/sources/application.py#L124) |
| `source_failed` | [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L467) |
| `source_graph_mismatch` | [context/grounding_application.py](../src/oparel/context/grounding_application.py#L382), [sources/application.py](../src/oparel/sources/application.py#L223), [sources/application.py](../src/oparel/sources/application.py#L369), [sources/application.py](../src/oparel/sources/application.py#L387) |
| `source_graph_not_mapped` | [context/grounding_application.py](../src/oparel/context/grounding_application.py#L374), [sources/application.py](../src/oparel/sources/application.py#L382) |
| `source_not_found` | [sources/store.py](../src/oparel/sources/store.py#L46) |
| `source_save_failed` | [sources/store.py](../src/oparel/sources/store.py#L35) |
| `stale_cursor` | [oparel/budget.py](../src/oparel/budget.py#L136) |
| `stale_discovery_run` | [discovery/advice.py](../src/oparel/discovery/advice.py#L48), [discovery/application.py](../src/oparel/discovery/application.py#L186) |
| `stale_entity_resolution_candidate` | [entity_resolution/application.py](../src/oparel/entity_resolution/application.py#L257) |
| `stale_expansion_base` | [expansion/application.py](../src/oparel/expansion/application.py#L153), [expansion/application.py](../src/oparel/expansion/application.py#L182), [expansion/projections.py](../src/oparel/expansion/projections.py#L233) |
| `stale_expansion_target` | [expansion/projections.py](../src/oparel/expansion/projections.py#L276) |
| `stale_family_proposal_request` | [object_families/proposals.py](../src/oparel/object_families/proposals.py#L238) |
| `stale_family_proposals` | [object_families/proposals.py](../src/oparel/object_families/proposals.py#L218) |
| `stale_graph` | [ui/backend.py](../src/oparel/ui/backend.py#L684), [ui/table_edits.py](../src/oparel/ui/table_edits.py#L99) |
| `stale_index` | [retrieval/index.py](../src/oparel/retrieval/index.py#L599), [retrieval/index.py](../src/oparel/retrieval/index.py#L714) |
| `stale_index_checkpoint` | [retrieval/checkpoint.py](../src/oparel/retrieval/checkpoint.py#L67) |
| `stale_knowledge_reference` | [knowledge/application.py](../src/oparel/knowledge/application.py#L370) |
| `stale_lineage` | [lineage/application.py](../src/oparel/lineage/application.py#L325), [ui/backend.py](../src/oparel/ui/backend.py#L383) |
| `stale_lineage_proposal` | [lineage/core.py](../src/oparel/lineage/core.py#L259) |
| `stale_logical_endpoint` | [topology/endpoints.py](../src/oparel/topology/endpoints.py#L128), [topology/endpoints.py](../src/oparel/topology/endpoints.py#L273) |
| `stale_logical_join` | [logical_joins/application.py](../src/oparel/logical_joins/application.py#L156), [logical_joins/application.py](../src/oparel/logical_joins/application.py#L258) |
| `stale_logical_topology` | [topology/application.py](../src/oparel/topology/application.py#L64), [topology/application.py](../src/oparel/topology/application.py#L76), [topology/application.py](../src/oparel/topology/application.py#L111) |
| `stale_metrics` | [metrics/application.py](../src/oparel/metrics/application.py#L355) |
| `stale_object_binding` | [object_bindings/application.py](../src/oparel/object_bindings/application.py#L277) |
| `stale_object_family` | [object_families/application.py](../src/oparel/object_families/application.py#L510) |
| `stale_plan` | [sync/application.py](../src/oparel/sync/application.py#L109), [sync/application.py](../src/oparel/sync/application.py#L401) |
| `stale_proposal` | [annotations/apply.py](../src/oparel/annotations/apply.py#L41), [annotations/apply.py](../src/oparel/annotations/apply.py#L59), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L156), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L161) |
| `stale_publication` | [sync/merge.py](../src/oparel/sync/merge.py#L55) |
| `stale_query_scope` | [ui/query_tools.py](../src/oparel/ui/query_tools.py#L345) |
| `stale_reference_mapping_candidate` | [reference_mapping/application.py](../src/oparel/reference_mapping/application.py#L275) |
| `stale_semantic_concepts` | [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L77), [semantic_concepts/application.py](../src/oparel/semantic_concepts/application.py#L145) |
| `stale_semantic_graph` | [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L144) |
| `stale_semantic_import` | [semantics/application.py](../src/oparel/semantics/application.py#L593), [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L451), [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L181), [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L269) |
| `stale_semantic_proposal` | [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L113), [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L123) |
| `stale_semantic_source` | [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L135), [semantics/sync_application.py](../src/oparel/semantics/sync_application.py#L149), [semantics/writeback.py](../src/oparel/semantics/writeback.py#L319) |
| `stream_exists` | [sync/publish_application.py](../src/oparel/sync/publish_application.py#L72) |
| `stream_not_found` | [sync/admin_application.py](../src/oparel/sync/admin_application.py#L99), [sync/admin_application.py](../src/oparel/sync/admin_application.py#L201), [sync/store.py](../src/oparel/sync/store.py#L90) |
| `sync_busy` | [sync/inbox.py](../src/oparel/sync/inbox.py#L49), [sync/store.py](../src/oparel/sync/store.py#L47), [sync/store.py](../src/oparel/sync/store.py#L56) |
| `sync_save_failed` | [sync/store.py](../src/oparel/sync/store.py#L178), [sync/store.py](../src/oparel/sync/store.py#L241) |
| `system_not_found` | [cli/porcelain.py](../src/oparel/cli/porcelain.py#L273), [workspaces/core.py](../src/oparel/workspaces/core.py#L315), [workspaces/scope.py](../src/oparel/workspaces/scope.py#L268) |
| `target_exists` | [connectors/authoring.py](../src/oparel/connectors/authoring.py#L30), [providers/authoring.py](../src/oparel/providers/authoring.py#L32) |
| `target_not_found` | [annotations/tasks.py](../src/oparel/annotations/tasks.py#L120), [annotations/tasks.py](../src/oparel/annotations/tasks.py#L139) |
| `too_many_objects` | [mcp/tools.py](../src/oparel/mcp/tools.py#L349) |
| `trust_exists` | [sync/admin_application.py](../src/oparel/sync/admin_application.py#L78), [sync/admin_application.py](../src/oparel/sync/admin_application.py#L80), [sync/admin_application.py](../src/oparel/sync/admin_application.py#L137) |
| `ui_operation_failed` | [ui/server.py](../src/oparel/ui/server.py#L306) |
| `ui_source_required` | [ui/backend.py](../src/oparel/ui/backend.py#L712), [ui/server.py](../src/oparel/ui/server.py#L201) |
| `unauthorized_scope` | [sync/authorization.py](../src/oparel/sync/authorization.py#L27), [sync/authorization.py](../src/oparel/sync/authorization.py#L46), [sync/authorization.py](../src/oparel/sync/authorization.py#L51), [sync/authorization.py](../src/oparel/sync/authorization.py#L55) |
| `unknown_connector` | [connectors/host.py](../src/oparel/connectors/host.py#L272), [connectors/host.py](../src/oparel/connectors/host.py#L279) |
| `unknown_demo` | [oparel/demo.py](../src/oparel/demo.py#L365) |
| `unknown_hub_extension` | [hub/catalog.py](../src/oparel/hub/catalog.py#L144), [hub/catalog.py](../src/oparel/hub/catalog.py#L158), [hub/catalog.py](../src/oparel/hub/catalog.py#L162) |
| `unknown_model` | [retrieval/local.py](../src/oparel/retrieval/local.py#L53), [retrieval/settings.py](../src/oparel/retrieval/settings.py#L69) |
| `unknown_signing_key` | [sync/admin_application.py](../src/oparel/sync/admin_application.py#L159), [sync/authorization.py](../src/oparel/sync/authorization.py#L88) |
| `unknown_tool` | [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L256) |
| `unsafe_config` | [connectors/application.py](../src/oparel/connectors/application.py#L226) |
| `unsafe_identifier` | [sqlserver/observe.py](../src/oparel/connectors/sqlserver/observe.py#L640) |
| `unsafe_manifest` | [connectors/contracts.py](../src/oparel/connectors/contracts.py#L182) |
| `unsafe_path` | [files/connector.py](../src/oparel/connectors/files/connector.py#L456) |
| `unsafe_semantic_source` | [semantics/source.py](../src/oparel/semantics/source.py#L67), [semantics/source.py](../src/oparel/semantics/source.py#L106) |
| `unsigned_publication` | [sync/authorization.py](../src/oparel/sync/authorization.py#L70) |
| `unsupported_agent_setup` | [oparel/agents.py](../src/oparel/agents.py#L31) |
| `unsupported_auth` | [connectors/contracts.py](../src/oparel/connectors/contracts.py#L65), [connectors/credentials.py](../src/oparel/connectors/credentials.py#L41), [connectors/credentials.py](../src/oparel/connectors/credentials.py#L47) |
| `unsupported_capability` | [connectors/application.py](../src/oparel/connectors/application.py#L153), [files/connector.py](../src/oparel/connectors/files/connector.py#L99), [files/connector.py](../src/oparel/connectors/files/connector.py#L340), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L317), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L334), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L353), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L369), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L385), [connectors/mcp_bridge.py](../src/oparel/connectors/mcp_bridge.py#L412), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L301), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L325), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L356), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L395), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L426), [connectors/mcp_runtime.py](../src/oparel/connectors/mcp_runtime.py#L491), [relationships/application.py](../src/oparel/relationships/application.py#L239) |
| `unsupported_change_report` | [graph/refresh.py](../src/oparel/graph/refresh.py#L125) |
| `unsupported_context_packet` | [context/packets.py](../src/oparel/context/packets.py#L139) |
| `unsupported_contract` | [connectors/contracts.py](../src/oparel/connectors/contracts.py#L131), [connectors/contracts.py](../src/oparel/connectors/contracts.py#L152), [sync/contracts.py](../src/oparel/sync/contracts.py#L187) |
| `unsupported_dbt_manifest` | [lineage/dbt.py](../src/oparel/lineage/dbt.py#L42) |
| `unsupported_dbt_materialization` | [lineage/dbt.py](../src/oparel/lineage/dbt.py#L207) |
| `unsupported_discovery` | [discovery/runs.py](../src/oparel/discovery/runs.py#L607), [discovery/runs.py](../src/oparel/discovery/runs.py#L692), [discovery/runs.py](../src/oparel/discovery/runs.py#L699), [discovery/runs.py](../src/oparel/discovery/runs.py#L707), [discovery/runs.py](../src/oparel/discovery/runs.py#L715), [discovery/runs.py](../src/oparel/discovery/runs.py#L719) |
| `unsupported_discovery_promotion` | [discovery/promotion.py](../src/oparel/discovery/promotion.py#L204) |
| `unsupported_entity_resolution` | [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L108), [entity_resolution/candidates.py](../src/oparel/entity_resolution/candidates.py#L297), [entity_resolution/evidence.py](../src/oparel/entity_resolution/evidence.py#L255) |
| `unsupported_focus` | [focus/contracts.py](../src/oparel/focus/contracts.py#L142) |
| `unsupported_graph` | [graph/contracts.py](../src/oparel/graph/contracts.py#L227) |
| `unsupported_index` | [retrieval/index.py](../src/oparel/retrieval/index.py#L540) |
| `unsupported_knowledge` | [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L195), [knowledge/contracts.py](../src/oparel/knowledge/contracts.py#L354) |
| `unsupported_knowledge_format` | [knowledge/application.py](../src/oparel/knowledge/application.py#L52) |
| `unsupported_lineage` | [lineage/contracts.py](../src/oparel/lineage/contracts.py#L376) |
| `unsupported_lineage_analysis_cache` | [lineage/analysis_cache.py](../src/oparel/lineage/analysis_cache.py#L131) |
| `unsupported_lineage_change` | [lineage/refresh.py](../src/oparel/lineage/refresh.py#L174) |
| `unsupported_lineage_input` | [lineage/source.py](../src/oparel/lineage/source.py#L156) |
| `unsupported_logical_topology` | [topology/contracts.py](../src/oparel/topology/contracts.py#L498), [topology/contracts.py](../src/oparel/topology/contracts.py#L657) |
| `unsupported_object_family` | [object_families/contracts.py](../src/oparel/object_families/contracts.py#L207) |
| `unsupported_package` | [packages/archive.py](../src/oparel/packages/archive.py#L201), [packages/contracts.py](../src/oparel/packages/contracts.py#L140) |
| `unsupported_query_linked_coverage` | [discovery/coverage.py](../src/oparel/discovery/coverage.py#L313) |
| `unsupported_reference_mapping` | [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L262), [reference_mapping/contracts.py](../src/oparel/reference_mapping/contracts.py#L350) |
| `unsupported_reranker` | [retrieval/remote.py](../src/oparel/retrieval/remote.py#L37) |
| `unsupported_runtime_lineage` | [lineage/runtime.py](../src/oparel/lineage/runtime.py#L55), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L68), [lineage/runtime_records.py](../src/oparel/lineage/runtime_records.py#L357) |
| `unsupported_semantic_export` | [semantics/export.py](../src/oparel/semantics/export.py#L116) |
| `unsupported_semantic_format` | [semantics/readers.py](../src/oparel/semantics/readers.py#L118) |
| `unsupported_semantic_import` | [semantics/contracts.py](../src/oparel/semantics/contracts.py#L321), [semantics/contracts.py](../src/oparel/semantics/contracts.py#L390) |
| `unsupported_semantic_run_mode` | [semantics/bridge_application.py](../src/oparel/semantics/bridge_application.py#L313) |
| `unsupported_source` | [sources/contracts.py](../src/oparel/sources/contracts.py#L90) |
| `unsupported_sync_state` | [sync/contracts.py](../src/oparel/sync/contracts.py#L469) |
| `unsupported_url` | [files/connector.py](../src/oparel/connectors/files/connector.py#L440), [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L258), [sqlite/connector.py](../src/oparel/connectors/sqlite/connector.py#L267), [sqlserver/connector.py](../src/oparel/connectors/sqlserver/connector.py#L678) |
| `unsupported_workspace` | [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L235), [workspaces/contracts.py](../src/oparel/workspaces/contracts.py#L263) |
| `untrusted_host` | [ui/server.py](../src/oparel/ui/server.py#L121) |
| `untrusted_publisher` | [sync/authorization.py](../src/oparel/sync/authorization.py#L16) |
| `workspace_exists` | [workspaces/application.py](../src/oparel/workspaces/application.py#L61) |
| `workspace_not_found` | [oparel/active_scope.py](../src/oparel/active_scope.py#L73), [mcp/tools.py](../src/oparel/mcp/tools.py#L175) |
| `workspace_required` | [ui/backend.py](../src/oparel/ui/backend.py#L693) |
| `workspace_save_failed` | [workspaces/store.py](../src/oparel/workspaces/store.py#L43) |
| `workspace_scope_required` | [cli/porcelain.py](../src/oparel/cli/porcelain.py#L261) |
| `zone_member_not_found` | [workspaces/core.py](../src/oparel/workspaces/core.py#L405) |
| `zone_not_found` | [workspaces/core.py](../src/oparel/workspaces/core.py#L333) |
| `zone_schema_unassigned` | [workspaces/core.py](../src/oparel/workspaces/core.py#L412) |

## Python SDK

The SDK calls the same application use cases as the CLI. It returns typed Python records and raises domain exceptions; it does not invoke CLI subprocesses. Select the state directory explicitly. Creating the client alone does not discover a source, download a model, or call a provider.

```python
from oparel.sdk import Oparel

oparel = Oparel("/srv/my-harness/.oparel")
```

### Provider and direct connector administration

Provider profiles are private user-level configuration, independent of the client's state root. `provider.test` makes one explicit network/model request and may incur provider cost. Checks and returned paths never contain the configured API key.

Direct connector methods require an explicit configuration path. They are a lower-level read-only surface and do not apply a named source's enrichment permissions. Prefer `oparel.source` when source-specific aggregate, small-domain, or raw-sample policy must be enforced. Samples returned here are ephemeral and are not persisted by the SDK.

```python
status = oparel.provider.check("local")
probe = oparel.connector.probe("sqlite", config="./private/source.toml")
sample = oparel.connector.sample(
    "sqlite", config="./private/source.toml",
    namespace="main", object="orders", limit=10,
)
```

### Graph and context example

Assumes `warehouse` already exists under that root. Returned records expose their typed fields; use their supported serializers rather than assuming every SDK result is a JSON dictionary.

```python
header = oparel.graph.header("warehouse")
page = oparel.graph.objects("warehouse", limit=10, expected_revision=header.revision)
packet = oparel.context.graph("warehouse", "customer revenue", mode="bm25")
parts = oparel.context.split(packet)
```

### Harness grounding example

Assumes the graph and logical source are already configured. The harness is responsible for model requests and authorized answer-query execution.

```python
bundle = oparel.grounding.context(
    "Explain customer revenue", graph="warehouse",
    sources=("warehouse-prod",), mode="bm25",
)
stable_text = bundle.stable_prompt()
dynamic_text = bundle.dynamic_prompt()
```

Keep the stable text unchanged only while its selected scope and revisions remain valid. The SDK does not promise provider cache acceptance.

### SDK method reference

Signatures below are generated from the public client namespaces, including default values and return types. Types refer to the definitions imported by [the SDK module](../src/oparel/sdk/client.py). Domain methods are explicit: CLI names do not always translate literally (for example `source build` is `source.build_graph`).

#### SDK annotation

```python
oparel.annotation.apply(graph: 'str', proposal: 'dict[str, Any]', *, source: 'str' = 'agent') -> 'AnnotationApplyResult'
```
```python
oparel.annotation.coverage(*, graph: 'str | None' = None, workspace: 'str | None' = None, systems: 'tuple[str, ...]' = (), limit: 'int' = 50) -> 'AnnotationCoverage'
```
```python
oparel.annotation.decide(graph: 'str', reference: 'str', *, state: 'str', reason: 'str', include_fields: 'bool' = False) -> 'AnnotationReviewResult'
```
```python
oparel.annotation.dismiss_grain(graph: 'str', reference: 'str', *, reason: 'str') -> 'AnnotationReviewResult'
```
```python
oparel.annotation.edit(graph: 'str', reference: 'str', patch: 'dict[str, Any]', *, reason: 'str', source: 'str' = 'human', provider: 'str | None' = None, model: 'str | None' = None) -> 'AnnotationReviewResult'
```
```python
oparel.annotation.edit_batch(graph: 'str', items: 'list[dict[str, Any]] | tuple[dict[str, Any], ...]', *, reason: 'str', validate: 'bool' = False) -> 'AnnotationReviewResult'
```
```python
oparel.annotation.plan_focus(name: 'str', *, namespace: 'str | None' = None, objects: 'set[str] | None' = None, limit: 'int | None' = None, missing_only: 'bool' = True, sample_limit: 'int' = 0, profile_row_limit: 'int' = 0, include_small_domain_values: 'bool' = False, config: 'str | Path | None' = None, knowledge: 'str' = 'none', knowledge_documents: 'tuple[str, ...]' = (), knowledge_workspace: 'str | None' = None, max_knowledge_characters: 'int' = 12000) -> 'tuple[AnnotationTask, ...]'
```
```python
oparel.annotation.plan_graph(name: 'str', *, namespace: 'str | None' = None, objects: 'set[str] | None' = None, limit: 'int | None' = None, missing_only: 'bool' = True, sample_limit: 'int' = 0, profile_row_limit: 'int' = 0, include_small_domain_values: 'bool' = False, config: 'str | Path | None' = None, knowledge: 'str' = 'none', knowledge_documents: 'tuple[str, ...]' = (), knowledge_workspace: 'str | None' = None, max_knowledge_characters: 'int' = 12000) -> 'tuple[AnnotationTask, ...]'
```
```python
oparel.annotation.propose_grain(graph: 'str', reference: 'str', *, fields: 'tuple[str, ...]', rows: 'int', distinct: 'int', reason: 'str') -> 'AnnotationReviewResult'
```
```python
oparel.annotation.reviews(graph: 'str', *, states: 'frozenset[str] | None' = None) -> 'tuple[AnnotationReviewRecord, ...]'
```
```python
oparel.annotation.run(graph: 'str', *, provider: 'str', namespace: 'str | None' = None, objects: 'set[str] | None' = None, limit: 'int | None' = None, missing_only: 'bool' = True, workers: 'int' = 1, retry: 'int' = 0, retry_backoff: 'float' = 2.0, skip_errors: 'bool' = False, max_errors: 'int | None' = None, model: 'str | None' = None, timeout: 'float' = 120.0, sample_limit: 'int' = 0, samples_by_target: 'Mapping[str, SampleResult] | None' = None, profile_row_limit: 'int' = 0, include_small_domain_values: 'bool' = False, config: 'str | Path | None' = None, knowledge: 'str' = 'none', knowledge_documents: 'tuple[str, ...]' = (), knowledge_workspace: 'str | None' = None, max_knowledge_characters: 'int' = 12000, progress: 'Callable[[int, int, str, str], None] | None' = None) -> 'AnnotationBatchResult'
```
```python
oparel.annotation.show(graph: 'str', reference: 'str') -> 'AnnotationReviewRecord'
```
```python
oparel.annotation.state_grain(graph: 'str', reference: 'str', *, grain: 'str', reason: 'str') -> 'AnnotationReviewResult'
```

#### SDK bindings

```python
oparel.bindings.find(graph: 'str', *, mode: 'str' = 'confirmed_only') -> 'tuple[dict[str, object], ...]'
```
```python
oparel.bindings.import_document(binding: 'ObjectValueBinding') -> 'ObjectValueBinding'
```
```python
oparel.bindings.load(graph: 'str', binding_id: 'str') -> 'ObjectValueBinding'
```
```python
oparel.bindings.resolve(graph: 'str', binding_id: 'str', *, expected_revision: 'str', values: 'tuple[str, ...]', mode: 'str' = 'confirmed_only', limit: 'int' = 100, namespace: 'str | None' = None, allowed_object_ids: 'frozenset[str] | None' = None) -> 'ObjectBindingResolution'
```
```python
oparel.bindings.review(graph: 'str', binding_id: 'str', *, expected_revision: 'str', decision: 'str', reason: 'str') -> 'ObjectValueBinding'
```

#### SDK concepts

```python
oparel.concepts.find(graph: 'str', *, query: 'str | None' = None, endpoint: 'LogicalEndpoint | None' = None, mode: 'str' = 'confirmed_only', limit: 'int' = 20, concept_id: 'str | None' = None, allowed_object_ids: 'frozenset[str] | None' = None) -> 'tuple[SemanticConceptMatch, ...]'
```
```python
oparel.concepts.import_document(document: 'SemanticConceptDocument', *, expected_revision: 'str | None' = None) -> 'SemanticConceptDocument'
```
```python
oparel.concepts.load(graph: 'str') -> 'SemanticConceptDocument'
```
```python
oparel.concepts.review(graph: 'str', concept_id: 'str', *, expected_revision: 'str', decision: 'str', reason: 'str') -> 'SemanticConceptDocument'
```

#### SDK connector

```python
oparel.connector.check(name: 'str') -> 'ConnectorCheck'
```
```python
oparel.connector.discover(name: 'str', *, config: 'str | Path', database: 'str | None' = None, namespace: 'str | None' = None) -> 'CatalogResult'
```
```python
oparel.connector.list() -> 'tuple[ConnectorCheck, ...]'
```
```python
oparel.connector.probe(name: 'str', *, config: 'str | Path', database: 'str | None' = None) -> 'ProbeResult'
```
```python
oparel.connector.profile(name: 'str', *, config: 'str | Path', namespace: 'str', object: 'str', row_limit: 'int', database: 'str | None' = None, small_domain_limit: 'int' = 20, include_values: 'bool' = False) -> 'ObjectProfileResult'
```
```python
oparel.connector.sample(name: 'str', *, config: 'str | Path', namespace: 'str', object: 'str', limit: 'int', database: 'str | None' = None) -> 'SampleResult'
```

#### SDK context

```python
oparel.context.bootstrap(*, graph: 'str | None' = None, workspace: 'str | None' = None, task: 'str' = '', budget_tokens: 'int' = 12000, namespace: 'str | None' = None, selection: 'ScopeSelection | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), focuses: 'tuple[str, ...]' = (), scope_objects: 'tuple[str, ...]' = (), mode: 'str' = 'bm25', model_path: 'str | Path | None' = None, n_threads: 'int | None' = None, bm25_weight: 'float | None' = None, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False, logical_hints: 'str | None' = None, include_anomaly: 'bool' = False, anomaly_dir: 'str | Path | None' = None) -> 'ContextBootstrapResult'
```
```python
oparel.context.brief(packet: 'ContextResult | ContextPacketSnapshot | dict[str, object] | str | Path') -> 'ContextBrief'
```
```python
oparel.context.compare(previous: 'ContextResult | ContextPacketSnapshot | dict[str, object] | str | Path', current: 'ContextResult | ContextPacketSnapshot | dict[str, object] | str | Path') -> 'ContextDelta'
```
```python
oparel.context.diff(left: 'str | Path', right: 'str | Path') -> 'ContextPacketDiff'
```
```python
oparel.context.expand(packet: 'ContextResult | ContextPacketSnapshot | dict[str, object]', targets: 'tuple[ExpansionTarget, ...]', *, mode: 'str' = 'confirmed_only', inputs: 'Mapping[str, ExpansionInput] | None' = None, max_characters: 'int' = 24000) -> 'ContextExpansion'
```
```python
oparel.context.graph(name: 'str', query: 'str', *, namespace: 'str | None' = None, seed_limit: 'int' = 3, max_objects: 'int' = 10, max_joins: 'int' = 12, max_hops: 'int' = 2, max_fields_per_object: 'int' = 12, max_characters: 'int' = 24000, mode: 'str' = 'lexical', model_path: 'str | Path | None' = None, n_threads: 'int | None' = None, bm25_weight: 'float | None' = None, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False, logical_hints: 'str | None' = None, object_ids: 'tuple[str, ...]' = (), scope_object_ids: 'tuple[str, ...]' = (), focuses: 'tuple[str, ...]' = (), include_anomaly: 'bool' = False, anomaly_dir: 'str | Path | None' = None) -> 'ContextResult'
```
```python
oparel.context.impact(packet: 'str | Path', *, graph: 'str') -> 'ContextPacketImpact'
```
```python
oparel.context.prefix_graph(name: 'str', *, namespace: 'str | None' = None, max_objects: 'int' = 2000, max_joins: 'int' = 5000, max_fields_per_object: 'int' = 200, max_characters: 'int' = 2000000, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False, logical_hints: 'str | None' = None, scope_object_ids: 'tuple[str, ...]' = (), focuses: 'tuple[str, ...]' = ()) -> 'ContextResult'
```
```python
oparel.context.prefix_workspace(name: 'str', *, selection: 'ScopeSelection | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), focuses: 'tuple[str, ...]' = (), scope_objects: 'tuple[str, ...]' = (), max_objects: 'int' = 2000, max_joins: 'int' = 5000, max_fields_per_object: 'int' = 200, max_characters: 'int' = 2000000, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False, logical_hints: 'str | None' = None) -> 'ContextResult'
```
```python
oparel.context.split(packet: 'ContextResult') -> 'ContextCacheParts'
```
```python
oparel.context.workspace(name: 'str', query: 'str', *, selection: 'ScopeSelection | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), focuses: 'tuple[str, ...]' = (), scope_objects: 'tuple[str, ...]' = (), seed_limit: 'int' = 3, max_objects: 'int' = 10, max_joins: 'int' = 12, max_hops: 'int' = 2, max_fields_per_object: 'int' = 12, max_characters: 'int' = 24000, mode: 'str' = 'lexical', model_path: 'str | Path | None' = None, n_threads: 'int | None' = None, bm25_weight: 'float | None' = None, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False, logical_hints: 'str | None' = None, object_ids: 'tuple[str, ...]' = (), include_anomaly: 'bool' = False, anomaly_dir: 'str | Path | None' = None) -> 'ContextResult'
```

#### SDK discovery

```python
oparel.discovery.advise(run_id: 'str', *, expected_revision: 'str', count: 'int' = 3, model: 'str | None' = None, timeout: 'float' = 120.0) -> 'DiscoveryAdviceResult'
```
```python
oparel.discovery.find(*, graph: 'str | None' = None, kind: 'str | None' = None, include_exploratory: 'bool' = False, query: 'str | None' = None, limit: 'int' = 20) -> 'tuple[DiscoveryMatch, ...]'
```
```python
oparel.discovery.list(*, graph: 'str | None' = None, kind: 'str | None' = None) -> 'tuple[DiscoveryRun, ...]'
```
```python
oparel.discovery.load(run_id: 'str') -> 'DiscoveryRun'
```
```python
oparel.discovery.load_coverage(run_id: 'str') -> 'QueryLinkedEntityCoverage'
```
```python
oparel.discovery.next(run_id: 'str') -> 'DiscoveryTask'
```
```python
oparel.discovery.promote(run_id: 'str', *, candidates: 'tuple[str, ...]', reason: 'str', supersedes: 'str | None' = None) -> 'DiscoveryPromotionResult'
```
```python
oparel.discovery.record_coverage(run_id: 'str', coverage: 'dict[str, Any]') -> 'DiscoveryCoverageResult'
```
```python
oparel.discovery.start(kind: 'str', *, graph: 'str', sources: 'tuple[str, ...]' = (), question: 'str | None' = None, probe_budget: 'int' = 40, candidate_budget: 'int' = 20, advisor_provider: 'str | None' = None, identity_inspection: 'bool' = False, logical_endpoints: 'bool' = False, scope_mode: 'str' = 'global_population', run_id: 'str | None' = None) -> 'DiscoveryChangeResult'
```
```python
oparel.discovery.submit(run_id: 'str', *, expected_revision: 'str', action: 'str', payload: 'dict[str, Any]', actor: 'str' = 'coding_agent') -> 'DiscoveryChangeResult'
```

#### SDK entity_resolution

```python
oparel.entity_resolution.decide(candidate_id: 'str', *, decision: 'str', reason: 'str', expected_revision: 'str | None' = None) -> 'EntityResolutionChangeResult'
```
```python
oparel.entity_resolution.find(graph: 'str', *, source: 'str | None' = None, target: 'str | None' = None, mode: 'str' = 'confirmed_then_candidates') -> 'tuple[EntityResolutionMatch, ...]'
```
```python
oparel.entity_resolution.import_candidate(candidate: 'EntityResolutionCandidate') -> 'EntityResolutionChangeResult'
```
```python
oparel.entity_resolution.list(*, graph: 'str | None' = None) -> 'tuple[EntityResolutionCandidate, ...]'
```
```python
oparel.entity_resolution.load(candidate_id: 'str') -> 'EntityResolutionCandidate'
```
```python
oparel.entity_resolution.resolve(graph: 'str', *, object: 'str', key: 'str', mode: 'str' = 'confirmed_then_candidates') -> 'tuple[EntityAliasMatch, ...]'
```

#### SDK families

```python
oparel.families.import_document(document: 'ObjectFamily') -> 'ObjectFamily'
```
```python
oparel.families.list(graph: 'str') -> 'tuple[dict[str, object], ...]'
```
```python
oparel.families.load(graph: 'str', family_id: 'str') -> 'ObjectFamily'
```
```python
oparel.families.load_run(run_id: 'str') -> 'FamilyProposalRun'
```
```python
oparel.families.members(graph: 'str', family_id: 'str', *, expected_revision: 'str', mode: 'str' = 'confirmed_only', offset: 'int' = 0, limit: 'int' = 50, filters: 'Mapping[str, str] | None' = None, namespace: 'str | None' = None, allowed_object_ids: 'frozenset[str] | None' = None) -> 'FamilyMemberPage'
```
```python
oparel.families.plan(graph: 'str', run_id: 'str', *, provider_name: 'str', model: 'str | None' = None, objects_per_batch: 'int' = 50, max_input_chars: 'int' = 40000, max_objects: 'int' = 1000) -> 'FamilyProposalRun'
```
```python
oparel.families.propose(graph: 'str', family_id: 'str', *, name: 'str', members: 'tuple[str, ...]', grain: 'tuple[str, ...]', attributes: 'tuple[FamilyAttribute, ...]' = (), producer: 'str' = 'coding_agent') -> 'ObjectFamily'
```
```python
oparel.families.review(graph: 'str', family_id: 'str', *, decision: 'str', reason: 'str', expected_revision: 'str') -> 'ObjectFamily'
```
```python
oparel.families.run(run_id: 'str', *, workers: 'int' = 1, resume: 'bool' = False, timeout: 'float' = 120.0) -> 'FamilyProposalRun'
```

#### SDK focus

```python
oparel.focus.build(name: 'str', *, seed: 'str', lineages: 'tuple[str, ...]', graphs: 'tuple[str, ...]', max_hops: 'int' = 12, states: 'frozenset[str] | None' = None) -> 'FocusBuildResult'
```
```python
oparel.focus.list() -> 'tuple[str, ...]'
```
```python
oparel.focus.load(name: 'str') -> 'FocusDocument'
```
```python
oparel.focus.show_compact(name: 'str', *, budget_tokens: 'int | None' = None, cursor: 'str | None' = None) -> 'dict[str, object]'
```

#### SDK graph

```python
oparel.graph.build(name: 'str', *, connector: 'str', config: 'str | Path | None' = None, database: 'str | None' = None, namespace: 'str | None' = None) -> 'GraphBuildResult'
```
```python
oparel.graph.freshness(names: 'tuple[str, ...]') -> 'dict[str, object]'
```
```python
oparel.graph.header(name: 'str') -> 'GraphHeader'
```
```python
oparel.graph.import_catalog(name: 'str', catalog: 'CatalogResult') -> 'GraphBuildResult'
```
```python
oparel.graph.list() -> 'tuple[str, ...]'
```
```python
oparel.graph.load(name: 'str') -> 'GraphDocument'
```
```python
oparel.graph.objects(name: 'str', *, object_ids: 'tuple[str, ...] | None' = None, namespace: 'str | None' = None, offset: 'int' = 0, limit: 'int' = 100, expected_revision: 'str | None' = None) -> 'GraphObjectPage'
```
```python
oparel.graph.rebuild_index(name: 'str') -> 'GraphHeader'
```
```python
oparel.graph.refresh(name: 'str', *, config: 'str | Path | None' = None, namespace: 'str | None' = None, annotate_new_provider: 'str | None' = None, annotation_workers: 'int' = 1, annotation_model: 'str | None' = None, annotation_timeout: 'float' = 120.0, catalog: 'CatalogResult | None' = None) -> 'GraphRefreshResult'
```
```python
oparel.graph.slice(name: 'str', object_ids: 'tuple[str, ...]', *, namespace: 'str | None' = None, expected_revision: 'str | None' = None, include_containment: 'bool' = True) -> 'GraphSlice'
```
```python
oparel.graph.slice_compact(name: 'str', object_ids: 'tuple[str, ...]', *, namespace: 'str | None' = None, expected_revision: 'str | None' = None, budget_tokens: 'int | None' = None, cursor: 'str | None' = None) -> 'dict[str, object]'
```

#### SDK grounding

```python
oparel.grounding.context(question: 'str', *, graph: 'str | None' = None, workspace: 'str | None' = None, namespace: 'str | None' = None, selection: 'ScopeSelection | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), lineages: 'tuple[str, ...]' = (), sources: 'tuple[str, ...]' = (), trace: 'str | None' = None, lineage_limit: 'int' = 8, lineage_mode: 'str' = 'bm25', lineage_states: 'frozenset[str] | None' = None, seed_limit: 'int' = 3, max_objects: 'int' = 10, max_joins: 'int' = 12, max_hops: 'int' = 2, max_trace_hops: 'int' = 12, max_fields_per_object: 'int' = 12, max_characters: 'int' = 24000, mode: 'str' = 'lexical', model_path: 'str | Path | None' = None, n_threads: 'int | None' = None, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False, logical_hints: 'str | None' = None) -> 'GroundingBundle'
```
```python
oparel.grounding.describe(graph: 'str', reference: 'str', *, source: 'str | None' = None) -> 'GroundingAsset'
```
```python
oparel.grounding.find(query: 'str', *, graph: 'str | None' = None, workspace: 'str | None' = None, namespace: 'str | None' = None, selection: 'ScopeSelection | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), lineages: 'tuple[str, ...]' = (), sources: 'tuple[str, ...]' = (), limit: 'int' = 10, lineage_mode: 'str' = 'bm25', mode: 'str' = 'lexical', model_path: 'str | Path | None' = None, n_threads: 'int | None' = None, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False, logical_hints: 'str | None' = None) -> 'GroundingBundle'
```
```python
oparel.grounding.upstream(reference: 'str', *, lineages: 'tuple[str, ...]', graph: 'str | None' = None, workspace: 'str | None' = None, selection: 'ScopeSelection | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), max_hops: 'int' = 12, states: 'frozenset[str] | None' = None) -> 'UpstreamTrace'
```

#### SDK hub

```python
oparel.hub.install(name: 'str', *, extra: 'str | None' = None, dry_run: 'bool' = False, yes: 'bool' = False, hub_url: 'str | None' = None, offline: 'bool' = False) -> 'HubInstallResult'
```
```python
oparel.hub.list(*, kind: 'str | None' = None, installed: 'bool | None' = None, include_planned: 'bool' = False, hub_url: 'str | None' = None, offline: 'bool' = False) -> 'tuple[HubExtension, ...]'
```
```python
oparel.hub.search(query: 'str', *, kind: 'str | None' = None, include_planned: 'bool' = False, hub_url: 'str | None' = None, offline: 'bool' = False) -> 'tuple[HubExtension, ...]'
```
```python
oparel.hub.show(name: 'str', *, hub_url: 'str | None' = None, offline: 'bool' = False) -> 'HubExtension'
```
```python
oparel.hub.suggest(path: 'str | Path | None' = None, *, hub_url: 'str | None' = None, offline: 'bool' = True) -> 'tuple[HubSuggestion, ...]'
```

#### SDK index

```python
oparel.index.build(graph: 'str', *, model_path: 'str | Path | None' = None, batch_size: 'int' = 16, n_threads: 'int | None' = None, resume: 'bool' = False, progress: 'Callable[[int, int, str], None] | None' = None, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False) -> 'IndexBuildResult'
```
```python
oparel.index.build_workspace(workspace: 'str', *, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), model_path: 'str | Path | None' = None, batch_size: 'int' = 16, n_threads: 'int | None' = None, resume: 'bool' = False, max_graphs: 'int' = 8, progress: 'Callable[[int, int, str], None] | None' = None, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False) -> 'WorkspaceIndexBuild'
```
```python
oparel.index.status(graph: 'str', *, model_path: 'str | Path | None' = None, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False) -> 'IndexStatus'
```
```python
oparel.index.status_workspace(workspace: 'str', *, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), model_path: 'str | Path | None' = None, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False) -> 'WorkspaceIndexStatus'
```

#### SDK knowledge

```python
oparel.knowledge.add(document_id: 'str', path: 'str | Path', *, scope: 'str', title: 'str | None' = None, state: 'str' = 'draft', workspace: 'str | None' = None, lineage_refs: 'tuple[str, ...]' = (), replace: 'bool' = False) -> 'KnowledgeChangeResult'
```
```python
oparel.knowledge.list() -> 'tuple[KnowledgeDocument, ...]'
```
```python
oparel.knowledge.load(document_id: 'str') -> 'KnowledgeDocument'
```
```python
oparel.knowledge.resolve(graph: 'str', object_reference: 'str', *, mode: 'str' = 'scoped', documents: 'tuple[str, ...]' = (), workspace: 'str | None' = None, max_characters: 'int' = 12000, query: 'str' = '') -> 'KnowledgeContext'
```

#### SDK lineage

```python
oparel.lineage.add_hop(name: 'str', *, job: 'str', source: 'str', target: 'str', operation: 'str', role: 'str' = 'business_data', evidence_reference: 'str', reason: 'str', line_start: 'int' = 1, line_end: 'int' = 1, expected_revision: 'str | None' = None) -> 'ManualHopResult'
```
```python
oparel.lineage.add_job(name: 'str', *, kind: 'str', job_name: 'str', qualified_name: 'str', language: 'str', source_reference: 'str', description: 'str', expected_revision: 'str | None' = None) -> 'ManualJobResult'
```
```python
oparel.lineage.analyze(name: 'str', *, source: 'str | Path', analyzer: 'str' = 'llm', provider: 'str | None' = None, dialect: 'str | None' = None, model: 'str | None' = None, timeout: 'float' = 180.0, retry: 'int' = 1, limit: 'int | None' = None, definitions: 'tuple[str, ...]' = (), review_passes: 'int' = 1, max_output_tokens: 'int | None' = None, reasoning_effort: 'str | None' = None, progress: 'Callable[[str], None] | None' = None) -> 'LineageProviderRunResult'
```
```python
oparel.lineage.apply(name: 'str', *, source: 'str | Path', proposal: 'dict[str, Any]') -> 'LineageChangeResult'
```
```python
oparel.lineage.batch(references: 'tuple[str, ...]', *, lineages: 'tuple[str, ...]', graphs: 'tuple[str, ...]' = (), direction: 'str' = 'up', max_hops: 'int' = 12, states: 'frozenset[str] | None' = None) -> 'LineageBatch'
```
```python
oparel.lineage.batch_compact(references: 'tuple[str, ...]', *, sources: 'tuple[str, ...]' = (), lineages: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), workspace: 'str | None' = None, auto_catalog: 'bool' = True, direction: 'str' = 'up', max_hops: 'int' = 12, states: 'frozenset[str] | None' = None) -> 'dict[str, object]'
```
```python
oparel.lineage.build(name: 'str', *, source: 'str | Path') -> 'LineageChangeResult'
```
```python
oparel.lineage.columns(table: 'str', *, sources: 'tuple[str, ...]' = (), lineages: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), workspace: 'str | None' = None, auto_catalog: 'bool' = True, states: 'frozenset[str] | None' = None) -> 'ColumnMapping'
```
```python
oparel.lineage.connect(source: 'str', target: 'str', *, via: 'str | None' = None, note: 'str | None' = None, transform: 'str | None' = None, code: 'str | None' = None, same_columns: 'bool' = False, draft: 'bool' = False, allow_unknown: 'bool' = False, overlay: 'str' = 'manual', graphs: 'tuple[str, ...]' = ()) -> 'LineageEditResult'
```
```python
oparel.lineage.connect_many(connections: 'Sequence[LineageConnection]', *, same_columns: 'bool' = False, draft: 'bool' = False, allow_unknown: 'bool' = False, overlay: 'str' = 'manual', graphs: 'tuple[str, ...]' = ()) -> 'LineageEditResult'
```
```python
oparel.lineage.decide(name: 'str', claim_id: 'str', *, decision: 'str', reason: 'str', expected_revision: 'str | None' = None) -> 'LineageReviewResult'
```
```python
oparel.lineage.disconnect(source: 'str', target: 'str', *, note: 'str | None' = None, overlay: 'str' = 'manual', graphs: 'tuple[str, ...]' = ()) -> 'LineageEditResult'
```
```python
oparel.lineage.edits(table: 'str | None' = None, *, draft_only: 'bool' = False) -> 'tuple[LineageEditRecord, ...]'
```
```python
oparel.lineage.find(query: 'str', *, lineages: 'tuple[str, ...]', graphs: 'tuple[str, ...]' = (), limit: 'int' = 20, mode: 'str' = 'lexical', model_path: 'str | Path | None' = None, n_threads: 'int | None' = None) -> 'tuple[LineageReference, ...]'
```
```python
oparel.lineage.find_workspace(workspace: 'str', query: 'str', *, lineages: 'tuple[str, ...]', selection: 'ScopeSelection | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), limit: 'int' = 20, mode: 'str' = 'lexical', model_path: 'str | Path | None' = None, n_threads: 'int | None' = None) -> 'tuple[LineageReference, ...]'
```
```python
oparel.lineage.import_dbt(name: 'str', *, manifest: 'str | Path', catalog_map: 'Mapping[str, str] | None' = None) -> 'LineageChangeResult'
```
```python
oparel.lineage.import_runtime(name: 'str', observed: 'RuntimeLineageInput') -> 'RuntimeLineageImportResult'
```
```python
oparel.lineage.list() -> 'tuple[str, ...]'
```
```python
oparel.lineage.list_runtime() -> 'tuple[str, ...]'
```
```python
oparel.lineage.load(name: 'str') -> 'LineageDocument'
```
```python
oparel.lineage.load_runtime(name: 'str') -> 'RuntimeLineageDocument'
```
```python
oparel.lineage.next(name: 'str', *, source: 'str | Path') -> 'LineageTask | None'
```
```python
oparel.lineage.process(name: 'str') -> 'tuple[ProcessStep, ...]'
```
```python
oparel.lineage.resolve_sources(*, sources: 'tuple[str, ...]' = (), lineages: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), workspace: 'str | None' = None, auto_catalog: 'bool' = True) -> 'ResolvedLineageSources'
```
```python
oparel.lineage.reviews(name: 'str', *, states: 'frozenset[str] | None' = None) -> 'tuple[LineageReviewItem, ...]'
```
```python
oparel.lineage.status(name: 'str') -> 'LineageStatus'
```
```python
oparel.lineage.tables(name: 'str') -> 'tuple[TableLineage, ...]'
```
```python
oparel.lineage.trace(reference: 'str', *, lineages: 'tuple[str, ...]', graphs: 'tuple[str, ...]' = (), direction: 'str' = 'up', max_hops: 'int' = 12, states: 'frozenset[str] | None' = None) -> 'LineageTrace'
```
```python
oparel.lineage.trace_compact(reference: 'str', *, sources: 'tuple[str, ...]' = (), lineages: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), workspace: 'str | None' = None, auto_catalog: 'bool' = True, direction: 'str' = 'up', max_hops: 'int' = 12, states: 'frozenset[str] | None' = None, budget_tokens: 'int | None' = None, cursor: 'str | None' = None) -> 'dict[str, object]'
```
```python
oparel.lineage.trace_runtime(name: 'str', call_id: 'str') -> 'RuntimeLineageTrace'
```
```python
oparel.lineage.upstream(reference: 'str', *, lineages: 'tuple[str, ...]', graphs: 'tuple[str, ...]' = (), max_hops: 'int' = 12, states: 'frozenset[str] | None' = None) -> 'UpstreamTrace'
```
```python
oparel.lineage.upstream_workspace(workspace: 'str', reference: 'str', *, lineages: 'tuple[str, ...]', selection: 'ScopeSelection | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), max_hops: 'int' = 12, states: 'frozenset[str] | None' = None) -> 'UpstreamTrace'
```

#### SDK logical_joins

```python
oparel.logical_joins.find(graph: 'str', *, mode: 'str' = 'confirmed_only', endpoint: 'LogicalEndpoint | None' = None, join_id: 'str | None' = None, limit: 'int' = 20) -> 'tuple[LogicalJoinMatch, ...]'
```
```python
oparel.logical_joins.list(*, graph: 'str | None' = None) -> 'tuple[LogicalJoin, ...]'
```
```python
oparel.logical_joins.load(join_id: 'str') -> 'LogicalJoin'
```
```python
oparel.logical_joins.review(join_id: 'str', *, expected_revision: 'str', decision: 'str', reason: 'str') -> 'LogicalJoin'
```

#### SDK metrics

```python
oparel.metrics.candidates(workspace: 'str', *, system: 'str | None' = None, zone: 'str | None' = None, limit: 'int' = 20) -> 'MetricCandidates'
```
```python
oparel.metrics.check(workspace: 'str') -> 'MetricCheckReport'
```
```python
oparel.metrics.list(workspace: 'str', *, system: 'str | None' = None, zone: 'str | None' = None, concept_key: 'str | None' = None, authority: 'str | None' = None, states: 'frozenset[str] | None' = None) -> 'MetricListing'
```
```python
oparel.metrics.load(workspace: 'str') -> 'ScopedMetricDocument'
```
```python
oparel.metrics.pin(workspace: 'str', *, name: 'str', object_ref: 'str', fields: 'tuple[str, ...]', default_aggregation: 'str', additivity: 'str', system: 'str | None' = None, zone: 'str | None' = None, time_aggregation: 'str | None' = None, time_field: 'str | None' = None, currency_field: 'str | None' = None, weight_field: 'str | None' = None, unit: 'str | None' = None, ratio_hint: 'str | None' = None, sign_convention: 'str | None' = None, authority: 'str' = 'operational', grain: 'str | None' = None, description: 'str' = '', synonyms: 'tuple[str, ...]' = (), caveats: 'tuple[str, ...]' = (), fanout_warnings: 'tuple[str, ...]' = (), concept_key: 'str | None' = None, metric_id: 'str | None' = None, state: 'str' = 'draft', provenance: 'str' = 'human', replace_existing: 'bool' = False, expected_revision: 'str | None' = None) -> 'MetricChange'
```
```python
oparel.metrics.review(workspace: 'str', metric_id: 'str', *, decision: 'str', reason: 'str', expected_revision: 'str') -> 'MetricChange'
```
```python
oparel.metrics.show(workspace: 'str', term: 'str', *, system: 'str | None' = None, zone: 'str | None' = None) -> 'MetricResolution'
```
```python
oparel.metrics.unpin(workspace: 'str', metric_id: 'str', *, expected_revision: 'str | None' = None) -> 'MetricChange'
```

#### SDK model

```python
oparel.model.download(*, name: 'str' = 'qwen3-embedding-0.6b-q4-k-m', target: 'str | Path | None' = None, force: 'bool' = False, progress: 'Callable[[int, int], None] | None' = None) -> 'ModelDownloadResult'
```
```python
oparel.model.status(*, name: 'str | None' = None, model_path: 'str | Path | None' = None) -> 'ModelStatus'
```

#### SDK observe

```python
oparel.observe.add_conservation(graph: 'str', downstream_object_id: 'str', *, upstream_object_id: 'str', upstream_field: 'str', downstream_field: 'str', grain: 'str' = 'total', mode: 'str' = 'exact', tolerance: 'float' = 0.001, validate: 'bool' = True) -> 'dict[str, object]'
```
```python
oparel.observe.coverage(*, graphs: 'Sequence[str]' = (), workspace: 'str | None' = None, systems: 'Sequence[str]' = (), areas: 'Sequence[str]' = (), zones: 'Sequence[str]' = (), compact: 'bool' = False, max_entries: 'int | None' = None, status_filter: 'str | None' = None) -> 'ObserveCoverageResult'
```
```python
oparel.observe.digest(*, graphs: 'Sequence[str]' = (), workspace: 'str | None' = None, systems: 'Sequence[str]' = (), areas: 'Sequence[str]' = (), zones: 'Sequence[str]' = (), as_of: 'str | None' = None, include_notable: 'bool' = False, compact: 'bool' = False, max_entries: 'int | None' = None, status_filter: 'str | None' = None) -> 'ObserveDigestResult'
```
```python
oparel.observe.get_policy(graph: 'str', object_id: 'str', *, include_draft_observe: 'bool' = False) -> 'dict[str, object]'
```
```python
oparel.observe.ignore(*, object_ids: 'Sequence[str]', bucket_date: 'str', reason: 'str', metric: 'str | None' = None) -> 'ObserveIgnoreResult'
```
```python
oparel.observe.list_ignores(*, object_id: 'str | None' = None, bucket_date: 'str | None' = None) -> 'list[IgnoredWindow]'
```
```python
oparel.observe.remove_conservation(graph: 'str', downstream_object_id: 'str', *, upstream_object_id: 'str | None' = None, upstream_field: 'str | None' = None, downstream_field: 'str | None' = None, remove_all: 'bool' = False) -> 'dict[str, object]'
```
```python
oparel.observe.run(*, graphs: 'Sequence[str]' = (), workspace: 'str | None' = None, systems: 'Sequence[str]' = (), areas: 'Sequence[str]' = (), zones: 'Sequence[str]' = (), lookback_days: 'int' = 7, as_of: 'str | None' = None, max_level: 'str | None' = None, force_stage2: 'bool' = False, include_draft_observe: 'bool' = False) -> 'ObserveRunResult'
```
```python
oparel.observe.set_policy(graph: 'str', object_id: 'str', *, level: 'str | None' = None, cadence: 'str | None' = None, time_field: 'str | None' = None, time_encoding: 'str | None' = None, min_cohort_size: 'int | None' = None, validate: 'bool' = True) -> 'dict[str, object]'
```
```python
oparel.observe.set_source_policy(source: 'str', *, default_level: 'str | None' = None, max_level: 'str | None' = None, cadence: 'str | None' = None, min_cohort_size: 'int | None' = None, budget: 'Mapping[str, float | int] | None' = None, clear: 'bool' = False) -> 'dict[str, object]'
```
```python
oparel.observe.unignore(*, object_id: 'str | None' = None, bucket_date: 'str | None' = None, metric: 'str | None' = None, ignore_id: 'int | None' = None) -> 'dict[str, object]'
```

#### SDK provider

```python
oparel.provider.check(name: 'str') -> 'ProviderCheck'
```
```python
oparel.provider.configure(name: 'str', *, adapter: 'str | None' = None, api_key: 'str | None' = None, model: 'str | None' = None, base_url: 'str | None' = None, reasoning_effort: 'str | None' = None, structured_mode: 'str | None' = None, allow_no_api_key: 'bool' = False) -> 'Path'
```
```python
oparel.provider.list() -> 'tuple[str, ...]'
```
```python
oparel.provider.test(name: 'str', *, timeout: 'float' = 120.0) -> 'ProviderTestResult'
```

#### SDK reference_mapping

```python
oparel.reference_mapping.decide(candidate_id: 'str', *, decision: 'str', reason: 'str', expected_revision: 'str') -> 'ReferenceMappingChangeResult'
```
```python
oparel.reference_mapping.find(graph: 'str', *, source: 'str | None' = None, target: 'str | None' = None, mode: 'str' = 'confirmed_then_candidates') -> 'tuple[ReferenceMappingMatch, ...]'
```
```python
oparel.reference_mapping.import_candidate(candidate: 'ReferenceMappingCandidate') -> 'ReferenceMappingChangeResult'
```
```python
oparel.reference_mapping.list(*, graph: 'str | None' = None) -> 'tuple[ReferenceMappingCandidate, ...]'
```
```python
oparel.reference_mapping.load(candidate_id: 'str') -> 'ReferenceMappingCandidate'
```

#### SDK relationship

```python
oparel.relationship.add(graph: 'str', *, source: 'str', target: 'str', reason: 'str', validated: 'bool' = False, origin: 'str' = 'human', provenance: 'dict[str, object] | None' = None) -> 'RelationshipChangeResult'
```
```python
oparel.relationship.check(graph: 'str', *, source: 'str', target: 'str', config: 'str | Path', row_limit: 'int' = 10000) -> 'RelationshipPairProfile'
```
```python
oparel.relationship.confirm(graph: 'str', *, sources: 'tuple[str, ...]', targets: 'tuple[str, ...]', reason: 'str', replaces: 'str | None' = None) -> 'RelationshipChangeResult'
```
```python
oparel.relationship.decide(graph: 'str', edge_id: 'str', *, state: 'str', reason: 'str') -> 'RelationshipChangeResult'
```
```python
oparel.relationship.discover(graph: 'str', *, object_reference: 'str', config: 'str | Path', field: 'str | None' = None, max_pairs: 'int' = 20, row_limit: 'int' = 10000, min_source_coverage: 'float' = 0.85, min_overlap_count: 'int' = 3, min_target_uniqueness: 'float' = 0.9, persist: 'bool' = True, focus: 'str | None' = None, expand_one_hop: 'bool' = False) -> 'RelationshipDiscoveryResult'
```
```python
oparel.relationship.list(graph: 'str') -> 'tuple[GraphEdge, ...]'
```

#### SDK retrieval

```python
oparel.retrieval.configure(settings: oparel.retrieval.settings.RetrievalSettings) -> oparel.retrieval.settings.RetrievalSettings
```
```python
oparel.retrieval.models(*, provider: str = 'local', task: str = 'embedding') -> oparel.retrieval.contracts.ModelCatalog
```
```python
oparel.retrieval.settings() -> oparel.retrieval.settings.RetrievalSettings
```

#### SDK search

```python
oparel.search.graph(name: 'str', query: 'str', *, limit: 'int' = 20, namespace: 'str | None' = None, mode: 'str' = 'lexical', model_path: 'str | Path | None' = None, n_threads: 'int | None' = None, bm25_weight: 'float | None' = None, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False, family_mode: 'str | None' = 'confirmed_only', filters: 'SearchFilters | None' = None, focuses: 'tuple[str, ...]' = (), scope_object_ids: 'tuple[str, ...]' = ()) -> 'SearchResults'
```
```python
oparel.search.workspace(name: 'str', query: 'str', *, selection: 'ScopeSelection | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), focuses: 'tuple[str, ...]' = (), scope_objects: 'tuple[str, ...]' = (), limit: 'int' = 20, mode: 'str' = 'lexical', model_path: 'str | Path | None' = None, n_threads: 'int | None' = None, bm25_weight: 'float | None' = None, annotation_states: 'frozenset[str] | None' = None, validated_only: 'bool' = False, family_mode: 'str | None' = 'confirmed_only', filters: 'SearchFilters | None' = None, exclude_graphs: 'tuple[str, ...]' = (), diversity: 'str' = 'none', max_per_graph: 'int | None' = None, collapse_duplicates: 'bool' = False) -> 'SearchResults'
```

#### SDK semantic

```python
oparel.semantic.adapter(action: 'str', program: 'Path | str', path: 'Path | str', *, approval: 'str | None' = None) -> 'dict[str, object]'
```
```python
oparel.semantic.apply(name: 'str', proposal_id: 'str', *, approval: 'str') -> 'SemanticApplyResult'
```
```python
oparel.semantic.bind(name: 'str', *, graph: 'str | None' = None, unbound: 'bool' = False, target_id: 'str | None' = None, graph_id: 'str | None' = None, keep_unbound: 'bool' = False, clear_override: 'bool' = False, reason: 'str | None' = None, revision: 'str | None' = None) -> 'SemanticImportResult'
```
```python
oparel.semantic.compare(left_name: 'str', right_name: 'str') -> 'SemanticComparison'
```
```python
oparel.semantic.connect(source: 'Path | str', *, name: 'str | None' = None, format_name: 'str | None' = None, graph: 'str | None' = None, workspace: 'str | None' = None, unbound: 'bool' = False) -> 'SemanticImportResult'
```
```python
oparel.semantic.drift(name: 'str') -> 'dict[str, object]'
```
```python
oparel.semantic.edit(name: 'str', target_id: 'str', patch: 'dict[str, object]', *, reason: 'str', revision: 'str | None' = None) -> 'SemanticImportResult'
```
```python
oparel.semantic.export(name: 'str', *, format_name: 'str', output_dir: 'str | Path | None' = None) -> 'SemanticExport'
```
```python
oparel.semantic.formats() -> 'tuple[SemanticFormat, ...]'
```
```python
oparel.semantic.impact(*, graph: 'str', fields: 'Sequence[str]' = (), objects: 'Sequence[str]' = (), from_observe: 'bool' = False, as_of: 'str | None' = None, include_lineage: 'bool' = True) -> 'SemanticImpact'
```
```python
oparel.semantic.import_file(name: 'str', *, source: 'str | Path', graph: 'str | None' = None, format_name: 'str' = 'apache-ossie', replace: 'bool' = False) -> 'SemanticImportResult'
```
```python
oparel.semantic.init_mapping(path: 'Path | str') -> 'dict[str, object]'
```
```python
oparel.semantic.list(*, graph: 'str | None' = None) -> 'tuple[SemanticImportDocument, ...]'
```
```python
oparel.semantic.load(name: 'str') -> 'SemanticImportDocument'
```
```python
oparel.semantic.plan(name: 'str', *, source: 'str | Path | None' = None) -> 'SemanticImportResult'
```
```python
oparel.semantic.policy(name: 'str') -> 'SemanticBridgePolicy'
```
```python
oparel.semantic.propose(name: 'str') -> 'WritebackProposal'
```
```python
oparel.semantic.review(name: 'str', target_id: 'str', *, state: 'str', reviewer: 'str', reason: 'str', revision: 'str | None' = None) -> 'SemanticImportResult'
```
```python
oparel.semantic.run(*, workspace: 'str | None' = None, graph: 'str | None' = None, names: 'Sequence[str]' = (), mode: 'str' = 'observe', policy: 'str | None' = None) -> 'SemanticBridgeRunResult'
```
```python
oparel.semantic.sync(name: 'str | None' = None, *, apply: 'bool' = False, policy: 'str | None' = None, approval: 'str | None' = None, graph: 'str | None' = None, workspace: 'str | None' = None) -> 'SyncResult'
```

#### SDK source

```python
oparel.source.build_graph(name: 'str', graph: 'str', *, database: 'str | None' = None, namespace: 'str | None' = None) -> 'GraphBuildResult'
```
```python
oparel.source.check(name: 'str') -> 'SourceCheck'
```
```python
oparel.source.configure(name: 'str', *, connector: 'str', config_reference: 'str | None' = None, database: 'str | None' = None, namespace: 'str | None' = None, graphs: 'tuple[str, ...]' = (), enrichment_permissions: 'tuple[str, ...]' = (), replace: 'bool' = False) -> 'SourceChangeResult'
```
```python
oparel.source.discover(name: 'str', *, database: 'str | None' = None, namespace: 'str | None' = None) -> 'CatalogResult'
```
```python
oparel.source.enrich(name: 'str', graph: 'str', *, profile_row_limit: 'int' = 10000, sample_limit: 'int' = 10, persist_join_candidates: 'bool' = False) -> 'SourceEnrichmentResult'
```
```python
oparel.source.list() -> 'tuple[str, ...]'
```
```python
oparel.source.load(name: 'str') -> 'SourceProfile'
```
```python
oparel.source.probe(name: 'str', *, database: 'str | None' = None) -> 'ProbeResult'
```
```python
oparel.source.refresh_graph(name: 'str', graph: 'str', *, namespace: 'str | None' = None, annotate_new_provider: 'str | None' = None, annotation_workers: 'int' = 1, annotation_model: 'str | None' = None, annotation_timeout: 'float' = 120.0) -> 'GraphRefreshResult'
```

#### SDK sync

```python
oparel.sync.apply(path: 'str | Path', *, plan_id: 'str | None' = None, allow_unsigned_dev: 'bool' = False, accept_history_gap: 'bool' = False) -> 'ApplyResult'
```
```python
oparel.sync.create_stream(name: 'str', *, graph: 'str', namespaces: 'tuple[str, ...]', annotations: 'bool' = False, technical_descriptions: 'bool' = False) -> 'PublisherStream'
```
```python
oparel.sync.init_publisher() -> 'str'
```
```python
oparel.sync.inspect(path: 'str | Path') -> 'PublicationReport'
```
```python
oparel.sync.plan(path: 'str | Path', *, allow_unsigned_dev: 'bool' = False, accept_history_gap: 'bool' = False) -> 'SyncPlan'
```
```python
oparel.sync.process_inbox(directory: 'str | Path', *, min_age_seconds: 'float' = 0, allow_unsigned_dev: 'bool' = False) -> 'InboxResult'
```
```python
oparel.sync.prune(stream_id: 'str') -> 'PruneResult'
```
```python
oparel.sync.publish(stream: 'str', *, output: 'str | Path', observed_at: 'str | None' = None, completeness: 'str | None' = None, signing_key: 'str | Path | None' = None, unsigned_dev: 'bool' = False) -> 'PublishResult'
```
```python
oparel.sync.recover() -> 'tuple[str, ...]'
```
```python
oparel.sync.revoke_key(publisher_id: 'str', fingerprint: 'str') -> 'TrustedKey'
```
```python
oparel.sync.set_trust_scope(stream_id: 'str', *, namespaces: 'tuple[str, ...]', annotations: 'bool' = False, technical_descriptions: 'bool' = False) -> 'TrustEntry'
```
```python
oparel.sync.status(*, max_age_hours: 'float | None' = None) -> 'tuple[StreamStatus, ...]'
```
```python
oparel.sync.trust(*, publisher_id: 'str', stream_id: 'str', graph_id: 'str', local_graph: 'str', workspace: 'str', system: 'str', namespaces: 'tuple[str, ...]', annotations: 'bool' = False, technical_descriptions: 'bool' = False) -> 'TrustEntry'
```
```python
oparel.sync.trust_key(publisher_id: 'str', *, public_key: 'str', not_after: 'str | None' = None) -> 'TrustedKey'
```
```python
oparel.sync.update_stream(name: 'str', *, namespaces: 'tuple[str, ...]', annotations: 'bool' = False, technical_descriptions: 'bool' = False) -> 'PublisherStream'
```

#### SDK topology

```python
oparel.topology.document(graph: 'str', derived_relations: 'tuple[DerivedRelation, ...]') -> 'LogicalTopologyDocument'
```
```python
oparel.topology.import_document(document: 'LogicalTopologyDocument', *, expected_revision: 'str | None' = None) -> 'LogicalTopologyDocument'
```
```python
oparel.topology.list() -> 'tuple[LogicalTopologyDocument, ...]'
```
```python
oparel.topology.load(graph: 'str') -> 'LogicalTopologyDocument'
```
```python
oparel.topology.review(graph: 'str', relation_id: 'str', *, decision: 'str', reason: 'str', expected_revision: 'str') -> 'LogicalTopologyDocument'
```

#### SDK ui

```python
oparel.ui.serve(graph: 'str | None' = None, *, workspace: 'str | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), lineages: 'tuple[str, ...]' = (), focuses: 'tuple[str, ...]' = (), editable: 'bool' = False, family_mode: 'str | None' = None, port: 'int' = 0, open_browser: 'bool' = True, search_mode: 'str' = 'bm25', model_path: 'Path | None' = None, n_threads: 'int | None' = None, on_ready: 'Callable[[str], None] | None' = None) -> 'int'
```

#### SDK view

```python
oparel.view.graph(name: 'str', *, lineages: 'tuple[str, ...]' = (), editable: 'bool' = False, family_mode: 'str | None' = None, focuses: 'tuple[str, ...]' = ()) -> 'dict[str, object]'
```
```python
oparel.view.workspace(name: 'str', *, lineages: 'tuple[str, ...]' = (), selection: 'ScopeSelection | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), editable: 'bool' = False, family_mode: 'str | None' = None, focuses: 'tuple[str, ...]' = ()) -> 'dict[str, object]'
```

#### SDK workspace

```python
oparel.workspace.add_relationship(name: 'str', *, source: 'str | tuple[str, ...]', target: 'str | tuple[str, ...]', reason: 'str', validated: 'bool' = False) -> 'WorkspaceRelationshipChangeResult'
```
```python
oparel.workspace.create(name: 'str', *, description: 'str | None' = None) -> 'WorkspaceChangeResult'
```
```python
oparel.workspace.decide_relationship(name: 'str', relationship_id: 'str', *, state: 'str', reason: 'str') -> 'WorkspaceRelationshipChangeResult'
```
```python
oparel.workspace.define_area(name: 'str', system: 'str', area: 'str', *, schemas: 'tuple[str, ...]', description: 'str | None' = None) -> 'WorkspaceChangeResult'
```
```python
oparel.workspace.define_system(name: 'str', system: 'str', *, graphs: 'tuple[str, ...]', description: 'str | None' = None) -> 'WorkspaceChangeResult'
```
```python
oparel.workspace.define_zone(name: 'str', system: 'str', zone: 'str', *, objects: 'tuple[str, ...]', description: 'str | None' = None) -> 'WorkspaceChangeResult'
```
```python
oparel.workspace.list() -> 'tuple[str, ...]'
```
```python
oparel.workspace.load(name: 'str') -> 'WorkspaceDocument'
```
```python
oparel.workspace.overview(name: 'str', *, depth: 'str' = 'index', stats: 'bool' = False, systems: 'tuple[str, ...]' = ()) -> 'dict[str, object]'
```
```python
oparel.workspace.relationships(name: 'str') -> 'tuple[WorkspaceRelationship, ...]'
```
```python
oparel.workspace.scope(name: 'str', *, selection: 'ScopeSelection | None' = None, systems: 'tuple[str, ...]' = (), graphs: 'tuple[str, ...]' = (), areas: 'tuple[str, ...]' = (), schemas: 'tuple[str, ...]' = (), zones: 'tuple[str, ...]' = (), focuses: 'tuple[str, ...]' = (), objects: 'tuple[str, ...]' = ()) -> 'ResolvedScope'
```
```python
oparel.workspace.zone(name: 'str', system: 'str', zone: 'str') -> 'ResolvedZone'
```

### Explicit setup helpers

Development setup writes to explicit paths and stays separate from the state-bound client. These helpers share the CLI application paths. They do not install or activate generated adapters.

```python
from oparel.sdk import (
    create_demo, install_agent_skill, scaffold_connector, scaffold_provider,
)

demo = create_demo("retail-dwh", path="./private/retail.sqlite")
connector = scaffold_connector("example", output="./candidates/example-connector")
provider = scaffold_provider("example", output="./candidates/example-provider")
skill = install_agent_skill("codex", target="./agent-project")
```

### Errors and concurrency

Catch the relevant domain Failure class when integrating; preserve its code and handle stale revisions explicitly. A client root is independent of the process working directory. Concurrent reads are supported; coordinate writers targeting the same persisted document. An SDK review call changes the same knowledge that the CLI/browser reads.

[Architecture and extension contracts](architecture.md) · [Contract reference](contracts.md) · [Demo](retail-demo.md) · [Workshop](workshop.md)
