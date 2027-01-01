// A system opened up. Its tables leave their place on the map, arrange themselves by relations, by
// lineage or around the semantic layers that describe them, and glide from one arrangement to the other. Every table keeps its identity on the
// way: a box is never swapped for another one, so the eye can follow it.

import {layoutLineage, layoutRelations, systemOf} from "./arrange.js";
import {boundsOf} from "./layout.js";
import {plural, traceFlow} from "./model.js";
import {layoutSemantics} from "./semantics.js";

const TIME = 780;
const WAVE = 170;
const clamp = (low, value, high) => Math.min(high, Math.max(low, value));
const mix = (from, to, at) => from + (to - from) * at;
const smooth = (low, high, value) => {
  const t = clamp(0, (value - low) / (high - low), 1);
  return t * t * (3 - 2 * t);
};
/** A soft start and a long, quiet arrival. */
const glide = t => 1 - (1 - t ** 1.6) ** 3;
const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const shifted = (box, dx) => ({x: box.x + dx, y: box.y, w: box.w, h: box.h});
const LAYOUTS = {relations: layoutRelations, lineage: layoutLineage, semantics: layoutSemantics};
/** What an arrangement is made of; without any of it the tables keep standing by their relations. */
const materialOf = (system, kind) => ({relations: system.joins, lineage: system.flows, semantics: system.layers}[kind]);
const middle = box => [box.x + box.w / 2, box.y + box.h / 2];

/** Moves an arrangement so that its middle lies on a point of the map. */
function moveTo(plan, [x, y]) {
  const [dx, dy] = [x - plan.bounds.x - plan.bounds.w / 2, y - plan.bounds.y - plan.bounds.h / 2];
  if (Math.abs(dx) + Math.abs(dy) < 1e-6) return plan;
  for (const box of [plan.bounds, ...plan.tiles.values(), ...plan.frames.values(), ...plan.notes]) { box.x += dx; box.y += dy; }
  for (const [key, route] of plan.routes) {
    plan.routes.set(key, route.map(part => (Array.isArray(part) ? [part[0] + dx, part[1] + dy] : {...part, x0: part.x0 + dx, x1: part.x1 + dx, y: part.y + dy})));
  }
  return plan;
}

export class SystemScene {
  constructor(map) {
    this.map = map;
    this.reset();
  }

  reset() {
    clearTimeout(this.warming);
    this.system = null;
    this.plan = null;
    this.open = false;
    this.level = 0;
    this.veil = null;
    this.actors = new Map();
    this.frames = new Map();
    this.layers = [];
    this.plans = new Map();
    this.traces = new Map();
    this.moving = false;
  }

  /** Something of the scene is on screen, be it only on its way out. */
  get active() { return this.open || this.actors.size > 0; }

  /** The chosen arrangement has nothing to show, which the page says in a line of its own. */
  get missing() { return this.open && !materialOf(this.system, this.kind).length; }

  planFor(system, kind) {
    const {w, h} = this.map.camera.view;
    const aspect = clamp(0.55, Math.round((w - 60) / Math.max(200, h - 110) * 5) / 5, 2.4);
    const key = `${system.id}|${system.graph}|${kind}|${aspect}`;
    if (!this.plans.has(key)) {
      this.plans.set(key, LAYOUTS[kind](this.map.model, system, aspect));
    }
    return this.plans.get(key);
  }

  /** Works out the arrangements while nothing moves, so a click answers with movement at once. */
  warm(id, graph = "", wait = 260) {
    clearTimeout(this.warming);
    this.warming = setTimeout(() => {
      const {model, camera} = this.map;
      if (this.moving || camera.moving) return;
      const system = systemOf(model, model.single ? model.title : id, graph);
      if (system?.joins.length) this.planFor(system, "relations");
      if (system?.flows.length) this.planFor(system, "lineage");
      if (system?.layers.length) this.planFor(system, "semantics");
    }, wait);
  }

  show(id, graph, kind, {animate = true} = {}) {
    const system = systemOf(this.map.model, id, graph);
    if (!system) return false;
    // Without any lineage or layer there is nothing to line up: the tables stay where they are.
    // It opens where the system stands on the map, so the way in and out is one straight movement.
    const card = this.map.layout.cardById?.get(id);
    if (!this.open || this.system.id !== id) this.place = card ? middle(card) : [0, 0];
    const plan = moveTo(this.planFor(system, materialOf(system, kind).length ? kind : "relations"), this.place);
    const same = this.open && this.plan === plan;
    this.system = system;
    this.kind = kind;
    if (same) return true;
    this.refs = new Map();
    for (const join of system.joins) {
      if (!this.refs.has(join.source)) this.refs.set(join.source, new Map());
      const target = this.map.model.objects.get(join.target).name;
      for (const field of join.from) this.refs.get(join.source).set(field, target);
    }
    if (!this.active) this.seed(plan, system);
    this.plan = plan;
    this.open = true;
    this.traces.clear();
    this.arrange(plan.tiles, plan.frames, animate);
    return true;
  }

  /** Another window size may suit another shape; the tables then simply stand there. */
  refit() {
    this.show(this.system.id, this.system.graph, this.kind, {animate: false});
    this.map.camera.bounds = this.plan.bounds;
  }

  hide({animate = true} = {}) {
    if (!this.open) return;
    this.open = false;
    this.plan = null;
    const tiles = new Map(this.system.ids.map(id => [id, this.map.standing(id)]));
    this.arrange(tiles, new Map(), animate);
  }

  /** The tables start exactly where the map shows them. */
  seed(plan, system) {
    this.actors.clear(); this.frames.clear(); this.layers = [];
    for (const id of system.ids) {
      const box = shifted(this.map.standing(id), 0);
      this.actors.set(id, {id, ...box, a: 1, from: box, to: box, turn: 1});
    }
  }

  arrange(tiles, frames, animate) {
    const now = performance.now();
    const still = !animate || reduced();
    const start = still ? now - 1e6 : now;
    const target = boundsOf([...tiles.values()]);
    const columns = this.open && this.plan.kind !== "relations";
    const wave = box => (still ? 0 : columns ? clamp(0, this.plan.kind === "lineage" ? (box.x - target.x) / target.w : (box.y - target.y) / target.h, 1)
      : Math.hypot((box.x + box.w / 2 - target.x - target.w / 2) / target.w, (box.y + box.h / 2 - target.y - target.h / 2) / target.h) * 1.3) * WAVE;
    for (const [id, to] of tiles) {
      const actor = this.actors.get(id);
      const guest = !this.system.inside.has(id);
      if (actor) {
        Object.assign(actor, {term: to.term, side: to.side, from: {x: actor.x, y: actor.y, w: actor.w, h: actor.h}, to, a0: actor.a, a1: 1, start, delay: wave(to), guest, tray: to.tray, turn: 0});
      } else {
        // A term comes out of the tables it is about; a table from outside comes in from its side.
        const from = shifted(to, to.term ? to.side * -34 : to.x + to.w / 2 < target.x + target.w * 0.35 ? -26 : 26);
        this.actors.set(id, {id, term: to.term, side: to.side, ...from, a: 0, from, to, a0: 0, a1: 1, start, delay: wave(to) + (still ? 0 : 120), guest, tray: to.tray, turn: 0});
      }
    }
    for (const actor of this.actors.values()) {
      if (tiles.has(actor.id)) continue;
      const here = {x: actor.x, y: actor.y, w: actor.w, h: actor.h};
      Object.assign(actor, {from: here, to: shifted(here, actor.term ? actor.side * -26 : actor.x > target.x + target.w / 2 ? 18 : -18), a0: actor.a, a1: 0, start, delay: 0, guest: true, turn: 0});
    }
    // A card starts as the outline of its tables and ends as one, so it carries them along.
    const around = (ids, end) => {
      const boxes = ids.map(id => this.actors.get(id)).filter(Boolean).map(actor => actor[end]);
      return boxes.length ? boundsOf(boxes, 1) : null;
    };
    for (const [key, to] of frames) {
      const frame = this.frames.get(key);
      const from = frame ? {x: frame.x, y: frame.y, w: frame.w, h: frame.h} : around(to.ids, "from") || to;
      this.frames.set(key, {...to, ...from, key, from, to, a: frame?.a || 0, a0: frame?.a || 0, a1: 1, start, delay: still ? 0 : 40, solid: frame?.solid ?? (to.outside ? 0 : 1), s0: frame?.solid ?? (to.outside ? 0 : 1)});
    }
    for (const [key, frame] of this.frames) {
      if (frames.has(key)) continue;
      const here = {x: frame.x, y: frame.y, w: frame.w, h: frame.h};
      Object.assign(frame, {from: here, to: around(frame.ids, "to") || here, a0: frame.a, a1: 0, start, delay: 0, s0: frame.solid, gone: true});
    }
    for (const layer of this.layers) Object.assign(layer, {v0: layer.value, v1: 0, start, delay: 0, time: 230});
    if (this.open) this.layers.push({plan: this.plan, joins: this.plan.kind === "relations" ? this.strands() : null, value: 0, v0: 0, v1: 1, start, delay: still ? 0 : columns ? 380 : 330, time: columns ? 720 : 520});
    this.veil = {from: this.level, to: this.open ? 1 : 0, start, delay: this.open || still ? 0 : 60, time: this.open ? 420 : 480};
    this.moving = true;
    this.step(now);
  }

  /** Lines that point at the same table form one strand; lines nobody confirmed stay separate. */
  strands() {
    const groups = new Map();
    const seen = new Set();
    for (const join of this.system.joins) {
      const key = `${join.source}\u0000${join.target}`;
      const route = this.plan.routes.get(key);
      if (!route || seen.has(key)) continue;
      seen.add(key);
      const name = `${join.target}|${join.proposed}`;
      if (!groups.has(name)) groups.set(name, {target: join.target, proposed: join.proposed, lines: []});
      groups.get(name).lines.push({key, source: join.source, target: join.target, route});
    }
    return [...groups.values()];
  }

  step(now) {
    if (!this.moving) return;
    let busy = false;
    const time = item => {
      const t = clamp(0, (now - item.start - item.delay) / TIME, 1);
      if (t < 1) busy = true;
      return t;
    };
    for (const actor of this.actors.values()) {
      const t = time(actor);
      const at = glide(t);
      for (const key of ["x", "y", "w", "h"]) actor[key] = mix(actor.from[key], actor.to[key], at);
      actor.a = actor.a1 ? mix(actor.a0, 1, smooth(0.12, 0.6, t)) : mix(actor.a0, 0, smooth(0, 0.34, t));
      actor.turn = t;
      if (!actor.a1 && t >= 1) this.actors.delete(actor.id);
    }
    for (const [key, frame] of this.frames) {
      const t = time(frame);
      const at = glide(t);
      for (const side of ["x", "y", "w", "h"]) frame[side] = mix(frame.from[side], frame.to[side], at);
      frame.a = frame.a1 ? mix(frame.a0, 1, smooth(0, 0.36, t)) : mix(frame.a0, 0, smooth(0.1, 0.55, t));
      frame.solid = mix(frame.s0, frame.outside ? 0 : 1, at);
      if (!frame.a1 && t >= 1) this.frames.delete(key);
    }
    for (const layer of this.layers) {
      const t = clamp(0, (now - layer.start - layer.delay) / layer.time, 1);
      layer.value = mix(layer.v0, layer.v1, t);
      if (t < 1) busy = true;
    }
    this.layers = this.layers.filter(layer => layer.v1 || layer.value > 0);
    if (this.veil) {
      const t = clamp(0, (now - this.veil.start - this.veil.delay) / this.veil.time, 1);
      this.level = mix(this.veil.from, this.veil.to, smooth(0, 1, t));
      if (t < 1) busy = true;
    }
    if (!busy) {
      this.moving = false;
      if (this.open) this.warm(this.system.id, this.system.graph);
      else { this.level = 0; this.actors.clear(); this.frames.clear(); this.layers = []; this.system = null; }
    }
  }

  holds(id) { return this.actors.size > 0 && this.actors.has(id) && !this.actors.get(id).guest; }

  hit(x, y) {
    const inside = (box, slack = 0) => x >= box.x - slack && x <= box.x + box.w + slack && y >= box.y - slack && y <= box.y + box.h + slack;
    for (const actor of this.actors.values()) if (actor.a > 0.5 && inside(actor, actor.tray ? 0.9 : 0.3)) return {tile: actor};
    for (const frame of this.frames.values()) if (frame.a > 0.5 && frame.outside && inside(frame)) return {frame};
    return {};
  }

  /** What belongs to one table here: its joins in the relations, its way in the lineage. */
  focusOf(id) {
    if (!this.traces.has(id)) {
      const {model} = this.map;
      let focus;
      if (this.plan.kind === "relations") {
        const joins = new Set(this.system.joins.filter(join => join.source === id || join.target === id));
        focus = {key: id, id, joins, flows: new Set(), tables: new Set([id, ...[...joins].flatMap(join => [join.source, join.target])]),
          lines: new Set([...joins].map(join => `${join.source}\u0000${join.target}`))};
      } else if (this.plan.kind === "semantics") {
        const links = this.plan.links.filter(link => link.term === id || link.table === id);
        focus = {key: id, id, joins: new Set(), flows: new Set(), tables: new Set([id, ...links.flatMap(link => [link.term, link.table])]),
          lines: new Set(links.map(link => link.key))};
      } else {
        const trace = traceFlow(model, id);
        focus = {key: id, id, joins: new Set(), flows: trace.flows, tables: new Set([id, ...trace.upstream, ...trace.downstream]), lines: new Set()};
      }
      this.traces.set(id, focus);
    }
    return this.traces.get(id);
  }

  describe(tile) {
    const {map} = this;
    const {model} = map;
    if (tile.term) return this.describeTerm(tile.term);
    const object = model.objects.get(tile.id);
    const lines = [];
    if (this.plan?.kind === "relations") {
      const out = this.system.joins.filter(join => join.source === tile.id);
      const into = new Set(this.system.joins.filter(join => join.target === tile.id).map(join => join.source));
      for (const join of out.slice(0, out.length > 9 ? 8 : 9)) lines.push(`${join.from.join(", ")} → ${model.objects.get(join.target).name}`);
      if (out.length > 9) lines.push(`and ${out.length - 8} more`);
      if (into.size) lines.push(`${plural(into.size, "table")} ${into.size === 1 ? "points" : "point"} here`);
    } else if (this.plan?.kind === "semantics") {
      const terms = this.plan.links.filter(link => link.table === tile.id).length;
      if (terms) lines.push(`${plural(terms, "term")} ${terms === 1 ? "is" : "are"} made of this table`);
    } else if (!tile.tray) {
      const jobs = [...new Set((model.up.get(tile.id) || []).flatMap(flow => flow.processes.map(item => item.label)))];
      if (jobs.length) lines.push(`Loaded by ${jobs.slice(0, 2).join(", ")}${jobs.length > 2 ? ` and ${jobs.length - 2} more` : ""}`);
    }
    // A name that is already readable in its row needs no second label.
    if (this.plan?.kind !== "relations" && !tile.tray && !lines.length && !tile.guest && map.fits(object, tile)) return null;
    return {title: tile.guest && object.territory ? `${object.territory} / ${object.label}` : object.label, lines};
  }

  describeTerm(term) {
    if (term.more) return {title: term.layer, lines: [term.empty ? "It names no table or metric yet" : "Open it to see every term"]};
    return {title: term.name, lines: [term.description, term.formula.length > 90 ? `${term.formula.slice(0, 88)}…` : term.formula,
      term.alert ? "A column it needs is gone or has changed" : term.unsure ? "A change nearby may touch it" : "",
      term.tables.length ? "" : "Not linked to a table here"].filter(Boolean)};
  }

  /** The rectangle of a layer on screen, so its page can grow out of it. */
  layerRect(name) {
    const frame = this.frames.get(`layer:${name}`);
    if (!frame) return null;
    const {camera} = this.map;
    const [x, y] = camera.toScreen(frame.x, frame.y);
    return {x, y, w: frame.w * camera.k, h: frame.h * camera.k};
  }

  // ---------- drawing ----------

  draw() {
    const {map} = this;
    const {ctx, camera, colors} = map;
    ctx.globalAlpha = this.level;
    ctx.fillStyle = colors.bg;
    ctx.fillRect(0, 0, camera.view.w, camera.view.h);
    for (const frame of this.frames.values()) this.drawFrame(frame);
    for (const layer of this.layers) this.drawLayer(layer, false);
    const order = this.moving ? [...this.actors.values()].sort((a, b) => a.a - b.a) : this.actors.values();
    for (const actor of order) if (map.onScreen(actor, 4)) this.drawActor(actor);
    for (const frame of this.frames.values()) this.drawFrameTitle(frame);
    if (map.focusLevel > 0) for (const layer of this.layers) this.drawLayer(layer, true);
    this.drawNotes();
    ctx.globalAlpha = 1;
  }

  drawFrame(frame) {
    const {map} = this;
    if (!map.onScreen(frame, 10) || frame.a < 0.01) return;
    const {ctx, camera, colors} = map;
    const [x, y] = camera.toScreen(frame.x, frame.y);
    ctx.beginPath();
    ctx.roundRect(x, y, frame.w * camera.k, frame.h * camera.k, clamp(6, 3.6 * camera.k, 22));
    if (frame.solid > 0) { ctx.globalAlpha = frame.a * frame.solid; ctx.fillStyle = colors.card; ctx.fill(); }
    if (frame.solid < 1) { ctx.globalAlpha = frame.a * (1 - frame.solid); ctx.strokeStyle = colors.line; ctx.lineWidth = 1; ctx.stroke(); }
  }

  drawFrameTitle(frame) {
    const {map} = this;
    if (!map.onScreen(frame, 10) || frame.a < 0.01) return;
    const {ctx, camera, colors} = map;
    const {k} = camera;
    const [x, y] = camera.toScreen(frame.x, frame.y);
    if (frame.layer) { this.drawLayerTitle(frame, x, y); return; }
    const slim = this.plan && this.plan.kind !== "relations";
    const size = clamp(10.5, 3.4 * k, slim ? 13 : 15);
    const left = x + (slim ? 3 : 4.3) * k;
    const base = y + (slim ? 6 : 6.6) * k + size * 0.12;
    const room = x + frame.w * k - left - 6;
    const label = map.cut(frame.label, 550, size, room);
    const used = map.width(label, 550, size) + size * 0.5;
    ctx.globalAlpha = frame.a * smooth(1.1, 1.7, k) * (1 - 0.4 * map.focusLevel);
    ctx.textBaseline = "alphabetic";
    ctx.textAlign = "left";
    ctx.lineJoin = "round";
    ctx.lineWidth = 5;
    ctx.strokeStyle = frame.outside ? colors.bg : colors.card;
    ctx.fillStyle = colors.ink;
    map.font(550, size);
    ctx.strokeText(label, left, base);
    ctx.fillText(label, left, base);
    if (frame.engine && room - used > map.width(frame.engine, 400, size) * (frame.outside ? 0.35 : 1)) {
      const more = map.cut(frame.engine, 400, size, room - used);
      ctx.fillStyle = colors.faint;
      map.font(400, size);
      ctx.strokeText(more, left + used, base);
      ctx.fillText(more, left + used, base);
    }
  }

  /** Name and kind of a semantic layer, in line with its terms. */
  drawLayerTitle(frame, x, y) {
    const {map} = this;
    const {ctx, camera, colors} = map;
    const {k} = camera;
    const size = clamp(10.5, 3.4 * k, 13);
    const left = frame.side < 0;
    const inset = 3 * k + 8;
    const edge = left ? x + frame.w * k - inset : x + inset;
    const base = y + 6 * k + size * 0.12;
    const room = frame.w * k - inset * 2 - (frame.alert ? 14 : 0);
    const label = map.cut(frame.label, 600, size, room);
    const used = map.width(label, 600, size) + size * 0.5;
    const alpha = frame.a * smooth(1.1, 1.7, k) * (1 - 0.4 * map.focusLevel);
    ctx.globalAlpha = alpha;
    ctx.textBaseline = "alphabetic";
    ctx.textAlign = left ? "right" : "left";
    ctx.fillStyle = colors.ink;
    map.font(600, size);
    ctx.fillText(label, edge, base);
    ctx.fillStyle = colors.faint;
    map.font(400, size);
    const more = room - used > 24 ? map.cut(frame.engine, 400, size, room - used) : "";
    if (more) ctx.fillText(more, left ? edge - used : edge + used, base);
    if (frame.alert) map.dot(left ? x + inset : x + frame.w * k - inset, base - size * 0.34, 3.2, alpha);
  }

  drawActor(actor) {
    const {map} = this;
    const {ctx, camera, colors, model} = map;
    const object = model.objects.get(actor.id);
    const [x, y] = camera.toScreen(actor.x, actor.y);
    const {k} = camera;
    const w = actor.w * k;
    const h = actor.h * k;
    const alpha = actor.a * map.emphasis("tables", actor.id);
    if (alpha < 0.01) return;
    if (actor.term) { this.drawTerm(actor, x, y, w, h, alpha); return; }
    // As on the map, a plain box turns into a card with a name once it is large enough to be read.
    const large = smooth(...(actor.tray ? [58, 84] : [30, 50]), w);
    const face = mix(map.faceLevel(), large, smooth(0.3, 0.9, this.level));
    if (face < 1) {
      ctx.globalAlpha = alpha * (1 - face);
      ctx.fillStyle = colors[map.toneOf(actor.id)];
      const dot = map.layout.kind !== "network" ? 0 : this.open ? 1 - actor.turn : actor.turn;
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, Math.min(mix(2.2 * k, h / 2, dot), h / 2));
      ctx.fill();
    }
    if (face <= 0.01) return;
    map.drawShell(object, x, y, w, h, alpha * face, {hovered: map.focus?.id === actor.id});
    const text = (shape, strength) => {
      if (strength < 0.01) return;
      map.drawText(object, x, y, shape.w * k, shape.h * k, alpha * face * strength, {clip: [x, y, w, h], refs: this.refs?.get(actor.id), keys: this.plan?.kind === "relations"});
    };
    const legible = shape => smooth(...(shape.tray ? [70, 90] : [34, 48]), shape.w * k) * smooth(7.5, 11, shape.h * k);
    const same = Math.abs(actor.from.w - actor.to.w) < 0.5 && Math.abs(actor.from.h - actor.to.h) < 0.5;
    if (actor.turn >= 1 || same) text(actor.turn >= 1 ? actor : actor.to, legible(actor));
    else {
      text(actor.from, (1 - smooth(0.16, 0.36, actor.turn)) * legible(actor.from));
      text(actor.to, smooth(0.18, 0.42, actor.turn) * legible(actor.to));
    }
  }

  /** A term is a word, not a box. Only the one under the pointer gets a ground to stand on. */
  drawTerm(actor, x, y, w, h, alpha) {
    const {map} = this;
    const {ctx, colors} = map;
    const {term} = actor;
    if (map.focus?.id === actor.id) {
      ctx.globalAlpha = alpha;
      ctx.fillStyle = colors.card;
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, Math.min(h * 0.36, 9));
      ctx.fill();
    }
    const strength = alpha * smooth(38, 60, w) * smooth(7.5, 11, h);
    if (strength < 0.01) return;
    const size = clamp(9.5, Math.min(w * 0.064, h * 0.72), 13.5) * Math.max(1, w / 420);
    const linked = term.tables.length > 0;
    ctx.globalAlpha = strength;
    ctx.textBaseline = "alphabetic";
    ctx.textAlign = "left";
    ctx.fillStyle = linked ? colors.ink : colors.faint;
    map.font(linked ? 500 : 400, size);
    // Words stand where their line arrives: on the left of the tables that is their right end.
    ctx.textAlign = actor.side < 0 ? "right" : "left";
    ctx.fillText(map.cut(term.name, linked ? 500 : 400, size, w - 16), actor.side < 0 ? x + w - 8 : x + 8, y + h / 2 + size * 0.355);
  }

  drawLayer(layer, lit) {
    if (layer.value <= 0) return;
    if (layer.plan.kind === "relations") this.drawRelations(layer, lit);
    else if (layer.plan.kind === "semantics") this.drawTerms(layer, lit);
    else this.drawLineage(layer, lit);
  }

  /** From each term to the tables it is made of. Red where a column is gone or has changed. */
  drawTerms(layer, lit) {
    const {map} = this;
    const {ctx, camera, colors} = map;
    const focus = map.focus || map.lastFocus;
    if (lit && !focus?.lines) return;
    const dim = 1 - 0.75 * map.focusLevel;
    const weight = clamp(1, 0.36 * camera.k, 1.8);
    for (const link of layer.plan.links) {
      if (lit && !focus.lines.has(link.key)) continue;
      const table = this.actors.get(link.table);
      const term = this.actors.get(link.term);
      if (!table || !term) continue;
      // The lines grow out of the tables, one after the other from top to bottom.
      const late = clamp(0, (layer.plan.tiles.get(link.term).y - layer.plan.bounds.y) / layer.plan.bounds.h, 1) * 0.4;
      const grown = layer.v1 ? smooth(late, late + 0.6, layer.value) : 1;
      if (grown <= 0) continue;
      const strength = layer.v1 ? smooth(0, 0.25, layer.value) : layer.value;
      const right = term.x > table.x;
      const [x0, y0] = camera.toScreen(right ? table.x + table.w : table.x, table.y + table.h / 2);
      const [x1, y1] = camera.toScreen(right ? term.x : term.x + term.w, term.y + term.h / 2);
      const bend = (x1 - x0) * 0.5;
      ctx.globalAlpha = strength * Math.min(table.a, term.a) * (lit ? map.focusLevel : dim);
      ctx.strokeStyle = link.alert ? colors.alert : lit ? colors.ink : colors.edge;
      ctx.lineWidth = weight * (lit ? 1.45 : 1);
      const length = Math.hypot(x1 - x0, y1 - y0) * 1.12;
      ctx.setLineDash(grown < 1 ? [length * grown, length * 2] : []);
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.bezierCurveTo(x0 + bend, y0, x1 - bend, y1, x1, y1);
      ctx.stroke();
      ctx.setLineDash([]);
      if (grown > 0.94) {
        ctx.fillStyle = link.alert ? colors.alert : lit ? colors.ink : colors["tile-strong"];
        ctx.beginPath();
        ctx.arc(x1, y1, clamp(2, weight * 1.9, 3.4), 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  drawRelations(layer, lit) {
    const {map} = this;
    const {ctx, camera, colors} = map;
    const focus = map.focus || map.lastFocus;
    if (lit && !focus?.lines) return;
    const shape = smooth(0, 1, layer.value);
    const dim = 1 - 0.7 * map.focusLevel;
    const weight = clamp(1, 0.36 * camera.k, 2.2);
    const corner = 3.4 * camera.k;
    for (const strand of layer.joins) {
      const lines = lit ? strand.lines.filter(line => focus.lines.has(line.key)) : strand.lines;
      if (!lines.length) continue;
      ctx.beginPath();
      const ends = [];
      for (const line of lines) {
        const points = this.follow(line, layer.plan, shape);
        if (!points) continue;
        ctx.moveTo(...points[0]);
        for (let at = 1; at < points.length; at += 1) {
          const next = points[at + 1];
          if (!next) { ctx.lineTo(...points[at]); continue; }
          const room = Math.min(Math.hypot(points[at][0] - points[at - 1][0], points[at][1] - points[at - 1][1]), Math.hypot(next[0] - points[at][0], next[1] - points[at][1])) / 2;
          ctx.arcTo(...points[at], ...next, Math.min(corner, room));
        }
        const [end, before] = [points[points.length - 1], points[points.length - 2]];
        const far = Math.hypot(end[0] - before[0], end[1] - before[1]) || 1;
        ends.push(end.map((value, axis) => value - (value - before[axis]) / far * weight * 1.4));
      }
      ctx.globalAlpha = shape * (lit ? map.focusLevel : dim);
      ctx.strokeStyle = lit ? colors.ink : colors.edge;
      ctx.lineWidth = weight * (lit ? 1.5 : 1);
      ctx.setLineDash(strand.proposed ? [4 * weight, 3.4 * weight] : []);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.globalAlpha *= smooth(0.6, 1, layer.value);
      ctx.fillStyle = lit ? colors.ink : colors["tile-strong"];
      ctx.beginPath();
      for (const [x, y] of ends) { ctx.moveTo(x, y); ctx.arc(x, y, weight * (lit ? 2.4 : 2.1), 0, Math.PI * 2); }
      ctx.fill();
    }
  }

  /** While tables move, a line hangs between them like a thread and then settles into its lane. */
  follow({source, target, route}, plan, shape) {
    const {camera} = this.map;
    const from = this.actors.get(source);
    const to = this.actors.get(target);
    if (!from || !to) return null;
    if (!this.moving) return route.map(point => camera.toScreen(...point));
    const [ax, ay] = middle(from);
    const [bx, by] = middle(to);
    const [rx, ry] = middle(plan.tiles.get(source));
    const [sx, sy] = middle(plan.tiles.get(target));
    const last = route.length - 1;
    return route.map(([x, y], at) => {
      const share = at / last;
      return camera.toScreen(mix(mix(ax, bx, share), x + mix(ax - rx, bx - sx, share), shape), mix(mix(ay, by, share), y + mix(ay - ry, by - sy, share), shape));
    });
  }

  drawLineage(layer, lit) {
    const {map} = this;
    const {ctx, camera, colors} = map;
    const focus = map.focus || map.lastFocus;
    if (lit && !focus?.flows) return;
    const dim = 1 - 0.75 * map.focusLevel;
    const weight = clamp(1, 0.42 * camera.k, 2);
    const tip = clamp(4.5, 2 * camera.k, 8);
    const columns = Math.max(1, ...[...layer.plan.tiles.values()].map(tile => tile.column || 0));
    for (const flow of layer.plan.flows) {
      if (lit && !focus.flows.has(flow)) continue;
      const from = this.actors.get(flow.source);
      const to = this.actors.get(flow.target);
      if (!from || !to) continue;
      // Lines grow from left to right, the way the data travels, and simply fade when they leave.
      const late = (layer.plan.tiles.get(flow.source)?.column || 0) / columns * 0.45;
      const grown = layer.v1 ? smooth(late, late + 0.55, layer.value) : 1;
      if (grown <= 0) continue;
      const strength = layer.v1 ? smooth(0, 0.25, layer.value) : layer.value;
      ctx.globalAlpha = strength * Math.min(from.a, to.a) * (lit ? map.focusLevel : dim);
      ctx.strokeStyle = lit ? colors.ink : colors.edge;
      ctx.lineWidth = weight * (lit ? 1.45 : 1);
      let [x, y] = camera.toScreen(from.x + from.w, from.y + from.h / 2);
      const back = to.x < from.x + from.w;
      const [endX, endY] = camera.toScreen(back ? to.x + to.w : to.x, to.y + to.h / 2);
      let length = 0;
      ctx.beginPath();
      ctx.moveTo(x, y);
      const curve = (toX, toY) => {
        const bend = (toX - x) * 0.5;
        ctx.bezierCurveTo(x + bend, y, toX - bend, toY, toX, toY);
        length += Math.hypot(toX - x, toY - y) * 1.12;
        x = toX; y = toY;
      };
      if (back) {
        const reach = 26 * camera.k;
        ctx.bezierCurveTo(x + reach, y, endX + reach, endY, endX + tip * 0.8, endY);
        length = Math.hypot(endX - x, endY - y) + reach * 2;
      } else {
        for (const lane of layer.plan.routes.get(`${flow.source}\u0000${flow.target}`) || []) {
          curve(...camera.toScreen(lane.x0, lane.y));
          const [nextX, nextY] = camera.toScreen(lane.x1, lane.y);
          ctx.lineTo(nextX, nextY);
          length += nextX - x;
          x = nextX; y = nextY;
        }
        curve(endX - tip * 0.8, endY);
      }
      const draft = !flow.proven;
      ctx.setLineDash(grown < 1 ? [length * grown, length * 2] : draft ? [4 * weight, 3.4 * weight] : []);
      ctx.stroke();
      ctx.setLineDash([]);
      if (grown > 0.94) map.arrow(endX, endY, back ? -1 : 1, 0, tip, ctx.strokeStyle);
    }
  }

  drawNotes() {
    const {map} = this;
    const {ctx, camera, colors} = map;
    const layer = this.layers[this.layers.length - 1];
    for (const note of layer?.plan.notes || []) {
      const size = clamp(10.5, 3.2 * camera.k, 14);
      const [x, y] = camera.toScreen(note.x, note.y);
      ctx.globalAlpha = smooth(0.2, 0.8, layer.value) * (1 - 0.5 * map.focusLevel);
      ctx.textBaseline = "alphabetic";
      ctx.textAlign = "left";
      ctx.fillStyle = colors.muted;
      map.font(400, size);
      ctx.fillText(note.text, x, y);
    }
  }
}

