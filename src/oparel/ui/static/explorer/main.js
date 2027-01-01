// Start-up, routing and the few controls of the top bar.

import {AlertsView} from "./alerts.js";
import {DetailsView} from "./details.js";
import {$, api, breakable, el, icon, mark} from "./dom.js";
import {systemOf, systemOfGraph} from "./arrange.js";
import {FlowView} from "./flow.js";
import {ColumnPaths} from "./followed.js";
import {LayerView} from "./layer.js";
import {MapView} from "./map.js";
import {buildModel, countShades, number, openQuestions, pathParts, plural, reviewQueue, tableAt} from "./model.js";
import {Search} from "./search.js";
import {readLayers} from "./semantics.js";

/** The arrangements of a system, with the key that chooses each. */
const KINDS = {relations: "r", lineage: "l", semantics: "s"};
/** What the shades of the whole map can stand for, and how the legend words the three of them. */
const LENSES = {
  connections: ["Connections", count => `${number(count)} without connections`, count => `${number(count)} joined`, count => `${number(count)} in a data flow`],
  documentation: ["Documentation", count => `${number(count)} without a description`, count => `${number(count)} described`, count => `${number(count)} confirmed`],
};
const THEME_KEY = "oparel-atlas-mode";
let model = null;
let view = "";
let place = {card: null, group: null};
let lastTable = null;
/** Which side of a table is shown; it stays the same from one table to the next. */
let side = "";
/** The system that is opened up, if any, and how its tables are arranged. */
let opened = null;
let arranged = "";
/** Which picture of the whole scope is shown: its systems as cards, or its tables as one network. */
let overview = "systems";
/** Where something was written: "table" when this page took it over already, "layer" when it did not. */
let stale = "";
/** Which view of table families a person chose: undefined as the session started, null for single tables. */
let families;

/** The paths of single columns, for both sides of a table. */
const paths = new ColumnPaths();

/** The address of a side of a table. The page of a table can say what its columns mean or where they come from. */
const sideOf = next => (next === "details" && details.origins ? ["details", "origin"] : [next]);
const openTable = id => go("table", id, ...sideOf(side));
const followColumn = (id, column) => (column ? go("table", id, "column", column) : go("table", id));

const map = new MapView($("#map-view"), {
  onOpen: openTable,
  onPlace: next => { place = next; crumbs(); legend(); arrangement(); },
  onSystem: (id, at) => openSystem(id, at),
  onLayer: name => go("layer", name),
});
const layer = new LayerView($("#layer-view"), {
  onTable: openTable,
  onColumn: followColumn,
  onSystem: id => go("system", id, "semantics"),
  onChange: () => { stale = "layer"; },
});
const flow = new FlowView($("#flow-view"), {
  paths,
  onOpen: id => go("table", id),
  onColumn: followColumn,
  onAlert: id => go("alerts", id),
  onLayer: name => go("layer", name),
  onTerritory: (id, table) => { openSystem(id); map.reveal(table, {fly: false}); },
  onChange: () => { stale ||= "table"; },
  onUngroup: object => void regroup(null, () => openSystem(object.territory)),
});
const details = new DetailsView($("#details-view"), {
  paths,
  onColumn: followColumn,
  onOrigins: shown => { details.origins = shown; replace("table", lastTable, ...sideOf("details")); },
  onTable: openTable,
  onTerritory: (id, table) => { openSystem(id); map.reveal(table, {fly: false}); },
  onAlert: id => go("alerts", id),
  onLayer: name => go("layer", name),
  onChange: () => { stale ||= "table"; },
  onReload: () => load(),
  onReview: () => review(lastTable, true),
  onNext: id => replace("table", id, "review"),
  onLeave: () => { if (steps && beside === lastTable) history.back(); else replace("table", lastTable, ...sideOf("details")); },
});
const alerts = new AlertsView($("#alerts-view"), {
  onSelect: id => go("alerts", id),
  onFlow: id => go("table", id),
  onTerritory: id => openSystem(id),
});
const search = new Search($("#search"), {
  onTable: openTable,
  onColumn: followColumn,
  onTerritory: id => openSystem(id),
  onOther: (ids, family) => regroup(family ? "confirmed_only" : null, () => {
    const id = ids.find(item => model.objects.has(item));
    if (!id) { route(); throw new Error("it is no longer part of this scope."); }
    openTable(id);
  }),
});

// ---------- routes ----------

/** Back to the whole scope, in the picture that was chosen last. */
const goMap = () => go("map", overview === "network" ? overview : "");
const address = (name, ...parts) => `#/${[name, ...parts.filter(Boolean).map(encodeURIComponent)].join("/")}`;

/** How many steps back stay inside this page, so Esc never leaves it. */
let steps = 0;
let moving = false;

function go(name, ...parts) {
  const next = address(name, ...parts);
  if (location.hash === next) { route(); return; }
  moving = true;
  location.hash = next;
}

/** The next page takes the place of this one, so that a way back never leads through it. */
function replace(name, ...parts) {
  history.replaceState(null, "", address(name, ...parts));
  route();
}

/** The table whose page lies one step behind the review, if the review began there. */
let beside = null;

function review(id, fromPage = false) {
  beside = fromPage ? id : null;
  go("table", id, "review");
}

/** A system with recorded relations or lineage opens up; any other is simply brought closer. */
function openSystem(id, at = null) {
  const found = systemOf(model, model.single ? model.title : id);
  if (contents(found).length) go("system", found.id, fitting(found));
  else { goMap(); map.openTerritory(id, at); }
}

/** Stay with the arrangement in use when the next system has something to show in it. */
function fitting(found) {
  const has = contents(found);
  return [arranged, ...has].find(kind => has.includes(kind)) || "relations";
}

/** The arrangements a system has something to show in. */
function contents(found) {
  return found ? [found.joins.length && "relations", found.flows.length && "lineage", found.layers.length && "semantics"].filter(Boolean) : [];
}

function arrange(kind) {
  if (opened) go("system", opened.id, kind, opened.graph);
  else go("system", model.single ? model.title : place.card, kind);
}

function route() {
  if (!model) return;
  const [name = "", raw = "", kind = "", graph = ""] = location.hash.split("/").slice(1).map(part => {
    try { return decodeURIComponent(part); } catch { return ""; }
  });
  const table = name === "table" ? tableAt(model, raw) : null;
  const id = table ? table.id : raw || null;
  const before = view;
  const found = name === "system" ? systemOf(model, id, graph) : null;
  if (stale && name !== "layer" && name !== stale) { void load(); return; }
  const asking = kind === "review" && model.editable;
  if (table && ["details", "review"].includes(kind) && !table.members && !table.external) {
    const from = before === "flow" && lastTable === id ? flow.parts() : before === "map" ? {origin: map.screenRect(id)} : {};
    side = "details";
    if (kind === "details") details.origins = graph === "origin";
    setView("details");
    details.show(id, {...from, review: asking});
    lastTable = id;
  } else if (table) {
    const origin = before === "map" ? key => map.screenRect(key) : null;
    const land = before === "details" && lastTable === id ? details.parts() : null;
    if (!table.members) side = "";
    setView("flow");
    $("#flow-empty").hidden = true;
    $("#flow-stage").hidden = false;
    flow.show(id, {origin, land, column: kind === "column" ? graph : ""});
    lastTable = id;
  } else if (name === "table") {
    setView("flow");
    $("#flow-stage").hidden = true;
    $("#flow-legend").hidden = true;
    $("#flow-empty").hidden = false;
    emptyFlow(Boolean(id));
  } else if (name === "layer" && id) {
    const origin = before === "map" ? map.scene.layerRect(id) : null;
    setView("layer");
    void layer.show(id, {origin});
  } else if (name === "alerts" && model.monitoring) {
    setView("alerts");
    alerts.show(id);
  } else if (found) {
    setView("map");
    opened = found;
    place = {card: null, group: null};
    arranged = kind in KINDS ? kind : fitting(found);
    map.showSystem(found.id, found.graph, arranged, {animate: before === "map"});
    if (before === "flow" && lastTable) map.reveal(lastTable, {fly: false});
  } else {
    setView("map");
    opened = null;
    overview = name === "map" && raw === "network" && !model.direct ? "network" : "systems";
    map.setShape(overview, {animate: before === "map"});
    map.hideSystem({animate: before === "map"});
    if (before === "flow" && lastTable) map.reveal(lastTable, {fly: false});
  }
  crumbs();
  legend();
  arrangement();
  focusNote();
  sides();
  mapList();
}

/** The switch between what flows through a table and what it says. */
function sides() {
  const shown = (view === "flow" && !$("#flow-stage").hidden) || view === "details";
  $("#table-switch").hidden = !shown || Boolean(view === "details" && details.review) || Boolean(model.objects.get(lastTable)?.members);
  $("#table-switch").dataset.at = view === "details" ? "second" : "first";
  $("#table-lineage").setAttribute("aria-pressed", String(view === "flow"));
  $("#table-details").setAttribute("aria-pressed", String(view === "details"));
  const table = $("#table-switch").hidden ? null : model.objects.get(lastTable);
  const waiting = table ? openQuestions(model, table).length : 0;
  $("#open-count").hidden = !waiting;
  $("#open-count").textContent = waiting ? number(waiting) : "";
  $("#table-details").title = waiting ? `${number(waiting)} not confirmed` : "";
}

const turn = next => { side = next; go("table", lastTable, ...sideOf(next)); };

function setView(name) {
  view = name;
  for (const key of ["map", "flow", "details", "alerts", "layer"]) {
    $(`#${key}-view`).classList.toggle("is-active", key === name);
    $(`#${key}-view`).inert = key !== name;
    const tab = $(`#tab-${key}`);
    if (!tab) continue; // a layer is a place on the map and the details are a side of the table
    if (key === name || (key === "map" && name === "layer") || (key === "flow" && name === "details")) tab.setAttribute("aria-current", "page"); else tab.removeAttribute("aria-current");
  }
  map.active = name === "map";
  if (map.active) map.invalidate();
  $("#zoom").hidden = ["alerts", "layer", "details"].includes(name) || (name === "flow" && (flow.stacked || !location.hash.split("/")[2]));
}

/** Where the page is. Its own name is its title; the bar repeats it only once the title is out of sight. */
function crumbs() {
  const parts = [];
  const add = (text, run, late = false) => parts.push({text, run, late});
  let name = "";
  if (view === "details" || (view === "flow" && lastTable && !$("#flow-stage").hidden)) {
    const object = model.objects.get(lastTable);
    const [, place] = pathParts(model, object);
    name = object.name;
    add(model.title, () => { goMap(); map.home(); });
    if (!model.direct && object.territory) add(object.territory, () => { openSystem(object.territory); map.reveal(lastTable, {fly: false}); });
    if (place) add(place, databaseOf(object));
    add(name, null, true);
  } else if (view === "layer") {
    const at = model.layers.find(item => item.name === decodeURIComponent(location.hash.split("/")[2] || ""));
    const system = at && systemOfGraph(model, at.graph);
    name = at?.title || "";
    add(model.title, goMap);
    if (system && !model.single) add(system, () => go("system", system, "semantics"));
    if (at) add(name, null, true);
  } else if (view === "map" && opened) {
    add(model.title, goMap);
    if (!model.single) add(opened.id, opened.graph ? () => go("system", opened.id, arranged) : null);
    if (opened.databases.length > 1) parts.push({databases: true, text: opened.databases.find(item => item.graph === opened.graph)?.name || `${opened.databases.length} databases`});
  } else {
    add(model.title, view === "map" ? () => map.home() : goMap);
    if (view === "map" && place.card) add(place.card, () => openSystem(place.card));
    if (view === "map" && place.group && place.group !== place.card) add(place.group, null);
  }
  document.title = [name || (view === "map" && opened && !model.single ? opened.id : ""), model.title, "Oparel"].filter(Boolean).join(" · ");
  scrolled();
  $("#crumbs").replaceChildren(...parts.flatMap((part, at) => [at ? el("span", {class: `slash${part.late ? " is-late" : ""}`, "aria-hidden": "true", text: "/"}) : null,
    part.databases ? el("button", {class: "switch", type: "button", popovertarget: "databases", "aria-haspopup": "menu"}, part.text, icon("chevron", 12))
      : part.run && !(view === "map" && parts.length === 1) ? el("button", {type: "button", onclick: part.run, text: part.text}) : el("span", {class: `here${part.late ? " is-late" : ""}`}, breakable(part.text))]).filter(Boolean));
}

const scrolled = () => $("#crumbs").classList.toggle("is-scrolled", ["details", "layer"].includes(view) && $(`#${view}-view`).scrollTop > 76);

/** One database of a system on its own, when it has several and this one something to show. */
function databaseOf(object) {
  const system = systemOf(model, model.single ? model.title : object.territory);
  if (!system || system.databases.length < 2) return null;
  const found = systemOf(model, system.id, object.graph);
  return contents(found).length ? () => go("system", found.id, fitting(found), object.graph) : null;
}

function legend() {
  const node = $("#legend");
  node.classList.toggle("is-round", overview === "network" && !opened);
  if (opened && view === "map") { systemLegend(node); return; }
  const direct = map.layout?.kind === "direct";
  const far = !direct && !place.card;
  node.hidden = view !== "map" || (!direct && !far);
  if (far) { overviewLegend(node); return; }
  node.replaceChildren(...[model.flows.length ? mark("line", "Data flow") : null, model.joins.length ? mark("dash", "Join") : null,
    model.alerts.length ? mark("alert", "Needs attention") : null, partial()].filter(Boolean));
}

/** What the shades mean, with the number of tables behind each, and the choice between two readings. */
function overviewLegend(node) {
  const [, ...words] = LENSES[map.lens];
  const counts = countShades(model, map.lens);
  const lines = overview === "network" && map.lens === "connections"
    ? [model.joins.length ? mark("thin", "Join") : null, model.flows.length ? mark("flow", "Data flow") : null,
      map.layout.lines?.some(line => line.draft) ? mark("dash", "Not confirmed") : null] : [];
  node.replaceChildren(
    el("div", {class: "lenses", role: "group", "aria-label": "Shade the tables by"}, Object.entries(LENSES).map(([key, [name]]) =>
      el("button", {type: "button", "aria-pressed": String(map.lens === key), onclick: () => { map.setLens(key); legend(); }, text: name}))),
    ...counts.map((count, at) => (count ? mark(["table", "mid", "flowing"][at], words[at](count)) : null)).filter(Boolean),
    ...[model.alerts.length ? mark("alert", `${number(model.alerts.length)} need attention`) : null, lines.some(Boolean) ? el("div", {class: "break"}) : null, ...lines, partial()].filter(Boolean));
}

/** A session with a saved focus names it, says how much of the scope it is, and can look beyond it. */
function focusNote() {
  const node = $("#focus-note");
  node.hidden = !model.focus || view !== "map";
  if (node.hidden) return;
  const {names, ids, on} = model.focus;
  node.replaceChildren(el("span", {text: "Focus"}), el("strong", {text: names.join(", "), title: names.join(", ")}), el("span", {text: `${number(ids.size)} of ${plural(model.count, "table")}`}),
    el("button", {type: "button", "aria-pressed": String(on), onclick: () => { model.focus.on = !on; map.invalidate(); focusNote(); }, text: on ? "Show all" : "Show focus"}));
}

const partial = () => (model.partial ? el("span", {text: `${number(model.partial.shown)} of ${number(model.partial.total)} data flows loaded`}) : null);

function systemLegend(node) {
  const {plan, system} = map.scene;
  const alert = system.ids.some(id => model.objects.get(id).alert) ? mark("alert", "Needs attention") : null;
  node.hidden = false;
  node.replaceChildren(...(arranged === "semantics" ? (plan.links?.length ? [mark("key", "Term and its table"),
    plan.links.some(link => link.alert) ? mark("broken", "Its column is gone or has changed") : null] : [])
    : arranged === "lineage"
    ? [plan.flows.length ? mark("line", "Data flow") : null, plan.flows.some(flow => !flow.proven) ? mark("dash", "Not confirmed") : null,
      [...plan.frames.values()].some(frame => frame.outside) ? mark("outside", `Outside ${opened.graph ? opened.databases.find(item => item.graph === opened.graph).name : opened.id}`) : null, alert,
      plan.trimmed ? el("span", {text: "Further steps are left out"}) : null, partial()]
      : [system.joins.some(join => !join.proposed) ? mark("key", "Key and its target") : null, system.joins.some(join => join.proposed) ? mark("dash", "Suggested") : null, alert]).filter(Boolean));
}

/** The switch between the arrangements, shown only where a system fills the view. */
function arrangement() {
  const whole = view === "map" && !opened && !model.direct && !model.single && !place.card && (model.joins.length || model.flows.length);
  $("#overview").hidden = !whole;
  $("#overview").dataset.at = overview === "network" ? "second" : "first";
  for (const key of ["systems", "network"]) $(`#overview-${key}`).setAttribute("aria-pressed", String(overview === key));
  const target = opened || (view === "map" && (model.single ? model.joins.length || model.layers.length || !model.direct : place.card)
    ? systemOf(model, model.single ? model.title : place.card) : null);
  const useful = view === "map" && contents(target).length > 0;
  $("#arrange").hidden = !useful;
  $("#arrange").dataset.at = opened ? arranged : "";
  for (const kind of Object.keys(KINDS)) $(`#arrange-${kind}`).setAttribute("aria-pressed", String(Boolean(opened) && arranged === kind));
  const note = $("#arrange-note");
  const missing = useful && opened && !contents(opened).includes(arranged);
  note.hidden = !missing;
  if (!missing) return;
  note.replaceChildren(...(arranged === "relations"
    ? ["No relations are recorded here yet. ", el("code", {text: "oparel relationship discover"}), " can look for them."]
    : arranged === "lineage" ? [model.partial ? "None of the loaded data flows is in this system." : "No lineage is recorded here yet, so the tables stay where they are."]
    : ["No semantic layer is connected here yet. ", el("code", {text: "oparel semantic connect FILE"}), " adds one from Snowflake, dbt, Power BI or your own list."]));
}

function databases() {
  if (!opened) return;
  const option = (graph, text, count) => el("button", {type: "button", role: "menuitemradio", "aria-checked": String(opened.graph === graph),
    onclick: () => { $("#databases").hidePopover(); go("system", opened.id, arranged, graph); }}, text, el("span", {text: number(count)}));
  $("#databases").replaceChildren(option("", "All databases", opened.total), ...[...opened.databases].sort((a, b) => b.count - a.count).map(item => option(item.graph, item.name, item.count)));
  const button = $("#crumbs .switch");
  if (button) $("#databases").style.left = `${Math.round(Math.min(button.getBoundingClientRect().left - 6, innerWidth - 230))}px`;
}

// ---------- pieces of the page ----------

function emptyFlow(gone) {
  const busiest = [...model.objects.values()].filter(object => !object.external && model.up.has(object.id) && model.down.has(object.id))
    .sort((a, b) => model.up.get(b.id).length + model.down.get(b.id).length - model.up.get(a.id).length - model.down.get(a.id).length)
    .filter((object, at, all) => all.findIndex(other => other.name === object.name) === at).slice(0, 5);
  $("#flow-empty").replaceChildren(el("h1", {text: gone ? "This table is not here. Which one do you want to open?" : "Which table do you want to open?"}),
    el("button", {class: "ask", type: "button", onclick: () => search.open()}, icon("search", 18), "Search tables, columns or meaning"),
    el("div", {class: "chips"}, busiest.map(object => el("button", {class: "chip", type: "button", onclick: () => go("table", object.id), text: object.name}))));
}

function mapList() {
  const rows = opened
    ? opened.ids.map(id => [model.objects.get(id).label, () => go("table", id)])
    : model.direct
    ? [...model.objects.values()].filter(object => !object.external).map(object => [object.label, () => go("table", object.id)])
    : [...model.territories.values()].map(item => [`${item.name}, ${plural(item.tables.length, "table")}`, () => openSystem(item.id)]);
  $("#map-list").replaceChildren(...rows.map(([text, run]) => el("li", {}, el("button", {type: "button", onclick: run, text}))));
}

function menu() {
  const theme = storedTheme();
  const option = (value, text) => el("button", {type: "button", role: "menuitemradio", "aria-checked": String(theme === value),
    onclick: () => { setTheme(value); menu(); }, text});
  const queue = model?.editable ? reviewQueue(model) : [];
  $("#menu").replaceChildren(...[
    el("div", {class: "segmented", role: "group", "aria-label": "Appearance"}, option("system", "System"), option("light", "Light"), option("dark", "Dark")),
    queue.length ? el("button", {class: "menu-row", type: "button", role: "menuitem", onclick: () => { $("#menu").hidePopover(); review(queue[0].id); }}, "Review", el("span", {text: plural(queue.length, "table")})) : null,
    el("dl", {class: "keys"}, [["Search", "/"], ["Systems or network", "N"], ["Relations, lineage, semantics", "R L S"], ["Lineage, details, review", "L D R"], ["Whole map", "0"], ["Zoom", "+ −"], ["Back", "Esc"]].map(([name, key]) => el("div", {}, el("dt", {text: name}), el("dd", {text: key}))))].filter(Boolean));
}

// ---------- theme ----------

function storedTheme() {
  try { return ["dark", "light"].find(item => item === localStorage.getItem(THEME_KEY)) || "system"; } catch { return "system"; }
}

function setTheme(value) {
  try { if (value === "system") localStorage.removeItem(THEME_KEY); else localStorage.setItem(THEME_KEY, value); } catch { /* private window */ }
  applyTheme(value);
}

function applyTheme(value) {
  if (value === "system") delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = value;
  map.readTheme();
}

// ---------- data ----------

/** Shows families as one table each, or every table on its own, and opens something in that view. */
async function regroup(mode, open) {
  const before = families;
  families = mode;
  try { await load(open); } catch (error) { families = before; throw error; }
}

async function load(open = route) {
  stale = "";
  const [scope, layers] = await Promise.all([families === undefined ? api("/api/bootstrap") : api("/api/families/view", {mode: families}),
    api("/api/semantic/layers").catch(() => null)]);
  // The first answer holds a part of a very large lineage; paths and impact need all of it.
  if (scope.lineage_flows?.truncated) scope.lineage_flows = await api("/api/lineage/flows").catch(() => scope.lineage_flows);
  const looked = model?.focus;
  model = buildModel(scope);
  if (looked && model.focus) model.focus.on = looked.on;
  model.layers = readLayers(model, layers);
  search.setModel(model);
  paths.clear();
  flow.setModel(model);
  details.setModel(model);
  alerts.setModel(model);
  layer.setModel(model);
  $("#tab-alerts").hidden = !model.monitoring;
  $("#alert-count").textContent = model.alerts.length ? number(model.alerts.length) : "";
  $("#alert-count").hidden = !model.alerts.length;
  map.setModel(model);
  opened = null;
  // One database without a landscape around it: its relations are the best first look.
  if (!location.hash && model.single && !model.direct && model.joins.length) history.replaceState(null, "", address("system", model.title, "relations"));
  // A saved focus inside one system is best told as the way its data takes there.
  const [home, ...others] = model.focus?.territories || [];
  if (!location.hash && home && !others.length && !model.single && systemOf(model, home).flows.length) history.replaceState(null, "", address("system", home, "lineage"));
  open();
}

async function checkDisk() {
  if (!model?.hotReload || !model.fingerprint) return;
  try {
    const answer = await api("/api/reload");
    if (answer.fingerprint && answer.fingerprint !== model.fingerprint) await load();
  } catch { /* the next focus tries again */ }
}

async function start() {
  const notice = $("#notice");
  const timer = setTimeout(() => { notice.textContent = "Loading tables…"; notice.hidden = false; }, 350);
  try {
    await Promise.all([load(), document.fonts.load("600 14px Inter").catch(() => null)]);
    map.widths.clear();
    map.invalidate();
    notice.hidden = true;
  } catch (error) {
    notice.replaceChildren(el("strong", {text: "Oparel could not load this scope."}), el("span", {text: error.message}),
      el("button", {class: "solid-button", type: "button", onclick: () => location.reload(), text: "Try again"}));
    notice.hidden = false;
  } finally { clearTimeout(timer); }
}

// ---------- controls ----------

$("#tab-map").addEventListener("click", () => {
  // From another view the map is where it was left; a second press leads out to all systems.
  if (view !== "map" && opened) go("system", opened.id, arranged, opened.graph);
  else if (opened || view !== "map") goMap(); else map.home();
});
$("#tab-flow").addEventListener("click", () => go("table", lastTable, side));
$("#table-lineage").addEventListener("click", () => turn(""));
$("#table-details").addEventListener("click", () => turn("details"));
$("#tab-alerts").addEventListener("click", () => go("alerts"));
$("#open-search").addEventListener("click", () => search.open());
$("#open-search").prepend(icon("search", 15));
$("#menu-button").append(icon("more", 16));
$("#databases").addEventListener("toggle", event => { if (event.newState === "open") databases(); });
for (const kind of Object.keys(KINDS)) $(`#arrange-${kind}`).addEventListener("click", () => arrange(kind));
$("#overview-systems").addEventListener("click", () => go("map"));
$("#overview-network").addEventListener("click", () => go("map", "network"));
$("#menu").addEventListener("toggle", event => { if (event.newState === "open") menu(); });
for (const [id, name, run] of [["zoom-out", "minus", target => target.zoom(1 / 1.6)], ["zoom-in", "plus", target => target.zoom(1.6)], ["zoom-fit", "fit", target => target.home()]]) {
  $(`#${id}`).append(icon(name, 16));
  $(`#${id}`).addEventListener("click", () => run(view === "flow" ? flow : map));
}
addEventListener("hashchange", () => {
  steps = moving ? steps + 1 : Math.max(0, steps - 1);
  moving = false;
  route();
});
for (const name of ["details", "layer"]) $(`#${name}-view`).addEventListener("scroll", scrolled, {passive: true});
addEventListener("focus", () => { void checkDisk(); });
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => map.readTheme());
addEventListener("keydown", event => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") { event.preventDefault(); search.open(); return; }
  if (event.metaKey || event.ctrlKey || event.altKey || search.dialog.open || event.target.closest("input, textarea, select")) return;
  // The browser closes an open menu or sheet on Esc, unless the key is taken away from it.
  if (event.key === "Escape" && $(":popover-open")) return;
  const target = view === "flow" ? flow : map;
  const keys = {"/": () => search.open(), "0": () => target.home?.(), "+": () => target.zoom?.(1.6), "=": () => target.zoom?.(1.6), "-": () => target.zoom?.(1 / 1.6),
    Escape: () => {
      if (view === "map" && opened && map.isHome()) goMap();
      else if (view === "map") map.home(); else if (steps) history.back(); else goMap();
    }};
  if (view === "map" && !$("#arrange").hidden) for (const [kind, key] of Object.entries(KINDS)) keys[key] = () => arrange(kind);
  if (!$("#overview").hidden) keys.n = () => (overview === "network" ? go("map") : go("map", "network"));
  if (!$("#table-switch").hidden) Object.assign(keys, {l: () => turn(""), d: () => turn("details")}, $(".details-review") && view === "details" ? {r: () => review(lastTable, true)} : {});
  const page = ["alerts", "layer", "details"].includes(view);
  if (!page && !event.target.closest("[data-scroll]")) {
    const step = 90;
    Object.assign(keys, {ArrowLeft: () => target.camera.panBy(step, 0), ArrowRight: () => target.camera.panBy(-step, 0),
      ArrowUp: () => target.camera.panBy(0, step), ArrowDown: () => target.camera.panBy(0, -step)});
  }
  if (page) { delete keys["0"]; delete keys["+"]; delete keys["-"]; delete keys["="]; }
  const run = keys[event.key];
  if (run) { event.preventDefault(); run(); }
});

applyTheme(["dark", "light"].find(item => item === new URLSearchParams(location.search).get("theme")) || storedTheme());
// Handles for the browser tests; nothing in the page depends on them.
window.oparel = {map, flow, details, alerts, layer, search};
void start();
