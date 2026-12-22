// Release check (person 2026-12-19: "theres a bunch of different skull variations ... the skull has completely different
// color for each of its part" when several regions are picked): the skull looks the same in every view that has it.
// For the skull alone and each view of the skull with other regions (every pair, and the whole body with every layer):
// one mesh per skull part, the same "colour by bone" colours (teeth included), the same suture shading and the same
// smooth light (js/viewer.js, uSmooth).
// usage: NODE_PATH=$(npm root -g) node tests/skull_look.mjs http://localhost:8000/   -> "SKULL LOOK: PASS|FAIL"
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
const base = process.argv[2] || 'http://localhost:8000/';
const others = ['vertebral_column', 'pelvis', 'thorax', 'upper_limb', 'lower_limb'];
const views = [...others.map((o) => 'mix-skull-' + o + '--bone'), 'mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve'];
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 700, height: 600 } });
const errs = []; p.on('pageerror', (e) => errs.push(e.message));
const look = async (sec) => {
  await p.goto(base + '?section=' + sec);
  await p.waitForFunction(() => window.skullApp?.viewer?.parts?.get('frontal_bone')?.mesh, null, { timeout: 240000 });
  await p.waitForTimeout(1500);
  return p.evaluate(() => { const v = window.skullApp.viewer, o = {}, count = {};
    v.scene.traverse((m) => { if (m.isMesh && m.visible) for (const [k, q] of v.parts) if (q.mesh === m) count[k] = (count[k] || 0) + 1; });
    for (const [k, q] of v.parts) if (q.def.region === 'skull' || /^(tooth|teeth)/.test(q.def.class || '') || q.def.fdi) {
      const u = q.mat?.uniforms || {};
      o[k] = { color: q.def.color, sutOff: u.uSutOffK?.value ?? null, soft: u.uSoftK?.value ?? null, light: ['uSmooth', 'uSmoothWarm', 'uSmoothN', 'uSutN'].map((n) => u[n]?.value ?? null).join(' '), meshes: count[k] || 0 }; }
    return { parts: o, sutK: v.section.sutK }; });
};
const ref = await look('skull'); let bad = 0;
for (const sec of views) {
  const got = await look(sec), diff = [];
  if (got.sutK !== ref.sutK) diff.push('suture shading ' + got.sutK + ' (skull alone ' + ref.sutK + ')');
  for (const [k, r] of Object.entries(ref.parts)) { const g = got.parts[k]; if (!g) { diff.push(k + ' missing'); continue; }
    for (const f of ['color', 'sutOff', 'soft', 'light']) if (g[f] !== r[f]) diff.push(k + ' ' + f + ' ' + g[f] + ' (skull alone ' + r[f] + ')');
    if (g.meshes > 1) diff.push(k + ' drawn ' + g.meshes + ' times'); }
  console.log(sec, diff.length ? 'FAIL ' + diff.length + ': ' + diff.slice(0, 5).join('; ') : 'ok');
  if (diff.length) bad++;
}
if (errs.length) console.log('page errors:', errs.slice(0, 3));
await b.close();
console.log('SKULL LOOK: ' + (bad || errs.length ? 'FAIL' : 'PASS'));
process.exit(bad || errs.length ? 1 : 0);
