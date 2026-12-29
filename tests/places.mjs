// Do notes made before 2026-12-23 find their bone? The wrist and the hand were set right on the forearm then
// (tools/wrist), and js/places.js brings along what was stored before: pinned notes, writing on 3D pictures, cameras.
// Here are corners of bones and tendons as they stood in 11.2.0: each must lie on the same corner of the same part now,
// on either arm, and a view of a bone must show the bone as it did. If a bone of the arm is ever moved or built anew,
// this says FAIL: old notes need to be told where it went. The same for what a later release drew anew (ANEW).
// No browser, a second or two:
//   node tests/places.mjs        (last line PLACES: PASS|FAIL)
import fs from 'node:fs'; import { register } from 'node:module';

const root = new URL( '../', import.meta.url ), three = new URL( 'vendor/three/build/three.module.js', root ).href;
register( 'data:text/javascript,' + encodeURIComponent( `export const resolve = ( name, from, next ) => next( name === 'three' ? '${ three }' : name, from );` ) );
const { spotNow, spotThen, viewNow, sameModel, PLACES } = await import( new URL( 'js/places.js', root ).href ), THREE = await import( three );

const BONES = {
  scaphoid_r: [ [ - 0.257529, 0.856655, 0.014045 ], [ - 0.281956, 0.855695, 0.023949 ], [ - 0.272883, 0.857565, 0.011682 ], [ - 0.272961, 0.847128, 0.020175 ] ],
  lunate_r: [ [ - 0.260797, 0.852006, 0.024215 ], [ - 0.244686, 0.85713, 0.015402 ], [ - 0.256204, 0.848843, 0.010183 ], [ - 0.255746, 0.859517, 0.01697 ] ],
  triquetrum_r: [ [ - 0.241354, 0.842081, 0.028946 ], [ - 0.248948, 0.847799, 0.013847 ], [ - 0.247622, 0.852109, 0.024269 ], [ - 0.241121, 0.842915, 0.018718 ] ],
  pisiform_r: [ [ - 0.242637, 0.849818, 0.027211 ], [ - 0.244655, 0.841012, 0.035709 ], [ - 0.245379, 0.849633, 0.035417 ], [ - 0.240058, 0.842831, 0.029461 ] ],
  trapezium_r: [ [ - 0.285597, 0.838593, 0.017659 ], [ - 0.276396, 0.854717, 0.032307 ], [ - 0.291059, 0.848674, 0.029526 ] ],
  trapezoid_r: [ [ - 0.276364, 0.833421, 0.012765 ], [ - 0.274416, 0.845273, 0.025851 ], [ - 0.281884, 0.842642, 0.016873 ] ],
  capitate_r: [ [ - 0.261372, 0.832265, 0.011462 ], [ - 0.266952, 0.854786, 0.022142 ], [ - 0.268735, 0.837273, 0.026945 ] ],
  hamate_r: [ [ - 0.25436, 0.841111, 0.033393 ], [ - 0.257203, 0.844553, 0.010072 ], [ - 0.245301, 0.833228, 0.018627 ] ],
  metacarpal_3_r: [ [ - 0.272076, 0.768793, 0.038459 ], [ - 0.27139, 0.835179, 0.012608 ], [ - 0.27808, 0.783352, 0.026658 ] ],
  distal_phalanx_hand_1_r: [ [ - 0.334001, 0.767708, 0.071895 ], [ - 0.32335, 0.790418, 0.064727 ] ],
  radius_r: [ [ - 0.258855, 0.877791, 0.00662 ], [ - 0.287919, 0.858742, 0.018618 ], [ - 0.266712, 0.866834, 0.026352 ] ],
};
const SOFT = { // (clear of the straps, which push the tendons under them by a millimetre when they are laid anew)
  'muscle.flexor_digitorum_superficialis_r': [ [ - 0.253432, 0.884321, 0.024734 ], [ - 0.239865, 0.793195, 0.043418 ] ],
  'muscle.flexor_carpi_radialis_r': [ [ - 0.255453, 0.891174, 0.028515 ] ],
  'muscle.flexor_carpi_ulnaris_r': [ [ - 0.238981, 0.874693, 0.014942 ] ],
  'muscle.extensor_digitorum_r': [ [ - 0.283163, 0.813959, 0.013731 ] ],
  'muscle.opponens_pollicis_r': [ [ - 0.285846, 0.830113, 0.040164 ] ],
  'muscle.brachioradialis_r': [ [ - 0.287047, 0.875925, 0.011417 ] ],
};
// parts that were drawn anew since: places of their surface as it was before the release that did it, where it moved most.
// [ how many steps js/places.js had then, the model's file, { part: places }, does it look from outside as it did ]. A note
// there must lie on the part, close by
const ANEW = [
  // 2026-12-28: the arm's nerves brought out of its ligaments
  [ 1, 'models/upper_limb_nerves/nerves_full.glb', {
    'nerve.median_r': [ [ - 0.293389, 0.771108, 0.045195 ], [ - 0.311755, 0.727991, 0.066053 ], [ - 0.331608, 0.784027, 0.072754 ], [ - 0.316507, 0.809637, 0.056097 ] ],
    'nerve.radial_r': [ [ - 0.238407, 1.103483, - 0.02413 ], [ - 0.242757, 1.071734, - 0.014261 ], [ - 0.236602, 1.122899, - 0.032138 ], [ - 0.249551, 1.085405, - 0.026522 ] ],
    'nerve.ulnar_r': [ [ - 0.200027, 1.098232, - 0.040634 ], [ - 0.251577, 0.775993, 0.047375 ], [ - 0.197712, 1.070595, - 0.037182 ], [ - 0.188099, 1.12163, - 0.044251 ] ],
  } ],
  // its joint capsules raised off the bone
  [ 1, 'models/upper_limb_ligaments/ligaments_full.glb', {
    'lig.shoulder_capsule_r': [ [ - 0.163133, 1.368834, - 0.04535 ], [ - 0.148642, 1.365661, - 0.023325 ] ],
  } ],
  // and the biceps' tendon sheet laid over the vessels
  [ 1, 'models/upper_limb_muscles/muscles_full.glb', {
    'muscle.bicipital_aponeurosis_r': [ [ - 0.213889, 1.111788, - 0.014333 ], [ - 0.207597, 1.139692, - 0.012297 ] ],
  } ],
  // the same release, ligaments of the other regions: capsules that cover their joints, the foot's and the pelvis' bands, rib
  // membranes (a left one and one of the middle among them: they are parts of their own there, not mirror images)
  [ 1, 'models/lower_limb_ligaments/ligaments_full.glb', {
    'lig.knee_capsule_r': [ [ - 0.094242, 0.440779, - 0.051436 ], [ - 0.106708, 0.45575, - 0.058141 ] ],
    'lig.deltoid_r': [ [ - 0.059684, 0.071022, - 0.02208 ], [ - 0.05596, 0.085548, - 0.024261 ] ],
    'lig.interosseous_cuneometatarsal_r': [ [ - 0.095561, 0.050723, 0.016105 ], [ - 0.07114, 0.046708, 0.025557 ] ],
    'lig.plantar_metatarsal_r': [ [ - 0.082063, 0.040242, 0.027782 ], [ - 0.083418, 0.043058, 0.02057 ] ],
  } ],
  [ 1, 'models/vertebral_column_ligaments/ligaments_full.glb', {
    'lig.anterior_longitudinal': [ [ - 0.007756, 1.53556, - 0.003055 ], [ 0.006775, 1.527401, - 0.005187 ] ],
    'lig.ligamenta_flava': [ [ 0.01126, 1.526379, - 0.031066 ], [ - 0.01173, 1.52578, - 0.031515 ] ],
  } ],
  [ 1, 'models/thorax_ligaments/ligaments_full.glb', {
    'lig.internal_intercostal_membrane_r': [ [ - 0.031357, 1.184771, - 0.055599 ], [ - 0.0379, 1.42402, - 0.040154 ] ],
    'lig.lumbocostal_l': [ [ 0.029855, 1.1343, - 0.04033 ], [ 0.036671, 1.111032, - 0.038901 ] ],
  } ],
  [ 1, 'models/pelvis_ligaments/ligaments_full.glb', {
    'lig.sacrospinous_r': [ [ - 0.008238, 0.867268, - 0.069589 ], [ - 0.042897, 0.908861, - 0.068802 ] ],
    'lig.sacrotuberous_r': [ [ - 0.009431, 0.867261, - 0.071082 ], [ - 0.059059, 0.822093, - 0.056471 ] ],
    'lig.sacrotuberous_l': [ [ 0.033423, 0.885548, - 0.068268 ], [ 0.034256, 0.886345, - 0.067475 ] ],
  } ],
  [ 1, 'models/larynx_ligaments/ligaments_full.glb', {
    'lig.cricothyroid_capsule_r': [ [ - 0.012481, 1.468238, 0.011794 ], [ - 0.009587, 1.467734, 0.006972 ] ],
    'lig.cricoarytenoid_capsule_l': [ [ 0.006587, 1.472417, 0.007927 ], [ 0.002002, 1.474998, 0.004719 ] ],
  } ],
  // the faces of muscles that stood in one another
  [ 2, 'models/lower_limb_muscles/muscles_full.glb', {
    'muscle.soleus_r': [ [ - 0.124355, 0.31295, - 0.053131 ], [ - 0.121029, 0.345757, - 0.049223 ] ],
    'muscle.fibularis_longus_r': [ [ - 0.120314, 0.317364, - 0.060492 ], [ - 0.118291, 0.333488, - 0.057465 ] ],
    'muscle.vastus_lateralis_r': [ [ - 0.117479, 0.766469, - 0.022581 ], [ - 0.110396, 0.732218, - 0.026356 ] ],
  }, true ],
  [ 2, 'models/upper_limb_muscles/muscles_full.glb', {
    'muscle.deltoid_r': [ [ - 0.095711, 1.374383, - 0.089184 ], [ - 0.201228, 1.299504, - 0.061696 ] ],
    'muscle.triceps_brachii_r': [ [ - 0.206874, 1.305381, - 0.06419 ], [ - 0.214026, 1.296894, - 0.049255 ] ],
    'muscle.infraspinatus_r': [ [ - 0.120302, 1.377797, - 0.091689 ], [ - 0.128698, 1.365615, - 0.095631 ] ],
  }, true ],
  // the leg's nerves and vessels, brought out of its ligaments and joint capsules
  [ 3, 'models/lower_limb_nerves/nerves_full.glb', {
    'nerve.saphenous_r': [ [ - 0.032524, 0.462523, - 0.027502 ], [ - 0.031920, 0.470239, - 0.025823 ] ],
    'nerve.deep_fibular_r': [ [ - 0.083468, 0.064339, 0.022626 ], [ - 0.082845, 0.058955, 0.029758 ] ],
    'nerve.lateral_plantar_r': [ [ - 0.126316, 0.014983, 0.063616 ], [ - 0.133667, 0.014787, 0.073170 ] ],
    'nerve.medial_plantar_r': [ [ - 0.082249, 0.014491, 0.078016 ], [ - 0.103714, 0.015004, 0.082426 ] ],
  } ],
  [ 3, 'models/lower_limb_vessels/vessels_full.glb', {
    'artery.popliteal_r': [ [ - 0.079288, 0.435007, - 0.054439 ], [ - 0.079772, 0.447190, - 0.054091 ] ],
    'vein.lateral_circumflex_femoral_r': [ [ - 0.102612, 0.843475, 0.007242 ], [ - 0.099563, 0.838593, 0.005691 ] ],
  } ],
  // and those laid on another course, up to 25 mm away: the great saphenous vein straight past the cord, the deep arch of
  // the sole and what leaves it where they were measured
  [ 3, 'models/lower_limb_vessels/vessels_full.glb', {
    'vein.great_saphenous_r': [ [ - 0.024121, 0.733982, 0.047868 ], [ - 0.030403, 0.744682, 0.049417 ] ],
    'artery.deep_plantar_arch_r': [ [ - 0.094098, 0.038010, 0.010724 ], [ - 0.094034, 0.034749, 0.010805 ] ],
    'vein.plantar_venous_arch_r': [ [ - 0.094527, 0.035486, 0.006071 ], [ - 0.092395, 0.040580, 0.009908 ] ],
    'artery.plantar_metatarsal_r': [ [ - 0.090412, 0.040264, 0.015423 ], [ - 0.089549, 0.043616, 0.022967 ] ],
  }, false, 30 ],
  // the back of the hip's capsule raised over the head of the femur, the small vessels on it laid on top again; the
  // retinacula beside the kneecap raised over the knee's capsule, and that raised above the kneecap
  [ 5, 'models/lower_limb_ligaments/ligaments_full.glb', {
    'lig.hip_capsule_r': [ [ - 0.096406, 0.864633, - 0.025244 ], [ - 0.103253, 0.873396, - 0.011532 ] ],
    'lig.ischiofemoral_r': [ [ - 0.100092, 0.861065, - 0.023403 ], [ - 0.092350, 0.861399, - 0.028668 ] ],
    'lig.knee_capsule_r': [ [ - 0.083557, 0.473009, 0.007769 ], [ - 0.103093, 0.458429, 0.005537 ] ],
    'lig.lateral_patellar_retinaculum_r': [ [ - 0.102408, 0.462663, 0.006002 ], [ - 0.106212, 0.434126, - 0.017740 ] ],
    'lig.medial_patellar_retinaculum_r': [ [ - 0.052166, 0.434559, - 0.008548 ] ],
  } ],
  [ 5, 'models/lower_limb_vessels/vessels_full.glb', {
    'artery.medial_circumflex_femoral_r': [ [ - 0.100997, 0.857194, - 0.024359 ], [ - 0.106193, 0.864383, - 0.014317 ] ],
    'vein.medial_circumflex_femoral_r': [ [ - 0.101236, 0.860323, - 0.023719 ], [ - 0.106601, 0.865731, - 0.012148 ] ],
  } ],
  // muscles of the trunk set right between their neighbours, and the nerves on quadratus lumborum
  [ 4, 'models/thorax_muscles/muscles_full.glb', {
    'muscle.diaphragm': [ [ - 0.011932, 1.161857, - 0.001930 ], [ - 0.003211, 1.154689, 0.008601 ] ],
    'muscle.levatores_costarum_r': [ [ - 0.041318, 1.167152, - 0.066345 ], [ - 0.043680, 1.165471, - 0.067996 ] ],
  } ],
  [ 4, 'models/pelvic_muscles/muscles_full.glb', { 'muscle.coccygeus_r': [ [ - 0.045261, 0.871196, - 0.051052 ], [ - 0.011346, 0.849326, - 0.071477 ] ] } ],
  [ 4, 'models/lower_limb_muscles/muscles_full.glb', { 'muscle.piriformis_r': [ [ - 0.043366, 0.882703, - 0.060140 ], [ - 0.035772, 0.884552, - 0.063254 ], [ - 0.043698, 0.895409, - 0.062745 ], [ - 0.052651, 0.875452, - 0.050391 ] ] } ],
  [ 4, 'models/thorax_nerves/nerves_full.glb', {
    'nerve.subcostal_r': [ [ - 0.044767, 1.114018, - 0.055923 ], [ - 0.039441, 1.118758, - 0.051535 ] ],
    'nerve.subcostal_l': [ [ 0.049699, 1.107879, - 0.056953 ] ],
  } ],
  [ 4, 'models/lower_limb_nerves/nerves_full.glb', { 'nerve.iliohypogastric_r': [ [ - 0.072358, 1.073646, - 0.042889 ], [ - 0.068127, 1.077947, - 0.042774 ] ] } ],
  // nerves and vessels laid anew beside pronator teres and round piriformis, where they leave the pelvis
  [ 4, 'models/upper_limb_nerves/nerves_full.glb', {
    'nerve.radial_r': [ [ - 0.248691, 1.045793, - 0.010838 ], [ - 0.256595, 1.032062, - 0.008002 ], [ - 0.245642, 1.057423, - 0.011688 ] ],
  }, false, 30 ],
  [ 4, 'models/upper_limb_vessels/vessels_full.glb', {
    'artery.radial_r': [ [ - 0.241862, 1.053037, - 0.010209 ] ],
    'vein.radial_r': [ [ - 0.229287, 1.063551, - 0.016197 ], [ - 0.236837, 1.056676, - 0.009553 ] ],
    'vein.brachial_r': [ [ - 0.230496, 1.064475, - 0.013088 ] ],
  }, false, 30 ],
  [ 4, 'models/lower_limb_nerves/nerves_full.glb', {
    'nerve.pudendal_r': [ [ - 0.040862, 0.873318, - 0.057748 ] ],
    'nerve.inferior_gluteal_r': [ [ - 0.040909, 0.879097, - 0.052173 ] ],
    'nerve.posterior_femoral_cutaneous_r': [ [ - 0.044192, 0.877266, - 0.053407 ], [ - 0.0434, 0.885724, - 0.044405 ] ],
    'nerve.superior_gluteal_r': [ [ - 0.042064, 0.929105, - 0.026251 ], [ - 0.049439, 0.916493, - 0.027967 ], [ - 0.037981, 0.939908, - 0.022892 ] ],
    'nerve.to_obturator_internus_r': [ [ - 0.047816, 0.863277, - 0.055468 ] ],
  }, false, 30 ],
  [ 4, 'models/lower_limb_vessels/vessels_full.glb', {
    'vein.inferior_gluteal_r': [ [ - 0.039304, 0.875459, - 0.050558 ] ],
    'artery.inferior_gluteal_r': [ [ - 0.043486, 0.888133, - 0.039348 ] ],
    'vein.plantar_digital_r': [ [ - 0.125065, 0.010663, 0.062988 ], [ - 0.127075, 0.008344, 0.074868 ] ],
  }, false, 30 ],
];

// muscles that were drawn in another place: spots of the old one, each with the spot of the new one that it stands for. Quadratus
// lumborum: its lower end, which had hung 60 mm below the iliac crest, its outer and its inner border, front and back beside L3,
// its upper end; coccygeus, right and left: the face to the pelvis and the one to the ligament behind it
const STANDS_FOR = [
  [ 4, 'models/thorax_muscles/muscles_full.glb', { 'muscle.quadratus_lumborum_r': [
    [ [ - 0.039291, 0.940433, - 0.067963 ], [ - 0.0580, 0.9974, - 0.0395 ] ],
    [ [ - 0.065057, 1.059317, - 0.054985 ], [ - 0.0665, 1.0589, - 0.0468 ] ],
    [ [ - 0.027952, 1.062188, - 0.043554 ], [ - 0.0416, 1.0609, - 0.0353 ] ],
    [ [ - 0.042740, 1.058069, - 0.044271 ], [ - 0.0522, 1.0579, - 0.0347 ] ],
    [ [ - 0.043364, 1.060866, - 0.065643 ], [ - 0.0548, 1.0613, - 0.0510 ] ],
    [ [ - 0.021498, 1.145742, - 0.050079 ], [ - 0.0394, 1.1237, - 0.0554 ] ],
  ] } ],
  [ 4, 'models/pelvic_muscles/muscles_full.glb', {
    'muscle.coccygeus_r': [ [ [ - 0.029114, 0.856764, - 0.063026 ], [ - 0.0294, 0.8603, - 0.0563 ] ], [ [ - 0.027104, 0.868371, - 0.069365 ], [ - 0.0271, 0.8712, - 0.0616 ] ] ],
    'muscle.coccygeus_l': [ [ [ 0.029114, 0.856764, - 0.063026 ], [ 0.0294, 0.8603, - 0.0563 ] ], [ [ 0.027104, 0.868371, - 0.069365 ], [ 0.0271, 0.8712, - 0.0616 ] ] ],
  } ],
];

// pieces of a part that are gone since (its own card ruled them out: the costotransverse ligament of rib 11, the ligament
// inside the joint of rib 10; a band of the foot, of the spine): a note on one stays where it was put, on the bone there.
// It is not drawn off to another rib
const GONE = [
  [ 1, 'models/thorax_ligaments/ligaments_full.glb', { 'lig.costotransverse_r': [ [ - 0.01839, 1.177638, - 0.05329 ] ], 'lig.intra_articular_costal_l': [ [ 0.01956, 1.222832, - 0.043548 ] ] } ],
  [ 1, 'models/lower_limb_ligaments/ligaments_full.glb', { 'lig.dorsal_metatarsal_r': [ [ - 0.078052, 0.055188, 0.037295 ] ] } ],
  [ 1, 'models/vertebral_column_ligaments/ligaments_full.glb', { 'lig.interspinous': [ [ 0.00037, 1.537878, - 0.046376 ] ] } ],
];

// the places of every part of a model's file, [ x, y, z, ... ]; faces: its triangles
const faces = new Map();
function read( file, named = false ) {   // (named: the parts are called by their own names; else as the right side's)
  const b = fs.readFileSync( new URL( file, root ) ), n = b.readUInt32LE( 12 ), j = JSON.parse( b.toString( 'utf8', 20, 20 + n ) ), out = new Map();
  for ( const node of j.nodes ) {
    if ( node.mesh === undefined ) continue;
    const a = j.accessors[ j.meshes[ node.mesh ].primitives[ 0 ].attributes.POSITION ], v = j.bufferViews[ a.bufferView ], at = 28 + n + ( v.byteOffset || 0 ) + ( a.byteOffset || 0 ), step = v.byteStride || 12;
    const id = named ? node.name : node.name.replace( /_r$/, '' ) + '_r', f = j.accessors[ j.meshes[ node.mesh ].primitives[ 0 ].indices ], w = f.componentType === 5125 ? 4 : 2, from = 28 + n + ( j.bufferViews[ f.bufferView ].byteOffset || 0 ) + ( f.byteOffset || 0 );
    out.set( id, Float32Array.from( { length: a.count * 3 }, ( _, i ) => b.readFloatLE( at + Math.floor( i / 3 ) * step + i % 3 * 4 ) ) );
    faces.set( id, Uint32Array.from( { length: f.count }, ( _, i ) => ( w === 4 ? b.readUInt32LE( from + i * 4 ) : b.readUInt16LE( from + i * 2 ) ) ) );
  }
  return out;
}
const now = new Map( [ ...read( 'models/upper_limb/upper_limb_full.glb' ), ...read( 'models/upper_limb_muscles/muscles_full.glb' ) ] ), parts = new Map();
const middle = ( p ) => [ 0, 1, 2 ].map( ( k ) => { let lo = Infinity, hi = - Infinity; for ( let i = k; i < p.length; i += 3 ) { lo = Math.min( lo, p[ i ] ); hi = Math.max( hi, p[ i ] ); } return ( lo + hi ) / 2; } );
const attribute = ( p ) => ( { count: p.length / 3, getX: ( i ) => p[ i * 3 ], getY: ( i ) => p[ i * 3 + 1 ], getZ: ( i ) => p[ i * 3 + 2 ] } );
for ( const id of [ ...Object.keys( BONES ), ...Object.keys( SOFT ) ] ) parts.set( id, { def: { center: middle( now.get( id ) ) }, mesh: { geometry: { attributes: { position: attribute( now.get( id ) ) } } } } );
const app = { viewer: { parts, studySide: 'right' }, section: { id: 'upper_limb' } };
// the nearest place of a part's surface, as the app asks for it
const surface = ( id ) => ( { closestPointToPoint( at ) {
  const p = now.get( id ), f = faces.get( id ), t = new THREE.Triangle(), q = new THREE.Vector3(), point = new THREE.Vector3();
  let distance = Infinity;
  for ( let i = 0; i < f.length; i += 3 ) {
    t.a.fromArray( p, f[ i ] * 3 ); t.b.fromArray( p, f[ i + 1 ] * 3 ); t.c.fromArray( p, f[ i + 2 ] * 3 );
    const d = t.closestPointToPoint( at, q ).distanceTo( at );
    if ( d < distance ) { distance = d; point.copy( q ); }
  }
  return { distance, point };
} } );

const far = ( a, b ) => Math.hypot( a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] ) * 1000, other = ( a ) => [ - a[ 0 ], a[ 1 ], a[ 2 ] ];
const off = ( id, p ) => { const q = now.get( id ); let d = Infinity; for ( let i = 0; i < q.length; i += 3 ) d = Math.min( d, far( p, [ q[ i ], q[ i + 1 ], q[ i + 2 ] ] ) ); return d; };
const bad = []; let done = 0;
const ok = ( what, mm, most ) => { done ++; if ( ! ( mm <= most ) ) bad.push( `${ what }: ${ mm.toFixed( 2 ) } mm off (at most ${ most })` ); };
const wrist = Object.keys( BONES );
for ( const [ set, most ] of [ [ BONES, 0.02 ], [ SOFT, 0.8 ] ] ) for ( const [ id, corners ] of Object.entries( set ) ) corners.forEach( ( p, i ) => {
  const n = [ 0, 0, 1 ], spot = spotNow( { p, n }, [ id ], app ), name = `${ id } ${ i + 1 }`;
  ok( name, off( id, spot.p ), most );
  ok( name + ', the other arm', far( other( spotNow( { p: other( p ), n }, [ id ], app ).p ), spot.p ), 0.02 );
  ok( name + ', back where an older picture shows it', far( spotThen( { ...spot, places: PLACES }, {}, [ id ], app ).p, p ), set === BONES ? 0.02 : 0.3 );
  ok( name + ', stored since then', far( spotNow( { p, n, places: PLACES }, [ id ], app ).p, p ), 0 );
  if ( set !== BONES ) return;
  ok( name + ', in a picture of all these bones', far( spotNow( { p, n }, wrist, app ).p, spot.p ), 0.02 );
  // a picture of the bone: the corner as far to the right, as high and as deep in it as before
  const seen = ( cam, q ) => { const z = cam.t.map( ( x, k ) => cam.p[ k ] - x ), l = Math.hypot( ...z ), b = z.map( ( x ) => x / l ), d = q.map( ( x, k ) => x - cam.p[ k ] ), dot = ( a, c ) => a[ 0 ] * c[ 0 ] + a[ 1 ] * c[ 1 ] + a[ 2 ] * c[ 2 ]; return [ dot( d, cam.up ), dot( d, b ), Math.sqrt( Math.max( 0, dot( d, d ) - dot( d, cam.up ) ** 2 - dot( d, b ) ** 2 ) ) ]; };
  const cam = { p: [ p[ 0 ] + 0.03, p[ 1 ] + 0.004, p[ 2 ] + 0.09 ], t: [ p[ 0 ] + 0.004, p[ 1 ] + 0.004, p[ 2 ] ], up: [ 0, 1, 0 ] }, view = viewNow( { kind: 'part', part: id, cam }, app );
  ok( name + ', seen in its picture', far( seen( view.cam, spot.p ), seen( cam, p ) ), 0.03 );
} );
const load = ( file, set ) => { for ( const [ id, p ] of read( file, true ) ) if ( set[ id ] ) { now.set( id, p ); parts.set( id, { def: { center: middle( p ) }, mesh: { geometry: { attributes: { position: attribute( p ) }, boundsTree: surface( id ) } } } ); } };
for ( const [ places, file, set, , reach = 9 ] of ANEW ) {   // (reach: how far its place may have gone, mm)
  load( file, set );
  const limb = /models\/(upper|lower)_limb/.test( file );   // (an arm or a leg can be drawn as the left one: the right one mirrored)
  for ( const [ id, spots ] of Object.entries( set ) ) spots.forEach( ( p, i ) => {
    const n = [ 0, 0, 1 ], spot = spotNow( { p, n, places }, [ id ], app ), name = `${ id } ${ i + 1 }, drawn anew`;
    if ( ! now.has( id ) ) return ok( name + ': no such part in ' + file, Infinity, 0 );
    ok( name, surface( id ).closestPointToPoint( new THREE.Vector3( ...spot.p ) ).distance * 1000, 0.5 );
    ok( name + ', close by', far( spot.p, p ), reach );
    if ( limb ) ok( name + ', the other arm', far( other( spotNow( { p: other( p ), n, places }, [ id ], app ).p ), spot.p ), 0.02 );
    ok( name + ', back where an older picture shows it', far( spotThen( { ...spot, places: PLACES }, { places }, [ id ], app ).p, p ), /^(nerve|artery|vein)\./.test( id ) ? 1 : 9 );   // (only a line knows its way back)
    ok( name + ', stored since then', far( spotNow( { p, n, places: PLACES }, [ id ], app ).p, p ), 0 );
  } );
}
for ( const [ places, file, set ] of STANDS_FOR ) {
  load( file, set );
  for ( const [ id, spots ] of Object.entries( set ) ) spots.forEach( ( [ p, there ], i ) => {
    if ( ! now.has( id ) ) return ok( `${ id } ${ i + 1 }: no such part in ${ file }`, Infinity, 0 );
    ok( `${ id } ${ i + 1 }, drawn in another place: where it belongs`, far( spotNow( { p, n: [ 0, 0, 1 ], places }, [ id ], app ).p, there ), 1.5 );
  } );
}
for ( const [ places, file, set ] of GONE ) {
  load( file, set );
  for ( const [ id, spots ] of Object.entries( set ) ) spots.forEach( ( p, i ) => {
    if ( ! now.has( id ) ) return ok( `${ id } ${ i + 1 }: no such part in ${ file }`, Infinity, 0 );
    ok( `${ id } ${ i + 1 }, on a piece that is gone: it is gone indeed`, - surface( id ).closestPointToPoint( new THREE.Vector3( ...p ) ).distance * 1000, - 15 );
    ok( `${ id } ${ i + 1 }, on a piece that is gone: stays`, far( spotNow( { p, n: [ 0, 0, 1 ], places }, [ id ], app ).p, p ), 0 );
  } );
}
// a stored page's picture is drawn again only when it would come out as it was: not with a part that was drawn anew since
// and looks another way
for ( const [ what, places, ids, same ] of [
  [ 'a page of the leg from before', undefined, [ 'femur_r', 'muscle.sartorius_r' ], true ],
  ...ANEW.flatMap( ( [ step, , set, alike = false ] ) => Object.keys( set ).flatMap( ( id ) => [ [ `a page with ${ id } from before it was drawn anew`, step, [ 'humerus_r', id ], alike ], [ `a page with ${ id } made since`, PLACES, [ 'humerus_r', id ], true ] ] ) ),
] ) {
  done ++;
  if ( sameModel( { model: 'x', view: { places } }, 'x', ids, app ) !== same ) bad.push( `${ what }: ${ same ? 'not ' : '' }drawn again` );
}
for ( const x of bad ) console.log( 'OFF', x );
console.log( `${ done } looked at, ${ bad.length } wrong` );
console.log( bad.length ? 'PLACES: FAIL' : 'PLACES: PASS' );
process.exit( bad.length ? 1 : 0 );
