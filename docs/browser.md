# The browser

`oparel ui` opens a local page over the metadata Oparel has stored. It shows how systems, tables and
columns belong together, where data comes from, what is unusual and what nobody has confirmed yet.
Opening it runs no connector, no query and no model. [Browser scope and review](contracts.md#browser-scope-and-review)
describes what a session may see and change, the [CLI reference](cli-reference.md#oparel-ui) its flags.

```bash
oparel ui GRAPH                      # read-only
oparel ui GRAPH --edit               # texts, joins, grain and data flows can be confirmed
oparel ui --workspace NAME --anomaly # several databases, with findings
```

## Views

It has three views and one search field. The map shows the whole scope in two ways and can open one
system in three arrangements:

| View | Address | What it answers |
| --- | --- | --- |
| Map | `#/map` | Which systems exist, how data moves between them, where something is wrong |
| Network | `#/map/network` | Which tables hang together across the whole scope, and which ones stand alone |
| Relations | `#/system/NAME/relations` | How the tables of one system refer to each other |
| Lineage | `#/system/NAME/lineage` | Where the data of one system comes from and where it goes |
| Semantics | `#/system/NAME/semantics` | Which connected semantic layers describe the system, and which tables their terms stand on |
| Layer | `#/layer/NAME` | What one layer and Oparel can learn from each other, and what would be written |
| Table | `#/table/ID` | What one table is, what it is built from and what it feeds |
| Column | `#/table/ID/column/NAME` | How one column or measure is made, from its first source to the last report |
| Details | `#/table/ID/details` | What a table and its columns mean, where they point and what nobody has confirmed yet |
| Origin | `#/table/ID/details/origin` | Where every column of a table comes from, and for which ones nobody knows |
| Review | `#/table/ID/review` | What nobody has confirmed yet, one question at a time; needs `--edit` |
| Alerts | `#/alerts/ID` | What is unusual, how far off it is and which tables it can affect |

Up to 24 tables open directly as readable tables from left to right. Larger scopes start as one card
per system with one box per table; zooming in turns boxes into names, then columns, then
descriptions. A click on a table opens its flow. Systems with a flow between them stand from sources to
destinations; the others share the rest of the window, and each gets room for its tables and its name.

Network shows the same scope as one picture: a dot is a table, a line is a join or a data flow, and every
system is one round field. Where data moves both ways, each half of the line stands for one direction.
Tables that hang together are drawn close to each other, a table with more connections is larger, and
tables without any connection lie small around them. Names appear while zooming in, the busiest tables
first, until the dots unfold into the same cards as on the map. The layout is computed in the page and is
the same on every visit.

Both pictures shade the tables in one of two ways: by their connections (none, joined, in a data flow) or
by their documentation (none, described, confirmed by a person). The legend counts each shade.

A session with `--focus` names the saved focus and how many tables it holds. The map keeps the rest of the
scope as a pale background, search lists the tables of the focus first, and Show all turns this off. A
focus inside one system opens the lineage of that system. A focus whose sources changed fails with
`focus_stale` instead of showing an old selection.

A click on a system opens it when relations, lineage or a semantic layer are recorded for it. Relations shows its
schemas as cards and places related tables next to each other; a line ends in a dot at the table the
key refers to, and lines to the same table share one trunk. Lineage lines the same tables up from left
to right with the steps before and after them; tables without lineage wait in a tray below.
Switching moves the tables from one place to the other instead of drawing a new picture. A system
with several databases can be narrowed to one of them in the breadcrumb, which adds the graph name to
the address. A graph with more than 24 tables and recorded relations opens this way by itself.

### Where data comes from

The page of a table shows every step its data takes, sources on the left and everything built from it
on the right. A picture holds up to six steps. A longer chain ends in "Show N more", and a click adds
the steps that were left out, so nothing is cut without saying so. The panel names the first sources
and what depends on the table.

A press on a line answers why it exists: the job, the operation, the recorded reason and the lines of
code it stands on. A press on a job under "Loaded by" lists the same for every table that job reads.
Oparel stores a hash of each definition, never its code. It rereads the file the definition names and
shows it only while the hash still matches; otherwise it names the file and the lines only.

With `oparel ui --edit` a line can be confirmed or removed there, and Review asks about the lines
nobody has confirmed yet. One recorded step can stand behind several lines. The page names the others,
because one answer counts for all of them. Removing a confirmed line needs a second press.

| Route | Purpose |
| --- | --- |
| `GET /api/lineage/flows` | All data flows of the scope, up to 20,000 |
| `GET /api/lineage/edge?id=ID` | The jobs behind one line with evidence, code lines and state; `also` lists the other lines the same step stands for |
| `POST /api/lineage/decision` | Confirm or reject one recorded step; `edge_exists` in the answer says whether the `edge` on screen survived; needs `--edit` |

On the page of a table a solid line is confirmed and a dashed one is not. A read that is only known to
happen in the same job (`indirect`) is dashed too and named as such, because it does not prove that
rows reach the target. A job that only reads, such as a report, draws no line and is listed in
`reads_only`. The picture connects tables, so it stays the same however many columns are known;
[one column](#where-one-column-comes-from) has a picture of its own. [Corrections by hand](static-lineage.md#correct-lineage-by-hand)
made on the command line show up here: a connection that was taken out draws no line.

References resolve with the same rules as `lineage upstream`, so a script's `F_SLS_01` connects to
the graph table and a truly ambiguous name stays a table outside the database. Such a name is shared
only as far as it can reach, and its label names that scope (`#tmp · etl`). Equal spelling alone never
joins two scopes:

| Reference | Scope |
| --- | --- |
| `@variable` | its definition |
| `#table` | its session: definitions of one document joined by a step dependency or a call |
| `##table`, a bare name, a name several objects carry | its document |
| any other qualified name | shared across documents |

Each entry in the edge detail lists how its names were settled in `resolutions`, with `side`,
`reference`, `basis`, `resolved_to`, `candidates`, `note` and `warning`. `name_only` (no declared
catalog confirms the match) and `ambiguous` (no candidate was chosen) are warnings; a name settled by a
catalog is a plain note; a confirmed match has no entry.

### Where one column comes from

[Column lineage](static-lineage.md#column-lineage) shows in three places, and none of them adds a line to
the picture of the tables:

- **A column on the card.** A press on it keeps the picture and leaves only what this column needs: the
  tables on its way with the columns that count, the formulas, and the measures of a semantic layer at
  the end. The card names the formula, the job and the line of code. The next column is one press away,
  and Esc or the name of the table leads back.
- **Origin in the details.** It shows for every column where it comes from in place of what it means, and
  counts the columns without a recorded origin. An opened row also names what uses the column.
- **A line between two tables.** A press on it lists which columns become which.

A search for the name of a column or a measure opens its path directly, and so does a press on a measure on
the page of its layer.

Black is confirmed and grey or dashed is not, as everywhere. A measure is read from the model itself and
needs no answer. With `oparel ui --edit` a source that an agent suggested can be confirmed or removed in all
three places, and the line between two tables confirms all its columns at once. In the details, Add where
it comes from searches every column of the scope, the likely ones first. Any source can be taken out again,
also one that an analyzer found: on the card the whole formula with all its sources, on a line only the one
that it starts from. These are the same edits as `oparel lineage connect` and
`disconnect`, so they stay when the code is analyzed again. The page reads the same
network as `oparel lineage trace`, and Copy command copies that command for the column in view.

| Route | Purpose |
| --- | --- |
| `GET /api/lineage/columns?table=ID` | Every path through the columns of one table, both ways, with formula, job, code place and state |
| `POST /api/lineage/connect` | State that the column `source` feeds the column `target`; needs `--edit` |
| `POST /api/lineage/column` | Confirm (`validate`) or remove (`reject`) the listed `edges`; needs `--edit` |

### Semantic layers

Semantics puts the described tables in the middle and the [connected layers](contracts.md#connecting-a-layer-and-syncing-changes)
around them. Each layer lists its metrics and glossary entries, and a line leads from a term to its
tables. A line is red when a column under the term is gone or has changed its type. Terms without a
table are grey, and tables in no layer wait in the tray. A layer shows up to 16 terms here.

The page of a layer compares it with the graph, using the file as it is now:

- **Broken**: columns that are gone or changed, and the terms that count on them.
- **Ready**: what `oparel semantic sync --policy auto-safe` would write, with the exact file changes.
- **Waiting for you**: drafts for texts the layer does not have. A draft never leaves Oparel.
- **Known in the layer**: texts written there while Oparel only has a draft or nothing.

`oparel ui --edit` adds the actions. A click on a draft edits it in place; Enter saves the text and
confirms it in one step. Confirm accepts it as it is, and Use this takes over the text of the layer.
Write runs the sync with the built-in `auto-safe` policy: it fills blanks, adds new columns and
replaces nothing. The page sends the fingerprint of the changes it showed, and the server refuses to
write anything else. The result is read back and leaves a receipt.

| Route | Purpose |
| --- | --- |
| `GET /api/semantic/layers` | Layers of the scope with their terms, tables and broken columns |
| `GET /api/semantic/layer?name=NAME` | One layer compared with the graph |
| `POST /api/semantic/sync` | Write the reviewed changes; needs `--edit` |
| `POST /api/annotation/save` | Save a description and confirm it in one step; needs `--edit` |

### Details of a table

The switch below a table turns its lineage into its details, and the choice stays from one table to
the next. The page shows the description, what one row is, and every column with its meaning and the
table it refers to. Black text is confirmed by a person, grey text is not; the number at the top
counts what is still grey.

With `oparel ui --edit` every text is its own editor. Enter saves it and confirms it in one step, and
Confirm accepts a draft as it is. A press on a reference shows how many rows find a match, taken from
earlier [discovery runs](contracts.md#discovery-protocol), and confirms, changes or removes the join. A measured or
declared key is offered as the [grain](contracts.md#grain) of the table.

Review asks for everything grey on the page, one question at a time and in the order of the page: the
description, the grain, then each column with its text and its join. Enter confirms, `N` removes a join or
dismisses a grain, `E` edits a text, the right arrow skips and Esc leads back. A skipped question stays open.

Several people can work on one database. A save that finds a newer revision loads it and is repeated.
When someone else changed the same thing in the meantime, the page shows theirs and keeps the typed
text open.

| Route | Purpose |
| --- | --- |
| `GET /api/relationship/evidence?graph=NAME&id=ID` | Newest measurements of one join, one per recipe its columns were compared with; `transforms` names the kinds of steps in it |
| `POST /api/relationship/save` | Save a join a person drew as confirmed, optionally in place of a suggestion; needs `--edit` |
| `POST /api/relationship/decision` | Confirm or reject a recorded join; for a join between graphs `graph` is null and `expected_state` names the state the page showed; needs `--edit` |
| `POST /api/annotation/grain` | Save what one row is, or dismiss the offer without a `grain`; needs `--edit` |
| `POST /api/annotation/save` | Save a description and confirm it in one step; needs `--edit` |

### Taking a table elsewhere

Below the name of a table, Copy name copies its qualified name in the database. Copy CLI reference copies
what `--object` and `--scope-object` expect in the same scope: `GRAPH:OBJECT_ID` in a workspace,
`OBJECT_ID` for a single graph. The number next to Details counts what nobody has confirmed yet.

### Colour, search and keys

Red marks an active finding or a broken term and is the only colour;
a red ring marks a table that reads from one. Alerts appears only in an `--anomaly` session.
It says so when a database changed since the last check or was never checked.

What a finding affects comes from the data flows and from the tables the check itself recorded.

In a session with `--families` a family stands in the map as one table. Search finds a reviewed family
in every session; opening it switches the page to that view (`POST /api/families/view`), and
"Show each one" on its card switches back to single tables.

The bootstrap holds up to 1,500 data flows. The explorer loads the rest from
`GET /api/lineage/flows` and states how many are loaded when that is not all of them.

Search matches names, columns and descriptions while typing and then asks `/api/search`. With
`"smart": true` that route falls back from words to meaning when words find nothing, the order
`oparel ask --mode auto` uses, if an index is built. Typing never sends a question to a provider: a
smart search leaves remote embeddings and a remote reranker out and names them in `withheld`. The
explorer then offers a row that asks them, which sends `"ask_provider": true`.

Appearance follows the system; the menu switches to light or dark. Keys: `/` or Ctrl/Cmd+K searches,
`0` shows the whole map, `N` switches between systems and network, `R`, `L` and `S` switch between
relations, lineage and semantics, `L` and `D` between the lineage and the details of a table, `R` reviews
a table from its details, `+` and `-` zoom, arrow keys pan, Esc goes back.

### Loading and limits

`GET /api/bootstrap` projects all tables and fields of the scope, reading and validating the stored
documents again for every request. While the page is open, `GET /api/reload` reports whether a file of
the scope changed. Writes go through the same use cases as the CLI and SDK: they carry the revision the
page was built from, and a newer one answers `409`. Every request needs the session token.

The layout and wording modules `model.js`, `layout.js`, `pack.js`, `network.js`, `arrange.js` and
`semantics.js` are pure functions of the server's answers and are tested with Node.js. Only the page of a
semantic layer and the lineage, details and review of a table can change something, and only with `--edit`.
