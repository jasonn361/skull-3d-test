import numpy as np
from rast import *
d=np.load('pre.npz'); P=d['V']; F=d['F']
c=(0.9,0.85,0.72)
ims=[];ts=[]
for cut in [1.3,4.0,5.5,7.0,8.5,10.5]:
    im,_,b=render([(P,F,c)],rot('right'),ppu=40,clip=lambda V:V[:,0]>cut,bounds=(-10,26,-11,19)); ims.append((im,b)); ts.append(f'LEFT half, x>{cut}, seen from medial (screen x = z ant->right)')
save_grid(ims,ts,'seg_medial.png',ncols=3,cell=8)
ims=[];ts=[]
for (v,yaw,pitch,clip,t) in [('inferior',0,0,lambda V:V[:,0]>0.8,'from below, x>0.8'),('posterior',0,0,lambda V:V[:,0]>0.8,'from behind x>0.8'),('anterior',0,0,lambda V:V[:,0]>0.8,'from front x>0.8'),
                    ('right',0,-35,lambda V:V[:,0]>5.5,'from medial-below x>5.5'),('right',35,0,lambda V:V[:,0]>5.5,'medial from behind-ish x>5.5'),('right',-35,0,lambda V:V[:,0]>5.5,'medial from front-ish x>5.5')]:
    im,_,b=render([(P,F,c)],rot(v,yaw,pitch),ppu=40,clip=clip); ims.append((im,b)); ts.append(t)
save_grid(ims,ts,'seg_other.png',ncols=3,cell=8)
