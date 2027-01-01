// The path of one column: which columns of which tables make it, and what is made of it.
// Pure functions only, like the model: the views draw what comes out of here.

import {FLOW} from "./layout.js";
import {columnName, rankNodes, tableAt} from "./model.js";

/** Tiles are a little wider than in the picture of the tables, because they hold columns and rules. */
export const PATH = {tileW: 264, head: 58, row: 26, rule: 18, end: 10, gapX: 84, gapY: 14, chars: 33};

/** The node of a graph column as the server calls it. */
export const nodeOfField = (object, field) => `graph:${object.graph}:${field.id?.startsWith(`${object.graph}::`) ? field.id.slice(object.graph.length + 2) : field.id}`;
export const tableOf = object => `${object.graph}::${object.objectId}`;

/** One answer of the server, indexed. It holds every path of one table. */
export function readPaths(answer) {
  const nodes = new Map(Object.entries(answer.nodes || {}).map(([id, node]) => [id, {id, ...node}]));
  const into = new Map();
  const out = new Map();
  /** Columns whose table is known to be filled, while nothing says from which column. */
  const open = new Map();
  for (const edge of answer.edges || []) {
    // A whole table that merely may hold the source says nothing about this column.
    if (edge.whole) { open.set(edge.target, [...(open.get(edge.target) || []), edge]); continue; }
    if (!into.has(edge.target)) into.set(edge.target, []);
    into.get(edge.target).push(edge);
    if (!out.has(edge.source)) out.set(edge.source, []);
    out.get(edge.source).push(edge);
  }
  /** Names on the way up that fit several tables. No path leads past them. */
  const unclear = new Map();
  for (const [id, names] of Object.entries(answer.widened || {})) {
    if (!open.has(id)) open.set(id, []);
    if (names.length) unclear.set(id, names);
  }
  /** What fills a column without reading any column, as a time stamp does. It is an answer and no line. */
  const alone = new Map();
  for (const edge of answer.sourceless || []) alone.set(edge.target, [...(alone.get(edge.target) || []), edge]);
  return {table: answer.table, nodes, into, out, open, unclear, alone, readers: answer.readers || {}, truncated: Boolean(answer.truncated)};
}

const MARK = /^\[measure\]\s*/i;

/** The node of a column by its label in the graph or by its name in the lineage; `null` without a path. A mark asks for the measure. */
export function columnAt(paths, object, name) {
  const wanted = name.toLowerCase();
  const field = object.fields.find(item => item.label.toLowerCase() === wanted) || object.fields.find(item => columnName(item).toLowerCase() === wanted);
  const id = field ? nodeOfField(object, field) : null;
  if (id && paths.nodes.has(id)) return id;
  const own = [...paths.nodes.values()].filter(node => node.table === paths.table && node.column);
  return (own.find(node => node.column.toLowerCase() === wanted) || (MARK.test(name) ? own.find(node => node.kind === "measure" && columnTitle(node).toLowerCase() === wanted.replace(MARK, "")) : null))?.id || null;
}

/** Whether something says where a column comes from, be it that no column feeds it. */
export const isExplained = (paths, id) => paths.into.has(id) || paths.alone.has(id);

export const hasPath = (paths, id) => Boolean(id && (paths.into.has(id) || paths.out.has(id)));

/** Everything upstream and downstream of one column. */
export function followColumn(paths, start) {
  const walk = (index, end) => {
    const seen = new Set();
    const used = new Set();
    const queue = [start];
    while (queue.length) for (const edge of index.get(queue.shift()) || []) {
      used.add(edge);
      if (edge[end] !== start && !seen.has(edge[end])) { seen.add(edge[end]); queue.push(edge[end]); }
    }
    return {ids: seen, edges: used};
  };
  const up = walk(paths.into, "source");
  const down = walk(paths.out, "target");
  return {start, up: up.ids, down: new Set([...down.ids].filter(id => !up.ids.has(id))), edges: [...new Set([...up.edges, ...down.edges])]};
}

/** Where a column comes from, one entry for each job or person that says so. Without sources no column feeds it. */
export function saysOf(paths, id) {
  const groups = new Map();
  for (const edge of [...(paths.into.get(id) || []), ...(paths.alone.get(id) || [])]) {
    const key = [edge.job, edge.how, edge.rule, edge.code, edge.state, edge.by_hand].join("\u0001");
    if (!groups.has(key)) groups.set(key, {how: edge.how, rule: edge.rule, job: edge.job, code: edge.code, state: edge.state, byHand: edge.by_hand, edges: [], sources: []});
    groups.get(key).edges.push(edge);
    if (edge.source !== id) groups.get(key).sources.push(paths.nodes.get(edge.source));
  }
  return [...groups.values()];
}

/** Only these edges of a statement, so that an answer to one line leaves the other sources of the column alone. */
export function partOf(paths, says, wanted) {
  const edges = says.edges.filter(wanted);
  return {...says, edges, sources: edges.map(edge => paths.nodes.get(edge.source))};
}

/** The formula of a column when all its sources share one. */
export function ruleOf(paths, id) {
  const rules = [...new Set((paths.into.get(id) || []).map(edge => edge.rule))];
  return rules.length === 1 ? rules[0] || "" : "";
}

/** A connection counts as sure when a person confirmed it or when it is read from the model itself. */
export const isSure = edge => ["validated", "observed"].includes(edge.state);

/** "load.sql:12-18" as words; the title has the whole path. */
export function codeWords(code) {
  if (!code) return "";
  const [path, pointer] = code.split("#");
  const [, file, from, to] = /^(.*?)(?::(\d+)(?:-(\d+))?)?$/.exec(path);
  const name = file.split(/[/\\:]/).at(-1);
  return pointer || !from ? name : `${name}, ${to ? `lines ${from} to ${to}` : `line ${from}`}`;
}

export const columnTitle = node => (node.column ? node.column.replace(MARK, "") : "whole table");

/** How one table gets the columns of another: the rows of the sheet behind a line, in the order of its columns. */
export function mappingBetween(paths, model, source, target) {
  const at = node => tableAt(model, node.table)?.id || node.table;
  const rows = [];
  for (const id of paths.into.keys()) {
    if (at(paths.nodes.get(id)) !== target) continue;
    for (const says of saysOf(paths, id)) {
      const part = partOf(paths, says, edge => edge.source !== id && at(paths.nodes.get(edge.source)) === source);
      if (part.edges.length) rows.push({...part, id, target: paths.nodes.get(id), others: says.sources.length - part.sources.length});
    }
  }
  const place = new Map((model.objects.get(target)?.fields || []).map((field, index) => [columnName(field).toLowerCase(), index]));
  const order = row => place.get(columnTitle(row.target).toLowerCase()) ?? place.size;
  return rows.sort((a, b) => order(a) - order(b));
}

/**
 * One tile per table, with a row for each column on the path. A measure is a tile of its own: it
 * is an end of the path that people know by its name, not one more column of its table.
 * `port` is where the column stands on the card, measured from its top.
 */
export function layoutPath(paths, path, {id, cardHeight = 420, port = 60} = {}) {
  const {start} = path;
  const keyOf = (node, side) => (node === start ? id : paths.nodes.get(node).kind === "measure" ? `${side}|${node}` : `${side}|${paths.nodes.get(node).table}`);
  const tiles = new Map();
  const at = new Map([[start, id]]);
  for (const [side, ids] of [[-1, path.up], [1, path.down]]) for (const node of ids) {
    const key = keyOf(node, side);
    at.set(node, key);
    if (!tiles.has(key)) tiles.set(key, {key, side, measure: paths.nodes.get(node).kind === "measure", table: paths.nodes.get(node).table, rows: []});
    tiles.get(key).rows.push({id: node, title: columnTitle(paths.nodes.get(node)), rule: ruleOf(paths, node), open: paths.open.has(node) && !isExplained(paths, node)});
  }
  const links = path.edges.map(edge => ({edge, source: at.get(edge.source), target: at.get(edge.target)})).filter(link => link.source !== link.target);
  const boxes = new Map([[id, {key: id, kind: "card", x: -FLOW.card / 2, y: -port, w: FLOW.card, h: cardHeight}]]);
  const heads = [];
  const portOf = new Map([[start, 0]]);
  for (const side of [-1, 1]) {
    const keys = [...tiles.values()].filter(tile => tile.side === side).map(tile => tile.key);
    const rank = rankNodes([id, ...keys], links.map(link => (side < 0 ? [link.target, link.source] : [link.source, link.target])).filter(link => link[1] !== id));
    const steps = [];
    for (const key of keys) (steps[Math.max(1, rank.get(key)) - 1] ||= []).push(key);
    steps.forEach((members, step) => {
      const weight = key => { const near = links.flatMap(link => (link.source === key && portOf.has(link.edge.target) ? [portOf.get(link.edge.target)] : link.target === key && portOf.has(link.edge.source) ? [portOf.get(link.edge.source)] : [])); return near.length ? near.reduce((sum, y) => sum + y, 0) / near.length : 0; };
      const placed = members.map(key => tiles.get(key));
      for (const tile of placed) {
        // Rows stand in the order of the columns they lead to, so that lines do not cross.
        const near = row => { const ys = path.edges.flatMap(edge => (edge.source === row.id && portOf.has(edge.target) ? [portOf.get(edge.target)] : edge.target === row.id && portOf.has(edge.source) ? [portOf.get(edge.source)] : [])); return ys.length ? Math.min(...ys) : 0; };
        tile.rows.sort((a, b) => near(a) - near(b) || a.title.localeCompare(b.title));
        tile.h = tile.measure ? PATH.head + (tile.rows[0].rule ? PATH.rule * linesOf(tile.rows[0].rule) + 6 : 0)
          : PATH.head + PATH.end + tile.rows.reduce((sum, row) => sum + PATH.row + (row.rule || row.open ? PATH.rule : 0), 0);
        tile.weight = weight(tile.key);
      }
      placed.sort((a, b) => a.weight - b.weight || a.key.localeCompare(b.key));
      const tall = placed.reduce((sum, tile) => sum + tile.h + PATH.gapY, -PATH.gapY);
      const x = side < 0 ? -FLOW.card / 2 - (step + 1) * (PATH.gapX + PATH.tileW) : FLOW.card / 2 + PATH.gapX + step * (PATH.gapX + PATH.tileW);
      let y = placed.length === 1 && placed[0].rows.length === 1 ? placed[0].weight - (placed[0].measure ? placed[0].h / 2 : PATH.head + PATH.row / 2) : placed.reduce((sum, tile) => sum + tile.weight, 0) / placed.length - tall / 2;
      heads.push({key: `${side}:${step}`, x, y, side, at: step});
      for (const tile of placed) {
        boxes.set(tile.key, {...tile, kind: "tile", x, y, w: PATH.tileW});
        let row = y + PATH.head;
        for (const item of tile.rows) {
          portOf.set(item.id, tile.measure ? y + tile.h / 2 : row + PATH.row / 2);
          row += PATH.row + (item.rule || item.open ? PATH.rule : 0);
        }
        y += tile.h + PATH.gapY;
      }
    });
  }
  const all = [...boxes.values()];
  const left = Math.min(...all.map(box => box.x));
  const top = Math.min(...all.map(box => box.y), ...heads.map(head => head.y - 32));
  return {boxes, heads, portOf, links, bounds: {x: left, y: top, w: Math.max(...all.map(box => box.x + box.w)) - left, h: Math.max(...all.map(box => box.y + box.h)) - top}};
}

/** A long formula gets a second and a third line on the tile of its measure. It breaks as the browser breaks it. */
export function linesOf(rule) {
  let lines = 1;
  let used = 0;
  for (const word of rule.split(/\s+/)) {
    const next = used ? used + 1 + word.length : word.length;
    if (next <= PATH.chars) { used = next; continue; }
    if (used) lines += 1;
    lines += Math.ceil(word.length / PATH.chars) - 1;
    used = word.length % PATH.chars || PATH.chars;
  }
  return Math.min(3, lines);
}

/** Columns by the table they stand in: "quantity, unit_price in invoice_lines". */
export function byTable(paths, nodes) {
  const groups = new Map();
  for (const node of nodes) {
    if (!groups.has(node.table)) groups.set(node.table, {table: node.table, name: node.table_name, own: node.table === paths.table, nodes: []});
    if (!groups.get(node.table).nodes.includes(node)) groups.get(node.table).nodes.push(node);
  }
  return [...groups.values()];
}

/** What is made of a column: the next columns, and the measures that it reaches in the end. */
export function usesOf(paths, id) {
  const next = [...new Set((paths.out.get(id) || []).map(edge => edge.target))].map(item => paths.nodes.get(item));
  const measures = [...followColumn(paths, id).down].map(item => paths.nodes.get(item)).filter(node => node.kind === "measure");
  return {next: next.filter(node => node.kind !== "measure"), measures};
}

/**
 * Columns that may be what a column is made from. Without a question these are the namesakes in the
 * tables that feed this one; with words it is every column that has them in its name or its table.
 */
export function sourceChoices(model, object, column, query = "", limit = 7) {
  const words = query.toLowerCase().split(/[\s./[\]]+/).filter(Boolean);
  const feeding = new Set((model.up.get(object.id) || []).map(flow => flow.source));
  const own = column.label.toLowerCase();
  const found = [];
  for (const table of model.objects.values()) {
    if (table === object || table.external || table.members || (!words.length && !feeding.has(table.id))) continue;
    const place = `${table.namespace} ${table.name}`.toLowerCase();
    for (const field of table.fields) {
      const label = columnName(field).toLowerCase();
      if (!words.every(word => place.includes(word) || label.includes(word))) continue;
      const alike = label === own ? 40 : label.includes(own) || own.includes(label) ? 15 : 0;
      if (!words.length && !alike) continue;
      found.push({table, field, score: alike + (feeding.has(table.id) ? 30 : 0) + (words.includes(label) ? 50 : 0) + (words.includes(table.name.toLowerCase()) ? 20 : 0)});
    }
  }
  return found.sort((a, b) => b.score - a.score || a.table.name.localeCompare(b.table.name) || a.field.label.localeCompare(b.field.label)).slice(0, limit);
}

/** Whether anything is recorded about where the columns of a table come from. */
export const hasOrigins = (paths, object) => object.fields.some(field => isExplained(paths, nodeOfField(object, field)));
