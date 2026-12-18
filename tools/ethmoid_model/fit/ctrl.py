import numpy as np, trimesh
from scipy.spatial import cKDTree
from tools import *
d=np.load('pre.npz'); U=d['V']; F=d['F']
rims=np.load('rims.npy'); Gw=np.load('wall_raw.npz')['G']
def vnormals(V): return trimesh.Trimesh(V,F,process=False).vertex_normals
_cache={}
def skull_rims():
    if 'r' in _cache: return _cache['r']
    fr=nb('frontal_bone'); rz=np.arange(41,62.1,1.0); rows=[]
    yb=np.poly1d(np.polyfit(rims[1:22,0],rims[1:22,6],2)); xb=np.poly1d(np.polyfit(rims[1:22,0],rims[1:22,5],3))
    for z in rz:
        xF=np.nanmedian(Gw[int((1599.0-1565)/.5):int((1600.5-1565)/.5),int((z-30)/.5)])
        p=fr.pts[(np.abs(fr.pts[:,2]-z)<0.5)&(fr.pts[:,0]>8)&(fr.pts[:,0]<18)&(fr.pts[:,1]<1600)]
        a=np.array([xb(z),yb(z)]); b=np.array([xF,1599.5]); t=(b-a)/np.linalg.norm(b-a); nrm=np.array([t[1],-t[0]])
        dist=(p[:,:2]-a)@nrm; near=p[np.abs(dist)<0.6]
        yt=near[:,1].min() if len(near) else 1596.0
        xt=a[0]+(yt-a[1])*t[0]/t[1]; rows.append([z,xb(z),yb(z),xt,yt,xF])
    R=np.array(rows)
    f=dict(xb=xb,yb=yb,xt=np.poly1d(np.polyfit(R[:,0],R[:,3],2)),yt=np.poly1d(np.polyfit(R[:,0],R[:,4],2)),R=R)
    _cache['r']=f; return f
ZB,ZF=41.0,62.8
def lateral_controls(V,N):
    xu=U[:,0]; zu=U[:,2]
    wall=(xu>13.3)&(N[:,0]>0.55)&(zu<11.0); W=V[wall]; Wu=U[wall]
    # model edges in model units (fixed): bottom edge line y_u = -5.5 + (z_u+7)*(5.5/15), top 15.4
    zbu,zfu=-7.3,10.5
    ylo_u=-5.6+(Wu[:,2]+7)*(5.6/15); yhi_u=15.4
    v=(Wu[:,1]-ylo_u)/(yhi_u-ylo_u); s=(Wu[:,2]-zbu)/(zfu-zbu)
    f=skull_rims(); z2=ZB+s*(ZF-ZB); zc=np.clip(z2,41,62)
    vb=np.clip(v,-0.1,1.05)
    ytop=f['yt'](zc)+0.2; ybot=f['yb'](zc)-0.3
    y2=ybot+vb*(ytop-ybot)+(v-vb)*(ytop-ybot)*0.6
    x2=f['xb'](zc)+np.clip(v,-0.05,1.0)*(f['xt'](zc)-f['xb'](zc))-0.15
    A=np.c_[Wu[:,2],Wu[:,1],np.ones(len(Wu))]; coef,*_=np.linalg.lstsq(A,Wu[:,0],rcond=None); relief=(Wu[:,0]-A@coef)*0.87
    x2=x2+np.clip(relief,-1.2,0.3)
    return np.where(wall)[0],np.c_[x2,y2,z2]
def roof_controls(V,N):
    if 'fu' not in _cache:
        fr=nb('frontal_bone'); p=fr.pts; ok=(fr.pn[:,1]<-0.3)&(p[:,1]>1588)&(p[:,1]<1603)&(np.abs(p[:,0])<20)&(p[:,2]>36)&(p[:,2]<76)
        _cache['fu']=(p[ok],cKDTree(p[ok][:,[0,2]]))
    fu,t=_cache['fu']
    sel=(N[:,1]>0.5)&(U[:,0]>5.8)&(U[:,1]>12.5)
    idx=np.where(sel)[0]; dd,j=t.query(V[idx][:,[0,2]],k=8)
    ymin=np.where(dd<0.6,fu[j,1],np.inf).min(1); ok=np.isfinite(ymin); idx=idx[ok]
    T=V[idx].copy(); T[:,1]=ymin[ok]-0.05
    return idx,T
def post_controls(V,N):
    """posterior face of labyrinth -> sphenoid body front face"""
    if 'sp' not in _cache:
        sp=nb('sphenoid_bone'); p=sp.pts; ok=(sp.pn[:,2]>0.3)&(p[:,1]>1575)&(p[:,1]<1600)&(np.abs(p[:,0])<20)&(p[:,2]>25)&(p[:,2]<50)
        _cache['sp']=(p[ok],cKDTree(p[ok][:,[0,1]]))
    sf,t=_cache['sp']
    sel=(N[:,2]<-0.6)&(U[:,0]>5.5)&(U[:,2]<-5.0)
    idx=np.where(sel)[0]; dd,j=t.query(V[idx][:,[0,1]],k=8)
    zmax=np.where(dd<0.6,sf[j,2],-np.inf).max(1); ok=np.isfinite(zmax); idx=idx[ok]
    T=V[idx].copy(); T[:,2]=zmax[ok]+0.05
    return idx,T
def plate_controls(V,N):
    """midline plate: posterior edge -> sphenoid crest; inferior (vomerine) edge -> vomer upper border"""
    if 'vo' not in _cache:
        vo=nb('vomer'); p=vo.pts; p=p[(np.abs(p[:,0])<0.7)]
        zz=np.arange(36,84,0.5); top=np.array([p[np.abs(p[:,2]-z)<0.5,1].max() if (np.abs(p[:,2]-z)<0.5).any() else np.nan for z in zz])
        sp=nb('sphenoid_bone'); q=sp.pts; q=q[(np.abs(q[:,0])<0.7)&(q[:,1]>1576)&(q[:,1]<1601)]
        yy=np.arange(1577,1600,0.5); fz=np.array([q[np.abs(q[:,1]-y)<0.5,2].max() if (np.abs(q[:,1]-y)<0.5).any() else np.nan for y in yy])
        _cache['vo']=(zz,top,yy,fz)
    zz,top,yy,fz=_cache['vo']
    mid=np.abs(U[:,0])<1.2
    # bottom edge vertices of plate: zu in [-4,15], near lower boundary line from (-4,-4) to (15,-9.5)
    yl=-4+(U[:,2]+4)*(-5.5/19)
    bot=mid&(U[:,2]>-3.5)&(U[:,2]<14.5)&(U[:,1]<yl+0.8)
    ib=np.where(bot)[0]; Tb=V[ib].copy(); Tb[:,1]=np.interp(V[ib,2],zz,top)+0.0 + (V[ib,1]-V[ib,1])  # edge to vomer top
    # only the very edge defines target; offset preserves thickness: target y = vomer top + (y - edge_y)
    edge_y=1e9*np.ones(len(ib))
    order=np.digitize(U[ib,2],np.arange(-3.5,14.6,1.0))
    for k in np.unique(order): m=order==k; edge_y[m]=V[ib[m],1].min()
    Tb[:,1]=np.interp(V[ib,2],zz,top)+(V[ib,1]-edge_y)
    back=mid&(U[:,2]<-4.6)&(U[:,1]>-3.5)&(U[:,1]<14)
    ik=np.where(back)[0]; Tk=V[ik].copy()
    order=np.digitize(U[ik,1],np.arange(-3.5,14.1,1.0)); edge_z=np.zeros(len(ik))
    for k in np.unique(order): m=order==k; edge_z[m]=V[ik[m],2].min()
    Tk[:,2]=np.interp(V[ik,1],yy,fz)+(V[ik,2]-edge_z)
    ok=np.isfinite(Tk[:,2]); return ib,Tb,ik[ok],Tk[ok]
