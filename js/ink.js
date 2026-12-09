// ink.js - Pencil drawing for the note page (stage 3a, STAGE3A-SPEC section 3).
// Plain ES module, no dependency, no store. The host supplies stamp(), the hand-over callbacks
// and the undo list. Two canvases (committed and live) are made once per visit and reused.
//
//   const ink = new Ink(areaEl, { sheet:{w,h}, strokes, marks, tool, stamp, count,
//        onStroke, onMarks, onCount, onPencilSeen, ...});
//   ink.setStrokes(strokes, marks); ink.setTool({tool,colour,width}); ink.undo(); ink.redo(); ink.release();

export const PALETTE = {
  pen: { colours: ['#1d1d1f', '#1a5fd6', '#d12a2a', '#18864b', '#ffffff'], widths: [1.5, 2.5, 5] },
  highlighter: { colours: ['#ffd400', '#5fe07a', '#ff7ac8'], widths: [14, 28] },
};
export const K = {
  STREAMLINE: 0.5, PRESSURE_EASE: 0.5, SPEED_EASE: 0.3, MIN_GAP: 1, P_LOW: 0.35, P_SPAN: 0.65,
  NOPRESS_SPREAD: 0.02, THIN_MAX: 0.45, V_REF: 1.2, SMOOTH: 1,
  CORNER_DEV: 1, JOIN_TURN: 0.9,
  RDP_PX: 0.5, PRESS_ADD: 0.08, MAX_SAMPLES: 20000, MAX_STROKES: 6000, UNDO_MAX: 100,
  TENTATIVE_MS: 150, PALM_MS: 300, PALM_PX: 80, ERASER_PX: 10, HL_ALPHA: 0.35,
  PAPER: '#fbfaf6', RULE: '#c8d0dc', RULE_STEP: 32, RULE_TOP: 96, MAX_PIXELS: 3500000, ZOOM_MAX: 4,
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
function orient(ax, ay, bx, by, cx, cy) { return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax); }
function segSeg2(ax, ay, bx, by, cx, cy, dx, dy) {
  const o1 = orient(ax, ay, bx, by, cx, cy), o2 = orient(ax, ay, bx, by, dx, dy);
  const o3 = orient(cx, cy, dx, dy, ax, ay), o4 = orient(cx, cy, dx, dy, bx, by);
  if (((o1 > 0 && o2 < 0) || (o1 < 0 && o2 > 0)) && ((o3 > 0 && o4 < 0) || (o3 < 0 && o4 > 0))) return 0;
  return Math.min(pSeg2(ax, ay, cx, cy, dx, dy), pSeg2(bx, by, cx, cy, dx, dy),
    pSeg2(cx, cy, ax, ay, bx, by), pSeg2(dx, dy, ax, ay, bx, by));
}

// ---------- per visit state: canvases are made once and reused (3.10, DT22) ----------
const V = { press: { pen: false, mouse: false, touch: false }, ink: null, live: null, bg: null, bgImg: null,
  short: null, shortLive: 0, active: null };
export function resetVisit() { V.press = { pen: false, mouse: false, touch: false }; }
function mkEl(tag, id) { const e = document.createElement(tag); if (id) e.id = id; return e; }
function shared() {
  if (!V.ink) {
    V.ink = mkEl('canvas', 'np-ink'); V.live = mkEl('canvas', 'np-live'); V.short = mkEl('canvas');
    V.bg = mkEl('div', 'np-bg'); V.bgImg = mkEl('img');
    for (const c of [V.ink, V.live, V.bg]) {
      const s = c.style; s.position = 'absolute'; s.left = '0'; s.top = '0'; s.pointerEvents = 'none';
      s.transformOrigin = '0 0';
    }
    V.bgImg.style.cssText = 'width:100%;height:100%;display:block;pointer-events:none';
    V.bgImg.draggable = false;
    V.bg.style.backgroundColor = K.PAPER;
    V.bg.appendChild(V.bgImg);
    V.ink.width = V.ink.height = V.live.width = V.live.height = V.short.width = V.short.height = 1;
  }
  return V;
}
function release1(c) {
  try { const x = c.getContext('2d'); if (x) { x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, c.width, c.height); } } catch (e) { /* none */ }
  c.width = 1; c.height = 1;
}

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
    this.view = { s: 1, ox: 0, oy: 0 }; this.base = { s: 1, ox: 0, oy: 0 };
    this.aw = 1; this.ah = 1; this.fit = 1; this.ratio = 1; this.rl = 0; this.rt = 0;
    this.cx = null; this.lx = null; this.dead = false;
    this.redrawDue = false; this.cssDirty = false; this.raf = 0; this.wheelTimer = 0; this.stall = 0;
    this.eraseBox = null; this.circle = null;
    this.lastLiveMs = 0; this.lastEndMs = 0; this.lastEraseMs = 0; this.lastEraseFrameMs = 0; this.lastRedrawMs = 0;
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
    h.appendChild(v.bg); h.appendChild(v.ink); h.appendChild(v.live);
    const on = (t, ev, fn, opt) => { t.addEventListener(ev, fn, opt); (this.off = this.off || []).push(() => t.removeEventListener(ev, fn, opt)); };
    const wrap = fn => e => { try { fn.call(this, e); } catch (err) { this.diag.errors++; this.lastError = String(err && err.stack || err); } };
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
    this.view = { s: this.fit, ox: 0, oy: 0 }; this._clamp(this.view);
    this.base = { ...this.view };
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

  _sizeCanvases() {
    const v = shared(), aw = this.aw, ah = this.ah;
    let ratio = Math.min(window.devicePixelRatio || 1, 2);
    if (aw * ratio * ah * ratio > K.MAX_PIXELS) ratio = Math.sqrt(K.MAX_PIXELS / (aw * ah));
    this.cx = this.lx = null;
    for (const r of [ratio, 1, 0.75]) {
      const pw = Math.max(1, Math.round(aw * r)), ph = Math.max(1, Math.round(ah * r));
      let a = null, b = null;
      try {
        v.ink.width = pw; v.ink.height = ph; v.live.width = pw; v.live.height = ph;
        a = v.ink.getContext('2d'); b = v.live.getContext('2d');
      } catch (e) { a = b = null; }
      if (a && b) { this.cx = a; this.lx = b; this.ratio = r; break; }
      this.diag.canvas_fail++;
    }
    for (const c of [v.ink, v.live]) { c.style.width = aw + 'px'; c.style.height = ah + 'px'; }
    if (!this.cx) { this.ratio = 1; v.ink.width = v.ink.height = v.live.width = v.live.height = 1; }
    this.base = { ...this.view };
  }

  resize() {
    if (this.dead) return;
    const m0 = { w: this.aw, h: this.ah }, ov = this.view, oldFit = this.fit;
    const cxs = this.aw ? ((this.aw / 2 - ov.ox) / ov.s) : 0, cys = ((this.ah / 2 - ov.oy) / ov.s);
    const m = this._measure();
    if (!m.changed) return;
    // a size change ends her stroke (3.4); the same pointer's next move starts a new one
    this.endStroke('resize');
    const rel = ov.s / oldFit;
    this.view = { s: this.fit * rel, ox: 0, oy: 0 };
    this.view.ox = this.aw / 2 - cxs * this.view.s; this.view.oy = this.ah / 2 - cys * this.view.s;
    this._clamp(this.view);
    this._sizeCanvases();
    this._applyBg(); this._applyTransform();
    this.redrawDue = true; this._sched();
    void m0;
  }

  release() {
    if (this.dead) return;
    this.endStroke('release');
    this.dead = true;
    if (this.raf) { (window.cancelAnimationFrame || clearTimeout)(this.raf); this.raf = 0; }
    clearTimeout(this.wheelTimer);
    for (const f of this.off || []) f();
    if (this.ro) this.ro.disconnect();
    const v = shared();
    release1(v.ink); release1(v.live);
    for (const e of [v.ink, v.live, v.bg]) { e.style.transform = ''; if (e.parentNode) e.parentNode.removeChild(e); }
    this._clearBgImg();
    this.cx = this.lx = null;
    if (V.active === this) V.active = null;
    if (this.pencilSeen && this.finger) { this.finger = false; if (this.o.onFinger) this.o.onFinger(false); }   // Q43 (a)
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
    const hl = s.tool === 'highlighter', tab = hl ? PALETTE.highlighter : PALETTE.pen;
    const W = tab.widths[s.width] != null ? tab.widths[s.width] : tab.widths[hl ? 0 : 1];
    const col = tab.colours[s.colour] != null ? tab.colours[s.colour] : tab.colours[0];
    return { s, hlc: s.hlc, n, px, py, pp, pt, W, col, hl, press: !!s.press && !hl, x0, y0, x1, y1, geo: null, geoKey: 0,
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
    this.recs = []; this.byId = new Map(); this.marks = new Map();
    for (const s of strokes) if (s && s.points && s.points.length) this._insert(this._mkRec(s));
    for (const m of marks || []) this._applyMark(m);
    this.count = (quiet && this.o.count != null) ? this.o.count : strokes.length;
    if (!quiet) { this.redrawDue = true; this._sched(); }
    else if (this.cx) this.fullRedraw();
  }
  _applyMark(m) {
    const cur = this.marks.get(m.stroke);
    if (!cur || cmpStamp(m.hlc, cur.hlc) > 0) this.marks.set(m.stroke, { del: !!m.del, hlc: m.hlc });
    const r = this.byId.get(m.stroke);
    if (r) { const mm = this.marks.get(m.stroke); r.erased = !!mm.del; }
  }
  _tab(rec) { return rec.hl ? PALETTE.highlighter : PALETTE.pen; }

  setTool(t, quiet) {
    if (!quiet) this.endStroke('tool');
    if (t.tool) this.tool = t.tool;
    const k = this.tool === 'highlighter' ? 'highlighter' : 'pen';
    if (t.colour != null) this.sel[k].c = t.colour;
    if (t.width != null) this.sel[k].w = t.width;
  }
  setFinger(on) { this.finger = !!on; }     // an open stroke is not changed by it (3.2)
  setBackground(b) {
    this.bgState = b || { kind: 'blank' };
    this._applyBg();
    this.redrawDue = true; this._sched();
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
    if (b.kind === 'img' && b.url) {
      v.bgImg.style.display = 'block'; v.bgImg.src = b.url;
      if (b.revoke) this._revoke = b.url;
      v.bg.style.backgroundColor = K.PAPER;
    } else { this._clearBgImg(); v.bg.style.backgroundColor = K.PAPER; }
    this._applyTransform();
  }

  // ----- view -----
  _clamp(v) {
    v.s = clamp(v.s, this.fit, this.fit * K.ZOOM_MAX);
    const shw = this.sheet.w * v.s, shh = this.sheet.h * v.s;
    v.ox = shw >= this.aw ? clamp(v.ox, this.aw - shw, 0) : (this.aw - shw) / 2;
    v.oy = shh >= this.ah ? clamp(v.oy, this.ah - shh, 0) : (this.ah - shh) / 2;
  }
  getView() { return { scale: this.view.s, ox: this.view.ox, oy: this.view.oy, fit: this.fit, max: this.fit * K.ZOOM_MAX, ratio: this.ratio }; }
  zoomAt(factor, ax, ay) {            // ax, ay in area coordinates
    const v = this.view, s0 = v.s;
    v.s = s0 * factor; this._clamp(v);
    const k = v.s / s0;
    v.ox = ax - (ax - v.ox) * k; v.oy = ay - (ay - v.oy) * k;
    this._clamp(v); this.cssDirty = true; this._sched();
  }
  panBy(dx, dy) { this.view.ox += dx; this.view.oy += dy; this._clamp(this.view); this.cssDirty = true; this._sched(); }
  fitView() { this.view = { s: this.fit, ox: 0, oy: 0 }; this._clamp(this.view); this.cssDirty = true; this.redrawDue = true; this._sched(); }
  settleView() { this.redrawDue = true; this._sched(); }   // ask for the full redraw after a script-driven move
  _applyTransform() {
    const v = shared(), a = this.view, b = this.base;
    const k = a.s / b.s, tx = a.ox - b.ox * k, ty = a.oy - b.oy * k;
    const tr = (Math.abs(k - 1) < 1e-9 && Math.abs(tx) < 1e-6 && Math.abs(ty) < 1e-6) ? '' : 'translate(' + tx + 'px,' + ty + 'px) scale(' + k + ')';
    v.ink.style.transform = tr; v.live.style.transform = tr;
    v.bg.style.transform = 'translate(' + a.ox + 'px,' + a.oy + 'px) scale(' + a.s + ')';
    this.cssDirty = false;
  }

  // ----- the frame loop: all drawing happens here, once per animation frame (3.1) -----
  _sched() {
    if (this.raf || this.dead) return;
    const f = () => this._frame();
    this.raf = (window.requestAnimationFrame ? window.requestAnimationFrame(f) : setTimeout(f, 16));
  }
  _frame() {
    this.raf = 0;
    if (this.dead) return;
    try {
      if (this.stall) { const e = performance.now() + this.stall; while (performance.now() < e) { /* busy */ } }
      const st = this.st;
      if (st && st.kind === 'draw') this._liveFrame();
      else if (st && st.kind === 'erase') this._eraseFrame();
      if (this.cssDirty) this._applyTransform();
      if (this.redrawDue && !this.st && !this.gest && !this.pdrag && !this.wheelTimer) this.fullRedraw();
    } catch (e) { this.diag.errors++; this.lastError = String(e && e.stack || e); }
    if (this.st || this.gest || this.redrawDue || this.cssDirty) this._sched();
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
  _path(ctx, g) {
    const { m, x, y, w, Lx, Ly, Rx, Ry, jx, jy, jw } = g;
    ctx.beginPath();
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
  _paint(ctx, rec) {
    const g = this._geo(rec);
    ctx.fillStyle = rec.col;
    ctx.globalAlpha = rec.hl ? K.HL_ALPHA : 1;
    this._path(ctx, g);
    ctx.fill();
    ctx.globalAlpha = 1;
  }
  _ruling(ctx, scale) {
    const k = this.bgState.kind;
    if (k !== 'lined' && k !== 'grid') return;
    const w = this.sheet.w, h = this.sheet.h;
    ctx.save();
    ctx.strokeStyle = K.RULE; ctx.lineWidth = 1 / scale;
    ctx.beginPath();
    for (let y = K.RULE_TOP; y <= h; y += K.RULE_STEP) { ctx.moveTo(0, y); ctx.lineTo(w, y); }
    if (k === 'grid') for (let x = K.RULE_STEP; x <= w; x += K.RULE_STEP) { ctx.moveTo(x, 0); ctx.lineTo(x, h); }
    ctx.stroke();
    ctx.restore();
  }
  // everything in order into ctx (transform already set); box = sheet-unit window or null
  _paintAll(ctx, box, scale) {
    const rs = this.recs;
    const vis = r => !r.erased && !r.tmp && (!box || (r.x1 + r.W >= box[0] && r.x0 - r.W <= box[2] && r.y1 + r.W >= box[1] && r.y0 - r.W <= box[3]));
    // GLITCH FIX 2026-12-08: highlighters newest first, so a newer one lies UNDER the older ones, exactly as
    // a finished highlighter is put onto the page (destination-over) and as its live stroke shows (under the ink layer)
    for (let i = rs.length - 1; i >= 0; i--) { const r = rs[i]; if (r.hl && vis(r)) this._paint(ctx, r); }
    this._ruling(ctx, scale);
    for (let i = 0; i < rs.length; i++) { const r = rs[i]; if (!r.hl && vis(r)) this._paint(ctx, r); }
  }
  _viewBox() {
    const v = this.view;
    return [(0 - v.ox) / v.s, (0 - v.oy) / v.s, (this.aw - v.ox) / v.s, (this.ah - v.oy) / v.s];
  }
  _setT(ctx) { const r = this.ratio, v = this.view; ctx.setTransform(r * v.s, 0, 0, r * v.s, r * v.ox, r * v.oy); }

  fullRedraw() {
    this.redrawDue = false;
    const t0 = performance.now();
    this.base = { ...this.view };
    const cx = this.cx;
    if (cx) {
      cx.setTransform(1, 0, 0, 1, 0, 0);
      cx.clearRect(0, 0, cx.canvas.width, cx.canvas.height);
      this._setT(cx);
      cx.save(); cx.beginPath(); cx.rect(0, 0, this.sheet.w, this.sheet.h); cx.clip();
      this._paintAll(cx, this._viewBox(), this.ratio * this.view.s);
      cx.restore();
    }
    this._applyTransform();
    this.lastRedrawMs = performance.now() - t0;
  }
  // redraw one box (sheet units): clip, clear, draw again what crosses it (3.7)
  _redrawBox(b) {
    const cx = this.cx; if (!cx) return;
    const r = this.ratio, v = this.view;
    const dx = Math.floor((b[0] * v.s + v.ox) * r) - 1, dy = Math.floor((b[1] * v.s + v.oy) * r) - 1;
    const dw = Math.ceil((b[2] - b[0]) * v.s * r) + 3, dh = Math.ceil((b[3] - b[1]) * v.s * r) + 3;
    cx.save();
    cx.setTransform(1, 0, 0, 1, 0, 0);
    cx.beginPath(); cx.rect(dx, dy, dw, dh); cx.clip();
    cx.clearRect(dx, dy, dw, dh);
    this._setT(cx);
    cx.beginPath(); cx.rect(0, 0, this.sheet.w, this.sheet.h); cx.clip();
    this._paintAll(cx, [b[0] - 2 / v.s, b[1] - 2 / v.s, b[2] + 2 / v.s, b[3] + 2 / v.s], r * v.s);
    cx.restore();
  }

  // ----- thumbnails and pictures: the sheet alone, on the short-lived canvas (3.10, 3.12) -----
  snapshot(maxLong, type, quality) {
    const v = shared(), k = Math.min(1, (maxLong || 480) / Math.max(this.sheet.w, this.sheet.h)) || 1;
    const w = Math.max(1, Math.round(this.sheet.w * k)), h = Math.max(1, Math.round(this.sheet.h * k));
    v.short.width = w; v.short.height = h; v.shortLive = 1;
    let url = '';
    try {
      const c = v.short.getContext('2d');
      c.fillStyle = K.PAPER; c.fillRect(0, 0, w, h);
      if (this.bgState.kind === 'img' && v.bgImg.complete && v.bgImg.naturalWidth) c.drawImage(v.bgImg, 0, 0, w, h);
      c.setTransform(k, 0, 0, k, 0, 0);
      this._paintAll(c, null, k);
      url = v.short.toDataURL(type || 'image/jpeg', quality == null ? 0.8 : quality);
    } finally { release1(v.short); v.shortLive = 0; }
    return url;
  }

  canvases() {
    const v = shared(), out = [];
    for (const c of [v.ink, v.live]) out.push({ id: c.id, w: c.width, h: c.height, attached: !!c.parentNode });
    return { canvases: out, short: v.shortLive, shortSize: [v.short.width, v.short.height] };
  }

  // ----- input: Pointer Events (3.1 to 3.4) -----
  _time(e) { return e && e.timeStamp != null ? e.timeStamp : performance.now(); }
  _touchPrevent(e) {
    const l = e.changedTouches;
    if (!l) return;
    for (let i = 0; i < l.length; i++) if (l[i].touchType === 'stylus') { e.preventDefault(); return; }
  }
  _key(e) {
    const t = e.target, tag = t && t.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (t && t.isContentEditable)) return;
    if (!(e.ctrlKey || e.metaKey)) return;
    const k = (e.key || '').toLowerCase();
    if (k === 'z' && !e.shiftKey) { e.preventDefault(); this.undo(); }
    else if (k === 'y' || (k === 'z' && e.shiftKey)) { e.preventDefault(); this.redo(); }
  }
  _toSheet(cx, cy) { const v = this.view; return [(cx - this.rl - v.ox) / v.s, (cy - this.rt - v.oy) / v.s]; }
  _inSheet(x, y) { return x >= 0 && y >= 0 && x <= this.sheet.w && y <= this.sheet.h; }
  _live() { return [...this.ptr.values()].filter(p => p.type === 'touch' && (p.role === 'free' || p.role === 'draw')); }

  _down(e) {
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
      this.pencilSeen = true; this.finger = false;
      if (this.o.onPencilSeen) this.o.onPencilSeen({ finger: false });
    }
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
      usePress: !hl && V.press[kind], W: 0,
    };
    st.W = (hl ? PALETTE.highlighter : PALETTE.pen).widths[sel.w];
    if (st.W == null) st.W = hl ? 14 : 2.5;
    st.col = (hl ? PALETTE.highlighter : PALETTE.pen).colours[sel.c] || (hl ? '#ffd400' : '#1d1d1f');
    // GLITCH FIX 2026-12-08: a live highlighter is shown UNDER the committed layer (pen ink stays crisp on
    // top, as after the commit); pen strokes and the eraser circle are shown over it
    { const v = shared(), h = this.host;
      if (v.ink.parentNode === h && v.live.parentNode === h) {
        if (hl && !eraser) { if (v.live.nextSibling !== v.ink) h.insertBefore(v.live, v.ink); }
        else if (v.ink.nextSibling !== v.live) h.insertBefore(v.live, v.ink.nextSibling);
      } }
    if (!eraser) {
      const lx = this.lx;
      if (lx) {
        lx.setTransform(1, 0, 0, 1, 0, 0); lx.clearRect(0, 0, lx.canvas.width, lx.canvas.height);
        lx.lineCap = 'round'; lx.lineJoin = 'round'; lx.strokeStyle = st.col; lx.fillStyle = st.col;
      }
      shared().live.style.opacity = hl ? String(K.HL_ALPHA) : '1';
      this.pe[0] = 0;
    }
    this._addSample(st, x, y, e.pressure == null ? 0.5 : e.pressure, e.timeStamp != null ? e.timeStamp : t);
    if (eraser) this._eraseFeed(st, false);
    st.dirty = true; this.lastRaw = 0;
    this._sched();
    return true;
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
      this.view.ox += e.clientX - this.pdrag.x; this.view.oy += e.clientY - this.pdrag.y;
      this.pdrag.x = e.clientX; this.pdrag.y = e.clientY;
      this._clamp(this.view); this.cssDirty = true; this._sched(); return;
    }
    let rec = this.ptr.get(e.pointerId);
    if (!rec) {
      // a pen move with the button down and no open stroke: Scribble may have taken the pointerdown (3.3, 3.4)
      if (type === 'pen' && (e.buttons & 1) && !this.st) {
        const r = this.host.getBoundingClientRect(); this.rl = r.left; this.rt = r.top;
        if (!this.pencilSeen) { this.pencilSeen = true; this.finger = false; if (this.o.onPencilSeen) this.o.onPencilSeen({ finger: false }); }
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
      st.pred = null;
      if (typeof e.getPredictedEvents === 'function') {
        try {
          const pl = e.getPredictedEvents();
          if (pl && pl.length) { const a = []; for (const c of pl) a.push((c.clientX - rl - v.ox) * ix, (c.clientY - rt - v.oy) * ix); st.pred = a; }
        } catch (x) { st.pred = null; }
      }
    } else {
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
    if (this.pdrag && this.pdrag.id === e.pointerId) { this.pdrag = null; this.redrawDue = true; this._sched(); return; }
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
    if (this.pdrag && this.pdrag.id === e.pointerId) { this.pdrag = null; this.redrawDue = true; this._sched(); return; }
    const rec = this.ptr.get(e.pointerId);
    if (!rec) return;
    this.ptr.delete(e.pointerId);
    if (type === 'touch') return this._touchEnd(rec, e, t, false);
    if (type === 'pen') this.lastPenEnd = t;
    if (this.st && this.st.pid === e.pointerId) { this.diag.cancel++; this.endStroke('cancel', e, t); }
  }
  _lost(e) {
    const t = this._time(e);
    if (this.pdrag && this.pdrag.id === e.pointerId) { this.pdrag = null; this.redrawDue = true; this._sched(); return; }
    const st = this.st;
    if (st && st.pid === e.pointerId && st.type !== 'touch') {
      const rec = this.ptr.get(e.pointerId); this.ptr.delete(e.pointerId);
      if (rec && rec.type === 'pen') this.lastPenEnd = t;
      this.endStroke('lost', e, t);
    }
  }

  // ----- touch (fingers) -----
  _touchDown(e, t) {
    const rec = { id: e.pointerId, type: 'touch', cx: e.clientX, cy: e.clientY, w: e.width || 0, h: e.height || 0, t0: t, role: 'free' };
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
    if (this.finger) this._beginStroke(rec, e, t, false);          // stays 'free' when nothing starts
  }
  _touchMove(rec, e, t) {
    if (this.gest && (rec.id === this.gest.a || rec.id === this.gest.b)) return this._gestMove(rec);
    if (rec.role === 'draw' && this.st && this.st.pid === rec.id) {
      this._samples(this.st, e, t);
      if (this.st && !this.st.resolved && t - this.st.t0 >= K.TENTATIVE_MS) this.st.resolved = true;
    } else if (rec.role === 'draw' && !this.st && rec.resume) {
      this._beginStroke(rec, e, t, true);
    }
  }
  _touchEnd(rec, e, t, up) {
    if (this.st && this.st.pid === rec.id) { if (!up) this.diag.cancel++; this.endStroke(up ? 'up' : 'cancel', e, t); }
    const g = this.gest;
    if (g && (rec.id === g.a || rec.id === g.b)) {
      const otherId = rec.id === g.a ? g.b : g.a, o = this.ptr.get(otherId);
      if (g.mode === 'pinch' && o) { g.mode = 'pan1'; g.id = otherId; g.lx = o.cx; g.ly = o.cy; }
      else this._endGesture(false);
    }
    if (!this._anyTouchLive()) this.palmLock = false;
  }
  _anyTouchLive() { for (const p of this.ptr.values()) if (p.type === 'touch') return true; return false; }
  _dropStroke() {
    const st = this.st; this.st = null;
    if (st && st.kind === 'erase') for (const r of st.hits) r.tmp = false;
    const lx = this.lx; if (lx) { lx.setTransform(1, 0, 0, 1, 0, 0); lx.clearRect(0, 0, lx.canvas.width, lx.canvas.height); }
    shared().live.style.opacity = '1';
    if (st && st.hits && st.hits.length) { this.redrawDue = true; this._sched(); }
  }
  _startGesture(a, b) {
    a.role = 'gesture'; b.role = 'gesture';
    const dx = b.cx - a.cx, dy = b.cy - a.cy;
    const m = [(a.cx + b.cx) / 2 - this.rl, (a.cy + b.cy) / 2 - this.rt];
    this.gest = { a: a.id, b: b.id, mode: 'pinch', d0: Math.max(1, Math.hypot(dx, dy)), m0: m, v0: { ...this.view } };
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
      this._clamp(v);
    } else if (rec.id === g.id) {
      v.ox += rec.cx - g.lx; v.oy += rec.cy - g.ly; g.lx = rec.cx; g.ly = rec.cy;
      this._clamp(v);
    }
    this.cssDirty = true; this._sched();
  }
  _endGesture(byPen) {
    const g = this.gest; this.gest = null;
    if (byPen && g) for (const id of [g.a, g.b]) { const p = this.ptr.get(id); if (p) p.role = 'ignored'; }
    this.redrawDue = true; this._sched();
  }

  _wheel(e) {
    e.preventDefault();
    if (this.st) return;
    const r = this.host.getBoundingClientRect(); this.rl = r.left; this.rt = r.top;
    const mul = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? this.ah : 1;
    let dx = (e.deltaX || 0) * mul, dy = (e.deltaY || 0) * mul;
    if (e.ctrlKey) this.zoomAt(Math.pow(1.0015, -dy), e.clientX - this.rl, e.clientY - this.rt);
    else { if (e.shiftKey && !dx) { dx = dy; dy = 0; } this.panBy(-dx, -dy); }
    clearTimeout(this.wheelTimer);
    this.wheelTimer = setTimeout(() => { this.wheelTimer = 0; this.redrawDue = true; this._sched(); }, 150);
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
    // pressure decision, per visit and per input kind (3.5 step 0)
    let press = !!st.usePress;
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
    const pts = [];
    let pt = 0;
    const T0 = this.rt_[0];
    for (let j = 0; j < keep.length; j++) {
      const i = keep[j];
      let tt = Math.round(this.rt_[i] - T0); if (tt < pt) tt = pt; pt = tt;
      pts.push({ x: q4(this.rx[i]), y: q4(this.ry[i]), p: clamp(Math.round(clamp(this.rp[i], 0, 1) * 255), 0, 255) / 255, t: tt });
    }
    this.lastKept = pts.length;
    const stroke = { hlc: this.stamp(), tool: st.tool, colour: st.colour, width: st.width, smooth: K.SMOOTH, press, points: pts };
    // 3. onto the committed layer, then the live layer is cleared
    const rec = this._mkRec(stroke);
    this._insert(rec);
    const cx = this.cx;
    if (cx) {
      try {
        cx.save();
        this._setT(cx);
        cx.beginPath(); cx.rect(0, 0, this.sheet.w, this.sheet.h); cx.clip();
        if (rec.hl) cx.globalCompositeOperation = 'destination-over';
        this._paint(cx, rec);
        cx.restore();
      } catch (x) { this.diag.errors++; try { cx.restore(); } catch (y) { /* none */ } }
    }
    const lx = this.lx;
    if (lx) { lx.setTransform(1, 0, 0, 1, 0, 0); lx.clearRect(0, 0, lx.canvas.width, lx.canvas.height); }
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
  historyState() { return { undo: this.hist.done.length, redo: this.hist.redo.length }; }
  canUndo() { return this.hist.done.length > 0; }
  canRedo() { return this.hist.redo.length > 0; }
  _mark(id, del) { return { stroke: id, del, hlc: this.stamp() }; }
  _giveMarks(ms) {
    for (const m of ms) this._applyMark(m);
    if (ms.length && this.o.onMarks) this.o.onMarks(ms);
  }
  undo() {
    this.endStroke('undo');
    const a = this.hist.done.pop();
    if (!a) return false;
    const ms = a.hlcs.filter(id => this.byId.has(id)).map(id => this._mark(id, a.undoDel));
    this._giveMarks(ms);
    this.hist.redo.push(a);
    this.redrawDue = true; this._sched();
    if (this.o.onHistory) this.o.onHistory(this.historyState());
    return true;
  }
  redo() {
    this.endStroke('undo');
    const a = this.hist.redo.pop();
    if (!a) return false;
    const ms = a.hlcs.filter(id => this.byId.has(id)).map(id => this._mark(id, !a.undoDel));
    this._giveMarks(ms);
    this.hist.done.push(a);
    this.redrawDue = true; this._sched();
    if (this.o.onHistory) this.o.onHistory(this.historyState());
    return true;
  }
  hasErased() { for (const r of this.recs) if (r.erased) return true; return false; }
  restoreErased() {                                                 // Q39 (b): one action, itself undoable
    this.endStroke('undo');
    const ids = this.recs.filter(r => r.erased).map(r => r.hlc);
    if (!ids.length) return 0;
    this._giveMarks(ids.map(id => this._mark(id, false)));
    this._action({ type: 'restore', hlcs: ids, undoDel: true });
    this.redrawDue = true; this._sched();
    return ids.length;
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
      if (n === 1) hit = pSeg2(px[0], py[0], ax, ay, bx, by) <= lim;
      else for (let j = 1; j < n; j++) {
        const sx0 = px[j - 1], sy0 = py[j - 1], sx1 = px[j], sy1 = py[j];
        if (Math.max(sx0, sx1) + h < x0 || Math.min(sx0, sx1) - h > x1 || Math.max(sy0, sy1) + h < y0 || Math.min(sy0, sy1) - h > y1) continue;
        if (segSeg2(ax, ay, bx, by, sx0, sy0, sx1, sy1) <= lim) { hit = true; break; }
      }
      if (hit) {
        rec.tmp = true; st.hits.push(rec);
        const b = [rec.x0 - h, rec.y0 - h, rec.x1 + h, rec.y1 + h];
        const e = this.eraseBox;
        this.eraseBox = e ? [Math.min(e[0], b[0]), Math.min(e[1], b[1]), Math.max(e[2], b[2]), Math.max(e[3], b[3])] : b;
      }
    }
  }
  _eraseFrame() {
    const t0 = performance.now();
    if (this.eraseBox) { const b = this.eraseBox; this.eraseBox = null; this._redrawBox(b); this.lastEraseBox = b; }
    this.lastEraseFrameMs = performance.now() - t0;
    // the eraser's own circle on the live layer
    const lx = this.lx, c = this.circle; if (!lx || !c) return;
    const rr = K.ERASER_PX, v = this.view, r = this.ratio;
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
    const lx = this.lx; if (lx) { lx.setTransform(1, 0, 0, 1, 0, 0); lx.clearRect(0, 0, lx.canvas.width, lx.canvas.height); }
    this.circle = null; this.circlePrev = null;
    if (this.eraseBox) { const b = this.eraseBox; this.eraseBox = null; this._redrawBox(b); }
    if (!hits.length) return;
    const ms = hits.map(r => this._mark(r.hlc, true));
    for (const r of hits) r.tmp = false;
    this._giveMarks(ms);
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
        lx.setTransform(1, 0, 0, 1, 0, 0); lx.clearRect(0, 0, lx.canvas.width, lx.canvas.height);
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
    const v = this.view, r = this.ratio;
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
