"""Step 2: nerve centre lines -> tubes, written as tools/muscles' raw.npz so the shared steps (decimate, bake, GLBs,
checks) run on them unchanged (run_all.sh reuses WORK/raw.npz unless FORCE_EXTRACT is set).

1. Paths: Z-Anatomy's own centre lines (tools/nerves/dump_za.py). In a region with a routes_<region>.py here, every
   nerve then runs in the layer the textbook gives it: a stretch Z-Anatomy has in another layer is led along its
   textbook course, and every line is moved, no further than needed, out of the bones, the muscles it only passes and the
   other nerves (tools/vessels/planes.py, the same tool the vessels use; raw_report.json "_moved" lists what was moved).
2. Thickness: Z-Anatomy draws most nerves 1 mm thick. Where two independent ultrasound reference studies agree on
   a nerve's cross-sectional area (CSA) at a level, the tube there gets the round diameter of that area,
   d = 2 sqrt(CSA / pi) (PROFILE, sources beside each entry); between levels it is interpolated along the height,
   and above a nerve's first level (its roots) Z-Anatomy's own radius is kept. Everything else keeps Z-Anatomy's.
3. Nerves Z-Anatomy lacks are drawn from their textbook course ("built:<id>"), placed on this model's own bones and
   muscles, at Z-Anatomy's usual small-nerve thickness (1 mm): the leg's and the trunk's in routes_leg.py and
   routes_trunk.py (DRAWN; trunk_build.py mirrors the trunk's), the others in arm_build.py and head_build.py.

Run: /tmp/bvenv/bin/python -I tools/nerves/build_paths.py [ZA_LINES_JSON] [WORKDIR]
Out: WORKDIR/raw.npz (<part>__v, <part>__f), WORKDIR/raw_report.json (per part: its pieces, in vertex order),
     WORKDIR/lines.json (per part: per piece: polylines [x, y, z, r]) for the landmark tool."""
import sys, os, json, math
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'muscles'))
from config import PARTS, WORK as WORK_DEFAULT  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith('-')]
ZA = args[0] if args else '/tmp/nerves_za_lines.json'
WORK = args[1] if len(args) > 1 else WORK_DEFAULT
os.makedirs(WORK, exist_ok=True)
za = json.load(open(ZA))


def d_of(csa_mm2):
    return 2 * math.sqrt(csa_mm2 / math.pi)


# Measured sizes (mean CSA, healthy adults). Sources:
#   BAE  Bae & An 2022, Medicine (Baltimore), lower-extremity nerve CSA reference values (PMC9239665)
#   CAR  Estimation of ultrasound reference values for the lower limb peripheral nerves in adults (PMC5895347)
#   CHEN Chen et al. 2018, J Med Ultrasound, sciatic nerve reference values (PMC6029205)
#   RUSU Rusu, Curcean & Dudea 2020, Med Pharm Rep, femoral and sciatic nerves by US and MRI (PMC7664720)
# (height y in metres on this model, diameter in mm; None = Z-Anatomy's own radius at that height)
PROFILE = {
    # sciatic: 52.7 (CHEN, gluteal sulcus) ~ 53.6 (RUSU, ischial tuberosity) -> 8.2 mm; 44.4 (CHEN, mid thigh) ~ 51.9 (BAE, distal thigh)
    # -> the smaller, 7.5 mm, at the bifurcation
    'Sciatic nerve.r': [(0.900, None), (0.880, d_of(53)), (0.700, d_of(53)), (0.560, d_of(44.4))],
    # tibial: popliteal fossa 19 (CAR) ~ 24.7 (BAE) -> 22; medial malleolus 12.7 (CAR) ~ 15.6 (BAE) -> 14
    'Tibial nerve.r': [(0.540, d_of(22)), (0.090, d_of(14)), (0.050, None)],
    # common fibular: popliteal fossa 9.5 (CAR) ~ 11.4 (BAE); fibular head 8.9 (CAR) ~ 12.5 (BAE) -> 10.5
    'Common fibular nerve.r': [(0.540, d_of(10.5)), (0.385, d_of(10.5))],
    # femoral: 29.3 (BAE, inguinal) ~ 24.8 MRI / 26.3 US (RUSU, between psoas and iliacus) -> 27, from the psoas to the
    # inguinal ligament; it splits into its branches just below, so the stem tapers to Z-Anatomy's 2 mm there
    'Femoral nerve.r': [(1.060, None), (1.000, d_of(27)), (0.885, d_of(27)), (0.800, 2.0)],
    # sural: distal leg 3.5 (CAR) ~ 3.3 distal calf / 3.8 ankle (BAE) -> 3.5; along the outer border of the foot it narrows to
    # its last branches
    'Sural nerve.r': [(0.400, d_of(3.5)), (0.045, d_of(3.5)), (0.029, None)],
}
# Arm (male means, healthy adults): BAE21 Bae & An 2021, Medicine 100(18):e25812, upper-extremity nerve CSA (PMC8104199);
#   LT24 Cross-sectional area and echogenicity reference values ... Lithuanian population, 2024 (PMC11241269, men).
PROFILE.update({
    # median: upper arm 9.34 (BAE21) ~ 8.70 (LT24) -> 9.0; forearm 6.31 ~ 5.29 -> 5.8; wrist 9.33 ~ 8.15 -> 8.7
    'Median nerve.r': [(1.370, d_of(9.0)), (1.110, d_of(9.0)), (1.020, d_of(5.8)), (0.920, d_of(5.8)), (0.865, d_of(8.7)), (0.845, None)],
    # ulnar: upper arm 6.37 ~ 5.40 -> 5.9; elbow 7.31 ~ 6.51 -> 6.9; wrist 5.09 ~ 4.70 -> 4.9 (forearm: the two differ, not used)
    'Ulnar nerve.r': [(1.370, d_of(5.9)), (1.200, d_of(5.9)), (1.110, d_of(6.9)), (0.870, d_of(4.9)), (0.850, None)],
})
THIN = 0.0005   # Z-Anatomy's usual small-nerve radius (1 mm thick)
REGION = os.environ.get('REGION', 'lower_limb')
SIZED = set()   # the nerves whose lines carry their measured sizes already


def profiled(name, line, k):
    a = np.array(line, dtype=float)
    if k != 0 or name not in PROFILE or name in SIZED:   # (k: 0 = the object's main, longest line)
        return a
    prof = PROFILE[name]
    ys = [y for y, _ in prof]
    out = a.copy()
    for i, (x, y, z, r) in enumerate(a):
        if y > ys[0]:
            continue
        if y <= ys[-1]:
            d = prof[-1][1]
            out[i, 3] = r if d is None else d / 2000
            continue
        j = next(j for j in range(len(prof) - 1) if ys[j] >= y >= ys[j + 1])
        (y0, d0), (y1, d1) = prof[j], prof[j + 1]
        r0 = r if d0 is None else d0 / 2000
        r1 = r if d1 is None else d1 / 2000
        t = (y0 - y) / (y0 - y1)
        out[i, 3] = (1 - t) * r0 + t * r1
    return out


def main_line(name):
    """Which of an object's lines is the nerve itself: the longest."""
    return max(range(len(za[name]['lines'])), key=lambda k: len(za[name]['lines'][k]))


def sources(piece):
    """What a part's piece is made of: the source objects, each with the numbers of its lines (None: all of them).
    "Object" = all its lines, "Object#0,1" = only these, "a+b" = the lines of two objects under one name."""
    out = []
    for one in piece.split('+'):
        obj, _, only = one.partition('#')
        out.append((obj, {int(k) for k in only.split(',')} if only else None))
    return out


def takes(piece, obj, k):
    return any(o == obj and (only is None or k in only) for o, only in sources(piece))


MOVED = {}
sys.path.insert(0, os.path.join(HERE, '..', 'vessels'))
import clear, planes  # noqa: E402,E401
if os.path.exists(planes.routes_path(REGION)):   # (the measured sizes first, so that the tube that is drawn finds its place)
    pieces = [n for _, ps in PARTS for n in ps]
    for name in clear.objects_of(PARTS):
        km = main_line(name)
        za[name]['lines'] = [profiled(name, l, 0 if k == km else 1).tolist() if any(takes(n, name, k) for n in pieces) else []
                             for k, l in enumerate(za[name]['lines'])]
        SIZED.add(name)
    za, MOVED = planes.settled(za, clear.objects_of(PARTS), REGION, WORK)


# ------------------------------------------------------------------ the model's own bones and muscles
def glb(path):
    sc = trimesh.load(os.path.join(ROOT, path), process=False)
    return {n: g for n, g in sc.geometry.items()}


if REGION == 'upper_limb':
    MUS = glb(os.environ.get('ARM_MUSCLES', 'models/upper_limb_muscles/muscles_full.glb'))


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


def with_r(pts, r=THIN):
    return np.concatenate([pts, np.full((len(pts), 1), r)], 1)


if REGION == 'lower_limb':                       # (its drawn nerves: routes_leg.py DRAWN, in za already)
    BUILT = {}
elif REGION == 'upper_limb':
    sys.path.insert(0, HERE)
    import arm_build
    BUILT = arm_build.built(za, sys.modules[__name__], MUS)
elif REGION == 'head':
    sys.path.insert(0, HERE)
    import head_build
    BUILT = head_build.built(za, sys.modules[__name__])
else:
    sys.path.insert(0, HERE)
    import trunk_build
    BUILT = trunk_build.built(za, sys.modules[__name__])


# ------------------------------------------------------------------ tubes
def resample(a):
    pts = [a[0]]
    for p in a[1:]:
        step = float(np.clip(4 * p[3], 0.0015, 0.005))
        if np.linalg.norm(p[:3] - pts[-1][:3]) >= step:
            pts.append(p)
    if np.linalg.norm(a[-1][:3] - pts[-1][:3]) > 1e-6:
        pts.append(a[-1])
    out = [pts[0]]   # long straight gaps get in-between rings (every <= 6 mm), so landmarks can be painted along them
    for p, q in zip(pts[:-1], pts[1:]):
        n = int(np.ceil(np.linalg.norm(q[:3] - p[:3]) / 0.006))
        out += [(1 - t) * p + t * q for t in np.linspace(0, 1, max(n, 1) + 1)[1:]]
    return np.array(out)


def tube(a, sides=10):
    a = resample(np.asarray(a, float))
    P, R = a[:, :3], a[:, 3]
    if len(P) < 2:
        return np.zeros((0, 3)), np.zeros((0, 3), int)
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


raw, report, lines_out = {}, {}, {}
for pid, pieces in PARTS:
    vs, fs, off, info, plines = [], [], 0, [], {}
    for name in pieces:
        if name.startswith('built:') and name not in za:
            ls = BUILT[name[6:]]
            source = [[name]] * len(ls)
        else:
            ls, source = [], []
            for obj, _ in sources(name):
                km = main_line(obj)
                for k, l in enumerate(za[obj]['lines']):
                    if len(l) > 1 and takes(name, obj, k):
                        ls.append(profiled(obj, l, 0 if k == km else 1))
                        source.append([f'{obj}#{k}'])
        plines[name] = [np.round(np.asarray(l), 6).tolist() for l in ls]
        n0 = 0
        for l in ls:
            v, f = tube(l)
            vs.append(v); fs.append(f + off); off += len(v); n0 += len(v)
        info.append({'object': name, 'vertices': int(n0), 'triangles': int(sum(len(x) for x in fs[-len(ls):])),
                     'lines': len(ls), 'from': source, 'built': name.startswith('built:'), 'profiled': any(o in PROFILE for o, _ in sources(name))})
    raw[pid + '__v'] = np.concatenate(vs)
    raw[pid + '__f'] = np.concatenate(fs).astype(np.int32)
    report[pid] = info
    lines_out[pid] = plines
np.savez_compressed(os.path.join(WORK, 'raw.npz'), **raw)
report['_moved'] = MOVED
json.dump(report, open(os.path.join(WORK, 'raw_report.json'), 'w'), indent=1)
json.dump(lines_out, open(os.path.join(WORK, 'lines.json'), 'w'))
print('parts', len(PARTS), 'triangles', sum(len(raw[p + '__f']) for p, _ in PARTS), '->', WORK)
