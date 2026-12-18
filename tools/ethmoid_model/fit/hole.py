import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from lib import *; from rast import *
import matplotlib.colors as mc
def its(names): return [(app(n).vertices*1000,app(n).faces,mc.to_rgb(COL[n])) for n in names]
fig,axs=plt.subplots(2,3,figsize=(21,13))
def show(ax,items,view,bounds,clip,title,lev,sign=1):
    im,zb,b=render(items,rot(view),bounds=bounds,ppu=10,clip=clip)
    ax.imshow(im,extent=b); zz=np.where(np.isfinite(zb),sign*zb,np.nan)
    cs=ax.contour(zz,levels=lev,extent=b,origin='upper',colors='k',linewidths=.6); ax.clabel(cs,fontsize=7); ax.set_title(title,fontsize=9); ax.grid(alpha=.3)
L=['frontal_bone','sphenoid_bone','maxilla_l','lacrimal_bone_l','palatine_bone_l','nasal_bone_l']
show(axs[0,0],its(L),'left',(-95,-15,1555,1620),lambda V:V[:,0]<26,'L orbit medial wall from lateral (x<26). contours=x of hit; screen x=-z',[4,8,10,12,13,14,15,16,17,18,20,22])
show(axs[0,1],its(L+['vomer','inferior_nasal_concha_l']),'right',(15,95,1555,1620),lambda V:V[:,0]>0.3,'L nasal lateral wall from medial (x>0.3) contours=x',[2,4,6,8,10,12,14,16,18],-1)
show(axs[0,2],its(['frontal_bone','sphenoid_bone','lacrimal_bone_l','lacrimal_bone_r','maxilla_l','maxilla_r','nasal_bone_l','nasal_bone_r','palatine_bone_l','palatine_bone_r']),'anterior',(-40,40,1555,1620),lambda V:V[:,2]<60,'from front, clip z<60: sphenoid front face; contours=z',np.arange(20,60,3))
show(axs[1,0],its(['frontal_bone','sphenoid_bone']),'superior',(-40,40,-95,-15),lambda V:V[:,1]<1625,'cranial floor from above (y<1625); screen y=-z; contours=y',np.arange(1590,1626,2))
show(axs[1,1],its(['frontal_bone','sphenoid_bone','lacrimal_bone_l','lacrimal_bone_r','maxilla_l','maxilla_r','nasal_bone_l','nasal_bone_r']),'inferior',(-40,40,15,95),lambda V:V[:,1]>1582,'roof from below (y>1582) contours=y; screen y=z',np.arange(1584,1616,2),-1)
show(axs[1,2],its(['maxilla_l','maxilla_r','palatine_bone_l','palatine_bone_r','vomer','inferior_nasal_concha_l','inferior_nasal_concha_r','lacrimal_bone_l','lacrimal_bone_r','sphenoid_bone']),'superior',(-40,40,-95,-15),lambda V:V[:,1]<1590,'floor from above (y<1590): contours=y',np.arange(1556,1592,3))
plt.tight_layout(); plt.savefig('skull_hole.png',dpi=70)
