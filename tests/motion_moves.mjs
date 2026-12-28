// Motion check (2026-12-23): every Play of a view moves the bones that its movements name, and nothing is lost on the way.
// usage: node tests/motion_moves.mjs "URL?section=ID" [muscle or group ids...]   (NODE_PATH = where playwright is; PART=1/3 a share)
// For each muscle's and each group's Play:
//   - every movement that its data names is known, names bones, and those of them that are in the view have moved between the
//     Play's start and its end (in views with the arm the rhomboids' Play moved nothing: the back's file and the arm's both
//     tell of the shoulder's joints, and the one that tells less was taken)
//   - at the start, half way and at the end every point of every muscle that goes along is a number (a worked-out shape
//     without a step before the Play's start made ten muscles vanish there)
//   - where the Play has worked-out shapes (motions.json "drape"), they have come in
// The other motion checks look at how the muscles sit on bones that move; this one asks if anything moves at all. Run it on
// views that join several regions too: what one region's file says can be lost there.
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { noDraw, share } from './motion_opts.mjs';
const [url, ...only] = process.argv.slice(2);
const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 810, height: 1080 } }), errs = [];
p.on('pageerror', (e) => errs.push(e.message));
await p.goto(url); await p.waitForFunction(() => [...(window.skullApp?.viewer?.parts?.keys() || [])].some(k => k.startsWith('muscle.')) && window.skullApp.viewer.level, null, { timeout: 240000 });
await p.waitForTimeout(2500); await noDraw(p);
await p.evaluate(async () => { const src = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('muscle_motion.js')), C = (await import(src)).MuscleMotion, o = C.prototype.set; C.prototype.set = function () { window.__mm = this; return o.apply(this, arguments); }; });
const look = async (id) => {
  const app = window.skullApp, v = app.viewer, wait = (ms) => new Promise(r => setTimeout(r, ms)), bad = [];
  window.__mm = null; v.select(null); await wait(30);
  if (v.parts.has(id)) app.pickFromList(id); else app.openGroupCard(id);
  let rng = null; for (let w = 0; w < 40 && !rng; w++) { await wait(50); rng = document.getElementById('motion-range'); }
  if (!rng) return { id, norow: true };
  if (v.apart?.on) { v.setApart(false, 0); await wait(100); }
  const go = async (t) => { rng.value = String(t); rng.dispatchEvent(new Event('input')); await wait(60); for (let w = 0; w < 200 && (window.__mm?._job || window.__mm?._late); w++) await wait(50); };
  await go(0);
  const mm = window.__mm; if (!mm || mm.id !== id) return { id, bad: ['the Play that ran is not its own: ' + mm?.id] };
  const d = mm.data, group = d.plays?.[id], shapes = d.drape?.[group ? group.like : id];
  if (shapes) { for (let w = 0; w < 200 && !mm.drape; w++) await wait(50); if (!mm.drape) bad.push('no worked-out shapes: ' + shapes); await go(0); }
  for (const k of group ? group.motions : d.muscles?.[id] || []) if (!d.motions[k]) bad.push('unknown movement ' + k); else if (d.motions[k].kind !== 'contract' && !d.joints?.[d.motions[k].joint]) bad.push(k + ': unknown joint ' + d.motions[k].joint);
  const bones = new Set(mm.motions.flatMap((m) => mm.moving(m)).filter((k) => mm.parts.get(k)?.mesh)), at = new Map(), lost = new Set();
  const place = () => new Map([...bones].map((k) => [k, mm.parts.get(k).mesh.matrix.elements.slice()]));
  const numbers = (t) => { for (const k of mm.plan.keys()) { const a = mm.parts.get(k)?.mesh?.geometry.getAttribute('position')?.array; if (a && !lost.has(k)) for (let i = 0; i < a.length; i++) if (!Number.isFinite(a[i])) { lost.add(k); bad.push(k + ' is lost at ' + t); break; } } };
  numbers(0); at.set(0, place()); await go(0.5); numbers(0.5); await go(1); numbers(1); at.set(1, place());
  // how far the farthest corner of a bone's box went
  const went = (k) => { const q = mm.parts.get(k).def.bbox, [A, B] = [at.get(0).get(k), at.get(1).get(k)], to = (e, x, y, z) => [0, 1, 2].map((r) => e[r] * x + e[4 + r] * y + e[8 + r] * z + e[12 + r]); let far = 0;
    for (let c = 0; c < 8; c++) { const x = [0, 1, 2].map((r) => q[(c >> r) & 1 ? 'max' : 'min'][r]), a = to(A, ...x), e = to(B, ...x); far = Math.max(far, Math.hypot(a[0] - e[0], a[1] - e[1], a[2] - e[2])); } return far * 1000; };
  let moved = 0;
  for (const m of mm.motions) {
    // (the ear bones, "close" in the manifest, are a few millimetres long and go by tenths of one: 2026-12-28)
    const l = mm.moving(m), here = l.filter((k) => bones.has(k)), far = Math.max(0, ...here.map(went)), least = here.every((k) => mm.parts.get(k).def.close) ? 0.03 : 0.3; moved = Math.max(moved, far);
    // (two movements of one joint may cancel out: the dorsal interossei pull the second toe to both sides)
    const both = mm.motions.some((o) => o !== m && o.joint === m.joint);
    if (!l.length) bad.push(m.id + ' names no bones'); else if (here.length && !both && !(far > least)) bad.push(m.id + ' moves none of its ' + here.length + ' bones');
  }
  await go(0);
  return { id, bad, moved, movements: mm.motions.length + mm.contracts.length };
};
const all = only.length ? only : await p.evaluate(async () => { const v = window.skullApp.viewer, m = [...v.parts.keys()].filter(k => k.startsWith('muscle.')); // (the groups' Plays stand in the data that any Play has with it)
  for (const id of m) { window.skullApp.pickFromList(id); await new Promise(r => setTimeout(r, 700)); const g = document.getElementById('motion-range'); if (!g) continue; g.value = '0'; g.dispatchEvent(new Event('input')); await new Promise(r => setTimeout(r, 100)); if (window.__mm) return [...m, ...Object.entries(window.__mm.data.plays || {}).filter(([, q]) => q.acting.some(k => v.parts.has(k))).map(([k]) => k)]; }
  return m; });
let n = 0, fail = 0, still = [];
for (const id of share(all)) {
  const r = await p.evaluate(look, id);
  if (r.norow) { if (only.length) { fail++; console.log(id + ': no Play'); } continue; } n++;
  if (r.bad.length) { fail++; console.log(id + ': ' + r.bad.slice(0, 12).join('; ')); }
  else if (r.moved < 0.3) still.push(id.replace('muscle.', ''));
}
await b.close();
if (still.length) console.log('no bone of theirs is in the view (they only shorten): ' + still.join(', '));
if (errs.length) console.log('page errors:', errs.slice(0, 3));
console.log(`MOTION MOVES: ${fail || errs.length || !n ? 'FAIL' : 'PASS'} (${n} Plays, ${fail} fail)`);
process.exit(fail || errs.length || !n ? 1 : 0);
