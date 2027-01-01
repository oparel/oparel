// What waits for a person on one table, one question at a time. Enter confirms, N turns down,
// E edits, the right arrow skips and Esc leads back, so a hand never has to leave the keyboard.

import {editable, el} from "./dom.js";
import {shortType} from "./map.js";
import {askAgain, authorOf, columnName, listed, number, openQuestions, pairsOf, pathParts, reviewQueue, textOf} from "./model.js";
import {flowEvidence, loadFlow} from "./jobs.js";
import {redraw} from "./motion.js";

const rowOf = ({column, flow}) => (flow ? `flow ${flow.id}` : column ? `column ${column.label}` : "lead");
const keyOf = question => [question.kind, question.column?.label, question.join?.id, question.flow?.id].filter(Boolean).join(" ");

export class Review {
  /** `page` is the page of the table: it knows how to save and what went wrong. */
  constructor(page, onLeave, onNext) {
    this.page = page;
    Object.assign(this, {onLeave, onNext});
    /** The order of the tables as it was when this one was opened; a table that is done leaves the list. */
    this.round = reviewQueue(page.model).map(object => object.id);
    this.skipped = new Set();
    this.key = null;
    this.asked = null;
    this.seen = 0;
  }

  /**
   * The question stays while its answer is being typed or saved and after it was refused, even when
   * someone else has answered it in the meantime. Otherwise their text and one's own would be gone.
   */
  kept() {
    const {page, asked} = this;
    if (!asked || !(page.busy || page.problems.has(asked.row) || page.root.querySelector(".is-editing"))) return null;
    return askAgain(page.model, page.object, asked.question);
  }

  draw() {
    const {page} = this;
    const open = openQuestions(page.model, page.object);
    const kept = this.kept();
    const left = [kept, ...open.filter(question => !this.skipped.has(keyOf(question)) && !(kept && keyOf(question) === this.key))].filter(Boolean);
    const key = left.length ? keyOf(left[0]) : "";
    const same = key === this.key;
    if (this.key && !same) this.seen += 1;
    if (!same) page.problems.clear();
    // What was typed for this question on the page of the table is not typed twice.
    const [back] = left[0]?.kind === "text" ? page.takeBack(row => row === rowOf(left[0])) : [];
    this.key = key;
    this.asked = null;
    const sheet = left.length ? this.question(left[0], left.length) : this.end(open.length);
    if (same) redraw(page.root, sheet);
    else { page.root.replaceChildren(sheet); page.root.scrollTop = 0; }
    if (back) page.textIn(back.row).reopen(back.typed);
    if (back || !page.root.contains(document.activeElement)) this.focus();
  }

  /** The question itself holds the focus, so every key works without a click first. An open text comes before it. */
  focus() { [".is-editing", ".review-done button", ".review"].map(name => this.page.root.querySelector(name)).find(Boolean)?.focus({preventScroll: true}); }

  skip() {
    if (this.page.busy) return;
    this.skipped.add(this.key);
    this.asked = null;
    this.draw();
  }

  question(question, left) {
    const {page} = this;
    const {kind} = question;
    const {row, body, yes, no = null} = this[kind](question);
    this.asked = {question, row};
    const text = kind === "text" ? body.find(node => node?.classList.contains("says")) : null;
    const button = (name, look, run) => el("button", {class: `review-answer ${look}`, type: "button", onclick: run}, name);
    const key = (name, does) => el("span", {}, el("kbd", {text: name}), ` ${does}`);
    const keys = {Enter: yes, ArrowRight: () => this.skip(), Escape: this.onLeave, ...(no ? {n: no} : {}), ...(text ? {e: () => text.click()} : {})};
    return el("div", {class: "review", tabindex: -1, role: "group", "aria-label": `Question ${this.seen + 1} of ${this.seen + left}`, onkeydown: event => {
      // A focused button answers for itself, and a text that is being edited keeps its keys.
      if (event.metaKey || event.ctrlKey || event.altKey || ["Tab", "Shift"].includes(event.key)) return;
      const typing = event.currentTarget.querySelector(".is-editing");
      if (typing) { event.preventDefault(); event.stopPropagation(); typing.focus(); return; }
      const run = keys[event.key.length === 1 ? event.key.toLowerCase() : event.key];
      if (!run || (event.key === "Enter" && event.target !== event.currentTarget)) return;
      event.preventDefault();
      event.stopPropagation();
      if (!event.repeat) run();
    }},
    el("p", {class: "review-step", role: "status", text: `${page.object.name} · ${number(this.seen + 1)} of ${number(this.seen + left)}`}),
    el("div", {class: "review-card", "data-row": row}, body, page.note(row), el("div", {class: "review-answers"},
      button("Confirm", "is-yes", yes), text ? button("Edit", "is-more", () => text.click()) : null, no ? button(kind === "grain" ? "Dismiss" : "Remove", "is-more", no) : null,
      button("Skip", "", () => this.skip()))),
    el("p", {class: "review-keys", "aria-hidden": "true"}, key("Enter", "confirm"), text ? key("E", "edit") : null, no ? key("N", kind === "grain" ? "dismiss" : "remove") : null, key("→", "skip"), key("Esc", "back")));
  }

  text({column}) {
    const {page} = this;
    const {object} = page;
    const annotation = (column || object).annotation;
    const row = rowOf({column});
    const label = column?.label || "";
    const says = editable(textOf(annotation).text, {placeholder: "No description", onSave: value => page.describe(row, label, value), onCancel: () => { this.asked = null; page.problems.delete(row); this.draw(); this.focus(); }});
    return {row, yes: () => page.confirm(row, label), body: [
      el("p", {class: "eyebrow review-kind"}, el("span", {text: column ? "Column" : object.type === "view" ? "View" : "Table"}), column ? el("span", {text: shortType(column.data_type)}) : null),
      el("h2", {text: column ? columnName(column) : object.name}),
      says,
      el("p", {class: "review-from", text: authorOf(annotation)})]};
  }

  grain() {
    const {page} = this;
    const {fields, rows, distinct} = page.object.grainReview;
    const share = rows ? distinct / rows : 1;
    const names = listed(fields);
    return {row: "grain", yes: () => page.saveGrain(names, {typed: null}), no: () => page.saveGrain(null), body: [
      el("p", {class: "eyebrow", text: "Grain"}), el("h2", {text: `One row is one ${names}`}),
      page.bars([{name: names, share, best: true, text: distinct === rows ? "all different" : `${number(distinct)} of ${number(rows)}`}]),
      el("p", {class: "review-from", text: distinct === rows ? `Checked on all ${number(rows)} rows` : `${number(rows - distinct)} rows repeat an earlier one`})]};
  }

  join({column, join}) {
    const {page} = this;
    const evidence = el("div", {class: "details-evidence"});
    const target = page.model.objects.get(join.target);
    if (join.graph) void page.measured(join, evidence);
    return {row: rowOf({column}), yes: () => page.decide(column, join, "validated"), no: () => page.decide(column, join, "rejected"), body: [
      el("p", {class: "eyebrow", text: "Join"}), el("h2", {text: `${listed(join.from)} ${join.from.length > 1 ? "refer" : "refers"} to ${target.called}`}),
      join.graph ? null : el("p", {class: "review-from", text: `In ${pathParts(page.model, target).join(" / ")}`}),
      el("p", {class: "review-from", text: join.removed ? "Removed" : pairsOf(join)}), evidence, join.reason ? el("p", {class: "review-reason", text: join.reason}) : null]};
  }

  flow({flow}) {
    const {page} = this;
    const evidence = el("div", {class: "details-evidence"});
    const name = id => page.model.objects.get(id).called || page.model.objects.get(id).name;
    let detail = null;
    if (!flow.removed) void loadFlow(flow.id).then(answer => { detail = answer; evidence.replaceChildren(...flowEvidence(answer)); }, error => evidence.replaceChildren(el("p", {text: error.message})));
    return {row: rowOf({flow}), yes: () => page.decideFlow(flow, "validate", detail), no: () => page.decideFlow(flow, "reject", detail), body: [
      el("p", {class: "eyebrow", text: "Data flow"}), el("h2", {text: `${name(flow.source)} feeds ${name(flow.target)}`}), evidence]};
  }

  /** The table after this one, so that a round through all of them needs no way back to the map. */
  following() {
    const {model, id} = this.page;
    const open = new Set(reviewQueue(model).map(object => object.id));
    const at = this.round.indexOf(id);
    const next = [...this.round.slice(at + 1), ...this.round.slice(0, Math.max(0, at))].find(other => open.has(other));
    return next ? model.objects.get(next) : null;
  }

  end(open) {
    const next = this.following();
    return el("div", {class: "review", onkeydown: event => { if (event.key === "Escape") { event.preventDefault(); event.stopPropagation(); this.onLeave(); } }},
      el("div", {class: "review-done"}, el("h2", {text: open ? "That was the last one" : "All proposals reviewed"}),
        el("p", {text: open ? `${number(open)} skipped` : this.page.object.name}),
        el("div", {class: "review-answers"}, next ? el("button", {class: "review-answer is-yes", type: "button", onclick: () => this.onNext(next.id)}, `Next: ${next.called}`) : null,
          el("button", {class: `review-answer ${next ? "is-more" : "is-yes"}`, type: "button", onclick: this.onLeave}, "Back to the table"))));
  }
}
