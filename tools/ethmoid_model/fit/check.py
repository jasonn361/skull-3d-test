import numpy as np, sys
from lib import *; from rast import *; from orbview import *
def check(path,tag):
    m=load(path); V=m.vertices*1000; F=m.faces
    slices([(m,'r')],[38,41,44,47,50,53,56,59,62,65,68,72],'z',f'{tag}_coronal.png',xl=(-22,22),yl=(1560,1612),ncols=4,size=6)
    slices([(m,'r')],[-8,0,8,2,5,11,13,15],'x',f'{tag}_sagittal.png',xl=(22,92),yl=(1555,1615),ncols=4,size=6)
    slices([(m,'r')],[1572,1576,1580,1584,1588,1592,1595,1598],'y',f'{tag}_axial.png',xl=(-24,24),yl=(28,88),ncols=4,size=6)
    orbit_views(V,F,f'{tag}_orbit.png')
if __name__=='__main__': check(sys.argv[1],sys.argv[2])
