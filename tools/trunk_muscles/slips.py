"""Semispinalis capitis' lower origin slips (T2-T6), which the BodyParts3D muscle stops short of.

Sources agree it arises from the transverse processes of C7 to T6 (TeachMeAnatomy; Wikipedia: "upper six or
seven thoracic and the seventh cervical") by tendinous slips that run up and medially to join the belly.
BodyParts3D's model reaches only C7-T1, so each slip from T2-T6 is drawn as a flat tendon from the
transverse-process tip to the lower lateral edge of the belly, pushed back (posterior) until it clears the
vertebrae, ribs and the deeper muscles it lies on (semispinalis thoracis/cervicis, multifidus, rotatores, levatores
costarum, spinalis), widening as it joins the belly. Coordinates: Blender world metres, +Y posterior, +Z up."""
import numpy as np
from scipy.spatial import cKDTree

DEEP = ['Semispinalis thoracis muscle', 'Semispinalis colli muscle', 'Multifidus thoracis muscle', 'Rotatores',
        'Levatores breves costarum', 'Levatores longi costarum', 'Spinalis thoracis muscle', 'Interspinales thoracis muscles']


def bez(p0, c, p1, n=28):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t ** 2 * p1


def tube(path, w0, w1, h0, h1, sides=12, phase=0.0):
    n = len(path); V, F = [], []
    t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    for i in range(n):
        s = i / (n - 1); w = w0 + (w1 - w0) * s ** 1.5; h = h0 + (h1 - h0) * s ** 1.5
        a = np.array([0, 1.0, 0]); a -= t[i] * (a @ t[i]); a /= np.linalg.norm(a)   # thickness: front-back
        b = np.cross(t[i], a)                                                         # width: side to side
        for k in range(sides):
            th = 2 * np.pi * k / sides + phase
            V.append(path[i] + b * w * np.cos(th) + a * h * np.sin(th))
    for i in range(n - 1):
        for k in range(sides):
            a0, a1 = i * sides + k, i * sides + (k + 1) % sides
            F += [[a0, a1 + sides, a0 + sides], [a0, a1, a1 + sides]]
    V = np.array(V); c0, c1 = len(V), len(V) + 1
    V = np.vstack([V, path[0], path[-1]])
    for k in range(sides):
        F += [[c0, (k + 1) % sides, k], [c1, (n - 1) * sides + k, (n - 1) * sides + (k + 1) % sides]]
    return V, np.array(F)


def build(world, side, belly):
    """world(name) -> vertices; belly = semispinalis capitis vertices (same side). Returns (V, F) of the slips."""
    sgn = -1 if side == 'r' else 1     # Blender: anatomical right = -X
    RIBS = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh']
    obst = np.vstack([world(f'Vertebra T{i}') for i in range(1, 8)] + [world(f'{r} rib.{side}') for r in RIBS] +
                     [world(f'{m}.{side}') for m in DEEP])
    kd = cKDTree(obst)
    lo = belly[belly[:, 2] < belly[:, 2].min() + 0.03]
    Vs, Fs, off, rep = [], [], 0, {}
    for k in range(2, 7):
        b = world(f'Vertebra T{k}'); sb = b[b[:, 0] * sgn > 0]
        tip = sb[np.argmax(sb[:, 0] * sgn)]
        near = sb[np.linalg.norm(sb - tip, axis=1) < 0.008]
        p0 = np.array([tip[0] - sgn * 0.003, near[:, 1].max() + 0.0015, tip[2]])     # back of the tip
        zk = belly[:, 2].min() + 0.004 + 0.005 * (k - 2)
        ring = lo[np.abs(lo[:, 2] - zk) < 0.003]
        edge = ring[np.argmax(ring[:, 0] * sgn)]                                       # lower lateral edge
        p1 = edge + (ring.mean(0) - edge) * 0.25                                       # a little into the belly
        c = (p0 + p1) / 2 + np.array([0, 0.006, 0])
        path = bez(p0, c, p1)
        for _ in range(60):                                                           # clear the deep layer
            d, i = kd.query(path); need = 0.0028 - d
            bad = (need > 0) & (np.arange(len(path)) > 0) & (np.arange(len(path)) < len(path) - 4)
            if not bad.any(): break
            path[bad, 1] += 0.0006
            path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4                  # keep it smooth
        V, F = tube(path, 0.0022, 0.0045, 0.0009, 0.0022)
        Vs.append(V); Fs.append(F + off); off += len(V)
        rep[f'T{k}'] = {'from': p0.round(4).tolist(), 'to': p1.round(4).tolist(), 'clearance_mm': round(float(kd.query(path[1:-4])[0].min() * 1000), 1)}
    return np.vstack(Vs), np.vstack(Fs), rep
