"""Landmarks of the nerve layer ("Mốc" tab, painted on the nerve; nothing card-only). One general rule for every nerve:

  origin   ("nguyên ủy <nerve>")  the first 15 mm of each of the nerve's own lines that starts free (its roots, or where it
                                  leaves its parent nerve); card text = the nerve's checked origin fact
  branches ("nhánh ...")          each named branch kept inside the nerve's part (tools/nerves/leg.py pieces after the first),
                                  the whole branch painted
  course   (tools/nerves/data_leg.py COURSE) the 20 mm of the nerve nearest a bone landmark it is known to pass
                                  (greater sciatic notch, obturator groove, fibular neck, medial malleolus, ischial spine);
                                  card text = the bone's own checked fact, or the course fact

Painting: the part's surface within (radius + 0.8 mm) of the chosen stretch of centre line (WORK/lines.json from
build_paths.py), on every level; stored like the bones' areas (tools/soft_landmarks store()).
    python3 tools/nerves/landmarks.py [registry region id]      (default lower_limb_nerves; WORK as tools/muscles/config.py)
Idempotent: records and cards it made (source_label / source = TAG) are replaced on every run."""
import json, os, sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'soft_landmarks'))
sys.path.insert(0, HERE)
import build as SL  # noqa: E402  (tools/soft_landmarks/build.py: meshes, store, writers)
import importlib

TAG = 'made by tools/nerves/landmarks.py'
RID = (sys.argv[1:] or ['lower_limb_nerves'])[0]
D = importlib.import_module('data_' + {'lower_limb_nerves': 'leg', 'upper_limb_nerves': 'arm', 'thorax_nerves': 'trunk', 'head_nerves': 'head'}[RID])
os.environ.setdefault('LAYER', 'nerve')
os.environ.setdefault('REGION', RID.rsplit('_', 1)[0])
sys.path.insert(0, os.path.join(HERE, '..', 'muscles'))
import config  # noqa: E402
LINES = json.load(open(os.path.join(os.environ.get('WORK') or config.WORK, 'lines.json')))
SMALL = ('digital', 'muscular_branches', 'root')   # (fine branches: "All" depth)


def dense(line, step=0.001):
    a = np.asarray(line, float)
    out = [a[0]]
    for p, q in zip(a[:-1], a[1:]):
        n = max(1, int(np.linalg.norm(q[:3] - p[:3]) / step))
        for t in np.linspace(0, 1, n + 1)[1:]:
            out.append((1 - t) * p + t * q)
    return np.array(out)


def arc(a):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1))])


def field(part, Q, lv):
    m = SL.meshes(RID, lv)[part]
    d, i = cKDTree(Q[:, :3]).query(m['v'])
    return d - Q[i, 3] - 0.0008


def fields(part, Q):
    return {lv: field(part, Q, lv) for lv in SL.LEVELS}


def part_pins(part, placed):
    """Two branches that leave a nerve side by side share a stretch of its surface, and the middle of both painted areas can
    be one and the same spot. Where two pins of one nerve would lie less than 1.5 mm apart, each moves to the quarter of its
    own area that is farthest from the other branch. placed: [(record, stretch, mark)]"""
    m = SL.meshes(RID, 'full')[part]
    for i, (rec, Q, mkd) in enumerate(placed):
        for j, (other, Qo, _) in enumerate(placed):
            if i == j or np.linalg.norm(np.array(rec['p']) - np.array(other['p'])) >= 0.0015:
                continue
            inside = np.nonzero(field(part, Q, 'full') < 0)[0]
            away = cKDTree(Qo[:, :3]).query(m['v'][inside])[0]
            far = inside[away >= np.quantile(away, 0.75)]
            c = m['v'][far].mean(axis=0)
            k = far[np.argmin(np.linalg.norm(m['v'][far] - c, axis=1))]
            n = m['n'][k] / (np.linalg.norm(m['n'][k]) + 1e-12)
            rec['p'], rec['n'] = SL.r5(m['v'][k]), [round(float(x), 3) for x in n]
            mkd['a'] = [[*rec['p'], *rec['n']]]


def said(f):
    return {'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]}


def bone_facts():
    out = {}
    for r in (*getattr(D, 'FACT_REGIONS', ['lower_limb', 'pelvis']), RID):
        p = os.path.join(ROOT, 'content', r, 'facts.json')
        if os.path.exists(p):
            for f in SL.read(f'content/{r}/facts.json').get('facts', []):
                out.setdefault(f['id'], f)
    return out


def lmk_points():
    out = {}
    for f in getattr(D, 'LANDMARK_FILES', ['models/lower_limb/landmarks.json', 'models/pelvis/landmarks.json']):
        for l in SL.read(f)['landmarks']:
            out.setdefault(l['id'], np.array(l['p']))
    return out


def bone_tree():
    import trimesh
    sc = trimesh.load(os.path.join(ROOT, f'models/{D.BONE_REGION}/{D.BONE_REGION}_full.glb'), process=False)
    return cKDTree(np.vstack([np.asarray(g.vertices) for g in sc.geometry.values()]))


BONE_TREE = bone_tree() if getattr(D, 'TAILS', None) else None


def main():
    reg = SL.REG[RID]
    folder = os.path.dirname(reg['manifest'])
    man = SL.read(reg['manifest'])
    Cf = SL.read(f'content/{RID}/cards.json')
    Cf['cards'] = [c for c in Cf['cards'] if c.get('source') != TAG]
    C = {c['id']: c for c in Cf['cards']}
    L = SL.read(os.path.join(folder, 'landmarks.json'))
    R = SL.read(os.path.join(folder, 'landmark_regions.json'))
    L['landmarks'] = [l for l in L['landmarks'] if l.get('source_label') != TAG]
    F = bone_facts()
    P = lmk_points()
    mine, cards, report, ci = set(), {}, [], 0
    for p in man['parts']:
        part = p['id']
        eid = part[:-2]
        name = eid[len('nerve.'):]
        nc = C[eid]
        nvi, nen = nc['names']['vi'], nc['names']['en']
        pieces = list(LINES[part].items())
        main_name, main_lines = pieces[0]
        main_d = [dense(l) for l in main_lines]
        own = [dense(l) for _, ls in pieces for l in ls]
        jobs = []   # (card id, (vi, en), depth, Q, facts)
        # origin: the free starts of the nerve's own lines
        Q = []
        for k, a in enumerate(main_d):
            others = np.vstack([b[:, :3] for j, b in enumerate(own) if b is not a and not (j == k)]) if len(own) > 1 else None
            if others is not None and k > 0 and np.min(np.linalg.norm(others - a[0, :3], axis=1)) < 0.003:
                continue   # (a line that starts on another line of the nerve: a branch point, not an origin)
            s = arc(a)
            Q.append(a[s <= 0.015])
        jobs.append((f'{eid}.origin', (f'nguyên ủy {nvi}', f'origin of the {nen}'), 'core', np.vstack(Q),
                     [F[f'f.{RID}.{name}.origin']] if f'f.{RID}.{name}.origin' in F else []))
        # branches
        for src, ls in pieces[1:]:
            key = src if src in D.BRANCHES else (src[:-2] + '.r' if src.endswith('.l') else src[:-2] + '_r')   # (left side: the right's entry)
            bid, bvi, ben = D.BRANCHES[key]
            depth = 'all' if any(k in bid for k in SMALL) else 'core'
            bf = f'f.{RID}.{name}.{bid}'
            jobs.append((f'{eid}.{bid}', (bvi, ben), depth, np.vstack([dense(l) for l in ls]), [F[bf]] if bf in F else []))
        # marks on single lines of one object (the five roots of the brachial plexus, top to bottom)
        for lp, obj, order, marks in getattr(D, 'LINE_MARKS', []):
            if lp != part:
                continue
            ls = [np.asarray(l) for l in LINES[part][obj]]
            if order == 'thick_by_height':
                ls = sorted([l for l in ls if l[:, 3].max() > 0.001], key=lambda l: -l[0, 1])
            for (mid, mvi, men), l in zip(marks, ls):
                jobs.append((f'{eid}.{mid}', (mvi, men), 'core', dense(l), []))
        # course places
        side = part[-1]
        for n, cid, cvi, cen, marks, fids in D.COURSE:
            if n != name:
                continue
            pts = []
            for m in marks:
                p_ = P[m.format(s=side)].copy()
                if '{s}' not in m and abs(p_[0]) > 0.003 and (p_[0] > 0) != (side == 'l'):   # (an unsided mark on one side: mirror it)
                    p_[0] = -p_[0]
                pts.append(p_)
            target = np.mean(pts, axis=0)
            pool = own if getattr(D, 'COURSE_ANY_PIECE', False) else main_d
            best = min(pool, key=lambda a: float(np.min(np.linalg.norm(a[:, :3] - target, axis=1))))
            i = int(np.argmin(np.linalg.norm(best[:, :3] - target, axis=1)))
            s = arc(best)
            Qc = best[np.abs(s - s[i]) <= 0.010]
            gap = float(np.linalg.norm(best[i, :3] - target))
            fs = [F[x] for x in fids if x in F] + ([F[f'f.{RID}.{name}.{cid}']] if f'f.{RID}.{name}.{cid}' in F else [])
            jobs.append((f'{eid}.{cid}', (cvi, cen), 'core', Qc, fs))
            report.append(f'{part}: {cid} nearest {gap * 1000:.1f} mm from {marks}')
        # the stretch beyond the ribcage (lower intercostal and subcostal nerves in the abdominal wall): the line's
        # points more than 12 mm from every bone of the region, from the first such point on
        for n, cid, cvi, cen in getattr(D, 'TAILS', []):
            if n != name:
                continue
            a = max(main_d, key=len)
            far = BONE_TREE.query(a[:, :3])[0] > 0.012
            s_ = arc(a)
            far &= s_ > s_[-1] * 0.4
            if far.any():
                jobs.append((f'{eid}.{cid}', (cvi, cen), 'core', a[np.argmax(far):], [F[f'f.{RID}.abdominal_wall']]))
        placed = []
        for cid, (vi, en), depth, Qx, fs in jobs:
            f = fields(part, Qx)
            mkd, pn = SL.store(RID, part, f, ci)
            ci += 5
            if mkd is None:
                report.append(f'{part}: {cid}: empty on a level')
                continue
            lid = cid if part.endswith('_r') else f'{cid}@{part}'     # (the left side of a real pair: js/twins.js)
            R['marks'][lid] = mkd
            mine.add(lid)
            p_, n_ = pn
            L['landmarks'].append({'id': lid, 'card': cid, 'part': part, 'kind': 'area', 'pos': 'G', 'source_label': TAG,
                                   'p': SL.r5(p_), 'n': [round(float(x), 3) for x in n_], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
            placed.append((L['landmarks'][-1], Qx, mkd))
            if cid in cards:
                continue
            cards[cid] = {'id': cid, 'type': 'landmark', 'part': eid, 'kind': 'area', 'depth': depth,
                          'regions': [nc['home']] if nc.get('home') else [],
                          'names': {'vi': vi, 'vi_alt': [], 'en': en, 'vi_draft': False},
                          'text': {'core': [said(x) for x in fs[:3]], 'extra': []}, 'facts': [x['id'] for x in fs[:3]], 'source': TAG}
            report.append(f'{part}: {cid} {mkd["mm2"]} mm2')
        part_pins(part, placed)
    for k in [k for k in R['marks'] if k not in mine and k.startswith('nerve.')]:
        del R['marks'][k]
    Cf['cards'] += list(cards.values())
    SL.write_landmarks(L, os.path.join(folder, 'landmarks.json'))
    SL.write(R, os.path.join(folder, 'landmark_regions.json'))
    if getattr(D, 'BONE_REGION', '') == 'skull':   # (the skull keeps one regions file per level; its mix views read the members' the same way)
        for lv in ('full', 'medium', 'low'):
            SL.write(dict(R, level=lv), os.path.join(folder, f'landmark_regions_{lv}.json'))
    SL.write(Cf, f'content/{RID}/cards.json')
    man['landmarks']['count'] = len(L['landmarks'])
    SL.write_pretty(man, reg['manifest'])
    print(RID, len(cards), 'landmark cards')
    print('\n'.join('  ' + r for r in report))


main()
