import numpy as np, json, trimesh, time
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
from tools import *
from ctrl import skull_rims
from aff import affine
fit=np.load('ethmoid_fitted.npz'); V=fit['V']*1000; F=fit['F']; R=json.load(open('regions.json'))
mesh=trimesh.Trimesh(V,F,process=False); A=mesh.area_faces; VN=mesh.vertex_normals
out={}
# --- displacement stats
P=dict(sx=.87,sy=.87,sz=1.08,y0=1582.2,z0=49.2,pitch=-4.0)
V0=affine(np.load('pre.npz')['V'],**P)*1000; D=np.linalg.norm(V-V0,axis=1)
out['disp']=dict(max=float(D.max()),mean=float(D.mean()),median=float(np.median(D)),p95=float(np.percentile(D,95)),p99=float(np.percentile(D,99)),frac_gt3=float((D>3).mean()),argmax=V[D.argmax()].round(1).tolist())
print('disp',out['disp'])
# per region displacement
vr={k:np.unique(F[np.array(v)]) for k,v in R.items()}
out['disp_region']={k:[float(D[i].mean()),float(D[i].max())] for k,i in vr.items()}
# --- symmetry of fitted mesh
t=cKDTree(V); dm,_=t.query(V*[-1,1,1]); out['mirror']=dict(mean=float(dm.mean()),p95=float(np.percentile(dm,95)),max=float(dm.max())); print('mirror',out['mirror'])
# --- penetration / contact
np.random.seed(0); ns=400000
fidx=np.random.choice(len(F),ns,p=A/A.sum()); b=np.random.dirichlet([1,1,1],ns); S=np.einsum('nk,nkc->nc',b,V[F[fidx]])
tS=cKDTree(S); rows=[]
for n in NB:
    o=nb(n); sdv,_=o.sdf(V,near=4.0); sds,_=o.sdf(S,near=2.0)
    inv=sdv<0; ins=sds<0
    # reverse: neighbour samples near ethmoid
    dn,_=tS.query(o.pts,distance_upper_bound=1.0); cand=np.where(np.isfinite(dn))[0]
    rev_n=0; rev_max=0.0
    if len(cand):
        sel=cand if len(cand)<=2000 else np.random.choice(cand,2000,replace=False)
        w=winding(o.pts[sel],V,F,chunk=40); inn=np.abs(w)>0.5; rev_n=int(inn.sum())
        if inn.any():
            dd,_=cKDTree(V).query(o.pts[sel][inn]); rev_max=float(np.percentile(dn[sel][inn],100))
        rev_frac=float(inn.mean())
    else: rev_frac=0.0
    row=dict(bone=n,min_dist=float(np.abs(sds).min()),verts_inside=int(inv.sum()),max_pen_vert=float(-sdv.min()) if inv.any() else 0.0,surf_inside_area=float(ins.mean()*A.sum()),max_pen_surf=float(-sds.min()) if ins.any() else 0.0,
             contact_area_03=float((np.abs(sds)<0.3).mean()*A.sum()),contact_area_1=float((np.abs(sds)<1.0).mean()*A.sum()),rev_frac=rev_frac,rev_max=rev_max,rev_checked=int(min(len(cand),2000)))
    rows.append(row); print(row)
out['neighbours']=rows
# --- landmark gaps
def reg_v(k): return vr[k]
def dist_to(k,bone): 
    d,_=nb(bone).dist(V[reg_v(k)]); return d
L={}
pp=reg_v('perpendicular_plate')
d,_=nb('vomer').dist(V[pp]); c=pp[d<0.5]; L['plate_vomer']=dict(min=float(d.min()),n_within_05=int(len(c)),contact_z=[float(V[c,2].min()),float(V[c,2].max())] if len(c) else None)
d,_=nb('sphenoid_bone').dist(V[pp]); c=pp[d<0.5]; L['plate_sphenoid']=dict(min=float(d.min()),n_within_05=int(len(c)),contact_y=[float(V[c,1].min()),float(V[c,1].max())] if len(c) else None)
ant=np.r_[pp,reg_v('crista_galli')]; tip=ant[V[ant,2].argmax()]
L['anterior_tip']=dict(pos=V[tip].round(1).tolist(),to_frontal=float(nb('frontal_bone').dist(V[[tip]])[0][0]),to_nasal=float(min(nb('nasal_bone_l').dist(V[[tip]])[0][0],nb('nasal_bone_r').dist(V[[tip]])[0][0])))
cg=reg_v('crista_galli'); apex=cg[V[cg,1].argmax()]; L['crista_apex']=V[apex].round(1).tolist()
notcr=np.setdiff1d(np.arange(len(V)),cg); L['max_y_non_crista']=float(V[notcr,1].max())
fr=nb('frontal_bone'); rim=fr.pts[(np.abs(fr.pts[:,0])<9)&(fr.pts[:,2]>46)&(fr.pts[:,2]<68)&(fr.pn[:,1]>0.7)&(fr.pts[:,1]>1600)&(fr.pts[:,1]<1620)]; L['cranial_floor_y_beside_notch_median']=float(np.median(rim[:,1]))
for s in 'lr':
    op=f'orbital_plate_{s}'
    L[op]={bn:float(dist_to(op,bn+('' if bn in('frontal_bone','sphenoid_bone') else '_'+s)).min()) for bn in ['frontal_bone','sphenoid_bone','lacrimal_bone','maxilla','palatine_bone']}
    L[f'uncinate_{s}_to_inferior_concha']=float(dist_to(f'uncinate_process_{s}',f'inferior_nasal_concha_{s}').min())
    L[f'middle_concha_{s}']=dict(to_inferior_concha=float(dist_to(f'middle_nasal_concha_{s}',f'inferior_nasal_concha_{s}').min()),to_vomer=float(dist_to(f'middle_nasal_concha_{s}','vomer').min()),to_maxilla=float(dist_to(f'middle_nasal_concha_{s}',f'maxilla_{s}').min()),lowest_y=float(V[reg_v(f'middle_nasal_concha_{s}'),1].min()),
        to_plate=float(cKDTree(V[pp]).query(V[reg_v(f'middle_nasal_concha_{s}')])[0].min()))
    L[f'superior_concha_{s}_to_sphenoid']=float(dist_to(f'superior_nasal_concha_{s}','sphenoid_bone').min())
    L[f'bulla_{s}_to_maxilla']=float(dist_to(f'ethmoidal_bulla_{s}',f'maxilla_{s}').min())
ic=nb('inferior_nasal_concha_l'); L['inferior_concha_top_y']=float(ic.pts[:,1].max())
# roof vs frontal
lab=np.r_[reg_v('ethmoidal_labyrinth_l'),reg_v('ethmoidal_labyrinth_r')]; roof=lab[(VN[lab,1]>0.6)&(V[lab,1]>1591)&(V[lab,2]>41)&(V[lab,2]<63)&(np.abs(V[lab,0])>5)]
d,_=fr.dist(V[roof]); L['roof_to_frontal']=dict(n=int(len(roof)),median=float(np.median(d)),p90=float(np.percentile(d,90)),frac_within_05=float((d<0.5).mean()),frac_within_1=float((d<1).mean()))
post=lab[(VN[lab,2]<-0.6)&(V[lab,2]<44)]; d,_=nb('sphenoid_bone').dist(V[post]); L['posterior_face_to_sphenoid']=dict(n=int(len(post)),median=float(np.median(d)),p90=float(np.percentile(d,90)),frac_within_1=float((d<1).mean()),max=float(d.max()))
# cribriform vs frontal notch walls
cr=reg_v('cribriform_plate'); d,_=fr.dist(V[cr]); L['cribriform_to_frontal']=dict(min=float(d.min()),y_median=float(np.median(V[cr,1])),half_width=float(np.percentile(np.abs(V[cr,0]),99)))
out['landmarks']=L; print(json.dumps(L,indent=1))
# --- orbit wall flushness map (left): first-hit x relative to rim plane
f=skull_rims(); res=0.25; zz=np.arange(38,66,res); yy=np.arange(1576,1601,res)
def firsthit(pts,extra=None):
    G=np.full((len(yy),len(zz)),-np.inf)
    ok=(pts[:,0]>2)&(pts[:,0]<24); p=pts[ok]; iz=((p[:,2]-zz[0])/res).astype(int); iy=((p[:,1]-yy[0])/res).astype(int); k=(iz>=0)&(iz<len(zz))&(iy>=0)&(iy<len(yy))
    np.maximum.at(G,(iy[k],iz[k]),p[k,0]); return G
Gn=np.full((len(yy),len(zz)),-np.inf)
for n in ['frontal_bone','sphenoid_bone','maxilla_l','lacrimal_bone_l','palatine_bone_l']: Gn=np.maximum(Gn,firsthit(nb(n).pts))
Ge=firsthit(S)
ZZ,YY=np.meshgrid(zz,yy); zc=np.clip(ZZ,41,62); v=np.clip((YY-f['yb'](zc))/(f['yt'](zc)-f['yb'](zc)),0,1); plane=f['xb'](zc)+v*(f['xt'](zc)-f['xb'](zc))
hole=(Gn<plane-2.5)&(ZZ>40.5)&(ZZ<63.5)&(YY>f['yb'](zc)-1)&(YY<f['yt'](zc)+1)
from scipy import ndimage
lb,_=ndimage.label(hole); hole=lb==lb[int((1590-yy[0])/res),int((52-zz[0])/res)]
rel=np.where(hole,np.maximum(Ge,Gn)-plane,np.nan)
out['orbit_L']=dict(hole_area_mm2=float(hole.sum()*res*res),recess_gt1_mm2=float((rel<-1).sum()*res*res),recess_gt2_5_mm2=float((rel<-2.5).sum()*res*res),proud_gt0_5_mm2=float((rel>0.5).sum()*res*res),rel_median=float(np.nanmedian(rel)),rel_min=float(np.nanmin(rel)),rel_max=float(np.nanmax(rel)))
print(out['orbit_L'])
fig,ax=plt.subplots(figsize=(9,6)); im=ax.imshow(rel,origin='lower',extent=(zz[0],zz[-1],yy[0],yy[-1]),cmap='RdBu',vmin=-3,vmax=3); plt.colorbar(im,label='first surface seen from orbit minus rim plane (mm); negative = recessed/gap'); ax.set_xlabel('z (mm, anterior →)'); ax.set_ylabel('y (mm)'); ax.set_title('Left medial orbital wall opening: flushness of new ethmoid'); plt.savefig('orbit_flush_map.png',dpi=80)
json.dump(out,open('metrics.json','w'),indent=1)
