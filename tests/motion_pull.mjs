// Pull check (person, 2026-12-22: "If muscles pull other muscles then show it"): the muscles that hold on to one
// another (motions.json "joins", js/muscle_motion.js) move together. For every Play whose muscle is in a join, where it
// is furthest from rest (at its end; at its start for the lid's lifter, which opens the closed eye):
//   - the join moves at least 1 mm (a pull nobody sees is a fault in the data), unless nothing it pulls has a model yet;
//   - parts that touch at rest (points within 2 mm of one another, where both go whole with the join) still touch: no
//     point ends more than 3 mm further from the other's surface. They may slide along one another;
//   - every part pulled along stays on its own bones: in the half of it towards its fixed end, a point lying on a bone
//     (within 1 mm at rest) moves at most 5 mm (nearer the join it glides over the bone; a ring such as the lips has
//     no fixed end);
//   - back at rest every point is where it was.
// usage: NODE_PATH=$(npm root -g) node tests/motion_pull.mjs URL_WITH_?section=ID [muscle ids...]
// JOINS=file.json tries a list that is not in the app yet: { "joins": {...}, "motions": {...} } laid over every motions file.
// A section without joins passes with 0 muscles. Last line: "MOTION PULL: PASS|FAIL".
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import fs from 'node:fs';
import { noDraw, share, byEngine } from './motion_opts.mjs';
const url = new URL(process.argv[2]), only = process.argv.slice(3), tryOut = process.env.JOINS ? JSON.parse(fs.readFileSync(process.env.JOINS)) : null;
url.searchParams.set('level', process.env.LEVEL || 'full');   // (as tests/motion_clip.mjs: with fewer points a gap measures wider)
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 810 } });
await p.addInitScript(() => localStorage.setItem('install_hint', JSON.stringify({ ok: true })));
let errs = 0; p.on('pageerror', e => { errs++; console.log('ERR', e.message); });
if (tryOut) await p.route(/_muscles\/motions\.json/, async (r) => { const x = await r.fetch(), d = await x.json();
  d.joins = { ...d.joins, ...tryOut.joins }; for (const [k, m] of Object.entries(tryOut.motions || {})) if (d.motions[k]) d.motions[k] = { ...d.motions[k], ...m };
  await r.fulfill({ response: x, json: d }); });
await p.goto(byEngine(url.href)); await p.waitForFunction(() => window.skullApp?.viewer?.level && [...window.skullApp.viewer.parts.keys()].some(k => k.startsWith('muscle.')), null, { timeout: 240000 });
await p.waitForTimeout(1500); await noDraw(p);
// the engine as the page runs it, and the muscles whose Play pulls on a join
const have = await p.evaluate(async () => {
  const src = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('muscle_motion.js')); const C = (await import(src)).MuscleMotion;
  const files = await Promise.all([].concat(window.skullApp.section.motionsUrl || []).map(u => fetch(u).then(r => r.json()))), data = {};
  for (const f of files) for (const [k, v] of Object.entries(f)) if (v && typeof v === 'object' && !Array.isArray(v)) data[k] = { ...data[k], ...v };
  window.__pull = { C, data };
  const v = window.skullApp.viewer; return Object.keys(data.muscles || {}).filter(id => v.parts.has(id) && new C(v, data, id).chain?.some(j => j.lead.length)); });
const ids = share(only.length ? have.filter(id => only.includes(id)) : have);
let bad = 0;
for (const id of ids) {
  const r = await p.evaluate((id) => {
    const { C, data } = window.__pull, v = window.skullApp.viewer, m = new C(v, data, id), mm = (x) => +(x * 1000).toFixed(1);
    if (!m.ok) return null;
    const pts = (q) => { const a = q.mesh.geometry.getAttribute('position').array, e = q.mesh.matrix.elements, o = new Float32Array(a.length); for (let i = 0; i < a.length; i += 3) { o[i] = e[0]*a[i]+e[4]*a[i+1]+e[8]*a[i+2]+e[12]; o[i+1] = e[1]*a[i]+e[5]*a[i+1]+e[9]*a[i+2]+e[13]; o[i+2] = e[2]*a[i]+e[6]*a[i+1]+e[10]*a[i+2]+e[14]; } return o; };
    const all = [...v.parts].filter(([, q]) => q.mesh), rest = new Map(all.map(([k, q]) => [k, pts(q)]));
    m.set(m.far ?? 1);
    const full = new Map(all.map(([k, q]) => [k, pts(q)])), pulled = [...m.pulled], out = { id, pulled: pulled.length, joins: [], drift: 0, fail: [] };
    const d3 = (a, i, b, j) => Math.hypot(a[i] - b[j], a[i+1] - b[j+1], a[i+2] - b[j+2]);
    // the nearest of these points (all, or a list of them) to a point, up to r away: [its distance (r: none), its number]
    const grids = new Map(), grid = (b, list) => { const G = 0.004, h = new Map(), key = (x, y, z) => (x + 512) * 1048576 + (y + 512) * 1024 + z + 512, add = (n) => { const q = key(Math.floor(b[n] / G), Math.floor(b[n+1] / G), Math.floor(b[n+2] / G)); (h.get(q) || h.set(q, []).get(q)).push(n); };
      if (!list && grids.has(b)) return grids.get(b);
      if (list) for (const n of list) add(n); else for (let n = 0; n < b.length; n += 3) add(n);
      const find = (a, i, r) => { const [x, y, z] = [0, 1, 2].map(c => Math.floor(a[i+c] / G)); let bd = r, on = -1;
        for (let R = 0; R <= Math.ceil(bd / G); R++) for (let u = -R; u <= R; u++) for (let w = -R; w <= R; w++) for (let q = -R; q <= R; q += Math.abs(u) === R || Math.abs(w) === R ? 1 : Math.max(1, 2 * R)) for (const n of h.get(key(x + u, y + w, z + q)) || []) { const d = d3(a, i, b, n); if (d < bd) { bd = d; on = n; } }
        return [bd, on]; };
      if (!list) grids.set(b, find); return find; };
    for (const j of m.chain) { if (!j.lead.length) continue;
      if (!j.parts.some(([, o]) => o.reach !== 0)) { out.joins.push(j.id + ': nothing it pulls has a model'); continue; }
      const mid = j.at[j.at.length >> 1], X = mid.clone(), W = { w: 0, s: 0 };
      const near = j.parts.map(([k, o]) => { const a = rest.get(k), l = [], q = { at: j.at, ...m._hold(j, k, o, mid) }; if (o.reach !== 0) for (let i = 0; a && i < a.length; i += 3) if (m._pullAt(v.parts.get(k), q, X.fromArray(a, i), W).w > 0.95) l.push(i); return [k, l]; });
      let gap = 0, who = '', goes = 0;
      for (const [k, l] of near) for (const i of l) goes = Math.max(goes, d3(rest.get(k), i, full.get(k), i));
      for (const [ka, la] of near) for (const [kb, lb] of near) { if (ka === kb || !la.length || !lb.length) continue; const ra = rest.get(ka), fa = full.get(ka), fb = full.get(kb), at0 = grid(rest.get(kb), lb), at1 = grid(fb);
        for (const i of la) { const [bd, on] = at0(ra, i, 0.002); if (on < 0 || d3(fa, i, fb, on) - bd < Math.max(gap, 0.001)) continue;
          const g = at1(fa, i, 0.02)[0] - bd; if (g > gap) { gap = g; who = ka.replace('muscle.', '') + ' / ' + kb.replace('muscle.', ''); } } }
      if (j.lead.includes(id) || goes > 0.001) out.joins.push(`${j.id} goes ${mm(goes)}, gap ${mm(gap)}${gap > 0.001 ? ' ' + who : ''}`);
      if (gap > 0.003) out.fail.push(`${j.id}: ${who} come ${mm(gap)} mm apart`);
      if (j.lead.includes(id) && goes < 0.001) out.fail.push(`${j.id} moves only ${mm(goes)} mm`); }
    // the pulled parts' own points on bone
    const bones = all.filter(([, q]) => (!q.def.layer || q.def.layer === 'bone') && !/^(teeth|tooth)/.test(q.def.class || '')), H = 0.004, hash = new Map(), key = (x, y, z) => Math.floor(x / H) + ',' + Math.floor(y / H) + ',' + Math.floor(z / H);
    const boxes = pulled.map(k => v.parts.get(k).def.bbox);
    for (const [k] of bones) { const a = rest.get(k); for (let i = 0; i < a.length; i += 3) if (boxes.some(c => [0,1,2].every(n => a[i+n] > c.min[n] - 0.002 && a[i+n] < c.max[n] + 0.002))) { const q = key(a[i], a[i+1], a[i+2]); (hash.get(q) || hash.set(q, []).get(q)).push(k, i); } }
    for (const k of pulled) { const a = rest.get(k), c = full.get(k), holds = (m.plan.get(k).pull || []).filter(q => q.fixed); if (!holds.length) continue;
      const own = (i) => holds.every(q => Math.hypot(a[i] - q.fixed.x, a[i+1] - q.fixed.y, a[i+2] - q.fixed.z) < Math.hypot(a[i] - q.mid.x, a[i+1] - q.mid.y, a[i+2] - q.mid.z));
      let worst = 0, n = 0; for (let i = 0; i < a.length; i += 3) { if (!own(i)) continue; let bd = 0.001, on = null; for (let x = -1; x <= 1; x++) for (let y = -1; y <= 1; y++) for (let z = -1; z <= 1; z++) { const l = hash.get(key(a[i] + x * H, a[i+1] + y * H, a[i+2] + z * H)); if (l) for (let q = 0; q < l.length; q += 2) { const d = d3(a, i, rest.get(l[q]), l[q+1]); if (d < bd) { bd = d; on = [l[q], l[q+1]]; } } }
        if (on) { n++; const B = full.get(on[0]), A = rest.get(on[0]), o = on[1]; worst = Math.max(worst, Math.hypot(c[i] - a[i] - B[o] + A[o], c[i+1] - a[i+1] - B[o+1] + A[o+1], c[i+2] - a[i+2] - B[o+2] + A[o+2])); } }
      out.drift = Math.max(out.drift, mm(worst)); if (worst > 0.005) out.fail.push(`${k.replace('muscle.', '')} slides ${mm(worst)} mm on its bone (${n} points on bone)`); }
    m.stop();
    for (const [k, q] of all) { const a = pts(q), c = rest.get(k); for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - c[i]) > 1e-6) { out.fail.push(k + ' not back at rest'); break; } }
    return out; }, id);
  if (!r) continue;
  if (r.fail.length) bad++;
  console.log((r.fail.length ? 'FAIL ' : '') + JSON.stringify(r));
}
await b.close();
console.log(bad || errs ? `MOTION PULL: FAIL (${bad} of ${ids.length})` : `MOTION PULL: PASS (${ids.length} muscles)`);
process.exit(bad || errs ? 1 : 0);
