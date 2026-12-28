"""Every piece of the belly's organs at its detailed level, in the form the shared model steps read (tools/muscles:
<place>_organs_build/raw.npz and raw_report.json for run_all.sh; one work folder per place, pieces.py).

The shapes (WORK/shapes/<name>.npz, millimetres, closed surfaces of 50,000 to 400,000 triangles) come from the steps in
README.md. Here each one is brought down to its triangle count (Blender's collapse decimate), a bowel and its own
mesentery are put into one piece, and everything is written in metres. After the collapse a surface may stand a few
hundredths of a millimetre in its neighbour: `apart` takes it back out, half on each side.

Run: /tmp/bvenv/bin/python -I tools/organs/belly/build_raw.py [WORK] [--only text]
Out: /tmp/abdomen_organs_build/raw.npz, /tmp/pelvis_organs_build/raw.npz (+ raw_report.json)"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from pieces import PIECES, SHARES, of_place  # noqa: E402

ARGS = sys.argv[1:]
ONE = ARGS[ARGS.index('--piece') + 1] if '--piece' in ARGS else None      # (a call of this script by itself, for one piece)
ONLY = ARGS[ARGS.index('--only') + 1] if '--only' in ARGS else None       # (rebuild only the pieces whose id holds this)
WORK = next((a for a in ARGS if not a.startswith('--') and a not in (ONE, ONLY)), '/tmp/belly_build')
PART = os.path.join(WORK, 'raw_pieces')
OUT = {'abdomen': '/tmp/abdomen_organs_build', 'pelvis': '/tmp/pelvis_organs_build'}
AT_ONCE = 4                                       # pieces built at the same time, each in a process of its own (bpy holds one scene)
GAP = 0.05                                        # mm two neighbours keep after the collapse
JOINED = {frozenset(x) for x in (                 # these run into each other in the body: one goes on in the other
    ('oesophagus_abdominal', 'stomach'), ('stomach', 'duodenum'), ('duodenum', 'jejunum'), ('jejunum', 'ileum'), ('ileum', 'caecum'),
    ('caecum', 'appendix'), ('caecum', 'ascending_colon'), ('ascending_colon', 'transverse_colon'), ('transverse_colon', 'descending_colon'),
    ('descending_colon', 'sigmoid_colon'), ('sigmoid_colon', 'rectum'), ('rectum', 'anal_canal'), ('bile_duct', 'duodenum'),
    ('bile_duct', 'common_hepatic_duct'), ('bile_duct', 'cystic_duct'), ('cystic_duct', 'gallbladder'), ('cystic_duct', 'common_hepatic_duct'),
    ('common_hepatic_duct', 'right_hepatic_duct'), ('common_hepatic_duct', 'left_hepatic_duct'), ('right_hepatic_duct', 'left_hepatic_duct'),
    ('right_hepatic_duct', 'liver'), ('left_hepatic_duct', 'liver'))}

LINING = 'organ.parietal_peritoneum'              # the bag the others lie in, or push into from behind: no neighbour in this sense


def shape(name):
    d = np.load(os.path.join(WORK, 'shapes', name + '.npz'))
    return d['v'].astype(np.float64), d['f'].astype(np.int64)


def piece(row):
    from meshops import decimate, no_needles, no_specks
    pid, _, src, target = row
    names = src.split(':', 1)[1].split('+')
    vs, fs, off, info = [], [], 0, []
    for name, share in zip(names, SHARES.get(pid, (target,))):
        v, f = shape(name)
        v = v / 1000
        v, f = decimate(v, f, share)
        v, f = no_specks(v, f)
        v, f = no_needles(v, f)
        vs.append(v); fs.append(f + off); off += len(v)
        info.append({'source': src.split(':')[0] + ':' + name, 'vertices': int(len(v)), 'triangles': int(len(f))})
    np.savez(os.path.join(PART, pid + '.npz'), v=np.concatenate(vs), f=np.concatenate(fs).astype(np.int32), info=json.dumps(info))


def in_its_own_process(row):
    path = os.path.join(PART, row[0] + '.npz')
    if not (ONLY and ONLY not in row[0] and os.path.exists(path)):
        r = subprocess.run([sys.executable, '-I', os.path.abspath(__file__), WORK, '--piece', row[0]], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'{row[0]}: {r.stderr[-2000:]}')
    d = np.load(path)
    return d['v'], d['f'].astype(np.int64), json.loads(str(d['info']))


def apart(shapes, rounds=6):
    """moves points that stand in a neighbour (or nearer than GAP to it) out of it, in small steps, both sides alike"""
    import igl
    ids = [p for p in shapes if p != LINING]
    short = lambda pid: pid.split('.')[1]                                                    # noqa: E731
    for turn in range(rounds):
        move, worst = {p: np.zeros_like(shapes[p][0]) for p in ids}, 0.0
        for a in ids:
            va, fa = shapes[a]
            for b in ids:
                if a == b or frozenset((short(a), short(b))) in JOINED:
                    continue
                vb, fb = shapes[b]
                near = ((va > vb.min(0) - 1e-3) & (va < vb.max(0) + 1e-3)).all(1)
                if not near.any():
                    continue
                P = np.ascontiguousarray(va[near])
                d2, _, c = igl.point_mesh_squared_distance(P, vb, fb)
                d = np.sqrt(d2); inside = igl.fast_winding_number(vb, fb, P) > 0.5
                deep = np.where(inside, d, -d) + GAP / 1000
                k = (deep > 0) & (deep < 0.0015)
                if not k.any():
                    continue
                worst = max(worst, float(deep[k].max()) - GAP / 1000)
                away = (c[k] - P[k]) * np.where(inside[k], 1, -1)[:, None] / np.maximum(d[k], 1e-9)[:, None]
                at = np.flatnonzero(near)[k]; step = away * deep[k][:, None] * 0.55
                bigger = np.linalg.norm(step, axis=1) > np.linalg.norm(move[a][at], axis=1)
                move[a][at[bigger]] = step[bigger]
        for p in ids:
            shapes[p] = (shapes[p][0] + move[p], shapes[p][1])
        print(f'  apart, round {turn + 1}: deepest {worst * 1000:.2f} mm', flush=True)
        if worst < 0.00002:
            break
    return shapes


if __name__ == '__main__':
    os.makedirs(PART, exist_ok=True)
    if ONE:
        piece(next(p for p in PIECES if p[0] == ONE))
        sys.exit(0)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        made = dict(zip([p[0] for p in PIECES], pool.map(in_its_own_process, PIECES)))
    shapes = apart({p: (v, f) for p, (v, f, _) in made.items()})
    for place, folder in OUT.items():
        os.makedirs(folder, exist_ok=True)
        out, rep = {}, {}
        for pid, *_ in of_place(place):
            v, f = shapes[pid]
            out[pid + '__v'], out[pid + '__f'], rep[pid] = v, f.astype(np.int32), made[pid][2]
            print(pid, [i['triangles'] for i in rep[pid]])
        np.savez_compressed(os.path.join(folder, 'raw.npz'), **out)
        json.dump(rep, open(os.path.join(folder, 'raw_report.json'), 'w'), indent=1)
    print('written', OUT)
