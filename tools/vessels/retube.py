"""Builds the tubes of a few parts of a finished layer again: for a line that became much longer or shorter, or that bends where
its tube has no rings. (relay.py lays the rings of the models on a changed line as they are: right for a line that moved a
little, not for one that grew by a tenth; there it draws the rings at its end far apart.)

    export LAYER=vessel REGION=upper_limb
    python tools/vessels/tubes.py WORK                                        # all lines of WORK/lines.json as tubes
    python -I tools/muscles/decimate.py WORK                                  # ... in the three levels of detail
    python tools/vessels/retube.py upper_limb_vessels WORK vein.radial_r vein.ulnar_r ...

The other parts stay in the models as they are, to the last byte, and stand round the new ones when these are shaded
(tools/muscles/bake.py). The new parts' lines are put into tools/follow/lines, their boxes and numbers into the manifest. A new
tube has no landmarks and does not move yet: next come landmarks.py (take only these parts' records), then tools/follow."""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [os.path.join(ROOT, 'tools', 'trunk_muscles')]
from intersections import parts_of, read_glb, write_glb  # noqa: E402

LEVELS = ('full', 'medium', 'low')
SHADED = {'POSITION': (np.float32, 3), 'NORMAL': (np.float32, 3), 'COLOR_0': (np.uint16, 4), '_SNORMAL': (np.float32, 3), '_AUX': (np.float32, 4), 'indices': (np.uint32, 3)}


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    folder, work, *ids = sys.argv[1:]
    stem = folder.rsplit('_', 1)[1]
    path = {level: os.path.join(ROOT, 'models', folder, f'{stem}_{level}.glb') for level in LEVELS}
    kept = os.path.join(ROOT, 'tools', 'follow', 'lines', folder + '.json')
    lines, now = (json.load(open(p)) for p in (os.path.join(work, 'lines.json'), kept))
    man_path = os.path.join(ROOT, 'models', folder, 'manifest.json')
    files = {level: read_glb(path[level]) for level in LEVELS}
    parts = {level: parts_of(*files[level]) for level in LEVELS}
    for pid in ids:
        if pid not in parts['full'] or pid not in lines:
            raise SystemExit(f'{pid} is not a part of {folder}')

    # the new tubes among the parts as they are in the models, shaded together
    with tempfile.TemporaryDirectory() as tmp:
        for level in LEVELS:
            geom = np.load(os.path.join(work, f'geom_{level}.npz'))
            out = {}
            for pid, d in parts[level].items():
                new = pid in ids
                out[pid + '__v'] = geom[pid + '__v'] if new else d['POSITION']
                out[pid + '__f'] = geom[pid + '__f'] if new else d['indices'].astype(np.int32)
            np.savez(os.path.join(tmp, f'geom_{level}.npz'), **out)
        subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'muscles', 'bake.py'), tmp, ROOT], check=True)
        for level in LEVELS:
            blob, put = open(os.path.join(tmp, f'bake_{level}.bin'), 'rb').read(), {}
            for p in json.load(open(os.path.join(tmp, f'bake_{level}.json')))['parts']:
                if p['id'] not in ids:
                    continue
                d = {k: np.frombuffer(blob, t, p[k][1] // np.dtype(t).itemsize, p[k][0]).reshape(-1, n).copy() for k, (t, n) in SHADED.items()}
                for k in parts[level][p['id']]:                     # (_FOLLOW_AT: tools/follow writes it anew)
                    d.setdefault(k, np.zeros(len(d['POSITION']), np.float32))
                put[p['id']] = d
                print(f"{level:6} {p['id']}: {len(parts[level][p['id']]['indices'])} triangles before, {len(d['indices'])} now")
            write_glb(path[level], *files[level], put)
            parts[level].update(put)

    # the manifest's numbers
    raw = open(man_path, encoding='utf-8').read()
    man = json.loads(raw)
    six = lambda a: [round(float(x), 6) for x in a]   # noqa: E731
    for level, d in parts.items():
        P = np.vstack([p['POSITION'] for p in d.values()])
        man['levels'][level].update(triangles=sum(len(p['indices']) for p in d.values()), vertices=len(P), bytes=os.path.getsize(path[level]),
                                    bbox={'min': six(P.min(0)), 'max': six(P.max(0))})
    man['bbox'] = man['levels']['full']['bbox']
    for x in man['parts']:
        if x['id'] in ids:
            lo, hi = (f(parts['full'][x['id']]['POSITION'].astype(float), axis=0) for f in (np.min, np.max))
            x['triangles'] = {level: len(parts[level][x['id']]['indices']) for level in x['triangles']}
            x['bbox'], x['center'] = {'min': six(lo), 'max': six(hi)}, six((lo + hi) / 2)
    open(man_path, 'w', encoding='utf-8').write(json.dumps(man, ensure_ascii=False, indent=1) + raw[len(raw.rstrip('\n')):])

    for pid in ids:
        now[pid] = {piece: [np.round(np.asarray(l, float), 6).tolist() for l in ls] for piece, ls in lines[pid].items()}
    with open(kept, 'w') as f:
        json.dump(now, f)
    print(f'{folder}: models and lines written for {len(ids)} parts; next: landmarks.py, tools/follow')


if __name__ == '__main__':
    main()
