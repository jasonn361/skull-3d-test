import numpy as np, json, trimesh
from scipy.spatial import cKDTree
from rast import *
lab=np.load('labels_u.npy'); d=np.load('pre.npz'); U=d['V']; F=d['F']; Cu=U[F].mean(1)
fit=np.load('ethmoid_fitted.npz'); V=fit['V']*1000; assert (fit['F']==F).all()
left=Cu[:,0]>0
sup=(lab=='lam1')&(Cu[:,2]<5.0); mid=(lab=='middle')|((lab=='lam1')&~sup)
R={}
for side,m in [('l',left),('r',~left)]:
    R[f'middle_nasal_concha_{side}']=np.where(mid&m)[0]
    R[f'superior_nasal_concha_{side}']=np.where(sup&m)[0]
    R[f'uncinate_process_{side}']=np.where((lab=='uncinate')&m)[0]
    R[f'ethmoidal_bulla_{side}']=np.where((lab=='bulla')&m)[0]
    R[f'orbital_plate_{side}']=np.where((lab=='orbital_plate')&m)[0]
    R[f'ethmoidal_labyrinth_{side}']=np.where(~np.isin(lab,['perpendicular_plate','crista_galli','cribriform_plate'])&m)[0]
R['cribriform_plate']=np.where(lab=='cribriform_plate')[0]
R['crista_galli']=np.where(lab=='crista_galli')[0]
R['perpendicular_plate']=np.where(lab=='perpendicular_plate')[0]
json.dump({k:[int(i) for i in v] for k,v in R.items()},open('regions.json','w'))
mesh=trimesh.Trimesh(V,F,process=False); A=mesh.area_faces; C=mesh.triangles_center
rows=[]
for k,v in R.items(): rows.append((k,len(v),A[v].sum(),C[v].mean(0)))
out=['| region | triangles | area mm² | centroid (x,y,z) mm |','|---|---|---|---|']+[f'| {k} | {n} | {a:.1f} | {c[0]:.1f}, {c[1]:.1f}, {c[2]:.1f} |' for k,n,a,c in rows]
# mirror check
out2=['| pair | tris L / R | area L / R mm² | mirrored chamfer mean / p95 mm | centroid mismatch mm |','|---|---|---|---|---|']
for base in ['middle_nasal_concha','superior_nasal_concha','uncinate_process','ethmoidal_bulla','orbital_plate','ethmoidal_labyrinth']:
    l=R[base+'_l']; r=R[base+'_r']; 
    np.random.seed(0)
    def samp(idx,n=6000):
        p=A[idx]/A[idx].sum(); f=np.random.choice(idx,n,p=p); b=np.random.dirichlet([1,1,1],n); return np.einsum('nk,nkc->nc',b,V[F[f]])
    pl=samp(l); pr=samp(r)*[-1,1,1]
    d1,_=cKDTree(pl).query(pr); d2,_=cKDTree(pr).query(pl); dd=np.r_[d1,d2]
    cm=np.linalg.norm((A[l,None]*C[l]).sum(0)/A[l].sum()-((A[r,None]*C[r]).sum(0)/A[r].sum())*[-1,1,1])
    out2.append(f'| {base} | {len(l)} / {len(r)} | {A[l].sum():.1f} / {A[r].sum():.1f} | {dd.mean():.2f} / {np.percentile(dd,95):.2f} | {cm:.2f} |')
open('regions_table.md','w').write('\n'.join(out)+'\n\n'+'\n'.join(out2)+'\n'); print('\n'.join(out)); print('\n'.join(out2))
# renders
GREY=np.array([.82,.80,.74]); HI=np.array([.95,.25,.2])
def rr(mask_vis,hi,view,yaw=0,pitch=0,ppu=16):
    col=np.tile(GREY,(len(F),1)); col[hi]=HI
    im,_,b=render([(V,F[mask_vis],col[mask_vis])],rot(view,yaw,pitch),ppu=ppu); return (im,b)
allm=np.ones(len(F),bool); Cx=C[:,0]
def side_masks(s): return (Cx>0) if s=='l' else (Cx<0)
hide_mid=lambda: ~np.isin(np.arange(len(F)),np.r_[R['perpendicular_plate'],R['crista_galli']])
for k,v in R.items():
    ims=[];ts=[]
    s=k[-1] if k[-2:] in('_l','_r') else None
    if s:
        sm=side_masks(s); medial='right' if s=='l' else 'left'; lateral='left' if s=='l' else 'right'
        base=k[:-2]
        if base in('middle_nasal_concha','superior_nasal_concha'):
            ims+=[rr(sm&hide_mid(),v,medial),rr(sm,v,'posterior'),rr(sm,v,'inferior')]; ts+=['medial view of lateral nasal wall (perpendicular plate hidden)','from behind','from below']
        elif base in('uncinate_process','ethmoidal_bulla'):
            hid=sm&hide_mid()&~np.isin(np.arange(len(F)),np.r_[R[f'middle_nasal_concha_{s}'],R[f'superior_nasal_concha_{s}'],R['cribriform_plate']])
            ims+=[rr(hid,v,medial),rr(hid,v,medial,0,-40),rr(sm,v,'anterior'),rr(sm,v,'inferior')]; ts+=['medial view, conchae + plate hidden','same from medial-below','from front','from below']
        elif base=='orbital_plate':
            ims+=[rr(allm,v,lateral),rr(allm,v,lateral,30,0),rr(allm,v,'superior')]; ts+=['lateral view','antero-lateral','from above']
        else:
            ims+=[rr(allm,v,lateral),rr(allm,v,'superior'),rr(allm,v,'anterior'),rr(sm&hide_mid(),v,medial)]; ts+=['lateral','from above','from front','medial (plate hidden)']
    elif k=='perpendicular_plate':
        ims+=[rr(Cx>-0.3,v,'right') if False else rr(Cx<0.3,v,'left'),rr(allm,v,'anterior'),rr(allm,v,'inferior')]; ts+=['right half removed? left view of midline (left half hidden)','from front','from below']
    else:
        ims+=[rr(allm,v,'superior'),rr(allm,v,'left'),rr(allm,v,'anterior'),rr(Cx<0.3,v,'left')]; ts+=['from above','from left','from front','midsagittal cut (left half hidden), from left']
    save_grid(ims,[f'{k}: {t}' for t in ts],f'region_{k}.png',ncols=len(ims),cell=6,dpi=70)
