"""Trunk nerves: the intercostal nerves 1-11 and the subcostal nerve, both sides (the thorax shows both sides).

Z-Anatomy's "Intercostal nerves" object holds one curve per space; each is matched to the rib it runs under (the
rib nearest along its whole length: 2-3 mm, in the costal groove, Y Hà Nội "Thành ngực, bụng": vein, artery, nerve
from above down under each rib) and oriented from the spine forward. Z-Anatomy has no subcostal nerve (T12): it is
drawn as the next nerve in the series, the 11th nerve's course moved by the step between the 10th and 11th, then laid
2.5 mm under the lower border of the 12th rib where it runs along it (Y Hà Nội: the lower intercostal and subcostal
nerves run on between internal oblique and transversus abdominis to the front of the abdomen)."""
import os
import numpy as np
import trimesh
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def built(za, H):
    sc = trimesh.load(os.path.join(ROOT, 'models/thorax/thorax_full.glb'), process=False)
    out = {}
    for side in ('r', 'l'):
        ribs = {k: np.asarray(g.vertices) for k, g in sc.geometry.items() if k.startswith('rib_') and k.endswith('_' + side)}
        trees = {k: cKDTree(v) for k, v in ribs.items()}
        got = {}
        for l in za[f'Intercostal nerves.{side}']['lines']:
            a = np.array(l, float)
            if len(a) < 2:
                continue
            rib = min(trees, key=lambda k: np.median(trees[k].query(a[:, :3])[0]))
            n = int(rib.split('_')[1])
            if a[0, 2] > a[-1, 2]:             # from the spine (back) forward
                a = a[::-1]
            got[n] = a
        for n, a in got.items():
            out[f'intercostal_{n}_{side}'] = [a]
        # the subcostal nerve: the 11th nerve moved by the 10th-to-11th step, by fraction of length
        def by_frac(a, m=200):
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1))])
            t = np.linspace(0, s[-1], m)
            return np.stack([np.interp(t, s, a[:, i]) for i in range(4)], 1)
        a10, a11 = by_frac(got[10]), by_frac(got[11])
        t12 = a11.copy()
        t12[:, :3] = a11[:, :3] + (a11[:, :3] - a10[:, :3])
        # along the 12th rib: 2.5 mm under its lower surface
        rv = ribs[f'rib_12_{side}']
        tr = trees[f'rib_12_{side}']
        d, i = tr.query(t12[:, :3])
        dy = np.zeros(len(t12))
        w = np.zeros(len(t12))
        for k in np.nonzero(d < 0.012)[0]:
            col = rv[np.linalg.norm(rv[:, [0, 2]] - t12[k, [0, 2]], axis=1) < 0.004]
            if len(col):
                dy[k] = col[:, 1].min() - 0.0025 - t12[k, 1]
                w[k] = 1.0
        # spread the correction smoothly along the nerve (gaussian, sigma 8 samples) so it has no kinks
        if w.any():
            idx = np.arange(len(t12))
            g = np.exp(-0.5 * ((idx[:, None] - idx[None, :]) / 8.0) ** 2)
            num, den = g @ (dy * w), g @ w
            corr = np.where(den > 1e-3, num / np.maximum(den, 1e-9), 0) * np.clip(den / den.max() * 3, 0, 1)
            t12[:, 1] += corr
        # smooth (ends fixed) so the copied curve has no small wiggles
        for _ in range(40):
            t12[1:-1, :3] = (t12[:-2, :3] + 2 * t12[1:-1, :3] + t12[2:, :3]) / 4
        out[f'subcostal_{side}'] = [t12]
    return out
