import numpy as np, sys
from rast import *
d=np.load('pre.npz'); P=d['V']; F=d['F']; lab=np.load('labels_u.npy')
PAL={'perpendicular_plate':(.75,.75,.8),'crista_galli':(.9,.3,.3),'cribriform_plate':(.95,.75,.2),'lam1':(.3,.6,.95),'sup':(.3,.6,.95),'middle':(.3,.8,.4),'orbital_plate':(.8,.5,.9),'uncinate':(.95,.4,.7),'bulla':(.2,.8,.8),'labyrinth_rest':(.88,.84,.72)}
col=np.array([PAL[l] for l in lab])
C=P[F].mean(1)
ims=[];ts=[]
def add(v,yaw,pitch,mask,t,b=None):
    Fm=F[mask]; im,_,bb=render([(P,Fm,col[mask])],rot(v,yaw,pitch),ppu=36,bounds=b); ims.append((im,bb)); ts.append(t)
left=C[:,0]>0
add('right',0,0,left&(lab!='perpendicular_plate')&(lab!='crista_galli'),'L half from medial, plate hidden')
add('right',0,0,left&~np.isin(lab,['perpendicular_plate','crista_galli','lam1']),'... lam1 (sup concha lamella) hidden')
add('right',0,0,left&~np.isin(lab,['perpendicular_plate','crista_galli','lam1','middle','cribriform_plate']),'... conchae hidden: uncinate(pink) bulla(cyan)')
add('right',0,-40,left&~np.isin(lab,['perpendicular_plate','crista_galli','lam1','middle','cribriform_plate']),'same from medial-below')
add('posterior',0,0,left,'L half from behind')
add('anterior',0,0,left,'L half from front')
add('inferior',0,0,np.ones(len(F),bool),'from below')
add('superior',0,0,np.ones(len(F),bool),'from above')
add('left',0,0,np.ones(len(F),bool),'from left (orbital plate)')
save_grid(ims,ts,sys.argv[1] if len(sys.argv)>1 else 'seg_check.png',ncols=3,cell=7)
