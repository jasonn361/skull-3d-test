"""Step 10: every piece of the organ layer, at its detailed level, in the form the shared model steps read
(tools/muscles: WORK/raw.npz and raw_report.json for run_all.sh; one work folder per member).

The pieces are made by the steps before this one (WORK/*.npz: heart.py + room.py, leaflets.py, airway.py,
pericardium.py, lungs.py, thymus.py, pleura.py). Here:
  - the oesophagus (Z-Anatomy's, its lower stretch led through the opening of the app's diaphragm and past the
    aorta by gullet.py) is cut under the cricoid cartilage (its start) and at the superior thoracic aperture into
    its neck and chest part (borders.py), each cut closed;
  - the heart's pieces make room for its own vessels (heart_vessels.py, Room), and the four chambers lose the loose
    strands, pits and pinholes the source's open patches left (tidy.py); the thin wall between the two outlets is
    shared between the two ventricles anew (outlets.py);
  - the tricuspid and the mitral valve are put together from the leaflets the source has and the front one built here;
  - every piece is brought down to its triangle count in pieces.py (Blender's collapse decimate), except the lung
    lobes, which keep the shape lungs.py gave them; the pleural sacs are moved off the lungs again after that
    (pleura.py, cover), wherever a lung would show through the coarser surface;
  - what is painted needs points on both sides of its border: the oesophagus' long smooth triangles are halved until
    none is longer than 7.5 mm (its narrow places). Finer points beside the borders come later (finer.py).

Run: /tmp/bvenv/bin/python -I tools/organs/build_raw.py [WORK]
Out: /tmp/thorax_organs_build/raw.npz, /tmp/neck_organs_build/raw.npz (+ raw_report.json), WORK/raw_report.json"""
import sys, os, json, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import borders  # noqa: E402
from gullet import through_the_hiatus  # noqa: E402
from heart_vessels import Room  # noqa: E402
from meshops import cut, decimate, no_specks, split_long  # noqa: E402
from outlets import Shared  # noqa: E402
from pleura import cover  # noqa: E402
from pieces import of_member, AS_BUILT, VALVE_SHARES  # noqa: E402
from sources import WORK as WORK_DEFAULT, LOBES, load_src, safe  # noqa: E402
from tidy import tidy  # noqa: E402

ARGS = sys.argv[1:]
ONE = ARGS[ARGS.index('--piece') + 1] if '--piece' in ARGS else None      # (a call of this script by itself, for one piece)
WORK = next((a for a in ARGS if not a.startswith('--') and a != ONE), WORK_DEFAULT)
PART = os.path.join(WORK, 'raw_pieces')
OUT = {'thorax': '/tmp/thorax_organs_build', 'neck': '/tmp/neck_organs_build'}
FILE = {'heart': 'heart_fit'}                     # (the heart as room.py fitted it)
CHAMBERS = ('right_atrium', 'left_atrium', 'right_ventricle', 'left_ventricle')
AT_ONCE = 4                                       # pieces built at the same time, each in a process of its own (bpy holds one scene)


def stored(name):
    path = os.path.join(WORK, name + '.npz')
    if not os.path.exists(path):
        raise SystemExit(f'{path} is missing: run the step that makes it first (tools/organs/README.md)')
    return np.load(path)


def take(d, key):
    return d[key + '__v'].astype(np.float64), d[key + '__f'].astype(np.int64)


def lung_points(side):
    d, out = stored('lungs'), []
    for n in LOBES:
        if side in n:
            v, f = take(d, safe(n))
            out += [v, v[f].mean(1)]
    return np.concatenate(out)


def oesophagus(part):
    v, f, _ = load_src('Oesophagus', WORK)
    a, n, _ = borders.inlet_plane()
    if part == 'cervical':
        v, f = cut(v, f, (0, borders.cricoid_lower(), 0), (0, 1, 0))
        return cut(v, f, a, -n)
    return cut(through_the_hiatus(v, WORK), f, a, n)


def outlet_wall(d, room, name):
    """for a ventricle: how the thin wall between the two outlets is shared (outlets.py)"""
    if 'ventricle' not in name:
        return None
    pair = {side: (room.warp(v), f) for side in ('right', 'left') for v, f in [take(d, side + '_ventricle')]}
    wall = Shared(pair['right'], pair['left'])
    return lambda grid, field: wall.field(name.split('_')[0], grid, field)


def piece(row):
    pid, _, src, target = row
    kind, name = src.split(':', 1)
    if kind == 'oesophagus':
        parts = [oesophagus(name)]
    elif kind == 'pleura':
        parts = [take(stored('pleura_' + name), 'pleura')]
    elif kind == 'lungs':
        parts = [take(stored('lungs'), safe(name))]
    elif kind == 'valve':
        parts = [take(stored('heart_fit'), name + '_valve')] + [take(stored('leaflets'), name + k) for k in ('_anterior', '_cords')]
    else:
        d = stored(FILE.get(kind, kind))
        parts = [take(d, n) for n in name.split('+')]
    vs, fs, off, info = [], [], 0, []
    tidied = {}
    if kind in ('heart', 'valve'):                    # (the heart gives way to its own vessels)
        room = Room(os.path.join(WORK, 'heart_room.npz')); parts = [(room.warp(v), f) for v, f in parts]
    if kind == 'heart' and name in CHAMBERS:
        v, f, tidied = tidy(*parts[0], groove=room.groove if name == 'left_atrium' else None, share=outlet_wall(d, room, name))
        parts = [(v, f)]
    share = VALVE_SHARES[name] if kind == 'valve' else [len(f) for _, f in parts]
    for (v, f), k in zip(parts, share):
        if pid not in AS_BUILT:
            v, f = decimate(v, f, int(round(target * k / sum(share) * (0.5 if kind == 'oesophagus' else 1))))
            v, f = no_specks(v, f)
        if kind == 'oesophagus':
            v, f = split_long(v, f, 0.0075)
        moved = {}
        if kind == 'pleura':
            v, m = cover(v, f, lung_points(name))
            moved = {'moved_off_the_lung': m}
        vs.append(v); fs.append(f + off); off += len(v)
        info.append({'source': src, 'vertices': int(len(v)), 'triangles': int(len(f)), **moved, **tidied})
    np.savez(os.path.join(PART, pid + '.npz'), v=np.concatenate(vs), f=np.concatenate(fs).astype(np.int32), info=json.dumps(info))


def in_its_own_process(row):
    r = subprocess.run([sys.executable, '-I', os.path.abspath(__file__), WORK, '--piece', row[0]], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'{row[0]}: {r.stderr[-2000:]}')
    d = np.load(os.path.join(PART, row[0] + '.npz'))
    info = json.loads(str(d['info']))
    print(row[0], [i['triangles'] for i in info], *[l for l in r.stdout.splitlines() if l.startswith('oesophagus')], flush=True)
    return row[0], d['v'], d['f'], info


if __name__ == '__main__':
    os.makedirs(PART, exist_ok=True)
    if ONE:
        piece(next(p for m in OUT for p in of_member(m) if p[0] == ONE))
        sys.exit(0)
    report = {}
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for member, folder in OUT.items():
            os.makedirs(folder, exist_ok=True)
            out, rep = {}, {}
            for pid, v, f, info in pool.map(in_its_own_process, of_member(member)):
                out[pid + '__v'], out[pid + '__f'], rep[pid] = v, f, info
            np.savez_compressed(os.path.join(folder, 'raw.npz'), **out)
            json.dump(rep, open(os.path.join(folder, 'raw_report.json'), 'w'), indent=1)
            report[member] = rep
    json.dump(report, open(os.path.join(WORK, 'raw_report.json'), 'w'), indent=1)
    print('written', OUT)
