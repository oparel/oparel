// One camera for the map and the flow: it eases towards a target, so wheel, pinch, drag, keys
// and flights all feel like the same movement.

const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

export class Camera {
  /** x and y are the world point in the middle of the viewport, k is pixels per world unit. */
  constructor(onChange) {
    this.x = 0; this.y = 0; this.k = 1;
    this.target = {x: 0, y: 0, k: 1};
    this.view = {w: 1, h: 1};
    this.limits = {min: 0.05, max: 26};
    this.bounds = null;
    this.onChange = onChange;
    this.velocity = null;
    this.flight = null;
    this.frame = 0;
    this.last = 0;
  }

  toScreen(x, y) { return [(x - this.x) * this.k + this.view.w / 2, (y - this.y) * this.k + this.view.h / 2]; }
  toWorld(px, py) { return [(px - this.view.w / 2) / this.k + this.x, (py - this.view.h / 2) / this.k + this.y]; }

  resize(w, h) { this.view = {w, h}; this.wake(); }

  jump(place) {
    this.flight = null; this.velocity = null;
    this.target = this.clamp({x: this.x, y: this.y, k: this.k, ...place});
    Object.assign(this, this.target);
    this.onChange(this);
  }

  /** Camera position that shows a world box. `min` keeps text readable when a box is too large. */
  framing(box, {pad = 48, min = 0, max = Infinity, inset = {}} = {}) {
    const free = {w: this.view.w - (inset.left || 0) - (inset.right || 0), h: this.view.h - (inset.top || 0) - (inset.bottom || 0)};
    const fit = Math.min((free.w - pad * 2) / box.w, (free.h - pad * 2) / box.h);
    const k = Math.min(this.limits.max, Math.max(this.limits.min, Math.min(max, Math.max(min, fit))));
    let x = box.x + box.w / 2;
    let y = box.y + box.h / 2;
    // Too tall or too wide to fit at a readable size: start at the top left, like a page.
    if (box.h * k > free.h - pad * 2 + 1) y = box.y + (free.h / 2 - pad) / k;
    if (box.w * k > free.w - pad * 2 + 1) x = box.x + (free.w / 2 - pad) / k;
    x += ((inset.right || 0) - (inset.left || 0)) / 2 / k;
    y += ((inset.bottom || 0) - (inset.top || 0)) / 2 / k;
    return {x, y, k};
  }

  /** Smooth zoom-and-pan (van Wijk and Nuij): long trips rise first, so the way stays visible. */
  flyTo(place, {speed = 1, duration = 0} = {}) {
    const end = this.clamp({x: this.x, y: this.y, k: this.k, ...place});
    if (reduced()) { this.jump(end); return; }
    const start = {x: this.x, y: this.y, k: this.k};
    const rho = 1.25;
    const size = Math.max(this.view.w, this.view.h);
    const w0 = size / start.k;
    const w1 = size / end.k;
    const distance = Math.hypot(end.x - start.x, end.y - start.y);
    let path;
    let length;
    if (distance < 1e-3) {
      length = Math.abs(Math.log(w1 / w0)) / rho;
      const sign = w1 < w0 ? -1 : 1;
      path = s => ({u: 0, w: w0 * Math.exp(sign * rho * s)});
    } else {
      const b = (w, sign) => (w1 * w1 - w0 * w0 + sign * rho ** 4 * distance ** 2) / (2 * w * rho * rho * distance);
      const r = value => Math.log(Math.sqrt(value * value + 1) - value);
      const r0 = r(b(w0, 1));
      const r1 = r(b(w1, -1));
      length = (r1 - r0) / rho;
      path = s => ({
        u: w0 / (rho * rho) * (Math.cosh(r0) * Math.tanh(rho * s + r0) - Math.sinh(r0)) / distance,
        w: w0 * Math.cosh(r0) / Math.cosh(rho * s + r0),
      });
    }
    if (!Number.isFinite(length) || length < 1e-4) { this.jump(end); return; }
    this.velocity = null;
    this.target = end;
    this.flight = {start, end, path, length, size, time: 0, glide: duration > 0,
      duration: duration || Math.min(950, Math.max(320, 260 + length * 260)) / speed};
    this.wake();
  }

  zoomAt(px, py, factor, {instant = false} = {}) {
    if (this.flight) { this.flight = null; this.target = {x: this.x, y: this.y, k: this.k}; }
    this.velocity = null;
    const goal = this.target;
    const k = Math.min(this.limits.max, Math.max(this.limits.min, goal.k * factor));
    const dx = px - this.view.w / 2;
    const dy = py - this.view.h / 2;
    this.target = this.clamp({x: goal.x + dx / goal.k - dx / k, y: goal.y + dy / goal.k - dy / k, k});
    if (instant || reduced()) { Object.assign(this, this.target); this.onChange(this); } else this.wake();
  }

  panBy(dx, dy) {
    if (this.flight) { this.flight = null; this.target = {x: this.x, y: this.y, k: this.k}; }
    this.target = this.clamp({x: this.x - dx / this.k, y: this.y - dy / this.k, k: this.target.k});
    this.x = this.target.x; this.y = this.target.y;
    this.onChange(this);
  }

  glide(vx, vy) {
    if (reduced() || Math.hypot(vx, vy) < 0.15) return;
    this.velocity = {x: vx, y: vy};
    this.wake();
  }

  /** The content can never leave the window: at least a corner of it stays in reach. */
  clamp(place) {
    const k = Math.min(this.limits.max, Math.max(this.limits.min, place.k));
    if (!this.bounds) return {...place, k};
    const {x, y, w, h} = this.bounds;
    const slackX = this.view.w * 0.35 / k;
    const slackY = this.view.h * 0.35 / k;
    return {k, x: Math.min(x + w + slackX, Math.max(x - slackX, place.x)), y: Math.min(y + h + slackY, Math.max(y - slackY, place.y))};
  }

  get moving() { return this.frame !== 0; }

  wake() {
    if (this.frame) return;
    this.last = performance.now();
    this.frame = requestAnimationFrame(now => this.step(now));
  }

  step(now) {
    const dt = Math.min(48, Math.max(1, now - this.last));
    this.last = now;
    let busy = false;
    if (this.flight) {
      const flight = this.flight;
      flight.time += dt;
      const t = Math.min(1, flight.time / flight.duration);
      const eased = flight.glide ? 1 - (1 - t ** 1.6) ** 3 : t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2;
      const {u, w} = flight.path(eased * flight.length);
      this.x = flight.start.x + (flight.end.x - flight.start.x) * u;
      this.y = flight.start.y + (flight.end.y - flight.start.y) * u;
      this.k = flight.size / w;
      if (t >= 1) { Object.assign(this, flight.end); this.flight = null; } else busy = true;
    } else {
      if (this.velocity) {
        const fade = Math.exp(-dt / 170);
        this.target = this.clamp({x: this.x - this.velocity.x * dt / this.k, y: this.y - this.velocity.y * dt / this.k, k: this.target.k});
        this.x = this.target.x; this.y = this.target.y;
        this.velocity.x *= fade; this.velocity.y *= fade;
        if (Math.hypot(this.velocity.x, this.velocity.y) < 0.02) this.velocity = null; else busy = true;
      }
      // Zoom eases in log space, which keeps the point under the pointer still at every speed.
      const ease = 1 - Math.exp(-dt / 62);
      const gap = Math.log(this.target.k / this.k);
      if (Math.abs(gap) > 0.0006 || Math.hypot(this.target.x - this.x, this.target.y - this.y) * this.k > 0.2) {
        const before = this.k;
        this.k *= Math.exp(gap * ease);
        const mix = Math.abs(gap) > 0.0006
          ? (1 / before - 1 / this.k) / (1 / before - 1 / this.target.k) : ease;
        this.x += (this.target.x - this.x) * mix;
        this.y += (this.target.y - this.y) * mix;
        busy = true;
      } else Object.assign(this, this.target);
    }
    this.frame = 0;
    this.onChange(this);
    if (busy) { this.frame = requestAnimationFrame(next => this.step(next)); }
  }
}

/** Wheel, pinch, drag and double-click on one surface. `tap` fires only when nothing was dragged. */
export function bindGestures(surface, camera, {tap, hover, scrollable, ignore = () => false} = {}) {
  const pointers = new Map();
  let moved = 0;
  let trail = [];
  let pinch = null;
  const local = event => {
    const box = surface.getBoundingClientRect();
    return [event.clientX - box.left, event.clientY - box.top];
  };
  surface.addEventListener("wheel", event => {
    if (scrollable?.(event)) return;
    event.preventDefault();
    const unit = event.deltaMode === 1 ? 18 : event.deltaMode === 2 ? 300 : 1;
    if (event.shiftKey && !event.ctrlKey) { camera.panBy(-(event.deltaX || event.deltaY) * unit, 0); return; }
    // A trackpad pinch arrives as a wheel event with ctrlKey and small deltas.
    const strength = event.ctrlKey ? 0.011 : 0.0021;
    const delta = Math.max(-260, Math.min(260, event.deltaY * unit));
    camera.zoomAt(...local(event), Math.exp(-delta * strength), {instant: event.ctrlKey && Math.abs(event.deltaY) < 40});
  }, {passive: false});
  surface.addEventListener("pointerdown", event => {
    if (event.button !== 0 || ignore(event)) return;
    pointers.set(event.pointerId, local(event));
    moved = 0; trail = [];
    camera.velocity = null;
    if (pointers.size === 2) pinch = spread(pointers);
  });
  surface.addEventListener("pointermove", event => {
    const point = local(event);
    const from = pointers.get(event.pointerId);
    if (!from) { if (!pointers.size) hover?.(event, ...point); return; }
    pointers.set(event.pointerId, point);
    if (pointers.size === 2) {
      const now = spread(pointers);
      camera.panBy(now.x - pinch.x, now.y - pinch.y);
      camera.zoomAt(now.x, now.y, now.size / pinch.size, {instant: true});
      pinch = now; moved = 99;
      return;
    }
    const dx = point[0] - from[0];
    const dy = point[1] - from[1];
    moved += Math.hypot(dx, dy);
    if (moved < 4) { pointers.set(event.pointerId, from); moved = Math.hypot(dx, dy); return; }
    if (!surface.hasPointerCapture(event.pointerId)) surface.setPointerCapture(event.pointerId);
    surface.classList.add("is-dragging");
    camera.panBy(dx, dy);
    trail.push([performance.now(), dx, dy]);
    if (trail.length > 6) trail.shift();
  });
  const finish = event => {
    if (!pointers.delete(event.pointerId)) return;
    surface.classList.remove("is-dragging");
    if (pointers.size) { pinch = null; return; }
    if (event.type === "pointerup" && moved < 4) { tap?.(event, ...local(event)); return; }
    const recent = trail.filter(item => performance.now() - item[0] < 90);
    if (recent.length > 1) {
      const time = Math.max(16, performance.now() - recent[0][0]);
      camera.glide(recent.reduce((sum, item) => sum + item[1], 0) / time, recent.reduce((sum, item) => sum + item[2], 0) / time);
    }
  };
  surface.addEventListener("pointerup", finish);
  surface.addEventListener("pointercancel", finish);
  surface.addEventListener("pointerleave", event => { if (!pointers.size) hover?.(event, -1, -1); });
}

function spread(pointers) {
  const [a, b] = [...pointers.values()];
  return {x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2, size: Math.max(1, Math.hypot(a[0] - b[0], a[1] - b[1]))};
}
