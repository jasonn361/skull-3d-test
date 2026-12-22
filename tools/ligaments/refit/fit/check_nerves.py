"""check_nerves.py region level joints : how much of each nerve is seen beside bones and ligaments (no muscles), live against new, from 26 sides; and which ligament hides it now"""

import sys, glob, pickle, collections
from paths import WORK
import tuck as tk, numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

region, lv, J = sys.argv[1:4]
br, mr, lr = tk.REG[region]
NR = {
    "lower_limb": ["lower_limb_nerves"],
    "upper_limb": ["upper_limb_nerves", "thorax_nerves"],
    "vertebral_column": ["thorax_nerves", "upper_limb_nerves", "lower_limb_nerves"],
    "thorax": ["thorax_nerves"],
    "pelvis": ["lower_limb_nerves", "thorax_nerves"],
    "skull": ["head_nerves"],
}[region]
B = tk.load(br, lv, tk.LIVE)
N = tk.load(NR, lv, tk.MUSC)
L0 = tk.load([region + "_ligaments"] + lr, lv, tk.LIVE)
L1 = tk.load([region + "_ligaments"] + lr, lv, tk.NEW)
S = tk.shapes(region, lv)
for k, x in S.items():
    L1[k] = (x[0], x[1])
for p in sorted(glob.glob(f"{WORK}/tuck_{region}_{lv}_*.pkl")):
    for k, v in pickle.load(open(p, "rb")).items():
        L1[k] = (v, S[k][1])


def scene(P, c, r):
    ks = list(P)
    T = np.vstack([P[k][0][P[k][1]] for k in ks])
    own = np.concatenate([np.full(len(P[k][1]), i) for i, k in enumerate(ks)])
    q = (np.abs(T.mean(1) - c) < r * 2.4).all(1)
    sc = rtcs.EmbreeScene()
    TriangleMesh(sc, T[q].astype(np.float32))
    return sc, own[q], ks


def shot(s, c, r, d, W=480):
    sc, own, ks = s
    d = d / np.linalg.norm(d)
    up = np.array((0, 1.0, 0)) if abs(d[1]) < 0.95 else np.array((0, 0, -1.0))
    x = np.cross(up, d)
    x /= np.linalg.norm(x)
    y = np.cross(d, x)
    D = r / np.tan(np.radians(15))
    e = c + d * D
    z = 2 * r / W
    u, w = np.meshgrid((np.arange(W) - W / 2 + 0.5) * z, (W / 2 - np.arange(W) - 0.5) * z)
    dr = (c + u[..., None] * x + w[..., None] * y - e).reshape(-1, 3)
    dr /= np.linalg.norm(dr, axis=1)[:, None]
    h = sc.run(np.tile(e, (W * W, 1)).astype(np.float32), dr.astype(np.float32), output=1)
    p = h["primID"]
    return np.where(p >= 0, own[p], -1), e + dr * h["tfar"][:, None], z * z


a, b, by, at = collections.Counter(), collections.Counter(), collections.Counter(), {}
for c, r in tk.balls(J.split(","), lv):
    s0, s1 = scene({**B, **N, **L0}, c, r), scene({**B, **N, **L1}, c, r)
    n0 = np.array([k in N for k in s0[2]] + [False])
    n1 = np.array([k in N for k in s1[2]] + [False])
    for d in tk.DIR:
        I, X, z = shot(s0, c, r, d)
        K, Y, _ = shot(s1, c, r, d)
        m = n0[I]
        for i, q in zip(*np.unique(I[m], return_counts=True)):
            a[s0[2][i]] += q * z
        for i, q in zip(*np.unique(K[n1[K]], return_counts=True)):
            b[s1[2][i]] += q * z
        for i, k, x in zip(I[m], K[m], X[m]):
            if s0[2][i] != s1[2][k] and s1[2][k] in L1:
                key = (s0[2][i], s1[2][k])
                by[key] += z
                at.setdefault(key, []).append(x)
print(region, lv, J, "nerves", len(a))
for k in sorted(a, key=lambda k: b[k] / max(a[k], 1)):
    if a[k] > 30 and b[k] < 0.95 * a[k]:
        print(
            f"   {k[6:]:42s} live {a[k]:.0f} new {b[k]:.0f}",
            [(q[1][4:], round(x), np.mean(at[q], 0).round().astype(int).tolist()) for q, x in by.most_common() if q[0] == k][:3],
        )
