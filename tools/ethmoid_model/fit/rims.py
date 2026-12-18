import numpy as np
from tools import *
from scipy import ndimage
w=np.load('wall_raw.npz'); G=w['G']; res=0.5; z0,y0=30,1565
H=~np.isfinite(G); lab,_=ndimage.label(H); k=lab[int((1590-y0)/res),int((52-z0)/res)]; H=lab==k
rows=[]
fr=nb('frontal_bone'); mx=nb('maxilla_l'); pl=nb('palatine_bone_l'); lc=nb('lacrimal_bone_l'); sp=nb('sphenoid_bone')
low=np.vstack([mx.pts,pl.pts])
for z in np.arange(40,66.1,1.0):
    col=H[:,int((z-z0)/res)]; ys=np.where(col)[0]*res+y0
    ys=ys[ys>1580] if len(ys) else ys
    # frontal lateral-bottom corner: frontal pts in slab with 9<x<17,y<1602: maximise (x*0.7 - y*0.7)
    p=fr.pts[(np.abs(fr.pts[:,2]-z)<0.4)&(fr.pts[:,0]>9)&(fr.pts[:,0]<17)&(fr.pts[:,1]<1602)]
    ft=p[np.argmax(p[:,0]*0.5-p[:,1]*0.85)] if len(p) else [np.nan]*3
    q=low[(np.abs(low[:,2]-z)<0.4)&(low[:,0]>10)&(low[:,0]<24)&(low[:,1]>1574)]
    mt=q[np.argmax(q[:,1]*0.85-q[:,0]*0.5)] if len(q) else [np.nan]*3
    rows.append([z,ys.min() if len(ys) else np.nan,ys.max() if len(ys) else np.nan,ft[0],ft[1],mt[0],mt[1]])
    print('z %4.0f hole y %7.1f..%7.1f | frontal corner x %5.1f y %7.1f | max/pal tip x %5.1f y %7.1f'%tuple(rows[-1]))
np.save('rims.npy',np.array(rows))
