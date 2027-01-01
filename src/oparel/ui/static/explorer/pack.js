// Fills a rectangle with cards of very different size, so that a landscape uses the window it has.
// Pure geometry in world units, and always the same answer for the same cards.

/**
 * A name has to be readable when everything is on screen, so room for it is measured against the width
 * of a usual window of this shape. On a phone names break into two lines and need less.
 */
export const windowOf = aspect => (aspect < 1 ? 620 : 1400);
const PASSES = 16;

/** Squarified treemap (Bruls, Huizing and van Wijk) whose boxes lean towards `shape`, width by height. */
function squarify(areas, box, shape = 2.1) {
  const rects = [];
  let {x, y, w, h} = box;
  let at = 0;
  while (at < areas.length) {
    const upright = w >= h * 1.25;
    const length = upright ? h : w;
    const worst = (row, sum) => {
      const thick = sum / length;
      return Math.max(...row.map(area => {
        const ratio = (upright ? thick * thick / area : area / (thick * thick)) / shape;
        return Math.max(ratio, 1 / ratio);
      }));
    };
    const row = [areas[at]];
    let sum = areas[at];
    while (at + row.length < areas.length) {
      const next = areas[at + row.length];
      if (worst([...row, next], sum + next) > worst(row, sum)) break;
      row.push(next); sum += next;
    }
    const thick = sum / length;
    let along = 0;
    for (const area of row) {
      const size = area / thick;
      rects.push(upright ? {x, y: y + along, w: thick, h: size} : {x: x + along, y, w: size, h: thick});
      along += size;
    }
    if (upright) { x += thick; w -= thick; } else { y += thick; h -= thick; }
    at += row.length;
  }
  return rects;
}

/**
 * How wide a rectangle of this area becomes, and how wide the whole picture is then, both for a window
 * of the given shape. Something else may stand to the left of the rectangle (`left`) or above it (`above`).
 */
function outline(total, aspect, {left = null, above = null}) {
  if (left) {
    const h = Math.max(left.h, (left.w + Math.sqrt(left.w * left.w + 4 * aspect * total)) / (2 * aspect));
    return {w: total / h, whole: Math.max(left.w + total / h, h * aspect)};
  }
  const over = above ? above.h * aspect : 0;
  const w = Math.max(above ? above.w : 0, (over + Math.sqrt(over * over + 4 * aspect * total)) / 2);
  return {w, whole: Math.max(w, ((above ? above.h : 0) + total / w) * aspect)};
}

/**
 * Places cards of known `area` side by side without a gap in the outline. `fold(width, unit)` says how
 * tall a card gets at a width, `wish` is the size in pixels its name needs, and `unit` is the length of
 * one such pixel when everything is on screen. A card that does not fit gets
 * more area and everything is laid out again; what is still missing at the end stretches the whole.
 */
export function packCards(items, {aspect = 1.7, gap = 16, left = null, above = null} = {}) {
  const area = new Map(items.map(item => [item.id, item.area]));
  let placed = [];
  let unit = 1;
  let stretch = 1;
  for (let pass = 0; pass < PASSES; pass += 1) {
    const order = [...items].sort((a, b) => area.get(b.id) - area.get(a.id) || a.id.localeCompare(b.id));
    const total = order.reduce((sum, item) => sum + area.get(item.id), 0);
    const {w, whole} = outline(total, aspect, {left, above});
    const rects = squarify(order.map(item => area.get(item.id)), {x: 0, y: 0, w, h: total / w});
    unit = whole / windowOf(aspect);
    let grown = false;
    stretch = 1;
    placed = order.map((item, at) => {
      const free = {w: rects[at].w - gap, h: rects[at].h - gap};
      const tall = free.w > 0 && free.h > 0 ? Math.max(item.fold(free.w, unit), item.wish.h * unit) / free.h : 2;
      const wide = free.w > 0 ? item.wish.w * unit / free.w : 2;
      if (Math.max(tall, wide) > 1.002) { area.set(item.id, area.get(item.id) * Math.min(1.5, Math.max(tall, wide) * 1.01)); grown = true; }
      stretch = Math.max(stretch, tall);
      return {item, rect: rects[at]};
    });
    if (!grown) break;
  }
  return {unit, boxes: placed.map(({item, rect}) => ({id: item.id, x: rect.x, y: rect.y * stretch, w: rect.w - gap, h: rect.h * stretch - gap}))};
}
