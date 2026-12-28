"""First pass: match each app entity to a Terminologia Anatomica 1998 entry by its English name.
usage: python3 -I match.py TA98_SQLITE REPO  -> writes tools/latin_names/auto.json + unmatched.txt
Only an exact (normalised) English name or official English synonym counts; a landmark is
looked up inside its bone's own TA block first. Anything ambiguous is left for manual.json."""
import glob, json, re, sqlite3, sys, collections
db, repo = sys.argv[1], sys.argv[2]
c = sqlite3.connect(db)
rows = c.execute('select id,name_en,name_la,parent_id from ta98').fetchall()
la = {r[0]: r[2] for r in rows}
en = {r[0]: r[1] for r in rows}
anc = collections.defaultdict(set)
for i, a in c.execute('select id,ancestor_id from hierarchy'): anc[i].add(a)

def norm(s):
    s = s.lower().replace('–', '-').replace('’', "'")
    s = re.sub(r'\[[^\]]*\]', '', s)
    s = re.sub(r'\bthe\b', ' ', s)
    s = re.sub(r'[;,].*$', '', s) if False else s
    s = re.sub(r'\s+', ' ', s).strip(' .')
    return s
idx = collections.defaultdict(set)
def addn(name, i):
    n = norm(name)
    idx[n].add(i)
    m = re.match(r'^(.*?)\s*\((.*)\)$', n)
    if m: idx[m.group(1).strip()].add(i)
for i, n, l, p in rows: addn(n, i)
for i, s in c.execute("select id,synonym from synonyms where lang='en'"): addn(s, i)

E_ = json.load(open(repo + '/content/index.json'))['entities']
CH = {'bone': ('A02', 'A05.1'), 'joint': ('A03',), 'ligament': ('A03',), 'muscle': ('A04',),
      'vessel': ('A12',), 'nerve': ('A14',), 'space': ('A02', 'A03', 'A05'), 'surface': ('A02',)}

def cands(name):
    n = norm(name)
    out = set(idx.get(n, ()))
    m = re.match(r'^(.*?)\s*\((.*)\)$', n)
    if m: out |= idx.get(m.group(1).strip(), set()) | idx.get(m.group(2).strip(), set())
    return out

def part_ta(pid):
    p = E_.get(pid)
    if not p or not p.get('en'): return set()
    nm = p['en']
    nm = re.sub(r'\b(left|right)\b', '', nm)
    return cands(nm)

GEN = {'atlas': {'A02.2.01','A02.2.02'}, 'axis': {'A02.2.01','A02.2.02'}, 'vertebra': {'A02.2.01','A02.2.02','A02.2.03','A02.2.04'},
  'distal_phalanx': {'A02.5.18'}, 'proximal_phalanx': {'A02.5.18'}, 'middle_phalanx': {'A02.5.18'},
  'distal_phalanx_hand': {'A02.4.10'}, 'proximal_phalanx_hand': {'A02.4.10'}, 'middle_phalanx_hand': {'A02.4.10'},
  'distal_phalanx': {'A02.5.18','A02.4.10'}, 'proximal_phalanx': {'A02.5.18','A02.4.10'}, 'middle_phalanx': {'A02.5.18','A02.4.10'},
  'metacarpal': {'A02.4.09'}, 'metatarsal': {'A02.5.17'}, 'rib': {'A02.3.02'}, 'tooth': {'A05.1.03'},
  'sacrum': {'A02.2.05'}, 'coccyx': {'A02.2.06'}, 'manubrium': {'A02.3.03'}, 'sternum_body': {'A02.3.03'}, 'xiphoid_process': {'A02.3.03'}}
auto, un = {}, []
for k, v in sorted(E_.items()):
    if v.get('unnamed') or v['layer'] == 'clinical' or not v.get('en'): continue
    name = v['en']
    cs = cands(name)
    ch = CH.get(v['layer'], ())
    pick = None
    if v.get('part'):
        pt = part_ta(v['part'])
        blocks = {x[:8] for x in pt}
        blocks |= GEN.get(re.sub(r'(_hand)?_\d+$|_[a-z]\d+$', '', v['part']), set())
        pen = norm(re.sub(r'\b(left|right)\b', '', E_[v['part']]['en'])) if v['part'] in E_ else ''
        alt = set(cs)
        nn = norm(name)
        for suf in (' of ' + pen, ' of ' + pen.split(' ')[-1]):
            if nn.endswith(suf): alt |= cands(nn[:-len(suf)])
        nn2 = re.sub(r' of (atlas|axis|dens|vertebra|clavicle|scapula|humerus|radius|ulna|femur|tibia|fibula|patella|sacrum|coccyx|rib|sternum|talus|calcaneus|cuboid|navicular|distal phalanx|proximal phalanx|middle phalanx|metacarpal|metatarsal|first rib)( of .*)?$', '', nn)
        alt |= cands(nn2)
        ORD = r'(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|1st|2nd|3rd|4th|5th)'
        nn3 = re.sub(r' of (' + ORD + r' (rib|metacarpal|metatarsal)|(distal|proximal|middle) phalanx of (' + ORD + r' (toe|finger)|thumb|index finger|middle finger|ring finger|little finger|great toe))$', '', nn)
        alt |= cands(nn3)
        nn4 = re.sub(r' of (a |an )?((cervical|thoracic|lumbar) vertebra|[ctl]\d+)$', '', nn)
        nn = nn4 if nn4 != nn else nn3 if nn3 != nn else nn
        alt |= cands(nn4)
        for x in (nn, nn2, nn3):
            for y in (x, x.replace(' of head', ' of head of rib'), x + ' of rib', x + ' of phalanx', x + ' of metacarpal', x + ' of metatarsal', x.replace('shaft', 'body')):
                alt |= cands(y)
        inside = {x for x in alt if x[:8] in blocks or (anc[x] & pt)}
        if inside: cs = inside
        elif pt: cs = {x for x in cs}
    if ch: 
        f = {x for x in cs if x.startswith(ch)}
        if f: cs = f
    lats = {la[x] for x in cs}
    if len(lats) == 1: auto[k] = {'la': lats.pop(), 'ta': sorted(cs)[0], 'ta_en': en[sorted(cs)[0]]}
    else: un.append((k, v['layer'], name, v.get('part', ''), [(x, la[x]) for x in sorted(cs)][:4]))

# The named branches of nerves and vessels have no row of their own in the index: they are landmarks of their nerve or vessel.
# "Buccal branches of the facial nerve": "buccal branches", looked up only among the terms under that nerve. What finds none
# there (a place on the course: "ulnar artery lateral to the pisiform") gets no Latin line, or one by hand in manual.json
for f in sorted(glob.glob(repo + '/content/*_nerves/cards.json') + glob.glob(repo + '/content/*_vessels/cards.json')):
    for card in json.load(open(f))['cards']:
        k, name = card['id'], norm(card['names']['en'])
        if card['type'] != 'landmark': continue
        short = {name, re.sub(r'\s*\(.*\)$', '', name)}
        short |= {re.sub(r' (of|with) .*$', '', x) for x in short}
        pt = part_ta(card['part'])
        cs = {x for n in short for x in cands(n) if anc[x] & pt}
        lats = {la[x] for x in cs}
        if len(lats) == 1: auto[k] = {'la': lats.pop(), 'ta': sorted(cs)[0], 'ta_en': en[sorted(cs)[0]]}
json.dump(auto, open(repo + '/tools/latin_names/auto.json', 'w'), ensure_ascii=False, indent=0, sort_keys=True)
with open('/home/user/unmatched.txt', 'w') as f:
    for u in un: f.write(json.dumps(u, ensure_ascii=False) + '\n')
print('auto', len(auto), 'unmatched', len(un))
