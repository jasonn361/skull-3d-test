"""What the cards of the five muscles of the ear say, line by line with its sources (read by content.py).

Groups, names and order: VTT, p. 30 ("Các cơ tai: gồm cơ tai trước, tai sau và tai trên") and p. 147 (6.2.2.2.4 "Các cơ của chuỗi xương
con"), Latin and English: Terminologia Anatomica (A04.1.03.020 to .022, A15.3.02.061 and .062). Every line has two sources or more that say the same;
our own wording. Two things the book says and the cards do not:
  "TK III" for the tensor tympani (p. 147): a misprint, every other source has the mandibular nerve (V3), so it says that
  the tensor tympani as the muscle "for soft and low sounds", the stapedius for "high" ones: no second source; others say both answer loud sounds
How far the ear bones move (the Plays): plays.py."""

VTT, HN_HEAD, HN_EAR, GRAY, GRAYX = 'vtt-bai-giang-giai-phau-2026', 'tyh-co-dau', 'tyh-tai', 'gray1918-auditory-ossicles', 'gray1918-external-ear'
IM, WPS, WPA, WPP, WPE = 'imaios-extrinsic-auricular-muscles', 'wp-superior-auricular-muscle', 'wp-anterior-auricular-muscle', 'wp-posterior-auricular-muscle', 'wp-outer-ear'
ES, EA, EP, ET = 'els-auricularis-superior', 'els-auricularis-anterior', 'els-auricularis-posterior', 'els-tensor-tympani'
KT, KS, WT, WS, RT, RS, RM, RP, TF = 'kh-tensor-tympani', 'kh-stapedius', 'wp-tensor-tympani', 'wp-stapedius', 'rp-tensor-tympani', 'rp-stapedius', 'rp-middle-ear-nerves-mnemonic', 'rp-auricularis-posterior', 'tf-auricular-muscles'
HUT, CHO, PANG, DAV = 'huettenbrink-1989', 'cho-ravicz-puria-2023', 'pang-peake-1985', 'davies-2016-neuro-otology'

NEW_SOURCES = [      # id, title, publisher, address
    (IM, 'Extrinsic auricular muscles (IMAIOS e-Anatomy)', 'imaios', 'https://www.imaios.cn/en/e-anatomy/anatomical-structures/extrinsic-auricular-muscles-1541081860'),
    (WPS, 'Superior auricular muscle', 'wikipedia', 'https://en.wikipedia.org/wiki/Superior_auricular_muscle'),
    (WPA, 'Anterior auricular muscle', 'wikipedia', 'https://en.wikipedia.org/wiki/Anterior_auricular_muscle'),
    (WPP, 'Posterior auricular muscle', 'wikipedia', 'https://en.wikipedia.org/wiki/Posterior_auricular_muscle'),
    (WPE, 'Outer ear', 'wikipedia', 'https://en.wikipedia.org/wiki/Outer_ear'),
    (ES, 'Auricularis superior muscle (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/muscular-system/muscles-of-head/auricularis-superior-muscle/19126'),
    (EA, 'Auricularis anterior muscle (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/muscular-system/muscles-of-head/auricularis-anterior-muscle/23524'),
    (EP, 'Auricularis posterior muscle (Elsevier Complete Anatomy)', 'elsevier', 'https://elsevier.com/resources/anatomy/muscular-system/muscles-of-head/auricularis-posterior-muscle/22262'),
    (ET, 'Tensor tympani (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/muscular-system/muscles-of-head/tensor-tympani/18258'),
    (GRAYX, 'The External Ear (Gray\'s Anatomy, 1918; theodora.com)', 'theodora', 'https://www.theodora.com/anatomy/the_external_ear.html'),
    (RP, 'Posterior auricular muscle (Radiopaedia)', 'radiopaedia', 'https://www.radiopaedia.org/articles/posterior-auricular-muscle?lang=us'),
    (TF, 'Auricular muscles (Taylor & Francis Knowledge Centers)', 'taylorandfrancis', 'https://taylorandfrancis.com/knowledge/Medicine_and_healthcare/Anatomy/Auricular_muscles'),
    (KT, 'Tensor tympani muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/tensor-tympani-muscle'),
    (KS, 'Stapedius muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/stapedius-muscle'),
    (WT, 'Tensor tympani muscle', 'wikipedia', 'https://en.wikipedia.org/wiki/Tensor_tympani'),
    (WS, 'Stapedius muscle', 'wikipedia', 'https://en.wikipedia.org/wiki/Stapedius_muscle'),
    (RT, 'Tensor tympani muscle (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/44102'),
    (RS, 'Stapedius muscle (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/stapedius?lang=gb'),
    (RM, 'Innervation of the muscles of the middle ear (mnemonic) (Radiopaedia)', 'radiopaedia', 'https://images.radiopaedia.org/articles/innervation-of-the-muscles-of-the-middle-ear-mnemonic?lang=us'),
    (HUT, 'Movement of the ear ossicles by middle ear muscle contraction (Laryngorhinootologie 1989;68:614, PMID 2604816)', 'pubmed', 'https://corpora.tika.apache.org/base/docs/govdocs1/040/040464.html'),
    (CHO, 'Cho, Ravicz and Puria 2023: Human middle-ear muscle pulls change tympanic-membrane shape and low-frequency middle-ear transmission (Hearing Research 430)', 'sciencedirect',
     'https://www.sciencedirect.com/science/article/abs/pii/S0378595523000333'),
    (PANG, 'Pang and Peake 1985: the stapedius muscle and the motion of the stapes (Mechanics of Hearing)', 'mechanicsofhearing', 'https://www.mechanicsofhearing.org/mohdl/pdfs/MoH/MoH1985/Pang-Peake-MoHProceedings-1985.pdf'),
    (DAV, 'Stapedius muscle: an overview (Davies, Neuro-Otology, Handbook of Clinical Neurology 2016, on ScienceDirect Topics)', 'sciencedirect',
     'https://www.sciencedirect.com/topics/veterinary-science-and-veterinary-medicine/stapedius-muscle'),
]

# (vi, en) names; group; the five lines of the info block: vi, en, sources, bones the end is on; `more`: kind, vi, en, sources
MUSCLES = {
    'auricularis_anterior': dict(
        names=('cơ tai trước', 'auricularis anterior'), group='hn_auricular', home='head_face',
        origin=('bờ ngoài cân trên sọ và mạc thái dương, ở phía trước tai', 'the lateral border of the epicranial aponeurosis and the temporal fascia, in front of the ear', [HN_HEAD, GRAYX, EA, WPA, IM], []),
        insertion=('phía trước gờ nhĩ luân của loa tai', 'the anterior part of the helix of the auricle', [HN_HEAD, GRAYX, EA, WPA, IM], ['ear.auricular_cartilage.helix']),
        action=('kéo loa tai ra trước và lên trên; ở người, cơ thường kém phát triển và không có chức năng', 'draws the auricle forwards and upwards; in humans it is usually poorly developed and has no function', [VTT, HN_HEAD, GRAYX, EA, TF]),
        nerve=('thần kinh mặt (dây VII), nhánh thái dương', 'facial nerve (CN VII), temporal branch', [GRAYX, EA, WPA, IM]),
        blood=('động mạch thái dương nông và động mạch tai sau', 'the superficial temporal and posterior auricular arteries', [EA, IM]),
        more=[('identity', 'Đây là cơ nhỏ nhất trong ba cơ tai.', 'It is the smallest of the three auricular muscles.', [GRAYX, EA, WPA])],
        tip=('Tên cơ nói lên vị trí và hướng kéo của cơ: cơ tai trước nằm trước tai và kéo loa tai ra trước.', 'The name gives its position and the direction of its pull: auricularis anterior lies in front of the ear and draws the auricle forwards.')),
    'auricularis_posterior': dict(
        names=('cơ tai sau', 'auricularis posterior'), group='hn_auricular', home='head_face',
        origin=('mỏm chũm xương thái dương', 'the mastoid process of the temporal bone', [HN_HEAD, GRAYX, EP, WPP, IM], ['temporal_bone.mastoid_process']),
        insertion=('chỗ lồi của xoắn tai, ở mặt sau loa tai', 'the eminence of the concha, on the posterior surface of the auricle', [HN_HEAD, GRAYX, EP, IM], ['ear.auricular_cartilage.concha']),
        action=('kéo loa tai ra sau; ở người, cơ thường kém phát triển và không có chức năng', 'draws the auricle backwards; in humans it is usually poorly developed and has no function', [VTT, HN_HEAD, GRAYX, EP, TF]),
        nerve=('thần kinh mặt (dây VII), nhánh tai sau', 'facial nerve (CN VII), posterior auricular nerve', [GRAYX, EP, WPP, IM, RP]),
        blood=('động mạch tai sau', 'the posterior auricular artery', [EP, WPP, RP]),
        more=[('structure', 'Cơ gồm hai hoặc ba bó sợi.', 'It consists of two or three bundles of fibres.', [GRAYX, WPP, RP])],
        tip=('Tên cơ nói lên vị trí và hướng kéo của cơ: cơ tai sau nằm sau tai và kéo loa tai ra sau.', 'The name gives its position and the direction of its pull: auricularis posterior lies behind the ear and draws the auricle backwards.')),
    'auricularis_superior': dict(
        names=('cơ tai trên', 'auricularis superior'), group='hn_auricular', home='head_face',
        origin=('cân trên sọ và mạc thái dương, ở phía trên tai', 'the epicranial aponeurosis and the temporal fascia, above the ear', [HN_HEAD, GRAYX, ES, WPS, IM], []),
        insertion=('phần trên mặt sau loa tai', 'the upper part of the posterior surface of the auricle', [HN_HEAD, GRAYX, ES, WPS], ['ear.auricular_cartilage']),
        action=('kéo loa tai lên trên; ở người, cơ thường kém phát triển và không có chức năng', 'draws the auricle upwards; in humans it is usually poorly developed and has no function', [VTT, HN_HEAD, GRAYX, ES, TF]),
        nerve=('thần kinh mặt (dây VII), nhánh thái dương', 'facial nerve (CN VII), temporal branch', [GRAYX, ES, WPS, IM]),
        blood=('động mạch thái dương nông và động mạch tai sau', 'the superficial temporal and posterior auricular arteries', [ES, IM]),
        more=[('identity', 'Đây là cơ lớn nhất trong ba cơ tai.', 'It is the largest of the three auricular muscles.', [GRAYX, ES, WPS])],
        tip=('Tên cơ nói lên vị trí và hướng kéo của cơ: cơ tai trên nằm trên tai và kéo loa tai lên trên.', 'The name gives its position and the direction of its pull: auricularis superior lies above the ear and draws the auricle upwards.')),
    'tensor_tympani': dict(
        names=('cơ căng màng nhĩ', 'tensor tympani'), group='hn_ossicular', home='ear',
        origin=('phần sụn của vòi tai và phần cánh lớn xương bướm kề bên; bụng cơ nằm trong một ống xương riêng', 'the cartilaginous part of the auditory tube and the adjoining greater wing of the sphenoid bone; the belly lies in its own bony canal',
                [VTT, HN_EAR, GRAY, KT, ET], ['sphenoid_bone.greater_wing']),
        insertion=('phần trên cán xương búa', 'the upper part of the handle of the malleus', [VTT, HN_EAR, GRAY, KT], ['malleus.handle']),
        action=('kéo cán xương búa vào trong, làm căng màng nhĩ và ấn xương bàn đạp vào cửa sổ bầu dục', 'draws the handle of the malleus medially, which tenses the tympanic membrane (eardrum) and presses the stapes into the oval window', [VTT, HN_EAR, HUT]),
        nerve=('một nhánh của thần kinh hàm dưới (V3)', 'a branch of the mandibular nerve (V3)', [HN_EAR, GRAY, KT, RT]),
        blood=('động mạch nhĩ trên, nhánh của động mạch màng não giữa', 'the superior tympanic artery, a branch of the middle meningeal artery', [KT, ET, WT]),
        more=[], play=True,
        tip=('Tên cơ nói lên động tác của cơ: cơ căng màng nhĩ kéo cán xương búa vào trong và làm căng màng nhĩ.', 'The name gives its action: tensor tympani draws the handle of the malleus medially and tenses the tympanic membrane.'),
        why=('Cơ còn lại của tai giữa mang tên xương mà cơ bám tận: cơ bàn đạp.', 'The other muscle of the middle ear is named after the bone it inserts on: stapedius.'), told=('action',),
        role=('Stiffens the chain of auditory ossicles, so that loud sounds are damped before they reach the inner ear.', 'Làm chuỗi xương con cứng lại, nhờ đó âm thanh lớn được giảm bớt trước khi truyền vào tai trong.', [WT, RT], [['damp', 'reduc', 'loud'], ['sound', 'noise']])),
    'stapedius': dict(
        names=('cơ bàn đạp', 'stapedius'), group='hn_ossicular', home='ear',
        origin=('gò tháp ở thành sau hòm nhĩ', 'the pyramidal eminence on the posterior wall of the tympanic cavity', [VTT, HN_EAR, GRAY, KS], []),
        insertion=('cổ xương bàn đạp', 'the neck of the stapes', [VTT, HN_EAR, GRAY, KS, WS], ['stapes.neck']),
        action=('kéo chỏm xương bàn đạp ra sau, đưa phần trước của nền xương ra khỏi cửa sổ bầu dục và làm giảm rung động truyền vào tai trong',
                'draws the head of the stapes backwards, which tilts the anterior part of its base out of the oval window and reduces the vibrations that reach the inner ear', [VTT, GRAY, HUT, DAV]),
        nerve=('thần kinh mặt (dây VII), nhánh cơ bàn đạp', 'facial nerve (CN VII), nerve to stapedius', [HN_EAR, GRAY, KS, WS]),
        blood=('nhánh bàn đạp của động mạch tai sau', 'the stapedial branch of the posterior auricular artery', [KS, WS]),
        more=[('identity', 'Đây là cơ vân nhỏ nhất của cơ thể, bám tận vào xương nhỏ nhất.', 'It is the smallest skeletal muscle of the body, and it inserts on the smallest bone.', [WS, RM, 'wp-stapes']),
              ('clinical', 'Khi cơ bị liệt, ví dụ trong liệt mặt, âm thanh bình thường trở nên quá to (tăng thính).', 'When it is paralysed, for example in facial palsy, ordinary sounds seem too loud (hyperacusis).', [HN_EAR, WS])],
        tip=('Cơ nhỏ nhất bám tận vào xương nhỏ nhất: cơ bàn đạp và xương bàn đạp mang cùng một tên.', 'The smallest muscle inserts on the smallest bone, and the two share a name: stapedius and stapes.'), play=True,
        why=('Xương bàn đạp là xương nhỏ nhất của cơ thể.', 'The stapes is the smallest bone of the body.'), told=('identity', 'insertion'),
        role=('Protects the inner ear from loud sounds by holding the stapes back.', 'Bảo vệ tai trong khỏi âm thanh quá lớn bằng cách giữ xương bàn đạp lại.', [WS, KS], [['damp', 'loud'], ['stapes']])),
}
# the three that have no Play say why (VTT, p. 30)
NO_PLAY = ('Vì vậy cơ này không có phần “Xem cơ co”.', 'That is why it has no “Play”.')
# their models: what they are made from (the note under a card)
NOTE = {
    'hn_auricular': ('Mô hình của cơ này được dựng trên chính hộp sọ và sụn loa tai của trang theo các số đo và hình vẽ đã công bố, vì chưa có mô hình nào dùng được tự do.',
                     'The model of this muscle is drawn on this site’s own skull and ear cartilage from published measurements and drawings, because no freely usable model of it exists yet.'),
    'hn_ossicular': ('Mô hình của cơ này được dựng theo ảnh các lát cắt của một tai thật (OpenEar); bên trái là hình đối xứng của bên phải.',
                     'The model of this muscle is drawn after photographed slices of one real ear (OpenEar); the left side mirrors the right.'),
}
GROUPS = {   # id: names, region, after which group; its members in the book's order; sources of the list
    'hn_auricular': (('Các cơ tai', 'Auricular muscles'), 'head_face', ['auricularis_anterior', 'auricularis_posterior', 'auricularis_superior'], [VTT, HN_HEAD, IM]),
    'hn_ossicular': (('Các cơ của chuỗi xương con', 'Muscles of the auditory ossicles'), 'ear', ['tensor_tympani', 'stapedius'], [VTT, HN_EAR, GRAY]),
}
# a circulating mnemonic, for both muscles of the ear bones
ST = ('“S – S, T – T” (giữ nguyên tiếng Anh): Stapedius – Seventh, cơ bàn đạp do dây VII chi phối; Tensor Tympani – Trigeminal, cơ căng màng nhĩ do dây V (nhánh V3) chi phối.',
      'S with S, T with T: Stapedius, Seventh nerve (CN VII); Tensor Tympani, Trigeminal nerve (CN V, its branch V3).',
      'Cơ căng màng nhĩ bám tận vào xương búa, cơ bàn đạp bám tận vào xương bàn đạp.', 'Tensor tympani inserts on the malleus, stapedius on the stapes.', [RM, KT, KS])
