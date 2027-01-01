// The third arrangement: the tables of a system in the middle, and around them the semantic layers
// that describe them. A layer is a list of terms, and a line leads from each term to its tables.

import {PILL, orderBlocks, placeRest, schemasOf} from "./arrange.js";
import {boundsOf} from "./layout.js";

const FORMATS = {"apache-ossie": "Ossie", cube: "Cube", snowflake: "Snowflake", metricflow: "dbt", sml: "SML",
  "model-bim": "Power BI", tmdl: "Power BI", declarative: "Glossary", lookml: "Looker", malloy: "Malloy"};
const HEAD = 9;
const FOOT = 3.6;
/** A layer shows this many terms; the others are one click away on its page. */
const LIMIT = 16;

export const formatName = name => FORMATS[name] || name;

/** A layer without the words that every graph of the scope starts with. */
export const titleOf = (model, name) => (model.prefix && name.startsWith(model.prefix) ? name.slice(model.prefix.length) : name);

/** The layers of a scope in the browser's terms: every table by the id the map uses. */
export function readLayers(model, payload) {
  const ids = new Map([...model.objects.values()].filter(object => object.graph).map(object => [`${object.graph}\u0000${object.objectId || object.id}`, object.id]));
  return (payload?.layers || []).map(layer => {
    const tableOf = id => ids.get(`${layer.graph}\u0000${id}`);
    const key = id => `term:${layer.name}\u0000${id}`;
    const terms = layer.terms.map(term => ({id: key(term.id), name: term.name, layer: layer.name, description: term.description,
      formula: term.formula, tables: term.object_ids.map(tableOf).filter(Boolean), alert: term.broken, unsure: term.unsure}));
    // A described table without any metric still stands in the layer, under the name used there.
    const used = new Set(terms.flatMap(term => term.tables));
    const metrics = terms.length;
    for (const dataset of layer.datasets) {
      const table = tableOf(dataset.object_id);
      if (table ? used.has(table) : metrics) continue;
      terms.push({id: key(dataset.id), name: dataset.name, layer: layer.name, description: dataset.description, formula: "",
        tables: table ? [table] : [], alert: false, dataset: true});
    }
    return {name: layer.name, title: titleOf(model, layer.name), graph: layer.graph, format: formatName(layer.format), file: layer.file, writable: layer.writable,
      issue: layer.issue, breaks: layer.breaks, terms};
  });
}

function shownTerms(layer) {
  // A layer that says nothing yet still has a place, and its page explains why.
  if (!layer.terms.length) return [{id: `term:${layer.name}\u0000…`, name: "No terms yet", layer: layer.name, tables: [], more: true, empty: true}];
  const order = term => (term.alert ? 0 : term.tables.length ? 1 : 2);
  const sorted = [...layer.terms].sort((a, b) => order(a) - order(b));
  if (sorted.length <= LIMIT) return sorted;
  return [...sorted.slice(0, LIMIT - 1), {id: `term:${layer.name}\u0000…`, name: `${sorted.length - LIMIT + 1} more`, layer: layer.name, tables: [], more: true}];
}

/** Without a single table to stand around, the layers fill the window like books on a shelf. */
function shelve(blocks, tall, aspect) {
  let best = null;
  for (let count = 1; count <= Math.min(6, blocks.length); count += 1) {
    const columns = Array.from({length: count}, () => []);
    for (const block of blocks) columns.reduce((a, b) => (tall(b) < tall(a) ? b : a)).push(block);
    const size = Math.max(count * 72 / aspect, ...columns.map(tall));
    if (!best || size < best.size) best = {size, columns};
  }
  return best.columns;
}

export function layoutSemantics(model, system, aspect = 1.6) {
  const layers = system.layers.map(layer => ({layer, terms: shownTerms(layer)}));
  const terms = new Map(layers.flatMap(item => item.terms.map(term => [term.id, term])));
  const links = [...terms.values()].flatMap(term => term.tables.filter(id => system.inside.has(id)).map(table => ({key: `${term.id}\u0000${table}`, term: term.id, table, alert: term.alert})))
    .sort((a, b) => Number(a.alert) - Number(b.alert)); // red is drawn last, so nothing covers it
  const described = new Set(links.map(link => link.table));
  const heightOf = block => HEAD + block.ids.length * (PILL.h + PILL.gap) - PILL.gap + FOOT;
  const blocks = layers.map(({layer, terms: list}) => ({key: `layer:${layer.name}`, layer, ids: list.map(term => term.id)}));
  const centre = schemasOf(model, [...described]);
  // With room to both sides the layers stand around the tables; a narrow window reads top to bottom.
  const sides = [[], []];
  const tall = list => list.reduce((sum, block) => sum + heightOf(block) + 5, -5);
  const bySize = [...blocks].sort((a, b) => heightOf(b) - heightOf(a) || a.key.localeCompare(b.key));
  for (const block of bySize) sides[aspect < 1.05 || tall(sides[1]) <= tall(sides[0]) ? 1 : 0].push(block);
  const columns = centre.length ? [sides[0], centre, sides[1]].filter(list => list.length) : shelve(bySize, tall, aspect);
  const names = new Map([...terms].map(([id, term]) => [id, term.name]));
  orderBlocks(model, columns, links.map(link => [link.term, link.table]), names);
  // Terms without a table have nothing to be near to, so they close the list of their layer.
  for (const block of blocks) block.ids.sort((a, b) => Number(!terms.get(a).tables.length) - Number(!terms.get(b).tables.length));

  // A kind that all layers share would only be the same word on every one of them.
  const kinds = new Set(system.layers.map(layer => layer.format));
  const engines = new Set(centre.map(block => block.engine));
  const height = Math.max(24, ...columns.map(tall));
  const pill = 54;
  const gap = !centre.length ? 12 : Math.min(76, Math.max(34, (height * aspect * 0.94 - columns.length * pill) / Math.max(1, columns.length - 1)));
  const tiles = new Map();
  const frames = new Map();
  columns.forEach((list, at) => {
    const x = at * (pill + gap);
    const side = list === centre ? 0 : centre.length && list === sides[0] ? -1 : 1;
    let y = centre.length ? -tall(list) / 2 : 0;
    for (const block of list) {
      const h = heightOf(block);
      frames.set(block.key, {key: block.key, label: side ? block.layer.title : block.label, engine: side ? (kinds.size > 1 ? block.layer.format : "") : engines.size > 1 ? block.engine : "",
        ids: block.ids, outside: Boolean(side), layer: side ? block.layer : null, side, alert: Boolean(side && block.layer.breaks),
        territory: block.territory, x: x - 3, y, w: pill + 6, h});
      block.ids.forEach((id, row) => tiles.set(id, {id, column: at, side, term: terms.get(id) || null, x, y: y + HEAD + row * (PILL.h + PILL.gap), w: pill, h: PILL.h}));
      y += h + 5;
    }
  });
  const notes = [];
  const rest = system.ids.filter(id => !described.has(id));
  if (rest.length && frames.size) placeRest(model, rest, tiles, frames, notes, count => `${count} ${count === 1 ? "table" : "tables"} in no semantic layer`);
  return {kind: "semantics", tiles, frames, routes: new Map(), flows: [], links, notes,
    bounds: boundsOf([...frames.values(), ...tiles.values(), ...notes.map(note => ({...note, y: note.y - 4, h: 4}))], 3)};
}
