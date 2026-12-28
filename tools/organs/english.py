#!/usr/bin/env python3
"""The English-language books behind the English view (person, 2026-12-28: each language has its own version, from its own
sources; the Vietnamese texts follow VTT, the English ones never lean on a Vietnamese book alone).

data.py, landmark_facts.py and landmark_data.py name the sources a fact was written from; where those were VTT and one
English page only, or VTT and another Vietnamese book, the pages that say the same in English stand here, read one by one
(2026-12-28). Where the English books put it differently, the English sentence itself was written after them: the base of
the heart (formed mainly by the left atrium), its apex, its diaphragmatic and left pulmonary surfaces, the interatrial
groove, the height of the apex of the lung, what lies below its base.

  add(facts)          puts the sources in (tools/organs/build_content.py calls it; the inside views have a list of their own)
  python3 tools/organs/english.py --check    every fact and every memory tip of the chest's organs has an English-language
                      source (Terminologia Anatomica, sources.json "la", counts: it has the names in English too)"""
import fnmatch, json, os, sys

T = 'https://theodora.com/anatomy/'
B = 'https://humananatomy.host.dartmouth.edu/BHA/public_html/part_4/'
O = 'https://openstax.org/books/'
SOURCES = [
    {'id': 'gray-heart', 'title': "The heart (Gray's Anatomy, 1918, theodora.com)", 'publisher': 'gray', 'url': T + 'the_heart.html'},
    {'id': 'gray-pericardium', 'title': "The pericardium (Gray's Anatomy, 1918, theodora.com)", 'publisher': 'gray', 'url': T + 'the_pericardium.html'},
    {'id': 'gray-lungs', 'title': "The lungs (Gray's Anatomy, 1918, theodora.com)", 'publisher': 'gray', 'url': T + 'the_lungs.html'},
    {'id': 'gray-pleurae', 'title': "The pleurae (Gray's Anatomy, 1918, theodora.com)", 'publisher': 'gray', 'url': T + 'the_pleurae.html'},
    {'id': 'gray-trachea-bronchi', 'title': "The trachea and bronchi (Gray's Anatomy, 1918, theodora.com)", 'publisher': 'gray', 'url': T + 'the_trachea_and_bronchi.html'},
    {'id': 'dartmouth-bha-ch21', 'title': "Basic Human Anatomy (O'Rahilly et al.), Chapter 21: The esophagus, trachea and main bronchi", 'publisher': 'dartmouth', 'url': B + 'chapter_21.html'},
    {'id': 'dartmouth-bha-ch22', 'title': "Basic Human Anatomy (O'Rahilly et al.), Chapter 22: The pleurae and lungs", 'publisher': 'dartmouth', 'url': B + 'chapter_22.html'},
    {'id': 'dartmouth-bha-ch23', 'title': "Basic Human Anatomy (O'Rahilly et al.), Chapter 23: The pericardium and heart", 'publisher': 'dartmouth', 'url': B + 'chapter_23.html'},
    {'id': 'dartmouth-bha-ch24', 'title': "Basic Human Anatomy (O'Rahilly et al.), Chapter 24: Blood vessels, lymphatic drainage and nerves of the thorax", 'publisher': 'dartmouth', 'url': B + 'chapter_24.html'},
    {'id': 'openstax-ap2e-19-1', 'title': 'Anatomy and Physiology 2e, 19.1 Heart anatomy (OpenStax)', 'publisher': 'openstax', 'url': O + 'anatomy-and-physiology-2e/pages/19-1-heart-anatomy'},
    {'id': 'openstax-ap2e-19-2', 'title': 'Anatomy and Physiology 2e, 19.2 Cardiac muscle and electrical activity (OpenStax)', 'publisher': 'openstax', 'url': O + 'anatomy-and-physiology-2e/pages/19-2-cardiac-muscle-and-electrical-activity'},
    {'id': 'openstax-ap-22-2', 'title': 'Anatomy and Physiology, 22.2 The lungs (OpenStax)', 'publisher': 'openstax', 'url': O + 'anatomy-and-physiology/pages/22-2-the-lungs'},
    {'id': 'wsu-lungs', 'title': 'The pleura and lungs (WSU gross anatomy textbook)', 'publisher': 'wsu', 'url': 'https://learning.medicine.wsu.edu/gross-anatomy/textbook/37-lungs'},
    {'id': 'wsu-mediastinum', 'title': 'The mediastinum (WSU gross anatomy textbook)', 'publisher': 'wsu', 'url': 'https://learning.medicine.wsu.edu/gross-anatomy/textbook/14-mediastinum'},
    {'id': 'gpnotebook-posterior-surface-heart', 'title': 'Posterior surface of heart (anatomy) (GPnotebook)', 'publisher': 'gpnotebook', 'url': 'https://gpnotebook.com/en-GB/pages/cardiovascular-medicine/posterior-surface-heart-anatomy'},
    {'id': 'gpnotebook-supraventricular-crest', 'title': 'Supraventricular crest of heart (anatomy) (GPnotebook)', 'publisher': 'gpnotebook', 'url': 'https://gpnotebook.com/en-GB/pages/surgery/supraventricular-crest-heart-anatomy'},
    {'id': 'gpnotebook-apex-lung', 'title': 'Apex of lung (anatomy) (GPnotebook)', 'publisher': 'gpnotebook', 'url': 'https://gpnotebook.com/en-GB/pages/surgery/apex-lung-anatomy'},
    {'id': 'gpnotebook-surface-anatomy-lung', 'title': 'Surface anatomy of lung (GPnotebook)', 'publisher': 'gpnotebook', 'url': 'https://gpnotebook.com/en-GB/pages/surgery/surface-anatomy-lung'},
    {'id': 'els-right-atrium', 'title': 'Right atrium (Elsevier Complete Anatomy)', 'publisher': 'elsevier', 'url': 'https://elsevier.com/resources/anatomy/cardiovascular-system/heart-pericardium/right-atrium/19455'},
    {'id': 'els-left-lung', 'title': 'Left lung (Elsevier Complete Anatomy)', 'publisher': 'elsevier', 'url': 'https://elsevier.com/resources/anatomy/respiratory-system/lower-respiratory-system/left-lung/18965'},
    {'id': 'els-annular-ligaments-trachea', 'title': 'Annular ligaments of trachea (Elsevier Complete Anatomy)', 'publisher': 'elsevier', 'url': 'https://www.elsevier.com/resources/anatomy/respiratory-system/lower-respiratory-system/annular-ligaments-of-trachea/18649'},
    {'id': 'kenhub-bronchopulmonary-segments', 'title': 'Bronchopulmonary segments (Kenhub)', 'publisher': 'kenhub', 'url': 'https://www.kenhub.com/en/library/anatomy/bronchopulmonary-segments'},
    {'id': 'anatomyapp-surfaces-of-lungs', 'title': 'Surfaces of lungs (anatomy.app)', 'publisher': 'anatomy.app', 'url': 'https://anatomy.app/article/lungs/surfaces-of-lungs'},
    {'id': 'imaios-interlobar-surface', 'title': 'Interlobar surface of lung (IMAIOS e-Anatomy)', 'publisher': 'imaios', 'url': 'https://www.imaios.cn/en/e-anatomy/anatomical-structures/interlobar-surface-of-lung-1541214048'},
    {'id': 'medbullets-lung-relationships', 'title': 'Lung relationships (Medbullets)', 'publisher': 'medbullets', 'url': 'https://step1.medbullets.com/respiratory/117005/lung-relationships'},
    {'id': 'wp-heart', 'title': 'Heart (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Heart'},
    {'id': 'wp-posterior-interventricular-sulcus', 'title': 'Posterior interventricular sulcus (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Posterior_interventricular_sulcus'},
    {'id': 'wp-infundibulum-heart', 'title': 'Infundibulum (heart) (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Infundibulum_(heart)'},
]
GH, GP, GL, GPL, GT = 'gray-heart', 'gray-pericardium', 'gray-lungs', 'gray-pleurae', 'gray-trachea-bronchi'
B21, B22, B23, B24 = ('dartmouth-bha-ch' + n for n in ('21', '22', '23', '24'))
OH, OL, WL, KS = 'openstax-ap2e-19-1', 'openstax-ap-22-2', 'wsu-lungs', 'kenhub-bronchopulmonary-segments'
CH, VA, SU, TB, LU, PL = 'tma-heart-chambers', 'tma-heart-valves', 'tma-heart-surfaces', 'tma-tracheobronchial-tree', 'tma-lungs', 'tma-pleurae'

# the end of a fact's id (without "f."; * stands for anything): the pages that say it in English
ALSO = {
    # ---- the heart
    'thorax_heart.organ_tricuspid_valve.cusps': (B23,), 'thorax_heart.organ_mitral_valve.cusps': (B23,),
    'thorax_heart.organ_pulmonary_valve.cusps': ('wp-heart-valve',), 'thorax_heart.organ_aortic_valve.cusps': ('wp-heart-valve',),
    'thorax_heart.organ_left_atrium.next_to_oesophagus': (B23, B21), 'thorax_heart.organ_right_atrium.next_to_right_lung': (GP,),
    'organ.heart.sternocostal_surface.identity': ('wp-heart', B23), 'organ.heart.diaphragmatic_surface.identity': (GH, SU),
    'organ.heart.diaphragmatic_surface.more': (GH, B23), 'organ.heart.left_pulmonary_surface.identity': (SU, B23),
    'organ.heart.base.identity': (GH, 'gpnotebook-posterior-surface-heart'), 'organ.heart.apex.identity': (GH, CH),
    'organ.heart.apical_notch.identity': (GH,), 'organ.heart.coronary_sulcus.more': ('wp-coronary-sulcus',),
    'organ.heart.anterior_interventricular_sulcus.*': ('wp-anterior-interventricular-sulcus',),
    'organ.heart.posterior_interventricular_sulcus.*': (SU, 'wp-posterior-interventricular-sulcus'),
    'organ.heart.interatrial_sulcus.identity': (GH, 'els-right-atrium'),
    'organ.right_atrium.auricle.identity': (GH,), 'organ.right_atrium.sulcus_terminalis.identity': (B23,),
    'organ.right_atrium.opening_*_vena_cava.identity': ('wp-heart',), 'organ.left_atrium.auricle.identity': (GH,),
    'organ.left_atrium.openings_pulmonary_veins.identity': (GH,), 'organ.right_ventricle.conus_arteriosus.identity': (B23, 'wp-infundibulum-heart'),
    'organ.right_ventricle.opening_pulmonary_trunk.identity': ('wp-heart-valve',), 'organ.left_ventricle.aortic_orifice.identity': ('wp-heart-valve',),
    'organ.tricuspid_valve.septal_leaflet.identity': (GH,), 'organ.mitral_valve.posterior_leaflet.identity': (GH,),
    'organ.pulmonary_valve.*_cusp.identity': ('wp-heart-valve',), 'organ.aortic_valve.right_cusp.identity': (B23,), 'organ.aortic_valve.left_cusp.identity': (B23,),
    'organ.heart.semilunar_nodules.identity': (GH, B23), 'organ.pericardium.fibrous_pericardium.identity': (GP,), 'organ.pericardium.oblique_sinus.identity': (SU,),
    # ---- trachea and bronchi
    'organ.trachea_*.cartilages.identity': (GT,), 'organ.trachea_*.annular_ligaments.identity': ('els-annular-ligaments-trachea',),
    'organ.trachea_*.membranous_wall.identity': (GT,), 'organ.trachea_thoracic.carina.identity': (B21,), 'organ.*_main_bronchus.cartilages.more': ('wp-lung',),
    'organ.*_lobar_bronchus.*.identity': (KS,), 'organ.left_inferior_lobar_bronchus.medial_basal.more': (B22,),
    # ---- lungs
    'organ.lung.costal_surface.identity': (GL,), 'organ.lung.mediastinal_surface.identity': (LU, GL), 'organ.lung.vertebral_part.identity': (B22, GL),
    'organ.lung.diaphragmatic_surface.identity': (GL,), 'organ.lung.diaphragmatic_surface.more': (GL, B22),
    'organ.lung.interlobar_surface.identity': ('anatomyapp-surfaces-of-lungs', 'imaios-interlobar-surface'),
    'organ.lung.apex.identity': (B22, 'gpnotebook-apex-lung'), 'organ.lung.anterior_border.identity': (WL,),
    'organ.lung.anterior_border.more': ('gpnotebook-surface-anatomy-lung', 'els-left-lung'), 'organ.lung.inferior_border.identity': (GL,),
    'organ.lung.oblique_fissure.identity': (B22,), 'organ.right_lung.horizontal_fissure.identity': (B22,), 'organ.lung.hilum.identity': (LU,),
    'organ.lung.hilum.more': ('medbullets-lung-relationships', GL), 'organ.lung.pulmonary_ligament.identity': (GPL, B22),
    'organ.*_lung.cardiac_impression.identity': (GL,), 'organ.left_lung.cardiac_notch.identity': (OL,), 'organ.left_lung.lingula.identity': (B22, WL),
    'organ.*lung.groove_*.identity': (GL,), 'organ.*_lung_*_lobe.*_segment.identity': (KS,),
    # ---- pleura
    'organ.pleura.costal.identity': (GPL,), 'organ.pleura.mediastinal.identity': (GPL,), 'organ.pleura.diaphragmatic.identity': (GPL,),
    'organ.pleura.cupula.identity': (GPL, B22), 'organ.pleura.costodiaphragmatic_recess.identity': (PL, WL), 'organ.pleura.costomediastinal_recess.identity': (GPL, B22),
    # ---- oesophagus
    'organ.oesophagus_*.*_constriction.identity': ('wp-esophagus',),
}


def add(facts, also=ALSO):
    """the sources above, put behind a fact's own; the patterns no fact answers to are returned"""
    used = set()
    for f in facts:
        have = {s['ref'] for s in f['sources']}
        for key, refs in also.items():
            if fnmatch.fnmatchcase(f['id'][2:], key):
                used.add(key)
                f['sources'] += [{'ref': r} for r in refs if not (r in have or have.add(r))]
    return used


MEMBERS = ('thorax_heart', 'heart_vessels', 'thorax_lymphatic', 'thorax_respiratory', 'thorax_digestive', 'neck_respiratory', 'neck_digestive')
VIEWS = ('cut_heart', 'cut_heart_right', 'cut_heart_left', 'cut_heart_valves', 'cut_lungs', 'cut_lobule', 'cut_pleura', 'cut_tubes', 'cut_trachea')


def check(root):
    lang = {s['id']: s.get('lang', 'en') for s in json.load(open(os.path.join(root, 'content/sources.json'), encoding='utf-8'))['sources']}
    bad, seen = [], 0
    for m in MEMBERS + VIEWS:
        folder = os.path.join(root, 'content', m)
        if not os.path.isdir(folder): continue
        for f in json.load(open(os.path.join(folder, 'facts.json'), encoding='utf-8'))['facts']:
            seen += 1
            if not any(lang.get(s['ref']) in ('en', 'la') for s in f['sources']): bad.append(f'{m} {f["id"]}')
        for x in json.load(open(os.path.join(folder, 'tips.json'), encoding='utf-8')).get('parts', {}).values():
            for t in x.get('tips', []):
                seen += 1
                if 'en' in t.get('langs', []) and not any(lang.get(s['ref']) in ('en', 'la') for s in t['origin']['sources']): bad.append(f'{m} tip {t["id"]}')
    return seen, bad


if __name__ == '__main__':
    n, bad = check(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
    for b in bad: print('no English-language source:', b)
    print(f'{n} facts and memory tips, {len(bad)} without an English-language source')
    sys.exit(1 if bad else 0)
