"""Arm nerves (brachial plexus), right side: what build_paths.py draws on top of Z-Anatomy's curves.

Z-Anatomy has the roots, the three trunks and their six divisions, the posterior cord and every branch, but it lets the
lateral and medial cords shrink to a point behind the clavicle, where the divisions, the lateral pectoral, median, ulnar,
axillary and medial cutaneous nerves all start; the median nerve has no medial root and the musculocutaneous nerve
starts loose in the arm. Textbook course (Y Hà Nội "Thần kinh chi trên" 1.1-1.2, 6; Gray's Anatomy 1918 "The brachial
plexus"; TeachMeAnatomy "The brachial plexus"): the cords run through the axilla behind pectoralis minor, named for
their place round the axillary artery, and give their terminal branches at its lower border; the two roots of the median
nerve join in front of the artery; the musculocutaneous nerve leaves the lateral cord there and pierces coracobrachialis.

So, on Z-Anatomy's own lines (they follow the artery):
  lateral cord  = the median nerve's line from the cords' point to where it leaves the back of pectoralis minor
  medial cord   = the ulnar nerve's line from the cords' point to the same level, where the medial cutaneous nerve of
                  the forearm starts in Z-Anatomy
  median nerve  = the rest of its line (its lateral root, then the nerve) + a built medial root, from the end of the
                  medial cord across the front of the artery to the median line 15-20 mm lower
  ulnar nerve   = the rest of its line from the end of the medial cord
  musculocutaneous = built from the end of the lateral cord through the middle of coracobrachialis to Z-Anatomy's line
  axillary      = from the end of the posterior cord, then Z-Anatomy's line past the subscapularis
  medial pectoral = from the medial cord, between artery and vein, to Z-Anatomy's branch into pectoralis minor (its
                  own Z-Anatomy start lies on the lower trunk)
The cords keep the trunks' thickness (Z-Anatomy 3 mm); the median and ulnar nerves get theirs from two ultrasound
studies (build_paths.PROFILE_ARM)."""
import json, os
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
LMK = {l['id']: {'p': np.array(l['p'], float), 'n': np.array(l.get('n', [0, 0, 0]), float)}
       for l in json.load(open(os.path.join(ROOT, 'models/upper_limb/landmarks.json')))['landmarks']}

T_CORD = 0.0015   # Z-Anatomy's radius of the trunks and divisions


def first_behind(a, mesh):
    """Index of the last point of line a that has the muscle in front of it (a +z ray hits it)."""
    hit = mesh.ray.intersects_any(a[:, :3], np.tile([0, 0, 1.0], (len(a), 1)))
    idx = np.nonzero(hit)[0]
    return int(idx[-1]) if len(idx) else 0


def built(za, H, MUS):
    """H: build_paths (spline, with_r, profiled). Returns {id: [lines]}."""
    longest = lambda n: np.array(max(za[n]['lines'], key=len), float)
    med = H.profiled('Median nerve.r', longest('Median nerve.r'), 0)
    uln = H.profiled('Ulnar nerve.r', longest('Ulnar nerve.r'), 0)
    pmin, cb = MUS['muscle.pectoralis_minor_r'], MUS['muscle.coracobrachialis_r']
    out = {}
    # lateral cord: the median line to the lower border of pectoralis minor
    i_l = first_behind(med, pmin) + 1
    lat = med[:i_l + 1].copy()
    lat[:, 3] = np.linspace(T_CORD, max(T_CORD, med[i_l, 3]), len(lat))
    out['lateral_cord'] = [lat]
    # medial cord: the ulnar line to where the medial cutaneous nerve of the forearm starts
    mabc0 = np.array(za['Medial antebrachial cutaneous nerve.r']['lines'][0][0][:3])
    i_m = int(np.argmin(np.linalg.norm(uln[:, :3] - mabc0, axis=1)))
    medc = uln[:i_m + 1].copy()
    medc[:, 3] = np.linspace(T_CORD, max(T_CORD, uln[i_m, 3]), len(medc))
    out['medial_cord'] = [medc]
    # median nerve: lateral root + nerve (rest of its line) and the medial root
    rest = med[i_l:]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rest[:, :3], axis=0), axis=1))])
    j = int(np.argmin(np.abs(s - 0.018)))          # where the roots join: ~18 mm below the lateral cord's end
    a, b = medc[-1, :3], rest[j, :3]
    mid = (a + b) / 2 + np.array([0, 0, 0.004])    # across the front of the axillary artery
    root = H.with_r(H.spline([a, mid, b], step=0.0015), float(rest[j, 3]) * 0.75)
    lr = rest[:j + 1].copy()
    lr[:, 3] = np.linspace(lat[-1, 3], rest[j, 3], len(lr))
    out['median_lateral_root'] = [lr]
    out['median'] = [rest[j:]]
    out['median_medial_root'] = [root]
    # ulnar nerve: the rest of its line; at the elbow it lies in the groove for the ulnar nerve behind the medial
    # epicondyle (Y Hà Nội 3.2; TeachMeAnatomy "The ulnar nerve"), where Z-Anatomy's line passes ~15 mm off, at the
    # epicondyle's tip: drawn into the groove, 2.5 mm off the bone, blending back over 25 mm each way
    ul = uln[i_m:].copy()
    g = LMK['humerus.ulnar_nerve_groove']
    target = g['p'] + g['n'] * 0.0025
    sa = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ul[:, :3], axis=0), axis=1))])
    k0 = int(np.argmin(np.linalg.norm(ul[:, :3] - target, axis=1)))
    w = np.exp(-0.5 * ((sa - sa[k0]) / 0.012) ** 2)
    ul[:, :3] += w[:, None] * (target - ul[k0, :3])
    out['ulnar'] = [ul]
    # musculocutaneous: from the lateral cord's end through the middle of coracobrachialis to Z-Anatomy's line
    mc = longest('Musculocutaneous nerve.r')
    cv = np.asarray(cb.vertices)
    mids = []
    for y in (lat[-1, 1] - 0.025, mc[0, 1] + 0.012):
        m = np.abs(cv[:, 1] - y) < 0.004
        mids.append(cv[m].mean(0))
    path = H.spline([lat[-1, :3], *mids, mc[0, :3], mc[min(3, len(mc) - 1), :3]], step=0.002)[:-1]
    out['musculocutaneous'] = [np.vstack([H.with_r(path, float(mc[0, 3])), mc[1:]])]
    out['musculocutaneous'] += [np.asarray(l, float) for l in za['Musculocutaneous nerve.r']['lines'] if len(l) > 1 and l is not max(za['Musculocutaneous nerve.r']['lines'], key=len)]
    # axillary: from the end of the posterior cord
    pc = np.array(za['Posterior cord of brachial plexus.r']['lines'][0], float)
    ax_lines = [np.array(l, float) for l in za['Axillary nerve.r']['lines'] if len(l) > 1]
    ax = max(ax_lines, key=len)
    k = int(np.argmin(np.linalg.norm(ax[:, :3] - pc[-1, :3], axis=1)))
    k = max(k, 1)
    start = H.with_r(H.spline([pc[-1, :3], ax[k + 1, :3], ax[k + 2, :3]], step=0.0015)[:-1], float(ax[k, 3]))
    out['axillary'] = [np.vstack([start, ax[k + 2:]])] + [l for l in ax_lines if l is not ax]
    # medial pectoral: from the medial cord, a third of the way along, forward to Z-Anatomy's branch into pectoralis minor
    mp = [np.array(l, float) for l in za['Medial pectoral nerve.r']['lines'] if len(l) > 1]
    into = min(mp, key=lambda l: l[0, 1])                        # the branch that starts lower: into pectoralis minor
    other = max(mp, key=lambda l: l[0, 1])                       # the one Z-Anatomy starts on the lower trunk
    c0 = medc[len(medc) // 3, :3]
    stem = H.with_r(H.spline([c0, (c0 + into[0, :3]) / 2 + np.array([0, 0, 0.004]), into[0, :3]], step=0.0015), float(into[0, 3]))
    keep = other[other[:, 1] < c0[1] - 0.005]
    lines = [np.vstack([stem[:-1], into])]
    if len(keep) > 2:
        lines.append(np.vstack([H.with_r(H.spline([into[0, :3], keep[0, :3]], step=0.0015)[:-1], float(keep[0, 3])), keep]))
    out['medial_pectoral'] = lines
    return out
