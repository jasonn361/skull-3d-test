"""The three ear bones: member region ear_bones (thread "Add the ear bones", 2026-12-22): names, checked facts, tips,
relations and the Parts panel. build_content.py writes the app's files from it.

Where they show: with the skull's bones (registry "layers": ["bone"], "layer_of": ["skull"]), no picker entry of their own.
Grouping: VTT chapter 6, 6.2.2.2 "Tai giữa" > 6.2.2.2.3 "Chuỗi xương con" (book pages 144 to 147), so the Parts panel
has Tai > Tai giữa > Chuỗi xương con.
Names: VTT's; what it says in another way or another book says is "also called". Latin and English: TA98 A15.3.02.
Every fact is in two sources that do not copy each other. VTT's nerve of the tensor tympani ("TK III") is a misprint:
every other source gives the mandibular nerve."""

MEMBER = 'ear_bones'
MODEL_STEM = 'ossicles'
BASE = 'skull'
LABEL = {'vi': 'Chuỗi xương con', 'en': 'Auditory ossicles'}
CLASSES = {'ossicle': {'en': 'Auditory ossicles', 'vi': 'Xương con của tai'}}
COLOR = {'malleus': '#7FB3E6', 'incus': '#F0B35A', 'stapes': '#E58FA8'}
TEXTBOOK = ('VTT chương 6, 6.2.2.2 Tai giữa > 6.2.2.2.3 Chuỗi xương con (trang 144 đến 147); Y Hà Nội bài 15 Tai; '
            'TA98 A15.3.02.033 to .052, ossicula auditus')
LICENCE = ('Ear bones derived from the OpenEar library, specimen ZETA (Sieber D. et al. 2019, doi:10.5281/zenodo.1473724), '
           'CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Placed in the skull, smoothed, simplified and mirrored. '
           'Full credits: credits.html')

SOURCES = [
    ('tma-middle-ear', 'The Middle Ear (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/head/organs/ear/middle-ear/', 'en', 'all rights reserved; read and cite only'),
    ('kh-auditory-ossicles', 'Auditory ossicles (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/auditory-ossicles', 'en', 'all rights reserved; read and cite only'),
    ('gray1918-auditory-ossicles', "The Auditory Ossicles (Gray's Anatomy, 1918; theodora.com)", 'theodora', 'https://www.theodora.com/anatomy/the_auditory_ossicles.html', 'en', 'public domain text; read and cite'),
    ('wp-ossicles', 'Ossicles', 'wikipedia', 'https://en.wikipedia.org/wiki/Ossicles', 'en', 'CC BY-SA 4.0'),
    ('wp-incus', 'Incus', 'wikipedia', 'https://en.wikipedia.org/wiki/Incus', 'en', 'CC BY-SA 4.0'),
    ('wp-stapes', 'Stapes', 'wikipedia', 'https://en.wikipedia.org/wiki/Stapes', 'en', 'CC BY-SA 4.0'),
    ('ta98-ear-bones', 'Terminologia Anatomica (1998): auditory ossicles (A15.3.02)', 'fipat', 'https://github.com/mhalle/ta98-sqlite', 'la', 'terms only'),
]
VTT, YHN, TMA, KH, GRAY, TA = 'vtt-bai-giang-giai-phau-2026', 'tyh-tai', 'tma-middle-ear', 'kh-auditory-ossicles', 'gray1918-auditory-ossicles', 'ta98-ear-bones'
WPO, WPI, WPS = 'wp-ossicles', 'wp-incus', 'wp-stapes'

# id -> names and facts: (key, kind, depth, vi, en, [sources])
BONES = {
    'malleus': {'vi': 'xương búa', 'en': 'malleus', 'la': 'malleus', 'alt_en': ['hammer'], 'facts': [
        ('identity', 'identity', 'core', 'Xương búa là xương lớn nhất và nằm ngoài cùng trong ba xương con của tai giữa.',
         'The malleus is the largest and most lateral of the three ossicles of the middle ear.', [TMA, KH]),
        ('eardrum', 'attachment', 'core', 'Cán xương búa dính vào màng nhĩ, nên xương rung theo màng nhĩ.',
         'Its handle is attached to the tympanic membrane (eardrum), so the bone vibrates with the membrane.', [VTT, YHN, TMA, KH, GRAY]),
        ('incus', 'articulation', 'core', 'Chỏm xương búa khớp với thân xương đe.',
         'Its head articulates with the body of the incus.', [VTT, YHN, TMA, KH, GRAY]),
        ('tensor', 'attachment', 'extra', 'Cơ căng màng nhĩ bám tận vào phần trên của cán xương búa; khi co, cơ kéo cán vào trong và làm căng màng nhĩ. Cơ này do một nhánh của thần kinh hàm dưới chi phối.',
         'Tensor tympani is inserted into the upper part of the handle; it draws the handle medially and tenses the tympanic membrane. It is supplied by a branch of the mandibular nerve.', [YHN, TMA, KH]),
    ]},
    'incus': {'vi': 'xương đe', 'en': 'incus', 'la': 'incus', 'alt_en': ['anvil'], 'facts': [
        ('identity', 'identity', 'core', 'Xương đe là xương ở giữa, nối xương búa với xương bàn đạp.',
         'The incus is the middle ossicle and connects the malleus with the stapes.', [VTT, YHN, TMA, KH]),
        ('parts', 'parts', 'core', 'Xương đe gồm một thân và hai trụ: trụ ngắn và trụ dài.',
         'It has a body and two limbs, a short one and a long one.', [VTT, YHN, TMA, KH, GRAY]),
        ('premolar', 'shape', 'extra', 'Xương đe có hình dạng giống một răng cối nhỏ với hai chân răng tách xa nhau.',
         'It resembles a premolar tooth with two widely divergent roots.', [YHN, GRAY]),
    ]},
    'stapes': {'vi': 'xương bàn đạp', 'en': 'stapes', 'la': 'stapes', 'alt_en': ['stirrup'], 'facts': [
        ('identity', 'identity', 'core', 'Xương bàn đạp là xương nhỏ nhất của cơ thể.',
         'The stapes is the smallest bone of the body.', [TMA, WPS]),
        ('shape', 'shape', 'core', 'Xương có hình bàn đạp yên ngựa, gồm chỏm, hai trụ và nền.',
         'It is shaped like a stirrup, with a head, two limbs and a base.', [VTT, TMA, WPS]),
        ('window', 'attachment', 'core', 'Nền xương bàn đạp nằm trong cửa sổ bầu dục và truyền rung động vào tai trong.',
         'Its base lies in the oval window and transmits the vibrations to the inner ear.', [VTT, YHN, TMA, KH, GRAY]),
        ('stapedius', 'attachment', 'extra', 'Cơ bàn đạp bám vào cổ xương bàn đạp và do thần kinh mặt chi phối.',
         'Stapedius is inserted into the neck of the stapes and is supplied by the facial nerve.', [YHN, TMA, KH, GRAY, WPS]),
    ]},
}

# landmarks: the same, with 'depth' and 'draft'; id = <bone>.<key>. "facts" are the sentences on its card
LANDMARKS = {
    'malleus.head': {'vi': 'chỏm xương búa', 'alt_vi': ['đầu xương búa'], 'en': 'head of malleus', 'la': 'caput mallei', 'facts': [
        ('where', 'identity', 'core', 'Chỏm là đầu trên, tròn, của xương búa; chỏm nằm trong ngách thượng nhĩ và khớp với xương đe ở phía sau.',
         'The head is the rounded upper end of the malleus; it lies in the epitympanic recess and articulates with the incus behind.', [YHN, TMA, KH, GRAY])]},
    'malleus.neck': {'vi': 'cổ xương búa', 'en': 'neck of malleus', 'la': 'collum mallei', 'facts': [
        ('where', 'identity', 'core', 'Cổ là chỗ thắt hẹp ngay dưới chỏm xương búa.',
         'The neck is the narrow part just below the head of the malleus.', [YHN, GRAY])]},
    'malleus.handle': {'vi': 'cán xương búa', 'alt_vi': ['cán búa'], 'en': 'handle of malleus', 'alt_en': ['manubrium of malleus'], 'la': 'manubrium mallei', 'facts': [
        ('where', 'attachment', 'core', 'Cán xương búa đi xuống dưới và dính vào mặt trong màng nhĩ.',
         'The handle passes downwards and is attached to the medial surface of the tympanic membrane.', [YHN, KH, GRAY])]},
    'malleus.lateral_process': {'vi': 'mỏm ngoài xương búa', 'en': 'lateral process of malleus', 'la': 'processus lateralis', 'facts': [
        ('where', 'attachment', 'core', 'Mỏm ngoài là một mấu hình nón ở gốc cán xương búa, dính vào phần trên của màng nhĩ.',
         'The lateral process is a conical projection at the root of the handle, attached to the upper part of the tympanic membrane.', [YHN, KH, GRAY])]},
    'malleus.anterior_process': {'vi': 'mỏm trước xương búa', 'en': 'anterior process of malleus', 'la': 'processus anterior', 'depth': 'all', 'facts': [
        ('where', 'attachment', 'core', 'Mỏm trước ở ngay dưới cổ, hướng ra trước; một dây chằng nối mỏm này với khe đá – nhĩ.',
         'The anterior process lies just below the neck and is directed forwards; a ligament attaches it to the petrotympanic fissure.', [YHN, GRAY])]},
    'incus.body': {'vi': 'thân xương đe', 'en': 'body of incus', 'la': 'corpus incudis', 'facts': [
        ('where', 'articulation', 'core', 'Mặt trước của thân xương đe có mặt khớp tiếp nhận chỏm xương búa.',
         'The anterior surface of the body bears the articular facet for the head of the malleus.', [YHN, GRAY])]},
    'incus.short_limb': {'vi': 'trụ ngắn xương đe', 'alt_vi': ['ngành ngắn xương đe'], 'en': 'short limb of incus', 'alt_en': ['short process of incus', 'short crus of incus'], 'la': 'crus breve', 'facts': [
        ('where', 'attachment', 'core', 'Trụ ngắn hướng ra sau; một dây chằng giữ đầu trụ vào thành sau hòm nhĩ.',
         'The short limb is directed backwards; a ligament attaches its tip to the posterior wall of the tympanic cavity.', [YHN, KH, GRAY])]},
    'incus.long_limb': {'vi': 'trụ dài xương đe', 'alt_vi': ['ngành dài xương đe'], 'en': 'long limb of incus', 'alt_en': ['long process of incus', 'long crus of incus'], 'la': 'crus longum', 'facts': [
        ('where', 'identity', 'core', 'Trụ dài đi xuống gần như song song với cán xương búa, đầu dưới tận cùng bằng mỏm đậu.',
         'The long limb descends almost parallel to the handle of the malleus and ends in the lenticular process.', [YHN, KH, GRAY])]},
    'incus.lenticular_process': {'vi': 'mỏm đậu', 'alt_vi': ['mỏm thấu kính'], 'en': 'lenticular process of incus', 'la': 'processus lenticularis', 'facts': [
        ('where', 'articulation', 'core', 'Mỏm đậu là mấu tròn nhỏ ở đầu trụ dài xương đe; mỏm này khớp với chỏm xương bàn đạp.',
         'The lenticular process is the small rounded projection at the end of the long limb; it articulates with the head of the stapes.', [VTT, YHN, KH, GRAY])]},
    'stapes.head': {'vi': 'chỏm xương bàn đạp', 'alt_vi': ['đầu xương bàn đạp'], 'en': 'head of stapes', 'la': 'caput stapedis', 'facts': [
        ('where', 'articulation', 'core', 'Chỏm xương bàn đạp hướng ra ngoài và khớp với mỏm đậu của xương đe.',
         'The head of the stapes is directed laterally and articulates with the lenticular process of the incus.', [YHN, KH, GRAY])]},
    'stapes.neck': {'vi': 'cổ xương bàn đạp', 'en': 'neck of stapes', 'la': None, 'depth': 'all', 'facts': [
        ('where', 'attachment', 'core', 'Cổ là chỗ thắt giữa chỏm và hai trụ; gân cơ bàn đạp bám vào đây.',
         'The neck is the narrow part between the head and the two limbs; the tendon of stapedius is inserted here.', [YHN, KH, GRAY])]},
    'stapes.anterior_limb': {'vi': 'trụ trước xương bàn đạp', 'en': 'anterior limb of stapes', 'alt_en': ['anterior crus of stapes'], 'la': 'crus anterius', 'facts': [
        ('where', 'identity', 'core', 'Trụ trước nối cổ với nền xương bàn đạp ở phía trước.',
         'The anterior limb joins the neck to the base of the stapes in front.', [YHN, KH, GRAY])]},
    'stapes.posterior_limb': {'vi': 'trụ sau xương bàn đạp', 'en': 'posterior limb of stapes', 'alt_en': ['posterior crus of stapes'], 'la': 'crus posterius', 'facts': [
        ('where', 'identity', 'core', 'Trụ sau nối cổ với nền xương bàn đạp ở phía sau.',
         'The posterior limb joins the neck to the base of the stapes behind.', [YHN, KH, GRAY])]},
    'stapes.base': {'vi': 'nền xương bàn đạp', 'alt_vi': ['đế xương bàn đạp'], 'en': 'base of stapes', 'alt_en': ['footplate of stapes'], 'la': 'basis stapedis', 'facts': [
        ('where', 'attachment', 'core', 'Nền là tấm xương hình bầu dục nằm trong cửa sổ bầu dục; bờ của nền được dây chằng vòng giữ chặt.',
         'The base is the oval plate that occupies the oval window; the annular ligament holds its margin.', [YHN, KH, GRAY])]},
}

# joints: painted on the bones they join. "ends": (card, sentence of the row = a fact key below)
JOINTS = {
    'joint.incudomallear': {'vi': 'khớp đe – búa', 'en': 'incudomallear joint', 'la': 'articulatio incudomallearis',
        'kind': 'synovial', 'part': 'malleus', 'ends': ['malleus.head', 'incus.body'], 'facts': [
        ('identity', 'articulation', 'core', 'Khớp đe – búa là khớp hoạt dịch giữa chỏm xương búa và thân xương đe.',
         'The incudomallear joint is the synovial joint between the head of the malleus and the body of the incus.', [YHN, KH, GRAY])]},
    'joint.incudostapedial': {'vi': 'khớp đe – bàn đạp', 'en': 'incudostapedial joint', 'la': 'articulatio incudostapedialis',
        'kind': 'synovial', 'part': 'incus', 'ends': ['incus.lenticular_process', 'stapes.head'], 'facts': [
        ('identity', 'articulation', 'core', 'Khớp đe – bàn đạp là khớp hoạt dịch giữa mỏm đậu của xương đe và chỏm xương bàn đạp.',
         'The incudostapedial joint is the synovial joint between the lenticular process of the incus and the head of the stapes.', [YHN, KH, GRAY])]},
    'joint.tympanostapedial': {'vi': 'khớp nhĩ – bàn đạp', 'en': 'tympanostapedial syndesmosis', 'la': 'syndesmosis tympanostapedialis',
        'kind': 'fibrous, syndesmosis', 'part': 'stapes', 'ends': ['stapes.base', 'temporal_bone.petrous_part'], 'facts': [
        ('identity', 'articulation', 'core', 'Ở khớp nhĩ – bàn đạp, dây chằng vòng nối bờ của nền xương bàn đạp với bờ cửa sổ bầu dục.',
         'At the tympanostapedial syndesmosis the annular ligament attaches the margin of the base of the stapes to the margin of the oval window.', [YHN, KH, GRAY])]},
}

# the two muscles of the ear bones: not drawn, named on the Relations tab (bone end, nerve, the fact that says both)
MUSCLES = {
    'muscle.tensor_tympani': {'vi': 'cơ căng màng nhĩ', 'en': 'tensor tympani', 'to': 'malleus.handle', 'nerve': 'nerve.mandibular', 'fact': 'f.malleus.tensor'},
    'muscle.stapedius': {'vi': 'cơ bàn đạp', 'en': 'stapedius', 'to': 'stapes.neck', 'nerve': 'nerve.facial', 'fact': 'f.stapes.stapedius'},
}

GROUPS = {
    'middle_ear': {'vi': 'tai giữa', 'en': 'middle ear', 'la': 'auris media', 'facts': [
        ('list', 'parts', 'core', 'Tai giữa là khoang chứa khí nằm trong phần đá xương thái dương, giữa màng nhĩ và tai trong; trong khoang có chuỗi xương con. Mô hình này chỉ có ba xương con.',
         'The middle ear is an air-filled cavity in the petrous part of the temporal bone, between the tympanic membrane (eardrum) and the inner ear; it contains the auditory ossicles. This model has the three ossicles only.', [VTT, YHN, TMA])]},
    'auditory_ossicles': {'vi': 'chuỗi xương con', 'en': 'auditory ossicles', 'la': 'ossicula auditus', 'facts': [
        ('list', 'parts', 'core', 'Chuỗi xương con có ba xương, từ ngoài vào trong: xương búa, xương đe và xương bàn đạp.',
         'The three auditory ossicles are, from lateral to medial, the malleus, the incus and the stapes.', [VTT, YHN, TMA, KH, WPO]),
        ('sound', 'relation', 'core', 'Các xương này nối màng nhĩ với cửa sổ bầu dục và truyền rung động âm thanh vào tai trong.',
         'They connect the tympanic membrane with the oval window and transmit sound vibrations to the inner ear.', [VTT, TMA, KH, WPO, GRAY]),
        ('muscles', 'relation', 'extra', 'Hai cơ nhỏ, cơ căng màng nhĩ và cơ bàn đạp, co lại khi có tiếng động lớn và làm giảm rung động.',
         'Two small muscles, tensor tympani and stapedius, contract in response to loud sounds and dampen the vibrations.', [TMA, KH])]},
}
MODEL_NOTE = {'vi': 'Hình ba xương được dựng từ bản chụp một tai thật (OpenEar); bên trái là hình đối xứng của bên phải.',
              'en': 'The three bones come from a scan of one real ear (OpenEar); the left side mirrors the right.'}

TIPS = {
    'malleus': {'vi': 'Tên theo hình dạng: xương búa có chỏm và cán như một cái búa, cán búa gõ theo màng nhĩ.', 'en': 'The name is the shape: malleus is Latin for hammer. It has a head and a handle, and the handle moves with the eardrum.',
                'why_vi': 'Chỏm và cán cũng là tên hai phần chính của xương.', 'why_en': 'Head and handle are also the names of its two main parts.', 'facts': ['eardrum', 'incus'], 'sources': [VTT, GRAY, WPO]},
    'incus': {'vi': 'Búa gõ lên đe: xương búa đứng trước, xương đe nhận rung động từ xương búa rồi truyền sang xương bàn đạp.', 'en': 'The hammer strikes the anvil: incus is Latin for anvil, and it takes the vibrations from the malleus and hands them to the stapes.',
              'why_vi': 'Thứ tự búa, đe, bàn đạp cũng là thứ tự từ ngoài vào trong.', 'why_en': 'Hammer, anvil, stirrup is also the order from outside to inside.', 'facts': ['identity'], 'sources': [WPI, GRAY, WPO]},
    'stapes': {'vi': 'Hãy hình dung bàn đạp yên ngựa: hai trụ là hai nhánh, nền là chỗ đặt chân và nằm trong cửa sổ bầu dục.', 'en': 'Picture a stirrup, which is what stapes means: the two limbs are its sides, and the base is where the foot rests, set in the oval window.',
               'why_vi': 'Giữa hai trụ và nền là một lỗ hở, giống như ở bàn đạp thật.', 'why_en': 'The two limbs and the base enclose an opening, as in a real stirrup.', 'facts': ['shape', 'window'], 'sources': [VTT, TMA, WPS]},
}

# questions from the checked facts (kind, item, fact id, prompt, options with the right one first, why)
MCQ = [
    ('malleus', 'f.malleus.eardrum', 'Xương con nào dính vào màng nhĩ?', 'Which ossicle is attached to the tympanic membrane?', ['malleus', 'incus', 'stapes']),
    ('incus', 'f.incus.identity', 'Xương con nào nối hai xương con còn lại với nhau?', 'Which ossicle links the other two?', ['incus', 'malleus', 'stapes']),
    ('stapes', 'f.stapes.window', 'Xương con nào có nền nằm trong cửa sổ bầu dục?', 'Which ossicle has its base in the oval window?', ['stapes', 'incus', 'malleus']),
    ('stapes', 'f.stapes.stapedius', 'Cơ bàn đạp do thần kinh nào chi phối?', 'Which nerve supplies stapedius?', ['nerve.facial', 'nerve.mandibular', 'nerve.glossopharyngeal', 'nerve.vestibulocochlear']),
    ('malleus', 'f.malleus.tensor', 'Cơ căng màng nhĩ do nhánh của thần kinh nào chi phối?', 'A branch of which nerve supplies tensor tympani?', ['nerve.mandibular', 'nerve.facial', 'nerve.maxillary', 'nerve.glossopharyngeal']),
    ('incus.lenticular_process', 'f.incus.lenticular_process.where', 'Mỏm đậu của xương đe khớp với phần nào?', 'What does the lenticular process of the incus articulate with?', ['stapes.head', 'malleus.head', 'stapes.base', 'malleus.handle']),
    ('malleus.head', 'f.malleus.head.where', 'Chỏm xương búa khớp với phần nào?', 'What does the head of the malleus articulate with?', ['incus.body', 'incus.lenticular_process', 'stapes.head', 'incus.short_limb']),
]
FILL = [
    ('stapes', 'f.stapes.identity', 'Xương nhỏ nhất của cơ thể là ____.', 'The smallest bone of the body is the ____.', 'stapes'),
    ('malleus', 'f.malleus.identity', 'Xương lớn nhất trong ba xương con là ____.', 'The largest of the three ossicles is the ____.', 'malleus'),
    ('stapes.base', 'f.stapes.base.where', 'Phần xương bàn đạp nằm trong cửa sổ bầu dục là ____.', 'The part of the stapes that fills the oval window is the ____.', 'stapes.base'),
]
