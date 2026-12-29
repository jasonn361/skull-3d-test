"""Build content/latin_names.json: the official Latin name (Terminologia Anatomica 1998) of each
entity, shown on the Vietnamese page as its own labelled line "Tên Latin: …" (person, 2026-12-17).
usage: python3 -I tools/latin_names/build.py TA98_SQLITE   (run from the repo root)
  TA98_SQLITE: db/ta98.sqlite of git clone https://github.com/mhalle/ta98-sqlite
Sources, in order: manual.json (checked by hand; null = no Latin shown), the numbered-bone and
tooth rules below, then auto.json (match.py: exact English name or official synonym inside the
bone's own TA block). Every name must be a TA98 Latin term or official Latin synonym, except the
RULE names (a TA term plus a Roman numeral or a singular of a TA plural), which are listed in
the report. Terms TA98 does not have (dental grooves and pits, cephalometric points, bone
histology, tooth thirds) get no Latin line rather than a made-up one."""
import glob, json, re, sqlite3, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
c = sqlite3.connect(sys.argv[1])
def clean(s): return re.sub(r'\s+', ' ', s.replace('\xa0', ' ')).strip()
TA = {clean(l).lower() for (l,) in c.execute('select name_la from ta98')}
TA |= {clean(s).lower() for (s,) in c.execute("select synonym from synonyms where lang='la'")}
# TA98 put some names in a new word order (m. radialis brevis extensor carpi); its precursor term
# with the same words in the usual order (m. extensor carpi radialis brevis) is what books use
PRE = {}
for i, l, p in c.execute("select t.id, t.name_la, s.synonym from ta98 t join synonyms s on s.id = t.id where s.synonym_type = 'latin_precursor_term'"):
    a, b = clean(l).lower(), clean(p).lower()
    if a != b and sorted(a.split()) == sorted(b.split()): PRE[a] = b
E_ = json.load(open(REPO + '/content/index.json'))['entities']
auto = json.load(open(HERE + '/auto.json'))
manual = json.load(open(HERE + '/manual.json'))

ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']
def rule(k):
    """(latin, base TA term) for numbered bones and teeth, or None"""
    m = re.fullmatch(r'rib_(\d+)', k)
    if m:
        n = int(m.group(1))
        return ({1: 'costa prima', 2: 'costa secunda'}.get(n) or 'costa ' + ROMAN[n]), 'costa'
    m = re.fullmatch(r'cartilage\.costal_(\d+)', k)
    if m: return 'cartilago costalis ' + ROMAN[int(m.group(1))], 'cartilago costalis'
    m = re.fullmatch(r'(metacarpal|metatarsal)_(\d)', k)
    if m: return ('os metacarpi ' if m.group(1) == 'metacarpal' else 'os metatarsi ') + ROMAN[int(m.group(2))], 'ossa metacarpi' if m.group(1) == 'metacarpal' else 'ossa metatarsi'
    m = re.fullmatch(r'(proximal|middle|distal)_phalanx(_hand)?_\d', k)
    if m: return 'phalanx ' + {'proximal': 'proximalis', 'middle': 'media', 'distal': 'distalis'}[m.group(1)], None
    m = re.fullmatch(r'(proximal|middle|distal)_phalanx(_hand)?_\d\.tuberosity', k)
    if m: return 'tuberositas phalangis distalis', None
    m = re.fullmatch(r'vertebra_([ctl])(\d+)', k)
    if m:
        t, n = m.group(1), int(m.group(2))
        if t == 'c' and n == 7: return 'vertebra prominens', None
        return 'vertebra ' + {'c': 'cervicalis', 't': 'thoracica', 'l': 'lumbalis'}[t] + ' ' + ROMAN[n], 'vertebra'
    m = re.fullmatch(r'tooth_\d(\d)', k)
    if m:
        n = int(m.group(1))
        return ('dens incisivus' if n <= 2 else 'dens caninus' if n == 3 else 'dens premolaris' if n <= 5 else 'dens molaris'), None
    m = re.fullmatch(r'teeth\.(upper|lower)_(central_incisor|lateral_incisor|canine|first_premolar|second_premolar|first_molar|second_molar)', k)
    if m:
        t = m.group(2)
        return ('dens incisivus' if 'incisor' in t else 'dens caninus' if t == 'canine' else 'dens premolaris' if 'premolar' in t else 'dens molaris'), None
    m = re.fullmatch(r'teeth\.(upper|lower)_(molars|premolars)', k)
    if m: return ('dentes molares' if m.group(2) == 'molars' else 'dentes premolares'), 'dens molaris' if m.group(2) == 'molars' else 'dens premolaris'
    m = re.fullmatch(r'teeth\.(upper|lower)_[a-z_]+\.([a-z_]+)', k)
    if m:
        up, x = m.group(1) == 'upper', m.group(2)
        d = {'distal_marginal_ridge': 'crista marginalis', 'mesial_marginal_ridge': 'crista marginalis', 'cusp_tip': 'apex cuspidis',
             'mesial_triangular_fossa': 'fovea mesialis', 'distal_triangular_fossa': 'fovea distalis',
             'mesiobuccal_cusp': 'cuspis mesiobuccalis', 'distobuccal_cusp': 'cuspis distobuccalis', 'buccal_cusp': 'cuspis buccalis', 'distal_cusp': 'cuspis distalis',
             'mesiolingual_cusp': 'cuspis mesiolingualis', 'distolingual_cusp': 'cuspis distolingualis',
             'mesiopalatal_cusp': 'cuspis mesiopalatalis', 'distopalatal_cusp': 'cuspis distopalatinalis',
             'lingual_cusp': 'cuspis palatinalis' if up else 'cuspis lingualis', 'palatal_cusp': 'cuspis palatinalis'}
        if x in d: return d[x], None
        if 'triangular_ridge' in x: return 'crista triangularis', None
        if x == 'oblique_ridge': return 'crista obliqua', None
        if x == 'transverse_ridge': return 'crista transversalis', None
        if x == 'cingulum': return 'cingulum', None
        return None
    m = re.fullmatch(r'nerve\.(superior|middle|inferior)_trunk\.(anterior|posterior)_division', k)
    if m: return 'divisio ' + m.group(2), 'divisiones ' + m.group(2) + 'es'
    m = re.fullmatch(r'foot\.(medial|lateral)_longitudinal_arch', k)
    if m: return 'arcus pedis longitudinalis, pars ' + m.group(1) + 'is', 'arcus pedis longitudinalis'
    m = re.fullmatch(r'joint\.metatarsophalangeal_\d', k)
    if m: return 'articulatio metatarsophalangea', 'articulationes metatarsophalangeae'
    m = re.fullmatch(r'joint\.(proximal|distal)_interphalangeal_\d', k)
    if m: return 'articulatio interphalangea pedis', 'articulationes interphalangeae pedis'
    return None

ABBR = [(r'\bligg\.', 'ligamenta'), (r'\blig\.', 'ligamentum'), (r'\bmm\.', 'musculi'), (r'\bm\.', 'musculus'),
        (r'\baa\.', 'arteriae'), (r'\ba\.', 'arteria'), (r'\bvv\.', 'venae'), (r'\bv\.', 'vena'),
        (r'\bnn\.', 'nervi'), (r'\bn\.', 'nervus'), (r'\brr\.', 'rami'), (r'\br\.', 'ramus')]
def show(la):
    s = clean(la)
    s = PRE.get(s.lower(), s)
    for a, b in ABBR: s = re.sub(a, b, s)
    s = re.sub(r'\s*\[[^\]]*\]', '', s).strip()   # TA's bracketed codes ([C I], [VI], [I - XII])
    return s[:1].upper() + s[1:]

# the named branches of nerves and vessels (landmarks of their nerve or vessel, not in the index): those that have a term
for f in sorted(glob.glob(REPO + '/content/*_nerves/cards.json') + glob.glob(REPO + '/content/*_vessels/cards.json')):
    for card in json.load(open(f))['cards']:
        if card['type'] == 'landmark' and (card['id'] in manual or card['id'] in auto or rule(card['id'])): E_[card['id']] = {'en': card['names']['en']}

names, rules, missing, bad = {}, [], [], []
for k, v in sorted(E_.items()):
    if v.get('unnamed') or v.get('layer') == 'clinical' or not v.get('en'): continue
    if k in manual:
        la = manual[k]
        if la is None: missing.append(k); continue
        if clean(la).lower() not in TA: bad.append((k, la))
    elif rule(k):
        la, base = rule(k)
        if clean(la).lower() not in TA:
            if base and base.lower() not in TA: bad.append((k, la))
            rules.append((k, la, base))
    elif k in auto:
        la = auto[k]['la']
    else:
        missing.append(k); continue
    names[k] = show(la)
if bad:
    print('NOT IN TA98:', bad); sys.exit(1)
out = {'v': 1, 'about': 'BUILT by tools/latin_names/build.py from Terminologia Anatomica 1998 (ta98-sqlite); never edited by hand. '
       'id -> official Latin name, shown on the Vietnamese page only as its own line "Tên Latin: …".', 'names': names}
with open(REPO + '/content/latin_names.json', 'w') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True); f.write('\n')
with open(HERE + '/REPORT.md', 'w') as f:
    f.write('# Latin names report (BUILT by build.py)\n\n%d entities have a Latin name; %d have none (TA98 has no term, or held).\n\n' % (len(names), len(missing)))
    f.write('## Rule names (TA term + number, or singular of a TA plural)\n\n' + ''.join('- %s: %s (TA: %s)\n' % (k, show(l), b or '-') for k, l, b in rules))
    f.write('\n## No Latin line\n\n' + ''.join('- %s: %s\n' % (k, E_[k]['en']) for k in missing))
print('latin', len(names), 'none', len(missing), 'rule', len(rules))
