"""Which muscles are seen side by side in the pictures of seen_pictures.mjs, the length of their border and the area seen (px).
usage: python3 tools/muscle_colours/seen.py DIR   (reads DIR/ids, writes DIR/seen.json; python with numpy and pillow)
"""
import json,sys,glob,collections
import numpy as np
from PIL import Image
S=sys.argv[1]; m=json.load(open(S+'/ids/idmap.json')); keys=list(m); val={int(k[1:],16):i+1 for i,k in enumerate(keys)}
B=collections.Counter(); area=collections.Counter()
for f in sorted(glob.glob(S+'/ids/id_*.png')):
    a=np.array(Image.open(f).convert('RGBA')).astype(np.int64); c=(a[...,0]<<16)|(a[...,1]<<8)|a[...,2]
    lut=np.zeros(1<<24,np.int32)
    for k,i in val.items(): lut[k]=i
    I=lut[c]; dark=(c==0)&(a[...,3]>200)
    for i,n in zip(*np.unique(I,return_counts=True)): area[int(i)]+=int(n)
    for ax in (0,1):
        X=I if ax else I.T; p=X[:,1:-4]; q=X[:,4:-1]; ok=(p>0)&(q>0)&(p!=q)&(X[:,:-5]==p)&(X[:,5:]==q)
        # count a border once: the first pixel after p is no longer p
        ok&=(X[:,2:-3]!=p)
        u,n=np.unique(np.stack([np.minimum(p[ok],q[ok]),np.maximum(p[ok],q[ok])]),axis=1,return_counts=True)
        for (x,y),k in zip(u.T,n): B[keys[x-1] and m[keys[x-1]],m[keys[y-1]]]+=int(k)
print('muscles seen',sum(1 for i in area if i),'pairs seen side by side',len(B))
json.dump({'pairs':[[a,b,n] for (a,b),n in B.most_common() if n>=12],'area':{m[keys[i-1]]:n for i,n in area.items() if i}},open(S+'/seen.json','w'))
print([x for x in B.most_common(12)])
