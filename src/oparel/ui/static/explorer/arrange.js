// One system on its own, in two arrangements: its relations and its lineage.
//
// Both place the very same tables, keyed by id, so switching between them moves tables instead of
// replacing a picture. Pure geometry in world units, and always the same answer for the same data.

import {alignSchemas, boundsOf} from "./layout.js";
import {placeOf} from "./model.js";

/** A table among its relations: a little larger than on the map, so long names fit on three lines. */
const CARD = {w: 25, h: 15.5};
const PITCH = {x: 35.5, y: 24.5};
/** Without any relation no line needs room between the tables, so the room goes to their names. */
const LOOSE = {pitch: {x: 35.5, y: 13.6}, head: 12.8, h: 11.2, gap: 2.4, pad: 2.6};
const HEAD = 9;
const INSET = 1.7;
export const PILL = {h: 6.3, gap: 1.2};
const TRAY = {w: 9, h: 5.8, gap: 1.8};
const OUTSIDE_LIMIT = 48;

const keyOf = object => `${object.graph}\u0000${object.namespace}`;

/** The system a graph belongs to. With one database the whole scope is the system: its cards are only schemas. */
export function systemOfGraph(model, graph) {
  if (model.single) return model.title;
  return [...model.objects.values()].find(object => object.graph === graph)?.territory || null;
}

/** The tables of a system, or of one of its databases, and what is recorded about them. */
export function systemOf(model, id, graph = "") {
  const all = model.single ? (id === model.title ? [...model.objects.values()].filter(item => !item.external).map(item => item.id) : null)
    : model.territories.get(id)?.tables;
  if (!all?.length) return null;
  const databases = new Map();
  for (const table of all) {
    const name = model.objects.get(table).graph;
    databases.set(name, (databases.get(name) || 0) + 1);
  }
  const ids = databases.has(graph) && databases.size > 1 ? all.filter(table => model.objects.get(table).graph === graph) : all;
  const inside = new Set(ids);
  return {
    id, graph: ids === all ? "" : graph, ids, inside, total: all.length,
    databases: [...databases].map(([name, count]) => ({graph: name, count, name: name.slice(model.prefix.length)})),
    joins: model.joins.filter(join => inside.has(join.source) && inside.has(join.target)),
    flows: model.flows.filter(flow => inside.has(flow.source) || inside.has(flow.target)),
    layers: (model.layers || []).filter(layer => ids.some(table => model.objects.get(table).graph === layer.graph)),
  };
}

export function schemasOf(model, ids) {
  const groups = new Map();
  for (const id of ids) {
    const object = model.objects.get(id);
    const key = keyOf(object);
    if (!groups.has(key)) groups.set(key, {key, label: placeOf(model, object), engine: object.engine, territory: object.territory, ids: []});
    groups.get(key).ids.push(id);
  }
  return [...groups.values()];
}

// ---------- relations: schemas as cards, related tables close together ----------

export function layoutRelations(model, system, aspect = 1.6) {
  const pairs = new Map();
  for (const {source, target} of system.joins) pairs.set(source < target ? `${source}\u0001${target}` : `${target}\u0001${source}`, [source, target]);
  const near = new Map(system.ids.map(id => [id, []]));
  for (const [source, target] of pairs.values()) { near.get(source).push(target); near.get(target).push(source); }
  const cards = schemasOf(model, system.ids).map(group => {
    const linked = group.ids.filter(id => near.get(id).length).length;
    return {...group, linked, cells: group.ids.length + (linked > 3 ? Math.ceil(linked * 0.26) : 0)};
  });
  const {pitch, head} = pairs.size ? {pitch: PITCH, head: HEAD} : LOOSE;
  const plan = placeCards(cards, [...pairs.values()], aspect, pitch, head);
  const cell = placeTables(model, cards, near, plan);
  dropEmptyLines(cards, cell, plan, near);
  const lattice = buildLattice(plan, pitch, head);
  const frames = new Map(cards.map(card => [card.key, {
    key: card.key, label: card.label, engine: card.engine, ids: card.ids, territory: card.territory, outside: false,
    x: lattice.x(card.c * 2) + INSET, y: lattice.y(card.r * 2) + INSET,
    w: card.w * pitch.x - INSET * 2, h: lattice.y((card.r + card.h) * 2) - lattice.y(card.r * 2) - INSET * 2,
  }]));
  const tiles = new Map();
  for (const card of cards) for (const id of card.ids) {
    const [c, r] = cell.get(id);
    if (pairs.size) { tiles.set(id, {id, x: lattice.x(c * 2 + 1) - CARD.w / 2, y: lattice.y(r * 2 + 1) - CARD.h / 2, w: CARD.w, h: CARD.h}); continue; }
    const frame = frames.get(card.key);
    const w = (frame.w - LOOSE.pad * 2 + LOOSE.gap) / card.w - LOOSE.gap;
    tiles.set(id, {id, x: frame.x + LOOSE.pad + (c - card.c) * (w + LOOSE.gap), y: lattice.y((r + 1) * 2) - INSET - LOOSE.pad - LOOSE.h, w, h: LOOSE.h});
  }
  const routes = routeJoins(system.joins, cell, lattice, tiles);
  return {kind: "relations", tiles, frames, routes, flows: [], notes: [], bounds: boundsOf([...frames.values()], 2)};
}

/** Rows of cards that all span the full width. Related schemas end up next to each other. */
function placeCards(cards, pairs, aspect, pitch, head) {
  const total = cards.reduce((sum, card) => sum + card.cells, 0);
  const at = new Map(cards.flatMap((card, index) => card.ids.map(id => [id, index])));
  const weight = cards.map(() => cards.map(() => 0));
  let links = 0;
  for (const [source, target] of pairs) {
    const [a, b] = [at.get(source), at.get(target)];
    if (a !== b) { weight[a][b] += 1; weight[b][a] += 1; links += 1; }
  }
  const ideal = Math.sqrt(total * aspect * pitch.y / pitch.x);
  let best = null;
  const consider = (rows, width) => {
    const heights = rows.map(row => {
      let cells = 0;
      for (const index of row) cells += cards[index].cells;
      for (let height = Math.max(1, Math.ceil(cells / width)); ; height += 1) {
        let need = 0;
        for (const index of row) need += Math.ceil(cards[index].cells / height);
        if (need <= width) return height;
      }
    });
    const wide = width * pitch.x;
    const tall = heights.reduce((sum, value) => sum + value, 0) * pitch.y + rows.length * head;
    // How much smaller everything gets than in a window filled without any loss.
    const loss = Math.log(Math.max(wide / aspect, tall) / Math.sqrt(total * pitch.x * pitch.y / aspect)) * 4;
    if (best && loss >= best.cost) return;
    let r = 0;
    let shape = 0;
    const spots = [];
    rows.forEach((row, line) => {
      const height = heights[line];
      const widths = row.map(index => Math.ceil(cards[index].cells / height));
      for (let spare = width - widths.reduce((sum, value) => sum + value, 0); spare > 0; spare -= 1) {
        let tight = 0;
        row.forEach((index, place) => { if (cards[index].cells / widths[place] > cards[row[tight]].cells / widths[tight]) tight = place; });
        widths[tight] += 1;
      }
      let c = 0;
      row.forEach((index, place) => {
        spots[index] = {c, r, w: widths[place], h: height};
        shape += Math.abs(Math.log(widths[place] * pitch.x / (height * pitch.y)));
        c += widths[place];
      });
      r += height;
    });
    let far = 0;
    for (let a = 0; a < cards.length; a += 1) for (let b = a + 1; b < cards.length; b += 1) {
      if (!weight[a][b]) continue;
      const [p, q] = [spots[a], spots[b]];
      far += weight[a][b] * Math.hypot((p.c + p.w / 2 - q.c - q.w / 2) * pitch.x, (p.r + p.h / 2 - q.r - q.h / 2) * pitch.y);
    }
    const empty = pairs.length ? 0 : (width * r - total) / total; // no line will ever use the free places
    const cost = loss + (links ? far / links / Math.sqrt(wide * tall) * 1.8 : 0) + shape / cards.length * 0.9 + empty * 1.5;
    if (!best || cost < best.cost - 1e-9) best = {cost, spots, width, height: r};
  };
  const widest = Math.max(1, Math.round(ideal) + 3);
  for (const order of orders(cards, weight)) {
    for (let mask = 0; mask < 2 ** Math.min(11, order.length - 1); mask += 1) {
      const rows = [[order[0]]];
      for (let index = 1; index < order.length; index += 1) {
        if (index > 11 ? index % 4 === 0 : mask >> (index - 1) & 1) rows.push([order[index]]); else rows[rows.length - 1].push(order[index]);
      }
      for (let width = Math.max(1, Math.max(...rows.map(row => row.length)), Math.round(ideal) - 3); width <= Math.max(widest, order.length > 11 ? 12 : 0); width += 1) consider(rows, width);
    }
  }
  best.spots.forEach((spot, index) => Object.assign(cards[index], spot));
  return {width: best.width, height: best.height, starts: new Set(best.spots.map(spot => spot.r))};
}

/** Every order of a few schemas; for many, one that starts with the largest and follows the links. */
function orders(cards, weight) {
  const indexes = cards.map((_card, index) => index);
  if (cards.length <= 5) {
    const all = [];
    const walk = (done, rest) => {
      // The reverse order is the same picture seen in a mirror.
      if (!rest.length) { if (done[0] <= done[done.length - 1]) all.push(done); return; }
      rest.forEach((item, at) => walk([...done, item], rest.filter((_other, other) => other !== at)));
    };
    walk([], indexes);
    return all;
  }
  const bySize = [...indexes].sort((a, b) => cards[b].cells - cards[a].cells || cards[a].label.localeCompare(cards[b].label));
  const chain = [bySize[0]];
  while (chain.length < cards.length) {
    const rest = bySize.filter(index => !chain.includes(index));
    const pull = index => chain.reduce((sum, other, at) => sum + weight[index][other] * (at + 1), 0);
    chain.push(rest.reduce((a, b) => (pull(b) > pull(a) ? b : a)));
  }
  return [chain, bySize];
}

/** Doubled coordinates: odd numbers are the middle of a table, even numbers the gap between two. */
function buildLattice({width, height, starts}, pitch, head) {
  const tops = [0];
  for (let row = 0; row < height; row += 1) tops.push(tops[row] + pitch.y + (starts.has(row) ? head : 0));
  return {
    width, height,
    x: at => at * pitch.x / 2,
    y: at => (at % 2 ? tops[(at + 1) / 2] - pitch.y / 2 : tops[at / 2]),
  };
}

/** Simulated annealing with a fixed seed: short connections, and the same picture every time. */
function placeTables(model, cards, near, plan) {
  const ids = cards.flatMap(card => card.ids.slice().sort((a, b) => near.get(b).length - near.get(a).length
    || model.objects.get(a).name.localeCompare(model.objects.get(b).name)));
  const index = new Map(ids.map((id, at) => [id, at]));
  const others = ids.map(id => near.get(id).map(other => index.get(other)));
  const home = ids.map(() => null);
  const core = ids.map(() => null);
  const place = new Int32Array(ids.length);
  const {width} = plan;
  const taken = new Int32Array(width * plan.height).fill(-1);
  const linked = near.size && [...near.values()].some(list => list.length);
  for (const card of cards) {
    const cells = [];
    for (let r = card.r; r < card.r + card.h; r += 1) for (let c = card.c; c < card.c + card.w; c += 1) cells.push(r * width + c);
    // Start from the middle outwards, so the best connected tables begin in the centre.
    if (linked) {
      const [mx, my] = [card.c + (card.w - 1) / 2, card.r + (card.h - 1) / 2];
      const off = cell => Math.hypot((cell % width - mx) * PITCH.x, (Math.floor(cell / width) - my) * PITCH.y);
      card.order = [...cells].sort((a, b) => off(a) - off(b) || a - b);
    } else card.order = cells;
    const centre = [card.c + (card.w - 1) / 2, card.r + (card.h - 1) / 2];
    let at = 0;
    for (const id of card.ids.slice().sort((a, b) => index.get(a) - index.get(b))) {
      const who = index.get(id);
      home[who] = cells; core[who] = centre; place[who] = card.order[at]; taken[card.order[at]] = who; at += 1;
    }
  }
  const cost = (who, cell, skip = -1, moved = -1) => {
    const c = cell % width;
    const r = Math.floor(cell / width);
    // A light pull to the middle of the card keeps loose tables from standing far off.
    let sum = Math.hypot((c - core[who][0]) * PITCH.x, (r - core[who][1]) * PITCH.y) * (others[who].length ? 0.12 : 0.6);
    for (const other of others[who]) {
      const at = other === skip ? moved : place[other];
      const dx = Math.abs(at % width - c);
      const dy = Math.abs(Math.floor(at / width) - r);
      // A straight neighbour needs no bend, a diagonal one does, and a far one crosses other lines.
      sum += dx * PITCH.x + dy * PITCH.y + (dx && dy ? 9 : 0) + (dx + dy > 2 ? 7 : 0) + (dx + dy > 4 ? 9 : 0);
    }
    return sum;
  };
  if (linked) {
    const random = seeded(7);
    const rounds = Math.min(70000, 1000 * ids.length);
    let heat = 70;
    const cool = (0.9 / heat) ** (1 / rounds);
    for (let round = 0; round < rounds; round += 1) {
      heat *= cool;
      const who = Math.floor(random() * ids.length);
      const cells = home[who];
      const goal = cells[Math.floor(random() * cells.length)];
      const from = place[who];
      if (goal === from) continue;
      const guest = taken[goal];
      let change = cost(who, goal, guest, from) - cost(who, from);
      if (guest >= 0) change += cost(guest, from, who, goal) - cost(guest, goal);
      if (change > 0 && random() >= Math.exp(-change / heat)) continue;
      place[who] = goal; taken[goal] = who; taken[from] = guest;
      if (guest >= 0) place[guest] = from;
    }
  }
  return new Map(ids.map((id, at) => [id, [place[at] % width, Math.floor(place[at] / width)]]));
}

/** A row or column of the lattice that no table uses would only make everything else smaller. */
function dropEmptyLines(cards, cell, plan, near) {
  for (const [axis, start, size, total] of [[0, "c", "w", "width"], [1, "r", "h", "height"]]) {
    for (let line = plan[total] - 1; line >= 0; line -= 1) {
      const across = cards.filter(card => card[start] <= line && line < card[start] + card[size]);
      if (across.some(card => card[size] < 2)) continue;
      const here = [...cell].filter(([_id, spot]) => spot[axis] === line);
      if (here.some(([id]) => near.get(id).length)) continue;
      // Tables without any relation give way when their card has room elsewhere.
      const moves = [];
      for (const [id] of here) {
        const card = cards.find(item => item.ids.includes(id));
        const taken = new Set([...cell.values(), ...moves.map(move => move[1])].map(String));
        for (let at = 0; at < card.w * card.h; at += 1) {
          const spot = [card.c + at % card.w, card.r + Math.floor(at / card.w)];
          if (spot[axis] !== line && !taken.has(String(spot))) { moves.push([id, spot]); break; }
        }
      }
      if (moves.length < here.length) continue;
      for (const [id, spot] of moves) cell.set(id, spot);
      for (const card of cards) if (across.includes(card)) card[size] -= 1; else if (card[start] > line) card[start] -= 1;
      for (const spot of cell.values()) if (spot[axis] > line) spot[axis] -= 1;
      plan[total] -= 1;
    }
  }
  plan.starts = new Set(cards.map(card => card.r));
}

function seeded(seed) {
  let state = seed;
  return () => {
    state = state + 0x6D2B79F5 | 0;
    let value = Math.imul(state ^ state >>> 15, 1 | state);
    value = value + Math.imul(value ^ value >>> 7, 61 | value) ^ value;
    return ((value ^ value >>> 14) >>> 0) / 4294967296;
  };
}

/**
 * Lines run through the gaps and never across a table. Everything that points at the same table
 * shares one trunk, which turns ninety foreign keys into a few readable strands.
 */
function routeJoins(joins, cell, lattice, tiles) {
  const wide = lattice.width * 2 + 1;
  const tall = lattice.height * 2 + 1;
  const node = ([c, r]) => (r * 2 + 1) * wide + c * 2 + 1;
  const tables = new Set([...cell.values()].map(node));
  const nets = new Map();
  for (const join of joins) {
    if (!nets.has(join.target)) nets.set(join.target, new Set());
    nets.get(join.target).add(join.source);
  }
  const span = (a, b) => Math.abs(cell.get(a)[0] - cell.get(b)[0]) * PITCH.x + Math.abs(cell.get(a)[1] - cell.get(b)[1]) * PITCH.y;
  const order = [...nets.keys()].sort((a, b) => nets.get(b).size - nets.get(a).size || (a < b ? -1 : 1));
  const usage = new Map();
  const trees = new Map();
  const mark = (tree, step) => {
    for (const [from, to] of tree.next) {
      const key = from < to ? from * 65536 + to : to * 65536 + from;
      usage.set(key, (usage.get(key) || 0) + step);
      const axis = Math.abs(from - to) === 1 ? 0 : 1;
      for (const point of [from, to]) usage.set(-(point * 2 + axis) - 1, (usage.get(-(point * 2 + axis) - 1) || 0) + step);
    }
  };
  for (let pass = 0; pass < (cell.size > 220 ? 1 : 2); pass += 1) {
    for (const target of order) {
      if (trees.has(target)) mark(trees.get(target), -1);
      const goal = node(cell.get(target));
      const tree = {next: new Map(), far: new Map([[goal, 0]])};
      const sources = [...nets.get(target)].sort((a, b) => span(a, target) - span(b, target) || (a < b ? -1 : 1));
      for (const source of sources) grow(tree, node(cell.get(source)), goal);
      trees.set(target, tree);
      mark(tree, 1);
    }
  }

  function grow(tree, start, goal) {
    const [sx, sy] = [start % wide, Math.floor(start / wide)];
    const [gx, gy] = [goal % wide, Math.floor(goal / wide)];
    const box = [Math.max(0, Math.min(sx, gx) - 7), Math.min(wide - 1, Math.max(sx, gx) + 7),
      Math.max(0, Math.min(sy, gy) - 7), Math.min(tall - 1, Math.max(sy, gy) + 7)];
    const cost = new Map([[start * 4, 0]]);
    const back = new Map();
    const heap = [[0, start, -1]];
    let best = null;
    while (heap.length) {
      const [spent, here, came] = pop(heap);
      if (best && spent >= best.total) break;
      if (came >= 0 && spent > cost.get(here * 4 + came)) continue;
      if (here !== start && tree.far.has(here) && (here === goal || !tables.has(here))) {
        const total = spent + tree.far.get(here) * 0.35;
        if (!best || total < best.total) best = {total, state: here * 4 + came};
        continue;
      }
      const x = here % wide;
      const y = Math.floor(here / wide);
      for (let way = 0; way < 4; way += 1) {
        if (came >= 0 && way === (came + 2) % 4) continue;
        const nx = x + (way === 0 ? 1 : way === 2 ? -1 : 0);
        const ny = y + (way === 1 ? 1 : way === 3 ? -1 : 0);
        if (nx < box[0] || nx > box[1] || ny < box[2] || ny > box[3]) continue;
        const next = ny * wide + nx;
        if (tables.has(next) && next !== goal) continue;
        const key = here < next ? here * 65536 + next : next * 65536 + here;
        const length = way % 2 ? Math.abs(lattice.y(ny) - lattice.y(y)) : PITCH.x / 2;
        const edge = nx === 0 || ny === 0 || nx === wide - 1 || ny === tall - 1 ? 3 : 0;
        const spentThere = spent + length + edge + (came >= 0 && way !== came ? 15 : 0) + (usage.get(key) || 0) * 8
          + (usage.get(-(next * 2 + (way % 2 ? 0 : 1)) - 1) || 0) * 3.5;
        const state = next * 4 + way;
        if (spentThere >= (cost.get(state) ?? Infinity)) continue;
        cost.set(state, spentThere);
        back.set(state, came < 0 ? -1 : here * 4 + came);
        push(heap, [spentThere, next, way]);
      }
    }
    if (!best) return;
    let state = best.state;
    let after = Math.floor(state / 4);
    while (back.has(state)) {
      const before = back.get(state);
      const point = before < 0 ? start : Math.floor(before / 4);
      const length = Math.abs(point - after) === 1 ? PITCH.x / 2 : PITCH.y / 2;
      if (!tree.next.has(point)) { tree.next.set(point, after); tree.far.set(point, tree.far.get(after) + length); }
      after = point;
      if (before < 0) break;
      state = before;
    }
  }

  // Strands of different trunks in the same gap get their own track.
  const runs = new Map();
  const runOf = new Map();
  order.forEach(target => {
    const lines = new Map();
    const touch = new Map();
    for (const [from, to] of trees.get(target).next) {
      const level = Math.abs(from - to) === 1;
      const line = level ? `h${Math.floor(from / wide)}` : `v${from % wide}`;
      const at = level ? Math.min(from, to) % wide : Math.floor(Math.min(from, to) / wide);
      if (!lines.has(line)) lines.set(line, []);
      lines.get(line).push(at);
      for (const [point, other] of [[from, to], [to, from]]) touch.set(point, [...(touch.get(point) || []), other]);
    }
    for (const [line, list] of lines) {
      list.sort((a, b) => a - b);
      let run = null;
      for (const at of list) {
        if (run && at === run.b) run.b = at + 1; else {
          run = {line, a: at, b: at + 1, target, lean: 0};
          if (!runs.has(line)) runs.set(line, []);
          runs.get(line).push(run);
        }
        runOf.set(`${target}\u0001${line}\u0001${at}`, run);
      }
    }
    for (const [line, list] of runs) for (const run of list) {
      if (run.target !== target) continue;
      const level = line[0] === "h";
      const fixed = Number(line.slice(1));
      for (let at = run.a; at <= run.b; at += 1) {
        const point = level ? fixed * wide + at : at * wide + fixed;
        for (const other of touch.get(point) || []) {
          if (level && Math.abs(other - point) !== 1) run.lean += Math.sign(other - point);
          if (!level && Math.abs(other - point) === 1) run.lean += Math.sign(other - point);
        }
      }
    }
  });
  for (const [line, list] of runs) {
    list.sort((a, b) => a.a - b.a || a.b - b.b);
    let cluster = [];
    let end = -Infinity;
    const settle = () => {
      const tracks = [];
      for (const run of [...cluster].sort((a, b) => a.lean - b.lean || a.a - b.a)) {
        let track = tracks.findIndex(others => others.every(other => other.b < run.a || other.a > run.b));
        if (track < 0) { track = tracks.length; tracks.push([]); }
        tracks[track].push(run);
        run.track = track;
      }
      const odd = Number(line.slice(1)) % 2;
      const room = line[0] === "h" ? (odd ? CARD.h * 0.62 : PITCH.y - CARD.h - 4) : (odd ? CARD.w * 0.62 : PITCH.x - CARD.w - 4);
      const step = tracks.length > 1 ? Math.min(2.1, room / (tracks.length - 1)) : 0;
      for (const run of cluster) run.shift = (run.track - (tracks.length - 1) / 2) * step;
    };
    for (const run of list) {
      if (run.a > end && cluster.length) { settle(); cluster = []; end = -Infinity; }
      cluster.push(run);
      end = Math.max(end, run.b);
    }
    if (cluster.length) settle();
  }

  const routes = new Map();
  for (const [target, sources] of nets) {
    const tree = trees.get(target);
    for (const source of sources) {
      const start = node(cell.get(source));
      const goal = node(cell.get(target));
      const path = [];
      let point = start;
      let line = "";
      while (point !== goal && tree.next.has(point)) {
        const to = tree.next.get(point);
        const level = Math.abs(to - point) === 1;
        const name = level ? `h${Math.floor(point / wide)}` : `v${point % wide}`;
        if (name !== line) {
          const at = level ? Math.min(point, to) % wide : Math.floor(Math.min(point, to) / wide);
          path.push({level, sign: Math.sign(to - point), run: runOf.get(`${target}\u0001${name}\u0001${at}`)});
          line = name;
        }
        point = to;
      }
      if (point !== goal || !path.length) continue;
      const fixed = part => (part.level ? lattice.y(Number(part.run.line.slice(1))) : lattice.x(Number(part.run.line.slice(1)))) + part.run.shift;
      const side = (tile, part, out) => (part.level
        ? [part.sign * out > 0 ? tile.x + tile.w : tile.x, fixed(part)] : [fixed(part), part.sign * out > 0 ? tile.y + tile.h : tile.y]);
      const points = [side(tiles.get(source), path[0], 1)];
      for (let at = 1; at < path.length; at += 1) {
        points.push(path[at].level ? [fixed(path[at - 1]), fixed(path[at])] : [fixed(path[at]), fixed(path[at - 1])]);
      }
      points.push(side(tiles.get(target), path[path.length - 1], -1));
      routes.set(`${source}\u0000${target}`, points);
    }
  }
  return routes;
}

function push(heap, item) {
  let at = heap.push(item) - 1;
  while (at) {
    const up = at - 1 >> 1;
    if (heap[up][0] <= item[0]) break;
    heap[at] = heap[up]; at = up;
  }
  heap[at] = item;
}

function pop(heap) {
  const top = heap[0];
  const item = heap.pop();
  if (!heap.length) return top;
  let at = 0;
  for (;;) {
    let down = at * 2 + 1;
    if (down >= heap.length) break;
    if (down + 1 < heap.length && heap[down + 1][0] < heap[down][0]) down += 1;
    if (heap[down][0] >= item[0]) break;
    heap[at] = heap[down]; at = down;
  }
  heap[at] = item;
  return top;
}

// ---------- lineage: the same tables from left to right, with what comes before and after ----------

export function layoutLineage(model, system, aspect = 1.6) {
  const {shown, flows, trimmed} = reach(model, system);
  const ids = [...shown];
  const edges = flows.map(flow => [flow.source, flow.target]);
  const rank = alignSchemas(model, ids, edges);
  const last = Math.max(0, ...rank.values());
  const columns = Array.from({length: ids.length ? last + 1 : 0}, () => []);
  // One block per schema and column; a schema that spans several columns keeps its name in each.
  const blocks = new Map();
  for (const id of ids) {
    const object = model.objects.get(id);
    const at = rank.get(id);
    const key = `${keyOf(object)}\u0000${at}`;
    if (!blocks.has(key)) {
      const outside = !system.inside.has(id);
      const block = {key, base: keyOf(object), column: at, outside, ids: [], territory: object.territory,
        label: outside ? object.territory || object.namespace || "Outside this graph" : placeOf(model, object),
        engine: outside ? (placeOf(model, object) === object.territory ? "" : placeOf(model, object)) : object.engine};
      blocks.set(key, block);
      columns[at].push(block);
    }
    blocks.get(key).ids.push(id);
  }
  // A connection that skips columns gets a lane between the blocks on its way.
  const steps = [];
  const lanes = new Map();
  const chains = new Map();
  for (const [source, target] of edges) {
    const chain = [source];
    for (let at = rank.get(source) + 1; at < rank.get(target); at += 1) {
      const lane = `\u0002${target}\u0000${at}`;
      if (!lanes.has(lane)) { lanes.set(lane, null); columns[at].push({key: lane, lane: true, ids: [lane]}); }
      chain.push(lane);
    }
    chain.push(target);
    for (let at = 1; at < chain.length; at += 1) steps.push([chain[at - 1], chain[at]]);
    if (chain.length > 2) chains.set(`${source}\u0000${target}`, chain.slice(1, -1));
  }
  orderBlocks(model, columns, steps);

  const heightOf = block => (block.lane ? 2.4 : HEAD + block.ids.length * (PILL.h + PILL.gap) - PILL.gap + 3.6);
  const tall = columns.map(list => list.reduce((sum, block) => sum + heightOf(block) + 5, -5));
  const height = Math.max(24, ...tall);
  const count = Math.max(1, columns.length);
  const wide = Math.max(height * aspect * 0.94, count * 50 + (count - 1) * 44);
  const pill = Math.min(64, Math.max(50, wide / (count + (count - 1) * 1.25)));
  const gap = count > 1 ? Math.min(130, Math.max(40, (wide - count * pill) / (count - 1))) : 0;
  const tiles = new Map();
  const frames = new Map();
  const named = new Set();
  columns.forEach((list, at) => {
    const x = at * (pill + gap);
    let y = -tall[at] / 2;
    for (const block of list) {
      const h = heightOf(block);
      if (block.lane) lanes.set(block.key, {x0: x - 3, x1: x + pill + 3, y: y + h / 2});
      else {
        const key = named.has(block.base) ? block.key : block.base;
        named.add(block.base);
        frames.set(key, {key, label: block.label, engine: block.engine, ids: block.ids, outside: block.outside,
          territory: block.territory, x: x - 3, y, w: pill + 6, h});
        block.ids.forEach((id, row) => tiles.set(id, {id, column: at, x, y: y + HEAD + row * (PILL.h + PILL.gap), w: pill, h: PILL.h}));
      }
      y += h + 5;
    }
  });
  const notes = [];
  const rest = system.ids.filter(id => !shown.has(id));
  if (rest.length && tiles.size) {
    placeRest(model, rest, tiles, frames, notes, count => `${count} ${count === 1 ? "table" : "tables"} without recorded lineage`);
  }
  const routes = new Map([...chains].map(([key, chain]) => [key, chain.map(lane => lanes.get(lane))]));
  return {kind: "lineage", tiles, frames, routes, flows, notes, trimmed,
    bounds: boundsOf([...frames.values(), ...tiles.values(), ...notes.map(note => ({...note, y: note.y - 4, h: 4}))], 3)};
}

/** Tables that have no part in an arrangement step back into a small tray, still within reach. */
export function placeRest(model, rest, tiles, frames, notes, words) {
  const main = boundsOf([...frames.values()]);
  const perRow = Math.max(6, Math.floor((main.w + TRAY.gap) / (TRAY.w + TRAY.gap)));
  const top = main.y + main.h + 17;
  const order = schemasOf(model, rest).flatMap(group => group.ids.sort((a, b) => model.objects.get(a).name.localeCompare(model.objects.get(b).name)));
  order.forEach((id, at) => tiles.set(id, {id, tray: true, column: 0, w: TRAY.w, h: TRAY.h,
    x: main.x + at % perRow * (TRAY.w + TRAY.gap), y: top + Math.floor(at / perRow) * (TRAY.h + TRAY.gap)}));
  notes.push({text: words(rest.length), x: main.x, y: top - 3.2, w: main.w});
}

/** The tables of the system that take part in a flow, plus every step before and after it, or as many as there is room for. */
function reach(model, system) {
  const own = system.ids.filter(id => model.up.has(id) || model.down.has(id));
  const walk = limit => {
    const found = new Set(own);
    let more = false;
    for (const [index, end] of [[model.up, "source"], [model.down, "target"]]) {
      let edge = own;
      for (let step = 0; step <= limit && edge.length; step += 1) {
        const next = new Set(edge.flatMap(id => (index.get(id) || []).map(flow => flow[end])).filter(id => !found.has(id)));
        if (step === limit) { more ||= next.size > 0; break; }
        for (const id of next) found.add(id);
        edge = [...next];
      }
    }
    return {found, more};
  };
  let result = walk(Infinity);
  for (let limit = 3; limit > 0 && result.found.size - own.length > OUTSIDE_LIMIT; limit -= 1) result = walk(limit);
  const {found, more} = result;
  return {shown: found, trimmed: more, flows: model.flows.filter(flow => found.has(flow.source) && found.has(flow.target))};
}

/** Blocks and the tables inside them follow their neighbours, which removes most crossings. */
export function orderBlocks(model, columns, steps, names = new Map()) {
  const near = new Map();
  for (const [source, target] of steps) {
    near.set(source, [...(near.get(source) || []), target]);
    near.set(target, [...(near.get(target) || []), source]);
  }
  const spot = new Map();
  const mark = list => {
    const all = list.flatMap(block => block.ids);
    all.forEach((id, at) => spot.set(id, (at + 0.5) / all.length));
  };
  const name = id => model.objects.get(id)?.label || names.get(id) || id;
  for (const list of columns) {
    for (const block of list) block.ids.sort((a, b) => name(a).localeCompare(name(b)));
    list.sort((a, b) => Number(Boolean(a.outside)) - Number(Boolean(b.outside)) || b.ids.length - a.ids.length || a.key.localeCompare(b.key));
    mark(list);
  }
  const mean = id => {
    const others = near.get(id);
    return others?.length ? others.reduce((sum, other) => sum + spot.get(other), 0) / others.length : spot.get(id);
  };
  for (let sweep = 0; sweep < 14; sweep += 1) {
    for (const list of sweep % 2 ? [...columns].reverse() : columns) {
      const weight = new Map(list.flatMap(block => block.ids.map(id => [id, mean(id)])));
      const middle = block => block.ids.reduce((sum, id) => sum + weight.get(id), 0) / block.ids.length;
      for (const block of list) block.ids.sort((a, b) => weight.get(a) - weight.get(b));
      list.sort((a, b) => middle(a) - middle(b));
      mark(list);
    }
  }
}
