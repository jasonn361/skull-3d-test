"""sink.py REGION PART OVER : the end of a ligament that lies in another one stays under that one's outer face (after turn.py; then build the models again)
The arcuate popliteal ligament ends in the oblique one, as in the body, and its tip lay right at that band's outer face: less than 0.1 mm under it on 13 mm2. Each of the two goes with its bones in its
own way, so with the knee bent the tip came through the band, ringed in ink (33 mm2, up to 0.9 mm high), and with the shin turned as well, once the wall under them no longer turned with it.
Where PART lies in OVER less than DEEP under OVER's outer face, its points go deeper, straight away from that face, until they are DEEP under it. Both faces of PART alike. What stands more than UP over
that face lies on OVER, not in it, and stays. No point goes further than DEEP: that is less than what makes a part count as drawn anew for the notes pinned on it (tools/places/step.py).
Points only move, so the shares still count: the stored points of shapes/follow_REGION.npz move along. DRY=1 only says what it would do."""
import os, sys
import numpy as np
from scipy.spatial import cKDTree
import turn as T
from eng import Solid

DEEP, UP, BESIDE = 0.45, 0.3, 0.05  # mm: how deep PART lies under OVER's outer face at least; what stands higher over it than this lies on it; a point further beside that face's border than this is not under it


def sink(lv, part, over):
    v, mate, _, _ = T.read(lv, part)
    w, g, top = (T.S[f"{lv}/{over}__{k}"] for k in "vfo")
    g = g.astype(np.int64)
    face = Solid([(w.astype(float) * 1000, g[(top == 1)[g].all(1)])])
    _, i, at = face.near(v)
    high = ((v - at) * face.fn[i]).sum(1)  # (over the nearest place of that face; under it: below nought)
    there = (np.linalg.norm(v - at - high[:, None] * face.fn[i], axis=1) < BESIDE) & (high > -DEEP) & (high < UP)
    by = (-face.fn[i] * np.where(there, np.minimum(high + DEEP, DEEP), 0)[:, None])[mate]
    far = np.linalg.norm(by, axis=1)
    print(lv, part[4:], f"{(far > 0).sum()} of {len(v)} points go deeper under {over[4:]}, at most {far.max():.2f} mm")
    k, a = T.S[f"{lv}/{part}__v"], f"{lv}|{part}|v"
    T.N[a] = (T.N[a] + by[cKDTree(v).query(T.N[a].astype(float))[1]]).astype(T.N[a].dtype)
    T.S[f"{lv}/{part}__v"] = k + (by / 1000).astype(k.dtype)


if __name__ == "__main__":
    region, part, over = sys.argv[1], "lig." + sys.argv[2], "lig." + sys.argv[3]
    to = T.use(region)
    T.S = dict(T.S)
    for lv in ("full", "medium", "low"):
        sink(lv, part, over)
    if not os.environ.get("DRY"):
        np.savez_compressed(to, **T.N)
        np.savez_compressed(os.path.join(T.AT, region + ".npz"), **T.S)
