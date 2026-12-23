"""Ribs at the spine: the fans of the rib heads, the bands between ribs and transverse processes."""

from world import *
from fit_sc import ribbon, turned

VERT = lambda k: f"vertebra_t{k}" if k > 0 else "vertebra_c7"
RIB = [f"rib_{k}_{s}" for s in "rl" for k in range(1, 13)]
V = [f"vertebra_t{k}" for k in range(1, 13)] + ["vertebra_c7", "vertebra_l1"]


def strip(a, b, wa, wb, n=16, m=9):
    """a flat strip from a to b; wa, wb: half its width at the ends, as vectors"""
    return ribbon([[a + (b - a) * t + (wa + (wb - wa) * t) * u for u in np.linspace(-1, 1, m)] for t in np.linspace(0, 1, n)])


def ends(W, k, s):
    """rib k: the crest and the lower border of its neck, the back of its tubercle; the transverse process of its own vertebra and of the one above"""
    sg = 1 if s == "l" else -1
    v, f = refine(*W.mesh(f"rib_{k}_{s}"), 1.5)
    ax = sg * v[:, 0]
    q = (ax > ax.min() + 7) & (ax < ax.min() + 17)
    near = ax < ax.min() + 32
    r = {}
    nk = v[q]
    c0 = v[(ax > ax.min() + 6) & (ax < ax.min() + 9)].mean(0)
    c1 = v[(ax > ax.min() + 15) & (ax < ax.min() + 18)].mean(0)
    a = (c1 - c0) / np.linalg.norm(c1 - c0)
    r["neck"] = (c0 + c1) / 2
    r["axis"] = a
    y = nk[:, 1] - ((nk - r["neck"]) @ a) * a[1]
    r["crest"] = nk[y > np.percentile(y, 88)].mean(0)
    r["low"] = nk[y < np.percentile(y, 12)].mean(0)

    def process(name):
        v, f = refine(*W.mesh(name), 1.5)
        v = v[sg * v[:, 0] > 0]
        ax = sg * v[:, 0]
        tip = v[ax > ax.max() - 1.5].mean(0)
        root = v[(ax > ax.max() - 15) & (ax < ax.max() - 11) & (v[:, 2] < tip[2] + 9) & (np.abs(v[:, 1] - tip[1]) < 12)]
        a = tip - root.mean(0)
        a /= np.linalg.norm(a)
        w = v[(ax < ax.max() - 1.5) & (ax > ax.max() - 11) & (np.linalg.norm(np.cross(v - tip, a), axis=1) < 11)]
        return tip, a, w

    r["own"] = process(VERT(k))
    r["above"] = process(VERT(k - 1)) if k > 1 else None
    r["v"] = v[near]
    r["sg"] = sg
    return r


def fit(W):
    D = [k for k in W.mesh_ids("vertebral_column_ligaments") if "disc" in k]
    B = "bone:" + "+".join(RIB + V + D)
    W.say("discs", len(D))
    W.solid(B)
    W.say("bones ready")
    S = W.solid(B)
    RB = "bone:" + "+".join(RIB)
    for s in "rl":
        q = "internal_intercostal_membrane_" + s
        W.skin(q, RB, src=W.outer(q, RB), L=2.0, rho=5.0, m=0.25, lay=0.2, n=40, relax=10, reach=3.6)
    for s in "rl":
        sup, lat = [], []
        for k in range(1, 13):
            r = ends(W, k, s)
            sg = r["sg"]
            if k > 1:
                tip, a, w = r["above"]
                y = w[:, 1]
                lo = w[y < np.percentile(y, 18)]
                lo = lo[np.argsort(np.abs((lo - tip) @ a + 6.0))[:12]].mean(0)
                c = r["crest"]
                d = (lo - c) / np.linalg.norm(lo - c)
                u = r["axis"] - d * (r["axis"] @ d)
                w2 = a - d * (a @ d)
                sup.append(
                    turned(*strip(c - d * 1.4, lo + d * 1.4, 4.0 * u / np.linalg.norm(u), 4.0 * w2 / np.linalg.norm(w2)), (0, 0, -1))
                )
                if s == "r":
                    print("superior", k, "length", round(np.linalg.norm(lo - c), 1), c.round(), lo.round())
            if k <= 10:
                tip, a, w = r["own"]
                b = r["v"][(np.linalg.norm(r["v"] - tip, axis=1) < 17) & (sg * r["v"][:, 0] > sg * tip[0] + 3)]
                tub = b[np.argsort(b[:, 2])[:10]].mean(0)
                st = w[np.argsort((w - tip) @ np.array([0, 0, 1.0]) + np.abs((w - tip) @ a + 3.5) * 1.0)[:10]].mean(0)
                d = (tub - st) / np.linalg.norm(tub - st)
                up = np.array([0, 1.0, 0])
                u = up - d * (up @ d)
                u /= np.linalg.norm(u)
                lat.append(turned(*strip(st, tub + d * 2.0, 3.2 * u, 3.4 * u), (0, 0, -1)))
                if s == "r":
                    print("lateral", k, "length", round(np.linalg.norm(tub - st), 1), st.round(), tub.round())
        g = lambda k, un=(), **kw: W.band(k, B, under=un, m=0.45, thick=0.8, **kw)
        g("radiate_head_of_rib_" + s)
        join = lambda P: (np.vstack([p[0] for p in P]), np.vstack([p[1] + sum(len(x[0]) for x in P[:i]) for i, p in enumerate(P)]))
        g("superior_costotransverse_" + s, ["internal_intercostal_membrane_" + s], src=join(sup), faces=lambda v, f: sup, lay=2.0, soft=0.5)
        g("lateral_costotransverse_" + s, src=join(lat), faces=lambda v, f: lat, lay=4.0, short=0, soft=0.8)
        v, f = W.mesh("vertebra_l1")
        sg = r["sg"]
        ax = sg * v[:, 0]
        tip = v[ax > ax.max() - 4].mean(0)
        c = r["low"]
        d = (tip - c) / np.linalg.norm(tip - c)
        u = r["axis"] - d * (r["axis"] @ d)
        q = turned(*strip(c - d * 1.4, tip + d * 1.0, 4.5 * u / np.linalg.norm(u), 3.0 * u / np.linalg.norm(u)), (0, 0, -1))
        g("lumbocostal_" + s, src=q, faces=lambda v, f: [q], lay=2.0, soft=0.6)


n = lambda a, b, c, d: {
    **{f"radiate_head_of_rib_{s}": a for s in "rl"},
    **{f"superior_costotransverse_{s}": b for s in "rl"},
    **{f"lateral_costotransverse_{s}": c for s in "rl"},
    **{f"lumbocostal_{s}": d for s in "rl"},
}
m = lambda a: {f"internal_intercostal_membrane_{s}": a for s in "rl"}
TARGETS = {"full": m(1300) | n(1900, 1200, 1100, 130), "medium": m(800) | n(1100, 760, 700, 84), "low": m(400) | n(620, 420, 390, 44)}
if __name__ == "__main__":
    W = World("thorax", members=["thorax", "vertebral_column", "vertebral_column_ligaments"])
    fit(W)
    W.save(f"{WORK}/ribs.world")
    W.dump(f"{WORK}/ribs_fit.pkl")
