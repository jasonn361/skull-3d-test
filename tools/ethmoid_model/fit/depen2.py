import numpy as np, sys, trimesh
from tools import *
from depen import smooth_apply
d=np.load(sys.argv[1]); V=d['V']*1000; F=d['F']
names=['lacrimal_bone_l','lacrimal_bone_r','palatine_bone_l','palatine_bone_r','maxilla_l','maxilla_r','vomer','frontal_bone','sphenoid_bone']
tot=np.zeros_like(V)
for it in range(6):
    m=trimesh.Trimesh(V,F,process=False); A=m.area_faces
    rs=np.random.RandomState(it); ns=300000; fidx=rs.choice(len(F),ns,p=A/A.sum()); b=rs.dirichlet([1,1,1],ns); S=np.einsum('nk,nkc->nc',b,V[F[fidx]])
    push=np.zeros_like(V); worst=np.zeros(len(V)); msg={}
    for n in names:
        o=nb(n); sd,i=o.sdf(S,near=1.2); ins=np.where(sd<-0.03)[0]
        if len(ins)==0: continue
        msg[n]=(len(ins),round(float(-sd.min()),2))
        dirv=o.pts[i[ins]]-S[ins]; L=np.linalg.norm(dirv,axis=1); dirv/=np.maximum(L,1e-9)[:,None]; p=dirv*(L+0.1)[:,None]
        for k in range(3):
            vi=F[fidx[ins],k]; order=np.argsort(L); vi=vi[order]; pp=p[order]; LL=L[order]
            better=LL>worst[vi]; push[vi[better]]=pp[better]; worst[vi[better]]=LL[better]
    print('iter',it,msg,flush=True)
    if not msg or it==5: break
    dd=smooth_apply(V,push,sigma=1.0); V+=dd; tot+=dd
print('extra disp max %.2f'%np.linalg.norm(tot,axis=1).max())
np.savez(sys.argv[2],V=V/1000,F=F)
