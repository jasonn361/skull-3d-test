"""How a ligament goes along when a joint moves: which bones each of its points follows, and by what share.

The ends stay on the bones they are attached to (the textbook table tools/soft_landmarks/attach_extra.json); between the ends the shares run evenly, so
a ligament bends like a strap and not in a step. Where a bone, or a ligament that lies deeper, would come through it in any of the app's movements
(content/joints.json), the place is held to that bone or to that deeper ligament, step by step until it lies on top again.
The turns are blended as dual quaternions: a point halfway along goes round the joint at the same distance, it does not cut the corner."""

import sys, json, os, time, collections
import multiprocessing as mp, multiprocessing.connection
from paths import WORK, REPO, CARTILAGES
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl, igl
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from scipy.spatial.transform import Rotation as Ro
from eng import Solid, Sheet, fnormals, edges

cid = lambda p: p[:-2] if p.endswith(("_r", "_l")) else p
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


# ---------------------------------------------------------------- the app's movements
class Moves:
    def __init__(s, path):
        d = json.load(open(path))
        s.J, s.M, s.S = d["joints"], d["motions"], d["sets"]

    def turn(s, m, t):
        j = s.J[m["joint"]]
        p = np.array(m.get("pivot") or j["pivot"]) * 1000
        a = np.array(m.get("axis") or j["axis"], float)
        a /= np.linalg.norm(a)
        at = m.get("from", 0) + (m.get("to", 0) - m.get("from", 0)) * t
        T = np.eye(4)
        if m.get("slide"):
            T[:3, 3] = np.array(m["slide"]) * 1000 * at
            return T
        T[:3, :3] = Ro.from_rotvec(a * np.radians(at)).as_matrix()
        T[:3, 3] = p - T[:3, :3] @ p
        return T

    def bones(s, name, t):
        """bone: its turn (mm) in the movement or set of movements"""
        ids = [x for n in name.split("+") for x in (s.S[n]["motions"] if n in s.S else [n])]
        ids = list(dict.fromkeys(x for i in ids for x in (s.M[i].get("with") or []) + [i]))
        ms = sorted((s.M[i] for i in ids if s.M[i]["joint"] in s.J), key=lambda m: s.J[m["joint"]].get("order") or 0)
        out = {}
        for m in ms:
            T = s.turn(m, t)
            for b in m.get("moving") or s.J[m["joint"]].get("moving") or []:
                out[b] = T @ out[b] if b in out else T
        return out


def dq(M):
    x, y, z, w = Ro.from_matrix(M[:3, :3]).as_quat()
    t = M[:3, 3]
    return np.array(
        [
            w,
            x,
            y,
            z,
            *(
                0.5
                * np.array(
                    [
                        -t[0] * x - t[1] * y - t[2] * z,
                        t[0] * w + t[1] * z - t[2] * y,
                        -t[0] * z + t[1] * w + t[2] * x,
                        t[0] * y - t[1] * x + t[2] * w,
                    ]
                )
            ),
        ]
    )


def pose(v, X, Q):
    """points v (mm) with shares X of the bones, whose turns are the dual quaternions Q"""
    r0 = Q[X.argmax(1), :4]
    sg = np.sign(r0 @ Q[:, :4].T)
    sg[sg == 0] = 1
    q = (X * sg) @ Q
    n = np.linalg.norm(q[:, :4], axis=1)[:, None]
    r, d = q[:, :4] / n, q[:, 4:] / n
    w, x = r[:, :1], r[:, 1:]
    dw, dx = d[:, :1], d[:, 1:]
    return v + 2 * np.cross(x, np.cross(x, v) + w * v) + 2 * (w * dx - dw * x + np.cross(x, dx))


# ---------------------------------------------------------------- shapes
def weld(v, f):
    q = np.round(v, 3)
    _, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    g = inv[f]
    g = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])]
    return v[i], g, inv


class Shape:
    """a closed surface with a quick signed distance"""

    def __init__(s, v, f):
        s.v, s.f = v, f.astype(np.int64)
        s.lo, s.hi = v.min(0), v.max(0)
        s.S = Solid([(v, s.f)])

    def sd(s, p, far=6.0):
        """distance (negative inside), only near the shape: elsewhere far"""
        o = np.full(len(p), far)
        c = ((p > s.lo - far) & (p < s.hi + far)).all(1)
        if c.any():
            o[c] = np.minimum(s.S.sd(p[c])[0], far)
        return o

    def way(s, p, far=6.0):
        """the same with the direction that leads out"""
        o = np.full(len(p), far)
        g = np.zeros((len(p), 3))
        c = ((p > s.lo - far) & (p < s.hi + far)).all(1)
        if c.any():
            d, I, C = s.S.sd(p[c])
            w = np.where(np.abs(d) > 0.02, d, 1.0)[:, None]
            g[c] = np.where(np.abs(d)[:, None] > 0.02, (p[c] - C) / w, s.S.fn[I])
            o[c] = np.minimum(d, far)
        return o, g


class Many:
    """a bone with the cartilage on it"""

    def __init__(s, ms):
        s.m = ms
        s.lo = np.min([x.lo for x in ms], 0)
        s.hi = np.max([x.hi for x in ms], 0)

    def sd(s, p, far=6.0):
        return np.min([x.sd(p, far) for x in s.m], 0)

    def way(s, p, far=6.0):
        r = [x.way(p, far) for x in s.m]
        d = np.array([x[0] for x in r])
        i = d.argmin(0)
        j = np.arange(len(p))
        return d[i, j], np.array([x[1] for x in r])[i, j]


STERNUM = ("manubrium", "sternum_body", "xiphoid_process")


def cart_ids(c):
    n, x = c.split("_")[1:]
    n = int(n)
    return [f"rib_{n}_{x}", *(STERNUM if n <= 7 else ()), *([f"cartilage.costal_{n-1}_{x}"] if n >= 6 else ())]


class Skin:
    """the outer face of a thin sheet: height above it (a folded sheet has no reliable inside)"""

    def __init__(s, v, g):
        s.v, s.f = v, g
        s.lo, s.hi = v[g].min((0, 1)), v[g].max((0, 1))
        s.S = Sheet(v, g)

    def sd(s, p, far=6.0):
        o = np.full(len(p), far)
        c = ((p > s.lo - far) & (p < s.hi + far)).all(1)
        if c.any():
            h, lat = s.S.at(p[c])[:2]
            o[c] = np.where((lat < 0.8) & (h > -far), np.minimum(h, far), far)
        return o

    def way(s, p, far=6.0):
        o = np.full(len(p), far)
        g = np.zeros((len(p), 3))
        c = ((p > s.lo - far) & (p < s.hi + far)).all(1)
        if c.any():
            h, lat, N = s.S.at(p[c])[:3]
            o[c] = np.where((lat < 0.8) & (h > -far), np.minimum(h, far), far)
            g[c] = N
        return o, g


def stiff(v, f):
    """even running along the surface (cotangent weights, never negative)"""
    n = len(v)
    L = igl.cotmatrix(v, f.astype(np.int64)).tocoo()
    q = L.row < L.col
    w = np.clip(L.data[q], 0.05, 5.0)
    a, b = L.row[q], L.col[q]
    C = sp.coo_matrix((np.r_[w, w], (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr()
    return sp.diags(np.asarray(C.sum(1)).ravel()) - C


def pieces(n, f):
    """which piece of the surface each point is on"""
    return connected_components(sp.coo_matrix((np.ones(3 * len(f)), (f.ravel(), np.roll(f, 1, 1).ravel())), (n, n)), directed=False)[1]


def twins(v, f, fn, fa, pc, near=1.6):
    """the two faces of a thin sheet go together (of one piece: the capsules of two toes face each other just as closely)"""
    n = len(v)
    vn = np.zeros((n, 3))
    [np.add.at(vn, f[:, j], fn * fa[:, None]) for j in range(3)]
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]
    d, j = cKDTree(v).query(v, k=min(12, n))
    J = np.repeat(np.arange(n), d.shape[1])
    jj = j.ravel()
    q = (d.ravel() < near) & ((vn[J] * vn[jj]).sum(1) < -0.3) & (pc[J] == pc[jj])
    a, b = J[q], jj[q]
    P = sp.coo_matrix((np.full(2 * len(a), 1.0), (np.r_[a, b], np.r_[b, a])), (n, n)).tocsr()
    return sp.diags(np.asarray(P.sum(1)).ravel()) - P


def samples(v, f, step=1.6):
    """points on the faces: matrix from the corners, area of each"""
    L = np.max([np.linalg.norm(v[f[:, i]] - v[f[:, (i + 1) % 3]], axis=1) for i in range(3)], 0)
    n = np.clip(np.ceil(L / step).astype(int), 1, 6)
    fa = fnormals(v, f)[1]
    R, C, D, A = [], [], [], []
    o = 0
    for k in np.unique(n):
        q = np.nonzero(n == k)[0]
        B = np.array(
            [((i + 1 / 3) / k, (j + 1 / 3) / k, 1 - (i + j + 2 / 3) / k) for i in range(k) for j in range(k - i)]
            + [((i + 2 / 3) / k, (j + 2 / 3) / k, 1 - (i + j + 4 / 3) / k) for i in range(k - 1) for j in range(k - 1 - i)]
        )
        m = len(B)
        r = o + np.arange(len(q) * m)
        R.append(np.repeat(r, 3))
        C.append(np.repeat(f[q], m, axis=0).ravel())
        D.append(np.tile(B, (len(q), 1)).ravel())
        A.append(np.repeat(fa[q] / m, m))
        o += len(q) * m
    return sp.coo_matrix((np.concatenate(D), (np.concatenate(R), np.concatenate(C))), (o, len(v))).tocsr(), np.concatenate(A)


def bary(tr, p):
    a, b, c = tr[:, 0], tr[:, 1], tr[:, 2]
    v0, v1, v2 = b - a, c - a, p - a
    d00 = (v0 * v0).sum(1)
    d01 = (v0 * v1).sum(1)
    d11 = (v1 * v1).sum(1)
    d20 = (v2 * v0).sum(1)
    d21 = (v2 * v1).sum(1)
    de = np.maximum(d00 * d11 - d01 * d01, 1e-12)
    y = (d11 * d20 - d01 * d21) / de
    z = (d00 * d21 - d01 * d20) / de
    w = np.clip(np.stack([1 - y - z, y, z], 1), 0, None)
    return w / w.sum(1)[:, None]


# ---------------------------------------------------------------- the shares
SOFT = {
    "lig.anterior_meniscofemoral": ("lig.lateral_meniscus",),
    "lig.posterior_meniscofemoral": ("lig.lateral_meniscus",),
    "lig.transverse_knee": ("lig.medial_meniscus", "lig.lateral_meniscus"),
}
INNER = (
    "cruciate",
    "meniscofemoral",
    "transverse_knee",
    "head_of_femur",
    "_disc",
    "intra_articular",
    "interosseous_inter",
    "interosseous_cune",
    "interosseous_meta",
    "interosseous_talo",
    "labrum",
    "meniscus",
    "transverse_acetabular",
)  # what lies inside a capsule
ONLY = {
    "lig.annular_radius": ("ulna",),
    "lig.transverse_humeral": ("humerus",),
    "lig.elbow_capsule": ("humerus", "ulna"),
    "lig.radial_collateral_elbow": ("humerus", "ulna"),
}  # what a ligament holds without being attached to it does not lead it (the radius turns inside its ring)
LOOSE = {
    k: ("radius",) for k in ("lig.annular_radius", "lig.elbow_capsule")
}  # what turns inside the ring leads it, and the capsule round it, only where it would come through
NOT = {"lig.radial_collateral_elbow": ("radius",)}  # it ends on the ring: never led by the radius itself
PAIR = {
    "lig.superior_costotransverse": [(f"rib_{n}", f"vertebra_t{n-1}") for n in range(2, 13)]
}  # which two bones each of its straps joins (what else lies near does not lead it)
FIRM = {
    "lig.wrist_capsule": {"radius": (8.0, 1.4), "ulna": (3.0, 1.4)},  # where the joint folds it, the fold lies beyond the edge of these bones
    "lig.dorsal_radioulnar": {"radius": (8.0, 2.4)},  # its end bridges a hollow of the radius: its middle, 2 mm off the bone, went with the ulna
    "lig.palmar_radiocarpal": {"radius": (3.0, 3.6)},  # it stays with the radius up to the fold of the capsule, or the fold tears it
}  # near these bones it lies still and goes with them alone (strength 1/mm2, up to how far from the bone in mm)
SEAT = {k: ("lig.annular_radius",) for k in ("lig.elbow_capsule", "lig.radial_collateral_elbow")}  # attached to another ligament
FOLD = {
    "lig.elbow_capsule": (("humerus", "ulna", "radius"), (0, 0, 1)),
}  # a wall that a hinge folds together: the bone that stays and those that turn, and the side where it bends (fold())


class Follow:
    def __init__(
        s,
        lig,
        bones,
        table,
        moves,
        poses,
        extra=None,
        clear=0.2,
        tol=0.1,
        lie=12.0,
        on=6.0,
        hold=1.0,
        root=1000.0,
        step=1.6,
        first=7,
        rounds=16,
        push=1.0,
        damp=0.01,
        cut=4.0,
        say=True,
    ):
        """lig, bones: {part: (points mm, faces)}; table: {content id: [bones it is attached to]}; poses: [(movement, t)]"""
        s.o = dict(
            clear=clear, tol=tol, lie=lie, on=on, hold=hold, root=root, step=step, first=first, rounds=rounds, push=push, damp=damp, cut=cut
        )
        s.say = say
        s.all = bones
        s.bones = [b for b in bones if not b.startswith("cartilage.costal")]
        s.bi = {b: i for i, b in enumerate(s.bones)}
        s.B = {b: Many([Shape(*weld(*x)[:2]) for x in [bones[b]] + list((extra or {}).get(b, []))]) for b in s.bones}
        s.G = {k: weld(*bones[k]) for k in bones if k not in s.bi}
        s.old, s.redo = None, set()
        s.way, s.how, s.reglue = {}, {}, False
        s.own = set()  # ligaments whose way (s.way) was set by hand: also one that is part of a wall goes that way
        s.L = {k: weld(*x) for k, x in lig.items()}
        s.table = table
        s.X = {}
        s.T = {}
        s.posed = {}
        s.rep = {}
        s.poses = []
        s.Q = []
        s.Minv = []
        for name, t in poses:
            o = moves.bones(name, t)
            M = np.array([o.get(b, np.eye(4)) for b in s.bones])
            s.poses.append((name, t))
            s.Q.append(np.array([dq(m) for m in M]))
            s.Minv.append(np.linalg.inv(M))
        s.M = [np.linalg.inv(m) for m in s.Minv]
        s.trees = {}
        for k, (v, f, _) in s.G.items():
            s.X[k] = s.cart(k, v)
            s.posed[k] = {m: None for m in [None, *range(len(s.poses))]}

    def cart(s, c, p, deep=0):
        """a costal cartilage bends between its rib, the breastbone and the cartilage above: the shares the app gives a point there (js/muscle_motion.js _cartAt)"""
        ids = [b for b in cart_ids(c) if b in s.all]
        X = np.zeros((len(p), len(s.bones)))
        if not ids:
            return X
        for b in ids:
            if b not in s.trees:
                s.trees[b] = cKDTree(s.all[b][0])
        d = np.stack([s.trees[b].query(p)[0] for b in ids], 1)
        o = np.argsort(d, 1)[:, :3]
        w = np.zeros(d.shape)
        np.put_along_axis(w, o, 1 / np.maximum(np.take_along_axis(d, o, 1), 2.0) ** 4, 1)
        one = d.min(1) < 2.5
        w[one] = 0
        w[one, d[one].argmin(1)] = 1
        w /= w.sum(1)[:, None]
        for i, b in enumerate(ids):
            if b in s.bi:
                X[:, s.bi[b]] += w[:, i]
            elif deep < 10 and (w[:, i] > 0).any():
                X += w[:, i : i + 1] * s.cart(b, p, deep + 1)
        return X / np.maximum(X.sum(1), 1e-9)[:, None]

    def near(s, v, far=6.0):
        lo, hi = v.min(0) - far, v.max(0) + far
        return [b for b in s.bones if (s.B[b].lo < hi).all() and (s.B[b].hi > lo).all()]

    def order(s):
        """solids that belong to one bone first, then from the bone outward: where two touch, the one nearer to the bone is the deeper one"""
        s.sd = {}
        s.att = {}
        s.h = {}
        for k, (v, f, _) in s.L.items():
            sd = {b: s.B[b].sd(v) for b in s.near(v)}
            sd = {b: x for b, x in sd.items() if x.min() < 6}
            s.sd[k] = sd
            a = ONLY.get(cid(k), s.table.get(cid(k)) or ())
            s.att[k] = [b for b in sd if cid(b) in a and sd[b].min() < 4]
            s.h[k] = np.min(list(sd.values()), 0) if sd else np.full(len(v), 9.0)
        ks = list(s.L)
        T = {k: Shape(*s.L[k][:2]) for k in ks}
        s.rest = T
        s.outer = {k: s.outside(k) for k in ks}
        s.outer.update({k: None for k in s.G})
        s.rest.update({k: Shape(*x[:2]) for k, x in s.G.items()})
        s.under = {
            k: [q for q in s.G if ((T[q].lo < T[k].hi + 4) & (T[q].hi > T[k].lo - 4)).all() and T[q].sd(s.L[k][0], 3.0).min() < 1.8]
            for k in ks
        }
        dn = {k: set() for k in ks}
        one = {k for k in ks if len(s.att[k]) == 1 and cid(k) not in SOFT and cid(k) not in SEAT and cid(k) not in LOOSE and not s.under[k]}
        s.one = one
        for i, k in enumerate(ks):
            for q in ks[i + 1 :]:
                if not ((T[k].lo < T[q].hi + 2) & (T[k].hi > T[q].lo - 2)).all():
                    continue
                a = T[q].sd(s.L[k][0], 3.0) < 1.8
                b = T[k].sd(s.L[q][0], 3.0) < 1.8
                if a.sum() < 1 or b.sum() < 1:
                    continue
                ik, iq = [any(x in z for x in INNER) for z in (k, q)]
                sk, sq = cid(q) in SEAT.get(cid(k), ()), cid(k) in SEAT.get(cid(q), ())
                if sk != sq:
                    lo, up = (q, k) if sk else (k, q)
                elif (k in one) != (q in one):
                    lo, up = (k, q) if k in one else (q, k)
                elif ik != iq:
                    lo, up = (k, q) if ik else (q, k)
                else:
                    lo, up = (k, q) if np.median(s.h[k][a]) < np.median(s.h[q][b]) else (q, k)
                dn[up].add(lo)
        out = []
        left = dict(dn)
        key = lambda k: (k not in one, not any(x in k for x in INNER), np.median(np.sort(s.h[k])[len(s.h[k]) // 3 :]))
        while left:
            free = [k for k in left if not (dn[k] - set(out))] or [min(left, key=lambda k: (len(dn[k] - set(out)), key(k)))]
            k = min(free, key=key)
            out.append(k)
            del left[k]
        s.down = {k: s.under[k] + [q for q in out[: out.index(k)] if q in dn[k]] for k in out}
        return out

    def outside(s, k):
        """the faces of a thin sheet that look away from the bone; None for a solid"""
        v, f, _ = s.L[k]
        fn, fa = fnormals(v, f)
        c = v[f].mean(1)
        vol = abs((np.cross(v[f[:, 0]], v[f[:, 1]]) * v[f[:, 2]]).sum() / 6)
        if any(x in k for x in INNER) or 2 * vol / fa.sum() > 2.2:
            return None
        near = s.near(v)
        h = lambda p: np.min([s.B[b].sd(p, 30.0) for b in near], 0) if near else np.zeros(len(p))
        up = h(c + 0.4 * fn) > h(c - 0.4 * fn)
        return f[up] if 0.2 < fa[up].sum() / fa.sum() < 0.8 else None

    def run(s, jobs=1):
        t0 = time.time()
        s.seq = s.order()
        todo = []
        for k in s.seq:
            if s.old and k in s.old[0] and k not in s.redo and not s.redo & set(s.down[k]) and not (s.reglue and s.glued(k)):
                s.keep(k, *[x[k] for x in s.old])
                continue
            s.redo.add(k)
            todo.append(k)
        if jobs > 1:
            s.side_by_side(todo, jobs)
        else:
            [s.one_ligament(k) for k in todo]
        if s.say:
            print("order and shares", round(time.time() - t0, 1), "s")
        return s

    def side_by_side(s, todo, jobs):
        """every ligament in a process of its own as soon as all it lies on is finished: the same shares as one after the other, only sooner. What the most others wait for goes first"""
        ctx = mp.get_context("fork")
        wait = {}
        for k in reversed(todo):
            wait[k] = len(s.L[k][0]) + max([wait[q] for q in wait if k in s.down[q]], default=0)
        left = sorted(todo, key=lambda k: -wait[k])
        now = {}

        def part(k, out):
            s.one_ligament(k)
            out.send((s.X[k], s.rep[k], s.how.get(k)))

        while left or now:
            for k in [k for k in left if not set(s.down[k]) & (set(left) | set(now))][: jobs - len(now)]:
                a, b = ctx.Pipe(False)
                p = ctx.Process(target=part, args=(k, b))
                p.start()
                b.close()
                now[k] = (p, a)
                left.remove(k)
            ready = mp.connection.wait([a for _, a in now.values()])
            for k in [k for k in now if now[k][1] in ready]:
                p, a = now.pop(k)
                X, rep, how = a.recv()
                p.join()
                s.keep(k, X, rep)
                if how is not None:
                    s.how[k] = how

    def fold(s, k, X):
        """the side of a wall where a hinge folds it together (FOLD): between its line on the one bone and its line on the other the share of what turns grows in step with the angle round the hinge. So no piece
        overtakes another when the joint bends and the wall lies in even folds. Worked out place by place alone, so that no bone comes through, it stood in spikes in the crook of the elbow"""
        v = s.L[k][0]
        (still, *turned), side = FOLD[cid(k)]
        a = next(i for i, b in enumerate(s.bones) if cid(b) == still)
        bs = [next(i for i, b in enumerate(s.bones) if cid(b) == x) for x in turned]
        # the hinge: the greatest turn of the one against the other in any pose
        T = [np.linalg.inv(M[a]) @ M[bs[0]] for M in s.M]
        turn = [np.degrees(np.arccos(np.clip((np.trace(t[:3, :3]) - 1) / 2, -1, 1))) for t in T]
        t = T[int(np.argmax(turn))]
        ax = np.array([t[2, 1] - t[1, 2], t[0, 2] - t[2, 0], t[1, 0] - t[0, 1]])
        ax /= np.linalg.norm(ax)
        c = np.linalg.lstsq(np.eye(3) - t[:3, :3], t[:3, 3], rcond=None)[0]
        front = np.asarray(side, float) - ax * (ax @ side)
        front /= np.linalg.norm(front)
        up = np.cross(ax, front)  # (the way it turns)
        p = v - c
        x = p @ ax
        far = np.hypot(p @ front, p @ up)
        ang = np.degrees(np.arctan2(p @ up, p @ front))
        w = X[:, bs].sum(1)
        # the two lines at each place along the hinge: where the share leaves 0 and where it reaches 1
        q = (ang > -75) & (ang < 108)
        at = np.linspace(*np.percentile(x, (2, 98)), 25)
        hi, lo = np.full((2, len(at)), np.nan)
        for i, y in enumerate(at):
            n = q & (np.abs(x - y) < 3)
            if (n & (w < 0.06)).sum() > 1:
                hi[i] = np.percentile(ang[n & (w < 0.06)], 35)
            if (n & (w > 0.93)).sum() > 1:
                lo[i] = np.percentile(ang[n & (w > 0.93)], 80)
        hi, lo = [np.interp(x, at, gaussian_filter1d(np.interp(at, at[np.isfinite(y)], y[np.isfinite(y)]), 1.5, mode="nearest")) for y in (hi, lo)]
        u = np.clip((hi - ang) / np.maximum(hi - lo, 1), 0, 1)
        u = 0.75 * u + 0.25 * ss(u)  # (gently at both ends)
        m = ss((ang + 75) / 20) * ss((118 - ang) / 12) * ss((far - 3) / 4)  # (what lies at the hinge itself or behind it stays as it was)
        new = w * (1 - m) + u * m
        # each bone's part of it: as it was, evened out over the neighbours
        d, i = cKDTree(v).query(v, k=min(40, len(v)))
        g = np.exp(-((d / 4) ** 2)) * np.maximum(w[i], 0.02)
        Y = X.copy()
        for b in bs:
            part = np.where(w > 1e-3, X[:, b] / np.maximum(w, 1e-3), 0)
            Y[:, b] = new * ((g * part[i]).sum(1) / g.sum(1) * m + part * (1 - m))
        Y[:, a] = np.maximum(0, X[:, a] + w - Y[:, bs].sum(1))
        return Y / Y.sum(1, keepdims=True)

    def keep(s, k, X, viol):
        s.X[k] = X
        v = s.L[k][0]
        s.posed[k] = {m: None for m in [None, *range(len(s.poses))]}
        s.rep[k] = viol

    def shape(s, k, m):
        """a finished ligament in pose m"""
        if s.posed[k][m] is None:
            v, f, _ = s.L[k] if k in s.L else s.G[k]
            w = v if m is None else pose(v, s.X[k], s.Q[m])
            s.posed[k][m] = Shape(w, f) if s.outer[k] is None else Skin(w, s.outer[k])
        return s.posed[k][m]

    def holders(s, k, pc):
        """for each piece of a ligament (the capsules of the toes, the straps of the ribs): the bones it is attached to, and those that lie by it > {bone: yes or no for each piece} twice.
        A piece goes by the bones it touches, not by those of the toe next to it; where the table names no bone or only one for it (the small strap at rib 11, the one between thumb and index finger), what it touches holds it too
        """
        sd, att = s.sd[k], s.att[k]
        m = pc.max() + 1
        low = {b: np.full(m, 9.0) for b in sd}
        [np.minimum.at(low[b], pc, sd[b]) for b in sd]
        hold = {b: np.zeros(m, bool) for b in sd}
        no = NOT.get(cid(k), ())
        pair = PAIR.get(cid(k), ())
        for c in range(m):
            own = [b for b in att if low[b][c] < 4]
            two = [[b for x in p for b in sd if cid(b) == x] for p in pair]
            two = [p for p in two if len(p) == 2 and max(low[b][c] for b in p) < 4]
            if two:
                own = min(two, key=lambda p: sum(max(low[b][c], 0) for b in p))
            elif own:
                own = [b for b in own if low[b][c] <= max(1.2 if m == 1 else 0.3, sorted(low[a][c] for a in own)[min(1, len(own) - 1)])]
            else:
                own = [b for b in sd if att and low[b][c] < 1 and cid(b) not in no]
            if m > 1 and len(own) == 1:
                own = own + sorted([b for b in sd if b not in att and low[b][c] < 1 and cid(b) not in no], key=lambda b: low[b][c])[:1]
            for b in own:
                hold[b][c] = True
        # (a bone of the table that would hold no piece: the piece nearest to it is its own, instead of the bone it touches at that same end if another piece has that one: the slip to the scaphoid under the strap to the trapezium)
        for b in [b for b in att if m > 1 and not hold[b].any() and low[b].min() < 1.2]:
            c = int(low[b].argmin())
            own = [a for a in sd if hold[a][c]]
            spot = lambda a: s.L[k][0][(pc == c) & (sd[a] < low[a][c] + 0.4)].mean(0)
            near = min(own, key=lambda a: np.linalg.norm(spot(a) - spot(b))) if own else None
            if near and low[b][c] - max(low[near][c], 0) > 0.5:
                continue
            if near and hold[near].sum() > 1:
                hold[near][c] = False
            hold[b][c] = True
        return hold, {b: hold[b] | ((low[b] <= 1.0) if b not in att or pair else False) for b in sd}

    def glued(s, k):
        """a ligament that lies on a capsule, or on another ligament, with half of its points or more is part of that wall: it goes exactly as what is under it (not what only rests on a disc, meniscus or labrum)"""
        if any(x in k for x in INNER):
            return False
        onto = [
            q
            for q in s.down[k]
            if q in s.L and not any(x in q for x in INNER) and cid(q) not in SOFT.get(cid(k), ()) and cid(q) not in SEAT.get(cid(k), ())
        ]
        return bool(onto) and float((np.min([s.rest[q].S.near(s.L[k][0])[0] for q in onto], 0) < 1.8).mean()) >= 0.5

    def one_ligament(s, k):
        o = s.o
        v, f, _ = s.L[k]
        n = len(v)
        nb = len(s.bones)
        sd = s.sd[k]
        att = s.att[k]
        down = s.down[k]
        if k in s.one:
            X = np.zeros((n, nb))
            X[:, s.bi[att[0]]] = 1
            s.keep(k, X, (0, 0))
            return
        fn, fa = fnormals(v, f)
        area = np.zeros(n)
        np.add.at(area, f.ravel(), np.repeat(fa / 3, 3))
        area = np.maximum(area, 1e-4)
        pc = pieces(n, f)
        many = pc.max() > 0
        Lp = stiff(v, f) + twins(v, f, fn, fa, pc)
        E = np.eye(nb)
        hold, by = [{b: x[pc] for b, x in y.items()} for y in s.holders(k, pc)]
        mn = np.maximum(np.min([np.where(hold[b], sd[b], 9.0) for b in sd], 0), 0.3) if sd else None
        no = [b for b in sd if cid(b) in NOT.get(cid(k), ())]
        seat = SEAT.get(cid(k), ())
        soft = SOFT.get(cid(k), ())
        below = {}
        for q in down:
            T = s.rest[q]
            d, I, C = T.S.near(v)
            g = T.f[I]
            below[q] = (d, T.sd(v), (s.X[q][g] * bary(T.v[g], C)[..., None]).sum(1))
        # (over a joint surface a capsule or strap is not attached, it slides: there only bare bone holds it. Discs, menisci and labra are led by what they lie on)
        bare = {b: np.ones(n) for b in sd}
        if not any(x in k for x in INNER):
            for b in sd:
                m_ = s.B[b].m
                if len(m_) > 1:
                    bare[b] = 1 - ss((np.maximum(m_[0].sd(v), 0) - np.maximum(np.min([x.sd(v) for x in m_[1:]], 0), 0)) / 0.4)

        def holds(slide):
            """what holds it: {bone or deeper ligament: [each point's strength 1/mm2, shares there]}, and where nothing holds it yet"""
            H = {}
            lies = {}
            on_ = bare if slide else {b: np.ones(n) for b in sd}

            def add(key, w, Y):
                a = H.setdefault(key, [np.zeros(n), Y])
                a[0] = a[0] + w
                a[1] = Y if a[1] is None else a[1]

            for b in sd:
                if b in no:
                    continue
                if cid(b) in LOOSE.get(cid(k), ()):
                    add(b, np.zeros(n), E[s.bi[b]][None])
                    continue
                h = hold[b]
                x = np.where(h, np.maximum(sd[b], 0), 9.0)
                add(b, np.where(by[b] & ~h, ss((2 - np.maximum(sd[b], 0)) / 1.5) / o["lie"] ** 2, 0) * on_[b], E[s.bi[b]][None])
                if not h.any():
                    continue
                if cid(b) in FIRM.get(cid(k), ()):
                    rest = np.min([sd[q] for q in sd if q != b], 0)
                    much, far = FIRM[cid(k)][cid(b)]
                    add(b, much * ss((far - sd[b]) / 0.4) * ss((rest - sd[b]) / 1.0), None)
                add(
                    b,
                    (
                        np.where(h, ss((0.25 - sd[b]) / 0.35), 0) * o["root"]
                        + ss((1.2 - x) / 0.9) * ss((3 * mn - x) / (2 * mn)) / o["hold"] ** 2 * (sd[b].min() > -0.3)
                        + ss((3 - x) / 2) / o["lie"] ** 2
                    )
                    * on_[b],
                    None,
                )
                # (an end that only just reaches its bone has no point in it: then what lies nearest to the bone is the hold, where no other bone is nearer)
                for c in np.unique(pc[h]):
                    z = pc == c
                    firm = area[z & (sd[b] < 0.1) & (on_[b] > 0.5)].sum()
                    if firm < 6.0:
                        add(
                            b,
                            np.where(z & (sd[b] <= mn + 0.3), ss((np.maximum(sd[b][z].min(), 0) + 1.0 - sd[b]) / 0.6) * o["root"], 0),
                            None,
                        )
            for q, (d, h, Y) in below.items():
                firmly = cid(q) in soft or cid(q) in seat
                lies[q] = 0.0 if firmly else ss((1.8 - d) / 1.2)
                add(
                    q,
                    (ss((1.8 - d) / 1.2) * 10.0 if firmly else lies[q] / o["on"] ** 2)
                    + (ss((0.25 - h) / 0.35) * o["root"] if cid(q) in (s.table.get(cid(k)) or ()) else 0),
                    Y,
                )
            return (
                H,
                lies,
                1 - ss((0.35 - np.min([np.where(hold[b] & (on_[b] > 0.5), sd[b], 9.0) for b in sd], 0)) / 0.25) if sd else np.ones(n),
            )

        S0, A = samples(v, f, o["step"])
        p0 = S0 @ v
        at0 = S0.indices[S0.indptr[:-1]]
        R = {}
        if not any(h[0].max() > 0 for h in holds(1)[0].values()):
            b = min(sd, key=lambda b: sd[b].min()) if sd else s.bones[0]
            X = np.zeros((n, nb))
            X[:, s.bi[b]] = 1
            s.keep(k, X, (0, 0))
            return
        for q in down:
            R[q] = s.shape(q, None).sd(p0)
            R[q] = np.where(R[q] > (1.8 if many else 5.5), 0, R[q])
        for b in sd:
            R[b] = np.where(by[b][at0], s.B[b].sd(p0), 0.0) if many else s.B[b].sd(p0)
        act = [
            m
            for m in range(len(s.poses))
            if not s.still(
                m, list(sd) + [b for q in down for b in (s.sd[q] if q in s.sd else [x for x in s.bones if s.X[q][:, s.bi[x]].max() > 0.01])]
            )
        ]
        mu = o["push"]

        def calm(G):
            K = sum(h[0] for h in G.values()) * area
            Z = sl.splu((Lp + sp.diags(K + 1e-7 * area)).tocsc()).solve(np.asarray(sum((h[0] * area)[:, None] * h[1] for h in G.values())))
            Z = np.clip(Z, 0, None)
            return Z / np.maximum(Z.sum(1), 1e-9)[:, None]

        def through(Z):
            """what comes through it with the shares Z: over all poses (mm3), the area in the worst pose (mm2), and by what and how deep at each sample"""
            tot = 0.0
            worst = 0.0
            W = {}
            for m in act:
                p = S0 @ pose(v, Z, s.Q[m])
                for h, r0 in R.items():
                    if h in s.B:
                        Mi = s.Minv[m][s.bi[h]]
                        x = s.B[h].sd(p @ Mi[:3, :3].T + Mi[:3, 3])
                    else:
                        x = s.shape(h, m).sd(p)
                    d = np.clip(np.minimum(r0, o["clear"]) - x, 0, None) * (r0 > 0.02)
                    d = np.where(d > o["tol"] + 0.02, d, 0)
                    e = d > 0
                    if e.any():
                        tot += (A * np.minimum(d, 2)).sum()
                        worst = max(worst, A[(x < -0.1) & (r0 > 0.02)].sum())
                        W[h] = np.maximum(W.get(h, 0), d)
            return tot, worst, W

        def solve(slide, on, rounds=None, tries=None):
            """the shares with everything held; what lies on a deeper ligament goes with it the more firmly the smaller "on" is. tries: how often what comes through is held to more; rounds: of the corrections point by point (0, 0: calm, held at its ends alone)"""
            H, lies, free = holds(slide)
            H_ = {h: [x[0] + (lies[h] * (1 / on**2 - 1 / o["on"] ** 2) if h in lies else 0), x[1]] for h, x in H.items()}
            X = calm(H_)
            now = through(X)
            K = sum(h[0] for h in H_.values()) * area
            Y = sum((h[0] * area)[:, None] * h[1] for h in H_.values())
            N0 = (Lp + sp.diags(K + 1e-7 * area)).tocsc()
            best = None
            trace = []
            # the bones that may lead a point: those that do already and those near by
            cand = (X > 0.002) | np.stack(
                [(sd[b] < 5.5) & (by[b] if many else True) if b in sd and b not in no else np.zeros(n, bool) for b in s.bones], 1
            )
            for _ in range(3):
                cand = cand | (np.asarray((abs(Lp) > 0) @ cand.astype(float)) > 0)
            I, J = np.nonzero(cand)
            N = len(I)
            at = np.full((n, nb), -1)
            at[I, J] = np.arange(N)
            L_ = N0.tocoo()
            parts = [(at[L_.row, b], at[L_.col, b], L_.data) for b in np.unique(J)]
            r = np.concatenate([x[0] for x in parts])
            c = np.concatenate([x[1] for x in parts])
            d = np.concatenate([x[2] for x in parts])
            q = (r >= 0) & (c >= 0)
            Reg = sp.coo_matrix((d[q], (r[q], c[q])), (N, N)).tocsc()
            y = np.asarray(Y)[I, J]
            U = sp.coo_matrix((np.ones(N), (I, np.arange(N))), (n, N)).tocsr()
            One = (U.T @ sp.diags(np.full(n, 50.0) + 10 * K) @ U).tocsc()
            eps = 0.02
            Sc = S0.tocsr()
            used = [int(b) for b in np.unique(J)]
            # first by holding on: where something comes through, the place is held to it more and more
            spread = sl.splu((sp.diags(area) + 4.0 * Lp).tocsc())
            cover = np.maximum(np.asarray(S0.T @ A).ravel(), 1e-9)
            G_ = {h: [x[0].copy(), x[1]] for h, x in H_.items()}
            Z = X
            tries = o["first"] if tries is None else tries
            for it in range(tries + 1):
                tot, worst, W = now if it == 0 else through(Z)
                trace.append(round(tot))
                if best is None or tot < best[0]:
                    best = (tot, worst, Z, -it)
                if it == 0:
                    first = (tot, worst)
                if tot < 0.5 or it == tries or tot > 1.5 * best[0] or it + best[3] >= 3:
                    break
                for h, d in W.items():
                    if h not in G_:
                        continue
                    dv = np.asarray(S0.T @ (A * np.minimum(d, 1.5))).ravel() / cover
                    w = np.clip(
                        spread.solve((dv * 2 * (0.05 + G_[h][0]) + np.asarray(S0.T @ (A * (d > 0))).ravel() / cover * 0.02) * area), 0, None
                    )
                    G_[h][0] = np.minimum(G_[h][0] + w * free, np.maximum(G_[h][0], 20.0))
                Z = calm(G_)
            X = np.where(cand, best[2], 0)
            X /= np.maximum(X.sum(1), 1e-9)[:, None]
            trace.append("|")
            run = []
            held = best  # (what holding alone reached: every point still goes evenly with its neighbours)
            # then the least change of the shares that clears what is left, in all poses at once
            rounds = o["rounds"] if rounds is None else rounds
            for it in range(rounds + 1 if best[0] > 0.5 and rounds else 0):
                tot = 0.0
                worst = 0.0
                rows, cols, vals, res = [], [], [], []
                o_ = 0
                for m in act:
                    pv = pose(v, X, s.Q[m])
                    p = S0 @ pv
                    G = None
                    bad_ = np.zeros(len(p), bool)
                    for h, r0 in R.items():
                        if h in s.B:
                            Mi = s.Minv[m][s.bi[h]]
                            x, g = s.B[h].way(p @ Mi[:3, :3].T + Mi[:3, 3])
                            g = g @ Mi[:3, :3]
                        else:
                            x, g = s.shape(h, m).way(p)
                        d = np.clip(np.minimum(r0, o["clear"]) - x, 0, None) * (r0 > 0.02)
                        bad = d > 0.02
                        bad_ |= d > o["tol"] + 0.02
                        if not bad.any():
                            continue
                        e = d > o["tol"] + 0.02
                        tot += (A[e] * np.minimum(d[e], 2)).sum()
                        w_ = A[(x < -0.1) & (r0 > 0.02)].sum()
                        worst = max(worst, w_)
                        if it == rounds:
                            continue
                        if G is None:
                            G = {b: (pose(v[z], X[z] + eps * np.eye(nb)[b], s.Q[m]) - pv[z]) / eps for b in used for z in [cand[:, b]]}
                        k_ = np.nonzero(bad)[0]
                        t = Sc[k_]
                        t = t.tocoo()
                        wt = np.sqrt(mu * A[k_])
                        cut = np.minimum(1.0, o["cut"] / np.maximum(d[k_], 1e-9))
                        res.append(wt * d[k_] * cut)
                        for b in used:
                            z = np.nonzero(cand[t.col, b])[0]
                            if len(z):
                                loc = np.full(n, -1)
                                loc[cand[:, b]] = np.arange(cand[:, b].sum())
                                rows.append(o_ + t.row[z])
                                cols.append(at[t.col[z], b])
                                vals.append(wt[t.row[z]] * t.data[z] * (g[k_[t.row[z]]] * G[b][loc[t.col[z]]]).sum(1))
                        o_ += len(k_)
                trace.append(round(tot))
                if best is None or tot < best[0]:
                    best = (tot, worst, X, it)
                if tot < 0.5 or it == rounds or not o_ or (it >= 3 and min(run[-2:] + [tot]) > 0.96 * min(run[:-2])):
                    break
                run.append(tot)
                Jm = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (o_, N)).tocsr()
                x0 = X[I, J]
                Hs = (Reg + One + Jm.T @ Jm + sp.diags(np.full(N, o["damp"]) * area[I])).tocsc()
                gr = Jm.T @ np.concatenate(res) + y - Reg @ x0 - One @ x0 + One @ np.ones(N) * 0
                gr += U.T @ ((50.0 + 10 * K) * 1.0)
                dx = sl.splu(Hs).solve(gr)
                X = np.zeros((n, nb))
                X[I, J] = np.clip(x0 + dx, 0, None)
                X /= np.maximum(X.sum(1), 1e-9)[:, None]
            # the corrections of single points make a band uneven (the coracohumeral ligament came out in zigzags for a ninth less coming through): they are kept only where they pay,
            # where they take away a third or more of what holding alone leaves (a capsule over the head of its bone)
            if best[0] > held[0] * 2 / 3:
                best = held
            return best, first, trace, (slide, on)

        # calm to begin with: held at the ends, even in between; where that leaves something, once more with the ligaments lying firmly on each other, and with a hold on the joint surfaces too
        if s.glued(k) and k not in s.own:
            # one with the wall it lies on: where that folds, it folds along, and no correction of its own tears it off. Only where the wall itself takes it into a bone (a band at the rim of a
            # capsule that another joint moves) and holding it by its own ends, with no point moved on its own, lets less than half of that through, it goes by its own ends
            r = [solve(1, 0.03)]
            pick = r[0]
            if pick[0][0] > 20.0:
                r += [solve(1, o["on"], 0)] + (
                    [solve(1, 0.7, 0)] if any(cid(q) not in soft and cid(q) not in seat and (below[q][0] < 1.8).any() for q in down) else []
                )
                own = min(r[1:], key=lambda x: x[0][0])
                pick = own if own[0][0] < 0.5 * pick[0][0] else pick
        elif k in s.way:
            r = [solve(*s.way[k])]
            pick = r[0]  # (the way that served best on another level)
        else:
            r = [solve(1, o["on"])]
            if r[0][0][0] > 1.0 and any(cid(q) not in soft and cid(q) not in seat and (below[q][0] < 1.8).any() for q in down):
                r.append(solve(1, 0.7))
            if min(x[0][0] for x in r) > 1.0 and any((bare[b] < 0.5).any() and hold[b].any() for b in sd):
                r.append(solve(0, min(r, key=lambda x: x[0][0])[3][1]))
            pick = min(r, key=lambda x: x[0][0])
        best, first, trace, how = pick
        s.how[k] = how
        if cid(k) in FOLD:
            X = s.fold(k, best[2])
            trace += ["fold", round(best[0])]
            best = (*through(X)[:2], X, best[3])
        s.keep(k, best[2], best[:2])
        if s.say:
            print(
                f'{k[4:]:32s} n {n:5d} poses {len(act):3d}  on {",".join(q[4:-2] for q in down)[:50]:50s} mm3 {first[0]:7.1f} > {best[0]:6.1f}  worst pose mm2 {first[1]:6.1f} > {best[1]:6.1f}  round {best[3]} slide,on {how} of {[round(x[0][0]) for x in r]}',
                trace if s.say > 1 else "",
                flush=True,
            )

    def still(s, m, bs):
        M = [s.Minv[m][s.bi[b]] for b in dict.fromkeys(bs)]
        return all(np.abs(x - M[0]).max() < 1e-6 for x in M)
