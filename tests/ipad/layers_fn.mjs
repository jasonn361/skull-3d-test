// The page side of the "every layer moves with the bones" check (tests/layers_move.mjs and the iPad check
// "layersmove"): plays one muscle to its full action and lists the parts of other layers left behind.
// what: the muscle, or [the muscle, how far to play it (1: to the end)]
export const carriedCheck = async (what) => {
    const [id, at = 1] = [what].flat();
    const app = window.skullApp, v = app.viewer, wait = (ms) => new Promise(r => setTimeout(r, ms));
    app.pickFromList(id); await wait(1500);
    // (the pick turns the view in and may bring another level of detail: waited for, so the resting points and the
    // moved ones are of the same model)
    for (let w = 0, lv = null, still = 0; w < 100 && still < 5; w++) { await wait(200); if (!v.tween && v.level === lv) still++; else still = 0; lv = v.level; }
    const rng = document.getElementById('motion-range'); if (!rng) return { id, norow: true };
    if (v.apart?.on) { v.setApart(false, 0); await wait(100); }
    rng.value = '0'; rng.dispatchEvent(new Event('input')); await wait(200);
    const isB = (q) => ['bone', 'cartilage'].includes(q.def.layer || 'bone') && !/^(teeth|tooth)/.test(q.def.class || '');
    // a muscle whose points are no numbers is not drawn: looked for at the Play's start and at its end
    const lost = () => [...v.parts].filter(([, q]) => q.mesh && q.def.layer === 'muscle' && !q.mesh.geometry.getAttribute('position').array.every(Number.isFinite)).map(([k]) => k), lostAt0 = lost();
    // (from the Play's start to its end: some end where the bones rest, the knee straight, the jaw closed)
    const from = new Map([...v.parts].filter(([, q]) => q.mesh && isB(q)).map(([k, q]) => [k, [...q.mesh.matrix.elements]]));
    const soft = [...v.parts].filter(([k, q]) => q.mesh && q.mesh.visible && !isB(q) && q.def.layer !== 'muscle' && q.def.layer !== 'tooth' && !/^(teeth|tooth)/.test(q.def.class || ''));
    rng.value = String(at); rng.dispatchEvent(new Event('input')); await wait(500);
    for (let w = 0; w < 200 && (window.__mm?._job || window.__mm?._late); w++) await wait(50);
    const lostAt1 = lost(), went = [...from].filter(([k, m]) => v.parts.get(k).mesh.matrix.elements.some((x, i) => Math.abs(x - m[i]) > 1e-6)).length;
    v._motionFresh?.();   // (a Play the graphics chip puts together: its points as this picture has them)
    // the bones that moved as a whole (their mesh's matrix is not the identity)
    const moved = [...v.parts].filter(([k, q]) => q.mesh && isB(q) && q.mesh.matrix.elements.some((x, i) => Math.abs(x - (i % 5 === 0 ? 1 : 0)) > 1e-6));
    const bones = [...v.parts].filter(([k, q]) => q.mesh && isB(q)), isMoved = new Set(moved.map(([k]) => k));
    const H = 0.005, hash = new Map();
    bones.forEach(([k, q], bi) => { const a = q.mesh.geometry.getAttribute('position').array; for (let i = 0; i < a.length; i += 3) { const key = Math.floor(a[i] / H) + ',' + Math.floor(a[i + 1] / H) + ',' + Math.floor(a[i + 2] / H); let l = hash.get(key); if (!l) hash.set(key, l = []); l.push(bi, i); } });
    const ap = (e, x, y, z) => [e[0] * x + e[4] * y + e[8] * z + e[12], e[1] * x + e[5] * y + e[9] * z + e[13], e[2] * x + e[6] * y + e[10] * z + e[14]];
    // (2026-12-23) what a muscle draws along is not held by its bone there (motions.json, joins): the articularis genus pulls the top of the
    // knee joint's capsule 11 mm up the femur. Not counted: that part's points as far from the place as the pull is felt ("reach")
    const reg = window.__skull?.registry?.regions?.find((x) => x.id === window.__skull.section) || {}, drawn = {};
    for (const u of [].concat(reg.motions || [])) for (const j of Object.values((await (await fetch(u)).json()).joins || {})) if (j.move?.[id]) for (const [k, o] of Object.entries(j.parts)) if (o.reach) (drawn[k] ||= []).push([j.at, o.reach]);
    const goes = (k, x, y, z) => (drawn[k] || []).some(([at, r]) => at.some((a) => Math.hypot(a[0] - x, a[1] - y, a[2] - z) < r));
    const left = [], layers = new Set(); let pts = 0;
    // a nerve or a vessel brings its middle lines (js/follow_tube.js), with the bones each place of them goes with. It is
    // asked the general question below, but not about a bone that it only passes: one that no joint joins to its own
    // (the artery of the second toe runs 2 mm beside the first phalanx of the big toe, and stays when that is raised)
    app.joints?.load(() => {}); for (let w = 0; w < 100 && app.joints && !app.joints.data; w++) await wait(50);
    const kin = Object.values(app.joints?.data?.joints || {}).map((j) => j.bones || []), as1 = (a, b) => { const A = v.parts.get(a)?.mesh?.matrix.elements, B = v.parts.get(b)?.mesh?.matrix.elements; return A && B && A.every((x, i) => Math.abs(x - B[i]) < 1e-9); };
    // ... nor about one that its model names as only run past (tools/follow/lib.py says which and why, `past`: the trunks of
    // the brachial plexus and the axillary vessels lie on the first rib, and the collarbone in front of them rises off them
    // when the shoulder is lifted)
    const past = (g, b) => !!g.userData.past?.includes(b);
    // ... and where the line goes over from one bone to the next it may be as far from the one as its share of the other
    // says (in front of the bent elbow there is no room for the radial nerve to stay on the humerus and on the radius:
    // tools/follow/check.py looks whether there was)
    const over = (own, p, b, wants) => { const t = own?.tube; if (!t) return 0; const s = Math.floor(t.at[p]), w = [t.w[s * 2] / 65535, t.w[s * 2 + 1] / 65535]; w.push(Math.max(0, 1 - w[0] - w[1])); let mine = 0, far = 0; const l = w.map((x, j) => [own.bones[t.i[s * 4 + j]], x]); for (const [c, x] of l) if (c === b) mine += x; else if (x > 0) { const q = wants(c); if (q) far += x * q; } return mine >= 0.1 ? far : 0; };
    const passes = (own, p, b) => { const t = own?.tube; if (!t || !kin.length) return false; const mine = own.bones[t.i[Math.floor(t.at[p]) * 4]]; return mine !== b && !as1(mine, b) && !kin.some((l) => l.includes(mine) && l.includes(b)); };
    for (const [k, q] of soft) {
      // the resting shape: the engine keeps it on a bent geometry (a motion may begin away from rest, the hip bent
      // before the gluteus maximus straightens it, so the shape at the slider's start is not the resting one)
      const g0 = q.mesh.geometry, r0 = g0.userData.bent && g0.userData.restPos ? g0.userData.restPos : g0.getAttribute('position').array, now = q.mesh.geometry.getAttribute('position').array, W = q.mesh.matrix.elements; let worst = 0, from = '', on = 0;
      // a ligament that brings its own shares (js/follow_shares.js) goes by those: a point that belongs to one bone, as its
      // ends do, must be where that bone took it, also when the bone stood still
      const own = g0.userData.follow;
      if (own?.i) {
        for (let i = 0; i < r0.length; i += 9) {
          const p = i / 3, b = own.bones[own.i[p * 4]], M = v.parts.get(b)?.mesh?.matrix.elements;
          if (own.w[p * 2] < 0.98 * 65535 || !M || goes(k, r0[i], r0[i + 1], r0[i + 2])) continue;
          if (isMoved.has(b)) { on++; pts++; }
          const want = ap(M, r0[i], r0[i + 1], r0[i + 2]), got = ap(W, now[i], now[i + 1], now[i + 2]);
          worst = Math.max(worst, Math.hypot(want[0] - got[0], want[1] - got[1], want[2] - got[2]));
        }
        if (on) layers.add(q.def.layer);
        if (worst > 0.002) left.push(k + ' ' + (worst * 1000).toFixed(1) + ' mm off its own bone');
        continue;
      }
      for (let i = 0; i < r0.length; i += 9) {
        const x = r0[i], y = r0[i + 1], z = r0[i + 2], cx = Math.floor(x / H), cy = Math.floor(y / H), cz = Math.floor(z / H); const nearB = new Map();
        if (goes(k, x, y, z)) continue;
        for (let a = -2; a <= 2; a++) for (let c = -2; c <= 2; c++) for (let d = -2; d <= 2; d++) { const l = hash.get((cx + a) + ',' + (cy + c) + ',' + (cz + d)); if (!l) continue;
          for (let j = 0; j < l.length; j += 2) { const A = bones[l[j]][1].mesh.geometry.getAttribute('position').array, o = l[j + 1], dd = (A[o] - x) ** 2 + (A[o + 1] - y) ** 2 + (A[o + 2] - z) ** 2; if (dd < 0.008 ** 2 && !(nearB.get(l[j]) < dd)) nearB.set(l[j], dd); } }
        // on a moved bone: within 2.5 mm of one of its points
        if (![...nearB].some(([bi, dd]) => dd < 0.0025 ** 2 && isMoved.has(bones[bi][0]))) continue;
        // (a point at a joint, with another bone within 8 mm that ends more than 5 mm away from the first, lies between
        // the two, as a capsule does: not counted; tests/motion_attach.mjs has the same rule for muscles)
        const by = [...nearB].sort((a, b) => (isMoved.has(bones[b[0]][0]) - isMoved.has(bones[a[0]][0])) || a[1] - b[1]).map(([bi]) => bi);
        if (passes(own, i / 3, bones[by[0]][0]) || past(g0, bones[by[0]][0])) continue;
        const wants = by.map((bi) => ap(bones[bi][1].mesh.matrix.elements, x, y, z));
        if (wants.some((w) => Math.hypot(w[0] - wants[0][0], w[1] - wants[0][1], w[2] - wants[0][2]) > 0.005)) continue;
        on++; pts++;
        const want = wants[0], got = ap(W, now[i], now[i + 1], now[i + 2]);
        const miss = Math.hypot(want[0] - got[0], want[1] - got[1], want[2] - got[2]);
        const free = miss > 0.005 ? over(own, i / 3, bones[by[0]][0], (c) => { const M = v.parts.get(c)?.mesh?.matrix.elements, q = M ? ap(M, x, y, z) : [x, y, z]; return Math.hypot(want[0] - q[0], want[1] - q[1], want[2] - q[2]); }) : 0;
        if (miss - free > worst) { worst = miss - free; from = bones[by[0]][0].replace(/^\w+\./, ''); }
      }
      if (on) layers.add(q.def.layer);
      if (worst > 0.005) left.push(k + ' ' + (worst * 1000).toFixed(0) + ' mm off ' + from);
    }
    rng.value = '0'; rng.dispatchEvent(new Event('input')); await wait(200);
    return { id, moved_bones: went, lost: [...new Set([...lostAt0, ...lostAt1])].join(', '), layers: [...layers], points: pts, left: left.length, e: left.slice(0, 6) };
  };

// how far every part but the bones and teeth goes in a muscle's Play (its farthest point, in mm), to hold the same view with
// and without the bones layer side by side
export const movedCheck = async (id) => {
    const app = window.skullApp, v = app.viewer, wait = (ms) => new Promise(r => setTimeout(r, ms));
    app.pickFromList(id); await wait(1500);
    for (let w = 0, lv = null, still = 0; w < 100 && still < 5; w++) { await wait(200); if (!v.tween && v.level === lv) still++; else still = 0; lv = v.level; }
    const rng = document.getElementById('motion-range'); if (!rng) return null;
    if (v.apart?.on) { v.setApart(false, 0); await wait(100); }
    rng.value = '1'; rng.dispatchEvent(new Event('input')); await wait(800); v._motionFresh?.();
    const out = {};
    for (const [k, q] of v.parts) {
      if (!q.mesh || ['bone', 'cartilage', 'tooth'].includes(q.def.layer || 'bone') || /^(teeth|tooth)/.test(q.def.class || '')) continue;
      const g = q.mesh.geometry, now = g.getAttribute('position').array, rest = g.userData.bent && g.userData.restPos ? g.userData.restPos : now, W = q.mesh.matrix.elements; let far = 0;
      for (let i = 0; i < now.length; i += 9) {
        const x = now[i], y = now[i + 1], z = now[i + 2];
        far = Math.max(far, Math.hypot(W[0] * x + W[4] * y + W[8] * z + W[12] - rest[i], W[1] * x + W[5] * y + W[9] * z + W[13] - rest[i + 1], W[2] * x + W[6] * y + W[10] * z + W[14] - rest[i + 2]));
      }
      out[k] = +(far * 1000).toFixed(1);
    }
    rng.value = '0'; rng.dispatchEvent(new Event('input')); await wait(200);
    return { layers: Object.fromEntries([...v.parts].filter(([k]) => out[k] > 1).map(([k, q]) => [q.def.layer, 1])), out, region: Object.fromEntries((app.manifest.members || []).map((m) => [m.id, m.parts])) };
  };
