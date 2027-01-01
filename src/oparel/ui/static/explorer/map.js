// The map: every table of the scope on one canvas, from the whole landscape down to single columns.
//
// Detail follows the size on screen, never a mode switch. Below about 60 pixels a table is a tile;
// above it the tile gains a name, then its numbers, then its columns.

import {Camera, bindGestures} from "./camera.js";
import {layoutMap, placeTitle, TILE} from "./layout.js";
import {columnName, describeFinding, number, plural, shadeOf, traceFlow} from "./model.js";
import {describeNetwork, dotOf, drawDots, drawFields, drawFlight, drawLines, drawNames, hitNetwork, LANDED, unfolded} from "./netmap.js";
import {layoutNetwork} from "./network.js";
import {SystemScene} from "./system.js";

const FONT = '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif';
const READABLE = 5.2;
const OPENS_AT = 44;
const GUTTER = TILE.gap / 2;
/** The two pictures of a whole scope, and the time the tables take from one to the other. */
const SHAPES = {systems: layoutMap, network: layoutNetwork};
const FLIGHT = 900;
/** From nothing to say about a table to everything there is, in the tones of the map. */
const TONES = ["tile", "tile-mid", "tile-strong"];

const ramp = (low, high, value) => {
  const t = Math.min(1, Math.max(0, (value - low) / (high - low)));
  return t * t * (3 - 2 * t);
};
const clamp = (low, value, high) => Math.min(high, Math.max(low, value));

export class MapView {
  constructor(root, {onOpen, onPlace, onSystem, onLayer}) {
    this.root = root;
    this.canvas = root.querySelector("#map-canvas");
    this.mini = root.querySelector("#minimap");
    this.tip = root.querySelector("#map-tip");
    this.ctx = this.canvas.getContext("2d");
    this.onOpen = onOpen;
    this.onPlace = onPlace;
    this.onSystem = onSystem;
    this.onLayer = onLayer;
    // One picture per frame: when a drawing is already due, a moving camera just waits for it.
    this.camera = new Camera(() => { this.settle(); if (!this.pending) this.draw(); });
    this.widths = new Map();
    this.focus = null;
    this.focusLevel = 0;
    this.traces = new Map();
    this.beacon = null;
    this.pointer = [-1, -1];
    this.place = "";
    this.pending = 0;
    this.active = true;
    this.shape = "systems";
    this.lens = "connections";
    this.flight = null;
    this.titles = new Map();
    this.scene = new SystemScene(this);
    bindGestures(this.canvas, this.camera, {
      tap: (_event, x, y) => this.tap(x, y),
      hover: (event, x, y) => this.hover(event.pointerType === "touch" ? -1 : x, y),
    });
    this.canvas.addEventListener("pointermove", event => {
      if (event.pointerType !== "touch") this.pointer = [event.offsetX, event.offsetY];
    });
    this.mini.addEventListener("pointerdown", event => {
      const steer = moveEvent => {
        const box = this.mini.getBoundingClientRect();
        const {x, y, k} = this.miniFrame;
        this.camera.jump({x: x + (moveEvent.clientX - box.left) / k, y: y + (moveEvent.clientY - box.top) / k});
      };
      steer(event);
      this.mini.setPointerCapture(event.pointerId);
      this.mini.onpointermove = steer;
      this.mini.onpointerup = () => { this.mini.onpointermove = null; };
    });
    new ResizeObserver(() => this.resize()).observe(root);
    this.readTheme();
  }

  setModel(model) {
    const first = !this.model;
    this.model = model;
    this.layouts = new Map();
    this.layout = this.layoutFor(this.shape);
    this.tones = new Map();
    this.flight = null;
    this.traces.clear();
    this.focus = null;
    this.scene.reset();
    this.camera.bounds = this.layout.bounds;
    this.resize();
    if (first) this.home({instant: true});
    else this.invalidate();
  }

  /** The picture of the whole scope in the shape of the window. Small scopes have only one. */
  layoutFor(shape) {
    const {w, h} = this.camera.view;
    const {side, top, bottom} = this.margins();
    const aspect = w === 1 ? 1.7 : clamp(0.45, Math.round((w - side * 2) / Math.max(200, h - side * 2 - top - bottom) * 10) / 10, 2.6);
    const name = this.model.direct ? "systems" : shape;
    const key = `${name}|${aspect}`;
    if (!this.layouts.has(key)) this.layouts.set(key, SHAPES[name](this.model, aspect));
    return this.layouts.get(key);
  }

  /** Changes the picture of the whole scope. Every table keeps its identity and flies to its new place. */
  setShape(shape, {animate = true} = {}) {
    if (shape === this.shape) return;
    this.shape = shape;
    const before = this.layout;
    this.layout = this.layoutFor(shape);
    if (this.layout === before) return;
    this.place = "";
    if (this.scene.open) return; // the system that closes brings its tables to the new picture itself
    this.scene.reset();
    const still = !animate || matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.flight = still ? null : {from: before, start: performance.now()};
    this.travel(this.layout.bounds, !still);
  }

  /** What the shades of the tables stand for: their connections, or what is known about them. */
  setLens(lens) {
    this.lens = lens;
    this.tones.clear();
    this.invalidate();
  }

  toneOf(id) {
    let tone = this.tones.get(id);
    if (!tone) {
      const object = this.model.objects.get(id);
      tone = object.alert ? "alert" : TONES[shadeOf(this.model, object, this.lens)];
      this.tones.set(id, tone);
    }
    return tone;
  }

  /** Outside the chosen focus, and therefore only background. */
  dimmed(id) { return Boolean(this.model.focus?.on && !this.model.focus.ids.has(id)); }

  readTheme() {
    const style = getComputedStyle(document.documentElement);
    this.colors = Object.fromEntries(["bg", "card", "tile", "tile-mid", "tile-strong", "face", "ink", "muted", "faint", "line",
      "edge", "alert"].map(name => [name, style.getPropertyValue(`--${name}`).trim()]));
    this.invalidate();
  }

  resize() {
    const box = this.root.getBoundingClientRect();
    if (!box.width || !box.height) return;
    const ratio = window.devicePixelRatio || 1;
    const first = this.camera.view.w === 1;
    this.canvas.width = Math.round(box.width * ratio);
    this.canvas.height = Math.round(box.height * ratio);
    this.ratio = ratio;
    const atHome = this.homeView && Math.abs(this.camera.k - this.homeView.k) < 1e-6;
    this.camera.resize(box.width, box.height);
    if (this.layout) {
      const fitting = this.layoutFor(this.shape);
      if (fitting !== this.layout) {
        this.layout = fitting;
        this.flight = null;
        if (!this.scene.open) this.camera.bounds = fitting.bounds;
      }
      if (this.scene.open) this.scene.refit();
      this.homeView = this.homeFrame();
      if (first || atHome) this.home({instant: true});
    }
    this.invalidate();
  }

  homeFrame() {
    this.camera.limits.min = 0.02; // the limit of the previous view must not cut off this one
    const frame = this.frameAll();
    this.camera.limits.min = frame.k * 0.6;
    return frame;
  }

  /** What the controls around the whole scope leave free: the legend and the switch below, a focus above. */
  margins() {
    const narrow = this.camera.view.w < 640;
    return {side: narrow ? 8 : 20, top: this.model.focus ? 34 : 0, bottom: narrow ? 76 : 82};
  }

  frameAll() {
    const narrow = this.camera.view.w < 640;
    const {side, top, bottom} = this.margins();
    if (this.scene.open) {
      const slim = this.scene.plan.kind !== "relations";
      return this.camera.framing(this.scene.plan.bounds, {pad: narrow ? 12 : 26, max: slim ? 4.6 : 8, min: narrow ? (slim ? 1.9 : 3) : 0, inset: {top, bottom: this.scene.missing ? 104 : 46}});
    }
    return this.camera.framing(this.layout.bounds, this.layout.kind === "direct"
      ? {pad: narrow ? 16 : 44, max: 12, min: narrow ? 6 : 0} : {pad: side, max: 3, inset: {top, bottom}});
  }

  isHome() {
    const goal = this.camera.flight?.end || this.camera.target;
    return Math.abs(Math.log(goal.k / this.homeView.k)) < 0.02 && Math.hypot(goal.x - this.homeView.x, goal.y - this.homeView.y) * goal.k < 12;
  }

  home({instant = false} = {}) {
    this.homeView = this.homeFrame();
    if (instant) this.camera.jump(this.homeView); else this.camera.flyTo(this.homeView);
  }

  /** Opens one system in an arrangement, or moves its tables from one arrangement to the next. */
  showSystem(id, graph, kind, {animate = true} = {}) {
    const before = this.scene.plan;
    if (!this.scene.show(id, graph, kind, {animate})) return;
    this.place = "";
    if (this.scene.plan !== before) this.travel(this.scene.plan.bounds, animate);
  }

  hideSystem({animate = true} = {}) {
    if (!this.scene.open) return;
    this.scene.hide({animate});
    this.travel(this.layout.bounds, animate);
  }

  /** The camera takes the same time and the same curve as the tables, so both read as one movement. */
  travel(bounds, animate) {
    this.focus = null; this.lastFocus = null; this.focusLevel = 0;
    this.pointer = [-1, -1];
    this.camera.bounds = bounds;
    this.homeView = this.homeFrame();
    if (animate) this.camera.flyTo(this.homeView, {duration: 860}); else this.camera.jump(this.homeView);
    this.invalidate();
  }

  zoom(factor) { this.camera.zoomAt(this.camera.view.w / 2, this.camera.view.h / 2, factor); }

  openTerritory(id, at = null) {
    const card = this.layout.cardById.get(id);
    if (!card) { this.home(); return; }
    const pad = this.camera.view.w < 640 ? 14 : 36;
    if (card.round) { this.camera.flyTo(this.camera.framing(card, {pad, max: 9, inset: {top: 24, bottom: 46}})); return; }
    // Prefer the full width of a system, so reading it means scrolling one way, like a page.
    const width = (this.camera.view.w - pad * 2) / card.w;
    const place = this.camera.framing(card, {pad, min: clamp(3.9, width, READABLE), max: 9});
    if (at) {
      const half = this.camera.view.h / 2 / place.k;
      if (card.h * place.k > this.camera.view.h) place.y = clamp(place.y, at[1], card.y + card.h - half + 8);
      if (card.w * place.k > this.camera.view.w) place.x = clamp(place.x, at[0], card.x + card.w - this.camera.view.w / 2 / place.k + 8);
    }
    this.camera.flyTo(place);
  }

  /** Where a table stands in the whole picture, as a box or as a dot, for a system that opens or closes. */
  standing(id) {
    const tile = this.layout.tiles.get(id);
    return this.layout.kind === "network" && unfolded(tile, this.camera.k) < 0.5 ? dotOf(tile) : tile;
  }

  /** Bring one table into view and mark it, so the way back from the flow is never a guess. */
  reveal(id, {fly = true} = {}) {
    const tile = this.scene.open ? this.scene.plan.tiles.get(id) : this.layout.tiles.get(id);
    if (!tile) return;
    this.beacon = {id, time: performance.now()};
    if (fly) this.camera.flyTo({x: tile.x + tile.w / 2, y: tile.y + tile.h / 2, k: Math.max(this.camera.k, 7)});
    this.invalidate();
  }

  screenRect(id) {
    const tile = this.scene.active ? this.scene.actors.get(id) : this.layout?.tiles.has(id) ? this.standing(id) : null;
    if (!tile) return null;
    const [x, y] = this.camera.toScreen(tile.x, tile.y);
    return {x, y, w: tile.w * this.camera.k, h: tile.h * this.camera.k};
  }

  // ---------- pointer ----------

  hit(px, py) {
    if (px < 0 || !this.layout) return {};
    const [x, y] = this.camera.toWorld(px, py);
    if (this.scene.active) return this.scene.open ? this.scene.hit(x, y) : {};
    if (this.flight) return {};
    if (this.layout.kind === "network") return hitNetwork(this.layout, this.camera, x, y);
    const inside = box => x >= box.x && x <= box.x + box.w && y >= box.y && y <= box.y + box.h;
    const card = this.layout.cards.find(inside) || null;
    const pool = card ? card.tiles.values() : this.layout.kind === "direct" ? this.layout.tiles.values() : [];
    for (const tile of pool) if (inside(tile)) return {card, tile};
    return {card};
  }

  tap(px, py) {
    const {card, tile, frame} = this.hit(px, py);
    if (this.layout.kind === "network" && !this.scene.active) { this.tapNetwork(card, tile); return; }
    const layer = tile?.term?.layer || frame?.layer?.name;
    if (layer) this.onLayer(layer);
    else if (tile && (this.scene.open || tile.w * this.camera.k >= OPENS_AT || this.layout.kind === "direct")) {
      if (!this.model.objects.get(tile.id).external) this.onOpen(tile.id);
    } else if (frame?.territory) this.onSystem(frame.territory);
    else if (card) this.onSystem(card.id, this.camera.toWorld(px, py));
    this.hover(-1, -1);
  }

  /** A dot opens its table as soon as it is large enough to be meant; anywhere else the system opens. */
  tapNetwork(card, tile) {
    if (tile && tile.h * this.camera.k >= 5) this.onOpen(tile.id);
    else if (card) this.onSystem(card.id);
    this.hover(-1, -1);
  }

  /** While the map moves the tooltip is out of the way; afterwards it describes what is under the pointer now. */
  settle() {
    this.tip.hidden = true;
    clearTimeout(this.settling);
    this.settling = setTimeout(() => { if (!this.canvas.classList.contains("is-dragging")) this.hover(...this.pointer); }, 140);
  }

  hover(px, py) {
    this.pointer = [px, py];
    const {card, tile, frame} = this.camera.moving && px < 0 ? {} : this.hit(px, py);
    if (this.scene.active) { this.hoverScene(px, py, tile, frame); return; }
    if (this.layout?.kind === "network") { this.hoverNetwork(px, py, card, tile); return; }
    const close = tile && tile.w * this.camera.k >= OPENS_AT;
    const key = close ? tile.id : card && this.camera.k < READABLE * 0.6 ? card.id : "";
    this.canvas.classList.toggle("is-link", Boolean(tile || (card && this.camera.k < READABLE * 0.6)));
    this.showTip(px, py, card, tile, close);
    if (key === (this.focus?.key || "")) return;
    this.focus = !key ? null : close ? this.tableFocus(tile.id) : this.cardFocus(card.id);
    if (key && !close) this.scene.warm(card.id);
    if (this.focus) this.lastFocus = this.focus;
    this.fade();
  }

  hoverNetwork(px, py, card, tile) {
    const key = tile?.id || (card && this.camera.k < 1.4 ? card.id : "");
    this.canvas.classList.toggle("is-link", Boolean(tile || card));
    const plain = tile && unfolded(tile, this.camera.k) > 0.6 && tile.w * this.camera.k > 150;
    this.placeTip(px, py, key && !plain ? describeNetwork(this, card, tile) : null, tile);
    if (key === (this.focus?.key || "")) return;
    this.focus = !key ? null : tile ? this.tableFocus(tile.id) : this.cardFocus(card.id);
    if (key && !tile) this.scene.warm(card.id);
    if (this.focus) this.lastFocus = this.focus;
    this.fade();
  }

  hoverScene(px, py, tile, frame) {
    this.canvas.classList.toggle("is-link", Boolean(tile ? tile.term || !this.model.objects.get(tile.id).external : frame?.territory || frame?.layer));
    const key = tile && !tile.tray && !this.scene.moving ? tile.id : "";
    const words = tile ? this.scene.describe(tile) : frame?.layer
      ? {title: frame.layer.title, lines: [[frame.layer.format, frame.layer.file].filter(Boolean).join(", "), "Open to see what it shares with Oparel"]}
      : frame?.territory ? {title: frame.territory, lines: ["Open this system"]} : null;
    this.placeTip(px, py, this.scene.moving ? null : words, tile || null);
    if (key === (this.focus?.key || "")) return;
    this.focus = key ? this.scene.focusOf(key) : null;
    if (this.focus) this.lastFocus = this.focus;
    this.fade();
  }

  tableFocus(id) {
    if (!this.traces.has(id)) this.traces.set(id, traceFlow(this.model, id));
    const trace = this.traces.get(id);
    const tables = new Set([id, ...trace.upstream, ...trace.downstream]);
    const joins = new Set(this.model.joined.get(id) || []);
    for (const join of joins) { tables.add(join.source); tables.add(join.target); }
    return {key: id, id, tables, flows: trace.flows, joins};
  }

  cardFocus(id) {
    const links = new Set(this.layout.links.filter(link => link.source === id || link.target === id));
    // Without a connection to another system there is nothing to compare, so the others step back less.
    return {key: id, links, quiet: links.size ? 0.68 : 0.4, cards: new Set([id, ...[...links].flatMap(link => [link.source, link.target])])};
  }

  fade() {
    let last = performance.now();
    cancelAnimationFrame(this.fading);
    const step = now => {
      const goal = this.focus ? 1 : 0;
      this.focusLevel += (goal - this.focusLevel) * (1 - Math.exp(-(now - last) / 55));
      last = now;
      const done = Math.abs(goal - this.focusLevel) < 0.02;
      if (done) this.focusLevel = goal;
      if (!this.pending) this.draw();
      if (!done) this.fading = requestAnimationFrame(step);
    };
    this.fading = requestAnimationFrame(step);
  }

  showTip(px, py, card, tile, close) {
    let title = "";
    let text = "";
    if (tile && !close) {
      const object = this.model.objects.get(tile.id);
      title = object.label;
      text = object.alert ? describeFinding(object.findings[0] || {}).title : object.external ? "Outside this graph" : "";
    } else if (tile && close) {
      const object = this.model.objects.get(tile.id);
      title = object.external ? object.reference || object.label : tile.w * this.camera.k < 150 ? object.label : "";
      text = object.external ? "Outside this graph" : "";
    } else if (card && this.camera.k < READABLE * 0.6) {
      const outs = this.layout.links.filter(link => link.source === card.id);
      const ins = this.layout.links.filter(link => link.target === card.id);
      title = card.name;
      text = [card.engines.join(", "), ins.length ? `Reads from ${plural(ins.length, "system")}` : "",
        outs.length ? `Feeds ${outs.map(link => link.target).slice(0, 3).join(", ")}` : ""].filter(Boolean).join(" · ");
    }
    this.placeTip(px, py, title ? {title, lines: text ? [text] : []} : null);
  }

  placeTip(px, py, words, tile = null) {
    this.tip.hidden = !words;
    if (!words) return;
    this.tip.replaceChildren(Object.assign(document.createElement("strong"), {textContent: words.title}),
      ...words.lines.map(line => Object.assign(document.createElement("span"), {textContent: line})));
    if (tile) {
      const [x, y] = this.freeSpot(tile).map(Math.round);
      this.tip.style.transform = `translate(${x}px, ${y}px)`;
      this.tipBox = {x, y, w: this.tip.offsetWidth, h: this.tip.offsetHeight};
      return;
    }
    const width = Math.min(320, this.tip.offsetWidth);
    this.tip.style.transform = `translate(${Math.round(clamp(8, px + 14, this.camera.view.w - width - 8))}px, ${
      Math.round(py + 20 + this.tip.offsetHeight > this.camera.view.h ? py - this.tip.offsetHeight - 10 : py + 18)}px)`;
  }

  /** Beside the table, on the side where the tip hides the fewest of the tables it talks about. */
  freeSpot(tile) {
    const rect = this.screenRect(tile.id);
    const [w, h] = [this.tip.offsetWidth, this.tip.offsetHeight];
    const {view} = this.camera;
    const near = tile.tray ? null : this.scene.active ? this.scene.focusOf(tile.id) : this.tableFocus(tile.id);
    // Beside a term its neighbours in the list matter as much as the tables it is about.
    const list = tile.term ? [...this.scene.actors.values()].filter(actor => actor.term?.layer === tile.term.layer).map(actor => actor.id) : [];
    const others = near ? [...new Set([...near.tables, ...list])].filter(id => id !== tile.id).map(id => this.screenRect(id)).filter(Boolean) : [];
    const right = rect.x + rect.w + 10;
    const left = rect.x - w - 10;
    const centre = rect.x + rect.w / 2 - w / 2;
    const spots = [[centre, rect.y - h - 10], [right, rect.y], [left, rect.y], [centre, rect.y + rect.h + 10], [right, rect.y + rect.h - h], [left, rect.y + rect.h - h],
      [right, rect.y + rect.h + 8], [left, rect.y + rect.h + 8], [right, rect.y - h - 8], [left, rect.y - h - 8]];
    let best = null;
    spots.forEach(([x, y], order) => {
      const spot = [clamp(8, x, view.w - w - 8), clamp(8, y, view.h - h - 72)];
      const over = (box, slack) => Math.max(0, Math.min(spot[0] + w, box.x + box.w + slack) - Math.max(spot[0], box.x - slack))
        * Math.max(0, Math.min(spot[1] + h, box.y + box.h + slack) - Math.max(spot[1], box.y - slack));
      const cost = over(rect, 2) * 20 + others.reduce((sum, box) => sum + over(box, 4), 0) + order;
      if (!best || cost < best.cost) best = {cost, spot};
    });
    return best.spot;
  }

  // ---------- drawing ----------

  invalidate() {
    if (this.pending) return;
    this.pending = requestAnimationFrame(() => { this.pending = 0; this.draw(); });
  }

  draw() {
    if (!this.layout || !this.active) return;
    const {ctx, camera, colors, layout} = this;
    const {k} = camera;
    ctx.setTransform(this.ratio, 0, 0, this.ratio, 0, 0);
    ctx.globalAlpha = 1;
    ctx.fillStyle = colors.bg;
    ctx.fillRect(0, 0, camera.view.w, camera.view.h);
    const {scene} = this;
    scene.step(performance.now());
    if (scene.level < 1) this.drawMap(k, layout);
    if (scene.active) scene.draw();
    if (scene.moving) this.invalidate();
    if (this.flight) this.invalidate();
    this.drawBeacon();
    this.drawMinimap();
    if (!scene.active) this.report();
  }

  drawMap(k, layout) {
    const {camera, scene} = this;
    if (this.flight) {
      const at = (performance.now() - this.flight.start) / FLIGHT;
      if (at < LANDED) { drawFlight(this, this.flight.from, at); return; }
      this.flight = null;
    }
    if (layout.kind === "network") {
      drawFields(this, 1);
      drawLines(this, 1);
      drawDots(this, 1, id => scene.holds(id));
      drawNames(this, 1);
      return;
    }
    const direct = layout.kind === "direct";
    const near = direct ? 1 : ramp(1.9, 3.2, k);
    const visible = layout.cards.filter(card => this.onScreen(card, 40));
    this.placeTitles(visible);
    this.drawLinks();
    for (const card of visible) this.drawCard(card);
    if (near < 1) this.drawHeadings(1 - near);
    if (direct && !scene.active) this.drawFlows(1, false);
    const tiles = layout.kind === "direct" ? [...layout.tiles.values()] : visible.flatMap(card => [...card.tiles.values()]);
    this.drawTiles(tiles.filter(tile => this.onScreen(tile, 4) && !scene.holds(tile.id)));
    for (const card of visible) this.drawCardTitle(card);
    this.drawGroups(layout.kind === "direct" ? 1 : ramp(2.1, 3, k));
    if (this.focusLevel > 0 && near > 0 && !scene.active) this.drawFlows(near * this.focusLevel, true);
  }

  onScreen(box, margin = 0) {
    const [x, y] = this.camera.toScreen(box.x, box.y);
    const {w, h} = this.camera.view;
    return x < w + margin && y < h + margin && x + box.w * this.camera.k > -margin && y + box.h * this.camera.k > -margin;
  }

  /** 1 for anything in focus, fading towards a quiet remainder for the rest. */
  emphasis(kind, key) {
    const rest = kind === "tables" ? (this.dimmed(key) ? 0.3 : 1) : this.beside(key) ? 0.45 : 1;
    const focus = this.focus || this.lastFocus;
    if (!this.focusLevel || !focus) return rest;
    const set = focus[kind];
    if (set?.has(key)) return rest + (1 - rest) * this.focusLevel;
    if (kind === "cards" && focus.tables) return rest;
    if (kind === "tables" && focus.cards) {
      const card = this.layout.tiles.get(key)?.card;
      return focus.cards.has(card) ? rest : rest * (1 - focus.quiet * this.focusLevel);
    }
    return rest * (1 - (focus.quiet || 0.68) * this.focusLevel);
  }

  /** A system without any table of the chosen focus. */
  beside(id) { return Boolean(this.model.focus?.on && this.model.territories.has(id) && !this.model.focus.territories.has(id)); }

  /** Where the name of each system stands in this frame. */
  placeTitles(cards) {
    const now = performance.now();
    for (const card of cards) {
      const title = placeTitle(this.titles.get(card.id), card.head * this.camera.k, now);
      this.titles.set(card.id, title);
      if (title.level !== title.across) this.invalidate();
    }
  }

  drawCard(card, strength = 1) {
    const {ctx, camera, colors} = this;
    const [x, y] = camera.toScreen(card.x, card.y);
    ctx.globalAlpha = strength * this.emphasis("cards", card.id);
    ctx.fillStyle = colors.card;
    ctx.beginPath();
    ctx.roundRect(x, y, card.w * camera.k, card.h * camera.k, clamp(8, 13 * camera.k, 30));
    ctx.fill();
    ctx.globalAlpha = 1;
  }

  drawCardTitle(card, strength = 1) {
    const {ctx, camera, colors} = this;
    const {k} = camera;
    const [x, y] = camera.toScreen(card.x, card.y);
    const middle = card.head * k / 2;
    const far = this.titles.get(card.id).level;
    const alpha = strength * this.emphasis("cards", card.id);
    const width = card.w * k;
    ctx.textBaseline = "middle";
    if (far < 1) {
      const size = clamp(12.5, 15.5 * k, 30);
      const pad = Math.max(12 * k, Math.min(8, width * 0.06));
      const count = k > 1.6 ? plural(card.count, "table") : number(card.count);
      ctx.globalAlpha = alpha * (1 - far);
      ctx.textAlign = "right";
      ctx.fillStyle = colors.muted;
      const small = clamp(11.5, size * 0.9, 16);
      this.font(400, small);
      ctx.fillText(count, x + width - pad, y + middle + 1);
      const room = width - pad * 2 - this.width(count, 400, small) - 12;
      ctx.textAlign = "left";
      ctx.fillStyle = colors.ink;
      const fit = clamp(Math.min(size, 11.5), size * room / this.width(card.name, 600, size), size); // a little smaller rather than cut off
      this.font(600, fit);
      ctx.fillText(this.cut(card.name, 600, fit, room), x + pad, y + middle + 1);
    }
    if (far > 0 && width > 46) {
      const size = clamp(10.5, width / 9, 13.5);
      const lines = this.wrap(card.name, 600, size, width - 12, 2);
      const line = size * 1.22;
      const top = y + card.h * k / 2 - (lines.length - 1) * line / 2;
      ctx.textAlign = "center";
      this.font(600, size);
      ctx.globalAlpha = alpha * far;
      ctx.lineJoin = "round";
      ctx.lineWidth = 5;
      ctx.strokeStyle = colors.card;
      ctx.fillStyle = colors.ink;
      lines.forEach((text, at) => {
        ctx.strokeText(text, x + width / 2, top + at * line);
        ctx.fillText(text, x + width / 2, top + at * line);
      });
      if (card.alerts) this.dot(x + width - 8, y + 8, 3.5, alpha * far);
    }
    ctx.globalAlpha = 1;
    ctx.textAlign = "left";
  }

  drawHeadings(alpha) {
    const {ctx, camera, colors} = this;
    ctx.globalAlpha = alpha * (1 - 0.5 * this.focusLevel);
    ctx.fillStyle = colors.muted;
    ctx.textBaseline = "alphabetic";
    this.font(500, 12.5);
    for (const heading of this.layout.headings) {
      const [x, y] = camera.toScreen(heading.x, heading.y);
      ctx.fillText(heading.label, x + 12 * Math.min(1, camera.k), y - 12);
    }
    ctx.globalAlpha = 1;
  }

  drawLinks() {
    const {ctx, camera, colors} = this;
    const focus = this.focus || this.lastFocus;
    for (const pass of [false, true]) {
      for (const link of this.layout.links) {
        const lit = Boolean(focus?.links?.has(link)) && this.focusLevel > 0;
        if (lit !== pass) continue;
        const quiet = this.layout.links.length > 60 ? 0.55 : 1;
        ctx.globalAlpha = lit ? 1 : quiet * (1 - 0.7 * this.focusLevel);
        ctx.strokeStyle = lit && this.focusLevel > 0.4 ? colors.ink : colors.edge;
        ctx.lineWidth = clamp(1, 0.9 + link.flows.length * 0.35, 4) * clamp(0.6, camera.k, 1.4);
        ctx.beginPath();
        let [x, y] = camera.toScreen(link.out.x, link.out.y);
        ctx.moveTo(x, y);
        const curve = (toX, toY) => {
          const bend = (toX - x) * 0.5;
          ctx.bezierCurveTo(x + bend, y, toX - bend, toY, toX, toY);
          x = toX; y = toY;
        };
        for (const lane of link.via) {
          curve(...camera.toScreen(lane.left, lane.y));
          [x, y] = camera.toScreen(lane.right, lane.y);
          ctx.lineTo(x, y);
        }
        const [endX, endY] = camera.toScreen(link.in.x, link.in.y);
        const tip = 6 * clamp(0.7, camera.k, 1.3);
        curve(endX - tip, endY);
        ctx.stroke();
        this.arrow(endX, endY, 1, 0, tip, ctx.strokeStyle);
      }
    }
    ctx.globalAlpha = 1;
  }

  /** Table-level connections. Quiet ones run under the tiles, the hovered path runs over them. */
  drawFlows(alpha, onlyFocus) {
    const {ctx, camera, colors} = this;
    const focus = this.focus || this.lastFocus;
    if (onlyFocus && !focus?.tables) return;
    const boost = clamp(1, camera.k / 6, 1.8);
    const line = (from, to, dashed, lit) => {
      const box = {x: Math.min(from.x, to.x), y: Math.min(from.y, to.y), w: Math.abs(from.x - to.x) + TILE.w, h: Math.abs(from.y - to.y) + TILE.h};
      if (!this.onScreen(box, 400)) return;
      ctx.globalAlpha = alpha * (lit ? 1 : (1 - 0.75 * this.focusLevel) * (dashed ? 0.8 : 1));
      ctx.strokeStyle = lit ? colors.ink : colors.edge;
      ctx.lineWidth = (lit ? 1.6 : 1.25) * boost;
      ctx.setLineDash(dashed ? [4 * boost, 4 * boost] : []);
      if (from.card) this.wire(from, to, !dashed);
      else this.connect(from, to, !dashed, this.layout.routes.get(`${from.id}\u0000${to.id}`));
    };
    const {tiles} = this.layout;
    for (const flow of this.model.flows) {
      const from = tiles.get(flow.source);
      const to = tiles.get(flow.target);
      const lit = Boolean(focus?.flows?.has(flow));
      if (from && to && (onlyFocus ? lit : !(lit && this.focusLevel > 0.9))) line(from, to, false, onlyFocus);
    }
    for (const join of this.model.joins) {
      const from = tiles.get(join.target);
      const to = tiles.get(join.source);
      const lit = Boolean(focus?.joins?.has(join));
      if (from && to && (onlyFocus ? lit : !(lit && this.focusLevel > 0.9))) line(from, to, true, onlyFocus);
    }
    ctx.setLineDash([]);
    ctx.globalAlpha = 1;
  }

  /**
   * Inside a system a path runs through the gaps between the tiles, so it never crosses a name.
   * Between systems it follows the same lanes as the connection between their cards.
   */
  wire(from, to, arrow) {
    const {ctx, camera} = this;
    const middle = tile => tile.x + tile.w / 2;
    const tip = arrow ? 6 : 0;
    const corner = Math.min(9, GUTTER * camera.k);
    const run = points => {
      const line = points.map(point => camera.toScreen(...point));
      for (let at = 1; at < line.length; at += 1) {
        const next = line[at + 1];
        if (!next) { ctx.lineTo(...line[at]); continue; }
        const room = Math.min(Math.hypot(line[at][0] - line[at - 1][0], line[at][1] - line[at - 1][1]), Math.hypot(next[0] - line[at][0], next[1] - line[at][1])) / 2;
        ctx.arcTo(...line[at], ...next, Math.min(corner, room));
      }
    };
    // Paths leave and enter below a tile: the space above holds the schema name.
    const outY = from.y + from.h + GUTTER;
    const inY = to.y + to.h + GUTTER;
    const enter = to.y + to.h + tip / camera.k;
    ctx.beginPath();
    ctx.moveTo(...camera.toScreen(middle(from), from.y + from.h));
    if (from.card === to.card) {
      const side = to.x - GUTTER;
      run([[middle(from), from.y + from.h], [middle(from), outY], ...(Math.abs(outY - inY) < 0.5 ? []
        : [[side, outY], [side, inY]]), [middle(to), inY], [middle(to), enter]]);
      ctx.stroke();
      if (arrow) this.arrow(...camera.toScreen(middle(to), to.y + to.h), 0, -1, tip, ctx.strokeStyle);
      return;
    }
    const start = this.layout.cardById.get(from.card);
    const goal = this.layout.cardById.get(to.card);
    const link = this.layout.links.find(item => item.source === from.card && item.target === to.card);
    const forward = goal.x > start.x;
    const outX = forward ? start.x + start.w : start.x;
    const inX = forward ? goal.x : goal.x + goal.w;
    run([[middle(from), from.y + from.h], [middle(from), outY], [outX, outY]]);
    let [x, y] = camera.toScreen(outX, outY);
    const curve = (worldX, worldY) => {
      const [toX, toY] = camera.toScreen(worldX, worldY);
      const bend = (toX - x) * 0.5;
      ctx.bezierCurveTo(x + bend, y, toX - bend, toY, toX, toY);
      x = toX; y = toY;
    };
    for (const lane of link?.via || []) {
      curve(lane.left, lane.y);
      [x, y] = camera.toScreen(lane.right, lane.y);
      ctx.lineTo(x, y);
    }
    curve(inX, inY);
    run([[inX, inY], [middle(to), inY], [middle(to), enter]]);
    ctx.stroke();
    if (arrow) this.arrow(...camera.toScreen(middle(to), to.y + to.h), 0, -1, tip, ctx.strokeStyle);
  }

  connect(from, to, arrow, lanes = null) {
    const {ctx, camera} = this;
    const tip = arrow ? 6 : 0;
    let start; let end; let dir;
    if (to.x >= from.x + from.w + 1) {
      start = [from.x + from.w, from.y + from.h / 2]; end = [to.x, to.y + to.h / 2]; dir = [1, 0];
    } else if (from.x >= to.x + to.w + 1 && Math.abs(from.y - to.y) < from.h) {
      start = [from.x, from.y + from.h / 2]; end = [to.x + to.w, to.y + to.h / 2]; dir = [-1, 0];
    } else if (to.y > from.y) {
      start = [from.x + from.w / 2, from.y + from.h]; end = [to.x + to.w / 2, to.y]; dir = [0, 1];
    } else {
      start = [from.x + from.w / 2, from.y]; end = [to.x + to.w / 2, to.y + to.h]; dir = [0, -1];
    }
    const [x0, y0] = camera.toScreen(...start);
    const [x1, y1] = camera.toScreen(...end);
    ctx.beginPath();
    ctx.moveTo(x0, y0);
    if (lanes) {
      let [x, y] = [x0, y0];
      const curve = (toX, toY) => {
        const bend = (toX - x) * 0.5;
        ctx.bezierCurveTo(x + bend, y, toX - bend, toY, toX, toY);
      };
      for (const lane of lanes) {
        curve(...camera.toScreen(lane.x0, lane.y));
        [x, y] = camera.toScreen(lane.x1, lane.y);
        ctx.lineTo(x, y);
      }
      curve(x1 - tip, y1);
      ctx.stroke();
      if (arrow) this.arrow(x1, y1, 1, 0, tip, ctx.strokeStyle);
      return;
    }
    const reach = Math.max(12, Math.abs(dir[0] ? x1 - x0 : y1 - y0) * 0.45);
    ctx.bezierCurveTo(x0 + dir[0] * reach, y0 + dir[1] * reach, x1 - dir[0] * (reach + tip), y1 - dir[1] * (reach + tip),
      x1 - dir[0] * tip, y1 - dir[1] * tip);
    ctx.stroke();
    if (arrow) this.arrow(x1, y1, dir[0], dir[1], tip, ctx.strokeStyle);
  }

  arrow(x, y, dx, dy, size, color) {
    const {ctx} = this;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x - dx * size - dy * size * 0.62, y - dy * size + dx * size * 0.62);
    ctx.lineTo(x - dx * size + dy * size * 0.62, y - dy * size - dx * size * 0.62);
    ctx.fill();
  }

  /** 0 while a table is a plain box, 1 once it is a card with a name. */
  faceLevel() { return this.layout.kind === "direct" ? 1 : ramp(48, 82, TILE.w * this.camera.k); }

  drawTiles(tiles) {
    const {ctx, camera, colors, model} = this;
    const open = this.faceLevel();
    if (open < 1) {
      // A name in the middle of a small card needs quiet tables behind it.
      const recede = card => (card ? 1 - 0.6 * this.titles.get(card).level : 1);
      const buckets = new Map();
      for (const tile of tiles) {
        const color = colors[this.toneOf(tile.id)];
        const alpha = this.emphasis("tables", tile.id) * (color === colors.alert ? 1 : recede(tile.card));
        const key = `${color}|${alpha.toFixed(2)}`;
        if (!buckets.has(key)) buckets.set(key, {color, alpha, tiles: []});
        buckets.get(key).tiles.push(tile);
      }
      const radius = 2.2 * camera.k;
      for (const {color, alpha, tiles: list} of buckets.values()) {
        ctx.globalAlpha = alpha * (1 - open);
        ctx.fillStyle = color;
        ctx.beginPath();
        for (const tile of list) {
          const [x, y] = camera.toScreen(tile.x, tile.y);
          if (radius < 1) ctx.rect(x, y, tile.w * camera.k, tile.h * camera.k);
          else ctx.roundRect(x, y, tile.w * camera.k, tile.h * camera.k, radius);
        }
        ctx.fill();
      }
      // A dot inside the tile, so an alert is not told apart by hue alone.
      const dot = TILE.h * camera.k * 0.19;
      if (dot > 1.2) {
        ctx.fillStyle = colors.bg;
        for (const {color, alpha, tiles: list} of buckets.values()) {
          if (color !== colors.alert) continue;
          ctx.globalAlpha = alpha * (1 - open);
          for (const tile of list) {
            ctx.beginPath();
            ctx.arc(...camera.toScreen(tile.x + tile.w / 2, tile.y + tile.h / 2), dot, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }
    }
    if (open > 0) for (const tile of tiles) this.drawFace(tile, open);
    ctx.globalAlpha = 1;
  }

  drawFace(tile, open) {
    const {camera, model} = this;
    const {k} = camera;
    const object = model.objects.get(tile.id);
    const [x, y] = camera.toScreen(tile.x, tile.y);
    const w = tile.w * k;
    const h = tile.h * k;
    const alpha = this.emphasis("tables", tile.id) * open;
    const direct = this.layout.kind === "direct";
    this.drawShell(object, x, y, w, h, alpha, {hovered: this.focus?.id === tile.id,
      flowing: !direct && (model.up.has(tile.id) || model.down.has(tile.id))});
    this.drawText(object, x, y, w, h, alpha * (direct ? 1 : ramp(58, 88, w)));
  }

  drawShell(object, x, y, w, h, alpha, {hovered = false, flowing = false} = {}) {
    const {ctx, camera, colors} = this;
    ctx.globalAlpha = alpha;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, Math.min(clamp(5, 1.35 * camera.k, 18), h * 0.36));
    ctx.fillStyle = object.external ? colors.bg : colors.face;
    ctx.fill();
    ctx.lineWidth = hovered ? 1.75 : 1;
    ctx.strokeStyle = object.alert ? colors.alert : hovered ? colors.ink : flowing ? colors["tile-strong"] : colors.line;
    ctx.setLineDash(object.external ? [4, 4] : []);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  /** Name, numbers and columns, as much as the box has room for. `refs` turns key columns into arrows. */
  drawText(object, x, y, w, h, textAlpha, {clip = null, refs = null, keys = false} = {}) {
    if (textAlpha <= 0.01) return;
    if (clip && (clip[2] < w - 1 || clip[3] < h - 1)) {
      this.ctx.save();
      this.ctx.beginPath();
      this.ctx.rect(...clip);
      this.ctx.clip();
      this.drawText(object, x, y, w, h, textAlpha, {refs, keys});
      this.ctx.restore();
      return;
    }
    const {ctx, colors} = this;
    ctx.globalAlpha = textAlpha;
    // A box this small holds nothing but its name, which then may come close to the edge.
    const tiny = w < 76;
    const pad = tiny ? 4.5 : clamp(7, w * 0.06, 22);
    const size = tiny ? 9.5 : clamp(10.5, w * 0.064, 13.5) * Math.max(1, w / 420);
    const line = size * (tiny ? 1.16 : 1.28);
    const room = w - pad * 2 - (object.alert ? 12 : 0);
    ctx.textBaseline = "alphabetic";
    ctx.textAlign = "left";
    if (h < 40 && w > h * 3) {
      // A slim row of the lineage: one line, in the middle.
      const slim = Math.min(size, Math.max(9.5, h * 0.72));
      ctx.fillStyle = object.external ? colors.muted : colors.ink;
      this.font(550, slim);
      ctx.fillText(this.cut(object.name, 550, slim, w - 14 - (object.alert ? 12 : 0)), x + 7, y + h / 2 + slim * 0.355);
      if (object.alert) this.dot(x + w - 9, y + h / 2, 3.2, textAlpha);
      return;
    }
    if (object.external) {
      ctx.fillStyle = colors.muted;
      this.font(500, size);
      const under = object.namespace && h > line * 2.4;
      const top = y + h / 2 - (under ? line / 2 : 0) + size * 0.35;
      ctx.fillText(this.cut(object.name, 500, size, room), x + pad, top);
      if (under) {
        ctx.fillStyle = colors.faint;
        this.font(400, size * 0.88);
        ctx.fillText(this.cut(object.namespace, 400, size * 0.88, room), x + pad, top + line);
      }
      return;
    }
    const small = size * 0.88;
    const flat = w > 150 && h < 84;
    const top = flat ? Math.max(4, (h - line - small * 1.35) / 2) : pad;
    const bottom = y + h - (flat ? 2 : pad);
    let cursor = y + top + size * 0.82;
    ctx.fillStyle = colors.ink;
    this.font(600, size);
    const maxLines = w < 150 ? Math.max(1, Math.min(3, Math.floor((h - pad * 1.4) / line + 0.25))) : h > 90 ? 2 : 1;
    for (const text of this.wrap(object.name, 600, size, room, maxLines)) {
      ctx.fillText(text, x + pad, cursor);
      cursor += line;
    }
    if (object.alert) this.dot(x + w - pad - 1, y + top + size * 0.42, clamp(3, w * 0.022, 5), textAlpha);
    if (w < 128) return;
    const smallLine = small * 1.55;
    cursor += small * 0.1;
    if (cursor > bottom + 1) return;
    this.font(400, small);
    ctx.fillStyle = object.alert ? colors.ink : colors.muted;
    const facts = object.alert ? describeFinding(object.findings[0] || {}).title
      : [object.rows === null ? "" : plural(object.rows, "row"), plural(object.fields.length, "column"), object.type === "view" ? "view" : ""].filter(Boolean).join(" · ");
    ctx.fillText(this.cut(facts, 400, small, w - pad * 2), x + pad, cursor);
    cursor += smallLine * 1.2;
    if (w > 330 && object.description) {
      ctx.fillStyle = colors.muted;
      for (const text of this.wrap(object.description, 400, small, w - pad * 2, 2, " ")) {
        if (cursor > bottom) break;
        ctx.fillText(text, x + pad, cursor);
        cursor += small * 1.42;
      }
      cursor += small * 0.4;
    }
    const slots = Math.floor((bottom - cursor) / smallLine) + 1;
    if (slots < 2 || w < 148) return;
    const reveal = textAlpha * ramp(148, 160, w);
    const shown = object.fields.length > slots ? slots - 1 : object.fields.length;
    ctx.globalAlpha = reveal;
    // Between related tables the columns that hold the relation come first.
    const weightOf = field => (object.primaryKey.includes(field.label) ? 0 : refs?.has(field.label) ? 1 : 2);
    const fields = keys ? [...object.fields].sort((a, b) => weightOf(a) - weightOf(b)) : object.fields;
    fields.slice(0, shown).forEach(field => {
      const goal = refs?.get(field.label);
      const type = goal ? this.cut(`→ ${goal}`, 400, small * 0.94, w * 0.5) : this.cut(shortType(field.data_type), 400, small * 0.94, w * 0.34);
      ctx.fillStyle = goal ? colors.muted : colors.faint;
      ctx.textAlign = "right";
      this.font(400, small * 0.94);
      ctx.fillText(type, x + w - pad, cursor);
      ctx.textAlign = "left";
      ctx.fillStyle = colors.ink;
      const weight = object.primaryKey.includes(field.label) ? 600 : 400;
      this.font(weight, small);
      ctx.fillText(this.cut(columnName(field), weight, small, w - pad * 2 - this.width(type, 400, small * 0.94) - 10), x + pad, cursor);
      cursor += smallLine;
    });
    if (shown < object.fields.length) {
      ctx.fillStyle = colors.faint;
      this.font(400, small);
      ctx.fillText(`${object.fields.length - shown} more`, x + pad, cursor);
    }
  }

  drawGroups(near) {
    const {ctx, camera, colors} = this;
    const {k} = camera;
    ctx.textBaseline = "alphabetic";
    ctx.textAlign = "left";
    const size = clamp(10.5, 2.3 * k, 15);
    for (const group of this.layout.groups) {
      const strip = (group.strip || 5) * k;
      const alpha = Math.max(near, group.strip > 9 ? ramp(9, 12, strip) : 0);
      if (alpha <= 0 || !this.onScreen(group)) continue;
      const [x, y] = camera.toScreen(group.x, group.y);
      const w = group.w * k;
      ctx.globalAlpha = alpha * (1 - 0.5 * this.focusLevel);
      ctx.fillStyle = colors.ink;
      this.font(500, size);
      const label = this.cut(group.label, 500, size, w);
      const base = y + strip - Math.min(strip * 0.24, 9);
      ctx.fillText(label, x, base);
      const used = this.width(label, 500, size) + 7;
      if (group.engine && w - used > 60) {
        ctx.fillStyle = colors.faint;
        this.font(400, size);
        ctx.fillText(this.cut(group.engine, 400, size, w - used), x + used, base);
      }
    }
    ctx.globalAlpha = 1;
  }

  dot(x, y, radius, alpha = 1) {
    const {ctx} = this;
    ctx.globalAlpha = alpha;
    ctx.fillStyle = this.colors.alert;
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fill();
  }

  drawBeacon() {
    if (!this.beacon) return;
    const age = (performance.now() - this.beacon.time) / 1600;
    const rect = this.screenRect(this.beacon.id);
    if (age >= 1 || !rect) { this.beacon = null; return; }
    const {ctx} = this;
    const wave = (age * 2) % 1;
    const grow = 3 + wave * 12;
    ctx.globalAlpha = (1 - wave) * 0.8;
    ctx.strokeStyle = this.colors.ink;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(rect.x - grow, rect.y - grow, rect.w + grow * 2, rect.h + grow * 2, 6 + grow);
    ctx.stroke();
    ctx.globalAlpha = 1;
    this.invalidate();
  }

  drawMinimap() {
    const show = !this.scene.active && this.layout.kind !== "direct" && !this.flight && this.homeView && this.camera.k > this.homeView.k * 1.9 && this.camera.view.w > 720;
    if (this.mini.hidden === show) this.mini.hidden = !show;
    if (!show) return;
    const {bounds} = this.layout;
    const w = 168;
    const h = clamp(70, w * bounds.h / bounds.w, 150);
    if (this.miniSize !== `${w}x${h}x${this.ratio}`) {
      this.miniSize = `${w}x${h}x${this.ratio}`;
      this.mini.width = w * this.ratio; this.mini.height = h * this.ratio;
      this.mini.style.width = `${w}px`; this.mini.style.height = `${h}px`;
    }
    const k = Math.min(w / bounds.w, h / bounds.h);
    const x = bounds.x - (w / k - bounds.w) / 2;
    const y = bounds.y - (h / k - bounds.h) / 2;
    this.miniFrame = {x, y, k};
    const ctx = this.mini.getContext("2d");
    ctx.setTransform(this.ratio, 0, 0, this.ratio, 0, 0);
    ctx.clearRect(0, 0, w, h);
    for (const card of this.layout.cards) {
      ctx.fillStyle = card.alerts ? this.colors.muted : this.colors["tile-strong"];
      ctx.globalAlpha = 0.55;
      ctx.beginPath();
      ctx.roundRect((card.x - x) * k, (card.y - y) * k, Math.max(1.5, card.w * k), Math.max(1.5, card.h * k), card.round ? card.r * k : 0);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
    const [left, top] = this.camera.toWorld(0, 0);
    const [right, bottom] = this.camera.toWorld(this.camera.view.w, this.camera.view.h);
    ctx.strokeStyle = this.colors.ink;
    ctx.lineWidth = 1.5;
    ctx.strokeRect((left - x) * k, (top - y) * k, Math.max(5, (right - left) * k), Math.max(4, (bottom - top) * k));
  }

  /** Tells the top bar which system and schema fill the middle of the window. */
  report() {
    let place = {card: null, group: null};
    if (this.layout.kind !== "direct" && this.camera.k > 1.7) {
      const {x, y} = this.camera;
      const inside = box => x >= box.x - 4 && x <= box.x + box.w + 4 && y >= box.y - 4 && y <= box.y + box.h + 4;
      const card = this.layout.cards.find(inside);
      if (card) place = {card: card.id, group: this.camera.k > READABLE * 0.85 ? card.groups.find(inside)?.label || null : null};
    }
    const key = `${place.card}|${place.group}`;
    if (key === this.place) return;
    this.place = key;
    this.onPlace(place);
  }

  // ---------- text ----------

  font(weight, size) { this.ctx.font = `${weight} ${size}px ${FONT}`; }

  width(text, weight, size) {
    const key = `${weight}|${text}`;
    let value = this.widths.get(key);
    if (value === undefined) {
      if (this.widths.size > 40000) this.widths.clear();
      const {font} = this.ctx;
      this.ctx.font = `${weight} 100px ${FONT}`;
      value = this.ctx.measureText(text).width / 100;
      this.ctx.font = font;
      this.widths.set(key, value);
    }
    return value * size;
  }

  /** Whether a row shows the whole name of its table. */
  fits(object, tile) {
    const h = tile.h * this.camera.k;
    return h >= 11 && this.width(object.name, 550, clamp(9.5, h * 0.72, 13.5)) <= tile.w * this.camera.k - 14 - (object.alert ? 12 : 0);
  }

  cut(text, weight, size, room) {
    if (room <= size) return "";
    const full = this.width(text, weight, size);
    if (full <= room) return text;
    let length = Math.max(1, Math.floor(text.length * room / full));
    while (length > 1 && this.width(`${text.slice(0, length)}…`, weight, size) > room) length -= 1;
    return `${text.slice(0, length).trimEnd()}…`;
  }

  /**
   * Breaks names at underscores, dots, hyphens and case changes, never in the middle of a word. When
   * a name is too long it keeps its last word, because the first ones are what neighbours share.
   */
  wrap(text, weight, size, room, maxLines, mode = "") {
    const parts = mode === " " ? text.split(/(?<= )/) : text.split(/(?<=[_.\s-])|(?<=[a-z0-9])(?=[A-Z])/);
    const lines = [];
    let line = "";
    for (let at = 0; at < parts.length; at += 1) {
      const next = line + parts[at];
      if (!line || this.width(next.trimEnd(), weight, size) <= room) { line = next; continue; }
      if (lines.length === maxLines - 1) {
        const last = `…${parts[parts.length - 1]}`;
        const ends = mode !== " " && maxLines > 1 && this.width(last, weight, size) <= room;
        line = ends ? last : line + parts.slice(at).join("");
        break;
      }
      lines.push(line.trimEnd());
      line = parts[at];
    }
    if (line) lines.push(line);
    return lines.map(item => this.cut(item, weight, size, room));
  }
}

export function shortType(type) {
  return String(type || "").toLowerCase().replace(/^character varying/, "varchar").replace(/^timestamp with(out)? time zone/, "timestamp")
    .replace(/^nullable\((.+)\)$/, "$1").replace(/^lowcardinality\((.+)\)$/, "$1");
}
