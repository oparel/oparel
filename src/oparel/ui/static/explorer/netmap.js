// Draws the network on the canvas of the map. Everything here reads the camera, the colours and the
// table under the pointer from the map, so both pictures of the whole scope behave the same.

import {number, plural} from "./model.js";

const clamp = (low, value, high) => Math.min(high, Math.max(low, value));
const ramp = (low, high, value) => {
  const t = clamp(0, (value - low) / (high - low), 1);
  return t * t * (3 - 2 * t);
};
/** Width in pixels at which a dot unfolds into a card with a name. */
const UNFOLDS = [50, 84];
const LABELS = 160;
/** Tables leave one after the other, so the last one lands a little after the time of a single flight. */
export const LANDED = 1.18;

export const unfolded = (tile, k) => ramp(...UNFOLDS, tile.w * k);

/** The square a table fills as a dot; while tables fly between two pictures they start and end as one. */
export function dotOf(tile) {
  const size = tile.h * (tile.degree ? 0.9 : 1);
  return {x: tile.x + (tile.w - size) / 2, y: tile.y + (tile.h - size) / 2, w: size, h: size};
}

/** The table under the pointer. A small dot is still easy to meet, because the nearest one counts. */
export function hitNetwork(layout, camera, x, y) {
  const slack = 7 / camera.k;
  const card = layout.cards.find(field => Math.hypot(x - field.x - field.r, y - field.y - field.r) <= field.r + slack) || null;
  let tile = null;
  let best = Infinity;
  for (const item of card?.tiles.values() || []) {
    const [dx, dy] = [Math.abs(x - item.x - item.w / 2), Math.abs(y - item.y - item.h / 2)];
    const open = unfolded(item, camera.k) > 0.5;
    const away = open ? (dx <= item.w / 2 && dy <= item.h / 2 ? 0 : Infinity) : Math.hypot(dx, dy) - item.h / 2;
    if (away <= Math.min(slack, item.h) && away < best) { best = away; tile = item; }
  }
  return {card, tile};
}

export function drawFields(map, alpha) {
  const {ctx, camera, colors, layout} = map;
  ctx.fillStyle = colors.card;
  for (const field of layout.cards) {
    if (!map.onScreen(field, 20)) continue;
    ctx.globalAlpha = alpha * map.emphasis("cards", field.id);
    ctx.beginPath();
    ctx.arc(...camera.toScreen(field.x + field.r, field.y + field.r), field.r * camera.k, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.globalAlpha = 1;
}

/** Quiet lines go to the canvas in a few strokes, whatever their number; the ones in focus lie on top. */
export function drawLines(map, alpha) {
  const {ctx, camera, colors, layout} = map;
  const {k} = camera;
  const focus = map.focusLevel > 0 ? map.focus || map.lastFocus : null;
  const lit = line => Boolean(focus?.tables && (line.flows.some(flow => focus.flows.has(flow)) || line.joins.some(join => focus.joins.has(join))));
  const kinds = new Map();
  for (const line of layout.lines) {
    const [from, to] = [layout.tiles.get(line.source), layout.tiles.get(line.target)];
    const box = {x: Math.min(from.x, to.x), y: Math.min(from.y, to.y), w: Math.abs(from.x - to.x) + 60, h: Math.abs(from.y - to.y) + 60};
    if (!map.onScreen(box, 40)) continue;
    // A line is as present as the paler of its two tables; next to the path of a single table it steps back further.
    const strength = focus?.tables ? (map.dimmed(line.source) || map.dimmed(line.target) ? 0.3 : 1) * (1 - 0.78 * map.focusLevel)
      : Math.min(map.emphasis("tables", line.source), map.emphasis("tables", line.target));
    const key = `${lit(line)}|${line.flow}|${line.draft}|${strength.toFixed(2)}`;
    if (!kinds.has(key)) kinds.set(key, {lit: lit(line), flow: line.flow, draft: line.draft, strength, list: []});
    kinds.get(key).list.push([line, from, to]);
  }
  for (const kind of [...kinds.values()].sort((a, b) => Number(a.lit) - Number(b.lit) || Number(a.flow) - Number(b.flow))) {
    const weight = clamp(0.7, 1.5 * k, 2) * (kind.flow ? 1.3 : 1) * (kind.lit ? 1.35 : 1);
    ctx.globalAlpha = alpha * (kind.lit ? map.focusLevel : kind.strength);
    ctx.strokeStyle = kind.lit ? colors.ink : kind.flow ? colors["tile-strong"] : colors.edge;
    ctx.lineWidth = weight;
    // A dash that is as short as a dot says nothing, so it only appears once there is room for it.
    ctx.setLineDash(kind.draft && k > 0.55 ? [4.5 * weight, 3 * weight] : []);
    ctx.beginPath();
    const heads = [];
    for (const [line, from, to] of kind.list) {
      const [x0, y0] = camera.toScreen(from.x + from.w / 2, from.y + from.h / 2);
      const [x1, y1] = camera.toScreen(to.x + to.w / 2, to.y + to.h / 2);
      let [endX, endY] = [x1, y1];
      if (line.flow && k > 0.75) {
        const far = Math.hypot(x1 - x0, y1 - y0) || 1;
        const [dx, dy] = [(x1 - x0) / far, (y1 - y0) / far];
        const open = unfolded(to, k) > 0.4;
        const edge = open ? Math.min(to.w * k / 2 / Math.max(1e-6, Math.abs(dx)), to.h * k / 2 / Math.max(1e-6, Math.abs(dy))) : dotOf(to).h * k / 2;
        const tip = clamp(4.5, 5 * k, 8);
        heads.push([x1 - dx * (edge + 1), y1 - dy * (edge + 1), dx, dy, tip]);
        [endX, endY] = [x1 - dx * (edge + tip * 0.8), y1 - dy * (edge + tip * 0.8)];
      }
      if (line.half) ctx.moveTo((x0 + x1) / 2, (y0 + y1) / 2); else ctx.moveTo(x0, y0);
      ctx.lineTo(endX, endY);
    }
    ctx.stroke();
    for (const [x, y, dx, dy, tip] of heads) map.arrow(x, y, dx, dy, tip, ctx.strokeStyle);
  }
  ctx.setLineDash([]);
  ctx.globalAlpha = 1;
}

export function drawDots(map, alpha, holds) {
  const {ctx, camera, colors, layout} = map;
  const {k} = camera;
  const cards = [];
  const buckets = new Map();
  for (const tile of layout.tiles.values()) {
    if (holds(tile.id) || !map.onScreen(tile, 4)) continue;
    const open = unfolded(tile, k);
    if (open > 0) { cards.push([tile, open]); continue; }
    const tone = map.toneOf(tile.id);
    const strength = map.emphasis("tables", tile.id);
    const key = `${tone}|${strength.toFixed(2)}`;
    if (!buckets.has(key)) buckets.set(key, {tone, strength, list: []});
    buckets.get(key).list.push(tile);
  }
  for (const {tone, strength, list} of buckets.values()) {
    ctx.globalAlpha = alpha * strength;
    ctx.fillStyle = colors[tone];
    ctx.beginPath();
    for (const tile of list) {
      const [x, y] = camera.toScreen(tile.x + tile.w / 2, tile.y + tile.h / 2);
      const r = Math.max(0.7, dotOf(tile).h * k / 2);
      ctx.moveTo(x + r, y);
      ctx.arc(x, y, r, 0, Math.PI * 2);
    }
    ctx.fill();
  }
  for (const [tile, open] of cards) if (open < 1) unfold(map, tile, open, alpha); else map.drawFace(tile, alpha);
  if (map.focus?.id && !map.scene.active) ring(map, layout.tiles.get(map.focus.id));
  ctx.globalAlpha = 1;
}

/** Between dot and card: the round widens and turns pale, and its name comes last. */
function unfold(map, tile, open, alpha) {
  const {ctx, camera, colors, model} = map;
  const {k} = camera;
  const dot = dotOf(tile);
  const [x, y] = camera.toScreen(dot.x + (tile.x - dot.x) * open, dot.y + (tile.y - dot.y) * open);
  const [w, h] = [(dot.w + (tile.w - dot.w) * open) * k, (dot.h + (tile.h - dot.h) * open) * k];
  const strength = map.emphasis("tables", tile.id) * alpha;
  const corner = h / 2 + (Math.min(clamp(5, 1.35 * k, 18), h * 0.36) - h / 2) * open;
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, corner);
  ctx.globalAlpha = strength;
  ctx.fillStyle = colors.face;
  ctx.fill();
  ctx.globalAlpha = strength * (1 - open);
  ctx.fillStyle = colors[map.toneOf(tile.id)];
  ctx.fill();
  ctx.globalAlpha = strength;
  ctx.lineWidth = 1;
  ctx.strokeStyle = map.toneOf(tile.id) === "alert" ? colors.alert : tile.flowing ? colors["tile-strong"] : colors.line;
  ctx.stroke();
  map.drawText(model.objects.get(tile.id), x, y, w, h, strength * ramp(0.55, 1, open));
}

function ring(map, tile) {
  if (!tile || unfolded(tile, map.camera.k) > 0.5) return;
  const {ctx, camera, colors} = map;
  ctx.globalAlpha = map.focusLevel;
  ctx.strokeStyle = colors.ink;
  ctx.lineWidth = 1.75;
  ctx.beginPath();
  ctx.arc(...camera.toScreen(tile.x + tile.w / 2, tile.y + tile.h / 2), dotOf(tile).h * camera.k / 2 + 3, 0, Math.PI * 2);
  ctx.stroke();
}

/**
 * Names as on a street map: the systems first, then the tables with the most connections, and more
 * of them the closer one looks. A name that would cover another one waits for the next step.
 */
export function drawNames(map, alpha) {
  const {ctx, camera, colors, layout, model} = map;
  const {k} = camera;
  const used = [];
  const free = box => used.every(item => box.x + box.w < item.x || item.x + item.w < box.x || box.y + box.h < item.y || item.y + item.h < box.y);
  ctx.textAlign = "center";
  ctx.textBaseline = "alphabetic";
  ctx.lineJoin = "round";
  for (const field of [...layout.cards].sort((a, b) => b.r - a.r)) {
    if (!map.onScreen(field, 60)) continue;
    const size = clamp(11.5, 10.5 + field.r * k * 0.022, 17);
    const [middle, y] = camera.toScreen(field.x + field.r, field.y);
    const count = camera.view.w < 640 ? "" : number(field.count);
    const w = map.width(field.name, 600, size) + (count ? map.width(count, 400, size * 0.92) + 7 : 0);
    // A round at the edge of the window keeps its whole name inside.
    const x = middle > 0 && middle < camera.view.w ? clamp(w / 2 + 8, middle, camera.view.w - w / 2 - 8) : middle;
    // Above its round, or below when something else is written there already.
    const under = y + field.h * k + size + 3;
    const base = [y - 6, under].find(at => free({x: x - w / 2 - 3, y: at - size + 1, w: w + 6, h: size + 6}));
    if (base === undefined) continue;
    used.push({x: x - w / 2 - 3, y: base - size + 1, w: w + 6, h: size + 6});
    ctx.globalAlpha = alpha * map.emphasis("cards", field.id);
    ctx.textAlign = "left";
    ctx.lineWidth = 4;
    ctx.strokeStyle = colors.bg;
    map.font(600, size);
    ctx.strokeText(field.name, x - w / 2, base);
    ctx.fillStyle = colors.ink;
    ctx.fillText(field.name, x - w / 2, base);
    map.font(400, size * 0.92);
    ctx.fillStyle = colors.faint;
    ctx.fillText(count, x + w / 2 - map.width(count, 400, size * 0.92), base);
  }
  ctx.textAlign = "center";
  const focus = map.focusLevel > 0.4 ? map.focus : null;
  // From far away a hub has more neighbours than there is room for names, so the busiest speak for the rest.
  const near = focus?.tables ? layout.named.filter(id => focus.tables.has(id)) : null;
  const most = near && k < 0.6 ? 9 : LABELS;
  if (!map.tip.hidden && map.tipBox) used.push(map.tipBox);
  let drawn = 0;
  for (const id of near || layout.named) {
    if (drawn >= most) break;
    const tile = layout.tiles.get(id);
    if (!tile || !map.onScreen(tile) || id === focus?.id) continue;
    const r = dotOf(tile).h * k / 2;
    const open = unfolded(tile, k);
    const field = layout.cardById.get(tile.card);
    const hub = field.hubs.has(id) && field.r * k > 55;
    if (open > 0.6 || (!near && !hub && r < 5.6)) continue;
    const size = clamp(10, 8.6 + r * 0.22, 12.5);
    const name = model.objects.get(id).name;
    const w = map.width(name, 500, size);
    const [x, y] = camera.toScreen(tile.x + tile.w / 2, tile.y + tile.h / 2);
    const box = {x: x - w / 2 - 2, y: y + r + 2, w: w + 4, h: size + 3};
    if (w > 190 || !free(box)) continue;
    used.push(box);
    drawn += 1;
    ctx.globalAlpha = alpha * (1 - open) * (near ? map.focusLevel : (hub ? 1 : ramp(5.6, 7, r)) * map.emphasis("tables", id) * (1 - map.focusLevel * 0.6));
    ctx.lineWidth = 3;
    ctx.strokeStyle = colors.card;
    map.font(500, size);
    ctx.strokeText(name, x, y + r + size + 1);
    ctx.fillStyle = near ? colors.ink : colors.muted;
    ctx.fillText(name, x, y + r + size + 1);
  }
  ctx.globalAlpha = 1;
  ctx.textAlign = "left";
}

/** One frame of the way between two pictures: cards give way to rounds, boxes to dots, or back. */
export function drawFlight(map, before, t) {
  const {ctx, camera, colors, layout} = map;
  const forth = layout.kind === "network";
  const [cards, net] = forth ? [before, layout] : [layout, before];
  const paper = forth ? 1 - ramp(0, 0.4, t) : ramp(0.55, 1.1, t);
  ctx.globalAlpha = 1;
  map.layout = net;
  drawFields(map, forth ? ramp(0.5, 1.1, t) : 1 - ramp(0, 0.35, t));
  drawLines(map, forth ? ramp(0.72, 1.15, t) : 1 - ramp(0, 0.2, t));
  map.layout = cards;
  map.placeTitles(cards.cards);
  for (const card of cards.cards) if (map.onScreen(card, 40)) map.drawCard(card, paper);
  map.layout = layout;
  // Tables leave one after the other from left to right, so the eye can follow a crowd.
  const span = before.bounds;
  const buckets = new Map();
  for (const [id, tile] of layout.tiles) {
    const from = forth ? before.tiles.get(id) : dotOf(before.tiles.get(id));
    const to = forth ? dotOf(tile) : tile;
    const own = clamp(0, t - (from.x - span.x) / span.w * (LANDED - 1), 1);
    const at = 1 - (1 - own ** 1.6) ** 3;
    const box = {x: from.x + (to.x - from.x) * at, y: from.y + (to.y - from.y) * at, w: from.w + (to.w - from.w) * at, h: from.h + (to.h - from.h) * at};
    if (!map.onScreen(box, 4)) continue;
    const key = `${map.toneOf(id)}|${map.emphasis("tables", id)}`;
    if (!buckets.has(key)) buckets.set(key, []);
    buckets.get(key).push([box, forth ? at : 1 - at]);
  }
  for (const [key, list] of buckets) {
    const [tone, alpha] = key.split("|");
    ctx.globalAlpha = Number(alpha);
    ctx.fillStyle = colors[tone];
    ctx.beginPath();
    for (const [box, round] of list) {
      const [x, y] = camera.toScreen(box.x, box.y);
      const [w, h] = [box.w * camera.k, box.h * camera.k];
      const corner = 2.2 * camera.k * (1 - round) + h / 2 * round;
      if (corner < 0.8) ctx.rect(x, y, w, h); else ctx.roundRect(x, y, w, h, corner);
    }
    ctx.fill();
  }
  if (forth) drawNames(map, ramp(0.8, 1.15, t));
  else for (const card of cards.cards) if (map.onScreen(card, 40)) map.drawCardTitle(card, paper);
  ctx.globalAlpha = 1;
}

/** What the tip says about a table in the network, or about a whole system. */
export function describeNetwork(map, card, tile) {
  const {model} = map;
  if (!tile) {
    const engines = card.engines.length > 2 ? plural(card.engines.length, "source") : card.engines.join(", ");
    return {title: card.name, lines: [`${plural(card.count, "table")}${engines ? ` in ${engines}` : ""}`,
      !card.linked ? "No connections recorded" : card.linked === card.count ? "All of them connected" : `${number(card.linked)} of them connected`]};
  }
  const object = model.objects.get(tile.id);
  const flows = [[model.up, "built from", "source"], [model.down, "feeds", "target"]].map(([index, words, end]) => {
    const count = new Set((index.get(tile.id) || []).map(flow => flow[end])).size;
    return count ? `${words} ${plural(count, "table")}` : "";
  });
  const joined = new Set((model.joined.get(tile.id) || []).flatMap(join => [join.source, join.target])).size - 1;
  const words = [...flows, joined > 0 ? `joined with ${number(joined)}` : ""].filter(Boolean).join(", ") || "no connections recorded";
  return {title: object.label, lines: [words[0].toUpperCase() + words.slice(1)]};
}
