"""The tubes that nerves and vessels are drawn as, round their middle lines (as tools/nerves/build_paths.py makes them).

    python tools/vessels/tubes.py WORK          # the tubes of finished lines: WORK/lines.json -> WORK/raw.npz
    LAYER=vessel REGION=upper_limb NO_PREVIEW=1 sh tools/muscles/run_all.sh /tmp/za/Z-Anatomy/Startup.blend WORK     # the models
build_paths.py makes them itself. The first command is for lines that were corrected after it (off_ligaments.py): relay.py lays the
rings of the models on them as they are, a model built again has its rings where the new line bends."""
import json
import os
import sys

import numpy as np

TURN = np.cos(np.radians(12))   # a bend gets a ring after so much of a turn


def resample(a):
    pts, way = [a[0]], np.gradient(a[:, :3], axis=0) if len(a) > 1 else a[:, :3]
    way = way / np.maximum(np.linalg.norm(way, axis=1), 1e-12)[:, None]
    last = 0
    for i, p in enumerate(a[1:], 1):
        step, far = float(np.clip(3 * p[3], 0.0015, 0.005)), np.linalg.norm(p[:3] - pts[-1][:3])
        if far >= step or far >= max(0.0006, 0.6 * p[3]) and way[last] @ way[i] < TURN:
            pts.append(p)
            last = i
    if np.linalg.norm(a[-1][:3] - pts[-1][:3]) > 1e-6:
        if len(pts) > 1 and np.linalg.norm(a[-1][:3] - pts[-1][:3]) < 0.0008:
            pts[-1] = a[-1]
        else:
            pts.append(a[-1])
    out = [pts[0]]   # long straight gaps get in-between rings (every <= 6 mm), so landmarks can be painted along them
    for p, q in zip(pts[:-1], pts[1:]):
        n = int(np.ceil(np.linalg.norm(q[:3] - p[:3]) / 0.006))
        out += [(1 - t) * p + t * q for t in np.linspace(0, 1, max(n, 1) + 1)[1:]]
    return np.array(out)


def tube(a):
    a = resample(np.asarray(a, float))
    P, R = a[:, :3], a[:, 3]
    if len(P) < 2:
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    sides = 8 if R.max() < 0.001 else 12 if R.max() < 0.003 else 16     # (rounder where the vessel is wide)
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-12)[:, None]
    ref = np.array([0, 0, 1.0]) if abs(T[0] @ [0, 0, 1]) < 0.9 else np.array([1.0, 0, 0])
    N = [np.cross(T[0], ref)]
    N[0] /= np.linalg.norm(N[0])
    for i in range(1, len(P)):   # parallel transport
        n = N[-1] - (N[-1] @ T[i]) * T[i]
        N.append(n / max(np.linalg.norm(n), 1e-12))
    N = np.array(N)
    B = np.cross(T, N)
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    V = (P[:, None, :] + R[:, None, None] * (np.cos(ang)[None, :, None] * N[:, None, :] + np.sin(ang)[None, :, None] * B[:, None, :])).reshape(-1, 3)
    F = []
    for i in range(len(P) - 1):
        for j in range(sides):
            a0, a1 = i * sides + j, i * sides + (j + 1) % sides
            b0, b1 = a0 + sides, a1 + sides
            F += [[a0, b1, b0], [a0, a1, b1]]
    c0, c1 = len(V), len(V) + 1   # caps
    V = np.vstack([V, P[0], P[-1]])
    last = (len(P) - 1) * sides
    for j in range(sides):
        F.append([c0, (j + 1) % sides, j])
        F.append([c1, last + j, last + (j + 1) % sides])
    return V, np.array(F, int)


def main(work):
    raw = {}
    for part, pieces in json.load(open(os.path.join(work, 'lines.json'))).items():
        vs, fs, off = [], [], 0
        for lines in pieces.values():
            for line in lines:
                v, f = tube(line)
                vs.append(v)
                fs.append(f + off)
                off += len(v)
        raw[part + '__v'] = np.concatenate(vs)
        raw[part + '__f'] = np.concatenate(fs).astype(np.int32)
    np.savez_compressed(os.path.join(work, 'raw.npz'), **raw)
    print('parts', len(raw) // 2, 'triangles', sum(len(f) for k, f in raw.items() if k.endswith('__f')), '->', work)


if __name__ == '__main__':
    main(sys.argv[1])
