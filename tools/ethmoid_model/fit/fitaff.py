import numpy as np, sys
from scipy.optimize import least_squares
from ctrl import *
from aff import affine
def unpack(p,mode):
    if mode=='sim': s,y0,z0,pt=p; return dict(sx=s,sy=s,sz=s,y0=y0,z0=z0,pitch=pt)
    if mode=='sim0': s,y0,z0=p; return dict(sx=s,sy=s,sz=s,y0=y0,z0=z0,pitch=0)
    if mode=='xyz': s,sz,y0,z0,pt=p; return dict(sx=s,sy=s,sz=sz,y0=y0,z0=z0,pitch=pt)
    if mode=='full': sx,sy,sz,y0,z0,pt=p; return dict(sx=sx,sy=sy,sz=sz,y0=y0,z0=z0,pitch=pt)
init={'sim':[.92,1582,49,-4],'sim0':[.92,1582,49],'xyz':[.87,1.08,1582.2,49.2,-4],'full':[.87,.87,1.08,1582.2,49.2,-4]}
def run(mode,iters=5,wts=dict(wall=1.0,roof=1.0,post=1.0,plate=1.0),verbose=True):
    p=np.array(init[mode],float)
    for it in range(iters):
        V=affine(U,**unpack(p,mode))*1000; N=vnormals(V)
        sets={}
        i,T=lateral_controls(V,N); sets['wall']=(i,T,[1,1,1])
        i,T=roof_controls(V,N); sets['roof']=(i,T,[0,1,0])
        i,T=post_controls(V,N); sets['post']=(i,T,[0,0,1])
        ib,Tb,ik,Tk=plate_controls(V,N); sets['plate_bot']=(ib,Tb,[0,1,0]); sets['plate_back']=(ik,Tk,[0,0,1])
        def res(q):
            W=affine(U,**unpack(q,mode))*1000; r=[]
            for k,(i,T,m) in sets.items():
                w=wts.get(k.split('_')[0],1.0)/np.sqrt(len(i))
                r.append(((W[i]-T)*m).ravel()*w)
            return np.concatenate(r)
        p=least_squares(res,p).x
    V=affine(U,**unpack(p,mode))*1000
    if verbose:
        print(mode,{k:round(float(v),3) for k,v in unpack(p,mode).items()})
        for k,(i,T,m) in sets.items():
            e=np.linalg.norm((V[i]-T)*m,axis=1); print(f'   {k:10s} n={len(i):5d} residual rms {np.sqrt((e**2).mean()):.2f} p95 {np.percentile(e,95):.2f} max {e.max():.2f}')
    return unpack(p,mode),sets
if __name__=='__main__':
    for mode in sys.argv[1:]: run(mode)
