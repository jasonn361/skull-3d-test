import numpy as np, matplotlib.colors as mc
from lib import *; from rast import *
def nb_items(names,alpha=None):
    return [(app(n).vertices*1000,app(n).faces,mc.to_rgb(COL[n])) for n in names]
ECOL=(0.95,0.9,0.6)
def orbit_views(Vmm,F,out,title=''):
    L=['frontal_bone','sphenoid_bone','maxilla_l','lacrimal_bone_l','palatine_bone_l','nasal_bone_l','zygomatic_bone_l']
    ims=[];ts=[]
    for yaw,pitch,nm in [(0,0,'straight lateral'),(-25,0,'from antero-lateral'),(25,0,'from postero-lateral'),(0,25,'from above-lateral'),(0,-25,'from below-lateral')]:
        R=rot('left',yaw,pitch)
        c=np.array([18,1588,52])@R.T
        im,_,b=render(nb_items(L)+[(Vmm,F,ECOL)],R,bounds=(c[0]-26,c[0]+26,c[1]-20,c[1]+20),ppu=14,clip=lambda V:V[:,0]<24)
        ims.append(im); ts.append(title+' L orbit medial wall '+nm)
    im,_,b=render(nb_items(L),rot('left'),bounds=(-78,-26,1568,1608),ppu=14,clip=lambda V:V[:,0]<24); ims.append(im); ts.append('without ethmoid')
    save_grid(ims,ts,out,ncols=3,cell=6.5)
if __name__=='__main__':
    import sys
    d=np.load(sys.argv[1]); orbit_views(d['V']*1000,d['F'],sys.argv[2])
