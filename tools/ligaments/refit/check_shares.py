#!/usr/bin/env python3
"""Which bones the points of a ligament go with (put_shares.py wrote them into the models, js/follow_shares.js reads them):

  python3 tools/ligaments/refit/check_shares.py [region ...]     (needs numpy; last line "LIGAMENT SHARES: PASS" or "FAIL")

- every part of every ligament layer has them, on all three levels;
- every bone in a part's list is a bone (or laryngeal cartilage) the app has;
- every bone the part is attached to on the model (tools/soft_landmarks/attach_extra.json names it and the part has its
  attachment place there: models/<region>_ligaments/landmarks.json) leads some of its points: they go at least half
  with it, or with a bone that makes all of the app's movements together with it (a band that is part of a capsule
  wall is led through that wall, so not wholly). A bone in a list of KEEP does not (the reasons stand there).
  How well each end keeps its place in the movements is measured by fit/check_hold.py."""
import glob, json, os, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
KEEP = {
    # the radius turns inside its ring: what surrounds its head stays with the ulna and the humerus
    'lig.annular_radius': ['radius'], 'lig.elbow_capsule': ['radius'], 'lig.radial_collateral_elbow': ['radius'],
    # its eight cords end on the discs (SEAT in fit/follow.py): each goes with its rib and with one of the disc's two vertebrae
    'lig.intra_articular_costal': ['vertebra_t'],
}
LEAD = 0.5             # the share of a point that its bone must have to count as leading it


def read(path):
    b = open(path, 'rb').read()
    n = struct.unpack_from('<I', b, 12)[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def array(doc, data, i):
    a = doc['accessors'][i]
    v = doc['bufferViews'][a['bufferView']]
    n = {'VEC2': 2, 'VEC4': 4}[a['type']]
    return np.frombuffer(data, {5121: 'u1', 5123: '<u2'}[a['componentType']], a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)


bare = lambda p: p[:-2] if p.endswith(('_r', '_l')) else p
table = {k: v.get('attachments') or [] for k, v in json.load(open(os.path.join(ROOT, 'tools/soft_landmarks/attach_extra.json'))).items() if isinstance(v, dict)}
placed = lambda region: {(m['part'], m['card'].split('.attachment_')[1]) for m in json.load(open(os.path.join(ROOT, 'models', region + '_ligaments', 'landmarks.json')))['landmarks'] if '.attachment_' in m['card']}
bones = {p['id'] for f in [os.path.join(ROOT, 'models/manifest.json'), *glob.glob(os.path.join(ROOT, 'models/*/manifest.json'))] for p in json.load(open(f))['parts'] if p.get('layer', 'bone') in ('bone', 'cartilage')}
lists = set()          # bones that go together in one movement: the app's joints and what the muscles' Plays add to them
for f in [os.path.join(ROOT, 'content/joints.json'), *glob.glob(os.path.join(ROOT, 'content/*/motions.json'))]:
    d = json.load(open(f))
    lists |= {frozenset(x['moving']) for k in ('joints', 'motions') for x in (d.get(k) or {}).values() if isinstance(x, dict) and x.get('moving')}
lists = sorted(lists, key=sorted)
group = lambda b: tuple(b in s for s in lists)
regions = sys.argv[1:] or sorted(os.path.basename(p)[:-10] for p in glob.glob(os.path.join(ROOT, 'models/*_ligaments')))
bad = parts = ends = 0
for region in regions:
    on = placed(region)
    for level in ('full', 'medium', 'low'):
        doc, data = read(os.path.join(ROOT, 'models', region + '_ligaments', f'ligaments_{level}.glb'))
        for node in doc['nodes']:
            if 'mesh' not in node:
                continue
            pid = (node.get('extras') or {}).get('part_id') or node['name']
            prim, = doc['meshes'][node['mesh']]['primitives']
            own = (prim.get('extras') or {}).get('follow')
            say = lambda *a: print(' ', region, level, pid, *a)
            parts += 1
            if not own:
                bad += 1; say('has no shares'); continue
            i, w = (array(doc, data, prim['attributes'][k]).astype(float) for k in ('_FOLLOW_I', '_FOLLOW_W'))
            w = np.c_[w, np.maximum(0, 65535 - w.sum(1))] / 65535
            for b in own:
                if b not in bones:
                    bad += 1; say(b, 'is no bone of the app')
            lead = {}
            for g in {group(b) for b in own}:
                here = np.array([group(b) == g for b in own])
                lead[g] = float((w * here[i[:, :3].astype(int)]).sum(1).max())
            side = pid[-2:] if pid.endswith(('_r', '_l')) else ''
            for b in table.get(bare(pid), []):
                if (pid, b) not in on or b.startswith(tuple(KEEP.get(bare(pid), ()))) or b.startswith(('lig.', 'cartilage.costal')):   # (a costal cartilage bends between its rib and the breastbone: what is attached to it goes with those two)
                    continue
                ends += 1
                ids = [x for x in (b, b + side, b + '_r', b + '_l') if x in bones][:1 if side or b in bones else 2]
                if not ids or not any(lead.get(group(x), 0) >= LEAD for x in ids):
                    bad += 1; say('is attached to', b, 'but no point goes with it', [round(lead.get(group(x), 0), 2) for x in ids])
print(parts, 'parts and levels looked at,', ends, 'attachments')
print('LIGAMENT SHARES:', 'FAIL' if bad else 'PASS', f'({bad} faults)' if bad else '')
sys.exit(1 if bad else 0)
