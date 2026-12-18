import numpy as np,sys
from tools import *
def report(Vmm,names=NB,verbose=True,thr=0.0):
    out={}
    for n in names:
        o=nb(n); sd,i=o.sdf(Vmm,near=8.0)
        ins=sd<-thr
        out[n]=dict(n_in=int(ins.sum()),max_pen=float(-sd.min()) if ins.any() else 0.0,p95=float(np.percentile(-sd[ins],95)) if ins.any() else 0.0,min_gap=float(sd[sd>=0].min()),n_touch=int((np.abs(sd)<0.5).sum()),sd=sd)
        if verbose: print(f"{n:26s} inside verts {out[n]['n_in']:6d} maxpen {out[n]['max_pen']:.2f} p95 {out[n]['p95']:.2f} | verts within 0.5mm {out[n]['n_touch']}")
    return out
if __name__=='__main__':
    from aff import affine
    d=np.load('pre.npz'); V=affine(d['V'],sx=.87,sy=.87,sz=1.0,y0=1582.2,z0=48.5)*1000
    import time; t=time.time(); r=report(V); print(time.time()-t)
    np.savez('aff2.npz',V=V/1000,F=d['F'])
