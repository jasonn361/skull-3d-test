"""The check of tools/follow (README.md): the nerves and vessels in the models move as shares.py worked it out, and no
line folds, comes off its trunk or leaves its bone in any movement of content/joints.json or any Play.

  python tools/follow/check.py [SET ...]   (none given: every set whose lines are kept in tools/follow/lines)

1. Every part of the set's layers has its middle lines in every level of detail: the lines kept in tools/follow/lines (a
   layer that was built again and not put through shares.py has none), with bones of the set and shares that sum to 1. The
   lighter levels have the same stations as the finest, only fewer, so all levels move alike.
2. Every point of a model belongs to the place of its lines that it lies nearest to.
3. Every movement of a joint, and every Play of a muscle or a group (several joints at once), is tried on the lines as
   the finest models hold them, at its end and three times on the way there:
   - a line that starts from another, or ends in it, stays on it;
   - a line that lies on a bone stays with it, on one that does not move too (tests/layers_move.mjs asks this in the app
     of the bones that move: 5 mm), if it goes with that
     bone or one that a joint joins to it (the artery of the second toe passes the first phalanx of the big one at 2 mm)
     and has room to: where it goes over from one bone to the next and is pressed or drawn out as far as it may be on the
     whole of the way, it lies off the first bone at the one end of it and off the second at the other (in front of the
     bent elbow, where the humerus and the radius come together and the radial nerve lies on both);
   - no line is folded back on itself but for a few short steps, none is drawn out much further than the muscles are.
"""
import os, sys
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import shares  # noqa: E402

MM = 0.001
FORK = 1.0 * MM        # how far the end of a branch may come off its trunk
OFF_BONE = 5.0 * MM    # how far a line may end from where the bone it lies on takes it
FULL = 0.9             # ... unless it has no room to: a step of a line that is this near to its limits has none left (shares.SAFE)
FOLDED = 1 / 1000      # of all steps along the lines, how many may fold back on themselves (in the fold of the groin or behind a bent knee the muscles do)
LONGEST = 1.1 * shares.STRETCH
WAY = (0.25, 0.5, 0.75)   # how far on the way every movement and every Play is held too


def kept(name):
    return all(os.path.exists(os.path.join(shares.KEPT, f'{folder}.json')) for folder, _ in lib.layers_of(name))


def models(name, S, bones, say):
    """The lines as the models hold them, against the kept ones S: the shares of every station (I, w, mean) of the finest
    level, numbered as `bones` are."""
    at = {b: i for i, b in enumerate(bones)}
    I, w, mean = np.zeros((S.n, 3), int), np.zeros((S.n, 3)), np.zeros(S.n)
    for folder, stem in lib.layers_of(name):
        for level in lib.LEVELS:
            parts = lib.parts_of(os.path.join(lib.ROOT, 'models', folder, f'{stem}_{level}.glb'))
            for pid, d in parts.items():
                what, t, lines = f'{pid} ({level})', d.get('tube'), S.of_part(folder, pid)
                if t is None:
                    say(f'{what}: no middle lines in the model: run tools/follow/shares.py {name}')
                    continue
                if len(t['lines']) != len(lines):
                    say(f'{what}: {len(t["lines"])} lines, tools/follow/lines has {len(lines)}: run tools/follow/shares.py {name}')
                    continue
                here = np.concatenate([np.arange(l['first'], l['first'] + l['n']) for l in lines])
                gap, k = cKDTree(S.X[here]).query(t['x'])
                k = here[k]
                if gap.max() > 0.01 * MM or (level == 'full' and len(k) != len(here)):
                    say(f'{what}: its lines are not those of tools/follow/lines ({gap.max() / MM:.1f} mm off): run tools/follow/shares.py {name}')
                    continue
                strange = [b for b in t['bones'] if b not in at]
                if strange:
                    say(f'{what}: goes with {", ".join(strange)}, which the set has no bone for')
                    continue
                if (np.abs(t['W'].sum(axis=1) - 1) > 1e-6).any() or (np.diff(t['W'], axis=1) > 1e-4).any():
                    say(f'{what}: shares that do not sum to 1, or not the heaviest first')
                J = np.array([at[b] for b in t['bones']])[t['I']]
                if level == 'full':
                    # (two lines of a part may meet in one place: each its own station)
                    I[here], w[here], mean[here] = J, t['W'], t['mean']
                else:
                    W, F = np.zeros((len(k), len(bones))), np.zeros((len(k), len(bones)))
                    np.add.at(W, (np.arange(len(k))[:, None], J), t['W'])
                    np.add.at(F, (np.arange(len(k))[:, None], I[k]), w[k])
                    twin = np.isin(k, np.flatnonzero(cKDTree(S.X[here]).query(S.X[here], k=2)[0][:, 1] < 0.02 * MM))
                    if (np.abs(W - F).max(axis=1)[~twin] > 1e-3).any() or (np.abs(t['mean'] - mean[k])[~twin] > 0.01).any():
                        say(f'{what}: other shares than the finest level')
                # every point where it lies nearest
                s, u = np.floor(t['at']).astype(int), t['at'] - np.floor(t['at'])
                place = t['x'][s] + u[:, None] * (t['x'][s + 1] - t['x'][s])
                own, ends = np.linalg.norm(d['v'] - place, axis=1), np.cumsum(np.r_[0, t['lines']])
                a = np.setdiff1d(np.arange(len(t['x'])), ends[1:] - 1)
                fine = np.concatenate([t['x'][a] + q * (t['x'][a + 1] - t['x'][a]) for q in np.linspace(0, 1, 5)])
                off = own - cKDTree(fine).query(d['v'])[0]
                if off.max() > 3 * MM and (off > 1 * MM).mean() > 0.02:
                    say(f'{what}: {int((off > 1 * MM).sum())} of {len(off)} points belong to another place of the line than the one they lie on')
    return I, w, mean


def starts(S, links):
    """The ends that start from another line or end in it, and the lines as they run on into one another (shares.starts,
    shares.runs)."""
    li, lj, gap = links
    end = np.zeros(S.n, bool)
    end[[l['first'] for l in S.lines]] = end[[l['first'] + l['n'] - 1 for l in S.lines]] = True
    kind = np.array([l['part'].split('.')[0] for l in S.lines])[S.line]
    meet = (end[li] | end[lj]) & (kind[li] == kind[lj]) & (gap + S.R[li] + S.R[lj] <= np.maximum(S.R[li], S.R[lj]) + 0.5 * MM)
    ends, _, meets = shares.starts(S, shares.beside(S, links), np.where(meet, shares.JOIN, 0.0), end)
    return ends, shares.runs(S, ends, meets)[0]


def forks(S, A, I, w, ends):
    """How far each of the ends of starts() comes off the place it starts from, at most, and in which movement."""
    a, b, c, t = ends
    t = t[:, None]
    worst, at = np.zeros(len(a)), np.zeros(len(a), int)
    was = np.linalg.norm(S.X[a] - (1 - t) * S.X[b] - t * S.X[c], axis=1)
    for m in range(len(A.T)):
        X = lib.placed(S.X, I, w, S.mean, A.T[m])
        off = np.linalg.norm(X[a] - (1 - t) * X[b] - t * X[c], axis=1) - was
        at[off > worst] = m
        worst = np.maximum(worst, off)
    return worst, at


def no_room(S, A, D, I, w, t, ends, runs, off):
    """Which of the stations `off`, that end off the bone they lie on, have no room to stay with it. One way along its
    run such a station comes to where the line goes with that bone, and on the way there the shares change about as fast
    as they may: with all the room that is left on it the station would still end more than OFF_BONE off. The other way
    the line goes over to another bone, or to the line it starts from, and does not come back first: one that only leaves
    its bone for a while had room to stay."""
    out = np.zeros(S.n, bool)
    W = np.zeros((S.n, len(A.bones)))
    np.add.at(W, (np.arange(S.n)[:, None], I), w)
    tight = np.ones(S.n)                            # (of the step to the next station; two lines that run on meet in one place)
    tight[S.ei] = np.maximum(t['tight'], (t['stretch'] - 1) / (shares.STRETCH - 1))
    trunk = np.isin(np.arange(S.n), ends[0])
    for run in runs:
        for i in np.flatnonzero(np.isin(run, off)):
            b, m = t['drift_to'][run[i]], t['drift_at'][run[i]]
            for s, back in ((run[i:], run[i::-1]), (run[i::-1], run[i:])):
                gap = np.linalg.norm(lib.placed(S.X[s], I[s], w[s], S.mean[s], A.T[m]) - (S.X[s] @ A.T[m, b, :3, :3].T + A.T[m, b, :3, 3]), axis=1)
                there = np.flatnonzero(gap <= OFF_BONE)
                if not len(there):
                    continue
                s = s[:there[0] + 1]
                same = S.line[s[1:]] == S.line[s[:-1]]
                used = np.where(same, tight[np.minimum(s[1:], s[:-1])], 1)
                change = np.where(same, np.abs(np.diff(W[s, b])), 0)
                full = used >= FULL / 2
                if not full.any():
                    continue
                left = (change[full] / used[full]).max() * np.maximum(1 - used / FULL, 0).sum()
                if gap[0] * (1 - left / max(1 - W[s[0], b], 1e-6)) <= OFF_BONE:
                    continue
                share = W[back, b]
                other = trunk[back] | (D[back, I[back, 0]] < D[back, b])
                gone = np.flatnonzero(other)
                if len(gone) and (share[:gone[0] + 1] <= np.minimum.accumulate(share[:gone[0] + 1]) + 0.02).all():
                    out[run[i]] = True
    return out


def check(name):
    bad = []
    say = lambda text: bad.append(text)
    S = shares.Stations(name, {}, kept=True)
    J = lib.joints()
    A = shares.Bones(name, [m for m, d in J['motions'].items() if d.get('kind') != 'follow'], plays=True, way=WAY)
    I, w, S.mean = models(name, S, A.bones, say)
    if not bad:
        links = shares.side_links(S)
        D = A.distances(S)
        t = shares.Trial(S, A, D).run(I, w, links)
        where = lambda s: f'{S.lines[S.line[s]]["part"]} at {np.round(S.X[s], 3).tolist()}'
        ends, runs = starts(S, links)
        off, at = forks(S, A, I, w, ends)
        for e in np.flatnonzero(off > FORK):
            say(f'{where(ends[0][e])}: comes {off[e] / MM:.1f} mm off the line it starts from ({A.ids[at[e]]})')
        block, _ = shares.blocks_of(A)
        ours = block[:, None] == block[None, :]
        for j in J['joints'].values():
            k = [A.bones.index(b) for b in j.get('bones') or [] if b in A.bones]
            ours[np.ix_(k, k)] = True
        on = np.where(ours[I[:, 0], t['drift_to']], t['drift'], 0.0)
        free = no_room(S, A, D, I, w, t, ends, runs, np.flatnonzero(on > OFF_BONE))
        between, on = on[free], np.where(free, 0.0, on)
        for s in np.flatnonzero(on > OFF_BONE):
            say(f'{where(s)}: ends {on[s] / MM:.1f} mm from where {A.bones[t["drift_to"][s]]} takes it, on which it lies ({A.ids[t["drift_at"][s]]})')
        back = t['press'] < 0
        if back.sum() > FOLDED * len(back):
            e = int(t['press'].argmin())
            say(f'{int(back.sum())} of {len(back)} steps along the lines fold back on themselves, the most at {where(S.ei[e])} ({A.ids[t["press_at"][e]]})')
        if t['stretch'].max() > LONGEST:
            say(f'{where(S.ei[int(t["stretch"].argmax())])}: drawn out to {t["stretch"].max():.1f} times its length')
        print(f'{name}: {len(S.lines)} lines of {len({(l["folder"], l["part"]) for l in S.lines})} nerves and vessels in {A.single} movements and {A.plays} Plays, at their ends and {len(WAY)} times on the way; {len(ends[0])} forks, the widest {off.max(initial=0) / MM:.1f} mm apart; '
              f'on a bone at most {on.max() / MM:.1f} mm off it{f" (and {len(between)} places without room to stay on theirs, up to {between.max() / MM:.0f} mm off)" if len(between) else ""}; {int(back.sum())} of {len(back)} steps folded back; drawn out {t["stretch"].max():.1f} times at most')
    for text in bad[:20]:
        print('  ' + text)
    if len(bad) > 20:
        print(f'  ... and {len(bad) - 20} more')
    return len(bad)


def main():
    names = sys.argv[1:] or [n for n in lib.SETS if kept(n)]
    if not names or any(n not in lib.SETS for n in names):
        raise SystemExit(__doc__)
    bad = sum(check(n) for n in names)
    print(f'FOLLOW: {"FAIL" if bad else "PASS"} ({", ".join(names)})')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
