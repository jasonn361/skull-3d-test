import numpy as np, trimesh, glbio
from scipy.spatial import cKDTree
j,P=glbio.read_glb('/home/user/repo/models/lower_limb/lower_limb_full.glb')
np.savez('src/app_bones.npz', **{f'{k}|V':P[k]['POSITION'].astype(float) for k in ['femur_r','hip_bone_r']}, **{f'{k}|F':P[k]['indices'].reshape(-1,3) for k in ['femur_r','hip_bone_r']})
def info(nm,V,F):
    m=trimesh.Trimesh(V,F,process=True)  # merges duplicate verts
    cc=m.split(only_watertight=False)
    e=m.edges_sorted; u,c=np.unique(e,axis=0,return_counts=True)
    print(f'{nm}: tris {len(F)} verts {len(m.vertices)} watertight {m.is_watertight} euler {m.euler_number} pieces {len(cc)} boundary_edges {(c==1).sum()} nonmanifold {(c>2).sum()} bbox {m.bounds.round(4).tolist()}')
    return m
a=np.load('src/app_bones.npz'); b=np.load('src/fbx_bones.npz'); r=np.load('src/fbx_rf.npz')
mA=info('app femur',a['femur_r|V'],a['femur_r|F']); info('app hip',a['hip_bone_r|V'],a['hip_bone_r|F'])
mB=info('fbx femur',b['Femur.r|V'],b['Femur.r|F']); info('fbx hip',b['Hip bone.r|V'],b['Hip bone.r|F'])
info('fbx rectus femoris',r['Rectus femoris muscle.r|V'],r['Rectus femoris muscle.r|F'])
d,_=cKDTree(mA.vertices).query(mB.vertices); print('fbx->app femur vertex dist mm: median %.2f max %.2f'%(np.median(d)*1000,d.max()*1000))
