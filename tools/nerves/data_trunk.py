"""Trunk nerves: the intercostal nerves I-XI and the subcostal nerve, both sides (nerves step 3, 2026-12-18).

Vietnamese names (names only, no copied text): Y Hà Nội "Thành ngực, bụng và ống bẹn" (YHN, testyhoc.vn: thần kinh gian
sườn, thần kinh dưới sườn, "nhánh trước các thần kinh ngực"), numbered with Roman numerals like the ribs in this app
(xương sườn I ... XII, rãnh sườn III ...).

English facts, each from two independent sources that agree: Wikipedia "Intercostal nerves" / "Subcostal nerve",
Kenhub "Intercostal nerves" / "Subcostal nerve", Radiopaedia "Subcostal nerve", TeachMeAnatomy "Muscles of the thoracic
cage" and "The ribs" (costal groove: vein, artery, nerve from above down), YHN (same facts in Vietnamese).
Facts only one source gives (T7 ends at the xiphoid, T10 at the umbilicus: Wikipedia only) are left out.
The trunk muscles (their own layer, not yet on main) get their nerve links when that layer lands.
"""

MID = 'thorax_nerves'
BONE_REGION = 'thorax'
MUSCLE_CARDS = []
TREE_LABEL = {'vi': 'Thần kinh thân', 'en': 'Nerves of the trunk'}
REGION_NODE = ('n_thorax', {'vi': 'Thành ngực và thành bụng', 'en': 'Thoracic and abdominal walls'})
AFTER = ('thorax',)
GROUP_HOME = 'thoracic_cage'
SIDES = ('r', 'l')
TIPS_CHECKED = ['wp-anatomy-mnemonics', 'kh-intercostal-nerves', 'yhn-thanh-nguc-bung']
LICENCE_NOTE = ('The intercostal nerves keep Z-Anatomy\'s way beside the spine and over the belly; along the ribs and between the '
                'muscles they are laid in their textbook layer on this model, and the subcostal nerve (not in Z-Anatomy) is drawn '
                'from sources along the twelfth rib (tools/nerves/routes_trunk.py).')

WI, WS, KI, KS, RS, YH = 'wp-intercostal-nerves', 'wp-subcostal-nerve', 'kh-intercostal-nerves', 'kh-subcostal-nerve', 'rp-subcostal-nerve', 'yhn-thanh-nguc-bung'
TC, TR = 'tma-thoracic-cage-muscles', 'tma-ribs'

ROM = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']
ORD = ['', 'first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh', 'twelfth']

GROUPS = [
    ('n_thoracic_nerves', 'nhánh trước các thần kinh ngực', 'anterior rami of the thoracic nerves', 'nervi thoracici',
     ['n_intercostal_nerves', 'subcostal']),
    ('n_intercostal_nerves', 'các thần kinh gian sườn', 'intercostal nerves', 'nn. intercostales',
     [f'intercostal_{n}' for n in range(1, 12)]),
]
GROUP_FACTS = {
    'n_thoracic_nerves': ({'vi': 'Nhánh trước của mười một thần kinh ngực trên là các thần kinh gian sườn; nhánh trước của thần kinh ngực XII là thần kinh dưới sườn. Các nhánh trước này không tạo thành đám rối.',
                           'en': 'The anterior rami of the upper eleven thoracic nerves are the intercostal nerves; the anterior ramus of the twelfth thoracic nerve is the subcostal nerve. They form no plexus.'},
                          [WI, KI]),
    'n_intercostal_nerves': ({'vi': 'Mỗi thần kinh gian sườn chạy ra trước trong khoang gian sườn, nằm trong rãnh sườn của xương sườn phía trên, dưới tĩnh mạch và động mạch gian sườn.',
                              'en': 'Each intercostal nerve runs forwards in its intercostal space, in the costal groove under the rib above, below the intercostal vein and artery.'},
                             [YH, KI, TR]),
}

NAMES = {f'intercostal_{n}': (f'thần kinh gian sườn {ROM[n]}', [], f'{ORD[n]} intercostal nerve', 'nn. intercostales', 'thoracic_cage', None)
         for n in range(1, 12)}
NAMES['subcostal'] = ('thần kinh dưới sườn', [], 'subcostal nerve', 'n. subcostalis', 'thoracic_cage', None)
BRANCHES = {}
LINE_MARKS = []

ORIGIN = {'intercostal_1': ('Thần kinh gian sườn I là nhánh nhỏ của nhánh trước thần kinh ngực I; nhánh lớn đi vào đám rối cánh tay.',
                            'The first intercostal nerve is the smaller branch of the anterior ramus of the first thoracic nerve; the larger branch joins the brachial plexus.',
                            [WI, KI])}
for n in range(2, 12):
    ORIGIN[f'intercostal_{n}'] = (f'Thần kinh gian sườn {ROM[n]} là nhánh trước của thần kinh ngực {ROM[n]}.',
                                  f'The {ORD[n]} intercostal nerve is the anterior ramus of the {ORD[n]} thoracic nerve.', [WI, KI])
ORIGIN['subcostal'] = ('Thần kinh dưới sườn là nhánh trước của thần kinh ngực XII; thần kinh này chạy dọc bờ dưới xương sườn XII.',
                       'The subcostal nerve is the anterior ramus of the twelfth thoracic nerve; it runs along the lower border of the twelfth rib.',
                       [WS, KS, RS])

FUNCTION = {'intercostal_1': ('Thần kinh gian sườn I chi phối các cơ gian sườn của khoang gian sườn I.',
                              'The first intercostal nerve supplies the intercostal muscles of the first intercostal space.', [TC, KI]),
            'intercostal_2': ('Thần kinh gian sườn II chi phối các cơ gian sườn của khoang gian sườn II; nhánh bì ngoài của thần kinh này là thần kinh gian sườn – cánh tay.',
                              'The second intercostal nerve supplies the intercostal muscles of the second space; its lateral cutaneous branch is the intercostobrachial nerve.',
                              [WI, KI])}
for n in range(3, 7):
    FUNCTION[f'intercostal_{n}'] = (f'Thần kinh gian sườn {ROM[n]} chi phối các cơ gian sườn của khoang gian sườn {ROM[n]} và da thành ngực tương ứng.',
                                    f'The {ORD[n]} intercostal nerve supplies the intercostal muscles of the {ORD[n]} space and the skin of the chest wall over it.',
                                    [WI, KI])
for n in range(7, 12):
    FUNCTION[f'intercostal_{n}'] = (f'Thần kinh gian sườn {ROM[n]} chi phối các cơ gian sườn của khoang gian sườn {ROM[n]}, rồi đi vào thành bụng để chi phối cơ và da thành bụng.',
                                    f'The {ORD[n]} intercostal nerve supplies the intercostal muscles of the {ORD[n]} space, then enters the abdominal wall to supply its muscles and skin.',
                                    [WI, KI, YH])
FUNCTION['subcostal'] = ('Thần kinh dưới sườn chi phối cơ ngang bụng và cơ tháp; nhánh bì ngoài của thần kinh này chi phối cảm giác cho da vùng hông.',
                         'The subcostal nerve supplies transversus abdominis and pyramidalis; its lateral cutaneous branch supplies the skin over the hip.',
                         [WS, KS])

SUPPLY = []
SUPPLY_NOTE = {}

# places on the bones the nerves pass: (nerve, id, vi, en, [bone landmarks, {s} = side], [their facts])
COURSE = [(f'intercostal_{n}', 'costal_groove', f'đoạn thần kinh gian sườn {ROM[n]} trong rãnh sườn {ROM[n]}',
           f'{ORD[n]} intercostal nerve in the costal groove of the {ORD[n]} rib', [f'rib_{n}_{{s}}.costal_groove'],
           [f'f.rib_{n}.costal_groove.identity', 'f.rib_6.costal_groove.contents']) for n in range(3, 10)]
COURSE.append(('subcostal', 'twelfth_rib', 'đoạn thần kinh dưới sườn dọc bờ dưới xương sườn XII',
               'subcostal nerve along the lower border of the twelfth rib', ['rib_12_{s}.body'], []))
COURSE_FACTS = {'twelfth_rib': ('Thần kinh dưới sườn chạy dọc bờ dưới xương sườn XII.',
                                'The subcostal nerve runs along the lower border of the twelfth rib.', [WS, KS, RS])}
# the stretch of a nerve beyond the ribs (where it leaves the ribcage for the abdominal wall): (nerve, id, vi, en, fact)
WALL_FACT = ('Các thần kinh gian sườn dưới và thần kinh dưới sườn đi ra trước giữa cơ chéo bụng trong và cơ ngang bụng.',
             'The lower intercostal nerves and the subcostal nerve run forwards between internal oblique and transversus abdominis.',
             [YH, KS, WS])
TAILS = [(f'intercostal_{n}', 'abdominal_wall', f'đoạn thần kinh gian sườn {ROM[n]} ở thành bụng',
          f'{ORD[n]} intercostal nerve in the abdominal wall') for n in range(7, 12)] + \
        [('subcostal', 'abdominal_wall', 'đoạn thần kinh dưới sườn ở thành bụng', 'subcostal nerve in the abdominal wall')]
LANDMARK_FILES = ['models/thorax/landmarks.json']
FACT_REGIONS = ['thorax']

SOURCES = [
    {'id': WI, 'title': 'Intercostal nerves (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Intercostal_nerves'},
    {'id': WS, 'title': 'Subcostal nerve (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Subcostal_nerve'},
    {'id': KI, 'title': 'Intercostal nerves (Kenhub)', 'publisher': 'kenhub', 'url': 'https://www.kenhub.com/en/library/anatomy/intercostal-nerves'},
    {'id': KS, 'title': 'Subcostal nerve (Kenhub)', 'publisher': 'kenhub', 'url': 'https://www.kenhub.com/en/library/anatomy/subcostal-nerve'},
    {'id': RS, 'title': 'Subcostal nerve (Radiopaedia)', 'publisher': 'radiopaedia', 'url': 'https://radiopaedia.org/articles/subcostal-nerve'},
    {'id': YH, 'title': 'Thành ngực, bụng và ống bẹn (Giải phẫu Y Hà Nội)', 'publisher': 'testyhoc.vn', 'lang': 'vi',
     'url': 'https://testyhoc.vn/thanh-nguc-bung-va-ong-ben-giai-phau-y-ha-noi'},
    {'id': TC, 'title': 'Muscles of the thoracic cage', 'publisher': 'teachmeanatomy', 'url': 'https://teachmeanatomy.info/thorax/muscles/thoracic-cage/'},
    {'id': TR, 'title': 'The ribs', 'publisher': 'teachmeanatomy', 'url': 'https://teachmeanatomy.info/thorax/bones/ribcage/'},
]
REG_GROUP = 'trunk'
# nerve -> bone rows ("Liên quan"): (nerve, type, bone content id, fact)
RELATIONS = [(f'intercostal_{n}', 'runs_on', f'rib_{n}.costal_groove', 'f.rib_6.costal_groove.contents') for n in range(3, 10)] + \
            [(f'intercostal_{n}', 'runs_on', f'rib_{n}', f'f.{MID}.n_intercostal_nerves') for n in (1, 2, 10, 11)] + \
            [('subcostal', 'runs_on', 'rib_12', f'f.{MID}.subcostal.twelfth_rib')]
