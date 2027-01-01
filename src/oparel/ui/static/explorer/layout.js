// Where things sit on the map. Pure geometry in world units; the camera decides how large they look.
//
// One table is one tile of the same size in every system, so a card's area is its table count.
// From far away the tiles read as a texture; up close the very same tiles carry names and columns.

import {placeOf, rankNodes, DIRECT_LIMIT} from "./model.js";
import {packCards} from "./pack.js";

export const TILE = {w: 22, h: 14, gap: 3};
const PER_ROW = 12;
const CARD = {pad: 12, head: 25, foot: 12};
const PITCH = {x: TILE.w + TILE.gap, y: TILE.h + TILE.gap};
/** A schema this large says its name from far away, so its name gets more room. */
const LARGE = {count: 60, strip: 21};
const STRIP = 9;
const COLUMN_GAP = 210;
const CARD_GAP = 16;
const MAX_STACK = 12;

/** `aspect` is the shape of the window, width by height. */
export function layoutMap(model, aspect = 1.7) {
  return model.direct ? layoutDirect(model) : layoutLandscape(model, aspect);
}

// ---------- large scopes: one card per system ----------

function layoutLandscape(model, aspect) {
  const cards = new Map();
  const tiles = new Map();
  const ranks = rankNodes([...model.objects.keys()], model.flows.map(flow => [flow.source, flow.target]));
  const links = territoryLinks(model);
  const connected = new Set(links.flatMap(link => [link.source, link.target]));
  const linked = [...model.territories.keys()].filter(id => connected.has(id));
  const loose = [...model.territories.keys()].filter(id => !connected.has(id));
  for (const id of linked) {
    const territory = model.territories.get(id);
    cards.set(id, buildCard(territory, schemasOf(model, territory, ranks), rowOf(territory.tables.length) * PITCH.x - TILE.gap + CARD.pad * 2));
  }
  const rank = rankNodes(linked, links.map(link => [link.source, link.target]));
  const last = Math.max(0, ...rank.values());
  const outgoing = new Set(links.map(link => link.source));
  for (const id of linked) if (last > 0 && !outgoing.has(id)) rank.set(id, last);
  const columns = Array.from({length: linked.length ? last + 1 : 0}, () => []);
  for (const id of linked) columns[rank.get(id)].push(id);
  orderColumns(columns, links, rank, cards);

  // Place each rank as one column, or several side by side when a rank holds many systems.
  let x = 0;
  const headings = [];
  const laneX = [];
  columns.forEach((ids, index) => {
    const stacks = splitStacks(ids, cards);
    const start = x;
    for (const stack of stacks) {
      const height = stack.reduce((sum, id) => sum + cards.get(id).h + CARD_GAP, -CARD_GAP);
      let y = -height / 2;
      for (const id of stack) { moveCard(cards.get(id), x, y); y += cards.get(id).h + CARD_GAP; }
      x += Math.max(...stack.map(id => cards.get(id).w)) + 28;
    }
    x += -28 + COLUMN_GAP;
    laneX.push([start, x - COLUMN_GAP]);
    const label = columns.length < 2 ? "" : index === 0 ? "Sources"
      : index === columns.length - 1 ? "Destinations" : "Processing";
    headings.push({label, x: start, y: 0});
  });
  const flow = linked.length ? boundsOf([...cards.values()]) : null;
  for (const heading of headings) heading.y = flow.y;
  if (loose.length) placeLoose(model, loose, ranks, cards, flow, headings, aspect);

  for (const card of cards.values()) for (const [id, tile] of card.tiles) tiles.set(id, tile);
  routeLinks(links, cards, rank, columns, laneX);
  return {kind: "landscape", cards: [...cards.values()], cardById: cards, tiles, links, headings,
    groups: [...cards.values()].flatMap(card => card.groups), bounds: boundsOf([...cards.values()], 26)};
}

/** Tables next to each other in a card that stands in a column; a very large system grows wider, not only taller. */
const rowOf = count => Math.max(PER_ROW, Math.ceil(Math.sqrt(count * PITCH.y / PITCH.x * 1.4)));

/** The schemas of a system in reading order, each with its tables. */
function schemasOf(model, territory, ranks) {
  const groups = new Map();
  for (const id of territory.tables) {
    const object = model.objects.get(id);
    const key = `${object.graph}\u0000${object.namespace}`;
    if (!groups.has(key)) {
      groups.set(key, {key, label: placeOf(model, object), engine: object.engine, ids: [], alerts: 0});
    }
    groups.get(key).ids.push(id);
    groups.get(key).alerts += Number(object.alert);
  }
  // Tables in a flow come first, then those with relations, so both shares are visible from far away.
  const weight = id => (model.up.has(id) || model.down.has(id) ? 2 : model.joined.has(id) ? 1 : 0);
  for (const group of groups.values()) {
    group.rank = Math.max(...group.ids.map(id => ranks.get(id) || 0));
    group.ids.sort((a, b) => weight(b) - weight(a) || model.objects.get(a).name.localeCompare(model.objects.get(b).name));
  }
  return [...groups.values()].sort((a, b) => a.rank - b.rank || b.ids.length - a.ids.length || a.label.localeCompare(b.label));
}

/** Room for the name of a system, enough to read it while everything is on screen. */
const headOf = unit => Math.min(90, Math.max(CARD.head, 25 * unit));

/**
 * A name stands in the head of its system, or across it once the head is too low: `level` 0 or 1.
 * The change takes a moment and always runs to its end, so a map at rest never shows a name twice.
 */
export function placeTitle(before, room, now) {
  const across = Number(room < (before?.across ? 15 : 14));
  if (!before) return {across, level: across, at: now};
  const passed = before.across === across ? now - before.at : 0;
  const level = before.level + (across - before.level) * (1 - Math.exp(-passed / 55));
  return {across, level: Math.abs(across - level) < 0.02 ? across : level, at: now};
}

/** First-fit shelves keep the reading order and let small schemas share a row. */
function shelve(groups, width, unit = 1) {
  const inner = width - CARD.pad * 2;
  const row = Math.max(1, Math.floor((inner + TILE.gap) / PITCH.x));
  const shelves = [];
  for (const group of groups) {
    const cols = Math.min(row, group.ids.length);
    const rows = Math.ceil(group.ids.length / row);
    const w = cols * PITCH.x - TILE.gap;
    const strip = group.ids.length >= LARGE.count ? LARGE.strip : STRIP;
    let shelf = shelves.find(item => item.used + w + 8 <= inner && item.rows === rows && item.strip === strip);
    if (!shelf) { shelf = {used: -8, rows, strip, items: []}; shelves.push(shelf); }
    shelf.items.push({group, cols, w, x: shelf.used + 8});
    shelf.used += w + 8;
  }
  const tall = shelf => shelf.strip + shelf.rows * PITCH.y - TILE.gap;
  const head = headOf(unit);
  return {shelves, tall, head, height: head + shelves.reduce((sum, shelf) => sum + tall(shelf) + 3, -3) + CARD.foot};
}

function buildCard(territory, groups, width, height = 0, unit = 1) {
  const {shelves, tall, head, height: needed} = shelve(groups, width, unit);
  const card = {id: territory.id, name: territory.name, count: territory.tables.length,
    alerts: groups.reduce((sum, group) => sum + group.alerts, 0),
    x: 0, y: 0, w: width, h: Math.max(needed, height), head, tiles: new Map(), groups: [],
    engines: [...new Set(groups.map(group => group.engine).filter(Boolean))]};
  let y = head;
  for (const shelf of shelves) {
    for (const {group, cols, w, x} of shelf.items) {
      const box = {card: card.id, key: group.key, label: group.label, engine: group.engine, x: CARD.pad + x, y, w,
        h: tall(shelf), strip: shelf.strip, count: group.ids.length};
      card.groups.push(box);
      group.ids.forEach((id, index) => card.tiles.set(id, {
        id, card: card.id, x: box.x + (index % cols) * PITCH.x,
        y: y + shelf.strip + Math.floor(index / cols) * PITCH.y, w: TILE.w, h: TILE.h,
      }));
    }
    y += tall(shelf) + 3;
  }
  return card;
}

function moveCard(card, x, y) {
  const dx = x - card.x;
  const dy = y - card.y;
  card.x = x; card.y = y;
  for (const item of [...card.tiles.values(), ...card.groups]) { item.x += dx; item.y += dy; }
}

function territoryLinks(model) {
  const links = new Map();
  for (const flow of model.flows) {
    const source = model.objects.get(flow.source).territory;
    const target = model.objects.get(flow.target).territory;
    if (!source || !target || source === target) continue;
    const key = `${source}\u0000${target}`;
    if (!links.has(key)) links.set(key, {id: key, source, target, flows: [], jobs: new Set()});
    const link = links.get(key);
    link.flows.push(flow);
    for (const process of flow.processes) link.jobs.add(process.label);
  }
  return [...links.values()];
}

/** Systems that share a destination end up next to each other, which removes most crossings. */
function orderColumns(columns, links, rank, cards) {
  columns.forEach(ids => ids.sort((a, b) => a.localeCompare(b)));
  if (columns.length < 2) return;
  const placeOfId = new Map();
  const index = () => columns.forEach(ids => ids.forEach((id, at) =>
    placeOfId.set(id, ids.length > 1 ? at / (ids.length - 1) - 0.5 : 0)));
  index();
  for (let sweep = 0; sweep < 6; sweep += 1) {
    for (const ids of columns) {
      const weight = new Map(ids.map(id => {
        const near = links.filter(link => link.source === id || link.target === id)
          .map(link => placeOfId.get(link.source === id ? link.target : link.source));
        return [id, near.length ? near.reduce((sum, value) => sum + value, 0) / near.length : placeOfId.get(id)];
      }));
      ids.sort((a, b) => weight.get(a) - weight.get(b));
    }
    index();
  }
  // Within the source column, systems feeding a middle step sit in the centre and the ones that
  // skip straight to the end sit above and below, where their long connections have room to pass.
  if (columns.length > 2) {
    const middle = id => links.some(link => link.source === id && rank.get(link.target) - rank.get(id) === 1);
    const first = columns[0];
    const inner = first.filter(middle);
    const outer = first.filter(id => !middle(id)).sort((a, b) => cards.get(b).h - cards.get(a).h);
    const above = [];
    const below = [];
    const height = list => list.reduce((sum, id) => sum + cards.get(id).h, 0);
    for (const id of outer) (height(above) <= height(below) ? above : below).push(id);
    columns[0] = [...above.reverse(), ...inner, ...below];
  }
}

function splitStacks(ids, cards) {
  if (ids.length <= MAX_STACK) return [ids];
  const total = ids.reduce((sum, id) => sum + cards.get(id).h + CARD_GAP, 0);
  const width = Math.max(...ids.map(id => cards.get(id).w));
  const count = Math.max(2, Math.round(Math.sqrt(total / (width * 1.15))));
  const goal = total / count;
  const stacks = [[]];
  let height = 0;
  for (const id of ids) {
    if (height >= goal && stacks.length < count) { stacks.push([]); height = 0; }
    stacks[stacks.length - 1].push(id);
    height += cards.get(id).h + CARD_GAP;
  }
  return stacks;
}

/**
 * Systems without a flow to another one share a rectangle. Next to a flow it stands below or on the
 * right, whichever leaves everything larger; on its own it takes the shape of the window.
 */
function placeLoose(model, ids, ranks, cards, flow, headings, aspect) {
  const groups = new Map(ids.map(id => [id, schemasOf(model, model.territories.get(id), ranks)]));
  const items = ids.map(id => {
    const {name, tables} = model.territories.get(id);
    return {id, area: tables.length * PITCH.x * PITCH.y * 1.15 + 5200, fold: (width, unit) => shelve(groups.get(id), width, unit).height,
      wish: {w: 24 + name.length * 7.7 + 9 + String(tables.length).length * 8, h: 44}};
  });
  const pack = beside => packCards(items, {aspect, gap: CARD_GAP, ...beside});
  const spots = !flow ? [{x: 0, y: 0, ...pack({})}] : [
    {x: flow.x, y: flow.y + flow.h + 74, ...pack({above: {w: flow.w, h: flow.h + 74}})},
    {x: flow.x + flow.w + 150, y: null, ...pack({left: {w: flow.w + 150, h: flow.h}})}];
  const best = spots.length > 1 && spots[1].unit < spots[0].unit * 0.94 ? spots[1] : spots[0];
  // Next to the flow the taller of the two takes the full height and the other one stands in its middle.
  if (best.y === null) best.y = flow.y + flow.h / 2 - Math.max(...best.boxes.map(box => box.y + box.h)) / 2;
  if (flow) headings.push({label: "No flow between systems", x: best.x, y: best.y});
  for (const box of best.boxes) {
    cards.set(box.id, buildCard(model.territories.get(box.id), groups.get(box.id), box.w, box.h, best.unit));
    moveCard(cards.get(box.id), best.x + box.x, best.y + box.y);
  }
}

/** Curves between cards. A connection that skips a column passes above or below its cards. */
function routeLinks(links, cards, rank, columns, laneX) {
  const ports = new Map();
  const port = (id, side, link) => {
    const key = `${id}\u0000${side}`;
    if (!ports.has(key)) ports.set(key, []);
    ports.get(key).push(link);
  };
  for (const link of links) { port(link.source, "out", link); port(link.target, "in", link); }
  const centre = id => cards.get(id).y + cards.get(id).h / 2;
  for (const [key, list] of ports) {
    const [id, side] = key.split("\u0000");
    const other = link => (side === "out" ? link.target : link.source);
    list.sort((a, b) => centre(other(a)) - centre(other(b)));
    const card = cards.get(id);
    const spread = Math.min(card.h * 0.6, list.length * 9);
    list.forEach((link, at) => {
      const y = card.y + card.h / 2 + (list.length > 1 ? (at / (list.length - 1) - 0.5) * spread : 0);
      link[side] = {x: side === "out" ? card.x + card.w : card.x, y};
    });
  }
  const lanes = new Map();
  for (const link of [...links].sort((a, b) => a.out.y - b.out.y)) {
    const from = rank.get(link.source);
    const to = rank.get(link.target);
    link.via = [];
    for (let column = from + 1; column < to; column += 1) {
      const boxes = columns[column].map(id => cards.get(id));
      const top = Math.min(...boxes.map(box => box.y));
      const bottom = Math.max(...boxes.map(box => box.y + box.h));
      const [left, right] = laneX[column];
      const ratio = ((left + right) / 2 - link.out.x) / Math.max(1, link.in.x - link.out.x);
      const straight = link.out.y + (link.in.y - link.out.y) * ratio;
      const above = straight < (top + bottom) / 2;
      const key = `${column}${above}`;
      const used = lanes.get(key) || 0;
      lanes.set(key, used + 1);
      const y = above ? Math.min(top - 26, straight) : Math.max(bottom + 26, straight);
      link.via.push({left, right, y});
    }
  }
}

// ---------- small scopes: the tables themselves, left to right ----------

function layoutDirect(model) {
  const ids = [...model.objects.keys()];
  const edges = [...model.flows.map(flow => [flow.source, flow.target]),
    ...model.joins.map(join => [join.target, join.source])];
  const touched = new Set(edges.flat());
  const linked = ids.filter(id => touched.has(id));
  const loose = ids.filter(id => !touched.has(id));
  const rank = alignSchemas(model, linked, edges);
  const columns = Array.from({length: linked.length ? Math.max(...rank.values()) + 1 : 0}, () => []);
  for (const id of linked) columns[rank.get(id)].push(id);
  // A connection that skips a column reserves a lane there instead of running behind a table.
  // Everything on its way to the same table shares that lane.
  const lanes = new Set();
  const steps = [];
  const routes = new Map();
  for (const [source, target] of edges) {
    const chain = [source];
    for (let column = rank.get(source) + 1; column < rank.get(target); column += 1) {
      const lane = `lane\u0000${target}\u0000${column}`;
      if (!lanes.has(lane)) { lanes.add(lane); columns[column].push(lane); }
      chain.push(lane);
    }
    chain.push(target);
    for (let at = 1; at < chain.length; at += 1) steps.push([chain[at - 1], chain[at]]);
    if (chain.length > 2) routes.set(`${source}\u0000${target}`, chain.slice(1, -1));
  }
  const tall = Math.max(0, ...columns.map(list => list.length)) <= 4 ? TILE.h + 6 : TILE.h;
  const height = id => (lanes.has(id) ? 1 : model.objects.get(id).external ? 7 : tall);
  const spot = new Map();
  const mark = list => list.forEach((id, at) => spot.set(id, (at + 0.5) / list.length));
  const label = id => (lanes.has(id) ? id : model.objects.get(id).label);
  columns.forEach(list => { list.sort((a, b) => label(a).localeCompare(label(b))); mark(list); });
  const near = new Map();
  for (const [source, target] of steps) {
    near.set(source, [...(near.get(source) || []), target]);
    near.set(target, [...(near.get(target) || []), source]);
  }
  const mean = id => near.get(id).reduce((sum, other) => sum + spot.get(other), 0) / near.get(id).length;
  for (let sweep = 0; sweep < 10; sweep += 1) {
    for (const list of sweep % 2 ? [...columns].reverse() : columns) {
      const weight = new Map(list.map(id => [id, mean(id)]));
      list.sort((a, b) => weight.get(a) - weight.get(b));
      mark(list);
    }
  }
  const tiles = new Map();
  const groups = [];
  const laneY = new Map();
  let x = 0;
  for (const list of columns) {
    const total = list.reduce((sum, id) => sum + height(id) + 4, -4);
    let y = -total / 2;
    const real = list.filter(id => !lanes.has(id));
    const inside = real.map(id => model.objects.get(id)).filter(object => !object.external);
    const names = new Set(inside.length ? inside.map(object => placeOf(model, object)) : ["Outside this graph"]);
    let first = null;
    for (const id of list) {
      if (lanes.has(id)) laneY.set(id, {x0: x, x1: x + TILE.w, y: y + 0.5});
      else {
        tiles.set(id, {id, card: null, x, y, w: TILE.w, h: height(id)});
        first ??= y;
      }
      y += height(id) + 4;
    }
    if (names.size === 1 && linked.length > 2) {
      groups.push({card: null, label: [...names][0], engine: "", x, y: first - 5, w: TILE.w, h: 5, count: real.length});
    }
    x += TILE.w + 11;
  }
  for (const [key, chain] of routes) routes.set(key, chain.map(lane => laneY.get(lane)));
  const flow = tiles.size ? boundsOf([...tiles.values()]) : null;
  if (loose.length) {
    const perRow = Math.max(4, Math.ceil(Math.sqrt(loose.length * 1.3)), flow ? Math.floor((flow.w + 4) / (TILE.w + 4)) : 0);
    const top = flow ? flow.y + flow.h + 12 : 0;
    loose.sort((a, b) => model.objects.get(a).label.localeCompare(model.objects.get(b).label));
    loose.forEach((id, at) => tiles.set(id, {id, card: null, w: TILE.w, h: TILE.h,
      x: (flow ? flow.x : 0) + (at % perRow) * (TILE.w + 4), y: top + Math.floor(at / perRow) * (TILE.h + 4)}));
    if (flow) groups.push({card: null, label: "Not connected", engine: "", x: flow.x, y: top - 5, w: 60, h: 5, count: loose.length});
  }
  return {kind: "direct", cards: [], cardById: new Map(), tiles, routes, links: [], headings: [], groups,
    bounds: boundsOf([...tiles.values()], 6)};
}

/** bronze, silver and gold each keep to one column when no flow runs inside the schema. */
export function alignSchemas(model, ids, edges) {
  const rank = rankNodes(ids, edges);
  const schemas = new Map();
  for (const id of ids) {
    const object = model.objects.get(id);
    if (object.external) continue;
    const key = `${object.graph}\u0000${object.namespace}`;
    if (!schemas.has(key)) schemas.set(key, []);
    schemas.get(key).push(id);
  }
  if (schemas.size > 1) {
    for (const members of schemas.values()) {
      const inside = new Set(members);
      if (edges.some(edge => inside.has(edge[0]) && inside.has(edge[1]))) continue;
      const deepest = Math.max(...members.map(id => rank.get(id)));
      for (const id of members) rank.set(id, deepest);
    }
    for (let pass = 0; pass < ids.length; pass += 1) {
      let moved = false;
      for (const [source, target] of edges) {
        const sameSchema = model.objects.get(source).namespace === model.objects.get(target).namespace;
        if (!sameSchema && rank.get(target) <= rank.get(source) && pass < DIRECT_LIMIT) {
          rank.set(target, rank.get(source) + 1); moved = true;
        }
      }
      if (!moved) break;
    }
  }
  // An outside source sits directly before the first table that reads it.
  for (const id of ids) {
    if (!model.objects.get(id).external) continue;
    const targets = edges.filter(edge => edge[0] === id).map(edge => rank.get(edge[1]));
    if (targets.length) rank.set(id, Math.max(0, Math.min(...targets) - 1));
  }
  const used = [...new Set(rank.values())].sort((a, b) => a - b);
  for (const id of ids) rank.set(id, used.indexOf(rank.get(id)));
  return rank;
}

export function boundsOf(boxes, pad = 0) {
  if (!boxes.length) return {x: 0, y: 0, w: 1, h: 1};
  let left = Infinity; let top = Infinity; let right = -Infinity; let bottom = -Infinity;
  for (const box of boxes) {
    left = Math.min(left, box.x); top = Math.min(top, box.y);
    right = Math.max(right, box.x + box.w); bottom = Math.max(bottom, box.y + box.h);
  }
  return {x: left - pad, y: top - pad, w: right - left + pad * 2, h: bottom - top + pad * 2};
}

// ---------- the flow around one table ----------

export const FLOW = {card: 400, tileW: 232, tileH: 62, gapX: 104, gapY: 12, limit: 8, steps: 6};

/** Columns around one table: hop distance is the longest path, so arrows always point right. */
export function layoutFlow(model, id, trace, {expanded = new Set(), cardHeight = 480} = {}) {
  const side = (ids, direction) => {
    const list = [...ids];
    const edges = [...trace.flows].filter(flow => (ids.has(flow.source) || flow.source === id)
      && (ids.has(flow.target) || flow.target === id)).map(flow => (direction < 0
      ? [flow.target, flow.source] : [flow.source, flow.target]));
    const rank = rankNodes([id, ...list], edges.filter(edge => edge[1] !== id));
    const columns = [];
    for (const item of list) {
      const at = Math.max(1, rank.get(item));
      (columns[at - 1] ||= []).push(item);
    }
    return Array.from(columns, column => column || []);
  };
  const left = side(trace.upstream, -1);
  const right = side(new Set([...trace.downstream].filter(item => !trace.upstream.has(item))), 1);
  // A long chain moves closer together before anything of it is left out.
  const deep = [left, right].map(columns => (columns.length > FLOW.steps && !expanded.has("steps") ? FLOW.steps : columns.length));
  const gapX = Math.max(52, FLOW.gapX - 20 * Math.max(0, deep[0] + deep[1] - 2));
  const boxes = new Map([[id, {id, kind: "card", x: -FLOW.card / 2, y: -cardHeight / 2, w: FLOW.card, h: cardHeight}]]);
  const more = [];
  const columnsOut = [];
  const flows = [...trace.flows];
  const place = (columns, sign, depth) => {
    const spot = at => (sign < 0 ? -FLOW.card / 2 - (at + 1) * (gapX + FLOW.tileW) : FLOW.card / 2 + gapX + at * (gapX + FLOW.tileW));
    let previous = new Map([[id, 0]]);
    columns.slice(0, depth).forEach((ids, at) => {
      const order = new Map(ids.map(item => {
        const near = flows.filter(flow => flow.source === item || flow.target === item)
          .map(flow => previous.get(flow.source === item ? flow.target : flow.source)).filter(value => value !== undefined);
        const weight = near.length ? near.reduce((sum, value) => sum + value, 0) / near.length : 0;
        return [item, weight];
      }));
      const sorted = [...ids].sort((a, b) => order.get(a) - order.get(b)
        || Number(model.objects.get(b).alert) - Number(model.objects.get(a).alert)
        || model.objects.get(a).label.localeCompare(model.objects.get(b).label));
      const key = `${sign}:${at}`;
      // Only tables with a visible line to the columns before; the rest waits behind "Show more".
      // When a column is too long, tables that need attention are the last to be left out.
      const linked = new Set(sorted.filter(item => flows.some(flow => (flow.source === item
        ? boxes.has(flow.target) : flow.target === item && boxes.has(flow.source)))));
      const keep = linked.size <= FLOW.limit + 1 ? linked : new Set([...linked]
        .sort((a, b) => Number(model.objects.get(b).alert) - Number(model.objects.get(a).alert)).slice(0, FLOW.limit));
      const shown = expanded.has(key) ? sorted : sorted.filter(item => keep.has(item));
      const rows = shown.length + (shown.length < sorted.length ? 1 : 0);
      const tall = rows * (FLOW.tileH + FLOW.gapY) - FLOW.gapY;
      const x = spot(at);
      let y = -tall / 2;
      const next = new Map();
      for (const item of shown) {
        boxes.set(item, {id: item, kind: "tile", x, y, w: FLOW.tileW, h: FLOW.tileH});
        next.set(item, y + FLOW.tileH / 2);
        y += FLOW.tileH + FLOW.gapY;
      }
      if (shown.length < sorted.length) more.push({key, after: key, x, y, w: FLOW.tileW, h: FLOW.tileH, count: sorted.length - shown.length});
      columnsOut.push({key, x, y: -tall / 2, side: sign, at, count: sorted.length});
      previous = next;
    });
    const rest = columns.slice(depth).reduce((sum, ids) => sum + ids.length, 0);
    if (rest) more.push({key: "steps", after: `${sign}:${depth - 1}`, x: spot(depth), y: -FLOW.tileH / 2, w: FLOW.tileW, h: FLOW.tileH, count: rest});
  };
  place(left, -1, deep[0]);
  place(right, 1, deep[1]);
  const edges = [...trace.flows].filter(flow => boxes.has(flow.source) && boxes.has(flow.target));
  return {boxes, more, columns: columnsOut, edges,
    bounds: boundsOf([...boxes.values(), ...more], 0)};
}
