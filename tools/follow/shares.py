"""Steps 1 and 3 of tools/follow (README.md): how the middle line of every nerve and vessel goes when a joint moves.

A nerve or a vessel is a hose round a middle line (js/follow_tube.js): the line moves, and every cross-section stays
square on it and keeps its size. Here it is worked out how the line goes: for every station (a place every few
millimetres along it) the bones that carry it, their shares, and how much of the short way round the joint it takes.
(Left to the app's general rule, each point of a part follows the bones nearest to it: the near and the far side of a
tube then go different ways, so it swells where a joint bends, a line can fold back on itself, and a bone that only lies
near, a rib beside the arm's vessels, the ischium beside the thigh's, pulls on it.)

  python tools/follow/shares.py SET stations     ->  WORK/stations.json (the places along the middle lines)
  node   tools/follow/record.mjs URL VIEW WORK   ->  WORK/record.* (what the muscles there do in every joint movement)
  python tools/follow/shares.py SET              ->  the lines with their shares, written into models/<layer>/*_{full,medium,low}.glb
                                                      (_FOLLOW_AT, extras.follow, extras.tube: js/follow_tube.js)
  options: --lines <models folder>=<its build's work folder>, --work <folder> (default /tmp/follow_<SET>), --dry (no files),
           --to <folder> (into copies of the models there, for trying; the repository's stay as they are)
           --only <part>,<part>... (only these parts' shares are written, the others keep theirs: for a few lines that were
           laid on another course, tools/vessels/relay.py. The shares are found for the whole set all the same.)

How the shares of a station are found:
1. What lies beside it: the points of the muscles (recorded in the app) and of the bones within 18 mm, each counted by
   the surface it stands for and by its distance from the tube (to the fourth power, as the app's own rule; a bone
   counts from closer by than a muscle, so a nerve that lies on a bone stays on it). A line that runs along a finger or
   a toe goes with that one: what belongs to the next one does not count, however near it lies.
2. For every movement of content/joints.json: where those neighbours carry the station (the best stiff turn of them).
3. The shares of at most three bones that take the station nearest to those places in all movements. Bones that never
   move against one another cannot be told apart by that: there the nearer one is taken. In the open, where a whole row
   of bones lies about equally far off (behind the wall of the belly), the lines that run together agree on three.
4. The shares are evened out along the line (over about 8 mm, further for a thick tube), across the place where a branch
   leaves its trunk, and between lines that lie side by side, so a bundle stays a bundle. Far from the joint, where a
   hundredth of a share moves a line by millimetres, they are ironed too, so that it does not run in waves. And they
   change along a line no faster than leaves every step of it a part of its length, in every movement of a joint and in
   every Play of a muscle, which moves several joints at once: a line is not folded back on itself.
5. Then every movement and every Play is tried on the lines. Where a line still folds, or bends sharper than its own
   radius, the shares are evened out further there. Where a line lies on a bone, or would end up inside one, it is held to
   that bone, by as much as that takes (the rule of tests/layers_move.mjs: a point on a moved bone stays within 5 mm).
"""
import sys, os, re, json, shutil, itertools
import numpy as np
from scipy.spatial import cKDTree
import scipy.sparse as sp
import scipy.sparse.csgraph
from scipy.linalg import solveh_banded
from scipy.sparse.linalg import splu

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib  # noqa: E402
from crew import Crew  # noqa: E402
from pace import BEYOND, counting, within  # noqa: E402

MM = 0.001
STEP = (1.5 * MM, 3.0 * MM)   # a station every 1.2 radii of the tube, between these
EPS_BONE, EPS_SOFT = 1.0, 2.5  # mm added to a neighbour's distance: a bone counts from closer by than a muscle
FADE = (3.0, 8.0, 0.1)        # a bone further off than 3 mm counts less, from 8 mm on a tenth: among muscles the muscles decide
K_REF = 0.15                  # the usual weight of neighbours (mm2 / mm4) of a station that lies among muscles: its finding counts 1
NEAR = 10                     # the nearest bones a station may choose from
FAR = 300 * MM                # ... and none further off than this (its share has run out by then; cut off at half of this it left a step in the line)
MU = 2e-3                     # the pull to the nearer bone (m2 per m2), which decides between bones that move alike
TAU = 1e-7                    # what one more bone must win (m2, summed over the movements)
LEAST = 5e-4                  # a share smaller than this is none
K_NB = 48                     # the heaviest neighbours of a station that are kept
C_LOW, C_MAX = 0.03, 200      # what a station's neighbours count, between these (1: a station that lies among muscles)
FEW = 0.002                   # ... and under this next to nothing lies beside it, and it goes with its nearest bones
PRIOR = 0.02                  # a bone 1 mm further off counts as this many mm of misfit: it decides where nothing else does
PEN, PEN_BLOCK = 20.0, 2.0    # what a change of bone along a line must win, in mm of misfit of a 2 mm station among muscles; between bones that never part
BAR = 1e9                     # ... and a change to a bone that no joint joins to it: never,
OPEN = 15 * MM                # ... except in the open, further than this from every bone
CROWD = 25 * MM               # in the open the lines name no more than three bones within this length of a place
NEARBY = (1.5, 2 * MM)        # a line changes bones where both are near: no further off than this many times the nearest bone, and this
Q_SIDE = 5.0                  # what it costs a station to have another bone than the line that touches it there
SWEEPS = 6                    # the lines are gone through this often at most, each seeing its neighbours' bones
SMOOTH = (1.5 * MM, 8 * MM, 4)  # how far the shares are evened out along a line: 0.6 of the way to the bone's middle, between these (or up to this many radii of a thick tube)
IRON = 2.0                    # ... and ironed: what comes and goes within about this many times that length is taken out, a change that runs on steadily stays
MORE = 30                     # where a line still folds or bends too sharply its shares are evened out more, up to this much (squared: over 5 to 6 times the length)
LEVER = 30 * MM               # a share of a bone that would take the place further than this from where its own finding takes it counts more, by the square of how much further
SIDE = 25.0                   # the tie between two lines that touch (an edge along a line is (length / step)^2, about 16)
SIDE_GAP = 5 * MM             # lines further apart than this are not tied
JOIN = 1e6                    # the tie between a line and the one it starts from or ends in (more than DRAWN: a branch drawn to a bone still starts with its trunk's shares)
PRESS, STRETCH, BEND = 0.15, 4.0, 1.0   # a line may be pressed to this share of its length, drawn out to this many lengths, bent to this many radii of its tube (the muscles themselves are drawn out as far: at the inner side of the thigh, where they pass from the hip bone to the femur)
PRESS_PLAY = 0.05             # ... and to this share in a Play that bends several joints at once (a line that keeps PRESS there too lies further off its muscles when the hip bends alone)
SAFE = 0.9                    # of what these allow, a line's shares change by this much at most (a movement is not a straight line)
FULL = 0.6                    # a step this near to what PRESS and STRETCH allow has no room left (no_room()): the lines keep to SAFE of it, and to less where they folded all the same
MEAN = (3.0 * MM, 8.0 * MM)   # a line this near a bone goes round a joint with the bone; from this far off it goes the short way, as the muscles do (js/follow_tube.js)
MEAN_EVEN = 15 * MM           # ... and passes from the one to the other over about this length
HELD = 1e5                    # what the finding of a station counts that is held to the one bone it lies on: it keeps its shares
DRAWN = 1e4                   # ... and at most that of one drawn to a bone (it lies on two that part, or would end up inside one): it gives way to the limits
SLACK = 3 * MM                # where a line has no room to go from one place where it is held to the next, it is held no longer at both ends of the way: over this much and half of what it is short of, each round
TOO_FAST = 0.1                # ... from this much faster than allowed on
SOME = 0.01                   # a bone with less than this on a whole line is not one of the line's
SAME = 0.01                   # (not for shares that differ by less than this from those it was worked out for)
ANEW = 0.25                   # it is worked out for all movements where the shares have changed by more than this since; else for those alone
LOT = 48                      # ... for so many steps of a line at a time
CLOSE = 2.0                   # ... that came within this many times of the limit
SETTLED = 0.003               # shares that differ by less than this from those a line was worked out with before are not worked out again
AGAIN = 3                     # the limit on a line's shares goes with the shares: it is worked out this often at most, each time for those that came out
ON_BONE = 3.0 * MM            # a tube this near a bone lies on it (the app's check: a point within 2.5 mm)
DRIFT = 3.5 * MM              # how far it may then end from where the bone takes it (the app's check: 5 mm)
OFF_BONE = 5.0 * MM           # ... which is this
CLEAR = 1.3                   # a place has no room to stay with its bone if it would still end this many times further off (no_room())
HOLD = 0.8                    # ... and to this share of that it is brought back
BETWEEN = 8 * MM              # another bone this near (to the far side of the tube too) that goes another way: the place lies between two bones
ROUNDER = 0.1                 # ... and by how much less of the short way round the joint it then takes, each round, for every such mm
DEEPER = 1.0 * MM             # how much deeper than at rest a tube may end in a bone
NEAR_AXIS = 40 * MM           # a place is near a joint if its two bones take it no further apart than this
ROUNDS, CALM = 20, 3          # ... and from this round on only what folds, is drawn out or comes off its bone is seen to


# ------------------------------------------------------------------ the lines and their stations
KEPT = os.path.join(HERE, 'lines')   # the middle lines the shares in the models were worked out with, one file a layer


def lines_file(folder, over, kept=False):
    """A layer's middle lines: those of the folder named with --lines, else of its build's work folder; if there is none
    (or kept: the check), the copy that main() keeps beside the shares."""
    if folder in over:
        return os.path.join(over[folder], 'lines.json')
    built = f'/tmp/{folder}_build/lines.json'
    return built if os.path.exists(built) and not kept else os.path.join(KEPT, f'{folder}.json')


def even(A):
    A = A[np.r_[True, np.linalg.norm(np.diff(A[:, :3], axis=0), axis=1) > 1e-9]]
    if len(A) < 2:
        return None
    a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A[:, :3], axis=0), axis=1))]
    step = float(np.clip(1.2 * np.median(A[:, 3]), *STEP))
    n = max(2, int(np.ceil(a[-1] / step)) + 1)
    t = np.linspace(0, a[-1], n)
    return np.column_stack([np.interp(t, a, A[:, c]) for c in range(4)])


class Stations:
    """Every line of the set as stations: X their places, R the tube's radius there, line the line each is on."""

    def __init__(self, name, over, only=None, kept=False):
        self.lines, X = [], []
        for folder, stem in lib.layers_of(name):
            path = lines_file(folder, over, kept)
            if not os.path.exists(path):
                raise SystemExit(f'{path} is missing: build the layer first (tools/nerves, tools/vessels), or give --lines {folder}=WORK')
            for pid, pieces in json.load(open(path)).items():
                if only is not None and pid not in only:         # (a few parts alone: for trying things out)
                    continue
                for piece, ls in pieces.items():
                    for k, l in enumerate(ls):
                        S = even(np.asarray(l, float))
                        if S is None:
                            continue
                        self.lines.append({'folder': folder, 'part': pid, 'piece': piece, 'k': k, 'first': sum(map(len, X)), 'n': len(S)})
                        X.append(S)
        X = np.vstack(X)
        self.X, self.R = X[:, :3].copy(), X[:, 3].copy()
        self.line = np.concatenate([[i] * l['n'] for i, l in enumerate(self.lines)])
        self.n = len(self.X)
        self.mean = np.zeros(self.n)                        # how much of the short way round a joint each station takes (solve() sets it)
        # the steps along the lines
        last = np.array([l['first'] + l['n'] - 1 for l in self.lines])
        self.ei = np.setdiff1d(np.arange(self.n), last)
        self.ej = self.ei + 1
        self.eh = np.linalg.norm(self.X[self.ej] - self.X[self.ei], axis=1)
        self.len = np.zeros(self.n)                         # the length of line each station stands for
        np.add.at(self.len, self.ei, self.eh / 2)
        np.add.at(self.len, self.ej, self.eh / 2)

    def of_part(self, folder, pid):
        return [l for l in self.lines if l['folder'] == folder and l['part'] == pid]


# ------------------------------------------------------------------ what lies beside the lines
class Bones:
    """The bones round the set and their turns in the given movements of content/joints.json, held at their ends; with
    `plays` also in every Play that bends several joints at once (lib.plays_of): those come after the `single` movements.
    way: how far on the way all of them are held too (0.5: halfway); that comes last."""

    def __init__(self, name, ids, plays=False, way=()):
        self.ids, self.set = list(ids), name
        # the bones (a costal cartilage bends between its rib and the sternum: it carries nothing as one piece)
        self.J = lib.joints()
        B = {k: d for k, d in lib.bones_of(name).items() if not k.startswith('cartilage.')}
        self.bones = sorted(B)
        self.bone = B
        self.bp = np.vstack([B[b]['v'] for b in self.bones])
        self.bn = np.vstack([B[b]['n'] for b in self.bones])
        self.ba = np.concatenate([lib.point_areas(B[b]['v'], B[b]['f']) for b in self.bones]) / MM ** 2
        self.bl = np.concatenate([[i] * len(B[b]['v']) for i, b in enumerate(self.bones)])
        self.joins = [[a, b] for a, bs in lib.SETS[name].get('joins', []) for b in self.bones if re.fullmatch(bs, b)]
        self.btree = cKDTree(self.bp)
        self.trees = [cKDTree(B[b]['v']) for b in self.bones]
        # the bones' turns: T[movement, bone] (the identity where it stands still), turning[movement, bone]
        nm, nb = len(self.ids), len(self.bones)
        self.T = np.tile(np.eye(4), (nm, nb, 1, 1))
        at = {b: i for i, b in enumerate(self.bones)}
        for m, mid in enumerate(self.ids):
            for b, M in lib.turns_of(self.J, mid).items():
                if b in at:
                    self.T[m, at[b]] = M
        self.single = nm
        press = [PRESS] * nm                                                          # (how far each may press a line together)

        def held(turns, who, least):
            T = np.tile(np.eye(4), (nb, 1, 1))
            for b, M in turns.items():
                if b in at:
                    T[at[b]] = M
            if np.abs(T - np.eye(4)).max() > 1e-9 and np.abs(self.T - T).max(axis=(1, 2, 3)).min(initial=np.inf) > 1e-4:   # (one that does not stand there yet)
                self.ids.append(who)
                press.append(least)
                self.T = np.concatenate([self.T, T[None]])
        for who, turns in lib.plays_of(name).items() if plays else ():
            held(turns, who, PRESS_PLAY)
        self.plays = len(self.ids) - nm
        for t in way:
            for mid in ids:
                held(lib.turns_of(self.J, mid, t), f'{mid} {lib.stage(t)}', PRESS)
            for who, turns in lib.plays_of(name, (t,)).items() if plays else ():
                held(turns, who, PRESS_PLAY)
        self.turning = np.abs(self.T - np.eye(4)).max(axis=(2, 3)) > 1e-9
        self.press = np.array(press)

    def passed(self, S):
        """The bones that a line only runs past (lib.SETS[..]['past']): (station, bone)."""
        out = np.zeros((S.n, len(self.bones)), bool)
        for parts, bones in lib.SETS[self.set].get('past', []):
            of = np.array([bool(re.fullmatch(parts, l['part'])) for l in S.lines])
            out |= of[S.line][:, None] & np.array([bool(re.fullmatch(bones, b)) for b in self.bones])[None, :]
        return out

    def only_past(self, S, D):
        """{(layer, part): the bones it only runs past, of those it comes near}: a test that asks every part to stay on the
        bones it lies on (tests/layers_move.mjs) leaves them out."""
        near, out = self.passed(S) & (D - S.R[:, None] < BETWEEN), {}
        for l in S.lines:
            out.setdefault((l['folder'], l['part']), set()).update(np.flatnonzero(near[l['first']:l['first'] + l['n']].any(axis=0)))
        return {k: [self.bones[b] for b in sorted(v)] for k, v in out.items()}

    def distances(self, S, reach=None):
        """D[station, bone]: how far the bone's nearest point is (inf beyond `reach`)."""
        reach = FAR if reach is None else reach
        D = np.full((S.n, len(self.bones)), np.inf)
        for i, b in enumerate(self.bones):
            v = self.bone[b]['v']
            near = np.all((S.X > v.min(0) - reach) & (S.X < v.max(0) + reach), axis=1)
            if near.any():
                D[near, i] = self.trees[i].query(S.X[near], distance_upper_bound=reach)[0]
        return D


class Around(Bones):
    """The bones, and the muscles' recorded points with where every recorded movement takes them (a joint's; what the
    muscles do in a Play is not recorded)."""

    def __init__(self, name, work, S):
        rec = json.load(open(os.path.join(work, 'record.json')))
        places = np.asarray(json.load(open(os.path.join(work, 'stations.json')))['places'])
        if len(places) != S.n or np.abs(places - S.X).max() > 2e-6:
            raise SystemExit('the lines have changed since the movements were recorded: run "shares.py SET stations" and record.mjs again')
        self.cut = float(rec['radius'])
        self.rest = np.fromfile(os.path.join(work, 'record.rest.bin'), np.float32).reshape(-1, 3).astype(float)
        self.area = np.fromfile(os.path.join(work, 'record.area.bin'), np.float32).astype(float) / MM ** 2
        n = len(self.rest)
        self.ids = [m['id'] for m in rec['moves']]
        self.at = np.array([m['at'] for m in rec['moves']])
        self.moved = np.fromfile(os.path.join(work, 'record.moved.bin'), np.float32).reshape(-1, n, 3)
        if len(self.moved) != (self.at >= 0).sum():
            raise SystemExit('record.moved.bin does not fit record.json')
        self.tree = cKDTree(self.rest)
        # a muscle that only lies against a line does not carry it (lib.SETS[..]['apart']): by line, its points
        owner = np.repeat(np.arange(len(rec['parts'])), [c for _, c in rec['parts']])
        self.apart = {}
        for k, l in enumerate(S.lines):
            m = [j for j, (p, _) in enumerate(rec['parts']) if any(re.fullmatch(a, l['part']) and re.fullmatch(b, p) for a, b in lib.SETS[name].get('apart', []))]
            if m:
                self.apart[k] = np.isin(owner, m)
        Bones.__init__(self, name, self.ids, plays=True)
        self.open, self.far, self.past = lib.SETS[name].get('open', True), lib.SETS[name].get('far', FAR), self.passed(S)


def own_digits(S, A, D):
    """digit[station]: the finger or toe a station goes with (its number in `names`; -1: none), and the bones of the other
    ones, others[station, bone], which have no part in how it moves.

    Two toes lie against one another, and what runs between them lies against both; but it goes with one. Every stretch of
    a line that has left the hand or the foot goes with the finger or toe it lies nearest to, a place counted by how far
    out it is (there two toes part furthest). A trunk that still has a branch for another finger or toe to give off goes
    with neither alone."""
    of = np.array([lib.digit_of(b) for b in A.bones])
    names = [t for t in dict.fromkeys(of) if t]
    digit, others = np.full(S.n, -1), np.zeros(D.shape, bool)
    if not names:
        return digit, others, names
    far = np.minimum(np.stack([D[:, of == t].min(axis=1) for t in names], axis=1), 0.15)
    out = np.minimum(D[:, of == ''].min(axis=1), 0.15)
    on = far.min(axis=1) < out
    stretch = []
    for a in np.flatnonzero(on & np.r_[True, ~on[:-1] | (S.line[1:] != S.line[:-1])]):
        b = a + 1
        while b < S.n and on[b] and S.line[b] == S.line[a]:
            b += 1
        digit[a:b] = ((out[a:b] * S.len[a:b])[:, None] * far[a:b]).sum(axis=0).argmin()
        stretch.append((a, b))
    # the forks: where the end of one line touches another
    shared, tree = np.zeros(S.n, bool), cKDTree(S.X)
    for l in S.lines:
        a, b = l['first'], l['first'] + l['n']
        goes = set(digit[a:b]) - {-1}
        for e in (a, b - 1):
            for j in tree.query_ball_point(S.X[e], S.R[e] + 3 * MM):
                if S.line[j] == S.line[e] or digit[j] < 0 or goes <= {digit[j]} or np.linalg.norm(S.X[j] - S.X[e]) > max(S.R[j], S.R[e]) + 0.5 * MM + STEP[1] / 2:
                    continue
                p, q = next(x for x in stretch if x[0] <= j < x[1])
                shared[p:q] |= out[p:q] <= out[j]
    digit[shared] = -1
    on = digit >= 0
    others[on] = (of[None, :] != '') & (of[None, :] != np.array(names)[digit[on]][:, None])
    return digit, others, names


PICK = {}


def best3(G, g, c):
    """The shares of at most three of the K bones that make w'Gw - 2g'w + c'w least (w >= 0, sum 1)."""
    K = len(g)
    if K not in PICK:
        PICK[K] = (np.array(list(itertools.combinations(range(K), 2))).reshape(-1, 2), np.array(list(itertools.combinations(range(K), 3))).reshape(-1, 3))
    P2, P3 = PICK[K]
    h, d = g - c / 2, np.diag(G)
    tiny = 1e-9 * (d.mean() + 1e-12)
    f1 = d - 2 * h
    best = (f1.min(), [int(f1.argmin())], [1.0])
    if len(P2):
        a, b = P2.T
        A2, A1, A0 = d[a] - 2 * G[a, b] + d[b], -2 * d[a] + 2 * G[a, b] + 2 * h[a] - 2 * h[b], d[a] - 2 * h[a]
        s = np.where(A2 > tiny, np.clip(-A1 / (2 * np.maximum(A2, tiny)), 0, 1), np.where(A1 < 0, 1.0, 0.0))
        f2 = A2 * s * s + A1 * s + A0 + TAU
        k = int(f2.argmin())
        if f2[k] < best[0] and 0 < s[k] < 1:
            best = (f2[k], [int(a[k]), int(b[k])], [1 - s[k], s[k]])
    if len(P3):
        a, b, e = P3.T
        uu, vv, uv = d[b] - 2 * G[a, b] + d[a], d[e] - 2 * G[a, e] + d[a], G[b, e] - G[a, b] - G[a, e] + d[a]
        bu, bv = (G[a, b] - d[a]) - (h[b] - h[a]), (G[a, e] - d[a]) - (h[e] - h[a])
        det = uu * vv - uv * uv
        ok = det > tiny * tiny
        det = np.where(ok, det, 1.0)
        s, t = (-bu * vv + bv * uv) / det, (-bv * uu + bu * uv) / det
        ok &= (s > 0) & (t > 0) & (s + t < 1)
        f3 = np.where(ok, d[a] - 2 * h[a] + 2 * s * bu + 2 * t * bv + s * s * uu + 2 * s * t * uv + t * t * vv + 2 * TAU, np.inf)
        k = int(f3.argmin())
        if f3[k] < best[0]:
            best = (f3[k], [int(a[k]), int(b[k]), int(e[k])], [1 - s[k] - t[k], s[k], t[k]])
    return best


# ------------------------------------------------------------------ evened out, then tried in every movement
def side_links(S):
    """Stations of different lines that lie side by side or meet: (i, j, gap)."""
    pairs = cKDTree(S.X).query_pairs(2 * S.R.max() + SIDE_GAP, output_type='ndarray')
    i, j = pairs[:, 0], pairs[:, 1]
    gap = np.linalg.norm(S.X[i] - S.X[j], axis=1) - S.R[i] - S.R[j]
    keep = (S.line[i] != S.line[j]) & (gap <= SIDE_GAP)
    i, j, gap = i[keep], j[keep], gap[keep]
    if not len(i):
        return i, j, gap
    # of each station, the nearest station of every other line near it (both ways)
    a, b, gp = np.r_[i, j], np.r_[j, i], np.r_[gap, gap]
    o = np.lexsort((gp, S.line[b], a))
    a, b, gp = a[o], b[o], gp[o]
    first = np.r_[True, (a[1:] != a[:-1]) | (S.line[b[1:]] != S.line[b[:-1]])]
    a, b, gp = a[first], b[first], gp[first]
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    _, u = np.unique(lo * S.n + hi, return_index=True)
    return lo[u], hi[u], gp[u]


def three(W, X, A):
    """Each row's shares brought down to three bones at most: (bones, shares that sum to 1), the heaviest first. X: the
    rows' places.

    Bones that never part there are one (the tibia and the fibula). Of what is then still more than three, the three
    largest are kept. What the others have goes to the kept bone that goes most like them in all movements (a rib's
    share to the nearest vertebra that is kept), and so does a part of each kept bone's own share: as much of it as the
    fourth bone's share, squared, is of its own. So the third bone's own share is nothing where it changes places with
    the fourth, a large share stays as it is, and the shares change as evenly along a line as they did before. (The
    three that fit best at each place alone change from one place to the next where several fit about as well, and the
    shares with them: a vein on the belly, far from five bones, ran in waves when the spine bent.)"""
    I = np.argsort(-W, axis=1)[:, :3]
    w = np.take_along_axis(W, I, axis=1)
    for s in np.flatnonzero((W >= LEAST).sum(axis=1) > 3):
        nz = np.flatnonzero(W[s] >= LEAST)
        T = A.T[A.turning[:, nz].any(axis=1)][:, nz]
        at = np.einsum('akij,j->aki', T[:, :, :3, :3], X[s]) + T[:, :, :3, 3]             # (movement, bone): where each bone takes the place
        G = np.einsum('akx,alx->kl', at, at)
        apart = np.diag(G)[:, None] + np.diag(G)[None, :] - 2 * G                          # (bone, bone): how far apart, squared, summed over the movements
        share = W[s, nz] / W[s, nz].sum()
        o = np.argsort(-share, kind='stable')
        for i in range(len(o) - 1, 0, -1):                                                 # (the smallest first)
            same = o[:i][apart[o[i], o[:i]] < 1e-10]
            if len(same):
                share[same[0]] += share[o[i]]
                share[o[i]] = 0
        o = o[share[o] > 0]
        o = o[np.argsort(-share[o], kind='stable')]
        keep, rest = o[:3], o[3:]
        out = share[keep].copy()
        if len(rest):
            gives = out * (share[rest[0]] / out) ** 2
            out -= gives
            for k in range(3):
                others = np.delete(np.arange(3), k)
                out[others[apart[keep[k], keep[others]].argmin()]] += gives[k]
            for j in rest:
                out[apart[j, keep].argmin()] += share[j]
        I[s], w[s] = nz[keep[0]], 0
        I[s, :len(keep)], w[s, :len(keep)] = nz[keep], out
    w = np.where(w < 0.004, 0, w)
    w /= w.sum(axis=1)[:, None]
    o = np.argsort(-w, axis=1, kind='stable')
    I, w = np.take_along_axis(I, o, axis=1), np.take_along_axis(w, o, axis=1)
    return np.where(w > 0, I, I[:, :1]), w


class Trial:
    """Every movement tried on the stations. Whether a station leaves a bone it lies on, or ends up in one, is asked of the
    bone it goes with most (and its own one, lab) and of those that a joint joins to it: what lies between two toes keeps
    to its toe."""

    def __init__(self, S, A, D, lab=None):
        self.S, self.A, self.lab = S, A, lab
        self.block, self.joined = blocks_of(A)
        gap = D - S.R[:, None]
        # (station, bone) pairs: the bones a station lies on, those near enough to count as "between two bones", those
        # it could end up in
        self.os, self.ob = np.nonzero(gap <= ON_BONE)
        bs, bb = np.nonzero(D + S.R[:, None] <= BETWEEN)
        self.bs, self.bb = bs, bb
        # for each "on" pair: the "between" pairs of the same station (a table padded with -1)
        start = np.searchsorted(bs, self.os, 'left')
        count = np.searchsorted(bs, self.os, 'right') - start
        self.pad = np.where(np.arange(count.max() if len(count) else 0)[None, :] < count[:, None], start[:, None] + np.arange(count.max() if len(count) else 0)[None, :], -1)
        # (a station that lies on another bone stays with that one: what the bones do to one another is not its affair)
        on = gap <= ON_BONE
        self.lies = on.sum(axis=1)
        self.cs, self.cb = np.nonzero((gap <= 12 * MM) & ~((self.lies[:, None] - on) > 0))
        self.inv = np.linalg.inv(A.T)
        self.rest_in = np.maximum(self.depth(self.cb, S.X[self.cs], S.R[self.cs]), 0)
        self.mid = np.flatnonzero((S.line[1:-1] == S.line[:-2]) & (S.line[1:-1] == S.line[2:])) + 1
        self.bend0 = self.radius(S.X)
        self.along = (S.X[S.ej] - S.X[S.ei]) / np.maximum(np.linalg.norm(S.X[S.ej] - S.X[S.ei], axis=1), 1e-12)[:, None]

    def depth(self, b, y, r):
        """How deep tubes (radius r) at y, given in the resting place of their bones b, lie in them (negative: clear)."""
        out = np.empty(len(y))
        for k in np.unique(b):
            sel = b == k
            d, i = self.A.trees[k].query(y[sel])
            bone = self.A.bone[self.A.bones[k]]
            inside = np.einsum('ij,ij->i', y[sel] - bone['v'][i], bone['n'][i])
            out[sel] = r[sel] - np.where(d > 5 * MM, d, inside)
        return out

    def radius(self, X):
        """The radius of the line's bend at each inner station."""
        a, b = X[self.mid] - X[self.mid - 1], X[self.mid + 1] - X[self.mid]
        la, lb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)
        cos = np.clip(np.einsum('ij,ij->i', a, b) / np.maximum(la * lb, 1e-18), -1, 1)
        return (la + lb) / 2 / np.maximum(2 * np.sin(np.arccos(cos) / 2), 1e-9)

    def run(self, I, W, links):
        S, A = self.S, self.A
        moves = np.flatnonzero(A.turning[:, np.unique(I)].any(axis=1))
        own = self.joined[self.block[I[:, 0]]]                          # (station, block of bones)
        if self.lab is not None:
            own = own | self.joined[self.block[self.lab]]
        lies_on, goes_in = own[self.os, self.block[self.ob]], own[self.cs, self.block[self.cb]]
        press, press_at = np.ones(len(S.ei)), np.full(len(S.ei), -1)   # the least length left of each step, along the way its ends' own turns carry it (and in which movement): under 0 it is folded back
        tight = np.zeros(len(S.ei))                                     # by how much it is pressed, against what the movement may (over 1: too much)
        stretch = np.ones(len(S.ei))                                    # and the most length
        sharp, sharp_at = np.full(len(self.mid), np.inf), np.full(len(self.mid), -1)   # the sharpest bend, in radii of the tube, where it is sharper than at rest
        drift, drift_to, drift_at = np.zeros(S.n), np.full(S.n, -1), np.full(S.n, -1)
        deep, deep_in, deep_at = np.zeros(S.n), np.full(S.n, -1), np.full(S.n, -1)
        li, lj, lgap = links
        cross = np.zeros(len(li))
        worst, least = {}, {'press': 1.0, 'bend': np.inf}
        at = lambda T, x: np.einsum('nij,nj->ni', T[:, :3, :3], x) + T[:, :3, 3]
        for m in moves:
            q = lib.blended(I, W, lib.dual(A.T[m]))
            X = lib.placed(S.X, I, W, S.mean, A.T[m], q)
            step = X[S.ej] - X[S.ei]
            stretch = np.maximum(stretch, np.linalg.norm(step, axis=1) / S.eh)
            k = np.minimum(np.einsum('ij,ij->i', step, lib.turned(self.along, q[S.ei])), np.einsum('ij,ij->i', step, lib.turned(self.along, q[S.ej]))) / S.eh
            press_at[k < press] = m
            press = np.minimum(press, k)
            tight = np.maximum(tight, (1 - k) / (1 - A.press[m]))
            rad = self.radius(X)
            rad = np.where(rad < 0.7 * self.bend0, rad / S.R[self.mid], np.inf)
            sharp_at[rad < sharp] = m
            sharp = np.minimum(sharp, rad)
            for key, v in (('press', k.min()), ('bend', rad.min() if len(rad) else np.inf)):
                if v < least[key]:
                    least[key], worst[key] = v, A.ids[m]
            cross = np.maximum(cross, np.minimum(lgap, 0) - (np.linalg.norm(X[li] - X[lj], axis=1) - S.R[li] - S.R[lj]))
            # a station on a bone stays with it, unless it lies between two bones that part (on a bone that stays still too:
            # when the elbow bends the humerus does, and the forearm carries nothing off it)
            sel = np.flatnonzero(lies_on & (A.turning[m, self.ob] | (A.turning[m, I] & (W > 0)).any(axis=1)[self.os]))
            if len(sel):
                s, b = self.os[sel], self.ob[sel]
                want = at(A.T[m, b], S.X[s])
                others = at(A.T[m, self.bb], S.X[self.bs])
                pad = self.pad[sel]
                parted = (np.where(pad >= 0, np.linalg.norm(others[pad] - want[:, None], axis=2), 0) > DRIFT).any(axis=1)
                far = np.where(parted, 0, np.linalg.norm(X[s] - want, axis=1))
                o = np.argsort(far)                      # (the largest of a station's bones is written last)
                more = far[o] > drift[s[o]]
                drift[s[o][more]], drift_to[s[o][more]], drift_at[s[o][more]] = far[o][more], b[o][more], m
            # nor does a tube end deeper in a bone than it lay at rest
            y = at(self.inv[m, self.cb], X[self.cs])
            sel = np.flatnonzero(goes_in & (np.abs(y - S.X[self.cs]).max(axis=1) > 1e-7))
            if len(sel):
                s, b = self.cs[sel], self.cb[sel]
                far = self.depth(b, y[sel], S.R[s]) - self.rest_in[sel]
                o = np.argsort(far)
                more = far[o] > deep[s[o]]
                deep[s[o][more]], deep_in[s[o][more]], deep_at[s[o][more]] = far[o][more], b[o][more], m
        return {'moves': len(moves), 'press': press, 'press_at': press_at, 'tight': tight, 'stretch': stretch, 'sharp': sharp, 'sharp_at': sharp_at, 'drift': drift, 'drift_to': drift_to, 'drift_at': drift_at,
                'deep': deep, 'deep_in': deep_in, 'deep_at': deep_at, 'cross': cross, 'worst': worst}


# ------------------------------------------------------------------ what lies beside the lines, and where it carries them
class Beside:
    """Each station's neighbours (the K_NB heaviest of the muscles' and the bones' points within reach) and, for every
    movement in which its nearest bones do not all go one way, where those neighbours carry it (`g`: the best stiff turn of
    them). `conf` says how much lies beside a station (1: one that lies among muscles)."""

    def __init__(self, S, A, D, digit=None, names=()):
        """D: the bones' distances (inf: a bone that has no part here); digit, names: of own_digits()."""
        self.S, self.A, self.digit = S, A, np.full(S.n, -1) if digit is None else digit
        # the finger or toe every point beside the lines belongs to: that of its bone, a muscle's that of the nearest bone
        number = {t: k for k, t in enumerate(names)}
        self.of_bone = np.array([number.get(lib.digit_of(b), -1) for b in A.bones])[A.bl]
        self.of_muscle = self.of_bone[A.btree.query(A.rest)[1]]
        order = np.argsort(D, axis=1)[:, :NEAR]
        near = np.take_along_axis(D, order, axis=1)
        if not np.isfinite(near[:, 0]).all():
            s = int(np.flatnonzero(~np.isfinite(near[:, 0]))[0])
            raise SystemExit(f'no bone within {FAR / MM:.0f} mm of {S.lines[S.line[s]]["part"]} at {np.round(S.X[s], 3)}: is a region missing in SETS[..]["bones"]?')
        ok = np.isfinite(near)
        self.cand = np.where(ok, order, order[:, :1])       # (fewer than NEAR bones in reach: the nearest again, never taken)
        self.dead = ~ok
        self.dist = np.where(ok, near, near[:, :1])
        self.rows = []
        for m in range(A.single):
            _, cls = np.unique(np.round(A.T[m].reshape(len(A.bones), 16), 9), axis=0, return_inverse=True)
            c = cls.ravel()[self.cand]
            self.rows.append(np.flatnonzero((c != c[:, :1]).any(axis=1)))
        self.first = np.r_[0, np.cumsum([len(s) for s in self.rows])]
        self.neighbours()
        self.conf = np.minimum(self.mass / K_REF, C_MAX)
        self.asked = None
        self.carried()

    def neighbours(self):
        S, A = self.S, self.A
        nm = len(A.rest)
        ims, ibs = A.tree.query_ball_point(S.X, A.cut), A.btree.query_ball_point(S.X, A.cut)
        nb, k0, mass = np.zeros((S.n, K_NB), np.int64), np.zeros((S.n, K_NB)), np.zeros(S.n)
        for s in range(S.n):
            im, ib = np.asarray(ims[s], np.int64), np.asarray(ibs[s], np.int64)
            if S.line[s] in A.apart:
                im = im[~A.apart[S.line[s]][im]]
            if self.digit[s] >= 0:                                       # (what lies on another finger or toe does not carry it)
                im = im[(self.of_muscle[im] < 0) | (self.of_muscle[im] == self.digit[s])]
                ib = ib[(self.of_bone[ib] < 0) | (self.of_bone[ib] == self.digit[s])]
            ib = ib[~A.past[s, A.bl[ib]]]
            p, r = S.X[s], S.R[s]
            km = A.area[im] / (np.maximum(np.linalg.norm(A.rest[im] - p, axis=1) - r, 0) / MM + EPS_SOFT) ** 4
            gb = np.maximum(np.linalg.norm(A.bp[ib] - p, axis=1) - r, 0) / MM
            f = np.clip((FADE[1] - gb) / (FADE[1] - FADE[0]), 0, 1)
            kb = A.ba[ib] / (gb + EPS_BONE) ** 4 * (FADE[2] + (1 - FADE[2]) * f * f * (3 - 2 * f))
            k, i = np.r_[km, kb], np.r_[im, nm + ib]
            mass[s] = k.sum()
            if len(k) > K_NB:
                top = np.argpartition(-k, K_NB)[:K_NB]
                k, i = k[top], i[top]
            nb[s, :len(i)], k0[s, :len(i)] = i, k
        used, nb = np.unique(nb, return_inverse=True)
        self.nb, self.k0, self.mass = nb.reshape(S.n, K_NB), k0, mass
        self.um, self.ub = used[used < nm], used[used >= nm] - nm
        self.P = np.vstack([A.rest[self.um], A.bp[self.ub]])

    def moved(self, m):
        """Where the neighbours are in movement m."""
        A = self.A
        T = A.T[m, A.bl[self.ub]]
        pb = np.einsum('nij,nj->ni', T[:, :3, :3], A.bp[self.ub]) + T[:, :3, 3]
        pm = A.moved[A.at[m], self.um].astype(float) if A.at[m] >= 0 else A.rest[self.um]
        return np.vstack([pm, pb])

    def carried(self):
        S = self.S
        self.g = np.zeros((self.first[-1], 3))
        for m, s in enumerate(self.rows):
            if not len(s):
                continue
            tot = self.k0[s].sum(axis=1)
            k = self.k0[s] / np.maximum(tot, 1e-300)[:, None]
            P, Q = self.P[self.nb[s]], self.moved(m)[self.nb[s]]
            cp, cq = np.einsum('sk,skx->sx', k, P), np.einsum('sk,skx->sx', k, Q)
            H = np.einsum('sk,ski,skj->sij', k, P - cp[:, None], Q - cq[:, None])
            U, sv, Vt = np.linalg.svd(H)
            det = np.sign(np.linalg.det(np.einsum('sji,skj->sik', Vt, U)))
            Vt[:, 2] *= det[:, None]
            Rm = np.einsum('sji,skj->sik', Vt, U)
            Rm[sv[:, 1] < 1e-6 * np.maximum(sv[:, 0], 1e-30)] = np.eye(3)   # (neighbours in one line: no turn can be read off them)
            d = np.einsum('sij,sj->si', Rm, S.X[s] - cp) + cq - S.X[s]
            none = tot <= 0
            if none.any():                                                   # (nothing beside it: with its nearest bone)
                T = self.A.T[m, self.cand[s[none], 0]]
                d[none] = np.einsum('sij,sj->si', T[:, :3, :3], S.X[s[none]]) + T[:, :3, 3] - S.X[s[none]]
            self.g[self.first[m]:self.first[m + 1]] = d

    def misfit(self):
        """(station, its k-th nearest bone): how far that bone alone leaves the station from where its neighbours carry it,
        in mm, summed over the movements."""
        S, A = self.S, self.A
        out = np.zeros(self.cand.shape)
        for m, s in enumerate(self.rows):
            if len(s):
                T = A.T[m, self.cand[s]]
                d = np.einsum('skij,sj->ski', T[:, :, :3, :3], S.X[s]) + T[:, :, :3, 3] - S.X[s][:, None]
                out[s] += np.linalg.norm(d - self.g[self.first[m]:self.first[m + 1]][:, None], axis=2)
        return out / MM


    def reckoned(self):
        """What best3() asks for every station: how alike its nearest bones take it, over all movements (G), and how alike
        each of them and its neighbours do (g)."""
        if self.asked is None:
            S, A = self.S, self.A
            n, K = self.cand.shape
            G, g = np.zeros((n, K, K)), np.zeros((n, K))
            for m, s in enumerate(self.rows):
                if len(s):
                    T = A.T[m, self.cand[s]]
                    d = np.einsum('skij,sj->ski', T[:, :, :3, :3], S.X[s]) + T[:, :, :3, 3] - S.X[s][:, None]   # where each bone alone would take it
                    G[s] += np.einsum('skx,slx->skl', d, d)
                    g[s] += np.einsum('skx,sx->sk', d, self.g[self.first[m]:self.first[m + 1]])
            self.asked = G, g
        return self.asked

    def found(self, allowed, of=None):
        """Each station's own finding (of: these stations' alone): the shares of at most three of its bones (allowed[station,
        k]: which of them it may take) that bring it nearest to where its neighbours carry it in all movements; and by how
        much it still misses that, in m2 summed over the movements (against others of the same station: what all miss is left
        out)."""
        G, g = self.reckoned()
        of = np.arange(self.S.n) if of is None else of
        W0, miss = np.zeros((len(of), len(self.A.bones))), np.zeros(len(of))
        for i, s in enumerate(of):
            k = np.flatnonzero(allowed[i])
            miss[i], who, w = best3(G[s][np.ix_(k, k)], g[s][k], MU * self.dist[s, k] ** 2)
            W0[i, self.cand[s, k[who]]] = w
        return W0, miss


# ------------------------------------------------------------------ one bone for every stretch of a line
def blocks_of(A):
    """block[bone]: bones that never move against one another are one block. joined[block, block]: a joint of
    content/joints.json lies between the two (it names a bone of each), or lines pass between them without one
    (lib.SETS[..]['joins'])."""
    nb = len(A.bones)
    _, block = np.unique(np.round(A.T.transpose(1, 0, 2, 3).reshape(nb, -1), 9), axis=0, return_inverse=True)
    block = block.ravel()
    joined = np.eye(block.max() + 1, dtype=bool)
    at = {b: i for i, b in enumerate(A.bones)}
    for j in [j.get('bones') or [] for j in A.J['joints'].values()] + A.joins:
        k = [block[at[b]] for b in j if b in at]
        joined[np.ix_(k, k)] = True
    return block, joined


def cheapest(u, cand, change, near, free):
    """The bones along one line that cost least: u (station, its k-th bone) what each costs there, change (bone, bone)
    what it costs to pass from one to the other between two stations, near (station, its k-th bone) whether that bone is
    near enough there for the line to pass to it or from it, free (station) whether the line lies in the open there and
    may pass to any bone."""
    n, K = u.shape
    back = np.zeros((n, K), int)
    cost = u[0].copy()
    for i in range(1, n):
        other = cand[i - 1][:, None] != cand[i][None, :]
        step = change[cand[i - 1][:, None], cand[i][None, :]]
        if free[i - 1] and free[i]:
            step = np.minimum(step, PEN)
        via = cost[:, None] + step + BAR * (other & ~(near[i - 1][:, None] & near[i][None, :]))
        back[i] = via.argmin(axis=0)
        cost = via[back[i], np.arange(K)] + u[i]
    out, k = np.empty(n, int), int(cost.argmin())
    for i in range(n - 1, -1, -1):
        out[i] = cand[i, k]
        k = back[i, k]
    return out


def bones_along(S, B, block, joined, links):
    """One bone for every station: the one that, alone, takes it most nearly where its neighbours carry it in all
    movements (counted by how much lies beside the station; where nothing does, the line goes on with the bone it has, a
    line with nothing beside it anywhere takes the nearest). Along a line the bone changes only where that wins more than
    PEN, only to a bone that a joint joins to it, and only where both bones are near (NEARBY): a vessel that runs
    between two toes keeps to one of them, it is not handed over half way by way of a metatarsal 17 mm off. Only in the
    open (OPEN: a nerve of the loin on its way from the spine round the belly wall to the hip bone) may a line pass to a
    bone that no joint joins to the one it has. Lines side by side change bones at the same height where they can."""
    n = S.n
    U = ((B.conf + 1e-3) * S.len / (2 * MM))[:, None] * (B.misfit() + PRIOR * B.dist / MM)
    U[B.dead] = BAR
    same = block[:, None] == block[None, :]
    change = np.where(same, PEN_BLOCK, np.where(joined[block[:, None], block[None, :]], PEN, BAR))
    np.fill_diagonal(change, 0.0)
    li, lj, lgap = links
    la, lb = np.r_[li, lj], np.r_[lj, li]
    lq = np.tile(Q_SIDE * np.exp(-(np.maximum(lgap, 0) / (3 * MM)) ** 2), 2)
    o = np.argsort(la, kind='stable')
    la, lb, lq = la[o], lb[o], lq[o]
    near = B.dist <= NEARBY[0] * B.dist[:, :1] + NEARBY[1]
    free = B.A.open & (B.dist[:, 0] > OPEN)
    lab = B.cand[np.arange(n), U.argmin(axis=1)]
    thick = sorted(range(len(S.lines)), key=lambda l: -S.R[S.lines[l]['first']])
    for sweep in range(SWEEPS):
        moved = 0
        for l in thick:
            a, m = S.lines[l]['first'], S.lines[l]['n']
            u = U[a:a + m].copy()
            k0, k1 = np.searchsorted(la, [a, a + m])
            if sweep and k1 > k0:                       # (the first time round each line alone)
                np.add.at(u, la[k0:k1] - a, lq[k0:k1, None] * (block[B.cand[la[k0:k1]]] != block[lab[lb[k0:k1]]][:, None]))
            new = cheapest(u, B.cand[a:a + m], change, near[a:a + m], free[a:a + m])
            moved += int((new != lab[a:a + m]).sum())
            lab[a:a + m] = new
        if sweep and not moved:
            break
    return lab


def few_bones(S, B, block, links, allowed, W0, conf, say):
    """Fewer bones for the lines that run in the open (OPEN), where bones of a whole row lie about equally far off: the
    wall of the belly has the hip bone, five lumbar vertebrae and four ribs behind it. Each station's own finding names
    three of them, its neighbour three others; evened out along the line that makes six or more, of which a station can
    keep three only, and with every change of those the line makes a small step. One joint alone does not show it, all of
    them together do: when the whole trunk bent the vessels under the skin of the belly curled.

    So the lines that run together in the open agree on their bones: as long as more than three (of those that move
    against one another) are named within CROWD of a place, they leave out the bone that they miss least. Changes W0 and
    `allowed`."""
    free = B.A.open & (B.dist[:, 0] > OPEN)
    li, lj, _ = links
    both = free[li] & free[lj]
    along = free[S.ei] & free[S.ej]
    i, j = np.r_[S.ei[along], li[both]], np.r_[S.ej[along], lj[both]]
    _, group = sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(i)), (i, j)), shape=(S.n, S.n)), directed=False)
    nb = int(block.max()) + 1
    at = np.zeros(S.n)                                                # how far along its line every station is
    for l in S.lines:
        s = slice(l['first'] + 1, l['first'] + l['n'])
        at[s] = np.cumsum(S.eh[np.searchsorted(S.ei, np.arange(s.start - 1, s.stop - 1))])
    for q in np.unique(group[free]):
        of = np.flatnonzero(free & (group == q))
        w = conf[of] * S.len[of]
        out = []
        while True:
            named = np.zeros((len(of), nb), bool)
            for b in np.flatnonzero((W0[of] > 0.02).any(axis=0)):
                named[:, block[b]] |= W0[of, b] > 0.02
            near = named.copy()
            for l in np.unique(S.line[of]):
                e = np.flatnonzero(S.line[of] == l)
                a = at[of[e]]
                sums = np.vstack([np.zeros(nb, int), np.cumsum(named[e], axis=0)])
                near[e] = sums[np.searchsorted(a, a + CROWD, 'right')] - sums[np.searchsorted(a, a - CROWD, 'left')] > 0
            crowd = near.sum(axis=1) > 3
            if not crowd.any():
                break
            best = None
            for k in np.flatnonzero(near[crowd].any(axis=0)):
                can = allowed[of] & (block[B.cand[of]] != k)
                hit = np.flatnonzero((W0[of][:, block == k] > 0).any(axis=1))      # (only those that name it now have to look for others)
                if not can[hit].any(axis=1).all():
                    continue
                now, was = B.found(can[hit], of[hit]), B.found(allowed[of[hit]], of[hit])
                miss = float(((now[1] - was[1]) * w[hit]).sum() / w.sum())
                if best is None or miss < best[0]:
                    best = miss, k, hit, now[0], can
            if best is None:
                break
            miss, k, hit, W, can = best
            W0[of[hit]], allowed[of] = W, can
            out.append(f'{", ".join(b for b, x in zip(B.A.bones, block) if x == k)[:40]} ({np.sqrt(max(miss, 0)) / MM:.1f} mm)')
        if out:
            parts = sorted({S.lines[l]['part'] for l in S.line[of]})
            say(f'  in the open, {len(parts)} parts ({", ".join(parts)[:90]}) go without {", ".join(out)}')
    return W0, allowed


def short_way(S, D, links, tie, ends, most):
    """How much of the short way round a joint every station takes (js/follow_tube.js): nothing on a bone, all of it from
    MEAN[1] off the nearest bone, and nowhere more than `most` (solve(): less where a line would sink into the joint: on
    the short way what lies 2 cm in front of the elbow's axis comes to 1 cm of it when the elbow is bent by 120 degrees);
    evened out along the lines and between the lines of a bundle, and a line that starts from another starts with what
    that line has there."""
    u = np.clip((D.min(axis=1) - S.R - MEAN[0]) / (MEAN[1] - MEAN[0]), 0, 1)
    u = np.minimum(u * u * (3 - 2 * u), most)
    li, lj, own = links[0], links[1], tie < JOIN
    i, j, g = np.r_[S.ei, li[own]], np.r_[S.ej, lj[own]], np.r_[(MEAN_EVEN / S.eh) ** 2, tie[own]]
    L = sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[i, j, i, j], np.r_[i, j, j, i])), shape=(S.n, S.n))
    ea, eb, ec, et = ends
    c = np.ones(S.n)
    c[ea] = JOIN
    F = splu((L + sp.diags(c)).tocsc())
    for _ in range(6 if len(ea) else 1):                              # (a line may start from one that starts from a third)
        mean = F.solve(c * u)
        u[ea] = (1 - et) * mean[eb] + et * mean[ec]
    for _ in range(3 if len(ea) else 0):
        mean[ea] = (1 - et) * mean[eb] + et * mean[ec]
    return np.clip(mean, 0, 1)


def levers(S, A, D, W0):
    """(station, bone): how far that bone alone would take the station from where its own finding takes it, at most, in
    any movement. Far from a joint a small share of the wrong bone is a long way: half way down the thigh a tenth of the
    hip bone leaves a vessel 2 cm behind its muscles when the hip bends."""
    I0, w0 = three(W0, S.X, A)
    out = np.zeros((S.n, len(A.bones)))
    for m in np.flatnonzero(A.turning.any(axis=1)):
        own = lib.placed(S.X, I0, w0, S.mean, A.T[m])
        t = A.turning[m]
        out[:, ~t] = np.maximum(out[:, ~t], np.linalg.norm(own - S.X, axis=1)[:, None])
        for b in np.flatnonzero(t):
            out[:, b] = np.maximum(out[:, b], np.linalg.norm(S.X @ A.T[m, b, :3, :3].T + A.T[m, b, :3, 3] - own, axis=1))
    return out


# ------------------------------------------------------------------ no faster than a tube can follow
def paces(X, mean, A, K, gid, P, cache, key):
    """Along one line (its stations X and how much of the short way each takes, its bones K, gid the block of each, P
    (station, block) the blocks' shares): how much of its share every block may pass to every other over each step
    (step, to, from; pace.py works with that).

    Where the share of block g rises by ds over one step at the cost of block h, the far end of the step is carried
    ds * v further than the near end's own shares carry it, v being how fast the place moves as the share passes from h
    to g. The tube is a hose: its rings stand square on the line wherever that goes (js/follow_tube.js), so what limits
    ds is the line alone. The step must keep PRESS of its length along the way its own turn carries it (less, and the
    line is crumpled; under nothing, folded back on itself), and it may not grow longer than STRETCH, in every movement.

    v and the way of the step are those at the shares P. How far they part goes with the shares: below the shoulder the
    first half of the way from the scapula to the humerus presses a line together when the arm is raised, the second
    half draws it out. (With the limit that holds for every stage of the change the vessels of the arm left the scapula
    only half way down to the elbow, and lay 5 cm beside the muscles they run between.)"""
    c = parted(X, A, K, gid, cache, key)
    n = len(P) - 1
    if 'rate' not in c:
        c['rate'], c['lots'] = np.zeros((n, *2 * P.shape[1:])), {}
    counts = counting(P, np.zeros(len(P), bool))
    # a piece of the line at a time, each with the blocks that count there: a line from the neck to the hand passes thirty,
    # six or seven at a time, and what the fingers do is nothing to it at the shoulder
    for a in range(0, n, LOT):
        s, e = slice(a, min(a + LOT, n) + 1), slice(a, min(a + LOT, n))
        here = np.flatnonzero(counts[s].any(axis=0))
        p, l = P[s][:, here], c['lots'].get(a)
        p = p / p.sum(axis=1)[:, None]
        if l is None or not np.array_equal(here, l['here']):
            T = c['T'][:, here]
            rows = np.unique(np.round(np.c_[T.reshape(len(T), -1), c['least']], 6), axis=0, return_index=True)[1]
            rows = rows[np.ptp(T[rows], axis=1).max(axis=(1, 2), initial=0) > 1e-9]             # (the movements in which these blocks part)
            l = c['lots'][a] = {'here': here, 'rows': rows, 'full': None}
            c['rate'][e] = 0
        if l['full'] is None or not np.array_equal(mean[s], l['mean']) or np.abs(p - l['full']).max() > ANEW:
            l['near'], l['full'], l['mean'] = l['rows'], p, mean[s].copy()       # (all the movements)
        elif np.abs(p - l['at']).max() < SAME:
            continue
        T, Q, least = c['T'][l['near']][:, here], c['Q'][l['near']][:, here], c['least'][l['near']]
        each = rates(X[s], mean[s], p, T, Q, least)
        out = each.min(axis=0, initial=np.inf)
        if len(l['near']) == len(l['rows']):                          # (from here on those that may set the limit)
            l['near'] = l['near'][(each <= CLOSE * np.minimum(out, 10 / CLOSE)).any(axis=(1, 2, 3))]
        l['at'] = p
        c['rate'][np.ix_(np.arange(a, e.stop), here, here)] = np.minimum(SAFE * out, 10)
    return c['rate']


def turns(X, A, K, gid):
    """How a line's blocks go in the movements in which any of them moves: their turns (movement, block, 4, 4), every
    different one once; how far each may press the line; how many movements it stands for; and where each block takes
    the stations X (movement, station, block, 3)."""
    Kr = K[[np.flatnonzero(gid == g)[0] for g in range(gid.max() + 1)]]             # (one bone stands for its block)
    moves = np.flatnonzero(A.turning[:, Kr].any(axis=1))
    T = A.T[moves][:, Kr]
    _, one, many = np.unique(np.round(np.c_[T.reshape(len(moves), -1), A.press[moves]], 6), axis=0, return_index=True, return_counts=True)
    T = T[one]
    return T, A.press[moves][one], many, np.einsum('mgij,sj->msgi', T[..., :3, :3], X) + T[:, None, :, :3, 3]


def leverage(X, A, K, gid):
    """How far every two blocks of a line take each station apart at most, in any movement (station, block, block)."""
    at, n = turns(X, A, K, gid)[3].astype(np.float32), gid.max() + 1
    lever = np.zeros((len(X), n, n))
    for g in range(n - 1):
        d = at[:, :, g + 1:] - at[:, :, g:g + 1]
        lever[:, g, g + 1:] = lever[:, g + 1:, g] = np.sqrt(np.einsum('msgi,msgi->msg', d, d).max(axis=0, initial=0))
    return lever


def parted(X, A, K, gid, cache, key):
    """What paces() and within() need of a line's blocks, kept from round to round: their turns in every movement in which
    they go different ways (T, Q; least: how far each may press the line), and how far every two of them take each
    station apart, squared, summed over the movements (apart: station, block, block)."""
    if key not in cache or cache[key]['K'] != tuple(K):
        T, least, many, at = turns(X, A, K, gid)
        at = at * np.sqrt(many)[:, None, None, None]
        G = np.einsum('msgi,mshi->sgh', at, at)
        sq = np.einsum('sgg->sg', G)
        cache[key] = {'K': tuple(K), 'T': T, 'Q': lib.dual(T), 'least': least, 'apart': np.maximum(sq[:, :, None] + sq[:, None, :] - 2 * G, 0)}
    return cache[key]


def pace(X, A, kept, k, K, M, f, c, held, main, mean, ease, well):
    """The shares f of the line k (its stations X, its bones K, M the block of each, main the first bone of each block)
    within the limit, with three blocks a station, and by how much more than allowed they change over every step.
    c: how much a station counts; held: those that keep their shares: between two of them the line changes as fast
    as it takes; mean: how much of the short way each takes; ease: how much of the limit a step may use; well: see
    within()."""
    P, gid = f @ M, M.argmax(axis=1)
    of, rate, Q = parted(X, A, K, gid, kept, k), np.inf, P
    for turn in range(AGAIN):                                         # (what is allowed goes with the shares: so it is asked again for those that came out)
        was, rate = Q, np.minimum(rate, ease * paces(X, mean, A, K, gid, Q, kept, k))
        Q, more, of['three'] = within(P, c, rate, of['apart'], held, of.get('three'), well and turn == AGAIN - 1)
        if np.abs(Q - was).max() < 0.02 and not (well and more.max(initial=0) > BEYOND):
            break
    g = f * (np.where(P > 1e-9, Q / np.maximum(P, 1e-9), 0) @ M.T)    # each bone by its block
    g[:, main] += np.where(P > 1e-9, 0, Q)                            # (a block that had no share there: its main bone on this line)
    return g, more


def rates(X, mean, P, T, Q, least, lot=48):
    """paces(): how much of its share every block may pass to every other over each step in every movement (movement, step,
    to, from), at the shares P (station, block) of the stations X. T (movement, block, 4, 4), Q (the same as dual
    quaternions): where each movement takes the blocks; least: the share of its length that a movement may press the line
    to. In single precision: a step of 1.5 mm is good to a ten thousandth."""
    X, mean, P, T, Q, least = (np.asarray(x, np.float32) for x in (X, mean, P, T, Q, least))
    q, mid = P.shape[1], 0.5 * (X[1:] + X[:-1])
    p, k = 0.5 * (P[1:] + P[:-1]), 0.5 * (mean[1:] + mean[:-1])
    p = p / p.sum(axis=1)[:, None]
    step = X[1:] - X[:-1]
    ln = np.maximum(np.linalg.norm(step, axis=1), 1e-12)
    t, main, i = step / ln[:, None], p.argmax(axis=1), np.arange(len(p))
    out = np.empty((len(T), len(p), q, q), np.float32)

    def way(d, x):
        """What a turn (a dual quaternion of any length) carries the points x by, times half its length squared."""
        w, v, dw, e = d[..., :1], d[..., 1:4], d[..., 4:5], d[..., 5:8]
        return np.cross(v, np.cross(v, x) + w * x + e) + w * e - dw * v

    for a in range(0, len(T), lot):
        Tm, Qm, keeps = T[a:a + lot], Q[a:a + lot], least[a:a + lot][:, None]
        sign = np.where(np.einsum('msi,mgi->msg', Qm[:, main, :4], Qm[..., :4]) < 0, -1, 1).astype(np.float32)
        d = np.einsum('msg,sg,mgi->msi', sign, p, Qm)                                # (the blend of the turns at every step)
        size = np.einsum('msi,msi->ms', d[..., :4], d[..., :4])[..., None]
        alone = lambda x: np.einsum('mgij,sj->msgi', Tm[..., :3, :3], x) + Tm[:, None, :, :3, 3]
        ends = []
        for x, m in ((X[:-1], mean[:-1]), (X[1:], mean[1:])):
            round_it = x + 2 * way(d, x) / size
            ends.append(round_it + m[:, None] * (np.einsum('sg,msgi->msi', p, alone(x)) - round_it))
        step_ = (ends[1] - ends[0]) / ln[:, None]                                   # the step as those shares leave it, in lengths of its own
        # how fast the middle of the step moves as the share of each block grows
        by, here = alone(mid), way(d, mid)
        turn = Qm[:, None] * sign[..., None]                                        # (movement, step, block, 8)
        more = way(d[:, :, None] + turn, mid[None, :, None]) - here[:, :, None] - (by - mid[None, :, None]) / 2
        more = 2 * more / size[:, :, None] - 4 * here[:, :, None] * np.einsum('msi,msgi->msg', d[..., :4], turn[..., :4])[..., None] / size[:, :, None] ** 2
        v = (more + k[None, :, None, None] * (by - more)) / ln[None, :, None, None]
        r = d[..., :4] / np.sqrt(size)
        to = t + 2 * np.cross(r[..., 1:4], np.cross(r[..., 1:4], t) + r[..., :1] * t)
        ahead, aa = np.einsum('msi,msi->ms', step_, to), np.einsum('msi,msi->ms', step_, step_)
        forth, av = np.einsum('msgi,msi->msg', v, to), np.einsum('msgi,msi->msg', v, step_)
        G = np.einsum('msgi,mshi->msgh', v, v)
        gg = np.einsum('msgg->msg', G)
        forth, av = forth[..., :, None] - forth[..., None, :], av[..., :, None] - av[..., None, :]
        vv = np.maximum(gg[..., :, None] + gg[..., None, :] - 2 * G, 0)
        with np.errstate(divide='ignore', invalid='ignore'):
            may = np.where(forth < -1e-9, np.maximum(ahead - keeps, 0)[..., None, None] / np.maximum(-forth, 1e-30), np.inf)
            long = np.where(vv > 1e-12, (-av + np.sqrt(av * av + vv * np.maximum(STRETCH ** 2 - aa, 0)[..., None, None])) / np.maximum(vv, 1e-30), np.inf)
        out[a:a + lot] = np.minimum(may, long)
    return out


def there(P):
    """The blocks that have a share at a station (or next to it), for the shares P (station, block)."""
    some = P >= 0.02
    here = some.copy()
    for k in (1, 2):
        here[k:] |= some[:-k]
        here[:-k] |= some[k:]
    return here


def beside(S, links):
    """Each link between two lines, both ways: (a, b, c, t, k): the station a, the two stations b and c of the other line
    that it lies between and how far from b to c, and k the link's place in `links`. (The nearest station alone would
    give a line whose stations stand closer than its neighbour's the same shares twice, then a jump.)"""
    li, lj = links[0], links[1]
    a, b, k = np.r_[li, lj], np.r_[lj, li], np.r_[np.arange(len(li)), np.arange(len(li))]
    best = (np.full(len(a), np.inf), b.copy(), np.zeros(len(a)))
    for step in (-1, 1):
        c = np.clip(b + step, 0, S.n - 1)
        ok = S.line[c] == S.line[b]
        bc = S.X[c] - S.X[b]
        t = np.where(ok, np.clip(np.einsum('ij,ij->i', S.X[a] - S.X[b], bc) / np.maximum(np.einsum('ij,ij->i', bc, bc), 1e-18), 0, 1), 0)
        off = np.where(ok, np.linalg.norm(S.X[a] - (S.X[b] + t[:, None] * bc), axis=1), np.inf)
        better = off < best[0]
        best = (np.where(better, off, best[0]), np.where(better, c, best[1]), np.where(better, t, best[2]))
    o = np.argsort(a, kind='stable')
    return a[o], b[o], best[1][o], best[2][o], k[o]


def starts(S, side, tie, end):
    """The ends of lines that start from another line or end in it: (a, b, c, t), the end station a and the place it
    starts from, between the stations b and c of the other line, t of the way from b to c; the lines in the order in
    which a trunk comes before its branches; and for each of those ends the end of the other line where the two meet end
    to end (-1: it leaves the other line along the way). Where lines meet end to end (an artery that goes on under another
    name, a trunk that parts in two, two branches that leave their trunk at one place), the thickest leads and the
    others start from it (of equal ones the longest): none starts from one that starts from it."""
    la, lb, lc, lt, lk = side
    sel = (tie[lk] >= JOIN) & end[la]
    la, lb, lc, lt = la[sel], lb[sel], lc[sel], lt[sel]
    off = np.linalg.norm(S.X[la] - ((1 - lt)[:, None] * S.X[lb] + lt[:, None] * S.X[lc]), axis=1)
    # the other line's own end is there too: the two meet end to end
    first = np.array([l['first'] for l in S.lines])[S.line[lb]]
    last = first + np.array([l['n'] for l in S.lines])[S.line[lb]] - 1
    other = np.where(np.linalg.norm(S.X[la] - S.X[first], axis=1) <= np.linalg.norm(S.X[la] - S.X[last], axis=1), first, last)
    meets = np.linalg.norm(S.X[la] - S.X[other], axis=1) <= np.maximum(S.R[la], S.R[other]) + 0.5 * MM
    rank, es = np.zeros(S.n, int), np.flatnonzero(end)
    rank[es[np.lexsort((-S.line[es], np.array([l['n'] for l in S.lines])[S.line[es]], np.round(S.R[es], 5)))]] = np.arange(len(es))
    out = {}
    for i in np.lexsort((off, la)):                                   # (of several places, the nearest)
        a = int(la[i])
        if not meets[i]:
            if a not in out or out[a][0] >= 0:
                out[a] = (-1, lb[i], lc[i], lt[i], -1)
        elif rank[other[i]] > rank[a] and (a not in out or 0 <= out[a][0] < rank[other[i]]):
            out[a] = (rank[other[i]], lb[i], lc[i], lt[i], other[i])
    a = np.array(sorted(out), int)
    ends = (a, np.array([out[x][1] for x in a], int), np.array([out[x][2] for x in a], int), np.array([out[x][3] for x in a], float))
    return ends, in_turn(len(S.lines), S.line[a], S.line[ends[1]]), np.array([out[x][4] for x in a], int)


def in_turn(n, after, before):
    """0 to n - 1 in the order in which each comes after those it starts from (`after` starts from `before`). In a ring of
    lines that end in one another, the ring is entered where it is met first: its last line is gone through before the
    one it starts from."""
    lead = {}
    for x, b in zip(after, before):
        lead.setdefault(int(x), []).append(int(b))
    order, state = [], {}
    for k in range(n):
        stack = [(k, iter(lead.get(k, ())))]
        if k in state:
            continue
        state[k] = 1
        while stack:
            x, it = stack[-1]
            nxt = next((j for j in it if j not in state), None)
            if nxt is None:
                stack.pop()
                order.append(x)
            else:
                state[nxt] = 1
                stack.append((nxt, iter(lead.get(nxt, ()))))
    return np.array(order, int)


def runs(S, ends, meets):
    """The lines as they run on into one another: the brachial artery goes on as the radial, the posterior cord as the
    radial nerve. Each run as its stations in their order; the runs in the order in which a trunk comes before its
    branches; and which of the ends of starts() lie within a run. Where several lines meet, the one that leads there goes
    on in the one that goes on most straight and most of its own size.

    What the shares may change by is worked out for a run as a whole (gentle()): in front of the elbow the change from
    the humerus to the radius takes 4 cm, and the radial nerve parts in two in the middle of it. Line by line, the trunk
    would not leave the humerus, for its own bone lies beside it, and its branches would have to do all of it in the
    length that is left."""
    first = np.array([l['first'] for l in S.lines])
    last = first + np.array([l['n'] for l in S.lines]) - 1
    def away(e):                                                      # (the way a line leaves its end e)
        l = S.line[e]
        back = min(3, last[l] - first[l])
        d = S.X[e + back if e == first[l] else e - back] - S.X[e]
        return d / max(np.linalg.norm(d), 1e-12)
    goes_on, inner = {}, np.zeros(len(ends[0]), bool)
    for lead in np.unique(meets[meets >= 0]):
        i = np.flatnonzero(meets == lead)
        best = i[np.argmax([-away(ends[0][x]) @ away(lead) + min(S.R[ends[0][x]] / S.R[lead], 1) for x in i])]
        a = int(ends[0][best])
        if lead not in goes_on and a not in goes_on and S.line[a] != S.line[lead]:
            goes_on[lead], goes_on[a] = a, lead
            inner[best] = True
    out, seen = [], set()
    for loose in (True, False):                                       # (from the free ends on; what is then left are rings, cut open where they are met)
        for l in range(len(S.lines)):
            for e in (first[l], last[l]):
                if l in seen or (loose and e in goes_on):
                    continue
                run, at = [], int(e)
                while at is not None and S.line[at] not in seen:
                    m = S.line[at]
                    seen.add(m)
                    run.append(np.arange(first[m], last[m] + 1) if at == first[m] else np.arange(last[m], first[m] - 1, -1))
                    at = goes_on.get(int(last[m] if at == first[m] else first[m]))
                out.append(np.concatenate(run))
    of = np.zeros(S.n, int)
    for k, s in enumerate(out):
        of[s] = k
    side = np.flatnonzero(~inner)
    a, b = of[ends[0][side]], of[ends[1][side]]
    return out, in_turn(len(out), a[a != b], b[a != b]), inner




def mixed(I, w, b, c, t, S, A):
    """The shares (three bones) at the places between the stations b and c, t of the way: as the points of a tube
    have them there (main(): those of the two stations they lie between, brought down to three bones)."""
    Wr, rows = np.zeros((len(b), len(A.bones))), np.arange(len(b))[:, None]
    np.add.at(Wr, (rows, I[b]), (1 - t)[:, None] * w[b])
    np.add.at(Wr, (rows, I[c]), t[:, None] * w[c])
    return three(Wr, (1 - t)[:, None] * S.X[b] + t[:, None] * S.X[c], A)


def at_ends(I, w, ends, S, A):
    """The shares (I, w: three bones a station) with every end of starts() on exactly the shares of the place it starts from."""
    ea, eb, ec, et = ends
    I, w = I.copy(), w.copy()
    for _ in range(3 if len(ea) else 0):                              # (an end may start from an end that starts from a third line)
        I[ea], w[ea] = mixed(I, w, eb, ec, et, S, A)
    return I, w


def gentle(S, A, W, conf, side, tie, along, end, block, cache, ends, chains, squeeze, crew):
    """The shares W, changing along every line no faster than leaves it whole.

    Where a line passes from one bone to the next, the two bones take its stations apart, and the shares decide how that
    is spread along the line: a quick change draws it out where the bones part, and where they close (behind a bent
    knee) it presses it together until it is folded back on itself. paces() says how fast the shares may change at every
    step. Where the muscles beside a line change bones faster than that (the app carries each point of a muscle by the
    bones nearest to it, so the muscles themselves fold there), the line follows them as closely as it can: of all
    shares within the limit, those that leave the stations least far from where their own shares take them (a station
    counts by what lies beside it and by its lever, squared: by how far it is left behind).

    Bones that never move against one another (a block: tibia and fibula) count as one. A station whose finding counts
    HELD or more keeps its shares, and between two such places the line changes as fast as it takes. A line that has to
    leave its shares takes those beside it along (side, tie). A line that starts from another or ends in it (ends, of starts())
    has exactly that line's shares there, or the branch would slide along its trunk and come off it: the lines are gone
    through once more, a trunk before its branches, each with those ends held to what its trunk has there. What a line
    is changed by in this way is spread along it as its shares are (along: what ties the two stations of every step).
    Lines that run on into one another are one here (chains, of runs()). cache: the levers, kept from round to round;
    crew: works out several lines at a time (pace()). Gives the shares, and by how much they change faster than allowed over every step (of paced())."""
    la, lb, lc, lt, lk = side
    pull = tie[lk]
    whole, order, inner = chains
    run, spot, way = np.zeros(S.n, int), np.zeros(S.n, int), np.zeros(S.n)       # each station's run, its number there, how far along it lies
    for k, s in enumerate(whole):
        run[s], spot[s] = k, np.arange(len(s))
        way[s] = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S.X[s], axis=0), axis=1))]
    keep = (pull > 0) & ~((pull >= JOIN) & ~end[la] & end[lb])       # (a line is not drawn to the end of one that starts from it)
    keep &= (run[la] != run[lb]) | (np.abs(way[la] - way[lb]) > CROWD)           # (nor a run to its own next piece)
    la, lb, lc, lt, pull = la[keep], lb[keep], lc[keep], lt[keep], pull[keep]
    tied = np.searchsorted(run[la[o := np.argsort(run[la], kind='stable')]], np.arange(len(whole) + 1))
    la, lb, lc, lt, pull = la[o], lb[o], lc[o], lt[o], pull[o]
    # every run's bones: those with a share on it, or on a line it is tied to there
    mine, past = np.zeros((len(whole), W.shape[1]), bool), np.ones((len(whole), W.shape[1]), bool)
    np.logical_or.at(mine, run, W > SOME)
    np.logical_or.at(mine, run[la], (W[lb] > SOME) | (W[lc] > SOME))
    np.logical_and.at(past, run, A.past)
    mine &= ~past
    ea, eb, ec, et = ends
    for k in order:                                                   # (and those of the lines it starts from)
        mine[k] |= mine[run[eb[(run[ea] == k) & ~inner]]].any(axis=0)
    step = np.full(S.n, -1)
    step[S.ei] = np.arange(len(S.ei))                                 # (the step that begins at a station)

    def own_of(s, K):
        f = W[s][:, K]
        return f / f.sum(axis=1)[:, None]

    lines, reach = [], np.full(S.n, 5 * MM)
    for k, s in enumerate(whole):
        K = np.flatnonzero(mine[k])
        _, gid = np.unique(block[K], return_inverse=True)
        if len(K) < 2 or gid.max() < 1 or len(s) < 2:
            continue
        M = np.zeros((len(K), gid.max() + 1))
        M[np.arange(len(K)), gid] = 1
        P = own_of(s, K) @ M
        if k not in cache or cache[k][0] != tuple(K):
            cache[k] = tuple(K), leverage(S.X[s], A, K, gid)
        lever = cache[k][1]
        near = np.where(there(P)[:, None, :], lever, 0).max(axis=(1, 2))      # (how far the blocks that have a share there take a station apart)
        held = conf[s] >= HELD
        reach[s] = np.maximum(np.where(near > 0, near, lever.max(axis=(1, 2))), 5 * MM)
        w = conf[s] * reach[s] ** 2
        hard = 1e6 * w.max()                                              # (what a held station counts)
        w = np.where(held, hard, w)
        main = np.array([np.flatnonzero(gid == g)[W[s][:, K[gid == g]].sum(axis=0).argmax()] for g in range(M.shape[1])])
        hold = np.where(S.line[s[1:]] == S.line[s[:-1]], along[step[np.minimum(s[1:], s[:-1])]], DRAWN) * 0.5 * (reach[s][1:] ** 2 + reach[s][:-1] ** 2)
        lines.append((k, s, K, M, w, hold, held, hard, main))
    # first every line alone, then, the lightest first, each with the lines beside it as they stand: where a long line
    # and a short one run side by side, the short one gives way (what leaving its own shares costs a line is the sum
    # over its stations)
    G = W.copy()
    lines.sort(key=lambda x: x[4].sum())

    def drawn(k, s, K, w, hold, given=None):
        """A line's shares, moved as the lines beside it had to leave theirs (given: stations, and the shares they have to
        have), and its stations' weights. (That the lines of a bundle go alike is already in W. Drawn to their neighbours'
        shares themselves once more, those that lie among muscles went half way to the veins that hang beside them in the
        fat of the armpit, and lay up to 4 cm off the muscles.) What moves a line is spread along it, or its shares would
        jump where another one comes to lie beside it."""
        own, c = own_of(s, K), w.copy()
        off = np.zeros(own.shape)
        e = slice(tied[k], tied[k + 1])
        if e.stop > e.start:
            a, t = spot[la[e]], lt[e][:, None]
            by = pull[e] * np.maximum(reach[la[e]], reach[lb[e]]) ** 2
            had = lambda i: G[i][:, K] - W[i][:, K]                   # (what they had to leave theirs by)
            np.add.at(off, a, by[:, None] * ((1 - t) * had(lb[e]) + t * had(lc[e])))
            np.add.at(c, a, by)
        if given:
            a, lead, hard = given
            off[a], c[a] = hard * (lead - own[a]), hard
        band = np.vstack([np.r_[0, -hold], c + np.r_[0, hold] + np.r_[hold, 0]])
        f = np.maximum(own + solveh_banded(band, off), 0)
        return f / f.sum(axis=1)[:, None], c

    over = np.zeros(len(S.ei))                                        # (by how much more than allowed the shares change over every step)
    entry, asked = {x[0]: x for x in lines}, cache.setdefault('asked', {})
    crew.share_out({k: len(s) * M.shape[1] ** 2 for k, s, K, M, *_ in lines})

    def beside_it(k):
        """The lines whose shares drawn() looks at."""
        e = slice(tied[k], tied[k + 1])
        return ({*run[lb[e]]} | {*run[lc[e]]}) - {k}

    def task(k, looks, shares, last=False, after=lambda: None):
        """For crew.go(): the line k with the shares and weights that shares() gives (and which of its stations keep theirs).
        Where they are all but those it was asked for before, in this round or the last, what came out then is taken.
        last: what comes out stays, so where it changes too fast every way is tried."""
        _, s, K, M, _, _, _, _, main = entry[k]
        same = S.line[s[1:]] == S.line[s[:-1]]                        # (not the steps from one line of a run to the next)
        at = step[np.minimum(s[1:], s[:-1])]

        def ask():
            f, c, held = shares()
            new = f, np.log(c), S.mean[s], held, np.where(same, squeeze[at], 1)
            for bones, old, found, well in asked.get(k, ()):
                if (well or not last or found[1].max(initial=0) <= BEYOND) and bones == tuple(K) and all(np.abs(a - b).max() <= SETTLED * x for a, b, x in zip(new, old, (1, 10, 3))) and all(map(np.array_equal, new[3:], old[3:])):
                    return put(found)
            asked[k] = [[tuple(K), new, None, last], *asked.get(k, ())[:9]]
            return K, M, f, c, held, main, S.mean[s], new[4][:, None, None], last

        def put(found):
            G[s[:, None], K], more = found
            over[at[same]] = more[same]
            after()

        def take(found):
            asked[k][0][2] = found
            put(found)
        return k, looks, ask, take

    def alone(k):
        _, s, K, _, w, _, held, _, _ = entry[k]
        return task(k, set(), lambda: (own_of(s, K), w, held))

    def together(k, last):
        _, s, K, _, w, hold, held, _, _ = entry[k]
        return task(k, beside_it(k), lambda: (*drawn(k, s, K, w, hold), held), last)

    def from_trunk(k, e, last):
        """The line k with its ends e as its trunks are there."""
        trunks, lead = ({*run[eb[e]]} | {*run[ec[e]]}) - {k}, np.zeros((len(e), G.shape[1]))

        def look():
            lead[:] = (1 - et[e])[:, None] * G[eb[e]] + et[e][:, None] * G[ec[e]]

        def set_ends():
            G[ea[e]] = lead

        def shares():
            look()
            _, s, K, _, w, hold, held, hard, _ = entry[k]
            a = spot[ea[e]]
            f, c = drawn(k, s, K, w, hold, (a, lead[:, K], hard))
            f[a], held = lead[:, K], held.copy()
            held[a] = True
            return f, c, held

        def ends_alone():
            look()
            set_ends()

        return task(k, beside_it(k) | trunks, shares, last, set_ends) if k in entry else (k, trunks, ends_alone, None)

    # the ends: a trunk before its branches (twice: in a ring of lines that end in one another, the first has to start
    # from one that is gone through after it)
    of = {k: np.flatnonzero((run[ea] == k) & ~inner) for k in order} if len(ea) else {}
    crew.go([alone(x[0]) for x in lines])
    for turn in range(3):
        crew.go([together(x[0], turn == 2 and not len(of.get(x[0], ()))) for x in lines])
    for last in (False, True):
        crew.go([from_trunk(k, of[k], last) for k in order if len(of.get(k, ()))])
    for _ in range(3 if len(ea) else 0):
        G[ea] = (1 - et)[:, None] * G[eb] + et[:, None] * G[ec]
    G = np.maximum(G, 0)
    return G / G.sum(axis=1)[:, None], over


def notch(S, A, I, w, block, free, cache, conf, ends, order):
    """After the shares are brought down to three bones a station: where a bone comes or goes along a line in the open
    (free), its share there is no more than the limit lets it grow to from nothing (see gentle). A vein under the skin
    of the belly has a tenth each of the two vertebrae behind it, of which only one is kept at a time: they would
    change places from one station to the next. The limit is that of gentle(): as fast as it takes between two places
    where the line is held, and a line that starts from another has that line's shares at its end and goes on from
    the limit that line has there (the lines in `order`, a trunk before its branches)."""
    if not free.any():
        return at_ends(I, w, ends, S, A)
    I, out = I.copy(), w.copy()
    ea, eb, ec, et = ends
    top_at = np.full((S.n, int(block.max()) + 1), np.inf)             # the limit of every block's share at every station, as far as there is one
    for k in order:
        l = S.lines[k]
        n, s = l['n'], slice(l['first'], l['first'] + l['n'])
        e = np.flatnonzero(S.line[ea] == k)
        if len(e):
            I[ea[e]], out[ea[e]] = mixed(I, out, eb[e], ec[e], et[e], S, A)
        K = np.unique(I[s][out[s] > 0])
        ub, gid = np.unique(block[K], return_inverse=True)
        if len(K) < 2 or gid.max() < 1 or n < 3:
            continue
        g = gid[np.searchsorted(K, I[s])]
        P = np.zeros((n, gid.max() + 1))
        np.add.at(P, (np.arange(n)[:, None], g), out[s])
        h, held = np.where(P <= 0, 0.0, np.inf), conf[s] >= HELD
        for i in e:
            a, tb, tc = ea[i] - s.start, top_at[eb[i]][ub], top_at[ec[i]][ub]
            h[a] = np.minimum(h[a], np.where(np.isfinite(tb) & np.isfinite(tc), (1 - et[i]) * np.minimum(tb, 9) + et[i] * np.minimum(tc, 9), np.inf))
            held[a] = True
        if not np.isfinite(h).any():
            continue
        rate, here = paces(S.X[s], S.mean[s], A, K, gid, P, cache, k), there(P)
        eye = np.eye(P.shape[1], dtype=bool)
        near = (here[1:] | here[:-1])[:, None, :] & ~eye              # (step, g, h): h is there, and is not g
        near |= ~near.any(axis=2, keepdims=True) & ~eye
        up, down = (np.where(near, r, np.inf).min(axis=2) for r in (rate, rate.transpose(0, 2, 1)))
        U, V = np.zeros(P.shape), np.zeros(P.shape)
        U[1:], V[1:] = np.cumsum(up, axis=0), np.cumsum(down, axis=0)
        top = np.minimum(U + np.minimum.accumulate(h - U, axis=0), np.minimum.accumulate((h + V)[::-1], axis=0)[::-1] - V)
        top_at[s][:, ub] = top
        cut = (P > 0) & (free[s] & ~held)[:, None]
        out[s] = out[s] * np.take_along_axis(np.where(cut, np.minimum(P, top) / np.maximum(P, 1e-12), 1), g, axis=1)
        out[s] /= out[s].sum(axis=1)[:, None]
    o = np.argsort(-out, axis=1, kind='stable')
    return at_ends(np.take_along_axis(I, o, axis=1), np.take_along_axis(out, o, axis=1), ends, S, A)


# ------------------------------------------------------------------ evened out, then tried in every movement
def steady(S, reach):
    """The stations with another before and behind them on their line, and the matrix that tells how far a value there is off
    the middle of those two. It is counted by the square of IRON * reach / step (reach: how far the shares are evened out),
    so that what comes and goes within that length counts, and a change that runs on steadily does not."""
    i = np.flatnonzero((S.line[1:-1] == S.line[:-2]) & (S.line[1:-1] == S.line[2:])) + 1
    step = 0.5 * (np.linalg.norm(S.X[i + 1] - S.X[i], axis=1) + np.linalg.norm(S.X[i] - S.X[i - 1], axis=1))
    r, t = (IRON * reach[i] / step) ** 2, np.arange(len(i))
    return i, sp.coo_matrix((np.r_[r, -2 * r, r], (np.r_[t, t, t], np.r_[i - 1, i, i + 1])), shape=(len(i), S.n)).tocsr()


def loosen(S, whole, held, over):
    """The stations that are no longer held to the bone they lie on, because the line has no room to go from that bone to
    the next place where it is held (over, of gentle()): it would fold or tear on the way. An artery of the chest wall
    leaves the axillary artery right over the second rib, and when the shoulder is lifted its trunk goes with the
    scapula; one in front of the elbow lies on the humerus and, a centimetre further, on the radius, and when the elbow
    is bent there is no room for it between the two. So the line leaves the bone at both ends of such a way, over half
    the length it is short of there (and SLACK, a round)."""
    out = np.zeros(S.n, bool)
    step = np.full(S.n, -1)
    step[S.ei] = np.arange(len(S.ei))
    for s in whole:
        h = np.flatnonzero(held[s])
        if not len(h):
            continue
        at = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S.X[s], axis=0), axis=1))]        # (how far along every station is)
        k = step[np.minimum(s[1:], s[:-1])]
        short = np.where(S.line[s[1:]] == S.line[s[:-1]], over[k], 0) * np.diff(at)
        for a, b in zip(np.r_[0, h], np.r_[h, len(s) - 1]):
            miss = short[a:b].sum()
            if miss > TOO_FAST * (at[b] - at[a]) or short[a:b].max(initial=0) > 2 * TOO_FAST * STEP[1]:
                out[s[((at <= at[a]) & (at > at[a] - miss / 2 - SLACK)) | ((at >= at[b]) & (at < at[b] + miss / 2 + SLACK))]] = True
    return out & held


def no_room(S, A, D, I, w, t, ends, runs, off, far):
    """Which of the stations `off`, that end off the bone they lie on, have no room to stay with it. One way along its
    run such a station comes to where the line goes with that bone, and on the way there the shares change about as fast
    as they may: with all the room that is left on it the station would still end more than `far` off. The other way
    the line goes over to another bone, or to the line it starts from, and does not come back first: one that only leaves
    its bone for a while had room to stay."""
    out = np.zeros(S.n, bool)
    W = np.zeros((S.n, len(A.bones)))
    np.add.at(W, (np.arange(S.n)[:, None], I), w)
    tight = np.ones(S.n)                            # (of the step to the next station; two lines that run on meet in one place)
    tight[S.ei] = np.maximum(t['tight'], (t['stretch'] - 1) / (STRETCH - 1))
    trunk = np.isin(np.arange(S.n), ends[0])
    for run in runs:
        for i in np.flatnonzero(np.isin(run, off)):
            b, m = t['drift_to'][run[i]], t['drift_at'][run[i]]
            for s, back in ((run[i:], run[i::-1]), (run[i::-1], run[i:])):
                gap = np.linalg.norm(lib.placed(S.X[s], I[s], w[s], S.mean[s], A.T[m]) - (S.X[s] @ A.T[m, b, :3, :3].T + A.T[m, b, :3, 3]), axis=1)
                share = W[back, b]
                gone = np.flatnonzero(trunk[back] | (D[back, I[back, 0]] < D[back, b]))
                if not len(gone) or (share[:gone[0] + 1] > np.minimum.accumulate(share[:gone[0] + 1]) + 0.02).any():
                    continue
                # (up to where it is with its bone; or as good as with it, a tenth more than `far` off: the line may run on just
                # beyond the limit for a while, with room to spare that would not help this station)
                for there in (np.flatnonzero(gap <= near) for near in (far, 1.1 * far)):
                    if not len(there) or not there[0]:
                        continue
                    way = s[:there[0] + 1]
                    same = S.line[way[1:]] == S.line[way[:-1]]
                    used = np.where(same, tight[np.minimum(way[1:], way[:-1])], 1)
                    change = np.where(same, np.abs(np.diff(W[way, b])), 0)
                    full = used >= FULL / 2
                    left = (change[full] / used[full]).max() * np.maximum(1 - used / FULL, 0).sum() if full.any() else np.inf
                    if gap[0] * (1 - left / max(1 - W[way[0], b], 1e-6)) > far:
                        out[run[i]] = True
    return out


def solve(S, A, D, say=print):
    n = S.n
    digit, others, names = own_digits(S, A, D)
    D = np.where(others | A.past | ((D > A.far) & (D > D.min(axis=1)[:, None])), np.inf, D)
    B = Beside(S, A, D, digit, names)
    block, joined = blocks_of(A)
    li, lj, lgap = links = side_links(S)
    lab = bones_along(S, B, block, joined, links)
    # along a finger or a toe the bone beside the line is its own: the nearest of that finger or toe
    on = np.flatnonzero(digit >= 0)
    phalanx = np.array([lib.digit_of(b) != '' for b in A.bones])
    lab[on] = np.where(phalanx[None, :], D[on], np.inf).argmin(axis=1)
    # each station's own finding, among its own bone and those joined to it (in the open: among all that are near). Where
    # next to nothing lies beside a station (a vein in the open fat), it goes as the app moves a part that brings no shares:
    # with its five nearest bones, each by its distance to the fourth power (the three that count most). What little there
    # is goes before that rule: the thigh is among the five nearest bones of the belly's wall, and does not take it along
    free = B.A.open & (B.dist[:, 0] > OPEN)
    allowed = ~B.dead & (joined[block[lab][:, None], block[B.cand]] | free[:, None])
    W0, _ = B.found(allowed)
    low = np.flatnonzero(B.conf < FEW)
    k = np.where(B.dead[low, :5], 0.0, np.maximum(B.dist[low, :5], MM) ** -4.0)
    k[:, 3:] = 0
    W0[low] = 0
    np.add.at(W0, (low[:, None], B.cand[low, :5]), k / k.sum(axis=1)[:, None])
    low = B.conf < FEW
    conf = np.clip(B.conf, C_LOW, C_MAX)                              # (a station with a bone right beside it counts many times one that lies among muscles: its finding is not evened away)
    say(f'  one bone for every stretch: the bone changes {int((lab[S.ei] != lab[S.ej]).sum())} times along the lines; {int((~low).sum())} stations with enough beside them for a finding of their own')
    W0, _ = few_bones(S, B, block, links, allowed, W0, conf, say)
    # how far each station's shares are evened out: by its distance from the middle of the nearest bone (a toe's bone is
    # 7 mm thick, the femur 60), which is about its distance from the axis the next joint turns about
    thin = np.array([np.ptp((v - v.mean(0)) @ np.linalg.svd(v - v.mean(0), full_matrices=False)[2].T, axis=0).min() for v in (A.bone[b]['v'] for b in A.bones)])
    reach = np.clip(0.6 * (D.min(axis=1) + np.minimum(4 * MM, thin[D.argmin(axis=1)] / 2)), SMOOTH[0], np.maximum(SMOOTH[1], SMOOTH[2] * S.R))
    inner, waves = steady(S, reach)
    reach = 0.5 * (reach[S.ei] + reach[S.ej])
    along = (reach / S.eh) ** 2
    more = np.ones(len(S.ei))                                         # (raised where a line folds)
    # two lines side by side are tied as far as their own findings name the same bones, and not at all where no joint
    # joins their bones: the vessels of two toes are not
    alike = np.where(joined[block[lab[li]], block[lab[lj]]] | (low[li] & low[lj]) | (free[li] & free[lj]), np.minimum(W0[li], W0[lj]).sum(axis=1), 0.0)
    tie = SIDE * np.exp(-(np.maximum(lgap, 0) / (3 * MM)) ** 2) * alike ** 2
    # a line that starts from another, or ends in it, has that line's shares there: a branch does not slide along its trunk
    end = np.zeros(n, bool)
    end[[l['first'] for l in S.lines]] = end[[l['first'] + l['n'] - 1 for l in S.lines]] = True
    # (lines of one kind: a nerve that ends on an artery does not start from it)
    kind = np.array([l['part'].split('.')[0] for l in S.lines])[S.line]
    tie[(end[li] | end[lj]) & (kind[li] == kind[lj]) & (lgap + S.R[li] + S.R[lj] <= np.maximum(S.R[li], S.R[lj]) + 0.5 * MM)] = JOIN
    side, far, far3 = beside(S, links), {}, {}
    ends, order, meets = starts(S, side, tie, end)
    chains = runs(S, ends, meets)
    say(f'  {len(ends[0])} ends of lines start from another line or end in it; {len(S.lines)} lines run on as {len(chains[0])}')
    most = np.ones(n)                                                 # (how much of the short way a station may take)
    for parts, joint, near, far_ in lib.SETS[A.set].get('round', []):
        of = np.array([bool(re.fullmatch(parts, l['part'])) for l in S.lines])[S.line]
        u = np.clip((np.linalg.norm(S.X - np.asarray(A.J['joints'][joint]['pivot']), axis=1) - near) / (far_ - near), 0, 1)
        most = np.where(of, np.minimum(most, u * u * (3 - 2 * u)), most)
    S.mean = short_way(S, D, links, tie, ends, most)
    lever = np.maximum(levers(S, A, D, W0) / LEVER, 1) ** 2           # each bone's share counts by how far that bone would take the station from its place
    T = Trial(S, A, D, lab)
    tree, mids = cKDTree(S.X), 0.5 * (S.X[S.ei] + S.X[S.ej])
    was, stuck, eline = np.zeros(len(S.ei)), np.zeros(len(S.ei), bool), S.line[S.ei]
    loose, best, scores = np.zeros(n, bool), None, []                 # (see loosen(); the best round so far)
    crew = Crew(lambda kept, k, *what: pace(S.X[chains[0][k]], A, kept, k, *what))
    squeeze = np.ones(len(S.ei))                                      # (how much of what paces() allows a step may use: less where it was pressed or drawn out all the same)
    for rnd in range(ROUNDS):
        i, j, g = np.r_[S.ei, li], np.r_[S.ej, lj], np.r_[along * more, tie]
        L = sp.coo_matrix((np.r_[g, g, -g, -g], (np.r_[i, j, i, j], np.r_[i, j, j, i])), shape=(n, n)).tocsc()
        W = np.zeros_like(W0)
        for k in np.flatnonzero(W0.any(axis=0)):
            c = conf * lever[:, k]
            iron = waves.T @ sp.diags(lever[inner, k] - 1) @ waves    # (far from the joint only, where a hundredth of a share moves the line by millimetres: near it the shares have to change fast)
            W[:, k] = splu((L + iron + sp.diags(c)).tocsc()).solve(c * W0[:, k])
        W = np.where(A.past, 0, np.maximum(W, 0))                     # (nor by way of a line beside it, which that bone does carry)
        W /= W.sum(axis=1)[:, None]
        W, over = gentle(S, A, W, conf, side, tie, along * more, end, block, far, ends, chains, squeeze, crew)
        I, w = notch(S, A, *three(W, S.X, A), block, free, far3, conf, ends, order)
        t = T.run(I, w, links)
        t['cross'] = np.where(alike > 0.5, t['cross'], 0)             # (only lines of one bundle: two toes pressed together are the bones' affair)
        fold, torn, off, deep, into = t['tight'] > 1, t['stretch'] > STRETCH, t['drift'] > DRIFT, t['deep'] > DEEPER, t['cross'] > 0.7 * MM
        none = no_room(S, A, D, I, w, t, ends, chains[0], np.flatnonzero(off), CLEAR * OFF_BONE)
        off &= ~none
        left = off & (t['drift'] > OFF_BONE)                          # (what check.py would find)
        left &= ~no_room(S, A, D, I, w, t, ends, chains[0], np.flatnonzero(left), OFF_BONE)
        sharp = np.full(n, np.inf)
        sharp[T.mid] = t['sharp']
        sharp = np.minimum(sharp[S.ei], sharp[S.ej])
        kink = sharp < BEND
        say(f'  round {rnd}: pressed {int(fold.sum())} steps (least {t["press"].min():.2f}), stretched {int(torn.sum())} (most {t["stretch"].max():.2f}), '
            f'off their bone {int(left.sum())} (most {t["drift"][left].max(initial=0) / MM:.1f} mm; nearly {int((off & ~left).sum())}; without room to stay {int(none.sum())}, {t["drift"][none].max(initial=0) / MM:.1f} mm), '
            f'bent {int((t["sharp"] < BEND).sum())} (sharpest {t["sharp"].min():.2f} radii), '
            f'deeper in a bone {int(deep.sum())} (most {t["deep"][deep].max(initial=0) / MM:.1f} mm), lines into one another {int(into.sum())} (most {t["cross"].max(initial=0) / MM:.1f} mm)')
        score = int((fold | torn).sum()), int(left.sum()), int(off.sum() + kink.sum() + deep.sum() + into.sum())
        scores.append(score)
        if best is None or score < best[0]:
            best = score, (W, I, w, t, conf.copy(), S.mean)
        drawn = none
        if rnd >= CALM:                                               # (what the first rounds could not better is left, or it would go on moving what is good by now)
            kink[:] = deep[:] = into[:] = False
            off, drawn = left, none & ~loose
        if rnd == ROUNDS - 1 or not (fold.any() or torn.any() or kink.any() or off.any() or deep.any() or into.any()):
            break
        if rnd > CALM + 1 and len(set(scores[-3:])) == 1:             # (nor does anything change any more)
            break
        # a fold, a stretch, a kink: the shares are evened out further round it, by as much as it takes (the change of the
        # shares along the line has to come down by `need`; a change spread over k times the length is 1 / k as steep)
        need = np.where(kink, np.minimum(BEND / np.maximum(sharp, 1e-3), 2.5), 1)
        for e in np.flatnonzero((fold | torn) & (over < TOO_FAST)):   # (and one that is pressed or drawn out though it keeps the limit gets less of it)
            near = np.arange(max(e - 2, 0), min(e + 3, len(S.ei)))
            near = near[eline[near] == eline[e]]
            squeeze[near] = np.maximum(np.minimum(squeeze[near], 0.8 * squeeze[e]), 0.2)
        # ... but not where that did not help the last time (a branch that leaves its trunk at an angle keeps a kink
        # there, however far its shares are evened out: going on would only take the line off its own findings)
        stuck |= (need > 1) & (was > 1) & (need >= 0.9 * was)
        was = np.where(need > 1, need, 0.0)
        for k in (1, 2, 3):                                           # (the worst step of a place is not the same one every round)
            near = eline[k:] == eline[:-k]
            was[k:] = np.maximum(was[k:], np.where(near, np.where(need[:-k] > 1, need[:-k], 0.0), 0.0))
            was[:-k] = np.maximum(was[:-k], np.where(near, np.where(need[k:] > 1, need[k:], 0.0), 0.0))
        grow = np.ones(len(S.ei))
        for e in np.flatnonzero((need > 1) & ~stuck):
            near = np.zeros(n, bool)
            near[tree.query_ball_point(mids[e], 2.5 * reach[e] * need[e])] = True
            sel = near[S.ei] & near[S.ej] & (S.line[S.ei] == S.line[S.ei[e]])
            grow[sel] = np.maximum(grow[sel], min(need[e] ** 2, 6))
        more = np.minimum(more * grow, MORE)
        # a line that leaves the bone it lies on is held to it (to the bones, where it lies on more than one): as much as
        # brings it back to its place there and no more (held to that bone alone, it folds where its next stations are not)
        before = loose
        loose = loose | none | loosen(S, chains[0], conf >= HELD, over)
        conf[loose] = np.minimum(conf[loose], DRAWN)
        one = off & (T.lies == 1) & ~loose
        less = np.minimum(HOLD * DRIFT / np.maximum(t['drift'][one], 1e-9), 1)[:, None]
        W0[one] = less * W[one]
        W0[one, t['drift_to'][one]] += 1 - less[:, 0]
        some = (off & ~one) | drawn                                   # (and where there is no room to hold it, it is brought as near as there is)
        W0[some] = 0.5 * W[some]
        W0[some, t['drift_to'][some]] += 0.5
        conf[one] = HELD
        conf[some] = np.maximum(conf[some], DRAWN)
        # one that goes into a bone where it passes from that bone to another takes less of the short way, down to going
        # all the way round the joint (near the joint only: further off the short way and the way round lie centimetres
        # apart, and the line would fold where it passes from the one to the other); one that still does, or that goes
        # with one bone, is drawn to the bone it goes into
        apart = np.linalg.norm(np.einsum('nij,nj->ni', A.T[t['deep_at'], I[:, 0]] - A.T[t['deep_at'], I[:, 1]], np.c_[S.X, np.ones(n)])[:, :3], axis=1)
        round_it = deep & (S.mean > 0.05) & (w[:, 0] < 0.98) & (apart < NEAR_AXIS)
        most[round_it] = np.minimum(most[round_it], S.mean[round_it]) - ROUNDER * np.clip(t['deep'][round_it] / DEEPER, 1, 4)
        most = np.maximum(most, 0)
        if round_it.any():
            S.mean = short_way(S, D, links, tie, ends, most)
        only = deep & ~off & ~round_it
        W0[only] = 0.5 * W[only]
        W0[only, t['deep_in'][only]] += 0.5
        conf[only] = np.minimum(np.maximum(conf[only], 10) * 3, DRAWN)
        # two lines of a bundle that go into one another are tied more closely
        tie[into] = np.maximum(tie[into], np.minimum(np.maximum(tie[into], 5) * 3, 1e4))
    crew.close()
    W, I, w, t, conf, S.mean = best[1]
    return W, (I, w), t, {'conf': conf, 'links': links, 'lab': lab, 'mean': S.mean}


# ------------------------------------------------------------------ onto the models' points
def on_lines(V, lines, S):
    """For each point of a part: the two stations of its line it lies between, how far along (i, j, t), and how far off the
    tube round them it is."""
    idx = np.concatenate([np.arange(l['first'], l['first'] + l['n']) for l in lines])
    _, k = cKDTree(S.X[idx]).query(V, k=min(6, len(idx)))
    k = idx[k.reshape(len(V), -1)]
    best = (np.full(len(V), np.inf), np.zeros(len(V), int), np.zeros(len(V), int), np.zeros(len(V)))
    for c in range(k.shape[1]):
        for step in (-1, 1):
            a = k[:, c]
            b = a + step
            ok = (b >= 0) & (b < S.n)
            b = np.where(ok, b, a)
            ok &= S.line[b] == S.line[a]
            b = np.where(ok, b, a)
            ab = S.X[b] - S.X[a]
            t = np.clip(np.einsum('ij,ij->i', V - S.X[a], ab) / np.maximum(np.einsum('ij,ij->i', ab, ab), 1e-18), 0, 1)
            off = np.abs(np.linalg.norm(V - (S.X[a] + t[:, None] * ab), axis=1) - ((1 - t) * S.R[a] + t * S.R[b]))
            better = off < best[0]
            best = tuple(np.where(better, x, y) for x, y in zip((off, a, b, t), best))
    return best[1], best[2], best[3], best[0]


FIT = .8 * MM                 # a point of a detailed model lies at most so far off the tube round its line


def fit(S, name, over):
    """The lines have to be those of the models as they are now: a work folder may still hold those of an older build, and
    another tool may have moved a part since (tools/sheets does, where it runs over a strap)."""
    bad = []
    for folder, stem in lib.layers_of(name):
        for pid, d in lib.parts_of(os.path.join(lib.ROOT, 'models', folder, f'{stem}_full.glb')).items():
            lines = S.of_part(folder, pid)
            if not lines:
                raise SystemExit(f'{pid} has no middle line in {lines_file(folder, over)}')
            *_, off = on_lines(d['v'], lines, S)
            if np.percentile(off, 99) > FIT:
                bad.append(f'  {pid}: {np.percentile(off, 99) / MM:.1f} mm beside its line in {lines_file(folder, over)}')
    if bad:
        raise SystemExit('the models were not built with these lines, or something has moved them since:\n' + '\n'.join(bad) + '\nname the right lines with --lines FOLDER=WORK (the kept ones: tools/follow/lines)')


EVERY = {'full': 1, 'medium': 2, 'low': 4}   # of a line's stations a level of detail keeps every so many (and its last): the light models' own rings stand 7 to 14 mm apart


def stations_at(lines, every):
    """The stations of these lines that a level of detail keeps, line by line: one of so many, and the last"""
    return [np.unique(np.r_[np.arange(0, l['n'], every), l['n'] - 1]) + l['first'] for l in lines]


def tube_of(S, lines, I, w, mean, bones, V, every, pid):
    """One part's middle lines as a model file of one level of detail holds them, and the place of each of its points V on
    them: the station before it, plus how far on to the next."""
    keeps = stations_at(lines, every)
    counts = [len(k) for k in keeps]
    keep = np.concatenate(keeps)
    first = np.cumsum(np.r_[0, counts[:-1]])
    sub = type('Kept', (), {'X': S.X[keep], 'R': S.R[keep], 'line': np.repeat(np.arange(len(lines)), counts), 'n': len(keep)})
    a, b, t, _ = on_lines(V, [{'first': int(f), 'n': int(c)} for f, c in zip(first, counts)], sub)
    lo, far = np.minimum(a, b), np.where(b > a, t, np.where(b < a, 1 - t, 0.0))
    end = np.isin(lo, first + np.array(counts) - 1)                  # (a point at the very end of a line: counted from the station before)
    lo, far = np.where(end, lo - 1, lo), np.where(end, 1.0, far)
    at = (lo + np.minimum(far, 0.99)).astype(np.float32)
    if (np.floor(at) != lo).any():
        raise SystemExit(f'{pid}: {len(keep)} stations, more than a point can count')
    mine = np.unique(I[keep][w[keep] > 0])
    if len(mine) > 255:
        raise SystemExit(f'{pid}: {len(mine)} bones, more than a station can name')
    return {'bones': [bones[k] for k in mine], 'at': at, 'tube': lib.tube_as_stored(S.X[keep], np.searchsorted(mine, np.where(w[keep] > 0, I[keep], I[keep][:, :1])), w[keep], mean[keep], counts)}


def put(name, S, bones, I, w, mean, past, over, to=None, dry=False, only=None):
    """The middle lines with their shares into the models of every level of detail (to: into copies of them in that
    folder, for trying; the repository's stay as they are; only: these parts, the others keep what they have)."""
    missing = set(only or ()) - {l['part'] for l in S.lines}
    if missing:
        raise SystemExit(f'--only names no part of {name}: {sorted(missing)}')
    for folder, stem in lib.layers_of(name):
        for level in lib.LEVELS:
            path = os.path.join(lib.ROOT, 'models', folder, f'{stem}_{level}.glb')
            out = {}
            for pid, d in lib.parts_of(path).items():
                if only and pid not in only:
                    continue
                out[pid] = tube_of(S, S.of_part(folder, pid), I, w, mean, bones, d['v'], EVERY[level], pid)
                out[pid]['past'] = past[folder, pid]
            if to and not dry:
                os.makedirs(os.path.join(to, folder), exist_ok=True)
                path = shutil.copyfile(path, os.path.join(to, folder, os.path.basename(path)))
            if not dry:
                lib.write_follow(path, out, keep=bool(only))
        if not dry and not to and os.path.abspath(lines_file(folder, over)) != os.path.join(KEPT, f'{folder}.json'):
            os.makedirs(KEPT, exist_ok=True)
            shutil.copyfile(lines_file(folder, over), os.path.join(KEPT, f'{folder}.json'))
        print(f'{folder}: middle lines and shares {"found (not written: --dry)" if dry else "written into " + os.path.join(to, folder) if to else "written"} for {len(out)} parts, three levels')


def main():
    args, over, work, dry, to, only = [], {}, None, False, None, None
    it = iter(sys.argv[1:])
    for x in it:
        if x == '--dry':
            dry = True
        elif x == '--to':
            to = next(it)
        elif x == '--lines':
            folder, _, path = next(it).partition('=')
            over[folder] = path
        elif x == '--work':
            work = next(it)
        elif x == '--only':
            only = next(it).split(',')
        else:
            args.append(x)
    if not args or args[0] not in lib.SETS:
        raise SystemExit(__doc__)
    name = args[0]
    work = work or lib.work_of(name)
    os.makedirs(work, exist_ok=True)
    S = Stations(name, over)
    print(f'{name}: {len(S.lines)} lines of {len({(l["folder"], l["part"]) for l in S.lines})} parts, {S.n} stations')
    fit(S, name, over)
    if args[1:] == ['stations']:
        json.dump({'places': np.round(S.X, 6).tolist()}, open(os.path.join(work, 'stations.json'), 'w'))
        print('->', os.path.join(work, 'stations.json'), '\nnext: node tools/follow/record.mjs URL', lib.SETS[name]['view'], work)
        return
    A = Around(name, work, S)
    D = A.distances(S)
    print(f'beside them: {len(A.rest)} points of muscles, {len(A.bones)} bones, {A.single} movements ({int((A.at >= 0).sum())} move a muscle here) and {len(A.ids) - A.single} Plays')
    W, (I, w), t, extra = solve(S, A, D)
    np.savez_compressed(os.path.join(work, 'shares.npz'), X=S.X, R=S.R, line=S.line, I=I, w=w, conf=extra['conf'], press=t['press'], stretch=t['stretch'],
                        mean=extra['mean'], sharp=t['sharp'], drift=t['drift'], deep=t['deep'], cross=t['cross'], bones=np.array(A.bones), lab=extra['lab'],
                        drift_to=t['drift_to'], deep_in=t['deep_in'], li=extra['links'][0], lj=extra['links'][1], lgap=extra['links'][2],
                        **{k + '_at': t[k + '_at'] for k in ('press', 'sharp', 'drift', 'deep')})
    report = {'set': name, 'stations': S.n, 'movements': t['moves'], 'worst': t['worst'], 'parts': {}}
    for folder, pid in sorted({(l['folder'], l['part']) for l in S.lines}):
        ls = np.concatenate([np.arange(l['first'], l['first'] + l['n']) for l in S.of_part(folder, pid)])
        report['parts'][pid] = {'bones': [A.bones[k] for k in np.unique(I[ls][w[ls] > 0])], 'least_length': round(float(min([t['press'][np.isin(S.ei, ls)].min()], default=1)), 2),
                                'off_bone_mm': round(float(t['drift'][ls].max() / MM), 1), 'deeper_in_bone_mm': round(float(t['deep'][ls].max() / MM), 1)}
    put(name, S, A.bones, I, w, extra['mean'], A.only_past(S, D), over, to, dry, only)
    json.dump(report, open(os.path.join(work, 'report.json'), 'w'), indent=1)
    print('->', os.path.join(work, 'report.json'))
    if not dry and not to:
        import afloat  # (what runs under the skin on a muscle that swells; it reads the models written above)
        afloat.work(name)


if __name__ == '__main__':
    main()
