import numpy as np
from scipy.spatial import cKDTree
from rast import *
d=np.load('/home/user/work/za_mesh/ualde.npz'); U=d['V']; F=d['F']
# pre-orient: X=raw x, Y=raw z, Z=-raw y  (units: raw)
P=np.c_[U[:,0],U[:,2],-U[:,1]]
# symmetry plane search: x offset c, yaw a, roll b
t=cKDTree(P)
def cost(c,a=0,b=0):
    n=np.array([1,np.radians(b),np.radians(a)]); n/=np.linalg.norm(n)
    Q=P-2*np.outer((P@n-c),n)
    dd,_=t.query(Q[::7]); return np.mean(np.minimum(dd,0.2)**2)
from scipy.optimize import minimize
r=minimize(lambda p:cost(*p),[-0.19,0,0],method='Nelder-Mead',options={'xatol':1e-4,'fatol':1e-9}); print(r.x,r.fun**.5, cost(r.x[0])**.5)
