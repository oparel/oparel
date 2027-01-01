// What speaks for a data flow: the job behind it and the lines of its code, with an answer to both.

import {api, breakable, el} from "./dom.js";
import {listed, outsideName} from "./model.js";

export const loadFlow = id => api(`/api/lineage/edge?id=${encodeURIComponent(id)}`);

/** "etl.py, lines 198 to 280"; the title has the whole path. */
function codePlace({evidence, source_reference: source}) {
  const found = evidence.find(item => item.line_start) || evidence[0];
  const path = found?.reference || source;
  if (!path) return null;
  const {line_start: from, line_end: to} = found || {};
  const lines = !from ? "" : from === to || !to ? `, line ${from}` : `, lines ${from} to ${to}`;
  return el("p", {class: "job-place", title: path}, breakable(`${path.split("#")[0].split("/").at(-1)}${lines}`));
}

function codeLines({excerpt}) {
  if (!excerpt) return null;
  const margin = Math.min(...excerpt.lines.filter(line => line.text.trim()).map(line => line.text.search(/\S/)));
  return el("pre", {class: "job-code", tabindex: 0}, excerpt.lines.map(line => el("span", {class: line.evidence ? "is-evidence" : null, text: `${line.text.slice(Number.isFinite(margin) ? margin : 0)}\n`})));
}

function jobEvidence(process, heading, code = true) {
  const reasons = [...new Set(process.evidence.map(item => item.reason).filter(Boolean))].slice(0, 2);
  return el("section", {class: "job-evidence"}, el("strong", {}, breakable(heading)),
    process.failure ? el("p", {text: process.failure.message}) : null, reasons.map(text => el("p", {text})), code ? [codeLines(process), codePlace(process)] : null);
}

/** One block per job. An answer often counts for more than one line, because a job reads several tables at once. */
export function flowEvidence(detail, {named = false} = {}) {
  // What a person said about the columns is in the list of the columns already.
  const processes = detail.processes.filter(process => !(named && process.by_hand));
  return [...processes.map(process => jobEvidence(process, process.label)), detail.also.length ? el("p", {class: "job-also", text: `Found in the same step: ${listed(detail.also.map(pair => pair.map(label => outsideName(label).name).join(" to ")))}. One answer counts for all of them.`}) : null].filter(Boolean);
}

/** What one job takes from each table it reads for this one. The same lines of code are shown once, under the last of them. */
export async function jobSources(id, flows) {
  const details = await Promise.all(flows.map(flow => loadFlow(flow.id)));
  const found = details.map(({source, processes}) => ({source, process: processes.find(process => process.id === id) || processes[0]}));
  const place = ({process}) => codePlace(process)?.textContent;
  return found.map((item, at) => jobEvidence(item.process, `From ${item.source.label}`, !found[at + 1] || place(found[at + 1]) !== place(item)));
}

/** The same answer for every step behind the flow; resolves to the flows as they are afterwards. */
export async function decideFlow(detail, decision) {
  const done = decision === "validate" ? "validated" : "rejected";
  const items = detail.processes.flatMap(process => process.items);
  for (const item of items) {
    if (item.state === done) continue;
    const answer = await api("/api/lineage/decision", {lineage: item.lineage, item_id: item.id, decision, revision: item.revision,
      reason: decision === "validate" ? "Confirmed in the browser" : "Removed in the browser"});
    for (const other of items.filter(({lineage}) => lineage === item.lineage)) {
      other.revision = answer.revision;
      if (other.id === item.id) other.state = done;
    }
  }
  return api("/api/lineage/flows");
}
