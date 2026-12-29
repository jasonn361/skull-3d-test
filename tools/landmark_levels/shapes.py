"""Landmarks whose painted area had another shape or place than the thing they name, painted again on the detailed model by a
rule each, and on the lighter models as the detailed one then has them.

The rules stand in one file for each part of the body, with the sources that say where the landmark is:
    spine.py    the parts of the vertebrae
    limbs.py    the bones of arm and leg
    trunk.py    the hip bone and the sacrum
    cage.py     the ribs, their cartilages and the breastbone
    skull.py    the bones of the skull and the hyoid bone
    soft.py     the ends of muscles and ligaments (they follow the landmarks of the bones: run it again when those have changed)
A rule says which points of the detailed model belong to the landmark (solid.py); the area is laid on the triangles as
tools/cartilage/repaint.py does it, and the landmark keeps its colour, its order, its card and those of its spots that lie
inside. A landmark that the app draws as a line (js/curves.js) or as a fine band along an edge (js/regions.js, ribbonOf)
gets its places along that line, a small opening the model has no hole for gets a dot. An opening that lies elsewhere in
every person is drawn as its usual area, "position varies" (typical_area, as tools/leg_extras/build.py does it for the
nutrient foramina). One that is right already on the detailed model is let be, so a second run changes nothing (the lighter
models are levels.py's).

Run after every other tool that paints these landmarks and before levels.py:
    /tmp/bvenv/bin/python tools/landmark_levels/shapes.py [--check] [--afresh] ["vertebral_column vertebra_l"]
then tools/landmark_levels/levels.py, then tools/relations/painted.py. --afresh, with the name of one landmark, after its
rule was changed a little: areas whose rule starts from themselves are else let be when they are nearly right (SLIP). Needs
what repaint.py needs, and shapely."""
import os, sys
import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cage, limbs, skull, soft, spine, tidy, trunk  # noqa: E401, E402
from solid import B, P, Solid, along, calmed  # noqa: E402

RULES = [spine, limbs, trunk, cage, skull, soft]
ATONCE = 8          # landmarks of one bone that are worked on in one go
SAME = 0.0004       # m: a drawn line this close to the one there is, is the same
WIDE = 1.4          # mm: half the width of a line drawn as a band, if it has none yet
RIM = 1.6           # the rim of a dot lies this many times further out than its paint reaches (js/regions.js, ribbonOf)
SLIP = 0.15         # an area whose rule starts from itself as it is painted (FROM_OWN) is let be up to this share of difference
RINGS, SEGS = 4, 32 # a usual area is drawn as so many rings of so many points round its middle
WIDTHS = {k: w for rules in RULES for k, w in getattr(rules, 'WIDTHS', {}).items()}
LEG = 'models/lower_limb/typical_area_patches.json'     # (the first page that had such areas: its file says what is in it)
NOTE = {'vi': 'Vị trí thay đổi tùy người.', 'en': 'Position varies from person to person.'}


def drawn(where, l, old, model, part, line):
    """What repaint.renew() gives, for a landmark drawn as a line: on every level its places lie 1.5 mm apart and 0.4 mm over
    the bone, and its area is only a dot for its name and its pin (js/regions.js paints nothing of it). A line across an
    unpaired bone has both in the middle."""
    l, mark, curve = dict(l), dict(old), {}; across = part[-2:] not in ('_r', '_l') and np.ptp(np.sign(np.array(line)[[0, -1], 0])) == 2
    for lv in B.LEVELS:
        m = B.meshes(model, lv)[part]; q, _, t = trimesh.proximity.closest_point(m['mesh'], along(line, 0.0015)); n = calmed(m['mesh'].face_normals[t], 2)
        curve[lv] = [[B.r5(x) for x in q + 0.0004 * n / np.linalg.norm(n, axis=1)[:, None]]]; x = np.array(curve[lv][0]); k = len(x) // 3
        corner = m['v'][cKDTree(x[abs(x[:, 0]) < 0.003] if across else x[k:-k]).query(m['v'])[0].argmin()]; mark[lv] = P.region_from_field(m, np.linalg.norm(m['v'] - corner, axis=1) - 0.0008, soft_mm=0.6)
        if lv == 'full':
            i = (abs(x[:, 0]) if across else np.linalg.norm(x - corner, axis=1)).argmin(); was_at = l['p']; l['p'], l['n'] = B.r5(x[i]), [round(float(a), 3) for a in n[i] / np.linalg.norm(n[i])]
    was, now = (np.vstack([along(np.array(c['full'][0]), 0.0003)]) for c in (l['curve'], curve)); off = max(cKDTree(a).query(b)[0].max() for a, b in ((was, now), (now, was)))
    long = np.linalg.norm(np.diff(now, axis=0), axis=1).sum(); l['curve'] = curve; mark['a'], mark['mm2'] = [[*l['p'], *l['n']]], round(long * 1800, 1)
    return (None, None, '') if off < SAME and not (across and np.linalg.norm(np.array(was_at) - l['p']) > SAME) else (l, mark, f'{where}: a line of {long * 1000:.0f} mm, up to {off * 1000:.1f} mm from where it was')


def band(where, l, old, model, part, lines):
    """The same for a landmark drawn as fine bands (js/regions.js, ribbonOf): on every level their places lie 1 mm apart on
    the bone. An area that was a line of triangles before becomes such a band too."""
    l, mark = {**l, 'region': 'line'}, dict(old); lines = [lines] if np.ndim(lines[0]) == 1 else lines; w = WIDTHS.get(where.split()[1].split('@')[0], old['full'].get('w', WIDE))
    dots = lambda flat: [along(np.array(x).reshape(-1, 6)[:, :3], 0.0003) for x in flat]; long = lambda flat: sum(np.linalg.norm(np.diff(d, axis=0), axis=1).sum() for d in dots(flat))
    for lv in B.LEVELS:
        m = B.meshes(model, lv)[part]; flat = []
        for line in lines:
            q, _, t = trimesh.proximity.closest_point(m['mesh'], along(line, 0.001)); n = calmed(m['mesh'].face_normals[t], 1); n /= np.linalg.norm(n, axis=1)[:, None]
            q, n = tidy.laid(m['mesh'], q, n, w / 1000); flat.append([x for a, b in zip(q, n) for x in (*B.r5(a), *(round(float(c), 3) for c in b))])
        mark[lv] = {'l': flat, 'w': w}
    flat = mark['full']['l']; off = np.inf
    if 'l' in old['full']:
        was, now = np.vstack(dots(old['full']['l'])), np.vstack(dots(flat)); off = max(cKDTree(a).query(b)[0].max() for a, b in ((was, now), (now, was)))
        if off < SAME and w == old['full']['w'] and all(tidy.under(B.meshes(model, lv)[part]['mesh'], old[lv]['l'], w / 1000) <= tidy.SUNK for lv in B.LEVELS if 'l' in old[lv]):
            return None, None, ''
    mark['mm2'] = round(long(flat) * 2000 * w); rows = [np.array(x).reshape(-1, 6) for x in flat]
    inner = np.vstack([x[len(x) // 5:-(len(x) // 5)] for x in rows])       # (a name does not stand at the very end of a line)
    spot = lambda p: [*B.r5((x := inner[np.linalg.norm(inner[:, :3] - np.array(p[:3]), axis=1).argmin()])[:3]), *(round(float(a), 3) for a in x[3:])]
    mark['a'] = [list(x) for x in dict.fromkeys(tuple(spot(p)) for p in old['a'])]; at = spot(l['p']); l['p'], l['n'] = at[:3], at[3:]
    l['lod_gap_mm'] = gaps(model, part, l['p'])
    return l, mark, f'{where}: a band {long(flat) * 1000:.0f} mm long' + ('' if off == np.inf else f', up to {off * 1000:.1f} mm from where it was')


def gaps(model, part, p):
    """How far (mm) a landmark's place lies from the lighter models."""
    return {lv: round(float(trimesh.proximity.closest_point(B.meshes(model, lv)[part]['mesh'], [p])[1][0]) * 1000, 2) for lv in ('medium', 'low')}


def spots(m, places):
    """Places on one level's surface: where they lie on it, the way it faces there."""
    q, _, t = trimesh.proximity.closest_point(m['mesh'], places); return q, m['mesh'].face_normals[t]


def around(n, turn, segs):
    """So many directions round n, the first one along turn."""
    side = np.cross(n, turn); k = 2 * np.pi * np.arange(segs) / segs; return np.outer(np.cos(k), turn) + np.outer(np.sin(k), side)


def dots(where, l, old, model, part, given):
    """The same for small openings that the model has no hole for, or a knob much smaller than its triangles: a dot at each of
    the places. given: them, and how far a dot reaches (mm)."""
    (places, w), l, mark = given, {**l, 'region': 'line'}, dict(old); l.pop('raw_gap_mm', None)
    if 'd' in old['full'] and len(old['full']['d']) == len(places) and max(np.linalg.norm(np.array(x[:3]) - p) for x, p in zip(old['full']['d'], places)) < SAME:
        return None, None, ''
    for lv in B.LEVELS:
        m = B.meshes(model, lv)[part]; flat = []
        for q, n in zip(*spots(m, places)):
            turn = np.cross(n, (0, 1, 0) if abs(n[1]) < 0.9 else (1, 0, 0)); rim = spots(m, q + around(n, turn / np.linalg.norm(turn), 12) * w * RIM / 1000)[0]
            flat.append([x for a in (q, *rim) for x in (*B.r5(a), *(round(float(c), 3) for c in n))])
        mark[lv] = {'d': flat, 'w': w}
    mark['a'] = [x[:6] for x in mark['full']['d']]; mark['mm2'] = round(len(places) * np.pi * w ** 2, 1); l['p'], l['n'] = mark['a'][0][:3], mark['a'][0][3:]; l['lod_gap_mm'] = gaps(model, part, l['p'])
    return l, mark, f'{where}: {len(places)} dots'


def usual(where, l, old, model, part, area):
    """The same for an opening whose place varies: an ellipse round its mean place. area: its middle, the direction of its
    long half axis, both half axes (m). The painted triangles only take the taps; what is seen is a patch of its own."""
    c, turn, a, b = area; full = B.meshes(model, 'full')[part]; (c,), (n,) = spots(full, [c]); turn = turn - n * (turn @ n); turn /= np.linalg.norm(turn); three = lambda v: [round(float(x), 3) for x in v]
    had = old.get('ellipse'); drawn = {'c': B.r5(c), 'n': three(n), 'along': three(turn), 'a_mm': a * 1000, 'b_mm': b * 1000}
    if had and np.linalg.norm(np.array(had['c']) - c) < SAME and [had['a_mm'], had['b_mm']] == [drawn['a_mm'], drawn['b_mm']]:
        return None, None, ''
    V = Solid.of(model, part); d = V.p - c; x, y = d @ turn, d @ np.cross(n, turn); on = ((x / (a + 0.001)) ** 2 + (y / (b + 0.001)) ** 2 < 1) & (V.n @ n > 0.3) & (abs(d @ n) < 0.006)
    l, mark, text = P.renew(where, l, {k: v for k, v in old.items() if k not in B.LEVELS}, model, part, V.outline(on, 0.0006)); l.pop('raw_gap_mm', None)
    l.update(p=B.r5(c), n=three(n), typical_area=True, note=NOTE, lod_gap_mm=gaps(model, part, c)); mark.update(typical_area=True, ellipse=drawn, a=[[*B.r5(c), *three(n)]], mm2=round(np.pi * a * b * 1e6))
    rings = np.vstack([[c]] + [c + k / RINGS * (around(n, turn, SEGS) @ np.outer(turn, turn) * a + around(n, turn, SEGS) @ (np.eye(3) - np.outer(turn, turn)) * b) for k in range(1, RINGS + 1)]); patch = {'part': part, 'n': three(n), 'along': three(turn), 'a': [a, b]}
    for lv in B.LEVELS:
        mesh = B.meshes(model, lv)[part]['mesh']; q = trimesh.proximity.closest_point(mesh, rings)[0]; hit, ray, _ = mesh.ray.intersects_location(rings + n * 0.015, np.tile(-n, (len(rings), 1)), multiple_hits=False)
        near = np.linalg.norm(hit - rings[ray], axis=1) < 0.012; q[ray[near]] = hit[near]; patch[lv] = {'v': [round(float(x), 6) for x in q.ravel()]}
    return l, {**mark, 'patch': patch}, text + ' (its usual area)'


def twin(page, new, old, part):
    """A landmark that stood on one side only gets its other side: its twin's record and marks mirrored, no area yet."""
    l, mark = {**page.by[old], 'id': new, 'card': page.by[old].get('card', old), 'part': part}, {k: v for k, v in page.marks[old].items() if k not in B.LEVELS}
    l['p'], l['n'] = ([-l[k][0], *l[k][1:]] for k in 'pn'); mark['a'] = [[-x, y, z, -a, b, c] for x, y, z, a, b, c in mark['a']]
    page.by[new], page.marks[new] = l, mark; page.L['landmarks'].insert(page.L['landmarks'].index(page.by[old]) + 1, l)
    for r in page.R.values():
        r['marks'][new] = dict.fromkeys(r['marks'][old])


def job(arg):
    rid, model, part, ids, rules, records, marks, slip = arg; V, found = sys.modules[rules].shapes(part, ids, marks, rid); out = []
    for at, (points, soft) in found.items():            # (points: a mask and how far its border is evened out, or the places of something drawn)
        one = f'{rid} {at}', records[at], marks[at], model, part; how = drawn if 'curve' in records[at] else {None: band, 'dots': dots, 'usual': usual}.get(soft) if soft is None or isinstance(soft, str) else None
        out.append((at, *(how(*one, points) if how else tidy.painted(*one, V.outline(points, soft), slip if (own := getattr(sys.modules[rules], 'FROM_OWN', None)) and own.fullmatch(at) else P.SAME, clean=getattr(sys.modules[rules], 'CLEAN', 0.0)))))
    return out


def main(check=False, only='', slip=SLIP):
    jobs, pages, changed = [], {}, {}
    for rid in B.REG:
        for rules in RULES:
            page = pages.get(rid) or P.Page(rid); bones = {}
            for new, (old, part) in getattr(rules, 'SIDES_TOO', {}).items():
                if rid == rules.PAGE and new not in page.by:
                    twin(page, new, old, part)
            for k in page.marks if page.there else ():
                if rules.asked(rid, k) and only in f'{rid} {k}':
                    bones.setdefault(page.by[k]['part'], []).append(k)
            for part, ids in bones.items():
                pages[rid] = page; model = rid if part in B.meshes(rid, 'full') else B.bone_home(part)
                for lv in B.LEVELS:
                    B.meshes(model, lv)                 # (read once, before the work is shared out)
                jobs += [(rid, model, part, some, rules.__name__, {k: page.by[k] for k in some}, page.marks, slip) for some in (ids[i:i + ATONCE] for i in range(0, len(ids), ATONCE))]
    for (rid, *_), found in P.shared_out(job, jobs):
        for k, l, mark, text in found:
            if mark or 'let be' in text:
                print(text)
            if mark:
                changed.setdefault(rid, {})[k] = (l, mark)
    for rid, page in pages.items():                           # (what is drawn, a line or a dot, says so in its record)
        for k in page.marks:
            l, mark = changed.get(rid, {}).get(k, (page.by[k], page.marks[k]))
            if only in f'{rid} {k}' and {'l', 'd'} & set(mark['full'] or ()) and l.get('region') != 'line':
                changed.setdefault(rid, {})[k] = ({**l, 'region': 'line'}, mark)
    if not check:
        for rid, new in changed.items():
            patches = {k: mark.pop('patch') for k, (_, mark) in new.items() if 'patch' in mark}; pages[rid].write(new)
            if patches:
                p = f'{pages[rid].home}/typical_area_patches.json'; whole = B.read(p) if os.path.exists(os.path.join(B.ROOT, p)) else {**B.read(LEG), 'section': rid, 'marks': {}}
                whole['marks'].update(patches); B.write(whole, p)
    print(f'{sum(map(len, changed.values()))} of {sum(len(j[3]) for j in jobs)} areas ' + ('would be painted again' if check else 'painted again'))


if __name__ == '__main__':
    flags = sys.argv[1:]; main('--check' in flags, next((a for a in flags if not a.startswith('--')), ''), P.SAME if '--afresh' in flags else SLIP)
