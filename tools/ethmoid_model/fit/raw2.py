import numpy as np, trimesh, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d=np.load('pre.npz'); P=d['V']; F=d['F']
m=trimesh.Trimesh(P,F,process=False); C=m.triangles_center; N=m.face_normals; A=m.area_faces
# lateral-most surface map: for (z,y) grid, max x of face centers
fig,axs=plt.subplots(2,3,figsize=(20,12))
def envmap(ax,a,b,c,sign,title,rng,res=0.4):
    # max of sign*C[:,c] over grid (a,b)
    ia=((C[:,a]-rng[0])/res).astype(int); ib=((C[:,b]-rng[2])/res).astype(int)
    na=int((rng[1]-rng[0])/res)+1; nb=int((rng[3]-rng[2])/res)+1
    G=np.full((nb,na),-np.inf); ok=(ia>=0)&(ia<na)&(ib>=0)&(ib<nb)
    np.maximum.at(G,(ib[ok],ia[ok]),sign*C[ok,c]); G[~np.isfinite(G)]=np.nan
    im=ax.imshow(sign*G,origin='lower',extent=rng,cmap='viridis'); plt.colorbar(im,ax=ax); ax.set_title(title); ax.grid(alpha=.3)
    return G
envmap(axs[0,0],2,1,0,1,'max x (lateral envelope, left) over (z,y)',(-10,26,-11,27))
envmap(axs[0,1],0,2,1,1,'max y (top envelope) over (x,z)',(-17,17,-10,26))
envmap(axs[0,2],0,2,1,-1,'min y (bottom envelope) over (x,z)',(-17,17,-10,26))
envmap(axs[1,0],0,1,2,-1,'min z (posterior envelope) over (x,y)',(-17,17,-11,27))
envmap(axs[1,1],0,1,2,1,'max z (anterior envelope) over (x,y)',(-17,17,-11,27))
# midline: perp plate thickness: faces with |x|<1.2
sel=np.abs(C[:,0])<0.8
axs[1,2].scatter(C[sel,2],C[sel,1],s=.2,c=C[sel,0]); axs[1,2].set_aspect('equal'); axs[1,2].set_title('faces |x|<0.8 (midline plate) z,y'); axs[1,2].grid(alpha=.3)
plt.tight_layout(); plt.savefig('raw_env.png',dpi=65)
