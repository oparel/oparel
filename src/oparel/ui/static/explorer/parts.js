// What the two sides of a table have in common: the card in its lineage and its own page.

import {el, icon} from "./dom.js";
import {describeFinding, pathParts, plural} from "./model.js";

/** Where a table lives. The top bar says it too, so this line only shows where the bar has no room for it. */
export function pathOf(model, object, onTerritory) {
  return pathParts(model, object).flatMap((part, at) => [at ? " / " : null, at === 0 && !model.direct && object.territory
    ? el("button", {class: "text-link", type: "button", onclick: () => onTerritory(object.territory, object.id)}, part) : part]).filter(Boolean);
}

/** What is wrong with a table, or what may reach it from another one. */
export function warningOf(model, object, onAlert) {
  if (object.alert) {
    const {title, detail} = describeFinding(object.findings[0] || {});
    return el("button", {class: "finding", type: "button", "data-part": "warning", onclick: () => onAlert(object.id)},
      el("i", {class: "dot"}), el("span", {}, el("strong", {text: title}), el("span", {text: detail})), icon("chevron", 14));
  }
  const from = model.affected.get(object.id);
  return from ? el("p", {class: "note", "data-part": "warning"}, el("i", {class: "dot is-ring"}),
    `A problem in ${from.map(item => item.name).join(", ")} can reach this table, so numbers here may be off.`) : null;
}

/** The semantic layers with a term on this table. */
export function layerChips(model, object, onLayer) {
  return (model.layers || []).map(layer => ({layer, terms: layer.terms.filter(term => term.tables.includes(object.id))})).filter(item => item.terms.length)
    .map(({layer, terms}) => el("button", {class: "chip", type: "button", title: terms.map(term => term.name).join(", "), onclick: () => onLayer(layer.name)},
      terms.some(term => term.alert) ? el("i", {class: "dot"}) : null, layer.title, el("em", {text: plural(terms.length, "term")})));
}

/** A small sheet next to what was pressed. The browser closes it on Esc and on a press outside. */
export function openSheet(root, anchor, label, ...content) {
  root.querySelector(".details-sheet")?.remove();
  const sheet = el("div", {class: "details-sheet", popover: "auto", role: "dialog", "aria-label": label}, ...content);
  root.append(sheet);
  sheet.place = () => {
    const from = anchor.getBoundingClientRect();
    const box = sheet.getBoundingClientRect();
    const left = from.left < innerWidth / 2 ? from.left : from.right - box.width;
    sheet.style.left = `${Math.round(Math.max(8, Math.min(innerWidth - box.width - 8, left)))}px`;
    const below = from.bottom + 8;
    sheet.style.top = `${Math.round(below + box.height > innerHeight - 8 && from.top - box.height - 8 > 60 ? from.top - box.height - 8 : Math.max(60, Math.min(below, innerHeight - box.height - 8)))}px`;
  };
  sheet.addEventListener("toggle", event => { if (event.newState === "closed") sheet.remove(); });
  sheet.showPopover();
  sheet.place();
  return sheet;
}
