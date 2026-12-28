// Motion check (2026-12-18): every animated muscle of a section, at its full action, must stay on its bones.
// usage: node tests/motion_attach.mjs URL_WITH_?section=ID [muscle ids...]   (NODE_PATH = where playwright is)
// attached points (within 2.5 mm of a bone at rest) may drift at most 5 mm from that bone point as it moves;
// points that end deeper than 12 mm inside a bone they were outside of fail too. A Play that starts away from rest (the
// arm raised, 2026-12-22) is measured at its start and half way as well. A muscle that draws on a soft place (the corner of the
// mouth, the eyebrow) slides over the bone with that end: only what the place does not take along counts, unless its data
// fastens it to a bone there (motions.json, joins, "on"). A bone that a muscle only lies beside (the ribs under the shoulder
// blade's own muscles; motions.json "beside" and "ends") does not count for it. Run it for every muscle layer
// before asking for a merge (the release list in tools/layer_check.py points here).
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { noDraw, share, byEngine } from './motion_opts.mjs';
const url = byEngine(process.argv[2]), only = process.argv.slice(3);
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 810 } });
let errs = 0; p.on('pageerror', e => { errs++; console.log('ERR', e.message); });   // (a Play that broke off in the middle has moved nothing away: 2026-12-23 that passed)
await p.goto(url); await p.waitForFunction(() => [...(window.skullApp?.viewer?.parts?.keys() || [])].some(k => k.startsWith('muscle.')), null, { timeout: 240000 });
await p.waitForTimeout(1500); await noDraw(p);
await p.evaluate(async () => { const src = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('muscle_motion.js')), C = (await import(src)).MuscleMotion, o = C.prototype.set; C.prototype.set = function () { window.__mm = this; return o.apply(this, arguments); }; });
const ids = share(only.length ? only : await p.evaluate(() => [...window.skullApp.viewer.parts.keys()].filter(k => k.startsWith('muscle.'))));
const rows = [];
for (const id of ids) {
  let r = null;
  // (2026-12-22: when another level of detail arrives in the middle, the point numbers kept here no longer fit the new
  // meshes: a scalenus seemed torn off by 61.7 mm. Measured again then, up to three times)
  for (let go = 0; go < 3 && (! r || r.again); go++) r = await p.evaluate(async (id) => {
    const app = window.skullApp, v = app.viewer;
    app.pickFromList(id); await new Promise(r => setTimeout(r, 1200));
    const rng = document.getElementById('motion-range'); if (!rng) return { id, norow: true };
    // (a cartilage counts as a bone, as in js/muscle_motion.js isBone: the costal cartilages carry the ribs' muscles)
    const bones = [...v.parts].filter(([k, q]) => q.mesh && ['bone', 'cartilage'].includes(q.def.layer || 'bone') && ! /^(teeth|tooth)/.test(q.def.class || '') && q.mesh.geometry.getAttribute('position'));
    // spatial hash of bone vertices (rest), with normals
    const H = 0.006, hash = new Map(), key = (x, y, z) => Math.floor(x / H) + ',' + Math.floor(y / H) + ',' + Math.floor(z / H);
    bones.forEach(([k, q], bi) => { const P = q.mesh.geometry.getAttribute('position'), N = q.mesh.geometry.getAttribute('normal');
      for (let i = 0; i < P.count; i++) { const kk = key(P.getX(i), P.getY(i), P.getZ(i)); (hash.get(kk) || hash.set(kk, []).get(kk)).push(bi, i); } });
    const near = (x, y, z, R) => { let best = null, bd = R * R; const cx = Math.floor(x / H), cy = Math.floor(y / H), cz = Math.floor(z / H), n = Math.ceil(R / H);
      for (let a = -n; a <= n; a++) for (let c = -n; c <= n; c++) for (let d = -n; d <= n; d++) { const l = hash.get((cx + a) + ',' + (cy + c) + ',' + (cz + d)); if (!l) continue;
        for (let j = 0; j < l.length; j += 2) { const P = bones[l[j]][1].mesh.geometry.getAttribute('position'); const dx = P.getX(l[j + 1]) - x, dy = P.getY(l[j + 1]) - y, dz = P.getZ(l[j + 1]) - z, dd = dx * dx + dy * dy + dz * dz; if (dd < bd) { bd = dd; best = [l[j], l[j + 1]]; } } }
      return best; };
    // the nearest point of any OTHER bone (for joint points, see below)
    const nearOther = (x, y, z, R, not) => { let best = null, bd = R * R; const cx = Math.floor(x / H), cy = Math.floor(y / H), cz = Math.floor(z / H), n = Math.ceil(R / H);
      for (let a = -n; a <= n; a++) for (let c = -n; c <= n; c++) for (let d = -n; d <= n; d++) { const l = hash.get((cx + a) + ',' + (cy + c) + ',' + (cz + d)); if (!l) continue;
        for (let j = 0; j < l.length; j += 2) { if (l[j] === not) continue; const P = bones[l[j]][1].mesh.geometry.getAttribute('position'); const dx = P.getX(l[j + 1]) - x, dy = P.getY(l[j + 1]) - y, dz = P.getZ(l[j + 1]) - z, dd = dx * dx + dy * dy + dz * dz; if (dd < bd) { bd = dd; best = [l[j], l[j + 1]]; } } }
      return best; };
    const part = v.parts.get(id), g = part.mesh.geometry, pos = g.getAttribute('position');
    const rest = pos.array.slice(); const M0 = part.mesh.matrix.clone();
    // attached points at rest: within 2.5 mm of a bone vertex
    const T = window.THREE || null;
    // (2026-12-22) a muscle whose shapes are worked out beforehand (motions.json "drape") is a broad sheet that slides over
    // the ribs and the shoulder blade under it: its painted origin and insertion are what has to stay on the bone
    const reg = window.__skull.registry.regions.find((x) => x.id === window.__skull.section) || {}, files = [];
    for (const u of [].concat(reg.motions || [])) files.push([u, await (await fetch(u)).json()]);
    const own = await (async () => {
      // (2026-12-23) the articularis genus lies on the femur from end to end and draws the top of the knee joint's capsule 11 mm up along
      // it: its belly slides over the bone with the capsule, its painted origin is what has to stay
      const slides = id === 'muscle.articularis_genus_r', u = files.find(([, d]) => d.drape?.[id] || (slides && d.muscles?.[id]))?.[0]; if (!u) return null;
      const marks = (await (await fetch(u.replace(/^content\//, 'models/').replace('motions.json', 'landmark_regions.json'))).json()).marks;
      const { decodeRuns } = await import(new URL('js/regions.js', location.href).href), base = id.replace(/_[rl]$/, ''), S = new Set();
      // (an insertion that the muscle's own facts put on no bone is what it draws along: palmaris brevis, the skin of the hand)
      const free = slides || (await (await fetch(u.replace('motions.json', 'facts.json'))).json()).facts.some((f) => f.relation === 'insertion' && [].concat(f.about).includes(base) && f.bones?.length === 0);
      for (const w of free ? ['origin'] : ['origin', 'insertion']) { const m = (marks[`${base}.${w}@${id}`] || marks[`${base}.${w}`])?.[v.level]; if (m?.t) for (const t of decodeRuns(m.t)) for (let c = 0; c < 3; c++) S.add(g.index.getX(t * 3 + c)); }
      return S;
    })();
    // (2026-12-22) motions.json "beside" and "ends" (tools/motions/carry.py): a muscle slides over a bone it only lies beside, and
    // one that lies on the ribs all the way (the serratus anterior) is fastened only at the places given ("at"): its painted insertion
    // on the shoulder blade too lies nearer a rib in places
    const of = (k) => files.map(([, d]) => d[k]?.[id]).find(Boolean), beside = of('beside'), ends = of('ends');
    const held = (i, bone) => { if (beside?.includes(bone)) return false; if (!ends) return true; const e = ends.find((e) => e.on.includes(bone)); if (!e) return false; if (!e.at) return true;
      for (let j = 0; j < e.at.length; j += 3) if (Math.hypot(e.at[j] - rest[3 * i], e.at[j + 1] - rest[3 * i + 1], e.at[j + 2] - rest[3 * i + 2]) < 0.008) return true; return false; };
    const att = []; for (let i = 0; i < pos.count; i += own ? 1 : 2) { if (own && !own.has(i)) continue; const q = near(rest[3 * i], rest[3 * i + 1], rest[3 * i + 2], 0.0025); if (q && held(i, bones[q[0]][0])) att.push([i, q[0], q[1], nearOther(rest[3 * i], rest[3 * i + 1], rest[3 * i + 2], 0.0025, q[0])]); }
    const slide = async (t) => { rng.value = String(t); rng.dispatchEvent(new Event('input')); await new Promise(r => setTimeout(r, 400)); };
    const ap = (m, x, y, z) => [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]];
    // (a ring that closes, the lips: its rim goes too)
    const V = v.camera.position.constructor, X = new V(), Y = new V(), S = {};
    const goes = (i, bi) => { const m = window.__mm, e = m?.plan.get(id), c = e?.contract; X.fromArray(rest, 3 * i);
      return !! (c?.c.slit && m._slitAt(part, c.c, X, Y).length() > 0.001) || [...(c?.joins || []), ...(e?.pull || [])].some((q) => ! q.on?.some((b) => b.id === bones[bi][0]) && m._pullAt(part, q, X, S).w >= 0.5)
        // (2026-12-23) a muscle that ends on a tendon which is kept clear of a bone (motions.json "onto"; "sheets": clear: the heads of the
        // quadriceps on their tendon over the femur) slides over that bone with the tendon, within the nearer half of the tendon's reach
        || !! (e?.rides && bones[bi][0] === m.data.sheets?.[e.rides.on.def.id]?.clear && m._rideAt(part, e.rides, X)?.near >= 0.5); };
    const measure = () => {
    const W = part.mesh.matrix.elements;
    const far = [];
    for (const [i, bi, vi, o] of att) { if (goes(i, bi)) continue; const [x, y, z] = ap(W, pos.getX(i), pos.getY(i), pos.getZ(i)); const bm = bones[bi][1].mesh.matrix.elements, BP = bones[bi][1].mesh.geometry.getAttribute('position');
      const [bx, by, bz] = ap(bm, BP.getX(vi), BP.getY(vi), BP.getZ(vi));
      // (2026-12-18, the person's choice; trunk + soft tissue threads) a point at a joint, within 2.5 mm of two bones whose points
      // end more than 5 mm apart (the sternum and a depressed rib's cartilage), can't stay on both: it is not counted. Every other point keeps the 5 mm limit.
      if (o) { const om = bones[o[0]][1].mesh.matrix.elements, OP = bones[o[0]][1].mesh.geometry.getAttribute('position'); const [ox, oy, oz] = ap(om, OP.getX(o[1]), OP.getY(o[1]), OP.getZ(o[1]));
        if (Math.hypot(ox - bx, oy - by, oz - bz) > 0.005) continue; } far.push(Math.hypot(x - bx, y - by, z - bz)); }
    // (the painted edge of the two sides can differ by a triangle, the left lats' on the 9th rib: one point in a hundred is let off)
    far.sort((a, b) => b - a); if (own) far.splice(0, Math.floor(att.length / 100)); const drift = far[0] || 0, bad = far.filter((d) => d > 0.008).length;
    // penetration: points outside bone at rest (>3 mm from any bone vertex... or outward) that end inside a bone that moved/stayed:
    // test against bone vertices transformed: nearest moved-bone vertex with normal pointing away from the point, deeper than 3 mm
    const moved = bones.map(([k, q]) => q.mesh.matrix.elements);
    let inside = 0, deep = 0;
    // inverse-transform each muscle point into each nearby bone's rest frame is costly: only bones whose matrix is identity or the same as the point's nearest
    const inv = bones.map(([k, q]) => q.mesh.matrix.clone().invert().elements);
    for (let i = 0; i < pos.count; i += 3) {
      const [x, y, z] = ap(W, pos.getX(i), pos.getY(i), pos.getZ(i));
      for (let bi = 0; bi < bones.length; bi++) { const q = bones[bi][1]; const bb = q.def.bbox; if (!bb) continue; const [rx, ry, rz] = ap(inv[bi], x, y, z);
        if (rx < bb.min[0] || rx > bb.max[0] || ry < bb.min[1] || ry > bb.max[1] || rz < bb.min[2] || rz > bb.max[2]) continue;
        const hit = near(rx, ry, rz, 0.012); if (!hit || hit[0] !== bi) continue;
        const BP = q.mesh.geometry.getAttribute('position'), BN = q.mesh.geometry.getAttribute('normal'); if (!BN) continue;
        const dx = rx - BP.getX(hit[1]), dy = ry - BP.getY(hit[1]), dz = rz - BP.getZ(hit[1]); const s = dx * BN.getX(hit[1]) + dy * BN.getY(hit[1]) + dz * BN.getZ(hit[1]);
        const restInside = (() => { const h0 = near(rest[3 * i], rest[3 * i + 1], rest[3 * i + 2], 0.012); if (!h0 || h0[0] !== bi) return false; const ddx = rest[3*i]-BP.getX(h0[1]), ddy = rest[3*i+1]-BP.getY(h0[1]), ddz = rest[3*i+2]-BP.getZ(h0[1]); return ddx*BN.getX(h0[1])+ddy*BN.getY(h0[1])+ddz*BN.getZ(h0[1]) < -0.002; })();
        if (s < -0.003 && !restInside) { inside++; deep = Math.max(deep, -s); }
      }
    }
    // (2026-12-18) muscle into muscle: this muscle's points that end deeper than 3 mm inside a neighbouring muscle
    // (nearest neighbour point's normal, both as drawn now) and were not inside it at rest
    const others = [...v.parts].filter(([k, q]) => k !== id && q.def.layer === 'muscle' && q.mesh && q.mesh.visible && q.def.bbox);
    const nb = part.def.bbox, near3 = (q) => q.def.bbox.min.every((x, i) => x < nb.max[i] + 0.02) && q.def.bbox.max.every((x, i) => x > nb.min[i] - 0.02);
    const NB = others.filter(([k, q]) => near3(q));
    const MH = new Map(), mkey = (x, y, z) => Math.floor(x / H) + ',' + Math.floor(y / H) + ',' + Math.floor(z / H);
    NB.forEach(([k, q], qi) => { const P = q.mesh.geometry.getAttribute('position'), m = q.mesh.matrix.elements;
      for (let i = 0; i < P.count; i++) { const [x, y, z] = ap(m, P.getX(i), P.getY(i), P.getZ(i)); const kk = mkey(x, y, z); (MH.get(kk) || MH.set(kk, []).get(kk)).push(qi, i, x, y, z); } });
    const nearM = (x, y, z) => { let best = null, bd = 0.012 * 0.012; const cx = Math.floor(x / H), cy = Math.floor(y / H), cz = Math.floor(z / H);
      for (let a = -2; a <= 2; a++) for (let c = -2; c <= 2; c++) for (let d = -2; d <= 2; d++) { const l = MH.get((cx + a) + ',' + (cy + c) + ',' + (cz + d)); if (!l) continue;
        for (let j = 0; j < l.length; j += 5) { const dx = l[j + 2] - x, dy = l[j + 3] - y, dz = l[j + 4] - z, dd = dx * dx + dy * dy + dz * dz; if (dd < bd) { bd = dd; best = l.slice(j, j + 5); } } }
      return best; };
    const depth = (x, y, z) => { const h = nearM(x, y, z); if (!h) return 0; const q = NB[h[0]][1], N = q.mesh.geometry.getAttribute('normal'); if (!N) return 0;
      const m = q.mesh.matrix.elements, nx = m[0] * N.getX(h[1]) + m[4] * N.getY(h[1]) + m[8] * N.getZ(h[1]), ny = m[1] * N.getX(h[1]) + m[5] * N.getY(h[1]) + m[9] * N.getZ(h[1]), nz = m[2] * N.getX(h[1]) + m[6] * N.getY(h[1]) + m[10] * N.getZ(h[1]);
      return -((x - h[2]) * nx + (y - h[3]) * ny + (z - h[4]) * nz); };
    let into = 0, intoDeep = 0; const restDeep = [];
    for (let i = 0; i < pos.count; i += 3) { const [x, y, z] = ap(W, pos.getX(i), pos.getY(i), pos.getZ(i)); const dpt = depth(x, y, z); if (dpt > 0.003) { into++; intoDeep = Math.max(intoDeep, dpt); } }
    return { drift, bad, inside, deep, into, intoDeep }; };
    // the same at rest (the models already touch: only the growth counts)
    const R0 = measure(), into0 = R0.into, deep0 = R0.intoDeep;
    const at = () => [...v.parts.values()].some((x) => x.mesh && (x.def.layer || 'bone') === 'bone' && x.mesh.matrix.elements.some((e, i) => Math.abs(e - (i % 5 ? 0 : 1)) > 1e-3));
    await slide(0); const away = at(); const list = away ? [measure()] : [];
    if (away) { await slide(0.5); list.push(measure()); }
    await slide(1); list.push(measure());
    if (part.mesh.geometry !== g) return { id, again: true };   // (another level of detail came in: measured again)
    const top = (k) => Math.max(...list.map((x) => x[k])), drift = top('drift'), bad = top('bad'), inside = top('inside'), deep = top('deep'), into = top('into'), intoDeep = top('intoDeep');
    await slide(0);
    const muscleInto = Math.max(0, intoDeep - deep0);
    return { id, ...(away ? { from_start: true } : {}), attached: att.length, drift_mm: +(drift * 1000).toFixed(1), detached: bad, inside, deep_mm: +(deep * 1000).toFixed(1), into_mm: +(intoDeep * 1000).toFixed(1), into_rest_mm: +(deep0 * 1000).toFixed(1), into_pts: into - into0, n: Math.ceil(pos.count / 3) };
  }, id);
  console.log(JSON.stringify(r)); rows.push(r);
}
await b.close();
const bad = rows.filter((r) => !r.norow && !r.missing && (r.drift_mm > 5 || r.deep_mm > 12));
for (const r of bad) console.log('FAIL', r.id, 'drift', r.drift_mm, 'mm, inside', r.deep_mm, 'mm');
console.log(bad.length || errs ? `MOTION ATTACH: FAIL (${bad.length} of ${rows.length}, ${errs} page errors)` : `MOTION ATTACH: PASS (${rows.length} muscles)`);
process.exit(bad.length || errs ? 1 : 0);
