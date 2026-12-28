"""Which stretches of the lines run under the skin on a muscle, and on which muscles: what js/follow_afloat.js needs to keep
a vein or a nerve on top of a muscle that swells.

    python tools/follow/afloat.py [SET ...]           writes it into the models of every level (shares.py does this at its end)
    python tools/follow/afloat.py [SET ...] --check   does the models' own fit their lines and muscles? ends AFLOAT: PASS

A line goes with the bones (shares.py), and so does a muscle; but a muscle that acts also swells, and what ran on it lay
buried: at the end of the calf's movement the small saphenous vein 8 mm deep, a skin nerve 12 mm. The bones cannot say how
far a muscle swells, so the app looks when the muscles have their shape. For that it has to know, station by station:
  - which way is out there: the middle of all directions that lead out of the limb without meeting a muscle, a bone or
    another nerve or vessel. It is lifted that way, never sideways: in the groove between two muscles the one that swells
    would push it into the other;
  - whether the station runs under the skin: it does where nearly all is free round that way (one on a rounded belly sees
    half of all directions, one in the groove between two muscles a third; the deep femoral vein too sees some light
    between the muscles in front of it, but were it lifted it would end up in the femoral vein);
  - the muscles that may swell against it: the nearest three whose surface is no further off than 8 mm. What comes out
    from beneath a muscle stays beneath it, though: a muscle that covers the line somewhere carries it only where the
    line lies right on it (the brachial vein leaves the bicipital aponeurosis at its edge; the bending elbow draws the
    aponeurosis over it, and the vein came up through it);
  - the radius of its tube: it lies on the muscle when its middle is that high over the surface;
  - whether it lies on a bone: such a one stays there, and so does what runs beneath a muscle or a strap, and the end of a
    line that comes up from the deep.
And line by line, which of its ends lie on another line (check.starts): a branch goes along when its trunk is lifted, and
does not come off it when it is lifted itself (a skin nerve of the thigh did, by 11 mm).
In the model file: extras.tube.afloat = { on: the muscles' ids, at: seven bytes a station as base64: three muscles (1 for the first
of `on`, 0 for none; HELD in the first place for a station that stays), the radius in twentieths of a millimetre, and the way
out, x, y, z as signed bytes (127: the whole of it); ties: [ station of the end, part of the other line ('' the same), the
place on it (a station, and how far on to the next), its turn ], a trunk before its branches }."""
import base64
import json
import os
import re
import struct
import sys

import numpy as np
import trimesh
from scipy.spatial import cKDTree

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vessels')]
import check  # noqa: E402
import lib  # noqa: E402
import shares  # noqa: E402
import surf  # noqa: E402

MM = 0.001
SKY = 40 * MM           # a direction is free that meets nothing of the limb within this
ROUND, FREE = np.cos(np.radians(42)), 0.88      # so much free of what lies within 42 degrees of the way out: the station runs under the skin
BESIDE = 8 * MM        # a muscle may swell by so much against the line
COVERED = 4             # so many stations beneath a muscle: the line runs under it, and is not only touched by its edge
ON_BONE = 2.5 * MM      # a tube this near a bone lies on it, and stays (tests/layers_move.mjs asks it to)
EVEN = 18 * MM          # the way out is evened out over about this much of the line
HELD, UNIT, WIDE = 255, 0.05 * MM, 7
MUSCLES = {'lower_limb': ['lower_limb_muscles', 'pelvic_muscles'], 'upper_limb': ['upper_limb_muscles', 'back_muscles', 'thorax_muscles'], 'trunk': []}
# the hanging arm lies against the chest, whose muscles are no cover for what runs in the arm; for the lines that run on the
# chest and in the armpit they are
ARM_ITSELF = lib.ARM_BEYOND + r'|(artery|vein)\.((deep_)?brachial|basilic|cephalic)_r|nerve\.(musculocutaneous|median|ulnar|radial|medial_cutaneous_(arm|forearm))_r'


def soft(folders):
    out = {}
    for folder in folders:
        for pid, d in lib.parts_of(os.path.join(lib.ROOT, 'models', folder, 'muscles_full.glb')).items():
            if not pid.endswith('_l'):
                out.setdefault(pid, d)
    return out


def globe(n=160):
    """n directions spread evenly"""
    k = np.arange(n) + .5
    z, a = 1 - 2 * k / n, np.pi * (1 + 5 ** .5) * k
    return np.column_stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z])


def free(X, R, parts, own=None):
    """Which of globe()'s directions lead out from each station without meeting one of these parts. (own: the number of the
    part that each station itself belongs to: that is none in its way.)"""
    v, f, of, o = [], [], [], 0
    for k, d in enumerate(parts):
        v.append(d['v']); f.append(d['f'] + o); of += [k] * len(d['f']); o += len(d['v'])
    of = np.array(of)
    ray = trimesh.ray.ray_pyembree.RayMeshIntersector(trimesh.Trimesh(np.vstack(v), np.vstack(f), process=False))
    D = globe()
    out = np.ones((len(X), len(D)), bool)
    for k, w in enumerate(D):
        o = X + (R[:, None] + .1 * MM) * w                      # (from the tube's own surface on)
        t, r, p = ray.intersects_id(o, np.tile(w, (len(X), 1)), multiple_hits=False, return_locations=True)
        met = np.linalg.norm(p - o[r], axis=1) < SKY
        out[r[met if own is None else met & (of[t] != own[r])], k] = False
    return out


def under_skin(name, X, R, line, parts, muscles, bones):
    """(whether each station runs under the skin, its way out)"""
    D, own = globe(), lib.parts_of(os.path.join(lib.ROOT, 'models', name, f'{name}_full.glb'))
    mine = soft([f'{name}_muscles', 'pelvic_muscles'][:1 + (name == 'lower_limb')])
    tubes = {pid: d for folder, stem in lib.layers_of(name) for pid, d in lib.parts_of(os.path.join(lib.ROOT, 'models', folder, f'{stem}_full.glb')).items()}
    ok = free(X, R, [*mine.values(), *(d for b, d in bones.items() if b in own)])
    ok &= free(X, R, list(tubes.values()), np.array([list(tubes).index(p) for p in parts])[line])
    chest = np.array([not re.fullmatch(ARM_ITSELF, p) for p in parts])[line] if name == 'upper_limb' else np.zeros(len(X), bool)
    if chest.any():
        ok[chest] &= free(X[chest], R[chest], [*(d for p, d in muscles.items() if p not in mine), *(d for b, d in bones.items() if b not in own)])
    way = ok @ D
    way /= np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
    round_ = way @ D.T > ROUND
    return (ok & round_).sum(axis=1) >= FREE * np.maximum(round_.sum(axis=1), 1), way


def ways_out(way, sky, X, line):
    """The way out for every station: evened out along each line, and where a station has none (it lies deep) that of the
    next ones of its line that have."""
    out = np.zeros_like(way)
    for l in np.unique(line):
        i = np.flatnonzero(line == l)
        if not sky[i].any():
            continue
        a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X[i], axis=0), axis=1))]
        w = way[i] / np.maximum(np.linalg.norm(way[i], axis=1), 1e-9)[:, None]
        k = np.exp(-((a[:, None] - a[None]) / EVEN) ** 2 / 2) * sky[i]
        k = np.where(k.sum(axis=1, keepdims=True) > 1e-3, k, (np.abs(a[:, None] - a[None]) == np.where(sky[i], np.abs(a[:, None] - a[None]), np.inf).min(axis=1, keepdims=True)) * 1.)
        v = k @ w
        out[i] = v / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]
    return out


def first_hits(X, way, parts, reach):
    """For each station and each of these parts the first face that the way meets within reach: (how far, whether it goes into
    the part there: the way comes from outside). inf: none."""
    v, f, of, o = [], [], [], 0
    for k, d in enumerate(parts):
        v.append(d['v']); f.append(d['f'] + o); of += [k] * len(d['f']); o += len(d['v'])
    mesh = trimesh.Trimesh(np.vstack(v), np.vstack(f), process=False)
    of, ok = np.array(of), np.flatnonzero(np.linalg.norm(way, axis=1) > .5)
    t, r, p = trimesh.ray.ray_pyembree.RayMeshIntersector(mesh).intersects_id(X[ok], way[ok], multiple_hits=True, return_locations=True)
    d, into = np.linalg.norm(p - X[ok][r], axis=1), np.einsum('ij,ij->i', mesh.face_normals[t], way[ok][r]) < 0
    far, enters = np.full((len(X), len(parts)), np.inf), np.zeros((len(X), len(parts)), bool)
    for j in np.argsort(-d):
        if d[j] < reach:
            far[ok[r[j]], of[t[j]]], enters[ok[r[j]], of[t[j]]] = d[j], into[j]
    return far, enters


def runs_of(flag, line, least):
    """the stretches of at least so many stations in a row, on one line, where flag is true"""
    out = np.zeros(len(flag), bool)
    edge = np.flatnonzero(np.r_[True, (flag[1:] != flag[:-1]) | (line[1:] != line[:-1]), True])
    for a, b in zip(edge[:-1], edge[1:]):
        out[a:b] = flag[a] and b - a >= least
    return out


def rides(name, X, R, line, parts):
    """The muscles' ids, and for each station its bytes as the model holds them (the muscles counted from 1 in those ids)."""
    muscles = soft(MUSCLES[name])
    bones = lib.bones_of(name, 'full')
    at = np.zeros((len(X), WIDE), int)
    at[:, 3] = np.clip(np.rint(R / UNIT), 1, 254)
    if not muscles:
        return [], at.astype(np.uint8)
    ids = sorted(muscles)
    sky, way = under_skin(name, X, R, line, parts, muscles, bones)
    way = ways_out(way, sky, X, line)
    at[:, 4:] = np.rint(way * 127).astype(int) & 255
    far = np.full((len(X), len(ids)), np.inf)
    for i, pid in enumerate(ids):
        v, f = muscles[pid]['v'], muscles[pid]['f']
        near = np.flatnonzero(sky & np.all((X > v.min(0) - .02) & (X < v.max(0) + .02), axis=1))
        if len(near):
            far[near, i] = surf.Surf(trimesh.Trimesh(v, f, process=False)).closest(X[near])[1] - R[near]
    # what lies over the line there, and what under it (seen from the tube's upper side)
    over, into = first_hits(X + (R[:, None] + .1 * MM) * way, way, [muscles[i] for i in ids], SKY)
    if name == 'upper_limb':      # (the chest is no cover of what runs in the arm)
        arm = np.array([bool(re.fullmatch(ARM_ITSELF, p)) for p in parts])[line]
        into[np.ix_(arm, [i not in soft(['upper_limb_muscles']) for i in ids])] = False
    on = first_hits(X + R[:, None] * way, -way, [muscles[i] for i in ids], .05)
    on = on[1] & (on[0] < 2 * R[:, None] + BESIDE)
    covers = np.zeros_like(on)
    for l in np.unique(line):
        covers[line == l] = into[line == l].sum(axis=0) >= COVERED
    far[covers & ~on] = np.inf
    order = np.argsort(far, axis=1)[:, :3]
    ok = np.take_along_axis(far, order, axis=1) < BESIDE
    at[:, :3] = np.where(ok, order + 1, 0)
    bone = np.min([cKDTree(trimesh.remesh.subdivide_to_size(d['v'], d['f'], .003, max_iter=12)[0]).query(X)[0] for d in bones.values()], axis=0) - R
    first = np.r_[True, line[1:] != line[:-1]]
    end = first | np.r_[first[1:], True]
    stays = (bone < ON_BONE) | (end & ~sky) | runs_of(into.any(axis=1), line, COVERED)
    at[stays, :3] = [HELD, 0, 0]
    return ids, at.astype(np.uint8)


def runs_on(at):
    """whether each station (its bytes) runs on a muscle under the skin"""
    return (at[:, 0] != HELD) & (at[:, :3] > 0).any(axis=1)


def ties(S, at):
    """The ends of lines that lie on another line, of the parts that anything can happen to (they run on a muscle themselves,
    or start from such a part): [(end station, the two stations of the other line that it lies between, how far from the
    one to the other, turn)], and these parts."""
    part = np.array([f"{l['folder']}/{l['part']}" for l in S.lines])[S.line]
    (a, b, c, t), _ = check.starts(S, shares.side_links(S))
    turn = np.argsort(shares.in_turn(len(S.lines), S.line[a], S.line[b]))
    go = set(part[runs_on(at)])
    while True:
        more = {part[x] for x, y in zip(a, b) if part[y] in go} - go
        if not more:
            break
        go |= more
    return [(x, *((y, z, u) if y < z else (z, y, 1 - u)), int(turn[S.line[x]])) for x, y, z, u in zip(a, b, c, t) if part[x] in go], go


def of_part(ids, at, tied):
    """extras.tube.afloat of one part, from its stations' bytes and its ties"""
    use = np.unique(at[:, :3][(at[:, :3] > 0) & (at[:, :3] != HELD)])
    to = np.zeros(256, np.uint8)
    to[use], to[HELD] = np.arange(len(use)) + 1, HELD
    out = at.copy()
    out[:, :3] = to[at[:, :3]]
    return {'on': [ids[k - 1] for k in use], 'at': base64.b64encode(np.ascontiguousarray(out, np.uint8).tobytes()).decode(), 'ties': tied}


def on_line(p, x, first, last):
    """where a place lies on the line of the stations x[first : last + 1]: a station, and how far on to the next"""
    a, d = x[first:last], x[first + 1:last + 1] - x[first:last]
    u = np.clip(np.einsum('ij,ij->i', p - a, d) / np.maximum(np.einsum('ij,ij->i', d, d), 1e-18), 0, 1)
    k = int(np.linalg.norm(p - a - u[:, None] * d, axis=1).argmin())
    return round(first + k + float(u[k]), 2)


def rewrite(path, j, binc):
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binc)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A) + js)
        f.write(struct.pack('<II', len(binc), 0x004E4942) + binc)


def same(old, new):
    """Do a model's data say what they should? A muscle that was changed a little turns a way out by a little: up to 15
    degrees, and up to one station in twenty another muscle, are nothing to work it out again for."""
    if not old or old['on'] != new['on'] or [t[:2] for t in old['ties']] != [t[:2] for t in new['ties']]:
        return False
    a, b = (np.frombuffer(base64.b64decode(d['at']), np.uint8).reshape(-1, WIDE) for d in (old, new))
    if len(a) != len(b):
        return False
    u, v = (x[:, 4:].astype(np.int8).astype(float) for x in (a, b))
    turned = np.einsum('ij,ij->i', u, v) < np.cos(np.radians(15)) * np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1)
    return ((np.sort(a[:, :3]) != np.sort(b[:, :3])).any(axis=1) | turned & runs_on(b)).mean() <= .05


def work(name, write=True):
    """Works it out for one set, writes it into the models or compares it with what they hold: the parts that differ."""
    S = shares.Stations(name, {}, kept=True)
    ids, at = rides(name, S.X, S.R, S.line, [l['part'] for l in S.lines])
    tied, go = ties(S, at)
    print(f'{name}: {int(runs_on(at).sum())} of {S.n} stations run on a muscle under the skin, {int((at[:, 0] == HELD).sum())} stay on a bone or beneath something; {len(tied)} ends of lines lie on another line')
    bad = []
    for level in lib.LEVELS:
        files = {folder: os.path.join(lib.ROOT, 'models', folder, f'{stem}_{level}.glb') for folder, stem in lib.layers_of(name)}
        read = {folder: lib.read_glb(p) for folder, p in files.items()}
        # this level's stations of every part, and which of S's they are
        x, k = {}, {}
        for folder, (j, _) in read.items():
            for pid, pr in lib.nodes_of(j):
                t = (pr.get('extras') or {}).get('tube')
                if t:
                    x[folder, pid], k[folder, pid] = lib.tube_as_read(t)['x'], np.concatenate(shares.stations_at(S.of_part(folder, pid), shares.EVERY[level]))
                    if len(x[folder, pid]) != len(k[folder, pid]) or np.abs(x[folder, pid] - S.X[k[folder, pid]]).max() > .02 * MM:
                        raise SystemExit(f'{pid} ({level}): its lines are not the kept ones (tools/follow/lines)')
        own = {}
        for a, b, c, u, turn in tied:
            (f, p), (g, q) = ((S.lines[S.line[s]]['folder'], S.lines[S.line[s]]['part']) for s in (a, b))
            on = np.flatnonzero(S.line[k[g, q]] == S.line[b])
            own.setdefault((f, p), []).append([int(np.flatnonzero(k[f, p] == a)[0]), '' if (f, p) == (g, q) else q, on_line((1 - u) * S.X[b] + u * S.X[c], x[g, q], on[0], on[-1]), turn])
        for folder, (j, binc) in read.items():
            n = 0
            for pid, pr in lib.nodes_of(j):
                t = (pr.get('extras') or {}).get('tube')
                if not t:
                    continue
                new = of_part(ids, at[k[folder, pid]], own.get((folder, pid), [])) if f'{folder}/{pid}' in go else None
                if not (same(t.get('afloat'), new) if new else 'afloat' not in t):
                    bad.append(f'{pid} ({level})')
                t.pop('afloat', None)
                if new:
                    t['afloat'] = new
                    n += 1
            if write:
                rewrite(files[folder], j, binc)
                print(f'{folder} ({level}): {n} parts')
    if write:
        for folder, _ in lib.layers_of(name):
            lib.note_sizes(folder)
    return bad


def main():
    write, names = '--check' not in sys.argv, [a for a in sys.argv[1:] if a in lib.SETS] or [s for s in lib.SETS if MUSCLES[s]]
    bad = [b for name in names for b in work(name, write)]
    if not write:
        for b in bad[:10]:
            print('  ', b, 'says something else: run tools/follow/afloat.py')
        print(f'AFLOAT: {"FAIL" if bad else "PASS"} ({len(bad)} parts whose models say something else)')
        sys.exit(bool(bad))


if __name__ == '__main__':
    main()
