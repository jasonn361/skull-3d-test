import numpy as np, trimesh, json
d=np.load('pre.npz'); U=d['V']; F=d['F']
m=trimesh.Trimesh(U,F,process=False); C=m.triangles_center; N=m.face_normals
ax=np.abs(C[:,0]); sg=np.sign(C[:,0]); y=C[:,1]; z=C[:,2]; nlat=N[:,0]*sg
def interp(zq,zs,vs): return np.interp(zq,zs,vs)
ZS=[-4.5,-3,-1.5,0,1.5,3,4.5,6,9,10.5,12,13.5]
tipx=interp(z,ZS,[4.0,4.6,3.3,3.2,3.0,3.0,3.0,2.6,2.6,2.1,2.3,2.0]); tipy=interp(z,ZS,[5.5,3.0,3.0,3.0,2.0,2.0,2.0,2.0,2.0,2.5,3.0,3.5])
apx=interp(z,ZS,[6.2,7.0,7.0,7.0,6.5,6.3,6.3,5.6,5.6,4.6,4.2,4.0]); apy=interp(z,ZS,[7.8,6.0,6.0,6.2,6.5,6.2,6.2,6.2,6.2,6.0,6.5,7.5])
# S1 line (superior meatus slot centre): from tip to apex; point is medial/above if ax < line x at that y
xS1=tipx+(np.clip(y,tipy,apy)-tipy)/(apy-tipy)*(apx-tipx)
YC=12.6
lab=np.full(len(F),'labyrinth_rest',dtype=object)
plate=(ax<1.7)&(y<YC)
crista=((ax<2.4)&(y>15.4))|((z>17)&(y>=YC))
crib=(y>=YC)&(ax<5.9)&~crista
below=(y<YC)&~plate
lam1=below&(y>tipy-0.4)&(ax<np.minimum(xS1-0.0,np.where(y>apy,4.4,99)))&(z>-6.5)&(z<15.5)
# middle meatus slot S2
ZS2=[-4.5,-3,0,3,4.5,7.5,9,10.5,12,13.5]
xS2=interp(z,ZS2,[8.3,8.3,7.6,7.2,7.6,7.8,7.4,6.0,5.6,5.0]); apy2=interp(z,ZS2,[2.5,2.5,1.0,2.0,2.0,2.2,3.0,3.5,4.0,5.0])
lam2=below&~lam1&(y<apy+0.3)&(ax<np.where(y<apy2,xS2,np.minimum(xS2,7.0)))&(z>-8.5)&(z<16)
lab[plate]='perpendicular_plate'; lab[crista]='crista_galli'; lab[crib]='cribriform_plate'
lab[lam1]='lam1'; lab[lam2]='middle'
lat=(lab=='labyrinth_rest')
orb=lat&(ax>13.3)&(nlat>0.55)&(z<11.0)&(y<16.3)
ybot=interp(z,[3,7.5,9,10.5,12],[-4.6,-4.3,-1.0,0.5,1.5])
unc=lat&(ax<xS2+3.0)&(z>3.0)&(z<12.8)&(y<ybot+1.6)&(ax>xS2-0.3)
unc|=lat&(y<-5.3)&(ax>6.5)&(ax<11)&(z>2.5)&(z<8.5)
bul=lat&~unc&(ax<11.2)&(z>-5.0)&(z<=3.0)&(y<3.0)&(y>-6.5)&((nlat<-0.2)|(N[:,1]<-0.5))
lab[orb]='orbital_plate'; lab[unc]='uncinate'; lab[bul]='bulla'
# hanging tab of the uncinate vs tip of the middle concha (they overlap in |x|): split by an oblique line
zone=(z>2.5)&(z<9.0)&(y<-4.3)&(ax>5.0)&(ax<11.5)&~plate
xb=7.0+(y+8.3)*0.3
lab[zone&(ax>xb)]='uncinate'; lab[zone&(ax<=xb)]='middle'
# majority smoothing over face adjacency (2 passes) to clean ragged borders
adj=m.face_adjacency
names=sorted(set(lab)); code={n:i for i,n in enumerate(names)}; L=np.array([code[l] for l in lab])
for it in range(3):
    votes=np.zeros((len(F),len(names)),int); np.add.at(votes,(adj[:,0],L[adj[:,1]]),1); np.add.at(votes,(adj[:,1],L[adj[:,0]]),1)
    votes[np.arange(len(F)),L]+=1
    L=np.where(votes.max(1)>=3,votes.argmax(1),L)
lab=np.array(names,dtype=object)[L]
np.save('labels_u.npy',lab.astype(str)); 
for n in names: print(n,(lab==n).sum(),'L',((lab==n)&(sg>0)).sum(),'R',((lab==n)&(sg<0)).sum())
