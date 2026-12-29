"""Vietnamese names of the bones' landmarks: the name of the Võ Trường Toản (VTT) lecture first, the app's older name
under it as "còn gọi" (the person, 2026-12-17: "If anything follow vtt uni books").

The limb bones, the hip bone and the sacrum got their names before the book's bone pages could be read (they open since
2026-12-22); the ribs, the spine and part of the skull were done on 2026-12-17 (tools/audit_gaps/renames.py). On
2026-12-28 all its bone pages (p. 16 to 26, 42 to 55, 73 to 80, 97 to 108) and the joints' (p. 26 to 28, 80 to 83,
108 to 111) were compared with the cards. A name is in SWAP only when the book never uses the app's word, or uses it
beside its own on the bone's page (hố hàm, góc hàm). Left as they are because the book has both words: khuyết ngồi bé,
xương bàn tay, lồi củ xương ghe, mấu chuyển lớn; and what the book does not name (the foot's joint surfaces, the
posterior clinoid process, the tuberosity of a finger's end bone).

1. SWAP   the landmark's older name, the book's, its page. Card, tips, search row, questions and every sentence.
          The older name stays the other name (names.vi_alt, content/alt_names.json) and a right typed answer.
2. WORDS  how the names stand in running text, where a word means two things (ABOUT: by the id the text belongs to).
3. TEXT   sentences that need more than the name.
4. MORE   short forms that a typed answer may have and that the "còn gọi" line leaves out.

tools/names/vtt_names.py runs this too, so one command follows any builder; then node tools/relations/across.mjs.
Idempotent.

    python3 tools/names/vtt_bones.py            writes what is left to do
    python3 tools/names/vtt_bones.py --check    writes nothing; exit 1 with a list when something is left to do
"""
import glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vtt_names import ROOT, load, low, save  # noqa: E402

# the packs of one limb, with the views of its cut bones ("See inside")
LEG = r'(lower_limb\w*|cut_(ankle|fibula|foot_\d|leg_\w+|midfoot|patella|thigh_\w+|tibia))/.*'
ARM = r'(upper_limb\w*|cut_(clavicle|hand_\d|humerus|radius|scapula|ulna|wrist))/.*'
FOOT = range(1, 6)
ROMAN = {3: 'III', 4: 'IV', 5: 'V', 6: 'VI', 7: 'VII', 8: 'VIII', 9: 'IX'}

# landmark: (the app's name before, the VTT book's name, page)
SWAP = {
    # arm
    'clavicle.acromial_facet': ('diện khớp cùng vai', 'diện khớp mỏm cùng', '74'),
    # (its "hố khuỷu" is also the hollow in front of the elbow, in the texts of the arm's muscles: see TEXT)
    'humerus.olecranon_fossa': ('hố khuỷu', 'hố mỏm khuỷu', '76'),
    'radius.articular_circumference': ('vành khăn quay', 'diện khớp vòng xương quay', '77, 82'),
    'radius.carpal_articular_surface': ('mặt khớp cổ tay', 'diện khớp cổ tay', '77'),
    # (the lower end of a phalanx is its "chỏm")
    'proximal_phalanx_hand_3.trochlea': ('ròng rọc đầu đốt ngón tay', 'ròng rọc chỏm đốt ngón tay', '80'),
    # the bones are "xương bàn tay", but the book's joints and ligaments of these bones say "đốt bàn": "dây chằng đốt bàn tay
    # ngang nông" (p. 92), "các khớp gian đốt bàn chân" (p. 111), "khớp đốt bàn – đốt ngón chân" (p. 131). So do the app's
    # other joints of the hand and the foot
    'joint.carpometacarpal': ('khớp cổ tay – bàn tay', 'khớp cổ tay – đốt bàn tay', '92, 111, 131'),
    # hip bone and pelvis
    'hip_bone.auricular_surface': ('diện nhĩ', 'diện tai', '49, 51, 99'),
    'hip_bone.symphysial_surface': ('mặt khớp mu', 'diện mu', '98'),
    'hip_bone.pecten_pubis': ('đường lược xương mu', 'mào lược xương mu', '62, 100, 118'),
    'pelvis.linea_terminalis': ('đường vô danh', 'đường tận cùng', '100'),
    'pelvis.greater_pelvis': ('chậu hông lớn', 'chậu to', '99, 100'),
    'pelvis.lesser_pelvis': ('chậu hông bé', 'chậu bé', '99, 100'),
    'pelvis.pelvic_cavity': ('ổ chậu', 'khoang chậu', '100'),
    # (p. 100: the angle of the two lower branches is "góc hạ vệ" in a man, "vòm vệ" in a woman)
    'pelvis.pubic_arch': ('cung mu', 'vòm vệ', '100'),
    'pelvis.subpubic_angle': ('góc dưới mu', 'góc hạ vệ', '100'),
    # sacrum
    'sacrum.auricular_surface': ('diện nhĩ xương cùng', 'diện tai xương cùng', '49, 51'),
    'sacrum.anterior_sacral_foramina': ('lỗ cùng trước', 'lỗ cùng chậu hông', '49 to 51'),
    'sacrum.posterior_sacral_foramina': ('lỗ cùng sau', 'lỗ cùng lưng', '50, 51'),
    'sacrum.sacral_hiatus': ('khe cùng', 'lỗ cùng', '50, 51'),
    # thigh and leg
    'femur.popliteal_surface': ('mặt khoeo', 'diện khoeo', '101'),
    'femur.patellar_surface': ('mặt bánh chè', 'diện bánh chè', '101, 102'),
    'tibia.superior_articular_surface': ('mặt khớp trên', 'diện khớp trên', '104, 109'),
    'tibia.inferior_articular_surface': ('mặt khớp dưới', 'diện khớp dưới', '104, 110'),
    'tibia.intercondylar_eminence': ('lồi gian lồi cầu', 'gò gian lồi cầu', '104'),
    'tibia.fibular_articular_facet': ('mặt khớp mác', 'diện khớp mác', '104, 110'),
    'fibula.head_articular_facet': ('mặt khớp chỏm mác', 'diện khớp chỏm mác', '105, 110'),
    # (p. 105 "diện khớp mắt cá", as on the tibia, p. 104; p. 110 names both with their bone)
    'fibula.malleolar_articular_facet': ('mặt khớp mắt cá ngoài', 'diện khớp mắt cá xương mác', '105, 110'),
    # foot
    'talus.medial_malleolar_facet': ('mặt khớp mắt cá trong', 'diện mắt cá trong', '104, 110'),
    'talus.lateral_malleolar_facet': ('mặt khớp mắt cá ngoài', 'diện mắt cá ngoài', '105, 110'),
    'talus.fhl_groove': ('rãnh gân cơ gấp ngón chân cái dài', 'rãnh gân gấp ngón cái dài', '107, 128'),
    'calcaneus.fhl_groove': ('rãnh gân cơ gấp ngón chân cái dài', 'rãnh gân gấp ngón cái dài', '107, 128'),
    'calcaneus.sustentaculum_tali': ('mỏm đỡ xương sên', 'mỏm chân đế sên', '107'),
    'calcaneus.tuberosity': ('ụ gót', 'củ gót', '107, 130, 131'),
    'calcaneus.medial_process': ('mỏm trong ụ gót', 'mỏm trong củ gót', '107'),
    'calcaneus.lateral_process': ('mỏm ngoài ụ gót', 'mỏm ngoài củ gót', '107, 131'),
    'cuboid.tuberosity': ('lồi củ xương hộp', 'lồi xương hộp', '107'),
    **{f'distal_phalanx_{i}.tuberosity': ('lồi củ đốt xa', 'lồi củ đốt ngón chân', '107') for i in FOOT},
    # ribcage
    'space.superior_thoracic_aperture': ('lỗ ngực trên', 'lỗ trên lồng ngực', '52'),
    'space.inferior_thoracic_aperture': ('lỗ ngực dưới', 'lỗ dưới lồng ngực', '52'),
    **{f'rib_{i}.articular_facets_of_head': (f'mặt khớp đầu sườn {n}', f'diện khớp đầu sườn {n}', '53') for i, n in ROMAN.items()},
    # skull
    'sphenoid_bone.chiasmatic_sulcus': ('rãnh trước giao thoa', 'rãnh giao thoa thị giác', '18'),
    'sphenoid_bone.anterior_clinoid_process': ('mỏm yên trước', 'mỏm yên bướm trước', '19'),
    'temporal_bone.petrous_ridge': ('bờ trên phần đá', 'bờ trên xương đá', '22'),
    'temporal_bone.mandibular_fossa': ('hố hàm dưới', 'hố hàm', '22, 24, 26 to 28'),
    'mandible.angle': ('góc hàm dưới', 'góc hàm', '24, 34'),
    'mandible.mandibular_notch': ('khuyết hàm dưới', 'khuyết hàm', '24'),
    'maxilla.incisive_foramen': ('lỗ răng cửa', 'lỗ ống răng cửa', '25'),
    # (the ethmoid's plate is the book's "mảnh thẳng đứng", p. 18)
    'palatine_bone.perpendicular_plate': ('mảnh thẳng đứng (xương khẩu cái)', 'mảnh thẳng (xương khẩu cái)', '25'),
}
# running text, in this order: ("pack/file", id the text belongs to, words, the book's words)
WORDS = [
    (r'(upper_limb(_joint_cartilages)?|cut_(humerus|ulna))/.*', None, 'hố khuỷu', 'hố mỏm khuỷu'),
    (ARM, None, 'diện khớp cùng vai', 'diện khớp mỏm cùng'),
    (ARM, None, 'vành khăn (?:xương )?quay', 'diện khớp vòng xương quay'),
    (ARM, None, 'mặt khớp cổ tay', 'diện khớp cổ tay'),
    (ARM, None, 'ròng rọc đầu đốt ngón tay', 'ròng rọc chỏm đốt ngón tay'),
    (None, None, 'khớp cổ tay – bàn tay', 'khớp cổ tay – đốt bàn tay'),
    (None, None, 'diện nhĩ', 'diện tai'),
    (None, None, 'mặt khớp mu', 'diện mu'),
    (None, None, 'đường lược xương mu', 'mào lược xương mu'),
    (None, None, 'đường vô danh', 'đường tận cùng'),
    (None, None, 'chậu hông lớn', 'chậu to'),
    (None, None, 'chậu hông bé', 'chậu bé'),
    (None, None, 'ổ chậu', 'khoang chậu'),
    (None, None, '(?<!dây chằng )cung mu(?! cổ tay)', 'vòm vệ'),       # (the ligament's other name; the artery at the back of the wrist)
    (None, None, 'góc dưới mu', 'góc hạ vệ'),
    (None, None, 'lỗ cùng trước', 'lỗ cùng chậu hông'),
    (None, None, 'lỗ cùng sau', 'lỗ cùng lưng'),
    (None, None, 'khe cùng', 'lỗ cùng'),
    (LEG, None, 'mặt khoeo', 'diện khoeo'),
    (LEG, None, 'mặt bánh chè', 'diện bánh chè'),
    (LEG, None, 'mặt khớp trên', 'diện khớp trên'),
    (LEG, None, 'mặt khớp dưới', 'diện khớp dưới'),
    (LEG, None, 'lồi gian lồi cầu', 'gò gian lồi cầu'),
    (LEG, None, 'mặt khớp mác', 'diện khớp mác'),
    (LEG, None, 'mặt khớp chỏm', 'diện khớp chỏm'),
    (LEG, r'talus\.', 'mặt khớp mắt cá ngoài', 'diện mắt cá ngoài'),
    (LEG, None, 'mặt khớp mắt cá ngoài', 'diện khớp mắt cá xương mác'),
    (LEG, None, 'mặt khớp mắt cá trong', 'diện mắt cá trong'),
    (LEG, None, 'rãnh gân cơ gấp ngón chân cái dài', 'rãnh gân gấp ngón cái dài'),
    (LEG, None, 'mỏm đỡ (?:xương )?sên', 'mỏm chân đế sên'),
    (LEG, None, 'mỏm đỡ', 'mỏm chân đế'),
    (None, None, 'ụ xương gót', 'củ xương gót'),
    (None, None, 'ụ gót', 'củ gót'),
    (LEG, None, 'lồi củ xương hộp', 'lồi xương hộp'),
    (LEG, None, 'lồi củ đốt xa', 'lồi củ đốt ngón chân'),
    (None, None, 'mặt khớp đầu sườn', 'diện khớp đầu sườn'),
    (None, None, 'lỗ ngực trên', 'lỗ trên lồng ngực'),
    (None, None, 'lỗ ngực dưới', 'lỗ dưới lồng ngực'),
    (None, None, 'rãnh trước giao thoa', 'rãnh giao thoa thị giác'),
    (None, None, 'mỏm yên trước', 'mỏm yên bướm trước'),
    (None, None, 'bờ trên phần đá', 'bờ trên xương đá'),
    (None, None, 'hố hàm dưới', 'hố hàm'),
    (None, None, 'góc hàm dưới', 'góc hàm'),
    (None, None, 'khuyết hàm dưới', 'khuyết hàm'),
    (None, None, 'lỗ răng cửa', 'lỗ ống răng cửa'),
    (None, None, r'mảnh thẳng đứng(?= (?:của )?xương khẩu cái| \(xương khẩu cái\))', 'mảnh thẳng'),
    (None, r'palatine_bone', 'mảnh thẳng đứng', 'mảnh thẳng'),
]
# sentences that need more than the name: ("pack/file", words, words); a sentence that has them is changed before WORDS
TEXT = [
    # the bone stands before the name, or the name holds the bone already
    (r'upper_limb/.*', 'Xương quay: vành khăn quay', 'Xương quay: diện khớp vòng'),
    (LEG, 'Xương mác: mặt khớp mắt cá ngoài', 'Xương mác: diện khớp mắt cá'),
    (LEG, 'ặt khớp mắt cá ngoài (xương mác)', 'ặt khớp mắt cá ngoài'),
    (LEG, 'mặt khớp mắt cá ngoài xương mác', 'mặt khớp mắt cá ngoài'),
    (r'skull/.*', '(xương sàng) (xương sàng)', '(xương sàng)'),
    (r'skull/.*', '(xương khẩu cái) (xương khẩu cái)', '(xương khẩu cái)'),
    # "a joint surface is a joint surface": the second one says what it is
    (LEG, 'chỏm mác là một diện khớp phẳng', 'chỏm mác là một mặt khớp phẳng'),
    (LEG, '____ là một diện khớp phẳng ở phía trong chỏm mác', '____ là một mặt khớp phẳng ở phía trong chỏm mác'),
    (LEG, 'mắt cá ngoài là diện khớp hình tam giác', 'mắt cá ngoài là mặt khớp hình tam giác'),
    (LEG, '____ là diện khớp hình tam giác ở mặt trong mắt cá ngoài', '____ là mặt khớp hình tam giác ở mặt trong mắt cá ngoài'),
    # the cartilage of the ankle, in the words of p. 104, 105 and 110
    (LEG, 'mặt khớp mắt cá ngoài, ở mặt trong mắt cá ngoài của xương mác', 'diện khớp mắt cá xương mác, ở mặt trong mắt cá ngoài'),
    (LEG, 'mặt khớp dưới của xương chày và mặt khớp của mắt cá trong', 'diện khớp dưới và diện khớp mắt cá của xương chày'),
    (LEG, 'mặt trên, mặt mắt cá trong và mặt mắt cá ngoài', 'mặt trên, diện mắt cá trong và diện mắt cá ngoài'),
    # memory tips on what the name says
    (None, "Diện nhĩ có hình vành tai; 'nhĩ' là tai. Xương chậu áp", 'Diện tai có hình vành tai, đúng như tên gọi. Xương chậu áp'),
    (None, 'là biết cơ lược bám vào đường lược.', 'là biết cơ lược bám vào mào lược.'),
    (LEG, 'Tên tiếng Việt “mỏm đỡ xương sên” đã nói rõ chức năng: mặt trên của mỏm tiếp khớp với xương sên.',
          'Tên tiếng Việt “mỏm chân đế sên” đã nói rõ chức năng: mỏm là chân đế của xương sên, mặt trên của mỏm tiếp khớp với xương sên.'),
    # the hollow in front of the elbow: other books (Y Hà Nội) call the olecranon fossa by the same word
    (r'upper_limb_muscles/.*', 'thần kinh giữa ở hố khuỷu.', 'thần kinh giữa ở hố khuỷu, phía trước khớp khuỷu.'),
    (r'upper_limb_muscles/.*', 'các thành phần trong hố khuỷu, từ ngoài', 'các thành phần trong hố khuỷu (phía trước khớp khuỷu), từ ngoài'),
]
# right typed answers that the "còn gọi" line leaves out (short forms), with the page or the reason
MORE = {
    'fibula.malleolar_articular_facet': ['diện khớp mắt cá'],            # 105
    'calcaneus.tuberosity': ['củ xương gót'],                            # 107
    'calcaneus.sustentaculum_tali': ['mỏm chân đế'],
    'palatine_bone.perpendicular_plate': ['mảnh thẳng', 'mảnh thẳng đứng'],
    'ethmoid_bone.perpendicular_plate': ['mảnh thẳng đứng'],
}
# landmarks whose older name was the app's own word, in no book: a right typed answer, no "còn gọi" line
QUIET = {'proximal_phalanx_hand_3.trochlea'}


def rule(old):
    """(regex of the words, small or capital, whole words; the group that says which)"""
    look, rest = re.match(r'(\(\?<!.*?\))?(.*)', old).groups()
    return re.compile(rf'{look or ""}(?<!\w)([{rest[0]}{rest[0].upper()}]){rest[1:]}(?!\w)')


RULES = [(where, about, rule(old), new) for where, about, old, new in WORDS]


def sentence(s, at, about=''):
    """The sentence with the book's names (`at`: "pack/file", `about`: the ids it stands under)."""
    for where, old, new in TEXT:
        if old in s and (not where or re.fullmatch(where, at)):
            s = s.replace(old, new)
    for where, what, pat, new in RULES:
        if (not where or re.fullmatch(where, at)) and (not what or re.search(what, about)):
            s = pat.sub(lambda m: (new[0].upper() if m.group(1).isupper() else new[0]) + new[1:], s)
    return s


def other(names, eid, at):
    """The other names of a landmark: the app's older one first; the book's own is no longer among them."""
    old, new = SWAP[eid][:2] if eid in SWAP else ('', names['vi'])
    was = names.get('vi_alt') or []
    alt = [] if not old or low(old) in map(low, was) else [old]
    for a in was:
        now = sentence(a, at, eid)
        for x in ([a] if low(a) == low(old) or now == a else [now, a]):      # (a short form keeps its older one beside it)
            if low(x) != low(new) and low(x) not in map(low, alt):
                alt.append(x)
    return alt + [a for a in MORE.get(eid, []) if low(a) not in map(low, [new, *alt])]


def walk(o, at, about=''):
    """Switches the names in one parsed file; True when something changed."""
    done = False
    if isinstance(o, list):
        for x in o:
            done |= walk(x, at, about)
        return done
    if not isinstance(o, dict):
        return False
    if at.endswith('/index') and isinstance(o.get('pack'), str):
        at = o['pack'] + '/index'
    own = [o.get(k) for k in ('id', 'about', 'item', 'part')] + (o.get('facts_in_text') or [])
    about = ' '.join([about, *(x for x in own if isinstance(x, str) and ' ' not in x)])
    eid = o.get('id') if o.get('id') in SWAP or o.get('id') in MORE else None
    for k, v in list(o.items()):
        if k == 'en':
            continue
        if k == 'vi' and isinstance(v, str):
            o[k] = sentence(v, at, about)
            done |= o[k] != v
        elif k == 'accept_text' and isinstance(v, list):
            for x in list(v):
                y = sentence(x, at, about) if isinstance(x, str) else x
                if y != x and low(y) not in map(low, v):
                    v.insert(v.index(x), y); done = True
        elif isinstance(v, (dict, list)) and k != 'vi_alt':
            key = k if '.' in k else ''
            done |= walk(v, at, f'{about} {key}')
            names = v if k == 'names' and eid else v.get('names') if key in SWAP or key in MORE else None
            if isinstance(names, dict) and 'vi_alt' in names:
                alt = other(names, eid or key, at)
                if alt != names['vi_alt']:
                    names['vi_alt'] = alt; done = True
            if isinstance(names, dict) and names.get('vi_draft') and (eid or key) in SWAP:
                names['vi_draft'] = False; done = True       # (the book has it word for word)
    return done


def run(check):
    """What was left to do, in one list (written, unless `check`)."""
    left, cards = [], {}
    files = sorted(glob.glob(os.path.join(ROOT, 'content', '**', '*.json'), recursive=True)) + sorted(glob.glob(os.path.join(ROOT, 'models', '*', 'manifest.json')))
    for p in files:
        name = os.path.relpath(p, ROOT).replace(os.sep, '/')
        parts = name[:-5].split('/')[1:]
        if parts[-1] in ('alt_names', 'relations_across', 'motions') or parts[0] == 'drape' or parts[0].endswith('_spread'):
            continue      # (the rows are written below; relations_across is built by tools/relations/across.mjs)
        data, how = load(p)
        if walk(data, '/'.join(parts if len(parts) > 1 else ['', *parts])):
            left.append(name)
            if not check:
                assert how, f'{name}: written in a way this tool does not know'
                save(p, data, how)
        if parts[-1] == 'cards':
            cards.update({c['id']: c['names'] for c in data['cards'] if c['id'] in SWAP})
    for eid, (old, new, _) in SWAP.items():
        if low(cards.get(eid, {}).get('vi', '')) != low(new):
            raise SystemExit(f'{eid}: its card says {cards.get(eid, {}).get("vi")!r}, not {new!r}')
    p = os.path.join(ROOT, 'content', 'alt_names.json')
    A, how = load(p)
    rows, before = A['names'], json.dumps(A)
    for eid, (old, new, _) in SWAP.items():
        if eid in QUIET:
            continue
        was = rows.get(eid, {}).get('vi', [])
        vi = ([] if low(old) in map(low, was) else [old]) + [a for a in was if low(a) != low(new)]
        if vi != was:
            rows[eid] = {**rows.get(eid, {}), 'vi': vi}
            left.append(f'{eid}: còn gọi {", ".join(vi)}')
    if json.dumps(A) != before and not check:
        save(p, A, how)
    return left


def report(check):
    left = run(check)
    print('\n'.join(('left to do: ' if check else 'done: ') + x for x in left))
    print(f'BONE NAMES: {"FAIL" if left and check else "PASS"} ({len(SWAP)} landmarks)')
    return left


if __name__ == '__main__':
    asked = '--check' in sys.argv
    sys.exit(1 if report(asked) and asked else 0)
