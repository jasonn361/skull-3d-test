// Muscle clip check (2026-12-18): at each muscle's full action (t = 1), every muscle that moved, against every
// other muscle shown: points that end more than 3 mm inside another muscle that were not inside it at rest
// (both ways: a moved muscle into a still one, a still one left inside a moved one). Also lists the muscles that
// moved although the motion neither acts on, stretches, nor carries them (no moving bone under them).
// usage: NODE_PATH=$(npm root -g) node tests/motion_clip.mjs URL_WITH_?section=ID [muscle ids...]
// FAIL when a motion moves an unrelated muscle by more than 2 mm (person 2026-12-18: the pelvic floor swung round
// with the biceps), or the page throws. The clipping is reported per motion (clip_pts, clip_mm) and fails only past
// MAX_PTS points (default 40: a gross clip; js/muscle_motion.js _settle pushes the moved muscles out, but deep turns
// at the shoulder still leave some 10 mm pockets).
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { noDraw, share } from './motion_opts.mjs';
const url = process.argv[2], only = process.argv.slice(3), MAX_PTS = +(process.env.MAX_PTS || 40);
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 810 } });
if (process.env.NOCORR) await p.addInitScript(() => { window.__noCorr = 1; });
let errs = 0; p.on('pageerror', e => { errs++; console.log('ERR', e.message); });
await p.goto(url); await p.waitForFunction(() => [...(window.skullApp?.viewer?.parts?.keys() || [])].some(k => k.startsWith('muscle.')), null, { timeout: 240000 });
await p.waitForTimeout(1500); await noDraw(p);
const ids = share(only.length ? only : await p.evaluate(() => [...window.skullApp.viewer.parts.keys()].filter(k => k.startsWith('muscle.'))));
let hooked = false, fails = 0; const rows = [];
for (const id of ids) {
  if (!hooked) hooked = await p.evaluate(async () => { const src = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('muscle_motion.js')); if (!src) return false;
    const M = await import(src); const C = Object.values(M).find(f => f?.prototype?.relevel); const o = C.prototype.set; C.prototype.set = function () { window.__mm = this; return o.apply(this, arguments); }; if (window.__noCorr) C.prototype._settle = function () { this._corr = new Map(); }; return true; });
  const r = await p.evaluate(async (id) => {
    const app = window.skullApp, v = app.viewer; app.pickFromList(id); await new Promise(r => setTimeout(r, 1200));
    const rng = document.getElementById('motion-range'); if (!rng) return { id, norow: true };
    if (v.apart?.on) { v.setApart(false, 0); await new Promise(r => setTimeout(r, 100)); }
    rng.value = '0'; rng.dispatchEvent(new Event('input')); await new Promise(r => setTimeout(r, 200));
    const S = 3, H = 0.006, mus = [...v.parts].filter(([k, q]) => q.def.layer === 'muscle' && q.mesh && q.mesh.visible);
    // (normals worked out from the surface as drawn, not the stored ones a bent muscle carries along)
    const world = (q) => { const P = q.mesh.geometry.getAttribute('position'), e = q.mesh.matrix.elements, out = [], nr = [];
      const G = q.mesh.geometry.clone(); G.computeVertexNormals(); const N = G.getAttribute('normal'); G.dispose();
      for (let i = 0; i < P.count; i += S) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i); out.push(e[0]*x+e[4]*y+e[8]*z+e[12], e[1]*x+e[5]*y+e[9]*z+e[13], e[2]*x+e[6]*y+e[10]*z+e[14]);
        const a = N.getX(i), c = N.getY(i), d = N.getZ(i); nr.push(e[0]*a+e[4]*c+e[8]*d, e[1]*a+e[5]*c+e[9]*d, e[2]*a+e[6]*c+e[10]*d); } return { p: out, n: nr }; };
    const snap = () => mus.map(([k, q]) => world(q));
    const depths = (W, which) => { // per muscle in which: points deeper than 3 mm in another muscle (count, max)
      const hash = new Map(), key = (x, y, z) => Math.floor(x / H) + ',' + Math.floor(y / H) + ',' + Math.floor(z / H);
      W.forEach((w, mi) => { for (let i = 0; i < w.p.length; i += 3) { const kk = key(w.p[i], w.p[i+1], w.p[i+2]); (hash.get(kk) || hash.set(kk, []).get(kk)).push(mi, i); } });
      const res = new Map();
      for (const mi of which) { const w = W[mi]; const inside = new Uint8Array(w.p.length / 3); let maxd = 0;
        for (let i = 0; i < w.p.length; i += 3) { const x = w.p[i], y = w.p[i+1], z = w.p[i+2], cx = Math.floor(x / H), cy = Math.floor(y / H), cz = Math.floor(z / H); let bd = 0.012 * 0.012, bm = -1, bi = 0;
          for (let a = -2; a <= 2; a++) for (let c = -2; c <= 2; c++) for (let d = -2; d <= 2; d++) { const l = hash.get((cx+a)+','+(cy+c)+','+(cz+d)); if (!l) continue;
            for (let j = 0; j < l.length; j += 2) { if (l[j] === mi) continue; const o = W[l[j]].p, q = l[j+1], dx = o[q]-x, dy = o[q+1]-y, dz = o[q+2]-z, dd = dx*dx+dy*dy+dz*dz; if (dd < bd) { bd = dd; bm = l[j]; bi = q; } } }
          if (bm < 0) continue; const o = W[bm]; const s = -((x-o.p[bi])*o.n[bi] + (y-o.p[bi+1])*o.n[bi+1] + (z-o.p[bi+2])*o.n[bi+2]);
          if (s > 0.003) { inside[i / 3] = 1; maxd = Math.max(maxd, s); } }
        res.set(mi, { inside, maxd }); }
      return res; };
    const R0 = snap();
    rng.value = '1'; rng.dispatchEvent(new Event('input')); await new Promise(r => setTimeout(r, 400)); for (let w = 0; w < 300 && (window.__mm?._job || window.__mm?._late); w++) await new Promise(r => setTimeout(r, 50));   // (the push-out is worked out in slices: wait for it)
    const R1 = snap(), mm = window.__mm;
    const moved = []; R1.forEach((w, mi) => { let m = 0; for (let i = 0; i < w.p.length; i += 3) m = Math.max(m, Math.hypot(w.p[i]-R0[mi].p[i], w.p[i+1]-R0[mi].p[i+1], w.p[i+2]-R0[mi].p[i+2])); if (m > 0.002) moved.push([mi, m]); });
    // the muscles near a moved one (both ways)
    const bbOf = (w) => { const mn = [1e9,1e9,1e9], mx = [-1e9,-1e9,-1e9]; for (let i = 0; i < w.p.length; i += 3) for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], w.p[i+k]); mx[k] = Math.max(mx[k], w.p[i+k]); } return [mn, mx]; };
    const bbs = R1.map(bbOf), mset = new Set(moved.map(x => x[0]));
    const near = new Set(); for (const [mi] of moved) R1.forEach((w, oi) => { const [a, b] = bbs[mi], [c, d] = bbs[oi]; if ([0,1,2].every(k => a[k] < d[k] + 0.01 && c[k] < b[k] + 0.01)) near.add(oi); });
    const D0 = depths(R0, near), D1 = depths(R1, near);
    let pts = 0, worst = 0, who = ''; const per = [];
    for (const mi of near) { const a = D0.get(mi), c = D1.get(mi); let n = 0; for (let i = 0; i < c.inside.length; i++) if (c.inside[i] && !a.inside[i]) n++;
      if (n) per.push([mus[mi][0].replace('muscle.', ''), n, +(c.maxd * 1000).toFixed(1)]); pts = Math.max(pts, n); if (n && c.maxd > worst) { worst = c.maxd; who = mus[mi][0]; } }
    per.sort((x, y) => y[1] - x[1]);
    // unrelated: moved, not acting/affected, and resting on no moving bone (carried muscles ride a moving bone)
    const aff = mm ? new Set([...mm.affected, ...(mm.ids || [])]) : new Set(), movingBones = new Set();
    if (mm) for (const m of mm.motions || []) for (const b of (m.moving || mm.data.joints[m.joint]?.moving || [])) movingBones.add(b);
    const unrelated = [];
    for (const [mi, m] of moved) { const k = mus[mi][0]; if (aff.has(k) || k === id) continue; const part = v.parts.get(k); const touch = mm?._touching ? mm._touching(k, part) : new Set();
      if ([...touch].some(b => movingBones.has(b))) continue; unrelated.push([k.replace('muscle.', ''), +(m * 1000).toFixed(0)]); }
    rng.value = '0'; rng.dispatchEvent(new Event('input'));
    return { id, moved: moved.length, clip_pts: pts, clip_mm: +(worst * 1000).toFixed(1), worst: who, top: per.slice(0, 4), unrelated: unrelated.slice(0, 8), n_unrelated: unrelated.length };
  }, id);
  const bad = !r.norow && (r.clip_pts > MAX_PTS || r.n_unrelated > 0);
  if (bad) fails++; rows.push(r); console.log((bad ? 'FAIL ' : '') + JSON.stringify(r));
}
if (errs) fails += errs; console.log(fails ? `MOTION CLIP: FAIL (${fails} of ${rows.filter(r => !r.norow).length} motions)` : `MOTION CLIP: PASS (${rows.filter(r => !r.norow).length} motions)`);
await b.close(); process.exit(fails ? 1 : 0);
