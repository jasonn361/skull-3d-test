import numpy as np, trimesh, sys, json
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
from tools import *
from aff import affine
P=dict(sx=.87,sy=.87,sz=1.08,y0=1582.2,z0=49.2,pitch=-4.0)
d=np.load('pre.npz'); U=d['V']; F=d['F']
def base(): return affine(U,**P)*1000
def vnormals(V): return trimesh.Trimesh(V,F,process=False).vertex_normals
rims=np.load('rims.npy')
def lateral_controls(V,N,dbg=False):
    """left side lateral wall (lamina papyracea) -> flush with orbital rim plane. returns idx, displacement"""
    xu=U[:,0]; zu=U[:,2]
    wall=(xu>13.3)&(N[:,0]>0.55)&(zu<11.0)
    W=V[wall]
    # model edges
    zb,zf=np.percentile(W[:,2],[0.5,99.5])
    bins=np.linspace(zb,zf,12); zc=0.5*(bins[1:]+bins[:-1]); lo=[];hi=[]
    for a,b in zip(bins[:-1],bins[1:]):
        q=W[(W[:,2]>=a)&(W[:,2]<b),1]; lo.append(np.percentile(q,2)); hi.append(np.percentile(q,98))
    plo=np.polyfit(zc[1:-1],np.array(lo)[1:-1],1); phi=np.polyfit(zc[1:-1],np.array(hi)[1:-1],1)
    # skull rims as functions of z
    rz=rims[:,0]; ok=(rz>=41)&(rz<=61)
    yb=np.poly1d(np.polyfit(rz[ok],rims[ok,6],2)); xb=np.poly1d(np.polyfit(rz[ok],rims[ok,5],3))
    w=np.load('wall_raw.npz'); G=w['G']
    # top rim: hole top y and x of frontal lateral face 1.5mm above it
    yt_s=[];xt_s=[]
    for z in rz[ok]:
        col=G[:,int((z-30)/0.5)]; hole=np.where(~np.isfinite(col))[0]; hole=hole[(hole*0.5+1565>1586)]
        top=hole.max(); yt_s.append(top*0.5+1565+0.5); xt_s.append(np.nanmedian(np.where(np.isfinite(col[top+3:top+7]),col[top+3:top+7],np.nan)))
    yt=np.poly1d(np.polyfit(rz[ok],yt_s,2)); xt=np.poly1d(np.polyfit(rz[ok],xt_s,2))
    ZB,ZF=41.0,62.8   # sphenoid front edge / lacrimal posterior edge
    if dbg:
        for z in [41,46,51,56,61]: print(f'z {z}: skull yb {yb(z):.1f} yt {yt(z):.1f} xb {xb(z):.1f} xt {xt(z):.1f}')
        print('model wall z',zb,zf,'lo line',np.polyval(plo,[zb,zf]),'hi line',np.polyval(phi,[zb,zf]))
    s=(W[:,2]-zb)/(zf-zb); z2=ZB+np.clip(s,-0.2,1.3)*(ZF-ZB)
    ylo=np.polyval(plo,W[:,2]); yhi=np.polyval(phi,W[:,2]); v=(W[:,1]-ylo)/(yhi-ylo)
    zc2=np.clip(z2,41,61)
    vb=np.clip(v,-0.15,1.1)
    y2=(yb(zc2)-0.3)+vb*((yt(zc2)+0.3)-(yb(zc2)-0.3)) + (v-vb)*(yhi-ylo)
    x2=xb(zc2)+np.clip(v,0,1)*(xt(zc2)-xb(zc2))-0.15
    # keep local relief of wall: add (x - smooth model wall x)?  model wall is nearly planar; keep relief relative to median plane
    A=np.c_[W[:,2],W[:,1],np.ones(len(W))]; coef,*_=np.linalg.lstsq(A,W[:,0],rcond=None); relief=W[:,0]-A@coef
    x2=x2+np.clip(relief,-1.0,0.3)
    D=np.c_[x2,y2,z2]-W
    return np.where(wall)[0],D
def frontal_underside():
    fr=nb('frontal_bone'); p=fr.pts; ok=(fr.pn[:,1]<-0.3)&(p[:,1]>1588)&(p[:,1]<1603)&(np.abs(p[:,0])<20)&(p[:,2]>36)&(p[:,2]<76)
    return p[ok]
def roof_controls(V,N):
    fu=frontal_underside(); t=cKDTree(fu[:,[0,2]])
    sel=(N[:,1]>0.5)&(np.abs(V[:,0])>4.8)&(V[:,1]>1590)&(V[:,0]>0)
    idx=np.where(sel)[0]; dd,j=t.query(V[idx][:,[0,2]],k=8)
    ymin=np.where(dd<0.6,fu[j,1],np.inf).min(1); ok=np.isfinite(ymin)
    idx=idx[ok]; dy=(ymin[ok]-0.05)-V[idx,1]
    keep=(dy<0.3)&(dy>-4)|((dy>=0.3)&(dy<2.5))   # penetrating -> push down; small gap -> lift to contact
    idx=idx[keep]; D=np.zeros((len(idx),3)); D[:,1]=dy[keep]
    return idx,D
def sub(idx,n,seed=0):
    if len(idx)<=n: return np.arange(len(idx))
    return np.random.RandomState(seed).choice(len(idx),n,replace=False)
def solve(V,ctrl,smoothing=0.5):
    """ctrl list of (idx, D) on left side; mirrored automatically. returns displacement for all V"""
    X=[];Y=[]
    for idx,D in ctrl:
        X.append(V[idx]); Y.append(D)
    X=np.vstack(X); Y=np.vstack(Y)
    X=np.vstack([X,X*[-1,1,1]]); Y=np.vstack([Y,Y*[-1,1,1]])
    X,ui=np.unique(np.round(X,2),axis=0,return_index=True); Y=Y[ui]
    r=RBFInterpolator(X,Y,kernel='linear',smoothing=smoothing,degree=1)
    out=np.vstack([r(V[i:i+20000]) for i in range(0,len(V),20000)])
    # enforce symmetry of the field: average with mirrored evaluation
    outm=np.vstack([r((V*[-1,1,1])[i:i+20000]) for i in range(0,len(V),20000)])*[-1,1,1]
    return 0.5*(out+outm), len(X)
if __name__=='__main__':
    V=base(); N=vnormals(V)
    i1,D1=lateral_controls(V,N,dbg=True); print('wall ctrl',len(i1),'disp mean/max',np.linalg.norm(D1,axis=1).mean(),np.linalg.norm(D1,axis=1).max(), 'dx',D1[:,0].min(),D1[:,0].max(),'dy',D1[:,1].min(),D1[:,1].max(),'dz',D1[:,2].min(),D1[:,2].max())
    i3,D3=roof_controls(V,N); print('roof ctrl',len(i3),'dy',D3[:,1].min(),D3[:,1].max())
    anc=np.where((np.abs(V[:,0])<4.5)&(V[:,0]>=0))[0]
    s1=sub(i1,900); s3=sub(i3,500); s2=sub(anc,500)
    disp,n=solve(V,[(i1[s1],D1[s1]),(i3[s3],D3[s3]),(anc[s2],np.zeros((len(s2),3)))])
    mag=np.linalg.norm(disp,axis=1); print('controls',n,'disp max',mag.max(),'mean',mag.mean())
    V2=V+disp; np.savez('w1.npz',V=V2/1000,F=F); np.savez('w0.npz',V=V/1000,F=F)
