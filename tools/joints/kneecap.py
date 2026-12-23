"""The kneecap's way when the knee bends (2026-12-22: it hung 14 mm off the femur at 80 degrees, because it went with the shin
as one piece).

In life it glides round the end of the femur in its groove, held to the shin by its ligament: its middle goes along a circle
in one plane (Iranpour et al., J Orthop Res 2010: "circular and uniplanar"), about a line close to the one through the
epicondyles (Coughlin et al. 2003, in the review PMC6451817), and it turns less far than the shin (60 to 70 % in that review,
some 10 % more in earlier ones). Its ligament grows some 6 mm up to 30 degrees and then keeps its length (DeFrate et al. 2007,
PMC1945121: 49.9 to 56.0 mm).

So: one turn about a line parallel to the knee's own, SHARE as far as the knee; the line's place is fitted to the models:
the kneecap stays as far from the femur as at rest (2 mm: the models have no cartilage) and its ligament as long.
build.py takes SHARE and CENTRE from here.

python3 tools/joints/kneecap.py         the fit's numbers, step by step; last line KNEECAP: PASS|FAIL
python3 tools/joints/kneecap.py --fit   finds CENTRE anew (after a change of the models), about a minute"""
import sys
import numpy as np
from geom import V, landmark, mark_points, parts, unit

SHARE = 0.75
CENTRE = (0.0112, 0.0009)   # metres above and in front of the knee's own line
END = 80                    # as far as the knee is bent (build.py)


def knee():
    a, b = landmark('femur.medial_epicondyle'), landmark('femur.lateral_epicondyle')
    return (a + b) / 2, unit(a - b)


def centre(at=CENTRE):
    p, _ = knee()
    return p + np.array([0.0, at[0], at[1]])


def _tools():
    import trimesh
    from scipy.spatial import cKDTree
    P = parts()
    fem = trimesh.Trimesh(P['femur_r']['v'], P['femur_r']['f'], process=True)
    pat = trimesh.Trimesh(P['patella_r']['v'], P['patella_r']['f'], process=True)
    p, ax = knee()
    s = trimesh.sample.sample_surface(fem, 200000, seed=1)[0]
    tree = cKDTree(s[np.linalg.norm(s - p, axis=1) < 0.08])
    pts = np.vstack([pat.vertices, trimesh.sample.sample_surface(pat, 2500, seed=2)[0]])
    low = V('patella_r')[np.argsort(V('patella_r')[:, 1])[:15]].mean(0)
    tub = mark_points('tibia.tibial_tuberosity', 'tibia_r')
    top = tub[np.argsort(-tub[:, 1])[:10]].mean(0)
    turn = lambda c, deg, q: trimesh.transform_points(np.atleast_2d(q), trimesh.transformations.rotation_matrix(np.radians(deg), ax, c))
    long0 = np.linalg.norm(low - top)

    def at(c, share, deg):
        """at this bend of the knee: the kneecap's distance from the femur (minus: inside it), the ligament's growth (mm)"""
        q = turn(c, share * deg, pts)
        d = tree.query(q)[0]
        near = d.argsort()[:60]
        g = np.where(fem.contains(q[near]), -d[near], d[near]).min()
        return g * 1000, (np.linalg.norm(turn(c, share * deg, low) - turn(p, deg, top)) - long0) * 1000
    return at


def fit():
    from scipy.optimize import minimize
    at = _tools()

    def bad(x):
        e = 0
        for deg in (15, 30, 45, 60, END):
            g, l = at(centre(x), SHARE, deg)
            e += 4 * max(0, 1.4 - g) ** 2 + max(0, g - 2.6) ** 2 + 0.5 * (max(0, l - 6) ** 2 + max(0, -1 - l) ** 2)
        return e
    x0 = np.array(CENTRE)
    r = minimize(bad, x0, method='Nelder-Mead', options={'maxiter': 60, 'xatol': 1e-4, 'fatol': 1e-2, 'initial_simplex': [x0, x0 + [.004, 0], x0 + [0, .004]]})
    print('CENTRE = (%.4f, %.4f)   misfit %.2f' % (*r.x, r.fun))


def main():
    if '--fit' in sys.argv: return fit()
    at, ok = _tools(), True
    for deg in range(0, END + 1, 10):
        g, l = at(centre(), SHARE, deg)
        ok &= 1.0 <= g <= 3.5 and -1.5 <= l <= 7
        print('knee bent %2d: the kneecap turned %4.1f, %.1f mm from the femur, its ligament %+.1f mm' % (deg, deg * SHARE, g, l))
    print('KNEECAP:', 'PASS' if ok else 'FAIL')
    sys.exit(not ok)


if __name__ == '__main__':
    main()
