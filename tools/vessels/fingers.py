"""The lanes of a finger: where its nerves and vessels run, read off the finger's own cross sections.

On either side of the flexor tendons run a palmar digital nerve, artery and vein, towards the back a smaller nerve, artery
and vein. In the palm the arteries lie in front of the nerves; in the fingers it is the other way round, the nerve lies in
front of its artery (Gray's, through Wikipedia: "Proper palmar digital nerves of median nerve", "Proper palmar digital
arteries"; eMedicine: "Hand Anatomy"). Z-Anatomy has the two now in one order and now in the other, up to a centimetre
apart, so the routes of the nerves (tools/nerves/routes_arm.py) and of the vessels (routes_arm.py) both take their fingers
from here.

lane(digit, side, what) -> way points from the base of the finger to its tip, for planes.py (ROUTES, DRAWN).
   digit 1 (thumb) to 5, side 'radial' | 'ulnar', what: a key of LANES; first, last: which of the stations to use, counted
   from the base of the finger (STATIONS, THUMB).
A cut is made square to the bone at every station; the way point lies LANES[what] from the middle of the flexor tendon or of
the bone (towards the palm) and from the side of the bone (outwards). The breadth of the bone and the height of the tendon
are evened out along the finger, since nerve and vessels run straight past the thick ends of the bones; in the finger tip
they draw together towards the narrow end of the last bone."""
import functools, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surf import FILES, Model  # noqa: E402

LANES = {                       # (what its height is counted from: the flexor tendon or the bone; mm in front of the middle of it;
    'nerve': ('tendon', 0.2, 0.3),                                                                  # mm out from the side of the bone)
    'artery': ('tendon', -2.6, 1.0),
    'vein': ('tendon', 2.0, -1.6),                                     # (under the skin of the palm side)
    'dorsal artery': ('bone', -1.8, 0.7),
    'dorsal nerve': ('bone', -3.6, 0.5),
    'dorsal vein': ('bone', 0.0, 2.1),
}
# phalanx -> how far down its length the cuts are made
STATIONS = [('proximal', (.10, .35, .60, .85)), ('middle', (.15, .50, .85)), ('distal', (.20, .55))]
THUMB = [('proximal', (.10, .35, .60, .85)), ('distal', (.15, .45, .70))]


@functools.lru_cache(None)
def models():
    f = FILES['upper_limb']
    return Model(f['bones']), Model(f['soft'][:1])


def cut(mesh, at, normal):
    s = mesh.section(plane_origin=at, plane_normal=normal)
    return [] if s is None else [np.asarray(d)[:-1] for d in s.discrete]


@functools.lru_cache(None)
def stations(digit):
    """For every cut: the middle of the bone, the directions to the palm and to the little finger, how far the bone reaches to
    the thumb's side and to the little finger's, and how far in front of its middle the flexor tendon lies (metres)."""
    bones, muscles = models()
    tendon = muscles.mesh('flexor_pollicis_longus' if digit == 1 else 'flexor_digitorum_profundus')
    out, palm = [], None
    for phalanx, at in (THUMB if digit == 1 else STATIONS):
        bone = bones.mesh(f'{phalanx}_phalanx_hand_{digit}')
        v = np.asarray(bone.vertices)
        mid = v.mean(axis=0)
        u = np.linalg.svd(v - mid, full_matrices=False)[2][0]
        u *= -np.sign(u[1])                                            # (to the finger tip)
        t = (v - mid) @ u
        for a in at:
            p = mid + u * (t.min() + a * (t.max() - t.min()))
            ring = max(cut(bone, p, u), key=len)
            c = ring.mean(axis=0)
            near = [r.mean(axis=0) for r in cut(tendon, p, u) if np.linalg.norm(r.mean(axis=0) - c) < 0.012]
            tip = not near                                             # (beyond the tendon's end: the palm of the cut before)
            to = palm if tip else min(near, key=lambda q: np.linalg.norm(q - c)) - c
            q = to - (to @ u) * u
            high = out[-1]['high'] if tip else float(np.linalg.norm(q))
            q /= np.linalg.norm(q)
            palm, side = q, np.cross(u, q)
            side *= np.sign(side[0])
            e = (ring - c) @ side
            out.append({'at': c, 'palm': q, 'side': side, 'radial': float(-e.min()), 'ulnar': float(e.max()), 'high': high, 'tip': phalanx == 'distal'})
    s = np.concatenate([[0], np.cumsum([np.linalg.norm(b['at'] - a['at']) for a, b in zip(out, out[1:])])])
    for key in ('radial', 'ulnar', 'high'):                            # (a straight line along the finger)
        fit = np.polyval(np.polyfit(s, [o[key] for o in out], 1), s)
        for o, x in zip(out, fit):
            o[key] = min(float(x), o[key] + 0.0015) if o['tip'] else float(x)
    return out


def lane(digit, side, what, first=0, last=None):
    base, front, off = LANES[what]
    out = []
    for o in stations(digit)[first:last]:
        high = front / 1000 + (o['high'] if base == 'tendon' else 0)
        p = o['at'] + o['palm'] * high + o['side'] * (o[side] + off / 1000) * (1 if side == 'ulnar' else -1)
        out.append(tuple(np.round(p, 4).tolist()))
    return out
