import numpy as np, trimesh, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from trimesh.intersections import mesh_plane
from matplotlib.collections import LineCollection
d=np.load('pre.npz'); m=trimesh.Trimesh(d['V'],d['F'],process=False)
def sl(vals,axis,out,ncols=5):
    n=len(vals); nr=int(np.ceil(n/ncols)); fig,axs=plt.subplots(nr,ncols,figsize=(4.6*ncols,4.6*nr)); axs=axs.ravel()
    for ax,v in zip(axs,vals):
        nrm={'z':[0,0,1],'x':[1,0,0],'y':[0,1,0]}[axis]; seg=mesh_plane(m,nrm,np.array(nrm)*v)
        seg=seg[:,:,{'z':[0,1],'x':[2,1],'y':[0,2]}[axis]]
        ax.add_collection(LineCollection(seg,colors='k',lw=.7)); ax.set_aspect('equal')
        if axis=='z': ax.set_xlim(-18,18); ax.set_ylim(-12,27)
        if axis=='x': ax.set_xlim(-10,26); ax.set_ylim(-12,27)
        if axis=='y': ax.set_xlim(-18,18); ax.set_ylim(-10,26)
        ax.set_title(f'{axis}={v}'); ax.grid(alpha=.3); ax.set_xticks(np.arange(*ax.get_xlim(),2),minor=True)
    plt.tight_layout(); plt.savefig(out,dpi=62); plt.close()
sl([-7,-5,-2,1,4,7,10,13,16,20],'z','raw_cor.png')
sl([0,1.5,3,5,7,9,11,13,15,15.8],'x','raw_sag.png')
sl([16,14,12,9,6,3,0,-3,-5,-8],'y','raw_ax.png')
