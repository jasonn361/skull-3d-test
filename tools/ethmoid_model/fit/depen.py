import numpy as np, sys, time
from tools import *
def push_field(V,names=NB,near=3.0,clear=0.08,fast=False):
    """needed push per vertex to leave neighbours; returns push (n,3), maxpen dict"""
    push=np.zeros_like(V); worst=np.zeros(len(V)); stats={}
    for n in names:
        o=nb(n); sd,i=(o.sdf_fast(V,near=near) if fast else o.sdf(V,near=near)); ins=sd<0
        stats[n]=(int(ins.sum()),float(-sd.min()) if ins.any() else 0.0)
        if ins.any():
            dirv=o.pts[i[ins]]-V[ins]; L=np.linalg.norm(dirv,axis=1); 
            # for very shallow use surface normal
            dirv=np.where((L>0.05)[:,None],dirv/np.maximum(L,1e-9)[:,None],o.pn[i[ins]])
            p=dirv*(L+clear)[:,None]
            better=(L+clear)>worst[ins]; idx=np.where(ins)[0][better]; push[idx]=p[better]; worst[idx]=(L+clear)[better]
    return push,stats
def smooth_apply(V,push,sigma=2.0):
    pen=np.where(np.linalg.norm(push,axis=1)>0)[0]
    if len(pen)==0: return np.zeros_like(V)
    Pp=V[pen]; Pd=push[pen]
    tP=cKDTree(Pp); mP=np.linalg.norm(Pd,axis=1)
    def f(Q):
        tQ=cKDTree(Q); M=tQ.sparse_distance_matrix(tP,3*sigma,output_type='coo_matrix')
        import scipy.sparse as sp_
        w=np.exp(-(M.data/sigma)**2)*(mP[M.col]+1e-3)
        W=sp_.csr_matrix((w,(M.row,M.col)),shape=(len(Q),len(Pp)))
        num=W@Pd; den=np.asarray(W.sum(1)).ravel(); dmin,_=tP.query(Q)
        return np.where(den[:,None]>0,num/np.maximum(den,1e-12)[:,None],0)*np.exp(-(dmin/sigma)**2)[:,None]
    return 0.5*(f(V)+f(V*[-1,1,1])*[-1,1,1])
def depenetrate(V,iters=6,verbose=True):
    V=V.copy(); tot=np.zeros_like(V)
    for it in range(iters):
        push,st=push_field(V,near=4.0 if it==0 else 2.5,fast=(it>0 and it<iters-1 and not __import__("os").environ.get("EXACT")))
        npen=sum(a for a,b in st.values()); mx=max(b for a,b in st.values())
        if verbose: print(f'iter {it}: penetrating verts {npen} max depth {mx:.2f}', {k:(a,round(b,2)) for k,(a,b) in st.items() if a})
        if (npen==0 or mx<0.05) and (it==0 or it==iters-1): break
        if it==iters-1: break
        d=smooth_apply(V,push,sigma=2.0 if it<3 else 1.2); V+=d; tot+=d
    return V,tot
if __name__=='__main__':
    d=np.load(sys.argv[1]); V=d['V']*1000; t=time.time()
    V2,tot=depenetrate(V,iters=int(sys.argv[3]) if len(sys.argv)>3 else 6); print('time',time.time()-t,'depen disp max %.2f mean %.3f'%(np.linalg.norm(tot,axis=1).max(),np.linalg.norm(tot,axis=1).mean()))
    np.savez(sys.argv[2],V=V2/1000,F=d['F'])
