// Run by tests/test_ui_explorer.py next to copies of the modules imported here.
import assert from "node:assert/strict";
import test from "node:test";
import {applyAnnotation, applyEdge, applyFlows, applyGrain, askAgain, authorOf, buildModel, checkGaps, columnName, commandReference, countShades, coverageOf, describeFinding, describeFlow, findLocal, grainOf, joinTargets, listed, matchHits, openQuestions, pairsOf, reviewQueue, tableAt, textOf, traceFlow} from "./model.js";
import {FLOW, layoutFlow, layoutMap, placeTitle} from "./layout.js";
import {layoutLineage, layoutRelations, systemOf, systemOfGraph} from "./arrange.js";
import {layoutSemantics, readLayers, titleOf} from "./semantics.js";
import {Saves} from "./saves.js";
import {PATH, byTable, codeWords, columnAt, columnTitle, followColumn, hasOrigins, hasPath, isExplained, layoutPath, linesOf, mappingBetween, partOf, readPaths, ruleOf, saysOf, sourceChoices, usesOf} from "./columns.js";
import {layoutNetwork} from "./network.js";
import {packCards} from "./pack.js";
import {SystemScene} from "./system.js";
const table = (system, name, extra = {}) => ({id: `${system}::${name}`, type: "table", name, label: `main.${name}`,
  namespace: "main", graph: system, system, fields: [{label: "id"}], ...extra});
const flow = (source, target) => ({id: `${source}>${target}`, source, target, state: "validated", processes: []});
const payload = (objects, edges = [], more = {}) => ({title: "shop", scope: {workspace: "shop"},
  graphs: [...new Set(objects.map(item => item.graph))].map(name => ({name, connector: "sqlite"})),
  objects, edges: [], lineage_flows: {nodes: [], edges, processes: []}, ...more});
const many = (system, count) => Array.from({length: count}, (_, at) => table(system, `t${String(at).padStart(3, "0")}`));
const overlap = (a, b) => a.x < b.x + b.w - .01 && b.x < a.x + a.w - .01 && a.y < b.y + b.h - .01 && b.y < a.y + a.h - .01;
const clear = boxes => boxes.forEach((a, at) => boxes.slice(at + 1).forEach(b => assert.ok(!overlap(a, b), `${a.id} / ${b.id}`)));

test("a link that names the database opens in a session with only that one", () => {
  const plain = {...table("shop", "orders"), id: "object:shop/orders"};
  const alone = buildModel({...payload([plain]), scope: {}});
  assert.equal(tableAt(alone, "shop::object:shop/orders").id, plain.id);
  assert.equal(tableAt(alone, plain.id).id, plain.id);
  assert.equal(tableAt(alone, "crm::object:shop/orders"), null);
  assert.equal(tableAt(buildModel(payload([table("shop", "orders")])), "shop::orders").name, "orders");
});

test("a small graph opens as tables and a large one as systems", () => {
  const small = layoutMap(buildModel(payload([table("crm", "orders"), table("dwh", "fact")], [flow("crm::orders", "dwh::fact")])));
  assert.equal(small.kind, "direct");
  assert.ok(small.tiles.get("crm::orders").x < small.tiles.get("dwh::fact").x);
  clear([...small.tiles.values()]);
  const model = buildModel(payload([...many("crm", 40), ...many("dwh", 30), ...many("bi", 9), ...many("old", 5)],
    [flow("crm::t001", "dwh::t001"), flow("dwh::t001", "bi::t001"), flow("crm::t002", "bi::t002")]));
  const large = layoutMap(model);
  assert.equal(large.kind, "landscape");
  assert.equal(large.tiles.size, 84);
  clear(large.cards); clear([...large.tiles.values()]);
  const at = id => large.cardById.get(id);
  assert.ok(at("crm").x < at("dwh").x && at("dwh").x < at("bi").x);
  assert.ok(at("old").y > Math.max(at("crm").y + at("crm").h, at("dwh").y + at("dwh").h));
  const inside = tile => { const card = at(tile.card); return tile.x >= card.x && tile.y >= card.y && tile.x + tile.w <= card.x + card.w && tile.y + tile.h <= card.y + card.h; };
  assert.ok([...large.tiles.values()].every(inside));
});

test("systems without a flow between them fill the window instead of forming a strip", () => {
  const sizes = [900, 140, 60, 30, 12, 9, 8, 5, 3, 2, 1, 1];
  const model = buildModel(payload(sizes.flatMap((count, at) => many(`system-with-a-name-${at}`, count))));
  for (const aspect of [1.9, 1.4, 0.55]) {
    const map = layoutMap(model, aspect);
    clear(map.cards); clear([...map.tiles.values()].slice(880));
    assert.equal(map.tiles.size, model.count);
    const shape = map.bounds.w / map.bounds.h;
    assert.ok(shape > aspect * 0.7 && shape < aspect * 1.4, `${aspect} became ${shape}`);
    const covered = map.cards.reduce((sum, card) => sum + card.w * card.h, 0) / map.bounds.w / map.bounds.h;
    assert.ok(covered > 0.8, `${Math.round(covered * 100)} % of the window is used`);
    const inside = tile => { const card = map.cardById.get(tile.card); return tile.x >= card.x && tile.y >= card.y && tile.x + tile.w <= card.x + card.w && tile.y + tile.h <= card.y + card.h; };
    assert.ok([...map.tiles.values()].every(inside));
    assert.deepEqual(map.headings, []);
  }
  assert.deepEqual(layoutMap(model, 1.9).cards.map(({id, x, y}) => [id, x, y]), layoutMap(model, 1.9).cards.map(({id, x, y}) => [id, x, y]));
});

test("a flow between systems and the ones without any share the window", () => {
  const loose = [900, 140, 60, 30, 12, 9, 8, 5, 3].flatMap((count, at) => many(`apart-${at}`, count));
  const model = buildModel(payload([...many("crm", 40), ...many("dwh", 30), ...many("bi", 9), ...loose], [flow("crm::t001", "dwh::t001"), flow("dwh::t001", "bi::t001")]));
  for (const aspect of [1.9, 1.4]) {
    const map = layoutMap(model, aspect);
    clear(map.cards);
    const shape = map.bounds.w / map.bounds.h;
    assert.ok(shape > aspect * 0.6 && shape < aspect * 1.6, `${aspect} became ${shape}`);
    assert.deepEqual(map.headings.map(item => item.label), ["Sources", "Processing", "Destinations", "No flow between systems"]);
  }
});

test("a card that needs more than its share grows, and no card lies on another", () => {
  const items = Array.from({length: 9}, (_, at) => ({id: `c${at}`, area: 9000 / (at + 1), fold: width => (at === 8 ? 90000 / width : 40), wish: {w: 60, h: 20}}));
  const {boxes} = packCards(items, {aspect: 1.6, gap: 10});
  clear(boxes);
  for (const box of boxes) assert.ok(box.h >= items.find(item => item.id === box.id).fold(box.w) - 0.01, box.id);
});

test("the network keeps every table, touches none and looks the same every time", () => {
  const model = shop();
  const net = layoutNetwork(model, 1.7);
  assert.equal(net.tiles.size, model.count);
  clear([...net.tiles.values()]);
  net.cards.forEach((a, at) => net.cards.slice(at + 1).forEach(b => assert.ok(Math.hypot(a.x + a.r - b.x - b.r, a.y + a.r - b.y - b.r) > a.r + b.r, `${a.id} / ${b.id}`)));
  for (const tile of net.tiles.values()) {
    const field = net.cardById.get(tile.card);
    assert.ok(Math.hypot(tile.x + tile.w / 2 - field.x - field.r, tile.y + tile.h / 2 - field.y - field.r) < field.r, tile.id);
  }
  const far = (a, b) => { const [from, to] = [net.tiles.get(a), net.tiles.get(b)]; return Math.hypot(from.x + from.w / 2 - to.x - to.w / 2, from.y + from.h / 2 - to.y - to.h / 2); };
  const own = net.lines.filter(line => !line.across);
  const average = list => list.reduce((sum, value) => sum + value, 0) / list.length;
  const group = [...new Set(own.flatMap(line => [line.source, line.target]))].filter(id => net.tiles.get(id).card === "shop");
  assert.ok(average(own.map(line => far(line.source, line.target))) < average(group.flatMap(a => group.filter(b => b < a).map(b => far(a, b)))) * 0.75);
  assert.ok(net.tiles.get("shop::t000").w > net.tiles.get("shop::t001").w, "a hub is larger");
  assert.deepEqual([...net.tiles.values()], [...layoutNetwork(shop(), 1.7).tiles.values()]);
  layoutNetwork(buildModel(payload(many("alone", 3))));
});

test("two tables share one line; a data flow outranks a join and proof outranks a proposal", () => {
  const model = buildModel(payload([...many("a", 4), ...many("b", 22)], [flow("a::t001", "a::t000"), {...flow("a::t002", "b::t000"), state: "proposed"}],
    {edges: [key("a::t000", "a::t001"), key("a::t002", "a::t003")]}));
  const net = layoutNetwork(model);
  assert.deepEqual(net.lines.map(line => [line.flows.length, line.joins.length]), [[1, 1], [1, 0], [0, 1]]);
  const lines = net.lines.map(line => [line.source, line.target, line.flow, line.draft, line.across]);
  assert.deepEqual(lines, [["a::t001", "a::t000", true, false, false], ["a::t002", "b::t000", true, true, true], ["a::t002", "a::t003", false, false, false]]);
});

test("data that moves both ways keeps both directions, each with its own proof", () => {
  const model = buildModel(payload(many("a", 26), [{...flow("a::t001", "a::t000"), state: "proposed"}, flow("a::t000", "a::t001"), flow("a::t002", "a::t003")],
    {edges: [key("a::t001", "a::t000")]}));
  const lines = layoutNetwork(model).lines.map(line => [line.source, line.target, line.half, line.draft, line.joins.length]);
  assert.deepEqual(lines, [["a::t001", "a::t000", true, true, 1], ["a::t000", "a::t001", true, false, 1], ["a::t002", "a::t003", false, false, 0]]);
});

test("a system opens where it stands on the map, with its lines and names", () => {
  const model = shop();
  const layout = layoutMap(model, 1.7);
  const scene = new SystemScene({model, layout, camera: {view: {w: 1200, h: 800}}, standing: id => layout.tiles.get(id)});
  for (const kind of ["relations", "lineage"]) {
    scene.reset();
    scene.show("shop", "", kind, {animate: false});
    const card = layout.cardById.get("shop");
    const {bounds, tiles, frames, routes} = scene.plan;
    assert.ok(Math.abs(bounds.x + bounds.w / 2 - card.x - card.w / 2) + Math.abs(bounds.y + bounds.h / 2 - card.y - card.h / 2) < 0.01);
    const inside = (x, y) => x >= bounds.x - 9 && x <= bounds.x + bounds.w + 9 && y >= bounds.y - 9 && y <= bounds.y + bounds.h + 9;
    for (const box of [...tiles.values(), ...frames.values()]) assert.ok(inside(box.x, box.y) && inside(box.x + box.w, box.y + box.h), kind);
    for (const part of [...routes.values()].flat()) assert.ok(Array.isArray(part) ? inside(...part) : inside(part.x0, part.y) && inside(part.x1, part.y), kind);
  }
});

test("the shades of the map add up, and a table that needs attention counts only as that", () => {
  const said = (text, state = "draft") => ({annotation: {description: text, state}});
  const model = buildModel(payload([table("crm", "a", said("Orders")), table("crm", "b", said("Customers", "validated")), table("crm", "c"),
    table("crm", "d", {anomaly: {state: "anomalous", active_findings: [{}]}}), table("dwh", "e")], [flow("crm::a", "crm::d")], {edges: [key("crm::b", "crm::c")]}));
  assert.deepEqual(countShades(model, "connections"), [1, 2, 1]);
  assert.deepEqual(countShades(model, "documentation"), [2, 1, 1]);
});

test("a saved focus names its tables, forgets the ones that are gone and orders the search", () => {
  const objects = [["crm", "orders"], ["dwh", "orders_daily"], ["bi", "orders_report"]].map(([graph, name]) => table(graph, name, {annotation: {description: "A draft", state: "draft"}}));
  const selection = {focuses: ["sales"], object_ids: ["dwh::orders_daily", "dwh::gone"]};
  const model = buildModel(payload(objects, [], {focus_selection: selection}));
  assert.deepEqual([model.focus.names, [...model.focus.ids], [...model.focus.territories], model.focus.on], [["sales"], ["dwh::orders_daily"], ["dwh"], true]);
  assert.deepEqual(findLocal(model, "orders", 7, item => model.focus.ids.has(item.id)).map(hit => hit.object.id), ["dwh::orders_daily"]);
  assert.deepEqual(reviewQueue(model).map(object => object.id), ["dwh::orders_daily"], "the review stays inside the focus");
  model.focus.on = false;
  assert.equal(reviewQueue(model).length, 3);
  assert.equal(buildModel(payload(objects, [], {focus_selection: {focuses: ["old"], object_ids: ["dwh::gone"]}})).focus, null);
  assert.equal(buildModel(payload(objects)).focus, null);
});

test("the reference of a table is what the command line accepts in the same scope", () => {
  const item = {...table("crm", "orders"), object_id: "object:shop/main/orders"};
  const reference = more => { const model = buildModel(payload([item], [], more)); return commandReference(model, model.objects.get(item.id)); };
  assert.equal(reference({}), "crm:object:shop/main/orders");
  assert.equal(reference({scope: {}, graph: "crm"}), "object:shop/main/orders");
});

test("a cycle and an empty scope do not break the map", () => {
  const loop = buildModel(payload([table("a", "x"), table("b", "y")], [flow("a::x", "b::y"), flow("b::y", "a::x")]));
  clear([...layoutMap(loop).tiles.values()]);
  const trace = traceFlow(loop, "a::x");
  const plan = layoutFlow(loop, "a::x", trace);
  assert.equal(plan.boxes.size, 2);
  layoutMap(buildModel(payload([])));
});

test("a long flow shows only connected tables and never drops an alert", () => {
  const sources = many("crm", 20);
  sources[17].anomaly = {state: "anomalous", active_findings: [{}]};
  const before = many("raw", 20);
  const model = buildModel(payload([table("dwh", "fact"), ...sources, ...before],
    [...sources.map(item => flow(item.id, "dwh::fact")), ...before.map((item, at) => flow(item.id, sources[at].id))]));
  const trace = traceFlow(model, "dwh::fact");
  assert.equal(trace.upstream.size, 40);
  const plan = layoutFlow(model, "dwh::fact", trace);
  clear([...plan.boxes.values()]);
  assert.ok(plan.boxes.has("crm::t017"));
  assert.equal([...plan.boxes.keys()].filter(id => id.startsWith("crm")).length, FLOW.limit);
  assert.equal(plan.more.reduce((sum, item) => sum + item.count, 0) + plan.boxes.size - 1, 40);
  for (const id of plan.boxes.keys()) if (id !== "dwh::fact") assert.ok(plan.edges.some(edge => edge.source === id || edge.target === id), id);
  const open = layoutFlow(model, "dwh::fact", trace, {expanded: new Set(plan.more.map(item => item.key))});
  assert.equal(open.boxes.size, 41);
});

test("tables grouped into a family stand in the map as one, in the system of their graph", () => {
  const family = {...table("estate", "sales"), id: "estate::object_family:sales", type: "object_family", system: null,
    namespace: "Logical families", reference: null, object_family: {member_count: 3}};
  const workspaces = [{name: "other", systems: [{name: "wrong", graphs: ["estate"]}]}, {name: "shop", systems: [{name: "analytics", graphs: ["estate"]}]}];
  const model = buildModel(payload([family], [], {workspaces}));
  assert.equal(model.count, 1);
  assert.equal(model.objects.get(family.id).members, 3);
  assert.equal(model.objects.get(family.id).territory, "analytics");
  assert.equal(findLocal(model, "sales")[0].object.id, family.id);
  assert.equal(layoutMap(model).tiles.size, 1);
});

test("a search hit from the other view of families is kept, with the ids it has there", () => {
  const family = {id: "object_family:sales", type: "object_family", label: "estate:sales", source_graph: "estate", family: {id: "sales", member_count: 2}};
  const member = {id: "scope::estate::table:sales_1", type: "table", label: "sales_1", source_graph: "estate"};
  const answer = {graph: "estate", hits: [family, member, {id: "metric:x", type: "metric", label: "x"}]};
  const single = buildModel(payload([{...table("estate", "sales_1"), id: "estate::table:sales_1"}]));
  const apart = matchHits(single, answer);
  assert.deepEqual(apart.map(item => item.object?.id || null), [null, "estate::table:sales_1"]);
  assert.ok(apart[0].ids.includes("estate::object_family:sales"));
  assert.equal(apart[0].name, "sales");
  const grouped = buildModel(payload([{...table("estate", "sales"), id: "estate::object_family:sales", type: "object_family"}], [], {object_families: {mode: "confirmed_only"}}));
  const together = matchHits(grouped, answer);
  assert.deepEqual(together.map(item => item.object?.id || null), ["estate::object_family:sales", null]);
  assert.ok(together[1].ids.includes("estate::table:sales_1"));
});

test("a result of the server that names a column opens the path of that column", async () => {
  const model = buildModel(payload([table("crm", "orders", {fields: [{label: "net"}]}), table("crm", "notes")]));
  const hits = [{id: "scope::crm::orders", type: "table", label: "orders", source_graph: "crm", fields: [{label: "net"}]}, {id: "scope::crm::notes", type: "table", label: "notes", source_graph: "crm"}];
  globalThis.document = {querySelector: () => ({content: "token"})};
  const {Search} = await import("./search.js");
  let found = null;
  const page = {turn: 1, model, status: {}, columnOf: Search.prototype.columnOf, tableRow: (object, shown, column) => [object.name, shown, column], render: groups => { found = groups.at(-1).rows; }};
  const {fetch} = globalThis;
  globalThis.fetch = async () => ({ok: true, json: async () => ({results: {graph: "crm", hits}})});
  try { await Search.prototype.ask.call(page, "money", [], [], 1); } finally { globalThis.fetch = fetch; delete globalThis.document; }
  assert.deepEqual(found, [["orders", "net", "net"], ["notes", undefined, undefined]]);
});

test("a join names its columns, however they were recorded", () => {
  const link = (id, metadata) => ({id, source: "crm::a", target: "erp::b", type: "relationship_candidate", metadata});
  const model = buildModel(payload([table("crm", "a"), table("erp", "b")], [], {edges: [link("one", {from_field: "b_id", to_field: "id"}),
    link("two", {from_field: "x", from_fields: ["x", "y"], to_field: "x", to_fields: ["x", "y"]}), link("none", {})]}));
  assert.deepEqual(model.joins.map(join => [join.from, join.to]), [[["b_id"], ["id"]], [["x", "y"], ["x", "y"]], [[], []]]);
});

test("a chain is shown step by step to its end, and a very long one says how much is left", () => {
  const chain = count => {
    const tables = many("etl", count);
    const model = buildModel(payload(tables, tables.slice(1).map((item, at) => flow(tables[at].id, item.id))));
    return more => layoutFlow(model, "etl::t000", traceFlow(model, "etl::t000"), more);
  };
  const whole = chain(5)({});
  assert.equal(whole.boxes.size, 5, "four steps after the table");
  assert.deepEqual([whole.more, whole.columns.map(column => column.at)], [[], [0, 1, 2, 3]]);
  clear([...whole.boxes.values()]);
  const long = chain(FLOW.steps + 4);
  const cut = long({});
  assert.equal(cut.boxes.size, FLOW.steps + 1);
  assert.deepEqual(cut.more.map(item => [item.key, item.count]), [["steps", 3]]);
  clear([...cut.boxes.values(), ...cut.more]);
  assert.equal(long({expanded: new Set(["steps"])}).boxes.size, FLOW.steps + 4);
});

test("a finding affects what the check recorded, with or without a data flow", () => {
  const broken = table("crm", "orders", {anomaly: {state: "anomalous", active_findings: [{downstream_affected_ids: ["crm::lines", "crm::orders", "crm::gone"]}]}});
  const model = buildModel(payload([broken, table("crm", "lines"), table("crm", "report"), table("crm", "other")], [flow("crm::orders", "crm::report")]));
  assert.deepEqual([...model.impact.get("crm::orders")].sort(), ["crm::lines", "crm::report"]);
  assert.deepEqual([...model.affected].map(([id, from]) => [id, from.map(item => item.name)]).sort(), [["crm::lines", ["orders"]], ["crm::report", ["orders"]]]);
});

test("a check without a coverage of its own is counted from its tables", () => {
  const tables = [table("crm", "a", {anomaly: {state: "active"}}), table("crm", "b", {anomaly: {state: "blind"}}), table("crm", "c")];
  const coverage = value => buildModel(payload(tables, [], {anomaly: {enabled: true, coverage: value}})).monitoring.coverage;
  assert.deepEqual(coverage(null), {observed: 1, total: 3});
  assert.deepEqual(coverage({observed: 2, total: 9}), {observed: 2, total: 9});
});

test("a read by the same job is no proven data flow", () => {
  const states = [{}, {indirect: true}, {state: "proposed"}].map((more, at) => ({...flow("crm::a", `crm::t${at}`), ...more}));
  const model = buildModel(payload([table("crm", "a"), ...[0, 1, 2].map(at => table("crm", `t${at}`))], states));
  assert.deepEqual(model.flows.map(item => item.proven), [true, false, false]);
  assert.deepEqual(model.flows.map(describeFlow), ["confirmed", "read by the same job, not proven to end up here", "not confirmed yet"]);
});

test("findings and search speak plainly", () => {
  const words = describeFinding({category: "freshness", observed: 1, expected_range: [5, 9]});
  assert.ok(words.title && !/_/.test(words.title));
  assert.ok(describeFinding({}).title);
  const balance = {upstream_sum: 1896, downstream_sum: 1813, upstream_label: "main.fact_sale", upstream_field: "quantity", downstream_field: "unit_count"};
  assert.equal(describeFinding({category: "conservation", details: balance}).detail,
    "unit_count adds up to 1,813, but quantity in fact_sale adds up to 1,896. That is 83 too few.");
  assert.ok(describeFinding({category: "something_new"}).title);
  const model = buildModel(payload([table("crm", "orders", {fields: [{label: "cancelled_at"}]}), table("crm", "customers")]));
  assert.equal(findLocal(model, "orders")[0].object.name, "orders");
  assert.equal(findLocal(model, "cancelled")[0].field, "cancelled_at");
  assert.deepEqual([findLocal(model, "cancelled")[0].column, findLocal(model, "orders")[0].column], ["cancelled_at", null]);
  assert.deepEqual(findLocal(model, "  "), []);
  const loaded = buildModel(payload([table("crm", "orders"), table("crm", "facts")], [{...flow("crm::orders", "crm::facts"), processes: [{process_id: "p", label: "nightly_etl"}]}]));
  assert.deepEqual(findLocal(loaded, "nightly").map(({object, field}) => [object.name, field]), [["facts", "loaded by nightly_etl"]]);
  assert.equal(columnName({label: "[Measure] Net", data_type: "measure"}), "Net");
  assert.equal(columnName({label: "[Measure] Net", data_type: "text"}), "[Measure] Net");
});

const key = (source, target, more = {}) => ({id: `${source}~${target}`, type: "foreign_key", source, target,
  metadata: {from_fields: ["ref_id"], to_fields: ["id"], ...more}});
/** A shop with a hub, a chain, a second schema and tables nobody refers to. */
const shop = () => {
  const objects = many("shop", 30).map((item, at) => ({...item, namespace: at < 18 ? "sales" : "stock"}));
  const id = at => objects[at].id;
  const keys = [...Array.from({length: 9}, (_, at) => key(id(at + 1), id(0))), key(id(10), id(1)), key(id(11), id(10)),
    key(id(18), id(0)), key(id(19), id(18)), key(id(20), id(18)), key(id(20), id(18), {from_fields: ["other_id"]}), key(id(21), id(2))];
  return buildModel(payload([...objects, ...many("dwh", 12), ...many("bi", 4)],
    [flow(id(0), "dwh::t000"), flow(id(1), "dwh::t000"), flow(id(18), "dwh::t001"), flow("dwh::t000", "bi::t000"), flow(id(2), "bi::t000")], {edges: keys}));
};

test("relations show every table once, inside its schema, with lines that avoid the tables", () => {
  const model = shop();
  const system = systemOf(model, "shop");
  const plan = layoutRelations(model, system, 1.7);
  assert.equal(plan.tiles.size, 30);
  clear([...plan.tiles.values()]);
  clear([...plan.frames.values()]);
  for (const frame of plan.frames.values()) for (const id of frame.ids) {
    const tile = plan.tiles.get(id);
    assert.ok(tile.x >= frame.x && tile.y >= frame.y && tile.x + tile.w <= frame.x + frame.w && tile.y + tile.h <= frame.y + frame.h, id);
  }
  assert.equal(plan.routes.size, new Set(system.joins.map(join => `${join.source}\u0000${join.target}`)).size);
  const on = (point, tile) => Math.abs(Math.max(tile.x - point[0], point[0] - tile.x - tile.w, tile.y - point[1], point[1] - tile.y - tile.h)) < .01;
  for (const [name, points] of plan.routes) {
    const [source, target] = name.split("\u0000");
    assert.ok(on(points[0], plan.tiles.get(source)) && on(points[points.length - 1], plan.tiles.get(target)), name);
    for (let at = 1; at < points.length; at += 1) {
      const [[ax, ay], [bx, by]] = [points[at - 1], points[at]];
      assert.ok(Math.abs(ax - bx) < .01 || Math.abs(ay - by) < .01, `${name} runs diagonally`);
      const line = {x: Math.min(ax, bx), y: Math.min(ay, by), w: Math.abs(ax - bx), h: Math.abs(ay - by)};
      for (const tile of plan.tiles.values()) assert.ok(!overlap({...line, w: line.w || .02, h: line.h || .02}, {...tile, x: tile.x + .1, y: tile.y + .1, w: tile.w - .2, h: tile.h - .2}), `${name} crosses ${tile.id}`);
    }
  }
  assert.deepEqual([...layoutRelations(model, system, 1.7).tiles], [...plan.tiles]);
});

test("lineage lines up the same tables and keeps the ones without a flow within reach", () => {
  const model = shop();
  const system = systemOf(model, "shop");
  const plan = layoutLineage(model, system, 1.7);
  clear([...plan.tiles.values()]);
  for (const id of system.ids) assert.ok(plan.tiles.has(id), id);
  const at = id => plan.tiles.get(id);
  assert.ok(at("shop::t000").x < at("dwh::t000").x && at("dwh::t000").x < at("bi::t000").x);
  assert.equal([...plan.tiles.values()].filter(tile => tile.tray).length, 26);
  assert.match(plan.notes[0].text, /^26 tables/);
  assert.deepEqual([...plan.tiles.keys()].filter(id => !system.inside.has(id)).sort(), ["bi::t000", "dwh::t000", "dwh::t001"]);
  assert.ok(plan.frames.get("dwh\u0000main").outside && !plan.frames.get("shop\u0000sales").outside);
  // The long way from shop to bi passes the warehouse in a lane of its own.
  const [lane] = plan.routes.get("shop::t002\u0000bi::t000");
  for (const tile of plan.tiles.values()) assert.ok(!(lane.x1 > tile.x && lane.x0 < tile.x + tile.w && lane.y > tile.y && lane.y < tile.y + tile.h));
});

test("systems without relations, without lineage or with a cycle still have a place for every table", () => {
  const bare = buildModel(payload([...many("old", 27), ...many("new", 3)]));
  const system = systemOf(bare, "old");
  const plan = layoutRelations(bare, system, 0.55);
  assert.equal(plan.tiles.size, 27);
  clear([...plan.tiles.values()]);
  // No line needs room, so the tables are wider than among relations and still inside their schema.
  const [frame] = plan.frames.values();
  const related = layoutRelations(shop(), systemOf(shop(), "shop")).tiles.values().next().value;
  for (const tile of plan.tiles.values()) assert.ok(tile.w > related.w && tile.x > frame.x && tile.y > frame.y
    && tile.x + tile.w < frame.x + frame.w && tile.y + tile.h < frame.y + frame.h, tile.id);
  assert.equal(layoutLineage(bare, system).tiles.size, 0);
  assert.equal(systemOf(bare, "gone"), null);
  const loop = buildModel(payload(many("a", 26), [flow("a::t000", "a::t001"), flow("a::t001", "a::t000")], {edges: [key("a::t000", "a::t001"), key("a::t001", "a::t000")]}));
  assert.equal(layoutLineage(loop, systemOf(loop, "a")).tiles.size, 26);
  assert.equal(layoutRelations(loop, systemOf(loop, "a")).routes.size, 2);
});

test("a lineage reaches to the last step, or says that it does not", () => {
  const chained = (wide, steps = 5) => {
    const outside = Array.from({length: steps}, (_, step) => many(`s${step}`, wide)).flat();
    const edges = outside.map((item, at) => flow(at < wide ? "own::t000" : outside[at - wide].id, item.id));
    const model = buildModel(payload([...many("own", 26), ...outside], edges));
    return layoutLineage(model, systemOf(model, "own"));
  };
  const all = chained(2);
  assert.deepEqual([all.trimmed, all.tiles.has("s4::t001")], [false, true]);
  const cut = chained(60);
  assert.deepEqual([cut.trimmed, cut.tiles.has("s0::t000"), cut.tiles.has("s4::t000")], [true, true, false]);
});

test("one database of a system can stand on its own, and a decided relation counts as one", () => {
  const objects = [...many("oltp", 20), ...many("dw", 10)].map(item => ({...item, system: "works"}));
  const edge = (name, state) => ({...key(`oltp::t00${name}`, "oltp::t000", {state}), type: "relationship_candidate"});
  const model = buildModel(payload(objects, [], {edges: [edge(1, "validated"), edge(2, "draft"), edge(3, "rejected")]}));
  assert.equal(systemOf(model, "works").ids.length, 30);
  const part = systemOf(model, "works", "oltp");
  assert.equal(part.ids.length, 20);
  assert.equal(part.total, 30);
  assert.deepEqual(part.joins.map(join => join.proposed), [false, true]);
  assert.equal(systemOf(model, "works", "unknown").ids.length, 30);
});

const layerOf = (name, terms, more = {}) => ({name, graph: "dwh", format: "snowflake", file: `${name}.yaml`, writable: true, issue: null, breaks: 0, datasets: [],
  terms: terms.map(([id, tables, broken = false]) => ({id, name: id, description: "", formula: "", object_ids: tables, broken, unsure: false})), ...more});
const withLayers = layers => {
  const model = buildModel(payload([...many("dwh", 12), ...many("crm", 30)]));
  model.layers = readLayers(model, {layers});
  return model;
};

test("semantic layers stand around the tables they describe", () => {
  const model = withLayers([layerOf("sales", [["net", ["dwh::t001"]], ["margin", ["dwh::t001", "dwh::t002"], true], ["loose", []]], {breaks: 1}),
    layerOf("words", [["cash", ["dwh::t003"]]]), layerOf("elsewhere", [["x", ["crm::t001"]]], {graph: "crm"})]);
  const system = systemOf(model, "dwh");
  assert.deepEqual(system.layers.map(layer => layer.name), ["sales", "words"]);
  const plan = layoutSemantics(model, system);
  clear([...plan.tiles.values()]); clear([...plan.frames.values()]);
  assert.ok(system.ids.every(id => plan.tiles.has(id)), "every table keeps its place in the picture");
  assert.equal([...plan.tiles.values()].filter(tile => tile.tray).length, 9);
  const left = plan.frames.get("layer:words"), right = plan.frames.get("layer:sales"), table = plan.tiles.get("dwh::t001");
  assert.ok(left.x + left.w < table.x && table.x + table.w < right.x);
  assert.equal(plan.links.length, 4);
  assert.ok(plan.links.at(-1).alert && right.alert && !left.alert);
  assert.equal(right.ids.at(-1).split("\u0000")[1], "loose");
  const narrow = layoutSemantics(model, system, 0.6);
  assert.ok([...narrow.frames.values()].filter(frame => frame.layer).every(frame => frame.x > narrow.tiles.get("dwh::t001").x));
});

test("a layer is called what tells it apart from the others", () => {
  const model = buildModel(payload([table("lab-crm", "a"), table("lab-dwh", "b")]));
  assert.deepEqual(["lab-sales", "words"].map(name => titleOf(model, name)), ["sales", "words"]);
});

test("a layer without linked tables, a long one and one without metrics still show up", () => {
  const long = Array.from({length: 40}, (_, at) => [`m${at}`, []]);
  const model = withLayers([layerOf("long", long), layerOf("plain", [], {datasets: [{id: "d", name: "cash", description: "", object_id: "dwh::t004"}]})]);
  assert.deepEqual(model.layers[1].terms.map(term => [term.name, term.tables]), [["cash", ["dwh::t004"]]]);
  const plan = layoutSemantics(model, systemOf(model, "dwh"));
  assert.equal(plan.frames.get("layer:long").ids.length, 16);
  assert.ok([...plan.tiles.values()].some(tile => tile.term?.more && tile.term.name === "25 more"));
  const loose = withLayers([layerOf("a", long.slice(0, 5)), layerOf("b", long.slice(0, 5)), layerOf("c", long.slice(0, 5))]);
  const shelf = layoutSemantics(loose, systemOf(loose, "dwh"));
  clear([...shelf.frames.values()]);
  assert.equal(shelf.links.length, 0);
});

test("a layer that describes nothing yet still has a place", () => {
  for (const names of [["empty"], ["empty", "bare"]]) {
    const model = withLayers(names.map(name => layerOf(name, [])));
    const plan = layoutSemantics(model, systemOf(model, "dwh"));
    assert.deepEqual(names.map(name => plan.frames.get(`layer:${name}`).ids.map(id => plan.tiles.get(id).term.name)), names.map(() => ["No terms yet"]));
    assert.ok(systemOf(model, "dwh").ids.every(id => plan.tiles.has(id)));
    clear([...plan.tiles.values()]);
  }
});

test("a layer leads back to its system, also when one database fills the scope", () => {
  const several = buildModel(payload([table("crm", "a"), table("dwh", "b")]));
  assert.equal(systemOfGraph(several, "dwh"), "dwh");
  const one = buildModel({...payload(many("shop", 30).map((item, at) => ({...item, namespace: at % 2 ? "sales" : "stock"}))), title: "shop", scope: {}});
  assert.equal(one.single, true);
  assert.ok(systemOf(one, systemOfGraph(one, "shop")), "the address must open a system");
});

test("what is not loaded or not checked is said and not read as absent", () => {
  assert.equal(buildModel(payload([table("a", "x")])).partial, null);
  const cut = {nodes: [], edges: [flow("a::x", "b::y")], processes: [], truncated: true, total_edges: 9};
  assert.deepEqual(buildModel(payload([table("a", "x"), table("b", "y")], [], {lineage_flows: cut})).partial, {shown: 1, total: 9});
  assert.deepEqual(checkGaps({stale_graphs: [], missing_graphs: []}), []);
  const [changed, never] = checkGaps({stale_graphs: ["crm"], missing_graphs: ["a", "b", "c", "d"]});
  assert.match(changed, /structure of crm has changed/);
  assert.match(never, /^a, b, c and 1 more have not been checked/);
});

const edge = (id, source, target, metadata, type = "relationship_candidate") => ({id, graph: "crm", source: `crm::${source}`, target: `crm::${target}`, type, metadata});

test("the page of a table asks for everything a person has not confirmed, in reading order", () => {
  const orders = table("crm", "orders", {annotation: {state: "draft", description: "Orders"}, grain: "one row per id",
    grain_review: {state: "proposed", fields: ["id"], rows: 5, distinct: 5},
    fields: [{label: "id"}, {label: "CustomerId", annotation: {state: "draft", description: "Who ordered"}}, {label: "ShopId", annotation: {state: "validated", description: "Where"}}]});
  const edges = [edge("a", "orders", "customers", {state: "candidate", from_field: "CustomerId", to_field: "id"}),
    edge("b", "orders", "shops", {state: "candidate", from_fields: ["ShopId", "id"], to_fields: ["id", "id"]}),
    edge("c", "orders", "shops", {state: "rejected", from_field: "ShopId", to_field: "id"}), edge("d", "orders", "orders", {from_fields: ["id"], to_fields: ["ShopId"]}, "foreign_key")];
  const model = buildModel(payload([orders, table("crm", "customers"), table("crm", "shops")], [], {edges}));
  const page = model.objects.get("crm::orders");
  const asked = () => openQuestions(model, page).map(item => `${item.kind} ${item.column?.label || ""}${item.join?.id || ""}`.trim());
  assert.deepEqual(asked(), ["text", "grain", "text CustomerId", "join CustomerIda", "join ShopIdb"]);
  assert.equal(model.joins.length, 2, "a join of a table to itself is no line on the map");
  assert.deepEqual(model.pointers.get("crm::orders").map(join => join.id), ["a", "b", "d"]);
  assert.deepEqual(model.pointers.get("crm::orders").map(pairsOf), ["CustomerId = id", "ShopId = id, id = id", "id = ShopId"]);

  applyAnnotation(page, null, {state: "validated", description: "All orders"});
  applyGrain(page, {grain: "one row per id", grain_review: {state: "validated"}});
  applyEdge(model, edge("a", "orders", "customers", {state: "validated", from_field: "CustomerId", to_field: "id"}));
  applyEdge(model, edge("b", "orders", "shops", {state: "rejected", from_fields: ["ShopId", "id"], to_fields: ["id", "id"]}));
  assert.deepEqual(asked(), ["text CustomerId"]);
  assert.equal(model.joins.length, 1);
  assert.equal(model.joins[0].proposed, false);
  assert.equal(page.description, "All orders");
});

test("a data flow nobody confirmed is a question of the table it leads to", () => {
  const edge = (state, more = {}) => ({...flow("crm::orders", "dwh::fact"), state, ...more});
  const model = buildModel(payload([table("crm", "orders"), table("dwh", "fact"), table("dwh", "old", {annotation: {state: "draft", description: "Old"}})], [edge("draft")]));
  const fact = model.objects.get("dwh::fact");
  assert.deepEqual(openQuestions(model, fact).map(item => item.kind), ["flow"]);
  assert.deepEqual(openQuestions(model, model.objects.get("crm::orders")), []);
  assert.deepEqual(reviewQueue(model).map(object => object.name), ["fact", "old"], "what data flows through comes first");
  const [question] = openQuestions(model, fact);
  applyFlows(model, {edges: [edge("validated")]});
  assert.equal(model.flows[0].proven, true);
  assert.deepEqual([openQuestions(model, fact), askAgain(model, fact, question).flow.state], [[], "validated"]);
  applyFlows(model, {edges: []});
  assert.equal(model.up.size, 0);
  assert.equal(askAgain(model, fact, question).flow.removed, true);
  assert.deepEqual(openQuestions(buildModel(payload([table("crm", "orders"), table("dwh", "fact")], [edge("draft", {indirect: true})])), fact), []);
});

test("a question someone else has answered can still be shown until one's own answer is settled", () => {
  const load = (state, joins, fields = ["id", "CustomerId"]) => buildModel(payload([table("crm", "orders", {grain_review: state === "draft" ? {state: "proposed", fields: ["id"], rows: 5, distinct: 5} : null,
    fields: fields.map(label => ({label, annotation: {state, description: `${label} ${state}`}}))}), table("crm", "customers")], [], {edges: joins.map(id => edge(id, "orders", "customers", {state: "candidate", from_field: "CustomerId", to_field: "id"}))}));
  const at = model => [model, model.objects.get("crm::orders")];
  const before = openQuestions(...at(load("draft", ["a", "b"])));
  assert.deepEqual(before.map(item => item.kind), ["grain", "text", "text", "join", "join"]);
  const after = at(load("validated", ["b"]));
  const again = before.map(question => askAgain(...after, question));
  assert.deepEqual(again.map(item => item?.column?.label ?? item), [null, "id", "CustomerId", "CustomerId", "CustomerId"]);
  assert.equal(textOf(again[1].column.annotation).text, "id validated", "with the text that is there now");
  assert.deepEqual(again.slice(3).map(item => [item.join.id, Boolean(item.join.removed)]), [["a", true], ["b", false]]);
  assert.equal(askAgain(...at(load("validated", [], ["id"])), before[2]), null, "a removed column has no question");
});

test("a text or a grain is black only once a person confirmed it", () => {
  const grain = more => grainOf(buildModel(payload([table("crm", "a", more)])).objects.get("crm::a"));
  assert.deepEqual(grain({grain: "Likely one row per order."}), {text: "order", draft: true});
  assert.deepEqual(grain({grain: "one row per order", grain_review: {state: "validated"}}), {text: "order", draft: false});
  assert.deepEqual(grain({grain: "one row per order", annotation: {state: "validated"}}), {text: "order", draft: false});
  for (const text of ["Unknown, not checked", "Uncertain: maybe one row per order", "Not confirmed."]) assert.deepEqual(grain({grain: text}), {text: "", draft: false}, text);
  const offered = {grain: "one row per order", grain_review: {state: "proposed", fields: ["id"], rows: 5, distinct: 5}};
  assert.equal(grain({...offered, annotation: {state: "validated"}}).draft, true, "confirming the description does not settle an open offer");
  assert.equal(grain({grain: "one row per order", grain_review: {state: "reopened"}, annotation: {state: "validated"}}).draft, true, "a grain whose column is gone waits again");
  assert.deepEqual(textOf({state: "rejected", description: "Wrong"}), {text: "", draft: false});
  assert.deepEqual(textOf({state: "deferred", description: "Later"}), {text: "Later", draft: true});
});

test("only measurements of the same kind are compared", () => {
  const measured = (transforms, matched, evaluated, more = {}) => ({transforms, matched, evaluated, basis: "population", complete: true, ...more});
  const read = evidence => coverageOf(evidence).map(({title, lines}) => [title, ...lines.map(line => `${line.name}: ${line.matched} of ${line.evaluated}${line.best ? ", best" : ""}`)]);
  assert.deepEqual(read([measured([], 90, 100), measured(["trim"], 95, 100), measured(["casefold"], 91, 100)]),
    [["Rows that find a match", "As stored: 90 of 100", "Ignoring spaces around it: 95 of 100, best"]]);
  assert.deepEqual(read([measured([], 90, 100), measured(["trim"], 90, 100)]), [["Rows that find a match", "As stored: 90 of 100, best"]]);
  assert.deepEqual(read([measured([], 90, 100), measured(["trim"], 2, 2, {basis: "source_distinct"})]),
    [["Rows that find a match", "As stored: 90 of 100, best"], ["Different values that find a match", "Ignoring spaces around it: 2 of 2, best"]]);
  assert.deepEqual(read([measured([], 90, 100), measured(["trim"], 9, 10, {complete: false})]).map(([title]) => title),
    ["Rows that find a match", "Rows in a sample that find a match"]);
  assert.deepEqual(read([measured([], 64, 100), measured(["strip_symbol_prefix"], 100, 100)])[0].at(-1), "Without the leading symbol: 100 of 100, best");
  assert.deepEqual(read([]), []);
});

test("tables that share a name are told apart by their schema, and a join says which part it compares", () => {
  const model = buildModel(payload([table("crm", "Orders"), {...table("crm", "sales.Customers"), name: "Customers", label: "sales.Customers"}, {...table("crm", "archive.customers"), name: "customers", label: "archive.customers"}, table("erp", "Customers")]));
  assert.deepEqual([...model.objects.values()].map(item => item.called), ["Orders", "sales.Customers", "archive.customers", "Customers"]);
  const join = {from: ["Code"], to: ["Id"]};
  assert.equal(pairsOf(join), "Code = Id");
  assert.equal(pairsOf({...join, part: {kind: "fixed_segment", start: 3, length: 4}}), "Characters 4 to 7 of Code = Id");
  assert.equal(pairsOf({...join, part: {kind: "fixed_segment", start: 0, length: 1}}), "Character 1 of Code = Id");
  assert.equal(pairsOf({...join, part: {kind: "something_new"}}), "A part of Code = Id");
});

test("the author of a text and a list of columns read like a sentence", () => {
  assert.equal(authorOf({provenance: {source: "provider", model: "vendor/small-model"}}), "Written by AI, small-model");
  assert.equal(authorOf({provenance: {source: "human"}}), "Written by hand");
  assert.equal(authorOf({provenance: {source: "sync:powerbi"}}), "Taken over from powerbi");
  assert.equal(authorOf({}), "Written by AI");
  assert.equal(authorOf(null), "");
  assert.deepEqual([["a"], ["a", "b"], ["a", "b", "c"]].map(listed), ["a", "a and b", "a, b and c"]);
});

test("a column is offered the table it is named after, and any other by name", () => {
  const keyed = (name, ...fields) => table("crm", name, {primary_key: [fields[0]], fields: fields.map(label => ({label}))});
  const model = buildModel(payload([keyed("Orders", "OrderId", "CustomerId", "ParentId"), keyed("Customers", "Id", "Name"), keyed("Customer_Notes", "NoteId", "CustomerId"), table("erp", "Customers")]));
  const orders = model.objects.get("crm::Orders");
  const offered = (column, query) => joinTargets(model, orders, orders.fields.find(item => item.label === column), query).map(item => `${item.table.name}.${item.field.label}`);
  assert.deepEqual(offered("CustomerId"), ["Customers.Id"]);
  assert.deepEqual(offered("ParentId"), []);
  assert.equal(offered("CustomerId", "customers name")[0], "Customers.Name");
  assert.equal(offered("CustomerId", "notes")[0], "Customer_Notes.NoteId", "a table found by its name is offered with its key");
  assert.equal(offered("ParentId", "orders")[0], "Orders.OrderId");
  const twice = buildModel(payload([keyed("Orders", "OrderId"), {...keyed("Customers", "Id", "Customer", "City"), namespace: "sales"}]));
  const found = query => joinTargets(twice, twice.objects.get("crm::Orders"), {label: "OrderId"}, query).map(item => item.field.label);
  assert.deepEqual(found("customers"), ["Id"]);
  assert.deepEqual(found("customer"), ["Id", "Customer"], "a column named like its table can be found");
  assert.deepEqual(["customers.customer", "sales.customers.customer", "customers cust"].map(query => found(query).includes("Customer")), [true, true, true]);
  assert.equal(found("customers.customer")[0], "Customer");
  assert.ok(!offered("CustomerId", "customerid").includes("Orders.CustomerId"), "a column never refers to itself");
});

/** A server with texts and one revision, and a page that loaded them; `other` is a second person. */
function shared(texts) {
  const server = {texts: {...texts}, revision: 1};
  const other = (name, text) => { server.texts[name] = text; server.revision += 1; };
  let page = {texts: {...server.texts}, revision: 1};
  const said = [];
  const saves = new Saves(async () => { const loaded = {texts: {...server.texts}, revision: server.revision}; saves.replace(() => { page = loaded; }); }, busy => said.push(busy));
  const write = (name, text) => saves.add(() => page.texts[name], async () => {
    if (page.revision !== server.revision) throw Object.assign(new Error("Changed"), {code: "stale_graph"});
    other(name, text);
    Object.assign(page, {revision: server.revision});
    page.texts[name] = text;
  });
  return {server, other, saves, write, said};
}

test("a waiting save never overwrites what someone else wrote", async () => {
  const {server, other, saves, write, said} = shared({a: "old", b: "old", c: "old"});
  other("b", "theirs");
  const answers = await Promise.all([write("a", "mine"), write("b", "mine"), write("c", "mine")]);
  assert.deepEqual(answers.map(item => item?.code ?? null), [null, "stale_graph", null]);
  assert.deepEqual(server.texts, {a: "mine", b: "theirs", c: "mine"});
  assert.equal(await write("b", "mine after reading theirs"), null, "a second look may save");
  assert.equal(server.texts.b, "mine after reading theirs");
  await Promise.resolve();
  assert.equal(saves.busy, false);
  assert.equal(said.at(-1), false);
});

test("two answers to the same text are no conflict, not even with a reload in between", async () => {
  const {server, other, write} = shared({a: "old", b: "old", c: "old"});
  const first = write("a", "first");
  const between = write("b", "mine");
  const second = write("a", "second");
  await first;
  other("c", "theirs");
  assert.deepEqual([await between, await second], [null, null]);
  assert.deepEqual(server.texts, {a: "second", b: "mine", c: "theirs"});
});

test("a text that is still being typed learns that its row changed elsewhere", () => {
  const texts = {a: "old", b: "old"};
  const typing = ["a", "b"].map(name => ({name, seen: () => texts[name]}));
  new Saves(null, () => {}).replace(() => { texts.a = "theirs"; }, typing);
  assert.deepEqual(typing.map(item => Boolean(item.changed)), [true, false]);
});

test("an error is handed back and the next save still runs", async () => {
  const saves = new Saves(async () => { throw new Error("offline"); }, () => {});
  const failing = code => saves.add(() => "", async () => { throw Object.assign(new Error("No"), {code}); });
  const [refused, stale, saved] = await Promise.all([failing("read_only"), failing("stale_graph"), saves.add(() => "", async () => {})]);
  assert.deepEqual([refused.code, stale.code, saved], ["read_only", "stale_graph", null]);
});

test("a map at rest shows the name of a system once, at every size", () => {
  for (let room = 4; room < 40; room += 0.25) {
    for (const start of [4, 40]) {
      let title = placeTitle(undefined, start, 0);
      for (let frame = 1; frame <= 40; frame += 1) title = placeTitle(title, room, frame * 16);
      assert.equal(title.level, title.across, `${room} pixels, coming from ${start}`);
    }
  }
  // Around the limit a small movement does not make the name jump.
  const across = placeTitle(undefined, 13.9, 0);
  assert.equal(placeTitle(across, 14.5, 16).across, 1);
  assert.equal(placeTitle(placeTitle(undefined, 15.1, 0), 14.5, 16).across, 0);
});

/** `lines(amount, tax) -> sale(net, gross) -> report(net) -> measure(margin)`; `gross` reads the whole table. */
const columnPaths = () => {
  const node = (at, column, more = {}) => ({table: `dwh::${at}`, table_name: at, column, kind: "field", reference: `${at}.${column}`, ...more});
  const edge = (source, target, more = {}) => ({id: `${source}>${target}`, source, target, state: "draft", how: "copy", rule: null, code: null, job: "load", by_hand: true, whole: false, ...more});
  const rule = {how: "expression", rule: "amount - tax", code: "jobs/load.py:12-14"};
  return readPaths({table: "dwh::sale", nodes: {
    amount: node("lines", "amount"), tax: node("lines", "tax"), lines: node("lines", null, {kind: "table"}), net: node("sale", "net"), gross: node("sale", "gross"),
    shown: node("report", "net"), margin: node("report", "[Measure] Margin", {kind: "measure"})},
  edges: [edge("amount", "net", rule), edge("tax", "net", rule), edge("lines", "gross", {whole: true, how: null}), edge("net", "shown"), edge("shown", "margin", {state: "observed", by_hand: false, how: "expression", rule: "SUM(report[net])"})]});
};
const saleModel = () => buildModel(payload([table("dwh", "lines"), table("dwh", "sale", {fields: [{id: "f1", label: "net"}, {id: "f2", label: "gross"}]}), table("dwh", "report")]));

test("a column leads to its sources and to the measures it ends in", () => {
  const paths = columnPaths();
  const path = followColumn(paths, "net");
  assert.deepEqual([[...path.up].sort(), [...path.down].sort()], [["amount", "tax"], ["margin", "shown"]]);
  assert.equal(ruleOf(paths, "net"), "amount - tax");
  const [says, ...more] = saysOf(paths, "net");
  assert.deepEqual([says.sources.map(node => node.column), says.byHand, more.length], [["amount", "tax"], true, 0]);
  const {next, measures} = usesOf(paths, "net");
  assert.deepEqual([next.map(node => node.reference), measures.map(node => node.reference)], [["report.net"], ["report.[Measure] Margin"]]);
  assert.deepEqual(byTable(paths, says.sources).map(group => [group.name, group.own, group.nodes.length]), [["lines", false, 2]]);
});

test("a copy and a computed source of one column are two statements", () => {
  const paths = columnPaths();
  paths.into.get("net")[1].how = "copy";
  assert.deepEqual(saysOf(paths, "net").map(says => [says.how, says.sources.length]), [["expression", 1], ["copy", 1]]);
});

test("an answer to one line leaves the other sources of the column alone", () => {
  const paths = columnPaths();
  const [says] = saysOf(paths, "net");
  const part = partOf(paths, says, edge => edge.source === "tax");
  assert.deepEqual([part.edges.map(edge => edge.id), part.sources.map(node => node.column), part.rule, says.edges.length], [["tax>net"], ["tax"], "amount - tax", 2]);
  paths.nodes.get("tax").table = "dwh::report";
  const [row] = mappingBetween(paths, saleModel(), "dwh::lines", "dwh::sale");
  assert.deepEqual([row.edges.map(edge => edge.id), row.others], [["amount>net"], 1]);
});

test("what a person says about analyzed code is a statement of its own", () => {
  const paths = columnPaths();
  paths.into.get("net")[1].by_hand = false;
  assert.deepEqual(saysOf(paths, "net").map(says => [says.byHand, says.sources.length]), [[true, 1], [false, 1]]);
});

test("a whole table that a person named for one column is a source", () => {
  const count = {id: "orders>count", source: "orders", target: "count", state: "draft", how: null, rule: "Number of orders", code: null, job: "by hand", by_hand: true, whole: false};
  const paths = readPaths({table: "dwh::sale", nodes: {orders: {table: "crm::orders", table_name: "orders", column: null, kind: "table"}, count: {table: "dwh::sale", table_name: "sale", column: "count", kind: "field"}}, edges: [count]});
  assert.deepEqual(saysOf(paths, "count").map(says => [says.rule, says.sources.map(columnTitle)]), [["Number of orders", ["whole table"]]]);
  assert.equal(paths.open.has("count"), false);
});

test("a path that stops at an unclear name says so", () => {
  const paths = readPaths({table: "dwh::sale", nodes: {}, edges: [], widened: {net: ["dbo.lines"], gross: []}});
  assert.deepEqual([paths.open.has("net"), paths.open.has("gross"), paths.unclear.get("net"), paths.unclear.has("gross")], [true, true, ["dbo.lines"], false]);
});

test("a measure is found by its mark where the table has a column of the same name", () => {
  const paths = columnPaths();
  paths.nodes.set("total", {id: "total", table: "dwh::sale", table_name: "sale", column: "sales.net", kind: "measure"});
  paths.nodes.set("twin", {id: "twin", table: "dwh::sale", table_name: "sale", column: "[Measure] Net", kind: "measure"});
  const object = saleModel().objects.get("dwh::sale");
  assert.deepEqual(["net", "[Measure] Net", "[Measure] sales.net", "sales.net"].map(name => columnAt(paths, object, name)), ["net", "twin", "total", "total"]);
});

test("a source that is only known for the whole table is no path of a column", () => {
  const paths = columnPaths();
  assert.deepEqual([saysOf(paths, "gross"), paths.open.has("gross"), followColumn(paths, "gross").up.size], [[], true, 0]);
  const object = saleModel().objects.get("dwh::sale");
  assert.equal(columnAt(paths, object, "NET"), "net");
  assert.equal(columnAt(paths, object, "none"), null);
  assert.equal(hasOrigins(paths, {...object, fields: []}), false);
});

test("a value that no column feeds is explained, but it is no path", () => {
  const gross = "graph:dwh:f2";
  const stamp = {id: "load:gross", source: gross, target: gross, state: "validated", how: "expression", rule: "GETDATE()", code: "load.sql:4", job: "load", by_hand: false, whole: false};
  const object = saleModel().objects.get("dwh::sale");
  const paths = readPaths({table: "dwh::sale", nodes: {[gross]: {table: "dwh::sale", table_name: "sale", column: "gross", kind: "field", reference: "sale.gross"}}, edges: [], sourceless: [stamp]});
  assert.deepEqual(saysOf(paths, gross).map(says => [says.rule, says.sources, says.edges.length]), [["GETDATE()", [], 1]]);
  assert.deepEqual([isExplained(paths, gross), isExplained(paths, "graph:dwh:f1"), hasPath(paths, gross), followColumn(paths, gross).edges.length], [true, false, false, 0]);
  assert.equal(hasOrigins(paths, object), true);
  assert.deepEqual(mappingBetween(paths, saleModel(), "dwh::sale", "dwh::sale"), []);
});

test("a text about a column waits while the page shows where the columns come from", async () => {
  globalThis.document = {querySelector: () => ({content: "token"})};
  const {DetailsView} = await import("./details.js").finally(() => { delete globalThis.document; });
  const model = saleModel();
  const paths = columnPaths();
  paths.into.set("graph:dwh:f1", paths.into.get("net"));
  const typing = (row, typed, words = "") => ({textContent: typed, words, closest: () => ({dataset: {row}})});
  let editors = [typing("column net", "Net of tax"), typing("column gross", "Same", "Same"), typing("lead", "Sales")];
  const page = Object.assign(Object.create(DetailsView.prototype), {id: "dwh::sale", model, paths: {now: () => paths}, origins: true, review: null, aside: new Map(), problems: new Map([["column net", "Refused"]]), root: {querySelectorAll: () => editors}});
  assert.deepEqual(page.turn(), []);
  assert.deepEqual([...page.aside.get("dwh::sale").values()].map(text => [text.row, text.typed, text.note]), [["column net", "Net of tax", "Refused"]]);
  assert.equal(page.problems.size, 0);
  editors = [];
  assert.deepEqual(page.turn(), []);
  page.origins = false;
  assert.deepEqual(page.turn().map(text => [text.row, text.typed]), [["column net", "Net of tax"]]);
  assert.deepEqual([page.aside.size, page.problems.get("column net")], [0, "Refused"]);
});

test("the picture of a column has one tile for each table and lines from row to row", () => {
  const paths = columnPaths();
  const plan = layoutPath(paths, followColumn(paths, "net"), {id: "dwh::sale", cardHeight: 400, port: 60});
  const tiles = [...plan.boxes.values()].filter(box => box.kind === "tile");
  assert.deepEqual(tiles.map(tile => [tile.key, tile.rows.length, tile.measure]), [["-1|dwh::lines", 2, false], ["1|dwh::report", 1, false], ["1|margin", 1, true]]);
  clear([...plan.boxes.values()].map(box => ({...box, id: box.key})));
  assert.ok(tiles[0].x < 0 && tiles[0].x + tiles[0].w < plan.boxes.get("dwh::sale").x && tiles[1].x < tiles[2].x);
  assert.equal(plan.links.length, 4);
  for (const {edge} of plan.links) assert.ok(plan.portOf.has(edge.source) && plan.portOf.has(edge.target));
  assert.equal(plan.portOf.get("net"), 0);
  assert.equal(Math.abs(plan.portOf.get("amount") - plan.portOf.get("tax")), PATH.row);
});

test("a line between two tables lists its columns", () => {
  const rows = mappingBetween(columnPaths(), saleModel(), "dwh::lines", "dwh::sale");
  assert.deepEqual(rows.map(row => [row.sources.map(node => node.column), row.target.column, row.rule, row.others]), [[["amount", "tax"], "net", "amount - tax", 0]]);
  assert.deepEqual(mappingBetween(columnPaths(), saleModel(), "dwh::report", "dwh::sale"), []);
});

test("a source is offered by its name first and found by any word of its place", () => {
  const model = buildModel(payload([table("crm", "orders", {fields: [{label: "net"}, {label: "note"}]}), table("crm", "archive", {fields: [{label: "net"}]}), table("dwh", "sale", {fields: [{label: "net"}]})], [flow("crm::orders", "dwh::sale")]));
  const sale = model.objects.get("dwh::sale");
  const found = query => sourceChoices(model, sale, sale.fields[0], query).map(({table: at, field}) => `${at.name}.${field.label}`);
  assert.deepEqual(found(""), ["orders.net"]);
  assert.deepEqual(found("net"), ["orders.net", "archive.net"]);
  assert.deepEqual(found("orders note"), ["orders.note"]);
  assert.deepEqual(found("sale"), []);
});

test("places in code and long formulas are said as short as they can be", () => {
  assert.deepEqual(["etl/load.py:12-14", "load.py:12", "model.bim#/tables/0", "", null].map(codeWords), ["load.py, lines 12 to 14", "load.py, line 12", "model.bim", "", ""]);
  assert.equal(linesOf("SUM(a)"), 1);
  assert.equal(linesOf("x".repeat(PATH.chars + 1)), 2);
  assert.equal(linesOf(`${"x".repeat(20)} ${"y".repeat(20)}`), 2);
  assert.equal(linesOf("x".repeat(500)), 3);
});
