// Small helpers for building elements. Every text goes through textContent: names and
// annotations come from scanned systems and must never be parsed as markup.

const SVG_NS = "http://www.w3.org/2000/svg";
const TOKEN = document.querySelector('meta[name="oparel-token"]').content;

export const $ = selector => document.querySelector(selector);

export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : String(value));
  }
  node.append(...children.flat().filter(child => child !== null && child !== undefined && child !== false));
  return node;
}

export function svg(tag, attrs = {}, ...children) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value !== null && value !== undefined) node.setAttribute(key, String(value));
  }
  node.append(...children.flat().filter(Boolean));
  return node;
}

/** A name that may break after separators and case changes, but never inside a word. */
export function breakable(text) {
  const span = el("span");
  String(text).split(/(?<=[_.\-/])|(?<=[a-z0-9])(?=[A-Z])/).forEach((part, index) => {
    if (index) span.append(document.createElement("wbr"));
    span.append(part);
  });
  return span;
}

export async function api(path, body = null) {
  const headers = {"X-Oparel-Token": TOKEN};
  if (body) headers["Content-Type"] = "application/json";
  const response = await fetch(path, body ? {method: "POST", headers, body: JSON.stringify(body)} : {headers});
  const data = await response.json();
  if (!response.ok) throw Object.assign(new Error(data?.error?.message || `Request failed (${response.status}).`), {code: data?.error?.code || ""});
  return data;
}

const PATHS = {
  search: ["M7 12.2A5.2 5.2 0 1 0 7 1.8a5.2 5.2 0 0 0 0 10.4Z", "m14.2 14.2-3.5-3.5"],
  more: ["M3 8h.01", "M8 8h.01", "M13 8h.01"],
  plus: ["M8 3v10", "M3 8h10"],
  minus: ["M3 8h10"],
  fit: ["M2.5 6V2.5H6", "M10 2.5h3.5V6", "M13.5 10v3.5H10", "M6 13.5H2.5V10"],
  right: ["M3 8h10", "m9 4 4 4-4 4"],
  close: ["m4 4 8 8", "m12 4-8 8"],
  chevron: ["m6 4 4 4-4 4"],
  copy: ["M5.5 5.5h8v8h-8z", "M10.5 5.5v-3h-8v8h3"],
  check: ["m3 8.5 3.2 3.2L13 5"],
};

/** Icons are drawn, not typed: symbol fonts are missing on many Linux machines. */
export function icon(name, size = 16) {
  return svg("svg", {class: "icon", width: size, height: size, viewBox: "0 0 16 16", "aria-hidden": "true"},
    PATHS[name].map(d => svg("path", {d, ...(name === "more" ? {"stroke-width": 2.4} : {})})));
}

/** Puts a text on the clipboard and says so in its own place. */
export function copyButton(name, value) {
  const button = el("button", {class: "text-button", type: "button", title: value, onclick: async () => {
    try { await navigator.clipboard.writeText(value); button.replaceChildren(icon("check", 14), "Copied"); } catch { button.replaceChildren("Copy failed"); }
    setTimeout(() => button.replaceChildren(icon("copy", 14), name), 1500);
  }}, icon("copy", 14), name);
  return button;
}

/** One quiet mark of a legend with its words. */
export const mark = (kind, text) => el("span", {}, el("i", {class: `mark is-${kind}`}), text);

/**
 * A text that is its own editor: the same words in the same place, no form around them.
 * Enter keeps what was typed and Esc puts the old words back. A changed text stays open when the
 * pointer goes elsewhere, so nothing typed is ever lost or saved by accident.
 */
export function editable(value, {draft = false, onSave = null, onCancel = null, placeholder = ""} = {}) {
  const node = el("p", {class: `says${draft ? " is-draft" : ""}${value ? "" : " is-empty"}`, text: value || placeholder});
  if (!onSave) return node;
  node.words = value;
  const rest = () => { node.tabIndex = 0; node.setAttribute("role", "button"); node.setAttribute("aria-label", `${value || placeholder} Edit this text`); };
  rest();
  const start = (typed = null) => {
    if (node.isContentEditable) return;
    node.contentEditable = "plaintext-only";
    node.setAttribute("role", "textbox");
    node.setAttribute("aria-label", "Description");
    node.classList.add("is-editing");
    if (typed === null && !value) { node.textContent = ""; node.focus(); } else if (typed === null) { node.focus(); getSelection().selectAllChildren(node); } else node.textContent = typed;
    const hint = el("p", {class: "says-hint"}, el("span", {}, el("kbd", {text: "Enter"}), " saves and confirms"), el("span", {}, el("kbd", {text: "Esc"}), " cancels"));
    node.after(hint);
    const end = keep => {
      if (!node.isContentEditable) return;
      const text = node.textContent.trim().replace(/\s+/g, " ");
      node.onblur = null;
      node.contentEditable = "false";
      node.classList.remove("is-editing");
      hint.remove();
      getSelection().removeAllRanges();
      rest();
      if (keep && text) { node.textContent = text; onSave(text); } else node.textContent = value || placeholder;
    };
    node.onblur = () => { if (node.textContent.trim() === value) end(false); };
    node.finish = end;
  };
  node.reopen = start;
  node.addEventListener("click", () => start());
  node.addEventListener("keydown", event => {
    if (!node.isContentEditable) { if (event.key === "Enter") { event.preventDefault(); start(); } return; }
    event.stopPropagation();
    if (event.isComposing) return;
    if (event.key === "Enter") { event.preventDefault(); node.finish(true); }
    if (event.key === "Escape") { event.preventDefault(); node.finish(false); if (onCancel) onCancel(); else node.focus(); }
  });
  return node;
}
