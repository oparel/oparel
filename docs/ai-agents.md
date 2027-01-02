# Oparel for AI Agents & MCP

Oparel gives coding and analytics agents persistent, evidence-backed context over large data estates
through three identical interfaces: **CLI**, **Python SDK**, and the **MCP server (`oparel mcp serve`)**.

All three call the same underlying use cases and return the same compact JSON payloads and structured
error codes.

---

## 1. Quick Agent Setup (CLI + Built-in Skill)

Oparel ships with a built-in discovery skill (`oparel-discovery`) that teaches coding agents how to
explore schemas, resolve joins, trace lineage, and propose draft annotations safely.

Configure your agent environment with one command:

```bash
oparel agent setup codex
```

Run `oparel agent --help` to see all supported targets and options. Once configured, an agent can work
directly through the CLI:

```bash
oparel status
oparel ask "Where does net revenue come from?"
oparel explore warehouse.fact_sales
oparel lineage upstream reports.sales_overview.net_revenue --format json
oparel context warehouse "net revenue by country"
```

---

## 2. Oparel MCP Server (`oparel mcp serve`)

`oparel mcp serve` exposes the Oparel SDK as a coarse-grained, token-budgeted Model Context Protocol
(MCP) server.

### Architectural Boundary: `oparel-meta` vs. Execution

Oparel is strictly the **metadata, semantic, retrieval, grounding, and lineage authority** — never a
business-data query engine:

- **`oparel-meta` (`oparel mcp serve`)**: Serves catalog overviews, paginated graph inspection,
  lexical/BM25/hybrid search, budgeted context packets, exact table/column grounding, lineage tracing,
  scoped metrics, and read-only observation digests.
- **Separate execution server**: Any SQL, DuckDB, Python, or DAX query execution stays in its own
  independently governed server or harness.

### Installation & Startup

Install the optional MCP extra:

```bash
pip install "oparel[mcp]"
```

Start the server with an **explicit** state root (no implicit working-directory fallback):

```bash
# Default read-only metadata profile over stdio
oparel mcp serve --state-root /path/to/.oparel --workspace analytics

# Streamable HTTP on loopback
oparel mcp serve --state-root /path/to/.oparel \
  --transport streamable-http --host 127.0.0.1 --port 8770

# Opt-in draft-annotation profile (never overwrites human-validated annotations)
oparel mcp serve --state-root /path/to/.oparel --profile meta-write
```

You can also set `OPAREL_STATE_ROOT=/path/to/.oparel`.

---

## 3. MCP Tool Surface (13 Tools)

| Tool | Profile | Purpose |
| --- | --- | --- |
| `oparel_catalog_overview` | `meta`, `meta-write` | Compact counts and summaries of workspaces, graphs, focuses, and lineages. |
| `oparel_graph_inspect` | `meta`, `meta-write` | `mode="header"`, paginated `mode="objects"` (`offset`, `limit`, `namespace`), or `mode="slice"` (`object_ids`). |
| `oparel_search` | `meta`, `meta-write` | Unified search (`lexical` \| `bm25` \| `hybrid`) over a graph or workspace (`exclude_graphs`, `diversity`, `max_per_graph`, `collapse_duplicates`). |
| `oparel_context` | `meta`, `meta-write` | Budgeted semantic context packet (`max_objects`, `max_characters`). |
| `oparel_context_bootstrap` | `meta`, `meta-write` | Adaptive context bootstrap (`full`, `lineage_focus`, `workspace_scope`, or `retrieval`) under `budget_tokens`, with explicit completeness and `next_actions`. |
| `oparel_grounding` | `meta`, `meta-write` | Exact schema, key, and annotation grounding for concrete `object_ids` or an analytical question. |
| `oparel_lineage_trace` | `meta`, `meta-write` | Trace one `reference` (`direction`: `up` \| `down` \| `both`), a batch of `references`, or `mode="tables"`. Sources resolve automatically when omitted. |
| `oparel_focus` | `meta`, `meta-write` | `action="list"` or `action="show"` for curated report/cube focus scopes. |
| `oparel_metrics` | `meta`, `meta-write` | Read-only scoped metrics (`list`, `show`, `check`, `candidates`), optionally narrowed by `system` and `zone`. |
| `oparel_observe` | `meta`, `meta-write` | Read-only aggregate observation state (`digest` or `coverage`); never queries live databases. Defaults to `compact=True`. |
| `oparel_semantic_inspect` | `meta`, `meta-write` | Read-only inspection of imported semantic models (`formats`, `list`, `show`, `drift`, `policy`). |
| `oparel_semantic_impact` | `meta`, `meta-write` | Identify imported fields and metrics affected by schema changes or observe findings, widened through lineage (`affected`, `unknown`, `not_affected`). |
| `oparel_annotate_draft` | `meta-write` only | Apply draft annotation proposals with provenance; refuses to overwrite `validated` or human-reviewed entries. |

### Token Budgets, Cursors & Error Handling

- **CLI parity:** Compact MCP responses wrap the exact same compact JSON returned by `--format json` on
  the CLI (`{"status": "ok", ...}`), serialized on one line.
- **Explicit budgets:** Compact reads default to `budget_tokens=4000` (clamped to `16000`). When
  `truncated_reason` is `"budget"`, pass `next.cursor` back as `cursor` to page through the remainder.
  Pass `view="full"` for complete unbudgeted records.
- **Structured errors:** Failures never leak raw tracebacks; they return structured JSON with
  `status: "error"`, `code`, `message`, `hint`, `retryable`, and optional `details` (such as `candidates`
  or a corrected `suggestion`).
- **Policy hook seam:** Every MCP tool invocation passes through `oparel.mcp.policy.PolicyHook`
  (`before_tool_call` / `after_tool_call`) so enterprise gateways can enforce workspace allowlists,
  redaction, and audit logging without modifying tool handlers.

---

## 4. Client Configurations

### Claude Code / Claude Desktop (`mcpServers`)

```json
{
  "mcpServers": {
    "oparel-meta": {
      "command": "oparel",
      "args": [
        "mcp",
        "serve",
        "--state-root",
        "/path/to/.oparel",
        "--profile",
        "meta"
      ]
    }
  }
}
```

### Codex (`~/.codex/config.toml`)

```toml
[mcp_servers.oparel-meta]
command = "oparel"
args = ["mcp", "serve", "--state-root", "/path/to/.oparel", "--workspace", "analytics"]
```

### Cursor (`.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "oparel-meta": {
      "command": "oparel",
      "args": ["mcp", "serve", "--state-root", "/path/to/.oparel"]
    }
  }
}
```

### DeepSeek Harness (`cordis.oparel.patch.yml`)

```yaml
plugins:
  "@deepseek-ai/dsh-mcp-client":
    servers:
      oparel-meta:
        transport: stdio
        command: /path/to/.venv/bin/oparel
        args:
          - mcp
          - serve
          - --state-root
          - /path/to/.oparel
          - --workspace
          - analytics
```

Back to: [User Guide](guide.md) · [Project README](../README.md)
