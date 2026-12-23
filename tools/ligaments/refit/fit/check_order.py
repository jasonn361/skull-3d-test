"""check_order.py [region ...] : pieces of ONE ligament that cross each other: is the piece that lies on top in the source also on top in the fitted shapes? (full level; prints only the others)"""

import sys
from paths import WORK, REPO
import geo, numpy as np, scipy.sparse as sp
from bands import bodies_of, compact
from eng import Solid, edges, fnormals
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from paths import SOURCE as LIVE, REPO as NEW

MEM = dict(
    lower_limb=["lower_limb", "pelvis"],
    upper_limb=["upper_limb", "thorax"],
    thorax=["thorax", "vertebral_column"],
    vertebral_column=["vertebral_column", "skull", "pelvis", "larynx_cartilages"],
    pelvis=["pelvis", "vertebral_column"],
    skull=["skull"],
)


def boxes(v, f):
    """the pieces of a source part: cut where they only touch at a corner or an edge"""
    _, inv, c = edges(f)
    m = len(f)
    own = [[] for _ in c]
    for i, k in enumerate(inv):
        own[k].append(i % m)
    P = np.array([o for o in own if len(o) == 2]).reshape(-1, 2).astype(int)
    l = connected_components(sp.coo_matrix((np.ones(len(P)), (P[:, 0], P[:, 1])), (m, m)), directed=False)[1]
    return [compact(v, f[l == i]) for i in range(l.max() + 1)]


def dense(v, f, step=1.2):
    a = fnormals(v, f)[1]
    n = np.maximum(1, np.ceil(np.sqrt(a * 2) / step)).astype(int)
    out = []
    for k in np.unique(n):
        F = f[n == k]
        b = np.array([((i + 1 / 3) / k, (j + 1 / 3) / k) for i in range(k) for j in range(k - i)])
        b = np.c_[b, 1 - b.sum(1)]
        out.append(np.einsum("qk,tkd->tqd", b, v[F]).reshape(-1, 3))
    return np.vstack(out)


def pairs(S, hb):
    """for bodies of one part: (i,j,mm2,height of i over j)"""
    out = []
    D = [dense(*b) for b in S]
    T = [cKDTree(d) for d in D]
    for i in range(len(S)):
        for j in range(len(S)):
            if i >= j:
                continue
            if (D[i].max(0) < D[j].min(0) - 5).any() or (D[j].max(0) < D[i].min(0) - 5).any():
                continue
            # points of i with a point of j within 4 mm whose offset runs along the outward direction of the bone
            d, k = T[j].query(D[i], distance_upper_bound=4.0)
            q = np.isfinite(d)
            if q.sum() < 4:
                continue
            a = D[i][q]
            b = D[j][k[q]]
            if len(a) > 150:
                r = np.linspace(0, len(a) - 1, 150).astype(int)
                cut = len(a) / 150
                a, b = a[r], b[r]
            else:
                cut = 1.0
            e = 0.3
            g = np.stack([(hb.sd(a + e * np.eye(3)[c])[0] - hb.sd(a - e * np.eye(3)[c])[0]) / (2 * e) for c in range(3)], 1)
            g /= np.maximum(np.linalg.norm(g, axis=1), 1e-6)[:, None]
            w = a - b
            up = (w * g).sum(1)
            side = np.linalg.norm(w - up[:, None] * g, axis=1)
            z = side < 0.9
            if z.sum() >= 3:
                out.append((i, j, z.sum() * cut * 0.5 * step2 / 2, float(np.median(up[z]))))
    return out


step2 = 1.44
if __name__ == "__main__":
    for reg in MEM:
        if len(sys.argv) > 1 and reg not in sys.argv[1:]:
            continue
        B = {}
        for m in MEM[reg]:
            try:
                B.update({k: geo.weld(*x) for k, x in geo.region(m, "full", LIVE).items()})
            except Exception:
                pass
        src = geo.region(reg + "_ligaments", "full", LIVE)
        hb = Solid([x for k, x in B.items() if not k.endswith("_l") or reg not in ("lower_limb", "upper_limb")])
        new = np.load(f"{NEW}/tools/ligaments/refit/shapes/{reg}.npz")
        for k, x in src.items():
            v, f = geo.weld(*x)
            S = boxes(v, f)
            if len(S) < 2 or f"full/{k}__v" not in new:
                continue
            P = pairs(S, hb)
            P = [p for p in P if p[2] > 1.5 and abs(p[3]) > 0.25]
            if not P:
                continue
            nv, nf = new[f"full/{k}__v"].astype(float) * 1000, new[f"full/{k}__f"].astype(np.int64)
            N = bodies_of(nv, nf)
            # match my pieces to the source's by the nearest points
            T = [cKDTree(dense(*b)) for b in N]
            mt = [int(np.argmin([np.median(t.query(dense(*s))[0]) for t in T])) for s in S]
            Q = pairs(N, hb)
            QD = {(a, b): h for a, b, _, h in Q}
            QD.update({(b, a): -h for (a, b), h in list(QD.items())})
            for i, j, a, h in P:
                m = (mt[i], mt[j])
                r = QD.get(m)
                if m[0] == m[1]:
                    st = "one piece in mine"
                elif r is None:
                    st = "no longer cross"
                else:
                    st = "same order" if r * h > 0 else "TURNED ROUND"
                if st != "same order":
                    print(
                        reg,
                        k[4:],
                        i,
                        j,
                        S[i][0].mean(0).round().astype(int).tolist(),
                        S[j][0].mean(0).round().astype(int).tolist(),
                        "mm2 %.0f" % a,
                        "source height %.1f" % h,
                        "mine",
                        None if r is None else round(r, 1),
                        st,
                        flush=True,
                    )
