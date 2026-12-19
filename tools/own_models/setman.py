import json, sys, os
f = sys.argv[1]; m = json.load(open('/tmp/manifest_orig.json'))
p = 'view/site/models/lower_limb/' + f
import glbio; j, P = glbio.read_glb(p)
m['levels']['full'].update(file='models/lower_limb/' + f, triangles=sum(len(d['indices']) // 3 for d in P.values()), bytes=os.path.getsize(p))
rf = dict(m['parts'][1]); rf.update(id='rectus_femoris_r', en='Rectus femoris', vi='Cơ thẳng đùi', color='#C9776A', source_object='Rectus femoris muscle.r',
          triangles={k: len(P['rectus_femoris_r']['indices']) // 3 for k in ('low', 'medium', 'full')})
m['parts'] = [x for x in m['parts'] if x['id'] != 'rectus_femoris_r'] + [rf]
json.dump(m, open('view/site/models/lower_limb/manifest.json', 'w'), ensure_ascii=False, indent=1)
