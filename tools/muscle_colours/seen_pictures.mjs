// Pictures of the whole body from 12 sides at 3 heights, every muscle flat in a colour of its own (seen.py counts the borders).
// usage: python3 -m http.server 8123 &  NODE_PATH=$(npm root -g) node tools/muscle_colours/seen_pictures.mjs DIR/ids
import { createRequire } from 'node:module'; import fs from 'node:fs'; const { chromium } = createRequire(import.meta.url)('playwright');
const [ , , out ] = process.argv;
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1100, height: 1500 } });
await p.goto('http://localhost:8123/?section=mix-skull-vertebral_column-thorax-upper_limb-pelvis-lower_limb--bone-muscle&lang=en&level=medium&outline=0');
await p.waitForFunction(() => { const v = window.skullApp?.viewer; return v && v.parts.size > 200 && [...v.parts.values()].every(q => q.mesh || q.missing); }, null, { timeout: 90000, polling: 500 });
await p.waitForTimeout(1500);

const map = await p.evaluate(() => { const v = window.skullApp.viewer, m = {}; let n = 0; const h = (x) => (x * 36).toString(16).padStart(2, '0');
  for (const [k, q] of v.parts) { const u = q.mat.uniforms; let c = '#000000';
    if (q.def.material === 'muscle') { n++; c = '#' + h(n % 7) + h(Math.floor(n / 7) % 7) + h(Math.floor(n / 49) % 7); m[c] = k; }
    for (const t of ['uBase', 'uMid', 'uShade', 'uCavity', 'uLine']) u[t].value.set(c); u.uSmooth.value = 0; u.uTendonK.value = 0; u.uGlint.value = 0; }
  v.scene.background = null; return m; });
fs.writeFileSync(out + '/idmap.json', JSON.stringify(map));
for (let i = 0; i < 12; i++) for (const [part, y, r] of [['a', 1.42, 1.9], ['b', 0.95, 1.9], ['c', 0.42, 1.9]]) {
  const d = await p.evaluate(([th, y, r]) => { const v = window.skullApp.viewer; v.controls.target.set(0, y, 0); v.camera.position.set(r * Math.sin(th), y, r * Math.cos(th)); v.camera.lookAt(0, y, 0); v.camera.updateMatrixWorld(true); v.renderer.setPixelRatio(1);
    v.renderer.render(v.scene, v.camera); return v.renderer.domElement.toDataURL('image/png'); }, [i * Math.PI / 6, y, r]);
  fs.writeFileSync(out + '/id_' + part + i + '.png', Buffer.from(d.split(',')[1], 'base64')); }
await b.close();
