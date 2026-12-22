"""Landmarks of the vessel layer ("Mốc" tab, painted on the vessel; nothing card-only). The nerve layer's rule
(tools/nerves/landmarks.py) with the books' three headings for a vessel, "nguyên ủy, đường đi, tận cùng":

  origin   ("nguyên ủy <vessel>")  artery: the 15 mm with which it leaves its parent artery (data LINKS; a parent that is
                                   not in this model: the artery's thickest end, the upper one where both are as thick);
                                   a vein that its fact lets begin at a place and not from another vein (VEIN_BEGINS_FREE:
                                   the great cardiac vein, at the apex): the 15 mm at the thin end of the piece named there;
                                   a vein whose checked fact says where it begins (VEIN_BEGINS): the 15 mm with which it
                                   leaves the veins it continues from or is formed by;
                                   a vessel formed by others joining it along its length (FORMED_BY: the genicular
                                   anastomosis, the plantar venous arch): the 15 mm around each such junction.
                                   Card text = the vessel's checked origin fact.
  end      ("tận cùng <vein>")     vein: the 15 mm with which it enters the vein it drains into (LINKS; outside the model:
                                   its thickest end; that of each line for a set of veins that open one by one, EACH_END).
                                   Card text = the fact that tells where it drains (the origin fact, or VEIN_END_FACT).
  ends of an arch (ARCH_ENDS)      the 15 mm at each end of a venous arch whose ends carry on as other veins
  whole    (WHOLE)                 a vein whose fact gives a place and no direction, painted along its whole length
  branches ("nhánh ...")           each named branch kept inside the vessel's part (BRANCHES), the whole branch painted;
                                   card text = the branch's own fact (BRANCH_FACTS, or the vessel's fact BRANCH_SHOWS names)
  course   (COURSE)                the 20 mm of the vessel nearest a bone landmark it passes, or at the height of one
                                   (in front of or behind a malleolus), or the stretch before / under a muscle that
                                   covers it seen from the front (the femoral artery in the femoral triangle and in the
                                   adductor canal, split where the sartorius crosses it), or ('beyond', metres) the whole
                                   vessel from there on, counted from the end by which it joins (the coronary sulcus).
                                   Card text = the place's own fact, then the vessel's facts the row names.

A junction is found from the geometry (the line ends within 6 mm of the other vessel), not from the direction a line
was drawn in: the source draws some lines against the blood flow.
Painting: the part's surface within (radius + 0.8 mm) of the chosen stretch of centre line (WORK/lines.json from
build_paths.py), on every level; stored like the bones' areas (tools/soft_landmarks store()).
The side a landmark opens from: the app turns to the side the record's normal faces (js/pins.js focusPose) and, when
another part stands in front of the landmark there, leaves the vessel alone on screen. On a tube the painted point
nearest the piece's middle faces any way round, so the record takes, of the rings of points at that middle, one that
is seen with no bone and no other vessel in front of it, and among those the one that faces most directly away from
the nearest bone (clear_side). Vessels that lie on an organ (WALL: the heart's, on its chambers) have that organ in the
bones' place: the ribs in front of the heart do not count. Colours: the fixed palette, without the ones that read as the vessel's own colour (TINTS).
    LAYER=vessel REGION=lower_limb python3 tools/vessels/landmarks.py [registry region id]   (default lower_limb_vessels)
Idempotent: records and cards it made (source_label / source = TAG) are replaced on every run."""
import json, os, re, sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'soft_landmarks'))
sys.path.insert(0, HERE)
import build as SL  # noqa: E402  (tools/soft_landmarks/build.py: meshes, store, writers)
import importlib

TAG = 'made by tools/vessels/landmarks.py'
RID = (sys.argv[1:] or ['lower_limb_vessels'])[0]
D = importlib.import_module('data_' + {'lower_limb_vessels': 'leg', 'upper_limb_vessels': 'arm', 'thorax_vessels': 'trunk', 'head_vessels': 'head',
                                        'heart_vessels': 'heart'}[RID])
os.environ.setdefault('LAYER', 'vessel')
os.environ.setdefault('REGION', RID.rsplit('_', 1)[0])
sys.path.insert(0, os.path.join(HERE, '..', 'muscles'))
import config  # noqa: E402
LINES = json.load(open(os.path.join(os.environ.get('WORK') or config.WORK, 'lines.json')))
NEAR = 0.006        # a line end this close to another vessel's centre line joins it
STRETCH = 0.015     # origin / end
PLACE = 0.020       # course place
# palette numbers (models/<region>/landmark_regions.json "palette") a landmark may take: an artery is red (no red-pink,
# no orange-red), a vein is blue (no blue, no indigo, no violet)
TINTS = {'artery': [1, 2, 3, 4, 5, 6, 7, 9, 10, 11], 'vein': [0, 2, 3, 5, 6, 7, 8, 10, 11]}
POLE = 0.15                     # js/pins.js LANDMARK_POLE
PIN_LIFT = 0.0015               # js/pins.js PIN_LIFT
OVER = 0.8          # the stacking number of an area laid over a larger one (all others have SL.Z, 0.7)
REACH = ((4.5, 0.20), (6.0, 0.30), (9.0, 0.45))   # camera distances tried: bounding-sphere radii, and at least (m)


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


def write_like_builder(obj, p):
    """tools/vessels/build_content.py's layout, so a rerun of either tool changes only its own rows"""
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def said(f):
    return {'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]}


def all_facts():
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


# ---------------------------------------------------------------- the vessels' centre lines
def split(part):
    """part id -> (its card, its side); a vessel of the heart has no side"""
    return (part[:-2], part[-1]) if part.endswith(('_r', '_l')) else (part, '')


def part_of(eid, side):
    return f'{eid}_{side}' if side else eid


def branch(part, piece):
    """the named branch a piece is: BRANCHES holds it by the piece's name, or by (vessel, piece) where two vessels have
    pieces of the same name"""
    return D.BRANCHES.get((split(part)[0], piece)) or D.BRANCHES.get(piece)


OWN, MAIN, BRANCH = {}, {}, {}      # part -> every line / the lines of the vessel itself / {branch object: lines}
for part, pieces in LINES.items():
    names = list(pieces)
    BRANCH[part] = {n: [dense(l) for l in pieces[n]] for n in names[1:] if branch(part, n)}
    side_lines = {n: [dense(l) for l in pieces[n]] for n in names[1:] if n in getattr(D, 'SIDE_PIECES', ())}   # (tributaries without a name)
    MAIN[part] = [dense(l) for n in names if n not in BRANCH[part] and n not in side_lines for l in pieces[n]]
    OWN[part] = MAIN[part] + [l for ls in (*BRANCH[part].values(), *side_lines.values()) for l in ls]


def cloud(eids, side):
    """every centre-line point of these vessels (the same side's parts), or None when none of them is in the model"""
    ps = [l[:, :3] for e in eids for l in OWN.get(part_of(e, side), [])]
    return np.vstack(ps) if ps else None


def ends_at(part, target):
    """(line, True when the line's START is the joining end) for each of the vessel's own lines with an end on target"""
    tree, out = cKDTree(target), []
    for a in MAIN[part]:
        d0, d1 = tree.query(a[0, :3])[0], tree.query(a[-1, :3])[0]
        if min(d0, d1) <= NEAR:
            out.append((a, d0 <= d1))
    if not out:   # (lifted out of a bone, a line can end a little short of the vessel it joins: the nearest end then)
        best = min(((min(tree.query(a[0, :3])[0], tree.query(a[-1, :3])[0]), i) for i, a in enumerate(MAIN[part])))
        a = MAIN[part][best[1]]
        out.append((a, tree.query(a[0, :3])[0] <= tree.query(a[-1, :3])[0]))
        out.append(best[0])      # (the gap, for the report)
    return out


def thick_end(part):
    """the vessel's thickest line end, the upper one where two are as thick: where it joins a vessel outside the model"""
    c = [(round(float(a[k, 3]), 5), float(a[k, 1]), i, k) for i, a in enumerate(MAIN[part]) for k in (0, -1)]
    r, y, i, k = max(c)
    a = MAIN[part][i]
    same = [(a, True)] if k == 0 else [(a, False)]
    for j, b in enumerate(MAIN[part]):      # (other lines of the vessel that end at the same point)
        if j != i:
            for kk in (0, -1):
                if np.linalg.norm(b[kk, :3] - a[k, :3]) < 0.003:
                    same.append((b, kk == 0))
    return same


def each_thick_end(part):
    """the thicker end of every line of the vessel itself"""
    return [(a, bool(a[0, 3] >= a[-1, 3])) for a in MAIN[part]]


def thin_end(part, piece):
    """the thinner end of this piece of the vessel: where it begins, for a vein that no other vein of the model feeds"""
    return [(l, bool(l[0, 3] < l[-1, 3])) for l in (dense(l) for l in LINES[part][piece])]


def passing(part, feeders, side, toward):
    """a vein that runs on past the vein it begins from (the medial plantar veins, drawn on to the great toe): each of its
    lines from the junction on towards the vein it drains into, as (line, True) rows; None when there is no such junction"""
    if toward is None:
        return None
    sink, out = cKDTree(toward), []
    for a in MAIN[part]:
        tree = cKDTree(a[:, :3])
        for e in feeders:
            for l in OWN.get(part_of(e, side), []):
                for k in (0, -1):
                    d, j = tree.query(l[k, :3])
                    if d <= NEAR:
                        out.append((a[j:], True) if sink.query(a[-1, :3])[0] <= sink.query(a[0, :3])[0] else (a[:j + 1][::-1], True))
    return out or None


_OCC = {}


def wall():
    """what the vessels lie on: the bones of their body region, or the parts of another layer (WALL: region, part ids)"""
    if not getattr(D, 'WALL', None):
        return [m for rid in SL.REG[RID].get('layer_of', []) for m in SL.meshes(rid, 'full').values()]
    rid, ids = D.WALL
    return [m for name, m in SL.meshes(rid, 'full').items() if re.match(ids, name)]


def occluders(part):
    """what can stand in front of the part in the app: what the vessels lie on (wall) and the other vessels
    (ray tester, tree of the wall's points, the wall's points)"""
    if 'bones' not in _OCC:
        import trimesh
        _OCC['tm'] = trimesh
        _OCC['bones'] = np.vstack([m['v'] for m in wall()])
        _OCC['bone_tree'] = cKDTree(_OCC['bones'])
    if part not in _OCC:
        V, F, at = [], [], 0
        for m in [*wall(), *(m for name, m in SL.meshes(RID, 'full').items() if name != part)]:
            V.append(m['v']); F.append(m['f'] + at); at += len(m['v'])
        _OCC[part] = _OCC['tm'].Trimesh(np.vstack(V), np.vstack(F), process=False)
    return _OCC[part], _OCC['bone_tree'], _OCC['bones']


def clear_side(part, inside):
    """(point, normal) for a landmark's record: see the docstring. inside = the painted points of the full level"""
    mf = SL.meshes(RID, 'full')[part]
    v, n = mf['v'], mf['n'] / (np.linalg.norm(mf['n'], axis=1, keepdims=True) + 1e-12)
    c = v[inside].mean(axis=0)
    v0 = inside[np.argmin(np.linalg.norm(v[inside] - c, axis=1))]
    cand = inside[np.argsort(np.linalg.norm(v[inside] - v[v0], axis=1))[:40]]
    mesh, tree, bones = occluders(part)
    away = v[v0] - bones[tree.query(v[v0])[1]]
    away /= np.linalg.norm(away) + 1e-12
    mid = (v.min(axis=0) + v.max(axis=0)) / 2
    r = float(np.max(np.linalg.norm(v - mid, axis=1)))
    O, Dr, far, who = [], [], [], []
    for k, i in enumerate(cand):
        theta, phi = np.arctan2(n[i, 0], n[i, 2]), np.clip(np.arccos(np.clip(n[i, 1], -1, 1)), POLE, np.pi - POLE)
        look = np.array([np.sin(phi) * np.sin(theta), np.cos(phi), np.sin(phi) * np.cos(theta)])
        tip = v[i] + n[i] * PIN_LIFT
        for times, least in REACH:
            o = mid + look * max(times * r, least)
            d = tip - o
            O.append(o); Dr.append(d / np.linalg.norm(d)); far.append(np.linalg.norm(d)); who.append(k)
    O, Dr, far, who = np.array(O), np.array(Dr), np.array(far), np.array(who)
    hit, ray, _ = mesh.ray.intersects_location(O, Dr, multiple_hits=False)
    blocked = np.zeros(len(O), bool)
    if len(ray):
        blocked[ray] = np.linalg.norm(hit - O[ray], axis=1) < far[ray] - 1e-5
    seen = np.array([int((~blocked[who == k]).sum()) for k in range(len(cand))])
    best = max(range(len(cand)), key=lambda k: (seen[k], float(n[cand[k]] @ away)))
    return v[cand[best]], n[cand[best]], int(seen[best])


def first(a, at_start, length=STRETCH):
    """the `length` of line a that begins at its joining end"""
    s = arc(a)
    return a[s <= length] if at_start else a[s >= s[-1] - length]


def stretch(found):
    gap = found[-1] if found and not isinstance(found[-1], tuple) else None
    rows = [f for f in found if isinstance(f, tuple)]
    return np.vstack([first(a, at_start) for a, at_start in rows]), len(rows), gap


def junctions(part, feeders, side):
    """the 15 mm of the vessel around each place where a line of a feeding vessel ends on it"""
    own = np.vstack(MAIN[part])
    owner = np.concatenate([np.full(len(a), i) for i, a in enumerate(MAIN[part])])
    tree, Q, n = cKDTree(own[:, :3]), [], 0
    for e in feeders:
        for l in OWN.get(part_of(e, side), []):
            for k in (0, -1):
                d, i = tree.query(l[k, :3])
                if d <= NEAR:
                    a = MAIN[part][owner[i]]
                    j = int(np.argmin(np.linalg.norm(a[:, :3] - own[i, :3], axis=1)))
                    s = arc(a)
                    Q.append(a[np.abs(s - s[j]) <= STRETCH / 2])
                    n += 1
    return (np.vstack(Q) if Q else None), n


MUSCLE = {}


def covered(muscle_part, pts):
    """for each point: does the muscle lie in front of it, seen from the front (+z)?"""
    if muscle_part not in MUSCLE:
        m = SL.meshes(D.MUSCLE_REGION, 'full')[muscle_part]
        MUSCLE[muscle_part] = m['v'][m['f']]
    T = MUSCLE[muscle_part]
    A, B, C = T[:, 0], T[:, 1], T[:, 2]
    den = (B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1])
    ok = np.abs(den) > 1e-14
    A, B, C, den = A[ok], B[ok], C[ok], den[ok]
    out = []
    for p in pts:
        u = ((B[:, 1] - C[:, 1]) * (p[0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (p[1] - C[:, 1])) / den
        v = ((C[:, 1] - A[:, 1]) * (p[0] - C[:, 0]) + (A[:, 0] - C[:, 0]) * (p[1] - C[:, 1])) / den
        w = 1 - u - v
        hit = (u >= 0) & (v >= 0) & (w >= 0)
        out.append(bool(hit.any() and (u[hit] * A[hit, 2] + v[hit] * B[hit, 2] + w[hit] * C[hit, 2] > p[2]).any()))
    return np.array(out)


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
    F = all_facts()
    P = lmk_points()
    ALT = {f'{key[0]}.{b[0]}': b[3] for key, b in D.BRANCHES.items() if len(b) > 3}      # (a named branch's "còn gọi")
    parents, sinks = {}, {}
    for a, typ, b in D.LINKS:
        if a.startswith('artery.') or typ == 'continuation_of':
            parents.setdefault(a, []).append(b)       # (where a begins)
            if a.startswith('vein.'):
                sinks.setdefault(b, []).append(a)     # (a vein that carries on under a new name ends in that vein)
        else:
            sinks.setdefault(a, []).append(b)         # (tributary_of)
    mine, cards, report, problems, ci, hidden = set(), {}, [], [], 0, []
    for p in man['parts']:
        part = p['id']
        eid, side = split(part)
        vc = C[eid]
        nvi, nen = vc['names']['vi'], vc['names']['en']
        f_of = lambda what, e=eid: F.get(f'f.{RID}.{e.replace(".", "_")}.{what}')
        origin_fact = [f_of('origin')] if f_of('origin') else []
        jobs = []   # (card id, (vi, en), depth, Q, facts)

        def job(cid, names, depth, found, fs, what):
            Q, n, gap = stretch(found)
            jobs.append((cid, names, depth, Q, fs))
            report.append(f'{part}: {what} x{n}' + (f' (nearest end {gap * 1000:.1f} mm away)' if gap is not None else ''))
            if gap is not None and gap > 0.015:
                problems.append(f'{part}: {what}: no line end within 15 mm of the vessel it joins')

        if eid in getattr(D, 'WHOLE', {}):
            cid, cvi, cen = D.WHOLE[eid]
            jobs.append((f'{eid}.{cid}', (cvi, cen), 'core', np.vstack(MAIN[part]), origin_fact))
        elif eid in getattr(D, 'ARCH_ENDS', {}):
            a = max(MAIN[part], key=len)
            inner_first = abs(a[0, 0]) <= abs(a[-1, 0])      # (medial = nearer the midline)
            for (cid, cvi, cen), at_start in zip(D.ARCH_ENDS[eid], (inner_first, not inner_first)):
                jobs.append((f'{eid}.{cid}', (cvi, cen), 'core', first(a, at_start), origin_fact))
        elif eid in getattr(D, 'FORMED_BY', {}):
            Q, n = junctions(part, D.FORMED_BY[eid], side)
            report.append(f'{part}: origin at {n} junctions')
            if Q is None:
                problems.append(f'{part}: none of the vessels that form it ends on it')
            else:
                jobs.append((f'{eid}.origin', (f'nguyên ủy {nvi}', f'origin of the {nen}'), 'core', Q, origin_fact))
        elif eid.startswith('artery.'):
            src = cloud(parents.get(eid, []), side)
            job(f'{eid}.origin', (f'nguyên ủy {nvi}', f'origin of the {nen}'), 'core',
                ends_at(part, src) if src is not None else thick_end(part), origin_fact, 'origin')
        else:
            if eid in getattr(D, 'VEIN_BEGINS', {}):
                src = cloud(D.VEIN_BEGINS[eid], side)
                if src is None:
                    problems.append(f'{part}: the veins it begins from are not in the model')
                else:
                    found = ends_at(part, src)
                    if not isinstance(found[-1], tuple):      # (no end of the vein on them: the source draws it on past the junction)
                        found = passing(part, D.VEIN_BEGINS[eid], side, cloud(sinks.get(eid, []), side)) or found
                    job(f'{eid}.origin', (f'nguyên ủy {nvi}', f'origin of the {nen}'), 'core', found, origin_fact, 'origin')
            elif eid in getattr(D, 'VEIN_BEGINS_FREE', {}):
                job(f'{eid}.origin', (f'nguyên ủy {nvi}', f'origin of the {nen}'), 'core', thin_end(part, D.VEIN_BEGINS_FREE[eid]), origin_fact, 'origin')
            snk = cloud(sinks.get(eid, []), side)
            ef = f_of(getattr(D, 'VEIN_END_FACT', {}).get(eid, 'origin'))
            job(f'{eid}.end', (f'tận cùng {nvi}', f'end of the {nen}'), 'core',
                ends_at(part, snk) if snk is not None else each_thick_end(part) if eid in getattr(D, 'EACH_END', ()) else thick_end(part),
                [ef] if ef else [], 'end')
        # branches
        for src, ls in BRANCH[part].items():
            bid, bvi, ben = branch(part, src)[:3]
            bf = f_of(bid) or f_of(getattr(D, 'BRANCH_SHOWS', {}).get((eid, bid), '-'))
            jobs.append((f'{eid}.{bid}', (bvi, ben), 'core', np.vstack(ls), [bf] if bf else []))
        # course places
        for n, cid, cvi, cen, where, fids in D.COURSE:
            if n != eid:
                continue
            fs = [f_of(cid)] + [F.get(x) if x.startswith('f.') else f_of(x) for x in fids]
            if any(x is None for x in fs[1:]):
                problems.append(f'{part}: {cid}: a fact it names is missing')
            fs = [x for x in fs if x]
            if isinstance(where, tuple) and where[0] == 'level':
                p_ = P[where[1]].copy()
                if abs(p_[0]) > 0.003 and (p_[0] > 0) != (side == 'l'):       # (a mark recorded on the other side: mirror it)
                    p_[0] = -p_[0]
                found = None
                for a in MAIN[part]:
                    up = a[:, 1] > p_[1]
                    for j in np.nonzero(up[1:] != up[:-1])[0]:
                        d = float(np.linalg.norm(a[j, :3] - p_))
                        if found is None or d < found[0]:
                            found = (d, a, j)
                if found is None:
                    problems.append(f'{part}: {cid}: never at the height of {where[1]}')
                    continue
                d, a, j = found
                s = arc(a)
                Qc = a[np.abs(s - s[j]) <= PLACE / 2]
                report.append(f'{part}: {cid} at the height of {where[1]}, {d * 1000:.1f} mm from it')
            elif isinstance(where, tuple) and where[0] == 'beyond':
                snk = cloud((sinks if eid.startswith('vein.') else parents).get(eid, []), side)
                rows = [f for f in (ends_at(part, snk) if snk is not None else thick_end(part)) if isinstance(f, tuple)]
                Qc = np.vstack([a[(arc(a) if at_start else arc(a)[-1] - arc(a)) >= where[1]] for a, at_start in rows])
                report.append(f'{part}: {cid}: from {where[1] * 1000:.0f} mm on, {arc(Qc)[-1] * 1000:.0f} mm')
            elif isinstance(where, tuple):
                side_of, muscle = where
                a = max(MAIN[part], key=len)
                if a[0, 1] < a[-1, 1]:
                    a = a[::-1]                               # (from above down)
                cov = covered(part_of(muscle, side), a)
                if not cov.any():
                    problems.append(f'{part}: {cid}: never under {muscle}')
                    continue
                i = int(np.argmax(cov))
                Qc = a[:i] if side_of == 'before' else a[i:]
                report.append(f'{part}: {cid}: passes under {muscle} {arc(a)[i] * 1000:.0f} mm from its upper end of {arc(a)[-1] * 1000:.0f} mm')
            else:
                pts = []
                for m in where:
                    p_ = P[m].copy()
                    if abs(p_[0]) > 0.003 and (p_[0] > 0) != (side == 'l'):   # (a mark recorded on the other side: mirror it)
                        p_[0] = -p_[0]
                    pts.append(p_)
                target = np.mean(pts, axis=0)
                best = min(MAIN[part], key=lambda a: float(np.min(np.linalg.norm(a[:, :3] - target, axis=1))))
                i = int(np.argmin(np.linalg.norm(best[:, :3] - target, axis=1)))
                s = arc(best)
                Qc = best[np.abs(s - s[i]) <= PLACE / 2]
                report.append(f'{part}: {cid} nearest {np.linalg.norm(best[i, :3] - target) * 1000:.1f} mm from {where}')
            jobs.append((f'{eid}.{cid}', (cvi, cen), 'core', Qc, fs))
        laid = []       # (the part's areas: their points, their mark)
        for cid, (vi, en), depth, Qx, fs in jobs:
            f = fields(part, Qx)
            tints = TINTS[eid.split('.')[0]]
            mkd, pn = SL.store(RID, part, f, tints[ci % len(tints)])
            ci += 7
            if mkd is None:
                problems.append(f'{part}: {cid}: empty on a level')
                continue
            p_, n_, seen = clear_side(part, np.nonzero(f['full'] < 0)[0])
            mkd['a'] = [[*SL.r5(p_), *[round(float(x), 3) for x in n_]]]
            pn = (p_, n_)
            if seen < len(REACH):
                hidden.append(f'{cid} ({seen}/{len(REACH)})')
            lid = f'{cid}@{part}' if side == 'l' else cid     # (the left side of a real pair: js/twins.js)
            R['marks'][lid] = mkd
            laid.append((set(np.nonzero(f['full'] < 0)[0].tolist()), mkd))
            mine.add(lid)
            p_, n_ = pn
            L['landmarks'].append({'id': lid, 'card': cid, 'part': part, 'kind': 'area', 'pos': 'G', 'source_label': TAG,
                                   'p': SL.r5(p_), 'n': [round(float(x), 3) for x in n_], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
            if cid in cards:
                continue
            cards[cid] = {'id': cid, 'type': 'landmark', 'part': eid, 'kind': 'area', 'depth': depth,
                          'regions': [vc['home']] if vc.get('home') else [],
                          'names': {'vi': vi, 'vi_alt': ALT.get(cid, []), 'en': en, 'vi_draft': False},
                          'text': {'core': [said(x) for x in fs[:3]], 'extra': []}, 'facts': [x['id'] for x in fs[:3]], 'source': TAG}
            report.append(f'{part}: {cid} {mkd["mm2"]} mm2' + ('' if fs else '  (no fact)'))
            if not fs:
                problems.append(f'{part}: {cid}: no checked fact to show')
        # an area that lies in a larger one (the origin of the great cardiac vein, in its first named stretch) is painted over it
        for i, (pts, mkd) in enumerate(laid):
            if any(len(pts & other) > len(pts) / 2 and len(other) > len(pts) for j, (other, _) in enumerate(laid) if j != i):
                mkd['z'] = OVER
    for k in [k for k in R['marks'] if k not in mine and k.startswith(('artery.', 'vein.'))]:
        del R['marks'][k]
    Cf['cards'] += list(cards.values())
    SL.write_landmarks(L, os.path.join(folder, 'landmarks.json'))
    SL.write(R, os.path.join(folder, 'landmark_regions.json'))
    write_like_builder(Cf, f'content/{RID}/cards.json')
    man['landmarks']['count'] = len(L['landmarks'])
    write_like_builder(man, reg['manifest'])
    print(RID, len(cards), 'landmark cards,', len(L['landmarks']), 'landmarks')
    print('\n'.join('  ' + r for r in report))
    if hidden:
        print(f'no side with nothing in front ({len(hidden)}; the app shows these with the vessel alone):')
        print('\n'.join('  ' + r for r in hidden))
    if problems:
        print('PROBLEMS')
        print('\n'.join('  ' + r for r in problems))
        sys.exit(1)


main()
