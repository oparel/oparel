// One semantic layer and Oparel, side by side: what broke, what can be written there, what still
// waits for a person, and what the layer already knows better.

import {systemOfGraph} from "./arrange.js";
import {api, breakable, editable, el, icon} from "./dom.js";
import {plural} from "./model.js";
import {EASE, grow, redraw, still} from "./motion.js";
import {formatName, titleOf} from "./semantics.js";

const HELD = {
  synonym_collision: "this word already means something else there", unsupported_insertion: "this format takes no new columns",
  existing_description: "it already has its own text", rejected: "it was turned down in a review", stale_review: "its review is out of date",
  conflict: "both sides changed it", orphaned: "it no longer exists there", unbound: "it is not linked to a table", policy_excluded: "the rules leave it out",
};

export class LayerView {
  constructor(root, {onTable, onColumn, onSystem, onChange}) {
    this.root = root;
    Object.assign(this, {onTable, onColumn, onSystem, onChange});
    this.name = null;
  }

  setModel(model) {
    this.model = model;
    this.tables = new Map([...model.objects.values()].filter(object => object.graph).map(object => [`${object.graph}\u0000${object.objectId || object.id}`, object]));
  }

  /** `origin` is the layer's rectangle on the map, so the page grows out of the place it was clicked. */
  async show(name, {origin = null} = {}) {
    const fresh = this.name !== name;
    if (fresh) { this.name = name; this.data = null; this.told = ""; this.files = false; this.root.replaceChildren(); }
    if (fresh) grow(this.root, origin);
    await this.load();
    if (fresh) { this.root.scrollTop = 0; this.rise(); }
  }

  async load() {
    const {name} = this;
    try {
      const data = await api(`/api/semantic/layer?name=${encodeURIComponent(name)}`);
      if (this.name !== name) return;
      this.data = data;
      this.draw();
    } catch (error) {
      if (this.name === name) this.root.replaceChildren(el("div", {class: "hero"}, el("h1", {text: "This layer could not be read."}), el("p", {class: "quiet", text: error.message})));
    }
  }

  rise() {
    if (still()) return;
    [...this.root.querySelectorAll(".layer-page > *")].forEach((node, at) => node.animate(
      [{transform: "translateY(16px)", opacity: 0}, {transform: "none", opacity: 1}], {duration: 420, delay: 60 + at * 45, easing: EASE, fill: "backwards"}));
  }

  draw() { redraw(this.root, this.page()); }

  page() {
    const {layer, breaks, ready, waiting, offers, held, issue, moved} = this.data;
    const format = formatName(layer.format);
    const system = systemOfGraph(this.model, layer.graph);
    return el("article", {class: "layer-page", "aria-label": layer.name},
      el("header", {},
        el("p", {class: "eyebrow", text: `${format} ${format === "Glossary" ? "of terms" : "semantic layer"}`}),
        el("h1", {}, breakable(titleOf(this.model, layer.name))),
        el("p", {class: "path"}, system ? el("span", {class: "is-narrow"}, el("button", {class: "text-link", type: "button", onclick: () => this.onSystem(system), text: system}), layer.file ? " · " : null) : null, layer.file)),
      issue ? el("p", {class: "layer-broken"}, el("i", {class: "dot"}), el("span", {}, el("strong", {text: "The source could not be compared."}), ` ${issue}`)) : null,
      moved ? el("p", {class: "quiet"}, `${layer.file} has changed since Oparel last read it. This page shows the file of today, the map still the earlier one. `,
        el("code", {text: `oparel semantic run --name ${layer.name} --mode observe`}), " reads it again.") : null,
      breaks.length ? this.broken(breaks) : null,
      this.outgoing(ready, held, format),
      waiting.length ? this.waiting(waiting, format) : null,
      offers.length ? this.offers(offers, format) : null,
      layer.terms.length ? this.terms(layer.terms) : null);
  }

  tableOf(id) { return this.tables.get(`${this.data.layer.graph}\u0000${id}`); }

  tableLink(id) {
    const table = this.tableOf(id);
    return table ? el("button", {class: "text-link", type: "button", onclick: () => this.onTable(table.id), text: table.name}) : null;
  }

  /** The name of a measure leads to where its numbers come from. */
  measureLink(term) {
    const table = term.formula && term.measure ? this.tableOf(term.measure.object_id) : null;
    return table ? el("button", {class: "layer-measure", type: "button", title: "Follow this measure to its sources", onclick: () => this.onColumn(table.id, `[Measure] ${term.measure.name}`)}, breakable(term.name)) : null;
  }

  broken(list) {
    return el("section", {class: "layer-breaks"}, list.map(item => {
      const table = this.tableLink(item.object_id);
      const words = item.kind === "type_changed" ? [` is now ${item.after}, it was ${item.before}`] : item.kind === "missing_physical_object" ? [" is gone from the database"] : table ? [" is gone from ", table] : [" is gone"];
      return el("p", {class: "layer-broken", "data-row": `break ${item.object_id} ${item.column}`}, el("i", {class: "dot"}), el("span", {},
        el("strong", {}, item.column), ...words, ".",
        el("span", {text: item.terms.length ? ` ${item.terms.join(", ")} ${item.terms.length === 1 ? "counts" : "count"} on it.` : " No term uses it directly."})));
    }));
  }

  outgoing(ready, held, format) {
    const {layer, plan, limit, diff} = this.data;
    const count = ready.length;
    const texts = ready.filter(item => item.what !== "column").length;
    const columns = count - texts;
    const write = count && plan && this.model.editable ? el("button", {class: "solid-button", type: "button", onclick: () => this.write(write), disabled: count > limit}, `Write ${plural(count, "change")}`) : null;
    const lead = count
      ? `${[texts ? plural(texts, "text") : "", columns ? plural(columns, "new column") : ""].filter(Boolean).join(" and ")} that ${format} does not have yet. Nothing already written there is replaced.`
      : !layer.writable ? `Oparel only reads ${format}. Nothing is written there.` : `Everything confirmed here is also in ${format}.`;
    return el("section", {}, el("div", {class: "layer-head", "data-row": "head ready"}, el("div", {}, el("h2", {text: count ? `Ready for ${format}` : "In sync"}),
      el("p", {class: "quiet", text: count > limit ? `${lead} One run writes at most ${limit}.` : lead})), write),
    this.told ? el("p", {class: "layer-told", role: "status"}, icon("check", 15), this.told) : null,
    this.rows("ready", ready, item => ({text: el("p", {class: "says", text: item.text || "No description in the database"}), note: item.what === "column" ? "New column" : ""})),
    held.length ? el("p", {class: "quiet layer-held", text: held.map(item => `${item.name} stays as it is: ${HELD[item.reason] || item.reason.replaceAll("_", " ")}.`).join(" ")}) : null,
    count ? el("div", {class: "layer-files", "data-row": "files"},
      el("button", {class: "text-button", type: "button", "aria-expanded": String(this.files), onclick: () => { this.files = !this.files; this.draw(); }}, icon("chevron", 14), this.files ? "Hide the file changes" : "Show the file changes"),
      this.model.editable ? null : el("code", {text: `oparel semantic sync ${layer.name} --apply --policy auto-safe`})) : null,
    count && this.files ? el("pre", {class: "layer-diff", tabindex: 0}, diff.flatMap(file => file.split("\n")).filter(line => line && !/^(---|\+\+\+) /.test(line))
      .map(line => el("span", {class: line[0] === "+" ? "is-new" : line[0] === "@" ? "is-place" : line[0] === "-" ? "is-old" : null, text: `${line.startsWith("@@") ? "…" : line}\n`}))) : null);
  }

  waiting(list, format) {
    const act = this.model.editable;
    return el("section", {}, el("div", {class: "layer-head", "data-row": "head waiting"}, el("div", {}, el("h2", {text: "Waiting for you"}),
      el("p", {class: "quiet", text: `${plural(list.length, "text")} nobody has confirmed. Drafts never leave Oparel${act ? `, so rewrite or confirm what ${format} should get.` : "."}`}))),
    this.rows("waiting", list, item => ({text: editable(item.text, {draft: true, onSave: act ? text => this.save(item, text, "Written in the browser") : null}),
      note: act ? el("button", {class: "text-link", type: "button", onclick: () => this.confirm(item), text: "Confirm"}) : ""})));
  }

  offers(list, format) {
    return el("section", {}, el("div", {class: "layer-head", "data-row": "head offers"}, el("div", {}, el("h2", {text: `Known in ${format}`}),
      el("p", {class: "quiet", text: `${plural(list.length, "text")} written there, while Oparel only has a guess or nothing.`}))),
    this.rows("offers", list, item => ({text: el("p", {class: "says", text: item.text}),
      note: this.model.editable ? el("button", {class: "text-link", type: "button", onclick: () => this.save(item, item.text, `Taken over from ${this.name}`), text: "Use this"}) : ""})));
  }

  terms(list) {
    return el("section", {}, el("div", {class: "layer-head", "data-row": "head terms"}, el("h2", {text: plural(list.length, "term")})),
      el("div", {class: "layer-rows"}, list.map(term => el("div", {class: "layer-row", "data-row": `term ${term.id}`},
        el("p", {class: "layer-name"}, term.broken ? el("i", {class: "dot"}) : null, this.measureLink(term) || breakable(term.name)),
        el("div", {}, term.description ? el("p", {class: "says", text: term.description}) : null, term.formula ? el("code", {text: term.formula}) : null,
          !term.description && !term.formula ? el("p", {class: "says is-draft", text: "No description"}) : null),
        el("div", {class: "layer-note"}, term.object_ids.map(id => this.tableLink(id)))))));
  }

  /** Rows under the table they belong to. */
  rows(part, list, build) {
    const groups = new Map();
    for (const item of list) { if (!groups.has(item.object_id)) groups.set(item.object_id, []); groups.get(item.object_id).push(item); }
    return el("div", {class: "layer-rows"}, [...groups].flatMap(([table, items]) => [
      el("h3", {"data-row": `${part} ${table}`}, this.tableLink(table) || "Elsewhere"),
      ...items.map(item => {
        const {text, note} = build(item);
        return el("div", {class: "layer-row", "data-row": item.node_id || item.name}, el("p", {class: "layer-name"}, item.node_id === table ? "Whole table" : breakable(item.name)), el("div", {}, text), el("div", {class: "layer-note"}, note));
      })]));
  }

  // ---------- actions ----------

  async act(run) {
    if (this.busy) return;
    this.busy = true;
    this.root.classList.add("is-busy");
    try { await run(); await this.load(); this.onChange(); } catch (error) { this.told = ""; await this.load(); this.warn(error.message); }
    finally { this.busy = false; this.root.classList.remove("is-busy"); }
  }

  confirm(item) {
    this.told = "";
    return this.act(() => api("/api/annotation/decision", {graph: this.data.layer.graph, revision: this.data.revision, reference: item.node_id,
      state: "validated", reason: `Confirmed for ${this.name}`}));
  }

  save(item, text, reason) {
    this.told = "";
    return this.act(() => api("/api/annotation/save", {graph: this.data.layer.graph, revision: this.data.revision, reference: item.node_id, description: text, reason}));
  }

  write(button) {
    button.disabled = true;
    button.textContent = "Writing…";
    return this.act(async () => {
      const done = await api("/api/semantic/sync", {name: this.name, plan: this.data.plan});
      this.told = `${plural(done.count, "change")} written to ${this.data.layer.file} and read back. Receipt ${done.receipt.slice(0, 8)}.`;
    });
  }

  warn(text) {
    const note = el("p", {class: "layer-told is-problem", role: "alert"}, el("i", {class: "dot"}), text);
    this.root.querySelector(".layer-page > section")?.before(note);
    note.scrollIntoView({block: "center", behavior: still() ? "auto" : "smooth"});
  }
}
