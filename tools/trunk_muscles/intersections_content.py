"""The content of the tendinous intersections of rectus abdominis (after tools/trunk_muscles/intersections.py has
carved them into the models): one Core landmark card "các trẽ gân ngang" on the rectus' Mốc tab, painted on both
recti (right part + its "@muscle.rectus_abdominis_l" twin), its checked fact (also a line of the rectus card), a
memory tip made from the facts, the search entry (content/index.json) and the Latin (tools/latin_names/manual.json).

Names: VI "trẽ gân ngang" (vi.wikipedia "Cơ thẳng bụng": "các trẽ gân ngang (hay giao tuyến gân)"; Y Cần Thơ "Cơ
thành bụng": "3 – 5 trẽ gân ngang"); the VTT lecture's trunk slides cannot be read here (slides past ~70 do not
load), so the two agreeing books decide; "giao tuyến gân" (vi.wikipedia) is kept as "còn gọi". EN "tendinous
intersections"; Latin "intersectiones tendineae" (TA98 A04.5.01.002, under rectus abdominis).
Fact (two agreeing sources): Wikipedia "Tendinous intersection" (Gray's 20th ed.) and Kenhub "Anterior abdominal
muscles": three bands, at the umbilicus, the tip of the xiphoid process and midway; fused to the rectus sheath in
front; they make the "six-pack".

    /tmp/v/bin/python -I tools/trunk_muscles/intersections_content.py      (idempotent: replaces what it made)
    … --paint   only the painted bands and their records (after the rectus' shape changed)
then: python3 tools/soft_questions/build.py thorax_muscles; python3 -I tools/latin_names/build.py TA98_SQLITE"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pelvis'))
import intersections as X  # noqa: E402
from geom import region_from_field, region_area_mm2, r5  # noqa: E402

TAG = 'made by tools/trunk_muscles/intersections_content.py'
ENT = 'muscle.rectus_abdominis'
CID = ENT + '.tendinous_intersections'
FACT = 'f.rectus_abdominis.tendinous_intersections'
INSIDE = 0.0011      # painted where the front surface went down by more than this (the middle of each groove)
COLOUR = 6           # palette index (the rectus' origin and insertion use others)
SOURCES = [
    {'id': 'wp-tendinous-intersection', 'title': 'Tendinous intersection (Wikipedia; text of Gray\'s Anatomy, 20th ed.)', 'publisher': 'wikipedia',
     'url': 'https://en.wikipedia.org/wiki/Tendinous_intersection', 'licence': 'read and cite only', 'use': 'cite', 'lang': 'en'},
    {'id': 'kh-anterior-abdominal-muscles', 'title': 'Anterior abdominal muscles', 'publisher': 'kenhub',
     'url': 'https://www.kenhub.com/en/library/anatomy/anterior-abdominal-muscles', 'licence': 'All rights reserved; read and cited, not copied', 'use': 'cite', 'lang': 'en'},
    {'id': 'wpvi-co-thang-bung', 'title': 'Cơ thẳng bụng', 'publisher': 'wikipediavi',
     'url': 'https://vi.wikipedia.org/wiki/Cơ_thẳng_bụng', 'licence': 'not stated; read and cite only', 'use': 'cite', 'lang': 'vi'},
    {'id': 'yct-co-thanh-bung', 'title': 'Cơ thành bụng - Y Cần Thơ', 'publisher': 'y-can-tho',
     'url': 'https://ycantho.com/content/2/2/1812/7/co-thanh-bung.html', 'licence': 'not stated; read and cite only', 'use': 'cite', 'lang': 'vi'},
]
TEXT = {'vi': 'Ba trẽ gân ngang chia cơ thẳng bụng thành nhiều múi: một ngang mức rốn, một ngang đầu mỏm mũi kiếm và một ở khoảng giữa; '
              'chúng dính chặt vào lá trước bao cơ thẳng bụng.',
        'en': 'Three tendinous intersections divide rectus abdominis into bellies: one at the level of the umbilicus, one at the tip of the '
              'xiphoid process and one about midway between; they are fused to the anterior layer of the rectus sheath.'}


def rd(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def wr(obj, p, pretty=None):
    """written in the file's own layout (indent 1, indent 0 or one line; its last newline kept)"""
    full = os.path.join(ROOT, p)
    old = open(full, encoding='utf-8').read() if os.path.exists(full) else ''
    if old.startswith('{\n "'):
        txt = json.dumps(obj, ensure_ascii=False, indent=1)
    elif old.startswith('{\n"'):
        txt = json.dumps(obj, ensure_ascii=False, indent=0)
    elif old.startswith('{\n  "'):
        txt = json.dumps(obj, ensure_ascii=False, indent=2)
    elif old.startswith('{"') and '":' in old[:40] and '": ' not in old[:40]:
        txt = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    else:
        txt = json.dumps(obj, ensure_ascii=False)
    with open(full, 'w', encoding='utf-8') as f:
        f.write(txt + ('\n' if old.endswith('\n') else ''))


ZONE_Y = (0.99, 1.19)     # between the tendon at the two ends of the muscle (app coordinates, metres)


def marks():
    """the painted bands on each rectus, every level: the model's own tendon bands (the tendon mark in COLOR_0's
    alpha, tools/tendons/apply.py, from the source model's 'Tendon' faces) between the two ends of the muscle, on its front"""
    lv_parts = {lv: X.parts_of(*X.read_glb(os.path.join(ROOT, X.DIR, f'muscles_{lv}.glb'))) for lv in X.LEVELS}
    out = {}
    for s in X.SIDES:
        pid = X.RECTUS.format(s=s)
        mk = {'z': 0.7, 'k': 2, 'c': COLOUR}
        for lv in X.LEVELS:
            d = lv_parts[lv][pid]; v = d['POSITION'].astype(np.float64); n = d['NORMAL'].astype(np.float64)
            m = {'v': v, 'f': d['indices']}
            t = 1.0 - d['COLOR_0'][:, 3].astype(np.float64) / 65535.0
            zone = (v[:, 1] > ZONE_Y[0]) & (v[:, 1] < ZONE_Y[1]) & (n[:, 2] > 0.15)
            f = np.where(zone, (0.5 - t) * 0.04, 0.01)
            reg, grow = region_from_field(m, f, soft_mm=1.0, span=True), 0      # (span: the rectus has triangles wider than a band)
            while not reg and grow < 6:
                grow += 1; reg = region_from_field(m, f - grow * 0.001, soft_mm=1.0, span=True)
            if not reg:
                raise SystemExit(f'{pid} {lv}: no painted band')
            mk[lv] = reg
            if lv == 'full':
                inside = np.nonzero(f < 0)[0]
                # the anchor: the middle of the middle band, on the front
                c = np.array([np.median(v[inside, 0]), np.median(v[inside, 1])])
                q = inside[np.argmin(np.linalg.norm(v[inside, :2] - c, axis=1))]
                p_, n_ = v[q], n[q] / (np.linalg.norm(n[q]) + 1e-12)
                mk['a'] = [[*r5(p_), *[round(float(x), 3) for x in n_]]]
                mk['mm2'] = round(region_area_mm2(m, f), 1)
                anchor = (p_, n_)
        out[pid] = (mk, anchor)
    return out


def paint():
    """the painted bands and their records"""
    R = rd(f'{X.DIR}/landmark_regions.json'); Lm = rd(f'{X.DIR}/landmarks.json')
    Lm['landmarks'] = [l for l in Lm['landmarks'] if l.get('source_label') != TAG]
    for pid, (mk, (p_, n_)) in marks().items():
        lid = CID if pid.endswith('_r') else f'{CID}@{pid}'
        R['marks'][lid] = mk
        Lm['landmarks'].append({'id': lid, 'card': CID, 'part': pid, 'kind': 'area', 'pos': 'G', 'source_label': TAG,
                                'p': r5(p_), 'n': [round(float(x), 3) for x in n_], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
        print(lid, mk['mm2'], 'mm2')
    wr(R, f'{X.DIR}/landmark_regions.json')
    sl = os.path.join(ROOT, 'tools/soft_landmarks/build.py')
    sys.path.insert(0, os.path.dirname(sl))
    import importlib.util
    spec = importlib.util.spec_from_file_location('slb', sl); slb = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(slb); slb.write_landmarks(Lm, os.path.join(ROOT, X.DIR, 'landmarks.json'))
    except Exception as e:   # (the same layout as that tool writes, else plain)
        print('plain landmarks.json write:', e); wr(Lm, f'{X.DIR}/landmarks.json', pretty=True)


def main():
    paint()
    if '--paint' in sys.argv:
        return
    # sources
    S = rd('content/sources.json'); have = {x['id'] for x in S['sources']}
    for x in SOURCES:
        if x['id'] not in have:
            S['sources'].append(x)
    wr(S, 'content/sources.json', pretty=True)
    # the fact
    F = rd('content/thorax_muscles/facts.json')
    F['facts'] = [x for x in F['facts'] if x['id'] != FACT]
    F['facts'].append({'id': FACT, 'about': ENT, 'kind': 'structure', 'relation': 'tendinous_intersections',
                       'object': {'vi': 'cơ thẳng bụng', 'en': 'rectus abdominis'}, 'bones': ['xiphoid_process'], 'text': TEXT, 'depth': 'core',
                       'status': 'cross_checked', 'sources': [{'ref': 'wp-tendinous-intersection'}, {'ref': 'kh-anterior-abdominal-muscles'}], 'neighbours': []})
    wr(F, 'content/thorax_muscles/facts.json')
    # the card, and a line on the rectus card
    C = rd('content/thorax_muscles/cards.json')
    C['cards'] = [c for c in C['cards'] if c['id'] != CID]
    line = {'vi': TEXT['vi'], 'en': TEXT['en'], 'facts_in_text': [FACT]}
    C['cards'].append({'id': CID, 'type': 'landmark', 'part': ENT, 'kind': 'area', 'depth': 'core', 'regions': ['t_abdomen'],
                       'names': {'vi': 'các trẽ gân ngang', 'vi_alt': ['giao tuyến gân'], 'en': 'tendinous intersections', 'vi_draft': False},
                       'text': {'core': [line], 'extra': []}, 'facts': [FACT], 'source': TAG, 'found_by': 'textbook rule (tools/trunk_muscles/intersections.py)'})
    for c in C['cards']:
        if c['id'] == ENT:
            core = [x for x in c['text']['core'] if FACT not in x.get('facts_in_text', [])]
            at = next((i for i, x in enumerate(core) if 'f.rectus_abdominis.insertion' in x.get('facts_in_text', [])), len(core) - 1) + 1
            c['text']['core'] = core[:at] + [line] + core[at:]
    wr(C, 'content/thorax_muscles/cards.json')
    # the memory tip (from the facts), in place of "no mnemonic found"
    T = rd('content/thorax_muscles/tips.json')
    T['checked'].pop(ENT, None)
    T['parts'][ENT] = {'names': {'vi': 'cơ thẳng bụng', 'vi_alt': ['cơ thẳng to'], 'en': 'rectus abdominis'}, 'no_rule_line': False, 'tips': [{
        'kind': 'rule', 'rating': 'clean', 'langs': ['vi', 'en'],
        'origin': {'type': 'from-facts', 'label': 'Mẹo nhớ', 'facts': [FACT], 'sources': [{'ref': 'wp-tendinous-intersection'}, {'ref': 'kh-anterior-abdominal-muscles'}],
                   'wording_copied': False},
        'text': {'vi': '“Sáu múi” bụng là hai cơ thẳng bụng, mỗi cơ được ba trẽ gân ngang chia thành ba múi ở phía trên rốn.',
                 'en': 'The “six-pack” is the two recti, each divided by three tendinous intersections into three bellies above the umbilicus.'},
        'why': {'vi': 'Các trẽ gân dính vào lá trước của bao cơ nên kéo bề mặt lõm xuống thành các rãnh ngang: ở ngang mỏm mũi kiếm, ngang rốn và ở khoảng giữa hai mức này.',
                'en': 'The intersections are fused to the anterior layer of the sheath, so they pull the surface into transverse grooves: at the xiphoid, at the umbilicus and midway.'},
        'id': ENT + '.t1', 'subject': ENT, 'refers_to': [ENT, CID], 'checked': {'vi_reader': None, 'status': 'checked'}}]}
    wr(T, 'content/thorax_muscles/tips.json')
    # search entry (other regions' search) + the Latin
    I = rd('content/index.json')
    I['entities'][CID] = {'pack': 'thorax_muscles', 'layer': 'muscle', 'vi': 'các trẽ gân ngang', 'en': 'tendinous intersections', 'in3d': True,
                          'part': ENT, 'region': True}
    wr(I, 'content/index.json')
    A = rd('content/alt_names.json')     # the "còn gọi" / "also called" line under the card's name
    A['names'][CID] = {'vi': ['giao tuyến gân'], 'en': ['tendinous inscriptions']}
    wr(A, 'content/alt_names.json')
    M = rd('tools/latin_names/manual.json'); M[CID] = 'intersectiones tendineae'
    wr(dict(sorted(M.items())), 'tools/latin_names/manual.json', pretty=True)
    print('done')


if __name__ == '__main__':
    main()
