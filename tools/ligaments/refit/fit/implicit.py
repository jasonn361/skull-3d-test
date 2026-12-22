"""Signed distance to a closed surface at many points, in pieces that fit into memory."""

import numpy as np, os, multiprocessing as mp, time
from scipy import ndimage as ndi
from skimage import measure
from eng import *

_G = {}


def _job(a):
    kind, key, p = a
    S = _G[key]
    if kind == "sd":
        d, I, C = S.sd(p)
        return d.astype(np.float32), I.astype(np.int32), C.astype(np.float32)
    if kind == "at":
        h, lat, N, I, B = S.at(p)
        return h.astype(np.float32), lat.astype(np.float32)


def query(kind, key, S, p, pool=4, chunk=60000):
    _G[key] = S
    if len(p) < chunk:
        return _job((kind, key, p))
    parts = [p[i : i + chunk] for i in range(0, len(p), chunk)]
    with mp.get_context("fork").Pool(pool) as P:
        R = P.map(_job, [(kind, key, q) for q in parts])
    return tuple(np.concatenate([r[i] for r in R]) for i in range(len(R[0])))
