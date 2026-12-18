import numpy as np, trimesh
from scipy.spatial import cKDTree
from lib import *
BOX=np.array([[-32,1548,15],[32,1618,100]])
def winding(P,V,F,chunk=None):
    """generalized winding number of points P (n,3) wrt mesh"""
    A=V[F[:,0]];B=V[F[:,1]];C=V[F[:,2]]; out=np.zeros(len(P))
    chunk=chunk or max(1,int(3e6//len(F)))
    for s in range(0,len(P),chunk):
        p=P[s:s+chunk,None,:]; a=A[None]-p; b=B[None]-p; c=C[None]-p
        la=np.linalg.norm(a,axis=2); lb=np.linalg.norm(b,axis=2); lc=np.linalg.norm(c,axis=2)
        det=np.einsum('ijk,ijk->ij',a,np.cross(b,c))
        den=la*lb*lc+np.einsum('ijk,ijk->ij',a,b)*lc+np.einsum('ijk,ijk->ij',b,c)*la+np.einsum('ijk,ijk->ij',c,a)*lb
        out[s:s+chunk]=(2*np.arctan2(det,den)).sum(1)/(4*np.pi)
    return out
class NB_:
    def __init__(s,name,spacing=0.15):
        m=app(name); s.name=name; s.V=m.vertices*1000; s.F=m.faces
        # sign check: winding of centroid-ish positive?
        mm=trimesh.Trimesh(s.V,s.F,process=False); s.mesh=mm
        c=mm.triangles_center; keep=((c>BOX[0]-5)&(c<BOX[1]+5)).all(1)
        s.sub=trimesh.Trimesh(s.V,s.F[keep],process=False)
        n=int(s.sub.area/spacing**2)+10
        np.random.seed(1); pts,fid=trimesh.sample.sample_surface(s.sub,n)
        s.pts=np.asarray(pts); s.pn=s.sub.face_normals[fid]; s.tree=cKDTree(s.pts)
        s.lo=s.V.min(0); s.hi=s.V.max(0)
    def dist(s,P):
        d=np.full(len(P),99.0); i=np.zeros(len(P),int)
        lo=s.pts.min(0)-8; hi=s.pts.max(0)+8; c=((P>lo)&(P<hi)).all(1)
        if c.any(): d[c],i[c]=s.tree.query(P[c],distance_upper_bound=20.0); i[i>=len(s.pts)]=0
        return d,i
    def inside(s,P,margin=0.0):
        ins=np.zeros(len(P),bool); cand=((P>s.lo)&(P<s.hi)).all(1)
        if cand.any(): ins[cand]=np.abs(winding(P[cand],s.V,s.F))>0.5
        return ins
    def sdf_fast(s,P,near=3.0):
        """sign from nearest-sample normal (fast, approximate at sharp edges)"""
        d,i=s.dist(P); sd=d.copy(); c=d<near
        dots=np.einsum('ij,ij->i',P[c]-s.pts[i[c]],s.pn[i[c]]); t=sd[c]; t[dots<0]*=-1; sd[c]=t
        return sd,i
    def sdf(s,P,near=6.0):
        """signed distance (negative inside), only evaluated accurately within `near` of surface"""
        d,i=s.dist(P); sd=d.copy(); c=d<near
        if c.any():
            ins=s.inside(P[c]); t=sd[c]; t[ins]*=-1; sd[c]=t
        return sd,i
_nb={}
def nb(name):
    if name not in _nb: _nb[name]=NB_(name)
    return _nb[name]
if __name__=='__main__':
    # symmetry of skull
    for n in ['frontal_bone','sphenoid_bone','vomer']:
        o=nb(n); M=o.pts*[-1,1,1]; d,_=o.dist(M); print(n,'mirror chamfer mean/max mm',d.mean().round(3),d.max().round(3), 'faces in box',len(o.sub.faces),'samples',len(o.pts))
    for n in ['maxilla','lacrimal_bone','palatine_bone','inferior_nasal_concha','nasal_bone']:
        l=nb(n+'_l'); r=nb(n+'_r'); d,_=l.dist(r.pts*[-1,1,1]); print(n,'L vs mirrored R',d.mean().round(3),d.max().round(3))
    # winding sanity
    for n in NB[:6]:
        o=nb(n); w=winding(o.sub.triangles_center[:200]-0.05*o.sub.face_normals[:200],o.V,o.F); print(n,'wn just inside: median',np.median(w).round(2),'frac>0.5',(w>0.5).mean())
