"""The pubic symphysis. The source's disc lies about 10 mm too far forward, partly on the front of the pubic bones, and ends above the lower third of the joint surface; its two ligaments sit on it.
Here the disc fills the space between the two joint surfaces: the long ovals on the inner faces, 30 to 35 by 10 to 12 mm, that run down and back (Becker et al. 2010, J Anat 217:475). It stays on the cartilage
sheets of those surfaces and closes with a rim on the bone round them. The superior ligament runs along the pubic crests from tubercle to tubercle over the top of the disc (Becker; Gray 1918). The inferior one is the
thick arch between the inferior rami just below the disc, 10 to 12 mm high in the middle and up to 25 mm wide in men, with a thin free edge (Becker; Gray).
Disc and arch are lofts: closed loops of points from one bone to the other, both ends inside the bone; made again on every level's bones."""

from world import *
from fit_spine import low_edge
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull

HB = "bone:hip_bone_r+hip_bone_l"
PB = HB + "+part.interpubic_disc"
HC = "room:hip_bone_r+hip_bone_l|cart.symphysial_surface_r+cart.symphysial_surface_l"
TOP = 853.5  # the upper edge of the two pubic bones beside the joint
P0, DOWN = np.array([828.6, 25.6]), np.array(
    [-0.753, -0.658]
)  # (y, z) where the disc ends below; from there the inner borders of the rami run on this way
FINE = {
    "fit": (56, 12, 12, 16),
    "full": (36, 5, 7, 10),
    "medium": (24, 3, 5, 8),
    "low": (14, 2, 3, 4),
}  # points round the disc, its columns from the middle to the bone, the arch's rows and columns


def ray(solid, p):
    """from the median plane to the side: how far the first surface is (mm; 40 where there is none)"""
    M = trimesh.Trimesh(solid.v, solid.f, process=False)
    g = np.full(len(p), 40.0)
    for x in (-1.0, 1.0):
        h, i, _ = M.ray.intersects_location(np.c_[np.zeros(len(p)), p], np.tile([x, 0, 0], (len(p), 1)), multiple_hits=False)
        g[i] = np.minimum(g[i], np.abs(h[:, 0]))
    return g


def oval(n):
    """the joint surface's outline in the median plane, from the cartilage sheets of both sides: n points and the way out of it"""
    P = np.vstack([geo.glb(f"{ROOM}/pelvis_cartilage_wanted_full.glb")[f"cart.symphysial_surface_{s}"][0][:, 1:] for s in "rl"])
    Q = P[ConvexHull(P).vertices]
    Q = np.vstack([Q, Q[:1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    t = np.linspace(0, d[-1], 401)[:-1]
    R = np.stack([ndi.gaussian_filter1d(np.interp(t, d, Q[:, i]), 9, mode="wrap") for i in (0, 1)], 1)
    T = np.roll(R, -1, 0) - np.roll(R, 1, 0)
    N = np.c_[T[:, 1], -T[:, 0]]
    N /= np.linalg.norm(N, axis=1)[:, None]
    N *= np.sign(((R - R.mean(0)) * N).sum())
    bend = ndi.gaussian_filter1d(np.linalg.norm(np.roll(N, -1, 0) - np.roll(N, 1, 0), axis=1), 6, mode="wrap")
    w = np.r_[0, np.cumsum(bend / bend.mean() + 0.8)]
    k = np.interp(np.arange(n) / n * w[-1], w, np.arange(401)).astype(int) % 400
    return R[k], N[k]  # (closer together where it bends)


def loft(L, ends):
    """closed loops of the same number of points, one after the other, and the rings that close each end (last ring: one point)"""
    n = L.shape[1]
    V = [L.reshape(-1, 3)]
    F = []
    i = np.arange(n)
    j = np.roll(i, -1)
    q = lambda a, b: np.vstack([np.stack([a + i, a + j, b + j], 1), np.stack([a + i, b + j, b + i], 1)])
    o = len(L) * n
    for c in range(len(L) - 1):
        F.append(
            q(c * n, (c + 1) * n) if c < len(L) // 2 else q((c + 1) * n, c * n)[:, ::-1]
        )  # (the squares are cut the same way on both sides)
    for side, a in ((0, 0), (1, (len(L) - 1) * n)):
        for r in ends[side]:
            if len(r) > 1:
                f = q(a, o)
                V.append(r)
                F.append(f if side else f[:, ::-1])
                a = o
                o += n
            else:
                f = np.stack([a + i, a + j, np.full(n, o)], 1)
                V.append(r)
                F.append(f if side else f[:, ::-1])
                o += 1
    v, f = np.vstack(V), np.vstack(F)
    return (v, f) if np.einsum("ij,ij->", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) > 0 else (v, f[:, ::-1])


def disc(W, pid):
    n, m = FINE[W.lv][:2]
    Q, N = oval(n)
    B, C = W.solid(HB), W.solid(HC)
    front = N @ np.array([-0.7, 0.7])
    out = 1.0 + np.where(front > 0, 2.1 * front**2, -0.7 * front)
    g0 = ray(B, Q - 0.5 * N)
    even = lambda a, s=1.0: ndi.gaussian_filter1d(a, s * n / 40, mode="wrap")
    # where the wall enters the bone: as far out as the bone still faces the other one, at the back only at the oval's edge
    end = np.full(n, -0.4)
    done = np.zeros(n, bool)
    for x in np.linspace(1, -0.4, 15):
        o = np.minimum(x * out, out - 0.3)
        g = ray(B, Q + o[:, None] * N)
        q = ~done & (g < g0 + 2.6)
        end[q] = o[q]
        done |= q
    end = even(end)
    X = even(np.minimum(ray(B, Q + end[:, None] * N), g0 + 2.6), 0.7) + 1.0
    up = lambda p: np.c_[np.minimum(p[:, 0], TOP), p[:, 1]]
    c = np.arange(m + 1) / m
    c = 1 - (1 - c) ** 1.25 if m > 2 else np.array([0, 0.7, 1.0])
    half = [np.c_[u * X, up(Q + (end + (out - end) * (1 - u**4))[:, None] * N)] for u in c]
    mid = Q.mean(0)

    # the end that lies on the joint surface: .15 mm clear of the cartilage, with two rings on its rounded lip (far away: simply inside the bone)
    def ring(k):
        p = Q - (0.15 if k == 2 else 0.8) * N if k >= 1 else mid + (Q - mid) * k if k else mid[None]
        return np.c_[(ray(C, p) - 0.15 if W.lv != "low" else ray(B, p) + 0.6), p]

    E = [ring(k) for k in {"medium": (2, 1, 0.75, 0.45, 0), "low": (0,)}.get(W.lv, (2, 1, 0.8, 0.55, 0.3, 0))]
    flip = lambda p: p * np.array([-1, 1, 1])
    v, f = loft(np.array([flip(h) for h in half[::-1]] + half[1:]), [[flip(e) for e in E], E])
    W.say(pid, W.lv, "triangles", len(f), "half width", X.min().round(1), X.max().round(1))
    return v, f


def arch(W, pid):
    a, m = FINE[W.lv][2:]
    d, n = DOWN, np.array([DOWN[1], -DOWN[0]])
    B = W.solid(HB)
    D = W.solid("part:interpubic_disc")
    S = np.arange(-5, 24, 0.6)
    T = np.arange(-4.5, 4.6, 0.5)
    g = ray(B, (P0 + S[:, None, None] * d + T[None, :, None] * n).reshape(-1, 2)).reshape(len(S), -1)
    j = np.argsort(g, 1)[:, :4]
    ok = np.sort(g, 1)[:, 3] < 20
    even = lambda y: ndi.gaussian_filter1d(np.interp(S, S[ok], y[ok]), 2.5)
    wide = even(np.take_along_axis(g, j, 1).mean(1))
    at = even(T[j].mean(1))  # at every height: the inner border of the ramus, how far to the side and where across the arch
    X = lambda s: np.minimum(np.interp(s, S, wide), 12.5) + 1.0
    mean = lambda s: np.interp(s, S, at)
    thick = lambda k: 3.7 - 2.7 * np.clip(k, 0, 1)
    place = lambda x, s, t: np.c_[np.broadcast_to(x, len(s)), P0 + s[:, None] * d + (t + mean(s))[:, None] * n]
    loops = {}
    mid = {}
    U = np.linspace(-1, 1, 2 * (m // 2) + 1)
    for u in sorted(U, key=abs):  # (from the middle to both sides: beside the middle the upper edge does not climb)
        low = 11.0
        for _ in range(30):
            low = 11.0 + 7.0 * (u * X(low) / 12) ** 2

        def under(k):
            """the lowest place on this line across the arch that is still .25 mm clear of the disc"""
            s = np.arange(6, -6, -0.1)
            q = D.sd(place(u * X(s), s, k * thick(s / low)))[0] < 0.25
            return max(s[np.argmax(q)] + 0.1 if q.any() else -1.5, -1.5)

        top = [max(under(k), mid.setdefault(k, under(k) if abs(u) < 1e-9 else -9) - 0.4) for k in (1, 0, -1)]
        r = np.linspace(0, 1, a + 1)[1:]
        s1 = top[0] + r * (low - top[0])
        s2 = top[2] + r * (low - top[2])
        s = np.r_[top[0], s1, s2[::-1], top[2], top[1]]
        k = np.r_[1, np.ones(a), -np.ones(a), -1, 0]
        loops[u] = place(u * X(s), s, k * thick(s / low))
    L = np.array([loops[u] for u in U])
    v, f = loft(L, [[L[0].mean(0)[None]], [L[-1].mean(0)[None]]])
    W.say(pid, W.lv, "triangles", len(f))
    return v, f


def crest(W):
    """a sheet over the pubic crests and the top of the disc: rows across it, from tubercle to tubercle"""
    S = W.solid(PB)
    M = trimesh.Trimesh(S.v, S.f, process=False)
    x = np.linspace(-32.5, 32.5, 46)
    a = np.abs(x)
    zc = np.interp(a, [0, 8, 16, 25, 32.5], [44.6, 45.1, 46.1, 45.0, 43.2])
    w = np.interp(a, [0, 8, 16, 25, 32.5], [9.0, 8.6, 7.4, 5.4, 3.2])
    rows = []
    for r in np.linspace(-0.5, 0.5, 7):
        o = np.stack([x, np.full(len(x), 880.0), zc + r * w], 1)
        h, i, _ = M.ray.intersects_location(o, np.tile([0, -1.0, 0], (len(x), 1)), multiple_hits=False)
        y = np.full(len(x), np.nan)
        y[i] = h[:, 1]
        k = ~np.isnan(y)
        rows.append(np.stack([x, ndi.gaussian_filter1d(np.interp(x, x[k], y[k]), 1.6) + 0.6, o[:, 2]], 1))
    R = np.array(rows)
    m, n_ = R.shape[:2]
    g, c = np.mgrid[: m - 1, : n_ - 1]
    i = (g * n_ + c).ravel()
    v = R.reshape(-1, 3)
    f = np.vstack([np.stack([i, i + 1, i + n_ + 1], 1), np.stack([i, i + n_ + 1, i + n_], 1)])
    return v, (f if fnormals(v, f)[0][:, 1].mean() > 0 else f[:, ::-1])


def fit(W):
    for k, make in (("interpubic_disc", disc), ("inferior_pubic", arch)):
        W.put(k, dict(kind="shape", con=[], under=[], gap=0.3, make=("fit_symphysis", make.__name__), **dict(zip("VF", make(W, k)))))
    a = crest(W)
    W.band(
        "superior_pubic",
        PB,
        on=[(PB, 0.45, low_edge(*a, 0.8, 0.6))],
        src=a,
        faces=lambda v, f: [a],
        m=0.45,
        thick=1.1,
        L=1.0,
        rho=2.2,
        lay=3.0,
        short=0,
        soft=0.8,
        n=60,
    )


TARGETS = {"full": dict(superior_pubic=420), "medium": dict(superior_pubic=240), "low": dict(superior_pubic=110)}
if __name__ == "__main__":
    W = World("pelvis", members=["pelvis"], room=["pelvis"])
    fit(W)
    W.save(f"{WORK}/symphysis.world")
    W.dump(f"{WORK}/symphysis_fit.pkl")
