import numpy as np, trimesh, sys
from scipy.interpolate import RBFInterpolator
from ctrl import *
from aff import affine
P=dict(sx=.87,sy=.87,sz=1.08,y0=1582.2,z0=49.2,pitch=-4.0)
def sub(n,k,seed=0):
    return np.arange(n) if n<=k else np.random.RandomState(seed).choice(n,k,replace=False)
def solve(V,ctrl,smoothing=1.0):
    X=np.vstack([V[i] for i,D in ctrl]); Y=np.vstack([D for i,D in ctrl])
    X=np.vstack([X,X*[-1,1,1]]); Y=np.vstack([Y,Y*[-1,1,1]])
    X,ui=np.unique(np.round(X,2),axis=0,return_index=True); Y=Y[ui]
    r=RBFInterpolator(X,Y,kernel='linear',smoothing=smoothing,degree=1)
    ev=lambda Q: np.vstack([r(Q[i:i+20000]) for i in range(0,len(Q),20000)])
    return 0.5*(ev(V)+ev(V*[-1,1,1])*[-1,1,1]), len(X)
def stage1(verbose=True):
    V=affine(U,**P)*1000; N=vnormals(V); C=[]
    i,T=lateral_controls(V,N); D=T-V[i]; s=sub(len(i),1000); C.append((i[s],D[s]))
    if verbose: print('wall n',len(i),'|D| mean %.2f max %.2f'%(np.linalg.norm(D,axis=1).mean(),np.linalg.norm(D,axis=1).max()),'dx %.1f..%.1f dy %.1f..%.1f dz %.1f..%.1f'%(D[:,0].min(),D[:,0].max(),D[:,1].min(),D[:,1].max(),D[:,2].min(),D[:,2].max()))
    i,T=roof_controls(V,N); D=T-V[i]; keep=(D[:,1]>-3.5)&(D[:,1]<2.0); i=i[keep]; D=D[keep]; s=sub(len(i),500); C.append((i[s],D[s]))
    if verbose: print('roof n',len(i),'dy pct',np.percentile(D[:,1],[0,5,50,95,100]).round(2))
    i,T=post_controls(V,N); D=T-V[i]; 
    if verbose: print('post n',len(i),'dz pct',np.percentile(D[:,2],[0,5,50,95,100]).round(2))
    D[:,2]=np.clip(D[:,2],-3.0,3.0); s=sub(len(i),300); C.append((i[s],D[s]))
    ib,Tb,ik,Tk=plate_controls(V,N); Db=Tb-V[ib]; Dk=Tk-V[ik]
    if verbose: print('plate bottom dy pct',np.percentile(Db[:,1],[0,50,100]).round(2),'back dz pct',np.percentile(Dk[:,2],[0,50,100]).round(2))
    Db[:,1]=np.clip(Db[:,1],-3,3); Dk[:,2]=np.clip(Dk[:,2],-3,3); C.append((ib,Db)); C.append((ik,Dk))
    used=np.zeros(len(V),bool)
    for i,_ in C: used[i]=True
    # zero anchors: medial structures (conchae, cribriform, plate interior) not otherwise controlled
    tree=cKDTree(np.vstack([V[i] for i,_ in C]))
    anc=np.where((U[:,0]>=0)&(U[:,0]<6.5)&~used)[0]; dd,_=tree.query(V[anc]); anc=anc[dd>4.0]
    s=sub(len(anc),600); C.append((anc[s],np.zeros((len(s),3))))
    disp,n=solve(V,C)
    return V,disp,C
if __name__=='__main__':
    V,disp,C=stage1(); mag=np.linalg.norm(disp,axis=1); print('disp max %.2f mean %.2f p95 %.2f'%(mag.max(),mag.mean(),np.percentile(mag,95)))
    np.savez('w0.npz',V=V/1000,F=F); np.savez('w1.npz',V=(V+disp)/1000,F=F); np.save('disp1.npy',disp)
