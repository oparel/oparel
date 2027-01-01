// The flow: one table in the middle, what it is built from on the left, what it feeds on the right.

import {Camera, bindGestures} from "./camera.js";
import {breakable, copyButton, el, mark, svg} from "./dom.js";
import {FLOW, layoutFlow} from "./layout.js";
import {shortType} from "./map.js";
import {arrive, partsOf, still} from "./motion.js";
import {applyFlows, columnName, commandReference, describeFinding, describeFlow, grainOf, jobsOf, number, pathParts, plural, tableAt, textOf, traceFlow} from "./model.js";
import {decideFlow, flowEvidence, jobSources, loadFlow} from "./jobs.js";
import {layerChips, openSheet, pathOf, warningOf} from "./parts.js";
import {codeWords, columnAt, columnTitle, followColumn, hasPath, isSure, layoutPath, mappingBetween, nodeOfField, partOf, saysOf} from "./columns.js";
import {columnCard, madeBlock, mappingList, pathLines, pathTile} from "./followed.js";

const EASE = "cubic-bezier(.22, .8, .2, 1)";
const STACKED = 760;
/** The height that the switch between lineage and details takes at the bottom. */
const SWITCH = 76;

export class FlowView {
  constructor(root, {paths, onOpen, onColumn, onAlert, onTerritory, onLayer, onUngroup, onChange}) {
    this.root = root;
    this.stage = root.querySelector("#flow-stage");
    this.world = root.querySelector("#flow-world");
    this.tip = root.querySelector("#flow-tip");
    this.legend = root.querySelector("#flow-legend");
    Object.assign(this, {paths, onOpen, onColumn, onAlert, onTerritory, onLayer, onUngroup, onChange});
    /** The column that is followed; empty for the picture of whole tables. */
    this.column = "";
    this.camera = new Camera(() => this.apply());
    this.camera.limits = {min: 0.25, max: 1.8};
    this.id = null;
    bindGestures(this.stage, this.camera, {
      ignore: event => this.stacked || Boolean(event.target.closest("[data-scroll]")),
      scrollable: event => {
        if (this.stacked) return true;
        const list = event.target.closest("[data-scroll]");
        return Boolean(list && !event.ctrlKey && list.scrollHeight > list.clientHeight + 1);
      },
    });
    new ResizeObserver(() => {
      const box = root.getBoundingClientRect();
      if (!box.width) return;
      const changed = box.width !== this.camera.view.w || box.height !== this.camera.view.h;
      this.camera.resize(box.width, box.height);
      if (changed && this.id) this.show(this.id, {animate: false, column: this.column});
    }).observe(root);
  }

  get stacked() { return this.camera.view.w < STACKED; }

  setModel(model) { this.model = model; }

  apply() {
    const {x, y, k, view} = this.camera;
    this.world.style.transform = this.stacked ? "none" : `translate(${view.w / 2 - x * k}px, ${view.h / 2 - y * k}px) scale(${k})`;
  }

  screenRects() {
    const rects = new Map();
    const stage = this.stage.getBoundingClientRect();
    for (const node of this.world.querySelectorAll("[data-id]")) {
      const box = node.getBoundingClientRect();
      rects.set(node.dataset.id, {x: box.left - stage.left, y: box.top - stage.top, w: box.width, h: box.height});
    }
    return rects;
  }

  /** `origin` gives a table's rectangle on the previous screen, so it can travel to its new place. */
  show(id, {origin = null, land = null, animate = true, expanded = new Set(), column = "", keep = false} = {}) {
    const object = this.model.objects.get(id);
    if (!object) return;
    const same = this.id === id && this.column === column;
    this.column = column;
    const known = this.paths.now(id);
    if (!known && !(this.paths.has(id) && this.id === id)) {
      void this.paths.read(object).then(paths => {
        if (this.id !== id || !paths?.nodes.size) return;
        this.show(id, {column: this.column, animate: Boolean(this.column), expanded: this.expanded, keep: !this.column});
      });
    }
    const node = known && column ? columnAt(known, object, column) : null;
    if (node && hasPath(known, node)) { this.follow(object, known, node, {origin, animate, same}); return; }
    const before = origin || (this.id && this.world.childElementCount ? this.screenRects() : null);
    const rectBefore = before instanceof Map ? key => before.get(key) : before;
    const scroll = same ? this.world.querySelector("[data-scroll]")?.scrollTop || 0 : 0;
    this.id = id;
    this.expanded = expanded;
    const trace = traceFlow(this.model, id);
    const card = this.buildCard(object, trace);
    this.world.replaceChildren(card);
    this.world.classList.toggle("is-stacked", this.stacked);
    card.style.maxHeight = this.stacked ? "none" : `${Math.max(320, Math.min(680, (this.camera.view.h - SWITCH - 24) / 1.12))}px`;
    card.style.width = this.stacked ? "" : `${FLOW.card}px`;
    const cardHeight = card.offsetHeight;
    const plan = layoutFlow(this.model, id, trace, {expanded, cardHeight});
    if (!trace.upstream.size && !trace.downstream.size) this.addJoins(plan, id);
    this.plan = plan;
    this.build(plan, card, id);
    this.explain(plan, id);
    card.querySelector("[data-scroll]").scrollTop = scroll;
    if (keep) return;
    if (this.stacked) { this.stage.scrollTop = 0; this.apply(); if (land) arrive(card, land.parts); return; }
    this.frame(plan, cardHeight / 2);
    if (land) this.land(card, land); else if (animate) this.animate(rectBefore, same);
  }

  /** Brings everything into view. `bottom` is where the card ends. */
  frame(plan, bottom) {
    this.camera.bounds = plan.bounds;
    const place = this.camera.framing({...plan.bounds, y: plan.bounds.y - 14, h: plan.bounds.h + 14}, {pad: 36, max: 1.12, min: 0.7});
    // What does not fit is cut off at the far end, never at the table itself.
    const near = (from, size, room) => { const half = (room - 72) / 2 / place.k; return size <= half * 2 ? from + size / 2 : Math.min(Math.max(0, from + half), from + size - half); };
    place.x = near(plan.bounds.x, plan.bounds.w, this.camera.view.w);
    if (place.k * plan.bounds.h > this.camera.view.h - 72) place.y = 0;
    // The card keeps clear of the switch below it.
    place.y += Math.max(0, bottom + place.y * -1 - (this.camera.view.h / 2 - SWITCH) / place.k);
    this.homeView = place;
    this.camera.jump(place);
  }

  /** The picture of one column: the same tables in the same places, but only what this column needs. */
  follow(object, paths, node, {origin = null, animate = true, same = false} = {}) {
    const {id} = object;
    const before = origin || (this.id && this.world.childElementCount ? this.screenRects() : null);
    // A tile is called by its side and its table, the card and the tiles of whole tables by the table alone.
    const table = key => { const own = key.includes("|") ? key.slice(key.indexOf("|") + 1) : key; return own.startsWith("graph:") ? own : tableAt(this.model, own)?.id || own; };
    const places = before instanceof Map ? new Map([...before].map(([key, box]) => [table(key), box])) : null;
    const rectBefore = places ? key => before.get(key) || places.get(table(key)) : before;
    this.id = id;
    this.expanded = new Set();
    const card = columnCard({model: this.model, object, paths, node, onColumn: this.onColumn,
      answer: (says, decision, button) => this.decide(object, says, decision, button)});
    this.world.replaceChildren(card);
    this.world.classList.toggle("is-stacked", this.stacked);
    card.style.maxHeight = this.stacked ? "none" : `${Math.max(320, Math.min(560, (this.camera.view.h - SWITCH - 24) / 1.12))}px`;
    card.style.width = this.stacked ? "" : `${FLOW.card}px`;
    const title = card.querySelector("[data-port]");
    const plan = layoutPath(paths, followColumn(paths, node), {id, cardHeight: card.offsetHeight, port: title.offsetTop + 13});
    this.plan = plan;
    const place = (item, box) => { item.style.left = `${box.x}px`; item.style.top = `${box.y}px`; if (box.w) item.style.width = `${box.w}px`; if (box.kind === "tile") item.style.height = `${box.h}px`; return item; };
    place(card, {x: plan.boxes.get(id).x, y: plan.boxes.get(id).y});
    card.dataset.id = id;
    this.world.prepend(pathLines(plan, {onTip: (event, line) => this.showLineTip(event, paths, line), onPress: (event, line) => this.explainLine(event, object, paths, line)}));
    for (const head of plan.heads) {
      const text = head.at ? `${head.at + 1} steps ${head.side < 0 ? "before" : "after"}` : head.side < 0 ? "Made from" : "Used by";
      this.world.append(place(el("h3", {class: "flow-heading", "data-side": head.side, text}), {x: head.x, y: head.y - 32}));
      for (const tile of plan.boxes.values()) if (tile.kind === "tile" && tile.x === head.x) this.world.append(place(pathTile({model: this.model, paths, tile, onColumn: this.onColumn}), tile));
    }
    const draft = plan.links.some(link => !isSure(link.edge));
    this.legend.hidden = this.stacked || !draft;
    this.legend.replaceChildren(...[plan.links.some(link => isSure(link.edge)) ? mark("line", "Data flow") : null, draft ? mark("dash", "Not confirmed") : null].filter(Boolean));
    if (this.stacked) { this.stage.scrollTop = 0; this.apply(); return; }
    this.frame(plan, plan.boxes.get(id).y + plan.boxes.get(id).h);
    if (animate) this.animate(rectBefore, same);
  }

  showLineTip(event, paths, line) {
    if (!event) { this.tip.hidden = true; return; }
    const [edge] = line.edges;
    this.tip.replaceChildren(el("strong", {text: `${columnTitle(paths.nodes.get(line.from))} → ${columnTitle(paths.nodes.get(line.to))}`}),
      el("span", {text: [edge.rule || {copy: "taken over unchanged", expression: "computed"}[edge.how], codeWords(edge.code), line.edges.some(isSure) ? "" : "not confirmed yet"].filter(Boolean).join(" · ")}));
    this.placeTip(event);
  }

  /** What speaks for one line between two columns, with the answer to it. */
  explainLine(event, object, paths, line) {
    this.tip.hidden = true;
    const {clientX: x, clientY: y} = event;
    const anchor = {getBoundingClientRect: () => new DOMRect(x - 40, y - 6, 80, 12)};
    const says = saysOf(paths, line.to).map(item => partOf(paths, item, edge => line.edges.includes(edge))).filter(item => item.edges.length);
    const title = `${columnTitle(paths.nodes.get(line.from))} feeds ${columnTitle(paths.nodes.get(line.to))}`;
    const sheet = openSheet(this.root, anchor, title, el("h3", {text: title}), says.map(item => madeBlock(item,
      {answer: this.model.editable ? async (decision, button) => { if (await this.decide(object, item, decision, button)) sheet.hidePopover(); } : null})));
  }

  /** Confirms or removes where a column comes from. */
  async decide(object, says, decision, button) {
    for (const node of button.parentNode.children) node.disabled = true;
    try {
      await this.paths.decide(this.model, object, says, decision);
      this.onChange();
      this.show(object.id, {animate: false, column: this.column});
      return true;
    } catch (error) {
      button.parentNode.replaceChildren(el("span", {role: "alert", text: error.message}));
      return false;
    }
  }

  /** What the lines mean, as soon as one of them is only a proposal. */
  explain(plan, id) {
    const joins = (plan.joins || []).map(other => this.joinOf(id, other));
    const draft = plan.edges.some(flow => !flow.proven) || joins.some(join => join.proposed);
    const sure = plan.edges.some(flow => flow.proven) || joins.some(join => !join.proposed);
    this.legend.hidden = this.stacked || !draft;
    this.legend.replaceChildren(...[sure ? mark("line", joins.length ? "Join" : "Data flow") : null, draft ? mark("dash", "Not confirmed") : null].filter(Boolean));
  }

  /** Where the card and its words are, for the page that shows the same table next. */
  parts() {
    const card = this.world.querySelector(".flow-card");
    if (!card) return {};
    const box = card.getBoundingClientRect();
    const view = this.stage.getBoundingClientRect();
    return {parts: partsOf(card, box), origin: this.stacked ? null : {x: box.left - view.left, y: box.top - view.top, w: box.width, h: box.height}};
  }

  /** Back from the page of the same table: it shrinks into the card and its words travel along. */
  land(card, {parts, box}) {
    if (still() || !box) return;
    const scale = this.camera.k;
    const now = card.getBoundingClientRect();
    const ground = el("div", {class: "card-ground", "aria-hidden": "true"});
    const late = [...card.querySelectorAll(".field, .flow-card-body > *")].filter(node => node.getBoundingClientRect().top > now.bottom - 12 * scale);
    card.prepend(ground);
    card.classList.add("is-landing");
    for (const node of late) node.classList.add("is-late");
    arrive(card, parts, {scale});
    ground.animate([{transform: `translate(${(box.left - now.left) / scale}px, ${(box.top - now.top) / scale}px) scale(${box.width / now.width}, ${box.height / now.height})`}, {transform: "none"}],
      {duration: 520, easing: "cubic-bezier(.3, .1, .1, 1)"}).finished.catch(() => null).then(() => {
      ground.remove();
      card.classList.remove("is-landing");
      for (const node of late) node.classList.remove("is-late");
    });
    for (const node of this.world.children) if (node !== card) node.animate([{opacity: 0}, {opacity: 1}], {duration: 320, delay: 240, easing: "ease-out", fill: "backwards"});
  }

  home() { if (this.homeView && !this.stacked) this.camera.flyTo(this.homeView); }
  zoom(factor) { this.camera.zoomAt(this.camera.view.w / 2, this.camera.view.h / 2, factor); }

  /** Without any recorded flow, the joins are the most useful neighbours a table has. */
  addJoins(plan, id) {
    const others = [...new Set((this.model.joined.get(id) || []).map(join => (join.source === id ? join.target : join.source)))];
    if (!others.length) return;
    const shown = others.slice(0, FLOW.limit + 2);
    const tall = shown.length * (FLOW.tileH + FLOW.gapY) - FLOW.gapY;
    const x = FLOW.card / 2 + FLOW.gapX;
    shown.forEach((other, at) => plan.boxes.set(other, {id: other, kind: "tile", x, y: -tall / 2 + at * (FLOW.tileH + FLOW.gapY), w: FLOW.tileW, h: FLOW.tileH}));
    plan.joins = shown;
    plan.columns.push({key: "joins", x, y: -tall / 2, side: 1, at: 0, count: others.length, label: "Joined with"});
    plan.bounds = {...plan.bounds, w: x + FLOW.tileW - plan.bounds.x, y: Math.min(plan.bounds.y, -tall / 2), h: Math.max(plan.bounds.h, tall)};
  }

  build(plan, card, id) {
    const place = (node, box) => {
      node.style.left = `${box.x}px`;
      node.style.top = `${box.y}px`;
      if (box.w) node.style.width = `${box.w}px`;
      return node;
    };
    const {boxes} = plan;
    place(card, {x: boxes.get(id).x, y: boxes.get(id).y});
    card.dataset.id = id;
    const lines = svg("svg", {class: "flow-lines", width: 1, height: 1, "aria-hidden": "true"});
    const count = {in: new Map(), out: new Map()};
    const ports = (list, side) => {
      const sorted = [...list].sort((a, b) => {
        const other = flow => boxes.get(side === "in" ? flow.source : flow.target);
        return other(a).y - other(b).y;
      });
      sorted.forEach((flow, at) => count[side].set(flow, sorted.length > 1 ? at / (sorted.length - 1) - 0.5 : 0));
    };
    const byTarget = Map.groupBy ? Map.groupBy(plan.edges, flow => flow.target) : group(plan.edges, "target");
    const bySource = Map.groupBy ? Map.groupBy(plan.edges, flow => flow.source) : group(plan.edges, "source");
    for (const list of byTarget.values()) ports(list, "in");
    for (const list of bySource.values()) ports(list, "out");
    for (const flow of plan.edges) {
      const from = boxes.get(flow.source);
      const to = boxes.get(flow.target);
      const spread = box => (box.kind === "card" ? Math.min(140, box.h * 0.4) : box.h * 0.36);
      const y0 = from.y + from.h / 2 + count.out.get(flow) * spread(from);
      const y1 = to.y + to.h / 2 + count.in.get(flow) * spread(to);
      const x0 = from.x + from.w;
      const x1 = to.x;
      const bend = Math.max(36, (x1 - x0) * 0.5);
      const d = `M${x0} ${y0}C${x0 + bend} ${y0} ${x1 - bend - 6} ${y1} ${x1 - 7} ${y1}`;
      const source = this.model.objects.get(flow.source);
      const spreads = source.alert || this.model.affected.has(flow.source);
      const line = svg("g", {class: `flow-line${spreads ? " is-affected" : ""}${flow.proven ? "" : " is-draft"}`},
        svg("path", {d}), svg("path", {class: "head", d: `M${x1} ${y1}l-7 -4v8z`}), svg("path", {class: "hit", d}));
      line.addEventListener("pointermove", event => this.showTip(event, flow));
      line.addEventListener("pointerleave", () => { this.tip.hidden = true; });
      line.addEventListener("click", ({clientX: x, clientY: y}) => { this.tip.hidden = true; void this.showEvidence({getBoundingClientRect: () => new DOMRect(x - 40, y - 6, 80, 12)}, flow); });
      lines.append(line);
    }
    for (const other of plan.joins || []) {
      const from = boxes.get(id);
      const to = boxes.get(other);
      const y0 = Math.max(from.y + 24, Math.min(from.y + from.h - 24, (to.y + to.h / 2) * 0.35));
      const x0 = from.x + from.w;
      lines.append(svg("g", {class: `flow-line${this.joinOf(id, other).proposed ? " is-draft" : ""}`}, svg("path", {
        d: `M${x0} ${y0}C${x0 + 52} ${y0} ${to.x - 52} ${to.y + to.h / 2} ${to.x} ${to.y + to.h / 2}`})));
    }
    this.world.prepend(lines);
    for (const column of plan.columns) {
      const label = column.label || (column.at ? `${column.at + 1} steps ${column.side < 0 ? "before" : "after"}` : column.side < 0 ? "Built from" : "Feeds");
      this.world.append(place(el("h3", {class: "flow-heading", "data-side": column.side, text: label}), {x: column.x, y: column.y - 32}));
      const members = [...boxes.values()].filter(box => box.kind === "tile" && box.x === column.x);
      for (const box of members) this.world.append(place(this.buildTile(box.id, column.key === "joins" ? this.joinNote(id, box.id) : this.flowNote(box.id, column.side)), box));
      for (const rest of plan.more.filter(item => item.after === column.key)) {
        this.world.append(place(el("button", {class: "flow-tile is-more", type: "button",
          onclick: () => this.show(id, {expanded: new Set([...this.expanded, rest.key])})}, `Show ${rest.count} more`), rest));
      }
    }
  }

  /** Says so when nothing proves that rows move between this table and the one next to it. */
  flowNote(id, side) {
    const inward = this.plan.edges.filter(flow => (side < 0 ? flow.source : flow.target) === id);
    return inward.length && inward.every(flow => flow.indirect) ? `Only ${side < 0 ? "read" : "written"} by the same job` : "";
  }

  joinOf(id, other) { return this.model.joined.get(id).find(item => item.source === other || item.target === other); }

  joinNote(id, other) {
    const join = this.joinOf(id, other);
    return `on ${(join.source === id ? join.from : join.to).join(", ")}${join.proposed ? ", suggested" : ""}`;
  }

  buildTile(id, note = "") {
    const object = this.model.objects.get(id);
    const affected = !object.alert && this.model.affected.has(id);
    const where = pathParts(this.model, object).join(" / ");
    return el(object.external ? "div" : "button", {
      class: `flow-tile${object.external ? " is-external" : ""}${object.alert || affected ? " has-dot" : ""}`,
      type: object.external ? null : "button", "data-id": id, title: object.label,
      onclick: object.external ? null : () => this.onOpen(id),
    }, el("strong", {text: object.name}),
    el("span", {text: object.alert ? describeFinding(object.findings[0] || {}).title : affected ? "May be affected" : note || where}),
    object.alert ? el("i", {class: "dot"}) : affected ? el("i", {class: "dot is-ring"}) : null);
  }

  buildCard(object, trace) {
    const {model} = this;
    const jobs = jobsOf(model, object.id);
    const layers = layerChips(model, object, this.onLayer);
    const joins = [...new Set(model.joined.get(object.id) || [])];
    const alone = !trace.upstream.size && !trace.downstream.size;
    const facts = [["Rows", object.rows === null ? "" : number(object.rows)], ["One row is", grainOf(object).text]].filter(item => item[1]);
    const place = [object.members ? `${plural(object.members, "table")} with the same columns` : object.type === "view" ? "View" : "Table", object.engine].filter(Boolean).join(" in ");
    const paths = this.paths.now(object.id);
    let followed = 0;
    const fields = object.fields.map(field => {
      const note = field.annotation?.description || "";
      const key = object.primaryKey.includes(field.label);
      const path = Boolean(paths && hasPath(paths, nodeOfField(object, field)));
      if (path) followed += 1;
      const row = el(note || path ? "button" : "div", {class: "field", type: note || path ? "button" : null, "aria-expanded": note && !path ? "false" : null},
        el("span", {class: "field-name", "data-part": `name ${field.label}`, "data-line": true}, breakable(columnName(field)), key ? el("em", {text: "key"}) : null),
        el("span", {class: "field-type", "data-part": `type ${field.label}`, "data-side": "right", "data-line": true, text: shortType(field.data_type)}));
      if (path) { row.addEventListener("click", () => this.onColumn(object.id, field.label)); return row; }
      if (!note) return row;
      const detail = el("p", {class: "field-note", text: note, hidden: true});
      row.addEventListener("click", () => {
        detail.hidden = !detail.hidden;
        row.setAttribute("aria-expanded", String(!detail.hidden));
      });
      return el("div", {}, row, detail);
    });
    return el("article", {class: `flow-card${object.alert ? " is-alert" : ""}`, "aria-label": object.label},
      el("header", {},
        el("p", {class: "eyebrow", "data-part": "eyebrow", text: place}),
        el("h2", {"data-part": "title", "data-line": true}, breakable(object.name)),
        el("p", {class: "path", "data-part": "path"}, pathOf(model, object, this.onTerritory)),
        copies(model, object)),
      el("div", {class: "flow-card-body", "data-scroll": true, tabindex: 0},
        warningOf(model, object, this.onAlert),
        object.description ? el("div", {"data-part": "lead"}, this.clamped(object.description, textOf(object.annotation).draft)) : null,
        facts.length ? el("dl", {class: "facts", "data-part": "facts"}, facts.map(([name, value]) => el("div", {}, el("dt", {text: name}), el("dd", {text: value, title: value})))) : null,
        jobs.length ? el("section", {}, el("h3", {text: "Loaded by"}), jobs.slice(0, 4).map(job => this.jobRow(job, object.id)),
          jobs.length > 4 ? el("p", {class: "quiet", title: jobs.slice(4).map(job => job.label).join("\n"), text: `and ${jobs.length - 4} more`}) : null) : null,
        model.partial ? el("p", {class: "quiet", text: `Only ${number(model.partial.shown)} of ${number(model.partial.total)} data flows are loaded, so some may be missing here.`})
          : object.members ? el("p", {class: "quiet"}, "They are shown as one table here. ", el("button", {class: "text-link", type: "button", onclick: () => this.onUngroup(object), text: "Show each one"}))
          : alone ? el("p", {class: "quiet", text: "No data flow is recorded for this table."}) : null,
        layers.length ? el("section", {}, el("h3", {text: "Semantic layers"}), el("div", {class: "chips"}, layers)) : null,
        fields.length ? el("section", {}, el("h3", {"data-part": "columns"}, plural(fields.length, "column"), followed ? el("span", {class: "is-hint", text: " · press one to follow it"}) : null), el("div", {class: "fields"}, fields)) : null,
        joins.length > (alone ? FLOW.limit + 2 : 0) ? el("section", {}, el("h3", {text: "Joins"}), el("div", {class: "chips"}, joins.map(join => {
          const other = model.objects.get(join.source === object.id ? join.target : join.source);
          return el("button", {class: "chip", type: "button", onclick: () => this.onOpen(other.id),
            title: `${join.from.join(", ")} = ${join.to.join(", ")}`}, other.name, join.proposed ? el("em", {text: "suggested"}) : null);
        }))) : null));
  }

  clamped(text, draft) {
    const paragraph = el("p", {class: `description${draft ? " is-draft" : ""}`, text});
    if (text.length < 190) return paragraph;
    paragraph.classList.add("is-clamped");
    const more = el("button", {class: "text-link", type: "button", onclick: () => {
      const open = paragraph.classList.toggle("is-clamped");
      more.textContent = open ? "Read more" : "Read less";
    }}, "Read more");
    return el("div", {}, paragraph, more);
  }

  jobRow(job, id) {
    const full = this.model.jobs.get(job.process_id);
    return el("div", {class: "job"}, el("button", {type: "button", "aria-haspopup": "dialog", onclick: event => this.explainJob(event.currentTarget, job, id)}, breakable(job.label)),
      full?.summary ? el("p", {text: full.summary}) : null);
  }

  async explainJob(anchor, job, id) {
    const evidence = el("div", {class: "details-evidence"});
    const sheet = openSheet(this.root, anchor, job.label, el("h3", {}, breakable(job.label)), evidence);
    const flows = this.model.up.get(id).filter(flow => flow.processes.some(process => process.process_id === job.process_id));
    evidence.replaceChildren(...await jobSources(job.process_id, flows).catch(error => [el("p", {role: "alert", text: error.message})]));
    sheet.place();
  }

  /** What speaks for one line: its columns, the job, its code and, when editing is on, an answer. */
  async showEvidence(anchor, flow) {
    const {model} = this;
    const [from, to] = [flow.source, flow.target].map(id => model.objects.get(id).name);
    const evidence = el("div", {class: "details-evidence"});
    const answers = el("div", {class: "details-answers"});
    const sheet = openSheet(this.root, anchor, `${from} feeds ${to}`, el("h3", {text: `${from} feeds ${to}`}),
      flow.proven ? null : el("p", {text: `${describeFlow(flow)[0].toUpperCase()}${describeFlow(flow).slice(1)}.`}), evidence, answers);
    const fail = error => { evidence.replaceChildren(el("p", {role: "alert", text: error.message})); sheet.place(); };
    const [detail, paths] = await Promise.all([loadFlow(flow.id).catch(fail), this.paths.read(model.objects.get(flow.target))]);
    if (!detail || !sheet.isConnected) return;
    const rows = paths ? mappingBetween(paths, model, flow.source, flow.target) : [];
    sheet.classList.toggle("is-wide", rows.length > 0);
    evidence.replaceChildren(...[rows.length ? mappingList(rows, {onColumn: this.onColumn, target: flow.target}) : null, ...flowEvidence(detail, {named: rows.length > 0})].filter(Boolean));
    const confirmed = flow.state === "validated";
    // There is no way back from here, so a line that someone has confirmed takes a second press.
    const button = (text, decision, quiet, sure = true) => el("button", {class: `small-button${quiet ? " is-quiet" : ""}`, type: "button", onclick: async () => {
      if (!sure) { answers.replaceChildren(button("Remove this line", decision, false)); answers.firstChild.focus(); return; }
      for (const node of answers.children) node.disabled = true;
      const flows = await decideFlow(detail, decision).catch(fail);
      if (!flows) return;
      applyFlows(this.model, flows);
      this.paths.clear();
      this.onChange();
      sheet.hidePopover();
      this.show(this.id, {animate: false, expanded: this.expanded});
    }}, text);
    const open = rows.filter(row => row.byHand && !row.edges.every(isSure));
    // Confirming the line itself counts for its columns as well.
    if (model.editable && confirmed && open.length) answers.append(el("button", {class: "small-button", type: "button", text: `Confirm ${open.length > 1 ? `all ${open.length} columns` : "this column"}`, onclick: async event => {
      event.currentTarget.disabled = true;
      const done = await this.paths.decide(model, model.objects.get(flow.target), {edges: open.flatMap(row => row.edges)}, "validate").then(() => true, fail);
      if (!done) return;
      this.onChange();
      sheet.hidePopover();
      this.show(this.id, {animate: false, expanded: this.expanded});
    }}));
    if (model.editable && !flow.indirect) answers.append(...[confirmed ? null : button("Confirm", "validate", false), button("Remove", "reject", true, !confirmed)].filter(Boolean));
    sheet.place();
  }

  showTip(event, flow) {
    const names = [...new Map(flow.processes.map(item => [item.label, item])).values()];
    this.tip.replaceChildren(...names.slice(0, 3).flatMap(item => [el("strong", {text: item.label}),
      el("span", {text: [item.kind, !flow.indirect && item.operation?.replaceAll("_", " "), describeFlow(flow)].filter(Boolean).join(" · ")})]));
    this.placeTip(event);
  }

  placeTip(event) {
    this.tip.hidden = false;
    const stage = this.stage.getBoundingClientRect();
    const x = Math.min(event.clientX - stage.left + 14, stage.width - this.tip.offsetWidth - 8);
    this.tip.style.transform = `translate(${Math.round(x)}px, ${Math.round(event.clientY - stage.top + 16)}px)`;
  }

  animate(rectBefore, same) {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const {x: cx, y: cy, k, view} = this.camera;
    for (const node of this.world.querySelectorAll("[data-id]")) {
      const box = this.plan.boxes.get(node.dataset.id);
      const from = rectBefore?.(node.dataset.id);
      const visible = from && from.x < view.w && from.y < view.h && from.x + from.w > 0 && from.y + from.h > 0;
      if (visible && from.w > 4) {
        const left = (from.x - view.w / 2) / k + cx - box.x;
        const top = (from.y - view.h / 2) / k + cy - box.y;
        const sx = from.w / k / node.offsetWidth;
        const sy = from.h / k / node.offsetHeight;
        node.animate([{transform: `translate(${left}px, ${top}px) scale(${sx}, ${sy})`, opacity: 0.35}, {transform: "none", opacity: 1}],
          {duration: 460, easing: EASE, fill: "backwards"});
      } else if (!same) {
        node.animate([{transform: `translateX(${box.x < 0 ? -18 : 18}px)`, opacity: 0}, {transform: "none", opacity: 1}],
          {duration: 340, delay: 120, easing: EASE, fill: "backwards"});
      }
    }
    for (const node of this.world.querySelectorAll(".flow-lines, .flow-heading, .is-more")) {
      node.animate([{opacity: 0}, {opacity: 1}], {duration: 280, delay: same ? 0 : 240, easing: "ease-out", fill: "backwards"});
    }
  }
}

/** The two ways to name a table elsewhere: as the database does, and as `--object` of the command line. */
export function copies(model, object) {
  if (object.members || !object.reference) return null;
  return el("div", {class: "copies"}, copyButton("Copy name", object.reference), copyButton("Copy CLI reference", commandReference(model, object)));
}

function group(items, key) {
  const groups = new Map();
  for (const item of items) { if (!groups.has(item[key])) groups.set(item[key], []); groups.get(item[key]).push(item); }
  return groups;
}

