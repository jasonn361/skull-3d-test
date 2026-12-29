#!/usr/bin/env python3
"""The layers in which the muscles of the left side are taken off ("Layer by layer", js/peel.js): content/muscle_layers.json.

    python3 tools/muscle_layers/layers.py          writes the file
    python3 tools/muscle_layers/layers.py --check  says what is wrong and changes nothing (a muscle of the models without a place here)

ROWS: one row = one layer of one region as the books have it, 1 = nearest the skin. Vietnamese after the VTT book, English after English books;
`only` = the row holds in this language alone. The deepest layer of a region has no row but a line in LAST: it stays until the last step, which
takes off every muscle; so does a muscle that no book puts into a layer. `step`: when it goes, where that is not the layer's own number: a region
that lies under another one begins after it (the ribs' muscles under those of chest and back: Wikipedia, "Thoracic wall": first the muscles that
come from the limbs, then the three layers between the ribs).
A strap or a sheet goes with the first layer whose tendons it holds down or that it covers.
A new muscle needs its line here: the check fails without it.
"""
import json, pathlib, sys
ROOT = pathlib.Path( __file__ ).resolve().parents[ 2 ]
OUT = ROOT / 'content/muscle_layers.json'
TMA = 'TeachMeAnatomy'
ROWS = [
  # region, layer, muscles, VTT (page, words), English
  ( 'face', 1, 'frontalis occipitalis temporoparietalis epicranial_aponeurosis procerus nasalis depressor_septi_nasi orbicularis_oculi corrugator_supercilii levator_labii_superioris_alaeque_nasi levator_labii_superioris zygomaticus_minor zygomaticus_major levator_anguli_oris risorius depressor_anguli_oris depressor_labii_inferioris mentalis orbicularis_oris buccinator',
    'p. 28-34: two groups, the muscles of the face ("cơ bám da mặt", in the skin) and the chewing muscles; no layers', f'{TMA}, facial expression: "lie in the subcutaneous tissue"; no layers. Shown so to the person, who chose it (2026-12-29)' ),
  ( 'neck', 1, 'platysma sternocleidomastoid', 'p. 35: "Các cơ lớp nông"', 'Wikipedia, Platysma: "a superficial muscle"; Sternocleidomastoid: "one of the largest and most superficial cervical muscles"' ),
  ( 'neck', 2, 'digastric stylohyoid mylohyoid geniohyoid sternohyoid sternothyroid thyrohyoid omohyoid', 'p. 35: "Các cơ lớp giữa ... các cơ trên móng và cơ dưới móng"', f'{TMA}, fascial layers: the pretracheal layer "encloses the infrahyoid muscles", between the investing and the prevertebral one' ),
  ( 'throat', 1, 'superior_pharyngeal_constrictor middle_pharyngeal_constrictor inferior_pharyngeal_constrictor', 'p. 187: "lớp cơ vòng bên ngoài"', 'Wikipedia, Pharyngeal muscles: "the outer circular layer"', dict( step = 3 ) ),
  ( 'back', 1, 'trapezius latissimus_dorsi', 'p. 66: "Lớp thứ nhất"', f'{TMA}, superficial back: "lie the most superficially"' ),
  ( 'back', 2, 'levator_scapulae rhomboid_major rhomboid_minor', 'p. 66: "Lớp thứ hai"', f'{TMA}, superficial back: "the trapezius covering the rhomboids and levator scapulae"' ),
  ( 'back', 3, 'serratus_posterior_superior serratus_posterior_inferior', 'p. 66: "Lớp thứ ba"', f'{TMA}, intermediate back: the two serratus posterior muscles' ),
  ( 'back', 4, 'splenius_capitis splenius_cervicis', 'p. 70-71: in no layer of the text, among the muscles beside the spine in figure 3.22', f'{TMA}, intrinsic back: "superficial" of the three deep layers' ),
  ( 'back', 5, 'iliocostalis longissimus spinalis', 'p. 70: "Lớp thứ nhất: là cơ dựng sống"', f'{TMA}, intrinsic back: "intermediate"' ),
  ( 'back', 6, 'semispinalis multifidus rotatores', 'p. 70: "Lớp thứ hai: Là các cơ ngang - gai"', f'{TMA}, intrinsic back: "underneath the erector spinae"' ),
  ( 'chest', 1, 'pectoralis_major', 'p. 83: "Lớp cơ nông: Cơ ngực lớn"', f'{TMA}, pectoral region: "the most superficial muscle"' ),
  ( 'chest', 2, 'pectoralis_minor subclavius serratus_anterior', 'p. 84-85: "Lớp cơ sâu", figure 4.5', 'Wikipedia, Pectoral muscles: "Deep muscles of the chest, including pectoralis minor, serratus anterior, and subclavius"' ),
  ( 'chest wall', 1, 'external_intercostals', 'p. 57: "Lớp ngoài"', f'{TMA}, thoracic cage: "organised into three layers"', dict( step = 4 ) ),
  ( 'chest wall', 1, 'levatores_costarum', 'p. 57: "Lớp ngoài: gồm cơ gian sườn ngoài và cơ nâng sườn"', '(with the deepest muscles of the back)', dict( step = 4, only = 'vi' ) ),
  ( 'chest wall', 2, 'internal_intercostals', 'p. 57: "Lớp giữa"', f'{TMA}, thoracic cage: "lie deep to the external intercostals"', dict( step = 5 ) ),
  ( 'belly wall', 1, 'external_oblique', 'p. 60: "ba lớp từ nông đến sâu"', f'{TMA}, abdominal wall: "most superficial flat muscle"; OpenStax 11.4' ),
  ( 'belly wall', 2, 'internal_oblique cremaster', 'p. 60, 62', f'{TMA}, abdominal wall: "lies deep to the external oblique"; OpenStax 11.4' ),
  ( 'perineum', 1, 'ischiocavernosus bulbospongiosus superficial_transverse_perineal', 'p. 336-337: "Lớp nông"', f'{TMA}, perineum: superficial pouch' ),
  ( 'perineum', 1, 'external_anal_sphincter', 'p. 339: "Lớp nông"', '(OpenStax 11.4: "a deep muscle")', dict( only = 'vi' ) ),
  ( 'perineum', 2, 'external_urethral_sphincter deep_transverse_perineal', 'p. 337-338: "Lớp giữa"', f'{TMA}, perineum: deep pouch' ),
  ( 'shoulder', 1, 'deltoid', 'p. 85, figure 4.5: first of the shoulder; no layer named', 'OpenStax 11.5: pectoralis major and deltoid "are cut here to show the deeper positioning muscles"' ),
  ( 'arm', 1, 'biceps_brachii bicipital_aponeurosis', 'p. 86: "Lớp cơ nông: Cơ nhị đầu cánh tay"', f'{TMA}, upper arm: coracobrachialis and brachialis "deep to the biceps brachii"' ),
  ( 'forearm, front', 1, 'pronator_teres flexor_carpi_radialis palmaris_longus palmar_aponeurosis flexor_carpi_ulnaris', 'p. 87: "Cơ lớp nông"; the sheet of the palm p. 92', f'{TMA}, anterior forearm: "Superficial"; the sheet: Wikipedia, Palmar aponeurosis: "covers ... the tendons of the flexor muscles"' ),
  ( 'forearm, front', 2, 'flexor_digitorum_superficialis flexor_retinaculum_hand', 'p. 88: "Cơ lớp giữa. Chỉ một cơ"', f'{TMA}, anterior forearm: "Intermediate"' ),
  ( 'forearm, back', 1, 'brachioradialis extensor_carpi_radialis_longus extensor_carpi_radialis_brevis extensor_digitorum extensor_digiti_minimi extensor_carpi_ulnaris anconeus extensor_retinaculum_hand', 'p. 89-91: "một lớp nông"', f'{TMA}, posterior forearm: "The superficial layer ... contains seven muscles"' ),
  ( 'buttock', 1, 'gluteus_maximus tensor_fasciae_latae iliotibial_tract', 'p. 112: "Cơ lớp nông"', f'{TMA}, gluteal region: gluteus maximus "the most superficial"; tensor among the superficial ones' ),
  ( 'buttock', 2, 'gluteus_medius', 'p. 113: "Cơ lớp giữa"', 'OpenStax 11.6: "deep to the gluteus maximus is the gluteus medius, and deep to the gluteus medius is the gluteus minimus"' ),
  ( 'buttock', 2, 'piriformis', 'p. 113: "Cơ lớp giữa"', f'({TMA}, gluteal region: among the deep ones)', dict( only = 'vi' ) ),
  ( 'thigh, inner', 1, 'pectineus gracilis adductor_longus', 'p. 118: "lớp nông"', f'Wikipedia, Adductor brevis: "immediately deep to the pectineus and adductor longus"; {TMA}: gracilis "the most superficial"' ),
  ( 'thigh, inner', 2, 'adductor_brevis', 'p. 118: "lớp giữa"', 'Wikipedia, Adductor longus: the brevis "is interposed between these two muscles" (longus and magnus)' ),
  ( 'thigh, back', 1, 'biceps_femoris semitendinosus', 'p. 121: "đầu dài cơ nhị đầu đùi và cơ bán gân nằm ở lớp nông"', f'{TMA}, hamstrings: semitendinosus "superficial to the semimembranosus"' ),
  ( 'calf', 1, 'gastrocnemius soleus plantaris calcaneal_tendon', 'p. 126: "Lớp nông"', f'{TMA}, posterior leg: "the superficial layer"' ),
  ( 'sole', 1, 'plantar_aponeurosis abductor_hallucis flexor_digitorum_brevis abductor_digiti_minimi', 'p. 130: "Lớp cơ nông"', f'{TMA}, foot: "The first layer ... immediately underneath the plantar fascia"' ),
  ( 'sole', 2, 'quadratus_plantae lumbricals', 'p. 130: "Lớp cơ giữa"', f'{TMA}, foot: "The second plantar layer"' ),
  ( 'sole', 3, 'flexor_hallucis_brevis adductor_hallucis flexor_digiti_minimi_brevis', 'p. 131: "Lớp cơ sâu"', f'{TMA}, foot: "The third layer"' ),
]
# These stay until the last step: the deepest layer of their region, or no book gives them a layer (so the front of the thigh and the shin)
LAST = {
  'eye, no layers': 'levator_palpebrae_superioris superior_rectus inferior_rectus medial_rectus lateral_rectus superior_oblique inferior_oblique common_tendinous_ring',
  'chewing muscles, no layers between them': 'masseter temporalis lateral_pterygoid medial_pterygoid',
  'tongue, no layers': 'genioglossus hyoglossus',
  'neck, deep layer (p. 35)': 'rectus_capitis_anterior rectus_capitis_lateralis longus_capitis longus_colli scalenus_anterior scalenus_medius scalenus_posterior',
  'back of the neck, deep (p. 71, figure 3.23)': 'rectus_capitis_posterior_major rectus_capitis_posterior_minor obliquus_capitis_superior obliquus_capitis_inferior',
  'throat, inner layer; soft palate': 'stylopharyngeus palatopharyngeus',
  'voice box, no layers': 'cricothyroid posterior_crico_arytenoid lateral_crico_arytenoid thyro_arytenoid oblique_arytenoid transverse_arytenoid',
  'back, third deep layer (p. 71)': 'interspinales intertransversarii',
  'chest wall, inner layer (p. 57)': 'innermost_intercostals subcostales transversus_thoracis',
  'belly wall: third layer (p. 60), the two in front, what the three share': 'transversus_abdominis rectus_abdominis pyramidalis linea_alba inguinal_ligament quadratus_lumborum diaphragm',
  'pelvic floor (p. 338)': 'levator_ani coccygeus',
  'shoulder, under the deltoid': 'supraspinatus infraspinatus teres_minor teres_major subscapularis',
  'arm, deep layer (p. 86); one muscle behind (p. 87)': 'coracobrachialis brachialis triceps_brachii',
  'forearm, deep layers (p. 88, 91)': 'flexor_digitorum_profundus flexor_pollicis_longus pronator_quadratus supinator abductor_pollicis_longus extensor_pollicis_brevis extensor_pollicis_longus extensor_indicis',
  'hand, groups side by side (p. 93)': 'abductor_pollicis_brevis flexor_pollicis_brevis opponens_pollicis adductor_pollicis palmaris_brevis abductor_digiti_minimi_hand flexor_digiti_minimi_brevis_hand opponens_digiti_minimi lumbricals_hand palmar_interossei dorsal_interossei_hand',
  'hip, no layers': 'psoas_major psoas_minor iliacus',
  'buttock, deep layer (p. 113)': 'gluteus_minimus obturator_internus superior_gemellus inferior_gemellus quadratus_femoris obturator_externus',
  'thigh, front: no layers': 'sartorius rectus_femoris vastus_lateralis vastus_medialis vastus_intermedius articularis_genus quadriceps_tendon',
  'thigh, inner and back, deep layers (p. 118, 121)': 'adductor_magnus semimembranosus short_head_of_biceps_femoris',
  'shin, front and outer: no layers': 'tibialis_anterior extensor_digitorum_longus extensor_hallucis_longus fibularis_tertius fibularis_longus fibularis_brevis superior_extensor_retinaculum inferior_extensor_retinaculum superior_fibular_retinaculum inferior_fibular_retinaculum',
  'calf, deep layer (p. 126), and the strap over its tendons': 'popliteus flexor_hallucis_longus tibialis_posterior flexor_digitorum_longus flexor_retinaculum_foot',
  'back of the foot, no layers': 'extensor_digitorum_brevis extensor_hallucis_brevis',
  'sole, fourth layer (p. 132)': 'dorsal_interossei plantar_interossei',
}
def table():
  both, by, bad = {}, { 'vi': {}, 'en': {} }, []
  last = [ m for s in LAST.values() for m in s.split() ]
  seen = list( last )
  for region, layer, names, _, _, *more in ROWS:
    more = more[ 0 ] if more else {}
    for m in names.split():
      seen.append( m )
      ( by[ more[ 'only' ] ] if 'only' in more else both )[ 'muscle.' + m ] = more.get( 'step', layer )
  bad += [ f'{m} stands here twice' for m in sorted( set( seen ) ) if seen.count( m ) > 1 ]
  models = set()
  for f in sorted( ROOT.glob( 'models/*_muscles/manifest.json' ) ):
    models |= { p[ 'id' ][ 7: ].removesuffix( '_r' ).removesuffix( '_l' ) for p in json.loads( f.read_text() )[ 'parts' ] if p[ 'id' ].startswith( 'muscle.' ) }
  bad += [ f'{m}: a muscle of the models without a place in ROWS or LAST' for m in sorted( models - set( seen ) ) ] + [ f'{m}: no such muscle in the models' for m in sorted( set( seen ) - models ) ]
  out = { 'both': dict( sorted( both.items() ) ), 'vi': by[ 'vi' ], 'en': by[ 'en' ] }
  return { k: v for k, v in out.items() if v }, bad
if __name__ == '__main__':
  out, bad = table()
  text = json.dumps( out, ensure_ascii = False, indent = 1 ) + '\n'
  if '--check' in sys.argv:
    if not OUT.exists() or OUT.read_text() != text: bad.append( f'{OUT.relative_to( ROOT )} is not what this table says: run without --check' )
  else: OUT.write_text( text )
  print( '\n'.join( bad ) or f"muscle layers: {sum( len( v ) for v in out.values() )} muscles in {max( out[ 'both' ].values() )} steps, every muscle of the models has its place" )
  sys.exit( bool( bad ) )
