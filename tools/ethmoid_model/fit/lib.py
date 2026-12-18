import numpy as np, trimesh, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from trimesh.intersections import mesh_plane
from matplotlib.collections import LineCollection
ZA='/home/user/work/za_mesh/'
NB=['frontal_bone','sphenoid_bone','maxilla_l','maxilla_r','lacrimal_bone_l','lacrimal_bone_r','nasal_bone_l','nasal_bone_r','palatine_bone_l','palatine_bone_r','vomer','inferior_nasal_concha_l','inferior_nasal_concha_r','zygomatic_bone_l','zygomatic_bone_r']
COL={'frontal_bone':'tab:blue','sphenoid_bone':'tab:green','maxilla_l':'tab:orange','maxilla_r':'tab:orange','lacrimal_bone_l':'m','lacrimal_bone_r':'m','nasal_bone_l':'c','nasal_bone_r':'c','palatine_bone_l':'tab:brown','palatine_bone_r':'tab:brown','vomer':'tab:olive','inferior_nasal_concha_l':'tab:pink','inferior_nasal_concha_r':'tab:pink','zygomatic_bone_l':'gray','zygomatic_bone_r':'gray','ethmoid_bone':'0.6'}
def load(n):
    d=np.load(n if n.endswith('.npz') else ZA+n+'.npz'); return trimesh.Trimesh(d['V'],d['F'],process=False)
_c={}
def app(n):
    if n not in _c: _c[n]=load('app_'+n)
    return _c[n]
def slices(extra, vals, axis, out, xl=None, yl=None, nb=NB, old=False, ncols=None, size=5.5, lw=.9):
    """extra: list of (mesh,color). axis 'x','y','z'; vals in mm."""
    n=len(vals); ncols=ncols or min(n,4); nr=int(np.ceil(n/ncols))
    fig,axs=plt.subplots(nr,ncols,figsize=(size*ncols,size*nr)); axs=np.atleast_1d(axs).ravel()
    items=[(app(k),COL[k],k) for k in nb]
    if old: items.append((app('ethmoid_bone'),COL['ethmoid_bone'],'old'))
    items+= [(m,c,'new') for m,c in extra]
    for ax,v in zip(axs,vals):
        nrm={'z':[0,0,1],'x':[1,0,0],'y':[0,1,0]}[axis]; o=np.array(nrm)*v/1000.
        for m,c,_ in items:
            seg=mesh_plane(m,nrm,o)
            if len(seg)==0: continue
            if axis=='z': seg=seg[:,:,[0,1]]
            elif axis=='x': seg=seg[:,:,[2,1]]
            else: seg=seg[:,:,[0,2]]
            ax.add_collection(LineCollection(seg*1000,colors=c,lw=lw*(1.3 if _=='new' else 1)))
        ax.set_aspect('equal'); ax.autoscale()
        if xl: ax.set_xlim(*xl)
        if yl: ax.set_ylim(*yl)
        ax.set_title(f'{axis}={v:.0f} mm'); ax.grid(alpha=.3)
    seen={}
    for m,c,k in items: seen.setdefault(k.replace('_l','').replace('_r',''),c)
    fig.legend([plt.Line2D([],[],color=c) for c in seen.values()],list(seen.keys()),loc='lower center',ncol=6,fontsize=8)
    plt.tight_layout(rect=[0,.05,1,1]); plt.savefig(out,dpi=75); plt.close()
