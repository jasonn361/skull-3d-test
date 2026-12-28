"""Lifts the finished nerves or vessels of a layer off the ligaments and joint capsules they stand in, and leaves everything
else about them as it is: for ligaments that were laid anew, or added, after the layer was built.

    LAYER=nerve  REGION=upper_limb python tools/vessels/off_ligaments.py WORK BUILT  # -> WORK/lines.json, and the parts that moved
    python tools/vessels/relay.py upper_limb_nerves WORK <those parts>               # the models, pins and lines
    LAYER=nerve  REGION=upper_limb python tools/vessels/planes.py WORK               # the check
    (then the same with LAYER=vessel: the vessels give way to the nerves)
BUILT is the folder in which build_paths.py laid the layer: its report says from which lines of the source each piece is made.
--again PART,...   only these parts are worked out, once more; the others stand as WORK/lines.json has them from the run before
--drawn PIECE,...  a piece that starts from its way in routes_<region>.py (DRAWN), not from its finished line: that way was changed
--led LINE,...     a line of the source ("Plantar arch.r#0") whose way in routes_<region>.py (ROUTES) was changed: its finished line
                   is led through that way, and where the way has moved it, it is laid by the rules that build a layer (ORDER,
                   the ligaments, the muscles, bones and nerves, and the other lines where they are now); the rest of it is
                   lifted like any other line. A line that left it, or ran into it, where it no longer runs needs a way of
                   its own that brings its end there ('start', 'end'), and is named here too.

A line is moved by no more than its tube stands in a ligament, and the move runs out along it. Nothing else may get nearer
to it than it was before: where the tube already lay in a muscle or against another tube, it may stay so but not go deeper
(planes.py lays every line with the full rules when a layer is built from its source; a routes file with BANDS has the
ligaments among them). The lines are taken in the order in which a layer is built, the arteries first, of two the thicker
one first: a line keeps off those before it and off every thicker one, and the thinner ones after it give way to it (the
artery behind the knee comes off the ligaments there only when the small vein that crosses behind it makes room; the thick
vein beside it stays). Lines that join stay joined: a branch goes along with the line it leaves.
What a line may run through (routes_<region>.py THROUGH) it may run through here too."""
import json
import os
import shutil
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from surf import ROOT, arc, even, step01  # noqa: E402
import planes  # noqa: E402
from planes import COVER, GAP, SOFT, STEP, STEP_MAX, Band, Keep, World, across, around, beneath, eased, laid, over, relax, routed, routes_of, short, signed, smooth, spline, through, turns  # noqa: E402

ROUNDS = 30           # (of spreading the move along the line, and pushing the line out again)
PUSHES = 10
RUN_OUT = 12          # a move of d mm runs out over 12 times the root of d on either side: a bend of no less than 3 cm radius
YIELD = 0.2           # how strongly a muscle holds a line against a ligament (0.7): between the two, the muscle gives way,
                      # and where it lies right on the ligament and leaves the line no room, it gives way altogether
FOLDER = {'nerve': '{}_nerves', 'vessel': '{}_vessels'}
MOVED = 0.0002        # (metres) less than this is no move
LED = 0.0003          # a line led through a changed way: further than this from its finished course, the rules lay it,
BLEND = 0.008         # and they run out over 8 mm of the stretch that the way has left where it was


def led_through(P, R, way, stiff):
    """The finished line P (points 1 mm apart, radius R) led through a changed way, and its radius along the new line.
    planes.routed() draws the whole line anew, the stretch it leaves alone through every 8th of its points: right for a
    line of the source, but it cuts the corners of a finished one. Here every point further than 12 + 8 mm from the led
    stretch stays exactly where it was."""
    Q, at = routed(P, way, stiff)
    n = len(P)
    place = np.interp(np.arange(len(Q)), at, np.arange(n))                     # (for each new point: its place on P)
    W = np.array([p for p in way if not isinstance(p, str)], float)
    i0 = 0 if way[0] == 'start' else int(np.linalg.norm(P - W[0], axis=1).argmin())
    i1 = n - 1 if way[-1] == 'end' else int(np.linalg.norm(P - W[-1], axis=1).argmin())
    a, b = min(i0, i1) - 12, max(i0, i1) + 12                                  # (routed's lead)
    t = (step01((place - a + 8) / 8) * step01((b + 8 - place) / 8))[:, None]
    was = np.column_stack([np.interp(place, np.arange(n), P[:, c]) for c in range(3)])
    return t * Q + (1 - t) * was, np.interp(place, np.arange(n), R)


def finished(region, built, routes, drawn, led=()):
    """[{part, piece, k, P, R, source}] every line of the layer as its models have it, points 1 mm apart"""
    report = json.load(open(os.path.join(built, 'raw_report.json')))
    made = {(part, info['object']): info['from'] for part, pieces in report.items() if part != '_moved' for info in pieces}
    kept = json.load(open(os.path.join(ROOT, 'tools', 'follow', 'lines', FOLDER[planes.LAYER].format(region) + '.json')))
    L = []
    for part, pieces in kept.items():
        for piece, lines in pieces.items():
            for k, line in enumerate(lines):
                a = np.asarray(line, float)
                a = a[np.r_[True, np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1) > 1e-9]]
                if piece in drawn:
                    way = spline(routes.DRAWN[piece]['lines'][k])
                    a = np.column_stack([way, np.interp(arc(way) / arc(way)[-1], arc(a) / arc(a)[-1], a[:, 3])])
                P = even(a[:, :3], STEP) if len(a) > 1 else a[:, :3]
                R = np.interp(arc(P), arc(a), a[:, 3]) if len(a) > 1 else a[:, 3]
                source = made[part, piece][k]
                by, free = [n for n in source if n in led], None
                if by:                                     # (its finished line led through its way, as planes.py leads the source's)
                    spec = routes.ROUTES[by[0]]
                    if len(by) > 1 or any(e in spec['way'] and source[at] != by[0] for e, at in (('start', 0), ('end', -1))):
                        raise SystemExit(f"--led: {part} {piece} is joined from {source}; one of them can be led, and not at the end where the next begins")
                    Q, R = led_through(P, R, spec['way'], getattr(routes, 'STIFF', 0))
                    for e, at in spec.get('on', {}).items():                   # (an end that joins its parent at another place)
                        s = arc(Q)
                        away, J = (s if e == 'start' else s[-1] - s), np.array(at[1] if isinstance(at[0], str) else at, float) - Q[0 if e == 'start' else -1]
                        Q = Q + J * step01(1 - away / np.clip(8 * np.linalg.norm(J), 0.006, 0.6 * max(s[-1], 0.01)))[:, None]
                    P = even(Q, STEP)
                    R = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(R)), R)
                    s = arc(P)                             # (where the way has moved it: only there do the rules lay it)
                    moved = np.where(cKDTree(even(a[:, :3], STEP / 4)).query(P)[0] > LED)[0]
                    free = step01(1 - np.abs(s[:, None] - s[moved][None]).min(1) / BLEND) if len(moved) else np.zeros(len(P))
                L.append({'part': part, 'piece': piece, 'k': k, 'old': a, 'P0': P, 'P': P.copy(), 'R': R, 'source': source, 'led': by[0] if by else None, 'free': free})
    missing = set(led) - {l['led'] for l in L}
    if missing:
        raise SystemExit(f'--led names lines that no piece is made of: {sorted(missing)}')
    return kept, L


def joined(L):
    """l['on'][end] = (line, its point): which end sits on which other line. Of two ends that meet, the thinner line's goes along."""
    owner = np.concatenate([np.column_stack([np.full(len(l['P']), i), np.arange(len(l['P']))]) for i, l in enumerate(L)])
    tree = cKDTree(np.concatenate([l['P'] for l in L]))
    rank = lambda i: (float(L[i]['R'].max()), len(L[i]['P']), -i)   # noqa: E731
    for i, l in enumerate(L):
        l['on'] = {}
        for e in (0, len(l['P']) - 1):
            best = None
            for c in tree.query_ball_point(l['P'][e], 0.004):
                m, j = int(owner[c][0]), int(owner[c][1])
                o = L[m]
                d = float(np.linalg.norm(o['P'][j] - l['P'][e]))
                if m == i or d > max(0.001, o['R'][j] + 0.0003):
                    continue
                inner = min(j, len(o['P']) - 1 - j) > 2
                if (inner or rank(m) > rank(i)) and (best is None or (inner, -d) > best[0]):
                    best = (inner, -d), m, j
            if best:
                l['on'][e] = best[1:]


def hosts_first(L):
    order, seen = [], set()

    def visit(i, way=()):
        if i in seen or i in way:
            return
        for m, _ in L[i]['on'].values():
            visit(m, way + (i,))
        seen.add(i)
        order.append(i)
    # (as when a layer is built: the arteries first, the veins lie down beside them; of two the thicker one first)
    for i in sorted(range(len(L)), key=lambda i: (not L[i]['part'].startswith('artery.'), -L[i]['R'].max(), -len(L[i]['P']))):
        visit(i)
    return order


def lifted(world, routes, L, i, at=None):
    """The line L[i] off its ligaments. Returns its new points. `at`: where the line lies now, if not on its finished course
    (its ends have gone along with the lines they sit on already)."""
    l = L[i]
    S, R, n = (l['P0'] if at is None else at), l['R'], len(l['P0'])
    if n < 3:
        return S.copy()
    w, start = np.ones(n), np.zeros_like(S)
    s = arc(S)
    for e, (m, j) in l['on'].items():                      # (an end on a line that has moved goes along)
        shift = (L[m]['P'][j] - L[m]['P0'][j]) * (at is None)
        far, away = float(np.linalg.norm(shift)), s if e == 0 else s[-1] - s
        start += shift * step01(1 - away / np.clip(8 * far, 0.006, 0.6 * max(s[-1], 0.01)))[:, None]
        w *= step01(away / max(0.002, float(L[m]['R'][j]) + 0.001))
    pad = float(R.max()) + 0.006
    keep = []
    for names, clearance in ((world.around, None), (world.sheets, R), (world.nerves, R + GAP), (world.bone, R + GAP)):
        for k, sel in world.near(names, S, pad):
            if clearance is None:
                sel = sel[~through(routes, l['source'], short(k), S[sel])]
            if not len(sel):
                continue
            want = clearance if clearance is not None else R + GAP if k in world.firm else np.minimum(R, SOFT)
            if k in world.ligaments:
                keep.append(Band(world, k, sel, want, 0.7, S))
                continue
            c = want.copy()                                # (no nearer than it was: only a ligament lifts it)
            c[sel] = np.minimum(want[sel], signed(world.side(k).s, S[sel]))
            keep.append(Keep(world, k, sel, c, YIELD if k in world.muscles and k not in world.firm else 0.7))
    tubes = []
    for m, o in enumerate(L):
        if m == i or len(o['P']) < 2 or np.any(o['P'].min(0) - pad > S.max(0)) or np.any(o['P'].max(0) + pad < S.min(0)):
            continue
        d, q = cKDTree(o['P0']).query(S)
        c = np.minimum(R + o['R'][q] + GAP, d)             # (no nearer than it was)
        if o['led'] and o['stands']:                       # (where its way has moved it, it was not there before: the full distance)
            q = cKDTree(o['P']).query(S)[1]
            c = np.where(o['free'][q] > 0, R + o['R'][q] + GAP, c)
        if d.min() < pad or o['led']:                      # (one that comes later gives way to this line, unless it is the thicker of the two)
            tubes.append((cKDTree(o['P']), c * (o['stands'] or o['R'][q] > R)))
    soft = lambda near, P: ((k, s) for k, sel in near for s in [sel[~through(routes, l['source'], short(k), P[sel])]] if len(s))   # noqa: E731

    def pushed(E, firm=False):
        for _ in range(PUSHES):
            P, D = S + E, np.zeros_like(S)
            for k in keep:
                if firm and k.w == YIELD:                  # (the muscles have had their say)
                    continue
                r = k.need(P)
                if r is not None:
                    D[r[0]] += r[1]
            for tree, c in tubes:
                d, q = tree.query(P, distance_upper_bound=float(c.max()) + 1e-6)
                hit = np.where(np.isfinite(d) & (d < c - 1e-6))[0]
                if len(hit):
                    v = P[hit] - tree.data[q[hit]]
                    D[hit] += across(P, hit, 0.7 * v / np.maximum(d[hit], 1e-9)[:, None] * (c - d)[hit][:, None])
            D *= w[:, None]
            size = np.linalg.norm(D, axis=1)
            if size.max() < 2e-5:
                break
            E = start + eased(E - start + D * np.minimum(1, STEP_MAX / np.maximum(size, 1e-12))[:, None], 2, w)
        return E
    E = pushed(over(world, S + start, R, w, soft) - S)     # (first out from beneath them)
    for i in range(ROUNDS):
        far = float(np.linalg.norm(E - start, axis=1).max()) * 1000
        spread = smooth(E - start, 200 * max(0.3, RUN_OUT * far ** 0.5 / 25) ** 4)
        spread += (np.linspace(1, 0, n)[:, None] * (E - start - spread)[0] + np.linspace(0, 1, n)[:, None] * (E - start - spread)[-1]) if n < 12 else 0
        new = pushed(start + spread)
        if i % 5 == 4:
            new = pushed(over(world, S + new, R, w, soft) - S)
        still, E = float(np.abs(new - E).max()), new
        if still < 3e-5:
            break
    allowed = np.maximum(getattr(routes, 'BEND', planes.BEND), turns(S) + 5)
    for _ in range(ROUNDS):                                # (and no kink that was not there)
        sharp = np.clip(turns(S + E) - allowed, 0, None)
        if not sharp.any():
            break
        k = eased(around(np.where(sharp > 0, np.clip(sharp / 15, 0.3, 1), 0), 9), 6) * w
        E = pushed(E + k[:, None] * (eased(S + E, 10) - S - E))
    return S + pushed(E, True)                             # (where a muscle lies right on a ligament, the line is left on the ligament)


def anew(world, routes, L, i):
    """The line L[i], which starts from a changed way: where the way has moved it, laid by the rules that build a layer; the
    rest of it lifted off its ligaments. Returns its new points."""
    l = L[i]
    S, R, n = l['P0'].copy(), l['R'], len(l['P0'])
    if n < 3:
        return S
    w, s, seats = l['free'].copy(), arc(S), {}
    for e, (m, j) in l['on'].items():                      # (an end on a line that has moved goes along)
        shift = L[m]['P'][j] - L[m]['P0'][j]
        far, away = float(np.linalg.norm(shift)), s if e == 0 else s[-1] - s
        S += shift * step01(1 - away / np.clip(8 * far, 0.006, 0.6 * max(s[-1], 0.01)))[:, None]
        w *= step01(away / max(0.002, float(L[m]['R'][j]) + 0.001))
        seats[m] = j
    pad, tubes = float(R.max()) + 0.012, []
    for m, o in enumerate(L):
        if m == i or len(o['P']) < 2 or np.any(o['P'].min(0) - pad > S.max(0)) or np.any(o['P'].max(0) + pad < S.min(0)):
            continue
        own = np.zeros(n, bool)                            # (where the two belong together: no pushing apart there)
        if not o['stands']:                                # (one that comes later gives way to this line, unless it is the thicker of the two)
            own |= o['R'][cKDTree(o['P']).query(S)[1]] <= R
        if m in seats:
            own |= np.linalg.norm(S - o['P'][seats[m]], axis=1) < o['R'][seats[m]] + R.max() + 0.003
        for e, (mm, j) in o['on'].items():
            if mm == i:                                    # (it ends on this line)
                own |= np.linalg.norm(S - o['P'][e], axis=1) < 0.010
            elif mm in seats:                              # (two branches of one vessel, side by side where they leave it)
                own |= np.linalg.norm(S - o['P'][e], axis=1) < 0.008
        tubes.append((cKDTree(o['P']), o['R'], own))
    soft = lambda near, P: ((k, s) for k, sel in near for s in [sel[~through(routes, l['source'], short(k), P[sel])]] if len(s))   # noqa: E731
    name = l['led']
    rule = routes.ORDER.get(name, routes.ORDER.get(name.partition('#')[0]))
    if rule:
        S = laid(world, S, R, w, rule)
    S = over(world, S, R, w, soft)
    limit = np.full(n, float(getattr(routes, 'BEND', planes.BEND)))
    for line, at, reach, most, _ in getattr(routes, 'BENDS', []):
        if line in (name, name.partition('#')[0]):
            limit[np.linalg.norm(S - np.array(at), axis=1) < reach / 1000] = most
    return lifted(world, routes, L, i, relax(world, S, R, w, soft, tubes, limit))


def deep(world, routes, l, P):
    """[(ligament, how deep the tube stands in it, over how many mm)], and how far beneath its outer face it runs"""
    out = []
    for k, sel in world.near(world.ligaments, P, COVER):
        sel = sel[~through(routes, l['source'], short(k), P[sel])]
        far = beneath(world, k, P[sel])[1] if len(sel) else np.zeros(0)
        if np.isfinite(far).any():
            out.append((short(k) + ' (beneath it)', float(far.max()), int(np.isfinite(far).sum())))
    for k, sel in world.near(world.ligaments, P, float(l['R'].max())):
        sel = sel[~through(routes, l['source'], short(k), P[sel])]
        if len(sel):
            d = l['R'][sel] - signed(world.side(k).s, P[sel])
            if d.max() > 0.0003:
                out.append((short(k), float(d.max()), int((d > 0.0003).sum())))
    return out


def main():
    region, (work, built) = os.environ['REGION'], sys.argv[1:3]
    more = dict(zip(sys.argv[3::2], (x.split(',') for x in sys.argv[4::2])))
    again, drawn, led = more.get('--again'), more.get('--drawn', []), more.get('--led', [])
    routes, world = routes_of(region), World(region)
    if not world.ligaments:
        raise SystemExit(f'{planes.routes_path(region)} does not ask for the ligaments (BANDS)')
    kept, L = finished(region, built, routes, drawn, led)
    joined(L)
    for l in L:
        l['stands'] = bool(again) and l['part'] not in again
    if again:                                              # (the others stand where the run before laid them)
        before = json.load(open(os.path.join(work, 'lines.json')))
        for l in L:
            line = before[l['part']][l['piece']][l['k']]
            if l['stands'] and line != kept[l['part']][l['piece']][l['k']]:
                l['P'] = np.asarray(line, float)[:, :3]
    parts, left = {}, []
    for i in hosts_first(L):
        l = L[i]
        world.line = l['source']
        if not l['stands']:
            l['P'] = (anew if l['led'] else lifted)(world, routes, L, i)
            l['stands'] = True
        far = np.linalg.norm(l['P'] - l['P0'], axis=1)
        if l['led']:                                       # (how far its new course lies from the old one)
            was = cKDTree(even(l['old'][:, :3], STEP / 4))
            off = was.query(l['P'])[0]
            parts[l['part']] = max(parts.get(l['part'], 0.0), float(off.max()))
            kept[l['part']][l['piece']][l['k']] = np.round(np.column_stack([l['P'], l['R']]), 6).tolist()
            print(f"{l['part']} {l['piece']}#{l['k']}: led along its way, {arc(l['P'])[-1] * 1000:.0f} mm long ({arc(l['old'])[-1] * 1000:.0f} before), up to "
                  f"{off.max() * 1000:.1f} mm from its old course; the rules moved it up to {far.max() * 1000:.1f} mm off the way")
        elif far.max() > MOVED:
            parts[l['part']] = max(parts.get(l['part'], 0.0), float(far.max()))
            kept[l['part']][l['piece']][l['k']] = np.round(np.column_stack([l['P'], l['R']]), 6).tolist()
            more = float((turns(l['P']) - turns(l['P0'])).max())
            before = max([d for _, d, _ in deep(world, routes, l, l['P0'])] + [0.0])
            print(f"{l['part']} {l['piece']}#{l['k']}: moved up to {far.max() * 1000:.1f} mm over {int((far > MOVED).sum())} of {len(far)} mm, "
                  f"stood {before * 1000:.1f} mm in a ligament{f', bends {more:.0f} degrees more' if more > 10 else ''}")
        left += [(l['part'], f"{l['piece']}#{l['k']}", *row) for row in deep(world, routes, l, l['P'])]
    for part, line, name, d, over in sorted(left, key=lambda r: -r[3]):
        print(f'still {d * 1000:.1f} mm in {name} over {over} mm: {part} {line}')
    os.makedirs(work, exist_ok=True)
    with open(os.path.join(work, 'lines.json'), 'w') as f:
        json.dump(kept, f)
    for f in ('raw_report.json', 'settled.json'):          # (planes.py's check reads them)
        shutil.copy(os.path.join(built, f), work)
    print(f'{len(parts)} parts moved, at most {max(parts.values(), default=0) * 1000:.1f} mm; {len(left)} places are left')
    print(' '.join(sorted(parts)))


if __name__ == '__main__':
    main()
