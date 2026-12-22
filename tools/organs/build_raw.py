"""Step 6: every piece of the organ layer, at its detailed level, in the form the shared model steps read
(tools/muscles: WORK/raw.npz and raw_report.json for run_all.sh; one work folder per member).

Pieces come from heart.py + room.py, airway.py, pericardium.py and pleura.py (WORK/*.npz) and straight from
Z-Anatomy (lung lobes, thymus, oesophagus). Here:
  - the oesophagus is cut under the cricoid cartilage (its start) and at the superior thoracic aperture into its
    neck and chest part (borders.py), each cut closed;
  - what lies against the pericardium is settled on it: a lung, a bronchus or the oesophagus that touches or
    dips into the sac has its surface there moved out to CLEAR off it (the source organs touch the heart with no
    room left for the sac), the move spread a few millimetres round so that a hollow wall keeps its thickness;
  - the thymus, which sinks into the heart in both source models, is moved forward onto the pericardium and the
    great vessels behind it (room.drape; its outline seen from the front is kept);
  - every piece is brought down to its triangle count in pieces.py (Blender's collapse decimate).

Run: /tmp/bvenv/bin/python -I tools/organs/build_raw.py [WORK]
Out: /tmp/thorax_organs_build/raw.npz, /tmp/neck_organs_build/raw.npz (+ raw_report.json), WORK/raw_report.json"""
import sys, os, json
import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import borders  # noqa: E402
import sdf  # noqa: E402
from meshops import cut, decimate  # noqa: E402
from pieces import of_member  # noqa: E402
import room  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_src  # noqa: E402

WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
OUT = {'thorax': '/tmp/thorax_organs_build', 'neck': '/tmp/neck_organs_build'}
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
# how far outside the pericardium a neighbour's surface is kept (metres): the lungs leave room for the pleura
CLEAR_LUNG, CLEAR = 0.0012, 0.0004
SPREAD = 0.004            # a move fades out over this distance round the points that had to move
THYMUS_CLEAR = 0.0005     # the thymus above the pericardium and great vessels, and behind the breastbone
THYMUS_ON = ['Ascending aorta', 'Aortic arch', 'Superior vena cava', 'Left brachiocephalic vein', 'Right brachiocephalic vein', 'Brachiocephalic trunk']
THYMUS_BEHIND = [('models/thorax/thorax_full.glb', ('manubrium', 'sternum_body', 'cartilage.costal_', 'rib_')),
                 ('models/thorax_muscles/muscles_full.glb', ('muscle.transversus_thoracis',))]


def settle(v, peri, clear):
    """Move the points nearer than `clear` to the pericardium (or inside it) out to that distance; the points
    round them follow, less with distance (so a tube's inner wall moves with its outer wall)."""
    at = sdf.signed_closest(*peri)
    moved, far = 0, 0.0
    for _ in range(3):
        S, N = at(v)
        need = clear - S
        bad = np.flatnonzero(need > 1e-6)
        if not len(bad):
            break
        tree = cKDTree(v[bad])
        step = np.zeros_like(v)
        for i, near in enumerate(tree.query_ball_point(v, SPREAD)):
            if near:
                near = np.asarray(near)
                d = np.linalg.norm(v[bad[near]] - v[i], axis=1)
                w = need[bad[near]] * (1 - (d / SPREAD) ** 2) ** 2
                k = int(np.argmax(w))
                step[i] = w[k] * N[bad[near[k]]]
        v = v + step
        moved = max(moved, int((np.linalg.norm(step, axis=1) > 1e-6).sum())); far = max(far, float(need.max()))
    left = float((clear - at(v)[0]).max())
    return v, {'points_moved': moved, 'furthest_mm': round(far * 1000, 2), 'short_of_clear_mm': round(max(left, 0) * 1000, 2)}


def thymus_fit(parts, peri):
    """the thymus lobes moved forward onto the pericardium and the great vessels (room.drape)"""
    curves = json.load(open(os.path.join(WORK, 'src', '_curves.json')))
    on = [room.samples(*peri, 0.00025)] + [room.tube_samples(l, 0.00025) for n in THYMUS_ON for l in curves[n]['lines']]
    wall = []
    for path, starts in THYMUS_BEHIND:
        for name, g in trimesh.load(os.path.join(ROOT, path), process=False).geometry.items():
            if name.startswith(starts):
                wall.append(room.samples(np.asarray(g.vertices), np.asarray(g.faces), 0.00025))
    on, wall = np.concatenate(on), np.concatenate(wall)
    out, rep = [], []
    for v, f in parts:
        box = lambda p: p[(p[:, 0] > v[:, 0].min() - 0.01) & (p[:, 0] < v[:, 0].max() + 0.01) & (p[:, 1] > v[:, 1].min() - 0.01) & (p[:, 1] < v[:, 1].max() + 0.01)]  # noqa: E731
        w, r = room.drape(v, f, box(on), box(wall), THYMUS_CLEAR)
        S = sdf.signed_closest(*peri)(w)[0]
        r['nearest_to_pericardium_mm'] = round(float(S.min()) * 1000, 2)
        out.append((w, f)); rep.append(r)
    return out, rep


_npz = {}


def stored(kind):
    if kind not in _npz:
        path = os.path.join(WORK, ('heart_fit' if kind == 'heart' else kind) + '.npz')     # (the heart as room.py fitted it)
        _npz[kind] = np.load(path) if os.path.exists(path) else None
    return _npz[kind]


def oesophagus():
    v, f, _ = load_src('Oesophagus', WORK)
    v, f = cut(v, f, (0, borders.cricoid_lower(), 0), (0, 1, 0))
    a, n, _ = borders.inlet_plane()
    return {'thoracic': cut(v, f, a, n), 'cervical': cut(v, f, a, -n)}


peri = stored('pericardium')
peri = (np.ascontiguousarray(peri['pericardium__v'], dtype=np.float64), np.ascontiguousarray(peri['pericardium__f'], dtype=np.int64)) if peri is not None else None
eso = None
report = {}
for member, folder in OUT.items():
    os.makedirs(folder, exist_ok=True)
    out, rep = {}, {}
    for pid, _, src, target in of_member(member):
        kind, name = src.split(':', 1)
        if kind == 'za':
            parts = [load_src(n, WORK)[:2] for n in name.split('+')]
        elif kind == 'oesophagus':
            eso = eso or oesophagus()
            parts = [eso[name]]
        else:
            d = stored(kind)
            if d is None:
                raise SystemExit(f'{pid}: {kind}.npz is missing in {WORK} (run tools/organs/{kind}.py first)')
            parts = [(d[name + '__v'].astype(np.float64), d[name + '__f'].astype(np.int64))]
        total = sum(len(f) for _, f in parts)
        fitted = None
        if peri is not None and name.endswith('thymus'):
            parts, fitted = thymus_fit(parts, peri)
        vs, fs, off, info = [], [], 0, []
        for i, (v, f) in enumerate(parts):
            moved = None
            if peri is not None and kind not in ('heart', 'pericardium', 'pleura'):
                v, moved = settle(v, peri, CLEAR_LUNG if 'lung' in name else CLEAR)
            v, f = decimate(v, f, int(round(target * len(f) / total)))
            vs.append(v); fs.append(f + off); off += len(v)
            info.append({'object': src, 'vertices': int(len(v)), 'triangles': int(len(f)), **({'off_pericardium': moved} if moved else {}),
                         **({'moved_forward': fitted[i]} if fitted else {})})
        out[pid + '__v'] = np.concatenate(vs); out[pid + '__f'] = np.concatenate(fs).astype(np.int32)
        rep[pid] = info
        print(pid, [(i['triangles'], i.get('off_pericardium'), i.get('moved_forward')) for i in info], flush=True)
    np.savez_compressed(os.path.join(folder, 'raw.npz'), **out)
    json.dump(rep, open(os.path.join(folder, 'raw_report.json'), 'w'), indent=1)
    report[member] = rep
json.dump(report, open(os.path.join(WORK, 'raw_report.json'), 'w'), indent=1)
print('written', OUT)
