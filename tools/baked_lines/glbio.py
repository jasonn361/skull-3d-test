import json, struct, numpy as np
CT={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def read_glb(path):
    b=open(path,'rb').read()
    n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n])
    off=20+n; bl=struct.unpack('<I',b[off:off+4])[0]; binc=b[off+8:off+8+bl]
    def acc(i):
        a=j['accessors'][i]; bv=j['bufferViews'][a['bufferView']]
        o=bv.get('byteOffset',0)+a.get('byteOffset',0); dt=CT[a['componentType']]; c=NC[a['type']]
        arr=np.frombuffer(binc,dtype=dt,count=a['count']*c,offset=o)
        return arr.reshape(-1,c) if c>1 else arr
    out={}
    for node in j['nodes']:
        if 'mesh' not in node: continue
        pid=(node.get('extras') or {}).get('part_id',node.get('name'))
        pr=j['meshes'][node['mesh']]['primitives'][0]
        out[pid]={k:acc(v).copy() for k,v in pr['attributes'].items()}
        out[pid]['indices']=acc(pr['indices']).astype(np.uint32).copy()
    return j,out

def write_glb(path, parts, material_name='tooth'):
    """parts: list of (part_id, dict POSITION,NORMAL,COLOR_0,_SNORMAL,_AUX, indices)"""
    binc=bytearray(); bvs=[]; accs=[]; meshes=[]; nodes=[]
    def add(arr, typ, comp, target=None, minmax=False):
        arr=np.ascontiguousarray(arr)
        while len(binc)%4: binc.append(0)
        o=len(binc); binc.extend(arr.tobytes())
        bv={'buffer':0,'byteOffset':o,'byteLength':arr.nbytes}
        if target: bv['target']=target
        bvs.append(bv)
        a={'bufferView':len(bvs)-1,'componentType':comp,'count':int(arr.shape[0]),'type':typ}
        if minmax:
            a['min']=[float(x) for x in arr.min(0)]; a['max']=[float(x) for x in arr.max(0)]
        accs.append(a); return len(accs)-1
    for pid,d in parts:
        at={}
        at['POSITION']=add(d['POSITION'].astype(np.float32),'VEC3',5126,34962,True)
        at['NORMAL']=add(d['NORMAL'].astype(np.float32),'VEC3',5126,34962)
        at['COLOR_0']=add(d['COLOR_0'].astype(np.uint16),'VEC4',5123,34962); accs[-1]['normalized']=True
        at['_SNORMAL']=add(d['_SNORMAL'].astype(np.float32),'VEC3',5126,34962)
        at['_AUX']=add(d['_AUX'].astype(np.float32),'VEC4',5126,34962)
        idx=d['indices'].astype(np.uint32 if d['POSITION'].shape[0]>65535 else np.uint16)
        ii=add(idx,'SCALAR',5125 if idx.dtype==np.uint32 else 5123,34963)
        meshes.append({'name':pid,'primitives':[{'attributes':at,'indices':ii,'mode':4,'material':0}]})
        nodes.append({'name':pid,'mesh':len(meshes)-1,'extras':{'part_id':pid}})
    while len(binc)%4: binc.append(0)
    j={'asset':{'version':'2.0','generator':'primary_teeth build.py'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],
       'nodes':nodes,'meshes':meshes,'materials':[{'doubleSided':True,'name':material_name,'pbrMetallicRoughness':{'baseColorFactor':[0.9843137264251709,0.9725490212440491,0.9411764740943909,1],'metallicFactor':0,'roughnessFactor':0.8}}],
       'accessors':accs,'bufferViews':bvs,'buffers':[{'byteLength':len(binc)}]}
    js=json.dumps(j,separators=(',',':')).encode()
    while len(js)%4: js+=b' '
    total=12+8+len(js)+8+len(binc)
    with open(path,'wb') as f:
        f.write(struct.pack('<III',0x46546C67,2,total)); f.write(struct.pack('<II',len(js),0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II',len(binc),0x004E4942)); f.write(bytes(binc))
