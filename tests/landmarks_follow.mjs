// Release check (person 2026-12-19: "all landmarks should move with the animation"): for every muscle with a Play row
// and landmarks, at the full action its painted landmark areas, their names' spots and its pins sit on the bent
// muscle where they sat at rest (each within 2 mm of where its nearest resting point went), not left in the air.
// usage: NODE_PATH=$(npm root -g) node tests/landmarks_follow.mjs "URL?section=ID" [muscle ids]  -> "LANDMARKS FOLLOW: PASS|FAIL"
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
const [url, ...only] = process.argv.slice(2);
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 810 } });
const errs = []; p.on('pageerror', (e) => errs.push(e.message));
await p.goto(url); await p.waitForFunction(() => [...(window.skullApp?.viewer?.parts?.keys() || [])].some(k => k.startsWith('muscle.')), null, { timeout: 240000 });
await p.waitForTimeout(1500);
await p.evaluate(async () => { const src = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('muscle_motion.js'));
  const M = await import(src); const C = Object.values(M).find(f => f?.prototype?.relevel); const o = C.prototype.set; C.prototype.set = function () { window.__mm = this; return o.apply(this, arguments); }; });
const ids = only.length ? only : await p.evaluate(() => { const L = window.skullApp.landmarks; return [...window.skullApp.viewer.parts.keys()].filter(k => k.startsWith('muscle.') && (L?.pins?.byPart?.has(k) || L?.regions?.byPart?.has(k))); });
let bad = 0, n = 0;
for (const id of ids) {
  const r = await p.evaluate(async (id) => {
    const app = window.skullApp, v = app.viewer, L = app.landmarks; app.pickFromList(id); await new Promise(r => setTimeout(r, 1500));
    // (2026-12-22: the paint is bent only while it can be seen, on the card's landmarks)
    document.getElementById('card-tab-landmarks')?.click(); await new Promise(r => setTimeout(r, 500));
    for (let w = 0; w < 50 && !(L?.pins?.byPart?.size || L?.regions?.byPart?.size); w++) await new Promise(r => setTimeout(r, 100));
    const rng = document.getElementById('motion-range'); if (!rng) return { id, norow: true };
    const part = v.parts.get(id), g = part.mesh.geometry, rest = g.getAttribute('position').array.slice();
    const T = part.mesh.matrixWorld.constructor, V = v.camera.position.constructor;
    const nearest = (x, y, z) => { let bd = Infinity, bi = 0; for (let i = 0; i < rest.length; i += 3) { const d = (rest[i] - x) ** 2 + (rest[i + 1] - y) ** 2 + (rest[i + 2] - z) ** 2; if (d < bd) { bd = d; bi = i; } } return bi; };
    // at rest: each point's nearest mesh point and offset
    const pts = [];
    for (const pin of L?.pins?.byPart?.get(id) || []) { const w = L.pins.worldPoint(pin.record.id); const l = w.clone().applyMatrix4(part.mesh.matrixWorld.clone().invert()); pts.push({ kind: 'pin', id: pin.record.id, vi: nearest(l.x, l.y, l.z), l }); }
    for (const rec of L?.regions?.byPart?.get(id) || []) { const w = L.regions.worldAnchor(rec.id); if (!w) continue; const l = w.clone().applyMatrix4(part.mesh.matrixWorld.clone().invert()); pts.push({ kind: 'name', id: rec.id, vi: nearest(l.x, l.y, l.z), l }); }
    const paint = part.mesh.children.find(c => c.userData?.landmarkRegions === id);
    const P0 = paint?.geometry.getAttribute('position').array.slice();
    rng.value = '1'; rng.dispatchEvent(new Event('input')); await new Promise(r => setTimeout(r, 400));
    for (let w = 0; w < 300 && (window.__mm?._job || window.__mm?._late); w++) await new Promise(r => setTimeout(r, 50));
    v.renderNow?.(); await new Promise(r => setTimeout(r, 100));
    const now = part.mesh.geometry.getAttribute('position').array, M = part.mesh.matrixWorld;
    let worst = 0, what = '', moved = 0;
    for (const q of pts) {
      const want = new V(now[q.vi] + q.l.x - rest[q.vi], now[q.vi + 1] + q.l.y - rest[q.vi + 1], now[q.vi + 2] + q.l.z - rest[q.vi + 2]).applyMatrix4(M);
      const got = q.kind === 'pin' ? L.pins.worldPoint(q.id) : L.regions.worldAnchor(q.id);
      const d = got.distanceTo(want); if (d > worst) { worst = d; what = q.kind + ' ' + q.id; }
      moved = Math.max(moved, Math.hypot(now[q.vi] - rest[q.vi], now[q.vi + 1] - rest[q.vi + 1], now[q.vi + 2] - rest[q.vi + 2]));
    }
    let paintWorst = 0;
    if (paint && P0) { const P = paint.geometry.getAttribute('position').array; const src = paint.userData.src;
      if (src) for (let i = 0; i < src.length; i++) { const vi = src[i] * 3; for (let k = 0; k < 3; k++) paintWorst = Math.max(paintWorst, Math.abs(P[i * 3 + k] - (now[vi + k] + P0[i * 3 + k] - rest[vi + k]))); }
      else if (moved > 0.002) paintWorst = 1; }
    rng.value = '0'; rng.dispatchEvent(new Event('input')); await new Promise(r => setTimeout(r, 200));
    return { id, points: pts.length, paint: !!paint, moved_mm: +(moved * 1000).toFixed(1), worst_mm: +(worst * 1000).toFixed(1), what, paint_mm: +(paintWorst * 1000).toFixed(1) };
  }, id);
  console.log(JSON.stringify(r)); if (r.norow) continue; n++;
  if (r.worst_mm > 2 || r.paint_mm > 2) bad++;
}
await b.close();
if (errs.length) console.log('page errors:', errs.slice(0, 3));
console.log(`LANDMARKS FOLLOW: ${bad || errs.length ? 'FAIL' : 'PASS'} (${bad} of ${n})`);
process.exit(bad || errs.length ? 1 : 0);
