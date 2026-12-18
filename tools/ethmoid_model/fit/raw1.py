import numpy as np
from rast import *
d=np.load('/home/user/work/za_mesh/ualde.npz'); U=d['V']; F=d['F']
P=np.c_[U[:,0]+0.18986,U[:,2],-U[:,1]]*10
np.savez('pre.npz',V=P,F=F)
c=(0.9,0.85,0.72)
ims=[];ts=[]
for v in ['anterior','posterior','left','right','superior','inferior']:
    im,_,b=render([(P,F,c)],rot(v),ppu=22); ims.append((im,b)); ts.append(v)
save_grid(ims,ts,'raw_views.png')
ims=[];ts=[]
# medial views of left half (x>cut) looking from the right (from -X), i.e. view 'right'
for cut in [0.6,3,6,9]:
    im,_,b=render([(P,F,c)],rot('right'),ppu=30,clip=lambda V:V[:,0]>cut); ims.append((im,b)); ts.append(f'left half x>{cut}, seen from medial')
# lateral view of left half without lamina (x<cut)
for cut in [14,12,9]:
    im,_,b=render([(P,F,c)],rot('left'),ppu=30,clip=lambda V:(V[:,0]<cut)&(V[:,0]>0.6)); ims.append((im,b)); ts.append(f'0.6<x<{cut}, seen from lateral(left)')
im,_,b=render([(P,F,c)],rot('inferior'),ppu=30,clip=lambda V:V[:,1]>0); ims.append((im,b)); ts.append('from below, y>0')
save_grid(ims,ts,'raw_cuts.png',ncols=4)
print(P.min(0),P.max(0))
