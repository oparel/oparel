// The page of one table: what it holds, what each column means and where a column points.
// Every text is its own editor. Black words are confirmed, grey ones wait for a person.

import {api, breakable, editable, el, icon} from "./dom.js";
import {copies} from "./flow.js";
import {shortType} from "./map.js";
import {applyAnnotation, applyEdge, applyFlows, applyGrain, authorOf, columnName, coverageOf, grainOf, joinTargets, listed, number, openQuestions, pairsOf, pathParts, plural, textOf} from "./model.js";
import {arrive, grow, partsOf, redraw} from "./motion.js";
import {hasOrigins, isExplained, nodeOfField, saysOf, sourceChoices} from "./columns.js";
import {originCell, originLines, originPlace} from "./followed.js";
import {decideFlow, loadFlow} from "./jobs.js";
import {layerChips, openSheet, pathOf, warningOf} from "./parts.js";
import {Review} from "./review.js";
import {Saves} from "./saves.js";

const BY_HAND = "Written in the browser";
/** So many tables that point here are named; the others are one click away. */
const NAMED = 6;
const STATES = {validated: "confirmed", reviewed: "confirmed", review_required: "to be checked again, because the table changed", deferred: "set aside for later"};
const wordsOf = (object, column) => { const {text, draft} = textOf((column || object).annotation); return `${draft} ${text}`; };
const grainSeen = object => JSON.stringify([object.grain, object.grainReview]);
const conflict = typed => `Someone else changed this in the meantime. ${typed ? "Your text is still here, Enter saves it." : "This is how it is now."}`;

export class DetailsView {
  constructor(root, {paths, onTable, onColumn, onOrigins, onTerritory, onAlert, onLayer, onChange, onReload, onReview, onNext, onLeave}) {
    this.root = root;
    Object.assign(this, {paths, onTable, onColumn, onOrigins, onTerritory, onAlert, onLayer, onChange, onReload, onReview, onNext, onLeave});
    /** Whether the columns say where they come from instead of what they mean. */
    this.origins = false;
    this.id = null;
    this.review = null;
    this.open = new Set();
    /** What went wrong, by row. */
    this.problems = new Map();
    /** Texts that are on their way to the server, by table and row. */
    this.typed = new Map();
    /** By table, what was typed there and is neither saved nor given up. */
    this.aside = new Map();
    this.saves = new Saves(onReload, busy => root.classList.toggle("is-busy", busy));
  }

  /** A text that is being typed while its row changes elsewhere stays open and says so. */
  setModel(model) {
    const open = this.unsaved();
    const aside = [...this.aside.values()].flatMap(texts => [...texts.values()]);
    this.saves.replace(() => { this.model = model; }, [...open, ...aside]);
    for (const {row, changed} of open) if (changed) this.problems.set(row, conflict(true));
    for (const text of aside) if (text.changed) text.note = conflict(true);
  }

  /** A text of a row, with a way to see whether the row still says what it said. */
  text(id, row, typed, note = null) {
    return {row, typed, note, seen: this.seen(id, row.startsWith("column ") ? row.slice(7) : "", row === "grain" ? grainSeen : wordsOf)};
  }

  unsaved() {
    return [...this.root.querySelectorAll(".is-editing")].map(node => {
      const {row} = node.closest("[data-row]").dataset;
      return {...this.text(this.id, row, node.textContent.trim(), this.problems.get(row)), words: node.words};
    });
  }

  /** While the columns say where they come from, the texts about them have no place on the page. */
  hides(row) { return !this.review && row.startsWith("column ") && this.showsOrigins; }

  get showsOrigins() {
    const paths = this.origins && this.paths.now(this.id);
    return Boolean(paths && this.object && hasOrigins(paths, this.object));
  }

  /** Before the page is drawn again: what loses its place waits, and what has one again is returned. */
  turn() {
    for (const text of this.unsaved()) if (this.hides(text.row)) this.keep(text);
    return this.takeBack(row => !this.hides(row));
  }

  /** Only a text that says something new is worth waiting for. */
  keep(text) {
    if (!text.typed || text.typed === text.words) return;
    this.putAside(this.id, text);
    this.problems.delete(text.row);
  }

  reopen(texts) { for (const {row, typed} of texts) this.textIn(row)?.reopen(typed); }

  putAside(id, text) { this.aside.set(id, (this.aside.get(id) || new Map()).set(text.row, text)); }

  /** Texts that were put aside for the table in view and have a place on the page that comes next. */
  takeBack(fits) {
    const texts = this.aside.get(this.id);
    const found = [...(texts?.values() || [])].filter(text => fits(text.row));
    for (const text of found) {
      texts.delete(text.row);
      if (text.note) this.problems.set(text.row, text.note);
    }
    if (!texts?.size) this.aside.delete(this.id);
    return found;
  }

  get busy() { return this.saves.busy; }

  get object() { return this.model.objects.get(this.id); }

  /** `parts` and `origin` say where the same words stood on the last screen, so they can travel here. */
  show(id, {parts = null, origin = null, review = false} = {}) {
    const fresh = this.id !== id;
    const turned = review !== Boolean(this.review);
    if (!review && !this.paths.now(id)) void this.paths.read(this.model.objects.get(id)).then(paths => { if (this.id === id && !this.review && paths?.nodes.size) this.draw(); });
    if (!fresh && !turned && (review || !(parts || origin)) && this.root.childElementCount) { this.draw(); return; }
    for (const text of this.unsaved()) this.keep(text);
    if (fresh) { this.id = id; this.open = new Set(); this.allNamed = false; }
    if (fresh || turned) { this.problems.clear(); this.review = review ? new Review(this, this.onLeave, this.onNext) : null; }
    if (review) { this.draw(); return; }
    const back = this.takeBack(row => !this.hides(row));
    this.root.replaceChildren(this.page());
    this.showSent();
    this.reopen(back);
    this.root.scrollTop = 0;
    grow(this.root, origin, "is-raised");
    arrive(this.root, parts);
  }

  /** What the lineage view needs to take the words back. */
  parts() {
    const page = this.root.querySelector(".details-page")?.getBoundingClientRect();
    const view = this.root.getBoundingClientRect();
    return {parts: partsOf(this.root, view), box: page && {left: page.left - 40, top: view.top, width: page.width + 80, height: view.height}};
  }

  draw() {
    if (this.review) this.review.draw();
    else {
      const back = this.turn();
      redraw(this.root, this.page());
      this.reopen(back);
    }
    this.showSent();
  }

  /** What was just typed stands on the page before the server has answered. */
  showSent() {
    for (const {id, row, text} of this.typed.values()) { const says = id === this.id && this.textIn(row); if (says && !says.isContentEditable) says.textContent = text; }
  }

  page() {
    const {model, object} = this;
    const place = [object.type === "view" ? "View" : "Table", object.engine].filter(Boolean).join(" in ");
    const waiting = openQuestions(model, object).length;
    const known = textOf(object.annotation);
    const text = known.text || object.comment;
    return el("article", {class: "details-page", "aria-label": object.label},
      el("header", {class: "details-top"}, el("div", {},
        el("p", {class: "eyebrow", "data-part": "eyebrow", text: place}),
        el("h1", {"data-part": "title", "data-line": true}, breakable(object.name)),
        el("p", {class: "path", "data-part": "path"}, pathOf(model, object, this.onTerritory)),
        copies(model, object)),
      !waiting ? null : this.model.editable ? el("button", {class: "details-review", type: "button", "data-row": "open", onclick: this.onReview}, "Review", el("span", {text: `${number(waiting)} not confirmed`}))
        : el("p", {class: "details-open", "data-row": "open", text: `${number(waiting)} not confirmed`})),
      warningOf(model, object, this.onAlert),
      el("div", {class: "details-lead", "data-row": "lead", "data-part": "lead"},
        this.says("lead", text, known.draft, value => this.describe("lead", "", value), "What is in this table?"),
        known.draft ? this.confirmButton("lead", object.name, "") : null, this.note("lead")),
      this.reminder(),
      this.facts(object),
      this.offer(object),
      this.columns(object));
  }

  /** The columns with what they mean, or with where they come from as soon as that is recorded for some of them. */
  columns(object) {
    const paths = this.paths.now(object.id);
    const known = Boolean(paths && hasOrigins(paths, object));
    const shown = this.showsOrigins;
    const missing = shown ? object.fields.filter(field => !isExplained(paths, nodeOfField(object, field))).length : 0;
    const side = (text, on) => el("button", {type: "button", "aria-pressed": String(on === shown), onclick: () => { if (on !== shown) this.onOrigins(on); }, text});
    return el("section", {class: `details-columns${shown ? " is-origins" : ""}`},
      el("h2", {"data-row": "columns", "data-part": "columns"}, el("span", {text: `${plural(object.fields.length, "column")}${missing ? `, ${number(missing)} without a recorded origin` : ""}`}),
        known ? el("span", {class: "details-sides", role: "group", "aria-label": "What the columns show"}, side("Meaning", false), side("Origin", true)) : null),
      object.fields.map(column => this.row(object, column, shown ? paths : null)));
  }

  says(row, text, draft, onSave, placeholder) {
    return editable(text, {draft, onSave: this.model.editable ? onSave : null, onCancel: () => this.giveUp(row), placeholder: this.model.editable ? placeholder : "No description"});
  }

  /** Esc takes back what was typed, and with it the note about it. */
  giveUp(row) {
    if (this.problems.delete(row)) this.draw();
    this.textIn(row)?.focus();
  }

  note(row) {
    return this.problems.has(row) ? el("p", {class: "details-problem", role: "alert"}, el("i", {class: "dot"}), this.problems.get(row)) : null;
  }

  /** Text that was typed on the page of another table waits there, and that about a column on the side of its meaning. */
  reminder() {
    const other = [...this.aside.keys()].map(id => this.model.objects.get(id)).find(Boolean);
    return other ? el("p", {class: "details-problem", role: "alert", "data-row": "reminder"}, el("i", {class: "dot"}),
      el("span", {}, "What you typed for ", el("button", {class: "text-link", type: "button", onclick: () => (other.id === this.id ? this.onOrigins(false) : this.onTable(other.id)), text: other.called}), " is not saved yet.")) : null;
  }

  /** Stands next to the text it is about, because a join in the same row has an answer of its own. */
  confirmButton(row, name, column) {
    if (!this.model.editable) return null;
    return el("button", {class: "details-act", type: "button", "aria-label": `Confirm the text of ${name}`, onclick: () => this.confirm(row, column)}, "Confirm");
  }

  facts(object) {
    const grain = grainOf(object);
    const layers = layerChips(this.model, object, this.onLayer);
    return el("dl", {class: "details-facts", "data-part": "facts"},
      el("div", {class: "details-grain", "data-row": "grain"}, el("dt", {text: "One row is"}),
        el("dd", {}, editable(grain.text, {draft: grain.draft, placeholder: "not known", onSave: this.model.editable ? value => this.saveGrain(value) : null, onCancel: () => this.giveUp("grain")}), this.note("grain"))),
      object.rows === null ? null : el("div", {}, el("dt", {text: "Rows"}), el("dd", {text: number(object.rows)})),
      this.referencedBy(object),
      layers.length ? el("div", {}, el("dt", {text: "Semantic layers"}), el("dd", {class: "chips"}, layers)) : null);
  }

  /** The tables with a column that points here; only suggested ones are grey. */
  referencedBy(object) {
    const from = new Map();
    for (const join of this.model.joined.get(object.id) || []) if (join.target === object.id) from.set(join.source, Boolean(from.get(join.source) ?? true) && join.proposed);
    if (!from.size) return null;
    const known = [...from].map(([id, proposed]) => ({table: this.model.objects.get(id), proposed})).sort((a, b) => Number(a.proposed) - Number(b.proposed) || a.table.called.localeCompare(b.table.called));
    const shown = this.allNamed || known.length <= NAMED + 1 ? known : known.slice(0, NAMED);
    return el("div", {"data-row": "referenced"}, el("dt", {text: "Referenced by"}), el("dd", {class: "details-from"},
      shown.map(({table, proposed}) => el("button", {class: `details-join${proposed ? " is-draft" : ""}`, type: "button", "aria-label": `${table.called}${proposed ? ", suggested" : ""}`, onclick: () => this.onTable(table.id), text: table.called})),
      shown.length < known.length ? el("button", {class: "details-act", type: "button", onclick: () => { this.allNamed = true; this.draw(); }, text: `${known.length - shown.length} more`}) : null));
  }

  /** A measured or declared key, as one sentence with its evidence and an answer. */
  offer(object) {
    if (!this.model.editable) return null;
    const {grainReview: review, primaryKey} = object;
    if (review?.state === "proposed") {
      const unique = review.rows === review.distinct;
      const several = review.fields.length > 1;
      return this.offerRow(`${listed(review.fields)} ${several ? "together are" : "is"} ${unique ? "unique" : "almost unique"}.`,
        unique ? `Checked on all ${number(review.rows)} rows.` : `${number(review.distinct)} of ${number(review.rows)} rows differ.`, review.fields, true);
    }
    return !grainOf(object).text && primaryKey.length ? this.offerRow(`${listed(primaryKey)} ${primaryKey.length > 1 ? "together are" : "is"} the primary key.`, "Declared in the database.", primaryKey, false) : null;
  }

  offerRow(sentence, evidence, fields, measured) {
    return el("div", {class: "details-offer", "data-row": "offer", "data-part": "offer"}, el("p", {}, `${sentence} `, el("span", {text: evidence})),
      measured ? el("button", {class: "small-button is-quiet", type: "button", onclick: () => this.saveGrain(null)}, "Dismiss") : null,
      el("button", {class: "small-button", type: "button", onclick: () => this.saveGrain(listed(fields))}, "Use as grain"));
  }

  row(object, column, origins = null) {
    const key = `column ${column.label}`;
    const known = textOf(column.annotation);
    const open = this.open.has(column.label);
    const joins = (this.model.pointers.get(object.id) || []).filter(join => join.from.includes(column.label));
    const aim = join => {
      const {called} = this.model.objects.get(join.target);
      const field = `${called}.${join.to[join.from.indexOf(column.label)]}`;
      return {field: `${field}${join.part ? ", with a part of its text" : ""}`, text: joins.some(other => other !== join && other.target === join.target) ? field : called};
    };
    return el("div", {class: `details-row${open ? " is-open" : ""}`, "data-row": key},
      el("button", {class: "details-name", type: "button", "aria-expanded": String(open), onclick: () => { if (!this.open.delete(column.label)) this.open.add(column.label); this.draw(); }},
        el("span", {"data-part": `name ${column.label}`, "data-line": true}, breakable(columnName(column)), object.primaryKey.includes(column.label) ? el("em", {text: "key"}) : null)),
      origins ? this.origin(object, column, origins, key) : [
        el("div", {class: "details-meaning", "data-part": `meaning ${column.label}`}, this.says(key, known.text, known.draft, value => this.describe(key, column.label, value), "Add a description"), this.note(key)),
        known.draft ? this.confirmButton(key, columnName(column), column.label) : null],
      origins ? el("div", {class: "details-refers"}, originPlace(origins, nodeOfField(object, column))) : el("div", {class: "details-refers"},
        joins.map(join => el("button", {class: `details-join${join.proposed ? " is-draft" : ""}`, type: "button", "data-part": `join ${join.id}`, "aria-haspopup": "dialog",
          "aria-label": `${column.label} refers to ${aim(join).field}${join.proposed ? ", suggested" : ""}`, onclick: event => this.explain(event.currentTarget, column, join)}, icon("right", 12), el("span", {text: aim(join).text}))),
        joins.length ? null : el("span", {class: "details-type", "data-part": `type ${column.label}`, "data-side": "right", "data-line": true, text: shortType(column.data_type)})),
      open ? this.more(object, column, joins, Boolean(origins)) : null);
  }

  /** Where a column comes from, in the place of its meaning, with an answer as short as the one to a text. */
  origin(object, column, paths, key) {
    const id = nodeOfField(object, column);
    const open = saysOf(paths, id).filter(says => says.byHand && says.edges.some(edge => edge.state === "draft"));
    return [el("div", {class: "details-meaning"}, originCell(this.model, paths, id, () => this.onColumn(object.id, column.label), this.model.editable ? anchor => this.chooseSource(anchor, column) : null), this.note(key)),
      open.length === 1 && this.model.editable ? el("button", {class: "details-act", type: "button", "aria-label": `Confirm the origin of ${columnName(column)}`, onclick: () => this.decideOrigin(column, open[0], "validate")}, "Confirm") : null];
  }

  decideOrigin(column, says, decision) { return this.changeOrigin(column, object => this.paths.decide(this.model, object, says, decision)); }

  changeOrigin(column, change) {
    const state = object => { const paths = this.paths.now(object.id); return paths ? JSON.stringify(saysOf(paths, nodeOfField(object, column)).map(item => [item.state, item.edges.map(edge => edge.id)])) : ""; };
    return this.act(`column ${column.label}`, {column: column.label, look: state,
      send: async object => { await change(object); return {}; }, apply: () => {}});
  }

  chooseSource(anchor, column) {
    const {model, object} = this;
    this.pick(anchor, `${columnName(column)} is made from`, {placeholder: "Table or column", empty: "Type the name of a column or its table.",
      find: query => sourceChoices(model, object, column, query),
      show: ({table, field}) => [columnName(field), `${table.name}${table.engine ? ` in ${table.engine}` : ""}`],
      onPick: from => this.changeOrigin(column, at => this.paths.connect(model, at, column, from))});
  }

  more(object, column, joins, origins) {
    const {annotation} = column;
    const paths = this.paths.now(object.id);
    const id = nodeOfField(object, column);
    const line = (name, ...value) => (value.flat().filter(Boolean).length ? [el("dt", {text: name}), el("dd", {}, ...value)] : []);
    const author = authorOf(annotation);
    return el("dl", {class: "details-more"},
      origins ? line("Meaning", textOf(annotation).text) : [],
      paths ? originLines({model: this.model, paths, id, said: origins, onColumn: this.onColumn, onFollow: () => this.onColumn(object.id, column.label), line,
        answer: this.model.editable ? (says, decision) => this.decideOrigin(column, says, decision) : null, onAdd: this.model.editable && paths.nodes.get(id)?.kind !== "measure" ? anchor => this.chooseSource(anchor, column) : null}) : [],
      line("Type", `${column.data_type || "unknown"}${column.is_nullable === false ? ", never empty" : column.is_nullable ? ", may be empty" : ""}`),
      !joins.length && this.model.editable ? line("Refers to", el("button", {class: "text-link", type: "button", "aria-haspopup": "dialog", onclick: event => this.choose(event.currentTarget, column, null)}, "Choose a table")) : [],
      line("Watch out", (annotation?.warnings || []).map(text => el("p", {text}))),
      line("Other names", (annotation?.synonyms || []).join(", ")),
      line("Text", author ? [author, el("span", {text: ` · ${STATES[annotation.state] || "not confirmed"}`})] : ""));
  }

  // ---------- where a column points ----------

  explain(anchor, column, join) {
    const target = this.model.objects.get(join.target);
    const act = this.model.editable && !join.declared;
    const evidence = el("div", {class: "details-evidence"});
    const button = (text, run, quiet = true) => el("button", {class: `small-button${quiet ? " is-quiet" : ""}`, type: "button", onclick: run}, text);
    const sheet = openSheet(this.root, anchor, `${column.label} refers to ${target.called}`,
      el("h3", {}, `${column.label} refers to `, el("button", {class: "text-link", type: "button", onclick: () => this.onTable(target.id), text: target.called})),
      join.graph ? null : el("p", {text: `In ${pathParts(this.model, target).join(" / ")}`}), el("p", {text: pairsOf(join)}), evidence,
      join.declared ? el("p", {text: "Declared in the database."}) : join.reason ? this.reason(join.reason) : null,
      act ? el("div", {class: "details-answers"}, join.proposed ? button("Confirm", () => { sheet.hidePopover(); void this.decide(column, join, "validated"); }, false) : null,
        join.graph && join.from.length === 1 ? button("Change", () => this.choose(anchor, column, join)) : null, button("Remove", () => { sheet.hidePopover(); void this.decide(column, join, "rejected"); })) : null);
    if (join.graph) void this.measured(join, evidence).then(() => sheet.place());
  }

  /** Agents explain at length. Two lines are enough next to the numbers, a press shows the rest. */
  reason(text) {
    const node = el("button", {class: "details-reason", type: "button", "aria-expanded": "false", text, onclick: () => { node.setAttribute("aria-expanded", String(node.getAttribute("aria-expanded") !== "true")); node.closest("[popover]")?.place?.(); }});
    return node;
  }

  /** Row counts from earlier discovery runs, when there are any. */
  async measured(join, node) {
    const answer = await api(`/api/relationship/evidence?graph=${encodeURIComponent(join.graph)}&id=${encodeURIComponent(join.id)}`).catch(() => ({evidence: []}));
    const coverage = coverageOf(answer.evidence);
    if (!coverage.length || !node.isConnected) return;
    node.append(...coverage.flatMap(({title, lines}) => [el("p", {text: title}),
      this.bars(lines.map(line => ({...line, text: `${number(line.matched)} of ${number(line.evaluated)}`})))]));
  }

  /** One line per measurement; the best one is black. */
  bars(lines) {
    return el("div", {class: "details-bars"}, lines.flatMap(({name, share, best, text}) => {
      const bar = el("i", {class: best ? "is-best" : null});
      bar.style.setProperty("--share", share);
      return [el("span", {text: name}), bar, el("b", {text})];
    }));
  }

  choose(anchor, column, join) {
    const {model, object} = this;
    this.pick(anchor, `${column.label} refers to`, {placeholder: "Table or column", empty: "Type the name of a table.", nothing: "No table or column with this name in this database.",
      find: query => joinTargets(model, object, column, query), show: item => [item.table.called, item.field.label], onPick: item => this.point(column, join, item)});
  }

  /** A short list that narrows while a person types. */
  pick(anchor, title, {placeholder, empty, nothing = "No table or column with this name.", find, show: words, onPick}) {
    const list = el("div", {class: "details-targets"});
    const input = el("input", {type: "search", placeholder, "aria-label": title, autocomplete: "off", spellcheck: "false", maxlength: "200"});
    const sheet = openSheet(this.root, anchor, title, el("h3", {text: title}), input, list);
    const show = () => {
      const found = find(input.value);
      list.replaceChildren(...(found.length ? found.map(item => {
        const [name, more] = words(item);
        return el("button", {type: "button", onclick: () => { sheet.hidePopover(); void onPick(item); }}, el("strong", {text: name}), el("span", {text: more}));
      }) : [el("p", {text: input.value.trim() ? nothing : empty})]));
      sheet.place();
    };
    input.addEventListener("input", show);
    input.addEventListener("keydown", event => { if (event.key === "Enter" && !event.isComposing) list.querySelector("button")?.click(); });
    show();
    input.focus();
  }

  // ---------- saving ----------

  body(object, more = {}) { return {graph: object.graph, revision: this.model.graphs.get(object.graph).revision, ...more}; }

  /** The text of a row that can be edited. */
  textIn(row) { return [...([...this.root.querySelectorAll("[data-row]")].find(node => node.dataset.row === row)?.querySelectorAll(".says") || [])].find(node => node.reopen); }

  /** The table and the column as they are loaded now; either may be gone. */
  at(id, column) {
    const object = this.model.objects.get(id);
    return [object, column ? object?.fields.find(item => item.label === column) : null];
  }

  /** Reads what a person has in view when they answer, `null` once it is gone. */
  seen(id, column, look) {
    return () => {
      const [object, field] = this.at(id, column);
      return object && field !== undefined ? look(object, field) : null;
    };
  }

  /**
   * What was typed while another save is under way waits for its turn; a second press on a button
   * does not. After a conflict the page shows the other text and keeps what was typed here open.
   */
  async act(row, {column = "", look, send, apply, typed = null}) {
    if (this.busy && typed === null) return false;
    const {id} = this;
    this.problems.delete(row);
    const key = `${id}\n${row}`;
    const mine = {id, row, text: typed};
    if (typed !== null) this.typed.set(key, mine);
    const failed = await this.saves.add(this.seen(id, column, look), async () => {
      const answer = await send(...this.at(id, column));
      const [object, field] = this.at(id, column);
      if (!object || field === undefined) return;
      if (answer.revision) this.model.graphs.get(object.graph).revision = answer.revision;
      apply(answer, object, field);
      this.onChange();
    });
    if (this.typed.get(key) === mine) this.typed.delete(key);
    // A newer text for the same row is on its way: it says for itself how it went.
    if (failed && typed !== null && this.typed.has(key)) return false;
    const note = failed && (failed.code === "stale_graph" ? conflict(typed !== null) : failed.message);
    const away = typed !== null && (this.id !== id || this.hides(row));
    if (away && failed) {
      // What waits there already was typed after the text that just failed.
      const newer = this.aside.get(id)?.get(row);
      if (newer) newer.note ||= note; else this.putAside(id, this.text(id, row, typed, note));
      if (this.id !== id && this.object) this.draw();
    }
    if (this.id !== id || !this.object) return !failed;
    if (failed && !away) this.problems.set(row, note); else this.problems.delete(row);
    this.draw();
    if (failed && typed !== null && !away) {
      const says = this.textIn(row);
      says?.reopen(typed);
      says?.focus();
    }
    return !failed;
  }

  reference(object, column) { return column ? column.id.slice(object.graph.length + 2) : object.objectId; }

  describe(row, column, text) {
    return this.act(row, {column, typed: text, look: wordsOf,
      send: (object, field) => api("/api/annotation/save", this.body(object, {reference: this.reference(object, field), description: text, reason: BY_HAND})),
      apply: (answer, object, field) => applyAnnotation(object, field, answer.record.annotation)});
  }

  confirm(row, column) {
    return this.act(row, {column, look: wordsOf,
      send: (object, field) => api("/api/annotation/decision", this.body(object, {reference: this.reference(object, field), state: "validated", reason: "Confirmed in the browser"})),
      apply: (answer, object, field) => applyAnnotation(object, field, answer.records[0].annotation)});
  }

  /** `null` turns the open proposal down. `typed` is the text to keep open if it cannot be saved. */
  saveGrain(text, {typed = text} = {}) {
    const grain = text === null ? null : /\bone row\b/i.test(text) ? text : `one row per ${text}`;
    return this.act("grain", {typed, look: grainSeen,
      send: object => api("/api/annotation/grain", this.body(object, {reference: object.objectId, grain, reason: text === null ? "Dismissed in the browser" : BY_HAND})),
      apply: (answer, object) => applyGrain(object, answer)});
  }

  joinsOf(object, column) { return JSON.stringify((this.model.pointers.get(object.id) || []).filter(join => join.from.includes(column.label))); }

  decide(column, join, state) {
    return this.act(`column ${column.label}`, {column: column.label, look: (...at) => this.joinsOf(...at),
      send: object => api("/api/relationship/decision", {...(join.graph ? this.body(object) : {graph: null, expected_state: this.model.edges.find(edge => edge.id === join.id)?.metadata.state}), id: join.id, state, reason: state === "validated" ? "Confirmed in the browser" : "Removed in the browser"}),
      apply: answer => {
        const known = this.model.edges.find(edge => edge.id === join.id);
        if (answer.edge || known) applyEdge(this.model, answer.edge || {...known, metadata: {...known.metadata, state: answer.state}});
      }});
  }

  /** `detail` is what the person saw about the flow; without it they answered before it was there. */
  decideFlow(flow, decision, detail) {
    return this.act(`flow ${flow.id}`, {look: () => this.model.flows.find(item => item.id === flow.id)?.state || "",
      send: async () => decideFlow(detail || await loadFlow(flow.id), decision), apply: answer => { applyFlows(this.model, answer); this.paths.clear(); }});
  }

  point(column, join, {table, field}) {
    return this.act(`column ${column.label}`, {column: column.label, look: (...at) => this.joinsOf(...at),
      send: object => api("/api/relationship/save", this.body(object, {from: [`${object.label}.${column.label}`], to: [`${table.label}.${field.label}`], replaces: join?.id || null, reason: "Drawn in the browser"})),
      apply: answer => {
        if (join && join.id !== answer.edge.id) this.model.edges = this.model.edges.filter(edge => edge.id !== join.id);
        applyEdge(this.model, answer.edge);
      }});
  }
}
