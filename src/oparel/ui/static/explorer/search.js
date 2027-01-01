// One search field. Names answer instantly from the page; Oparel's own ranking follows, and when
// words find nothing it searches by meaning, the same order as `oparel ask --mode auto`. Typing never
// reaches a provider: what one could add is a row of its own that a person has to choose.

import {api, el, icon} from "./dom.js";
import {columnName, findLocal, matchHits, pathParts, plural} from "./model.js";

export class Search {
  constructor(dialog, {onTable, onColumn, onTerritory, onOther}) {
    this.dialog = dialog;
    this.input = dialog.querySelector("input");
    this.results = dialog.querySelector("#search-results");
    this.status = dialog.querySelector("#search-status");
    Object.assign(this, {onTable, onColumn, onTerritory, onOther});
    this.items = [];
    this.at = 0;
    this.turn = 0;
    this.input.addEventListener("input", () => this.update());
    dialog.addEventListener("keydown", event => {
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        this.select(this.at + (event.key === "ArrowDown" ? 1 : -1));
      } else if (event.key === "Enter") { event.preventDefault(); this.items[this.at]?.run(); }
      // A search field would use the first Esc to empty itself; here one press always closes.
      else if (event.key === "Escape") { event.preventDefault(); event.stopPropagation(); dialog.close(); }
    });
    dialog.addEventListener("click", event => { if (event.target === dialog) dialog.close(); });
  }

  setModel(model) { this.model = model; }

  open() {
    if (this.dialog.open) return;
    this.dialog.showModal();
    this.input.select();
    this.update();
  }

  update() {
    const query = this.input.value.trim();
    const turn = this.turn += 1;
    clearTimeout(this.timer);
    this.status.textContent = "";
    if (!query) { this.render(this.suggestions(), turn); return; }
    const words = query.toLowerCase();
    const systems = this.model.direct ? [] : [...this.model.territories.values()].filter(item => item.name.toLowerCase().includes(words)).slice(0, 3);
    // With a focus its tables come first; the ones around it stay in reach but say what they are.
    const focus = this.model.focus?.on ? this.model.focus.ids : null;
    const inside = findLocal(this.model, query, 7, object => !focus || focus.has(object.id));
    const around = focus ? findLocal(this.model, query, inside.length ? 3 : 7, object => !focus.has(object.id)) : [];
    const local = [...inside, ...around];
    const tables = (label, hits) => ({label, rows: hits.map(hit => this.tableRow(hit.object, hit.field, hit.column))});
    const groups = [{label: "Systems", rows: systems.map(item => this.territoryRow(item))},
      tables(focus ? "In this focus" : "Tables", inside), tables("Outside the focus", around)];
    if (focus) groups.push(groups.shift());
    this.render(groups, turn);
    if (query.length < 3) return;
    this.status.textContent = "Searching…";
    this.timer = setTimeout(() => this.ask(query, local, groups, turn), 260);
  }

  async ask(query, local, groups, turn, provider = "") {
    const slow = setTimeout(() => { if (turn === this.turn) this.status.textContent = "Searching by meaning…"; }, 900);
    try {
      const answer = await api("/api/search", {query, limit: 10, smart: true, ask_provider: Boolean(provider)});
      if (turn !== this.turn) return;
      const known = new Set(provider ? [] : local.map(hit => hit.object.id));
      const rows = matchHits(this.model, answer.results).filter(item => !known.has(item.object?.id)).slice(0, provider ? 10 : 7);
      const byMeaning = answer.fallback_from || answer.results.mode === "vector";
      const found = {label: provider ? `From ${provider}` : byMeaning ? "Related by meaning" : "Also relevant", rows: rows.map(item => (item.object ? this.tableRow(item.object, this.columnOf(item), this.columnOf(item)) : this.otherRow(item)))};
      const more = answer.withheld ? [{label: "Not asked yet", rows: [this.providerRow(answer.withheld, query, local, groups)]}] : [];
      // Whoever asked a provider wants its order, not a mix with the names already on the page.
      this.render(provider ? [found] : [...groups, found, ...more], turn);
      this.status.textContent = answer.withheld || rows.length || known.size || groups.some(group => group.rows.length) ? "" : `Nothing matches “${query}”. Try a column name or a shorter word.`;
    } catch (error) {
      if (turn === this.turn) this.status.textContent = `Search is not available: ${error.message}`;
    } finally { clearTimeout(slow); }
  }

  suggestions() {
    const {model} = this;
    const links = object => (model.up.get(object.id)?.length || 0) + (model.down.get(object.id)?.length || 0);
    const wanted = object => !model.focus?.on || model.focus.ids.has(object.id);
    const busiest = [...model.objects.values()].filter(object => !object.external && links(object) && wanted(object))
      .sort((a, b) => links(b) - links(a)).slice(0, model.alerts.length ? 4 : 7);
    return [{label: "Needs attention", rows: model.alerts.slice(0, 3).map(object => this.tableRow(object))},
      {label: model.focus?.on ? "Most connected in this focus" : "Most connected", rows: busiest.map(object => this.tableRow(object))}];
  }

  /** The first column a hit names, under the name this page gives it. */
  columnOf({object, hit}) {
    const label = hit.fields?.[0]?.label;
    const field = label && object.fields.find(item => item.label === label);
    return field ? columnName(field) : label;
  }

  /** A result that was found by one of its columns opens the path of that column. */
  tableRow(object, field = null, column = null) {
    const where = pathParts(this.model, object).join(" / ");
    return {run: () => { this.dialog.close(); if (column) this.onColumn(object.id, column); else this.onTable(object.id); }, node: [
      el("span", {class: "result-main"}, el("strong", {text: object.name}), field && !object.name.includes(field) ? el("span", {text: field}) : null),
      el("span", {class: "result-where", text: where}), object.alert ? el("i", {class: "dot"}) : null]};
  }

  /** A family while the page shows single tables, or a table that a family stands for on this page. */
  otherRow({hit, ids, name}) {
    return {run: async () => {
      const turn = this.turn += 1;
      this.status.textContent = "Opening…";
      try {
        await this.onOther(ids, Boolean(hit.family));
        this.dialog.close();
      } catch (error) { if (turn === this.turn) this.status.textContent = `${name} could not be opened: ${error.message}`; }
    }, node: [el("span", {class: "result-main"}, el("strong", {text: name})),
      el("span", {class: "result-where", text: hit.family ? `${plural(hit.family.member_count, "table")} shown as one` : hit.source_graph || ""})]};
  }

  providerRow({providers, descriptions}, query, local, groups) {
    const name = providers.join(" and ");
    return {run: () => {
      const turn = this.turn += 1;
      this.status.textContent = `Asking ${name}…`;
      void this.ask(query, local, groups, turn, name);
    }, node: [el("span", {class: "result-main"}, el("strong", {text: `Ask ${name}`})),
      el("span", {class: "result-where", text: descriptions ? "Sends your words and matching descriptions" : "Sends your words"})]};
  }

  territoryRow(territory) {
    return {run: () => { this.dialog.close(); this.onTerritory(territory.id); }, node: [
      el("span", {class: "result-main"}, el("strong", {text: territory.name})),
      el("span", {class: "result-where", text: plural(territory.tables.length, "table")})]};
  }

  render(groups, turn) {
    if (turn !== this.turn) return;
    this.items = [];
    this.results.replaceChildren(...groups.filter(group => group.rows.length).flatMap(group => [
      el("h3", {text: group.label}), ...group.rows.map(row => {
        const at = this.items.length;
        const node = el("button", {class: "result", type: "button", role: "option", id: `result-${at}`, tabindex: -1,
          onclick: row.run, onpointermove: () => { if (this.at !== at) this.select(at, false); }}, row.node, icon("chevron", 13));
        this.items.push({...row, node});
        return node;
      })]));
    this.select(0);
    this.results.scrollTop = 0;
  }

  select(at, scroll = true) {
    if (!this.items.length) { this.input.removeAttribute("aria-activedescendant"); return; }
    this.at = (at + this.items.length) % this.items.length;
    this.items.forEach((item, index) => {
      item.node.classList.toggle("is-active", index === this.at);
      item.node.setAttribute("aria-selected", String(index === this.at));
    });
    this.input.setAttribute("aria-activedescendant", `result-${this.at}`);
    if (scroll) this.items[this.at].node.scrollIntoView({block: "nearest"});
  }
}
