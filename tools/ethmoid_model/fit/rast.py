import numpy as np
VIEWS={ # rows: screen right, screen up, toward viewer  (app coords: +Y up, +Z anterior, +X = left)
 'anterior':[[1,0,0],[0,1,0],[0,0,1]], 'posterior':[[-1,0,0],[0,1,0],[0,0,-1]],
 'left':[[0,0,-1],[0,1,0],[1,0,0]], 'right':[[0,0,1],[0,1,0],[-1,0,0]],
 'superior':[[1,0,0],[0,0,-1],[0,1,0]], 'inferior':[[1,0,0],[0,0,1],[0,-1,0]]}
def rot(view, yaw=0, pitch=0):
    R=np.array(VIEWS[view],float) if isinstance(view,str) else np.array(view,float)
    a=np.radians(yaw); b=np.radians(pitch)
    Ry=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
    Rx=np.array([[1,0,0],[0,np.cos(b),-np.sin(b)],[0,np.sin(b),np.cos(b)]])
    return Rx@Ry@R
def render(items, R, bounds=None, ppu=20, bg=1.0, clip=None):
    """items: list of (V,F,color) color = (3,) or (nF,3). R 3x3. bounds=(xmin,xmax,ymin,ymax) in screen units. ppu pixels per unit.
    clip: function(V)->bool mask per vertex world coords: faces with any vertex failing are dropped."""
    R=np.asarray(R,float); allP=[]
    prep=[]
    for V,F,col in items:
        V=np.asarray(V,float); F=np.asarray(F)
        col=np.asarray(col,float); 
        if col.ndim==1: col=np.tile(col,(len(F),1))
        if clip is not None:
            keep=clip(V)[F].all(1); F=F[keep]; col=col[keep]
        P=V@R.T; prep.append((P,F,col)); 
        if len(F): allP.append(P[np.unique(F)][:,:2])
    if bounds is None:
        A=np.vstack(allP); mn=A.min(0); mx=A.max(0); pad=0.03*(mx-mn).max(); bounds=(mn[0]-pad,mx[0]+pad,mn[1]-pad,mx[1]+pad)
    x0,x1,y0,y1=bounds; W=int((x1-x0)*ppu); H=int((y1-y0)*ppu)
    zbuf=np.full(W*H,-np.inf); img=np.full((W*H,3),bg)
    L=np.array([0.3,0.5,0.8]); L/=np.linalg.norm(L)
    for P,F,col in prep:
        if len(F)==0: continue
        T=P[F]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a2=np.linalg.norm(n,axis=1); n/=a2[:,None]+1e-20
        sh=0.25+0.75*np.abs(n@L)
        # pixel-area of projected tri
        e1=(T[:,1,:2]-T[:,0,:2]); e2=(T[:,2,:2]-T[:,0,:2]); pa=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0])/2*ppu*ppu
        per=(np.linalg.norm(e1,axis=1)+np.linalg.norm(e2,axis=1)+np.linalg.norm(T[:,2,:2]-T[:,1,:2],axis=1))*ppu
        k=np.ceil(np.sqrt(np.maximum(pa*2,per/1.5))+1).astype(int)+1  # subdivisions per edge
        for kk in np.unique(k):
            sel=np.where(k==kk)[0]
            i,j=np.meshgrid(np.arange(kk+1),np.arange(kk+1)); m=(i+j)<=kk
            b1=(i[m]/kk); b2=(j[m]/kk); b0=1-b1-b2
            B=np.stack([b0,b1,b2],1)  # (S,3)
            for s0 in range(0,len(sel),max(1,2000000//len(B))):
                ss=sel[s0:s0+max(1,2000000//len(B))]
                Q=np.einsum('sb,tbc->tsc',B,T[ss]).reshape(-1,3)
                px=((Q[:,0]-x0)*ppu).astype(int); py=((y1-Q[:,1])*ppu).astype(int)
                ok=(px>=0)&(px<W)&(py>=0)&(py<H)
                if not ok.any(): continue
                idx=(py*W+px)[ok]; z=Q[ok,2]; fid=np.repeat(ss,len(B))[ok]
                o=np.lexsort((z,idx)); idx=idx[o]; z=z[o]; fid=fid[o]
                last=np.r_[idx[1:]!=idx[:-1],True]
                idx=idx[last]; z=z[last]; fid=fid[last]
                upd=z>zbuf[idx]
                zbuf[idx[upd]]=z[upd]; img[idx[upd]]=col[fid[upd]]*sh[fid[upd],None]
    return np.clip(img.reshape(H,W,3),0,1), zbuf.reshape(H,W), bounds
def save_grid(imgs, titles, out, ncols=3, dpi=80, cell=5):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    n=len(imgs); nr=int(np.ceil(n/ncols)); fig,axs=plt.subplots(nr,ncols,figsize=(cell*ncols,cell*nr)); axs=np.atleast_1d(axs).ravel()
    for ax in axs: ax.axis('off')
    for ax,im,t in zip(axs,imgs,titles):
        if isinstance(im,tuple): ax.imshow(im[0],extent=im[1]); ax.axis('on'); ax.tick_params(labelsize=6)
        else: ax.imshow(im)
        ax.set_title(t,fontsize=9)
    plt.tight_layout(); plt.savefig(out,dpi=dpi); plt.close()
