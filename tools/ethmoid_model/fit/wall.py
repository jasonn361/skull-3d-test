import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from tools import *
res=0.5; zr=(30,80); yr=(1565,1605)
nz=int((zr[1]-zr[0])/res); ny=int((yr[1]-yr[0])/res)
G=np.full((ny,nz),-np.inf); Wn=np.zeros((ny,nz),int)
names=['frontal_bone','sphenoid_bone','maxilla_l','lacrimal_bone_l','palatine_bone_l']
for k,n in enumerate(names):
    o=nb(n); p=o.pts; ok=(p[:,0]>6)&(p[:,0]<24)&(o.pn[:,0]>0.25)
    p=p[ok]; iz=((p[:,2]-zr[0])/res).astype(int); iy=((p[:,1]-yr[0])/res).astype(int)
    ok=(iz>=0)&(iz<nz)&(iy>=0)&(iy<ny); 
    g=np.full((ny,nz),-np.inf); np.maximum.at(g,(iy[ok],iz[ok]),p[ok,0])
    upd=g>G; G[upd]=g[upd]; Wn[upd]=k+1
np.savez('wall_raw.npz',G=G,W=Wn)
fig,axs=plt.subplots(1,2,figsize=(18,7))
ext=(zr[0],zr[1],yr[0],yr[1])
im=axs[0].imshow(np.where(np.isfinite(G),G,np.nan),origin='lower',extent=ext,cmap='turbo',vmin=8,vmax=22); plt.colorbar(im,ax=axs[0]); axs[0].set_title('x of lateral-facing surface (max), left; (z,y)')
axs[1].imshow(Wn,origin='lower',extent=ext,cmap='tab10'); axs[1].set_title('which bone: 1 frontal 2 sphenoid 3 maxilla 4 lacrimal 5 palatine')
for a in axs: a.grid(alpha=.4); a.set_xticks(np.arange(30,81,2),minor=True)
plt.tight_layout(); plt.savefig('wall.png',dpi=70)
