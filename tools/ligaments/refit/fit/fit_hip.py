"""Hip joint: the capsule as one skin round the neck, the ring of the zona orbicularis on it, the three ligaments on top; inside it the socket's rim, the ligament over the notch and the ligament of the head.
The surfaces are read off unrolled round the axis of the femoral neck: rays from outside towards the axis meet the outer face first."""

from world import *

B = "bone:femur_r+hip_bone_r"
R = "room:femur_r+hip_bone_r|cart.femoral_head_r+cart.acetabulum_r"
C = np.array([-83.96, 860.37, -4.96])
D = np.array([-0.6198, -0.7771, -0.1093])
D /= np.linalg.norm(D)
U = np.cross(D, [0, 0, 1.0])
U /= np.linalg.norm(U)
Q = np.cross(D, U)  # centre of the head, axis of the neck; angle 0 up and outwards, 90 behind, 180 below, 270 in front


class Roll:
    def __init__(s, lo=-42, hi=58, h=0.45, far=80.0):
        s.h = h
        s.a = np.radians(np.arange(360.0))
        s.s = np.arange(lo, hi, h)
        s.far = far
        r = np.cos(s.a)[:, None] * U + np.sin(s.a)[:, None] * Q
        s.O = (C + s.s[:, None] * D)[:, None] + 0 * r[None]
        s.r = np.repeat(r[None], len(s.s), 0)

    def cast(s, v, f, least=8.0):
        """distance of the outermost face from the axis, nan where there is none"""
        sc = rtcs.EmbreeScene()
        TriangleMesh(sc, v[f].astype(np.float32))
        q = sc.run((s.O + s.far * s.r).reshape(-1, 3).astype(np.float32), (-s.r).reshape(-1, 3).astype(np.float32), output=1)
        t = np.where(q["primID"] >= 0, s.far - q["tfar"], np.nan).reshape(s.O.shape[:2])
        return np.where(t > least, t, np.nan)

    def sheet(s, t, mask=None, smooth=0.8, cut=1.2, close=2, dist=None):
        """the face as one even sheet, its outline drawn smoothly (cut mm)"""
        P = 60
        hit = np.isfinite(t)
        m = hit if mask is None else mask
        w = lambda a: np.pad(a, ((0, 0), (P, P)), mode="wrap")
        H, M, T = w(hit), w(m), w(np.where(hit, t, 0.0))
        g = lambda a, k: ndi.gaussian_filter(a.astype(float), k / s.h)
        far = ndi.distance_transform_edt(~H, return_indices=True)[1]
        T0 = T[tuple(far)]
        T1 = g(T0 * H, smooth) / np.maximum(g(H, smooth), 1e-3)
        T1 = np.where(ndi.binary_dilation(H, iterations=3), T1, g(T0, 1.2))
        M = ndi.binary_closing(np.pad(M, 8), iterations=close)[8:-8, 8:-8] if close else M
        d = (ndi.distance_transform_edt(M) - ndi.distance_transform_edt(~M)) * s.h
        d = g(np.clip(d, -6, 6), cut)
        T1, d = T1[:, P:-P], d[:, P:-P] if dist is None else dist
        V = (s.O + s.r * T1[..., None]).reshape(-1, 3)
        n, k = d.shape
        a, c = np.mgrid[: n - 1, :k]
        e = (c + 1) % k
        i, j, l, o = (a * k + c).ravel(), (a * k + e).ravel(), ((a + 1) * k + e).ravel(), ((a + 1) * k + c).ravel()
        F = np.vstack([np.stack([i, j, l], 1), np.stack([i, l, o], 1)])
        d = d.ravel()
        F = F[(d[F] > -1.5).all(1)]
        u, x = np.unique(F, return_inverse=True)
        v, f = isocut(V[u], x.reshape(-1, 3), d[u])
        n, a = fnormals(v, f)
        c = v[f].mean(1) - C
        c -= (c @ D)[:, None] * D
        return (v, f) if ((n * c).sum(1) * a).sum() > 0 else (v, f[:, ::-1])


def notch(p):
    r = p - C
    a = np.degrees(np.arctan2(r @ Q, r @ U)) % 360
    return (r @ D < 15) & (a > 147) & (a < 235)


def ligament_of_head(W):
    """a flattened cord from the pit of the femoral head, between head and socket, to both sides of the notch, where it blends with the band over the notch.
    (the source is an open, torn mesh: what lies inside is taken by winding numbers)"""
    v, f = W.src("head_of_femur_r")
    G = Grid(v.min(0) - 2.5, v.max(0) + 2.5, 0.3)
    I = np.abs(igl.fast_winding_number(v, f, np.ascontiguousarray(G.P)).reshape(G.n)) > 0.5
    a, n = ndi.label(I)
    I = a == 1 + np.bincount(a[a > 0].ravel() - 1).argmax()
    X = (ndi.distance_transform_edt(~I) - ndi.distance_transform_edt(I)) * G.h
    X = ndi.gaussian_filter(X, 0.6 / G.h)
    pit = np.array([-66.0, 863.3, -10.6])
    near = np.linalg.norm(G.P - pit, axis=1).reshape(G.n)
    into = 1.5 * np.clip((5.2 - near) / 2.0, 0, 1)
    head = 0.12 - G.sd(W.solid("room:femur_r|cart.femoral_head_r")) - into
    sock = 0.12 - G.sd(W.solid("room:hip_bone_r|cart.acetabulum_r"))
    q = W.parts["transverse_acetabular_r"]["skins"][0]
    h, l = G.at(Sheet(q["v"], q["f"]))
    F = np.maximum.reduce([X - 0.35, head, sock, np.where(l < 1.5, h + 0.45, -9.0)])
    W.shape("head_of_femur_r", *simp(*G.mesh(F, blur=0.35, minvol=30), 4000))
    W.say("ligament of the head", G.vol[:4])


def fit(W):
    Z = Roll()
    src = lambda k: W.src(k)
    # inside the joint: the rim of the socket, the band over the notch, the ligament of the head
    v, f = src("acetabular_labrum_r")
    G = Grid(v.min(0) - 2, v.max(0) + 2, 0.4)
    F = np.maximum.reduce(
        [G.sd(Solid([(v, f)]))] + [0.12 - G.sd(W.solid(q)) for q in ("room:femur_r|cart.femoral_head_r", "bone:cart.acetabulum_r")]
    )
    W.shape("acetabular_labrum_r", *simp(*G.mesh(F, blur=0.45, minvol=30), 6000))
    W.say("labrum", G.vol[:4])
    W.band("transverse_acetabular_r", B, on=[(R, 0.45), ("part:acetabular_labrum_r", 0.15)], L=1.1, lay=0.6, soft=0.8)
    ligament_of_head(W)
    # the capsule, one skin from the rim of the socket to the lines on the femur
    t = Z.cast(*src("hip_capsule_r"))
    cap = Z.sheet(t, smooth=1.0, cut=1.5)
    print("capsule faces", len(cap[1]), "area", round(fnormals(*cap)[1].sum() / 2))
    W.skin(
        "hip_capsule_r",
        B,
        on=[(R, 0.45), ("part:acetabular_labrum_r", 0.25)],
        under=["transverse_acetabular_r"],
        src=cap,
        L=1.7,
        m=0.4,
        n=55,
        skip=notch,
    )  # (over the notch the rim lies on the band that bridges it, not on bone)
    S = ["hip_capsule_r"]
    # the ring round the neck, just below the head: width 4 mm (published mean 3.7 to 4.4 mm)
    x = W.parts["hip_capsule_r"]
    o = x["skins"][0]
    t = Z.cast(o["v"], o["f"])
    a = np.cos(Z.a)[None]
    line = 26.6 - 3.4 * a
    d = 2.0 - np.abs(Z.s[:, None] - line)
    W.band(
        "zona_orbicularis_r",
        B,
        on=[(R, 0.5)],
        under=S,
        src=src("zona_orbicularis_r"),
        faces=lambda v, f: [Z.sheet(t, dist=d)],
        L=1.0,
        m=0.5,
        lay=0.4,
        thick=1.0,
        short=0,
        soft=0.0,
    )
    S = S + ["zona_orbicularis_r"]
    one = lambda k, **kw: (lambda v, f: [Z.sheet(Z.cast(v, f), **kw)])
    g = lambda k, un, **kw: W.band(
        k, B, on=[(R, 0.5)], under=un, faces=one(k), **{**dict(L=1.2, m=0.5, lay=0.9, thick=0.85, soft=1.4), **kw}
    )
    g("ischiofemoral_r", S)
    g("pubofemoral_r", S)
    g("iliofemoral_r", S + ["pubofemoral_r", "ischiofemoral_r"])


TARGETS = {
    "full": dict(
        acetabular_labrum_r=1300,
        transverse_acetabular_r=420,
        head_of_femur_r=640,
        hip_capsule_r=2600,
        zona_orbicularis_r=760,
        ischiofemoral_r=560,
        pubofemoral_r=420,
        iliofemoral_r=1000,
    )
}
TARGETS["medium"] = {k: int(max(80, 0.52 * n)) for k, n in TARGETS["full"].items()}
TARGETS["low"] = {k: int(max(50, 0.22 * n)) for k, n in TARGETS["full"].items()}
if __name__ == "__main__":
    W = World("lower_limb", room=["lower_limb"])
    fit(W)
    W.save(f"{WORK}/hip.world")
    W.dump(f"{WORK}/hip_fit.pkl")
