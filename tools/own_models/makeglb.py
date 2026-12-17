"""Viewing copy only: write lower_limb_full.glb variants with the pilot meshes in place.
Shading data (_SNORMAL, _AUX, COLOR_0) is carried over from the live full mesh by closest point
+ barycentric weights (keeps today's look, LF-5); NORMAL from the new mesh. Rectus femoris has no
live mesh: smoothed normals, open AO, distance-to-bone from the leg bones.
usage: python3 makeglb.py LEVEL OUTFILE [--rf]"""
import numpy as np, trimesh, sys, glbio
from scipy.spatial import cKDTree
j, P = glbio.read_glb('/home/user/repo/models/lower_limb/lower_limb_full.glb')
order = [n.get('extras', {}).get('part_id', n['name']) for n in j['nodes'] if 'mesh' in n]
def bary(tri, p):
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]; v0, v1, v2 = b - a, c - a, p - a
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
    den = d00 * d11 - d01 * d01; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
    return np.clip(np.c_[1 - v - w, v, w], 0, 1)
def transfer(pid, V, F):
    s = P[pid]; SV = s['POSITION'].astype(float); SF = s['indices'].reshape(-1, 3)
    src = trimesh.Trimesh(SV, SF, process=False)
    cp, _, tid = trimesh.proximity.closest_point(src, V)
    W = bary(SV[SF[tid]], cp); W /= W.sum(1, keepdims=True)
    I = lambda A: (A.astype(float)[SF[tid]] * W[:, :, None]).sum(1)
    m = trimesh.Trimesh(V, F, process=False)
    sn = I(s['_SNORMAL']); sn /= np.linalg.norm(sn, axis=1, keepdims=True)
    return dict(POSITION=V.astype(np.float32), NORMAL=m.vertex_normals.astype(np.float32), COLOR_0=np.round(I(s['COLOR_0'])).astype(np.uint16),
                _SNORMAL=sn.astype(np.float32), _AUX=I(s['_AUX']).astype(np.float32), indices=F.reshape(-1).astype(np.uint32))
def muscle(V, F, bones):
    m = trimesh.Trimesh(V, F, process=False); N = m.vertex_normals
    tree = cKDTree(V); sn = np.zeros_like(V)
    for i, nb in enumerate(tree.query_ball_point(V, 0.010)): sn[i] = N[nb].sum(0)
    sn /= np.linalg.norm(sn, axis=1, keepdims=True)
    d, _ = cKDTree(bones).query(V); aux = np.c_[np.ones(len(V)), np.ones(len(V)), np.clip(d / 0.006, 0, 1), np.ones(len(V))]
    return dict(POSITION=V.astype(np.float32), NORMAL=N.astype(np.float32), COLOR_0=np.full((len(V), 4), 65535, np.uint16),
                _SNORMAL=sn.astype(np.float32), _AUX=aux.astype(np.float32), indices=F.reshape(-1).astype(np.uint32))
if __name__ == '__main__':
    lv, out = sys.argv[1], sys.argv[2]
    parts = []
    for pid in order:
        if lv != 'live' and pid in ('femur_r', 'hip_bone_r'):
            z = np.load(f'out/{pid}_L{lv}.npz'); parts.append((pid, transfer(pid, z['V'], z['F'])))
        else:
            d = dict(P[pid]); parts.append((pid, d))
    if '--rf' in sys.argv:
        if lv == 'live':
            from build import source; s = source('rectus_femoris_r'); V, F = np.asarray(s.vertices), np.asarray(s.faces)
        else:
            z = np.load(f'out/rectus_femoris_r_L{lv}.npz'); V, F = z['V'], z['F']
        bones = np.vstack([d['POSITION'] for _, d in parts])
        parts.append(('rectus_femoris_r', muscle(V, F, bones)))
    glbio.write_glb(out, parts, material_name='bone')
    print(out, sum(len(d['indices']) // 3 for _, d in parts), 'triangles')
