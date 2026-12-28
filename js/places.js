// Where parts of the model went. A note holds places of the model in its own metres: the camera of a 3D picture, the
// spots of the notes pinned on it, the view of a page whose picture is drawn again on another device. A release that
// sets parts in other places, or draws them anew, adds a step to STEPS below. What was stored before it is brought
// along whenever it is shown: a pinned note, the writing on a picture that is turned and a page's picture drawn again
// stay on their part. What is stored says after which step it was (places: 1, 2, ...; without it: before the first).
//   1  2026-12-23  the wrist and the hand set right on the forearm (tools/wrist)
//   2  2026-12-28  nerves of the arm brought out of its ligaments, joint capsules raised off the bone (tools/places)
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
// did not move, nor did what lies beyond them or further than NEAR_LINE from it (another branch)
const NEAR_LINE = 0.005;
function laid( rows, more ) {
  const tables = new Map( Object.entries( rows ).map( ( [ id, lines ] ) => [ id, lines.map( ( l ) => l.map( ( r ) => [ 0, 3 ].map( ( k ) => new THREE.Vector3( r[ k ], r[ k + 1 ], r[ k + 2 ] ).multiplyScalar( 1e-4 ) ) ) ) ] ) );
  const anew = new Set( [ ...tables.keys(), ...more ] ), q = new THREE.Vector3(), gone = new THREE.Vector3();
  // (after: p is a spot as it was after the step)
  const at = ( id, p, after ) => {
    let least = NEAR_LINE;
    for ( const line of tables.get( id ) || [] ) for ( let i = 1; i < line.length; i ++ ) {
      const [ a, u ] = line[ i - 1 ], [ b, w ] = line[ i ], from = after ? a.clone().add( u ) : a, along = ( after ? b.clone().add( w ) : b.clone() ).sub( from );
      const t = THREE.MathUtils.clamp( q.subVectors( p, from ).dot( along ) / ( along.lengthSq() || 1 ), 0, 1 ), d = q.addScaledVector( along, - t ).length();
      if ( d < least ) { least = d; gone.lerpVectors( u, w, t ); }
    }
    return least < NEAR_LINE ? new THREE.Matrix4().makeTranslation( gone ) : HOME;
  };
  return {
    spot: ( id, p ) => at( id, p, false ), back: ( id, p ) => at( id, p, true ), anew: ( id ) => anew.has( id ),
    tries: ( id ) => ( tables.get( id ) || [] ).flat().map( ( [ , u ] ) => new THREE.Matrix4().makeTranslation( u ) ),
  };
}

// ---- step 2, the arm's nerves and joint capsules
// <step 2> written by tools/places/step.py
const ARM_LAID = {};
const ARM_ANEW = [];
// </step 2>
const ARM = laid( ARM_LAID, ARM_ANEW );

// The steps. Each says of a part (id: a right one or one of the middle) and a spot p of it as it was before:
//   spot( id, p, app )   how it went (Matrix4; HOME: not at all); back( id, p, app ): the same for a spot after the step
//   whole( id, app )     how the part went as a whole, or null: it did not, or it bent. (Left out: no part did)
//   anew( id )           it was drawn anew: a spot of it goes on to the nearest place of the part as it is now
//   tries( id )          ways a spot of it may have gone, to begin with when a tap on an older picture is looked up
//   view                 how a picture of several parts goes along (left out: as its first part)
const STEPS = [ WRIST, ARM ];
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
// parts ids can be drawn again as it was (asThen). Not with a part that bends or was drawn anew, and not where the
// page names a landmark that was painted anew
export function sameModel( bg, now, ids, app ) {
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
