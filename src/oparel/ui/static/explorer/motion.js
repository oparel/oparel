// Movement shared by the pages: things keep their identity, so the eye never has to search again.

export const EASE = "cubic-bezier(.22, .8, .2, 1)";
export const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/** A page grows out of the place it was opened from. */
export function grow(root, origin, look = "") {
  if (still() || !origin) return;
  const box = root.getBoundingClientRect();
  const ground = document.createElement("div");
  ground.className = `page-ground ${look}`;
  ground.setAttribute("aria-hidden", "true");
  root.append(ground);
  const from = `translate(${origin.x}px, ${origin.y + root.scrollTop}px) scale(${origin.w / box.width}, ${origin.h / box.height})`;
  ground.animate([{transform: from, opacity: 1}, {transform: "none", opacity: 0}], {duration: 420, easing: EASE, fill: "both"}).finished
    .then(() => ground.remove(), () => ground.remove());
}

/** What the Tab key reaches inside a row, so the keyboard stays where it was after a redraw. */
const stops = row => [...row.querySelectorAll("button, [tabindex]")];

/** Where the cursor stands in the text that is being typed; `null` when a part of it is selected. */
const caretIn = node => { const {isCollapsed, focusNode, focusOffset} = getSelection(); return isCollapsed && focusNode?.parentNode === node ? focusOffset : null; };

function putCaret(node, at) {
  node.focus({preventScroll: true});
  if (at === null) getSelection().selectAllChildren(node); else getSelection().collapse(node.firstChild || node, node.firstChild ? Math.min(at, node.textContent.length) : 0);
}

/**
 * Draw a page again without losing the place. Everything with `data-row` keeps its identity: what
 * moved travels to its new place, and what is being typed stays typed, with the cursor in it.
 */
export function redraw(root, page) {
  const rows = () => [...root.querySelectorAll("[data-row]")];
  const before = new Map(rows().map(node => [node.dataset.row, node.getBoundingClientRect()]));
  const top = root.scrollTop;
  const held = root.contains(document.activeElement) ? document.activeElement.closest("[data-row]") : null;
  const active = held && {row: held.dataset.row, at: stops(held).indexOf(document.activeElement)};
  const typing = held && document.activeElement.classList.contains("is-editing") ? {caret: caretIn(document.activeElement)} : null;
  const typed = [...root.querySelectorAll(".is-editing")].map(node => [node.closest("[data-row]").dataset.row, node.textContent]);
  root.replaceChildren(page);
  const find = row => rows().find(node => node.dataset.row === row);
  for (const [row, text] of typed) find(row)?.querySelector(".says")?.reopen?.(text);
  root.scrollTop = top;
  const again = typing && find(active.row)?.querySelector(".is-editing");
  if (again) putCaret(again, typing.caret);
  else if (active && !typing) { const near = stops(find(active.row) || root); (near[active.at] || near[0])?.focus({preventScroll: true}); }
  if (!before.size || still()) return;
  for (const node of rows()) {
    const now = node.getBoundingClientRect();
    const was = before.get(node.dataset.row);
    if (!was) { node.animate([{opacity: 0}, {opacity: 1}], {duration: 300, easing: "ease-out"}); continue; }
    const dy = was.top - now.top;
    if (Math.abs(dy) < 1) continue;
    const far = Math.abs(dy) > now.height * 1.6;
    if (far) node.classList.add("is-moving");
    node.animate([{transform: `translateY(${dy}px)`}, {transform: "none"}], {duration: far ? 620 : 420, easing: EASE}).finished
      .then(() => node.classList.remove("is-moving"), () => {});
  }
}

/** Where the named parts of a view are now, for the view that shows the same parts next. */
export function partsOf(root, clip = null) {
  const parts = new Map();
  for (const node of root.querySelectorAll("[data-part]")) {
    const box = node.getBoundingClientRect();
    if (!box.width || (clip && (box.bottom < clip.top || box.top > clip.bottom))) continue;
    parts.set(node.dataset.part, box);
  }
  return parts;
}

/**
 * Bring the parts of a view in from where the last view had them. `scale` is the zoom the view is
 * drawn at. Parts whose text wraps in both only travel; a single line also grows or shrinks.
 */
export function arrive(root, parts, {scale = 1, duration = 520} = {}) {
  if (still() || !parts) return;
  const height = innerHeight;
  let late = 0;
  for (const node of root.querySelectorAll("[data-part]")) {
    const now = node.getBoundingClientRect();
    const was = parts.get(node.dataset.part);
    if (now.top > height || now.bottom < 0) continue;
    if (!was) {
      node.animate([{opacity: 0}, {opacity: 1}], {duration: 300, delay: 200 + Math.min(late++, 14) * 18, easing: "ease-out", fill: "backwards"});
      continue;
    }
    const right = node.dataset.side === "right";
    const line = node.dataset.line !== undefined;
    const size = line ? was.height / now.height : 1;
    const x = (right ? was.right - now.right : was.left - now.left) / scale;
    const y = (was.top - now.top) / scale;
    node.style.transformOrigin = right ? "100% 0" : "0 0";
    node.animate([{transform: `translate(${x}px, ${y}px) scale(${size})`}, {transform: "none"}], {duration, easing: "cubic-bezier(.3, .1, .1, 1)", fill: "backwards"});
  }
}
