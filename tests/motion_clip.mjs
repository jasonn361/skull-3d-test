// Muscle clip check (2026-12-18): in each muscle's Play, every muscle that moved, against every other muscle shown:
// points that end more than 3 mm inside another muscle that were not inside one at rest (both ways: a moved muscle
// into a still one, a still one left inside a moved one). Looked at in the full action (t = 1), and at the start too
// when the Play starts away from rest (the arm overhead). It also lists the muscles that moved although the Play
// neither acts on, stretches, pulls nor carries them (no moving bone under them).
// usage: NODE_PATH=$(npm root -g) node tests/motion_clip.mjs URL_WITH_?section=ID [muscle ids...]
// FAIL when a Play moves an unrelated muscle by more than 2 mm (person 2026-12-18: the pelvic floor swung round with
// the biceps), when a muscle ends with more than MAX_SHARE percent of its surface inside others (default 20: a gross
// clip; deep turns at the shoulder and the spine still leave pockets), or when the page throws.
// Last lines: the view's sum in square centimetres, to hold against the live site's (it must not grow), and
// "MOTION CLIP: PASS|FAIL".
// AT=0.94: looked at at this place on the way instead of at the end; POSES=1: as the graphics chip puts it together (motion_opts.mjs)
// (2026-12-22: everything at the finest level of detail, LEVEL=low|medium for another. At whatever level had arrived
// the same overlap counted 5 points or 83)
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { noDraw, share, byEngine, at, POSES, posesIn } from './motion_opts.mjs';
const url = new URL(byEngine(process.argv[2])), only = process.argv.slice(3), MAX_SHARE = +(process.env.MAX_SHARE || 20);
url.searchParams.set('level', process.env.LEVEL || 'full');
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 810 } });
await p.addInitScript(() => localStorage.setItem('install_hint', JSON.stringify({ ok: true })));
let errs = 0; p.on('pageerror', e => { errs++; console.log('ERR', e.message); });
await p.goto(url.href); await p.waitForFunction(() => window.skullApp?.viewer?.level && [...window.skullApp.viewer.parts.keys()].some(k => k.startsWith('muscle.')), null, { timeout: 240000 });
await p.waitForTimeout(1500); await noDraw(p); await posesIn(p);
const ids = share(only.length ? only : await p.evaluate(() => [...window.skullApp.viewer.parts.keys()].filter(k => k.startsWith('muscle.'))));
await p.evaluate((AT) => {
  const S = 3, H = 0.006, v = window.skullApp.viewer, key = (x, y, z) => (x + 2048) * 16777216 + (y + 2048) * 4096 + z + 2048;
  const mus = [...v.parts].filter(([, q]) => q.def.layer === 'muscle' && q.mesh);
  // every S-th point of a muscle as drawn, with the surface's own direction there (worked out from the surface, not the
  // stored one a bent muscle carries along)
  const world = (q) => {
    const g = q.mesh.geometry, P = g.getAttribute('position').array, ix = g.index.array, e = q.mesh.matrix.elements, F = new Float32Array(P.length), m = Math.ceil(P.length / 3 / S), pt = new Float32Array(m * 3), nr = new Float32Array(m * 3);
    for (let i = 0; i < ix.length; i += 3) { const a = ix[i] * 3, c = ix[i + 1] * 3, d = ix[i + 2] * 3, ux = P[c] - P[a], uy = P[c + 1] - P[a + 1], uz = P[c + 2] - P[a + 2], wx = P[d] - P[a], wy = P[d + 1] - P[a + 1], wz = P[d + 2] - P[a + 2];
      const x = uy * wz - uz * wy, y = uz * wx - ux * wz, z = ux * wy - uy * wx; for (const o of [a, c, d]) { F[o] += x; F[o + 1] += y; F[o + 2] += z; } }
    for (let i = 0, o = 0; o < pt.length; i += 3 * S, o += 3) { const x = P[i], y = P[i + 1], z = P[i + 2], l = Math.hypot(F[i], F[i + 1], F[i + 2]) || 1, a = F[i] / l, c = F[i + 1] / l, d = F[i + 2] / l;
      for (let k = 0; k < 3; k++) { pt[o + k] = e[k] * x + e[4 + k] * y + e[8 + k] * z + e[12 + k]; nr[o + k] = e[k] * a + e[4 + k] * c + e[8 + k] * d; } }
    return { p: pt, n: nr };
  };
  const area = (q) => { const g = q.mesh.geometry, P = g.getAttribute('position').array, ix = g.index.array; let s = 0; for (let i = 0; i < ix.length; i += 3) { const a = ix[i] * 3, c = ix[i + 1] * 3, d = ix[i + 2] * 3, ux = P[c] - P[a], uy = P[c + 1] - P[a + 1], uz = P[c + 2] - P[a + 2], wx = P[d] - P[a], wy = P[d + 1] - P[a + 1], wz = P[d + 2] - P[a + 2]; s += Math.hypot(uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx) / 2; } return s * 1e4; };
  // how deep each point of the muscles in which lies inside another muscle (by the nearest point of another, up to 12 mm)
  const depths = (W, which) => {
    const hash = new Map(), res = new Map();
    W.forEach((w, mi) => { for (let i = 0; i < w.p.length; i += 3) { const k = key(Math.floor(w.p[i] / H), Math.floor(w.p[i + 1] / H), Math.floor(w.p[i + 2] / H)); const l = hash.get(k); if (l) l.push(mi, i); else hash.set(k, [mi, i]); } });
    for (const mi of which) { const w = W[mi], out = new Float32Array(w.p.length / 3);
      for (let i = 0; i < w.p.length; i += 3) { const x = w.p[i], y = w.p[i + 1], z = w.p[i + 2], cx = Math.floor(x / H), cy = Math.floor(y / H), cz = Math.floor(z / H); let bd = 0.012 * 0.012, bm = -1, bi = 0;
        for (let a = -2; a <= 2; a++) for (let c = -2; c <= 2; c++) for (let d = -2; d <= 2; d++) { const l = hash.get(key(cx + a, cy + c, cz + d)); if (l) for (let j = 0; j < l.length; j += 2) { if (l[j] === mi) continue; const o = W[l[j]].p, q = l[j + 1], dx = o[q] - x, dy = o[q + 1] - y, dz = o[q + 2] - z, dd = dx * dx + dy * dy + dz * dz; if (dd < bd) { bd = dd; bm = l[j]; bi = q; } } }
        if (bm >= 0) { const o = W[bm]; out[i / 3] = -((x - o.p[bi]) * o.n[bi] + (y - o.p[bi + 1]) * o.n[bi + 1] + (z - o.p[bi + 2]) * o.n[bi + 2]); } }
      res.set(mi, out); }
    return res;
  };
  const box = (w) => { const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9]; for (let i = 0; i < w.p.length; i += 3) for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], w.p[i + k]); mx[k] = Math.max(mx[k], w.p[i + k]); } return [mn, mx]; };
  const wait = (ms) => new Promise(r => setTimeout(r, ms)), app = window.skullApp;
  let R0 = null, D0 = null, cm2 = null;
  window.__clip = async (id) => {
    app.pickFromList(id); await wait(700);
    const rng = document.getElementById('motion-range'); if (!rng) return { id, norow: true };
    if (v.apartPending) v.cancelApartSoon(); if (v.apart?.on) v.setApart(false, 0); await wait(100);
    // (the resting state once: the pick has ended the Play before)
    if (!R0) { R0 = mus.map(([, q]) => world(q)); D0 = depths(R0, mus.map((_, i) => i)); cm2 = mus.map(([, q], i) => area(q) / (R0[i].p.length / 3)); }
    const look = (t) => {
      const mm = window.__mm, R1 = mus.map(([, q]) => world(q)), moved = [];
      R1.forEach((w, mi) => { let m = 0; for (let i = 0; i < w.p.length; i += 3) m = Math.max(m, Math.hypot(w.p[i] - R0[mi].p[i], w.p[i + 1] - R0[mi].p[i + 1], w.p[i + 2] - R0[mi].p[i + 2])); if (m > 0.002) moved.push([mi, m]); });
      const bbs = R1.map(box), near = new Set(); for (const [mi] of moved) R1.forEach((w, oi) => { const [a, b] = bbs[mi], [c, d] = bbs[oi]; if ([0, 1, 2].every(k => a[k] < d[k] + 0.01 && c[k] < b[k] + 0.01)) near.add(oi); });
      const D1 = depths(R1, near), per = []; let all = 0, deep = 0;
      for (const mi of near) { const a = D0.get(mi), c = D1.get(mi); let n = 0, x = 0; for (let i = 0; i < c.length; i++) if (c[i] > 0.003 && !(a[i] > 0.003)) { n++; x = Math.max(x, c[i]); }
        if (n) { per.push([mus[mi][0].replace('muscle.', ''), Math.round(100 * n / c.length), +(x * 1000).toFixed(1)]); all += n * cm2[mi]; deep = Math.max(deep, x); } }
      per.sort((x, y) => y[1] - x[1]);
      // unrelated: moved, not acting, affected or pulled along (the mouth's corner goes along with the jaw), and resting on
      // no moving bone (carried muscles ride one)
      // (POSES=1: the chip's frame has a plan without the reasons; those stand in the poses')
      const aff = new Set([...mm.affected, ...(mm.ids || [])]), bones = new Set(mm.motions.flatMap(m => mm.moving(m))), plan = mm.light ? mm.poses.plans.at(-1) : mm.plan;
      const unrelated = moved.filter(([mi]) => { const k = mus[mi][0]; return !aff.has(k) && k !== id && !plan.get(k)?.pull && ![...mm._touching(k, v.parts.get(k))].some(b => bones.has(b)); }).map(([mi, m]) => [mus[mi][0].replace('muscle.', ''), +(m * 1000).toFixed(0)]);
      return { t, moved: moved.length, clip_cm2: +all.toFixed(1), clip_mm: +(deep * 1000).toFixed(1), share: per[0]?.[1] || 0, top: per.slice(0, 4), unrelated: unrelated.slice(0, 8), n_unrelated: unrelated.length };
    };
    const at = async (t) => { rng.value = String(t); rng.dispatchEvent(new Event('input')); await wait(150); chip = Math.max(chip, await window.__fromPoses()); }, list = []; let chip = 0;
    await at(0); if (window.__mm.motions.some(m => m.from)) list.push(look(0));
    await at(AT); list.push(look(AT));
    return { id, chip, cm2: Math.max(...list.map(x => x.clip_cm2)), ...list.sort((x, y) => (y.n_unrelated > 0) - (x.n_unrelated > 0) || y.share - x.share)[0] };
  };
}, at);
let hooked = false, fails = 0; const rows = [];
for (const id of ids) {
  // (the running motion, to ask it who it acts on: its set() is listened to)
  if (!hooked) hooked = await p.evaluate(async (id) => { window.skullApp.pickFromList(id); await new Promise(r => setTimeout(r, 1500)); const src = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('muscle_motion.js')); if (!src) return false;
    const C = (await import(src)).MuscleMotion, o = C.prototype.set; C.prototype.set = function () { window.__mm = this; return o.apply(this, arguments); }; return true; }, id);
  const r = await p.evaluate((id) => window.__clip(id), id);
  if (!POSES) delete r.chip;
  const bad = !r.norow && (r.share > MAX_SHARE || r.n_unrelated > 0);
  if (bad) fails++; rows.push(r); console.log((bad ? 'FAIL ' : '') + JSON.stringify(r));
}
if (errs) fails += errs; const n = rows.filter(r => !r.norow).length;
console.log(`sum of ${n} motions: ${rows.reduce((s, r) => s + (r.cm2 || 0), 0).toFixed(0)} cm2 of muscle surface inside other muscles`);
console.log(`MOTION CLIP: ${fails ? `FAIL (${fails} of ${n} motions)` : `PASS (${n} motions)`}`);
await b.close(); process.exit(fails ? 1 : 0);
