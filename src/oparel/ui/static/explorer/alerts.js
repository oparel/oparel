// Alerts: only tables that need attention, each with its evidence and what it affects.

import {api, breakable, el, icon, svg} from "./dom.js";
import {checkGaps, coverageReason, describeFinding, isWatched, mixChanges, number, pathParts, plural, shortDate} from "./model.js";

const COVERAGE_KEY = "coverage";

export class AlertsView {
  constructor(root, {onSelect, onFlow, onTerritory}) {
    this.root = root;
    this.list = root.querySelector("#alert-list");
    this.detail = root.querySelector("#alert-detail");
    Object.assign(this, {onSelect, onFlow, onTerritory});
    this.selected = null;
    this.series = null;
    new ResizeObserver(() => { if (this.chart) this.chart(); }).observe(this.detail);
  }

  setModel(model) {
    this.model = model;
    this.series = null;
    this.loading = null;
    this.unread = false;
    const weight = object => ({high: 2, medium: 1}[object.findings[0]?.severity] || 0);
    this.reach = model.impact;
    this.alerts = [...model.alerts].sort((a, b) => weight(b) - weight(a)
      || this.reach.get(b.id).size - this.reach.get(a.id).size || a.label.localeCompare(b.label));
  }

  async show(id = null) {
    const {model} = this;
    if (!model.monitoring) return;
    this.selected = id === COVERAGE_KEY || model.objects.get(id)?.alert ? id : this.alerts[0]?.id || COVERAGE_KEY;
    this.renderList();
    // The daily numbers are read once. The page waits a moment for them, so nothing jumps when they arrive.
    this.loading ||= this.read(model);
    if (!this.series) await Promise.race([this.loading, new Promise(done => { setTimeout(done, 400); })]);
    if (this.model === model) this.renderDetail();
  }

  async read(model) {
    let series = null;
    try {
      const pulse = await api("/api/anomaly/pulse?days=90");
      series = new Map(pulse.objects.map(item => [item.id, item]));
    } catch { /* said where the line would be */ }
    if (this.model !== model) return;
    this.series = series || new Map();
    this.unread = !series;
    this.renderChart();
  }

  /** On a narrow screen the details sit below the list, so a tap brings them into view. */
  pick(id) {
    this.onSelect(id);
    if (this.detail.offsetTop < this.list.offsetHeight) return;
    const behavior = matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
    setTimeout(() => this.detail.scrollIntoView({behavior, block: "start"}), 40);
  }

  renderList() {
    const {coverage, observed_at: seen} = this.model.monitoring;
    const count = this.alerts.length;
    const gaps = checkGaps(this.model.monitoring);
    const when = seen ? new Date(seen).toLocaleString("en-US", {month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hour12: false}) : "";
    const item = (id, ...children) => el("button", {class: `alert-item${this.selected === id ? " is-active" : ""}`, type: "button",
      "aria-current": this.selected === id ? "true" : null, onclick: () => this.pick(id)}, children);
    this.list.replaceChildren(
      el("header", {}, el("h1", {text: count ? `${plural(count, "table needs", "tables need")} attention` : !gaps.length ? "Nothing needs attention" : seen ? "Nothing found in the last check" : "Not checked yet"}),
        el("p", {text: when ? `Last checked ${when}` : ""}),
        gaps.length ? el("p", {class: "alert-gap", role: "status"}, gaps.join(" "), " ", el("code", {text: "oparel observe run"}), " checks again.") : null),
      el("nav", {"aria-label": "Tables that need attention"}, this.alerts.map(object => {
        const words = describeFinding(object.findings[0] || {});
        const reach = this.reach.get(object.id).size;
        return item(object.id, el("i", {class: "dot"}), el("span", {class: "alert-text"},
          el("strong", {text: object.name}), el("span", {text: words.title}),
          el("small", {text: [object.territory, reach ? `affects ${this.model.partial ? "at least " : ""}${plural(reach, "table")}` : ""].filter(Boolean).join(" · ")})));
      })),
      el("nav", {class: "alert-coverage", "aria-label": "Monitoring"},
        item(COVERAGE_KEY, el("span", {class: "alert-text"}, el("strong", {text: `${number(coverage.observed)} of ${number(coverage.total)} tables monitored`}),
          el("span", {text: "See what is left out and why"})), icon("chevron", 14))));
  }

  renderDetail() {
    this.chart = null;
    if (this.selected === COVERAGE_KEY) { this.renderCoverage(); return; }
    const object = this.model.objects.get(this.selected);
    if (!object) return;
    const findings = object.findings.length ? object.findings : [{}];
    const place = [...pathParts(this.model, object), object.engine].filter(Boolean).join(" / ");
    const first = describeFinding(findings[0]);
    this.chartHost = el("div", {class: "chart"});
    this.chartPart = el("section", {hidden: true}, el("h3", {text: "New rows per day"}), this.chartHost);
    this.detail.replaceChildren(el("div", {class: "alert-body"},
      el("header", {}, el("p", {class: "path"}, breakable(object.name), el("span", {text: place})),
        el("h2", {text: first.title}), el("p", {class: "lead", text: first.detail}),
        object.anomaly?.stale ? el("p", {class: "lead", text: "The structure of this database has changed since this check, so the finding may be out of date."}) : null,
        el("button", {class: "solid-button", type: "button", onclick: () => this.onFlow(object.id)}, "Open table", icon("right", 14))),
      ...findings.map((finding, at) => this.evidence(finding, at)),
      this.chartPart,
      this.impact(object)));
    this.detail.scrollTop = 0;
    if (this.series) this.renderChart();
  }

  /** Only a line that says something is drawn; before the first rows there was nothing to count. */
  renderChart() {
    if (!this.chartPart?.isConnected) return;
    if (this.unread) {
      this.chartPart.hidden = false;
      this.chartHost.replaceChildren(el("p", {class: "quiet", text: "The daily numbers could not be read."}));
      return;
    }
    const series = this.series.get(this.selected);
    const all = (series?.points || []).filter(point => Number.isFinite(point[1]));
    const points = all.slice(Math.max(0, all.findIndex(point => point[1] > 0) - 1));
    this.chartPart.hidden = points.length < 3 || points.every(point => point[1] === 0);
    if (this.chartPart.hidden) return;
    this.chart = () => drawSeries(this.chartHost, points, series.expected_range);
    this.chart();
  }

  evidence(finding, at) {
    const extra = at ? el("p", {class: "lead"}, `${describeFinding(finding).title}. ${describeFinding(finding).detail}`) : null;
    if (finding.distribution_comparison) {
      const rows = mixChanges(finding.distribution_comparison).slice(0, 6);
      const top = Math.max(0.01, ...rows.flatMap(row => [row.before, row.after]));
      const bar = (value, kind) => {
        const node = el("i", {class: `bar is-${kind}`});
        node.style.width = `${Math.max(0.5, value / top * 100)}%`;
        return node;
      };
      return el("section", {}, extra, el("h3", {}, `Values in ${finding.field || "this column"}`,
        el("span", {class: "legend"}, el("i", {class: "bar is-before"}), "Usual", el("i", {class: "bar is-after"}), "Now")),
      el("div", {class: "mix"}, rows.map(row => el("div", {class: "mix-row"}, el("span", {text: row.label}),
        el("div", {class: "mix-bars"}, bar(row.before, "before"), bar(row.after, "after")),
        el("span", {class: "mix-values"}, `${Math.round(row.before * 100)}% `, icon("right", 11), el("strong", {text: ` ${Math.round(row.after * 100)}%`}))))));
    }
    const {details} = finding;
    if (finding.category === "conservation" && Number.isFinite(details?.upstream_sum)) {
      const top = Math.max(details.upstream_sum, details.downstream_sum);
      const row = (name, value, kind) => {
        const node = el("i", {class: `bar is-${kind}`});
        node.style.width = `${value / top * 100}%`;
        return el("div", {class: "mix-row"}, el("span", {text: name}), el("div", {class: "mix-bars"}, node), el("span", {class: "mix-values"}, el("strong", {text: number(value)})));
      };
      const orphan = (details.orphan_checks || []).find(item => item.orphan_rows > 0);
      return el("section", {}, extra, el("h3", {text: "Total on both sides"}), el("div", {class: "mix"},
        row(`${details.upstream_label}`.split(".").pop(), details.upstream_sum, "before"),
        row("This table", details.downstream_sum, "after")),
      orphan ? el("p", {class: "quiet", text: `Possible cause: ${number(orphan.orphan_rows)} of ${number(orphan.total_rows)} source rows have no match for ${orphan.fact_key_field} in ${orphan.dim_object.split(".").pop()}.`}) : null);
    }
    return extra ? el("section", {}, extra) : null;
  }

  impact(object) {
    const reach = [...this.reach.get(object.id)].map(id => this.model.objects.get(id));
    if (!reach.length) return el("section", {}, el("h3", {text: "What it affects"}), el("p", {class: "quiet", text: this.model.partial ? "None of the loaded data flows reads from this table." : "No table is known to read from this one."}));
    return el("section", {}, el("h3", {text: "What it affects"}), el("div", {class: "rows"}, reach.slice(0, 8).map(item =>
      el("button", {class: "row", type: "button", disabled: item.external, onclick: () => this.onFlow(item.id)},
        el("i", {class: "dot is-ring"}), el("strong", {text: item.name}), el("span", {text: item.external ? "Outside this graph" : item.territory}), icon("chevron", 14)))),
    reach.length > 8 ? el("p", {class: "quiet", text: `and ${reach.length - 8} more`}) : null);
  }

  renderCoverage() {
    const {coverage} = this.model.monitoring;
    const reasons = (title, counts) => {
      const rows = Object.entries(counts || {}).sort((a, b) => b[1] - a[1]);
      return rows.length ? el("section", {}, el("h3", {text: title}), el("div", {class: "rows"}, rows.map(([key, count]) =>
        el("div", {class: "row"}, el("strong", {text: coverageReason(key)}), el("span", {text: plural(count, "table")}))))) : null;
    };
    const systems = [...this.model.territories.values()].map(territory => {
      const seen = territory.tables.filter(id => isWatched(this.model.objects.get(id))).length;
      return {id: territory.id, name: territory.name, seen, total: territory.tables.length};
    }).sort((a, b) => b.seen / b.total - a.seen / a.total || b.total - a.total);
    this.detail.replaceChildren(el("div", {class: "alert-body"},
      el("header", {}, el("h2", {text: `${number(coverage.observed)} of ${number(coverage.total)} tables are monitored`}),
        el("p", {class: "lead", text: coverage.degraded ? `${number(coverage.degraded)} more are watched with limits. An unmonitored table may be fine, Oparel just can’t tell.` : "An unmonitored table may be fine, Oparel just can’t tell."})),
      reasons("Why tables are left out", coverage.blind_reasons),
      reasons("Watched with limits", coverage.degraded_reasons),
      el("section", {}, el("h3", {text: "Monitored, by system"}), el("div", {class: "mix"}, systems.map(item => {
        const node = el("i", {class: "bar is-after"});
        node.style.width = `${item.seen / item.total * 100}%`;
        return el("div", {class: "mix-row"}, el("span", {text: item.name}), el("div", {class: "mix-bars is-track"}, node),
          el("span", {class: "mix-values", text: `${item.seen} of ${item.total}`}));
      })))));
    this.detail.scrollTop = 0;
  }
}

/** One line and a crosshair. The last day carries the alert colour, and next to it stands what is usual for such a day. */
function drawSeries(host, points, expected) {
  const width = Math.max(280, host.clientWidth);
  const height = 220;
  const high = niceTop(Math.max(...points.map(point => point[1]), expected?.[1] || 0));
  const usual = expected && expected[1] > 0;
  const pad = {left: 14 + 8 * Math.max(...[high / 2, high].map(value => number(value).length)), right: usual ? 28 : 12, top: 10, bottom: 26};
  const x = at => pad.left + at / (points.length - 1) * (width - pad.left - pad.right);
  const y = value => height - pad.bottom - Math.max(0, value) / high * (height - pad.top - pad.bottom);
  const root = svg("svg", {width, height, viewBox: `0 0 ${width} ${height}`, role: "img",
    "aria-label": `New rows per day from ${shortDate(points[0][0])} to ${shortDate(points[points.length - 1][0])}`});
  for (const value of [0, high / 2, high]) {
    root.append(svg("line", {class: "grid", x1: pad.left, x2: width - pad.right, y1: y(value), y2: y(value)}),
      label(number(value), pad.left - 10, y(value) + 4, "end"));
  }
  // Weekends and month ends have a level of their own, so the range is drawn for this one day only.
  if (usual) {
    root.append(svg("rect", {class: "band", x: width - 16, width: 8, y: y(expected[1]) - 2,
      height: Math.max(8, y(Math.max(0, expected[0])) - y(expected[1]) + 4), rx: 4}));
  }
  root.append(svg("polyline", {class: "series", points: points.map((point, at) => `${x(at).toFixed(1)},${y(point[1]).toFixed(1)}`).join(" ")}));
  const last = points.length - 1;
  root.append(svg("circle", {class: "now", cx: x(last), cy: y(points[last][1]), r: 4.5}));
  for (const at of [0, Math.round(last / 2), last]) root.append(label(shortDate(points[at][0]), x(at), height - 6, at === 0 ? "start" : at === last ? "end" : "middle"));
  const cross = svg("g", {class: "cross", visibility: "hidden"}, svg("line", {y1: pad.top, y2: height - pad.bottom}), svg("circle", {r: 4}));
  root.append(cross);
  const tip = el("div", {class: "tip chart-tip", hidden: true});
  root.addEventListener("pointermove", event => {
    const box = root.getBoundingClientRect();
    const at = Math.max(0, Math.min(last, Math.round((event.clientX - box.left - pad.left) / (width - pad.left - pad.right) * last)));
    cross.setAttribute("visibility", "visible");
    cross.firstChild.setAttribute("x1", x(at)); cross.firstChild.setAttribute("x2", x(at));
    cross.lastChild.setAttribute("cx", x(at)); cross.lastChild.setAttribute("cy", y(points[at][1]));
    tip.hidden = false;
    tip.replaceChildren(el("strong", {text: plural(points[at][1], "row")}), el("span", {text: shortDate(points[at][0])}));
    tip.style.transform = `translate(${Math.round(Math.min(width - tip.offsetWidth, Math.max(0, x(at) + 12)))}px, ${Math.round(Math.max(0, y(points[at][1]) - 50))}px)`;
  });
  root.addEventListener("pointerleave", () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); });
  host.replaceChildren(root, tip, usual ? el("p", {class: "quiet", text: `The grey mark is what is usual for a day like ${shortDate(points[last][0])}.`}) : "");
}

function label(text, x, y, anchor) {
  const node = svg("text", {x, y, "text-anchor": anchor});
  node.textContent = text;
  return node;
}

function niceTop(value) {
  if (value <= 2) return 2;
  const step = 10 ** Math.floor(Math.log10(value));
  return [1, 1.5, 2, 3, 4, 5, 6, 8, 10].map(item => item * step).find(item => item >= value);
}
