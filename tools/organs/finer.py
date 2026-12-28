"""Step 11: more points beside the painted borders, on the detailed level; and the cartilage rings of the airway marked.

A painted area ends where its field passes through 0, and the page draws that line straight across each triangle. On
triangles 5 to 10 mm long the border comes out jagged close up (the sulcus terminalis looked torn). Here the triangles
beside every border are halved until the line the page draws lies within AIM of where it belongs. Nothing else changes:
a new point lies on the old triangle and its light and shade are the mean of the two points it stands between, so the
model looks as before and stays as well fitted as before.

Which halvings are needed: the landmark rules (landmarks.py) run on the model as it is; every edge beside a border is
halved until none is longer than FINE; the rules run again on that finer surface; and only those halvings are kept
where the field is not the straight line between the two ends. That is about one in six of them.

The rings of cartilage of the trachea and the main bronchi are marked in the points themselves, on every level: the alpha
of COLOR_0 is 0 on a ring and 1 elsewhere, as on a muscle's tendons (tools/tendons). The page draws them in the app's one
colour for cartilage (js/tissue.js; the parts say so in their manifest: "marked": "cartilage"). Every level gets points beside
the rings' borders, or its triangles would tear the bands.

Run: /tmp/bvenv/bin/python tools/organs/finer.py thorax|neck [WORK]     after tools/muscles/run_all.sh, whose WORK/bake_full.*
     it changes (the untouched ones stay beside them as bake_plain.*; the lighter levels' as bake_plain_medium.* and
     bake_plain_low.*); the shared steps then write and check the models again
Default WORK: /tmp/<place>_organs_build"""
import json
import os
import shutil
import subprocess
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from landmarks import Round, fields, log, rings  # noqa: E402
from meshops import halve, no_needles  # noqa: E402

COLUMNS = (('POSITION', np.float32, 3), ('NORMAL', np.float32, 3), ('COLOR_0', np.uint16, 4), ('_SNORMAL', np.float32, 3), ('_AUX', np.float32, 4))
# (longest edge beside a border, how far off the drawn border may be), metres: the parts as wide as the chest, the valves (two
# to four centimetres wide, looked at from close by, with nodules of 3 mm), and all others
WIDE, SMALL, OTHERS = (0.0040, 0.00030), (0.0012, 0.00006), (0.0025, 0.00015)

RINGED = 'trachea', 'main_bronchus'
NEAR = 0.0004        # a colour's value this near its border draws the border's line on a picked part, metres
SOFT = 0.0012        # the mark runs from 0 to 1 over this distance on each side of a ring's border, metres of its field
EVEN = 0.0010        # the longest edge of the copy the rings are found on


def aims(pid):
    return WIDE if any(w in pid for w in ('lung', 'pleura', 'pericardium')) else SMALL if 'valve' in pid else OTHERS


def read_bake(work, name):
    """{part: (every column of its points side by side, triangles)}, the parts' records"""
    meta = json.load(open(os.path.join(work, name + '.json')))
    raw = open(os.path.join(work, name + '.bin'), 'rb').read()
    take = lambda at, kind: np.frombuffer(raw[at[0]:at[0] + at[1]], dtype=kind)
    out = {}
    for p in meta['parts']:
        cols = [take(p[key], kind).reshape(-1, n).astype(np.float64) for key, kind, n in COLUMNS]
        out[p['id']] = (np.concatenate(cols, 1), take(p['indices'], np.uint32).reshape(-1, 3).astype(np.int64))
    return out, meta


def write_bake(work, shapes, meta, level='full'):
    blob = bytearray()

    def put(a):
        at = len(blob); blob.extend(np.ascontiguousarray(a).tobytes())
        return [at, len(blob) - at]
    for p in meta['parts']:
        v, f = shapes[p['id']]
        p['vertices'], p['triangles'], at = len(v), len(f), 0
        for key, kind, n in COLUMNS:
            a = v[:, at:at + n]; at += n
            if 'NORMAL' in key:
                a = a / np.linalg.norm(a, axis=1)[:, None]
            p[key] = put((np.round(a) if kind == np.uint16 else a).astype(kind))
        p['indices'] = put(f.astype(np.uint32))
    open(os.path.join(work, f'bake_{level}.bin'), 'wb').write(blob)
    json.dump({**meta, 'finer': True}, open(os.path.join(work, f'bake_{level}.json'), 'w'))


def painted(place, shapes):
    """{part: (its fields as columns, one row per point; the points of the borders they draw)}"""
    out, R = {}, Round({pid: (v[:, :3], f) for pid, (v, f) in shapes.items()})
    for _, p, field in fields(R, place):
        x, line = out.setdefault(p.id, ([], []))
        x.append(field[p.corner]); line.append(p.level(field))
    return {pid: (np.stack(x, 1), np.concatenate(line)) for pid, (x, line) in out.items()}


def beside(line, longest):
    """picks the edges beside a border that are longer than `longest` (for halve)"""
    tree = cKDTree(line)
    return lambda v, edge, d: (d > longest) & np.isfinite(tree.query(v[edge, :3].mean(1), distance_upper_bound=longest)[0])


def needed(x, f, ends, first, aim):
    """of the points halving added (from number `first` on): those without which a border would be drawn more than `aim` off"""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    keep = np.zeros(len(x), bool); keep[:first] = True

    def drawn():
        """the fields as the page shows them with the points kept so far"""
        z, n = x.copy(), first
        for ab in ends:
            here = np.arange(n, n + len(ab)); left_out = ~keep[here]
            z[here[left_out]] = z[ab[left_out]].mean(1); n += len(ab)
        return z
    was = 0
    while keep.sum() != was:
        was = keep.sum(); z = drawn()
        at_border = np.zeros_like(x, dtype=bool)
        for y in (x, z):
            i, k = np.nonzero((y[e[:, 0]] < 0) != (y[e[:, 1]] < 0))
            at_border[e[i, 0], k] = at_border[e[i, 1], k] = True
        off = ((np.abs(x - z) > aim) & at_border).any(1)
        n = first
        for ab in ends:                                              # (only the first halvings of a stretch: they may do for the rest)
            here = np.arange(n, n + len(ab)); n += len(ab)
            if off[here].any():
                keep[here[off[here]]] = True
                break
        for ab in reversed(ends):                                    # (a point between new points needs those as well)
            n -= len(ab)
            keep[ab[keep[np.arange(n, n + len(ab))]].ravel()] = True
    return keep


def plain(work, level):
    """the level's arrays as the shared steps left them (a copy is kept the first time, before anything here changes them)"""
    full, name = os.path.join(work, f'bake_{level}'), 'bake_plain' if level == 'full' else f'bake_plain_{level}'
    if not json.load(open(full + '.json')).get('finer'):
        for end in ('.json', '.bin'):
            shutil.copyfile(full + end, os.path.join(work, name + end))
    return read_bake(work, name)


def ring_marks(shapes):
    """{part: its mark at any places: at(points, normals) -> 0 on a cartilage ring, 1 beside it}, found on a copy of the detailed level
    with small triangles all over (EVEN; a long triangle beside the membranous wall reaches from one ring's tip to the next one's and
    says nothing of the band between them): the value at the nearest place of its surface that faces the same way"""
    even = {pid: halve(v, f, lambda u, edge, d: d > EVEN)[:2] if any(w in pid for w in RINGED) else (v, f) for pid, (v, f) in shapes.items()}
    R, unit = Round({pid: (v[:, :3], f) for pid, (v, f) in even.items()}), lambda n: n / np.linalg.norm(n, axis=1)[:, None]

    def where(p, mark):
        T, M, tree = p.v[p.f], mark[p.f], cKDTree(np.concatenate([p.v[p.f].mean(1), 0.004 * unit(p.n[p.f].mean(1))], 1))

        def at(v, n):
            _, k = tree.query(np.concatenate([v, 0.004 * unit(n)], 1), k=12); t = T[k]      # (the triangles round each place)
            a, b, w = t[:, :, 1] - t[:, :, 0], t[:, :, 2] - t[:, :, 0], v[:, None] - t[:, :, 0]
            dot = lambda x, y: (x * y).sum(-1)      # noqa: E731
            aa, ab, bb, wa, wb = dot(a, a), dot(a, b), dot(b, b), dot(w, a), dot(w, b); det = np.maximum(aa * bb - ab * ab, 1e-24)
            i, j = (bb * wa - ab * wb) / det, (aa * wb - ab * wa) / det
            c = np.maximum(np.stack([1 - i - j, i, j], -1), 0); c /= c.sum(-1, keepdims=True)
            best = np.linalg.norm((t * c[..., None]).sum(2) - v[:, None], axis=2).argmin(1)[:, None]
            return (np.take_along_axis(M[k], best[..., None], 1)[:, 0] * np.take_along_axis(c, best[..., None], 1)[:, 0]).sum(1)
        return at
    return {pid: where(R.part(pid), np.clip(0.5 + rings(R, pid) / (2 * SOFT), 0, 1)) for pid in shapes if any(w in pid for w in RINGED)}


def torn(at, aim, least):
    """picks the edges longer than `least` along which the straight line between their two ends would draw a ring's border more than
    `aim` off (metres), or all but draw one where there is none: an edge right across a ring from border to border"""
    mark = lambda x: at(x[:, :3], x[:, 3:6])      # noqa: E731

    def pick(v, edge, d):
        a, b = v[edge[:, 0], :6], v[edge[:, 1], :6]
        A, B, bad = mark(a), mark(b), np.zeros(len(edge), bool)
        for t in (0.25, 0.5, 0.75):
            true, drawn = mark(a + (b - a) * t), A + (B - A) * t; off = np.abs(true - drawn) * 2 * SOFT
            bad |= (off > aim) & ((true < 0.5) != (drawn < 0.5)) | (off > NEAR) & (np.abs(drawn - 0.5) * 2 * SOFT < NEAR)
        return bad & (d > least)
    return pick


def main(place, work):
    os.environ['LAYER'], os.environ['REGION'] = 'organ', place
    shapes, meta = plain(work, 'full')
    fine, ends = dict(shapes), {pid: [] for pid in shapes}
    for again in (True, True, False):                                # (a border seen on finer triangles may run on a little: twice)
        log('the rules on', sum(len(f) for _, f in fine.values()), 'triangles')
        found = painted(place, fine)
        for pid, (_, line) in found.items() if again else ():
            v, f, new = halve(*fine[pid], beside(line, aims(pid)[0]))
            fine[pid] = (v, f); ends[pid] += new
    out = {}
    for pid, (v, f) in shapes.items():
        out[pid] = (v, f)
        if ends[pid]:
            w, g = fine[pid]
            keep = needed(found[pid][0], g, ends[pid], len(v), aims(pid)[1])[len(v):]
            if keep.any():
                places = cKDTree(w[len(v):, :3][keep])
                out[pid] = halve(v, f, lambda u, edge, d: places.query(u[edge, :3].mean(1), distance_upper_bound=1e-9)[0] < 1e-9)[:2]
        log(pid, len(f), '->', len(out[pid][1]))
    log('all', sum(len(f) for _, f in shapes.values()), '->', sum(len(f) for _, f in out.values()))
    marks = ring_marks(out)
    for level, aim, least in (('full', 0.00012, 0.0007), ('medium', 0.0003, 0.0016), ('low', 0.0003, 0.0014)):
        light, meta = (out, meta) if level == 'full' else plain(work, level)
        for pid, at in marks.items():
            v, f, _ = halve(*light[pid], torn(at, aim, least)); v[:, 9] = at(v[:, :3], v[:, 3:6]) * 65535    # (the fourth of COLOR_0's four)
            log(level, pid, len(light[pid][1]), '->', len(f)); light[pid] = (v, f)
        light = {pid: no_needles(*x) for pid, x in light.items()}
        write_bake(work, light, meta, level)
    subprocess.run(['node', os.path.join(ROOT, 'tools/muscles/write_glb.mjs'), work], check=True, cwd=ROOT)
    subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools/muscles/check.py')], check=True, cwd=ROOT)


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in ('thorax', 'neck'):
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else f'/tmp/{sys.argv[1]}_organs_build')
