"""Landmarks of the larynx cartilages (their own member region, models/larynx_cartilages): the parts textbooks
name on each cartilage, found from the cartilage's own shape (x: to the left, y: up, z: forward):
  thyroid    laryngeal prominence (front-most point of the upper midline), superior / inferior horns (top / bottom
             of the back border, both sides), laminae (the two side plates), oblique line (where sternothyroid and
             thyrohyoid meet the lamina)
  cricoid    arch (the narrow front), lamina (the tall back plate)
  arytenoid  apex (top), base (bottom), vocal process (front-most point), muscular process (out-most point)
  epiglottis stalk (its lowest, narrow end)
Names: Giải phẫu số 22: thanh quản (ykhoa.org, Y Hà Nội lecture) for VI, Terminologia Anatomica for EN.
Run AFTER tools/soft_landmarks/build.py neck_muscles (the oblique line is where two neck muscles meet the lamina):
    /tmp/bvenv/bin/python tools/head_neck/cartilage_landmarks.py"""
import json, os, sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'soft_landmarks'))
import build as B  # noqa: E402  (meshes, store, write helpers of the shared soft landmark tool)

RID = 'larynx_cartilages'
OLD = 'neck_muscles'   # (where the cartilages sat before 2026-12-18: records made there are removed)
TAG = 'made by tools/head_neck/cartilage_landmarks.py'
M = lambda part: B.meshes(RID if part.startswith('larynx.') else OLD, 'full')[part]


def near(v, p, r):
    return np.linalg.norm(v - p, axis=1) < r


def thyroid(v, n):
    out = []
    xr = np.ptp(v[:, 0]); y0, y1 = v[:, 1].min(), v[:, 1].max(); z0, z1 = v[:, 2].min(), v[:, 2].max()
    mid = (np.abs(v[:, 0]) < 0.004) & (v[:, 1] > (y0 + y1) / 2)
    top = v[mid][np.argmax(v[mid][:, 2])]
    out.append(('laryngeal_prominence', ('lồi thanh quản', 'laryngeal prominence'), near(v, top, 0.005)))
    back = v[:, 2] < z0 + 0.25 * (z1 - z0)
    sup, inf, lam = np.zeros(len(v), bool), np.zeros(len(v), bool), np.zeros(len(v), bool)
    for s in (-1, 1):
        side = back & (v[:, 0] * s > 0)
        sup |= near(v, v[side][np.argmax(v[side][:, 1])], 0.005)
        inf |= near(v, v[side][np.argmin(v[side][:, 1])], 0.004)
        lam |= v[:, 0] * s > 0.2 * xr
    out.append(('superior_horn', ('sừng trên sụn giáp', 'superior horn of thyroid cartilage'), sup))
    out.append(('inferior_horn', ('sừng dưới sụn giáp', 'inferior horn of thyroid cartilage'), inf))
    out.append(('lamina', ('mảnh sụn giáp', 'lamina of thyroid cartilage'), lam & ~sup & ~inf))
    line = np.zeros(len(v), bool)
    for s, sd in ((-1, 'r'), (1, 'l')):
        d1, _ = cKDTree(M(f'muscle.sternothyroid_{sd}')['v']).query(v)
        d2, _ = cKDTree(M(f'muscle.thyrohyoid_{sd}')['v']).query(v)
        line |= (d1 < 0.004) & (d2 < 0.004) & (v[:, 0] * s > 0)
    out.append(('oblique_line', ('đường chéo sụn giáp', 'oblique line of thyroid cartilage'), line))
    return out


def cricoid(v, n):
    z0, z1 = v[:, 2].min(), v[:, 2].max()
    return [('arch', ('cung sụn nhẫn', 'arch of cricoid cartilage'), v[:, 2] > z0 + 0.6 * (z1 - z0)),
            ('lamina', ('mảnh sụn nhẫn', 'lamina of cricoid cartilage'), v[:, 2] < z0 + 0.35 * (z1 - z0))]


def arytenoid(v, n):
    s = np.sign(v[:, 0].mean())
    return [('apex', ('đỉnh sụn phễu', 'apex of arytenoid cartilage'), near(v, v[np.argmax(v[:, 1])], 0.0025)),
            ('base', ('đáy sụn phễu', 'base of arytenoid cartilage'), v[:, 1] < v[:, 1].min() + 0.002),
            ('vocal_process', ('mỏm thanh âm', 'vocal process'), near(v, v[np.argmax(v[:, 2])], 0.0025)),
            ('muscular_process', ('mỏm cơ sụn phễu', 'muscular process of arytenoid cartilage'), near(v, v[np.argmax(v[:, 0] * s)], 0.0025))]


def epiglottis(v, n):
    return [('stalk', ('cuống sụn nắp thanh môn', 'stalk of epiglottis'), near(v, v[np.argmin(v[:, 1])], 0.005))]


PARTS = [('larynx.thyroid_cartilage', thyroid), ('larynx.cricoid_cartilage', cricoid),
         ('larynx.arytenoid_cartilage_r', arytenoid), ('larynx.arytenoid_cartilage_l', arytenoid), ('larynx.epiglottis', epiglottis)]


def drop_old():
    _, folder = B.model_paths(OLD)
    L = B.read(os.path.join(folder, 'landmarks.json'))
    keep = [l for l in L['landmarks'] if l.get('source_label') != TAG]
    if len(keep) == len(L['landmarks']):
        return
    gone = {l['id'] for l in L['landmarks']} - {l['id'] for l in keep}
    L['landmarks'] = keep
    R = B.read(os.path.join(folder, 'landmark_regions.json'))
    R['marks'] = {k: v for k, v in R['marks'].items() if k not in gone}
    B.write_landmarks(L, os.path.join(folder, 'landmarks.json'))
    B.write(R, os.path.join(folder, 'landmark_regions.json'))
    print('dropped', len(gone), 'old records from', OLD)


def main():
    drop_old()
    reg = B.REG[RID]
    _, folder = B.model_paths(RID)
    L = B.read(os.path.join(folder, 'landmarks.json'))
    R = B.read(os.path.join(folder, 'landmark_regions.json'))
    Cf = B.read(f'content/{RID}/cards.json')
    L['landmarks'] = [l for l in L['landmarks'] if l.get('source_label') != TAG]
    old = {l['id'] for l in L['landmarks']}
    R['marks'] = {k: v for k, v in R['marks'].items() if k in old}
    Cf['cards'] = [c for c in Cf['cards'] if c.get('source') != TAG]
    home = {c['id']: c for c in Cf['cards']}
    ci, cards = 3, {}
    for part, rule in PARTS:
        entity = B.content_id(part)
        mf = M(part)
        for key, (vi, en), sel in rule(mf['v'], mf['n']):
            S = mf['v'][sel]
            if not len(S):
                print('empty', part, key); continue
            tree = cKDTree(S)
            f = {lv: tree.query(B.meshes(RID, lv)[part]['v'])[0] - (0.0012 if lv == 'full' else 0.0015) for lv in B.LEVELS}
            f['full'] = np.where(sel, -0.001, f['full'])
            mkd, pn = B.store(RID, part, f, ci)
            ci += 5
            if mkd is None:
                print('no region', part, key); continue
            cid = f'{entity}.{key}'
            lid = cid if not part.endswith('_l') else f'{cid}@{part}'
            R['marks'][lid] = mkd
            p_, n_ = pn
            L['landmarks'].append({'id': lid, 'card': cid, 'part': part, 'kind': 'area', 'pos': 'G', 'source_label': TAG,
                                   'p': B.r5(p_), 'n': [round(float(x), 3) for x in n_], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
            mc = home.get(entity, {})
            cards.setdefault(cid, {'id': cid, 'type': 'landmark', 'part': entity, 'kind': 'area', 'depth': 'core',
                                   'regions': [mc['home']] if mc.get('home') else [],
                                   'names': {'vi': vi, 'vi_alt': [], 'en': en, 'vi_draft': False},
                                   'text': {'core': [], 'extra': []}, 'facts': [], 'sources': [{'ref': 'ykhoa-thanh-quan'}],
                                   'source': TAG, 'found_by': 'cartilage shape'})
            print(f'{lid} {mkd["mm2"]} mm2')
    Cf['cards'] += list(cards.values())
    I = B.read('content/index.json')   # (entities: the Latin tool and search read this index)
    for cid, c in cards.items():
        I['entities'][cid] = {'pack': RID, 'layer': 'bone', 'vi': c['names']['vi'], 'en': c['names']['en'], 'in3d': True,
                              'part': c['part'], 'region': True}
    with open(os.path.join(B.ROOT, 'content/index.json'), 'w', encoding='utf-8') as fh:
        json.dump(I, fh, ensure_ascii=False)
    B.write_landmarks(L, os.path.join(folder, 'landmarks.json'))
    B.write(R, os.path.join(folder, 'landmark_regions.json'))
    B.write(Cf, f'content/{RID}/cards.json')


if __name__ == '__main__':
    main()
