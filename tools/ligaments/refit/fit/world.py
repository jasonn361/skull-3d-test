"""The parts of a region, laid out once at full accuracy and then again at each of the app's three detail levels.
fit    World.band / skin / solid build the accurate shapes and note how each was laid (over which bones, cartilage, parts, how high)
levels World.level makes the lighter shapes: every outer face is reduced on its own and laid again on that level's bones, cartilage
       and lighter deeper parts, so the order holds inside every level; flat ligaments then get their thickness back."""

import time
import pickle
from skin import *
import bpy, os
from mend import mend
from unfold import unfold, folded
from rough import Ref
from polish import polish
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
import trimesh
from paths import ROOM


# ---------------------------------------------------------------- reducing a face or a closed shape
def reduce(v, f, target):
    """Blender's collapse decimation; keeps open borders"""
    if target >= len(f):
        return v, f
    me = bpy.data.meshes.new("d")
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new("d", me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("d", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.use_collapse_triangulate = True
    r = target / len(f)
    best = None
    for _ in range(5):
        mod.ratio = max(min(r, 1.0), 0.0005)
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = ob.evaluated_get(dg)
        em = ev.to_mesh()
        em.calc_loop_triangles()
        V = np.empty(len(em.vertices) * 3)
        em.vertices.foreach_get("co", V)
        F = np.empty(len(em.loop_triangles) * 3, np.int32)
        em.loop_triangles.foreach_get("vertices", F)
        ev.to_mesh_clear()
        V, F = weld(V.reshape(-1, 3), F.reshape(-1, 3).astype(np.int64), 1e-4)
        n = len(F)
        if best is None or abs(n - target) < abs(len(best[1]) - target):
            best = (V, F)
        if abs(n - target) <= max(2, 0.02 * target):
            break
        r *= target / max(n, 1)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return compact(*best)


# ---------------------------------------------------------------- laying a coarse face by samples on its triangles
def lattice(n):
    B = [(i / n, j / n, (n - i - j) / n) for i in range(n + 1) for j in range(n + 1 - i)]
    return np.array(B)


def samples(v, f, step):
    """points on every triangle, about step mm apart: (face index, weights)"""
    L = np.max([np.linalg.norm(v[f[:, i]] - v[f[:, (i + 1) % 3]], axis=1) for i in range(3)], 0)
    n = np.clip(np.ceil(L / step).astype(int), 1, 14)
    I, B = [], []
    for k in np.unique(n):
        q = np.nonzero(n == k)[0]
        b = lattice(k)
        I.append(np.repeat(q, len(b)))
        B.append(np.tile(b, (len(q), 1)))
    return np.concatenate(I), np.vstack(B)


class Above:
    """the other way round: points of what lies underneath, each looking outward for the face that has to cover it"""

    def __init__(s, v, f, V, F, step, m, vn=None, reach=3.0):
        vn = vnormals(v, f) if vn is None else vn
        lo, hi = V.min(0) - 1, V.max(0) + 1
        q = ((v[f].max(1) > lo) & (v[f].min(1) < hi)).all(1)
        f = f[q]
        s.p = np.zeros((0, 3))
        s.m = m
        if not len(f):
            return
        I, B = samples(v, f, step)
        T = f[I]
        p = (v[T] * B[..., None]).sum(1)
        n = (vn[T] * B[..., None]).sum(1)
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        _, i = np.unique(np.round(p / 0.05).astype(np.int64), axis=0, return_index=True)
        p, n = p[i], n[i]
        t = igl.AABB()
        G = F.astype(np.int64)
        t.init(V, G)
        k = np.sqrt(np.asarray(t.squared_distance(V, G, np.ascontiguousarray(p))[0]).ravel()) < reach
        s.p, s.n = p[k], n[k]

    def __call__(s, V, F, keep, back=2.5):
        """hits: faces of (V,F), weights, how far the face's plane is above the point, the face's direction. keep: faces that count (not those inside bone)"""
        if not len(s.p) or not keep.any():
            return None
        K = np.nonzero(keep)[0]
        G = F[K]
        fn = fnormals(V, G)[0]
        sc = rtcs.EmbreeScene()
        TriangleMesh(sc, V[G].astype(np.float32))
        r = sc.run((s.p - s.n * back).astype(np.float32), s.n.astype(np.float32), output=1)
        k = np.nonzero((r["primID"] >= 0) & (r["tfar"] < back + s.m + 0.5))[0]
        if not len(k):
            return None
        i = r["primID"][k].astype(int)
        c = (fn[i] * s.n[k]).sum(1)
        q = c > 0.35
        k, i, c = k[q], i[q], c[q]
        if not len(k):
            return None
        u, w = r["u"][k].astype(float), r["v"][k].astype(float)
        return K[i], np.stack([1 - u - w, u, w], 1), (r["tfar"][k].astype(float) - back) * c, fn[i], k

    def only_covered(s, V, F, keep, tol):
        """drops points that the accurate face does not cover either (a bone that stands out beside a ligament or through a capsule)"""
        r = s(V, F, keep)
        k = np.zeros(len(s.p), bool)
        if r is not None:
            k[r[4][r[2] > -tol]] = True
        s.p = s.p[k]
        if len(k):
            s.n = s.n[k]
        return s


def relay(v, f, ref, solids, under, m, gap, step=1.3, n=50, cap=2.5, rev=True, tol=0.15, ease=0.6, up_=0.0, side=0.35):
    """side: how far the free outline may move sideways (mm), so that corners stay where they are. ease: neighbours move together at first, so that a coarse band is shifted rather than crumpled. v,f: reduced face. ref: the accurate skin (points, faces, root, geo). solids: [(Solid, lower, upper)] with lower/upper given on the accurate skin"""
    I, B = samples(v, f, step)
    T = f[I]
    P0 = (v[T] * B[..., None]).sum(1)
    tr = igl.AABB()
    rv, rf = ref["v"], ref["f"].astype(np.int64)
    tr.init(rv, rf)

    def carry(P):
        _, J, C = tr.squared_distance(rv, rf, np.ascontiguousarray(P))
        q = rf[np.asarray(J).ravel()]
        b = np.clip(
            np.nan_to_num(igl.barycentric_coordinates(np.ascontiguousarray(C), rv[q[:, 0]], rv[q[:, 1]], rv[q[:, 2]]), nan=1 / 3), 0, 1
        )
        return lambda a: (np.asarray(a, float)[q] * b).sum(1)

    up = carry(P0)
    root = up(ref["root"].astype(float)) > 0.5
    ramp = 0.1 + 0.7 * up(ref["geo"])
    free = ~root
    uv = carry(v)
    vroot, vgeo = uv(ref["root"].astype(float)), uv(ref["geo"])
    fr = vroot[T] < 0.5
    Bf = np.where(fr, B, 0.0)
    free &= Bf.sum(1) > 0.6  # (faces that dive into the bone: only their free corners move)
    Bw = np.where(free[:, None], Bf, np.where(~fr, B, 0.0))
    root &= Bw.sum(1) > 0.5
    lim = [(Near(S, far=2.5 + cap, every=8), up(np.minimum(lo, 99.0)), up(np.minimum(hi, 99.0))) for S, lo, hi in solids]
    un = [NearSheet(S, every=8) for S in under]
    V = v.copy()
    K = len(v)
    miss = 0.0
    own = NearSheet(Sheet(rv, rf[(~np.asarray(ref["root"], bool))[rf].any(1)], vnormals(rv, rf)), every=8) if up_ else None
    keep = (vroot[f] < 0.5).all(1)
    Rv = []
    bo = np.zeros(K, bool)
    bo[border(v, f).ravel()] = True
    bo &= vroot < 0.5
    rn = vnormals(rv, rf)
    bn = np.stack([uv(rn[:, i]) for i in range(3)], 1)
    bn /= np.maximum(np.linalg.norm(bn, axis=1), 1e-9)[:, None]  # (bo: the free outline)
    if rev:
        kr = (~np.asarray(ref["root"], bool))[rf].all(1)
        for S, lo, hi in solids:
            Rv.append((Above(S.v, S.f, v, f, step, 1.0).only_covered(rv, rf, kr, tol), uv(np.minimum(lo, 99.0)), 1.0))
        for S in under:
            Rv.append(
                (Above(S.v, S.f, v, f, step, gap, S.vn).only_covered(rv, rf, kr, 1.2), np.full(K, gap), 1.0)
            )  # (a lighter deeper sheet can stand up to about a millimetre over its accurate self)
    e_ = np.unique(np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    Wn = sp.coo_matrix((np.ones(2 * len(e_)), (np.r_[e_[:, 0], e_[:, 1]], np.r_[e_[:, 1], e_[:, 0]])), (K, K)).tocsr()
    Wn = sp.diags(1 / np.maximum(np.asarray(Wn.sum(1)).ravel(), 1)) @ Wn
    for it in range(n):
        P = (V[T] * B[..., None]).sum(1)
        D = np.zeros_like(P)
        for k, (S, lo, hi) in enumerate(lim):
            d, Q, Cc = S(P + D)
            x = (P + D - Cc) * np.where(d < 0, -1.0, 1.0)[:, None]
            l = np.linalg.norm(x, axis=1)
            dr = np.where((l > 0.05)[:, None], x / np.maximum(l, 1e-9)[:, None], S.S.fn[Q])
            g = np.minimum(lo, ramp)
            a = free & (d < g)
            D[a] += (dr * (g - d)[:, None])[a]
            a = free & (d > hi) & (d < hi + 3)
            D[a] -= (dr * (d - hi)[:, None])[a]
            if k == 0:
                ub = -np.minimum(0.35, ramp)
                a = root & (d > ub) & (d < 2.5)
                D[a] -= (dr * (d - ub)[:, None])[a]
        for S in un:
            h, lat, N = S(P + D)
            g = np.minimum(gap, ramp)
            a = free & (h < g) & (h > -3.0) & (lat < 0.2)
            D[a] += (N * (g - h)[:, None])[a]
        if own is not None and it < n - 8:
            h, lat, N = own(P + D)
            a = free & (h > up_) & (h < 4) & (lat < 0.3) & (np.linalg.norm(D, axis=1) < 0.02)
            D[a] -= (N * 0.6 * (h - up_)[:, None])[a]  # it does not ride higher over its accurate self than it has to
        l = np.linalg.norm(D, axis=1)
        miss = l[free].max() if free.any() else 0.0
        a = l > 0.004
        TT, BB, DD = [T[a]], [Bw[a]], [D[a]]
        for R, lo, _ in Rv:
            r = R(V, f, keep)
            if r is None:
                continue
            i, b, h, N, _k = r
            t = f[i]
            g = np.minimum((lo[t] * b).sum(1), 0.1 + 0.7 * (vgeo[t] * b).sum(1))
            ok = ((vroot[t] * b).sum(1) < 0.5) & (h < g - 0.004) & (h > -2.4)
            if ok.any():
                TT.append(t[ok])
                BB.append(b[ok])
                DD.append(N[ok] * (g - h)[ok][:, None])
                miss = max(miss, (g - h)[ok].max())
        t, b, d = np.vstack(TT), np.vstack(BB), np.vstack(DD)
        if not len(t):
            break
        l = np.linalg.norm(d, axis=1)
        w2 = (b**2).sum(1)
        num = np.zeros((K, 3))
        den = np.zeros(K)
        for j in range(3):
            w = b[:, j] * l
            np.add.at(num, t[:, j], (w * b[:, j] / w2)[:, None] * d)
            np.add.at(den, t[:, j], w)
        s = num / np.maximum(den, 1e-9)[:, None]
        V += s * 1.1
        u = V - v
        q = ease * max(0.0, 1 - it / (0.7 * n))
        u = (1 - q) * u + q * (Wn @ u)
        h = (u * bn).sum(1)[:, None] * bn
        t_ = u - h
        u = np.where(bo[:, None], h + t_ * np.minimum(1.0, side / np.maximum(np.linalg.norm(t_, axis=1), 1e-9))[:, None], u)
        V = v + u
        r = np.linalg.norm(u, axis=1)
        V = v + u * np.minimum(1.0, cap / np.maximum(r, 1e-9))[:, None]
    return V, miss, showing(V, f, ref, solids, under, gap, tol) if rev else 0


def showing(V, f, ref, solids, under, gap, tol):
    """how many points of the deeper things stand out of the finished face (looked for on a fine grid)"""
    rv, rf = ref["v"], ref["f"].astype(np.int64)
    t = cKDTree(rv).query(V)[1]
    root, geo_ = np.asarray(ref["root"], bool), np.asarray(ref["geo"], float)
    vroot = root[t].astype(float)
    vgeo = geo_[t]
    kr = (~root)[rf].all(1)
    keep = (vroot[f] < 0.5).all(1)
    K = len(V)
    out = 0
    for S, lo, tl in [(S, np.minimum(np.asarray(lo, float), 99.0)[t], tol) for S, lo, _hi in solids] + [
        (S, np.full(K, gap), 1.2) for S in under
    ]:
        r = Above(S.v, S.f, V, f, 0.6, 1.0, getattr(S, "vn", None), reach=1.8).only_covered(rv, rf, kr, tl)(V, f, keep)
        if r is not None:
            i, b, h, N, _k = r
            t_ = f[i]
            out += int((((lo[t_] * b).sum(1) > 0.05) & ((vgeo[t_] * b).sum(1) > 0.6) & (h < -0.02) & (h > -1.5)).sum())
    return out


def thicken(v, f, t, bevel=0.0):
    """bevel: the rim slopes (outer face's edge drawn in by that share of the thickness), so that a band has one soft edge instead of a cut one"""
    N = vnormals(v, f)
    b = border(v, f)
    n = len(v)
    F = [f, f[:, ::-1] + n]
    w = v
    if bevel and len(b):
        fn = fnormals(v, f)[0]
        own = {}
        for i, q in enumerate(f):
            for a, c, o in ((q[0], q[1], q[2]), (q[1], q[2], q[0]), (q[2], q[0], q[1])):
                own[(a, c)] = (i, o)
        D = np.zeros((n, 3))
        lim = np.full(n, 1e9)
        for a, c in b:
            i, o = own[(a, c)]
            e = v[c] - v[a]
            l = np.linalg.norm(e)
            d = np.cross(fn[i], e / max(l, 1e-9))
            D[a] += d
            D[c] += d
            h = (v[o] - v[a]) @ d
            lim[a] = min(lim[a], h)
            lim[c] = min(lim[c], h)
        q = np.unique(b)
        l = np.linalg.norm(D[q], axis=1)
        u = D[q] / np.maximum(l, 1e-9)[:, None]
        m = 1 / np.clip(l / 2, 0.6, 1.0)  # (at a corner the edge moves further along its bisector)
        M = np.zeros((n, 3))
        M[q] = u * (t * bevel * m)[:, None]
        s = np.ones(n)
        fn, A = fnormals(v, f)
        isr = np.zeros(n, bool)
        isr[q] = True
        T = np.nonzero(isr[f].any(1))[0]
        Tf = f[T]
        A0 = A[T]
        n0 = fn[T]
        h0 = 2 * A0 / np.maximum(np.linalg.norm(v[Tf] - v[np.roll(Tf, -1, 1)], axis=2).max(1), 1e-9)
        for it in range(60):  # as far in as the triangles allow: none may turn over or shrink to a sliver
            w = v + M * s[:, None]
            c = np.cross(w[Tf[:, 1]] - w[Tf[:, 0]], w[Tf[:, 2]] - w[Tf[:, 0]]) / 2
            a_ = (c * n0).sum(1)
            h = 2 * a_ / np.maximum(np.linalg.norm(w[Tf] - w[np.roll(Tf, -1, 1)], axis=2).max(1), 1e-9)
            bad = (a_ < 0.06 * A0) | (h < np.minimum(0.12, 0.25 * h0)) | (a_ < 0.8 * np.linalg.norm(c, axis=1))
            if not bad.any():
                break
            x = np.unique(Tf[bad])
            s[x] *= 0.85
        else:
            print("  bevel: still", int(bad.sum()), "tight triangles")
        w = v + M * s[:, None]
    if len(b):
        F += [np.stack([b[:, 1], b[:, 0], b[:, 0] + n], 1), np.stack([b[:, 1], b[:, 0] + n, b[:, 1] + n], 1)]
    return np.vstack([w, v - N * t]), np.vstack(F)


def cut(v, f, p, n):
    """keeps the side of a plane that its normal n looks to; triangles are divided along the plane"""
    n = np.asarray(n, float)
    V, F, _ = trimesh.intersections.slice_faces_plane(np.asarray(v, float), np.asarray(f), n / np.linalg.norm(n), np.asarray(p, float))
    return compact(*weld(V, F.astype(np.int64)))


TOL = dict(full=0.15, medium=0.45, low=1.0)  # how far that level's bones stand off the accurate ones
RISE = dict(full=0.12, medium=0.25, low=0.5)
THICK = dict(
    full=0.7, medium=0.85, low=1.0
)  # a ligament's thickness at a level (share): at full detail its lower edge ends just under the surface it lies on, so its edge is one line
from scipy import ndimage as ndi


class World:
    def __init__(s, region, members=None, room=None, cache=f"{WORK}/w"):
        """region: whose ligaments; members: the regions whose bones they touch; room: file prefix of the wanted cartilage"""
        s.region = region
        s.members = members or [region]
        s.roomf = room
        s.lv = "fit"
        # ('fit': the accurate shapes on the full bones; then the app's levels full, medium, low)
        s.geo = {}
        s.S = {}
        s.parts = {}
        s.order = []
        s.src = raw(region)
        s.t = time.time()

    def mesh(s, k, lv=None):
        lv = lv or s.lv
        lv = "full" if lv == "fit" else lv
        if lv not in s.geo:
            G = {}
            for r in s.members:
                for a, x in geo.region(r, lv).items():
                    G.setdefault(a, x)
            if s.roomf:
                for rf in s.roomf:
                    for a, x in geo.glb(f"{ROOM}/{rf}_cartilage_wanted_{lv}.glb").items():
                        G[a] = x
            s.geo[lv] = G
        q = (lv, "mesh", k)
        if k.startswith("part."):
            r = s.now(k[5:])
            return np.asarray(r["V"], float), np.asarray(r["F"], np.int64)  # (a finished part that others lie on like on bone)
        if q not in s.S:
            v, f = geo.weld(*s.geo[lv][k])
            s.S[q] = (
                (v, f) if k.startswith(("cart.", "lig.")) else mend(v, f) or (v, f)
            )  # (a few bones are pinched somewhere: closed there, by less than half a millimetre)
        return s.S[q]

    def mesh_ids(s, region):
        return list(geo.region(region, "full"))

    def solid(s, key):
        """key: 'bone:a+b', 'room:a+b|cart.x+cart.y' (bone and cartilage as one skin), 'part:id'"""
        kind, rest = key.split(":", 1)
        q = ("full" if s.lv == "fit" and kind != "part" else s.lv, key)
        if q in s.S:
            return s.S[q]
        if kind == "part":
            r = s.now(rest)
            x = Solid([simp(r["V"], r["F"], 6000)])
        else:
            ks = [a for g in rest.split("|") for a in g.split("+") if a]
            x = Solid([union(*[s.mesh(a) for a in ks])])
        s.S[q] = x
        return x

    def now(s, pid):
        return s.parts[pid] if s.lv == "fit" else s.low[s.lv][pid]

    def tops(s, pid):
        q = (s.lv, "tops", pid)
        if q not in s.S:
            r = s.now(pid)
            if "skins" not in r:
                s.S[q] = [Sheet(r["V"], r["F"])]
            else:
                s.S[q] = [
                    Sheet(k["v"], k["f"][(~k["root"])[k["f"]].any(1)], vnormals(k["v"], k["f"])) for k in r["skins"] if (~k["root"]).any()
                ]
        return s.S[q]

    def put(s, pid, rec):
        s.parts[pid] = rec
        s.order = [k for k in s.order if k != pid] + [pid]
        for q in [q for q in s.S if q[-1] in (pid, "part:" + pid) or "part." + pid in str(q[-1])]:
            del s.S[q]
        return rec

    def say(s, *a):
        print(*a, f"{time.time()-s.t:.1f}s", flush=True)

    # ------------------------------------------------ building
    def band(
        s,
        pid,
        base,
        on=(),
        under=(),
        src=None,
        up=None,
        L=1.0,
        m=0.5,
        lay=0.9,
        gap=0.35,
        thick=0.7,
        rho=2.0,
        n=40,
        order=None,
        hold=None,
        edit=None,
        short=2.6,
        selforder=True,
        faces=None,
        soft=1.0,
        relax=0,
        fill=0,
        sink=None,
        fix=None,
    ):
        """sink: points of an end that stays inside the bone instead of being cut off at it. a ligament of flat bodies laid on base (bones) and on the parts under it; on: [(key, lower, upper)]; faces: the outer faces themselves, deep ones first (a part whose sheets are joined along a line)"""
        v, f = src or s.src(pid)
        bones = s.solid(base)
        so = [(s.solid(k), lo, hi) for k, lo, hi in [(x + (None,))[:3] for x in on]]
        un = [t for k in under for t in s.tops(k)]
        B = faces(v, f) if faces else bodies_of(v, f)
        if order is not None:
            B = [B[i] for i in order(B)]
        sk = []
        for i, q in enumerate(B):
            if edit:
                q = edit(i, *q)
            if q is None:
                continue
            o = (q, 1.0) if faces else outer_face(*q, bones, up)
            th = thick
            if o is None:
                face = q
                th = None
            else:
                face = o[0]
            x = Skin(
                *face,
                bones,
                L=L,
                rho=rho,
                lay=lay,
                m=m,
                thick=th,
                hold=hold,
                short=short,
                cutend=th is not None and sink is None,
                soft=soft if th is not None else 0.0,
                sink=sink,
            )
            if not len(x.f):
                continue
            x.lay(so, un, gap=gap, n=n, relax=relax, fill=fill, fix=fix)
            t = x.top()
            if t is not None and selforder:
                un.append(t)
            sk.append(x)
        return s._keep(pid, sk, base, on, under, m, gap)

    def _keep(s, pid, sk, base, on, under, m, gap, kind="band"):
        val = lambda x, p: x(p) if callable(x) else np.full(len(p), 1e3 if x is None else float(x))
        rec = dict(
            kind=kind,
            skins=[
                dict(
                    v=x.v,
                    f=x.f,
                    root=x.root,
                    geo=x.geo,
                    thick=x.thick,
                    con=[(base, np.full(x.n, m), np.full(x.n, 1e3))]
                    + [(k, val(lo, x.v0), val(hi, x.v0)) for k, lo, hi in [(y + (None,))[:3] for y in on]],
                )
                for x in sk
            ],
            under=list(under),
            gap=gap,
            m=m,
        )
        V, F, o = [], [], 0
        for x in sk:
            v, f = x.solid()
            V.append(v)
            F.append(f + o)
            o += len(v)
        rec["V"], rec["F"] = np.vstack(V), np.vstack(F)
        mv = np.concatenate([x.moved[~x.root] for x in sk] + [np.zeros(1)])
        r = np.mean(np.concatenate([x.root for x in sk]))
        s.say(
            f"{pid:32s} {kind} bodies {len(sk)} flat {sum(x.thick is not None for x in sk)} n {sum(x.n for x in sk):5d} root {r:.2f} moved mean {mv.mean():.2f} p95 {np.percentile(mv,95):.2f} max {mv.max():.2f}"
        )
        return s.put(pid, rec)

    def skin(
        s,
        pid,
        base,
        on=(),
        under=(),
        src=None,
        L=1.4,
        rho=3.0,
        lay=0.3,
        m=0.35,
        n=45,
        gap=0.3,
        relax=12,
        hold=None,
        sk=True,
        short=0,
        over=(),
        hug=None,
        rise=0.6,
        rl=0.35,
        deep=2.2,
        opening=None,
        reach=2.2,
        skip=None,
        fill=0,
        side=False,
        rim=2.2,
    ):
        """a joint capsule: one open skin. rim: (mm) how much its edge on the bone is evened out. over: ligaments it stays below; hug: (radius) a loose source bag is first drawn in to a taut skin over bone and deep parts"""
        v, f = src or s.src(pid)
        bones = s.solid(base)
        v, f = refine(*weld(v, f), L)
        if hug:
            v = s.taut(v, f, [bones] + [s.solid(y[0]) for y in on], hug, rise, lay, deep=deep)
        if opening:
            v, f = isocut(v, f, opening(v))
        if sk:
            v, f = trim(v, f, bones, lay, length=rim, deep=deep)
            v, f = skirt(v, f, bones, reach=reach, skip=skip, side=side)
            lay = 0.12  # its rims: a smooth line on the bone, from there straight into it
        x = Skin(v, f, bones, L=L, rho=rho, lay=lay, m=m, hold=hold, short=short)
        x.lay(
            [(s.solid(k), lo, hi) for k, lo, hi in [(y + (None,))[:3] for y in on]],
            [t for k in under for t in s.tops(k)],
            gap=gap,
            n=n,
            relax=relax,
            rl=rl,
            over=[t for k in over for t in s.tops(k)],
            fill=fill,
        )
        if (
            np.linalg.norm(x.v[x.f] - x.v[np.roll(x.f, 1, 1)], axis=2).max(1) > 1.7 * L
        ).any():  # stretched places get more points, then everything settles once more
            y = Skin(x.v, x.f, bones, L=L, rho=rho, lay=0.12, m=m, hold=hold, short=0)
            y.lay(
                [(s.solid(k), lo, hi) for k, lo, hi in [(z + (None,))[:3] for z in on]],
                [t for k in under for t in s.tops(k)],
                gap=gap,
                n=22,
                relax=8,
                rl=rl * 0.5,
                over=[t for k in over for t in s.tops(k)],
                fill=fill,
            )
            x = y
        return s._keep(pid, [x], base, on, under, m, gap, "skin")

    def taut(s, v, f, solids, R, rise, lay, h=0.7, deep=2.2):
        """points further out than `rise` over a taut skin (closing of radius R over the solids) are drawn in onto it; a stretch that a bone swallows in the middle is lifted out to it, always to the outer side"""
        lo, hi = v.min(0) - R - 3, v.max(0) + R + 3
        G = Grid(lo, hi, h)
        E = np.min([G.sd(S) for S in solids], 0)
        d = ndi.distance_transform_edt(E < R, sampling=h)
        F = ndi.gaussian_filter(np.minimum(np.where(E < R, R - d, E), E).astype(np.float32), 1.2 / h)
        g = np.stack(np.gradient(F, h), 0)
        mc = lambda A, p: ndi.map_coordinates(A, ((p - G.lo) / h).T, order=1, mode="nearest")
        v = v.copy()
        x = heat(v, f, np.clip(solids[0].sd(v)[0], -2.5, 2.5), 1.2) + lay
        r = x <= 0
        up = np.zeros(len(v), bool)
        if r.any():
            b = np.zeros(len(v), bool)
            b[border(v, f).ravel()] = True
            e, _, _ = edges(f)
            q = r[e[:, 0]] & r[e[:, 1]]
            l = connected_components(sp.coo_matrix((np.ones(q.sum()), (e[q, 0], e[q, 1])), (len(v), len(v))), directed=False)[1]
            D = solids[0].sd(v)[0]
            dp = [c for c in np.unique(l[r]) if D[r & (l == c)].min() < -deep]
            up = (
                r & ~np.isin(l, np.unique(l[r & b])) & ~np.isin(l, dp)
            )  # (a bone that stands out through the capsule, like the pisiform, stays outside)
            for _ in range(3):
                q = up[e].any(1)
                up[e[q].ravel()] = True
            up &= ~b
        for _ in range(60):
            x = mc(F, v)
            y = np.where(x > rise + 0.02, x - rise, np.where(up & (x < 0.3), x - 0.4, 0.0))
            q = y != 0
            if not q.any():
                break
            n = np.stack([mc(g[i], v[q]) for i in range(3)], 1)
            v[q] -= n / np.maximum(np.linalg.norm(n, axis=1), 0.3)[:, None] * np.clip(y[q], -0.8, 0.8)[:, None]
        return v

    def below(s, pid, ids):
        """for the lighter shapes: pid is laid before these parts and they on it (its place in the finished layers)"""
        s.order.remove(pid)
        s.order.insert(min(s.order.index(k) for k in ids), pid)
        for k in ids:
            s.parts[k]["under"] = [pid] + [x for x in s.parts[k]["under"] if x != pid]

    def sheet(s, pid, v, f, base, on=(), under=(), m=0.5, gap=0.3, thick=0.8):
        """an outer face made elsewhere (already in place)"""
        n = len(v)
        val = lambda x: np.full(n, 1e3 if x is None else float(x))
        V, F = thicken(v, f, thick)
        return s.put(
            pid,
            dict(
                kind="band",
                skins=[
                    dict(
                        v=v,
                        f=f,
                        root=np.zeros(n, bool),
                        geo=np.full(n, 6.0),
                        thick=thick,
                        con=[(base, np.full(n, m), val(None))] + [(k, val(lo), val(hi)) for k, lo, hi in [(y + (None,))[:3] for y in on]],
                    )
                ],
                under=list(under),
                gap=gap,
                m=m,
                V=V,
                F=F,
            ),
        )

    def outer(s, pid, base, up=None):
        """the outer face of a source part with two faces, body by body"""
        V, F, o = [], [], 0
        g = s.src(pid)
        for v, f in bodies_of(*g):
            q = outer_face(v, f, s.solid(base), up)
            if q is not None:
                v, f = q[0]
            else:  # one sheet already: turned so that it looks away from the bone
                n, a = fnormals(v, f)
                c = v[f].mean(1)
                R = outward(c, s.solid(base))
                if ((n * R).sum(1) * a).sum() < 0:
                    f = f[:, ::-1]
            V.append(v)
            F.append(f + o)
            o += len(v)
        s.say(pid, "outer face", o and sum(map(len, F)), "of", len(g[1]), "bodies", len(F))
        return np.vstack(V), np.vstack(F)

    def plate(s, pid, A, B, cap, t=0.84, rim=1.3, n=3000, side=0):
        """an articular disc: the source is a flat plate that cuts through the bone ends. Here bone end A lies wholly on its one side and B on the other
        (B is where the plate's normal looks to, + along axis `side`); its rim ends `rim` mm inside the capsule (v, f: outer face)"""
        v, f = s.src(pid)
        c = v.mean(0)
        N = np.linalg.svd(v - c)[2][2]
        N = N * np.sign(N[side])
        G = Grid(v.min(0) - 6, v.max(0) + 6, 0.35)
        d0 = ((G.P - c) @ N).reshape(G.n)
        a = G.sd(s.solid(A))
        b = G.sd(s.solid(B))
        w = t / 2 + 0.13
        g = np.maximum(np.minimum(d0, a - w), -(b - w))
        g = np.where(a + b < 2 * w, (a - b) / 2, g)
        g = ndi.gaussian_filter(g.astype(np.float32), 1.6)
        h, l = G.at(Sheet(*cap))
        F = np.maximum(np.abs(g) - t / 2, np.where(l < 1.5, h + rim, -9.0))
        F = np.where((h > 0) & (l < 1.5), np.maximum(F, h), F)
        x = s.shape(pid, *simp(*G.mesh(F, blur=0.35, minvol=8), n))
        s.say(pid, "plate, volume", G.vol[:3])
        return x

    def shape(s, pid, v, f, on=(), under=(), gap=0.3):
        """a closed shape made elsewhere; on: what its whole surface keeps clear of"""
        return s.put(
            pid,
            dict(
                kind="shape",
                V=np.asarray(v, float),
                F=np.asarray(f, np.int64),
                con=[(y + (None,))[:3] for y in on],
                under=list(under),
                gap=gap,
            ),
        )

    # ------------------------------------------------ levels
    def level(s, lv, targets, given=None, margin=1.0, step=1.3):
        """targets: id > triangles wanted at this level; given: id > the finished level of a part that is only there for the others to lie on"""
        old = s.lv
        s.low = getattr(s, "low", {})
        s.low[lv] = {}
        s.lv = lv
        tot = 0
        worst = []
        marks = []
        try:
            for pid in s.order:
                if pid in (given or {}):
                    s.low[lv][pid] = given[pid]
                    continue
                r = s.parts[pid]
                tg = int(targets.get(pid, 0))
                if r.get("make"):  # a solid between bones: made again from the same rules on this level's bones
                    v, f = getattr(__import__(r["make"][0]), r["make"][1])(s, pid)
                    w = 0.0
                    po = 0
                    out = dict(V=v, F=f)
                elif r["kind"] == "shape":
                    v, f = reduce(r["V"], r["F"], tg)
                    n = len(r["V"])
                    ref = dict(v=r["V"], f=r["F"], root=np.zeros(n, bool), geo=np.full(n, 6.0))
                    val = lambda x: np.full(n, 1e3 if x is None else float(x))
                    con = [(s.solid(k), val(lo), val(hi)) for k, lo, hi in r["con"]]
                    w = 0.0
                    po = 0
                    if con or r["under"]:
                        v, w, po = relay(v, f, ref, con, [t for k in r["under"] for t in s.tops(k)], 0, r["gap"], step, tol=TOL[lv])
                    v, f, _u, n_ = unfold(v, f, cos=-0.2)
                    out = dict(V=v, F=f)
                else:
                    A = [fnormals(k["v"], k["f"])[1].sum() for k in r["skins"]]
                    sk = []
                    w = 0.0
                    po = 0
                    un = [t for k in r["under"] for t in s.tops(k)]
                    for k, a in zip(r["skins"], A):
                        share = tg * a / sum(A)
                        nb = len(border(k["v"], k["f"]))
                        if k["thick"] is not None:  # two faces and a rim: 2 F + 2 border edges
                            per = np.linalg.norm(np.diff(k["v"][border(k["v"], k["f"])], axis=1)[:, 0], axis=1).sum()
                            F_ = max(8, (share - 2 * np.sqrt(share) * per / np.sqrt(max(a, 1e-6)) * 0.35) / 2)
                        else:
                            F_ = max(12, share)
                        con = [(s.solid(key), lo * (margin if i == 0 else 1), hi) for i, (key, lo, hi) in enumerate(k["con"])]
                        near = cKDTree(k["v"])
                        hold = lambda x: k["root"][near.query(x)[1]]
                        R = Ref(k["v"], k["f"], k["root"])
                        cand = []

                        def rate(
                            v, f, w_, p_
                        ):  # (points that show through, folded triangles, area that looks another way than the accurate face)
                            for even in (0, 1):
                                if even:
                                    J = near.query(v)[1]
                                    v = polish(
                                        v,
                                        f,
                                        R,
                                        k["root"][J],
                                        k["geo"][J],
                                        [(S, lo[J]) for S, lo, hi in con],
                                        un,
                                        r["gap"],
                                        rims=k["thick"] is not None,
                                    )
                                    p_ = showing(v, f, k, con, un, r["gap"], TOL[lv])
                                cand.append(
                                    (
                                        3 * p_ + float(folded(v, f, hold(v)).sum()) + R.rough(v, f) + 3 * max(0, w_ - 0.4),
                                        len(cand),
                                        v,
                                        f,
                                        w_,
                                        p_,
                                    )
                                )
                            return cand[-1]

                        good = lambda: min(c[0] for c in cand) < max(1.0, 0.0015 * a)
                        for part, side in (
                            (1.0, 0.35),
                            (1.0, 9.0),
                            (1.07, 0.35),
                            (1.07, 9.0),
                            (0.94, 0.35),
                            (0.94, 9.0),
                        ):  # another number of triangles lies differently: tried where the first does not lie evenly; the outline may move sideways only where it does not lie well without
                            v, f = reduce(k["v"], k["f"], int(F_ * part))
                            v, w_, p_ = relay(v, f, k, con, un, r["m"], r["gap"], step, tol=TOL[lv], up_=RISE[lv], side=side)
                            rate(v, f, w_, p_)
                            if good():
                                break
                            for thin, rounds, its in (
                                (0.06, 40, 14),
                                (0.0, 4, 14),
                            ):  # small triangles that ended up folded over are drawn together, and the face settles again
                                a_, b_, _u, n_ = unfold(v, f, hold=hold(v), thin=thin, rounds=rounds)
                                if not n_:
                                    break
                                a_, w2, p2 = relay(a_, b_, k, con, un, r["m"], r["gap"], step, n=its, tol=TOL[lv], up_=RISE[lv], side=side)
                                rate(a_, b_, w2, p2)
                                if good():
                                    break
                            if good():
                                break
                        sc, _i, v, f, w_, p_ = min(cand, key=lambda c: c[:2])
                        marks.append((round(sc, 1), pid, len(cand)))
                        w = max(w, w_)
                        po += p_
                        t = cKDTree(k["v"]).query(v)[1]
                        root = k["root"][t]
                        q = dict(v=v, f=f, root=root, thick=k["thick"], geo=k["geo"][t])
                        sk.append(q)
                        if (~root).any() and r["kind"] == "band":
                            un.append(Sheet(v, f[(~root)[f].any(1)], vnormals(v, f)))
                    V, F, o, top = [], [], 0, []
                    for q in sk:
                        v, f = (q["v"], q["f"]) if q["thick"] is None else thicken(q["v"], q["f"], q["thick"] * THICK[lv], 0.85)
                        V.append(v)
                        F.append(f + o)
                        o += len(v)
                        top.append(np.arange(len(v)) < len(q["v"]))
                    out = dict(V=np.vstack(V), F=np.vstack(F), skins=sk, top=np.concatenate(top))
                s.low[lv][pid] = out
                tot += len(out["F"])
                worst.append((po, round(float(w), 2), pid, len(out["F"]), tg))
        finally:
            s.lv = old
        s.say(
            lv,
            "triangles",
            tot,
            "wanted",
            sum(int(targets.get(p, 0)) for p in s.order),
            "show through (points, mm)",
            [x for x in sorted(worst)[::-1] if x[0] or x[1] > 0.1][:12],
            "unevenness (mm2, tries)",
            sorted(marks)[::-1][:6],
        )
        return s.low[lv]

    def save(s, path):
        pickle.dump(dict(region=s.region, members=s.members, room=s.roomf, parts=s.parts, order=s.order), open(path, "wb"))

    def dump(s, path, lv=None, shell=0.3, only=None, join={}):
        """id > (v, f); a capsule, one skin until now, gets its inner face (shell mm inside) and becomes a closed solid. only: these parts; join: {laid as a part of its own: the part it belongs to}"""
        P = s.parts if lv in (None, "full*") else s.low[lv]
        P = {k: r for k, r in P.items() if only is None or k in only}
        out = {}
        top = {}
        for k, r in P.items():
            if s.parts[k]["kind"] == "skin":
                out["lig." + k] = thicken(r["V"], r["F"], s.parts[k].get("shell", shell))
                top["lig." + k] = np.arange(2 * len(r["V"])) < len(r["V"])
            else:
                out["lig." + k] = (r["V"], r["F"])
                top["lig." + k] = r.get("top", np.ones(len(r["V"]), bool))
        for a, b in join.items():
            (v, f), (w, g) = out["lig." + b], out.pop("lig." + a)
            out["lig." + b] = np.vstack([v, w]), np.vstack([f, np.asarray(g) + len(v)])
            top["lig." + b] = np.concatenate([top["lig." + b], top.pop("lig." + a)])
        pickle.dump(out, open(path, "wb"))
        pickle.dump(
            top, open(path[:-4] + "_top.pkl", "wb")
        )  # (_top: which points belong to the outer face; tools/ligaments/refit/lines.py)


def load_world(path):
    d = pickle.load(open(path, "rb"))
    w = World(d["region"], d["members"], d["room"])
    w.parts = d["parts"]
    w.order = d["order"]
    return w
