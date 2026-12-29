#!/usr/bin/env python3
"""Muscle ends as the books of each language have them: Vietnamese after the Võ Trường Toản (VTT) lecture, English after
the English books (Terminologia Anatomica, Gray's, Moore, OpenStax).

The person, 2026-12-28: "For the English why are we referring to Vietnamese textbooks? There are plenty of English sources.
Did i not tell you that differs languages should have different versions of information localized specifically for that
language?!" So `vi` and `en` of a fact here are two texts, each after its own books, and neither is a translation of the
other. `sources` is one list: the language of each source stands in content/sources.json, and each language has two of its
own or, in Vietnamese, the book and the texts that name the same places. What the English books say of each end, and where:
/mnt/project-files/wording/english-sources/muscle-ends.md. Where the two books name other ENDS:
  - ROWS writes the bones' rows of both languages, each with its "langs" (js/content.js langOk)
  - TURNED writes the two landmark cards of a muscle whose ends change places (rectus abdominis)
  - muscle_ends.py has the rows of the muscle's own pack (VI, EN), tools/soft_questions/ends.py the answers (ENDS_EN)

How the Vietnamese ends came about. On 2026-12-22 every origin and insertion line of the 205 muscles was read against the VTT book, and twelve said
something else than the book. The person: "Follow the vtt book". Ten follow it here. Two are misprints of the book
and stay as they are: obliquus capitis inferior arises from the axis (p. 36 prints the atlas for both ends), and the
levatores costarum from C7 (p. 58 prints T7; the book's own nerve line shows it).

The text of a checked fact is also its line on the cards: on the muscle's card, on the landmark cards of its two ends
and on the card of the bone. For each end below this tool writes
  - the fact: its text, which end it is, its bones and its sources. The book stands first, then the texts that say
    the same; where the book stands alone (which end of rectus abdominis is the origin, the outer rim of the orbit,
    the skin below the chin alone), the texts that name the same places. A bone's own sentence on the muscle says
    "attaches to", as the pubic crest's always did: which end it is stands in the row
  - every card line that stands on that fact alone
  - the rows of the bones' packs that name an end the other way round in one language (rectus abdominis)
The rows of the muscles' own packs come from muscle_ends.py (muscles.py), the painted areas from
tools/soft_landmarks/build.py --only part:end (attach_extra.json for the skin of the platysma), the questions from
tools/soft_questions (ends.py, then build.py --keep). The builders' own tables say the same lines
(tools/trunk_muscles/data.py, tools/head_neck/data.py, tools/muscles/leg_info.py, tools/arm_muscles/data.py).

An eleventh followed on 2026-12-23: the pectoralis major's line on the clavicle stands in the bone's pack, so the first
reading had missed it. The book (p. 83) gives the muscle three parts with an origin each, and the inner two thirds of
the clavicle where the app had the inner third. Its part on the abdomen had no line at all: `after` puts a new fact
behind another one, and LINES says which lines stand together on the muscle's own card.

Beside the ten: serratus posterior superior arises from C6 to T2 in the book and in Y Hà Nội's lesson, not from C7 to
T3, and our model lies on C6 to T2; its action speaks of "the upper ribs", since ribs 2 to 5 are no longer its own.
It is the one muscle whose model had to move, a rib higher (tools/trunk_muscles/sps_ribs.py), and whose Play raised
ribs that are no longer its own (tools/motions/known.py: ribs 1 to 4 now).

On 2026-12-28 the pages on the muscles of head, neck and trunk were read again, this time with what each muscle does and
with the pelvic floor (p. 334 to 340), which the first reading had left out (the whole list:
/muscle-models/vtt-survey-head-neck-trunk.md of the project files). Nine Vietnamese lines follow the book since then, each
where a second text says the same, and their English says what the English books say: what the internal intercostals, the rotatores, the multifidus, the interspinales and the
intertransversarii do (their Plays showed the book's movement already), where the obliquus capitis superior ends and the
ischiocavernosus arises, and the three to five tendinous intersections of rectus abdominis. What only the book says is
left out, as a disputed fact is: that the internal intercostals of the upper four or five spaces raise the ribs (p. 58), that
the intertransversarii extend the spine (p. 71), the count of vertebrae the semispinalis and the multifidus cross (p. 70),
and "ngành ngồi mu" for the superficial transverse perineal muscle, where three texts name the ischial ramus, its back part
(p. 337). The subcostal muscles raise the ribs in the book (p. 59) and lower them in every other text read (Gray's 41st
edition by way of Elsevier's Complete Anatomy, StatPearls, TeachMeAnatomy, Wikipedia, a university's tables; Y Hà Nội gives
them no action): the Vietnamese line names no direction, the English one says that they lower them, and their Play shows that.

    python3 tools/relations/vtt_ends.py            writes what differs, says what it wrote
    python3 tools/relations/vtt_ends.py --check    writes nothing; exit 1 when something is left to do

Run it after a builder of a muscle pack, then muscles.py, names.py and across.mjs.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')) + '/'
VTT = 'vtt-bai-giang-giai-phau-2026'
YHN_TRUNK, YHN_FOOT, YHN_HEAD = 'tyh-co-mac-co-than', 'tyh-co-cang-chan-ban-chan', 'tyh-co-dau'
RIBS = ['rib_%d_r' % n for n in (1, 2, 3, 4)]
PUBIC_CREST = dict(vi='Cơ thẳng bụng bám vào mào mu.', en='Rectus abdominis arises from the pubic crest.', relation='insertion', sources=[VTT, 'wp-pubis', 'grays-hip-bone'])

# (pack, fact): what the fact says now. vi and en: its text, each after its own books (left out: the text stays). The page of
# the VTT book beside each; `bones` are those that the model shows
FACTS = {
    # rectus abdominis, p. 63: from the xiphoid process and the cartilages down to the pubis. In every English book it arises from
    # the pubis and inserts above (Gray's, Moore, OpenStax, Duke, TeachMeAnatomy, Wikipedia)
    ('thorax_muscles', 'f.rectus_abdominis.origin'): dict(
        vi='Nguyên ủy: mặt trước mỏm mũi kiếm và các sụn sườn V đến VII.', en='Origin: the pubic crest and the pubic symphysis.',
        bones=['xiphoid_process', 'cartilage.costal_5_r', 'cartilage.costal_6_r', 'cartilage.costal_7_r'],
        sources=[VTT, 'duke-abdominal-wall', 'wp-rectus-abdominis']),
    ('thorax_muscles', 'f.rectus_abdominis.insertion'): dict(
        vi='Bám tận: xương mu, ở mào mu và khớp mu.', en='Insertion: the xiphoid process and costal cartilages 5 to 7.',
        bones=['hip_bone.pubic_crest', 'joint.pubic_symphysis'], sources=[VTT, 'duke-abdominal-wall', 'wp-rectus-abdominis']),
    ('thorax', 'f.xiphoid_process.rectus_abdominis'): dict(
        vi='Cơ thẳng bụng bám vào mặt trước mỏm mũi kiếm.', en='Rectus abdominis inserts on the anterior surface of the xiphoid process.',
        relation='origin', sources=[VTT, 'kh-sternum', 'wp-xiphoid-process']),
    ('lower_limb', 'f.hip_bone.pubic_crest.rectus_abdominis'): PUBIC_CREST,
    ('pelvis', 'f.hip_bone.pubic_crest.rectus_abdominis'): PUBIC_CREST,
    # levator labii superioris, p. 32
    ('head_muscles', 'f.muscle.levator_labii_superioris.origin'): dict(
        vi='Nguyên ủy: bờ ngoài ổ mắt và mặt ngoài xương gò má.', en='Origin: the lateral margin of the orbit and the lateral surface of the zygomatic bone.',
        bones=['zygomatic_bone'], sources=[VTT, YHN_HEAD]),
    # platysma, p. 36
    ('neck_muscles', 'f.muscle.platysma.insertion'): dict(
        vi='Bám tận: da phía dưới cằm.', en='Insertion: the skin below the chin.', bones=[], sources=[VTT, YHN_TRUNK]),
    # flexor hallucis brevis, p. 131
    ('lower_limb_muscles', 'f.m.flexor_hallucis_brevis.o'): dict(
        vi='Nguyên ủy: mặt gan chân của ba xương chêm (trong, giữa, ngoài) và dây chằng gót hộp gan chân.',
        en='Origin: the plantar surfaces of the three cuneiforms (medial, intermediate, lateral) and the plantar calcaneocuboid ligament.',
        sources=[VTT, 'wp-flexor-hallucis-brevis']),
    # adductor hallucis, p. 131
    ('lower_limb_muscles', 'f.m.adductor_hallucis.o'): dict(
        vi='Nguyên ủy: đầu chéo ở xương hộp, xương chêm ngoài và nền xương đốt bàn chân II, III; đầu ngang ở các khớp đốt bàn chân – đốt ngón chân III đến V.',
        en='Origin: the oblique head arises from the cuboid, the lateral cuneiform and the bases of metatarsals 2 and 3; the transverse head from the metatarsophalangeal joints of toes 3 to 5.',
        sources=[VTT, YHN_FOOT]),
    # flexor digiti minimi brevis of the foot, p. 132
    ('lower_limb_muscles', 'f.m.flexor_digiti_minimi_brevis.o'): dict(
        vi='Nguyên ủy: lồi xương hộp và nền xương đốt bàn chân V.', en='Origin: the base of the fifth metatarsal.',
        sources=[VTT, YHN_FOOT, 'tma-foot-muscles', 'openstax-ap2e-lower-limb-muscles']),
    # flexor pollicis brevis, p. 93
    ('upper_limb_muscles', 'f.upper_limb_muscles.flexor_pollicis_brevis.origin.1'): dict(
        vi='Cơ gấp ngón cái ngắn có nguyên ủy ở mạc giữ gân gấp và củ xương thang (đầu nông), ở xương thê và xương cả (đầu sâu).',
        en='Flexor pollicis brevis arises from the flexor retinaculum and the tubercle of the trapezium (superficial head), and from the trapezoid and the capitate (deep head).',
        bones=['trapezium.tubercle', 'trapezoid', 'capitate'], sources=[VTT, 'wp-flexor-pollicis-brevis', 'els-flexor-pollicis-brevis']),
    # flexor carpi radialis, p. 88
    ('upper_limb_muscles', 'f.upper_limb_muscles.flexor_carpi_radialis.insertion.2'): dict(
        vi='Cơ gấp cổ tay quay bám tận vào nền xương bàn tay II.', en='Flexor carpi radialis inserts on the bases of the second and third metacarpals.',
        bones=['metacarpal_2.base'], sources=[VTT, 'tma-anterior-forearm', 'wp-list-skeletal-muscles']),
    # extensor digiti minimi, p. 90
    ('upper_limb_muscles', 'f.upper_limb_muscles.extensor_digiti_minimi.insertion.2'): dict(
        vi='Cơ duỗi ngón út bám tận vào mặt mu đốt gần ngón tay V.', en='Extensor digiti minimi inserts on the extensor expansion over the dorsum of the proximal phalanx of the little finger.',
        bones=['proximal_phalanx_hand_5'], sources=[VTT, 'wp-list-skeletal-muscles', 'gray1918-forearm-muscles']),
    # pectoralis major, p. 83 and 84: "Phần đòn: bám vào 2/3 trong bờ trước xương đòn. Phần ức sườn: bám vào xương ức, sụn sườn I
    # đến 6 và xương sườn 5 đến 6. Phần bụng: bám vào bao cơ thẳng bụng." (in front of the ribs that sheath is the aponeurosis of
    # the external oblique alone, as the other two texts say)
    ('upper_limb', 'f.clavicle.pectoralis_major'): dict(
        vi='Phần đòn của cơ ngực lớn có nguyên ủy ở 2/3 trong bờ trước xương đòn.',
        en='The clavicular head of pectoralis major arises from the anterior surface of the medial two-thirds of the clavicle.',
        sources=[VTT, 'tma-pectoral-muscles', 'wp-clavicle']),
    ('upper_limb_muscles', 'f.upper_limb_muscles.pectoralis_major.from.clavicle.pectoralis_major'): dict(
        depth='core', vi='Phần đòn của cơ ngực lớn có nguyên ủy ở 2/3 trong bờ trước xương đòn.',
        en='The clavicular head of pectoralis major arises from the anterior surface of the medial two-thirds of the clavicle.',
        sources=[VTT, 'tma-pectoral-muscles', 'wp-clavicle']),
    ('upper_limb_muscles', 'f.upper_limb_muscles.pectoralis_major.origin.1'): dict(
        vi='Phần ức sườn của cơ ngực lớn có nguyên ủy ở mặt trước xương ức, các sụn sườn I đến VI và xương sườn V, VI.',
        en='The sternocostal head of pectoralis major arises from the anterior surface of the sternum, costal cartilages 1 to 6 and ribs 5 and 6.',
        sources=[VTT, 'tma-pectoral-muscles', 'wp-list-skeletal-muscles']),
    ('upper_limb_muscles', 'f.upper_limb_muscles.pectoralis_major.origin.2'): dict(
        after='f.upper_limb_muscles.pectoralis_major.origin.1',
        vi='Phần bụng của cơ ngực lớn có nguyên ủy ở bao cơ thẳng bụng (cân cơ chéo bụng ngoài).',
        en='The abdominal part of pectoralis major arises from the rectus sheath (the aponeurosis of the external oblique).',
        bones=[], sources=[VTT, 'tma-pectoral-muscles', 'wp-pectoralis-major']),
    # serratus posterior superior, p. 69
    ('back_muscles', 'f.serratus_posterior_superior.origin'): dict(
        vi='Nguyên ủy: dây chằng gáy và mỏm gai các đốt sống từ cổ VI đến ngực II.', en='Origin: the nuchal ligament and the spinous processes of C6 to T2.',
        bones=['vertebra_c6.spinous_process', 'vertebra_c7.spinous_process', 'vertebra_t1.spinous_process', 'vertebra_t2.spinous_process'],
        sources=[VTT, YHN_TRUNK]),
    ('back_muscles', 'f.serratus_posterior_superior.insertion'): dict(
        vi='Bám tận: bờ trên và mặt ngoài các xương sườn I đến IV.', en='Insertion: the superior borders and external surfaces of ribs 1 to 4.',
        bones=RIBS, sources=[VTT, YHN_TRUNK]),
    ('back_muscles', 'f.serratus_posterior_superior.action'): dict(
        vi='Nâng các xương sườn trên.', en='Elevates the upper ribs.', sources=[VTT, 'tma-back-intermediate', 'wp-serratus-posterior-superior']),
    # ---- 2026-12-28: what the muscles do, and the pelvic floor
    # internal intercostals, p. 58: "hạ sườn trong động tác thở ra". (The line said only that they steady the ribs in quiet
    # breathing, which one text says and Wikipedia does not)
    ('thorax_muscles', 'f.internal_intercostals.action'): dict(
        vi='Hạ các xương sườn khi thở ra.', en='Depress the ribs during forced expiration.',
        sources=[VTT, 'tma-thoracic-cage-muscles', 'wp-internal-intercostal']),
    # subcostal muscles, p. 59: "nâng xương sườn nên là cơ hít vào"; every other text: they lower the ribs. The Vietnamese line
    # names no direction; the English one says what every English book says
    ('thorax_muscles', 'f.subcostales.action'): dict(
        vi='Vận động các xương sườn khi thở.', en='Depress the ribs during expiration.',
        sources=[VTT, 'tma-thoracic-cage-muscles', 'wp-subcostales']),
    # rectus abdominis, p. 63: "có 3 - 5 trẽ gân ngang"; the English books: three, "sometimes one or two additional" ones
    ('thorax_muscles', 'f.rectus_abdominis.tendinous_intersections'): dict(
        vi='Ba đến năm trẽ gân ngang chia cơ thẳng bụng thành nhiều múi; ba trẽ gân thường gặp nằm ngang mức rốn, ngang đầu mỏm mũi kiếm '
           'và ở khoảng giữa hai mức này; các trẽ gân này dính chặt vào lá trước bao cơ thẳng bụng.',
        en='Three tendinous intersections divide rectus abdominis into bellies: one at the level of the umbilicus, one at the tip of the '
           'xiphoid process and one about midway between; they are fused to the anterior layer of the rectus sheath.',
        sources=[VTT, 'wp-tendinous-intersection', 'kh-anterior-abdominal-muscles']),
    # semispinalis, multifidus and rotatores, p. 70: "Chức năng: các cơ này là xoay cột sống"
    ('back_muscles', 'f.rotatores.action'): dict(
        vi='Xoay cột sống; có nhiều thụ thể cảm giác bản thể, giúp nhận biết vị trí của các đốt sống.',
        en='Rotate the vertebral column; they are rich in proprioceptors and sense the position of the vertebrae.',
        sources=[VTT, 'elsevier-rotatores', 'kh-rotatores', 'tma-back-intrinsic', 'wp-rotatores']),
    ('back_muscles', 'f.multifidus.action'): dict(
        vi='Duỗi, nghiêng sang bên và xoay cột sống.', en='Extends the vertebral column, flexes it laterally and rotates it.',
        sources=[VTT, 'openstax-ap2e-axial-muscles', 'wp-multifidus']),
    # interspinales, p. 71: "tác dụng duỗi cột sống"
    ('back_muscles', 'f.interspinales.action'): dict(
        vi='Duỗi và giữ vững cột sống.', en='Extend and stabilise the vertebral column.',
        sources=[VTT, 'elsevier-interspinales-lumborum', 'tma-back-intrinsic', 'openstax-ap2e-axial-muscles']),
    # intertransversarii, p. 71: "tác dụng duỗi và nghiêng cột sống"; no other text has them extend it
    ('back_muscles', 'f.intertransversarii.action'): dict(
        vi='Nghiêng cột sống sang bên và giữ vững cột sống.', en='Flex the vertebral column laterally and stabilise it.',
        sources=[VTT, 'wp-intertransversarii', 'radiopaedia-intertransversarii', 'tma-back-intrinsic', 'openstax-ap2e-axial-muscles']),
    # obliquus capitis superior, p. 36: "Bám tận: đường gáy trên và dưới xương chẩm"
    ('neck_muscles', 'f.muscle.obliquus_capitis_superior.insertion'): dict(
        vi='Bám tận: xương chẩm, giữa đường gáy trên và đường gáy dưới.', en='Insertion: the occipital bone between the superior and inferior nuchal lines.',
        bones=['occipital_bone.superior_nuchal_line', 'occipital_bone.inferior_nuchal_line'],
        sources=[VTT, 'tma-suboccipital', 'wp-obliquus-capitis-superior']),
    # ischiocavernosus, p. 337: "bám ở ụ ngồi và ngành ngồi mu"
    ('pelvic_muscles', 'f.ischiocavernosus.origin'): dict(
        vi='Nguyên ủy: ụ ngồi và ngành ngồi mu.', en='Origin: the ischial tuberosity and the ischiopubic ramus.',
        bones=['hip_bone.ischial_tuberosity', 'hip_bone.ischiopubic_ramus'], sources=[VTT, 'wp-ischiocavernosus', 'kh-ischiocavernosus']),
}

# (pack, muscle, place): a bone's rows that name another end in each language. The pack keeps one row for each, with its "langs"
ROWS = {
    ('thorax', 'muscle.rectus_abdominis', 'xiphoid_process'): {'vi': 'origin', 'en': 'insertion'},
    ('lower_limb', 'muscle.rectus_abdominis', 'hip_bone.pubic_crest'): {'vi': 'insertion', 'en': 'origin'},
    ('pelvis', 'muscle.rectus_abdominis', 'hip_bone.pubic_crest'): {'vi': 'insertion', 'en': 'origin'},
}

# (pack, muscle): its landmark cards ".origin" and ".insertion" lie where the Vietnamese book has them; in the English books that
# place is the other end. The card keeps its id (notes and progress stand on it) and has the English name and line of that end
TURNED = {('thorax_muscles', 'muscle.rectus_abdominis'): {'origin': 'insertion', 'insertion': 'origin'}}

# (pack, card): the lines that stand together among the core lines of a muscle's own card, in this order
LINES = {
    ('upper_limb_muscles', 'muscle.pectoralis_major'): [
        'f.upper_limb_muscles.pectoralis_major.from.clavicle.pectoralis_major', 'f.upper_limb_muscles.pectoralis_major.origin.1',
        'f.upper_limb_muscles.pectoralis_major.origin.2'],
}

# (pack, tip): a memory tip that said what its fact said before
TIPS = {
    # "mỗi cơ được ba trẽ gân ngang chia": three to five in the book (p. 63), the three above the navel make the six. English: three
    ('thorax_muscles', 'muscle.rectus_abdominis.t1'): dict(
        vi='“Sáu múi” bụng là hai cơ thẳng bụng: ở phía trên rốn, ba trẽ gân ngang thường gặp chia mỗi cơ thành ba múi.',
        en='The “six-pack” is the two recti, each divided by three tendinous intersections into three bellies above the umbilicus.',
        sources=[VTT, 'wp-tendinous-intersection', 'kh-anterior-abdominal-muscles']),
}

# texts read for the lines above that the app did not name yet
SOURCES = [{
    'id': 'wp-flexor-carpi-radialis', 'title': 'Flexor carpi radialis muscle (Wikipedia)', 'publisher': 'wikipedia',
    'url': 'https://en.wikipedia.org/wiki/Flexor_carpi_radialis_muscle', 'licence': 'CC BY-SA 4.0', 'use': 'adapt', 'lang': 'en',
}, {
    'id': 'els-flexor-pollicis-brevis', 'title': 'Flexor pollicis brevis (Elsevier Complete Anatomy)', 'publisher': 'elsevier',
    'url': 'https://www.elsevier.com/resources/anatomy/muscular-system/muscles-of-upper-limb/flexor-pollicis-brevis/22001',
    'licence': 'not stated; read and cite only', 'use': 'cite', 'lang': 'en',
}, {
    'id': 'gray1918-forearm-muscles', 'title': "Gray's Anatomy (1918): The Muscles and Fasciae of the Forearm (theodora.com)", 'publisher': 'gray',
    'url': 'https://theodora.com/anatomy/the_muscles_and_fasciae_of_the_forearm.html', 'licence': 'public domain text', 'use': 'cite', 'lang': 'en',
}, {
    'id': 'wp-obliquus-capitis-superior', 'title': 'Obliquus capitis superior muscle (Wikipedia)', 'publisher': 'wikipedia',
    'url': 'https://en.wikipedia.org/wiki/Obliquus_capitis_superior_muscle', 'licence': 'CC BY-SA 4.0', 'use': 'adapt', 'lang': 'en',
}, {
    'id': 'elsevier-rotatores', 'title': 'Rotatores (Elsevier Complete Anatomy)', 'publisher': 'elsevier',
    'url': 'https://www.elsevier.com/resources/anatomy/muscular-system/muscles-of-back/rotatores-left/16970',
    'licence': 'read and cite only', 'use': 'cite', 'lang': 'en',
}, {
    'id': 'kh-rotatores', 'title': 'Rotatores muscles (Kenhub)', 'publisher': 'kenhub',
    'url': 'https://www.kenhub.com/en/library/anatomy/rotatores-muscles', 'licence': 'read and cite only', 'use': 'cite', 'lang': 'en',
}, {
    'id': 'elsevier-interspinales-lumborum', 'title': 'Interspinales lumborum muscles (Elsevier Complete Anatomy)', 'publisher': 'elsevier',
    'url': 'https://www.elsevier.com/resources/anatomy/muscular-system/muscles-of-back/interspinales-lumborum-muscles-right/16598',
    'licence': 'read and cite only', 'use': 'cite', 'lang': 'en',
}, {
    'id': 'radiopaedia-intertransversarii', 'title': 'Intertransversarii muscle group (Radiopaedia)', 'publisher': 'radiopaedia',
    'url': 'https://radiopaedia.org/articles/intertransversarii-muscle-group', 'licence': 'CC BY-NC-SA 3.0', 'use': 'cite', 'lang': 'en',
}]

LAYOUTS = ({'separators': (',', ':')}, {}, {'indent': 1}, {'indent': 2})


def load(path):
    """(the document, how its file is laid out)"""
    with open(ROOT + path, encoding='utf-8', newline='') as f:
        text = f.read()
    doc = json.loads(text)
    for how in LAYOUTS:
        if json.dumps(doc, ensure_ascii=False, **how) == text.rstrip('\n'):
            return doc, (how, '\n' if text.endswith('\n') else '')
    raise SystemExit(path + ': a layout this tool does not know')


def save(path, doc, layout):
    with open(ROOT + path, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(doc, ensure_ascii=False, **layout[0]) + layout[1])


def main():
    check, done = '--check' in sys.argv, []
    known, layout = load('content/sources.json')
    have = {s['id'] for s in known['sources']}
    for ref in sorted({ref for spec in [*FACTS.values(), *TIPS.values()] for ref in spec['sources']} - have - {s['id'] for s in SOURCES}):
        raise SystemExit(ref + ': a source that content/sources.json lacks')
    more = [s for s in SOURCES if s['id'] not in have]
    if more:
        known['sources'] += more
        done.append('content/sources.json: ' + ', '.join(s['id'] for s in more))
        if not check:
            save('content/sources.json', known, layout)
    said = {}   # fact -> its text, for the card lines
    for pack in sorted({pack for pack, _ in FACTS}):
        path = 'content/%s/facts.json' % pack
        doc, layout = load(path)
        facts, changed = {f['id']: f for f in doc['facts']}, []
        for (home, fid), spec in FACTS.items():
            if home != pack:
                continue
            if fid not in facts and spec.get('after') in facts:
                doc['facts'].insert(doc['facts'].index(facts[spec['after']]) + 1, {**facts[spec['after']], 'id': fid})
                facts = {f['id']: f for f in doc['facts']}
                changed.append(fid)
            if fid not in facts:
                raise SystemExit('%s: no fact %s' % (path, fid))
            fact, was = facts[fid], json.dumps(facts[fid], ensure_ascii=False, sort_keys=True)
            if 'vi' in spec:
                fact['text'] = {**fact['text'], 'vi': spec['vi'], 'en': spec['en']}
                said[fid] = (spec['vi'], spec['en'])
            for key in ('relation', 'bones', 'depth'):
                if key in spec:
                    fact[key] = spec[key]
            fact['sources'] = [{'ref': ref} for ref in spec['sources']]
            fact['status'] = 'cross_checked'
            if json.dumps(fact, ensure_ascii=False, sort_keys=True) != was and fid not in changed:
                changed.append(fid)
        if changed:
            done.append(path + ': ' + ', '.join(changed))
            if not check:
                save(path, doc, layout)
    for name in sorted(os.listdir(ROOT + 'content')):
        path = 'content/%s/cards.json' % name
        if not os.path.isfile(ROOT + path):
            continue
        doc, layout = load(path)
        changed = []
        for card in doc['cards']:
            for lines in (card.get('text') or {}).values():
                for line in lines if isinstance(lines, list) else []:
                    stands = line.get('facts_in_text') if isinstance(line, dict) else None
                    if stands and len(stands) == 1 and stands[0] in said and not line.get('langs') and (line['vi'], line['en']) != said[stands[0]]:
                        line['vi'], line['en'] = said[stands[0]]
                        changed.append(card['id'])
        for card in doc['cards']:
            together = LINES.get((name, card['id']))
            if not together:
                continue
            was, core = json.dumps(card['text'], ensure_ascii=False), card['text']['core']
            at = next(i for i, line in enumerate(core) if line['facts_in_text'][0] in together)
            for key, lines in card['text'].items():
                card['text'][key] = [line for line in lines if line['facts_in_text'] not in [[fid] for fid in together]]
            card['text']['core'][at:at] = [{'vi': said[fid][0], 'en': said[fid][1], 'facts_in_text': [fid]} for fid in together]
            if json.dumps(card['text'], ensure_ascii=False) != was:
                changed.append(card['id'])
        if changed:
            done.append(path + ': ' + ', '.join(dict.fromkeys(changed)))
            if not check:
                save(path, doc, layout)
    for pack, muscle in sorted(TURNED):
        path = 'content/%s/cards.json' % pack
        doc, layout = load(path)
        own = {f['relation']: f for f in load('content/%s/facts.json' % pack)[0]['facts'] if f['about'] == muscle and f['kind'] == 'attachment'}
        cards, changed = {c['id']: c for c in doc['cards']}, []
        for end, other in TURNED[(pack, muscle)].items():
            card = cards['%s.%s' % (muscle, end)]
            was = json.dumps(card, ensure_ascii=False)
            fact = {lang: (own[one]['id'], (said.get(own[one]['id']) or [own[one]['text'][k] for k in ('vi', 'en')])[lang == 'en']) for lang, one in (('vi', end), ('en', other))}
            ids = {f['id'] for f in own.values()}
            card['names']['en'] = '%s of %s' % (other, cards[muscle]['names']['en'])
            card['text']['core'] = [line for line in card['text']['core'] if not ids & set(line['facts_in_text'])] + [
                {lang: text, 'facts_in_text': [fid], 'langs': [lang]} for lang, (fid, text) in fact.items()]
            card['facts'] = [fid for fid in card['facts'] if fid not in ids]   # (a fact named here and in no line would be listed in both languages)
            if json.dumps(card, ensure_ascii=False) != was:
                changed.append(card['id'])
        if changed:
            done.append(path + ': ' + ', '.join(changed))
            if not check:
                save(path, doc, layout)
    for pack in sorted({pack for pack, _ in TIPS}):
        path = 'content/%s/tips.json' % pack
        doc, layout = load(path)
        changed = []
        for part in doc['parts'].values():
            for tip in part.get('tips', []):
                spec = TIPS.get((pack, tip.get('id')))
                if not spec:
                    continue
                was = json.dumps(tip, ensure_ascii=False, sort_keys=True)
                tip['text'] = {**tip['text'], 'vi': spec['vi'], 'en': spec['en']}
                tip['origin']['sources'] = [{'ref': ref} for ref in spec['sources']]
                if json.dumps(tip, ensure_ascii=False, sort_keys=True) != was:
                    changed.append(tip['id'])
        for key in TIPS:
            if key[0] == pack and not any(tip.get('id') == key[1] for part in doc['parts'].values() for tip in part.get('tips', [])):
                raise SystemExit('%s: no tip %s' % (path, key[1]))
        if changed:
            done.append(path + ': ' + ', '.join(changed))
            if not check:
                save(path, doc, layout)
    for pack in sorted({pack for pack, *_ in ROWS}):
        path = 'content/%s/relations.json' % pack
        doc, layout = load(path)
        rows, changed = doc['relations'], []
        for (home, muscle, place), ends in ROWS.items():
            if home != pack:
                continue
            had = [rel for rel in rows if rel['a'] == muscle and rel['b'] == place and rel['type'] in ends.values()]
            if not had:
                raise SystemExit('%s: no row of %s on %s' % (path, muscle, place))
            like = {key: value for key, value in had[0].items() if key not in ('id', 'type', 'a', 'b', 'langs')}
            want = [{'id': 'r.%s.%s.%s' % (muscle, end, place), 'type': end, 'a': muscle, 'b': place, 'langs': [lang], **like} for lang, end in ends.items()]
            if had != want:
                at = rows.index(had[0])
                rows = [rel for rel in rows if rel not in had]
                rows[at:at] = want
                changed += [rel['id'] for rel in want]
        if changed:
            doc['relations'] = rows
            done.append(path + ': ' + ', '.join(changed))
            if not check:
                save(path, doc, layout)
    for line in done:
        print(('left to do: ' if check else 'done: ') + line)
    print('MUSCLE ENDS: %s (%d facts, %d rows, %d tips)' % ('FAIL' if done and check else 'PASS', len(FACTS), len(ROWS), len(TIPS)))
    sys.exit(1 if done and check else 0)


if __name__ == '__main__':
    main()
