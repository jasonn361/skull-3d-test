import numpy as np,sys
from lib import *
def affine(P,sx=.87,sy=.80,sz=1.0,y0=1583.4,z0=50.0,pitch=0.0):
    a=np.radians(pitch); Q=P.copy()
    # pitch about x axis through (y=14.5,z=3) in pre units; positive = anterior up
    yy=P[:,1]-14.5; zz=P[:,2]-3
    Q[:,1]=14.5+yy*np.cos(a)+zz*np.sin(a); Q[:,2]=3-yy*np.sin(a)+zz*np.cos(a)
    return np.c_[sx*Q[:,0],y0+sy*Q[:,1],z0+sz*Q[:,2]]/1000.
if __name__=='__main__':
    d=np.load('pre.npz'); kw=dict(a.split('=') for a in sys.argv[2:]); kw={k:float(v) for k,v in kw.items()}
    V=affine(d['V'],**kw); tag=sys.argv[1]
    m=trimesh.Trimesh(V,d['F'],process=False)
    slices([(m,'r')],[41,44,47,50,53,56,59,62,65,68,71,74],'z',f'{tag}_cor.png',xl=(-2,28),yl=(1560,1612),ncols=6,size=4.6)
    slices([(m,'r')],[0,2,5,8,11,13,15,17],'x',f'{tag}_sag.png',xl=(20,95),yl=(1555,1615),ncols=4,size=5.5)
    slices([(m,'r')],[1572,1576,1580,1584,1588,1592,1595,1598],'y',f'{tag}_ax.png',xl=(-2,28),yl=(25,90),ncols=4,size=5.5)
