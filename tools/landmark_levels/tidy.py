"""No landmark has loose specks of paint, pinholes or a ragged border, and no narrow one dips into the bone.

An area is stored as numbers at the corners of the triangles of a model, and its border runs straight through each of them. At
a sharp edge, or where the rule or the painter had only a few points to go by, a corner can fall on the wrong side: then a
speck of paint lies beside the area, or a pinhole in it. This step takes the specks away and fills the pinholes: pieces that
are smaller than LITTLE and than a small SHARE of the area. In each triangle an area is one piece, and so is what is left of
it, so both are found by the triangles that share an edge. A splinter of a model that hangs on nothing is let be as it is,
and so are the ethmoid (LEAVE: a model full of small holes itself), teeth, nerves and vessels (a small branch ends in a small
spot), and an area that has a good part of itself in such pieces (MANY).

The end of a muscle or a ligament, and a place on a cartilage, is mostly painted by how far each corner of the model lies from
the bone. On a rough surface that gives a border like a saw. Where the same border drawn smooth (head_borders.py does it for the heads
of a muscle) is so much shorter (ROUGH) and the area keeps its place and size (KEPT), the smooth one is taken, on every level.

A narrow landmark is drawn as a flat band along the bone (js/regions.js, ribbonOf). Where the ground beside its line rises, or
falls to one side, the band dips into the bone and shows in scraps. Such a band (SUNK) is laid on the ground: at each of its places
it is tilted and lifted by as little as it takes. Between two places the band is flat, so places that stand far apart (STEP) get
others between them, and where the ground stands out half way between two of them both are lifted.

What tools/cartilage/repaint.py, shapes.py and levels.py paint goes through here as well, so what is tidy is right for them
too. Run after head_borders.py and before levels.py, on all pages or on those named; a second run changes nothing:
    /tmp/bvenv/bin/python tools/landmark_levels/tidy.py [--check] ["upper_limb "]"""
import base64, os, sys
from functools import lru_cache
import numpy as np
import trimesh
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from solid import B, P, Solid, calmed, unit  # noqa: E402
import head_borders as heads  # noqa: E402
import levels  # noqa: E402

LITTLE, SHARE = 8e-6, 0.02      # m2, of the whole area
MANY = 0.05                     # an area of which more than this share is such pieces is let be
NOT, LEAVE = ('_nerves', '_vessels'), ('ethmoid_bone', 'tooth')
ALONG = np.linspace(0, 1, 9)    # so many places along an edge tell whether the paint on both sides of it touches
SOFT = ('_muscles', '_ligaments', '_cartilages')        # pages whose borders are asked
ROUGH, KEPT = 1.35, 0.85        # so many times as long as the smooth one a ragged border is; so much of both areas has to be the same ground
BEND = 0.0015                   # m: over about this far a border is drawn smooth (small areas: an eighth of their width)
ACROSS = np.linspace(-1.1, 1.1, 9)      # so many places across a band, in half widths of it, tell how the ground lies
OVER = 0.00006                  # m: a band is drawn this much over its places (js/regions.js, RIBBON_LIFT)
SUNK = 0.004                    # a band of which more than this share lies under the ground is laid on it
STEP = 0.0011, 1.25             # m, and in half widths of the band: the places of a band laid so stand no farther apart


@lru_cache(8)
def joined(model, part, lv):
    """The triangles of a part, how large each is, how large the body it belongs to, and the edges two by two: 3 x the
    triangle + the corner they start at, and whether the second runs the other way."""
    b = B.meshes(model, lv)[part]; v, f = b['v'], b['f']; at = np.unique(np.round(v * 1e6).astype(int), axis=0, return_inverse=True)[1].reshape(-1)[f]
    e = np.stack([at, np.roll(at, -1, 1)], -1).reshape(-1, 2); s = np.sort(e, 1); o = np.lexsort(s.T); same = np.flatnonzero((s[o[1:]] == s[o[:-1]]).all(1)); a, b = o[same], o[same + 1]
    size = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2; body = connected_components(coo_matrix((np.ones(len(a)), (a // 3, b // 3)), shape=(len(f),) * 2), directed=False)[1]
    return f, size, np.bincount(body, size)[body], a, b, e[a, 0] != e[b, 0]


def share(q):
    """How much of each triangle is painted (below nought)."""
    low = q < 0; n = low.sum(1); out = (n == 3).astype(float)
    for k in (1, 2):
        r = np.flatnonzero(n == k); i = (low[r] if k == 1 else ~low[r]).argmax(1); x = np.abs(q[r]); m = np.arange(len(r)); a, b, c = x[m, i], x[m, (i + 1) % 3], x[m, (i + 2) % 3]
        one = (a / (a + b + 1e-12)) * (a / (a + c + 1e-12)); out[r] = one if k == 1 else 1 - one
    return out


def pieces(q, mesh):
    """The pieces of an area (q: its numbers at the corners): for each triangle its piece (-1: not painted), the size of each."""
    f, size, _, a, b, back = mesh; x, y = ((q[e // 3, e % 3], q[e // 3, (e % 3 + 1) % 3]) for e in (a, b)); y = np.where(back, y[::-1], y)
    along = [p[0][:, None] * (1 - ALONG) + p[1][:, None] * ALONG for p in (x, y)]; t = ((along[0] < 0) & (along[1] < 0)).any(1)
    piece = connected_components(coo_matrix((np.ones(t.sum()), (a[t] // 3, b[t] // 3)), shape=(len(f),) * 2), directed=False)[1]
    return np.where((q < 0).any(1), piece, -1), np.bincount(piece, size * share(q))


def tidy(mark, bone, mesh, left=4):
    """An area without its specks and pinholes, and how many of each there were."""
    f = mesh[0]; t = P.decode_runs(mark['t']); g = np.full(len(bone['v']), 127.0); g[np.unique(f[t])] = np.frombuffer(base64.b64decode(mark['g']), np.int8); old, count = g.copy(), np.zeros(2, int)
    whole = (mesh[1] * share(g[f])).sum()
    for k, sign in enumerate((1, -1)):                  # (first the specks; then what is not painted is asked the same way)
        x = g if sign == 1 else np.where(g >= 0, -g - 1, -g); piece, size = pieces(x[f], mesh); there, one = np.unique(piece, return_index=True); there, one = there[there >= 0], one[there >= 0]
        bad = there[(size[there] < LITTLE) & (size[there] < SHARE * whole) & (size[there] < 0.999 * mesh[2][one])]; bad = bad if size[bad].sum() < MANY * whole else bad[:0]
        at = np.unique(f[np.isin(piece, bad)]); at = at[x[at] < 0]; g[at] = sign * np.maximum(np.abs(g[at]), 1); count[k] = len(bad)
    if (g == old).all():
        return mark, 0 * count
    mark = {**{i: x for i, x in mark.items() if i not in ('b', 'q', 'r')}, **P.region_from_field(bone, g / 127, soft_mm=1000)}      # (its curves were those of the old border)
    if left:                                            # (a pinhole may be left where a speck lay in a larger one)
        mark, more = tidy(mark, bone, mesh, left - 1); count += more
    return mark, count


def clean(rid, model, part, lv, mark):
    """An area on one level without its specks and pinholes, and how many of each there were."""
    return (mark, np.zeros(2, int)) if rid.endswith(NOT) or part.startswith(LEAVE) else tidy(mark, B.meshes(model, lv)[part], joined(model, part, lv))


def border(v, f, q):
    """How long the border of an area is (m)."""
    n = (q < 0).sum(1); r = np.flatnonzero((n == 1) | (n == 2)); x = q[r]; one = np.where(n[r] == 1, (x < 0).argmax(1), (x >= 0).argmax(1)); m = np.arange(len(r)); T = v[f[r]]; end = []
    for k in (1, 2):
        j = (one + k) % 3; end.append(T[m, one] + (T[m, j] - T[m, one]) * np.clip(x[m, one] / (x[m, one] - x[m, j] + 1e-30), 0, 1)[:, None])
    return np.linalg.norm(end[0] - end[1], axis=1).sum()


def smooth(rid, part, mark):
    """An area with its ragged border drawn smooth on every level, or None: it is not ragged, or would not be the same place."""
    full = B.meshes(rid, 'full')[part]; v, f = full['v'], full['f']; q = P.stored(mark['full'], f); size = (joined(rid, part, 'full')[1] * share(q)).sum(); wide = min(BEND, size ** 0.5 / 8); step = wide / 2.2
    low, high = (h(v[f[(q < 0).any(1)]].reshape(-1, 3), 0) + d for h, d in ((np.min, -4 * wide), (np.max, 4 * wide)))
    near = {lv: ((b['v'] > low - x) & (b['v'] < high + x)).all(1) for lv, b, x in ((lv, B.meshes(rid, lv)[part], 0 if lv == 'full' else 0.002) for lv in B.LEVELS)}
    part_of = f[near['full'][f].any(1)]; s = Solid({'v': v, 'f': part_of, 'mesh': None}, step); on = (s.w * q[near['full'][f].any(1)][s.tri]).sum(1) < 0; skin = heads.Skin(s, wide, step); mine = np.where(on[skin.at], 0, 1)
    if min(np.bincount(mine, minlength=2)) < 20:
        return None
    x = np.eye(2)[mine]
    for _ in range(skin.rounds):
        x = skin.share @ x
    new = {}
    for lv in B.LEVELS:
        b = B.meshes(rid, lv)[part]; i = np.flatnonzero(near[lv]); g = np.full(len(b['v']), 3 * wide)
        if len(i):
            g[i] = heads.fields({'v': b['v'][i], 'n': b['n'][i]}, skin, x, wide, min(24, len(skin.p)))[0]
        new[lv] = P.packed(b, g)
    if not all(new.values()):
        return None
    now = P.stored(new['full'], f); q_, now_ = (y[near['full'][f].any(1)] for y in (q, now)); there = (s.w * now_[s.tri]).sum(1) < 0
    return {**mark, **new} if border(v, f, q) > ROUGH * border(v, f, now) and s.a[on & there].sum() > KEPT * max(s.a[on].sum(), s.a[there].sum()) else None


def finished(rid, model, part, k, l, mark, borders=True):
    """A landmark's record and its area without specks, pinholes and (on soft parts, unless a border is not asked) teeth, and how many it had."""
    was, l, mark, count = mark, dict(l), dict(mark), np.zeros(3, int); numbers = lambda m: str([m.get(lv, {}).get('g') for lv in B.LEVELS]); seen = {numbers(mark): mark}
    for _ in range(12):                                 # (what is smooth on the skin may still have a tooth where it dips under it)
        new = smooth(rid, part, mark) if borders and rid.endswith(SOFT) and 't' in mark['full'] else None; mark = new or dict(mark); count[2] |= bool(new); some = 0
        for lv in B.LEVELS:
            if 't' in mark.get(lv, {}):
                mark[lv], n = clean(rid, model, part, lv, mark[lv]); count[:2] += n; some += n.sum()
        if not new and not some:                        # (without a speck a border may be found ragged that was not before)
            break
        if numbers(mark) in seen:                       # (it goes round and round: always the same one of them)
            mark = seen[min(list(seen)[list(seen).index(numbers(mark)):])]; break
        seen[numbers(mark)] = mark
    if numbers(mark) == numbers(was) and all(mark.get(lv) == was.get(lv) for lv in B.LEVELS):
        return l, was, 0 * count
    if count.any():
        full = B.meshes(model, 'full')[part]; now = P.Painted(full, P.stored(mark['full'], full['f'])); spots = [a if now.holds(a[:3]) else sum(now.middle(a[:3]), []) for a in mark['a']]
        mark['a'] = [a for i, a in enumerate(spots) if a not in spots[:i]]
        if not now.holds(l['p']) and P.Painted(full, P.stored(was['full'], full['f'])).holds(l['p']):
            P.pin(l, now, model, part)
        if count[2]:
            mark['mm2'] = round((joined(model, part, 'full')[1] * share(P.stored(mark['full'], full['f']))).sum() * 1e6)
    return l, mark, count


def painted(where, l, old, model, part, got, same=P.SAME, asked=('full',), clean=0.0):
    """An area painted by its rule (renew() of tools/cartilage/repaint.py), without the specks and the teeth of the triangles.
    No record and no area: what is there is this already, but for the share that may differ (same). clean: as fit() has it."""
    new, mark, text = P.renew(where, l, old, model, part, got, asked, -1, clean)
    if mark and 't' in mark['full']:
        new, mark, _ = finished(where.split()[0], model, part, l['id'], new, mark)
        if all('t' in old.get(lv, {}) and P.apart(B.meshes(model, lv)[part], mark[lv], old[lv]) <= same * mark['mm2'] * 1e-6 for lv in asked):
            return None, None, text
    return new, mark, text


def ground(mesh, p, n, w):
    """How the ground lies across a band at its places (p, and the way each faces): the way across, and how far along it and how high
    over the band's plane the nearest places of the ground are."""
    t = np.gradient(p, axis=0) if len(p) > 1 else np.cross(n, [[0.3, 0.5, 0.8]]); t = unit(t - (t * n).sum(1)[:, None] * n); s = np.cross(n, t); q = p[:, None] + s[:, None] * (ACROSS * w)[:, None]
    c = trimesh.proximity.closest_point(mesh, q.reshape(-1, 3))[0].reshape(q.shape) - p[:, None]; return s, (c * s[:, None]).sum(2), (c * n[:, None]).sum(2)


def half_way(p, n):
    """The places of a band with those half way between them."""
    q, m = np.repeat(p, 2, axis=0)[:-1], np.repeat(n, 2, axis=0)[:-1]; q[1::2], m[1::2] = (p[:-1] + p[1:]) / 2, unit(n[:-1] + n[1:]); return q, m


def under(mesh, lines, w):
    """The share of a band that lies under the ground, at its places and half way between them."""
    on = [ground(mesh, *half_way(x[:, :3], unit(x[:, 3:])), w) for x in (np.array(line, float).reshape(-1, 6) for line in lines)]
    return np.concatenate([(h > OVER + 0.00002)[np.abs(u) < 1.05 * w] for _, u, h in on]).mean()


def closer(p, n, w):
    """The same band with more places, on a smooth line through its own, wherever two of them stand too far apart."""
    d = np.linalg.norm(np.diff(p, axis=0), axis=1); k = np.maximum(np.ceil(d / min(STEP[0], STEP[1] * w) - 1e-6), 1).astype(int)
    if len(p) < 4 or k.max() == 1 or not d.all():
        return p, n
    at = np.r_[0, np.cumsum(d)]; x = np.concatenate([at[i] + d[i] * np.arange(k[i]) / k[i] for i in range(len(k))] + [at[-1:]])
    return CubicSpline(at, p)(x), unit(np.column_stack([np.interp(x, at, n[:, i]) for i in range(3)]))


def laid(mesh, p, n, w):
    """A band's places and the way each faces, so that it lies on the ground: at each place the lowest straight line across that has
    all of the ground below it, as close to the band's own slant as that lets it be. (No place is lifted by more than the half width.)"""
    p, n = closer(p, unit(n), w)
    for _ in range(9):
        s, u, h = ground(mesh, p, n, w); two = u[:, :, None] - u[:, None]; left, right = u <= 1e-6, u >= -1e-6; pair = left[:, :, None] & right[:, None]; two = np.where(np.abs(two) < 1e-7, 1e-7, two)
        lift = np.where(pair, (h[:, None] * u[:, :, None] - h[:, :, None] * u[:, None]) / two, -np.inf).max((1, 2)); lift = np.clip(np.where(np.isfinite(lift), lift, 0), 0, w); lean = (h - lift[:, None]) / np.where(np.abs(u) < 1e-6, np.inf, u)
        least, most = np.where(u > 1e-6, lean, -np.inf).max(1), np.where(u < -1e-6, lean, np.inf).min(1); slope = np.clip(np.where(least > most, (least + most) / 2, np.clip(0, least, most)), -1, 1)
        if len(p) > 4:
            lift, slope = (calmed(x[:, None], 1)[:, 0] for x in (lift, slope))
        lift = np.clip(lift + np.maximum((h - lift[:, None] - slope[:, None] * u).max(1), 0), 0, w); p, n = p + n * lift[:, None], unit(n - s * slope[:, None])
        if len(p) > 1:
            out = np.clip(ground(mesh, *half_way(p, n), w)[2].max(1)[1::2], 0, w); out = np.maximum(np.r_[out, 0], np.r_[0, out]); p = p + n * out[:, None]; lift = np.maximum(lift, out)
        if lift.max() < OVER / 2:
            break
    return p, n


def on_ground(l, mark, model, part):
    """A landmark drawn as a band, laid on the ground on every level where more than a little of it lies under it, or None."""
    new = dict(mark); l = dict(l)
    for lv in B.LEVELS:
        if 'l' in (mark.get(lv) or ()):
            mesh, w = B.meshes(model, lv)[part]['mesh'], mark[lv].get('w', 0.3) / 1000
            if under(mesh, mark[lv]['l'], w) > SUNK:
                flat = [np.column_stack(laid(mesh, x[:, :3], x[:, 3:], w)) for x in (np.array(line, float).reshape(-1, 6) for line in mark[lv]['l'])]
                if under(mesh, flat, w) < under(mesh, mark[lv]['l'], w) / 2:
                    new[lv] = {**mark[lv], 'l': [[y for x in line for y in (*B.r5(x[:3]), *(round(float(c), 3) for c in x[3:]))] for line in flat]}
    if new == mark:
        return None
    x = np.vstack([np.array(line, float).reshape(-1, 6) for line in new['full']['l']]); spot = lambda a: [*B.r5((y := x[np.linalg.norm(x[:, :3] - a[:3], axis=1).argmin()])[:3]), *(round(float(c), 3) for c in y[3:])]
    new['a'] = [spot(a) for a in mark['a']]; l['p'], l['n'] = (y := spot(l['p']))[:3], y[3:]; return l, new


def job(arg):
    """The areas of one part, on every level: those that lose a speck, a pinhole or a ragged border, and the bands that are laid on the ground."""
    rid, part, _, ids, L, marks, whole = arg; model = rid if part in B.meshes(rid, 'full') else B.bone_home(part)
    bands = [(k, *got, np.array([0, 0, 0, 1])) for k in (ids if model else ()) if 'l' in marks[k]['full'] and (got := on_ground(L[k], marks[k], model, part))]
    return bands + [(k, new[0], new[1], np.append(new[2], 0)) for k in (ids if model else ()) if 'l' not in marks[k]['full'] and (new := finished(rid, model, part, k, L[k], marks[k], k not in whole))[2].any()]


def main(check=False, only=('',)):
    pages, jobs, new, text = {}, [], {}, {}
    for rid, landmarks, _ in levels.pages():
        page = pages[rid] = P.Page(rid); parts = {}
        for l in landmarks:
            if not rid.endswith(NOT) and any(o in f'{rid} {l["id"]}' for o in only) and l['id'] in page.marks and (not l['part'].startswith(LEAVE) or 'l' in page.marks[l['id']]['full']):
                parts.setdefault(l['part'], []).append(l['id'])
        jobs += [(rid, part, None, ids, page.by, page.marks, set(heads.heads_of(page, part)) if rid.endswith('_muscles') else ()) for part, ids in parts.items()]
    for (rid, *_), found in P.shared_out(job, jobs):
        for k, l, mark, count in found:
            new.setdefault(rid, {})[k] = l, mark; text[rid] = text.get(rid, 0) + count
    for rid, d in new.items():
        print(f'{rid}: {len(d)} landmarks, {text[rid][0]} specks, {text[rid][1]} pinholes, {text[rid][2]} ragged borders, {text[rid][3]} bands that dipped into the bone')
        if not check:
            pages[rid].write(d)
    n = sum(map(len, new.values())); print(f'{n} landmarks ' + ('would be' if check else 'were') + ' tidied'); return n


if __name__ == '__main__':
    flags = sys.argv[1:]; n = main('--check' in flags, [a for a in flags if not a.startswith('--')] or [''])
    sys.exit(1 if '--check' in flags and n else 0)
