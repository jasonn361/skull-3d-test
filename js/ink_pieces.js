// ink_pieces.js - which pieces of the ink's canvas are still to be drawn (js/ink.js).
//
// The canvas is cut into squares. A square knows the rectangle in it that does not show the page as it is
// now: never drawn, uncovered by a scroll, drawn at another zoom, a stroke come or gone. The ink draws one
// piece after the other, a few milliseconds a frame, so no redraw ever holds the page up.
// Whole canvas pixels throughout. No DOM and no canvas in here: tests/ink_pieces.mjs runs it in node.

export const PIECE = 512;

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);

export class Pieces {
  constructor(size) { this.T = size || PIECE; this.w = 0; this.h = 0; this.m = new Map(); }
  get size() { return this.m.size; }
  // a canvas of w x h px, nothing of it drawn
  reset(w, h) { this.w = w; this.h = h; this.m.clear(); this.all(); }
  clear() { this.m.clear(); }
  all() { this.add(0, 0, this.w, this.h); }
  // a rectangle that is no longer right: shared out to the squares it lies in
  add(x0, y0, x1, y1) {
    x0 = Math.max(0, Math.floor(x0)); y0 = Math.max(0, Math.floor(y0));
    x1 = Math.min(this.w, Math.ceil(x1)); y1 = Math.min(this.h, Math.ceil(y1));
    if (!(x1 > x0 && y1 > y0)) return;
    const T = this.T;
    for (let j = Math.floor(y0 / T); j * T < y1; j++) for (let i = Math.floor(x0 / T); i * T < x1; i++) {
      const a = Math.max(x0, i * T), b = Math.max(y0, j * T), c = Math.min(x1, (i + 1) * T), d = Math.min(y1, (j + 1) * T);
      const key = j * 65536 + i, r = this.m.get(key);
      if (!r) this.m.set(key, [a, b, c, d]);
      else { if (a < r[0]) r[0] = a; if (b < r[1]) r[1] = b; if (c > r[2]) r[2] = c; if (d > r[3]) r[3] = d; }
    }
  }
  // the picture moved on the canvas by (dx, dy): what was not right moves with it, and the strips it left are empty
  move(dx, dy) {
    const old = [...this.m.values()];
    this.m.clear();
    for (const r of old) this.add(r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy);
    if (dx > 0) this.add(0, 0, dx, this.h); else if (dx < 0) this.add(this.w + dx, 0, this.w, this.h);
    if (dy > 0) this.add(0, 0, this.w, dy); else if (dy < 0) this.add(0, this.h + dy, this.w, this.h);
  }
  // the next piece to draw, taken off the list: one that shows (see: [x0, y0, x1, y1]) before one that does
  // not, and of these the nearest to the middle of what shows. only: none but those that show
  next(see, only) {
    const mx = (see[0] + see[2]) / 2, my = (see[1] + see[3]) / 2;
    let best = null, key = 0, most = Infinity;
    for (const [k, r] of this.m) {
      const out = r[0] >= see[2] || r[2] <= see[0] || r[1] >= see[3] || r[3] <= see[1];
      if (out && only) continue;
      const d = Math.hypot((r[0] + r[2]) / 2 - mx, (r[1] + r[3]) / 2 - my) + (out ? 1e6 : 0);
      if (d < most) { most = d; best = r; key = k; }
    }
    if (best) this.m.delete(key);
    return best;
  }
  // is anything that shows still to be drawn?
  shows(see) {
    for (const r of this.m.values()) if (r[0] < see[2] && r[2] > see[0] && r[1] < see[3] && r[3] > see[1]) return true;
    return false;
  }
}

// ----- where the sheet lies on the canvas, along one axis -----
// o: the sheet's edge in the area (px); S: the sheet's length; V: the area's; W: the canvas's (W >= V).
// A sheet that fits lies on the canvas whole; of a longer one the canvas holds what shows and some
// more on both sides (lead: the share of that spare room that lies before what shows).
export function place(o, S, V, W, lead = 0.5) {
  const p = o + (W - V) * lead;
  return Math.round(S <= W ? clamp(p, 0, W - S) : clamp(p, W - S, 0));
}

// The sheet's edge lies at p on the canvas and at o in the area: how far must the picture be moved so that
// what shows stays on the canvas? 0: not yet. Most of the spare room then lies ahead, the way the page goes.
export function slip(p, o, S, V, W) {
  const v = p - o;                                          // where the area begins on the canvas
  if (Math.min(v + V, p + S) <= Math.max(v, p)) return 0;   // nothing of the sheet shows
  const near = (W - V) / 8;
  const before = p < 0 && v < near, after = p + S > W + 1 && v + V > W - near;    // (more of the sheet lies beyond that end)
  if (!before && !after) return 0;
  return place(o, S, V, W, before === after ? 0.5 : before ? 0.75 : 0.25) - p;
}
