// ink.js - Pencil drawing for the note page (stage 3a, STAGE3A-SPEC section 3).
// Plain ES module, no dependency, no store. The host supplies stamp(), the hand-over callbacks
// and the undo list. Two canvases (committed and live) are made once per visit and reused; a third, small
// one that is never shown holds the piece of the ink being drawn.
//
// The ink's canvas is never drawn in one go (2026-12-23, his ask: "no dips even on the notes page"): what is
// not right on it is drawn piece by piece, a few milliseconds a frame (js/ink_pieces.js, _draw). It reaches a
// little past the area, a scroll only moves it, and ink that comes near is there before it shows. After a zoom
// the old picture stays, soft, until each piece has been drawn sharp.
//
//   const ink = new Ink(areaEl, { sheet:{w,h}, strokes, marks, tool, stamp, count,
//        onStroke, onMarks, onCount, onPencilSeen, ...});
//   ink.setStrokes(strokes, marks); ink.setTool({tool,colour,width}); ink.undo(); ink.redo(); ink.release();

import { Pieces, PIECE, place, slip } from './ink_pieces.js';

export const PALETTE = {
  pen: { colours: ['#1d1d1f', '#1a5fd6', '#d12a2a', '#18864b', '#ffffff', '#e8830c', '#7b4fd1', '#d6479b'], widths: [1.5, 2.5, 5] },
  highlighter: { colours: ['#ffd400', '#5fe07a', '#ff7ac8'], widths: [14, 28] },
};
// A tape (the cover-up strip) is stored as a highlighter stroke whose colour byte is TAPE: two points,
// the opposite corners of its box. A reader that does not know it draws a plain highlighter line.
export const TAPE = 250;
export const K = {
  TAPE_MIN: 30, TAPE_FILL: '#f3d978', TAPE_LINE: '#d9b94a', HOLD_MS: 400, HOLD_PX: 4, TAP_PX: 8, TAP_MS: 400, SEL: '#2f7df6', DUP_SHIFT: 24,
  STREAMLINE: 0.5, PRESSURE_EASE: 0.5, SPEED_EASE: 0.3, MIN_GAP: 1, P_LOW: 0.35, P_SPAN: 0.65,
  NOPRESS_SPREAD: 0.02, THIN_MAX: 0.45, V_REF: 1.2, SMOOTH: 1,
  CORNER_DEV: 1, JOIN_TURN: 0.9,
  RDP_PX: 0.5, PRESS_ADD: 0.08, MAX_SAMPLES: 20000, MAX_STROKES: 6000, UNDO_MAX: 100,
  TENTATIVE_MS: 150, PALM_MS: 300, PALM_PX: 80, ERASER_PX: 10, HL_ALPHA: 0.35,
  PAPER: '#fbfaf6', RULE: '#c8d0dc', RULE_STEP: 32, RULE_TOP: 96, MAX_PIXELS: 3500000, ZOOM_MAX: 4,
  // the ink's canvas reaches EDGE px past the area on every side; the milliseconds of a frame the ink may be
  // drawn in: while nothing moves, while the page moves, while a stroke is drawn, while the eraser works
  EDGE: 96, DRAW_REST: 9, DRAW_MOVE: 4, DRAW_STROKE: 3, DRAW_ERASE: 6,
  // ms without a change or a move after which the host may make its pictures of the page (o.onQuiet)
  QUIET: 900,
  // the glide after a finger flick (his ask 2026-12-16): px per ms; the speed falls by GLIDE_DECAY each
  // ms (0.998: the iPad's own page scrolling); only a move within GLIDE_LAST ms of letting go counts
  GLIDE_DECAY: 0.998, GLIDE_START: 0.2, GLIDE_STOP: 0.02, GLIDE_MAX: 6, GLIDE_LAST: 60, GLIDE_WIN: 100,
};
const TAU = Math.PI * 2;
const MAXN = K.MAX_SAMPLES + 16;

// ---------- small helpers (also used by the tests) ----------
export function cmpStamp(a, b) {
  if (a === b) return 0;
  const pa = String(a).split(':'), pb = String(b).split(':');
  const wa = +pa[0], wb = +pb[0];
  if (wa !== wb && wa === wa && wb === wb) return wa < wb ? -1 : 1;
  const ca = +pa[1], cb = +pb[1];
  if (ca !== cb && ca === ca && cb === cb) return ca < cb ? -1 : 1;
  const wa2 = pa[2] || '', wb2 = pb[2] || '';
  if (wa2 !== wb2) return wa2 < wb2 ? -1 : 1;
  return a < b ? -1 : a > b ? 1 : 0;
}
// 2026-12-17 (his ask: page colours and styles as the best notes apps have): light papers only (her ink
// colours stay readable on every one); bgState.paper names one, bgState.kind the style
export const PAPERS = { white: '#fbfaf6', cream: '#f7f0dc', gray: '#eef0f3', blue: '#eaf1fb', green: '#edf5ea' };
const paperOf = b => (b && PAPERS[b.paper]) || PAPERS.white;
const q4 = v => Math.round(v * 4) / 4;           // Math.round: halves go up
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);

// Ramer-Douglas-Peucker on x,y (distance to the chord's line), then the forward pressure pass.
// Returns the kept indices. First and last are always kept.
export function thinIdx(x, y, p, n, tol, pressAdd) {
  if (n <= 0) return [];
  const keep = new Uint8Array(n);
  keep[0] = 1; keep[n - 1] = 1;
  if (n > 2) {
    const stack = [0, n - 1], t2 = tol * tol;
    while (stack.length) {
      const b = stack.pop(), a = stack.pop();
      if (b - a < 2) continue;
      const ax = x[a], ay = y[a], dx = x[b] - ax, dy = y[b] - ay, l2 = dx * dx + dy * dy;
      let md = -1, mi = -1;
      for (let i = a + 1; i < b; i++) {
        let d2;
        if (l2 === 0) { const ex = x[i] - ax, ey = y[i] - ay; d2 = ex * ex + ey * ey; }
        else { const cr = (x[i] - ax) * dy - (y[i] - ay) * dx; d2 = cr * cr / l2; }
        if (d2 > md) { md = d2; mi = i; }
      }
      if (md > t2) { keep[mi] = 1; stack.push(a, mi, mi, b); }
    }
  }
  const lim = pressAdd == null ? K.PRESS_ADD : pressAdd;
  let prev = p[0];
  for (let i = 1; i < n; i++) {
    if (keep[i]) prev = p[i];
    else if (Math.abs(p[i] - prev) > lim) { keep[i] = 1; prev = p[i]; }
  }
  const out = [];
  for (let i = 0; i < n; i++) if (keep[i]) out.push(i);
  return out;
}

function pSeg2(px, py, ax, ay, bx, by) {
  const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
  let t = l2 ? ((px - ax) * dx + (py - ay) * dy) / l2 : 0;
  t = t < 0 ? 0 : t > 1 ? 1 : t;
  const ex = ax + t * dx - px, ey = ay + t * dy - py;
  return ex * ex + ey * ey;
}
// the box of a tape from the two ends of its drag: never thinner than K.TAPE_MIN, kept on the sheet
export function tapeBox(ax, ay, bx, by, sheet) {
  let x0 = Math.min(ax, bx), x1 = Math.max(ax, bx), y0 = Math.min(ay, by), y1 = Math.max(ay, by);
  const m = K.TAPE_MIN;
  if (x1 - x0 < m) { const c = (x0 + x1) / 2; x0 = c - m / 2; x1 = c + m / 2; }
  if (y1 - y0 < m) { const c = (y0 + y1) / 2; y0 = c - m / 2; y1 = c + m / 2; }
  if (sheet) {
    if (x0 < 0) { x1 -= x0; x0 = 0; } if (y0 < 0) { y1 -= y0; y0 = 0; }
    if (x1 > sheet.w) { x0 = Math.max(0, x0 - (x1 - sheet.w)); x1 = sheet.w; }
    if (y1 > sheet.h) { y0 = Math.max(0, y0 - (y1 - sheet.h)); y1 = sheet.h; }
  }
  return [x0, y0, x1, y1];
}
function inPoly(x, y, px, py, n) {
  let c = false;
  for (let i = 0, j = n - 1; i < n; j = i++) {
    if (((py[i] > y) !== (py[j] > y)) && (x < (px[j] - px[i]) * (y - py[i]) / (py[j] - py[i]) + px[i])) c = !c;
  }
  return c;
}
// A hand-drawn stroke read as a shape (hold to straighten): a line, an ellipse or a box, else null.
// x, y: the samples; tol: the least deviation allowed, in sheet units.
export function readShape(x, y, n, tol) {
  if (n < 4) return null;
  let L = 0, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (let i = 0; i < n; i++) {
    if (i) L += Math.hypot(x[i] - x[i - 1], y[i] - y[i - 1]);
    if (x[i] < x0) x0 = x[i]; if (x[i] > x1) x1 = x[i]; if (y[i] < y0) y0 = y[i]; if (y[i] > y1) y1 = y[i];
  }
  const ax = x[0], ay = y[0], bx = x[n - 1], by = y[n - 1], d = Math.hypot(bx - ax, by - ay);
  const w = x1 - x0, h = y1 - y0, diag = Math.hypot(w, h);
  if (d > 0.8 * L && d > 0) {
    let dev = 0;
    for (let i = 1; i < n - 1; i++) { const q = Math.sqrt(pSeg2(x[i], y[i], ax, ay, bx, by)); if (q > dev) dev = q; }
    if (dev > Math.max(tol, 0.08 * d)) return null;
    const s = { kind: 'line', x0: ax, y0: ay, x1: bx, y1: by };
    levelLine(s);
    return s;
  }
  if (d < 0.3 * diag && L > 2 * diag && w > 4 * tol && h > 4 * tol) {
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    let sum = 0, len = 0;
    for (let i = 1; i < n; i++) {
      const l = Math.hypot(x[i] - x[i - 1], y[i] - y[i - 1]);
      const u = ((x[i] + x[i - 1]) / 2 - cx) / (w / 2), v = ((y[i] + y[i - 1]) / 2 - cy) / (h / 2);
      sum += (u * u + v * v) * l; len += l;
    }
    const mean = len ? sum / len : 1;
    let rx = w / 2, ry = h / 2;
    if (Math.abs(rx - ry) / Math.max(rx, ry) < 0.12) rx = ry = (rx + ry) / 2;
    return mean < 1.17 ? { kind: 'ellipse', x0: cx - rx, y0: cy - ry, x1: cx + rx, y1: cy + ry } : { kind: 'box', x0: cx - rx, y0: cy - ry, x1: cx + rx, y1: cy + ry };
  }
  return null;
}
// a line within 3 degrees of level or upright is made exactly so
function levelLine(s) {
  const dx = s.x1 - s.x0, dy = s.y1 - s.y0, a = Math.abs(Math.atan2(dy, dx)), lim = 3 * Math.PI / 180;
  if (a < lim || Math.PI - a < lim) s.y1 = s.y0;
  else if (Math.abs(a - Math.PI / 2) < lim) s.x1 = s.x0;
}
// the points of a shape, as one ordinary stroke: [x, y, x, y, ...]
export function shapePoints(s) {
  const out = [], { x0, y0, x1, y1 } = s;
  if (s.kind === 'line') out.push(x0, y0, x1, y1);
  else if (s.kind === 'leader') {                         // a dot at the start, then the line
    for (const r of [3, 1.3]) for (let i = 0; i <= 8; i++) { const a = TAU * i / 8; out.push(x0 + r * Math.cos(a), y0 + r * Math.sin(a)); }
    out.push(x0, y0, x1, y1);
  } else if (s.kind === 'arrow') {
    const len = Math.hypot(x1 - x0, y1 - y0), a = Math.atan2(y1 - y0, x1 - x0), hl = clamp(0.18 * len, 10, 22);
    out.push(x0, y0, x1, y1);
    for (const k of [1, -1]) out.push(x1 + hl * Math.cos(a + k * 2.62), y1 + hl * Math.sin(a + k * 2.62), x1, y1);
  } else if (s.kind === 'box') out.push(x0, y0, x1, y0, x1, y1, x0, y1, x0, y0);
  else if (s.kind === 'ellipse') {
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, rx = Math.abs(x1 - x0) / 2, ry = Math.abs(y1 - y0) / 2;
    for (let i = 0; i <= 48; i++) { const a = TAU * i / 48; out.push(cx + rx * Math.cos(a), cy + ry * Math.sin(a)); }
  }
  return out;
}
function orient(ax, ay, bx, by, cx, cy) { return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax); }
function segSeg2(ax, ay, bx, by, cx, cy, dx, dy) {
  const o1 = orient(ax, ay, bx, by, cx, cy), o2 = orient(ax, ay, bx, by, dx, dy);
  const o3 = orient(cx, cy, dx, dy, ax, ay), o4 = orient(cx, cy, dx, dy, bx, by);
  if (((o1 > 0 && o2 < 0) || (o1 < 0 && o2 > 0)) && ((o3 > 0 && o4 < 0) || (o3 < 0 && o4 > 0))) return 0;
  return Math.min(pSeg2(ax, ay, cx, cy, dx, dy), pSeg2(bx, by, cx, cy, dx, dy),
    pSeg2(cx, cy, ax, ay, bx, by), pSeg2(dx, dy, ax, ay, bx, by));
}

// the box round some strokes (their widths included), in sheet units
function boxOf(recs) {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const r of recs) { const h = r.W / 2; if (r.x0 - h < x0) x0 = r.x0 - h; if (r.y0 - h < y0) y0 = r.y0 - h; if (r.x1 + h > x1) x1 = r.x1 + h; if (r.y1 + h > y1) y1 = r.y1 + h; }
  return [x0, y0, x1, y1];
}

// the box round the chosen strokes and text boxes
function selBox(recs, boxes) {
  const b = recs.length ? boxOf(recs) : [1e9, 1e9, -1e9, -1e9];
  for (const x of boxes || []) { if (x.b[0] < b[0]) b[0] = x.b[0]; if (x.b[1] < b[1]) b[1] = x.b[1]; if (x.b[2] > b[2]) b[2] = x.b[2]; if (x.b[3] > b[3]) b[3] = x.b[3]; }
  return b;
}

// ---------- per visit state: canvases are made once and reused (3.10, DT22) ----------
const V = { press: { pen: false, mouse: false, touch: false }, ink: null, live: null, piece: null, bg: null, bgImg: null,
  short: null, shortLive: 0, active: null };
export function resetVisit() { V.press = { pen: false, mouse: false, touch: false }; }
function mkEl(tag, id) { const e = document.createElement(tag); if (id) e.id = id; return e; }
function shared() {
  if (!V.ink) {
    V.ink = mkEl('canvas', 'np-ink'); V.live = mkEl('canvas', 'np-live'); V.short = mkEl('canvas'); V.piece = mkEl('canvas');
    V.bg = mkEl('div', 'np-bg'); V.bgImg = mkEl('img');
    // 2026-12-17 (his ask: the page's rules were drawn over the pictures' buttons): the host's controls
    // lie in their own layer over the ink, moved with the sheet as the background is
    V.top = mkEl('div', 'np-top');
    for (const c of [V.ink, V.live, V.bg, V.top]) {
      const s = c.style; s.position = 'absolute'; s.left = '0'; s.top = '0'; s.pointerEvents = 'none';
      s.transformOrigin = '0 0';
    }
    V.bgImg.style.cssText = 'width:100%;height:100%;display:block;pointer-events:none';
    V.bgImg.draggable = false;
    V.bg.style.backgroundColor = K.PAPER;
    V.bg.appendChild(V.bgImg);
    V.ink.width = V.ink.height = V.live.width = V.live.height = V.short.width = V.short.height = V.piece.width = V.piece.height = 1;
  }
  return V;
}
function release1(c) {
  try { const x = c.getContext('2d'); if (x) { x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, c.width, c.height); } } catch (e) { /* none */ }
  c.width = 1; c.height = 1;
}
// a canvas laid over the area: its corner at (x, y), k times its own size
function lay(c, x, y, k) {
  const one = Math.abs(k - 1) < 1e-9, X = +x.toFixed(4), Y = +y.toFixed(4);
  c.style.transform = one && !X && !Y ? '' : 'translate(' + X + 'px,' + Y + 'px)' + (one ? '' : ' scale(' + k + ')');
}
const shown = r => !r.erased && !r.tmp;

// ---------- the module ----------
export class Ink {
  constructor(host, o) {
    o = o || {};
    this.host = host; this.o = o;
    this.diag = o.diag || {};
    for (const k of ['lost_up', 'lost_down', 'cancel', 'tentative_dropped', 'palm_dropped', 'touch_at_pen', 'canvas_fail', 'errors'])
      if (this.diag[k] == null) this.diag[k] = 0;
    this.sheet = { w: o.sheet.w, h: o.sheet.h };
    this.stamp = o.stamp; this.count = o.count || 0;
    this.pencilSeen = !!o.pencilSeen;
    this.finger = o.finger != null ? !!o.finger : !this.pencilSeen;
    this.hist = o.undoList || { done: [], redo: [] };
    this.speedThin = !!o.speedThin;
    this.sel = { pen: { c: 0, w: 1 }, highlighter: { c: 0, w: 0 } };
    this.tool = 'pen';
    this.recs = []; this.byId = new Map(); this.marks = new Map();
    this.ptr = new Map(); this.st = null; this.gest = null; this.pdrag = null;
    this.lastPenEnd = -1e9; this.palmLock = false;
    this.view = { s: 1, ox: 0, oy: 0 };
    // the ink's canvas is drawn at scale base.s (times base.r) with the sheet's corner at its pixel (x, y);
    // the live one for the view lbase (the view as it stood when that canvas was last empty)
    this.base = { s: 1, r: 1, x: 0, y: 0, any: false }; this.lbase = { s: 1, ox: 0, oy: 0 };
    this.todo = new Pieces(); this.job = null; this.laid = []; this.share = 1; this.frameAt = 0; this.drew = false;
    this.ver = 0; this.later = []; this.quietT = 0; this.cov = null;
    this.aw = 1; this.ah = 1; this.fit = 1; this.ratio = 1; this.rl = 0; this.rt = 0;
    this.room = { top: 0, bottom: 0 }; this.pull = 0; this.pullTimer = 0; this.wheelAt = -1e9; this.wheelArm = false;
    this.glide = null; this.vel = null; this.caught = null;   // the glide after a flick (see _flick)
    this.cx = null; this.lx = null; this.tx = null; this.dead = false;
    this.redrawDue = false; this.cssDirty = false; this.raf = 0; this.wheelTimer = 0; this.stall = 0;
    this.circle = null;
    this.selection = null; this.shapeNext = null; this.tapeKey = ''; this.toolBox = null;
    this.lastLiveMs = 0; this.lastEndMs = 0; this.lastEraseMs = 0; this.lastRedrawMs = 0;
    this.lastRaw = 0; this.lastKept = 0;
    this.bgState = { kind: 'blank' };
    // sample buffers, reused for every stroke
    this.rx = new Float64Array(MAXN); this.ry = new Float64Array(MAXN); this.rp = new Float64Array(MAXN);
    this.rt_ = new Float64Array(MAXN);
    this.sx = new Float64Array(MAXN); this.sy = new Float64Array(MAXN); this.sw = new Float64Array(MAXN);
    this.pe = new Float64Array(MAXN);
    if (o.tool) this.setTool(o.tool, true);
    this._attach();
    this.setStrokes(o.strokes || [], o.marks || [], true);
    if (o.background) this.setBackground(o.background);
    this._testHooks();
  }

  // ----- attaching, sizing, release -----
  _attach() {
    const h = this.host, v = shared();
    const s = h.style;
    if (getComputedStyle(h).position === 'static') s.position = 'relative';
    s.overflow = 'hidden'; s.touchAction = 'none'; s.userSelect = 'none'; s.webkitUserSelect = 'none';
    s.webkitTouchCallout = 'none';
    h.appendChild(v.bg); h.appendChild(v.ink); h.appendChild(v.live); h.appendChild(v.top);
    const on = (t, ev, fn, opt) => { t.addEventListener(ev, fn, opt); (this.off = this.off || []).push(() => t.removeEventListener(ev, fn, opt)); };
    const wrap = fn => e => { try { fn.call(this, e); } catch (err) { this.diag.errors++; this.lastError = String(err && err.stack || err); } };
    this._makeBar(on, wrap);
    this._h = {
      pointerdown: wrap(this._down), pointermove: wrap(this._move), pointerup: wrap(this._up),
      pointercancel: wrap(this._cancel), lostpointercapture: wrap(this._lost),
      wheel: wrap(this._wheel), contextmenu: e => { e.preventDefault(); },
      touchstart: wrap(this._touchPrevent), touchmove: wrap(this._touchPrevent),
    };
    for (const k of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel', 'lostpointercapture', 'contextmenu'])
      on(h, k, this._h[k]);
    on(h, 'wheel', this._h.wheel, { passive: false });
    on(h, 'touchstart', this._h.touchstart, { passive: false });
    on(h, 'touchmove', this._h.touchmove, { passive: false });
    const page = this.o.page || h;
    const gp = e => { e.preventDefault(); };
    on(page, 'gesturestart', gp); on(page, 'gesturechange', gp);
    // a tap anywhere outside the area ends the open stroke before the tap acts (3.4)
    on(document, 'pointerdown', wrap(e => { if (this.st && !h.contains(e.target)) this.endStroke('outside'); }), true);
    on(document, 'visibilitychange', wrap(() => { if (document.hidden) this.endStroke('hidden'); }));
    on(window, 'pagehide', wrap(() => this.endStroke('hidden')));
    on(window, 'resize', wrap(() => { this.endStroke('resize'); this.resize(); }));
    on(document, 'keydown', wrap(this._key));
    if (typeof ResizeObserver === 'function') {
      this.ro = new ResizeObserver(() => { try { this.resize(); } catch (e) { this.diag.errors++; } });
      this.ro.observe(h);
    }
    this._measure(true);
    this.view = { s: this.fit, ox: 0, oy: 0 };
    this._sizeCanvases();
    this._applyBg(); this._applyTransform();
  }

  _measure(first) {
    const h = this.host, aw = Math.max(1, h.clientWidth), ah = Math.max(1, h.clientHeight);
    const changed = aw !== this.aw || ah !== this.ah;
    this.aw = aw; this.ah = ah;
    const oldFit = this.fit;
    this.fit = Math.min(aw / this.sheet.w, ah / this.sheet.h);
    const r = h.getBoundingClientRect(); this.rl = r.left; this.rt = r.top;
    return { changed, oldFit };
  }

  _wantRatio() {
    const r = Math.min(window.devicePixelRatio || 1, 2), n = this.aw * r * this.ah * r;
    return n > K.MAX_PIXELS ? Math.sqrt(K.MAX_PIXELS / (this.aw * this.ah)) : r;
  }
  // The canvases for the area as it is now (this.view: how the sheet lies in it). What the ink's canvas
  // showed is kept, scaled, until its pieces are drawn anew; one that is large enough stays as it is.
  _sizeCanvases() {
    const v = shared(), aw = this.aw, ah = this.ah, want = this._wantRatio(), was = this.cx ? this.base : null;
    let had = null;
    this._leaveJob();
    const c = v.ink, e0 = Math.round(K.EDGE * want);
    const stays = this.cx && this.ratio === want && c.width >= Math.round(aw * want) + 2 * e0 && c.height >= Math.round(ah * want) + 2 * e0;
    if (was && was.any && !stays) {
      try {
        had = mkEl('canvas'); had.width = c.width; had.height = c.height;
        const hx = had.getContext('2d');
        if (hx) hx.drawImage(c, 0, 0); else had = null;
      } catch (e) { had = null; }
    }
    if (!stays) this.cx = null;
    this.lx = this.tx = null;
    for (const [r, edge] of stays ? [[want, 0]] : [[want, K.EDGE], [want, 0], [1, 0], [0.75, 0]]) {
      const pw = Math.max(1, Math.round(aw * r)), ph = Math.max(1, Math.round(ah * r)), e = Math.round(edge * r);
      let a = stays ? this.cx : null, b = null, t = null;
      try {
        if (!stays) { c.width = pw + 2 * e; c.height = ph + 2 * e; a = c.getContext('2d'); }
        v.live.width = pw; v.live.height = ph; b = v.live.getContext('2d');
        v.piece.width = v.piece.height = PIECE; t = v.piece.getContext('2d');
      } catch (x) { a = b = t = null; }
      if (a && b && t) { this.cx = a; this.lx = b; this.tx = t; this.ratio = r; break; }
      this.cx = null; this.diag.canvas_fail++;
    }
    if (!this.cx) { this.ratio = 1; c.width = c.height = v.live.width = v.live.height = v.piece.width = v.piece.height = 1; }
    else this.cx.imageSmoothingEnabled = false;            // (pieces and moves lie pixel on pixel)
    for (const x of [c, v.live]) { x.style.width = x.width / this.ratio + 'px'; x.style.height = x.height / this.ratio + 'px'; }
    this._clamp(this.view);
    this.lbase = { ...this.view };
    this._rebase(was, had || (stays ? c : null));
    if (had) release1(had);
  }

  resize() {
    if (this.dead) return;
    const m0 = { w: this.aw, h: this.ah }, ov = this.view, oldFit = this.fit;
    const cxs = this.aw ? ((this.aw / 2 - ov.ox) / ov.s) : 0, cys = ((this.ah / 2 - ov.oy) / ov.s);
    const m = this._measure();
    if (!m.changed) return;
    this._glideEnd(false);
    // a size change ends her stroke (3.4); the same pointer's next move starts a new one
    this.endStroke('resize');
    const rel = ov.s / oldFit;
    this.view = { s: this.fit * rel, ox: 0, oy: 0 };
    this.view.ox = this.aw / 2 - cxs * this.view.s; this.view.oy = this.ah / 2 - cys * this.view.s;
    this._sizeCanvases();
    this._applyBg(); this._applyTransform();
    this.redrawDue = true; this._sched();
    void m0;
  }

  release() {
    if (this.dead) return;
    this.endStroke('release');
    this.glide = null;
    this.dead = true;
    this.uncover();
    clearTimeout(this.quietT);
    for (const l of this.later.splice(0)) l.done(false);
    if (this.raf) { (window.cancelAnimationFrame || clearTimeout)(this.raf); this.raf = 0; }
    clearTimeout(this.wheelTimer); clearTimeout(this.pullTimer); this.pull = 0;
    for (const f of this.off || []) f();
    if (this.sb && this.sb.bar.parentNode) this.sb.bar.parentNode.removeChild(this.sb.bar);
    if (this.ro) this.ro.disconnect();
    const v = shared();
    this._leaveJob(); this.todo.clear();
    release1(v.ink); release1(v.live); release1(v.piece);
    for (const e of [v.ink, v.live, v.bg, v.top]) { e.style.transform = ''; if (e.parentNode) e.parentNode.removeChild(e); }
    while (v.top.lastChild) v.top.removeChild(v.top.lastChild);
    while (v.bg.lastChild && v.bg.lastChild !== v.bgImg) v.bg.removeChild(v.bg.lastChild);
    this.selection = null;
    this._clearBgImg();
    this.cx = this.lx = this.tx = null;
    if (V.active === this) V.active = null;
    // (Q43 (a) turned finger drawing off when a page closed; 2026-12-16 his ask: it is kept for every page)
  }

  // ----- strokes and marks -----
  _mkRec(s) {
    const pts = s.points, n = pts.length;
    const px = new Float32Array(n), py = new Float32Array(n), pp = new Float32Array(n), pt = new Float32Array(n);
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (let i = 0; i < n; i++) {
      const p = pts[i]; px[i] = p.x; py[i] = p.y; pp[i] = p.p; pt[i] = p.t;
      if (p.x < x0) x0 = p.x; if (p.x > x1) x1 = p.x; if (p.y < y0) y0 = p.y; if (p.y > y1) y1 = p.y;
    }
    const tape = s.tool === 'tape';
    const hl = s.tool === 'highlighter', tab = hl ? PALETTE.highlighter : PALETTE.pen;
    let W = tab.widths[s.width] != null ? tab.widths[s.width] : tab.widths[hl ? 0 : 1];
    const col = tab.colours[s.colour] != null ? tab.colours[s.colour] : tab.colours[0];
    if (tape) { W = 0; [x0, y0, x1, y1] = tapeBox(px[0], py[0], px[n - 1], py[n - 1], this.sheet); }
    return { s, hlc: s.hlc, n, px, py, pp, pt, W, col, hl, tape, peek: false, press: !!s.press && !hl && !tape, x0, y0, x1, y1, geo: null, geoKey: 0, path: null,
      erased: false, tmp: false };
  }
  _insert(rec) {
    const a = this.recs;
    if (!a.length || cmpStamp(a[a.length - 1].hlc, rec.hlc) <= 0) a.push(rec);
    else {
      let lo = 0, hi = a.length;
      while (lo < hi) { const m = (lo + hi) >> 1; if (cmpStamp(a[m].hlc, rec.hlc) <= 0) lo = m + 1; else hi = m; }
      a.splice(lo, 0, rec);
    }
    this.byId.set(rec.hlc, rec);
  }
  setStrokes(strokes, marks, quiet) {
    if (this.st && this.st.kind !== 'draw' && this.st.kind !== 'erase') this._dropStroke();
    const open = new Set(); for (const r of this.recs) if (r.tape && r.peek) open.add(r.hlc);
    this.selection = null;
    this._leaveJob(); this.todo.clear(); this.laid.length = 0;
    this.recs = []; this.byId = new Map(); this.marks = new Map();
    for (const s of strokes) if (s && s.points && s.points.length) this._insert(this._mkRec(s));
    for (const m of marks || []) this._applyMark(m);
    for (const id of open) { const r = this.byId.get(id); if (r && r.tape) r.peek = true; }
    this.count = (quiet && this.o.count != null) ? this.o.count : strokes.length;
    this.fullRedraw();
    if (!quiet) { this._selChanged(); this._tapesChanged(); }
  }
  // A picture of the whole sheet (an element w css px wide), laid over the ink until every piece of the ink that
  // shows has been drawn: a page turned to in the book is there at once, as it was seen beside the last one.
  cover(el, w) {
    const v = shared();
    this.uncover();
    if (!el || !(w > 0) || !this.host.contains(v.live)) return;
    const s = el.style;
    s.position = 'absolute'; s.left = '0'; s.top = '0'; s.margin = '0'; s.transformOrigin = '0 0'; s.pointerEvents = 'none';
    if (el.tagName === 'IMG') el.decoding = 'sync';        // (never a frame without it)
    this.host.insertBefore(el, v.live);
    this.cov = { el, k: this.sheet.w / w, at: performance.now() };
    this.cssDirty = true; this._sched();
  }
  uncover() { const c = this.cov; if (!c) return; this.cov = null; c.el.remove(); if (this.o.onUncover) this.o.onUncover(c.el); }
  // Work that can wait (pictures of this page and of those beside it): job.work(end) is called in frames that have
  // time left, until it says it is done. The promise: true then, false if the page closed first.
  aside(job) { return new Promise(done => { if (this.dead) { done(false); return; } this.later.push({ job, done }); this._sched(); }); }
  // a piece of the page laid over the sheet's background, under the ink (a label page's words)
  overlay(el) { const v = shared(); if (el && this.host.contains(v.bg)) v.bg.appendChild(el); }
  overlayTop(el) { const v = shared(); if (el && this.host.contains(v.top)) v.top.appendChild(el); }
  _applyMark(m) {
    const cur = this.marks.get(m.stroke);
    if (!cur || cmpStamp(m.hlc, cur.hlc) > 0) this.marks.set(m.stroke, { del: !!m.del, hlc: m.hlc });
    const r = this.byId.get(m.stroke);
    if (r) { const mm = this.marks.get(m.stroke), was = shown(r); r.erased = !!mm.del; if (shown(r) !== was) this._touch(r); }
  }
  _tab(rec) { return rec.hl ? PALETTE.highlighter : PALETTE.pen; }

  setTool(t, quiet) {
    if (!quiet) this.endStroke('tool');
    if (t.tool && t.tool !== this.tool) { if (this.selection) this.clearSelection(); this.tool = t.tool; }
    const k = this.tool === 'highlighter' ? 'highlighter' : 'pen';
    if (t.colour != null) this.sel[k].c = t.colour;
    if (t.width != null) this.sel[k].w = t.width;
  }
  setFinger(on, byHand) { this.finger = !!on; this.fingerHand = !!on && !!byHand; this._syncBar(); }     // an open stroke is not changed by it (3.2)
  // 2026-12-16 (his ask): a pen turns finger drawing off (not when she turned it on by hand on this page)
  _penOffFinger() { if (this.finger && !this.fingerHand) { this.finger = false; this._syncBar(); if (this.o.onFinger) this.o.onFinger(false); } }
  setBackground(b) {
    this.bgState = b || { kind: 'blank' };
    this._applyBg();
    this.fullRedraw();                                     // (the rules are drawn with the ink)
  }
  _clearBgImg() {
    const v = shared();
    if (v.bgImg.getAttribute('src')) v.bgImg.removeAttribute('src');
    v.bgImg.style.display = 'none';
    if (this._revoke) { try { URL.revokeObjectURL(this._revoke); } catch (e) { /* none */ } this._revoke = null; }
  }
  _applyBg() {
    const v = shared(), b = this.bgState;
    v.bg.style.width = this.sheet.w + 'px'; v.bg.style.height = this.sheet.h + 'px';
    v.top.style.width = this.sheet.w + 'px'; v.top.style.height = this.sheet.h + 'px';
    if (b.kind === 'img' && b.url) {
      v.bgImg.style.display = 'block'; v.bgImg.src = b.url;
      if (b.revoke) this._revoke = b.url;
      v.bg.style.backgroundColor = paperOf(b);
    } else { this._clearBgImg(); v.bg.style.backgroundColor = paperOf(b); }
    this._applyTransform();
  }

  // ----- view -----
  _clamp(v) {
    v.s = clamp(v.s, this.fit, this.fit * K.ZOOM_MAX);
    const shw = this.sheet.w * v.s, shh = this.sheet.h * v.s;
    // (the ends lie on whole pixels: a sheet at rest does, so its ink never has to be drawn again for a fraction of one)
    v.ox = shw >= this.aw ? clamp(v.ox, this._px(this.aw - shw), 0) : this._px((this.aw - shw) / 2);
    // brief 38: the room above and below the sheet (the note page's "page before" and "next page"
    // bands lie there); a sheet that fits with its room stays centred
    const rt = this.room.top, rb = this.room.bottom;
    if (rt || rb) v.oy = shh + rt + rb > this.ah ? clamp(v.oy, this._px(this.ah - shh - rb), this._px(rt)) : this._px((this.ah - shh) / 2);
    else v.oy = shh >= this.ah ? clamp(v.oy, this._px(this.ah - shh), 0) : this._px((this.ah - shh) / 2);
  }
  _px(x) { return Math.round(x * this.ratio) / this.ratio; }     // the nearest whole pixel
  // brief 38: the room in area pixels ({ top, bottom }); 0 is the sheet alone, as before
  setRoom(r) {
    this.room = { top: Math.max(0, +(r && r.top) || 0), bottom: Math.max(0, +(r && r.bottom) || 0) };
    this._clamp(this.view); this.cssDirty = true; this._sched();
  }
  // brief 48: the view came to rest after a move of hers (fingers up, the wheel quiet, the mouse up)
  _settle() { if (!this.dead && this.o.onSettle) { try { this.o.onSettle(); } catch (e) { this.diag.errors++; } } }
  // brief 48: the sheet as it looks, into ctx at k device px per sheet unit (a still copy of the page)
  paintInto(ctx, k) { this.painting(ctx, k).work(Infinity); }
  // The same, a little at a time (2026-12-23): work(end) paints until the clock says end; true: the picture is
  // whole. ok turns false if the page has changed since the first stroke of it. flat: tapes closed (a picture
  // that is kept never shows what a tape covers). img: the background's picture, if not the open page's own
  painting(ctx, k, flat, img) {
    const w = this.sheet.w, h = this.sheet.h, ver = this.ver;
    let list = null, i = 0, step = 0;
    const paint = end => {
      if (!step) {
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.fillStyle = paperOf(this.bgState); ctx.fillRect(0, 0, Math.ceil(w * k), Math.ceil(h * k));
        const v = V, im = img || (this.bgState.kind === 'img' && v.bgImg && v.bgImg.complete && v.bgImg.naturalWidth ? v.bgImg : null);
        if (im) { try { ctx.drawImage(im, 0, 0, w * k, h * k); } catch (e) { /* paper */ } }
        step = 1;
      }
      ctx.setTransform(k, 0, 0, k, 0, 0);
      if (step === 1) {
        if (this.o.decor) { ctx.save(); try { this.o.decor(ctx, k); } catch (e) { /* the page without its words */ } ctx.restore(); }
        step = 2; list = this._order(null);
        if (performance.now() >= end) return false;
      }
      while (i < list.length) {
        const r = list[i++];
        if (r) this._paint(ctx, r); else this._ruling(ctx, k, null);
        if (!(i & 3) && i < list.length && performance.now() >= end) return false;
      }
      return true;
    };
    const job = { ok: true, work: end => {
      if (this.ver !== ver) { job.ok = false; return true; }
      const was = this._flat;
      this._flat = !!flat; ctx.save();
      try { return paint(end); } finally { ctx.restore(); this._flat = was; }
    } };
    return job;
  }
  // a pull past the sheet's end and its room: only at the fit (not zoomed in past the width) and
  // never while a stroke or a tool is open; the host may say no (a popup, typing)
  _canPull() {
    return !this.st && this.view.s <= (this.aw / this.sheet.w) * 1.02 + 1e-9 && (!this.o.canPull || !!this.o.canPull());
  }
  // a vertical move of the view by dy; the part the clamp stops goes to the pull (when allow);
  // a move back takes the pull back first
  _panY(dy, allow) {
    let p = this.pull;
    if (p && dy && Math.sign(dy) !== Math.sign(p)) { const c = Math.sign(dy) * Math.min(Math.abs(dy), Math.abs(p)); p += c; dy -= c; }
    const before = this.view.oy;
    this.view.oy += dy; this._clamp(this.view);
    const extra = dy - (this.view.oy - before);
    if (!this._canPull()) p = 0; else if (allow) p += extra;
    this._setPull(p);
  }
  _setPull(p) {
    p = clamp(p, -400, 400);
    if (p === this.pull) return;
    this.pull = p;
    if (this.o.onPull) this.o.onPull(p, false, false);
  }
  // the fingers, the wheel or the mouse let go: the host opens the page or springs back
  _endPull(cancel) {
    const p = this.pull;
    clearTimeout(this.pullTimer); this.pullTimer = 0;
    if (!p) return;
    this.pull = 0;
    if (this.o.onPull) this.o.onPull(cancel || !this._canPull() ? 0 : p, true, !!cancel);
  }
  getView() { return { scale: this.view.s, ox: this.view.ox, oy: this.view.oy, fit: this.fit, max: this.fit * K.ZOOM_MAX, ratio: this.ratio }; }
  zoomAt(factor, ax, ay) {            // ax, ay in area coordinates
    this._glideEnd(false);
    const v = this.view, s0 = v.s;
    v.s = s0 * factor; this._clamp(v);
    const k = v.s / s0;
    v.ox = ax - (ax - v.ox) * k; v.oy = ay - (ay - v.oy) * k;
    this._clamp(v); this.cssDirty = true; this._sched();
  }
  panBy(dx, dy) { this._glideEnd(false); this.view.ox += dx; this.view.oy += dy; this._clamp(this.view); this.cssDirty = true; this._sched(); }
  fitView() { this._glideEnd(false); this.view = { s: this.fit, ox: 0, oy: 0 }; this._clamp(this.view); this.cssDirty = true; this.redrawDue = true; this._sched(); }
  settleView() { this.redrawDue = true; this._sched(); }   // ask for the full redraw after a script-driven move
  setView(v) { this._glideEnd(false); this.view = { s: v.scale, ox: v.ox, oy: v.oy }; this._clamp(this.view); this.cssDirty = true; this.redrawDue = true; this._sched(); }   // a view of getView() again
  // the view a page opens at: its canvas begins there, not at the fit
  openAt(v) { this.setView(v); if (!this._sameSize()) this._rebase(null, null); }
  // ----- the glide (his ask 2026-12-16: "preserved momentum" for the page scroll) -----
  // A flick of one or two fingers lets the page go on scrolling and slow down, as the iPad's own
  // pages do. _track() keeps where the view stood at each finger move (a pinch that zooms gives no
  // glide); _flick() at the fingers' release starts the glide from their last tenth of a second;
  // _glideFrame() moves the view each frame, and the glide ends at the sheet's end, when it is
  // slow, or when anything else touches the view (a finger, the pen, the wheel). A glide never
  // pulls to the next page (as a wheel burst that only reached the end on its way does not); the
  // full redraw and the settle (the book's turn to a page mostly in view) wait for its end.
  _track(fresh) {
    const now = performance.now(), v = this.view;
    if (fresh || !this.vel) this.vel = [];
    const a = this.vel;
    a.push({ t: now, ox: v.ox, oy: v.oy, s: v.s });
    while (a.length > 2 && now - a[0].t > K.GLIDE_WIN * 1.5) a.shift();
  }
  _flick() {
    const a = this.vel; this.vel = null;
    if (!a || a.length < 2) return false;
    const now = performance.now(), last = a[a.length - 1];
    if (now - last.t > K.GLIDE_LAST) return false;              // the fingers stopped before letting go
    let i = 0; while (i < a.length - 2 && last.t - a[i].t > K.GLIDE_WIN) i++;
    const f = a[i], dt = Math.max(16, now - f.t);
    if (Math.abs(last.s / f.s - 1) > 0.005) return false;       // a pinch that zooms: no glide
    let vx = (last.ox - f.ox) / dt, vy = (last.oy - f.oy) / dt;
    const sp = Math.hypot(vx, vy);
    // 2026-12-17 (his ask: a second flick while the page still glides "trips on itself and stops"): a
    // flick the same way as the glide its finger caught adds to that glide, as the iPad's pages do
    const cg = this.caughtGlide; this.caughtGlide = null;
    if (cg && now - cg.t < 900 && vx * cg.vx + vy * cg.vy > 0 && sp >= K.GLIDE_START * 0.5) {
      const kk = Math.pow(K.GLIDE_DECAY, Math.min(400, now - cg.t) * 0.5);
      vx += cg.vx * kk; vy += cg.vy * kk;
    }
    const sp2 = Math.hypot(vx, vy);
    if (sp2 < K.GLIDE_START) return false;
    if (sp2 > K.GLIDE_MAX) { vx *= K.GLIDE_MAX / sp2; vy *= K.GLIDE_MAX / sp2; }
    this.glide = { vx, vy, t: now };
    this._sched();
    return true;
  }
  _glideFrame() {
    const g = this.glide, v = this.view, now = performance.now();
    const dt = Math.min(64, Math.max(0, now - g.t)); g.t = now;
    const k = Math.pow(K.GLIDE_DECAY, dt), m = (k - 1) / Math.log(K.GLIDE_DECAY);   // the distance the falling speed covers in dt
    const wx = g.vx * m, wy = g.vy * m, ox = v.ox, oy = v.oy;
    v.ox += wx; this._clamp(v);
    this._panY(wy, false);
    // the sheet's end (or its side) stops the glide that way
    if (Math.abs(wx) > 0.05 && Math.abs(v.ox - ox) < 0.01) g.vx = 0;
    if (Math.abs(wy) > 0.05 && Math.abs(v.oy - oy) < 0.01) g.vy = 0;
    g.vx *= k; g.vy *= k;
    this.cssDirty = true;
    if (Math.hypot(g.vx, g.vy) < K.GLIDE_STOP) this._glideEnd(true);
    // 2026-12-17 (his ask): no turn of the book stops a glide: the host may turn to the next page
    // while it runs and the glide goes on there (glideFrom); the settle waits for it to die out
    else if (this.o.onGlide) { try { this.o.onGlide(); } catch (e) { this.diag.errors++; } }
  }
  // the glide running now ({ vx, vy } area px per ms) or null; glideFrom: a glide carried over from the page before
  glideNow() { return this.glide ? { vx: this.glide.vx, vy: this.glide.vy } : null; }
  // (holdGlide: the page is being left; its glide stops where it is, with no redraw, and the next page
  // carries it on from the same place, the time between counted: no step back at the turn)
  holdGlide() { const g = this.glide; this.glide = null; return g ? { vx: g.vx, vy: g.vy, t: performance.now() } : null; }
  glideFrom(g) {
    if (!g || !isFinite(g.vx) || !isFinite(g.vy) || Math.hypot(g.vx, g.vy) < K.GLIDE_STOP) return;
    const now = performance.now();
    this.glide = { vx: g.vx, vy: g.vy, t: isFinite(g.t) && g.t <= now ? g.t : now };
    this._sched();
  }
  // the glide is over (settle: it ran out by itself, the view is at rest); true if there was one
  _glideEnd(settle, caught) {
    if (!this.glide) return false;
    const g = this.glide;
    this.glide = null;
    // a finger that catches the glide: no full redraw now (it would hold up the move that follows);
    // the glide is kept for a flick that goes on the same way
    if (caught) { this.caughtGlide = { vx: g.vx, vy: g.vy, t: performance.now() }; return true; }
    this.redrawDue = true; this._sched();
    if (settle) this._settle();
    return true;
  }
  // ----- the scroll bar (his ask 2026-12-16: "when using draw with finger add a scroll wheel you can
  // interact with, the scroll with two fingers suck"): while one finger draws, a handle on the right
  // edge moves the page up and down (a drag of the handle; a tap above or below it: one screen).
  // It spans the sheet and its room (the page before and the next page of the book), so a drag to
  // its end reaches the next page, and the book turns to it on letting go as after any scroll.
  // Its own pointers never reach the drawing (stopped on the bar).
  _makeBar(on, wrap) {
    // his ask 2026-12-16: "a circle on a line" so it is plainly something to drag: a thin track the
    // height of the area, and a round knob (with up and down marks) on it
    const bar = document.createElement('div'), line = document.createElement('div'), thumb = document.createElement('div'), grip = document.createElement('div');
    bar.className = 'ink-scroll'; line.className = 'ink-scroll-line'; thumb.className = 'ink-scroll-thumb'; grip.className = 'ink-scroll-grip';
    bar.setAttribute('aria-hidden', 'true');
    Object.assign(bar.style, { position: 'absolute', top: '8px', bottom: '8px', right: '0', width: '48px', zIndex: '6', touchAction: 'none', display: 'none' });
    Object.assign(line.style, { position: 'absolute', top: '0', bottom: '0', right: '22px', width: '4px', borderRadius: '2px', background: 'rgba(120,136,162,0.55)', boxShadow: '0 0 0 1px rgba(255,255,255,0.6)' });
    Object.assign(thumb.style, { position: 'absolute', right: '0', width: '48px', top: '0', height: '48px', display: 'flex', alignItems: 'center', justifyContent: 'flex-end', cursor: 'grab' });
    Object.assign(grip.style, { width: '34px', height: '34px', marginRight: '7px', borderRadius: '50%', background: '#2f6fdf', boxShadow: '0 0 0 2.5px #fff, 0 2px 8px rgba(0,0,0,0.4)',
      display: 'flex', alignItems: 'center', justifyContent: 'center', transition: 'transform 0.12s' });
    grip.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M7.5 9.5 12 5l4.5 4.5M7.5 14.5 12 19l4.5-4.5"/></svg>';
    thumb.appendChild(grip); bar.appendChild(line); bar.appendChild(thumb);
    this.host.appendChild(bar);
    this.sb = { bar, thumb, grip, drag: null, top: 0, h: 48, track: 0 };
    const stop = e => { e.stopPropagation(); };
    on(bar, 'pointerdown', wrap(e => {
      stop(e); e.preventDefault();
      if (this.st || this.gest) return;
      this._glideEnd(false);
      const S = this.sb, r = bar.getBoundingClientRect(), y = e.clientY - r.top;
      if (y >= S.top && y <= S.top + S.h) {
        S.drag = { id: e.pointerId, y: e.clientY };
        try { bar.setPointerCapture(e.pointerId); } catch (x) { /* none */ }
        grip.style.transform = 'scale(1.15)';
      } else {   // a tap on the track: a screen toward it
        this.view.oy += (y < S.top ? 1 : -1) * this.ah * 0.85; this._clamp(this.view);
        this.cssDirty = true; this.redrawDue = true; this._sched(); this._settle();
      }
    }));
    on(bar, 'pointermove', wrap(e => {
      stop(e);
      const S = this.sb, d = S.drag;
      if (!d || d.id !== e.pointerId) return;
      const r = this._barRange(), free = S.track - S.h;
      if (!r || free <= 0) return;
      this.view.oy -= (e.clientY - d.y) * (r.max - r.min) / free; d.y = e.clientY;
      this._clamp(this.view); this.cssDirty = true; this._sched();
    }));
    const end = wrap(e => {
      stop(e);
      const S = this.sb;
      if (!S.drag || S.drag.id !== e.pointerId) return;
      S.drag = null; grip.style.transform = '';
      this.redrawDue = true; this._sched(); this._settle();
    });
    for (const k of ['pointerup', 'pointercancel', 'lostpointercapture']) on(bar, k, end);
  }
  // the view's top (oy) at the top of the sheet's room and at its foot; null when all of it fits
  _barRange() {
    const shh = this.sheet.h * this.view.s, rt = this.room.top, rb = this.room.bottom;
    if (shh + rt + rb <= this.ah + 0.5) return null;
    return { min: this.ah - shh - rb, max: rt };
  }
  _syncBar() {
    const S = this.sb;
    if (!S) return;
    const r = this.finger ? this._barRange() : null;
    S.bar.style.display = r ? '' : 'none';
    if (!r) return;
    const track = Math.max(0, this.ah - 16);
    const h = Math.min(track, 48);   // the knob: one size, wherever the page is
    const f = clamp((r.max - this.view.oy) / (r.max - r.min), 0, 1);
    S.track = track; S.h = h; S.top = f * (track - h);
    S.thumb.style.height = h + 'px';
    S.thumb.style.transform = 'translateY(' + S.top + 'px)';
  }
  _applyTransform() {
    const v = shared(), a = this.view, b = this.base, l = this.lbase;
    const k = a.s / b.s, kl = a.s / l.s;
    lay(v.ink, a.ox - b.x / b.r * k, a.oy - b.y / b.r * k, k);
    const mv = this.st && (this.st.kind === 'move' || (this.st.kind === 'text' && this.st.recs && this.st.recs.length)) ? this.st : null;
    lay(v.live, a.ox - l.ox * kl + (mv ? mv.dx * a.s : 0), a.oy - l.oy * kl + (mv ? mv.dy * a.s : 0), kl);
    v.bg.style.transform = v.top.style.transform = 'translate(' + a.ox + 'px,' + a.oy + 'px) scale(' + a.s + ')';
    if (this.cov) lay(this.cov.el, a.ox, a.oy, a.s * this.cov.k);
    this.cssDirty = false;
    this._syncBar();
    if (this.o.onView) this.o.onView({ s: a.s, ox: a.ox, oy: a.oy, w: this.sheet.w * a.s, h: this.sheet.h * a.s, aw: this.aw, ah: this.ah });
  }

  // ----- the frame loop: all drawing happens here, once per animation frame (3.1) -----
  _sched() {
    if (this.raf || this.dead) return;
    const f = t => this._frame(t);
    this.raf = (window.requestAnimationFrame ? window.requestAnimationFrame(f) : setTimeout(f, 16));
  }
  _frame(at) {
    this.raf = 0;
    if (this.dead) return;
    // a frame that came late while the ink was drawn beside a move: less of the next ones is taken for it
    const gap = at - this.frameAt; this.frameAt = at;
    if (this.drew && gap < 200) this.share = gap > 25 ? Math.max(0.35, this.share * 0.7) : Math.min(1, this.share + 0.04);
    this.drew = false;
    try {
      if (this.stall) { const e = performance.now() + this.stall; while (performance.now() < e) { /* busy */ } }
      const st = this.st;
      if (st && st.kind === 'draw') { this._holdCheck(st); if (st.shape) this._shapeFrame(st); else this._liveFrame(); }
      else if (st && st.kind === 'erase') this._eraseFrame();
      else if (st) this._toolFrame(st);
      if (this.glide && !this.st && !this.gest) this._glideFrame();
      const moves = !!(this.gest || this.pdrag || this.wheelTimer || this.glide);
      if (this.redrawDue && !this.st && !moves) this._rest(); else this._follow();
      if (this.cssDirty) this._applyTransform();
      const busy = moves || !!(this.sb && this.sb.drag), t0 = performance.now();
      const ms = this.st ? (this.st.kind === 'erase' ? K.DRAW_ERASE : K.DRAW_STROKE * this.share) : busy ? K.DRAW_MOVE * this.share : K.DRAW_REST;
      // (while a pinch changes the size nothing is drawn: it would be drawn for a size that is gone)
      if ((this.todo.size || this.job) && this._sameSize()) { this._draw(ms); this.drew = busy || !!this.st; }
      if (this.cov && (this.st || this._there() || t0 - this.cov.at > 3000)) this.uncover();
      if (this.later.length && !this.st && !this.todo.size && !this.job && performance.now() - t0 < ms - 1) { this._asideWork(t0 + ms); this.drew = busy; }
    } catch (e) { this.diag.errors++; this.lastError = String(e && e.stack || e); }
    if (this.st || this.gest || this.redrawDue || this.cssDirty || this.glide || this.todo.size || this.job || this.later.length) this._sched();
    else if (this.o.onQuiet) { clearTimeout(this.quietT); this.quietT = setTimeout(() => { if (!this.dead && !this.raf) this.o.onQuiet(); }, K.QUIET); }
  }
  // is all that shows of the sheet there: its background's picture and every piece of its ink?
  _there() {
    const j = this.job, b = this.bgState;
    if (!this.cx) return true;
    if (!this._sameSize() || (b.kind === 'img' && b.url && !V.bgImg.complete)) return false;
    const see = this._see();
    return !this.todo.shows(see) && !(j && j.p[0] < see[2] && j.p[2] > see[0] && j.p[1] < see[3] && j.p[3] > see[1]);
  }
  _asideWork(end) {
    const l = this.later[0];
    let done = true;
    try { done = l.job.work(end); }
    catch (e) { l.job.ok = false; this.diag.errors++; this.lastError = String(e && e.stack || e); }
    if (done) { this.later.shift(); l.done(true); }
  }

  // ----- geometry of a finished stroke (3.5), cached per stroke -----
  _geo(rec) {
    const key = this.speedThin ? 2 : 1;
    if (rec.geo && rec.geoKey === key) return rec.geo;
    const n = rec.n, W = rec.W, usePress = rec.press;
    // REVIEW 2026-12-08: the finished line follows the stored points themselves. The streamline of 3.5
    // step 1 is not run on them (they are thinned, so it pulled every corner half-way back to the
    // point before: an L came out as a slanted curve). Instead each corner is rounded by at most
    // K.CORNER_DEV sheet units: gentle turns keep the old soft curve, sharp turns stay sharp.
    const wd = new Float32Array(n);
    let pe = rec.pp[0], v = 0;
    const thinSpeed = this.speedThin && !usePress && !rec.hl;
    for (let i = 0; i < n; i++) {
      if (i > 0) {
        pe += K.PRESSURE_EASE * (rec.pp[i] - pe);
        if (thinSpeed) {
          const dt = Math.max(1, rec.pt[i] - rec.pt[i - 1]);
          const sp = Math.hypot(rec.px[i] - rec.px[i - 1], rec.py[i] - rec.py[i - 1]) / dt;
          v += K.SPEED_EASE * (sp - v);
        }
      }
      wd[i] = usePress ? W * 1.5 * (K.P_LOW + K.P_SPAN * pe)
        : thinSpeed ? W * (1 - K.THIN_MAX * Math.min(1, v / K.V_REF)) : W;
    }
    // MIN_GAP: skip points too close to the last kept one (never the last)
    const vx = [], vy = [], vw = [];
    for (let i = 0; i < n; i++) {
      if (i === 0 || i === n - 1 || Math.hypot(rec.px[i] - vx[vx.length - 1], rec.py[i] - vy[vy.length - 1]) >= K.MIN_GAP) {
        vx.push(rec.px[i]); vy.push(rec.py[i]); vw.push(wd[i]);
      }
    }
    // the guide points of the curve: the kept points, plus points on long segments that hold a corner's rounding near the corner
    const m0 = vx.length, kx = [], ky = [], kw = [], jn = [];
    if (m0 <= 2) { for (let i = 0; i < m0; i++) { kx.push(vx[i]); ky.push(vy[i]); kw.push(vw[i]); } }
    else {
      const len = new Float64Array(m0 - 1), ca = new Float64Array(m0), cb = new Float64Array(m0);
      for (let i = 0; i < m0 - 1; i++) len[i] = Math.hypot(vx[i + 1] - vx[i], vy[i + 1] - vy[i]);
      for (let i = 1; i < m0 - 1; i++) {
        const l0 = len[i - 1], l1 = len[i];
        let c = 1e9, turn = 0;
        if (l0 > 1e-9 && l1 > 1e-9) {
          const dot = ((vx[i] - vx[i - 1]) * (vx[i + 1] - vx[i]) + (vy[i] - vy[i - 1]) * (vy[i + 1] - vy[i])) / (l0 * l1);
          turn = Math.acos(Math.max(-1, Math.min(1, dot)));
          c = 2 * K.CORNER_DEV / Math.max(1e-6, Math.sin(turn / 2));
        }
        ca[i] = Math.min(l0 / 2, c); cb[i] = Math.min(l1 / 2, c);
        if (turn > K.JOIN_TURN) jn.push(i);
      }
      const put = (i, d) => {   // a point on segment i, d units from its start
        const l = len[i], u = l > 1e-9 ? d / l : 0;
        kx.push(vx[i] + (vx[i + 1] - vx[i]) * u); ky.push(vy[i] + (vy[i + 1] - vy[i]) * u); kw.push(vw[i] + (vw[i + 1] - vw[i]) * u);
      };
      const jat = new Int32Array(m0);
      for (let i = 0; i < m0; i++) {
        jat[i] = kx.length; kx.push(vx[i]); ky.push(vy[i]); kw.push(vw[i]);
        if (i === m0 - 1) break;
        const l = len[i], e = 0.01, b = i > 0 ? cb[i] : 0, a = i + 1 < m0 - 1 ? ca[i + 1] : 0;
        if (i === 0) { if (2 * a < l - e) put(i, l - 2 * a); }
        else if (i + 1 === m0 - 1) { if (2 * b < l - e) put(i, 2 * b); }
        else if (a >= l / 2 - e && b >= l / 2 - e) { /* both soft: nothing */ }
        else if (2 * a + 2 * b <= l - e) { put(i, 2 * b); put(i, l - 2 * a); }
        else put(i, l * b / (a + b));
      }
      for (let k = 0; k < jn.length; k++) jn[k] = jat[jn[k]];
    }
    const m = kx.length, Lx = new Float64Array(m), Ly = new Float64Array(m), Rx = new Float64Array(m), Ry = new Float64Array(m);
    let nx = 0, ny = 1;
    for (let i = 0; i < m; i++) {
      const a = i > 0 ? i - 1 : i, b = i < m - 1 ? i + 1 : i;
      const dx = kx[b] - kx[a], dy = ky[b] - ky[a], l = Math.hypot(dx, dy);
      if (l > 1e-9) { nx = -dy / l; ny = dx / l; }
      Lx[i] = kx[i] + nx * kw[i] / 2; Ly[i] = ky[i] + ny * kw[i] / 2;
      Rx[i] = kx[i] - nx * kw[i] / 2; Ry[i] = ky[i] - ny * kw[i] / 2;
    }
    // a sharp corner's round join sits on the curve itself (not on the stored point), so it never sticks out
    const jx = [], jy = [], jw = [];
    for (let k = 0; k < jn.length; k++) { const i = jn[k]; jx.push((kx[i - 1] + 6 * kx[i] + kx[i + 1]) / 8); jy.push((ky[i - 1] + 6 * ky[i] + ky[i + 1]) / 8); jw.push(kw[i]); }
    rec.geo = { m, x: kx, y: ky, w: kw, Lx, Ly, Rx, Ry, jx, jy, jw }; rec.geoKey = key;
    return rec.geo;
  }
  _path(ctx, g) { ctx.beginPath(); this._trace(ctx, g); }
  _trace(ctx, g) {                                         // (ctx: a canvas's or a Path2D)
    const { m, x, y, w, Lx, Ly, Rx, Ry, jx, jy, jw } = g;
    if (m === 1) { ctx.arc(x[0], y[0], w[0] / 2, 0, TAU); return; }
    ctx.moveTo(Lx[0], Ly[0]);
    if (m > 2) ctx.lineTo((Lx[0] + Lx[1]) / 2, (Ly[0] + Ly[1]) / 2);
    for (let i = 1; i < m - 1; i++) ctx.quadraticCurveTo(Lx[i], Ly[i], (Lx[i] + Lx[i + 1]) / 2, (Ly[i] + Ly[i + 1]) / 2);
    ctx.lineTo(Lx[m - 1], Ly[m - 1]);
    ctx.lineTo(Rx[m - 1], Ry[m - 1]);
    for (let i = m - 2; i >= 1; i--) ctx.quadraticCurveTo(Rx[i], Ry[i], (Rx[i] + Rx[i - 1]) / 2, (Ry[i] + Ry[i - 1]) / 2);
    ctx.lineTo(Rx[0], Ry[0]);
    ctx.closePath();
    // full circles at both ends, wound like the body (anticlockwise on screen) so nonzero fill never leaves a hole
    ctx.moveTo(x[0] + w[0] / 2, y[0]); ctx.arc(x[0], y[0], w[0] / 2, 0, TAU, true);
    ctx.moveTo(x[m - 1] + w[m - 1] / 2, y[m - 1]); ctx.arc(x[m - 1], y[m - 1], w[m - 1] / 2, 0, TAU, true);
    // and at each sharp corner: a round join (REVIEW 2026-12-08)
    for (let k = 0; k < jx.length; k++) { ctx.moveTo(jx[k] + jw[k] / 2, jy[k]); ctx.arc(jx[k], jy[k], jw[k] / 2, 0, TAU, true); }
  }
  _paintTape(ctx, r) {
    const x = r.x0, y = r.y0, w = r.x1 - r.x0, h = r.y1 - r.y0;
    ctx.save();
    if (r.peek && !this._flat) {                          // opened: only its edge shows
      ctx.strokeStyle = K.TAPE_LINE; ctx.lineWidth = 1.5; ctx.setLineDash([6, 4]);
      ctx.strokeRect(x + 0.75, y + 0.75, w - 1.5, h - 1.5);
    } else {
      ctx.fillStyle = K.TAPE_FILL; ctx.fillRect(x, y, w, h);
      ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
      ctx.strokeStyle = K.TAPE_LINE; ctx.lineWidth = 3; ctx.globalAlpha = 0.5;
      ctx.beginPath();
      for (let d = -h; d < w; d += 14) { ctx.moveTo(x + d, y + h); ctx.lineTo(x + d + h, y); }
      ctx.stroke();
    }
    ctx.restore();
  }
  // keep: the stroke will be drawn again (a piece of the open page): its outline is kept as the browser's own path
  _paint(ctx, rec, keep, alpha = 1) {
    if (rec.tape) { this._paintTape(ctx, rec); return; }
    ctx.fillStyle = rec.col;
    ctx.globalAlpha = (rec.hl ? K.HL_ALPHA : 1) * alpha;
    if (keep && !rec.path && typeof Path2D === 'function') { rec.path = new Path2D(); this._trace(rec.path, this._geo(rec)); rec.geo = null; }
    if (rec.path) ctx.fill(rec.path);
    else { this._path(ctx, this._geo(rec)); ctx.fill(); }
    ctx.globalAlpha = 1;
  }
  _ruled() { const k = this.bgState.kind; return k === 'lined' || k === 'grid' || k === 'dots' || k === 'cornell'; }
  _ruling(ctx, scale, box) {                               // box: only the rules that cross it
    if (!this._ruled()) return;
    const k = this.bgState.kind, w = this.sheet.w, h = this.sheet.h;
    const X0 = box ? box[0] - 3 : -1, Y0 = box ? box[1] - 3 : -1, X1 = box ? box[2] + 3 : w + 1, Y1 = box ? box[3] + 3 : h + 1;
    const from1 = v => Math.max(1, Math.ceil(v / K.RULE_STEP)) * K.RULE_STEP;     // the first rule at v or after it
    ctx.save();
    // a picture on the page covers the rules under it (the host's ruleHoles: [ [ x0, y0, x1, y1 ], ... ]);
    // each rule is drawn in the pieces no picture covers (pictures may overlap one another)
    const holes = this.o.ruleHoles ? this.o.ruleHoles() || [] : [];
    const line = ( at, len, across ) => {
      // across(r) -> [ lo, hi ] of the hole along the line, or null when the hole misses it
      const cut = [];
      for ( const r of holes ) { const c = across( r ); if ( c ) cut.push( c ); }
      cut.sort( ( a, b ) => a[0] - b[0] );
      let from = 0;
      for ( const c of cut ) { if ( c[0] > from ) at( from, c[0] ); from = Math.max( from, c[1] ); }
      if ( from < len ) at( from, len );
    };
    // dots: a dot where the grid's lines would cross (a picture or a sticky note covers them too)
    if (k === 'dots') {
      const covered = (x, y) => holes.some(r => x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3]);
      ctx.fillStyle = '#aeb8c6';
      const d = Math.max(1.1, 1.4 / Math.max(0.5, scale)) ;
      for (let y = from1(Y0); y <= h && y <= Y1; y += K.RULE_STEP) for (let x = from1(X0); x <= w && x <= X1; x += K.RULE_STEP) if (!covered(x, y)) ctx.fillRect(x - d / 2, y - d / 2, d, d);
      ctx.restore();
      return;
    }
    ctx.strokeStyle = K.RULE; ctx.lineWidth = 1 / scale;
    ctx.beginPath();
    for (let y = Math.max(K.RULE_TOP, from1(Y0)); y <= h && y <= Y1; y += K.RULE_STEP) line( ( a, b ) => { ctx.moveTo(a, y); ctx.lineTo(b, y); }, w, ( r ) => ( y >= r[1] && y <= r[3] ? [ r[0], r[2] ] : null ) );
    if (k === 'grid') for (let x = from1(X0); x <= w && x <= X1; x += K.RULE_STEP) line( ( a, b ) => { ctx.moveTo(x, a); ctx.lineTo(x, b); }, h, ( r ) => ( x >= r[0] && x <= r[2] ? [ r[1], r[3] ] : null ) );
    ctx.stroke();
    // Cornell: a cue column on the left and a summary band at the foot, in the margin's red
    if (k === 'cornell') {
      const cx = Math.round(w * 0.3), sy = Math.round(h - Math.max(5, Math.round(h * 0.2 / K.RULE_STEP)) * K.RULE_STEP);
      ctx.strokeStyle = '#e0a0a0'; ctx.lineWidth = 1.5 / scale;
      ctx.beginPath();
      line( ( a, b ) => { ctx.moveTo(cx, a); ctx.lineTo(cx, b); }, sy, ( r ) => ( cx >= r[0] && cx <= r[2] ? [ r[1], r[3] ] : null ) );
      line( ( a, b ) => { ctx.moveTo(a, sy); ctx.lineTo(b, sy); }, w, ( r ) => ( sy >= r[1] && sy <= r[3] ? [ r[0], r[2] ] : null ) );
      ctx.stroke();
    }
    ctx.restore();
  }
  // what lies in a box of the sheet (sheet units; null: everywhere), in the order it is drawn; null in the
  // list: the page's rules
  _order(box) {
    const rs = this.recs, out = [];
    const vis = r => shown(r) && (!box || (r.x1 + r.W >= box[0] && r.x0 - r.W <= box[2] && r.y1 + r.W >= box[1] && r.y0 - r.W <= box[3]));
    // GLITCH FIX 2026-12-08: highlighters newest first, so a newer one lies UNDER the older ones, exactly as
    // a finished highlighter is put onto the page (destination-over) and as its live stroke shows (under the ink layer)
    for (let i = rs.length - 1; i >= 0; i--) { const r = rs[i]; if (r.hl && vis(r)) out.push(r); }
    out.push(null);
    let tapes = 0;
    for (let i = 0; i < rs.length; i++) { const r = rs[i]; if (r.tape) tapes++; else if (!r.hl && vis(r)) out.push(r); }
    // the tapes lie over all ink
    if (tapes) for (let i = 0; i < rs.length; i++) { const r = rs[i]; if (r.tape && vis(r)) out.push(r); }
    return out;
  }
  // everything in order into ctx (transform already set); box = sheet-unit window or null
  _paintAll(ctx, box, scale) {
    for (const r of this._order(box)) { if (r) this._paint(ctx, r); else this._ruling(ctx, scale, box); }
  }
  // the live canvas is drawn for the view it was last empty at
  _setT(lx) { const r = this.ratio, v = this.lbase; lx.setTransform(r * v.s, 0, 0, r * v.s, r * v.ox, r * v.oy); }

  // ----- the ink's canvas, drawn piece by piece (2026-12-23) -----
  // this.todo: what is not right on it; this.job: the piece at work, drawn aside on the small canvas and
  // laid in its place when it is whole. No frame spends more than a few milliseconds here (_frame).

  // everything is drawn again, piece by piece; what stands there stays until then
  fullRedraw() {
    this.ver++;
    this._leaveJob();
    this.todo.all();
    this.redrawDue = true; this._sched();
  }
  // boxes of the sheet drawn again (the host: a picture moved, and the rules under it with it)
  redrawBoxes(list) { for (const b of list) this._stale(b); }
  // something of the host's on the sheet looks different (its text, its pictures)
  changed() { this.ver++; this._sched(); }
  // one box of the sheet (sheet units)
  _stale(b) {
    this.ver++;
    if (!this.cx) return;
    const B = this.base, k = B.s * B.r;
    const x0 = Math.floor(b[0] * k + B.x) - 1, y0 = Math.floor(b[1] * k + B.y) - 1, x1 = Math.ceil(b[2] * k + B.x) + 1, y1 = Math.ceil(b[3] * k + B.y) + 1;
    this._freeJob(x0, y0, x1, y1);
    this.todo.add(x0, y0, x1, y1);
    this._sched();
  }
  // a stroke came, went or looks different now
  _touch(rec) { this._again(rec); this._sortLaid(); }
  _again(rec) { const m = rec.W + 2; this._stale([rec.x0 - m, rec.y0 - m, rec.x1 + m, rec.y1 + m]); }
  // what was only laid on top of a tape, or under the ink (_put), is drawn again in its right order
  _sortLaid() {
    if (!this.laid.length) return;
    const l = this.laid; this.laid = [];
    for (const r of l) if (shown(r)) this._again(r);
  }
  // a stroke that is there now: onto the ink at once, over the rest (a highlighter under it)
  _lay(rec) {
    const cx = this.cx, b = this.base, k = b.s * b.r, m = rec.W + 2;
    this.ver++;
    if (!cx) return;
    this._freeJob((rec.x0 - m) * k + b.x, (rec.y0 - m) * k + b.y, (rec.x1 + m) * k + b.x, (rec.y1 + m) * k + b.y);
    try {
      cx.save();
      cx.setTransform(k, 0, 0, k, b.x, b.y);
      cx.beginPath(); cx.rect(0, 0, this.sheet.w, this.sheet.h); cx.clip();
      if (rec.hl) cx.globalCompositeOperation = 'destination-over';
      this._paint(cx, rec, true);
      cx.restore();
      b.any = true;
    } catch (x) { this.diag.errors++; try { cx.restore(); } catch (y) { /* none */ } }
  }
  // a stroke just made. Where it lies over a tape, or is a highlighter (its mix), it is drawn again in its right
  // order when the view next comes to rest or another stroke changes
  _put(rec) {
    this._lay(rec);
    if (rec.hl || !rec.tape && this.recs.some(r => r.tape && shown(r) && r.x1 >= rec.x0 && r.x0 <= rec.x1 && r.y1 >= rec.y0 && r.y0 <= rec.y1)) this.laid.push(rec);
  }
  // strokes put back or put elsewhere: there at once, and in their right order as soon as their pieces are drawn
  _show(recs) { for (const r of recs) { this._lay(r); this._touch(r); } }

  // how the area lies on the ink's canvas (canvas pixels)
  _see() {
    const v = this.view, b = this.base, k = b.s * b.r / v.s;
    return [b.x - v.ox * k, b.y - v.oy * k, b.x + (this.aw - v.ox) * k, b.y + (this.ah - v.oy) * k];
  }
  _sameSize() { return Math.abs(this.view.s / this.base.s - 1) < 1e-9; }

  // The view stands still. It goes to the nearest whole pixel; after a zoom the ink starts again at the new size.
  _rest() {
    this.redrawDue = false;
    const v = this.view;
    v.ox = this._px(v.ox); v.oy = this._px(v.oy);
    this._sortLaid();
    if (this._sameSize()) this._follow(); else this._rebase(this.base, this.cx && this.cx.canvas);
    this._applyTransform();
    if (this.selection && !this.st) { this._drawSelection(); this._selChanged(); }
  }
  // The ink's canvas starts again for the view as it stands. What a canvas (from, drawn for was) showed is laid where
  // it belongs now, soft if the zoom changed, and stays until each piece has been drawn.
  _rebase(was, from) {
    const cx = this.cx, v = this.view, r = this.ratio, W = cx ? cx.canvas.width : 1, H = cx ? cx.canvas.height : 1;
    this._leaveJob();
    const b = this.base = { s: v.s, r, any: false,
      x: place(v.ox * r, this.sheet.w * v.s * r, this.aw * r, W), y: place(v.oy * r, this.sheet.h * v.s * r, this.ah * r, H) };
    this.todo.reset(W, H);
    this.cssDirty = true; this._sched();
    if (!cx) return;
    cx.setTransform(1, 0, 0, 1, 0, 0);
    if (!from || !was || !was.any) { cx.clearRect(0, 0, W, H); return; }
    const k = (b.s * b.r) / (was.s * was.r);
    cx.imageSmoothingEnabled = true;
    cx.globalCompositeOperation = 'copy';
    cx.drawImage(from, b.x - was.x * k, b.y - was.y * k, from.width * k, from.height * k);
    cx.globalCompositeOperation = 'source-over';
    cx.imageSmoothingEnabled = false;
    b.any = true;
  }
  // The page moved, at the same size: before an end of the canvas comes into view its picture is moved along by
  // whole pixels, and the strip that is free then is drawn.
  _follow() {
    const cx = this.cx, v = this.view, b = this.base, r = b.r;
    if (!cx || !this._sameSize()) return;
    const W = cx.canvas.width, H = cx.canvas.height;
    const dx = slip(b.x, v.ox * r, this.sheet.w * b.s * r, this.aw * r, W), dy = slip(b.y, v.oy * r, this.sheet.h * b.s * r, this.ah * r, H);
    if (!dx && !dy) return;
    b.x += dx; b.y += dy;
    if (b.any) {
      cx.setTransform(1, 0, 0, 1, 0, 0);
      cx.globalCompositeOperation = 'copy';
      cx.drawImage(cx.canvas, dx, dy);
      cx.globalCompositeOperation = 'source-over';
    }
    this.todo.move(dx, dy);
    const j = this.job;
    if (j) {
      const p = j.p;
      p[0] += dx; p[1] += dy; p[2] += dx; p[3] += dy;
      if (p[0] < 0 || p[1] < 0 || p[2] > W || p[3] > H) this._leaveJob(true);
    }
    this.cssDirty = true;
  }

  // draw what is not right, for ms milliseconds (only: no more than what shows)
  _draw(ms, only) {
    if (!this.cx) { this.todo.clear(); return; }
    const t0 = performance.now(), end = t0 + ms, see = this._see();
    do {
      if (!this.job) { const p = this.todo.next(see, only); if (!p) break; this._takeJob(p); }
    } while (this._work(end) && performance.now() < end);
    this.lastRedrawMs = performance.now() - t0;
  }
  _takeJob(p) {
    const b = this.base, k = b.s * b.r;
    const box = [(p[0] - 2 - b.x) / k, (p[1] - 2 - b.y) / k, (p[2] + 2 - b.x) / k, (p[3] + 2 - b.y) / k];
    this.job = { p, box, list: this._order(box), i: 0, on: false };
  }
  // the piece at work: true when it is done, false when the time was up first
  _work(end) {
    const j = this.job, p = j.p, b = this.base, k = b.s * b.r, tx = this.tx, cx = this.cx, w = p[2] - p[0], h = p[3] - p[1];
    const empty = j.list.length === 1 && !this._ruled();
    if (!empty) {
      if (!j.on) {
        j.on = true;
        tx.setTransform(1, 0, 0, 1, 0, 0); tx.clearRect(0, 0, PIECE, PIECE);
        tx.save();
        tx.setTransform(k, 0, 0, k, b.x - p[0], b.y - p[1]);
        tx.beginPath(); tx.rect(0, 0, this.sheet.w, this.sheet.h); tx.clip();
      }
      while (j.i < j.list.length) {
        const r = j.list[j.i++];
        if (r) this._paint(tx, r, true); else this._ruling(tx, k, j.box);
        if (!(j.i & 3) && j.i < j.list.length && performance.now() >= end) return false;
      }
      tx.restore();
    }
    this.job = null;
    cx.setTransform(1, 0, 0, 1, 0, 0);
    cx.clearRect(p[0], p[1], w, h);
    if (!empty) cx.drawImage(tx.canvas, 0, 0, w, h, p[0], p[1], w, h);
    b.any = true;
    return true;
  }
  // the piece at work is given up (back: it is still to be drawn)
  _leaveJob(back) {
    const j = this.job;
    if (!j) return;
    this.job = null;
    if (j.on && this.tx) this.tx.restore();
    if (back) this.todo.add(j.p[0], j.p[1], j.p[2], j.p[3]);
  }
  // something changes in this rectangle of the canvas: a piece at work there begins again
  _freeJob(x0, y0, x1, y1) {
    const j = this.job;
    if (j && j.p[0] < x1 && j.p[2] > x0 && j.p[1] < y1 && j.p[3] > y0) this._leaveJob(true);
  }

  // ----- thumbnails and pictures: the sheet alone, on the short-lived canvas (3.10, 3.12) -----
  snapshot(maxLong, type, quality) {
    const v = shared(), k = Math.min(1, (maxLong || 480) / Math.max(this.sheet.w, this.sheet.h)) || 1;
    const w = Math.max(1, Math.round(this.sheet.w * k)), h = Math.max(1, Math.round(this.sheet.h * k));
    v.short.width = w; v.short.height = h; v.shortLive = 1;
    let url = '';
    try {
      const c = v.short.getContext('2d');
      this.painting(c, k, true).work(Infinity);
      url = v.short.toDataURL(type || 'image/jpeg', quality == null ? 0.8 : quality);
    } finally { release1(v.short); v.shortLive = 0; }
    return url;
  }

  canvases() {
    const v = shared(), out = [];
    for (const c of [v.ink, v.live]) out.push({ id: c.id, w: c.width, h: c.height, attached: !!c.parentNode });
    return { canvases: out, piece: v.piece.width, short: v.shortLive, shortSize: [v.short.width, v.short.height] };
  }

  // ----- input: Pointer Events (3.1 to 3.4) -----
  _time(e) { return e && e.timeStamp != null ? e.timeStamp : performance.now(); }
  _own(e) { return !!(this.o.ownsEvent && e && e.target && this.o.ownsEvent(e)); }   // a text box being typed in
  _touchPrevent(e) {
    const l = e.changedTouches;
    if (!l || this._own(e)) return;
    for (let i = 0; i < l.length; i++) if (l[i].touchType === 'stylus') { e.preventDefault(); return; }
  }
  _key(e) {
    const t = e.target, tag = t && t.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (t && t.isContentEditable)) return;
    if ((e.key === 'Delete' || e.key === 'Backspace') && this.selection) { e.preventDefault(); this.deleteSelection(); return; }
    if (!(e.ctrlKey || e.metaKey)) return;
    const k = (e.key || '').toLowerCase();
    if (k === 'z' && !e.shiftKey) { e.preventDefault(); this.undo(); }
    else if (k === 'y' || (k === 'z' && e.shiftKey)) { e.preventDefault(); this.redo(); }
  }
  _toSheet(cx, cy) { const v = this.view; return [(cx - this.rl - v.ox) / v.s, (cy - this.rt - v.oy) / v.s]; }
  _inSheet(x, y) { return x >= 0 && y >= 0 && x <= this.sheet.w && y <= this.sheet.h; }
  _live() { return [...this.ptr.values()].filter(p => p.type === 'touch' && (p.role === 'free' || p.role === 'draw')); }

  _down(e) {
    this.lastTouch = performance.now(); // (the host waits for a quiet moment for its slower work)
    // a finger, the pen or the mouse on the page catches a glide (a finger that catches it is no tap)
    const byTouch = (e.pointerType || 'mouse') === 'touch';
    if (this._glideEnd(false, byTouch) && byTouch) this.caught = e.pointerId;
    if (this._own(e)) return;
    if (this.o.onDown) this.o.onDown(e);
    const t = this._time(e), type = e.pointerType || 'mouse';
    const r = this.host.getBoundingClientRect(); this.rl = r.left; this.rt = r.top;
    if (type === 'touch') return this._touchDown(e, t);
    if (type === 'mouse' && e.button === 1) {                      // middle button drag pans
      this.endStroke('down');
      this.pdrag = { id: e.pointerId, x: e.clientX, y: e.clientY };
      try { this.host.setPointerCapture(e.pointerId); } catch (x) { /* none */ }
      return;
    }
    if (e.button !== 0 && e.button != null) return;                // barrel (2), eraser end (5), right: nothing
    // the same pen's down just after a pressed move began the stroke (a move that came before its own
    // down, as the DevTools pen sends): the down was not lost after all; one stroke goes on
    if (this.st && this.st.lostDown && this.st.pid === e.pointerId && this.ptr.has(e.pointerId) && this.st.n <= 3 && t - this.st.t0 < 100) {
      this.st.lostDown = false; this.diag.lost_down--; return;
    }
    if (this.st) { this.diag.lost_up++; this.endStroke('down'); }  // [R3]
    if (this.gest) this._endGesture(true);
    if (type === 'pen' && !this.pencilSeen) {
      this.pencilSeen = true; this.finger = false; this._syncBar();
      if (this.o.onPencilSeen) this.o.onPencilSeen({ finger: false });
    } else if (type === 'pen') this._penOffFinger();
    if (type === 'pen' && this._anyTouch()) this.diag.touch_at_pen++;
    try { this.host.setPointerCapture(e.pointerId); } catch (x) { /* none */ }
    const rec = { id: e.pointerId, type, cx: e.clientX, cy: e.clientY, w: 0, h: 0, t0: t, role: 'none' };
    this.ptr.set(e.pointerId, rec);
    this._beginStroke(rec, e, t, false);
  }
  _anyTouch() { for (const p of this.ptr.values()) if (p.type === 'touch') return true; return false; }

  // start a stroke for rec from event e, if allowed. seed: [clientX, clientY] extra first sample (resume).
  _beginStroke(rec, e, t, resume) {
    const eraser = this.tool === 'eraser';
    const idle = rec.type === 'touch' ? 'free' : 'none';
    if (this.tool === 'select' || this.tool === 'tape' || this.tool === 'text') return this._beginTool(rec, e, t);
    if (!eraser && this.count >= K.MAX_STROKES) { rec.role = idle; if (!resume && this.o.onFull) this.o.onFull(); return false; }
    const [x, y] = this._toSheet(e.clientX, e.clientY);
    if (!this._inSheet(x, y)) { rec.role = idle; return false; }
    rec.role = 'draw'; rec.resume = false;
    const kind = rec.type === 'touch' ? 'touch' : rec.type === 'pen' ? 'pen' : 'mouse';
    const sel = this.sel[this.tool === 'highlighter' ? 'highlighter' : 'pen'];
    const hl = this.tool === 'highlighter';
    const st = this.st = {
      kind: eraser ? 'erase' : 'draw', pid: rec.id, type: rec.type, ik: kind, t0: t, lastEv: t, n: 0,
      s: this.view.s, ox: this.view.ox, oy: this.view.oy, tool: eraser ? 'eraser' : this.tool,
      colour: sel.c, width: sel.w, hl, pred: null, pd: 0, sm: 0, tail: null, eDone: 0, hits: [], resolved: rec.type !== 'touch',
      usePress: !hl && V.press[kind], W: 0, hx: x, hy: y, ht: performance.now(), shape: null,
    };
    if (!eraser && this.shapeNext) { st.shape = { kind: this.shapeNext, x0: x, y0: y, x1: x, y1: y, drag: true }; st.usePress = false; }
    st.W = (hl ? PALETTE.highlighter : PALETTE.pen).widths[sel.w];
    if (st.W == null) st.W = hl ? 14 : 2.5;
    st.col = (hl ? PALETTE.highlighter : PALETTE.pen).colours[sel.c] || (hl ? '#ffd400' : '#1d1d1f');
    // GLITCH FIX 2026-12-08: a live highlighter is shown UNDER the committed layer (pen ink stays crisp on
    // top, as after the commit); pen strokes and the eraser circle are shown over it
    this._liveUnder(hl && !eraser);
    if (!eraser) {
      const lx = this.lx;
      this._clearLive();
      if (lx) { lx.lineCap = 'round'; lx.lineJoin = 'round'; lx.strokeStyle = st.col; lx.fillStyle = st.col; }
      shared().live.style.opacity = hl ? String(K.HL_ALPHA) : '1';
      this.pe[0] = 0;
    } else this._clearLive();
    this._addSample(st, x, y, e.pressure == null ? 0.5 : e.pressure, e.timeStamp != null ? e.timeStamp : t);
    if (eraser) this._eraseFeed(st, false);
    st.dirty = true; this.lastRaw = 0;
    this._sched();
    return true;
  }

  _liveUnder(under) {
    const v = shared(), h = this.host;
    if (v.ink.parentNode !== h || v.live.parentNode !== h) return;
    if (under) { if (v.live.nextSibling !== v.ink) h.insertBefore(v.live, v.ink); }
    else if (v.ink.nextSibling !== v.live) h.insertBefore(v.live, v.ink.nextSibling);
  }
  _addSample(st, x, y, p, ts) {
    const i = st.n;
    this.rx[i] = x; this.ry[i] = y; this.rp[i] = p; this.rt_[i] = ts;
    st.n = i + 1;
    if (st.n >= K.MAX_SAMPLES) this._split(st);
  }
  // the 20,000th sample ends the stroke; a new one starts at once at the same point (3.4, 4.7)
  _split(st) {
    const i = st.n - 1, x = this.rx[i], y = this.ry[i], p = this.rp[i], ts = this.rt_[i];
    const rec = this.ptr.get(st.pid);
    const t = st.lastEv;
    this.endStroke('split');
    if (rec && rec.role === 'draw') {
      const e = { clientX: x * this.view.s + this.view.ox + this.rl, clientY: y * this.view.s + this.view.oy + this.rt, pressure: p, timeStamp: ts };
      this._beginStroke(rec, e, t, true);
    }
  }

  _move(e) {
    const t = this._time(e), type = e.pointerType || 'mouse';
    if (this.pdrag && this.pdrag.id === e.pointerId) {
      this.view.ox += e.clientX - this.pdrag.x; const dy = e.clientY - this.pdrag.y;
      this.pdrag.x = e.clientX; this.pdrag.y = e.clientY;
      this._panY(dy, true); this.cssDirty = true; this._sched(); return;
    }
    let rec = this.ptr.get(e.pointerId);
    if (!rec) {
      // a pen move with the button down and no open stroke: Scribble may have taken the pointerdown (3.3, 3.4)
      if (type === 'pen' && (e.buttons & 1) && !this.st) {
        const r = this.host.getBoundingClientRect(); this.rl = r.left; this.rt = r.top;
        if (!this.pencilSeen) { this.pencilSeen = true; this.finger = false; if (this.o.onPencilSeen) this.o.onPencilSeen({ finger: false }); }
        else this._penOffFinger();
        rec = { id: e.pointerId, type, cx: e.clientX, cy: e.clientY, w: 0, h: 0, t0: t, role: 'none' };
        this.ptr.set(e.pointerId, rec);
        this.diag.lost_down++;
        try { this.host.setPointerCapture(e.pointerId); } catch (x) { /* none */ }
        if (this._beginStroke(rec, e, t, true) && this.st) this.st.lostDown = true;
      }
      return;
    }
    rec.cx = e.clientX; rec.cy = e.clientY;
    if (type === 'touch') { if (e.width != null) { rec.w = e.width; rec.h = e.height; } return this._touchMove(rec, e, t); }
    const st = this.st;
    if (!st && rec.role === 'draw' && rec.resume) {               // after a resize: start a new stroke at once
      this._beginStroke(rec, e, t, true);                         // the move's own point is its first sample
      return;
    }
    if (!st || st.pid !== e.pointerId) return;
    this._samples(st, e, t);
  }

  _samples(st, e, t) {
    st.lastEv = t;
    st.cx = e.clientX; st.cy = e.clientY;
    let list = null;
    if (typeof e.getCoalescedEvents === 'function') { try { list = e.getCoalescedEvents(); } catch (x) { list = null; } }
    if (!list || !list.length) list = [e];
    const v = this.view, rl = this.rl, rt = this.rt, ix = 1 / v.s;
    for (let k = 0; k < list.length; k++) {
      const c = list[k];
      const x = (c.clientX - rl - v.ox) * ix, y = (c.clientY - rt - v.oy) * ix;
      const ts = c.timeStamp != null ? c.timeStamp : t;
      this._addSample(st, x, y, c.pressure == null ? 0.5 : c.pressure, ts);
      if (this.st !== st) {                                       // the split started a new stroke: carry on in it
        st = this.st; if (!st) return;
        // the rest of the list belongs to the new stroke; its first sample is the seed already added
      }
    }
    if (st.kind === 'draw') {
      const j = st.n - 1, hxy = Math.hypot(this.rx[j] - st.hx, this.ry[j] - st.hy) * v.s;
      if (hxy > K.HOLD_PX) { st.hx = this.rx[j]; st.hy = this.ry[j]; st.ht = performance.now(); }
      if (st.shape && (st.shape.drag || st.shape.kind === 'line')) { st.shape.x1 = this.rx[j]; st.shape.y1 = this.ry[j]; }
      st.pred = null;
      if (typeof e.getPredictedEvents === 'function') {
        try {
          const pl = e.getPredictedEvents();
          if (pl && pl.length) { const a = []; for (const c of pl) a.push((c.clientX - rl - v.ox) * ix, (c.clientY - rt - v.oy) * ix); st.pred = a; }
        } catch (x) { st.pred = null; }
      }
    } else if (st.kind === 'erase') {
      const last = this.st; last.cur = [(e.clientX - rl - v.ox) * ix, (e.clientY - rt - v.oy) * ix];
      const t0 = performance.now();
      this._eraseFeed(last, false);
      this.lastEraseMs = performance.now() - t0;
    }
    st.dirty = true;
    this._sched();
  }

  _up(e) {
    const t = this._time(e), type = e.pointerType || 'mouse';
    if (this.pdrag && this.pdrag.id === e.pointerId) { this.pdrag = null; this._endPull(false); this.redrawDue = true; this._sched(); this._settle(); return; }
    const rec = this.ptr.get(e.pointerId);
    if (!rec) return;
    this.ptr.delete(e.pointerId);
    if (type === 'touch') return this._touchEnd(rec, e, t, true);
    if (type === 'pen') this.lastPenEnd = t;
    const st = this.st;
    if (st && st.pid === e.pointerId) this.endStroke('up', e, t);
  }
  _cancel(e) {
    const t = this._time(e), type = e.pointerType || 'mouse';
    if (this.pdrag && this.pdrag.id === e.pointerId) { this.pdrag = null; this._endPull(true); this.redrawDue = true; this._sched(); return; }
    const rec = this.ptr.get(e.pointerId);
    if (!rec) return;
    this.ptr.delete(e.pointerId);
    if (type === 'touch') return this._touchEnd(rec, e, t, false);
    if (type === 'pen') this.lastPenEnd = t;
    if (this.st && this.st.pid === e.pointerId) { this.diag.cancel++; this.endStroke('cancel', e, t); }
  }
  _lost(e) {
    const t = this._time(e);
    if (this.pdrag && this.pdrag.id === e.pointerId) { this.pdrag = null; this._endPull(true); this.redrawDue = true; this._sched(); return; }
    const st = this.st;
    if (st && st.pid === e.pointerId && st.type !== 'touch') {
      const rec = this.ptr.get(e.pointerId); this.ptr.delete(e.pointerId);
      if (rec && rec.type === 'pen') this.lastPenEnd = t;
      this.endStroke('lost', e, t);
    }
  }

  // ----- touch (fingers) -----
  _touchDown(e, t) {
    const rec = { id: e.pointerId, type: 'touch', cx: e.clientX, cy: e.clientY, x0: e.clientX, y0: e.clientY, w: e.width || 0, h: e.height || 0, t0: t, role: 'free' };
    this.ptr.set(e.pointerId, rec);
    // a pen stroke that has had no event for 300 ms has lost its pointerup (3.4)
    if (this.st && this.st.type !== 'touch' && t - this.st.lastEv >= K.PALM_MS) {
      const pr = this.ptr.get(this.st.pid); if (pr) this.ptr.delete(pr.id);
      this.endStroke('stale');
    }
    const penOpen = !!(this.st && this.st.type !== 'touch');
    const recentPen = t - this.lastPenEnd <= K.PALM_MS;
    const big = rec.w > K.PALM_PX || rec.h > K.PALM_PX;
    if ((penOpen || recentPen) && big) { rec.role = 'ignored'; this.diag.palm_dropped++; return; }
    if (penOpen) { rec.role = 'ignored'; return; }
    if (this.palmLock) { rec.role = 'ignored'; return; }
    const live = this._live().filter(p => p !== rec);
    if (recentPen && live.length) {                                // two fingers right after the pen: a resting palm
      for (const p of live.concat([rec])) { p.role = 'ignored'; this.diag.palm_dropped++; }
      if (this.st && this.st.type === 'touch') this._dropStroke();
      this.palmLock = true; return;
    }
    // a second finger while one finger scrolls the page (finger drawing off): the two then zoom and move
    if (this.gest && this.gest.solo) { const s = this.ptr.get(this.gest.id); this.gest = null; if (s) s.role = 'free'; }
    if (this.gest) { rec.role = 'ignored'; return; }
    const other = live[0];
    if (other) {
      if (this.st && this.st.pid === other.id) {
        if (t - this.st.t0 < K.TENTATIVE_MS) { this._dropStroke(); this.diag.tentative_dropped++; this._startGesture(other, rec); }
        else rec.role = 'ignored';
      } else if (other.role === 'free') this._startGesture(other, rec);
      else rec.role = 'ignored';
      return;
    }
    // 2026-12-17 (his ask): a picture she chose (a finger tap) is moved by a finger on it, whatever the tool
    if (!this.finger && this.tool !== 'text' && this.o.grabAt) {
      const [gx, gy] = this._toSheet(e.clientX, e.clientY), hit = this.o.grabAt(gx, gy);
      if (hit) { this._beginTool(rec, e, t, hit); return; }
    }
    // 2026-12-17 (his ask: one finger scrolls while typing in a box): with the text tool a finger on a box
    // moves it; elsewhere one finger moves the page and a tap there is the tool's (a box opens or ends)
    if (this.finger) this._beginStroke(rec, e, t, false);   // stays 'free' when nothing starts
    else if (this.tool === 'text') { const [bx, by] = this._toSheet(e.clientX, e.clientY), h = this.o.boxAt && this.o.boxAt(bx, by); if (h && (!this.o.canDrag || this.o.canDrag(h))) this._beginStroke(rec, e, t, false); }
  }
  _touchMove(rec, e, t) {
    if (this.gest && (rec.id === this.gest.a || rec.id === this.gest.b)) return this._gestMove(rec);
    // 2026-12-16 (his ask): with finger drawing off, one finger moves the page (as two do; the pull to
    // the next page and the settle included); a tap stays a tap until it moves
    // a finger that caught a glide is no tap: it moves the page from its first pixel (no stall)
    if (!this.gest && rec.role === 'free' && !this.st && !this.finger && Math.hypot(rec.cx - rec.x0, rec.cy - rec.y0) >= (this.caught === rec.id ? 1 : K.TAP_PX)) {
      rec.role = 'gesture';
      this.gest = { a: rec.id, b: rec.id, mode: 'pan1', solo: true, id: rec.id, lx: rec.x0, ly: rec.y0, v0: { ...this.view } };
      this._setPull(0);
      this._track(true);
      return this._gestMove(rec);
    }
    if (rec.role === 'draw' && this.st && this.st.pid === rec.id) {
      this._samples(this.st, e, t);
      if (this.st && !this.st.resolved && t - this.st.t0 >= K.TENTATIVE_MS) this.st.resolved = true;
    } else if (rec.role === 'draw' && !this.st && rec.resume) {
      this._beginStroke(rec, e, t, true);
    }
  }
  _touchEnd(rec, e, t, up) {
    const still = up && Math.hypot(e.clientX - rec.x0, e.clientY - rec.y0) < K.TAP_PX, tap = still && t - rec.t0 < K.TAP_MS;
    if (this.st && this.st.pid === rec.id) {
      if (!up) this.diag.cancel++;
      // the finger draws: its tap close to a button the host has on the page is that button's, no dot of ink
      const go = tap && this.st.kind === 'draw' && this.o.tapFor && this.o.tapFor(...this._toSheet(e.clientX, e.clientY), true);
      if (go) { this._dropStroke(); go(); }
      else this.endStroke(up ? 'up' : 'cancel', e, t);
    } else if (still && rec.role === 'free' && !this.st && this.caught !== rec.id) {
      const [x, y] = this._toSheet(e.clientX, e.clientY), go = this.o.tapFor && this.o.tapFor(x, y, false);
      if (go) go();                                                // on such a button: whatever the tool, however slow
      else if (!tap) { /* a finger that rested on the page */ }
      else if (this.tool === 'text' && !this.finger && this.o.onTextTap) { if (this._inSheet(x, y)) this.o.onTextTap({ x, y, type: 'touch', hit: null }); }
      else if (!this._peekAt(x, y) && this.o.onFingerTap) this.o.onFingerTap(x, y);   // a finger tap opens or covers a tape (else: the host's, a picture chosen)
    }
    const g = this.gest;
    if (g && (rec.id === g.a || rec.id === g.b)) {
      const otherId = rec.id === g.a ? g.b : g.a, o = this.ptr.get(otherId);
      if (g.mode === 'pinch' && o) { g.mode = 'pan1'; g.id = otherId; g.lx = o.cx; g.ly = o.cy; this._track(true); }
      else this._endGesture(false);
    } else if (up && this.caught === rec.id && !this.gest) {
      // the finger that caught the glide let go without moving the page: the view at rest is drawn in full
      this.caughtGlide = null; this.redrawDue = true; this._sched(); this._settle();
    }
    if (!this._anyTouchLive()) this.palmLock = false;
  }
  _anyTouchLive() { for (const p of this.ptr.values()) if (p.type === 'touch') return true; return false; }
  _dropStroke() {
    const st = this.st; this.st = null;
    if (st && st.kind === 'erase') { for (const r of st.hits) r.tmp = false; this._show(st.hits); }
    if (st && st.recs) { const back = st.recs.filter(r => r.tmp); for (const r of back) r.tmp = false; this._show(back); }
    if (st && st.armed && this.o.onBoxDrag) { const bs = st.kind === 'text' ? (st.hit ? [st.hit] : []) : st.boxes || []; if (bs.length) this.o.onBoxDrag(bs, 0, 0); }
    this._clearLive();
    shared().live.style.opacity = '1';
    this._applyTransform();
    if (this.selection) this._drawSelection();
  }
  _startGesture(a, b) {
    a.role = 'gesture'; b.role = 'gesture';
    const dx = b.cx - a.cx, dy = b.cy - a.cy;
    const m = [(a.cx + b.cx) / 2 - this.rl, (a.cy + b.cy) / 2 - this.rt];
    this.gest = { a: a.id, b: b.id, mode: 'pinch', d0: Math.max(1, Math.hypot(dx, dy)), m0: m, v0: { ...this.view } };
    this._setPull(0);
    this._track(true);
    this._sched();
  }
  _gestMove(rec) {
    const g = this.gest, v = this.view;
    if (g.mode === 'pinch') {
      const a = this.ptr.get(g.a), b = this.ptr.get(g.b);
      if (!a || !b) return;
      const d = Math.max(1, Math.hypot(b.cx - a.cx, b.cy - a.cy));
      const m = [(a.cx + b.cx) / 2 - this.rl, (a.cy + b.cy) / 2 - this.rt];
      const v0 = g.v0, s = clamp(v0.s * d / g.d0, this.fit, this.fit * K.ZOOM_MAX);
      const px = (g.m0[0] - v0.ox) / v0.s, py = (g.m0[1] - v0.oy) / v0.s;
      v.s = s; v.ox = m[0] - s * px; v.oy = m[1] - s * py;
      const want = v.oy;
      this._clamp(v);
      // brief 38: two fingers moving the sheet past its end (not zooming) pull to the next page
      this._setPull(Math.abs(s / v0.s - 1) < 0.06 && this._canPull() ? want - v.oy : 0);
    } else if (rec.id === g.id) {
      v.ox += rec.cx - g.lx; const dy = rec.cy - g.ly; g.lx = rec.cx; g.ly = rec.cy;
      this._panY(dy, true);
    }
    this._track(false);
    this.cssDirty = true; this._sched();
  }
  _endGesture(byPen) {
    const g = this.gest; this.gest = null;
    const pulled = !!this.pull;                                    // a pull lets go to its page: no glide
    this._endPull(!!byPen);
    if (byPen && g) for (const id of [g.a, g.b]) { const p = this.ptr.get(id); if (p) p.role = 'ignored'; }
    this.redrawDue = true; this._sched();
    if (byPen || pulled || !this._flick()) { this.vel = null; if (!byPen) this._settle(); }
  }

  _wheel(e) {
    e.preventDefault();
    this._glideEnd(false);
    if (this.st) return;
    const r = this.host.getBoundingClientRect(); this.rl = r.left; this.rt = r.top;
    const mul = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? this.ah : 1;
    let dx = (e.deltaX || 0) * mul, dy = (e.deltaY || 0) * mul;
    if (e.ctrlKey) this.zoomAt(Math.pow(1.0015, -dy), e.clientX - this.rl, e.clientY - this.rt);
    else {
      if (e.shiftKey && !dx) { dx = dy; dy = 0; }
      // brief 38: a wheel burst that starts with the sheet already at its end (and its room) pulls;
      // one that only reached the end on its way (a flick, a trackpad's glide) does not
      const now = performance.now();
      if (now - this.wheelAt > 220) {
        const probe = { ...this.view }; probe.oy -= dy; this._clamp(probe);
        this.wheelArm = !!dy && Math.abs(probe.oy - this.view.oy) < 0.5;
      }
      this.wheelAt = now;
      this.view.ox -= dx;
      this._panY(-dy, this.wheelArm);
      this.cssDirty = true; this._sched();
      clearTimeout(this.pullTimer);
      if (this.pull) this.pullTimer = setTimeout(() => { this.pullTimer = 0; this._endPull(false); }, 240);
    }
    clearTimeout(this.wheelTimer);
    this.wheelTimer = setTimeout(() => { this.wheelTimer = 0; this.redrawDue = true; this._sched(); this._settle(); }, 150);
  }

  // ----- ending a stroke -----
  flush() { this.endStroke('outside'); }
  endStroke(reason, e, t) {
    const st = this.st;
    if (!st) return;
    this.st = null;
    const t0 = performance.now();
    if (reason === 'resize' || reason === 'split') { const rec = this.ptr.get(st.pid); if (rec) rec.resume = true; }
    else if (reason === 'down' || reason === 'outside' || reason === 'hidden' || reason === 'release' || reason === 'tool' || reason === 'undo' || reason === 'stale') {
      const rec = this.ptr.get(st.pid); if (rec && rec.type !== 'touch') this.ptr.delete(st.pid);
      if (rec && rec.type === 'touch') rec.role = 'ignored';
    }
    if (st.kind === 'erase') { this._endErase(st, reason, e); this.lastEndMs = performance.now() - t0; return; }
    if (st.kind !== 'draw') { this._endTool(st, reason, e); this.cssDirty = true; this._sched(); this.lastEndMs = performance.now() - t0; return; }
    // 1. the true last point: the pointerup position, with the pressure of the sample before it [R5]
    if (reason === 'up' && e && st.n > 0) {
      const [x, y] = this._toSheet(e.clientX, e.clientY), i = st.n - 1;
      if (x !== this.rx[i] || y !== this.ry[i]) {
        this.rx[st.n] = x; this.ry[st.n] = y; this.rp[st.n] = this.rp[i];
        this.rt_[st.n] = e.timeStamp != null ? Math.max(e.timeStamp, this.rt_[i]) : this.rt_[i]; st.n++;
      }
    }
    const n = st.n;
    this.lastRaw = n;
    let press = !!st.usePress;
    const pts = [];
    if (st.shape) {
      // a shape (held still, or chosen): its own points, as one ordinary stroke
      const sh = st.shape;
      if (sh.drag) { this.shapeNext = null; if (this.o.onShape) this.o.onShape(null); }
      if (sh.drag && Math.hypot(sh.x1 - sh.x0, sh.y1 - sh.y0) * st.s < K.TAP_PX) {   // a tap: no shape
        this._clearLive();
        shared().live.style.opacity = '1';
        return;
      }
      if (sh.kind === 'line') levelLine(sh);
      const a = shapePoints(sh);
      press = false;
      for (let i = 0; i < a.length; i += 2) pts.push({ x: q4(clamp(a[i], 0, this.sheet.w)), y: q4(clamp(a[i + 1], 0, this.sheet.h)), p: 0.5, t: i });
    } else {
    // pressure decision, per visit and per input kind (3.5 step 0)
    if (!st.hl && !press) {
      if (V.press[st.ik]) press = true;
      else {
        let mn = 9, mx = -9, all0 = true, all5 = true;
        for (let i = 0; i < n; i++) { const p = this.rp[i]; if (p < mn) mn = p; if (p > mx) mx = p; if (p !== 0) all0 = false; if (p !== 0.5) all5 = false; }
        if (!all0 && !all5 && mx - mn > K.NOPRESS_SPREAD) { press = true; V.press[st.ik] = true; }
      }
    }
    if (st.hl) press = false;
    // 2. thinning at 0.5 px on screen at the zoom she drew at, then the pressure pass
    const keep = thinIdx(this.rx, this.ry, this.rp, n, K.RDP_PX / st.s);
    let pt = 0;
    const T0 = this.rt_[0];
    for (let j = 0; j < keep.length; j++) {
      const i = keep[j];
      let tt = Math.round(this.rt_[i] - T0); if (tt < pt) tt = pt; pt = tt;
      pts.push({ x: q4(this.rx[i]), y: q4(this.ry[i]), p: clamp(Math.round(clamp(this.rp[i], 0, 1) * 255), 0, 255) / 255, t: tt });
    }
    }
    this.lastKept = pts.length;
    const stroke = { hlc: this.stamp(), tool: st.tool, colour: st.colour, width: st.width, smooth: K.SMOOTH, press, points: pts };
    // 3. onto the committed layer, then the live layer is cleared
    const rec = this._mkRec(stroke);
    this._insert(rec);
    this._put(rec);
    this._clearLive();
    shared().live.style.opacity = '1';
    // 4. to the store, at once; 5. one action of the undo list
    this.count++;
    this._action({ type: 'add', hlcs: [stroke.hlc], undoDel: true });
    if (this.o.onStroke) this.o.onStroke(stroke);
    if (this.o.onCount) this.o.onCount(this.count);
    this.lastEndMs = performance.now() - t0;
    if (this.redrawDue) this._sched();
  }

  _action(a) {
    const h = this.hist;
    h.done.push(a);
    if (h.done.length > K.UNDO_MAX) h.done.shift();
    h.redo.length = 0;
    if (this.o.onHistory) this.o.onHistory(this.historyState());
  }
  // a step of the host's own (a text box added, changed or taken away): one action of the same list
  boxAction(act) { this._action({ type: 'box', hlcs: [], box: act }); }
  historyState() { return { undo: this.hist.done.length, redo: this.hist.redo.length }; }
  canUndo() { return this.hist.done.length > 0; }
  canRedo() { return this.hist.redo.length > 0; }
  _mark(id, del) { return { stroke: id, del, hlc: this.stamp() }; }
  _giveMarks(ms) {
    for (const m of ms) this._applyMark(m);
    if (ms.length && this.o.onMarks) this.o.onMarks(ms);
    this._tapesChanged();
  }
  undo() {
    this.endStroke('undo');
    const a = this.hist.done.pop();
    if (!a) return false;
    if (this.selection) this.clearSelection();
    const ms = [];
    for (const part of a.parts || [a]) for (const id of part.hlcs) if (this.byId.has(id)) ms.push(this._mark(id, part.undoDel));
    this._giveMarks(ms);
    if (a.box && this.o.onBoxAct) this.o.onBoxAct(a.box, true);
    this.hist.redo.push(a);
    this._sched();
    if (this.o.onHistory) this.o.onHistory(this.historyState());
    return true;
  }
  redo() {
    this.endStroke('undo');
    const a = this.hist.redo.pop();
    if (!a) return false;
    if (this.selection) this.clearSelection();
    const ms = [];
    for (const part of a.parts || [a]) for (const id of part.hlcs) if (this.byId.has(id)) ms.push(this._mark(id, !part.undoDel));
    this._giveMarks(ms);
    if (a.box && this.o.onBoxAct) this.o.onBoxAct(a.box, false);
    this.hist.done.push(a);
    this._sched();
    if (this.o.onHistory) this.o.onHistory(this.historyState());
    return true;
  }
  hasErased() { for (const r of this.recs) if (r.erased) return true; return false; }
  // box: the host's step for the boxes it put back with the strokes (brief 12 B), in the same action
  restoreErased(box) {                                              // Q39 (b): one action, itself undoable
    this.endStroke('undo');
    if (this.selection) this.clearSelection();
    const ids = this.recs.filter(r => r.erased).map(r => r.hlc);
    if (!ids.length && !box) return 0;
    if (ids.length) this._giveMarks(ids.map(id => this._mark(id, false)));
    const a = { type: 'restore', hlcs: ids, undoDel: true };
    if (box) a.box = box;
    this._action(a);
    return ids.length + (box ? box.on.length : 0);
  }

  // ----- the eraser: whole strokes (3.7) -----
  _eraseFeed(st, final) {
    // hits start once a finger stroke is no longer tentative
    if (st.type === 'touch' && !st.resolved && !final) {
      if (st.lastEv - st.t0 < K.TENTATIVE_MS) return;
      st.resolved = true;
    }
    const s = this.view.s, r = K.ERASER_PX / s;
    let i = st.eDone;
    if (i === 0) i = 0;
    const n = st.n;
    for (; i < n; i++) {
      const bx = this.rx[i], by = this.ry[i], ax = i > 0 ? this.rx[i - 1] : bx, ay = i > 0 ? this.ry[i - 1] : by;
      this._eraseSeg(st, ax, ay, bx, by, r);
    }
    st.eDone = n;
    const cur = st.cur || [this.rx[n - 1], this.ry[n - 1]];
    this.circle = { x: cur[0], y: cur[1] };
  }
  _eraseSeg(st, ax, ay, bx, by, r) {
    const x0 = Math.min(ax, bx) - r, x1 = Math.max(ax, bx) + r, y0 = Math.min(ay, by) - r, y1 = Math.max(ay, by) + r;
    const rs = this.recs;
    for (let k = 0; k < rs.length; k++) {
      const rec = rs[k];
      if (rec.erased || rec.tmp) continue;
      const h = rec.W / 2;
      if (rec.x1 + h < x0 || rec.x0 - h > x1 || rec.y1 + h < y0 || rec.y0 - h > y1) continue;
      const lim = (r + h) * (r + h), n = rec.n, px = rec.px, py = rec.py;
      let hit = false;
      if (rec.tape) {
        const inb = (x, y) => x >= rec.x0 - r && x <= rec.x1 + r && y >= rec.y0 - r && y <= rec.y1 + r;
        hit = inb(ax, ay) || inb(bx, by) || segSeg2(ax, ay, bx, by, rec.x0, rec.y0, rec.x1, rec.y1) <= r * r || segSeg2(ax, ay, bx, by, rec.x0, rec.y1, rec.x1, rec.y0) <= r * r;
      } else if (n === 1) hit = pSeg2(px[0], py[0], ax, ay, bx, by) <= lim;
      else for (let j = 1; j < n; j++) {
        const sx0 = px[j - 1], sy0 = py[j - 1], sx1 = px[j], sy1 = py[j];
        if (Math.max(sx0, sx1) + h < x0 || Math.min(sx0, sx1) - h > x1 || Math.max(sy0, sy1) + h < y0 || Math.min(sy0, sy1) - h > y1) continue;
        if (segSeg2(ax, ay, bx, by, sx0, sy0, sx1, sy1) <= lim) { hit = true; break; }
      }
      if (hit) {
        rec.tmp = true; st.hits.push(rec);
        this._touch(rec);
      }
    }
  }
  _eraseFrame() {
    // the eraser's own circle on the live layer (the strokes it took go with their pieces: _draw)
    const lx = this.lx, c = this.circle; if (!lx || !c) return;
    const rr = K.ERASER_PX, v = this.lbase, r = this.ratio;
    const px = (c.x * v.s + v.ox) * r, py = (c.y * v.s + v.oy) * r;
    lx.setTransform(1, 0, 0, 1, 0, 0);
    if (this.circlePrev) { const p = this.circlePrev; lx.clearRect(p[0], p[1], p[2], p[3]); }
    const R = rr * r;
    lx.strokeStyle = '#888'; lx.lineWidth = 1.5 * r; lx.fillStyle = 'rgba(255,255,255,0.25)';
    lx.beginPath(); lx.arc(px, py, R, 0, TAU); lx.fill(); lx.stroke();
    this.circlePrev = [px - R - 3 * r, py - R - 3 * r, 2 * R + 6 * r, 2 * R + 6 * r];
  }
  _endErase(st, reason, e) {
    if (reason === 'up' && e) { const [x, y] = this._toSheet(e.clientX, e.clientY); st.cur = [x, y]; if (st.n < MAXN - 1) { this.rx[st.n] = x; this.ry[st.n] = y; st.n++; } }
    this._eraseFeed(st, true);
    const hits = st.hits;
    this._clearLive();
    this.circle = null; this.circlePrev = null;
    if (!hits.length) return;
    this._giveMarks(hits.map(r => this._mark(r.hlc, true)));
    for (const r of hits) r.tmp = false;
    this._action({ type: 'erase', hlcs: hits.map(r => r.hlc), undoDel: false });
  }

  // ----- live drawing (3.5, incremental) -----
  _liveFrame() {
    const st = this.st, lx = this.lx;
    if (!lx) return;
    if (!st.dirty) return;
    st.dirty = false;
    const t0 = performance.now();
    const n = st.n;
    const sx = this.sx, sy = this.sy, sw = this.sw, pe = this.pe;
    // GLITCH FIX 2026-12-08: the first pressure stroke of a visit is found out here (the rule endStroke uses),
    // not only at pen-up: the live line is drawn again once with pressure widths, so the width does not jump at commit
    if (!st.usePress && !st.hl && n > 0) {
      if (st.pmn == null) { st.pmn = 9; st.pmx = -9; st.p0 = true; st.p5 = true; st.pi = 0; }
      for (let i = st.pi; i < n; i++) {
        const p = this.rp[i]; if (p < st.pmn) st.pmn = p; if (p > st.pmx) st.pmx = p;
        if (p !== 0) st.p0 = false; if (p !== 0.5) st.p5 = false;
      }
      st.pi = n;
      if (V.press[st.ik] || (!st.p0 && !st.p5 && st.pmx - st.pmn > K.NOPRESS_SPREAD)) {
        st.usePress = true; V.press[st.ik] = true;
        st.sm = 0; st.pd = 0; st.tail = null; st.n0dot = false;
        this._clearLive();
      }
    }
    const W = st.W, usePress = st.usePress, thin = this.speedThin && !usePress && !st.hl;
    for (let i = st.sm; i < n; i++) {
      if (i === 0) { sx[0] = this.rx[0]; sy[0] = this.ry[0]; pe[0] = this.rp[0]; this._v = 0; }
      else {
        // GLITCH FIX 2026-12-08: the live line follows the samples themselves, as the finished line does
        // (REVIEW 2026-12-08 in _geo); the old streamline made it lag and then jump about 1 px at pen-up
        sx[i] = this.rx[i]; sy[i] = this.ry[i];
        pe[i] = pe[i - 1] + K.PRESSURE_EASE * (this.rp[i] - pe[i - 1]);
        if (thin) {
          const dt = Math.max(1, this.rt_[i] - this.rt_[i - 1]);
          this._v += K.SPEED_EASE * (Math.hypot(this.rx[i] - this.rx[i - 1], this.ry[i] - this.ry[i - 1]) / dt - this._v);
        }
      }
      sw[i] = usePress ? W * 1.5 * (K.P_LOW + K.P_SPAN * pe[i]) : thin ? W * (1 - K.THIN_MAX * Math.min(1, this._v / K.V_REF)) : W;
    }
    st.sm = n;
    this._setT(lx);
    lx.lineCap = 'round'; lx.lineJoin = 'round'; lx.strokeStyle = st.col; lx.fillStyle = st.col;
    const v = this.lbase, r = this.ratio;
    // 1. take away the last tail, and put back the settled segments it covered
    if (st.tail) {
      const b = st.tail;
      lx.save();
      lx.setTransform(1, 0, 0, 1, 0, 0);
      lx.beginPath(); lx.rect(b[0], b[1], b[2], b[3]); lx.clip();
      lx.clearRect(b[0], b[1], b[2], b[3]);
      this._setT(lx);
      // GLITCH FIX 2026-12-08: every settled segment that reaches into the cleared box is drawn again (not
      // only the last 3): a wide highlighter, slow drawing or a line crossing its own start lost bites before
      const bx0 = (b[0] / r - v.ox) / v.s, by0 = (b[1] / r - v.oy) / v.s, bx1 = ((b[0] + b[2]) / r - v.ox) / v.s, by1 = ((b[1] + b[3]) / r - v.oy) / v.s;
      for (let i = 1; i <= st.pd; i++) {
        const a = i >= 2 ? i - 2 : 0, h = sw[i >= 2 ? i - 1 : 0] / 2 + 1 / v.s;
        const x0 = Math.min(sx[a], sx[i - 1], sx[i]) - h, x1 = Math.max(sx[a], sx[i - 1], sx[i]) + h;
        const y0 = Math.min(sy[a], sy[i - 1], sy[i]) - h, y1 = Math.max(sy[a], sy[i - 1], sy[i]) + h;
        if (x1 >= bx0 && x0 <= bx1 && y1 >= by0 && y0 <= by1) this._seg(lx, i);
      }
      if (st.pd === 0 && st.n0dot) { lx.beginPath(); lx.arc(sx[0], sy[0], sw[0] / 2, 0, TAU); lx.fill(); }
      lx.restore();
    }
    // 2. settled segments: drawn once and never again
    for (let i = st.pd + 1; i < n; i++) if (i >= 1) this._seg(lx, i);
    st.pd = n > 0 ? n - 1 : 0;
    // 3. the tail: the stub to the last point, then the predicted points
    let x0, y0, x1, y1;
    const last = n - 1, lw = sw[last];
    lx.lineWidth = lw;
    lx.beginPath();
    if (n === 1) { lx.arc(sx[0], sy[0], lw / 2, 0, TAU); lx.fill(); st.n0dot = true; x0 = sx[0]; x1 = sx[0]; y0 = sy[0]; y1 = sy[0]; }
    else {
      st.n0dot = false;
      const mx = (sx[last - 1] + sx[last]) / 2, my = (sy[last - 1] + sy[last]) / 2;
      lx.moveTo(mx, my); lx.lineTo(sx[last], sy[last]);
      x0 = Math.min(mx, sx[last]); x1 = Math.max(mx, sx[last]); y0 = Math.min(my, sy[last]); y1 = Math.max(my, sy[last]);
      const pr = st.pred;
      if (pr) for (let i = 0; i < pr.length; i += 2) {
        lx.lineTo(pr[i], pr[i + 1]);
        if (pr[i] < x0) x0 = pr[i]; if (pr[i] > x1) x1 = pr[i]; if (pr[i + 1] < y0) y0 = pr[i + 1]; if (pr[i + 1] > y1) y1 = pr[i + 1];
      }
      lx.stroke();
    }
    const m = lw / 2 + 3 / v.s;
    st.tail = [Math.floor((x0 - m) * v.s * r + v.ox * r), Math.floor((y0 - m) * v.s * r + v.oy * r),
      Math.ceil((x1 - x0 + 2 * m) * v.s * r) + 2, Math.ceil((y1 - y0 + 2 * m) * v.s * r) + 2];
    this.lastLiveMs = performance.now() - t0;
    this.lastLiveN = n;
  }
  _seg(lx, i) {
    const sx = this.sx, sy = this.sy;
    lx.lineWidth = this.sw[i >= 2 ? i - 1 : 0];
    lx.beginPath();
    if (i === 1) { lx.moveTo(sx[0], sy[0]); lx.lineTo((sx[0] + sx[1]) / 2, (sy[0] + sy[1]) / 2); }
    else {
      lx.moveTo((sx[i - 2] + sx[i - 1]) / 2, (sy[i - 2] + sy[i - 1]) / 2);
      lx.quadraticCurveTo(sx[i - 1], sy[i - 1], (sx[i - 1] + sx[i]) / 2, (sy[i - 1] + sy[i]) / 2);
    }
    lx.stroke();
  }

  // ----- hold to straighten, and the chosen shapes: the stroke stays an ordinary stroke -----
  setShape(kind) { this.endStroke('tool'); this.shapeNext = kind || null; }
  _holdCheck(st) {
    if (st.shape || st.holdOff === st.n || st.n < 6) return;
    if (st.type === 'touch' && !st.resolved) return;
    if (performance.now() - st.ht < K.HOLD_MS) return;
    st.holdOff = st.n;
    const sh = readShape(this.rx, this.ry, st.n, 6 / st.s);
    if (!sh || Math.hypot(sh.x1 - sh.x0, sh.y1 - sh.y0) * st.s < 24) return;
    st.shape = sh; st.usePress = false; st.dirty = true; st.pred = null;
  }
  _shapeFrame(st) {
    const lx = this.lx;
    if (!lx || !st.dirty) return;
    st.dirty = false;
    this._clearLive();
    this._setT(lx);
    lx.lineCap = 'round'; lx.lineJoin = 'round'; lx.strokeStyle = st.col; lx.lineWidth = st.W;
    const a = shapePoints(st.shape);
    lx.beginPath(); lx.moveTo(a[0], a[1]);
    for (let i = 2; i < a.length; i += 2) lx.lineTo(a[i], a[i + 1]);
    lx.stroke();
  }

  // ----- the tape and the lasso: their own strokes on the live layer (same sample buffers) -----
  _beginTool(rec, e, t, grab) {
    const [x, y] = this._toSheet(e.clientX, e.clientY);
    if (!this._inSheet(x, y)) {
      rec.role = rec.type === 'touch' ? 'free' : 'none';
      if (this.selection) this.clearSelection();
      return false;
    }
    rec.role = 'draw'; rec.resume = false;
    const st = this.st = { kind: grab || this.tool === 'text' ? 'text' : this.tool === 'tape' ? 'tape' : 'lasso', grab: !!grab, pid: rec.id, type: rec.type, t0: t, lastEv: t, n: 0, s: this.view.s,
      hits: [], resolved: rec.type !== 'touch', dx: 0, dy: 0, recs: null, boxes: [], armed: false };
    // the text tool: a tap is the host's (a new box, or the box under it to edit); a drag that
    // starts on a box moves that box. The box under the point: { id, b: [x0, y0, x1, y1], own } or null
    // (own: which strokes inside it go along).
    if (st.kind === 'text') st.hit = grab || (this.o.boxAt && this.o.boxAt(x, y)) || null;
    if (st.kind === 'lasso' && this.selection) {
      const b = this.selection.box, m = 12 / this.view.s;
      if (x >= b[0] - m && x <= b[2] + m && y >= b[1] - m && y <= b[3] + m) { st.kind = 'move'; st.recs = this.selection.recs.slice(); st.boxes = (this.selection.boxes || []).slice(); st.box = b.slice(); }
      else this.clearSelection();
    }
    this._liveUnder(false);
    shared().live.style.opacity = '1';
    this._addSample(st, x, y, 0.5, e.timeStamp != null ? e.timeStamp : t);
    st.dirty = true;
    this._sched();
    return true;
  }
  // a box held near the top or bottom of the page area: the book scrolls under it (faster nearer the edge)
  _edgeScroll(st) {
    if (st.cy == null) return;
    const y = st.cy - this.rt, E = 72;
    const f = y < E ? -(1 - Math.max(0, y) / E) : y > this.ah - E ? 1 - Math.max(0, this.ah - y) / E : 0;
    if (!f) return;
    const v = this.view, oy0 = v.oy;
    v.oy -= f * 14;
    this._clamp(v);
    if (v.oy === oy0) return;
    this.cssDirty = true;
    // the point under her finger is another point of the sheet now
    const n = st.n;
    if (n > 0) { const [, sy] = this._toSheet(st.cx, st.cy); this.ry[n - 1] = sy; }
    st.dirty = true;
    this._sched();
  }
  // the live canvas is empty; from now on it is drawn for the view as it stands (_setT)
  _clearLive() {
    const lx = this.lx, v = this.view, l = this.lbase;
    if (lx) { lx.setTransform(1, 0, 0, 1, 0, 0); lx.clearRect(0, 0, lx.canvas.width, lx.canvas.height); }
    if (l.s !== v.s || l.ox !== v.ox || l.oy !== v.oy) { this.lbase = { ...v }; this.cssDirty = true; this._sched(); }
  }
  _toolFrame(st) {
    const lx = this.lx;
    if (!lx || !st.dirty) return;
    st.dirty = false;
    const n = st.n, x0 = this.rx[0], y0 = this.ry[0], x1 = this.rx[n - 1], y1 = this.ry[n - 1], v = this.view;
    if (st.kind === 'text') {
      const h = st.hit;
      if (!h) return;
      if (!st.armed) {
        if (Math.hypot(x1 - x0, y1 - y0) * v.s < K.TAP_PX) return;
        // 2026-12-17 (his ask): a picture moves only once it is chosen (its frame shows first)
        if (this.o.canDrag && !this.o.canDrag(h)) return;
        st.armed = true; this._ride(st, h.b, h.own);
      }
      // 2026-12-17 (his ask): a box can be carried onto the page before or after (the page says which
      // ways it may go: its own part's pages, or a new page at the end)
      const out = this.o.boxOut ? this.o.boxOut() : null;
      st.dx = clamp(x1 - x0, Math.min(0, -h.b[0]), Math.max(0, this.sheet.w - h.b[2]));
      st.dy = clamp(y1 - y0, out && out.prev ? -Infinity : Math.min(0, -h.b[1]), out && out.next ? Infinity : Math.max(0, this.sheet.h - h.b[3]));
      const mid = (h.b[1] + h.b[3]) / 2 + st.dy;
      st.out = mid > this.sheet.h ? 'next' : mid < 0 ? 'prev' : null;
      if (this.o.onBoxDrag) this.o.onBoxDrag([h], st.dx, st.dy, st.out);
      if (st.recs && st.recs.length) this._applyTransform();
      if (out) this._edgeScroll(st);
      return;
    }
    if (st.kind === 'move') {
      let dx = x1 - x0, dy = y1 - y0;
      if (!st.armed) {
        if (Math.hypot(dx, dy) * v.s < 3) return;
        // the chosen strokes leave the page's layer and ride on the live one until the pen lifts
        st.armed = true;
        for (const r of st.recs) { r.tmp = true; this._touch(r); }
        this._drawSelection(st.recs);
      }
      const b = st.box;
      st.dx = clamp(dx, Math.min(0, -b[0]), Math.max(0, this.sheet.w - b[2]));
      st.dy = clamp(dy, Math.min(0, -b[1]), Math.max(0, this.sheet.h - b[3]));
      this._applyTransform();
      if (st.boxes.length && this.o.onBoxDrag) this.o.onBoxDrag(st.boxes, st.dx, st.dy);   // the chosen text boxes ride along
      return;
    }
    this._clearLive();
    this._setT(lx);
    lx.save();
    if (st.kind === 'tape') {
      if (Math.hypot(x1 - x0, y1 - y0) * v.s >= K.TAP_PX) {
        const b = tapeBox(x0, y0, x1, y1, this.sheet);
        lx.globalAlpha = 0.85; lx.fillStyle = K.TAPE_FILL; lx.fillRect(b[0], b[1], b[2] - b[0], b[3] - b[1]);
      }
    } else {
      lx.strokeStyle = K.SEL; lx.lineWidth = 1.6 / v.s; lx.setLineDash([6 / v.s, 4 / v.s]); lx.lineJoin = 'round';
      lx.beginPath(); lx.moveTo(x0, y0);
      for (let i = 1; i < n; i++) lx.lineTo(this.rx[i], this.ry[i]);
      lx.stroke();
      lx.globalAlpha = 0.45; lx.beginPath(); lx.moveTo(x1, y1); lx.lineTo(x0, y0); lx.stroke();
    }
    lx.restore();
  }
  _endTool(st, reason, e) {
    if (reason === 'up' && e && st.n > 0 && st.n < MAXN - 1) {
      const [x, y] = this._toSheet(e.clientX, e.clientY);
      this.rx[st.n] = x; this.ry[st.n] = y; this.rp[st.n] = 0.5; st.n++;
    }
    const n = st.n, x0 = this.rx[0], y0 = this.ry[0], x1 = this.rx[n - 1], y1 = this.ry[n - 1];
    if (st.kind === 'text') {
      const h = st.hit;
      if (reason !== 'up') { if (h && st.armed && this.o.onBoxDrag) this.o.onBoxDrag([h], 0, 0); this._unride(st); return; }
      st.dirty = true; this._toolFrame(st);
      if (st.armed && st.out && this.o.onBoxOut) {
        // onto another page: the page moves it there (or puts it back where it was); the ink on it goes too
        const recs = st.recs && st.recs.length ? st.recs : null;
        const carry = recs ? { strokes: recs.map(r => ({ tool: r.s.tool, colour: r.s.colour, width: r.s.width, smooth: r.s.smooth, press: !!r.s.press, points: r.s.points })),
          done: ok => {
            if (this.dead) return;
            if (ok) this._giveMarks(recs.map(r => this._mark(r.hlc, true)));
            for (const r of recs) r.tmp = false;
            if (!ok) this._show(recs);
            this._clearLive();
          } } : null;
        if (recs) { st.recs = null; this._applyTransform(); this._clearLive(); for (const r of recs) r.tmp = true; }
        this.o.onBoxOut(h, q4(st.dx), q4(st.dy), st.out, carry);
      } else if (st.armed) {
        const dx = q4(st.dx), dy = q4(st.dy);
        const m = (dx || dy) && this.o.onBoxOp ? this.o.onBoxOp('drag', [h], dx, dy) : null;
        const recs = st.recs && st.recs.length ? st.recs : null;
        if (recs) {
          // the strokes go where the box went (on ruled paper it may sit a little off the drop: its rule)
          const nb = m && m.boxes && m.boxes[0] && m.boxes[0].b, ax = nb ? q4(nb[0] - h.b[0]) : 0, ay = nb ? q4(nb[1] - h.b[1]) : 0;
          st.recs = null;
          this._clearLive();
          const went = !!(m && (ax || ay));
          if (went) this._replace(recs, s => ({ ...s, points: s.points.map(p => ({ x: q4(p.x + ax), y: q4(p.y + ay), p: p.p, t: p.t })) }), 'move', m.act);
          else if (m) this._action({ type: 'box', hlcs: [], box: m.act });
          else if (this.o.onBoxDrag) this.o.onBoxDrag([h], 0, 0);
          for (const r of recs) r.tmp = false;
          if (!went) this._show(recs);
        }
        else if (m) this._action({ type: 'box', hlcs: [], box: m.act });
        else if (this.o.onBoxDrag) this.o.onBoxDrag([h], 0, 0);
      } else if (st.grab) { if (this.o.onFingerTap) this.o.onFingerTap(x0, y0); }
      else if (Math.hypot(x1 - x0, y1 - y0) * st.s < K.TAP_PX && this.o.onTextTap) this.o.onTextTap({ x: x0, y: y0, type: st.type, hit: h });
      return;
    }
    if (st.kind === 'move') {
      st.dirty = true; this._toolFrame(st);                 // the last place (and a move quicker than a frame)
      if (st.armed) {
        const dx = q4(st.dx), dy = q4(st.dy);
        if (dx || dy) {
          const m = st.boxes.length && this.o.onBoxOp ? this.o.onBoxOp('move', st.boxes, dx, dy) : null;
          const fresh = this._replace(st.recs, s => ({ ...s, points: s.points.map(p => ({ x: p.x + dx, y: p.y + dy, p: p.p, t: p.t })) }), 'move', m && m.act);
          const boxes = m ? m.boxes : st.boxes;
          this.selection = { recs: fresh, boxes, box: selBox(fresh, boxes) };
          for (const r of st.recs) r.tmp = false;
        } else {
          for (const r of st.recs) r.tmp = false;
          this._show(st.recs);
          if (st.boxes.length && this.o.onBoxDrag) this.o.onBoxDrag(st.boxes, 0, 0);
        }
        this._drawSelection();
      }
      this._selChanged();
      return;
    }
    this._clearLive();
    if (st.kind === 'tape') {
      if (Math.hypot(x1 - x0, y1 - y0) * st.s < K.TAP_PX) { if (reason === 'up') this._peekAt(x1, y1); return; }
      if (this.count >= K.MAX_STROKES) { if (this.o.onFull) this.o.onFull(); return; }
      const cl = (v, hi) => q4(clamp(v, 0, hi));
      this._commit({ hlc: this.stamp(), tool: 'tape', colour: TAPE, width: 0, smooth: K.SMOOTH, press: false,
        points: [{ x: cl(x0, this.sheet.w), y: cl(y0, this.sheet.h), p: 0.5, t: 0 }, { x: cl(x1, this.sheet.w), y: cl(y1, this.sheet.h), p: 0.5, t: 1 }] });
      return;
    }
    // the lasso: the strokes that lie (mostly) inside the loop
    if (n < 3) return;
    const keep = thinIdx(this.rx, this.ry, this.rp, n, 1.5 / st.s, 9);
    const m = keep.length, qx = new Float64Array(m), qy = new Float64Array(m);
    let bx0 = 1e9, by0 = 1e9, bx1 = -1e9, by1 = -1e9;
    for (let j = 0; j < m; j++) {
      const x = qx[j] = this.rx[keep[j]], y = qy[j] = this.ry[keep[j]];
      if (x < bx0) bx0 = x; if (x > bx1) bx1 = x; if (y < by0) by0 = y; if (y > by1) by1 = y;
    }
    const hit = [];
    if (m >= 3) for (const r of this.recs) {
      if (r.erased || r.x1 < bx0 || r.x0 > bx1 || r.y1 < by0 || r.y0 > by1) continue;
      let inside;
      if (r.tape) inside = inPoly((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2, qx, qy, m);
      else {
        const step = Math.max(1, Math.floor(r.n / 24));
        let c = 0, k = 0;
        for (let i = 0; i < r.n; i += step) { k++; if (inPoly(r.px[i], r.py[i], qx, qy, m)) c++; }
        inside = c >= 0.6 * k;
      }
      if (inside) hit.push(r);
    }
    // the text boxes whose middle lies inside the loop (the host's: [{ id, b }])
    const boxes = m >= 3 && this.o.boxesIn ? this.o.boxesIn((x, y) => inPoly(x, y, qx, qy, m)) || [] : [];
    this._select(hit, boxes);
  }
  // a finished stroke made by a tool: onto the page's layer, to the store, one undo step
  _commit(stroke) {
    const rec = this._mkRec(stroke);
    this._insert(rec);
    this._put(rec);
    this.count++;
    this._action({ type: 'add', hlcs: [stroke.hlc], undoDel: true });
    if (this.o.onStroke) this.o.onStroke(stroke);
    if (this.o.onCount) this.o.onCount(this.count);
    this._tapesChanged();
    return rec;
  }

  // ----- tapes: opened and covered (never stored) -----
  _peekAt(x, y) {
    const rs = this.recs;
    for (let i = rs.length - 1; i >= 0; i--) {
      const r = rs[i];
      if (!r.tape || r.erased || x < r.x0 || x > r.x1 || y < r.y0 || y > r.y1) continue;
      r.peek = !r.peek;
      this._touch(r);
      this._tapesChanged();
      return true;
    }
    return false;
  }
  coverAll() {
    let n = 0;
    for (const r of this.recs) if (r.tape && r.peek) { r.peek = false; n++; this._touch(r); }
    if (n) this._tapesChanged();
    return n;
  }
  tapeStats() {
    let n = 0, open = 0;
    for (const r of this.recs) if (r.tape && !r.erased) { n++; if (r.peek) open++; }
    return { n, open };
  }
  _tapesChanged() {
    const s = this.tapeStats(), key = s.n + '/' + s.open;
    if (key === this.tapeKey) return;
    this.tapeKey = key;
    if (this.o.onTapes) this.o.onTapes(s);
  }

  // ----- the selection (the lasso's): move, recolour, duplicate, delete -----
  // A stored stroke is never changed: a changed stroke is written as a new stroke and the old one
  // is marked deleted, both in one undo step.
  // 2026-12-17 (his ask: what is written on a note moves with it): the strokes that lie inside a
  // box [x0, y0, x1, y1] (sheet units) ride with it when it is moved, stretched or carried away
  // (own: the host's test for one of them, 2026-12-22: false for what was there before the box and stays)
  _inside(b, own) {
    const m = 3;
    return this.recs.filter(r => !r.erased && !r.tmp && !r.tape && r.x0 >= b[0] - m && r.x1 <= b[2] + m && r.y0 >= b[1] - m && r.y1 <= b[3] + m && (!own || own(r)));
  }
  inkIn(b) { return b ? this._inside(b).length : 0; }
  insideRecs(b, own) { return b ? this._inside(b, own) : []; }
  // 2026-12-17: a stroke drawn elsewhere (the notes' split / full 3D view) put on the page with the
  // pen's or highlighter's current colour and width: one ordinary stroke, one undo step
  // (look: { colour, width } it was drawn with, when that is not the pen's now)
  addStroke(points, hl, look) {
    if (!points || points.length < 1 || this.count >= K.MAX_STROKES) return null;
    const { colour, width } = look || this.penNow(hl);
    const stroke = { hlc: this.stamp(), tool: hl ? 'highlighter' : 'pen', colour, width, smooth: K.SMOOTH, press: false,
      points: points.map((p, i) => ({ x: q4(clamp(p.x, 0, this.sheet.w)), y: q4(clamp(p.y, 0, this.sheet.h)), p: 0.5, t: Math.max(0, Math.round(p.t != null ? p.t : i * 8)) })) };
    for (let i = 1; i < stroke.points.length; i++) if (stroke.points[i].t < stroke.points[i - 1].t) stroke.points[i].t = stroke.points[i - 1].t;
    return this._commit(stroke);
  }
  penNow(hl) { const sel = this.sel[hl ? 'highlighter' : 'pen']; return { colour: sel.c, width: sel.w }; }
  // a stroke that is not on the page (nor stored), for paintRec: look { hl, colour, width }
  looseRec(points, look) { return this._mkRec({ hlc: '', tool: look.hl ? 'highlighter' : 'pen', colour: look.colour, width: look.width, smooth: K.SMOOTH, press: false, points: points.map(p => ({ ...p, p: 0.5 })) }); }
  penLook(hl) { const sel = this.sel[hl ? 'highlighter' : 'pen'], tab = hl ? PALETTE.highlighter : PALETTE.pen; return { col: tab.colours[sel.c] || tab.colours[0], W: tab.widths[sel.w] != null ? tab.widths[sel.w] : tab.widths[hl ? 0 : 1], alpha: hl ? K.HL_ALPHA : 1 }; }
  // the box from was made the size of to: the strokes inside it are stretched with it (one undo step)
  reshape(from, to, boxAct, own) {
    const recs = this._inside(from, own);
    if (!recs.length) { if (boxAct) this.boxAction(boxAct); return false; }
    const kx = (to[2] - to[0]) / Math.max(1, from[2] - from[0]), ky = (to[3] - to[1]) / Math.max(1, from[3] - from[1]);
    const f = p => ({ x: q4(to[0] + (p.x - from[0]) * kx), y: q4(to[1] + (p.y - from[1]) * ky), p: p.p, t: p.t });
    this._replace(recs, s => ({ ...s, points: s.points.map(f) }), 'move', boxAct);
    return true;
  }
  // 2026-12-17: strokes lifted off the page while the host shows them elsewhere (a 3D picture being
  // turned: they turn with the model), then put back as they were (drop) or where they went (land)
  lift(b, own) {
    const recs = this._inside(b, own);
    for (const r of recs) { r.tmp = true; this._touch(r); }
    return recs;
  }
  drop(recs) { if (!recs || !recs.length) return; for (const r of recs) r.tmp = false; this._show(recs.filter(shown)); }
  // fns[i]({ x, y }) -> { x, y }: where each stroke's points went; one undo step with the host's boxAct
  land(recs, fns, boxAct) {
    if (!recs || !recs.length) { if (boxAct) this.boxAction(boxAct); return; }
    let i = 0;
    this._replace(recs, s => { const f = fns[i++] || (p => p); return { ...s, points: s.points.map(p => { const q = f(p); return { x: q4(q.x), y: q4(q.y), p: p.p, t: p.t }; }) }; }, 'move', boxAct);
    for (const r of recs) r.tmp = false;
  }
  paintRec(ctx, rec, alpha = 1) {
    if (!rec.tape) this._paint(ctx, rec, false, alpha);
  }
  // the riding strokes leave the page's layer for the live one (moved there by the view's transform)
  _ride(st, b, own) {
    st.recs = this._inside(b, own);
    if (!st.recs.length) return;
    for (const r of st.recs) { r.tmp = true; this._touch(r); }
    this._drawRiders(st.recs);
  }
  _drawRiders(recs) {
    const lx = this.lx;
    if (!lx) return;
    this._liveUnder(false);
    shared().live.style.opacity = '1';
    this._clearLive();
    this._setT(lx);
    for (let i = recs.length - 1; i >= 0; i--) if (recs[i].hl) this._paint(lx, recs[i]);
    for (const r of recs) if (!r.hl) this._paint(lx, r);
  }
  // the ride ends: the strokes back on the page's layer as they were
  _unride(st) {
    if (!st.recs || !st.recs.length) return;
    for (const r of st.recs) r.tmp = false;
    this._show(st.recs);
    st.recs = null;
    this._clearLive();
  }
  _replace(recs, fn, type, boxAct) {
    const fresh = [], olds = [];
    for (const r of recs) {
      const o = r.s, s = fn({ tool: o.tool, colour: o.colour, width: o.width, smooth: o.smooth, press: !!o.press, points: o.points });
      s.hlc = this.stamp();
      const nr = this._mkRec(s);
      nr.peek = r.peek;
      this._insert(nr); fresh.push(nr); olds.push(r.hlc);
      if (this.o.onStroke) this.o.onStroke(s);
    }
    this._giveMarks(olds.map(id => this._mark(id, true)));
    this._show(fresh);
    const a = { type, hlcs: [], parts: [{ hlcs: fresh.map(r => r.hlc), undoDel: true }, { hlcs: olds, undoDel: false }] };
    if (boxAct) a.box = boxAct;
    this._action(a);
    return fresh;
  }
  _select(recs, boxes) {
    recs = recs || []; boxes = boxes || [];
    this.selection = recs.length || boxes.length ? { recs, boxes, box: selBox(recs, boxes) } : null;
    this._drawSelection();
    this._selChanged();
  }
  clearSelection() {
    if (!this.selection) return;
    this.selection = null;
    if (!this.st) this._clearLive();
    this._selChanged();
  }
  _selChanged() { if (this.o.onSelection) this.o.onSelection(this.selectionInfo()); }
  // { n, pens, rect: the box in window coordinates } or null
  selectionInfo() {
    const sel = this.selection;
    if (!sel) return null;
    const r = this.host.getBoundingClientRect(), v = this.view, b = sel.box;
    const nb = (sel.boxes || []).length;
    return { n: sel.recs.length + nb, pens: sel.recs.filter(x => !x.hl && !x.tape).length + nb, ids: sel.recs.map(x => x.hlc), boxes: (sel.boxes || []).map(x => x.id),
      rect: { l: r.left + v.ox + b[0] * v.s, t: r.top + v.oy + b[1] * v.s, r: r.left + v.ox + b[2] * v.s, b: r.top + v.oy + b[3] * v.s } };
  }
  _drawSelection(withInk) {
    const lx = this.lx, sel = this.selection;
    if (!lx) return;
    this._liveUnder(false);
    shared().live.style.opacity = '1';
    this._clearLive();
    if (!sel) return;
    this._setT(lx);
    if (withInk) {
      for (let i = withInk.length - 1; i >= 0; i--) if (withInk[i].hl) this._paint(lx, withInk[i]);
      for (const r of withInk) if (!r.hl && !r.tape) this._paint(lx, r);
      for (const r of withInk) if (r.tape) this._paint(lx, r);
    }
    const s = this.view.s, m = 6 / s, b = sel.box;
    lx.save();
    lx.strokeStyle = K.SEL; lx.lineWidth = 1.5 / s; lx.setLineDash([6 / s, 4 / s]);
    lx.strokeRect(b[0] - m, b[1] - m, b[2] - b[0] + 2 * m, b[3] - b[1] + 2 * m);
    lx.setLineDash([]); lx.fillStyle = '#ffffff';
    for (const [x, y] of [[b[0] - m, b[1] - m], [b[2] + m, b[1] - m], [b[0] - m, b[3] + m], [b[2] + m, b[3] + m]]) {
      lx.beginPath(); lx.arc(x, y, 3.5 / s, 0, TAU); lx.fill(); lx.stroke();
    }
    lx.restore();
  }
  recolourSelection(colour) {
    const sel = this.selection;
    if (!sel || this.st) return 0;
    const pens = sel.recs.filter(r => !r.hl && !r.tape && r.s.colour !== colour);
    if (PALETTE.pen.colours[colour] == null) return 0;
    const m = sel.boxes && sel.boxes.length && this.o.onBoxOp ? this.o.onBoxOp('recolour', sel.boxes, colour) : null;
    if (!pens.length && !m) return 0;
    const rest = sel.recs.filter(r => !pens.includes(r));
    const fresh = this._replace(pens, s => ({ ...s, colour }), 'recolour', m && m.act);
    this.selection = { recs: rest.concat(fresh), boxes: m ? m.boxes : sel.boxes || [], box: sel.box };
    this._drawSelection();
    this._selChanged();
    return fresh.length + (m ? m.boxes.length : 0);
  }
  duplicateSelection() {
    const sel = this.selection;
    if (!sel || this.st) return 0;
    if (this.count + sel.recs.length > K.MAX_STROKES) { if (this.o.onFull) this.o.onFull(); return 0; }
    const b = sel.box, d = K.DUP_SHIFT;
    const dx = b[2] + d <= this.sheet.w ? d : -Math.min(d, Math.max(0, b[0])), dy = b[3] + d <= this.sheet.h ? d : -Math.min(d, Math.max(0, b[1]));
    const fresh = [];
    const m = sel.boxes && sel.boxes.length && this.o.onBoxOp ? this.o.onBoxOp('duplicate', sel.boxes, dx, dy) : null;
    for (const r of sel.recs) {
      const o = r.s, s = { hlc: this.stamp(), tool: o.tool, colour: o.colour, width: o.width, smooth: o.smooth, press: !!o.press,
        points: o.points.map(p => ({ x: p.x + dx, y: p.y + dy, p: p.p, t: p.t })) };
      const nr = this._mkRec(s);
      this._insert(nr); fresh.push(nr);
      if (this.o.onStroke) this.o.onStroke(s);
    }
    this.count += fresh.length;
    const a = { type: 'add', hlcs: fresh.map(r => r.hlc), undoDel: true };
    if (m) a.box = m.act;
    this._action(a);
    if (this.o.onCount) this.o.onCount(this.count);
    const boxes = m ? m.boxes : [];
    this.selection = fresh.length || boxes.length ? { recs: fresh, boxes, box: selBox(fresh, boxes) } : null;
    this._show(fresh);
    this._drawSelection();
    this._tapesChanged();
    this._selChanged();
    return fresh.length + boxes.length;
  }
  deleteSelection() {
    const sel = this.selection;
    if (!sel || this.st) return 0;
    const ids = sel.recs.map(r => r.hlc);
    const m = sel.boxes && sel.boxes.length && this.o.onBoxOp ? this.o.onBoxOp('delete', sel.boxes) : null;
    this.selection = null;
    this._giveMarks(ids.map(id => this._mark(id, true)));
    const a = { type: 'erase', hlcs: ids, undoDel: false };
    if (m) a.box = m.act;
    this._action(a);
    this._clearLive();
    this._selChanged();
    return ids.length + (m ? m.act.off.length : 0);
  }
  // "Clear page": every stroke that shows is marked deleted, as one undo step
  // the strokes inside b go (a picture deleted with what was drawn on it), with the host's boxAct: one step
  eraseIn(b, boxAct, own) {
    const ids = b ? this._inside(b, own).map(r => r.hlc) : [];
    if (!ids.length) { if (boxAct) this.boxAction(boxAct); return 0; }
    this._giveMarks(ids.map(id => this._mark(id, true)));
    const a = { type: 'erase', hlcs: ids, undoDel: false };
    if (boxAct) a.box = boxAct;
    this._action(a);
    return ids.length;
  }
  clearAll() {
    this.endStroke('undo');
    if (this.selection) this.clearSelection();
    const ids = this.recs.filter(r => !r.erased).map(r => r.hlc);
    const m = this.o.onBoxOp ? this.o.onBoxOp('clear') : null;         // the text boxes go with the ink, in the same step
    if (!ids.length && !m) return 0;
    this._giveMarks(ids.map(id => this._mark(id, true)));
    const a = { type: 'erase', hlcs: ids, undoDel: false };
    if (m) a.box = m.act;
    this._action(a);
    return ids.length + (m ? m.act.off.length : 0);
  }

  // ----- test hooks: only when the address holds inktest=1 (N11) -----
  dispatch(type, e) {
    const f = this._h[type];
    if (f) f(e);
  }
  _testHooks() {
    if (typeof location === 'undefined' || !/[?&]inktest=1(&|$)/.test(location.search)) return;
    const self = this;
    window.__ink = {
      inst: self,
      feed(type, stub) { self.dispatch(type, stub); },
      stallFrames(ms) { self.stall = ms; },
      get lastLiveMs() { return self.lastLiveMs; },
      get lastLiveN() { return self.lastLiveN; },
      canvases() { return self.canvases(); },
    };
    V.active = this;
  }
}

// brief 48: a page that is not open, drawn into ctx at k device px per sheet unit (the pages over and
// under the open one). o: { sheet, strokes (as Ink takes them), marks, kind ('lined' | 'grid' |
// 'blank'), img (a drawable: a view page's still), holes (picture boxes), decor(ctx) }. A tape is
// drawn closed, as on a picture of the page.
// Whole in one go (paintSheet), or a little at a time (sheetPainting: work( end ) as Ink.painting's).
export function paintSheet(ctx, o) { sheetPainting(ctx, o).work(Infinity); }
export function sheetPainting(ctx, o) {
  const p = Object.create(Ink.prototype), from = o.strokes || [];
  p.sheet = o.sheet; p.speedThin = false; p.recs = []; p.byId = new Map(); p.marks = new Map(); p.ver = 0;
  p.bgState = { kind: o.kind || 'blank', paper: o.paper || null };
  p.o = { ruleHoles: () => o.holes || [], decor: o.decor || null };
  let n = 0, job = null;
  return { ok: true, work: end => {
    while (n < from.length) {
      const s = o.toInk ? o.toInk(from[n]) : from[n];
      n++;
      if (s && s.points && s.points.length) p._insert(p._mkRec(s));
      if (!(n & 7) && performance.now() >= end) return false;
    }
    if (!job) { for (const m of o.marks || []) p._applyMark(m); job = p.painting(ctx, o.k, true, o.img); }
    return job.work(end);
  } };
}
