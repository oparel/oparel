// The browser's view of a bootstrap payload: objects, territories, flows, joins and findings.
// Pure functions only. Nothing here touches the DOM, so the Node tests can import it directly.

const ENGINES = {
  postgres: "PostgreSQL", clickhouse: "ClickHouse", sqlite: "SQLite", duckdb: "DuckDB",
  powerbi: "Power BI", spark_iceberg: "Spark Iceberg", spark: "Spark", files: "Files",
  mssql: "SQL Server", sqlserver: "SQL Server", mysql: "MySQL", snowflake: "Snowflake",
  bigquery: "BigQuery", databricks: "Databricks", dbt: "dbt", oracle: "Oracle",
};
const GENERIC_SCHEMAS = new Set(["main", "model", "public", "dbo", "default", "files", ""]);
const JOIN_TYPES = new Set(["foreign_key", "relationship_candidate"]);

/** Graphs up to this size open as one readable flow instead of a landscape of cards. */
export const DIRECT_LIMIT = 24;

export const engineName = key => (key ? ENGINES[key] || key : "");

/** A measure is listed among the columns of its table; its type says so, its name need not. */
export const columnName = field => (field.data_type === "measure" ? field.label.replace(/^\[measure\]\s*/i, "") : field.label);

export function buildModel(payload) {
  const graphs = new Map((payload.graphs || []).map(item => [item.name, item]));
  const prefix = commonPrefix([...graphs.keys()]);
  const objects = new Map();
  const single = !(payload.scope && payload.scope.workspace);
  // A session that groups tables into families sends one object in the place of its members.
  const physical = (payload.objects || []).filter(item => ["table", "view", "object_family"].includes(item.type));
  const systems = new Map((payload.workspaces || []).filter(item => item.name === payload.scope?.workspace)
    .flatMap(item => (item.systems || []).flatMap(system => (system.graphs || []).map(name => [name, system.name]))));
  const bySchema = single && physical.length > DIRECT_LIMIT;
  for (const item of physical) {
    const graph = graphs.get(item.graph) || {};
    const family = item.type === "object_family";
    const territory = single
      ? (bySchema ? (family ? "Grouped tables" : item.namespace || "default") : payload.title || item.graph)
      : item.system || systems.get(item.graph) || item.graph;
    objects.set(item.id, {
      id: item.id, name: item.name || item.label, label: item.label, type: item.type,
      graph: item.graph, namespace: family ? "" : item.namespace || "", territory,
      engine: engineName(graph.connector || payload.connector || graph.source_type),
      reference: item.reference, objectId: item.object_id,
      description: item.annotation?.description || item.technical_description || "", comment: item.technical_description || "",
      synonyms: item.annotation?.synonyms || [],
      reviewed: isConfirmed(item.annotation), annotation: item.annotation || null,
      role: item.annotation?.role || "", grain: cleanGrain(item.grain), grainReview: item.grain_review || null,
      primaryKey: item.primary_key || [], fields: item.fields || [], members: item.object_family?.member_count || 0,
      rows: item.anomaly?.observed_rows ?? item.signals?.observed_rows ?? null,
      anomaly: item.anomaly || null,
      findings: item.anomaly?.active_findings || [],
      alert: item.anomaly?.state === "anomalous",
      external: false,
    });
  }
  nameApart(objects);
  for (const node of payload.lineage_flows?.nodes || []) {
    if (objects.has(node.id)) continue;
    const outside = outsideName(node.label);
    objects.set(node.id, {
      id: node.id, name: outside.name, label: outside.label, type: "external", graph: null,
      namespace: outside.place, territory: null, engine: "", reference: node.reference, description: "",
      synonyms: [], role: "", grain: "", primaryKey: [], fields: [], rows: null, anomaly: null,
      findings: [], alert: false, external: true, reviewed: false,
    });
  }
  const {joins, joined, pointers} = readJoins(objects, payload.edges || []);
  const territories = new Map();
  for (const object of objects.values()) {
    if (object.external) continue;
    if (!territories.has(object.territory)) {
      territories.set(object.territory, {id: object.territory, name: object.territory, tables: []});
    }
    territories.get(object.territory).tables.push(object.id);
  }
  const alerts = [...objects.values()].filter(item => item.alert);
  const focus = readFocus(objects, payload.focus_selection);
  const model = {
    title: payload.title || payload.graph || "Oparel", workspace: payload.scope?.workspace || null,
    objects, ...readFlows(objects, payload.lineage_flows), joins, joined, pointers, edges: payload.edges || [], territories, alerts, focus, graphs, prefix, single,
    direct: physical.length <= DIRECT_LIMIT, count: physical.length,
    monitoring: payload.anomaly?.enabled ? {...payload.anomaly, coverage: payload.anomaly.coverage || countWatched(objects)} : null,
    editable: Boolean(payload.editable), hotReload: Boolean(payload.hot_reload),
    fingerprint: payload.state_fingerprint || null,
    grouped: Boolean(payload.object_families?.mode),
  };
  return Object.assign(model, readReach(model));
}

/** The tables of the saved focus a session was started with. The others stay as its surroundings while it is on. */
function readFocus(objects, selection) {
  const ids = new Set((selection?.object_ids || []).filter(id => objects.has(id)));
  if (!ids.size) return null;
  return {on: true, names: selection.focuses || [], ids, territories: new Set([...ids].map(id => objects.get(id).territory))};
}

/**
 * How much the map says about a table, from 0 to 2. `connections`: nothing, joins, part of a data
 * flow. `documentation`: nothing, described, confirmed by a person.
 */
export function shadeOf(model, object, lens) {
  if (lens === "documentation") return object.reviewed ? 2 : object.description ? 1 : 0;
  return model.up.has(object.id) || model.down.has(object.id) ? 2 : model.joined.has(object.id) ? 1 : 0;
}

/** How many tables have each shade; a table that needs attention counts as that and nothing else. */
export function countShades(model, lens) {
  const counts = [0, 0, 0];
  for (const object of model.objects.values()) if (!object.external && !object.alert) counts[shadeOf(model, object, lens)] += 1;
  return counts;
}

/** What `--object` and `--scope-object` of the command line call a table. */
export const commandReference = (model, object) => (model.workspace ? `${object.graph}:${object.objectId}` : object.objectId);

function readFlows(objects, source) {
  const flows = [];
  const up = new Map();
  const down = new Map();
  for (const edge of source?.edges || []) {
    if (edge.source === edge.target || !objects.has(edge.source) || !objects.has(edge.target)) continue;
    const flow = {id: edge.id, source: edge.source, target: edge.target, state: edge.state,
      indirect: Boolean(edge.indirect), processes: edge.processes || []};
    // A job that reads one table and writes another does not prove that rows move between them.
    flow.proven = flow.state === "validated" && !flow.indirect;
    flows.push(flow);
    push(down, edge.source, flow);
    push(up, edge.target, flow);
  }
  return {flows, up, down, partial: missingFlows(source), jobs: new Map((source?.processes || []).map(item => [item.id, item]))};
}

/** What an alert can reach, and for each table the alerts that reach it. */
function readReach(model) {
  const impact = new Map(model.alerts.map(object => [object.id, impactOf(model, object)]));
  const affected = new Map();
  for (const [id, reached] of impact) for (const other of reached) push(affected, other, model.objects.get(id));
  return {impact, affected};
}

/** Take over the flows as they are after an answer. */
export function applyFlows(model, source) {
  Object.assign(model, readFlows(model.objects, source));
  Object.assign(model, readReach(model));
}

/** Whether a table is part of any data flow; when some flows are not loaded, nobody can say no. */
export const inFlow = (model, id) => Boolean(model.partial || model.up.has(id) || model.down.has(id));

/** The jobs that write a table, by the name they are known under. */
export function jobsOf(model, id) {
  const jobs = [...new Map((model.up.get(id) || []).flatMap(flow => flow.processes).map(item => [item.process_id, item])).values()];
  // "by hand" stands for a statement of a person. It is no job as long as a real one is known.
  const real = jobs.filter(job => !job.by_hand);
  return real.length ? real : jobs;
}

/** `called` is the name of a table among all others of its graph: with its schema when two share the name. */
function nameApart(objects) {
  const first = new Map();
  for (const object of objects.values()) {
    const key = `${object.graph}\u0001${object.name.toLowerCase()}`;
    const twin = first.get(key);
    object.called = twin ? object.label : object.name;
    if (twin) twin.called = twin.label; else first.set(key, object);
  }
}

/** Joins over one column may be recorded with that column alone instead of a list. */
const joinColumns = ({metadata}, side) => metadata?.[`${side}_fields`] || [metadata?.[`${side}_field`]].filter(Boolean);

/** A check that records no coverage of its own still says of each table whether it looked at it. */
export function isWatched({anomaly}) {
  if (!anomaly) return false;
  return anomaly.coverage_status ? anomaly.coverage_status === "observed" : anomaly.state !== "blind";
}

function countWatched(objects) {
  const inside = [...objects.values()].filter(object => !object.external);
  return {observed: inside.filter(isWatched).length, total: inside.length};
}

/** The tables a finding can reach: along the data flows, and those the check itself recorded. */
function impactOf(model, object) {
  const recorded = object.findings.flatMap(finding => finding.downstream_affected_ids || []);
  return new Set([...traceFlow(model, object.id).downstream, ...recorded].filter(id => id !== object.id && model.objects.has(id)));
}

/**
 * The tables behind the answer of `/api/search`. A family and its members are never on the page
 * together, so a hit from the other view comes without a table and with the ids it has over there.
 */
export function matchHits(model, results) {
  return results.hits.map(hit => {
    const ids = [hit.id.replace(/^scope::/, ""), `${hit.source_graph || results.graph}::${hit.id}`];
    // Across graphs the label of a family starts with the name of its graph.
    const name = hit.label.startsWith(`${hit.source_graph}:`) ? hit.label.slice(hit.source_graph.length + 1) : hit.label;
    return {hit, ids, name, object: ids.map(id => model.objects.get(id)).find(Boolean) || null};
  }).filter(({hit, object}) => object || (hit.family ? !model.grouped : model.grouped && ["table", "view"].includes(hit.type)));
}

const isConfirmed = annotation => ["validated", "reviewed"].includes(annotation?.state);

/** Joins between tables, and by table every join its own columns make, also one to itself. */
function readJoins(objects, edges) {
  const joins = [];
  const joined = new Map();
  const pointers = new Map();
  for (const edge of edges) {
    if (!JOIN_TYPES.has(edge.type) || edge.metadata?.state === "rejected") continue;
    if (!objects.has(edge.source) || !objects.has(edge.target)) continue;
    const declared = edge.type === "foreign_key";
    const join = {id: edge.id, graph: edge.graph, source: edge.source, target: edge.target, declared,
      from: joinColumns(edge, "from"), to: joinColumns(edge, "to"), part: edge.metadata?.transformation || null, reason: edge.metadata?.reason || "",
      proposed: !declared && edge.metadata?.state !== "validated"};
    push(pointers, edge.source, join);
    if (edge.source === edge.target) continue;
    joins.push(join);
    push(joined, edge.source, join);
    push(joined, edge.target, join);
  }
  return {joins, joined, pointers};
}

/** Links from other tools name the database too. A session with a single one addresses its tables without it. */
export function tableAt(model, id) {
  const [graph, ...rest] = id.split("::");
  const other = model.single ? model.objects.get(rest.join("::")) : null;
  return model.objects.get(id) || (other?.graph === graph ? other : null);
}

/** Which column meets which, and which part of it, because that is what a person confirms. */
export function pairsOf({from, to, part}) {
  const [first, last] = part ? [part.start + 1, part.start + part.length] : [];
  const cut = !part ? "" : part.kind !== "fixed_segment" ? "A part of " : first === last ? `Character ${first} of ` : `Characters ${first} to ${last} of `;
  return from.map((name, at) => `${cut}${name} = ${to[at]}`).join(", ");
}

/** Take over one changed join, so that a page need not load the whole scope again. */
export function applyEdge(model, edge) {
  model.edges = [...model.edges.filter(item => item.id !== edge.id), edge];
  Object.assign(model, readJoins(model.objects, model.edges));
}

/** Take over what a save answered for a table (`column` empty) or one of its columns. */
export function applyAnnotation(object, column, annotation) {
  if (column) { column.annotation = annotation; return; }
  object.annotation = annotation;
  object.description = annotation?.description || object.comment;
  object.reviewed = isConfirmed(annotation);
}

export function applyGrain(object, answer) {
  object.grain = cleanGrain(answer.grain);
  object.grainReview = answer.grain_review;
}

/** Who wrote a text, in words. */
export function authorOf(annotation) {
  const by = annotation?.provenance;
  if (!annotation) return "";
  if (by?.source === "human") return "Written by hand";
  if (by?.source?.startsWith("sync:")) return `Taken over from ${by.source.slice(5)}`;
  return `Written by AI${by?.model ? `, ${by.model.split("/").at(-1)}` : ""}`;
}

/** "A, B and C" */
export const listed = names => (names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0] || "");

const readable = annotation => (annotation && annotation.state !== "rejected" ? annotation : null);

/** What a page says about a text: the words and whether a person confirmed them. */
export function textOf(annotation) {
  const known = readable(annotation);
  return {text: known?.description || "", draft: Boolean(known) && !isConfirmed(known)};
}

/**
 * The grain without the words every grain starts with, and whether a person confirmed it. A review of
 * its own decides; without one the grain was confirmed together with the whole annotation, or not at all.
 */
export function grainOf(object) {
  const text = object.grain.replace(/^(likely |plausibly )?one row (per|for each|represents) /i, "").replace(/\.$/, "");
  return {text, draft: Boolean(text) && !(object.grainReview ? object.grainReview.state === "validated" : object.reviewed)};
}

const WAYS = {casefold: "Ignoring upper and lower case", trim: "Ignoring spaces around it", collapse_whitespace: "Ignoring extra spaces", strip_punctuation: "Without punctuation",
  strip_numeric_prefix: "Without the leading number", strip_symbol_prefix: "Without the leading symbol", fixed_segment: "Comparing one part of it", unicode_nfkc: "With characters written alike"};
const MINOR = ["trim", "casefold", "collapse_whitespace"];

/** How two columns were compared, in words; spaces and case only count when nothing else was done. */
function wayOf(transforms) {
  if (!transforms.length) return "As stored";
  const major = transforms.filter(name => !MINOR.includes(name));
  const named = major.length ? major : transforms;
  return (named.length === 1 && WAYS[named[0]]) || "After cleaning both sides";
}

/**
 * How much of a join finds a match: plain equality, and the best other way if it finds more. Rows and
 * different values, all of them and a sample are counts of different things: each gets a title of its
 * own, and only lines under the same title are compared.
 */
export function coverageOf(evidence) {
  const groups = new Map();
  for (const {basis, complete, transforms, matched, evaluated} of evidence) {
    const title = `${basis === "population" ? "Rows" : "Different values"}${complete ? "" : " in a sample"} that find a match`;
    push(groups, title, {name: wayOf(transforms), plain: !transforms.length, matched, evaluated, share: matched / (evaluated || 1)});
  }
  return [...groups].map(([title, all]) => {
    const plain = all.find(line => line.plain);
    const other = all.filter(line => !line.plain).sort((a, b) => b.share - a.share)[0];
    const lines = [plain, other && !(plain?.share >= other.share) ? other : null].filter(Boolean);
    const best = Math.max(...lines.map(line => line.share));
    return {title, lines: lines.map(({plain: _plain, ...line}) => ({...line, best: line.share === best}))};
  });
}

/** Everything on a table's page that waits for a person, in the order the page shows it. */
export function openQuestions(model, object) {
  const list = [];
  if (textOf(object.annotation).draft) list.push({kind: "text", column: null});
  if (object.grainReview?.state === "proposed") list.push({kind: "grain"});
  for (const flow of model.up.get(object.id) || []) if (flow.state !== "validated" && !flow.indirect) list.push({kind: "flow", flow});
  const joins = (model.pointers.get(object.id) || []).filter(join => join.proposed);
  for (const column of object.fields) {
    if (textOf(column.annotation).draft) list.push({kind: "text", column});
    // A join over several columns is one question, asked at its first column.
    for (const join of joins) if (join.from[0] === column.label) list.push({kind: "join", column, join});
  }
  return list;
}

/** The tables with something to confirm, those that data flows through first; with a focus only its own. */
export function reviewQueue(model) {
  const asked = object => !object.external && !object.members && (!model.focus?.on || model.focus.ids.has(object.id));
  return [...model.objects.values()].filter(object => asked(object) && openQuestions(model, object).length)
    .sort((a, b) => Number(inFlow(model, b.id)) - Number(inFlow(model, a.id)) || a.territory.localeCompare(b.territory) || a.label.localeCompare(b.label));
}

/** The same question about what is loaded now, whether it still waits or not; `null` once its subject is gone. */
export function askAgain(model, object, {kind, column, join, flow}) {
  if (kind === "flow") return {kind, flow: model.flows.find(item => item.id === flow.id) || {...flow, removed: true}};
  const field = column ? object.fields.find(item => item.label === column.label) : null;
  if (field === undefined) return null;
  if (kind === "text") return {kind, column: field};
  if (kind === "grain") return object.grainReview?.fields ? {kind} : null;
  const now = (model.pointers.get(object.id) || []).find(item => item.id === join.id);
  return now || model.objects.has(join.target) ? {kind, column: field, join: now || {...join, removed: true}} : null;
}

/** "object:shop/sales/orders · etl" is how lineage names a table of another graph. */
export function outsideName(label) {
  const path = /^object:(.+?)(?: · .+)?$/.exec(label)?.[1].split("/");
  if (!path) return {name: label, place: "", label};
  return {name: path[path.length - 1], place: path.slice(0, -1).join(" / "), label: path.join(".")};
}

/** Set when even the full answer leaves flows out, so that a missing one is never read as absent. */
function missingFlows(source) {
  return source?.truncated ? {shown: source.edges.length, total: source.total_edges} : null;
}

function push(map, key, value) {
  if (map.has(key)) map.get(key).push(value);
  else map.set(key, [value]);
}

/** A grain that starts by saying it is not known is not one. */
function cleanGrain(grain) {
  return !grain || /^(un(known|verified|specified|confirmed|certain|clear)|not (known|supplied|specified|declared|confirmed|provided))\b/i.test(grain.trim()) ? "" : grain.trim();
}

function commonPrefix(names) {
  if (names.length < 2) return "";
  let prefix = names[0];
  for (const name of names) while (!name.startsWith(prefix)) prefix = prefix.slice(0, -1);
  return prefix.slice(0, prefix.lastIndexOf("-") + 1);
}

/** Where a table lives, in words a person would use: "sales" or, for a generic schema, its graph. */
export function placeOf(model, object) {
  if (!object.graph) return "";
  if (!GENERIC_SCHEMAS.has(object.namespace)) return object.namespace;
  const graph = object.graph.slice(model.prefix.length);
  return graph.startsWith(`${object.territory}-`) ? graph.slice(object.territory.length + 1) : graph;
}

/** The way to a table, with a level left out when it only repeats the one above. */
export function pathParts(model, object) {
  return object.external ? [object.namespace || "Outside this graph"]
    : [object.territory, placeOf(model, object)].filter((part, at, all) => part && all.indexOf(part) === at);
}

/** Longest-path rank over a set of nodes; back edges of a cycle are ignored, never followed. */
export function rankNodes(ids, edges) {
  const members = new Set(ids);
  const next = new Map(ids.map(id => [id, []]));
  for (const [source, target] of edges) {
    if (source !== target && members.has(source) && members.has(target)) next.get(source).push(target);
  }
  const mark = new Map();
  const order = [];
  for (const root of ids) {
    if (mark.has(root)) continue;
    const stack = [[root, 0]];
    mark.set(root, 1);
    while (stack.length) {
      const frame = stack[stack.length - 1];
      const child = next.get(frame[0])[frame[1]++];
      if (child === undefined) { mark.set(frame[0], 2); order.push(frame[0]); stack.pop(); }
      else if (!mark.has(child)) { mark.set(child, 1); stack.push([child, 0]); }
    }
  }
  order.reverse();
  const position = new Map(order.map((id, index) => [id, index]));
  const rank = new Map(ids.map(id => [id, 0]));
  for (const id of order) {
    for (const child of next.get(id)) {
      if (position.get(child) > position.get(id)) rank.set(child, Math.max(rank.get(child), rank.get(id) + 1));
    }
  }
  return rank;
}

/** Everything a table is built from and everything it feeds, as sets of ids and flows. */
export function traceFlow(model, id) {
  const walk = (index, end) => {
    const seen = new Set();
    const used = new Set();
    const queue = [id];
    while (queue.length) {
      for (const flow of index.get(queue.shift()) || []) {
        used.add(flow);
        const other = flow[end];
        if (other !== id && !seen.has(other)) { seen.add(other); queue.push(other); }
      }
    }
    return {ids: seen, flows: used};
  };
  const upstream = walk(model.up, "source");
  const downstream = walk(model.down, "target");
  return {upstream: upstream.ids, downstream: downstream.ids,
    flows: new Set([...upstream.flows, ...downstream.flows])};
}

// ---------- words ----------

export function number(value) {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return new Intl.NumberFormat("en-US", {maximumFractionDigits: Math.abs(value) < 10 ? 1 : 0}).format(value);
}

/** What a line between two tables can claim, in words. */
export const describeFlow = flow => (flow.indirect ? "read by the same job, not proven to end up here"
  : flow.state === "validated" ? "confirmed" : "not confirmed yet");

export const plural = (count, one, many = `${one}s`) => `${number(count)} ${count === 1 ? one : many}`;

export function duration(hours) {
  if (hours < 36) return plural(Math.round(hours), "hour");
  return plural(Math.round(hours / 24), "day");
}

const share = value => `${Math.round(value * 100)}%`;
const category = key => (key === "" ? "empty values" : key === "_other" ? "other values" : key);

/** Largest moves between two category mixes, biggest first. */
export function mixChanges(comparison) {
  const before = comparison?.baseline || {};
  const after = comparison?.current || {};
  return [...new Set([...Object.keys(before), ...Object.keys(after)])]
    .map(key => ({key, label: category(key), before: before[key] || 0, after: after[key] || 0}))
    .sort((a, b) => Math.abs(b.after - b.before) - Math.abs(a.after - a.before));
}

/** One finding as a headline and one supporting sentence, without rule names or enums. */
export function describeFinding(finding, model = null) {
  const summary = finding.summary || "";
  if (finding.distribution_comparison) {
    const top = mixChanges(finding.distribution_comparison).filter(item => item.key !== "_other");
    const moved = top.slice(0, 2).map(item =>
      `${item.label} went from ${share(item.before)} to ${share(item.after)}`);
    return {title: `Unusual mix of values in ${finding.field || "a column"}`,
      detail: moved.length ? `${moved.join(", ")}.` : summary};
  }
  const stale = /\(([\d.]+)h old vs (\w+) cadence/.exec(summary);
  if (stale) {
    return {title: `No new data for ${duration(Number(stale[1]))}`,
      detail: `This table normally updates ${stale[2]}.`};
  }
  if (finding.category === "conservation" && finding.details) {
    const {upstream_sum: from, downstream_sum: to, upstream_label: source, upstream_field: field, downstream_field: here} = finding.details;
    if (Number.isFinite(from) && Number.isFinite(to)) {
      const gap = to - from;
      const name = String(source || "its source").split(".").pop();
      return {title: gap < 0 ? "Values got lost on the way in" : "More values than the source holds",
        detail: `${here || "The total"} adds up to ${number(to)}, but ${field || "the total"} in ${name} adds up to ${number(from)}. `
          + `That is ${number(Math.abs(gap))} too ${gap < 0 ? "few" : "many"}.`};
    }
  }
  const volume = /: ([\d.,]+) rows on (\S+) vs median ([\d.,]+)/.exec(summary);
  if (volume) {
    const fewer = Number(volume[1].replace(/,/g, "")) < Number(volume[3].replace(/,/g, ""));
    return {title: fewer ? "Fewer new rows than usual" : "More new rows than usual",
      detail: `${plural(Number(volume[1].replace(/,/g, "")), "row")} on ${shortDate(volume[2])}, usually ${volume[3]}.`};
  }
  return {title: sentenceCase((finding.category || "Unusual data").replaceAll("_", " ")), detail: summary};
}

const sentenceCase = text => text.charAt(0).toUpperCase() + text.slice(1);

export function shortDate(text) {
  const date = new Date(`${String(text).slice(0, 10)}T00:00:00Z`);
  return Number.isNaN(date.getTime()) ? String(text)
    : date.toLocaleDateString("en-US", {month: "short", day: "numeric", timeZone: "UTC"});
}

/** What the last check cannot say: databases that changed since then or were never checked. */
export function checkGaps(monitoring) {
  const names = list => (list.length > 3 ? `${list.slice(0, 3).join(", ")} and ${list.length - 3} more` : list.join(", "));
  const changed = monitoring?.stale_graphs || [];
  const never = monitoring?.missing_graphs || [];
  return [
    changed.length ? `The structure of ${names(changed)} has changed since the last check, so these results may be out of date.` : "",
    never.length ? `${names(never)} ${never.length === 1 ? "has" : "have"} not been checked yet.` : "",
  ].filter(Boolean);
}

const COVERAGE = {
  capability_missing: "The connector can’t report row counts yet",
  monitoring_off: "Monitoring is switched off",
  permission_clamped_to_pulse: "Only row counts may be read",
  virtual_view_uncounted: "A view, so rows aren’t counted",
};
export const coverageReason = key => COVERAGE[key] || sentenceCase(String(key || "Unknown reason").replaceAll("_", " "));

// ---------- instant search ----------

/**
 * Columns another column may refer to, best first. Without a query only tables that the column is
 * named after are offered; a table found by its name alone is offered with its key, and with a
 * column that the last word of the query asks for.
 */
export function joinTargets(model, object, column, query = "", limit = 6) {
  const words = query.toLowerCase().split(/[\s./]+/).filter(Boolean);
  const last = words.at(-1);
  const own = column.label.toLowerCase();
  const plain = text => text.toLowerCase().replace(/[^a-z0-9]/g, "").replace(/s$/, "");
  const found = [];
  for (const table of model.objects.values()) {
    if (table.graph !== object.graph || table.external || table.members) continue;
    const name = table.name.toLowerCase();
    const place = `${table.namespace} ${name}`.toLowerCase();
    const named = plain(name).length > 2 && plain(own).startsWith(plain(name)) && plain(own) !== plain(name);
    const direct = words.length > 0 && words.every(word => place.includes(word));
    if (!words.length && (!named || table === object)) continue;
    // "customers cust" names the table first, so its last word means a column.
    const within = words.slice(0, -1).some(word => name.includes(word));
    const options = [];
    for (const field of table.fields) {
      if (table === object && field.label === column.label) continue;
      const label = field.label.toLowerCase();
      if (words.length && !direct && !words.every(word => place.includes(word) || label.includes(word))) continue;
      const key = table.primaryKey.length === 1 && table.primaryKey[0] === field.label ? 40 : 0;
      const alike = label === own ? 25 : ["id", "key", `${plain(name)}id`, `${plain(name)}key`].includes(plain(label)) ? 20 : 0;
      const meant = label === last || (within && label.includes(last));
      const wanted = within && label === last ? 60 : !direct && words.length ? 10 : 0;
      options.push({table, field, meant, score: key + alike + wanted + (named ? 30 : 0) + (words.includes(name) ? 40 : words.some(word => name.startsWith(word)) ? 15 : 0)});
    }
    options.sort((a, b) => b.score - a.score);
    found.push(...(direct || !words.length ? options.filter((option, at) => !at || option.meant) : options));
  }
  return found.sort((a, b) => b.score - a.score || a.table.name.localeCompare(b.table.name) || a.field.label.localeCompare(b.field.label)).slice(0, limit);
}

/** Names, columns and descriptions already in the page. Every word of the query must match. */
export function findLocal(model, query, limit = 8, wanted = () => true) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  const hits = [];
  for (const object of model.objects.values()) {
    if (object.external || !wanted(object)) continue;
    const name = object.name.toLowerCase();
    const label = `${object.territory} ${object.label}`.toLowerCase();
    let score = 0;
    let field = null;
    let column = null;
    for (const word of words) {
      let best = 0;
      if (name === word) best = 100;
      else if (name.startsWith(word)) best = 70;
      else if (name.includes(word)) best = 50;
      else if (label.includes(word)) best = 30;
      else {
        const match = object.fields.find(item => item.label.toLowerCase().includes(word));
        const job = match || word.length < 3 ? null : jobsOf(model, object.id).find(item => item.label.toLowerCase().includes(word));
        if (match) { best = 20; field = columnName(match); column = match.label; }
        else if (job) { best = 19; field = `loaded by ${job.label}`; }
        else if (object.synonyms.some(item => item.toLowerCase().includes(word))) best = 18;
        else if (object.description.toLowerCase().includes(word)) best = 10;
      }
      if (!best) { score = 0; break; }
      score += best;
    }
    if (score) hits.push({object, field, column, score: score - name.length / 100});
  }
  return hits.sort((a, b) => b.score - a.score || a.object.label.localeCompare(b.object.label)).slice(0, limit);
}
