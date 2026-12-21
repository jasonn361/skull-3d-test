"""Fit a joint's turning point so its bones do not run into each other (2026-12-19, tools/motions/clip_check.py).

A joint's pivot was taken from landmarks (a contact point, a sphere fit). Where turning about it drives one bone
into the other (the talus into the tibia, the atlas into the axis), the true axis lies elsewhere: the surfaces of a
joint stay congruent about its real axis. This searches the plane across the axis (+-R mm, 0.5 mm steps, then finer)
for the point about which the joint's played turns (each motion at its start and end, and halfway) give the least
overlap beyond what the bones have at rest, keeping the axis itself.

usage: python3 tools/motions/fit_pivots.py LAYER JOINT [JOINT ...]   (prints the fitted point; --write puts it into
the layer's motions.json and, where the joint is there too, content/joints.json, on the joint and its motions)
"""
import json, os, sys
import numpy as np, trimesh
sys.path.insert(0, os.path.dirname(__file__))
import clip_check as C

R = float(os.environ.get('R', '0.008'))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    write = '--write' in sys.argv
    layer, joints = args[0], args[1:]
    path = os.path.join(C.ROOT, 'content', layer, 'motions.json')
    data = json.load(open(path))
    bones = C.load_bones(); probe = C.Probe(bones)
    I = np.eye(4)
    for jid in joints:
        j = data['joints'][jid]
        ms = [m for m in data['motions'].values() if m.get('joint') == jid and not m.get('slide') and m.get('kind') != 'contract']
        movers = set(b for m in ms for b in (m.get('moving') or j.get('moving') or []))
        movers &= set(bones)
        # the bones near the joint that do not move with it
        p0 = np.asarray(j['pivot'], float)
        near = [b for b in bones if b not in movers and np.linalg.norm(np.clip(p0, *bones[b].bounds) - p0) < 0.05]
        # the joint's own surfaces: a moving bone and a still one within 3 mm of each other at rest
        pairs = [(a, b) for a in movers for b in near
                 if np.linalg.norm(np.clip(p0, *bones[a].bounds) - p0) < 0.05 and probe.near(a, b, 0.003)]
        print(jid, 'pairs', pairs, flush=True)
        rest = {pr: probe.depth(pr[0], I, pr[1], I) for pr in pairs}
        ax = np.asarray(j['axis'], float); ax /= np.linalg.norm(ax)
        u = np.cross(ax, [1, 0, 0] if abs(ax[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(ax, u)

        def cost(p):
            worst = 0
            for m in ms:
                axis = m.get('axis') or j['axis']
                for t in (0, 0.5, 1):
                    at = m.get('from', 0) + (m.get('to', 0) - m.get('from', 0)) * t
                    if abs(at) < 1e-6: continue
                    M = C.rot(p, axis, at)
                    for a, b in pairs:
                        worst = max(worst, probe.depth(a, M, b, I) - rest[(a, b)])
            return worst

        base = cost(p0)
        best = (base, 0.0, 0.0)
        for step, span in ((0.002, R), (0.0005, 0.002)):
            c0 = best
            for x in np.arange(-span, span + 1e-9, step):
                for y in np.arange(-span, span + 1e-9, step):
                    p = p0 + u * (c0[1] + x) + v * (c0[2] + y)
                    c = cost(p)
                    # the least overlap; among equal ones, the point nearest the landmark one
                    if c < best[0] - 1e-5 or (abs(c - best[0]) <= 1e-5 and np.hypot(c0[1] + x, c0[2] + y) < np.hypot(best[1], best[2])):
                        best = (c, c0[1] + x, c0[2] + y)
        p = p0 + u * best[1] + v * best[2]
        print('%s: %.1f mm -> %.1f mm, moved %.1f mm, pivot %s' % (jid, base * 1000, best[0] * 1000,
              np.hypot(best[1], best[2]) * 1000, np.round(p, 5).tolist()))
        if write:
            P = [round(float(x), 5) for x in p]
            for f in [path, os.path.join(C.ROOT, 'content', 'joints.json')]:
                d = json.load(open(f))
                if jid not in d.get('joints', {}): continue
                d['joints'][jid]['pivot'] = P
                for m in d['motions'].values():
                    if m.get('joint') == jid and m.get('pivot') is not None: m['pivot'] = P
                json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
