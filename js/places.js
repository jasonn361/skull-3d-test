// Where parts of the model went. A note holds places of the model in its own metres: the camera of a 3D picture, the
// spots of the notes pinned on it, the view of a page whose picture is drawn again on another device. A release that
// sets parts in other places, or draws them anew, adds a step to STEPS below. What was stored before it is brought
// along whenever it is shown: a pinned note, the writing on a picture that is turned and a page's picture drawn again
// stay on their part. What is stored says after which step it was (places: 1, 2, ...; without it: before the first).
//   1  2026-12-23  the wrist and the hand set right on the forearm (tools/wrist)
//   2  2026-12-28  nerves of the arm brought out of its ligaments, joint capsules raised off the bone (tools/places)
//   3  2026-12-28  muscles of the leg and the arm that stood in one another laid side by side (tools/muscles/apart.py)
//   4  2026-12-28  nerves and vessels of the leg brought out of its ligaments (tools/places)
//   5  2026-12-28  muscles of the trunk set right between their neighbours, the nerves beside them (tools/trunk_muscles)
import * as THREE from 'three';
const { smoothstep } = THREE.MathUtils;

// ---- step 1, the wrist and the hand
// <table> written by tools/wrist/places.py. HAND: the shift of the hand and the far row; NEAR: each bone of the near row, its turn and shift row by row; STOOD: the wrist bones as they stood, middle and half size; MODELS: the arm's models, their version now and those before that differ in these places only
const HAND = [-0.0053, -0.0016, 0.0031];
const NEAR = {
  scaphoid_r: [0.749667, -0.263937, 0.606908, 0.141256, -0.006476, 0.914066, 0.405515, 0.064641, -0.661784, -0.307931, 0.683535, 0.095181],
  lunate_r: [0.988503, -0.040889, -0.145565, 0.024752, 0.049467, 0.997216, 0.055799, 0.016193, 0.142878, -0.062358, 0.987774, 0.092866],
  triquetrum_r: [0.958713, -0.268936, -0.092431, 0.211318, 0.219716, 0.906856, -0.359635, 0.143074, 0.18054, 0.324478, 0.928504, -0.227326],
  pisiform_r: [1.0, 0.0, 0.0, -0.0078, 0.0, 1.0, 0.0, 0.0033, 0.0, 0.0, 1.0, 0.0021],
};
const STOOD = {
  scaphoid_r: [-0.26981, 0.8546, 0.01807, 0.01228, 0.0081, 0.00794],
  lunate_r: [-0.25251, 0.85415, 0.01781, 0.00855, 0.00637, 0.0083],
  triquetrum_r: [-0.24524, 0.84601, 0.0214, 0.00555, 0.00714, 0.00796],
  pisiform_r: [-0.24385, 0.84582, 0.03209, 0.00423, 0.00605, 0.00521],
  trapezium_r: [-0.28222, 0.84608, 0.02544, 0.00884, 0.0104, 0.00876],
  trapezoid_r: [-0.27651, 0.83912, 0.02005, 0.00586, 0.00657, 0.00777],
  capitate_r: [-0.26485, 0.84358, 0.01796, 0.00831, 0.0117, 0.00899],
  hamate_r: [-0.25228, 0.84104, 0.02176, 0.00805, 0.0101, 0.0117],
};
const OTHER = new Set( ["cart.carpal_surface_of_radius_r", "cart.carpometacarpal_r", "cart.head_of_ulna_r", "cart.intercarpal_r", "cart.intermetacarpal_r", "cart.interphalangeal_hand_r", "cart.metacarpophalangeal_r", "cart.proximal_carpal_row_r", "cart.ulnar_notch_of_radius_r", "joint.elbow@radius_r", "joint.intercarpal@scaphoid_r", "joint.midcarpal@trapezoid_r", "joint.proximal_radioulnar@radius_r", "joint.radiocarpal@scaphoid_r", "lig.collateral_interphalangeal_hand_r", "lig.collateral_metacarpophalangeal_r", "lig.deep_transverse_metacarpal_r", "lig.dorsal_carpometacarpal_r", "lig.dorsal_intercarpal_r", "lig.dorsal_metacarpal_r", "lig.dorsal_radiocarpal_r", "lig.dorsal_radioulnar_r", "lig.interosseous_intercarpal_r", "lig.interosseous_membrane_forearm_r", "lig.interosseous_metacarpal_r", "lig.metacarpophalangeal_capsules_r", "lig.oblique_cord_r", "lig.palmar_carpometacarpal_r", "lig.palmar_intercarpal_r", "lig.palmar_interphalangeal_r", "lig.palmar_metacarpal_r", "lig.palmar_radiocarpal_r", "lig.palmar_radioulnar_r", "lig.palmar_ulnocarpal_r", "lig.pisohamate_r", "lig.pisometacarpal_r", "lig.proximal_interphalangeal_capsules_r", "lig.radial_collateral_wrist_r", "lig.ulnar_collateral_wrist_r", "lig.wrist_capsule_r", "muscle.abductor_digiti_minimi_hand_r", "muscle.abductor_pollicis_brevis_r", "muscle.abductor_pollicis_longus_r", "muscle.brachioradialis_r", "muscle.extensor_carpi_radialis_brevis_r", "muscle.extensor_carpi_radialis_longus_r", "muscle.extensor_carpi_ulnaris_r", "muscle.extensor_digiti_minimi_r", "muscle.extensor_digitorum_r", "muscle.extensor_indicis_r", "muscle.extensor_pollicis_brevis_r", "muscle.extensor_pollicis_longus_r", "muscle.extensor_retinaculum_hand_r", "muscle.flexor_carpi_radialis_r", "muscle.flexor_carpi_ulnaris_r", "muscle.flexor_digitorum_profundus_r", "muscle.flexor_digitorum_superficialis_r", "muscle.flexor_pollicis_longus_r", "muscle.flexor_retinaculum_hand_r", "muscle.opponens_pollicis_r", "muscle.palmar_aponeurosis_r", "muscle.palmar_interossei.insertion", "muscle.palmar_interossei.origin", "muscle.palmaris_longus_r", "muscle.pectoralis_major_r", "muscle.serratus_anterior_r", "muscle.subscapularis_r", "nerve.axillary_r", "nerve.brachial_plexus_roots_r", "nerve.dorsal_scapular_r", "nerve.inferior_trunk_r", "nerve.lateral_cord_r", "nerve.lateral_pectoral_r", "nerve.long_thoracic_r", "nerve.lower_subscapular_r", "nerve.medial_cord_r", "nerve.medial_cutaneous_arm_r", "nerve.medial_cutaneous_forearm_r", "nerve.medial_pectoral_r", "nerve.median_r", "nerve.middle_trunk_r", "nerve.musculocutaneous_r", "nerve.posterior_cord_r", "nerve.radial_r", "nerve.subclavian_r", "nerve.superior_trunk_r", "nerve.suprascapular_r", "nerve.thoracodorsal_r", "nerve.ulnar_r", "nerve.upper_subscapular_r", "scaphoid.tubercle", "space.anatomical_snuffbox@scaphoid_r", "space.carpal_tunnel@lunate_r", "space.carpal_tunnel@pisiform_r", "space.carpal_tunnel@scaphoid_r", "space.carpal_tunnel@trapezium_r", "space.carpal_tunnel@trapezoid_r", "space.carpal_tunnel@triquetrum_r"] );
const MODELS = {
  upper_limb: ["2026-12-23.1", "2026-12-15.1"],
  upper_limb_muscles: ["2026-12-23.1", "2026-12-18.1"],
  upper_limb_ligaments: ["2026-12-23.1", "2026-12-18.1"],
  upper_limb_nerves: ["2026-12-23.1", "2026-12-18.1"],
  upper_limb_joint_cartilages: ["2026-12-23.1", "2026-12-21.1"],
};
// </table>
const FAR = /^(trapezium|trapezoid|capitate|hamate|metacarpal_\d|(proximal|middle|distal)_phalanx_hand_\d)_r$/;
const vec = ( a ) => new THREE.Vector3().fromArray( a );
const r5 = ( v ) => v.toArray().map( ( x ) => Math.round( x * 1e5 ) / 1e5 );
const point = ( M, a ) => r5( vec( a ).applyMatrix4( M ) );
const way = ( M, a ) => r5( vec( a ).transformDirection( M ) );
const shift = ( w ) => new THREE.Matrix4().makeTranslation( HAND[ 0 ] * w, HAND[ 1 ] * w, HAND[ 2 ] * w );
const HOME = new THREE.Matrix4(), WHOLE = shift( 1 ), MIRROR = new THREE.Matrix4().makeScale( - 1, 1, 1 );
const sided = ( M, left ) => ( left ? MIRROR.clone().multiply( M ).multiply( MIRROR ) : M );
// how high a spot of the forearm or the hand lies: up along the radius, from the middle of the capitate as it stood
// (elsewhere in the body, where nothing else is as far out: Infinity); from TOP on nothing moved
const UP = new THREE.Vector3( 0.1463, 0.9658, - 0.214 ), MIDDLE = new THREE.Vector3( - 0.26529, 0.84323, 0.01847 );
const heightOf = ( p ) => ( p.x < - 0.2 && p.y > 0.65 && p.y < 0.95 ? p.clone().sub( MIDDLE ).dot( UP ) : Infinity ), TOP = 0.06;

// how a part moved as a whole (Matrix4), or null: it stands where it stood. The bones of the wrist and the hand did,
// and what lies wholly in the hand
const soft = ( id ) => id.includes( '.' );   // (muscle.palmaris_longus_r; a bone's id is its name alone)
const moves = new Map();
function moveOf( id, app ) {
  if ( moves.has( id ) ) return moves.get( id );
  let M = null;
  if ( NEAR[ id ] ) M = new THREE.Matrix4().set( ...NEAR[ id ], 0, 0, 0, 1 );
  else if ( FAR.test( id ) ) M = WHOLE;
  else if ( soft( id ) ) {
    const c = app.viewer.parts.get( id )?.def?.center;
    if ( ! c ) return null;   // (not in the view that is open)
    if ( heightOf( vec( c ) ) < 0.012 ) M = WHOLE;
  }
  moves.set( id, M );
  return M;
}
// how a spot of a part moved (p: where it was). A tendon or a nerve bends over the end of the forearm: what runs in
// front from 50 mm above the wrist's middle to 5 below it, what runs behind from 17 to 10 below (tools/wrist/muscles.py);
// two muscles are fixed to the pisiform and go with it there
function moveAt( id, p, app ) {
  const M = moveOf( id, app ), h = heightOf( p );
  if ( ! soft( id ) || h > TOP ) return M || HOME;
  const [ a, b ] = /flexor|palmaris|median|ulnar/.test( id ) ? [ 0.05, - 0.005 ] : [ 0.017, - 0.01 ];
  const by = vec( HAND ).multiplyScalar( M ? 1 : /pronator|brachioradialis/.test( id ) ? 0 : smoothstep( a - h, 0, a - b ) );
  if ( /flexor_carpi_ulnaris|abductor_digiti_minimi_hand/.test( id ) ) by.lerp( new THREE.Vector3().setFromMatrixPosition( moveOf( 'pisiform_r', app ) ), 1 - smoothstep( p.distanceTo( vec( STOOD.pisiform_r ) ), 0.0075, 0.0265 ) );
  return new THREE.Matrix4().makeTranslation( by );
}
// the same for a spot after it: the move that brought it there
function cameBy( id, p, app ) {
  let M = moveAt( id, p, app );
  if ( soft( id ) ) for ( let i = 0; i < 12; i ++ ) M = moveAt( id, p.clone().applyMatrix4( M.clone().invert() ), app );
  return M;
}
const WRIST = { whole: moveOf, spot: moveAt, back: cameBy, anew: soft, tries: () => [ WHOLE, shift( 0.5 ) ], view: WHOLE };

// ---- a line that was laid anew (a nerve). rows, for the right side: { part: [ line, ... ] }, a line the middle of the
// stretch that moved, [ x, y, z, how far it went in x, y, z ] every few millimetres, in tenths of a millimetre. Its ends
// did not move, nor did what lies beyond them or further than NEAR_LINE from it (another branch). middles: the same for a
// muscle that was drawn in another place, a line along its middle; every spot of it goes along
const NEAR_LINE = 0.005;
function laid( rows, more, middles = {} ) {
  const tables = new Map( Object.entries( { ...rows, ...middles } ).map( ( [ id, lines ] ) => [ id, lines.map( ( l ) => l.map( ( r ) => [ 0, 3 ].map( ( k ) => new THREE.Vector3( r[ k ], r[ k + 1 ], r[ k + 2 ] ).multiplyScalar( 1e-4 ) ) ) ) ] ) );
  const anew = new Set( [ ...tables.keys(), ...more ] ), q = new THREE.Vector3(), gone = new THREE.Vector3();
  // (after: p is a spot as it was after the step)
  const at = ( id, p, after ) => {
    const most = id in middles ? Infinity : NEAR_LINE;
    let least = most;
    for ( const line of tables.get( id ) || [] ) for ( let i = 1; i < line.length; i ++ ) {
      const [ a, u ] = line[ i - 1 ], [ b, w ] = line[ i ], from = after ? a.clone().add( u ) : a, along = ( after ? b.clone().add( w ) : b.clone() ).sub( from );
      const t = THREE.MathUtils.clamp( q.subVectors( p, from ).dot( along ) / ( along.lengthSq() || 1 ), 0, 1 ), d = q.addScaledVector( along, - t ).length();
      if ( d < least ) { least = d; gone.lerpVectors( u, w, t ); }
    }
    return least < most ? new THREE.Matrix4().makeTranslation( gone ) : HOME;
  };
  return {
    spot: ( id, p ) => at( id, p, false ), back: ( id, p ) => at( id, p, true ), anew: ( id ) => anew.has( id ),
    tries: ( id ) => ( tables.get( id ) || [] ).flat().map( ( [ , u ] ) => new THREE.Matrix4().makeTranslation( u ) ),
  };
}

// ---- step 2 (11.8.0), the arm's nerves, brought out of its ligaments, and every ligament that was drawn anew with the
// missing ones (the arm's raised joint capsules among them): a left part is asked for by its right one's name, one of the
// middle by its own
// <step 2> written by tools/places/step.py
const ARM_LAID = {
  "nerve.median_r": [[[-2707,8012,389,0,-1,0],[-2709,7954,403,0,-1,0],[-2712,7841,442,0,-1,1],[-2713,7756,473,1,3,10]],[[-2908,7838,441,-1,3,8],[-2933,7722,455,0,5,16],[-2954,7636,470,0,5,10],[-2975,7583,486,1,3,6],[-3022,7481,528,1,2,2],[-3087,7341,619,5,4,6],[-3119,7275,670,5,4,5],[-3138,7235,710,5,3,4],[-3182,7125,844,5,3,3]],[[-2908,7838,441,-1,3,8],[-2900,7780,453,-1,3,9],[-2888,7695,479,-1,4,10],[-2888,7639,499,-1,2,6],[-2901,7526,550,0,0,1]],[[-2713,7756,473,1,3,10],[-2736,7673,496,1,2,6],[-2759,7573,535,0,0,1]],[[-2713,7756,473,1,3,10],[-2687,7704,484,0,1,2],[-2675,7647,498,0,0,0],[-2677,7563,529,0,0,0],[-2679,7512,560,0,0,0],[-2673,7299,726,0,-1,1],[-2672,7253,771,0,-1,1]]],
  "nerve.radial_r": [[[-2294,11501,-362,0,0,1],[-2347,11330,-340,-2,2,10],[-2362,11244,-321,-1,4,20],[-2375,11132,-279,2,11,35],[-2384,11051,-243,22,19,49],[-2390,11000,-222,27,20,52]],[[-2368,11202,-307,0,9,24],[-2442,11158,-331,-1,4,13],[-2495,11092,-359,0,0,1]],[[-2390,11000,-222,27,20,52],[-2396,10947,-195,40,18,47],[-2400,10891,-174,44,15,39],[-2412,10774,-151,28,15,22],[-2446,10632,-119,10,15,3],[-2478,10486,-109,4,15,-2],[-2489,10458,-103,6,14,-3],[-2532,10382,-81,7,12,-3],[-2572,10303,-75,5,12,0],[-2592,10246,-77,4,12,0],[-2612,10158,-81,2,12,1],[-2625,10070,-92,1,11,1],[-2640,9951,-94,1,10,0],[-2657,9773,-76,1,8,-1],[-2682,9625,-66,1,6,0],[-2711,9509,-61,2,5,0],[-2782,9345,-45,1,3,0],[-2805,9258,-37,0,2,0],[-2829,9081,-14,0,0,0],[-2847,8948,23,0,-1,0]],[[-3210,7998,470,0,0,-1],[-3278,7885,540,0,-4,-8],[-3286,7862,557,0,-5,-10],[-3291,7804,595,0,-6,-11]],[[-2390,11000,-222,27,20,52],[-2410,10977,-221,39,15,38],[-2429,10955,-221,39,12,32],[-2447,10931,-225,36,13,35],[-2479,10884,-243,24,13,49],[-2492,10860,-256,19,12,53],[-2509,10810,-283,14,13,45],[-2517,10756,-307,8,16,33],[-2517,10699,-323,2,16,21],[-2510,10640,-335,-2,14,11],[-2491,10553,-344,-4,8,2],[-2465,10447,-336,-1,0,1]]],
  "nerve.ulnar_r": [[[-1795,11527,-406,1,1,0],[-1805,11409,-421,5,1,-1],[-1836,11294,-435,15,0,-7],[-1880,11183,-446,30,-3,-16],[-1940,11080,-447,46,-10,-29],[-1971,11029,-435,52,-14,-34],[-1991,10976,-416,56,-16,-38],[-1996,10948,-408,54,-15,-36],[-1995,10889,-397,47,-13,-30],[-1971,10772,-387,31,-13,-17],[-1963,10714,-377,22,-12,-11],[-1964,10656,-361,14,-10,-7],[-1976,10542,-325,3,-6,-2],[-1995,10398,-288,-2,-4,1],[-2030,10255,-262,-2,-4,1],[-2057,10171,-241,-2,-4,1],[-2113,9984,-165,-1,-3,1],[-2142,9845,-118,-1,-3,1],[-2182,9707,-75,-1,-2,1],[-2213,9594,-49,-1,-2,0],[-2297,9347,18,0,-1,0],[-2335,9208,61,0,-1,0],[-2374,9046,129,0,1,2],[-2392,8936,174,0,2,4],[-2406,8881,192,0,3,5],[-2438,8800,215,0,3,7],[-2475,8724,246,0,5,9],[-2499,8678,275,0,4,8],[-2567,8552,385,0,3,6],[-2580,8473,422,0,3,6]],[[-2548,7985,415,0,0,1],[-2536,7809,446,-6,10,22]],[[-2674,7906,422,0,-1,0],[-2700,7824,446,0,0,3],[-2713,7756,473,1,3,10]],[[-2536,7809,446,-6,10,22],[-2526,7786,462,-6,13,26],[-2478,7666,537,-1,2,0],[-2459,7592,582,-1,1,-1],[-2407,7403,718,-1,2,1],[-2362,7298,828,0,1,1]],[[-2444,8054,427,0,1,0],[-2417,8000,429,2,2,2],[-2397,7945,441,2,3,6],[-2391,7918,453,1,4,8],[-2392,7868,485,-3,7,13],[-2393,7790,529,-2,3,7],[-2372,7676,560,0,2,3],[-2363,7624,586,1,2,2],[-2352,7550,637,1,2,3],[-2303,7286,810,1,5,9]],[[-2536,7809,446,-6,10,22],[-2544,7761,481,-4,8,18],[-2550,7707,507,-2,5,12],[-2557,7623,536,0,3,4],[-2563,7569,561,0,2,1],[-2577,7396,679,-1,4,3],[-2581,7293,739,0,3,1],[-2585,7247,778,1,2,1],[-2589,7212,826,2,3,1],[-2594,7154,936,2,3,1]]],
};
const ARM_ANEW = ["lig.anterior_longitudinal", "lig.arcuate_popliteal_r", "lig.costotransverse_r", "lig.costoxiphoid_r", "lig.cricoarytenoid_capsule_r", "lig.cricothyroid_capsule_r", "lig.deltoid_r", "lig.dorsal_metatarsal_r", "lig.external_intercostal_membrane_r", "lig.glenohumeral_r", "lig.internal_intercostal_membrane_r", "lig.interosseous_cuneometatarsal_r", "lig.interosseous_metatarsal_r", "lig.interspinous", "lig.intra_articular_costal_r", "lig.knee_capsule_r", "lig.ligamenta_flava", "lig.long_plantar_r", "lig.lumbocostal_r", "lig.palmar_metacarpophalangeal_r", "lig.plantar_calcaneonavicular_r", "lig.plantar_metatarsal_r", "lig.posterior_sacroiliac_r", "lig.sacrospinous_r", "lig.sacrotuberous_r", "lig.shoulder_capsule_r", "lig.tibial_collateral_r", "muscle.bicipital_aponeurosis_r", "nerve.median_r", "nerve.radial_r", "nerve.ulnar_r"];
// </step 2>
const ARM = laid( ARM_LAID, ARM_ANEW );

// ---- step 3, the muscles of the leg and the arm: the faces with which they touch. From outside they look as they did
// <step 3> written by tools/places/step.py
const MUSCLES_LAID = {
};
const MUSCLES_ANEW = ["muscle.abductor_pollicis_longus_r", "muscle.adductor_brevis_r", "muscle.adductor_longus_r", "muscle.adductor_magnus_r", "muscle.anconeus_r", "muscle.biceps_brachii_r", "muscle.biceps_femoris_r", "muscle.brachialis_r", "muscle.brachioradialis_r", "muscle.coracobrachialis_r", "muscle.deltoid_r", "muscle.extensor_carpi_ulnaris_r", "muscle.extensor_digitorum_longus_r", "muscle.extensor_digitorum_r", "muscle.fibularis_brevis_r", "muscle.fibularis_longus_r", "muscle.flexor_digitorum_profundus_r", "muscle.flexor_pollicis_longus_r", "muscle.gastrocnemius_r", "muscle.gluteus_maximus_r", "muscle.gluteus_minimus_r", "muscle.gracilis_r", "muscle.infraspinatus_r", "muscle.pectineus_r", "muscle.pectoralis_major_r", "muscle.pectoralis_minor_r", "muscle.piriformis_r", "muscle.plantaris_r", "muscle.popliteus_r", "muscle.pronator_teres_r", "muscle.rectus_femoris_r", "muscle.sartorius_r", "muscle.semimembranosus_r", "muscle.short_head_of_biceps_femoris_r", "muscle.soleus_r", "muscle.subclavius_r", "muscle.supraspinatus_r", "muscle.triceps_brachii_r", "muscle.vastus_lateralis_r", "muscle.vastus_medialis_r"];
// </step 3>
const MUSCLES = { ...laid( MUSCLES_LAID, MUSCLES_ANEW ), alike: true };

// ---- step 4, the leg's nerves and vessels, brought out of its ligaments and joint capsules; the deep arch of the sole
// with what leaves and joins it, laid where it was measured; the great saphenous vein straight past the cord
// <step 4> written by tools/places/step.py
const LEG_LAID = {
  "artery.anterior_lateral_malleolar_r": [[[-839,1129,-203,0,0,1],[-855,1074,-219,0,-3,2],[-881,1020,-222,0,-5,3],[-938,952,-224,-4,-6,11],[-958,931,-230,-7,-6,17],[-983,892,-267,-23,-7,32],[-987,870,-322,-39,-15,38],[-1000,855,-344,-41,-15,37],[-1044,821,-361,-43,-16,34],[-1053,812,-368,-43,-16,34]]],
  "artery.common_plantar_digital_r": [[[-841,210,649,-1,0,0],[-847,183,701,-3,-11,4],[-856,158,754,-1,-32,1],[-850,155,783,0,-31,5],[-838,153,809,-3,-26,11],[-833,146,838,-7,-20,17]],[[-1009,247,610,1,0,0],[-1004,213,658,8,-6,11],[-991,177,704,16,-21,11],[-993,166,731,20,-36,11],[-1000,163,760,19,-44,14],[-1002,163,765,19,-43,15]],[[-1090,177,533,0,-1,0],[-1088,157,554,-1,-1,1],[-1089,147,581,-2,0,2],[-1099,138,638,-6,-19,-4],[-1109,142,665,-8,-34,-6],[-1124,156,692,-10,-43,-4]],[[-1172,149,489,0,0,0],[-1186,142,515,2,-15,3],[-1224,125,557,13,-54,5],[-1230,122,565,12,-57,7]]],
  "artery.deep_plantar_arch_r": [[[-1033,203,-113,0,0,0],[-1027,221,-90,5,-1,19],[-1021,240,-68,-2,-12,42],[-1015,258,-45,-11,-13,61],[-1000,284,7,-66,-39,92],[-994,295,34,-79,-43,110],[-973,323,82,-87,-43,148],[-938,363,109,-89,-38,195],[-933,391,114,-67,-40,215],[-918,399,132,-44,-23,201],[-905,396,158,-27,12,185],[-900,402,187,2,28,167],[-877,414,186,19,31,156],[-856,401,173,18,29,132],[-838,383,156,11,23,110],[-794,359,125,-15,2,63],[-767,354,114,-16,-8,40],[-710,367,102,2,-12,-1],[-681,367,97,5,-7,-6],[-677,366,96,0,0,0]]],
  "artery.deep_plantar_r": [[[-897,399,184,24,42,169],[-897,408,212,35,41,146],[-886,418,237,33,44,119],[-866,426,257,20,49,93],[-849,442,275,10,47,71],[-838,463,292,6,39,51],[-829,510,326,12,20,22],[-803,558,367,0,0,0]]],
  "artery.dorsal_digital_foot_r": [[[-1224,271,132,0,0,1],[-1258,222,269,-1,0,1],[-1282,200,319,-2,-1,1],[-1299,192,341,-3,0,1],[-1359,200,444,-7,1,-1],[-1387,195,497,-9,1,-3],[-1402,175,583,-12,2,-3],[-1402,160,640,-11,1,-3],[-1438,127,749,-10,0,-3],[-1462,119,850,-13,-1,-3]],[[-1173,227,769,1,0,0],[-1199,197,814,3,0,0],[-1224,175,864,5,0,0],[-1232,153,918,8,0,-1],[-1238,148,947,9,-1,-2],[-1250,145,973,10,-1,-2],[-1279,129,1023,12,-1,-2],[-1288,123,1050,13,-1,-2]]],
  "artery.dorsal_metatarsal_r": [[[-1063,515,32,-1,0,0],[-1072,503,151,-4,22,1],[-1086,484,204,-4,22,2],[-1088,482,234,0,17,1],[-1078,457,287,1,11,-1],[-1084,436,374,1,4,-1],[-1105,364,502,0,1,-1],[-1112,346,543,0,0,-1]]],
  "artery.fibular_r": [[[-944,1121,-424,-1,1,1],[-954,1080,-382,-2,1,2],[-972,1042,-340,-4,3,4],[-981,1000,-300,-6,6,8],[-991,951,-268,-7,6,10],[-1005,880,-235,-8,5,10]]],
  "artery.inferior_lateral_genicular_r": [[[-784,4314,-574,25,4,-32],[-843,4321,-568,24,1,-15],[-873,4322,-568,22,1,-14],[-931,4312,-565,18,3,-12],[-1012,4292,-531,11,5,-10],[-1085,4278,-482,5,4,-8],[-1130,4280,-442,2,2,-5],[-1148,4275,-419,1,2,-4],[-1156,4267,-391,0,1,-2],[-1158,4266,-352,0,1,1]]],
  "artery.inferior_medial_genicular_r": [[[-552,4063,-556,1,0,1],[-603,4061,-587,0,0,0],[-631,4060,-596,-1,-1,0],[-661,4061,-600,-1,-1,-1],[-687,4075,-606,-2,-2,-2],[-704,4097,-615,-2,-2,-5],[-731,4150,-620,1,-1,-14],[-754,4237,-616,10,2,-32],[-759,4294,-598,21,4,-41],[-779,4363,-564,31,4,-32]]],
  "artery.lateral_circumflex_femoral_r": [[[-970,8261,95,0,0,0],[-986,8279,79,-6,-4,-1],[-1037,8306,62,-13,-13,-1],[-1075,8350,60,-26,-21,0],[-1091,8375,67,-32,-24,-1],[-1102,8432,75,-42,-24,3],[-1109,8491,70,-46,-20,8],[-1119,8549,68,-44,-17,2],[-1121,8576,55,-42,-14,3],[-1123,8596,34,-41,-11,3],[-1121,8619,-15,-40,-9,0]]],
  "artery.medial_circumflex_femoral_r": [[[-803,8264,-290,0,1,0],[-815,8292,-291,-1,1,0],[-849,8340,-290,-1,1,-1],[-913,8402,-296,0,1,-3],[-950,8449,-293,1,2,-4],[-966,8473,-285,3,4,-5],[-1001,8541,-240,5,10,-14],[-1037,8583,-218,6,10,-14],[-1060,8619,-176,5,10,-14],[-1070,8635,-130,5,9,-14]]],
  "artery.middle_genicular_r": [[[-764,4604,-491,13,0,-4],[-765,4592,-464,11,1,-5],[-764,4573,-442,7,3,-4],[-760,4545,-432,2,4,-2],[-753,4487,-421,2,5,-1],[-757,4383,-413,4,7,0]]],
  "artery.plantar_metatarsal_r": [[[-906,397,157,33,43,196],[-902,408,184,32,21,181],[-895,424,208,30,-6,170],[-898,429,236,38,-22,153],[-892,425,265,37,-30,135],[-880,428,292,30,-47,118],[-866,425,317,19,-55,105],[-849,383,394,8,-42,70],[-841,321,496,3,-19,24],[-837,279,552,0,0,1]],[[-934,365,113,-77,-23,210],[-943,379,135,-68,-39,197],[-960,385,159,-50,-47,182],[-974,383,185,-35,-46,165],[-975,368,272,-28,-32,104],[-984,356,330,-15,-23,65],[-995,327,424,0,0,0]],[[-992,298,40,-75,-27,170],[-996,300,53,-76,-32,170],[-1014,305,141,-57,-31,128],[-1035,295,195,-34,-18,104],[-1043,298,224,-27,-21,90],[-1056,285,281,-18,-12,64],[-1083,270,365,-2,-9,23],[-1090,254,411,0,-1,0]],[[-1007,273,-17,-63,-28,127],[-1021,273,9,-60,-35,112],[-1033,269,36,-55,-34,100],[-1059,254,88,-38,-23,82],[-1101,230,196,-12,-13,38],[-1122,203,289,0,0,-1]],[[-1006,303,108,-38,-2,163],[-1009,304,166,-34,30,111],[-1032,313,221,-12,53,70],[-1036,327,246,-10,53,53],[-1051,389,308,-13,24,26],[-1066,408,325,-5,15,20],[-1083,438,366,1,4,0]],[[-980,362,307,14,12,27],[-976,378,363,4,14,16],[-970,417,406,-1,7,11],[-976,464,441,1,0,6],[-976,480,460,0,0,0]],[[-1045,263,58,-1,-17,2],[-1051,260,87,3,-1,-1],[-1071,270,142,4,6,-1],[-1084,284,165,2,3,-1],[-1096,304,183,2,7,-5],[-1129,349,225,0,0,1]]],
  "artery.popliteal_r": [[[-748,4804,-389,1,0,0],[-750,4776,-400,2,-1,0],[-766,4564,-509,18,-1,-8],[-774,4450,-546,31,1,-17],[-782,4333,-570,28,4,-34],[-803,4132,-623,2,0,-1],[-812,4093,-622,1,0,0]]],
  "artery.posterior_tibial_recurrent_r": [[[-956,3796,-445,0,-1,0],[-924,3803,-395,1,-2,-2],[-915,3814,-374,3,-3,-1],[-961,3889,-356,7,-2,-5],[-973,3915,-359,9,-2,-7],[-980,3943,-369,12,-3,-10],[-978,4024,-406,18,-7,-14],[-981,4071,-444,17,-7,-13],[-983,4110,-489,15,-8,-12],[-984,4133,-508,15,-7,-11],[-984,4165,-521,15,-8,-11]]],
  "artery.proper_plantar_digital_r": [[[-833,146,838,-7,-20,17],[-843,155,956,-4,-8,5],[-861,160,1002,0,-1,0]],[[-867,162,1010,0,0,1],[-922,166,1080,8,-1,4],[-944,156,1134,9,0,3],[-950,133,1177,0,1,0]],[[-833,146,838,-7,-20,17],[-845,171,849,-6,-20,15],[-858,190,868,-4,-18,14],[-873,198,892,-2,-16,14],[-908,198,940,2,-11,14],[-936,191,992,7,-7,16],[-944,183,1019,11,-5,17],[-940,176,1078,17,0,16],[-939,176,1108,11,-5,14],[-949,176,1135,5,-7,10],[-984,179,1183,-1,-1,3],[-1009,184,1197,-1,0,1],[-1034,179,1213,-1,2,1],[-1048,174,1238,-1,4,0],[-1074,165,1318,-1,4,-1]],[[-1002,163,765,19,-43,15],[-1007,166,794,18,-42,15],[-1029,194,876,14,-30,8],[-1049,193,963,9,-17,5],[-1088,191,1044,5,-6,2],[-1123,190,1159,1,-1,1],[-1127,185,1178,1,0,0]],[[-1002,163,765,19,-43,15],[-1009,158,793,17,-44,15],[-1054,176,868,11,-36,10],[-1096,194,979,5,-5,0],[-1125,195,1031,3,5,-1],[-1165,196,1075,1,7,-2],[-1185,178,1127,0,5,-2],[-1202,169,1184,0,3,-1],[-1223,154,1232,-1,2,0]],[[-1124,156,692,-10,-43,-4],[-1136,149,718,-16,-43,-8],[-1156,142,738,-16,-39,-7],[-1179,142,757,-13,-36,-4],[-1195,140,783,-10,-31,-2],[-1214,144,839,-6,-19,-3],[-1229,139,897,-1,-7,-2],[-1243,129,954,3,-4,-1],[-1282,118,1034,6,-1,1],[-1287,106,1071,7,-1,1]],[[-1230,122,565,12,-57,7],[-1256,150,610,8,-61,8],[-1274,154,633,7,-57,6],[-1312,148,678,1,-29,-5],[-1323,139,704,-1,-12,-5],[-1329,129,731,2,-2,-3],[-1339,124,759,8,0,-1],[-1357,129,814,14,1,2],[-1383,109,886,14,1,2]],[[-1124,156,692,-10,-43,-4],[-1132,158,751,-10,-39,-4],[-1151,160,838,-6,-27,-4],[-1237,151,1029,-1,-6,-1],[-1266,152,1114,0,-2,-1],[-1272,148,1143,0,-1,-1],[-1282,125,1203,0,-1,0]],[[-1230,122,565,12,-57,7],[-1233,147,618,12,-57,8],[-1260,157,703,7,-46,4],[-1278,161,760,5,-26,-2],[-1290,159,787,1,-22,-3],[-1342,135,891,0,-10,-2],[-1396,133,997,-1,-6,-1],[-1409,130,1046,-1,-5,-1]]],
  "artery.sural_r": [[[-676,4799,-411,0,0,-1],[-643,4759,-484,-1,3,-2],[-628,4742,-502,-1,4,-3],[-589,4699,-515,-1,7,-7],[-568,4683,-527,-1,9,-9],[-518,4665,-552,-2,10,-10],[-499,4665,-558,-2,9,-10]],[[-606,4714,-509,-1,6,-6],[-594,4689,-518,-3,7,-7],[-603,4671,-513,-3,7,-7]],[[-860,4719,-574,1,1,0],[-882,4706,-589,2,1,0],[-908,4694,-595,3,2,-2],[-936,4683,-594,3,3,-5],[-962,4672,-585,3,4,-8],[-987,4658,-566,2,5,-11]]],
  "nerve.deep_fibular_r": [[[-1036,3002,-314,0,-1,0],[-1034,2974,-320,-1,-1,1],[-1044,2948,-309,0,-2,0],[-1042,2919,-306,0,-2,0],[-1006,2592,-297,0,-3,0],[-978,2354,-314,0,-4,0],[-967,2176,-333,0,-4,0],[-966,2056,-339,0,-5,0],[-975,1967,-342,0,-5,0],[-972,1817,-334,0,-6,0],[-973,1728,-324,0,-6,1],[-960,1553,-285,1,-6,1],[-947,1436,-265,1,-7,1],[-913,1261,-237,2,-7,1],[-871,1089,-208,3,-8,1],[-842,1006,-192,1,-8,1],[-842,977,-188,-2,-9,1],[-857,889,-180,-1,-8,3],[-859,861,-168,1,-7,7],[-857,839,-148,2,-4,10],[-846,797,-70,2,-1,11],[-845,745,3,4,1,14],[-841,717,56,8,7,16],[-823,685,170,14,15,17],[-820,673,197,16,15,17],[-833,635,240,20,17,21],[-828,623,267,19,15,20],[-827,604,289,20,13,17],[-833,585,312,17,6,7],[-836,573,339,12,-2,1],[-822,535,419,6,-2,1],[-804,501,500,6,-1,2],[-792,468,555,8,-1,2]]],
  "nerve.lateral_plantar_r": [[[-1035,184,186,0,0,1],[-1040,173,213,-1,0,1],[-1082,152,289,1,0,3],[-1096,149,346,5,-1,4],[-1154,140,449,13,-9,7],[-1194,146,529,16,-13,10],[-1211,141,565,16,-14,10]],[[-1211,141,565,16,-14,10],[-1236,132,618,16,-30,5],[-1266,142,702,1,-30,-2],[-1271,146,761,-2,-22,-4],[-1282,139,819,-1,-15,-4],[-1317,106,895,-2,-7,-1],[-1334,99,952,-2,-4,-1],[-1362,101,1004,-2,-2,-1],[-1364,95,1033,-2,-2,-1],[-1353,82,1069,-2,-2,-1]],[[-1211,141,565,16,-14,10],[-1246,141,613,16,-40,4],[-1263,145,637,15,-43,3],[-1299,150,684,10,-36,-1],[-1333,144,732,7,-28,-3],[-1353,117,815,6,-20,0],[-1385,88,893,6,-16,2],[-1402,81,928,6,-16,3]]],
  "nerve.medial_plantar_r": [[[-807,147,587,0,-1,1],[-817,128,674,1,-13,0],[-822,129,733,1,-22,1],[-825,139,760,1,-24,3]],[[-835,192,374,0,0,1],[-899,166,506,-1,0,2],[-936,156,587,0,-3,3],[-965,149,671,1,-18,1],[-979,143,718,-1,-20,0]],[[-825,139,760,1,-24,3],[-822,144,820,0,-25,3],[-819,141,909,-1,-8,1],[-833,134,967,-1,-2,1],[-873,119,1046,-1,-1,1],[-883,115,1074,-1,-1,1],[-889,108,1133,0,-1,0]],[[-825,139,760,1,-24,3],[-866,148,839,1,-24,2],[-885,148,895,1,-17,2],[-914,146,1042,0,-4,0],[-937,139,1159,0,0,-1]],[[-979,143,718,-1,-20,0],[-994,139,776,-1,-19,0],[-1023,154,891,0,-8,-2],[-1034,151,950,0,-4,-2],[-1039,143,978,0,-2,-1],[-1043,121,1023,0,-1,0]],[[-979,143,718,-1,-20,0],[-993,144,745,-2,-24,-1],[-1021,145,798,0,-22,0],[-1069,150,907,1,-6,-1],[-1084,147,965,0,-3,-1],[-1087,133,1023,0,-1,-1]]],
  "nerve.saphenous_r": [[[-766,7810,325,0,-1,0],[-750,7601,335,0,-1,0],[-736,7422,353,0,-1,0],[-726,7183,358,0,-1,0],[-712,7125,364,1,-1,0],[-674,7045,375,1,-1,0],[-649,6991,373,1,-1,0],[-620,6906,362,1,-2,0],[-536,6656,309,0,-2,-1],[-519,6572,281,0,-2,-1],[-502,6370,225,0,-2,-1],[-475,6141,161,0,-2,-1],[-468,6027,124,0,-2,-1],[-406,5570,-7,0,-3,-1],[-371,5255,-97,0,-3,-1],[-334,4999,-173,0,-3,-1],[-321,4856,-216,1,-2,-4],[-320,4683,-268,6,2,-15],[-321,4624,-278,13,2,-17],[-327,4536,-291,8,2,-8],[-315,4477,-292,3,1,-2],[-305,4449,-296,2,1,-1],[-287,4414,-295,1,1,0]]],
  "vein.genicular_r": [[[-798,4392,-614,0,0,0],[-757,4312,-622,-11,-2,-24],[-748,4284,-624,-14,-4,-21],[-738,4255,-627,-10,0,-5],[-729,4227,-630,-5,1,1],[-706,4146,-625,0,-1,1]],[[-803,4420,-598,-1,1,0],[-822,4399,-589,-2,1,1],[-874,4371,-580,-4,2,2],[-932,4361,-579,-6,4,3],[-961,4357,-573,-7,5,3],[-1041,4338,-536,-11,8,3],[-1088,4326,-502,-14,10,3],[-1108,4322,-480,-16,11,2],[-1140,4317,-430,-36,13,-15],[-1153,4316,-403,-39,13,-17],[-1187,4318,-288,-27,9,-10],[-1187,4320,-260,-26,8,-9],[-1177,4322,-233,-23,7,-9],[-1188,4322,-206,-20,6,-7],[-1187,4325,-176,-18,5,-6],[-1167,4331,-120,-13,4,-6],[-1165,4330,-91,-11,3,-5],[-1171,4323,-62,-9,3,-4],[-1193,4278,12,-5,1,-1],[-1191,4263,38,-3,1,0],[-1171,4241,90,-1,0,1]]],
  "vein.great_saphenous_r": [[[-357,7102,347,-1,1,0],[-346,7159,360,-8,-5,-5],[-306,7229,399,-45,2,-30],[-263,7292,448,-83,17,-65],[-255,7318,458,-91,16,-71],[-254,7348,462,-92,12,-72],[-260,7376,469,-86,10,-74],[-298,7421,477,-49,16,-73],[-318,7443,473,-32,20,-65],[-337,7464,463,-17,25,-52],[-344,7492,457,-10,23,-44],[-349,7550,445,-2,16,-27],[-346,7640,435,1,4,-3],[-342,7674,439,0,-1,-1]]],
  "vein.intercapitular_foot_r": [[[-979,300,94,-64,-23,176],[-999,317,146,-55,-11,145],[-1018,323,203,-32,19,98],[-1029,327,261,-22,47,59],[-1040,340,285,-15,49,47],[-1060,398,349,-5,28,25],[-1072,440,390,-3,11,12],[-1086,468,422,1,0,0]],[[-826,260,572,2,-9,12],[-827,273,598,2,-8,9],[-833,286,655,0,-1,1],[-832,298,670,0,-1,-1]],[[-956,364,249,-6,-10,91],[-964,373,307,-7,-3,69],[-964,370,336,-10,9,57],[-972,365,364,-3,22,47],[-980,372,392,7,25,37],[-979,382,419,5,24,27],[-975,399,443,-6,18,19],[-1000,449,504,1,0,0]],[[-1008,286,22,-37,-63,38],[-1012,281,51,-24,-40,27],[-1021,282,80,-14,-21,17],[-1034,284,106,-10,-6,10],[-1052,289,130,-4,1,9],[-1070,296,152,2,1,10],[-1082,299,180,1,4,6],[-1101,302,202,-2,5,0],[-1123,316,225,1,1,0]]],
  "vein.lateral_circumflex_femoral_r": [[[-1118,8636,-16,-28,-5,1],[-1118,8615,40,-26,-8,8],[-1108,8597,60,-22,-10,9],[-1056,8534,93,-6,3,28],[-1032,8480,94,18,14,45],[-1015,8424,82,36,14,57],[-1009,8396,74,37,11,58],[-997,8370,78,27,6,43],[-983,8347,89,28,1,24],[-969,8327,106,24,-6,5],[-967,8315,125,-1,2,-1]]],
  "vein.medial_circumflex_femoral_r": [[[-1070,8653,-119,0,4,-4],[-1036,8629,-199,-1,4,-4],[-1023,8615,-221,-2,4,-5],[-1008,8594,-237,-2,5,-7],[-980,8544,-255,-1,6,-8],[-949,8471,-296,0,4,-2],[-932,8447,-302,0,3,-2],[-811,8317,-278,-1,2,-1],[-789,8263,-283,-1,2,0],[-780,8234,-280,-1,2,0],[-769,8208,-270,-1,2,-1],[-756,8188,-253,-1,1,-1],[-727,8158,-211,-1,1,-2],[-711,8148,-187,-1,1,-2],[-671,8142,-107,-1,0,-2],[-655,8147,-50,0,0,-2],[-641,8160,7,0,0,-2],[-624,8193,89,0,-1,-1],[-622,8218,143,0,-1,-1],[-628,8244,196,0,-1,-1],[-636,8283,240,0,-1,-1],[-655,8358,286,0,-1,0],[-660,8391,296,0,-1,0]]],
  "vein.plantar_digital_r": [[[-1391,64,890,-2,-83,4],[-1383,74,863,-1,-82,1],[-1358,87,811,2,-84,-6],[-1334,87,756,4,-85,-13],[-1325,93,729,3,-76,-14],[-1308,129,685,9,-68,-15],[-1298,150,667,8,-68,-21],[-1290,171,648,20,-78,-25],[-1274,184,627,26,-72,-19],[-1249,184,611,15,-44,-15],[-1214,189,578,0,0,0]],[[-1399,86,1044,-9,-42,1],[-1393,91,1015,-8,-42,-1],[-1333,96,879,-2,-50,-12],[-1276,134,781,5,-59,-22],[-1262,146,758,-5,-58,-27],[-1260,163,733,-9,-70,-34],[-1263,169,704,2,-77,-37],[-1256,170,675,4,-75,-38],[-1246,171,647,5,-55,-32],[-1234,173,620,4,-30,-20],[-1214,189,578,0,0,0]],[[-1224,93,1239,-5,-5,-5],[-1204,100,1184,-4,-4,-6],[-1193,110,1158,-4,-4,-7],[-1175,118,1136,-1,-5,-6],[-1156,117,1113,2,-6,-3],[-1144,109,1087,5,-8,-1],[-1131,105,1061,6,-5,-2],[-1119,111,1034,5,-5,-3],[-1102,135,983,4,-6,-5],[-1078,148,897,4,-10,-8],[-1070,143,869,5,-11,-8],[-1030,132,789,4,-16,-10],[-1019,134,762,4,-13,-10],[-1014,140,743,4,-7,-7]],[[-1027,144,860,0,-1,0],[-1015,135,802,3,-20,-4],[-1015,134,773,1,-21,-8],[-1014,140,743,4,-7,-7]],[[-1080,107,1319,0,-6,-10],[-1058,97,1265,-1,-5,-8],[-1046,100,1238,-1,-5,-8],[-1018,124,1191,-2,-4,-5],[-984,127,1142,0,-1,-1],[-971,121,1116,1,-2,0],[-961,121,1088,1,-5,2],[-942,164,1012,8,-23,-2],[-923,186,961,14,-40,-2],[-909,207,944,20,-50,-4],[-896,220,921,23,-62,-4],[-880,226,897,26,-70,-2],[-864,222,872,26,-76,1],[-852,209,848,24,-77,2],[-846,193,830,18,-64,-3]],[[-950,76,1228,0,0,-1],[-949,97,1173,-1,-1,-1],[-938,119,1118,-2,-3,-2],[-925,127,1093,-2,-7,-3],[-888,134,1047,-2,-20,-3],[-836,155,978,3,-47,-4],[-832,164,949,5,-56,-5],[-838,187,863,10,-76,-8],[-844,193,835,16,-67,-5],[-846,193,830,18,-64,-3]]],
  "vein.plantar_metatarsal_r": [[[-846,193,830,18,-64,-3],[-847,183,772,13,-56,12],[-846,184,742,8,-60,20],[-845,207,687,4,-53,44],[-852,234,634,11,-45,70],[-851,241,605,5,-39,82],[-836,250,581,-15,-36,87],[-823,265,559,-30,-43,89],[-823,283,535,-29,-54,92],[-826,301,511,-20,-66,96],[-829,336,463,5,-82,111],[-830,353,438,9,-86,118],[-846,404,332,22,-86,153],[-852,420,244,23,-64,186],[-865,427,186,23,-46,210],[-871,419,159,19,-26,222],[-879,400,137,15,5,229],[-892,393,119,21,24,235]],[[-1014,140,743,4,-7,-7],[-984,165,698,-6,-16,9],[-983,187,678,-1,-27,15],[-989,204,655,8,-30,27],[-1005,229,603,18,-29,52],[-1008,240,575,16,-30,64],[-1003,272,492,-4,-39,97],[-991,309,378,-15,-46,140],[-961,361,275,-36,-75,170],[-954,371,217,-39,-74,193],[-941,372,158,-57,-66,214],[-938,392,138,-65,-83,216],[-933,404,116,-76,-91,220],[-918,399,103,-93,-80,221]],[[-1128,125,691,6,-4,7],[-1100,108,641,-2,-1,20],[-1092,110,613,-3,-7,28],[-1091,123,587,0,-17,33],[-1096,187,486,0,-39,56],[-1092,213,433,-5,-39,74],[-1066,256,325,-27,-43,103],[-1045,272,239,-34,-36,128],[-1025,281,184,-45,-31,143],[-1000,294,131,-65,-39,152],[-973,305,79,-98,-60,162],[-962,317,55,-108,-74,164],[-957,326,44,-109,-78,166]],[[-1137,154,440,0,0,-1],[-1136,152,410,0,1,8],[-1124,175,326,4,0,39],[-1127,184,298,11,-1,48],[-1112,195,242,1,-1,64],[-1082,225,163,-24,-25,81],[-1038,261,95,-58,-55,88],[-1017,277,41,-69,-68,102],[-1007,291,18,-72,-80,105],[-986,293,0,-82,-72,110]]],
  "vein.plantar_venous_arch_r": [[[-650,369,-34,0,-1,0],[-676,377,-26,-16,9,9],[-699,389,-12,-34,-3,23],[-724,387,5,-45,-15,41],[-748,379,20,-44,-17,69],[-795,358,52,2,11,139],[-817,352,70,6,19,168],[-837,358,92,6,33,189],[-854,366,115,7,51,207],[-876,380,125,-4,35,232],[-901,392,115,-24,1,240],[-922,395,98,-37,-38,243],[-926,369,83,-73,-42,248],[-940,349,66,-89,-51,236],[-968,311,29,-96,-60,189],[-980,294,7,-90,-59,163],[-987,275,-15,-83,-52,135],[-996,254,-33,-56,-31,105],[-1012,233,-47,-17,-9,74],[-1019,214,-69,-6,-6,47],[-1023,180,-111,0,0,0]]],
};
const LEG_ANEW = ["artery.anterior_lateral_malleolar_r", "artery.arcuate_r", "artery.common_plantar_digital_r", "artery.deep_femoral_r", "artery.deep_plantar_arch_r", "artery.deep_plantar_r", "artery.dorsal_digital_foot_r", "artery.dorsal_metatarsal_r", "artery.dorsalis_pedis_r", "artery.fibular_r", "artery.genicular_anastomosis_r", "artery.inferior_lateral_genicular_r", "artery.inferior_medial_genicular_r", "artery.lateral_circumflex_femoral_r", "artery.medial_circumflex_femoral_r", "artery.middle_genicular_r", "artery.plantar_metatarsal_r", "artery.popliteal_r", "artery.posterior_tibial_r", "artery.posterior_tibial_recurrent_r", "artery.proper_plantar_digital_r", "artery.sural_r", "nerve.deep_fibular_r", "nerve.lateral_plantar_r", "nerve.medial_plantar_r", "nerve.saphenous_r", "nerve.superficial_fibular_r", "nerve.sural_r", "vein.deep_femoral_r", "vein.dorsal_metatarsal_r", "vein.external_pudendal_r", "vein.genicular_r", "vein.great_saphenous_r", "vein.intercapitular_foot_r", "vein.lateral_circumflex_femoral_r", "vein.medial_circumflex_femoral_r", "vein.plantar_digital_r", "vein.plantar_metatarsal_r", "vein.plantar_venous_arch_r", "vein.popliteal_r", "vein.small_saphenous_r", "vein.superficial_epigastric_r"];
// </step 4>
const LEG = laid( LEG_LAID, LEG_ANEW );

// ---- step 5, muscles of the trunk that lay behind, in or in front of what they lie beside: quadratus lumborum, the
// diaphragm's back, coccygeus, piriformis, the slips at the eleventh rib; the nerves that run on them went along
// <step 5> written by tools/places/step.py
const TRUNK_LAID = {
  "nerve.iliohypogastric_r": [[[-489,10929,-369,0,-1,1],[-558,10890,-412,2,-4,2],[-604,10857,-431,8,-9,-2],[-648,10817,-435,19,-16,-16],[-689,10774,-431,34,-25,-34],[-725,10726,-426,37,-27,-40],[-737,10699,-425,31,-23,-37],[-774,10617,-430,10,-4,-9],[-789,10560,-427,-1,0,-6],[-810,10506,-410,-7,4,-1],[-846,10461,-382,0,0,0]]],
  "nerve.subcostal_r": [[[-250,11298,-425,0,-1,1],[-302,11273,-439,2,-5,4],[-325,11259,-452,2,-7,10],[-356,11223,-488,-9,-10,27],[-393,11189,-520,-15,-12,43],[-449,11132,-561,-14,-17,51],[-487,11087,-573,-10,-18,46],[-524,11040,-574,-5,-20,37],[-590,10942,-559,-9,-17,19],[-657,10846,-530,-8,-19,8],[-730,10718,-506,-7,-19,6],[-756,10666,-492,-8,-17,7],[-785,10617,-471,-9,-15,9],[-817,10575,-443,-9,-12,11],[-850,10540,-407,-9,-10,13],[-943,10452,-282,-7,-8,13],[-994,10393,-190,-6,-8,13],[-1037,10335,-94,-4,-8,12],[-1062,10289,-21,-3,-7,12],[-1092,10209,102,-2,-7,11],[-1106,10146,203,-1,-6,10],[-1108,10101,281,1,-6,10],[-1093,10039,383,2,-5,8],[-1069,9991,454,3,-5,7],[-1033,9940,520,4,-5,6],[-972,9869,594,4,-5,4],[-915,9816,639,5,-4,3],[-872,9781,662,5,-4,2],[-802,9731,689,4,-3,1],[-705,9665,714,3,-2,1],[-579,9586,733,2,-2,1],[-499,9545,738,2,-1,2],[-372,9499,736,1,0,0]],[[-222,9465,892,0,0,0],[-222,9465,902,0,0,-10]]],
};
const TRUNK_ANEW = ["muscle.coccygeus_r", "muscle.diaphragm", "muscle.external_intercostals_r", "muscle.innermost_intercostals_r", "muscle.internal_intercostals_r", "muscle.levatores_costarum_r", "muscle.piriformis_r", "muscle.quadratus_lumborum_r", "muscle.subcostales_r", "nerve.iliohypogastric_r", "nerve.subcostal_r"];
// </step 5>
// Quadratus lumborum lay 13 to 20 mm too near to the middle and reached down between the hip bone and the sacrum (what hung
// there is its lower end now): its middle, from below to the twelfth rib. Coccygeus lay behind the sacrospinous ligament: its
// middle, from the ischial spine to the sacrum
const TRUNK_MIDDLES = {
  'muscle.quadratus_lumborum_r': [ [ [ - 392, 9430, - 680, - 187, 570, 285 ], [ - 356, 9600, - 645, - 220, 430, 244 ], [ - 394, 9800, - 589, - 176, 270, 181 ],
    [ - 432, 10000, - 538, - 140, 130, 120 ], [ - 422, 10300, - 523, - 124, 20, 110 ], [ - 441, 10600, - 540, - 99, 0, 109 ],
    [ - 439, 10900, - 577, - 66, 0, 77 ], [ - 334, 11200, - 553, - 105, - 80, 25 ], [ - 230, 11440, - 502, - 179, - 220, - 53 ] ] ],
  'muscle.coccygeus_r': [ [ [ - 440, 8686, - 529, 0, 30, 56 ], [ - 350, 8659, - 611, 0, 30, 81 ], [ - 250, 8634, - 682, 0, 28, 77 ],
    [ - 200, 8617, - 707, 0, 26, 59 ], [ - 150, 8588, - 726, 0, 30, 26 ], [ - 100, 8548, - 737, 0, 30, 0 ] ] ],
};
const TRUNK = laid( TRUNK_LAID, TRUNK_ANEW, TRUNK_MIDDLES );

// The steps. Each says of a part (id: a right one or one of the middle) and a spot p of it as it was before:
//   spot( id, p, app )   how it went (Matrix4; HOME: not at all); back( id, p, app ): the same for a spot after the step
//   whole( id, app )     how the part went as a whole, or null: it did not, or it bent. (Left out: no part did)
//   anew( id )           it was drawn anew: a spot of it goes on to the nearest place of the part as it is now
//   tries( id )          ways a spot of it may have gone, to begin with when a tap on an older picture is looked up
//   view                 how a picture of several parts goes along (left out: as its first part)
//   alike                what was drawn anew looks from outside as it did: a page's picture of it can be drawn again
const STEPS = [ WRIST, ARM, MUSCLES, LEG, TRUNK ];
export const PLACES = STEPS.length;

const since = ( x ) => x.places || 0, after = ( step ) => STEPS.slice( step );
export const isOld = ( x ) => !! x && since( x ) < PLACES;
// The steps answer for the right side (x below 0). A left part of its own (…_l, in the head) is the mirror of the right
// one. And the arm or leg that is drawn can be the left one (the "Faint side" switch), which is the right one mirrored:
// a place that was stored then lies on the other side of its part (mirrored), and own is where the part itself has it
const left = ( id ) => id.endsWith( '_l' ), right = ( id ) => ( left( id ) ? id.slice( 0, - 1 ) + 'r' : id );
const mirrored = ( a, id ) => a[ 0 ] > 0.02 && id.endsWith( '_r' );
const own = ( a, id ) => vec( mirrored( a, id ) ? [ - a[ 0 ], a[ 1 ], a[ 2 ] ] : a );
// how a part went as a whole after this step, or null: it stands where it stood. several: a picture of several parts
function wentWhole( id, step, app, several = false ) {
  let M = null;
  for ( const s of after( step ) ) {
    let m = s.whole?.( right( id ), app );
    if ( m && several ) m = s.view || m;
    if ( m ) M = M ? m.clone().multiply( M ) : m;
  }
  return M && sided( M, left( id ) );
}
// how a spot of a part went after this step (p: where it was); back: p is where it is now
function went( id, p, step, app, back = false ) {
  const q = p.clone(), list = back ? after( step ).reverse() : after( step );
  let M = HOME;
  if ( left( id ) ) q.applyMatrix4( MIRROR );
  for ( const s of list ) {
    const m = back ? s.back( right( id ), q, app ) : s.spot( right( id ), q, app );
    if ( m === HOME ) continue;
    q.applyMatrix4( back ? m.clone().invert() : m );
    M = M === HOME ? m : back ? M.clone().multiply( m ) : m.clone().multiply( M );
  }
  return M === HOME ? M : sided( M, left( id ) );
}
// of the parts a stored spot can lie on (a group's picture shows several) the one whose surface it is on. The spot is
// as it was after this step
const near = new THREE.Vector3();
function partAt( at, ids, app, step ) {
  let best = ids[ 0 ], least = Infinity;
  if ( ids.length > 1 ) for ( const id of ids ) {
    const g = app.viewer.parts.get( id )?.mesh?.geometry, p = own( at.p, id ), box = STOOD[ id ];
    let d = Infinity;
    if ( g ) {
      p.applyMatrix4( went( id, p, step, app ) );
      if ( g.boundsTree ) d = g.boundsTree.closestPointToPoint( p )?.distance ?? Infinity;
      else for ( let i = 0, a = g.attributes.position; i < a.count; i ++ ) d = Math.min( d, near.fromBufferAttribute( a, i ).distanceTo( p ) );
    } else if ( box && ! step ) d = Math.hypot( ...p.toArray().map( ( x, i ) => ( x - box[ i ] ) / box[ i + 3 ] ) );   // (the arm is not loaded)
    if ( d < least ) { least = d; best = id; }
  }
  return best;
}
// a stored spot { p, n } where its part has it now; ids: the parts it can lie on. On a part that was drawn anew since:
// the nearest place of it
const known = new WeakMap();   // (asked for again at every frame of a picture being turned)
export function spotNow( at, ids, app ) {
  if ( ! isOld( at ) || ! ids[ 0 ] ) return at;
  if ( known.has( at ) ) return known.get( at );
  const step = since( at ), id = partAt( at, ids, app, step ), p = own( at.p, id ), anew = at.on !== false && after( step ).some( ( s ) => s.anew( right( id ) ) );
  const tree = anew && app.viewer.parts.get( id )?.mesh?.geometry.boundsTree;
  let M = went( id, p, step, app );
  const on = tree && tree.closestPointToPoint( p.applyMatrix4( M ) );
  if ( on && on.distance > 0.0005 && on.distance < 0.015 ) M = M.clone().premultiply( new THREE.Matrix4().makeTranslation( on.point.sub( p ) ) );
  const by = sided( M, mirrored( at.p, id ) ), now = M === HOME ? at : { ...at, p: point( by, at.p ), n: way( by, at.n ), places: PLACES };
  if ( tree || ! anew && app.viewer.parts.has( id ) ) known.set( at, now );   // (else the part is still being loaded)
  return now;
}
// a stored spot where an older picture shows it (meta: what is stored with the picture)
export function spotThen( at, meta, ids, app ) {
  if ( since( at ) === since( meta ) || ! ids[ 0 ] ) return at;
  const a = spotNow( at, ids, app ), id = partAt( a, ids, app, PLACES ), M = went( id, own( a.p, id ), since( meta ), app, true );
  if ( M === HOME ) return a;
  const by = sided( M.clone().invert(), mirrored( a.p, id ) );
  return { ...a, p: point( by, a.p ), n: way( by, a.n ), places: since( meta ) };
}
// a stored view from where it sees the same of its part now: one bone alone exactly as before, several parts or a
// whole view from the same side. view: a 3D picture's ({ cam: { p, t, up } }) or a page's ({ cam, target })
export function viewNow( view, app ) {
  if ( ! isOld( view ) ) return view;
  const page = Array.isArray( view.cam ), alone = ! page && view.kind === 'part';
  const ids = ( view.soloParts || [ alone ? view.part : view.selected || view.part ] ).filter( Boolean );
  const M = ids.length ? wentWhole( ids[ 0 ], since( view ), app, ! alone || ids.length > 1 ) : null;
  if ( ! M ) return { ...view, places: PLACES };
  const by = sided( M, mirrored( page ? view.target : view.cam.t, ids[ 0 ] ) );
  if ( page ) return { ...view, cam: point( by, view.cam ), target: point( by, view.target ), places: PLACES };
  return { ...view, cam: { ...view.cam, p: point( by, view.cam.p ), t: point( by, view.cam.t ), up: way( by, view.cam.up ) }, places: PLACES };
}
// what a ray through an older picture (meta: what is stored with it) met on this part. cast( M ): the hit on the part with
// the ray moved by M
export function castThen( id, meta, app, cast ) {
  const step = since( meta ), flip = app.viewer.parts.get( id ).mesh.matrixWorld.determinant() < 0;   // (drawn mirrored)
  if ( ! soft( id ) ) return cast( sided( wentWhole( id, step, app ) || HOME, flip ) );
  let tries = [ HOME ];
  for ( const s of after( step ) ) tries = [ HOME, ...( s.tries?.( right( id ) ) || [] ) ].flatMap( ( m ) => tries.map( ( M ) => ( m === HOME ? M : m.clone().multiply( M ) ) ) );
  for ( let M of tries.map( ( m ) => sided( m, left( id ) ) ) ) for ( let i = 0; i < 6; i ++ ) {
    const hit = cast( sided( M, flip ) );
    if ( ! hit ) break;
    const at = hit.point.clone();
    if ( flip ) at.x *= - 1;
    const to = went( id, at.applyMatrix4( M.clone().invert() ), step, app );
    if ( near.setFromMatrixPosition( to ).distanceTo( new THREE.Vector3().setFromMatrixPosition( M ) ) < 0.0001 ) return hit;
    M = to;
  }
  return null;
}
// a page's model (its manifest's data_version) is the one that is loaded, but for these places: the picture of the
// parts ids can be drawn again as it was (asThen). Not with a part that bends or was drawn anew (but for a step after
// which it looks as it did), and not where the page names a landmark that was painted anew
export function sameModel( bg, now, ids, app ) {
  if ( after( Math.max( since( bg.view || bg ), 1 ) ).some( ( s ) => ! s.alike && ids.some( ( id ) => s.anew( right( id ) ) ) ) ) return false;   // (a view of several regions goes by its bones' model; the first step has its list below)
  if ( bg.model === now ) return true;
  const list = MODELS[ app.manifest?.members?.[ 0 ]?.id || app.section.id ];
  return !! list && list[ 0 ] === now && list.includes( bg.model ) && ! ids.concat( bg.label?.pins?.map( ( x ) => x.id ) || [] ).some( ( id ) => OTHER.has( id ) );
}
// an older page's picture is drawn again (fn): meanwhile the parts stand where they stood, so that it is the
// picture the writing and the labels on the page were made for
let then = PLACES;   // (the step whose places the parts stand in)
export function atRest( id, m, app ) {
  const M = wentWhole( id, then, app );
  if ( M ) m.copy( M ).invert(); else m.identity();
}
export function asThen( view, app, fn ) {
  if ( ! isOld( view ) ) return fn();
  const v = app.viewer, put = [], set = ( p, m ) => {
    for ( const x of [ p.mesh, p.hullMesh ] ) if ( x ) { x.matrix.copy( m ); x.matrixWorldNeedsUpdate = true; }
    p.mesh.updateMatrixWorld( true );
  };
  then = since( view );
  try {
    for ( const [ id, p ] of v.parts ) {
      const M = p.mesh && wentWhole( id, then, app );
      if ( ! M ) continue;
      put.push( [ p, p.mesh.matrix.clone() ] );
      set( p, p.mesh.matrix.clone().multiply( M.clone().invert() ) );
    }
    v._marksFollow();
    return fn();
  } finally {
    then = PLACES;
    for ( const [ p, m ] of put ) set( p, m );
    v._marksFollow();
    v.requestRender();
  }
}
