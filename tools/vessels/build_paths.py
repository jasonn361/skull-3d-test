"""Step 2: vessel centre lines -> tubes, written as tools/muscles' raw.npz so the shared steps (decimate, bake, GLBs,
checks) run on them unchanged (run_all.sh reuses WORK/raw.npz unless FORCE_EXTRACT is set).

1. Paths: Z-Anatomy's own centre lines (tools/vessels/dump_za.py), as drawn there. Where Z-Anatomy's object does not
   end where the textbook's vessel ends, a piece names the stretch it means (nothing is redrawn):
   - "<object>#0,1" = only those lines of the object. Z-Anatomy's "Superior medial genicular artery" also holds the
     descending genicular artery (its two lines that leave the femoral artery at the adductor hiatus);
   - "<object>#0<Other" = line 0 from its start to where the object Other meets it, "<object>#0>Other" = from there to
     its end. Z-Anatomy's "Popliteal artery" runs on past the origin of the anterior tibial artery, to where the
     fibular artery leaves: that last stretch is the posterior tibial artery. Other may name one end of one of its
     lines: "Other#1^" = where its line 1 starts, "Other#1$" = where it ends;
   - "<object>#0<@x,y,z" = the same, cut at the point of the finished line nearest to (x, y, z) metres, where the
     textbook gives a vessel another name at a landmark and not at a branch (the axillary artery at the lower border of
     pectoralis major). "<object>#0>A<B" = the stretch between A and B;
   - "a+b" = the stretches end to end, drawn as one tube.
2. Thickness: Z-Anatomy gives every vessel its own radius along its length. It is kept, except
   - where two independent measurement studies agree on a vessel's diameter at a level (SIZES in sizes_<region>.py,
     sources beside each entry): there the tube gets that diameter, interpolated along the height between levels
     (ALONG: between shares of the line's length, for a vessel that does not simply run up or down);
   - at the start of a side branch, where Z-Anatomy flares the branch out to the width of its parent: the branch
     is held to its own measured size (CAP in sizes_<region>.py).
   The sizes are written into Z-Anatomy's lines before anything else reads them (resize), so step 3 rests the tube
   that is drawn on the bones, not the wider one of the source. A branch whose start the thinner parent no longer
   reaches is carried on to the parent's centre line (REACH in sizes_<region>.py).
3. Every vessel runs in the layer the textbook gives it (planes.py): a stretch Z-Anatomy has in another layer is led
   along its textbook course (routes_<region>.py), and every line is moved, no further than needed, out of the bones, the
   muscles it only passes, the nerves and the other vessels; the ends that sit on it follow. raw_report.json lists what
   was moved and how far.
4. Vessels Z-Anatomy lacks, or runs on the wrong side of a bone, are drawn from their textbook course, placed on this
   model's own bones, muscles and ligaments: "built:<name>", from routes_<region>.py (DRAWN) or from built.py.

Run: /tmp/bvenv/bin/python -I tools/vessels/build_paths.py [ZA_LINES_JSON] [WORKDIR]
     (LAYER=vessel REGION=lower_limb in the environment, as for tools/muscles)
Out: WORKDIR/raw.npz (<part>__v, <part>__f), WORKDIR/raw_report.json (per part: its pieces, in vertex order; under
     "_moved": the lines planes.py moved), WORKDIR/lines.json (per part: per piece: polylines [x, y, z, r]) for the
     landmark tool and the checks."""
import importlib, sys, os, json, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'muscles'))
sys.path.insert(0, HERE)
from config import PARTS, WORK as WORK_DEFAULT, REGION  # noqa: E402
import planes  # noqa: E402
from clear import objects_of  # noqa: E402
from planes import KEY  # noqa: E402
sizes = importlib.import_module(f'sizes_{KEY[REGION]}')

args = [a for a in sys.argv[1:] if not a.startswith('-')]
ZA = args[0] if args else '/tmp/vessels_za_lines.json'
WORK = args[1] if len(args) > 1 else WORK_DEFAULT
os.makedirs(WORK, exist_ok=True)
za = json.load(open(ZA))
if REGION == 'upper_limb':
    import wrist
    wrist.lines(za)  # (the source's hand stands beside its place)
PIECES = [name for _, pieces in PARTS for name in pieces]
SETTLED = False      # (planes.settled() has put the lines in their places)

MIN_R = 0.0003   # the thinnest tube drawn (0.6 mm thick): Z-Anatomy's finest twigs end at 0.4 mm


def profiled(knots, level, own):
    """The radius at every level: knots [(level, diameter in mm or None = its own), ...] in rising or falling order, straight
    between them and as the last one beyond them."""
    if knots[0][0] > knots[-1][0]:
        knots = knots[::-1]
    at = np.array([k for k, _ in knots], dtype=float)
    r = np.array([own if d is None else np.full(len(own), d / 2000) for _, d in knots])
    j = np.clip(np.searchsorted(at, level, side='right') - 1, 0, len(at) - 2)
    t = np.clip((level - at[j]) / np.maximum(at[j + 1] - at[j], 1e-9), 0, 1)
    n = np.arange(len(own))
    return (1 - t) * r[j, n] + t * r[j + 1, n]


def measured(a, prof=None, cap=None, along=None):
    """Points [x, y, z, r] with a profile of sizes by height (SIZES) or by the share of the line's length (ALONG) and a
    widest size (CAP) applied."""
    a = np.array(a, dtype=float)
    if along:
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1))])
        a[:, 3] = profiled(along, s / s[-1], a[:, 3].copy())
    if prof:
        a[:, 3] = profiled(prof, a[:, 1], a[:, 3].copy())
    if cap is not None:
        a[:, 3] = np.minimum(a[:, 3], cap / 2000)
    return a


def floored(line):
    a = np.array(line, dtype=float)
    a[:, 3] = np.maximum(a[:, 3], MIN_R)
    return a


# ------------------------------------------------------------------ tubes (as tools/nerves/build_paths.py makes them)
def spline(ctrl, step=0.002):
    """Catmull-Rom through the control points, sampled about every `step` metres."""
    P = np.asarray(ctrl, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return np.array(out)


def resample(a):
    pts = [a[0]]
    for p in a[1:]:
        step = float(np.clip(3 * p[3], 0.0015, 0.005))
        if np.linalg.norm(p[:3] - pts[-1][:3]) >= step:
            pts.append(p)
    if np.linalg.norm(a[-1][:3] - pts[-1][:3]) > 1e-6:
        if len(pts) > 1 and np.linalg.norm(a[-1][:3] - pts[-1][:3]) < 0.0008:
            pts[-1] = a[-1]
        else:
            pts.append(a[-1])
    out = [pts[0]]   # long straight gaps get in-between rings (every <= 6 mm), so landmarks can be painted along them
    for p, q in zip(pts[:-1], pts[1:]):
        n = int(np.ceil(np.linalg.norm(q[:3] - p[:3]) / 0.006))
        out += [(1 - t) * p + t * q for t in np.linspace(0, 1, max(n, 1) + 1)[1:]]
    return np.array(out)


def tube(a):
    a = resample(np.asarray(a, float))
    P, R = a[:, :3], a[:, 3]
    if len(P) < 2:
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    sides = 8 if R.max() < 0.001 else 12 if R.max() < 0.003 else 16     # (rounder where the vessel is wide)
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-12)[:, None]
    ref = np.array([0, 0, 1.0]) if abs(T[0] @ [0, 0, 1]) < 0.9 else np.array([1.0, 0, 0])
    N = [np.cross(T[0], ref)]
    N[0] /= np.linalg.norm(N[0])
    for i in range(1, len(P)):   # parallel transport
        n = N[-1] - (N[-1] @ T[i]) * T[i]
        N.append(n / max(np.linalg.norm(n), 1e-12))
    N = np.array(N)
    B = np.cross(T, N)
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    V = (P[:, None, :] + R[:, None, None] * (np.cos(ang)[None, :, None] * N[:, None, :] + np.sin(ang)[None, :, None] * B[:, None, :])).reshape(-1, 3)
    F = []
    for i in range(len(P) - 1):
        for j in range(sides):
            a0, a1 = i * sides + j, i * sides + (j + 1) % sides
            b0, b1 = a0 + sides, a1 + sides
            F += [[a0, b1, b0], [a0, a1, b1]]
    c0, c1 = len(V), len(V) + 1   # caps
    V = np.vstack([V, P[0], P[-1]])
    last = (len(P) - 1) * sides
    for j in range(sides):
        F.append([c0, (j + 1) % sides, j])
        F.append([c1, last + j, last + (j + 1) % sides])
    return V, np.array(F, int)


def meeting(line, other):
    """Index of the point of `line` that an end of the object `other` (or of its lines "#k,...") lies on; "#k^" names
    the start of line k alone, "#k$" its end. "@x,y,z": the point nearest to that place."""
    if other.startswith('@'):
        d = np.linalg.norm(np.asarray(line, float)[:, :3] - np.array([float(v) for v in other[1:].split(',')]), axis=1)
        if d.min() > 0.005 and SETTLED:
            raise SystemExit(f'{other} is {d.min() * 1000:.1f} mm away from the line it should cut')
        return int(d.argmin())
    obj, _, pick = other.partition('#')
    which = {'^': (0,), '$': (-1,)}.get(pick[-1:], (0, -1))
    pick = pick.rstrip('^$')
    src = za[obj]['lines']
    ends = np.array([src[int(k)][i][:3] for k in (pick.split(',') if pick else range(len(src))) for i in which], float)
    d = np.linalg.norm(np.asarray(line, float)[:, None, :3] - ends[None], axis=2)
    if d.min() > 0.003:
        raise SystemExit(f'{other} does not meet the line it should cut (nearest end {d.min() * 1000:.1f} mm away)')
    return int(d.min(axis=1).argmin())


def span(spec):
    """(object, line number, first point, one past the last point) of the stretch a piece names."""
    head, *cuts = re.split('([<>])', spec)                   # ("Object#0>A<B" -> "Object#0", ">", "A", "<", "B")
    obj, _, pick = head.partition('#')
    k = int(pick or 0)
    line = np.asarray(za[obj]['lines'][k], float)
    i0, i1 = 0, len(line)
    for op, other in zip(cuts[::2], cuts[1::2]):
        i = meeting(line, other)
        i0, i1 = (i0, i + 1) if op == '<' else (i, i1)
    return obj, k, i0, i1


def stretch(spec):
    """One line of an object, whole or cut at the point where another object meets it (see the top of this file)."""
    obj, k, i0, i1 = span(spec)
    line = np.asarray(za[obj]['lines'][k][i0:i1], float)
    if len(line) < 2:
        raise SystemExit(f'{spec}: nothing left of the line')
    return line


def joined(spec):
    """"a+b+...": the stretches end to end as one line; a stretch is turned round where that is how it connects."""
    out = None
    for part in spec.split('+'):
        nxt = stretch(part)
        if out is None:
            out = nxt
            continue
        ways = [(out, nxt), (out, nxt[::-1]), (out[::-1], nxt), (out[::-1], nxt[::-1])]
        gap, a, b = min(((np.linalg.norm(a[-1, :3] - b[0, :3]), a, b) for a, b in ways), key=lambda w: w[0])
        if gap > 0.002:
            raise SystemExit(f'{spec}: {part} does not continue the line (gap {gap * 1000:.1f} mm)')
        out = np.vstack([a, b[1:] if gap < 1e-4 else b])
    return out


def spans(name):
    """Every stretch of Z-Anatomy's lines that a piece draws, and which of them carry the piece's profile of sizes."""
    if any(c in name for c in '<>+'):
        out = [span(part) for part in name.split('+')]
        return out, set(range(len(out)))
    obj, _, pick = name.partition('#')
    src = za[obj]['lines']
    keep = [int(k) for k in pick.split(',')] if pick else list(range(len(src)))
    km = max(keep, key=lambda k: len(src[k]))      # (the object's main, longest line)
    return [(obj, k, 0, len(src[k])) for k in keep], {keep.index(km)}


def resize():
    """Writes the measured sizes (sizes_<region>.py) into Z-Anatomy's lines. They are given for the pieces the parts are
    made of, or for an object whose line several parts share."""
    along = getattr(sizes, 'ALONG', {})
    keys = list(dict.fromkeys([*sizes.SIZES, *along, *sizes.CAP]))
    missing = [n for n in keys if n not in PIECES and n not in objects_of(PARTS)]
    if missing:
        raise SystemExit(f'sizes_{KEY[REGION]}.py names pieces that no part uses: {missing}')
    for name in keys:
        found, main = spans(name)
        for n, (obj, k, i0, i1) in enumerate(found):
            prof, share = (sizes.SIZES.get(name), along.get(name)) if n in main else (None, None)
            a = measured(za[obj]['lines'][k][i0:i1], prof, sizes.CAP.get(name), share)
            for i, r in zip(range(i0, i1), a[:, 3]):
                za[obj]['lines'][k][i][3] = float(r)


def reach():
    """A branch whose first point lay on the surface of its wider parent in Z-Anatomy is carried on to the parent's
    centre line, where the measured parent is too thin to reach it (REACH: piece -> the object it leaves)."""
    for name, host in sizes.REACH.items():
        found, _ = spans(name)
        H = np.vstack([np.asarray(l, float)[:, :3] for l in za[host]['lines'] if len(l) > 1])
        seg = np.concatenate([np.linspace(p, q, 12, endpoint=False) for l in za[host]['lines'] if len(l) > 1
                              for p, q in zip(np.asarray(l, float)[:-1, :3], np.asarray(l, float)[1:, :3])] + [H[-1:]])
        for obj, k, i0, i1 in found:
            line = za[obj]['lines'][k]
            ends = [(float(np.linalg.norm(seg - np.asarray(line[i][:3]), axis=1).min()), i) for i in (0, len(line) - 1)]
            d, i = min(ends)
            if d > 0.008:
                raise SystemExit(f'{name}: no end near {host} ({d * 1000:.1f} mm)')
            if d < 1e-4:
                continue
            foot = seg[np.linalg.norm(seg - np.asarray(line[i][:3]), axis=1).argmin()]
            point = [float(foot[0]), float(foot[1]), float(foot[2]), float(line[i][3])]
            if i == 0:
                line.insert(0, point)
            else:
                line.append(point)


resize()
reach()
za, MOVED = planes.settled(za, objects_of(PARTS), REGION, WORK)            # (everything below reads the moved lines)
SETTLED = True

if any(x.startswith('built:') and x not in za for x in PIECES):            # (those of routes_<region>.py DRAWN are in za now)
    import built
    BUILT = built.lines(za, REGION, None, spline)
else:
    BUILT = {}

if __name__ == '__main__':
    raw, report, lines_out = {}, {}, {}
    for pid, pieces in PARTS:
        vs, fs, off, info, plines = [], [], 0, [], {}
        for name in pieces:
            if name.startswith('built:') and name.partition('#')[0] not in za:
                ls = BUILT[name[6:]]
                source = [[name]] * len(ls)
            elif any(c in name for c in '<>+'):
                ls = [floored(joined(name))]
                source = [['{}#{}'.format(*span(part)[:2]) for part in name.split('+')]]
            else:
                # "<object>#1,2": only those lines of the object (Z-Anatomy's order), where one object holds two vessels
                obj, _, pick = name.partition('#')
                src = za[obj]['lines']
                keep = [int(k) for k in pick.split(',')] if pick else list(range(len(src)))
                km = max(keep, key=lambda k: len(src[k]))
                order = [k for k in [km] + [k for k in keep if k != km] if len(src[k]) > 1]
                ls = [floored(src[k]) for k in order]
                source = [[f'{obj}#{k}'] for k in order]
            plines[name] = [np.round(np.asarray(l), 6).tolist() for l in ls]
            n0 = t0 = 0
            for l in ls:
                v, f = tube(l)
                vs.append(v); fs.append(f + off); off += len(v); n0 += len(v); t0 += len(f)
            info.append({'object': name, 'vertices': int(n0), 'triangles': int(t0), 'lines': len(ls), 'from': source,
                         'built': name.startswith('built:'), 'sized': name in sizes.SIZES or name in getattr(sizes, 'ALONG', {}), 'capped': name in sizes.CAP})
        raw[pid + '__v'] = np.concatenate(vs)
        raw[pid + '__f'] = np.concatenate(fs).astype(np.int32)
        report[pid] = info
        lines_out[pid] = plines
    np.savez_compressed(os.path.join(WORK, 'raw.npz'), **raw)
    report['_moved'] = MOVED
    json.dump(report, open(os.path.join(WORK, 'raw_report.json'), 'w'), indent=1)
    json.dump(lines_out, open(os.path.join(WORK, 'lines.json'), 'w'))
    print('parts', len(PARTS), 'triangles', sum(len(raw[p + '__f']) for p, _ in PARTS), '->', WORK)
