#!/usr/bin/env python3
"""Put into the ligament models which bones each of their points goes with when a joint moves (js/follow_shares.js reads it).

  python3 tools/ligaments/refit/put_shares.py [region ...]     (needs numpy; the last step of a ligament build, see after_build.sh)

shapes/follow_<region>.npz holds the shares, worked out on the finished models by fit/follow_region.py and
fit/follow_collect.py: for every level and part its points (mm), three bones a point (the heaviest first) and the shares
of the first two in 1/65535 (the third has the rest). Each model point takes those of the stored point at its place.
In models/<region>_ligaments/ligaments_<level>.glb every part gets the attributes _FOLLOW_I and _FOLLOW_W and the list of its
bones in the primitive's extras ("follow"). Running it again replaces them. A part whose shape has changed since (a point
more than 0.02 mm from any stored one) is an error: work its shares out again."""
import json, os, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
LEVELS = ('low', 'medium', 'full')


def read_glb(path):
    b = open(path, 'rb').read()
    n = struct.unpack_from('<I', b, 12)[0]
    doc = json.loads(b[20:20 + n])
    m = struct.unpack_from('<I', b, 20 + n)[0]
    return doc, b[28 + n:28 + n + m]


def write_glb(path, doc, data):
    j = json.dumps(doc, ensure_ascii=False, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    data += b'\0' * (-len(data) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(data)) + struct.pack('<I4s', len(j), b'JSON') + j
                           + struct.pack('<I4s', len(data), b'BIN\0') + data)


def without(doc, data):
    """the file as it was before: the attributes of an earlier run and their bytes taken out (they stand last)"""
    prims = [p for m in doc['meshes'] for p in m['primitives']]
    gone = sorted({p['attributes'].pop(k) for p in prims for k in ('_FOLLOW_I', '_FOLLOW_W') if k in p['attributes']})
    for p in prims:
        p.get('extras', {}).pop('follow', None)
        if p.get('extras') == {}:
            del p['extras']
    if not gone:
        return doc, data
    views = sorted({doc['accessors'][a]['bufferView'] for a in gone})
    first = min(doc['bufferViews'][v].get('byteOffset', 0) for v in views)
    if gone != list(range(gone[0], len(doc['accessors']))) or views != list(range(views[0], len(doc['bufferViews']))):
        raise SystemExit('the shares are not the last thing in the file: build the models again')
    del doc['accessors'][gone[0]:], doc['bufferViews'][views[0]:]
    return doc, data[:first]


def match(points, stored):
    """for each point the index of the stored point at its place, and how far off the worst is (mm)"""
    from collections import defaultdict
    h = .05
    cells = defaultdict(list)
    for i, c in enumerate(map(tuple, np.floor(stored / h).astype(int))):
        cells[c].append(i)
    out, worst = np.zeros(len(points), int), 0.
    for i, p in enumerate(points):
        a = np.floor(p / h - .5).astype(int)
        near = [k for x in (0, 1) for y in (0, 1) for z in (0, 1) for k in cells.get((a[0] + x, a[1] + y, a[2] + z), ())]
        if not near:
            return out, 9.
        d = np.linalg.norm(stored[near] - p, axis=1)
        out[i] = near[int(d.argmin())]
        worst = max(worst, float(d.min()))
    return out, worst


def put(region):
    src = np.load(os.path.join(HERE, 'shapes', f'follow_{region}.npz'))
    bones = json.loads(str(src['bones']))
    folder = os.path.join(ROOT, 'models', f'{region}_ligaments')
    errors, sizes = [], {}
    for level in LEVELS:
        path = os.path.join(folder, f'ligaments_{level}.glb')
        doc, data = without(*read_glb(path))
        data = data[:doc['buffers'][0]['byteLength']]
        parts = 0
        for node in doc['nodes']:
            if 'mesh' not in node:
                continue
            pid = (node.get('extras') or {}).get('part_id') or node['name']
            key = f'{level}|{pid}'
            if key not in bones:
                errors.append(f'{level} {pid}: no shares')
                continue
            prim, = doc['meshes'][node['mesh']]['primitives']
            acc = doc['accessors'][prim['attributes']['POSITION']]
            view = doc['bufferViews'][acc['bufferView']]
            pos = np.frombuffer(data, '<f4', acc['count'] * 3, view.get('byteOffset', 0) + acc.get('byteOffset', 0)).reshape(-1, 3) * 1000.
            at, off = match(pos, src[key + '|v'].astype(float))
            if off > .02:
                errors.append(f'{level} {pid}: its shape is not the one the shares were made for ({off:.2f} mm)')
                continue
            index = np.zeros((len(pos), 4), np.uint8)
            index[:, :3] = src[key + '|i'][at]
            for name, a, kind, comp in (('_FOLLOW_I', index, 'VEC4', 5121), ('_FOLLOW_W', src[key + '|w'][at], 'VEC2', 5123)):
                data += b'\0' * (-len(data) % 4)
                raw = a.tobytes()
                doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(data), 'byteLength': len(raw)})
                doc['accessors'].append({'bufferView': len(doc['bufferViews']) - 1, 'componentType': comp, 'count': len(pos), 'type': kind,
                                         **({'normalized': True} if comp == 5123 else {})})
                prim['attributes'][name] = len(doc['accessors']) - 1
                data += raw
            prim['extras'] = {**prim.get('extras', {}), 'follow': bones[key]}
            parts += 1
        doc['buffers'][0]['byteLength'] = len(data)
        if not errors:
            write_glb(path, doc, data)
        sizes[level] = os.path.getsize(path)
        print(region, level, parts, 'parts', sizes[level] // 1000, 'kB')
    if errors:
        print('\n'.join(errors))
        return False
    path = os.path.join(folder, 'build_report.json')       # (the file sizes; manifest.py takes them from here)
    report = json.load(open(path, encoding='utf-8'))
    for level, n in sizes.items():
        report['levels'][level]['bytes'] = n
    open(path, 'w', encoding='utf-8').write(json.dumps(report, ensure_ascii=False, indent=1) + '\n')
    return True


if __name__ == '__main__':
    regions = sys.argv[1:] or sorted(f[7:-4] for f in os.listdir(os.path.join(HERE, 'shapes')) if f.startswith('follow_'))
    sys.exit(0 if all([put(r) for r in regions]) else 1)
