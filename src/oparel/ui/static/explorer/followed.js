// One column on its way: the card of the column, the tiles it passes and the lines between them.
// The picture of the tables stays as it is; this one takes its place while a column is followed.

import {api, breakable, copyButton, el, icon, svg} from "./dom.js";
import {byTable, codeWords, columnTitle, hasPath, isSure, nodeOfField, readPaths, saysOf, tableOf, usesOf} from "./columns.js";
import {shortType} from "./map.js";
import {applyFlows, columnName, listed, plural, tableAt, textOf} from "./model.js";

/** The paths of the columns, by table. Both sides of a table read them, and they arrive a moment after it. */
export class ColumnPaths {
  constructor() { this.held = new Map(); }

  /** After every answer about lineage, also one about whole tables: it covers their columns. */
  clear() { this.held.clear(); }
  has(id) { return this.held.has(id); }
  now(id) { const held = this.held.get(id); return held && !(held instanceof Promise) ? held : null; }

  /** `null` where nothing can be known about columns. */
  async read(object) {
    if (object.members || object.external || !object.objectId) return null;
    const held = this.held.get(object.id) || api(`/api/lineage/columns?table=${encodeURIComponent(tableOf(object))}`).then(readPaths).catch(() => null);
    this.held.set(object.id, held);
    const paths = await held;
    if (this.held.get(object.id) === held) this.held.set(object.id, paths);
    return paths;
  }

  /** The answer of a person to where a column comes from. */
  decide(model, object, says, decision) { return this.change(model, object, "/api/lineage/column", {edges: says.edges.map(edge => edge.id), decision}); }

  /** A source that a person adds. */
  connect(model, object, column, from) { return this.change(model, object, "/api/lineage/connect", {source: nodeOfField(from.table, from.field), target: nodeOfField(object, column)}); }

  /** What is said about columns can change the lines between tables too. */
  async change(model, object, route, body) {
    const paths = await api(route, {table: tableOf(object), ...body}).then(readPaths);
    this.held.clear();
    this.held.set(object.id, paths);
    applyFlows(model, await api("/api/lineage/flows"));
  }
}

/**
 * What a person can answer to where a column comes from. What the model itself says needs none, a
 * value without a source has nothing to take out, and what an analyzer found can only be taken out. Remove takes a second press.
 */
function answers(says, answer) {
  if (!answer || !says.sources.length || says.edges.some(edge => edge.state === "observed")) return null;
  const many = new Set(says.sources).size;
  const remove = el("button", {class: "small-button is-quiet", type: "button", text: "Remove", onclick: () => {
    if (!remove.dataset.sure) { remove.dataset.sure = "1"; remove.textContent = many > 1 ? `Remove ${many} sources` : "Remove this source"; return; }
    answer("reject", remove);
  }});
  return [says.byHand && !says.edges.every(isSure) ? el("button", {class: "small-button", type: "button", onclick: event => answer("validate", event.currentTarget), text: "Confirm"}) : null, remove];
}

/** The last part of the name of a job; a person who connected two columns is no job. */
const jobWords = job => (job === "by hand" ? "Connected by hand" : job?.split(".").at(-1));

const SHORTENED = "This table has too many paths to show them all, so distant steps are missing. The command of a column traces all of it.";

/** In the place of the sources of a value that is made without any. */
const NO_COLUMN = "Not from a column";

const WAYS = {copy: "Taken over unchanged", expression: "Computed"};

/** How a value is made and who says so: a formula or a few words, then the job and the line of its code. */
export function madeBlock(says, {answer = null} = {}) {
  const {rule, how, job, code} = says;
  const sure = says.edges.every(isSure);
  const by = [codeWords(code), jobWords(job)].filter(Boolean).join(" · ");
  const possible = answers(says, answer);
  return el("div", {class: "made"},
    rule ? el("code", {class: "made-rule", text: rule}) : el("p", {class: "made-way", text: says.sources.length ? WAYS[how] || "How the value is made is not recorded" : NO_COLUMN}),
    by ? el("p", {class: "made-by", title: [code, job].filter(Boolean).join("\n")}, breakable(by)) : null,
    sure && !possible ? null : el("div", {class: "made-answer"}, sure ? null : el("span", {text: "Not confirmed"}), possible));
}

/** Why a path ends here although there is more: the code names a table that exists several times. */
function unclearNote(paths, id) {
  const names = paths.unclear.get(id);
  return names ? el("p", {class: "quiet", text: `${listed(names.map(name => `“${name}”`))} ${names.length > 1 ? "fit" : "fits"} several tables, so it is not clear where this column comes from.`}) : null;
}

/** "quantity, unit_price in invoice_lines", with every column as a way to its own path. */
function columnWords(model, paths, nodes, onColumn) {
  return byTable(paths, nodes).flatMap(({table, name, own, nodes: columns}, at) => {
    const object = tableAt(model, table);
    const names = columns.flatMap((node, index) => [index ? ", " : null, object && !object.external
      ? el("button", {class: "text-link", type: "button", onclick: () => onColumn(object.id, node.column || ""), text: columnTitle(node)}) : columnTitle(node)]);
    return [at ? ", " : null, ...names, own ? null : el("span", {text: ` in ${object?.name || name}`})];
  }).filter(Boolean);
}

/** Where a column comes from, as short as the text about what it means. One press follows it through the tables. */
export function originCell(model, paths, id, onFollow, onAdd = null) {
  const says = saysOf(paths, id);
  if (!says.length && onAdd) return el("button", {class: "says is-empty", type: "button", "aria-haspopup": "dialog", onclick: event => onAdd(event.currentTarget), text: "Add where it comes from"});
  if (!says.length) return el("p", {class: "says is-empty", text: paths.open.has(id) ? "Not recorded for this column" : "Not recorded"});
  const follow = hasPath(paths, id);
  return el(follow ? "button" : "div", {class: "origin", type: follow ? "button" : null, title: follow ? "Follow this column" : null, onclick: follow ? onFollow : null}, says.map(item => {
    const words = byTable(paths, item.sources).map(({table, name, own, nodes}) => `${nodes.map(columnTitle).join(", ")}${own ? "" : ` in ${tableAt(model, table)?.name || name}`}`).join(", ");
    return el("span", {class: `origin-says${item.edges.every(isSure) ? "" : " is-draft"}`}, el("span", {text: words || NO_COLUMN}), item.rule ? el("code", {text: item.rule}) : null);
  }));
}

/** The line of code behind the origin of a column. The file of a whole model would say nothing. */
export function originPlace(paths, id) {
  if (paths.nodes.get(id)?.kind === "measure") return el("span", {class: "details-type", text: "measure"});
  const code = [...new Set(saysOf(paths, id).map(item => item.code).filter(item => item && codeWords(item).includes(", line")))];
  return code.length ? el("span", {class: "details-type", title: code.join("\n"), text: codeWords(code[0]).replace(/, lines? /, ":").replace(" to ", "–")}) : null;
}

/** The lines about a column that opened on the page of its table. `said` when its row names the sources already. */
export function originLines({model, paths, id, said, onColumn, onFollow, onAdd, answer, line}) {
  const says = saysOf(paths, id);
  const {next, measures} = usesOf(paths, id);
  const made = item => el("div", {class: "origin-made"},
    said ? null : [el("p", {}, item.sources.length ? columnWords(model, paths, item.sources, onColumn) : NO_COLUMN), item.rule ? el("code", {text: item.rule}) : null],
    el("p", {class: "quiet", title: [item.code, item.job].filter(Boolean).join("\n"), text: [item.rule ? "" : WAYS[item.how] || "", codeWords(item.code), jobWords(item.job), item.edges.every(isSure) ? "" : "not confirmed"].filter(Boolean).join(" · ")}),
    answer ? el("div", {class: "origin-answer"}, answers(item, (decision, button) => answer(item, decision, button))) : null);
  return [
    line(said && says.length ? "Made in" : "Made from", says.map(made), unclearNote(paths, id), onAdd ? el("button", {class: "text-link", type: "button", "aria-haspopup": "dialog", onclick: event => onAdd(event.currentTarget), text: says.length ? "Add a source" : "Choose a column"}) : null),
    line("Used by", next.length ? el("p", {}, columnWords(model, paths, next, onColumn)) : null),
    line("Measures", measures.length ? el("p", {}, measures.flatMap((node, at) => [at ? ", " : null, el("button", {class: "text-link", type: "button", onclick: () => onColumn(tableAt(model, node.table)?.id, node.column), text: columnTitle(node)})]).filter(Boolean)) : null),
    line("Whole path", !hasPath(paths, id) ? null : el("button", {class: "text-link", type: "button", onclick: onFollow, text: "Show in the lineage"}), paths.truncated ? el("p", {class: "quiet", text: SHORTENED}) : null),
  ].flat();
}

/** Which columns of one table become which columns of another, read like the picture from left to right. */
export function mappingList(rows, {onColumn, target}) {
  return el("div", {class: "mapping"}, rows.map(row => el("button", {class: `mapping-row${row.edges.every(isSure) ? "" : " is-draft"}`, type: "button", title: "Follow this column", onclick: () => onColumn(target, row.target.column)},
    el("span", {}, row.sources.map(columnTitle).join(", "), row.others ? el("em", {text: ` and ${plural(row.others, "column")} of other tables`}) : null),
    icon("right", 12), el("span", {text: columnTitle(row.target)}), row.rule ? el("code", {text: row.rule}) : null)));
}

/** The card while one column is followed: what makes it, what it means, and the other columns to go on with. */
export function columnCard({model, object, paths, node, onColumn, answer}) {
  const at = paths.nodes.get(node);
  const field = object.fields.find(item => nodeOfField(object, item) === node);
  const measure = at.kind === "measure";
  const says = saysOf(paths, node);
  const {text, draft} = textOf(field?.annotation);
  const readers = paths.readers[node] || [];
  const others = object.fields.filter(item => item !== field);
  const back = () => onColumn(object.id, "");
  return el("article", {class: "flow-card is-column", "aria-label": `${columnTitle(at)} in ${object.label}`},
    el("header", {},
      el("p", {class: "eyebrow"}, `${measure ? "Measure" : "Column"} in `, el("button", {class: "text-link", type: "button", onclick: back, text: object.name})),
      el("h2", {"data-port": true}, breakable(columnTitle(at))),
      el("button", {class: "round card-close", type: "button", "aria-label": "Back to the whole table", title: "Back to the whole table", onclick: back}, icon("close", 14)),
      el("div", {class: "copies"}, copyButton("Copy name", at.reference), copyButton("Copy command", `oparel lineage trace "${at.reference}"`))),
    el("div", {class: "flow-card-body", "data-scroll": true, tabindex: 0},
      says.length ? el("section", {class: "made-list"}, says.map(item => madeBlock(item, {answer: model.editable ? (decision, button) => answer(item, decision, button) : null})))
        : unclearNote(paths, node) ? null : el("p", {class: "quiet", text: paths.open.has(node) ? "Which column it comes from is not recorded." : paths.truncated ? "No source is shown here." : "The recorded path starts here."}),
      unclearNote(paths, node),
      paths.truncated ? el("p", {class: "quiet", text: SHORTENED}) : null,
      text ? el("p", {class: `description${draft ? " is-draft" : ""}`, text}) : null,
      readers.length ? el("p", {class: "quiet", text: `${readers.map(name => name.split(".").at(-1)).join(", ")} ${readers.length === 1 ? "reads" : "read"} this table without saying which columns.`}) : null,
      others.length ? el("section", {class: "other-columns"}, el("h3", {text: `${plural(others.length, "other column")}`}), el("div", {class: "fields"}, others.map(item => {
        const known = hasPath(paths, nodeOfField(object, item));
        return el(known ? "button" : "div", {class: "field", type: known ? "button" : null, onclick: known ? () => onColumn(object.id, item.label) : null},
          el("span", {class: `field-name${known ? "" : " is-draft"}`}, breakable(columnName(item))), el("span", {class: "field-type", text: shortType(item.data_type)}));
      }))) : null));
}

/** A table on the way, with only the columns that matter here, or a measure at the end of it. */
export function pathTile({model, paths, tile, onColumn}) {
  const object = tableAt(model, tile.table);
  const name = object?.name || paths.nodes.get(tile.rows[0].id).table_name;
  const open = row => (object && !object.external ? () => onColumn(object.id, paths.nodes.get(row.id).column || "") : null);
  if (tile.measure) {
    const [row] = tile.rows;
    return el("button", {class: "flow-tile is-path is-measure", type: "button", "data-id": tile.key, onclick: open(row), title: row.rule || null},
      el("strong", {text: row.title}), el("span", {text: `Measure in ${name}`}), row.rule ? el("code", {class: "path-rule", text: row.rule}) : null);
  }
  const place = object ? [object.engine, object.namespace && !["model", "main"].includes(object.namespace) ? object.namespace : ""].filter(Boolean).join(" · ") : "";
  return el("div", {class: `flow-tile is-path${!object || object.external ? " is-external" : ""}`, "data-id": tile.key},
    el("strong", {text: name, title: object?.label || name}), el("span", {text: place || "Not in a graph"}),
    tile.rows.map(row => el(open(row) ? "button" : "div", {class: "path-row", type: open(row) ? "button" : null, onclick: open(row), title: row.rule || row.title},
      el("b", {text: row.title}), row.rule ? el("code", {class: "path-rule", text: row.rule}) : row.open ? el("span", {class: "path-rule", text: "source not recorded"}) : null)));
}

/** One line from column to column. Two jobs that say the same share it, and one of them being sure is enough. */
export function pathLines(plan, {onTip, onPress}) {
  const found = new Map();
  for (const {edge, source, target} of plan.links) {
    const key = `${edge.source}\u0001${edge.target}`;
    if (!found.has(key)) found.set(key, {source, target, from: edge.source, to: edge.target, edges: []});
    found.get(key).edges.push(edge);
  }
  return svg("svg", {class: "flow-lines", width: 1, height: 1, "aria-hidden": "true"}, [...found.values()].map(line => {
    const from = plan.boxes.get(line.source);
    const to = plan.boxes.get(line.target);
    const [x0, y0, x1, y1] = [from.x + from.w, plan.portOf.get(line.from), to.x, plan.portOf.get(line.to)];
    const bend = Math.max(34, (x1 - x0) * 0.5);
    const d = `M${x0} ${y0}C${x0 + bend} ${y0} ${x1 - bend - 6} ${y1} ${x1 - 7} ${y1}`;
    const node = svg("g", {class: `flow-line${line.edges.some(isSure) ? "" : " is-draft"}`}, svg("path", {d}), svg("path", {class: "head", d: `M${x1} ${y1}l-7 -4v8z`}), svg("path", {class: "hit", d}));
    node.addEventListener("pointermove", event => onTip(event, line));
    node.addEventListener("pointerleave", () => onTip(null, line));
    node.addEventListener("click", event => onPress(event, line));
    return node;
  }));
}
