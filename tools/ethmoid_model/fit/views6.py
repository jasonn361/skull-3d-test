import numpy as np, sys
from lib import *; from rast import *; from orbview import nb_items, ECOL
def views(path,out):
    m=load(path); V=m.vertices*1000; F=m.faces; E=[(V,F,ECOL)]
    allb=NB; ims=[];ts=[]
    def add(names,view,yaw,pitch,clip,t,bounds=None,ppu=11):
        R=rot(view,yaw,pitch); c=np.array([0,1588,55])@R.T
        b=bounds or (c[0]-38,c[0]+38,c[1]-34,c[1]+34)
        im,_,bb=render(nb_items(names)+E,R,bounds=b,ppu=ppu,clip=clip); ims.append(im); ts.append(t)
    add(allb,'anterior',0,0,lambda P:P[:,2]<66,'1 anterior view, coronal cut at z=66 (front of face removed)')
    add(allb,'posterior',0,0,lambda P:P[:,2]>40.5,'2 posterior view, coronal cut at z=40.5 (sphenoid removed)')
    add(allb,'left',0,0,lambda P:P[:,0]<24,'3 left lateral view into orbit (cut x<24)')
    add([n for n in allb if n!='vomer'],'right',0,0,lambda P:P[:,0]>0.6,'4 medial view of LEFT nasal wall (sagittal cut x>0.6, vomer hidden)')
    add(['frontal_bone','sphenoid_bone'],'superior',0,0,lambda P:P[:,1]<1640,'5 superior view: anterior cranial fossa, crista galli in ethmoidal notch')
    add(allb,'inferior',0,0,lambda P:P[:,1]>1577.5,'6 inferior view, axial cut at y=1577.5')
    add(allb,'right',0,0,lambda P:P[:,0]>-0.2,'7 midsagittal cut (x>-0.2) from right: perpendicular plate + vomer + sphenoid')
    add(allb,'anterior',20,-10,lambda P:P[:,2]<60,'8 oblique anterior, cut z<60')
    add(['frontal_bone','sphenoid_bone'],'superior',0,35,lambda P:P[:,1]<1640,'9 cranial fossa oblique from behind-above')
    save_grid(ims,ts,out,ncols=3,cell=8,dpi=75)
if __name__=='__main__': views(sys.argv[1],sys.argv[2])
