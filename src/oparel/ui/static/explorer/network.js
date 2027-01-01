// The whole scope as a network: a dot is a table, a line is a join or a data flow, and every system
// is one round field. Tables that hang together form the pattern in the middle; the ones nothing is
// recorded about fill the space around them, small and close together.
//
// Pure geometry in world units, and always the same answer for the same data. A dot keeps the shape
// of a table on the map around it, so it can unfold into a card without touching its neighbours.

import {boundsOf, TILE} from "./layout.js";
import {windowOf} from "./pack.js";

/** Room for one table of size 1: the diagonal of a tile and a little air. */
const SPACE = 27;
/** Tables without any connection. */
const DUST = 0.42;
const CELL = 9;
const GOLDEN = Math.PI * (3 - Math.sqrt(5));
const SPAN = 1 << 13;

/** Points of a sunflower: evenly dense, without rows, from the middle outwards. */
const sunflower = (at, spread) => [Math.sqrt(at) * spread * Math.cos(at * GOLDEN), Math.sqrt(at) * spread * Math.sin(at * GOLDEN)];
const sizeOf = degree => (degree ? Math.min(2.4, 0.62 + 0.36 * Math.log2(1 + degree)) : DUST);

export function layoutNetwork(model, aspect = 1.7) {
  const lines = linesOf(model);
  const near = new Map();
  for (const {source, target} of lines) {
    for (const [from, to] of [[source, target], [target, source]]) {
      if (!near.has(from)) near.set(from, new Set());
      near.get(from).add(to);
    }
  }
  const fields = [...model.territories.values()].map(territory => buildField(model, territory, near));
  const ties = new Map();
  for (const line of lines) {
    const [a, b] = [line.source, line.target].map(id => model.objects.get(id).territory);
    line.across = a !== b;
    if (!line.across) continue;
    for (const [from, to] of [[a, b], [b, a]]) {
      if (!ties.has(from)) ties.set(from, new Set());
      ties.get(from).add(to);
    }
  }
  placeFields(fields, ties, aspect);
  const tiles = new Map();
  for (const field of fields) for (const [id, tile] of field.tiles) tiles.set(id, tile);
  // The names of the busiest tables come first when there is not room for all of them.
  for (const field of fields) {
    field.hubs = new Set([...field.tiles.values()].filter(tile => tile.degree >= 7).sort((a, b) => b.degree - a.degree).slice(0, 2).map(tile => tile.id));
  }
  const named = [...tiles.values()]
    .sort((a, b) => b.degree - a.degree || a.id.localeCompare(b.id)).map(tile => tile.id);
  const outline = fields.map(field => ({x: field.x, y: field.y - 30, w: field.w, h: field.h + 30}));
  return {kind: "network", cards: fields, cardById: new Map(fields.map(field => [field.id, field])), tiles, lines, named,
    links: [], headings: [], groups: [], bounds: boundsOf(outline, 26)};
}

/**
 * One line per pair of tables. A data flow says more than a join between the same two, so it wins. Where
 * data moves both ways each direction is a line of its own with its own proof, and both draw one `half`.
 */
function linesOf(model) {
  const lines = new Map();
  const at = (source, target) => lines.get(`${source}\u0000${target}`);
  const add = (source, target) => {
    const line = {source, target, flows: [], joins: []};
    lines.set(`${source}\u0000${target}`, line);
    return line;
  };
  const inside = ({source, target}) => !model.objects.get(source).external && !model.objects.get(target).external;
  for (const flow of model.flows.filter(inside)) (at(flow.source, flow.target) || add(flow.source, flow.target)).flows.push(flow);
  for (const join of model.joins.filter(inside)) {
    const known = [...new Set([at(join.source, join.target), at(join.target, join.source)])].filter(Boolean);
    for (const line of known.length ? known : [add(join.source, join.target)]) line.joins.push(join);
  }
  for (const line of lines.values()) {
    line.flow = line.flows.length > 0;
    line.half = Boolean(at(line.target, line.source));
    line.draft = line.flow ? !line.flows.some(flow => flow.proven) : !line.joins.some(join => !join.proposed);
  }
  return [...lines.values()];
}

// ---------- one system ----------

function buildField(model, territory, near) {
  const inside = new Set(territory.tables);
  const links = new Map(territory.tables.map(id => [id, [...near.get(id) || []].filter(other => inside.has(other))]));
  const size = new Map(territory.tables.map(id => [id, sizeOf(near.get(id)?.size || 0)]));
  const {groups, rest} = partsOf(model, territory.tables, links, near);
  const spots = new Map();
  const taken = new Set();
  for (const ids of groups) {
    const places = turn(model, ids, spread(ids, links, size));
    drop(ids, places, links, size, taken, spots);
  }
  const step = DUST * SPACE / 1.62;
  for (let at = 1, left = 0; left < rest.length; at += 1) {
    const [x, y] = sunflower(at, step);
    if (groups.length && taken.has(cellOf(Math.round(x / CELL), Math.round(y / CELL)))) continue;
    spots.set(rest[left], [x, y]);
    left += 1;
  }
  const tiles = new Map();
  for (const [id, [x, y]] of spots) {
    const [w, h] = [TILE.w * size.get(id), TILE.h * size.get(id)];
    tiles.set(id, {id, card: territory.id, x: x - w / 2, y: y - h / 2, w, h, degree: near.get(id)?.size || 0, flowing: model.up.has(id) || model.down.has(id)});
  }
  const box = boundsOf([...tiles.values()]);
  const [cx, cy] = [box.x + box.w / 2, box.y + box.h / 2];
  const r = 9 + Math.max(...[...tiles.values()].map(tile => Math.hypot(Math.abs(tile.x + tile.w / 2 - cx) + tile.h / 2, Math.abs(tile.y + tile.h / 2 - cy) + tile.h / 2)));
  const field = {id: territory.id, name: territory.name, count: territory.tables.length, round: true,
    linked: territory.tables.length - rest.length, r, x: cx - r, y: cy - r, w: r * 2, h: r * 2, tiles, groups: [],
    alerts: territory.tables.filter(id => model.objects.get(id).alert).length,
    engines: [...new Set(territory.tables.map(id => model.objects.get(id).engine).filter(Boolean))]};
  return field;
}

/** The tables that hang together, largest group first, and the ones without any connection by schema. */
function partsOf(model, ids, links, near) {
  const seen = new Set();
  const groups = [];
  for (const id of ids) {
    if (seen.has(id) || !near.get(id)?.size) continue;
    const group = [id];
    seen.add(id);
    for (const item of group) for (const other of links.get(item)) if (!seen.has(other)) { seen.add(other); group.push(other); }
    groups.push(group);
  }
  const place = id => { const {graph, namespace, name} = model.objects.get(id); return `${graph}\u0000${namespace}\u0000${name}`; };
  return {groups: groups.sort((a, b) => b.length - a.length),
    rest: ids.filter(id => !near.get(id)?.size).sort((a, b) => place(a).localeCompare(place(b)))};
}

/**
 * Distances on screen follow distances in the graph (stress, solved by stochastic gradient descent
 * after Zheng, Pawar and Goodman). A line is as long as its two ends have neighbours of their own, so a hub
 * gets room for all its tables. Very large groups are measured from a sample of their tables.
 */
function spread(ids, links, size) {
  const count = ids.length;
  if (count === 1) return [[0, 0]];
  const index = new Map(ids.map((id, at) => [id, at]));
  const next = ids.map(id => links.get(id).map(other => index.get(other)));
  const own = next.map(list => new Set(list));
  const reach = (a, b) => {
    const shared = next[a].filter(other => own[b].has(other)).length;
    return SPACE * Math.max((size.get(ids[a]) + size.get(ids[b])) / 2 + 0.25, 0.86 * Math.sqrt(own[a].size + own[b].size - 2 * shared));
  };
  const from = []; const to = []; const far = [];
  const stride = Math.max(1, Math.ceil(count / 500));
  let start = 0;
  for (let at = 1; at < count; at += 1) if (next[at].length > next[start].length) start = at;
  const walk = root => {
    const away = new Float64Array(count).fill(-1);
    away[root] = 0;
    const queue = [root];
    for (const at of queue) for (const other of next[at]) if (away[other] < 0) { away[other] = away[at] + reach(at, other); queue.push(other); }
    return {away, queue};
  };
  for (let root = 0; root < count; root += 1) {
    if (root % stride) {
      for (const other of next[root]) if (other > root || other % stride) { from.push(root); to.push(other); far.push(reach(root, other)); }
      continue;
    }
    const {away} = walk(root);
    for (let at = 0; at < count; at += 1) if (at > root || at % stride) { from.push(root); to.push(at); far.push(away[at]); }
  }
  // The hub starts in the middle and the others around it in the order they are reached.
  const x = new Float64Array(count);
  const y = new Float64Array(count);
  walk(start).queue.forEach((at, step) => { [x[at], y[at]] = sunflower(step, SPACE); });
  const random = seeded(count);
  const order = Int32Array.from(from, (_, at) => at);
  const [short, long] = far.reduce(([low, high], value) => [Math.min(low, value), Math.max(high, value)], [Infinity, 0]);
  const rounds = 34;
  const cool = Math.log(0.08 * short * short / (long * long)) / (rounds - 1);
  for (let round = 0; round < rounds; round += 1) {
    const heat = long * long * Math.exp(cool * round);
    for (let at = order.length - 1; at > 0; at -= 1) {
      const other = Math.floor(random() * (at + 1));
      [order[at], order[other]] = [order[other], order[at]];
    }
    for (const at of order) {
      const [a, b, goal] = [from[at], to[at], far[at]];
      const dx = x[a] - x[b];
      const dy = y[a] - y[b];
      const now = Math.hypot(dx, dy) || 0.01;
      const move = Math.min(1, heat / (goal * goal)) * (now - goal) / 2 / now;
      x[a] -= dx * move; y[a] -= dy * move;
      x[b] += dx * move; y[b] += dy * move;
    }
  }
  return apart(ids, x, y, size);
}

/** Pushes tables away from each other until none of them touches another. */
function apart(ids, x, y, size) {
  const cell = SPACE * 2.4;
  for (let round = 0; round < 260; round += 1) {
    const grid = new Map();
    ids.forEach((_, at) => {
      const key = cellOf(Math.floor(x[at] / cell), Math.floor(y[at] / cell));
      if (!grid.has(key)) grid.set(key, []);
      grid.get(key).push(at);
    });
    let moved = false;
    ids.forEach((id, a) => {
      const [cx, cy] = [Math.floor(x[a] / cell), Math.floor(y[a] / cell)];
      for (let i = cx - 1; i <= cx + 1; i += 1) for (let j = cy - 1; j <= cy + 1; j += 1) {
        for (const b of grid.get(cellOf(i, j)) || []) {
          if (b <= a) continue;
          const goal = SPACE * (size.get(id) + size.get(ids[b])) / 2;
          const dx = x[a] - x[b] || 0.01 * (a - b);
          const dy = y[a] - y[b];
          const now = Math.hypot(dx, dy);
          if (now >= goal - 0.01) continue;
          const push = (goal - now) / 2 / now * 1.04;
          x[a] += dx * push; y[a] += dy * push;
          x[b] -= dx * push; y[b] -= dy * push;
          moved = true;
        }
      }
    });
    if (!moved) break;
  }
  return ids.map((_, at) => [x[at], y[at]]);
}

/** Data moves to the right; without a flow the longer side of a group lies flat, like the window. */
function turn(model, ids, places) {
  const at = new Map(ids.map((id, order) => [id, places[order]]));
  let [dx, dy] = [0, 0];
  for (const id of ids) {
    for (const flow of model.down.get(id) || []) {
      if (!at.has(flow.target)) continue;
      const [a, b] = [at.get(id), at.get(flow.target)];
      const far = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      dx += (b[0] - a[0]) / far; dy += (b[1] - a[1]) / far;
    }
  }
  const middle = [0, 1].map(axis => places.reduce((sum, place) => sum + place[axis], 0) / places.length);
  let angle = Math.atan2(dy, dx);
  if (Math.hypot(dx, dy) < 0.5) {
    let [xx, yy, xy] = [0, 0, 0];
    for (const [x, y] of places) { xx += (x - middle[0]) ** 2; yy += (y - middle[1]) ** 2; xy += (x - middle[0]) * (y - middle[1]); }
    angle = Math.atan2(2 * xy, xx - yy) / 2;
  }
  const [cos, sin] = [Math.cos(-angle), Math.sin(-angle)];
  return places.map(([x, y]) => [(x - middle[0]) * cos - (y - middle[1]) * sin, (x - middle[0]) * sin + (y - middle[1]) * cos]);
}

const cellOf = (x, y) => (x + SPAN) * SPAN * 2 + y + SPAN;

/** Sets a group down as close to the middle as the groups before it allow, tables and lines alike. */
function drop(ids, places, links, size, taken, spots) {
  const at = new Map(ids.map((id, order) => [id, places[order]]));
  const cells = new Map();
  const mark = (x, y, r) => {
    const [cx, cy, reach] = [x / CELL, y / CELL, r / CELL];
    for (let i = Math.floor(cx - reach); i <= Math.ceil(cx + reach); i += 1) for (let j = Math.floor(cy - reach); j <= Math.ceil(cy + reach); j += 1) {
      if (Math.hypot(i - cx, j - cy) <= reach) cells.set(cellOf(i, j), [i, j]);
    }
  };
  for (const id of ids) {
    const [x, y] = at.get(id);
    mark(x, y, size.get(id) * SPACE / 2 + 9);
    for (const other of links.get(id)) {
      if (other < id) continue;
      const [ox, oy] = at.get(other);
      const steps = Math.ceil(Math.hypot(ox - x, oy - y) / CELL);
      for (let step = 1; step < steps; step += 1) mark(x + (ox - x) * step / steps, y + (oy - y) * step / steps, 9);
    }
  }
  const shape = [...cells.values()];
  for (let step = 0; ; step += 1) {
    const [x, y] = sunflower(step, 1.1).map(Math.round);
    if (shape.some(([i, j]) => taken.has(cellOf(i + x, j + y)))) continue;
    for (const [i, j] of shape) taken.add(cellOf(i + x, j + y));
    for (const id of ids) spots.set(id, [at.get(id)[0] + x * CELL, at.get(id)[1] + y * CELL]);
    return;
  }
}

/** The same numbers every time: a layout that changes between two visits is no map. */
function seeded(seed) {
  let state = seed + 0x6d2b79f5;
  return () => {
    state = Math.imul(state ^ (state >>> 15), state | 1);
    state ^= state + Math.imul(state ^ (state >>> 7), state | 61);
    return ((state ^ (state >>> 14)) >>> 0) / 4294967296;
  };
}

// ---------- all systems ----------

/** Rounds of very different size side by side, the largest in the middle, in the shape of the window. */
function placeFields(fields, ties, aspect) {
  const order = [...fields].sort((a, b) => b.r - a.r || a.id.localeCompare(b.id));
  // A name needs room even where the round under it is tiny; how much depends on the size of the whole.
  let unit = 1;
  for (let pass = 0; pass < 3; pass += 1) {
    const room = new Map(order.map(field => [field.id, Math.max(field.r + 13 * unit, Math.min(62, field.name.length * 3.7 + 8) * unit)]));
    settle(order, room, ties, aspect);
    const box = boundsOf(order);
    unit = Math.max(box.w, box.h * aspect) / windowOf(aspect);
  }
}

function settle(order, room, ties, aspect) {
  const placed = [];
  const lean = Math.sqrt(aspect);
  for (const field of order) {
    const r = room.get(field.id);
    const friends = placed.filter(item => ties.get(field.id)?.has(item.id));
    const cost = (x, y) => Math.hypot(x / lean, y * lean)
      + (friends.length ? friends.reduce((sum, item) => sum + Math.hypot(x - item.x, y - item.y), 0) / friends.length * 1.5 : 0);
    let best = placed.length ? null : {x: 0, y: 0, cost: 0};
    const offer = (x, y) => {
      const value = cost(x, y);
      if (best && value >= best.cost) return;
      if (placed.some(item => Math.hypot(x - item.x, y - item.y) < r + item.r - 0.01)) return;
      best = {x, y, cost: value};
    };
    for (let i = 0; i < placed.length; i += 1) {
      const a = placed[i];
      const ra = a.r + r;
      for (let step = 0; step < 24; step += 1) offer(a.x + ra * Math.cos(step * Math.PI / 12), a.y + ra * Math.sin(step * Math.PI / 12));
      for (let j = i + 1; j < placed.length; j += 1) {
        const b = placed[j];
        const rb = b.r + r;
        const [dx, dy] = [b.x - a.x, b.y - a.y];
        const far = Math.hypot(dx, dy);
        if (far > ra + rb || far < 1e-6) continue;
        const along = (ra * ra - rb * rb + far * far) / (2 * far);
        const up = Math.sqrt(Math.max(0, ra * ra - along * along));
        const [mx, my] = [a.x + dx * along / far, a.y + dy * along / far];
        offer(mx - dy * up / far, my + dx * up / far);
        offer(mx + dy * up / far, my - dx * up / far);
      }
    }
    placed.push({id: field.id, x: best.x, y: best.y, r});
  }
  const at = new Map(placed.map(item => [item.id, item]));
  for (const field of order) {
    const {x, y} = at.get(field.id);
    const [dx, dy] = [x - field.r - field.x, y - field.r - field.y];
    field.x += dx; field.y += dy;
    for (const tile of field.tiles.values()) { tile.x += dx; tile.y += dy; }
  }
}
