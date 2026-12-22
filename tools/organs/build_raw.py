"""Step 10: every piece of the organ layer, at its detailed level, in the form the shared model steps read
(tools/muscles: WORK/raw.npz and raw_report.json for run_all.sh; one work folder per member).

The pieces are made by the steps before this one (WORK/*.npz: heart.py + room.py, airway.py, pericardium.py,
lungs.py, thymus.py, pleura.py). Here:
  - the oesophagus (Z-Anatomy's, as it is) is cut under the cricoid cartilage (its start) and at the superior
    thoracic aperture into its neck and chest part (borders.py), each cut closed;
  - every piece is brought down to its triangle count in pieces.py (Blender's collapse decimate), except the lung
    lobes, which stay exactly as lungs.py made them; the pleural sacs are moved off the lungs again after that
    (pleura.py, cover), wherever a lung would show through the coarser surface.

Run: /tmp/bvenv/bin/python -I tools/organs/build_raw.py [WORK]
Out: /tmp/thorax_organs_build/raw.npz, /tmp/neck_organs_build/raw.npz (+ raw_report.json), WORK/raw_report.json"""
import sys, os, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import borders  # noqa: E402
from meshops import cut, decimate  # noqa: E402
from pleura import cover  # noqa: E402
from pieces import of_member, AS_BUILT  # noqa: E402
from sources import WORK as WORK_DEFAULT, LOBES, load_src, safe  # noqa: E402

WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
OUT = {'thorax': '/tmp/thorax_organs_build', 'neck': '/tmp/neck_organs_build'}
FILE = {'heart': 'heart_fit'}                     # (the heart as room.py fitted it)
_npz = {}


def stored(name):
    if name not in _npz:
        path = os.path.join(WORK, name + '.npz')
        if not os.path.exists(path):
            raise SystemExit(f'{path} is missing: run the step that makes it first (tools/organs/README.md)')
        _npz[name] = np.load(path)
    return _npz[name]


def take(d, key):
    return d[key + '__v'].astype(np.float64), d[key + '__f'].astype(np.int64)


def lung_points(side):
    out = []
    for n in LOBES:
        if side in n:
            v, f = take(stored('lungs'), safe(n))
            out += [v, v[f].mean(1)]
    return np.concatenate(out)


def oesophagus():
    v, f, _ = load_src('Oesophagus', WORK)
    v, f = cut(v, f, (0, borders.cricoid_lower(), 0), (0, 1, 0))
    a, n, _ = borders.inlet_plane()
    return {'thoracic': cut(v, f, a, n), 'cervical': cut(v, f, a, -n)}


eso = None
report = {}
for member, folder in OUT.items():
    os.makedirs(folder, exist_ok=True)
    out, rep = {}, {}
    for pid, _, src, target in of_member(member):
        kind, name = src.split(':', 1)
        if kind == 'oesophagus':
            eso = eso or oesophagus()
            parts = [eso[name]]
        elif kind == 'pleura':
            parts = [take(stored('pleura_' + name), 'pleura')]
        elif kind == 'lungs':
            parts = [take(stored('lungs'), safe(name))]
        else:
            parts = [take(stored(FILE.get(kind, kind)), n) for n in name.split('+')]
        total = sum(len(f) for _, f in parts)
        vs, fs, off, info = [], [], 0, []
        for v, f in parts:
            if pid not in AS_BUILT:
                v, f = decimate(v, f, int(round(target * len(f) / total)))
            moved = None
            if kind == 'pleura':
                v, moved = cover(v, f, lung_points(name))
            vs.append(v); fs.append(f + off); off += len(v)
            info.append({'source': src, 'vertices': int(len(v)), 'triangles': int(len(f)), **({'moved_off_the_lung': moved} if moved else {})})
        out[pid + '__v'] = np.concatenate(vs); out[pid + '__f'] = np.concatenate(fs).astype(np.int32)
        rep[pid] = info
        print(pid, [i['triangles'] for i in info], flush=True)
    np.savez_compressed(os.path.join(folder, 'raw.npz'), **out)
    json.dump(rep, open(os.path.join(folder, 'raw_report.json'), 'w'), indent=1)
    report[member] = rep
json.dump(report, open(os.path.join(WORK, 'raw_report.json'), 'w'), indent=1)
print('written', OUT)
