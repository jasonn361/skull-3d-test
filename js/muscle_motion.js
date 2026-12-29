// Muscle motion (soft tissue, 2026-12-17): a muscle's action played on the model. The bones past the
// joint turn about the joint's axis; the muscles that cross the joint bend with them (each point turns by
// a weight that runs from 0 before the joint to 1 past it); the muscles that do the action (the acting one
// and the others with the same action) shorten and thicken, and the muscles with the opposite action are
// stretched thinner. Options: highlight them (the shortening ones a deeper red, the stretched ones paler)
// and show only them (with the bones). The drawn lines on the parts (js/inner-lines.js) move the same way.
// Data: content/<pack>/motions.json (tools/muscles/build_motions.py):
//   joints:   { id: { pivot: [x,y,z], axis, along (towards the moving side), band, order (0: furthest out) } }
//   motions:  { id: { joint, axis, from, to (degrees about the axis: the muscle at rest length, fully
//               shortened), moving: [bones that turn whole; else the joint's own list], opposite: motion id,
//               pivot (its own, else the joint's), slide: [x,y,z] (no turn: from/to are shares of this way),
//               name: { vi, en } } }
//   muscles:  { muscle part id: [ motion ids ] }
//   joins:    { id: { at: [x,y,z] (or a line of them: an eyelid's edge, a raphe), parts: { part id: {} }, move } }
//               where parts hold on to one another with no bone between them (see _chain and _pull below)
//   sheets:   { part id: { ends: [ { at: [[x,y,z], ...], on: bone id, over: [muscle part ids], reach } ] } }
//               a retinaculum or an aponeurosis: each end stays on what it is fixed to (see _sheets below)
//             { part id: { clear: bone id } }: a thin tendon that goes with the bones as a muscle does, kept off that one (see _above)
//   lifts:    { motion id: [ { part, at, reach, by, from, to } ] }: where a sheet gives way to the muscle under it (see _giveWay)
//   stand_ins: { bone id: [x, y, z, ... (mm)] }: points of bones that are not in every view of these muscles (see _standIns)
//   onto:     { muscle part id: [sheets] }: a muscle that ends on a sheet, not on a bone, rides on that one's bones; on a
//             tendon that is kept off a bone (clear) it also goes with the tendon where it lies on it (see _rideOn)
//   walls:    { bone id: [x, y, z, height, ... (mm)] }: how high the capsule and the bands of a joint stand over a bone that a
//             tendon is kept off (tools/motions/walls.mjs; see _high)
// Nothing is saved: stop() puts every point, matrix, colour and hidden part back as it was.
import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { ownShares, ownTurns } from './follow_shares.js';
import { float } from './follow_afloat.js';
import { treeOf, PointTree } from './nearest.js';
import { allNow } from './turns.js';

const smooth = ( a, b, x ) => { const t = Math.min( 1, Math.max( 0, ( x - a ) / ( b - a ) ) ); return t * t * ( 3 - 2 * t ); };
// (perf) the shares of lift nodes in a point as one row of numbers (node, share, node, share ...), the smallest left out, and
// the nodes' lifts as another (x, y, z each; none: 0): they are gone through for every point of a tendon and of the
// muscles on it in every picture
const pairs = ( list ) => Float32Array.from( list.filter( ( [ , u ] ) => u > 0.002 ).flat() );
const row = ( list ) => Float32Array.from( list.flat() );   // (all of them)
// what holds at a place in a cube, out of what holds at its eight corners (each nth number of w from the jth on; u, v, s: how far
// along its three sides), and the number of a cube
const CUBE = 0.004, cubeAt = ( a, b, c ) => ( a + 4096 ) * 67108864 + ( b + 4096 ) * 8192 + c + 4096;
const among = ( w, j, n, u, v, s ) => ( ( w[ j ] * ( 1 - u ) + w[ j + n ] * u ) * ( 1 - v ) + ( w[ j + 2 * n ] * ( 1 - u ) + w[ j + 3 * n ] * u ) * v ) * ( 1 - s )
  + ( ( w[ j + 4 * n ] * ( 1 - u ) + w[ j + 5 * n ] * u ) * ( 1 - v ) + ( w[ j + 6 * n ] * ( 1 - u ) + w[ j + 7 * n ] * u ) * v ) * s;
const flatOf = ( lifts ) => { const L = new Float32Array( lifts.length * 3 ); lifts.forEach( ( v, k ) => { if ( v ) { L[ k * 3 ] = v.x; L[ k * 3 + 1 ] = v.y; L[ k * 3 + 2 ] = v.z; } } ); return L; };
// a bone (or a cartilage) a muscle can lie on: the skull's parts carry their own classes (cranial, facial, hyoid), teeth never count
// a part of another layer that the bones carry along in a motion (a ligament, a nerve, and any later layer)
const carried = ( q ) => !! q.def.layer && ! [ 'bone', 'cartilage', 'tooth', 'muscle' ].includes( q.def.layer ) && ! /^(teeth|tooth)/.test( q.def.class || '' );
const isBone = ( q ) => ( ! q.def.layer || q.def.layer === 'bone' || q.def.layer === 'cartilage' ) && ! /^(teeth|tooth|muscle|ligament|nerve|vessel)/.test( q.def.class || '' );
// (2026-12-18, the person: contracting and stretching must be obvious) shortening: a strong red; stretched:
// amber (not blue: blue is the selection's outline). The colour grows with the action, from the muscle's own red
// at rest. (Arrows on the muscles were removed at the person's ask, 2026-12-18.)
export const SHORT_COLOUR = '#D4231B', LONG_COLOUR = '#F0A92E';
const REST_COLOUR = '#C9675C';
const THICKEN = 0.75, THIN = 0.4; // (person 2026-12-18: exaggerated, so it is plain to see) at the full action, a share of each point's distance from the muscle's long axis
// two boxes further apart than pad, along one of the axes
const apart = ( c, b, pad ) => c.min[ 0 ] > b.max[ 0 ] + pad || c.max[ 0 ] < b.min[ 0 ] - pad || c.min[ 1 ] > b.max[ 1 ] + pad || c.max[ 1 ] < b.min[ 1 ] - pad ||
  c.min[ 2 ] > b.max[ 2 ] + pad || c.max[ 2 ] < b.min[ 2 ] - pad;
const mixHex = ( a, b, k ) => '#' + new THREE.Color( a ).lerp( new THREE.Color( b ), k ).getHexString();
// (_room: the cells round a place, the nearest first: three along each axis either way, and how near a point in one may be, squared)
const ROOM_CELL = 0.01, ROOM_CELLS = [];
for ( let a = - 3; a <= 3; a ++ ) for ( let e = - 3; e <= 3; e ++ ) for ( let d = - 3; d <= 3; d ++ ) {
  const off = [ a, e, d ].reduce( ( sum, k ) => sum + ( Math.max( 0, Math.abs( k ) - 1 ) * ROOM_CELL ) ** 2, 0 );
  ROOM_CELLS.push( [ a, e, d, off * ( 1 - 1e-9 ) ] );
}
ROOM_CELLS.sort( ( p, q ) => p[ 3 ] - q[ 3 ] );
// what stands on a bone (motions.json "walls"), and how high it is at a place on or over the bone: after the points of the map less
// than 16 mm from there, the nearest of them most. What was looked up is kept with the map, for all the muscles that go over it
const WALL = 0.016, WALLS_OF = new WeakMap(), wallOf = ( list ) => {
  if ( ! list || WALLS_OF.has( list ) ) return WALLS_OF.get( list ) || null;
  const P = Float64Array.from( list, ( x ) => x / 1000 ), lo = [ Infinity, Infinity, Infinity ], hi = [ - Infinity, - Infinity, - Infinity ];
  for ( let i = 0; i < P.length; i += 4 ) for ( let k = 0; k < 3; k ++ ) { lo[ k ] = Math.min( lo[ k ], P[ i + k ] - WALL ); hi[ k ] = Math.max( hi[ k ], P[ i + k ] + WALL ); }
  const W = { P, lo, hi, cubes: new Map(), corners: new Map() };
  WALLS_OF.set( list, W );
  return W;
};
const wallAt = ( { P }, x, y, z ) => {
  let sum = 0, h = 0;
  for ( let i = 0; i < P.length; i += 4 ) {
    const d = ( P[ i ] - x ) ** 2 + ( P[ i + 1 ] - y ) ** 2 + ( P[ i + 2 ] - z ) ** 2;
    if ( d < WALL * WALL ) { const u = 1 / ( d + 1e-6 ) ** 2; sum += u; h += u * P[ i + 3 ]; }
  }
  return sum ? h / sum : 0;
};
const GLIDE = 0.012; // what is pulled slides over the bones and teeth within 12 mm of it
const RIDE = 0.04; // a muscle goes along with the tendon it ends on up to 4 cm from it
const ON = 0.5;     // what lies on a bone goes with the tendon it ends on only in the nearer half of that reach (see _rideAt)
const HOLD = 0.025; // the bone a tendon is kept clear of holds each of its points as one 25 mm away would (see _skinWeights)
const JOIN_CORE = 0.005; // within 5 mm of a join everything goes whole (the knot at the corner of the mouth is about 1 cm across)
const _v1 = new THREE.Vector3(), _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3(), _v4 = new THREE.Vector3(), _pw = { w: 0, s: 0 }, _gl = new THREE.Vector3(), _gp = new THREE.Vector3(), _rs = new THREE.Vector3(), _rq = new THREE.Vector3(), _rm = new THREE.Matrix4(), _rr = new THREE.Quaternion();
const STILL = new THREE.Matrix4().elements;   // (a bone that does not turn)
const NONE = [];   // (no bones)
const ALL = { lo: [ - Infinity, - Infinity, - Infinity ], hi: [ Infinity, Infinity, Infinity ] };   // (a box round everything)
// the nearest bones of a place: which ones, how far off they are (squared), and the share each has in it (_six, _shares)
const SIX = new Int32Array( 7 ), FAR = new Float64Array( 7 ), SHARE = new Float64Array( 7 );
const ON_BONE = 0.0025 * 0.0025 * ( 1 - 1e-12 );   // (squared; surely less than 2.5 mm)
const nearness = ( d ) => 1 / Math.pow( Math.max( d, 0.002 ), 4 );
const _hit = {}, _near = new THREE.Vector3(), _t1 = new THREE.Vector3(), _t2 = new THREE.Vector3(), _t3 = new THREE.Vector3(), _bc = new THREE.Vector3(), _s1 = new THREE.Vector3(), _s2 = new THREE.Vector3(), _s3 = new THREE.Vector3(), _w1 = new THREE.Vector3();

const STERNUM = [ 'manubrium', 'sternum_body', 'xiphoid_process' ];

export class MuscleMotion {
  // viewer: the Viewer; data: motions.json; muscleIds: the acting part; group: what a group's card plays (data.plays), or none
  constructor( viewer, data, muscleIds, group = null ) {
    this.v = viewer;
    // the parts a Play reckons with: the view's own, and where the bones layer is left out its bones too, which are never
    // drawn (js/viewer.js playParts, 2026-12-22)
    this.parts = viewer.playParts ? new Map( [ ...viewer.parts, ...viewer.playParts ] ) : viewer.parts;
    this.data = data;
    // a group (muscleIds: its members): the movement its muscles share, and those that make it (tools/motions/groups.py)
    this.acting = new Set( group ? group.acting : [ muscleIds ].flat() );
    const ids = group ? group.motions : [ ...new Set( [ muscleIds ].flat().flatMap( ( id ) => data.muscles?.[ id ] || [] ) ) ];
    const all = ids.map( ( id ) => ( { id, ...data.motions[ id ] } ) );
    this.motions = all.filter( ( m ) => data.joints?.[ m.joint ] )
      // the joint furthest out first: its turn is made in the resting frame, then the ones nearer the body carry it
      .sort( ( a, b ) => ( a.order ?? data.joints[ a.joint ].order ?? 0 ) - ( b.order ?? data.joints[ b.joint ].order ?? 0 ) );
    // (2026-12-18) a muscle that moves no joint (the diaphragm, a sphincter, the face's muscles): it shortens toward
    // its fixed end, {kind: "contract", muscle, fixed: [x, y, z], axis?: [x, y, z], radial?: true, amount?: 0.2, slit?: _slitAt,
    // swell?: how much of the usual swelling it shows, 0 for a sphincter: round a ring's middle it would widen the opening}
    this.contracts = all.filter( ( m ) => m.kind === 'contract' && viewer.parts.has( m.muscle ) );
    // (the two halves of a ring or a sheet act as one: the lips, the back of the scalp: each half's list names both)
    for ( const c of this.contracts ) this.acting.add( c.muscle );
    // every muscle with the same action shortens with it; every one with the opposite action is stretched
    const on = new Set( [ ...this.motions, ...this.contracts ].map( ( m ) => m.id ) );
    const off = new Set( all.map( ( m ) => m.opposite ).filter( Boolean ) );
    this.shortening = new Set( [ ...this.acting ].filter( ( id ) => viewer.parts.has( id ) ) );
    this.stretched = new Set();
    // (2026-12-19, the person: a muscle plays its primary movement only; its other actions are "helps", and it joins
    // the Play of the muscle whose primary movement that is, squeezing as a helper)
    const lists = {};
    for ( const src of [ data.muscles || {}, data.helps || {} ] ) for ( const [ id, l ] of Object.entries( src ) ) lists[ id ] = [ ...( lists[ id ] || [] ), ...l ];
    for ( const [ id, list ] of Object.entries( lists ) ) {
      if ( ! viewer.parts.has( id ) ) continue;
      // (one that works with a part of the movement and against another does neither: the tibialis anterior turns the sole
      // inwards as the tibialis posterior does, and lifts the foot that this one lowers)
      const with_ = list.some( ( m ) => on.has( m ) ), against = list.some( ( m ) => off.has( m ) );
      if ( with_ && ! against ) this.shortening.add( id );
      else if ( against && ! with_ ) this.stretched.add( id );
    }
    // (2026-12-18) a muscle whose action plays several movements at full range at once (the sternocleidomastoid:
    // the neck's whole tilt and turn) plays a share of each: motions.json "scale": { muscle id: share }
    const sc = [ ...this.acting ].map( ( id ) => data.scale?.[ id ] ).filter( ( x ) => x > 0 );
    this.scale = sc.length ? Math.min( ...sc ) : 1;
    // (person, 2026-12-22: "If muscles pull other muscles then show it") the joins the acting muscles pull on
    this.chain = this._chain( data.joins );
    this.highlight = true;
    this.only = false;
    this.saved = new Map(); // part id -> the rest geometry's points and normals
    this.lineRest = new Map(); // line geometry -> its parts' runs and their resting end points
    this.t = 0;
    // (2026-12-22) a Play may start away from rest (the arm overhead): how far it is on its way there, 0 rest .. 1 there
    this.lead = 1;
    // ... and its muscles may have their own worked-out shapes (js/muscle_drape.js), set once their file is there
    this.drape = null;
    this.plan = new Map();
    this.poses = this.keys = null;   // the movement worked out ahead (js/play_poses.js), and whether this frame comes from it
    this.ahead = null;               // where the points of the parts are in the pose that is being worked out
    this.light = null;               // the graphics chip puts it together (see _light): what turns whole, in groups
  }

  get ok() { return this.motions.length > 0 || this.contracts.length > 0; }
  // (with their tendons, where such a one is a part of its own: data.tendons, { tendon: [its muscles] }; tools/motions/attached.py)
  get affected() {
    const on = new Set( [ ...this.shortening, ...this.stretched, ...this.pulled ] );
    for ( const [ id, of ] of Object.entries( this.data.tendons || {} ) ) if ( this.v.parts.has( id ) && of.some( ( m ) => on.has( m ) ) ) on.add( id );
    return on;
  }
  // the parts that others pull along by more than 1 mm at the full action: led, all of them; pulled, those that neither
  // work with the movement nor against it
  get led() {
    if ( ! this._led ) {
      const by = this.chain.some( ( j ) => j.lead.length ) ? [ ...this._planFull() ] : [];
      this._led = new Set( by.filter( ( [ id, e ] ) => ! this.acting.has( id ) && e.pull?.some( ( q ) => q.led && q.by.some( ( d ) => d.length() > 0.001 ) ) ).map( ( [ id ] ) => id ) );
    }
    return this._led;
  }
  get pulled() { return new Set( [ ...this.led ].filter( ( id ) => ! this.shortening.has( id ) && ! this.stretched.has( id ) ) ); }

  // Joins: where parts hold on to one another with no bone between them (the muscles that meet at the corner of the
  // mouth, a muscle on another one's tendon). When one of them pulls there, the others go along:
  //   at:    the place, or a line of points when they meet along a line
  //   parts: { part id: { fixed: [x,y,z] or a line of points, the end that stays (else its own contract's), reach: how far from the place the
  //            pull is felt, in metres (else to its far end; 0: it pulls here but is not pulled along), leads: false when it only goes along here
  //            (true: it pulls here although its model ends short of the place),
  //            on: the bones it is fastened to (true: all): what lies on them stays, next to them it goes less } }, or a list of ids
  //   move:  { acting muscle id: [x,y,z] or one for each point of the line } how far the place goes at the full action (else as the muscle shortens)
  //   between: [ bone, bone ] a line that hangs between two bones, the linea alba between the sternum and the pubis: when bones
  //            move it goes evenly from the one's movement to the other's, whichever rib each of its points lies nearest to
  // The order they are worked out in: first the joins of the acting muscles, then the joins of the parts those pull
  // on, and so on; last the joins no acting muscle reaches, which matter when bones carry their parts apart (the
  // corner of the mouth when the jaw opens).
  _chain( joins ) {
    const out = [], left = [];
    for ( const [ id, j ] of Object.entries( joins || {} ) ) {
      const at = ( typeof j.at?.[ 0 ] === 'number' ? [ j.at ] : j.at || [] ).map( ( a ) => new THREE.Vector3( ...a ) );
      const own = Array.isArray( j.parts ) ? Object.fromEntries( j.parts.map( ( p ) => [ p, {} ] ) ) : j.parts || {};
      const parts = Object.entries( own ).filter( ( [ p ] ) => this.parts.get( p )?.def?.bbox );
      // (the sheets that share a line between two bones go by the same bones, those near the whole of them: the rectus and the
      // transversus over one another did not count the same ribs, and slid apart)
      if ( j.between ) {
        const own = parts.map( ( [ p ] ) => this.parts.get( p ) ), of = ( far, k ) => far( ...own.map( ( q ) => q.def.bbox[ far === Math.min ? 'min' : 'max' ][ k ] ) );
        const box = { min: [ 0, 1, 2 ].map( ( k ) => of( Math.min, k ) ), max: [ 0, 1, 2 ].map( ( k ) => of( Math.max, k ) ) };
        for ( const q of own ) q._skinBox = box;
      }
      if ( at.length && parts.length > ( j.move ? 0 : 1 ) ) left.push( { id, at, parts, move: j.move || {}, between: j.between } );
    }
    const lead = new Set( this.acting );
    // (a part pulls only where it reaches, within 2 cm: one half of the lips does not pull the other half's corner by itself;
    // leads: true: it pulls here through a sheet that is not drawn, the flat belly muscles on the linea alba)
    const pulls = ( j, p ) => { const b = this.parts.get( p ).def.bbox, leads = j.parts.find( ( [ q ] ) => q === p )[ 1 ].leads; return lead.has( p ) && leads !== false && ( leads === true || j.at.some( ( a ) => Math.hypot( ...a.toArray().map( ( x, k ) => Math.max( 0, b.min[ k ] - x, x - b.max[ k ] ) ) ) < 0.02 ) ); };
    while ( left.length ) {
      const now = left.filter( ( j ) => j.parts.some( ( [ p ] ) => pulls( j, p ) ) );
      if ( ! now.length ) break;
      for ( const j of now ) { left.splice( left.indexOf( j ), 1 ); out.push( Object.assign( j, { lead: j.parts.map( ( [ p ] ) => p ).filter( ( p ) => pulls( j, p ) ) } ) ); }
      for ( const j of now ) for ( const [ p ] of j.parts ) lead.add( p );
    }
    for ( const j of left ) out.push( Object.assign( j, { lead: [] } ) );
    return out;
  }

  // how far a motion is at t: degrees, or the share of a slide
  _at( m, t ) { return ( ( m.from ?? 0 ) + ( ( m.to ?? 0 ) - ( m.from ?? 0 ) ) * t ) * ( this.scale ?? 1 ) * this.lead; }
  _turn( m, t ) {
    const j = this.data.joints[ m.joint ];
    // (a motion may turn about its own point: the jaw opens about the line through its two foramina)
    const p = new THREE.Vector3( ...( m.pivot || j.pivot ) ), axis = new THREE.Vector3( ...( m.axis || j.axis ) ).normalize();
    const at = this._at( m, t );
    // a slide (the jaw pushed forward): no turn, the share `at` (0..1) of the way m.slide
    if ( m.slide ) return new THREE.Matrix4().makeTranslation( m.slide[ 0 ] * at, m.slide[ 1 ] * at, m.slide[ 2 ] * at );
    const deg = at;
    const R = new THREE.Matrix4().makeRotationAxis( axis, THREE.MathUtils.degToRad( deg ) );
    return new THREE.Matrix4().makeTranslation( p.x, p.y, p.z ).multiply( R ).multiply( new THREE.Matrix4().makeTranslation( - p.x, - p.y, - p.z ) );
  }

  // the bones a motion moves: its own list, else its joint's (content/joints.json). Only the right arm is modelled; where its
  // left twins are in the view (js/joined.js, for the back's left muscles) they go with the trunk as the right ones do: left
  // behind, they held the left trapezius up in the air while the back bent forwards
  moving( m ) {
    const known = ( this._moving ||= new Map() ).get( m );
    if ( known ) return known;
    const l = m.moving || this.data.joints[ m.joint ].moving || [];
    const twins = l.includes( 'manubrium' ) ? l.map( ( id ) => id.replace( /_r$/, '_l' ) ).filter( ( id ) => this.parts.get( id )?.def.mirror_of && ! l.includes( id ) ) : [];
    const all = twins.length ? [ ...l, ...twins ] : l;
    this._moving.set( m, all );
    return all;
  }

  // where a muscle lies along a joint's long axis: before it (hi <= 0), past it (lo >= 0), or across it
  _span( part, j ) {
    const p = new THREE.Vector3( ...j.pivot ), along = new THREE.Vector3( ...j.along ).normalize();
    const b = part.def.bbox;
    let lo = Infinity, hi = - Infinity;
    for ( const x of [ b.min[ 0 ], b.max[ 0 ] ] ) for ( const y of [ b.min[ 1 ], b.max[ 1 ] ] ) for ( const z of [ b.min[ 2 ], b.max[ 2 ] ] ) {
      const s = along.dot( new THREE.Vector3( x, y, z ).sub( p ) );
      lo = Math.min( lo, s ); hi = Math.max( hi, s );
    }
    return { lo, hi };
  }

  // What the Play's picture has to hold (js/play_view.js): points, the corners of the acting muscles' boxes, of the places
  // they pull on and of the moving bones' on their way, in the model's own frame; and way, the longest way that any of what
  // they move goes (none: a muscle that only shortens)
  extent() {
    const out = [], c = new THREE.Vector3(), parts = this.parts, lead = this.lead, first = new Map(), way = new THREE.Vector3(), d = new THREE.Vector3();
    this.lead = 1;
    const corners = ( b, M, id ) => {
      for ( let k = 0; b && k < 8; k ++ ) {
        c.set( b[ k & 1 ? 'max' : 'min' ][ 0 ], b[ k & 2 ? 'max' : 'min' ][ 1 ], b[ k & 4 ? 'max' : 'min' ][ 2 ] );
        if ( M ) c.applyMatrix4( M );
        out.push( c.x, c.y, c.z );
        if ( ! id ) continue;
        const at = first.get( id + k );
        if ( ! at ) first.set( id + k, c.clone() ); else if ( d.copy( c ).sub( at ).length() > way.length() ) way.copy( d );
      }
    };
    for ( const id of this.acting ) corners( parts.get( id )?.def.bbox );
    // (the places it pulls on: the corner of the mouth, the eyebrow)
    for ( const j of this.chain ) {
      const ways = j.lead.filter( ( p ) => this.acting.has( p ) && j.move[ p ] ).map( ( p ) => j.move[ p ] );
      if ( ! ways.length ) continue;
      for ( const a of j.at ) corners( { min: [ a.x - 0.01, a.y - 0.01, a.z - 0.01 ], max: [ a.x + 0.01, a.y + 0.01, a.z + 0.01 ] } );
      for ( const w of ways ) for ( const q of Array.isArray( w[ 0 ] ) ? w : [ w ] ) if ( d.fromArray( q ).length() > way.length() ) way.copy( d );
    }
    for ( const t of [ 0, 0.25, 0.5, 0.75, 1 ] ) {
      const at = new Map();
      for ( const m of this.motions ) {
        const M = this._turn( m, t );
        for ( const id of this.moving( m ) ) if ( parts.has( id ) ) at.set( id, at.has( id ) ? M.clone().multiply( at.get( id ) ) : M );
      }
      for ( const [ id, M ] of at ) corners( parts.get( id ).def.bbox, M, id );
    }
    this.lead = lead;
    return { points: new Float32Array( out ), way: way.length() ? way : null };
  }

  // the plan at t: part id -> { M: its whole turn (or null), bends: [ { j, M, band } ], k: thicker (+) or thinner (-) }
  // What the movement does to which part: the same in every frame, only the turns differ. Found once, and again when a part's
  // shape has come or gone or the worked-out shapes have arrived. acts: for each movement what turns whole, and what bends
  // about its joint (with which band), in the order it is done in; costal: the costal cartilages and the bones their points come down to
  _steps() {
    while ( this._stepsLeft() );
    return this._known;
  }
  // some more of them; false: they are all known
  _stepsLeft() {
    let shapes = 0;
    for ( const q of this.parts.values() ) if ( q.mesh ) shapes ++;
    const known = this._known;
    if ( known && known.shapes === shapes && known.drape === this.drape ) return false;
    let f = this._finding;
    if ( ! f || f.shapes !== shapes || f.drape !== this.drape ) f = this._finding = { shapes, drape: this.drape, steps: this._findSteps( shapes ) };
    const t0 = performance.now();
    do { if ( f.steps.next().done ) { this._finding = null; return false; } } while ( performance.now() - t0 < 1 );
    return true;
  }
  * _findSteps( shapes ) {
    const drape = this.drape, bonesShown = ( this._bonesShown ??= [ ...this.parts.values() ].some( ( q ) => isBone( q ) && q.mesh ) ), acts = [];
    const costal = [ ...this.parts ].filter( ( [ id, part ] ) => /^cartilage\.costal_(\d+)_([rl])$/.test( id ) && part.mesh ).map( ( [ id ] ) => [ id, this._cartRigid( id ) ] );
    for ( const m of this.motions ) {
      const j = this.data.joints[ m.joint ], list = [], whole = ( id ) => list.push( [ id, true, 0 ] ), bend = ( id, band ) => list.push( [ id, false, band ] );
      const moving = this.moving( m );
      for ( const b of moving ) if ( this.parts.has( b ) ) whole( b ); // (content/joints.json keeps the list on the joint)
      // (2026-12-23) with a rib go the cartilages that hang on it (_plan bends them): the 9th and the 10th on the 8th. What lies on
      // them goes along: the transversus abdominis stayed behind, up to 29 mm inside the rising 8th rib's cartilage
      const goes = new Set( moving );
      for ( const [ id, on ] of costal ) if ( on.some( ( b ) => goes.has( b ) ) ) goes.add( id );
      const movingBones = [ ...goes ].map( ( b ) => [ b, this.parts.get( b ) ] ).filter( ( [ , q ] ) => q );
      // (person 2026-12-19 and 2026-12-22: "all layers should animate when they are turned on. The ligaments on fingers
      // are static when playing animation") every other layer's part that lies by a moving bone goes with the bones:
      // each of its points follows the bones nearest to it (as a muscle across two joints does, below). The rule is
      // by what a part is not (not a bone, a cartilage, a tooth, a muscle), so a new layer (vessels, organs) is carried
      // with no change here. A part whose box comes nowhere near a moving bone's box is passed by at once.
      let mvBoxes = null;   // (made only when another layer is in the view)
      const boxes = () => ( mvBoxes ||= movingBones.map( ( [ , q ] ) => q.def.bbox ).filter( Boolean ) );
      const nearMoving = ( part ) => { const b = part.def.bbox; return !! b && boxes().some( ( c ) => [ 0, 1, 2 ].every( ( k ) => c.min[ k ] < b.max[ k ] + 0.03 && b.min[ k ] < c.max[ k ] + 0.03 ) ); };
      for ( const [ id, part ] of this.parts ) {
        if ( drape?.has( id ) ) continue;   // (its shape comes ready made, below)
        if ( part.def.on ) continue;        // (it says itself which bone it lies on, below)
        yield;
        if ( carried( part ) ) {
          const own = ownShares( part );   // (a ligament that brings its own shares goes by its own bones: js/follow_shares.js)
          if ( own ) { if ( own.bones.some( ( b ) => moving.includes( b ) ) ) bend( id, 0 ); continue; }
          if ( ! part.mesh || ! nearMoving( part ) ) continue;
          if ( this._skinBones( part ).some( ( b ) => goes.has( b.id ) ) ) bend( id, j.band || 0.02 );
          continue;
        }
        if ( part.def.layer !== 'muscle' || this.data.sheets?.[ id ]?.ends ) continue;
        // (none of the bones that move lies by it or by the tendon it ends on, and it takes no part: it stays, whatever else it touches)
        const acting = this.shortening.has( id ) || this.stretched.has( id );
        if ( bonesShown && ! acting && ! [ id, ...this.data.onto?.[ id ] || [] ].some( ( x ) => { const p = this.parts.get( x ); return p && movingBones.some( ( [ b, q ] ) => this._mayTouch( x, p, b, q ) ); } ) ) continue;
        const { lo, hi } = this._span( part, j );
        // (2026-12-18) which side of the joint's plane decides only for a muscle that touches no bone on the other
        // side: a short hip rotator lies wholly below the hip's centre yet starts on the pelvis, so it bends too
        const touch = yield* this._touchingSteps( id, part );
        // (2026-12-22: a bone up to 5.5 mm away that stays still holds the muscle too. The adductor brevis lies 5 mm off the
        // pubis it starts on: it turned with the thigh as one stiff piece, into the hip bone)
        const onMoving = [ ...touch ].some( ( b ) => goes.has( b ) ), onStill = [ ...part._near || touch ].some( ( b ) => ! moving.includes( b ) );
        // (person 2026-12-18: "some animations move entire muscle sections that aren't used or affected") only the
        // muscles that act, are stretched, or ride on a moving bone move; the rest stay put whichever side of the
        // joint's plane they lie (the serratus and the pectoralis minor went round with the arm)
        // (a view without any bones gives no bone to ride on: there the side of the joint's plane decides, as before.
        // With bones in the view a muscle on no bone at all, the bulbospongiosus, stays still: it swung round with the back)
        if ( ( touch.size || bonesShown ) && ! onMoving && ! acting ) continue;
        if ( hi <= 0 && ! onMoving ) continue;
        if ( lo >= 0 && ! onStill ) whole( id );
        else bend( id, j.band || 0.02 );
      }
      acts.push( list );
    }
    // (what runs under the skin on a muscle that acts is lifted as that swells, though its own bones may stand still, and its
    // branches with it: js/follow_afloat.js)
    const tubes = [ ...this.parts ].map( ( [ id, part ] ) => [ id, ownShares( part )?.tube?.afloat ] ).filter( ( [ , f ] ) => f ), afloat = new Set( tubes.filter( ( [ , f ] ) => f.on.some( ( m ) => this.shortening.has( m ) || this.stretched.has( m ) ) ).map( ( [ id ] ) => id ) );
    for ( let n = - 1; n !== afloat.size; ) { n = afloat.size; if ( n ) for ( const [ id, f ] of tubes ) if ( f.ties.some( ( [ , to ] ) => afloat.has( to ) ) ) afloat.add( id ); }
    return ( this._known = { shapes, drape, acts, costal, afloat } );
  }

  // (work that may take a while comes in steps, for who does it ahead: js/play_poses.js; here all of it at once)
  _plan( t ) { return allNow( this._planned( t ) ); }
  * _planned( t ) {
    const plan = new Map();
    const get = ( id ) => plan.get( id ) || plan.set( id, { M: null, bends: [], k: 0 } ).get( id );
    // (a bone's turn by the motions alone, for the ligaments that bring their own shares: a bone outside the view has no plan)
    const turns = new Map(), turn = ( bone ) => {
      if ( ! turns.has( bone ) ) { let T = null; for ( const m of this.motions ) if ( this.moving( m ).includes( bone ) ) { const M = this._turn( m, t ); T = T ? M.multiply( T ) : M; } turns.set( bone, T ); }
      return turns.get( bone );
    };
    const { acts, costal, afloat } = this._steps();
    this.motions.forEach( ( m, i ) => {
      const j = this.data.joints[ m.joint ], M = this._turn( m, t );
      for ( const [ id, whole, band ] of acts[ i ] ) {
        const e = get( id );
        if ( whole ) e.M = e.M ? M.clone().multiply( e.M ) : M; else e.bends.push( { j, M, band } );
      }
    } );
    for ( const c of this.contracts ) {
      const e = get( c.muscle );
      e.contract = { c, t: this._share( c, t ) };
      if ( c.over ) e.glide = Math.abs( e.contract.t );   // (a sheet that slides over the muscles under it: the platysma)
    }
    for ( const id of afloat ) get( id );
    // a muscle across two joints or more (the back's long muscles along the spine, a sheet between the ribs, the
    // trapezius over the clavicle's two joints): each point follows the bones nearest to it (blended), not the cut
    // of one joint plane after another (which tore a broad sheet such as the trapezius)
    for ( const [ id, e ] of plan ) {
      if ( ! e.bends.length && ! afloat.has( id ) ) continue;
      const own = ownShares( this.parts.get( id ) );
      if ( own ) { Object.assign( e, ownTurns( own, turn, afloat.has( id ) ) ); if ( ! e.own ) e.bends = []; continue; }
      const part = this.parts.get( id );
      if ( part && ! part._skinBones && ! part._endBones ) yield;   // (they have to be looked for)
      const bones = part && this._carriers( part );
      if ( ! bones?.length ) continue;
      e.skin = { bones, M: new Map() };
      e.M = null; // (the bones' own turns carry it)
      for ( const b of e.skin.bones ) e.skin.M.set( b.id, ( b.away ? turn( b.id ) : plan.get( b.id )?.M ) || null );
    }
    // (joint-surface cartilage, 2026-12-22) a part that lies on bones and says so (the model list's "on",
    // tools/cartilage) goes with them and with nothing else: on one bone, or on bones that all turn alike, it takes
    // that turn whole; a part on bones that turn differently (the cartilage on both sides of a toe's joint) has the
    // points of each bone one after the other in runs, and every run goes with its own bone (the skinning below, with
    // that bone alone as each point's weight). No rule above plans for it: a sheet of cartilage is nearer the facing
    // bone than its own on its outer side, so "the nearest bone" would tear it. A part without "on" is not touched.
    for ( const [ id, part ] of this.v.parts ) {
      const on = part.def.on;
      if ( ! on || ! part.mesh ) continue;
      const ids = typeof on === 'string' ? [ on ] : [ ...new Set( Object.values( on ).flat().map( ( r ) => r[ 0 ] ) ) ];
      const Ms = ids.map( ( b ) => plan.get( b )?.M || null );
      if ( ! Ms.some( Boolean ) ) continue;
      const e = get( id );
      if ( Ms.every( ( M ) => M === Ms[ 0 ] || ( M && Ms[ 0 ] && M.equals( Ms[ 0 ] ) ) ) ) { e.M = Ms[ 0 ]; continue; }
      const bones = this._ownBones( part, on );
      if ( ! bones ) continue;
      e.skin = { bones, M: new Map() };
      for ( const b of bones ) e.skin.M.set( b.id, plan.get( b.id )?.M || null );
      // (its ink lines are the ones listed for it, and the model list says which bone each lies on, "on_lines":
      // _lines moves each with that bone. Its ends are no points of the mesh, and where two sheets all but touch
      // "the nearest point" handed a line's end to the facing sheet: lines strayed up to 8 mm in a toe's bend)
      if ( part.def.on_lines ) e.skin.lines = part.def.on_lines;
    }
    // (2026-12-21, the person: everything moves as in life) a costal cartilage bends between its rib and the sternum
    // (ribs 8-10: the cartilage above), as the living cartilage does (its elasticity lets the chest move: Wikipedia
    // "Costal cartilage"): each point follows the nearest of those bones, blended (the muscles' skinning above), so
    // its ends stay on its rib and on the sternum (tools/motions/sternum.py carries the sternum with the ribs)
    // from the 6th, the cartilage joins the one above (interchondral joints; ribs 8-10 reach the sternum only through it), which bends too; a point that follows it follows that one's own
    // blend there, so each point's weights come down to ribs and sternum (clip check: 2 mm apart otherwise)
    for ( const [ id, ids ] of costal ) {
      if ( ! ids.some( ( b ) => plan.get( b )?.M ) && ! plan.get( id )?.M ) continue;
      const e = get( id );
      e.skin = { bones: ids.map( ( b ) => ( { id: b } ) ), M: new Map(), cart: id };
      e.M = null;
      for ( const b of ids ) e.skin.M.set( b, plan.get( b )?.M || null );
    }
    if ( this.chain.length ) yield* this._pull( plan, t, get );
    const u = this.motions.length || this.contracts.length ? t : 0;
    for ( const id of this.shortening ) get( id ).k = THICKEN * u;
    for ( const id of this.stretched ) get( id ).k = - THIN * u;
    for ( const c of this.contracts ) get( c.muscle ).k *= c.swell ?? 1;
    if ( this.drape ) for ( const id of this.drape.parts.keys() ) if ( this.parts.has( id ) ) plan.set( id, { M: null, bends: [], k: 0, drape: this.drape } );
    if ( this.data.sheets ) yield* this._sheets( plan );
    if ( this.data.lifts ) this._giveWay( plan, t );
    return plan;
  }

  // (2026-12-23) Where a movement brings a muscle out through the sheet that lies over it (the gluteus medius through the
  // iliotibial tract as the thigh goes out), the sheet gives way, as it does in life. data.lifts (tools/motions/lifts.py): for a
  // movement, the places where that happens:
  //   part: the sheet; at: the middle of the place; reach: how far from there nothing is left of it (m); by: how far and which
  //   way the sheet is raised in the middle; from, to: the turn in degrees at which it begins and at which it is whole
  // It is the resting sheet that is raised, before the bones take it along, so all the rest is done to it as ever
  _giveWay( plan, t ) {
    for ( const m of this.motions ) for ( const l of this.data.lifts[ m.id ] || [] ) {
      const k = smooth( 0, 1, ( this._at( m, t ) - l.from ) / ( l.to - l.from ) );
      if ( k <= 0 || ! this.parts.get( l.part )?.mesh ) continue;
      let e = plan.get( l.part );
      if ( ! e ) plan.set( l.part, e = { M: null, bends: [], k: 0 } );   // (it lies still otherwise: the platysma as the hyoid bone rises)
      if ( ! e.drape && ! e.sheet && ! e.own ) ( e.lifts ||= [] ).push( { l, k } );
    }
  }
  // a resting point R0, added to P: raised
  _raise( lifts, R0, P ) {
    for ( const { l: { at, by, reach }, k } of lifts ) {
      const x = R0.x - at[ 0 ], y = R0.y - at[ 1 ], z = R0.z - at[ 2 ], u = 1 - ( x * x + y * y + z * z ) / ( reach * reach );
      if ( u > 0 ) { const f = u * u * k; P.x += by[ 0 ] * f; P.y += by[ 1 ] * f; P.z += by[ 2 ] * f; }
    }
    return P;
  }
  // rows of resting points (and their normals, square to the raised surface) raised, in rows kept for the next picture
  _raised( lifts, pos, nrm ) {
    const kept = ( this._ups ||= new WeakMap() ), up = kept.get( pos ) || kept.set( pos, { pos: pos.slice(), nrm: nrm?.slice(), by: null } ).get( pos );
    if ( up.by === lifts ) return up;   // (the same plan still: a pose that is worked out ahead asks for some points at a time)
    up.by = lifts;
    up.pos.set( pos );
    if ( nrm ) up.nrm.set( nrm );
    for ( const { l: { at, by, reach }, k } of lifts ) for ( let i = 0; i < pos.length; i += 3 ) {
      const x = pos[ i ] - at[ 0 ], y = pos[ i + 1 ] - at[ 1 ], z = pos[ i + 2 ] - at[ 2 ], u = 1 - ( x * x + y * y + z * z ) / ( reach * reach );
      if ( u <= 0 ) continue;
      const f = u * u * k, N = up.nrm;
      up.pos[ i ] += by[ 0 ] * f; up.pos[ i + 1 ] += by[ 1 ] * f; up.pos[ i + 2 ] += by[ 2 ] * f;
      if ( ! nrm ) continue;
      const s = 4 * u * k / ( reach * reach ) * ( N[ i ] * by[ 0 ] + N[ i + 1 ] * by[ 1 ] + N[ i + 2 ] * by[ 2 ] );
      N[ i ] += x * s; N[ i + 1 ] += y * s; N[ i + 2 ] += z * s;
      const q = Math.sqrt( N[ i ] * N[ i ] + N[ i + 1 ] * N[ i + 1 ] + N[ i + 2 ] * N[ i + 2 ] ) || 1;
      N[ i ] /= q; N[ i + 1 ] /= q; N[ i + 2 ] /= q;
    }
    return up;
  }

  // The retinacula and aponeuroses (2026-12-22): a strap across a joint does not go with the bones it happens to lie
  // near, or the hand drags the wrist's strap off the radius and the biceps leaves its aponeurosis behind. Each end
  // stays on what it is fixed to and the rest spans between them:
  //   at:    the end, a line of points across the sheet
  //   on:    the bone that carries it (none: the muscles alone do)
  //   over:  the muscles it is fixed to or ends on: the end keeps its place on their surface as they bend and swell
  //   reach: how far its hold goes against the other ends' (1)
  // With one end on a bone and one on muscles alone it is a taut band: see _heldBy
  * _sheets( plan ) {
    for ( const [ id, s ] of Object.entries( this.data.sheets ) ) {
      if ( ! this.parts.get( id )?.mesh ) continue;
      if ( s.clear ) {   // (when all its bones go as that one does, there is nothing to look at)
        const e = plan.get( id ), M = plan.get( s.clear )?.M || null;
        if ( e?.skin && this.parts.get( s.clear )?.mesh && [ ...e.skin.M.values() ].some( ( x ) => x !== M ) ) e.above = yield* this._lifts( this.parts.get( id ), e, s.clear, M );
        continue;
      }
      const ends = s.ends.map( ( q ) => ( { ...q, M: plan.get( q.on )?.M || null, over: ( q.over || [] ).filter( ( m ) => this.parts.get( m )?.mesh ) } ) );
      if ( ! ends.some( ( q ) => q.M || q.over.some( ( m ) => plan.has( m ) ) ) ) continue;
      const M = ends[ 0 ].M, whole = ends.every( ( q ) => ! q.over.length && ( q.M === M || ( q.M && M && q.M.elements.every( ( x, i ) => Math.abs( x - M.elements[ i ] ) < 1e-9 ) ) ) );
      plan.set( id, whole ? { M, bends: [], k: 0 } : { M: null, bends: [], k: 0, sheet: ends } );   // (the arm raised: the wrist's strap goes with it as it is)
    }
    // (2026-12-23) a muscle that ends on such a tendon goes along with it there: the four heads of the quadriceps stayed
    // behind on the femur while their tendon followed the kneecap round its end
    for ( const [ id, list ] of Object.entries( this.data.onto || {} ) ) {
      const part = this.parts.get( id );
      if ( ! part?.mesh ) continue;
      for ( const t of list ) {
        const on = this.parts.get( t ), eT = plan.get( t );
        if ( ! this.data.sheets?.[ t ]?.clear || ! on?.mesh || ! eT?.skin || ! eT.skin.bones.some( ( b ) => eT.skin.M.get( b.id ) ) ) continue;
        const e = plan.get( id ) || plan.set( id, { M: null, bends: [], k: 0 } ).get( id );
        if ( e.M ) continue;   // (it goes whole with a bone, and then so does the tendon)
        const bone = this.data.sheets[ t ].clear, Mc = plan.get( bone )?.M || null;
        // (round: the way round that bone that each of the tendon's other bones takes, see _roundOf)
        eT.round ||= eT.skin.bones.map( ( b ) => ( b.id === bone ? null : this._roundOf( eT.skin.M.get( b.id ) || null, Mc ) ) );
        e.rides = { on, e: eT, Ms: eT.skin.bones.map( ( b ) => eT.skin.M.get( b.id )?.elements || null ), kept: eT.skin.bones.findIndex( ( b ) => b.id === bone ), round: eT.round };
        // (and there it slides over the bone its tendon is kept clear of: kept off that one in the same way. The lower end of
        // the vastus medialis went up to 10 mm into the medial condyle as the kneecap took it down)
        if ( eT.above && ! e.above ) e.above = yield* this._lifts( part, e, bone, plan.get( bone )?.M || null );
      }
    }
  }

  // A muscle that ends on a tendon (data.onto): where it lies on the tendon it goes as the tendon's nearest point does (by
  // that one's bones, and lifted off the bone with it), from 3 mm away less and less, and RIDE away by itself alone.
  // S: the point before its own bones took it; P: where they took it
  _rideOn( part, e, R0, S, P ) {
    const r = e.rides, g = r.on.mesh.geometry, vx = this._vx, ix = vx && this._ix( part, vx );
    if ( ix && ( ix.rideOn !== g || ix.rideBy !== r.e.skin.bones ) ) { ix.rideOn = g; ix.rideBy = r.e.skin.bones; ix.ride = new Array( vx.n ); }
    let a = ix ? ix.ride[ vx.i ] : undefined;
    if ( a === undefined ) { a = this._rideAt( part, r, R0 ); if ( ix ) ix.ride[ vx.i ] = a; }
    return a ? this._rideBy( r, a, S, P ) : P;
  }

  // (a: what _rideAt found for the point)
  _rideBy( r, a, S, P ) {
    const { x, y, z } = S, w = a.w;
    let X = 0, Y = 0, Z = 0;
    for ( let j = 0; j < w.length; j += 2 ) {
      const m = r.Ms[ w[ j ] ], k = w[ j + 1 ];
      if ( m ) { X += ( m[ 0 ] * x + m[ 4 ] * y + m[ 8 ] * z + m[ 12 ] ) * k; Y += ( m[ 1 ] * x + m[ 5 ] * y + m[ 9 ] * z + m[ 13 ] ) * k; Z += ( m[ 2 ] * x + m[ 6 ] * y + m[ 10 ] * z + m[ 14 ] ) * k; }
      else { X += x * k; Y += y * k; Z += z * k; }
    }
    const up = r.e.above;
    if ( up?.out ) {
      if ( a.over !== up.on ) { a.over = up.on; a.by = pairs( this._nodesAt( up.on.nodes, a.at, 0.012 * up.on.wide, up.on.wide ) ); }
      const by = a.by, L = up.flat;
      for ( let j = 0; j < by.length; j += 2 ) { const k = by[ j ] * 3, u = by[ j + 1 ]; X += L[ k ] * u; Y += L[ k + 1 ] * u; Z += L[ k + 2 ] * u; }
    }
    // (2026-12-23) a point that goes only part of the tendon's way goes that part of the way ROUND, as the tendon does round the
    // end of the femur, not straight towards where the tendon's point is now: half way along the straight line between a place
    // on the bone and one a sixth of a turn further round it lies inside the bone (4 mm deep at 30 mm from the axis), and the
    // rim of the vastus medialis sank into the medial condyle there. So, about the axis of the bone that draws the tendon: its
    // distance from the axis and its place along it each go their share of the way, and so does the side of the axis it lies
    // on (the two directions mixed by that share: within a degree of that share of the angle, and no angle to work out)
    const o = a.u < 0.998 && a.main >= 0 ? r.round[ a.main ] : null;
    if ( o ) {
      const u = a.u, ax = o.a.x, ay = o.a.y, az = o.a.z;
      let px = P.x - o.c.x, py = P.y - o.c.y, pz = P.z - o.c.z, qx = X - o.c.x, qy = Y - o.c.y, qz = Z - o.c.z;
      const hp = px * ax + py * ay + pz * az, hq = qx * ax + qy * ay + qz * az;
      px -= hp * ax; py -= hp * ay; pz -= hp * az; qx -= hq * ax; qy -= hq * ay; qz -= hq * az;
      const rp = Math.sqrt( px * px + py * py + pz * pz ), rq = Math.sqrt( qx * qx + qy * qy + qz * qz );
      if ( rp > 1e-4 && rq > 1e-4 ) {
        const kp = ( 1 - u ) / rp, kq = u / rq, dx = px * kp + qx * kq, dy = py * kp + qy * kq, dz = pz * kp + qz * kq, l = Math.sqrt( dx * dx + dy * dy + dz * dz );
        if ( l > 0.2 ) {   // (not for two places on opposite sides of the axis)
          const k = ( rp + ( rq - rp ) * u ) / l, h = hp + ( hq - hp ) * u;
          P.set( o.c.x + h * ax + dx * k, o.c.y + h * ay + dy * k, o.c.z + h * az + dz * k );
          return P;
        }
      }
    }
    P.x += ( X - P.x ) * a.u; P.y += ( Y - P.y ) * a.u; P.z += ( Z - P.z ) * a.u;
    return P;
  }

  // the turn that takes what goes with one bone (Mc) to where another (M) has it now: its axis (a, through c). Null when the
  // two go alike or the turn is too small to tell its axis
  _roundOf( M, Mc ) {
    if ( M === Mc ) return null;
    const D = Mc ? _rm.copy( Mc ).invert() : _rm.identity();
    if ( M ) D.premultiply( M );
    if ( ! ( D.determinant() > 0.5 ) ) return null;
    const q = _rr.setFromRotationMatrix( D ), s = Math.hypot( q.x, q.y, q.z ), w = Math.abs( q.w ), sign = q.w < 0 ? - 1 : 1;
    if ( 2 * Math.atan2( s, w ) < 0.02 ) return null;
    const a = new THREE.Vector3( q.x, q.y, q.z ).multiplyScalar( sign / s ), t = new THREE.Vector3().setFromMatrixPosition( D );
    t.addScaledVector( a, - t.dot( a ) );   // (what of the shift lies across the axis: a turn about a point off the origin)
    return { a, c: t.clone().addScaledVector( new THREE.Vector3().crossVectors( a, t ), w / s ).multiplyScalar( 0.5 ) };
  }

  // a resting point's share in its tendon's way (null: none), the tendon's bone shares there (w) and the tendon's place for it (at).
  // What lies on a bone stays on it (as everywhere: tests/motion_attach.mjs), but for the half of the reach next to the tendon:
  // there the muscle ends on the tendon, not on the bone, and slides over the bone with it (near: the share by the distance
  // alone). Without that the lower rim of the vastus medialis, which lies on the femur, stayed behind in teeth
  _rideAt( part, r, R0 ) {
    const T = r.on, rest = this._restOf( T ), H = 0.01;
    let h = T._rideHash;
    if ( ! h || h.g !== T.mesh.geometry ) {
      // (the tendon's points by cells of 10 mm, in one row, cell after cell; `from`: where each cell's points begin)
      const lo = [ Infinity, Infinity, Infinity ], hi = [ - Infinity, - Infinity, - Infinity ];
      for ( let i = 0; i < rest.length; i += 3 ) for ( let k = 0; k < 3; k ++ ) { lo[ k ] = Math.min( lo[ k ], rest[ i + k ] ); hi[ k ] = Math.max( hi[ k ], rest[ i + k ] ); }
      const o = lo.map( ( v ) => Math.floor( v / H ) ), n = hi.map( ( v, k ) => Math.floor( v / H ) - o[ k ] + 1 );
      const cell = ( i ) => ( ( Math.floor( rest[ i ] / H ) - o[ 0 ] ) * n[ 1 ] + Math.floor( rest[ i + 1 ] / H ) - o[ 1 ] ) * n[ 2 ] + Math.floor( rest[ i + 2 ] / H ) - o[ 2 ];
      const from = new Int32Array( n[ 0 ] * n[ 1 ] * n[ 2 ] + 1 ), pts = new Int32Array( rest.length / 3 );
      for ( let i = 0; i < rest.length; i += 3 ) from[ cell( i ) + 1 ] ++;
      for ( let c = 1; c < from.length; c ++ ) from[ c ] += from[ c - 1 ];
      const next = from.slice();
      for ( let i = 0; i < rest.length; i += 3 ) pts[ next[ cell( i ) ] ++ ] = i;
      h = T._rideHash = { g: T.mesh.geometry, lo, hi, o, n, from, pts };
    }
    const { x, y, z } = R0;
    if ( x < h.lo[ 0 ] - RIDE || x > h.hi[ 0 ] + RIDE || y < h.lo[ 1 ] - RIDE || y > h.hi[ 1 ] + RIDE || z < h.lo[ 2 ] - RIDE || z > h.hi[ 2 ] + RIDE ) return null;
    const { from, pts } = h, [ ox, oy, oz ] = h.o, [ nx, ny, nz ] = h.n, cx = Math.floor( x / H ) - ox, cy = Math.floor( y / H ) - oy, cz = Math.floor( z / H ) - oz;
    let best = RIDE * RIDE, q = - 1;
    // (the cells round it first: a point found within their reach is the nearest of all)
    for ( let far = 1; far <= 4; far *= 2 ) {
      for ( let a = Math.max( 0, cx - far ), a1 = Math.min( nx - 1, cx + far ); a <= a1; a ++ ) for ( let c = Math.max( 0, cy - far ), c1 = Math.min( ny - 1, cy + far ); c <= c1; c ++ ) {
        for ( let d = Math.max( 0, cz - far ), d1 = Math.min( nz - 1, cz + far ), at = ( a * ny + c ) * nz + d; d <= d1; d ++, at ++ ) {
          for ( let j = from[ at ], to = from[ at + 1 ]; j < to; j ++ ) { const i = pts[ j ], dx = rest[ i ] - x, dy = rest[ i + 1 ] - y, dz = rest[ i + 2 ] - z, dd = dx * dx + dy * dy + dz * dz; if ( dd < best ) { best = dd; q = i; } }
        }
      }
      if ( best <= far * H * far * H ) break;
    }
    const near = q < 0 ? 0 : 1 - smooth( 0.003, RIDE, Math.sqrt( best ) );
    if ( near < 0.002 ) return null;
    const free = this._free( part, R0, 0.0025, 0.012 ), u = near * ( free + ( 1 - free ) * smooth( ON, 1, near ) );
    if ( u < 0.002 ) return null;
    // (2026-12-23) it goes as a point of the tendon would at its own place, and is lifted as the tendon is at the middle of all its
    // points that lie up to 3 mm further off than the nearest. By the nearest point alone, two points of the muscle 0.4 mm apart
    // went by tendon points several mm apart, with other shares of the kneecap: 7 mm apart in the bent knee (edges of 19 times
    // their length)
    const was = this._vx;
    this._vx = null;
    const w = this._skinWeights( T, r.e.skin.bones, R0 );
    this._vx = was;
    const reach = Math.sqrt( best ) + 0.003, qx = Math.floor( rest[ q ] / H ) - ox, qy = Math.floor( rest[ q + 1 ] / H ) - oy, qz = Math.floor( rest[ q + 2 ] / H ) - oz, at = new THREE.Vector3();
    let sum = 0;
    for ( let a = Math.max( 0, qx - 2 ), a1 = Math.min( nx - 1, qx + 2 ); a <= a1; a ++ ) for ( let c = Math.max( 0, qy - 2 ), c1 = Math.min( ny - 1, qy + 2 ); c <= c1; c ++ ) {
      for ( let d = Math.max( 0, qz - 2 ), d1 = Math.min( nz - 1, qz + 2 ), cell = ( a * ny + c ) * nz + d; d <= d1; d ++, cell ++ ) {
        for ( let j = from[ cell ], to = from[ cell + 1 ]; j < to; j ++ ) {
          const i = pts[ j ], dx = rest[ i ] - x, dy = rest[ i + 1 ] - y, dz = rest[ i + 2 ] - z, dd = dx * dx + dy * dy + dz * dz;
          if ( dd < reach * reach ) { const k = ( reach - Math.sqrt( dd ) ) ** 2; at.x += rest[ i ] * k; at.y += rest[ i + 1 ] * k; at.z += rest[ i + 2 ] * k; sum += k; }
        }
      }
    }
    at.multiplyScalar( 1 / sum );
    let main = - 1, most = 0;   // (the bone that draws the tendon there, other than the one it is kept clear of)
    for ( const [ i, k ] of w ) if ( i !== r.kept && k > most ) { most = k; main = i; }
    return { u, near, w: Float32Array.from( w.flat() ), at, main, over: null, by: null };
  }

  // a sheet's resting point: where its ends carry it, then clear of what lies under it
  _onSheet( part, e, R0, P ) {
    const vx = this._vx, ix = vx && this._ix( part, vx );
    let w = ix?.sheet?.[ vx.i ];
    if ( ! w ) {
      w = this._sheetW( e.sheet, R0 );
      w.by = row( this._nodesAt( this._beneath( part ).nodes, R0 ) );
      if ( ix ) ( ix.sheet ||= new Array( vx.n ) )[ vx.i ] = w;
    }
    if ( ! e.out ) { e.out = this._clear( part, e ); e.flat = flatOf( e.out ); }
    this._between( e.sheet, w, R0, P );
    const by = w.by, L = e.flat;
    let x = 0, y = 0, z = 0;
    for ( let j = 0; j < by.length; j += 2 ) { const k = by[ j ] * 3, u = by[ j + 1 ]; x += L[ k ] * u; y += L[ k + 1 ] * u; z += L[ k + 2 ] * u; }
    P.x += x; P.y += y; P.z += z;
    return P;
  }

  // the shares of the points that _beneath looks from in a resting point near them
  _nodesAt( nodes, R0, reach = 0.012, wide = 1 ) {
    const by = [], s = 2 * ( 0.0035 * wide ) ** 2;
    for ( let k = 0; k < nodes.length; k ++ ) { const d = R0.distanceToSquared( nodes[ k ].at ); if ( d < reach * reach ) by.push( [ k, Math.exp( - d / s ) ] ); }
    const sum = by.reduce( ( a, [ , u ] ) => a + u, 0 );
    return by.map( ( [ k, u ] ) => [ k, u / sum ] );
  }

  // the shares of the ends in a resting point, by how near each is (ends: of all; bones: of those on a bone, among
  // themselves); at: of an end's own points, where muscles carry it
  _sheetW( ends, R0 ) {
    const held = this._heldBy( ends );
    if ( held >= 0 ) return this._fibreW( ends, held, R0 );
    const share = ( d ) => { const sum = d.reduce( ( a, x ) => a + x, 0 ) || 1; return d.map( ( x ) => x / sum ); };
    const near = ends.map( ( q ) => {
      let d = Infinity;
      for ( let i = 0; i + 1 < q.at.length; i ++ ) {
        const a = _v1.fromArray( q.at[ i ] ), b = _v2.fromArray( q.at[ i + 1 ] ).sub( a ), u = Math.min( 1, Math.max( 0, _v3.copy( R0 ).sub( a ).dot( b ) / ( b.lengthSq() || 1 ) ) );
        d = Math.min( d, R0.distanceTo( _v3.copy( a ).addScaledVector( b, u ) ) );
      }
      return ( ( q.reach || 1 ) / Math.max( d, 0.0005 ) ) ** 2;
    } );
    return {
      ends: share( near ), bones: share( near.map( ( x, i ) => ends[ i ].on ? x : 0 ) ),
      at: ends.map( ( q ) => q.over.length ? share( q.at.map( ( a ) => 1 / Math.max( R0.distanceToSquared( _v1.fromArray( a ) ), 1e-7 ) ) ) : null ),
    };
  }

  // A sheet that muscles hold at one end and a bone at the other (the biceps' aponeurosis: from its tendon to the
  // forearm) is taut: straight fibres run from each point of the one end to its fellow of the other. Which end the
  // muscles hold, else -1
  _heldBy( ends ) { return ends.length === 2 && ends.some( ( q ) => q.on ) ? ends.findIndex( ( q ) => ! q.on ) : - 1; }

  // where a resting point lies among them: how far along, and between which two
  _fibreW( ends, held, R0 ) {
    const S = ends[ held ].at, E = ends[ 1 - held ].at, r = ( a, k ) => ( 1 - k ) * a[ 0 ] + k * a[ 1 ], best = { d: Infinity };
    for ( let k = 0; k + 1 < S.length; k ++ ) {
      let f = 0.5, t = 0.5, d = 0;
      for ( let go = 0; go < 4; go ++ ) {   // (the nearest place on the piece between two fibres)
        let ff = 1e-9, tt = 1e-9, ft = 0, fx = 0, tx = 0;
        d = 0;
        for ( let c = 0; c < 3; c ++ ) {
          const s = r( [ S[ k ][ c ], S[ k + 1 ][ c ] ], f ), e = r( [ E[ k ][ c ], E[ k + 1 ][ c ] ], f ), x = R0.getComponent( c ) - r( [ s, e ], t );
          const Qf = r( [ S[ k + 1 ][ c ] - S[ k ][ c ], E[ k + 1 ][ c ] - E[ k ][ c ] ], t ), Qt = e - s;
          ff += Qf * Qf; tt += Qt * Qt; ft += Qf * Qt; fx += Qf * x; tx += Qt * x; d += x * x;
        }
        const D = ff * tt - ft * ft;
        f = Math.min( 1, Math.max( 0, f + ( fx * tt - tx * ft ) / D ) ); t = Math.min( 1, Math.max( 0, t + ( tx * ff - fx * ft ) / D ) );
      }
      if ( d < best.d ) Object.assign( best, { d, k, f, t } );
    }
    const at = S.map( ( _, i ) => ( i === best.k ? 1 - best.f : i === best.k + 1 ? best.f : 0 ) ), two = ( a, b ) => ( held ? [ b, a ] : [ a, b ] );
    return { ends: two( 1 - best.t, best.t ), bones: two( 0, 1 ), at: [ at, at ] };
  }

  // The bones at its ends carry the sheet; an end that only muscles hold draws it along to where they take that end.
  // (the drawn biceps tendon lies in the bend of the elbow like the skin, where the living one stands clear of it: what
  // the sheet between tendon and forearm would lose in length there, its end gains by going on down its own line, at
  // most a cm)
  _between( ends, w, R0, P ) {
    for ( const q of ends ) if ( q.over.length && ! q.shift ) {
      q.shift = this._ride( q );
      if ( q.on ) continue;
      const far = this._heldBy( ends ) >= 0 ? ends.find( ( x ) => x.on ) : null;
      if ( far ) far.slide = [];
      q.shift.forEach( ( D, k ) => {
        const A = new THREE.Vector3( ...q.at[ k ] ), B = this._onBones( ends, this._sheetW( ends, A ), A, new THREE.Vector3() ), to = D.clone().add( A );
        D.copy( to ).sub( B );
        if ( ! far ) return;
        const now = new THREE.Vector3( ...far.at[ k ] ), line = now.clone().sub( A ), long = line.length();
        line.divideScalar( long );
        if ( far.M ) { now.applyMatrix4( far.M ); line.transformDirection( far.M ); }
        const v = now.sub( to ), a = v.dot( line ), more = long * long - v.lengthSq();
        far.slide[ k ] = line.multiplyScalar( more > 0 ? 0.01 * Math.tanh( ( Math.sqrt( a * a + more ) - a ) / 0.01 ) : 0 );
      } );
    }
    this._onBones( ends, w, R0, P );
    ends.forEach( ( q, i ) => { const by = q.on ? q.slide : q.shift; if ( by ) w.at[ i ].forEach( ( u, k ) => { if ( u ) P.addScaledVector( by[ k ], u * w.ends[ i ] ); } ); } );
    return P;
  }

  _onBones( ends, w, R0, P ) {
    if ( ! ends.some( ( q ) => q.on ) ) return P.copy( R0 );
    P.set( 0, 0, 0 );
    ends.forEach( ( q, i ) => {
      if ( ! q.on ) return;
      if ( q.over.length ) q.shift ||= this._ride( q );
      const X = _gl.copy( R0 );
      if ( q.M ) X.applyMatrix4( q.M );
      if ( q.over.length ) w.at[ i ].forEach( ( u, k ) => X.addScaledVector( q.shift[ k ], u ) );
      P.addScaledVector( X, w.bones[ i ] );
    } );
    return P;
  }

  // What lies under a sheet at rest: the bones and muscles within a cm, their points and places along their longer edges
  // (a tendon is long and thin: between two of its points a strap can lie on nothing but an edge). Looked at from points
  // on the sheet's under side, 4 mm apart and closer along its rim, where a tendon comes in steeply (nodes: the place,
  // the way out, which of the points under it may come up against it there, and how high they stand at rest: below it, or
  // in it where the sheet is fixed to its bone)
  _beneath( part ) {
    return this._knowsBeneath( part ) ? part._beneath : allNow( this._lookBeneath( part ) );
  }
  _knowsBeneath( part ) { const old = part._beneath; return old?.g === part.mesh.geometry && old.src.every( ( o ) => o.q.mesh?.geometry === o.g ); }
  * _lookBeneath( part ) {
    const g = part.mesh.geometry, rest = this._restOf( part ), nrm = this._restNormals( part ), b = part.def.bbox, pad = 0.018, STEP = 0.003;
    const src = [], pts = [], up = [], H = 0.006, hash = new Map(), key = ( x, y, z ) => ( Math.floor( x / H ) + 512 ) * 1048576 + ( Math.floor( y / H ) + 512 ) * 1024 + Math.floor( z / H ) + 512;
    const out = ( x, y, z ) => x < b.min[ 0 ] - pad || x > b.max[ 0 ] + pad || y < b.min[ 1 ] - pad || y > b.max[ 1 ] + pad || z < b.min[ 2 ] - pad || z > b.max[ 2 ] + pad;
    for ( const [ id, q ] of this.parts ) {
      if ( q === part || ! q.mesh || ! q.def.bbox || this.data.sheets[ id ] || ! ( isBone( q ) || q.def.layer === 'muscle' ) ) continue;
      if ( [ 0, 1, 2 ].some( ( k ) => q.def.bbox.min[ k ] > b.max[ k ] + pad || q.def.bbox.max[ k ] < b.min[ k ] - pad ) ) continue;
      const a = this._restOf( q ), nq = this._restNormals( q ), ix = q.mesh.geometry.index?.array, at = [], from = pts.length / 3;
      const put = ( i, j, u ) => {   // (the place u of the way from point i to point j)
        const x = a[ i ] + ( a[ j ] - a[ i ] ) * u, y = a[ i + 1 ] + ( a[ j + 1 ] - a[ i + 1 ] ) * u, z = a[ i + 2 ] + ( a[ j + 2 ] - a[ i + 2 ] ) * u;
        if ( out( x, y, z ) ) return;
        const c = key( x, y, z );
        ( hash.get( c ) || hash.set( c, [] ).get( c ) ).push( pts.length );
        at.push( [ i, j, u ] ); pts.push( x, y, z ); up.push( nq[ i ] + nq[ j ], nq[ i + 1 ] + nq[ j + 1 ], nq[ i + 2 ] + nq[ j + 2 ] );
      };
      yield;
      for ( let i = 0; i < a.length; i += 3 ) put( i, i, 0 );
      for ( let f = 0; ix && f < ix.length; f ++ ) {
        if ( f % 9000 === 0 ) yield;
        const i = ix[ f ] * 3, j = ix[ f % 3 < 2 ? f + 1 : f - 2 ] * 3;
        if ( i > j || out( a[ i ], a[ i + 1 ], a[ i + 2 ] ) && out( a[ j ], a[ j + 1 ], a[ j + 2 ] ) ) continue;   // (each edge once: its other side has it the other way round)
        const n = Math.ceil( Math.hypot( a[ i ] - a[ j ], a[ i + 1 ] - a[ j + 1 ], a[ i + 2 ] - a[ j + 2 ] ) / STEP );
        for ( let u = 1; u < n; u ++ ) put( i, j, u / n );
      }
      if ( at.length ) src.push( { id, q, g: q.mesh.geometry, at, from } );
    }
    // the under side: the points of the sheet whose nearest place of what lies there is on their inner side
    const N = new THREE.Vector3(), P = new THREE.Vector3(), lower = [];
    for ( let i = 0; i < rest.length; i += 3 ) {
      if ( i % 96 === 0 ) yield;
      P.fromArray( rest, i ); N.fromArray( nrm, i ).negate();
      let m = 0.012 * 0.012, side = 0;
      for ( let x = - 2; x <= 2; x ++ ) for ( let y = - 2; y <= 2; y ++ ) for ( let z = - 2; z <= 2; z ++ ) for ( const k of hash.get( key( P.x + x * H, P.y + y * H, P.z + z * H ) ) || [] ) {
        const dx = pts[ k ] - P.x, dy = pts[ k + 1 ] - P.y, dz = pts[ k + 2 ] - P.z, d = dx * dx + dy * dy + dz * dz;
        if ( d < m ) { m = d; side = dx * N.x + dy * N.y + dz * N.z; }
      }
      if ( side < 0 ) lower.push( { at: P.clone(), n: N.clone() } );   // (else the outer face, or its edge)
    }
    // the way out: that of the under side around a point (on its rim the point's own way leans inwards)
    const nodes = [], NEAR = 0.01, WAY = 0.005, RIM = 0.0025, IN = 0.004;
    let some = 0;
    for ( const l of lower ) {
      if ( ++ some % 64 === 0 ) yield;
      l.out = new THREE.Vector3();
      for ( const o of lower ) { const d = o.at.distanceToSquared( l.at ); if ( d < WAY * WAY ) l.out.add( o.n ); }
      l.out.normalize(); l.rim = l.out.dot( l.n ) < 0.9;
    }
    lower.sort( ( p, q ) => q.rim - p.rim );
    for ( const l of lower ) {
      const far = l.rim ? RIM : IN;
      if ( nodes.some( ( n ) => n.at.distanceToSquared( l.at ) < far * far ) ) continue;
      yield;
      const P = l.at, N = l.out, n = { at: P, out: N, near: [], high: - Infinity };
      for ( let k = 0; k < pts.length; k += 3 ) {
        const dx = pts[ k ] - P.x, dy = pts[ k + 1 ] - P.y, dz = pts[ k + 2 ] - P.z, h = dx * N.x + dy * N.y + dz * N.z;
        if ( h > 0.004 || h < - 0.016 ) continue;
        const side = dx * dx + dy * dy + dz * dz - h * h;
        n.high = Math.max( n.high, h - this._aside( side ) );
        if ( side < NEAR * NEAR && up[ k ] * N.x + up[ k + 1 ] * N.y + up[ k + 2 ] * N.z > 0 ) n.near.push( k );   // (a tendon slides along under it; its own under side never comes up first)
      }
      n.high = Math.max( n.high, - 0.00015 );
      nodes.push( n );
    }
    for ( const n of nodes ) n.by = row( this._nodesAt( nodes, n.at ) );
    // (only the points that lie under a node are kept, and moved in each picture)
    const used = new Map(), kept = [];
    for ( const n of nodes ) for ( const k of n.near ) used.set( k, 0 );
    for ( const s of src ) {
      const from = s.from, at = s.at;
      s.from = kept.length / 3; s.at = [];
      at.forEach( ( i, j ) => { const k = ( from + j ) * 3; if ( used.has( k ) ) { used.set( k, kept.length ); s.at.push( i ); kept.push( pts[ k ], pts[ k + 1 ], pts[ k + 2 ] ); } } );
    }
    for ( const n of nodes ) n.near = Int32Array.from( n.near, ( k ) => used.get( k ) );
    for ( const s of src ) s.at = Float64Array.from( s.at.flat() );   // (perf: point, point, how far between them, in one row)
    return ( part._beneath = { g, src, rest: Float32Array.from( kept ), now: Float32Array.from( kept ), nodes } );
  }

  // what counts less the further to the side of a node it lies (d2: that distance squared): nothing off within 2 mm, then
  // steeply more, so that a tendon that slides past a node lifts it bit by bit and not all at once
  _aside( d2 ) { return d2 < 0.002 * 0.002 ? 0 : ( Math.sqrt( d2 ) - 0.002 ) * 2; }

  // how far each of those nodes has to go out for what is under it now
  _clear( part, e ) {
    const { src, rest, now, nodes } = this._beneath( part ), P = new THREE.Vector3();
    // (perf, 2026-12-23: this runs for every strap in every picture, over thousands of points. What stands still is not gone
    // through again, and the rows of numbers are gone through by their places, with nothing made anew on the way)
    for ( const s of src ) {
      const { q, at, from } = s, o = this.plan.get( s.id ), M = o?.M?.elements;
      const p = ! o || isBone( q ) ? null : this.ahead ? this.ahead.get( s.id ) || this._restOf( q ) : q.mesh.geometry.getAttribute( 'position' ).array;   // (ahead: a pose that is worked out, not on screen)
      if ( ! p && ! M ) {
        if ( s.moved ) { now.set( rest.subarray( from * 3, from * 3 + at.length ), from * 3 ); s.moved = false; }
        continue;
      }
      s.moved = true;
      for ( let n = 0, k = from * 3; n < at.length; n += 3, k += 3 ) {
        let x = rest[ k ], y = rest[ k + 1 ], z = rest[ k + 2 ];
        if ( p ) { const i = at[ n ], j = at[ n + 1 ], u = at[ n + 2 ]; x = p[ i ] + ( p[ j ] - p[ i ] ) * u; y = p[ i + 1 ] + ( p[ j + 1 ] - p[ i + 1 ] ) * u; z = p[ i + 2 ] + ( p[ j + 2 ] - p[ i + 2 ] ) * u; }
        if ( M ) { const X = M[ 0 ] * x + M[ 4 ] * y + M[ 8 ] * z + M[ 12 ], Y = M[ 1 ] * x + M[ 5 ] * y + M[ 9 ] * z + M[ 13 ]; z = M[ 2 ] * x + M[ 6 ] * y + M[ 10 ] * z + M[ 14 ]; x = X; y = Y; }
        now[ k ] = x; now[ k + 1 ] = y; now[ k + 2 ] = z;
      }
    }
    const turns = e.sheet.map( ( q ) => ( q.on && q.M ? new THREE.Matrix3().setFromMatrix4( q.M ) : null ) );
    const state = nodes.map( ( n ) => {
      const w = n.w ||= this._sheetW( e.sheet, n.at ), out = new THREE.Vector3(), at = this._between( e.sheet, w, n.at, new THREE.Vector3() );
      e.sheet.forEach( ( q, i ) => { if ( ! q.on ) return; P.copy( n.out ); if ( turns[ i ] ) P.applyMatrix3( turns[ i ] ); out.addScaledVector( P, w.bones[ i ] ); } );
      return { at, out: out.normalize(), far: 0 };
    } );
    const need = nodes.map( ( n, k ) => {
      const s = state[ k ], ax = s.at.x, ay = s.at.y, az = s.at.z, ox = s.out.x, oy = s.out.y, oz = s.out.z, near = n.near;
      let high = n.high;
      for ( let j = 0; j < near.length; j ++ ) {
        const i = near[ j ], dx = now[ i ] - ax, dy = now[ i + 1 ] - ay, dz = now[ i + 2 ] - az, h = dx * ox + dy * oy + dz * oz;
        if ( h > high ) high = Math.max( high, h - this._aside( dx * dx + dy * dy + dz * dz - h * h ) );
      }
      return ( s.far = high - n.high );
    } );
    // (between them the lifts run into one another, which takes the top off a narrow one: raised until it stands)
    for ( let go = 0; go < 4; go ++ ) for ( let k = 0; k < nodes.length; k ++ ) {
      const by = nodes[ k ].by;
      let a = 0;
      for ( let j = 0; j < by.length; j += 2 ) a += by[ j + 1 ] * state[ by[ j ] ].far;
      state[ k ].far += Math.max( 0, need[ k ] - a );
    }
    return state.map( ( s ) => s.out.multiplyScalar( s.far ) );
  }

  // A thin tendon over a bone that its far end slides along (2026-12-22: the quadriceps tendon over the lower end of the
  // femur). Between the bone it lies on and the one that draws it, its points go straight; round the bent knee that is
  // through the condyle. So it is kept off the bone: as high above it as at rest, at most 3 mm (the joint's capsule lies in
  // between). Looked at from points on its under side, as a sheet is, and its whole thickness lifted there
  _above( part, e, R0, P ) {
    const { on, out, flat } = e.above, vx = this._vx, ix = vx && this._ix( part, vx );
    if ( ! out ) return P;   // (nothing to lift)
    if ( ix && ix.over !== on ) { ix.over = on; ix.above = new Array( vx.n ); }
    let by = ix?.above[ vx.i ];
    if ( ! by ) {
      // (a muscle that rides is thicker than its tendon: lifted whole up to 15 mm from its under side, from there less, from 25 mm not)
      let l = this._nodesAt( on.nodes, R0, on.by ? 0.025 : 0.012 * on.wide, on.wide );
      if ( on.by && l.length ) { const f = 1 - smooth( 0.015, 0.025, Math.sqrt( l.reduce( ( m, [ k ] ) => Math.min( m, R0.distanceToSquared( on.nodes[ k ].at ) ), Infinity ) ) ); l = l.map( ( [ k, u ] ) => [ k, u * f ] ); }
      by = pairs( l );
      if ( ix ) ix.above[ vx.i ] = by;
    }
    let x = 0, y = 0, z = 0;
    for ( let j = 0; j < by.length; j += 2 ) { const k = by[ j ] * 3, u = by[ j + 1 ]; x += flat[ k ] * u; y += flat[ k + 1 ] * u; z += flat[ k + 2 ] * u; }
    P.x += x; P.y += y; P.z += z;
    return P;
  }

  // the points on a tendon's under side, 4 mm apart (the lighter models, whose own points lie further apart: 6 and 8 mm), that
  // look at the bone and that other bones draw along: the shares of the bones there, and how high it lies over the bone at rest
  // (rides: of a muscle that rides on such a tendon, those the tendon takes along)
  * _under( part, bone, bones, rides = null ) {
    const g = part.mesh.geometry, q = this.parts.get( bone ), b = q.mesh.geometry, old = part._over, by = rides?.on || null;
    if ( old?.g === g && old.b === b && old.bones === bones && old.by === by ) return old;
    const rest = this._restOf( part ), nrm = this._restNormals( part ), R0 = new THREE.Vector3(), n = new THREE.Vector3(), nodes = [], me = bones.findIndex( ( o ) => o.id === bone );
    const wide = { medium: 1.5, low: 2 }[ this.v.level ] || 1, apart = 0.004 * wide;
    const on = { g, b, bones, by, nodes, wide, wall: wallOf( this.data.walls?.[ bone ] ), _hard: [ { lo: q.def.bbox.min, hi: q.def.bbox.max, tree: b.boundsTree || ( b._hardTree ||= new MeshBVH( b, { indirect: true } ) ), N: b.getAttribute( 'normal' ).array, P: this._restOf( q ), T: b.index.array } ] };
    for ( let i = 0; i < rest.length; i += 3 ) {
      if ( i % 192 === 0 ) { if ( i ) yield; this._vx = null; }
      R0.fromArray( rest, i );
      if ( nodes.some( ( o ) => o.at.distanceToSquared( R0 ) < apart * apart ) ) continue;
      const ride = rides ? this._rideAt( part, rides, R0 ) : null;
      if ( rides && ! ride ) continue;
      const h = this._height( on, R0, n, 0.02 );
      if ( h < 0.02 && n.x * nrm[ i ] + n.y * nrm[ i + 1 ] + n.z * nrm[ i + 2 ] < - 0.5 ) nodes.push( { at: R0.clone(), high: Math.min( h, 0.003 ), w: bones.length ? this._skinWeights( part, bones, R0 ) : NONE, ride, seen: [ null, null ] } );
    }
    for ( const o of nodes ) { o.by = row( this._nodesAt( nodes, o.at, 0.012 * wide, wide ) ); o.still = ! o.ride && o.w.every( ( [ i, u ] ) => i === me || u < 0.005 ); }
    return ( part._over = on );
  }

  // how far each of them goes out now (between them the lifts run into one another: raised until each stands, see _clear)
  * _lifts( part, e, bone, M ) {
    const was = this._vx, X = new THREE.Vector3(), P = new THREE.Vector3(), n = new THREE.Vector3(), back = M && M.clone().invert();
    const on = yield* this._under( part, bone, e.skin?.bones || NONE, e.rides ), Ms = on.bones.map( ( b ) => e.skin.M.get( b.id ) );
    this._vx = was;
    let any = false;
    const out = on.nodes.map( ( o ) => {
      if ( o.still ) return null;
      if ( o.w.length ) { P.set( 0, 0, 0 ); for ( const [ i, u ] of o.w ) { X.copy( o.at ); if ( Ms[ i ] ) X.applyMatrix4( Ms[ i ] ); P.addScaledVector( X, u ); } } else P.copy( o.at );
      if ( o.ride ) this._rideBy( e.rides, o.ride, o.at, P );
      if ( back ) P.applyMatrix4( back );
      const high = this._high( on, o, 0, P );
      let far = high - this._seen( on, o, 0, P, n, high );
      if ( ! ( far > 0 ) ) return null;
      any = true; far /= this._wayOut( on, o, 0, P, n );
      return { n: ( M ? n.transformDirection( M ) : n ).clone(), far, need: far, at: e.rides && P.clone() };
    } );
    if ( ! any ) return { on, out: null };
    for ( let go = 0; go < 4; go ++ ) on.nodes.forEach( ( o, k ) => {
      if ( ! out[ k ] ) return;
      const by = o.by;
      let a = 0;
      for ( let j = 0; j < by.length; j += 2 ) { const q = out[ by[ j ] ]; if ( q ) a += by[ j + 1 ] * q.far; }
      out[ k ].far += Math.max( 0, out[ k ].need - a );
    } );
    const lifts = out.map( ( o ) => o && o.n.clone().multiplyScalar( o.far ) );
    if ( ! e.rides ) return { on, out: lifts, flat: flatOf( lifts ) };
    // (2026-12-23) a muscle that rides goes far, over a bone that widens under it (the vastus medialis over the medial condyle,
    // lifts of up to 14 mm): the ways out of neighbouring points differ, and one lifted by their mean still lay up to 3.5 mm in
    // the bone. Looked at once more, from where the lifts take each, and what is still lacking shared out in the same way
    const more = on.nodes.map( ( o, k ) => {
      if ( ! out[ k ] ) return null;
      P.copy( out[ k ].at );
      if ( M ) P.applyMatrix4( M );
      for ( let j = 0; j < o.by.length; j += 2 ) { const l = lifts[ o.by[ j ] ]; if ( l ) P.addScaledVector( l, o.by[ j + 1 ] ); }
      if ( back ) P.applyMatrix4( back );
      const high = this._high( on, o, 1, P );
      let far = high - this._seen( on, o, 1, P, n, high );
      if ( ! ( far > 0.0003 ) ) return null;
      far = Math.min( far, 2 * ( far - 0.0003 ) ) / this._wayOut( on, o, 1, P, n );   // (from nothing on, or it would jump by the 0.3 mm)
      return { n: ( M ? n.transformDirection( M ) : n ).clone(), far, need: far };
    } );
    for ( let go = 0; go < 4; go ++ ) on.nodes.forEach( ( o, k ) => {
      if ( ! more[ k ] ) return;
      X.set( 0, 0, 0 );
      for ( let j = 0; j < o.by.length; j += 2 ) { const q = more[ o.by[ j ] ]; if ( q ) X.addScaledVector( q.n, o.by[ j + 1 ] * q.far ); }
      more[ k ].far += Math.max( 0, more[ k ].need - X.dot( more[ k ].n ) );
    } );
    more.forEach( ( m, k ) => { if ( m ) lifts[ k ].addScaledVector( m.n, m.far ); } );
    return { on, out: lifts, flat: flatOf( lifts ) };
  }

  // the way out of the bone at P (into n). Deep in a bone the nearest face changes from one moment to the next where two sides
  // of it are as near: in the bending knee the edges of the quadriceps tendon and of the vasti twitched by 2 to 4 mm whenever a
  // node in the condyle went past such a place (2026-12-29). So the ways out at the eight corners of a cube of 4 mm around it are
  // taken together, each by how near it is, and between two sides it goes out between them. (perf) Each corner is looked at once and
  // each cube put together once; a node that is still in the same one (i: on the first or the second look of _lifts) has it at hand.
  // Returns how much of a step along that way counts as one straight out
  _wayOut( on, o, i, P, n ) {
    const x = P.x / CUBE, y = P.y / CUBE, z = P.z / CUBE, a = Math.floor( x ), b = Math.floor( y ), c = Math.floor( z ), k = cubeAt( a, b, c );
    let cube = ( o.cube ||= [ null, null ] )[ i ];
    if ( cube?.k !== k ) {
      const cubes = ( on.cubes ||= new Map() ), corners = ( on.corners ||= new Map() );
      cube = cubes.get( k );
      if ( ! cube ) {
        cubes.set( k, cube = { k, ways: new Float64Array( 24 ) } );
        for ( let j = 0; j < 8; j ++ ) {
          const p = a + ( j & 1 ), q = b + ( j >> 1 & 1 ), r = c + ( j >> 2 ), at = cubeAt( p, q, r );
          let way = corners.get( at );
          if ( ! way ) { this._height( on, _w1.set( p * CUBE, q * CUBE, r * CUBE ), way = new THREE.Vector3(), 0.03 ); corners.set( at, way ); }
          way.toArray( cube.ways, 3 * j );
        }
      }
      o.cube[ i ] = cube;
    }
    const w = cube.ways, u = x - a, v = y - b, s = z - c, nx = among( w, 0, 3, u, v, s ), ny = among( w, 1, 3, u, v, s ), nz = among( w, 2, 3, u, v, s ), l = Math.hypot( nx, ny, nz );
    if ( l > 0.01 ) n.set( nx / l, ny / l, nz / l );
    return Math.max( 0.5, l );
  }

  // how high over the bone a lift node is kept at the place P: as high as at rest, at most 3 mm. Where the joint's capsule and its
  // bands stand higher than that (data.walls) it goes over them: over the condyle of the bent knee the tip of the vastus medialis
  // went under the band beside the kneecap (2026-12-29). At its place at rest a node may lie in the wall a little, so the wall
  // counts the more the further the node has come from there, all of it from 12 mm on, and nothing jumps as a movement begins
  _high( on, o, i, P ) {
    const W = on.wall;
    if ( ! W || P.x < W.lo[ 0 ] || P.x > W.hi[ 0 ] || P.y < W.lo[ 1 ] || P.y > W.hi[ 1 ] || P.z < W.lo[ 2 ] || P.z > W.hi[ 2 ] ) return o.high;
    const x = P.x / CUBE, y = P.y / CUBE, z = P.z / CUBE, a = Math.floor( x ), b = Math.floor( y ), c = Math.floor( z ), k = cubeAt( a, b, c );
    let cube = ( o.wall ||= [ null, null ] )[ i ];
    if ( cube?.k !== k ) {
      cube = W.cubes.get( k );
      if ( ! cube ) {
        W.cubes.set( k, cube = { k, high: new Float64Array( 8 ) } );
        for ( let j = 0; j < 8; j ++ ) {
          const p = a + ( j & 1 ), q = b + ( j >> 1 & 1 ), r = c + ( j >> 2 ), at = cubeAt( p, q, r );
          let h = W.corners.get( at );
          if ( h === undefined ) W.corners.set( at, h = wallAt( W, p * CUBE, q * CUBE, r * CUBE ) );
          cube.high[ j ] = h;
        }
      }
      o.wall[ i ] = cube;
    }
    const h = among( cube.high, 0, 1, x - a, y - b, z - c );
    return h > o.high ? o.high + ( h - o.high ) * smooth( 0, 0.012, P.distanceTo( o.at ) ) : o.high;
  }

  // a lift node's height over the bone at the place P, and the way out from there (into n), looked for 2 cm deep (one that had
  // gone more than 3 mm into the bone counted as clear of it). (perf) Looked for only as far off as the bone can be: no
  // further than it was where the node was looked at last (i: on the first or the second look of _lifts), and the way gone
  // since; and not at all while that still leaves it clear of the bone (then: a height it has at least, n as it was)
  _seen( on, o, i, P, n, high ) {
    const s = o.seen[ i ] || ( o.seen[ i ] = new Float64Array( 4 ).fill( NaN ) );
    let far = 0.02;
    if ( s[ 3 ] === s[ 3 ] ) {
      const d = Math.sqrt( ( P.x - s[ 0 ] ) ** 2 + ( P.y - s[ 1 ] ) ** 2 + ( P.z - s[ 2 ] ) ** 2 );
      if ( s[ 3 ] - d > high ) return s[ 3 ] - d;
      far = Math.min( far, Math.abs( s[ 3 ] ) + d + 0.0001 );
    }
    const h = this._height( on, P, n, far );
    s[ 0 ] = P.x; s[ 1 ] = P.y; s[ 2 ] = P.z; s[ 3 ] = h;
    return h;
  }

  // how far the muscles an end lies on go, at each of its points, beyond what its bone does
  _ride( q ) {
    const was = this._vx, R = new THREE.Vector3(), P = new THREE.Vector3(), all = q.over.map( ( m ) => { const part = this.parts.get( m ); return { part, e: this.plan.get( m ), rest: this._restOf( part ) }; } );
    const out = q.at.map( ( a ) => {
      const A = new THREE.Vector3( ...a ), D = new THREE.Vector3(), near = [];
      for ( const o of all ) for ( let i = 0; i < o.rest.length / 3; i ++ ) {
        const d = ( o.rest[ i * 3 ] - a[ 0 ] ) ** 2 + ( o.rest[ i * 3 + 1 ] - a[ 1 ] ) ** 2 + ( o.rest[ i * 3 + 2 ] - a[ 2 ] ) ** 2;
        if ( near.length < 6 || d < near[ 5 ].d ) { near.push( { d, o, i } ); near.sort( ( x, y ) => x.d - y.d ); near.length = Math.min( near.length, 6 ); }
      }
      let sum = 0;
      for ( const { d, o, i } of near ) {
        const u = 1 / Math.max( d, 1e-7 );
        sum += u;
        if ( ! o.e ) continue;
        this._vx = { g: o.part.mesh.geometry, n: o.rest.length / 3, i, part: null, ix: null };
        this._bendPoint( o.part, o.e, R.fromArray( o.rest, i * 3 ), P );
        if ( o.e.M ) P.applyMatrix4( o.e.M );
        D.addScaledVector( P.sub( R ), u );
      }
      D.divideScalar( sum );
      return q.M ? D.sub( _v1.copy( A ).applyMatrix4( q.M ) ).add( A ) : D;
    } );
    this._vx = was;
    return out;
  }

  // the plan at the full action, only to read from (whatever stands now, also on the way to a Play's start, stays)
  _planFull() {
    const lead = this.lead;
    this.lead = 1;
    const plan = this._plan( this.far );
    this.lead = lead;
    return plan;
  }

  // how much of a contraction is done at t: {from, to} (else 0 .. 1; below 0: longer than at rest, the lid's lifter with
  // the eye closed). A Play that starts away from rest eases there first (lead)
  _share( c, t ) { return ( ( c.from ?? 0 ) + ( ( c.to ?? 1 ) - ( c.from ?? 0 ) ) * t ) * this.lead; }
  // where the Play is furthest from rest: at its end, or (the eye closed, then opened) at its start
  get far() { const c = this.contracts[ 0 ]; return c && Math.abs( c.from ?? 0 ) > Math.abs( c.to ?? 1 ) ? 0 : 1; }

  // The joins at t: how far each place goes, and what each part there still lacks to go as far.
  * _pull( plan, t, get ) {
    const was = this.plan;
    this.plan = plan;   // (a point on a bent cartilage asks for the cartilage's own plan; so again after every rest)
    // where a part, moved as the plan has it so far, takes a point of the place
    const own = ( id, J ) => { const e = plan.get( id ), P = new THREE.Vector3().copy( J ); if ( ! e ) return P; this._bendOwn( this.parts.get( id ), e, J, P ); if ( e.pull ) this._pulls( this.parts.get( id ), e, J, P ); return e.M ? P.applyMatrix4( e.M ) : P; };
    for ( const j of this.chain ) for ( const [ id, o ] of j.parts ) {
      const c = j.lead.includes( id ) && plan.get( id )?.contract;
      if ( c ) ( c.joins ||= [] ).push( { key: j.id, at: j.at, ...this._hold( j, id, o, j.at[ j.at.length >> 1 ] ) } );
    }
    const ring = ( id ) => this.acting.has( id ) && !! plan.get( id )?.contract?.c.slit;
    for ( const j of this.chain ) {
      yield; this.plan = plan;
      const mid = j.at[ j.at.length >> 1 ];
      // each point of the place goes with those who pull; two that pull together do not add up past the stronger one.
      // With nobody pulling, it settles between its parts (each an equal spring)
      const ends = j.between && this.motions.length && this.parts.has( j.between[ 0 ] ) ? j.between.map( ( b ) => plan.get( b )?.M ) : null;
      const to = j.at.map( ( J, i ) => {
        const D = new THREE.Vector3(); let most = 0;
        if ( ends ) {
          const s = i / ( j.at.length - 1 ), [ A, B ] = ends.map( ( M ) => ( M ? J.clone().applyMatrix4( M ) : J.clone() ) );
          return A.lerp( B, smooth( 0, 1, s ) );
        }
        const from = j.lead.length ? j.lead : j.parts.map( ( [ p ] ) => p );
        for ( const id of from ) {
          const c = plan.get( id )?.contract?.c, mv = j.move[ id ], d = new THREE.Vector3(), done = c ? this._share( c, t ) : t;
          if ( mv && this.acting.has( id ) ) d.set( ...( Array.isArray( mv[ 0 ] ) ? mv[ i ] : mv ) ).multiplyScalar( done );
          else if ( c && ! c.slit && this.acting.has( id ) ) {
            d.set( ...c.fixed ).sub( J );
            if ( ! c.radial ) { const ax = _v1.set( ...( c.axis || this._axisFrom( this.parts.get( id ), _v2.set( ...c.fixed ) ) ) ).normalize(); d.copy( ax.multiplyScalar( d.dot( ax ) ) ); }
            d.multiplyScalar( ( c.amount ?? 0.2 ) * done );
          } else d.copy( own( id, J ) ).sub( J );
          D.add( d ); most = Math.max( most, d.length() );
        }
        if ( ! j.lead.length ) D.multiplyScalar( 1 / from.length );
        else if ( D.length() > most ) D.setLength( most );
        return D.add( J );
      } );
      const add = [], c0 = this.contracts[ 0 ];
      for ( const [ id, o ] of j.parts ) {
        if ( o.reach === 0 ) continue;   // (it pulls here, but is not pulled along)
        if ( ring( id ) && j.lead.length && j.lead.every( ring ) ) continue;   // (each half of the lips closes by itself: pulled by the other half too, the middle went twice as far)
        yield; this.plan = plan;
        const e = plan.get( id ), back = e?.M ? e.M.clone().invert() : null;
        const by = j.at.map( ( J, i ) => { const at = own( id, J ), T = to[ i ].clone().sub( at ); return back ? T.transformDirection( back ).multiplyScalar( to[ i ].distanceTo( at ) ) : T; } );
        if ( by.every( ( d ) => d.length() < 1e-6 ) ) continue;
        add.push( [ id, { key: j.id, led: j.lead.length > 0 && ! ends, at: j.at, by, ...this._hold( j, id, o, mid ) } ] );
      }
      if ( j.lead.length && ! this.motions.length ) for ( const [ id, o ] of j.parts ) if ( o.reach !== 0 && o.glide !== false ) get( id ).glide = c0 ? Math.abs( this._share( c0, t ) ) / Math.max( Math.abs( c0.from ?? 0 ), Math.abs( c0.to ?? 1 ) ) : t;   // (the bones stay: over them)
      // (all of them found before any is added: they share the place)
      for ( const [ id, q ] of add ) { const e = get( id ); ( e.pull ||= [] ).push( q ); }
    }
    this.plan = was;
  }

  // what keeps a part from going along whole: its own fixed end, or the distance at which the pull is no longer felt
  _hold( j, id, o, mid ) {
    const cache = ( this._holds ||= new Map() ), key = j.id + '|' + id, core = o.core ?? JOIN_CORE;
    let h = cache.get( key );
    if ( h ) return h;
    const c = ( this.data.muscles?.[ id ] || [] ).map( ( m ) => this.data.motions?.[ m ] ).find( ( m ) => m?.kind === 'contract' && ! m.radial );
    const fixed = o.fixed || ( o.reach == null && c?.fixed );
    if ( fixed ) h = { fixed: ( typeof fixed[ 0 ] === 'number' ? [ fixed ] : fixed ).map( ( p ) => new THREE.Vector3( ...p ) ), mid, core };
    else {
      // to its far end; a ring of two halves (the lips) as one, or the halves would part at the midline
      let far = o.reach;
      if ( far == null ) {
        const twin = id.replace( /_([rl])$/, ( m, x ) => ( x === 'r' ? '_l' : '_r' ) );
        far = 0;
        for ( const p of twin !== id && j.parts.some( ( [ q ] ) => q === twin ) ? [ id, twin ] : [ id ] ) { const a = this._restOf( this.parts.get( p ) ); for ( let i = 0; i < a.length; i += 3 ) far = Math.max( far, Math.hypot( a[ i ] - mid.x, a[ i + 1 ] - mid.y, a[ i + 2 ] - mid.z ) ); }
      }
      h = { reach: far, mid, core };
    }
    if ( o.on ) h.on = this._skinBones( this.parts.get( id ) ).filter( ( b ) => o.on === true || o.on.includes( b.id ) );
    cache.set( key, h );
    return h;
  }

  // a resting point's share of a pull (0 at the end that stays .. 1 at the place) and the nearest spot of the place
  // (its line's stretch and how far along it), kept by the point's index as the other weights are
  _pullAt( part, q, R0, out ) {
    const vx = this._vx, ix = vx && this._ix( part, vx );
    let a = null;
    if ( ix ) { const all = ix.pull ||= new Map(); a = all.get( q.key ); if ( ! a ) all.set( q.key, a = new Float32Array( vx.n * 2 ).fill( -1 ) ); if ( a[ vx.i * 2 ] >= 0 ) { out.w = a[ vx.i * 2 ]; out.s = a[ vx.i * 2 + 1 ]; return out; } }
    let best = Infinity, s = 0;
    const onto = ( line, near ) => {   // (the nearest spot of a line of points)
      best = Infinity;
      for ( let k = 0; k < Math.max( 1, line.length - 1 ); k ++ ) {
        const A = line[ k ], B = line[ k + 1 ] || A, L = _v2.copy( B ).sub( A ), n = L.lengthSq();
        const u = n > 0 ? Math.min( 1, Math.max( 0, _v3.copy( R0 ).sub( A ).dot( L ) / n ) ) : 0, x = _v3.copy( A ).addScaledVector( L, u ), d = x.distanceTo( R0 );
        if ( d < best ) { best = d; s = k + Math.min( u, 0.9999 ); near.copy( x ); }
      }
      return near;
    };
    const held = q.fixed && onto( q.fixed, _v4 ), near = onto( q.at, _v1 );
    let w;
    if ( held ) { const L = _v2.copy( near ).sub( held ), n = L.length(); w = n > q.core ? _v3.copy( R0 ).sub( held ).dot( L ) / ( n * ( n - q.core ) ) : 0; }
    else w = q.reach > q.core ? 1 - ( best - q.core ) / ( q.reach - q.core ) : 0;
    // (what lies on a bone stays on it, within 2.5 mm as in _skinWeights; from there it goes more and more)
    if ( w > 0 && q.on?.length ) { let d = 1; for ( const b of q.on ) d = this._nearest( b, R0.x, R0.y, R0.z, d ); w = Math.min( 1, w ) * smooth( 0.0025, 0.0025 + ( q.fixed ? 0.01 : ( q.reach - q.core ) / 2 ), Math.sqrt( d ) ); }
    out.w = Math.min( 1, Math.max( 0, w ) ); out.s = s;
    if ( a ) { a[ vx.i * 2 ] = out.w; a[ vx.i * 2 + 1 ] = s; }
    return out;
  }

  // (2026-12-22, the person: "muscles are still clipping through bones", "clipping each other") a muscle's own middle
  // line. It swelled round a line along the longest side of its box, straight up and down: a slanting muscle was
  // shifted sideways into its neighbours. Now: the long axis of its shape (from its surface), cut into slices, each
  // with its middle (m1, m2), the turn of its wide way (th) and half its thickness (thin).
  _middle( part ) {
    if ( part._middle ) return part._middle;
    const a = this._restOf( part ), ix = part.mesh.geometry.index?.array, n = ix ? ix.length : a.length / 3, T = [], c = [ 0, 0, 0 ];
    let W = 0, V = 0;
    for ( let i = 0; i < n; i += 3 ) {   // the triangles' middles, weighed by their areas
      const A = 3 * ( ix ? ix[ i ] : i ), B = 3 * ( ix ? ix[ i + 1 ] : i + 1 ), C = 3 * ( ix ? ix[ i + 2 ] : i + 2 );
      const ux = a[ B ] - a[ A ], uy = a[ B + 1 ] - a[ A + 1 ], uz = a[ B + 2 ] - a[ A + 2 ], vx = a[ C ] - a[ A ], vy = a[ C + 1 ] - a[ A + 1 ], vz = a[ C + 2 ] - a[ A + 2 ];
      const w = Math.hypot( uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx ) / 2;
      const m = [ 0, 1, 2 ].map( ( k ) => ( a[ A + k ] + a[ B + k ] + a[ C + k ] ) / 3 );
      T.push( [ m, w ] ); W += w;
      V += ( a[ A ] * ( a[ B + 1 ] * a[ C + 2 ] - a[ B + 2 ] * a[ C + 1 ] ) + a[ A + 1 ] * ( a[ B + 2 ] * a[ C ] - a[ B ] * a[ C + 2 ] ) + a[ A + 2 ] * ( a[ B ] * a[ C + 1 ] - a[ B + 1 ] * a[ C ] ) ) / 6;
      for ( let k = 0; k < 3; k ++ ) c[ k ] += m[ k ] * w;
    }
    for ( let k = 0; k < 3; k ++ ) c[ k ] /= W || 1;
    const dot = ( u, v ) => u[ 0 ] * v[ 0 ] + u[ 1 ] * v[ 1 ] + u[ 2 ] * v[ 2 ], unit = ( u ) => { const l = Math.hypot( ...u ) || 1; return u.map( ( x ) => x / l ); };
    const cross = ( u, v ) => [ u[ 1 ] * v[ 2 ] - u[ 2 ] * v[ 1 ], u[ 2 ] * v[ 0 ] - u[ 0 ] * v[ 2 ], u[ 0 ] * v[ 1 ] - u[ 1 ] * v[ 0 ] ];
    const from = ( p ) => [ p[ 0 ] - c[ 0 ], p[ 1 ] - c[ 1 ], p[ 2 ] - c[ 2 ] ];
    const S = [ [ 0, 0, 0 ], [ 0, 0, 0 ], [ 0, 0, 0 ] ];
    for ( const [ m, w ] of T ) { const r = from( m ); for ( let k = 0; k < 3; k ++ ) for ( let l = 0; l < 3; l ++ ) S[ k ][ l ] += w * r[ k ] * r[ l ]; }
    let d = unit( [ 0.3, 1, 0.2 ] );
    for ( let k = 0; k < 60; k ++ ) d = unit( S.map( ( row ) => dot( row, d ) ) );
    const e1 = unit( cross( d, Math.abs( d[ 0 ] ) < 0.8 ? [ 1, 0, 0 ] : [ 0, 1, 0 ] ) ), e2 = cross( d, e1 );
    let lo = Infinity, hi = - Infinity;
    for ( let i = 0; i < a.length; i += 3 ) { const s = dot( from( [ a[ i ], a[ i + 1 ], a[ i + 2 ] ] ), d ); lo = Math.min( lo, s ); hi = Math.max( hi, s ); }
    for ( let k = 0; k < 3; k ++ ) c[ k ] += d[ k ] * ( lo + hi ) / 2;
    const half = Math.max( 1e-6, ( hi - lo ) / 2 ), N = 24, slices = Array.from( { length: N }, () => new Float64Array( 6 ) );
    for ( const [ m, w ] of T ) {
      const r = from( m ), p = dot( r, e1 ), q = dot( r, e2 ), b = slices[ Math.min( N - 1, Math.max( 0, Math.floor( ( dot( r, d ) + half ) / ( 2 * half ) * N ) ) ) ];
      b[ 0 ] += w; b[ 1 ] += w * p; b[ 2 ] += w * q; b[ 3 ] += w * p * p; b[ 4 ] += w * p * q; b[ 5 ] += w * q * q;
    }
    // (2026-12-22) deep: how thick it is at most, from its volume and its surface: a round belly's radius and a half, a sheet's
    // half thickness and a half. A sheet that lies round the trunk has edges far from its middle line; stretched, it drew them
    // in by a share of that: the internal oblique's front edge came 30 mm off the linea alba
    const L = { c, d, e1, e2, half, N, m1: [], m2: [], th: [], thin: [], deep: 3 * Math.abs( V ) / ( W || 1 ) };
    let was = 0;
    for ( let i = 0; i < N; i ++ ) {   // (each slice together with the two on either side, so the line runs smoothly)
      const r = new Float64Array( 6 );
      for ( let k = - 2; k <= 2; k ++ ) if ( slices[ i + k ] ) for ( let l = 0; l < 6; l ++ ) r[ l ] += slices[ i + k ][ l ] * ( 3 - Math.abs( k ) );
      const w = r[ 0 ] || 1e-12, p = r[ 1 ] / w, q = r[ 2 ] / w, pp = r[ 3 ] / w - p * p, pq = r[ 4 ] / w - p * q, qq = r[ 5 ] / w - q * q;
      let th = 0.5 * Math.atan2( 2 * pq, pp - qq );
      while ( th - was > Math.PI / 2 ) th -= Math.PI;
      while ( was - th > Math.PI / 2 ) th += Math.PI;
      was = th;
      L.m1.push( p ); L.m2.push( q ); L.th.push( th );
      L.thin.push( Math.sqrt( 2 * Math.max( 0, ( pp + qq ) / 2 - Math.hypot( ( pp - qq ) / 2, pq ) ) ) );   // (a round belly: its radius)
    }
    L.mid = [ ...L.thin ].sort( ( a, b ) => a - b )[ N / 2 ];
    return ( part._middle = L );
  }

  // one resting point of a part to where it is drawn now, before its whole turn (the mesh's matrix)
  _bendPoint( part, e, R0, P ) {
    if ( e.drape ) return e.drape.point( part.def.id, this._vx, R0, P );
    if ( e.sheet ) return this._onSheet( part, e, R0, P );
    this._bendOwn( part, e, R0, P );
    if ( e.pull ) this._pulls( part, e, R0, P );
    if ( e.glide ) P.addScaledVector( this._glide( part, R0 ), e.glide );
    return P;
  }

  // the pulls of others on a resting point, added to P
  _pulls( part, e, R0, P ) {
    for ( const q of e.pull ) {
      const { w, s } = this._pullAt( part, q, R0, _pw );
      if ( ! ( w > 0 ) ) continue;
      const k = Math.floor( s ), u = s - k;
      P.addScaledVector( q.by[ k ], w * ( q.by[ k + 1 ] ? 1 - u : 1 ) );
      if ( q.by[ k + 1 ] ) P.addScaledVector( q.by[ k + 1 ], w * u );
    }
    return P;
  }

  // What is pulled slides over the bones and the teeth under it (a lip drawn aside goes round the row of teeth, not
  // through it; a muscle that lies over others slides over them too: a contraction's "over"). How far a resting point
  // ends up from where it would be without them, at the full action (on the way there: its share); worked out once for
  // each point. First the way of all the parts there, evened out over about 4 mm (muscles that touch stay together),
  // then what a thin one still needs over a bump of the bone under it.
  _glide( part, R0 ) {
    const vx = this._vx;
    let a = null;
    if ( vx ) {
      const all = this._glides ||= new WeakMap();
      a = all.get( vx.g );
      if ( ! a ) all.set( vx.g, a = new Float32Array( vx.n * 3 ).fill( NaN ) );
      if ( ! Number.isNaN( a[ vx.i * 3 ] ) ) return _gl.fromArray( a, vx.i * 3 );
    }
    const e = this._full?.get( part.def.id );
    if ( e?.glide && this._own( part, e, R0, _gp ).distanceTo( R0 ) > 0.0003 ) this._lift( part, e, R0, this._glideAt( R0, _gl ) );
    else _gl.set( 0, 0, 0 );
    if ( a ) _gl.toArray( a, vx.i * 3 );
    return _gl;
  }
  _own( part, e, R0, P ) { this._bendOwn( part, e, R0, P ); if ( e.pull ) this._pulls( part, e, R0, P ); return P; }

  // One resting point led along its way in steps of about 1.5 mm: where it would come closer to the bone than it lies
  // at rest it is pushed straight out again, so it goes round an edge as it would in life.
  _slide( part, e, R0, out ) {
    const D = this._own( part, e, R0, _s1 ).sub( R0 ), way = D.length();
    out.set( 0, 0, 0 );
    if ( way <= 0.0003 ) return out;
    let h = this._height( part, R0, _v1, GLIDE );
    if ( h >= GLIDE ) return out;
    const fade = 1 - smooth( 0.007, GLIDE, h ), c = e.contract?.c;
    if ( c?.over && h > 0.002 ) h = 0.002 + ( h - 0.002 ) * 0.4;   // (a wide sheet spans the grooves between the muscles under it: over the next belly it comes closer)
    const shut = c?.slit ? _s3.copy( D ).normalize() : null;       // (the edges of the lips and the eyelids go out, never back open)
    const X = _s2.copy( R0 ), n = Math.min( 10, Math.ceil( way / 0.0015 ) ), far = Math.max( Math.abs( h ), 0.004 ) + 0.003;
    for ( let k = 1; k <= n; k ++ ) {
      X.addScaledVector( D, 1 / n );
      X.lerp( _v3.copy( D ).multiplyScalar( k / n ).add( R0 ), 0.5 );   // (past a bump it comes back to its way, by half of what is left on each step)
      const d = this._height( part, X, _v1, far );
      if ( d < h ) { X.addScaledVector( _v1, h - d ); if ( shut ) X.addScaledVector( shut, Math.max( 0, - ( h - d ) * _v1.dot( shut ) ) ); }
    }
    return out.copy( X ).sub( R0 ).sub( D ).multiplyScalar( fade );
  }

  // the way of all the parts there, in cubes of 4 mm
  * _glidesIn() {
    const H = 0.004, key = ( x, y, z ) => ( Math.floor( x / H ) + 512 ) * 1048576 + ( Math.floor( y / H ) + 512 ) * 1024 + Math.floor( z / H ) + 512;
    const map = new Map(), was = this._vx, R0 = new THREE.Vector3(), G = new THREE.Vector3();
    this._vx = null;
    for ( const [ id, e ] of this._full ) {
      const part = e.glide && this.parts.get( id );
      if ( ! part?.mesh ) continue;
      const r = this._restOf( part ), step = 3 * Math.max( 1, Math.ceil( r.length / 6000 ) );
      for ( let i = 0, n = 0; i < r.length; i += step ) {
        if ( ++ n % 32 === 0 ) { yield; this._vx = null; }
        this._slide( part, e, R0.set( r[ i ], r[ i + 1 ], r[ i + 2 ] ), G );
        const c = key( R0.x, R0.y, R0.z );
        let m = map.get( c );
        if ( ! m ) map.set( c, m = new Float64Array( 7 ) );   // (the samples' middle, their sum, how many)
        m[ 0 ] += R0.x; m[ 1 ] += R0.y; m[ 2 ] += R0.z; m[ 3 ] += G.x; m[ 4 ] += G.y; m[ 5 ] += G.z; m[ 6 ] ++;
      }
    }
    this._vx = was;
    this._glideMap = map;
  }
  _glideAt( X, out ) {
    const H = 0.004, key = ( x, y, z ) => ( Math.floor( x / H ) + 512 ) * 1048576 + ( Math.floor( y / H ) + 512 ) * 1024 + Math.floor( z / H ) + 512;
    if ( ! this._glideMap ) allNow( this._glidesIn() );
    let W = 0, x = 0, y = 0, z = 0;
    for ( let a = - 2; a <= 2; a ++ ) for ( let b = - 2; b <= 2; b ++ ) for ( let c = - 2; c <= 2; c ++ ) {
      const m = this._glideMap.get( key( X.x + a * H, X.y + b * H, X.z + c * H ) );
      if ( ! m ) continue;
      const q = m[ 6 ], w = Math.exp( - ( ( m[ 0 ] / q - X.x ) ** 2 + ( m[ 1 ] / q - X.y ) ** 2 + ( m[ 2 ] / q - X.z ) ** 2 ) / 2e-5 );
      W += w * q; x += w * m[ 3 ]; y += w * m[ 4 ]; z += w * m[ 5 ];
    }
    return W > 0 ? out.set( x / W, y / W, z / W ) : out.set( 0, 0, 0 );
  }

  // what a part still lacks to lie as high over the bone as at rest, at its points and inside its larger triangles (at
  // most 3 mm), the most that is needed near there: both sides of a thin muscle by the same
  * _liftsOf( part, e ) {
    const H = 0.01, key = ( x, y, z ) => ( Math.floor( x / H ) + 512 ) * 1048576 + ( Math.floor( y / H ) + 512 ) * 1024 + Math.floor( z / H ) + 512;
    const map = new Map(), was = this._vx, r = this._restOf( part ), T = part.mesh.geometry.index?.array, p = new Float32Array( r.length );
    const R0 = new THREE.Vector3(), P = new THREE.Vector3(), G = new THREE.Vector3(), n = new THREE.Vector3(), n0 = new THREE.Vector3();
    this._vx = null;
    for ( let i = 0; i < r.length; i += 3 ) {
      if ( i % 192 === 189 ) { yield; this._vx = null; }
      this._own( part, e, R0.fromArray( r, i ), P ); if ( P.distanceTo( R0 ) > 0.0003 ) P.add( this._glideAt( R0, G ) ); P.toArray( p, i );
    }
    const at = ( A, B, C, f, u, v ) => {
      const to = ( X, q ) => X.set( q[ A ] * f + q[ B ] * u + q[ C ] * v, q[ A + 1 ] * f + q[ B + 1 ] * u + q[ C + 1 ] * v, q[ A + 2 ] * f + q[ B + 2 ] * u + q[ C + 2 ] * v );
      if ( to( P, p ).distanceTo( to( R0, r ) ) < 0.0003 ) return;
      const h = this._height( part, R0, n0, 0.005 );
      if ( h >= 0.005 ) return;
      const up = Math.min( 0.003, h - this._height( part, P, n, Math.max( 0.004, h ) + 0.001 ) );
      // (out on the side it lies on, and not back where it comes from: from the brow's edge the nearest way out was down into the orbit)
      if ( ! ( up > 0.0001 ) || n.dot( n0 ) < 0 || n.dot( G.copy( P ).sub( R0 ).normalize() ) < - 0.5 ) return;
      const c = key( R0.x, R0.y, R0.z );
      let l = map.get( c ); if ( ! l ) map.set( c, l = [] );
      l.push( R0.x, R0.y, R0.z, n.x * up, n.y * up, n.z * up, up );
    };
    for ( let i = 0; i < r.length; i += 3 ) { if ( i % 192 === 189 ) { yield; this._vx = null; } at( i, i, i, 1, 0, 0 ); }
    for ( let t = 0; T && t < T.length; t += 3 ) {   // (points about 4 mm apart)
      if ( t % 96 === 93 ) { yield; this._vx = null; }
      const A = 3 * T[ t ], B = 3 * T[ t + 1 ], C = 3 * T[ t + 2 ], side = ( a, b ) => Math.hypot( r[ a ] - r[ b ], r[ a + 1 ] - r[ b + 1 ], r[ a + 2 ] - r[ b + 2 ] );
      const m = Math.min( 12, Math.ceil( Math.max( side( A, B ), side( B, C ), side( C, A ) ) / 0.004 ) );
      for ( let u = 0; m > 1 && u < m; u ++ ) for ( let v = 0; v < m && v <= m - u; v ++ ) if ( u + v > 0 ) at( A, B, C, 1 - ( u + v ) / m, u / m, v / m );
    }
    this._vx = was;
    e.lift = map;
  }
  _lift( part, e, X, out ) {
    const H = 0.01, key = ( x, y, z ) => ( Math.floor( x / H ) + 512 ) * 1048576 + ( Math.floor( y / H ) + 512 ) * 1024 + Math.floor( z / H ) + 512;
    if ( ! e.lift ) allNow( this._liftsOf( part, e ) );
    let best = 0, l0 = null, k0 = 0;
    for ( let a = - 1; a <= 1; a ++ ) for ( let b = - 1; b <= 1; b ++ ) for ( let c = - 1; c <= 1; c ++ ) {
      const l = e.lift.get( key( X.x + a * H, X.y + b * H, X.z + c * H ) );
      if ( l ) for ( let k = 0; k < l.length; k += 7 ) { const u = l[ k + 6 ] * ( 1 - smooth( 0.002, 0.01, Math.hypot( X.x - l[ k ], X.y - l[ k + 1 ], X.z - l[ k + 2 ] ) ) ); if ( u > best ) { best = u; l0 = l; k0 = k; } }
    }
    if ( l0 ) { const q = best / l0[ k0 + 6 ]; out.x += l0[ k0 + 3 ] * q; out.y += l0[ k0 + 4 ] * q; out.z += l0[ k0 + 5 ] * q; }
    return out;
  }

  // how high a point lies above the nearest bone or tooth (below 0: inside it), at most `far`, and the way out from there (into n)
  _height( part, X, n, far ) {
    if ( ! part._hard ) {
      const list = part._hard = [], b = part.def.bbox, over = this.contracts.some( ( c ) => c.over && c.muscle === part.def.id );
      const twin = part.def.id.replace( /_([rl])$/, ( m, x ) => ( x === 'r' ? '_l' : '_r' ) ), mine = new Set( this.chain.flatMap( ( j ) => j.parts.map( ( [ p ] ) => p ) ) );
      for ( const [ id, q ] of this.parts ) {
        if ( ! q.mesh || ! q.def.bbox || q.aux || mine.has( id ) || ( q.def.layer === 'muscle' && ( ! over || q === part || id === twin ) ) || carried( q ) ) continue;
        const c = q.def.bbox, g = q.mesh.geometry, N = this._restNormals( q );
        if ( ! N || ! g.index || [ 0, 1, 2 ].some( ( k ) => c.min[ k ] > b.max[ k ] + 0.03 || c.max[ k ] < b.min[ k ] - 0.03 ) ) continue;
        list.push( { lo: c.min, hi: c.max, tree: g.boundsTree || ( g._hardTree ||= new MeshBVH( g, { indirect: true } ) ), N, P: this._restOf( q ), T: g.index.array } );
      }
    }
    let best = far, was = null;
    for ( const q of part._hard ) {
      const dx = Math.max( 0, q.lo[ 0 ] - X.x, X.x - q.hi[ 0 ] ), dy = Math.max( 0, q.lo[ 1 ] - X.y, X.y - q.hi[ 1 ] ), dz = Math.max( 0, q.lo[ 2 ] - X.z, X.z - q.hi[ 2 ] );
      if ( dx * dx + dy * dy + dz * dz >= best * best ) continue;
      const h = q.tree.closestPointToPoint( X, _hit, 0, best );
      if ( h && h.distance < best ) { best = h.distance; was = q; _near.copy( h.point ); _near.face = h.faceIndex * 3; }
    }
    if ( ! was ) return far;
    // (which side it is on: by the surface's normal there, between those of the triangle's corners)
    const { N, P, T } = was, A = T[ _near.face ] * 3, B = T[ _near.face + 1 ] * 3, C = T[ _near.face + 2 ] * 3;
    THREE.Triangle.getBarycoord( _near, _t1.fromArray( P, A ), _t2.fromArray( P, B ), _t3.fromArray( P, C ), _bc );
    n.set( N[ A ] * _bc.x + N[ B ] * _bc.y + N[ C ] * _bc.z, N[ A + 1 ] * _bc.x + N[ B + 1 ] * _bc.y + N[ C + 1 ] * _bc.z, N[ A + 2 ] * _bc.x + N[ B + 2 ] * _bc.y + N[ C + 2 ] * _bc.z ).normalize();
    _t1.copy( X ).sub( _near );
    const side = _t1.dot( n ) >= 0 ? 1 : - 1;
    if ( best > 0.0002 ) n.copy( _t1 ).multiplyScalar( side / best );   // (straight away from the nearest spot; right on the surface: its normal)
    return best * side;
  }

  // a resting point thicker or thinner by k: P moved out from (or in to) the muscle's middle line, most half way along.
  // A flat muscle grows thicker, not wider: its wide way grows no more than its thickness does
  _swell( part, k0, R0, P ) {
    // (2026-12-23, speed) which way a point goes, and how far for a thickening of 1, follows from its resting place alone:
    // worked out once for each point of the mesh being bent (before, with its cosines and powers, for every point in every picture)
    const vx = this._vx, ix = vx && this._ix( part, vx ), g = ix ? ( ix.swell ||= new Float32Array( vx.n * 5 ).fill( NaN ) ) : null, j = g ? vx.i * 5 : 0;
    let gx, gy, gz, len, thinner;
    if ( g && g[ j ] === g[ j ] ) { gx = g[ j ]; gy = g[ j + 1 ]; gz = g[ j + 2 ]; len = g[ j + 3 ]; thinner = g[ j + 4 ]; }
    else {
      const L = this._middle( part ), x = R0.x - L.c[ 0 ], y = R0.y - L.c[ 1 ], z = R0.z - L.c[ 2 ];
      const along = x * L.d[ 0 ] + y * L.d[ 1 ] + z * L.d[ 2 ], u = Math.min( 1, Math.abs( along / L.half ) );
      // (the ends stay on their bones; 2026-12-18: so does every point that lies on a bone, the broad origins
      // such as the gluteus medius on the ilium: no swelling within 3 mm of a bone, all of it from 20 mm)
      const k = Math.cos( u * Math.PI / 2 ) ** 1.5 * this._free( part, R0 );
      const f = Math.min( L.N - 1, Math.max( 0, ( along + L.half ) / ( 2 * L.half ) * L.N - 0.5 ) ), i = Math.min( L.N - 2, Math.floor( f ) ), v = f - i;
      const at = ( l ) => l[ i ] * ( 1 - v ) + l[ i + 1 ] * v;
      const p = x * L.e1[ 0 ] + y * L.e1[ 1 ] + z * L.e1[ 2 ] - at( L.m1 ), q = x * L.e2[ 0 ] + y * L.e2[ 1 ] + z * L.e2[ 2 ] - at( L.m2 );
      const cs = Math.cos( at( L.th ) ), sn = Math.sin( at( L.th ) ), thin = at( L.thin );
      const most = Math.min( thin, L.deep ), { clamp } = THREE.MathUtils;
      const wide = clamp( p * cs + q * sn, - most, most ) * k, thick = clamp( q * cs - p * sn, - L.deep, L.deep ) * k;
      const g1 = wide * cs - thick * sn, g2 = wide * sn + thick * cs;
      // (2026-12-23) a sheet that lies round the trunk has its middle line inside the trunk: stretched, it did not get thinner but sank
      // into what lies under it, and that came through (the serratus posterior inferior through the lats as the arm turns out)
      thinner = clamp( 5 - 4 * Math.max( thin, L.mid ) / L.deep, 0, 1 );
      gx = L.e1[ 0 ] * g1 + L.e2[ 0 ] * g2; gy = L.e1[ 1 ] * g1 + L.e2[ 1 ] * g2; gz = L.e1[ 2 ] * g1 + L.e2[ 2 ] * g2;
      len = Math.sqrt( gx * gx + gy * gy + gz * gz );
      if ( g ) { g[ j ] = gx; g[ j + 1 ] = gy; g[ j + 2 ] = gz; g[ j + 3 ] = len; g[ j + 4 ] = thinner; }
    }
    // (2026-12-18, the person: neighbouring muscles clipped into each other) a swelling point goes at most a
    // little under half the room to the nearest other muscle (that one may swell towards it too)
    let s = k0 < 0 ? k0 * thinner : k0;
    if ( k0 > 0 && len > 0 ) { const room = this._room( part, R0 ) * 0.45; if ( len * k0 > room ) s = room / len; }
    P.x += gx * s; P.y += gy * s; P.z += gz * s;
  }

  // the same without the pulls of others: by its bones, its own shortening and swelling
  _bendOwn( part, e, R0, P ) {
    P.copy( R0 );
    if ( e.lifts ) this._raise( e.lifts, R0, P );
    if ( e.k ) this._swell( part, e.k, R0, P );
    if ( e.contract ) {
      const { c, t, joins } = e.contract;
      let free = this._free( part, R0, 0.0025, 0.008 ); // (rim on its bones stays: trunk + head/neck threads 2026-12-18)
      // (towards a join it is not held by the bone it passes over: the smile muscle's tip stayed behind by the jaw)
      if ( joins ) for ( const q of joins ) { const w = this._pullAt( part, q, R0, _pw ).w; free += ( 1 - free ) * w * w; }
      const a = ( c.amount ?? 0.2 ) * t * free, F = c.slit ? null : _v1.set( ...c.fixed );
      const d = F && _v2.copy( P ).sub( F );
      if ( c.slit ) P.addScaledVector( this._slitAt( part, c, R0, _v2 ), t );
      else if ( c.radial ) P.copy( F ).addScaledVector( d, 1 - a );
      else {
        const ax = _v3.set( ...( c.axis || this._axisFrom( part, F ) ) ).normalize();
        P.addScaledVector( ax, - d.dot( ax ) * a );
      }
    }
    const S = e.rides ? _rs.copy( P ) : null;
    if ( e.skin ) {
      const sk = e.skin, vx = this._vx, { x, y, z } = P;
      this._turns( sk );
      const f = vx?.part === part && vx.flat?.of === ( sk.cart || sk.bones ) ? vx.flat : null;
      const w = f ? null : sk.cart ? this._cartW( part, sk, R0 ) : this._skinWeights( part, sk.bones, R0 );
      let X = 0, Y = 0, Z = 0;
      for ( let i = f ? f.at[ vx.i ] : 0, to = f ? f.at[ vx.i + 1 ] : w.length; i < to; i ++ ) {
        const b = sk.by[ f ? f.b[ i ] : w[ i ][ 0 ] ], k = f ? f.k[ i ] : w[ i ][ 1 ], m = b.m;
        // (a muscle on a costal cartilage, the rectus abdominis on the 5th-7th: it goes as the bent cartilage's point there)
        if ( b.cart && f ) {
          let a = 0, c = 0, d = 0;
          for ( let j = f.from[ i ]; j < f.from[ i + 1 ]; j ++ ) {
            const r = b.via[ f.on[ j ] ], u = f.share[ j ];
            if ( r ) { a += ( r[ 0 ] * x + r[ 4 ] * y + r[ 8 ] * z + r[ 12 ] ) * u; c += ( r[ 1 ] * x + r[ 5 ] * y + r[ 9 ] * z + r[ 13 ] ) * u; d += ( r[ 2 ] * x + r[ 6 ] * y + r[ 10 ] * z + r[ 14 ] ) * u; } else { a += x * u; c += y * u; d += z * u; }
          }
          X += a * k; Y += c * k; Z += d * k;
        } else if ( b.cart ) {
          _v3.set( 0, 0, 0 );
          for ( const [ rb, u ] of this._onCart( part, b.id, R0 ) ) { const M = b.cart.M.get( rb ); _v3.addScaledVector( M ? _v4.copy( P ).applyMatrix4( M ) : _v4.copy( P ), u ); }
          X += _v3.x * k; Y += _v3.y * k; Z += _v3.z * k;
        } else if ( m ) {
          X += ( m[ 0 ] * x + m[ 4 ] * y + m[ 8 ] * z + m[ 12 ] ) * k; Y += ( m[ 1 ] * x + m[ 5 ] * y + m[ 9 ] * z + m[ 13 ] ) * k; Z += ( m[ 2 ] * x + m[ 6 ] * y + m[ 10 ] * z + m[ 14 ] ) * k;
        } else { X += x * k; Y += y * k; Z += z * k; }
      }
      P.set( X, Y, Z );
      if ( S ) this._rideOn( part, e, R0, S, P );
      return e.above ? this._above( part, e, R0, P ) : P;
    }
    for ( const { j, M, band } of e.bends ) {
      const w = this._bendW( j, band, R0 );
      if ( w > 0 ) P.lerp( _v3.copy( P ).applyMatrix4( M ), w );
    }
    if ( S ) this._rideOn( part, e, R0, S, P );
    return S && e.above ? this._above( part, e, R0, P ) : P;
  }

  // each bone's turn, looked up once for all the points that go with it
  _turns( sk ) {
    if ( sk.by && sk.byPlan === this.plan ) return sk.by;
    sk.byPlan = this.plan;
    return ( sk.by = sk.bones.map( ( { id } ) => {
      const M = sk.M.get( id ), cart = ! sk.cart && id.startsWith( 'cartilage.costal_' ) && this.plan?.get( id )?.skin;
      return { id, M, m: M?.elements, cart, via: cart && this._cartRigid( id ).map( ( b ) => cart.M.get( b )?.elements ) };
    } ) );
  }

  // Points that only follow their bones (the nerves, the vessels, the muscles beside those that act: most of all that moves),
  // all of them in one go: the same sums as _bendOwn makes for one. f: their weights (_flat); src: at rest; into dst from `to` on
  _carry( sk, f, src, dst, to = 0 ) {
    const by = this._turns( sk ), { at, b: B, k: K, from, on, share } = f, n = src.length / 3;
    for ( let i = 0, o = 0; i < n; i ++, o += 3 ) {
      const x = src[ o ], y = src[ o + 1 ], z = src[ o + 2 ];
      let X = 0, Y = 0, Z = 0;
      for ( let j = at[ i ], end = at[ i + 1 ]; j < end; j ++ ) {
        const { m, cart, via } = by[ B[ j ] ], k = K[ j ];
        if ( cart ) {
          let a = 0, c = 0, d = 0;
          for ( let q = from[ j ]; q < from[ j + 1 ]; q ++ ) {
            const r = via[ on[ q ] ], u = share[ q ];
            if ( r ) { a += ( r[ 0 ] * x + r[ 4 ] * y + r[ 8 ] * z + r[ 12 ] ) * u; c += ( r[ 1 ] * x + r[ 5 ] * y + r[ 9 ] * z + r[ 13 ] ) * u; d += ( r[ 2 ] * x + r[ 6 ] * y + r[ 10 ] * z + r[ 14 ] ) * u; } else { a += x * u; c += y * u; d += z * u; }
          }
          X += a * k; Y += c * k; Z += d * k;
        } else if ( m ) {
          X += ( m[ 0 ] * x + m[ 4 ] * y + m[ 8 ] * z + m[ 12 ] ) * k; Y += ( m[ 1 ] * x + m[ 5 ] * y + m[ 9 ] * z + m[ 13 ] ) * k; Z += ( m[ 2 ] * x + m[ 6 ] * y + m[ 10 ] * z + m[ 14 ] ) * k;
        } else { X += x * k; Y += y * k; Z += z * k; }
      }
      dst[ to + o ] = X; dst[ to + o + 1 ] = Y; dst[ to + o + 2 ] = Z;
    }
  }
  // (a normal turns with the two bones that carry the point most, each by its share: see _bent)
  _carryNormals( sk, f, src, dst ) {
    const by = this._turns( sk ), { at, b: B, k: K } = f, n = src.length / 3;
    for ( let i = 0, o = 0; i < n; i ++, o += 3 ) {
      const x = src[ o ], y = src[ o + 1 ], z = src[ o + 2 ], a = at[ i ], k = K[ a ], two = k < 0.98 && at[ i + 1 ] - a > 1, m = by[ B[ a ] ].m || STILL, w = two ? by[ B[ a + 1 ] ].m || STILL : m;
      if ( m === STILL && w === STILL ) { dst[ o ] = x; dst[ o + 1 ] = y; dst[ o + 2 ] = z; continue; }
      const l = two ? K[ a + 1 ] : 0;
      const X = ( m[ 0 ] * k + w[ 0 ] * l ) * x + ( m[ 4 ] * k + w[ 4 ] * l ) * y + ( m[ 8 ] * k + w[ 8 ] * l ) * z, Y = ( m[ 1 ] * k + w[ 1 ] * l ) * x + ( m[ 5 ] * k + w[ 5 ] * l ) * y + ( m[ 9 ] * k + w[ 9 ] * l ) * z;
      const Z = ( m[ 2 ] * k + w[ 2 ] * l ) * x + ( m[ 6 ] * k + w[ 6 ] * l ) * y + ( m[ 10 ] * k + w[ 10 ] * l ) * z, q = 1 / ( Math.sqrt( X * X + Y * Y + Z * Z ) || 1 );
      dst[ o ] = X * q; dst[ o + 1 ] = Y * q; dst[ o + 2 ] = Z * q;
    }
  }
  // (it swells or shortens nowhere and is not pulled: _carry does)
  _follows( e ) { return !! e.skin && ! e.k && ! e.contract && ! e.pull && ! e.glide && ! e.drape && ! e.above && ! e.rides; }

  // A ring that closes a slit (the eyelids, the lips, a sphincter): {slit: [points of the line where its edges meet], reach,
  // across: from one edge to the other, else upwards}. Each point's way at the full action: the edge of the opening goes all the way to that line, what lies further out less,
  // and nothing from `reach` on. How far the edge is from the line, above and below, is read off the part itself.
  _slitAt( part, c, R0, out ) {
    const vx = this._vx, ix = vx && this._ix( part, vx );
    let a = null;
    if ( ix ) { a = ix.slit ||= new Float32Array( vx.n * 3 ).fill( NaN ); if ( ! Number.isNaN( a[ vx.i * 3 ] ) ) return out.fromArray( a, vx.i * 3 ); }
    const line = c.slit, N = 48, [ wx, wy, wz ] = c.across || [ 0, 1, 0 ];
    const near = ( x, y, z ) => {
      let best = Infinity, s = 0, q = null;
      for ( let k = 0; k < line.length - 1; k ++ ) {
        const A = line[ k ], B = line[ k + 1 ], L = [ B[ 0 ] - A[ 0 ], B[ 1 ] - A[ 1 ], B[ 2 ] - A[ 2 ] ];
        const u = Math.min( 1, Math.max( 0, ( ( x - A[ 0 ] ) * L[ 0 ] + ( y - A[ 1 ] ) * L[ 1 ] + ( z - A[ 2 ] ) * L[ 2 ] ) / ( L[ 0 ] ** 2 + L[ 1 ] ** 2 + L[ 2 ] ** 2 ) ) );
        const P = [ A[ 0 ] + L[ 0 ] * u, A[ 1 ] + L[ 1 ] * u, A[ 2 ] + L[ 2 ] * u ], d = Math.hypot( x - P[ 0 ], y - P[ 1 ], z - P[ 2 ] );
        if ( d < best ) { best = d; q = P; s = ( k + u ) / ( line.length - 1 ); }
      }
      return { q, d: best, s, up: ( x - q[ 0 ] ) * wx + ( y - q[ 1 ] ) * wy + ( z - q[ 2 ] ) * wz >= 0 ? 0 : 1 };
    };
    let e = part._slit;   // the opening's half width, on either side, along the line: the inner rim of the part's surface
    if ( ! e ) {
      e = part._slit = [ 0, 1 ].map( () => new Float32Array( N + 1 ).fill( Infinity ) );
      const r = this._restOf( part ), ix = part.mesh.geometry.index?.array, m = ix ? ix.length : r.length / 3, at = [];
      for ( let i = 0; i < r.length; i += 3 ) at.push( near( r[ i ], r[ i + 1 ], r[ i + 2 ] ) );
      for ( let i = 0; i < m; i ++ ) {   // (each side of each triangle, read at every step of the line it spans)
        const j = i % 3 < 2 ? i + 1 : i - 2, A = at[ ix ? ix[ i ] : i ], B = at[ ix ? ix[ j ] : j ];
        if ( A.up !== B.up ) continue;
        const [ a, b ] = A.s < B.s ? [ A, B ] : [ B, A ], w = b.s - a.s;
        for ( let k = Math.ceil( a.s * N ); k <= Math.floor( b.s * N ); k ++ ) e[ a.up ][ k ] = Math.min( e[ a.up ][ k ], w > 1e-9 ? a.d + ( b.d - a.d ) * ( k / N - a.s ) / w : Math.min( a.d, b.d ) );
      }
      for ( const l of e ) for ( let i = 0; i <= N; i ++ ) if ( l[ i ] === Infinity ) l[ i ] = 0;
    }
    const n = near( R0.x, R0.y, R0.z ), f = n.s * N, i = Math.min( N - 1, Math.floor( f ) ), edge = e[ n.up ][ i ] * ( 1 - f + i ) + e[ n.up ][ i + 1 ] * ( f - i );
    const w = n.d < 1e-6 ? 0 : Math.min( edge + 0.002, n.d ) / n.d * Math.max( 0, 1 - Math.max( 0, n.d - edge ) / Math.max( 1e-6, ( c.reach ?? 0.02 ) - edge ) );
    // (a hair past the line, or the two edges, straight between their points, leave slits between them)
    out.set( n.q[ 0 ] - R0.x, n.q[ 1 ] - R0.y, n.q[ 2 ] - R0.z ).multiplyScalar( w * ( 1 + 0.0007 / Math.max( 0.001, n.d ) ) );
    if ( a ) out.toArray( a, vx.i * 3 );
    return out;
  }

  // how far a resting point turns with a joint: 0 before it .. 1 just past it (fully turned just past the joint: the
  // tendons on the top of the foot run close to its level). (perf pass 2: the same for a point on every frame, so it
  // is kept by the point's index while a mesh or a run of lines is bent)
  _bendW( j, band, R0 ) {
    const vx = this._vx;
    let a = null;
    if ( vx?.ix ) {
      const all = vx.ix.bw || ( vx.ix.bw = new Map() );
      a = all.get( j );
      if ( ! a || a.band !== band ) { all.set( j, a = new Float32Array( vx.n ).fill( -1 ) ); a.band = band; a.max = 0; a.left = vx.n; }
      if ( a[ vx.i ] >= 0 ) return a[ vx.i ];
    }
    const s = _v1.set( j.pivot[ 0 ], j.pivot[ 1 ], j.pivot[ 2 ] ).sub( R0 ).negate().dot( _v2.set( j.along[ 0 ], j.along[ 1 ], j.along[ 2 ] ).normalize() );
    const w = smooth( - band, band * 0.2, s );
    if ( a ) { a[ vx.i ] = w; if ( w > a.max ) a.max = w; a.left --; }
    return w;
  }

  // the bones a muscle lies on at rest: one of its points within 4 mm of the bone's surface (part._near: within 5.5 mm)
  _touching( id, part ) { return part._touch || allNow( this._touchingSteps( id, part ) ); }
  * _touchingSteps( id, part ) {
    if ( part._touch ) return part._touch;
    const sheet = this.data.sheets?.[ id ];   // (a sheet: the bones that hold its ends)
    if ( sheet?.ends ) return ( part._touch = new Set( sheet.ends.map( ( q ) => q.on ).filter( Boolean ) ) );
    const out = new Set(), rest = part.mesh?.geometry.getAttribute( 'position' ) && this._restOf( part );
    if ( ! rest ) return out;
    const b = part.def.bbox, R = 0.0055, lo = b.min.map( ( x ) => x - R ), hi = b.max.map( ( x ) => x + R ), near = new Set();
    for ( const [ bid, q ] of this.parts ) {
      if ( ! this._mayTouch( id, part, bid, q ) ) continue;
      yield;
      const tree = this._tree( q );
      let m = R * R;
      for ( let i = 0; i < rest.length && Math.sqrt( m ) >= 0.004; i += 3 ) m = tree.nearIn( rest[ i ], rest[ i + 1 ], rest[ i + 2 ], m, lo, hi );
      if ( m < R * R ) near.add( bid );
      if ( Math.sqrt( m ) < 0.004 ) out.add( bid );
    }
    // (a stand-in's points lie 8 mm apart)
    for ( const [ bid, tree ] of part.def.layer === 'muscle' ? this._standIns() : [] ) {
      let m = 0.008 * 0.008;
      if ( ! this._beside( id, bid ) ) for ( let i = 0; i < rest.length && m === 0.008 * 0.008; i += 3 ) m = tree.near( rest[ i ], rest[ i + 1 ], rest[ i + 2 ], m );
      if ( m < 0.008 * 0.008 ) near.add( bid );
    }
    for ( const s of this.data.onto?.[ id ] || [] ) { const q = this.parts.get( s ); if ( q ) for ( const x of yield* this._touchingSteps( s, q ) ) { out.add( x ); near.add( x ); } }
    part._near = near;
    return ( part._touch = out );
  }
  // (a bone whose box lies by the muscle's; one that carries no part of it: _beside)
  _mayTouch( id, part, bid, q ) { return isBone( q ) && !! q.mesh && !! q.def.bbox && ! apart( q.def.bbox, part.def.bbox, 0.01 ) && ! this._beside( id, bid ); }

  // a bone's points at rest in a tree of boxes (js/nearest.js), so that the nearest is found without going through them all
  _tree( q ) { return treeOf( q.mesh.geometry, this._restOf( q ) ); }

  // the room around a resting point: how far it is from another muscle's surface, up to 30 mm (cached). (2026-12-22:
  // to the surface at the nearest point; the distance to the point itself, on a coarse mesh, gave room that is not there)
  _room( part, R0 ) {
    // (perf) a point of the bent mesh is cached by its index, like _free; other points by their place
    const vx = this._vx, ix = vx && this._ix( part, vx );
    if ( ix && ix.r[ vx.i ] >= 0 ) return ix.r[ vx.i ];
    if ( ! part._others ) allNow( this._othersBy( part ) );
    const place = ix ? null : R0.x.toFixed( 5 ) + ',' + R0.y.toFixed( 5 ) + ',' + R0.z.toFixed( 5 );
    let r = place && part._roomW.get( place );
    if ( r != null ) return r;
    r = this._roomAt( part._others, R0.x, R0.y, R0.z );
    if ( ix ) ix.r[ vx.i ] = r; else part._roomW.set( place, r );
    return r;
  }

  // the other muscles' points (and normals) within 3 cm of a muscle's box, in cells of 1 cm: those of a cell side by side, in the
  // order of the parts (at[ cell ] to at[ cell + 1 ])
  * _othersBy( part ) {
    const b = part.def.bbox, H = ROOM_CELL, lo = b.min.map( ( x ) => x - 0.03 ), hi = b.max.map( ( x ) => x + 0.03 );
    const c = lo.map( ( x ) => Math.floor( x / H ) ), n = hi.map( ( x, k ) => Math.floor( x / H ) - c[ k ] + 1 ), at = new Int32Array( n[ 0 ] * n[ 1 ] * n[ 2 ] + 1 ), near = [];
    const each = function* ( use ) { for ( const [ arr, nrm ] of near ) for ( let i = 0; i < arr.length; i += 3 ) {
      if ( i % 24000 === 0 ) yield;
      const x = arr[ i ], y = arr[ i + 1 ], z = arr[ i + 2 ];
      if ( x < lo[ 0 ] || x > hi[ 0 ] || y < lo[ 1 ] || y > hi[ 1 ] || z < lo[ 2 ] || z > hi[ 2 ] ) continue;
      use( ( ( Math.floor( x / H ) - c[ 0 ] ) * n[ 1 ] + Math.floor( y / H ) - c[ 1 ] ) * n[ 2 ] + Math.floor( z / H ) - c[ 2 ], arr, nrm, i );
    } };
    for ( const q of this.parts.values() ) {
      if ( q === part || q.def.layer !== 'muscle' || ! q.mesh || ! q.def.bbox || apart( q.def.bbox, b, 0.04 ) ) continue;
      const arr = q.mesh.geometry.getAttribute( 'position' ) && this._restOf( q ), nrm = this._restNormals( q );
      if ( arr && nrm ) near.push( [ arr, nrm ] );
    }
    yield* each( ( cell ) => { at[ cell + 1 ] ++; } );
    for ( let i = 1; i < at.length; i ++ ) at[ i ] += at[ i - 1 ];
    const next = at.slice(), P = new Float32Array( at[ at.length - 1 ] * 6 );
    yield* each( ( cell, arr, nrm, i ) => { const o = next[ cell ] ++ * 6; P[ o ] = arr[ i ]; P[ o + 1 ] = arr[ i + 1 ]; P[ o + 2 ] = arr[ i + 2 ]; P[ o + 3 ] = nrm[ i ]; P[ o + 4 ] = nrm[ i + 1 ]; P[ o + 5 ] = nrm[ i + 2 ]; } );
    part._others = { c, n, at, P }; part._roomW = new Map();
  }
  // how far a place is from the surface at the nearest of those points, 30 mm at most
  _roomAt( { c, n, at, P }, x, y, z ) {
    const H = ROOM_CELL, cx = Math.floor( x / H ) - c[ 0 ], cy = Math.floor( y / H ) - c[ 1 ], cz = Math.floor( z / H ) - c[ 2 ];
    let m = 0.03 * 0.03, best = - 1, bestCell = 0;
    for ( const [ a, e, d, off ] of ROOM_CELLS ) {   // (the nearest cells first, until what is found is nearer than the next can be)
      if ( off >= m ) break;
      const i = cx + a, j = cy + e, k = cz + d;
      if ( i < 0 || i >= n[ 0 ] || j < 0 || j >= n[ 1 ] || k < 0 || k >= n[ 2 ] ) continue;
      const cell = ( i * n[ 1 ] + j ) * n[ 2 ] + k;
      for ( let o = at[ cell ] * 6, end = at[ cell + 1 ] * 6; o < end; o += 6 ) {
        const dx = x - P[ o ], dy = y - P[ o + 1 ], dz = z - P[ o + 2 ], dd = dx * dx + dy * dy + dz * dz;
        // (of two as near, the one in the earlier cell)
        if ( dd < m || dd === m && best >= 0 && cell < bestCell ) { m = dd; best = o; bestCell = cell; }
      }
    }
    return best < 0 ? 0.03 : Math.max( 0, ( x - P[ best ] ) * P[ best + 3 ] + ( y - P[ best + 1 ] ) * P[ best + 4 ] + ( z - P[ best + 2 ] ) * P[ best + 5 ] );
  }

  // how free a resting point is to swell or thin: 0 on a bone (an attachment) .. 1 from 20 mm away (cached by point)
  _free( part, R0, lo = 0.003, hi = 0.02 ) {   // (a contract, which slides along the muscle, frees its points within 8 mm: a face muscle lies on bone all along)
    // (2026-12-18, perf) a point of the mesh being bent: cached by its index (a text key for every point on every
    // frame cost more than the bending itself); other points (the drawn lines) by their place
    const vx = this._vx, ix = vx && this._ix( part, vx );
    if ( ix && ix.d[ vx.i ] >= 0 ) return smooth( lo, hi, ix.d[ vx.i ] );
    const b = part.def.bbox, { x, y, z } = R0;
    if ( ! part._round ) {   // the bones round it
      part._round = { trees: [], lo: b.min.map( ( v ) => v - 0.025 ), hi: b.max.map( ( v ) => v + 0.025 ) };
      for ( const [ , q ] of this.parts ) if ( isBone( q ) && q.mesh && q.def.bbox && ! apart( q.def.bbox, b, 0.035 ) ) part._round.trees.push( this._tree( q ) );
      part._freeW = new Map();
    }
    const key = ix ? null : x.toFixed( 5 ) + ',' + y.toFixed( 5 ) + ',' + z.toFixed( 5 );
    let f = key && part._freeW.get( key );
    if ( f != null ) return smooth( lo, hi, f );
    const R = part._round, by = Math.max( b.min[ 0 ] - x, x - b.max[ 0 ], b.min[ 1 ] - y, y - b.max[ 1 ], b.min[ 2 ] - z, z - b.max[ 2 ] ) < 0.004;   // (a place by the part: whatever is within 20 mm of it is within 25 mm of the box)
    let m = 0.02 * 0.02;
    for ( const tree of R.trees ) m = by ? tree.near( x, y, z, m ) : tree.nearIn( x, y, z, m, R.lo, R.hi );
    f = Math.sqrt( m );   // (cached: the distance to the nearest bone point, up to 20 mm)
    if ( ix ) ix.d[ vx.i ] = f; else part._freeW.set( key, f );
    return smooth( lo, hi, f );
  }

  // the caches by point index of one array of points (a mesh's geometry, a run of drawn lines): the distance to the
  // nearest bone (d, -1: not yet) and the bone weights (w)
  _ix( part, vx ) {
    if ( vx.part === part && vx.ix ) return vx.ix; // (the one in use, found once per mesh or run)
    const all = part._ixs || ( part._ixs = new WeakMap() );
    let ix = all.get( vx.g );
    if ( ! ix ) all.set( vx.g, ix = { d: new Float32Array( vx.n ).fill( -1 ), r: new Float32Array( vx.n ).fill( -1 ), w: new Array( vx.n ), bones: null } );
    return ix;
  }

  // a contract motion without an axis: from the fixed end toward the muscle's centre
  _axisFrom( part, F ) {
    const c = part.def.center;
    return [ c[ 0 ] - F.x, c[ 1 ] - F.y, c[ 2 ] - F.z ];
  }

  // Not every bone near a muscle carries it (motions.json "beside" and "ends", tools/motions/carry.py). The shoulder blade glides
  // over the ribs: it carries no muscle of the ribs and the spine under it.
  _beside( id, bone ) { return !! this.data.beside?.[ id ]?.includes( bone ); }

  // The bones that carry a muscle in this Play: those near it; or, for a strap between the shoulder and the spine while the
  // shoulder moves on the chest, those of its two ends alone (see _skinWeights); "also": so too while one of these bones moves
  _carriers( part ) {
    const ends = this.data.ends?.[ part.def.id ], any = ( moving, bones ) => bones.some( ( b ) => moving.includes( b ) );
    if ( ! ends || ! this.motions.some( ( m ) => { const l = this.moving( m ); return any( l, ends[ 0 ].also || [] ) || any( l, ends[ 1 ].on ) && ! any( l, ends[ 0 ].on ); } ) ) return this._skinBones( part );
    if ( part._endBones ) return part._endBones;
    const all = this._bonesNear( part, ( id ) => ends.some( ( e ) => e.on.includes( id ) ) );
    for ( const b of all ) b.end = ends.findIndex( ( e ) => e.on.includes( b.id ) );
    // (when both of its ends are in the view: "two", how far off each is told by its bones or by the places given; "pow",
    // how far along the strap the pull of the second end is felt: 1 evenly, more and the first half stays lying with the first)
    if ( ! [ 0, 1 ].every( ( e ) => all.some( ( b ) => b.end === e ) ) ) return ( part._endBones = this._skinBones( part ) );
    all.two = ends.map( ( e ) => e.at );
    all.pow = ends[ 1 ].power || 1;
    return ( part._endBones = all );
  }

  // the bones a chain muscle follows: every bone within 3 cm of its box, with points sampled from their meshes
  _skinBones( part ) { return ( part._skinBones ||= this._bonesNear( part, ( id ) => ! this._beside( part.def.id, id ) ) ); }

  _bonesNear( part, counts ) {
    const b = part._skinBox || part.def.bbox, pad = 0.03, lo = b.min.map( ( x ) => x - pad ), hi = b.max.map( ( x ) => x + pad ), out = [];
    for ( const [ id, q ] of this.parts ) {
      if ( ! isBone( q ) || ! q.mesh || ! q.def.bbox || ! counts( id ) || apart( q.def.bbox, b, pad ) ) continue;
      // (2026-12-18) the bone's points near the muscle, up to 4000 of them (400 left the rotator cuff nearer the humerus than the scapula it lies on): a coarse sample of the whole bone (96 points
      // over a femur) left an attachment nearer the other bone's sample, so it slid off its own bone
      const tree = this._tree( q ), n = tree.count( lo, hi );
      if ( n ) out.push( { id, tree, lo, hi, whole: n === tree.n && n <= 4000, take: n > 4000 ? this._sample( tree, this._restOf( q ), lo, hi, n ) : null } );
    }
    if ( part.def.layer === 'muscle' ) for ( const [ id, tree ] of this._standIns() ) {
      if ( ! counts( id ) ) continue;
      const n = tree.count( lo, hi );
      if ( n ) out.push( { id, tree, lo, hi, whole: n === tree.n, take: null, away: true } );
    }
    return out;
  }
  // (2026-12-23) bones that are no part of this view but hold muscles that are (data.stand_ins, tools/motions/stand_ins.py: the
  // breastbone, the collarbones... under the skull's own neck muscles): some points of each stand for it. Without them the lower
  // ends of the neck's straps had nothing to stay with and went along with the hyoid bone and the head
  _standIns() {
    return ( this._absent ||= Object.entries( this.data.stand_ins || {} ).filter( ( [ id ] ) => ! this.parts.has( id ) ).map( ( [ id, mm ] ) => [ id, new PointTree( Float32Array.from( mm, ( x ) => x / 1000 ) ) ] ) );
  }
  // (every so manieth of a bone's n points in a box, so that 4000 are left: a mark for each point, in the tree's order)
  _sample( tree, pos, lo, hi, n ) {
    const near = new Uint32Array( n ), marks = new Uint8Array( tree.n ), take = new Uint8Array( tree.n ), step = n / 4000;
    for ( let i = 0, k = 0; i < tree.n; i ++ ) {
      const x = pos[ i * 3 ], y = pos[ i * 3 + 1 ], z = pos[ i * 3 + 2 ];
      if ( ! ( x < lo[ 0 ] || x > hi[ 0 ] || y < lo[ 1 ] || y > hi[ 1 ] || z < lo[ 2 ] || z > hi[ 2 ] ) ) near[ k ++ ] = i;
    }
    for ( let k = 0; k < n; k += step ) marks[ near[ Math.floor( k ) ] ] = 1;
    for ( let j = 0; j < tree.n; j ++ ) take[ j ] = marks[ tree.order[ j ] ];
    return take;
  }

  // a part that lies on several bones (the model list's "on": for each level, the runs [ bone, how many points ] its
  // points come in): for each bone, the part's own resting points that lie on it, as the skinning takes a bone's
  // points, and for each point its weight, that bone alone ("own": nothing to look for while the mesh is bent). The
  // level on screen is the one whose runs add up to the mesh's points; none: null (the part stays).
  _ownBones( part, on ) {
    const g = part.mesh.geometry;
    if ( part._ownBones && part._ownBones.g === g ) return part._ownBones.bones;
    const pos = this._restOf( part ), n = pos.length / 3, runs = Object.values( on ).find( ( rr ) => rr.reduce( ( a, r ) => a + r[ 1 ], 0 ) === n );
    let bones = null;
    if ( runs ) {
      const by = new Map();
      let at = 0;
      for ( const [ b, k ] of runs ) { ( by.get( b ) || by.set( b, [] ).get( b ) ).push( [ at * 3, ( at + k ) * 3 ] ); at += k; }
      bones = [ ...by ].map( ( [ b, spans ] ) => {
        const pts = new Float32Array( spans.reduce( ( a, [ from, to ] ) => a + to - from, 0 ) );   // (a copy: the mesh's own points move)
        let o = 0;
        for ( const [ from, to ] of spans ) { pts.set( pos.subarray( from, to ), o ); o += to - from; }
        return { id: b, tree: new PointTree( pts ), lo: ALL.lo, hi: ALL.hi, whole: true, take: null };
      } );
      const one = new Map( bones.map( ( b, i ) => [ b.id, [ [ i, 1 ] ] ] ) );
      bones.own = runs.flatMap( ( [ b, k ] ) => new Array( k ).fill( one.get( b ) ) );
    }
    part._ownBones = { g, bones };
    return bones;
  }

  // a costal cartilage's own bones (its rib, the sternum or the cartilage above): their points near it
  _cartBones( part, ids ) {
    const key = ids.join( ',' );
    if ( part._cartBones?.key === key ) return part._cartBones.out;
    const b = part.def.bbox, pad = 0.03, lo = b.min.map( ( x ) => x - pad ), hi = b.max.map( ( x ) => x + pad ), out = [];
    for ( const id of ids ) {
      const q = this.parts.get( id ), tree = q?.mesh && this._tree( q );
      if ( tree && tree.count( lo, hi ) ) out.push( { id, tree, lo, hi } );
    }
    part._cartBones = { key, out };
    return out;
  }

  // a part's points at rest (a bent mesh keeps them aside), and its normals. Nobody writes into these rows (_rest)
  _restOf( q ) {
    const g = q.mesh.geometry, u = g.userData;
    return u.bent && u.restPos || u.atRest?.pos || g.getAttribute( 'position' ).array;
  }
  _restNormals( q ) { const g = q.mesh.geometry; return g.userData.atRest?.nrm || g.getAttribute( 'normal' )?.array; }

  // a costal cartilage's own bones: its rib, the sternum (ribs 1-7) and, from the 6th, the cartilage above, which it
  // meets at an interchondral joint (Wikipedia "Costal cartilage", interchondral articulations, from Gray's Anatomy:
  // the 6th to 8th, sometimes the 5th, 9th and 10th)
  _cartIds( id ) {
    const r = /^cartilage\.costal_(\d+)_([rl])$/.exec( id ), n = + r[ 1 ];
    return [ `rib_${ n }_${ r[ 2 ] }`, ...( n <= 7 ? STERNUM : [] ), ...( n >= 6 ? [ `cartilage.costal_${ n - 1 }_${ r[ 2 ] }` ] : [] ) ];
  }

  // the bones its points come down to
  _cartRigid( id, out = new Set() ) {
    for ( const b of this._cartIds( id ) ) if ( b.startsWith( 'cartilage.' ) ) this._cartRigid( b, out ); else out.add( b );
    return [ ...out ];
  }

  // a costal cartilage's point: its weights over its own bones (inverse distance^4, the three nearest; on a bone,
  // within 2.5 mm, that bone alone), the cartilage above's share passed on by that one's weights at the same point
  _cartAt( cid, x, y, z, depth = 0, known = null ) {   // (known: what the cartilages asked at this very point have said)
    const there = known?.get( cid );
    if ( there ) return there;
    const q = this.parts.get( cid ), out = new Map();
    known?.set( cid, out );
    if ( ! q?.mesh ) return out;
    const ds = this._cartBones( q, this._cartIds( cid ) ).map( ( b ) => [ b.id, Math.sqrt( b.tree.nearIn( x, y, z, Infinity, b.lo, b.hi ) ) ] )
      .sort( ( a, b ) => a[ 1 ] - b[ 1 ] ).slice( 0, 3 );
    if ( ! ds.length ) return out;
    const w = ds[ 0 ][ 1 ] < 0.0025 ? [ [ ds[ 0 ][ 0 ], 1 ] ] : ds.map( ( [ b, d ] ) => [ b, 1 / Math.pow( Math.max( d, 0.002 ), 4 ) ] );
    const sum = w.reduce( ( a, [ , v ] ) => a + v, 0 ) || 1;
    for ( const [ b, v ] of w ) {
      if ( b.startsWith( 'cartilage.' ) && depth < 10 ) for ( const [ c, u ] of this._cartAt( b, x, y, z, depth + 1, known ) ) out.set( c, ( out.get( c ) || 0 ) + u * v / sum );
      else out.set( b, ( out.get( b ) || 0 ) + v / sum );
    }
    return out;
  }

  // the same for a point that belongs to no mesh (a join's, asked for on every frame): kept by where it is
  _cartPoint( cid, R0 ) {
    const all = this._cartPts ||= new Map(), key = cid + ',' + R0.x + ',' + R0.y + ',' + R0.z;
    let w = all.get( key );
    if ( ! w ) all.set( key, w = this._cartAt( cid, R0.x, R0.y, R0.z ) );
    return w;
  }

  // a point of another part (a muscle) as it rides on costal cartilage cid: that cartilage's weights there, as rigid
  // bone ids (cached by point: per mesh or line array, by index)
  _onCart( part, cid, R0 ) {
    const vx = this._vx;
    let arr = null;
    if ( vx ) {
      const wm = part._onCartG || ( part._onCartG = new WeakMap() );
      arr = wm.get( vx.g );
      if ( ! arr || arr.length !== vx.n ) { arr = new Array( vx.n ); wm.set( vx.g, arr ); }
      const hit = arr[ vx.i ]?.[ cid ];
      if ( hit ) return hit;
    }
    let w = [ ...( vx ? this._cartAt( cid, R0.x, R0.y, R0.z ) : this._cartPoint( cid, R0 ) ) ];
    if ( ! w.length ) w = [ [ cid, 1 ] ];
    if ( arr ) ( arr[ vx.i ] || ( arr[ vx.i ] = {} ) )[ cid ] = w;
    return w;
  }

  // the same as indices into the skin's bones, heaviest first (cached by point: per mesh or line array, by index)
  _cartW( part, sk, R0 ) {
    const vx = this._vx;
    let arr = null;
    if ( vx ) {
      const wm = part._cartWg || ( part._cartWg = new WeakMap() );
      arr = wm.get( vx.g );
      if ( ! arr || arr.length !== vx.n ) { arr = new Array( vx.n ); wm.set( vx.g, arr ); }
      if ( arr[ vx.i ] ) return arr[ vx.i ];
    }
    const m = vx ? this._cartAt( sk.cart, R0.x, R0.y, R0.z ) : this._cartPoint( sk.cart, R0 );
    let w = [ ...m ].map( ( [ b, v ] ) => [ sk.bones.findIndex( ( o ) => o.id === b ), v ] ).filter( ( [ i ] ) => i >= 0 ).sort( ( a, b ) => b[ 1 ] - a[ 1 ] );
    if ( ! w.length ) w = [ [ 0, 1 ] ];
    if ( arr ) arr[ vx.i ] = w;
    return w;
  }

  // The weights of all the points of the mesh being bent (or of a run of lines) in plain lists, side by side: at[ i ] to
  // at[ i + 1 ] are point i's (b: which bone, k: how much), the heaviest first; and for each of them that is a costal
  // cartilage, from[ . ] to from[ . + 1 ], that cartilage's own weights at the point (on: which of its _cartRigid bones,
  // share). (perf 2026-12-22: five bones share a point now, not three, and a list of its own for every point took longer to
  // read than all the rest of the bending)
  // (most: for so many more points only; null: there are some left)
  _flat( part, sk, src, most = Infinity ) {
    const vx = this._vx, of = sk.cart || sk.bones, n = vx.n;
    if ( vx.ix.flat?.of === of ) return ( vx.flat = vx.ix.flat );
    let W = vx.ix.flatting;
    if ( W?.of !== of ) W = vx.ix.flatting = { of, i: 0, to: 0, at: new Uint32Array( n + 1 ), carts: sk.bones.map( ( { id } ) => ( ! sk.cart && id.startsWith( 'cartilage.costal_' ) ? this._cartRigid( id ) : null ) ), b: null, k: null, from: [ 0 ], on: [], share: [] };
    const { at, carts } = W, end = Math.min( n, W.i + most );
    if ( ! sk.cart && ! sk.bones.two && ! sk.bones.own && ! carts.some( Boolean ) ) {   // (most of them: straight into the lists)
      this._keptOf( part, sk.bones );
      const b = W.b ||= new Uint16Array( n * 5 ), k = W.k ||= new Float64Array( n * 5 );
      let to = W.to;
      for ( let i = W.i; i < end; i ++ ) {
        const c = this._shares( sk.bones, src[ i * 3 ], src[ i * 3 + 1 ], src[ i * 3 + 2 ] );
        for ( let j = 0; j < c; j ++, to ++ ) { b[ to ] = SIX[ j ]; k[ to ] = SHARE[ j ]; }
        at[ i + 1 ] = to;
      }
      W.i = end; W.to = to;
      if ( end < n ) return null;
      vx.ix.flatting = null;
      return ( vx.flat = vx.ix.flat = { of, at, b: b.slice( 0, to ), k: k.slice( 0, to ), plain: true } );
    }
    const b = W.b ||= [], k = W.k ||= [], { from, on, share } = W, R0 = new THREE.Vector3(), known = new Map();
    for ( let i = W.i; i < end; i ++ ) {
      vx.i = i; R0.fromArray( src, i * 3 );
      known.clear();   // (the cartilages follow one another: each is asked once for a point)
      for ( const [ j, x ] of sk.cart ? this._cartW( part, sk, R0 ) : this._skinWeights( part, sk.bones, R0 ) ) {
        b.push( j ); k.push( x );
        if ( carts[ j ] ) {
          const w = this._cartAt( sk.bones[ j ].id, R0.x, R0.y, R0.z, 0, known );
          if ( ! w.size ) { on.push( 255 ); share.push( 1 ); }   // (255: none, it stays)
          for ( const [ rb, u ] of w ) { on.push( carts[ j ].indexOf( rb ) & 255 ); share.push( u ); }
        }
        from.push( on.length );
      }
      at[ i + 1 ] = b.length;
    }
    W.i = end;
    if ( end < n ) return null;
    vx.ix.flatting = null;
    vx.ix.w = [];   // (they stand in the lists now)
    return ( vx.flat = vx.ix.flat = { of, at, b: Uint16Array.from( b ), k: Float64Array.from( k ), plain: ! carts.some( Boolean ), from: Uint32Array.from( from ), on: Uint8Array.from( on ), share: Float64Array.from( share ) } );
  }

  // how far a point is from a bone (its nearest point), squared; not below m: m
  _nearest( b, x, y, z, m ) { return b.whole ? b.tree.near( x, y, z, m ) : b.tree.nearIn( x, y, z, m, b.lo, b.hi, b.take ); }

  // (2026-12-23) a tendon that is kept clear of a bone (sheets: clear) is not fastened to it, it only lies on it: that bone holds
  // every point of it alike, as one HOLD away would. By the true distance the deep face of the quadriceps tendon stayed on the
  // femur while its outer face went with the kneecap: as the knee bent, its edges were torn into teeth (edges up to 10 times
  // their length, others folded), and so were the ends of the vasti that ride on it. Now its share of the kneecap falls off
  // evenly with the distance from the kneecap alone, and no edge grows to more than 3 times its length
  _keptOf( part, bones ) { return bones.kept ??= bones.findIndex( ( b ) => b.id === this.data.sheets?.[ part.def?.id ]?.clear ); }

  // The six of the bones nearest to a place (end: of the bones of that end of a strap alone), the nearest first, into SIX and FAR;
  // how many. When the first is less than 2.5 mm off it alone is sure: nothing more is asked of a point that lies on a bone.
  // The last place's six are looked at first: points come one beside the other, and what is found early keeps the search short.
  _six( bones, x, y, z, end ) {
    const last = bones.last ||= {
      was: [ 0, 1, 2 ].map( () => new Int32Array( 6 ) ), had: [ 0, 0, 0 ], seen: new Uint8Array( bones.length ), hit: new Int32Array( bones.length ).fill( - 1 ),
      boxes: Float64Array.from( bones.flatMap( ( b ) => [ 0, 1, 2 ].map( ( k ) => Math.max( b.lo[ k ], b.tree.B[ k ] ) ).concat( [ 0, 1, 2 ].map( ( k ) => Math.min( b.hi[ k ], b.tree.B[ 3 + k ] ) ) ) ) )
    };
    const h = end === undefined ? 2 : end, was = last.was[ h ], many = last.had[ h ], { seen, boxes, hit } = last;
    let n = 0;
    for ( let j = 0; j < many + bones.length; j ++ ) {
      const i = j < many ? was[ j ] : j - many;
      if ( j < many ) seen[ i ] = 1; else if ( seen[ i ] ) { seen[ i ] = 0; continue; } else if ( end !== undefined && bones[ i ].end !== end ) continue;
      const on = n > 0 && FAR[ 0 ] < ON_BONE, most = on ? FAR[ 0 ] : n < 6 ? Infinity : FAR[ 5 ], above = most * ( 1 + Number.EPSILON ) + Number.MIN_VALUE;   // (as far off, but earlier in the list: it counts)
      let d = HOLD * HOLD;
      if ( i !== bones.kept ) {
        const o = i * 6, a = Math.max( boxes[ o ] - x, 0, x - boxes[ o + 3 ] ), b = Math.max( boxes[ o + 1 ] - y, 0, y - boxes[ o + 4 ] ), c = Math.max( boxes[ o + 2 ] - z, 0, z - boxes[ o + 5 ] );
        if ( a * a + b * b + c * c >= above ) continue;
        // (the point of this bone that was nearest last time is a good first guess)
        const { tree } = bones[ i ], g = hit[ i ];
        let most0 = above;
        if ( g >= 0 ) { const { P } = tree, dx = P[ g ] - x, dy = P[ g + 1 ] - y, dz = P[ g + 2 ] - z; most0 = Math.min( above, ( dx * dx + dy * dy + dz * dz ) * ( 1 + Number.EPSILON ) + Number.MIN_VALUE ); }
        d = this._nearest( bones[ i ], x, y, z, most0 );
        if ( tree.hit < 0 ) continue;   // (none nearer than the sixth)
        hit[ i ] = tree.hit;
      }
      if ( d > most || d === most && most < Infinity && i > SIX[ on ? 0 : 5 ] ) continue;
      let k = n < 6 ? n ++ : 5;
      while ( k > 0 && ( FAR[ k - 1 ] > d || FAR[ k - 1 ] === d && SIX[ k - 1 ] > i ) ) { FAR[ k ] = FAR[ k - 1 ]; SIX[ k ] = SIX[ k - 1 ]; k --; }
      FAR[ k ] = d; SIX[ k ] = i;
    }
    for ( let k = 0; k < n; k ++ ) was[ k ] = SIX[ k ];
    last.had[ h ] = n;
    return n;
  }

  // a place's shares of those bones, into SHARE (which ones: SIX); how many
  _shares( bones, x, y, z, end ) {
    let n = this._six( bones, x, y, z, end );
    // a point lying on a bone (within 2.5 mm, as tests/motion_attach.mjs counts it) goes with that bone alone: a
    // tendon pressed between two bones (the rotator cuff under the acromion, over the head of the humerus) was
    // dragged halfway by the other one (arm thread 2026-12-18)
    if ( Math.sqrt( FAR[ 0 ] ) < 0.0025 ) { SHARE[ 0 ] = 1; return 1; }
    const least = n > 5 ? nearness( Math.sqrt( FAR[ -- n ] ) ) * 0.999 : 0;
    let sum = 0, c = 0;
    for ( let k = 0; k < n; k ++ ) { const w = nearness( Math.sqrt( FAR[ k ] ) ) - least; if ( w > 0 ) { SHARE[ c ] = w; SIX[ c ++ ] = SIX[ k ]; sum += w; } }
    sum ||= 1;
    for ( let k = 0; k < c; k ++ ) SHARE[ k ] /= sum;
    return c;
  }

  // a point's weights over those bones: the five nearest, inverse distance to the 4th power less that of the sixth (cached by
  // point). (2026-12-22: of the three nearest alone, one came in or dropped out all at once from one point to the next: a kink
  // in the belly wall as the trunk bends, spikes behind the bent knee; to the 3rd power the muscles behind the bent knee ran
  // half as much again into each other)
  _skinWeights( part, bones, R0 ) {
    const cache = bones.known || ( bones.known = new Map() );
    // (perf: by the point's index while a mesh is bent, see _free)
    const vx = this._vx, ix = vx && this._ix( part, vx );
    if ( ix && bones.own && vx.g === part._ownBones.g ) return bones.own[ vx.i ];   // (a part that says which bone each point lies on, _ownBones)
    if ( ix && ix.bones !== bones ) { ix.bones = bones; ix.w = new Array( vx.n ); }
    if ( ix && ix.w[ vx.i ] ) return ix.w[ vx.i ];
    const key = ix ? null : R0.x.toFixed( 5 ) + ',' + R0.y.toFixed( 5 ) + ',' + R0.z.toFixed( 5 );
    let w = key && cache.get( key );
    if ( w ) return w;
    const { x, y, z } = R0;
    this._keptOf( part, bones );
    // the weights of the bones of one end (or of all), and how far off the nearest of them is
    const share = ( end ) => { const c = this._shares( bones, x, y, z, end ), off = Math.sqrt( FAR[ 0 ] ); return { off, w: Array.from( { length: c }, ( _, j ) => [ SIX[ j ], SHARE[ j ] ] ) }; };
    // (2026-12-22: a muscle between the shoulder and the spine shortens and lengthens evenly: a point goes by how far along it
    // lies between its two ends, the outer tenths whole with their own end. By the nearest bone alone all of the way was
    // taken up in one narrow band, which folded: the levator scapulae and the trapezius as the shoulder rises)
    if ( ! bones.two ) w = share().w;
    else {
      const a = share( 0 ), b = share( 1 ), way = ( e, off ) => {
        const at = bones.two[ e ]; let m = at ? Infinity : off * off;
        for ( let i = 0; at && i < at.length; i += 3 ) m = Math.min( m, ( at[ i ] - x ) ** 2 + ( at[ i + 1 ] - y ) ** 2 + ( at[ i + 2 ] - z ) ** 2 );
        return Math.sqrt( m );
      };
      const p = way( 0, a.off ), q = way( 1, b.off ), on = ( e, o ) => ! bones.two[ e ] && o.off < 0.0025;
      const k = on( 0, a ) ? 0 : on( 1, b ) ? 1 : Math.pow( Math.min( 1, Math.max( 0, ( p / ( p + q ) - 0.1 ) / 0.8 ) ), bones.pow );
      w = [ ...a.w.map( ( [ i, x ] ) => [ i, x * ( 1 - k ) ] ), ...b.w.map( ( [ i, x ] ) => [ i, x * k ] ) ].filter( ( [ , x ] ) => x > 0 ).sort( ( p, q ) => q[ 1 ] - p[ 1 ] );
    }
    if ( ix ) ix.w[ vx.i ] = w; else cache.set( key, w );
    return w;
  }

  // (what glides asks for the full action first)
  _readyFor( plan ) { if ( ! this._full && [ ...plan.values() ].some( ( e ) => e.glide ) ) { this._full = this._planFull(); for ( const e of this._full.values() ) e.k = 0; } }

  // how far from rest it starts (the arm overhead: degrees); a Play goes there first (lead: 0 at rest .. 1 there)
  get starts() { return Math.max( 0, ...[ ...this.motions, ...this.contracts ].map( ( x ) => Math.abs( x.from || 0 ) ) ); }

  // t: 0 rest .. 1 the full action. (poses: the movement worked out ahead, js/play_poses.js; keys: they are what this frame
  // is made from)
  set( t ) {
    this.t = t;
    const v = this.v;
    this.keys = this.poses?.at( t, this.lead ) ? this.poses : null;
    if ( this.keys && this._light( t ) ) return;
    if ( this.light ) this._notLight();
    this.drape?.pose( this.lead < 1 ? this.lead - 1 : t );
    const plan = this._plan( t );
    for ( const id of this.plan.keys() ) if ( ! plan.has( id ) ) this._reset( id );
    this.plan = plan;
    this._readyFor( plan );
    const late = this._afloat( plan );
    for ( const [ id, e ] of plan ) if ( ! late.has( id ) ) this._pose( id, e );
    if ( late.size ) allNow( this._onTop( plan, late, ( id ) => this._shapeNow( id, plan.get( id ) ) ) );
    for ( const id of late.keys() ) this._pose( id, plan.get( id ) );
    this._around( plan );
    v._motionRelines = () => { if ( this.plan === plan ) { this._lines( plan ); v.requestRender?.( true ); } };
    this._lines( plan );
    this.look();
  }

  _bends( e ) { return !! ( e.own || e.bends.length || e.k || e.contract || e.skin || e.pull || e.glide || e.sheet || e.rides || e.drape || e.lifts ); }

  _stand( part, M ) {
    if ( M ) part.mesh.matrix.copy( M ); else part.mesh.matrix.identity();
    part.hullMesh.matrix.copy( part.mesh.matrix );
    part.mesh.matrixWorldNeedsUpdate = part.hullMesh.matrixWorldNeedsUpdate = true;
  }

  // what the view does round the parts that move
  _around( plan ) {
    const v = this.v;
    v._motionParts = new Set( plan.keys() );
    // (the lines on what bends go along point by point, _lines; those on what turns whole stand where it stands: js/inner-lines.js)
    v._motionLines = new Set( [ ...plan ].filter( ( [ , e ] ) => this._bends( e ) ).map( ( [ id ] ) => id ) );
    // (2026-12-19) the faint ghost of neighbouring bones (the other arm, the spine's neighbours) is drawn as it stands
    // and cannot follow: while bones are turned it is left out, or it hung in the air where they had been
    v._motionGhostOff = [ ...plan ].some( ( [ id, e ] ) => e.M && v.parts.get( id )?.def?.layer !== 'muscle' );
    // (2026-12-21, the person: "Only during Play") the hidden bones of other regions that this Play moves, or that
    // its joints turn on (the still pelvis under the bending spine), are shown while it plays: their whole region
    const aux = new Set();
    const touch = ( id ) => { const q = v.parts.get( id ); if ( q?.aux ) aux.add( q.aux ); };
    for ( const [ id, e ] of plan ) if ( e.M ) touch( id );
    for ( const m of this.motions ) for ( const b of [ ...( this.data.joints[ m.joint ]?.bones || [] ), ...( m.rests_on || [] ) ] ) touch( b );
    const key = [ ...aux ].sort().join( ',' );
    if ( key !== ( v.auxOn ? [ ...v.auxOn ].sort().join( ',' ) : '' ) ) { v.auxOn = aux.size ? aux : null; v.applyVisibility?.(); }
  }

  // ---- a frame out of the poses, put together by the graphics chip -----------------------------------------------
  // (2026-12-23, the steady 60 frames a second goal) When the poses of what bends lie on the chip (js/together.js pose), all
  // that is left for a frame is where the parts stand that turn whole, and four numbers. The bent parts' own points are not
  // touched: whoever needs them on the page (a tap, a landmark's name, a part drawn on its own) asks for them (fresh).
  _light( t ) {
    const v = this.v, keys = this.keys, G = keys.groups;
    if ( ! G || ! keys.lined || ! v.together?.shows( keys ) ) return false;
    if ( this.light !== G ) this._toLight( G );
    keys.toChip();
    this._turnGroups( G, t );
    for ( const [ part, n ] of G.turning ) this._stand( part, n.M );
    v._motionParts = new Set( G.ids );   // (a new one says that something moved: js/viewer.js _frame)
    this.look();
    return true;
  }

  _toLight( G ) {
    const v = this.v, keys = this.keys;
    if ( this.light ) this._notLight();
    for ( const id of [ ...this.plan.keys() ] ) if ( ! G.plan.has( id ) ) this._reset( id );
    for ( const id of [ ...this.saved.keys() ] ) if ( ! G.bent.has( id ) ) this._restoreMesh( id );
    this._linesBack();
    this.plan = G.plan; this.light = G;
    for ( const id of G.bent ) {
      const part = v.parts.get( id ), g = part.mesh.geometry, s = this._rest( id, g );
      this.saved.set( id, s ); s.now = null;
      ( v._motionRest ||= new Map() ).set( g, s );
      Object.assign( g.userData, { restPos: s.pos, bent: true, fresh: () => this.fresh( id ) } );
      part.mesh.frustumCulled = false;
    }
    for ( const id of G.ids ) if ( ! G.of.get( id ) ) this._stand( v.parts.get( id ), null );
    this._around( keys.plans.at( - 1 ) );
    v._motionPoses = keys; v._motionFresh = () => this.freshAll();
    v._motionRelines = () => { this.set( this.t ); };   // (other lines have come on screen)
  }

  // the engine takes over again: the parts as they stand at rest, for it to bend
  _notLight() {
    const v = this.v;
    for ( const id of this.light.bent ) delete this.saved.get( id )?.g.userData.fresh;
    this.light = null;
    v._motionPoses = v._motionFresh = null;
  }

  // a bent part's own points, as this picture has them
  fresh( id ) {
    const s = this.light && this.saved.get( id );
    if ( ! s || s.now === this.keys.now ) return;
    s.now = this.keys.now;
    this._bendMesh( id, this.v.parts.get( id ), this.plan.get( id ) );
  }
  freshAll() { if ( this.light ) for ( const id of this.light.bent ) this.fresh( id ); }

  // What turns whole, in groups: parts that the same movements turn, one after the other, stand the same way in every picture,
  // so each such turn is worked out once for all of them. plans: the plan at some places of the Play; bent: the parts whose
  // poses hold what they do, a whole turn as well where they take one (turnsToo). null: a part does something else at one of those
  // places, and every picture needs its own plan
  _groupsOf( plans, places, bent, turnsToo ) {
    const lead = this.lead, { acts } = this._steps(), nodes = [], first = new Map(), by = new Map(), of = new Map(), turning = [], v = this.v;
    acts.forEach( ( list, i ) => {
      for ( const [ id, whole ] of list ) {
        if ( ! whole ) continue;
        const from = by.get( id ) || null, next = from ? from.next : first;
        let n = next.get( i );
        if ( ! n ) { next.set( i, n = { i, from, M: new THREE.Matrix4(), next: new Map(), at: [], used: false } ); nodes.push( n ); }
        by.set( id, n );
      }
    } );
    for ( const at of places ) { this.lead = at.lead; this._turnGroups( { nodes }, at.t ); for ( const n of nodes ) n.at.push( n.M.clone() ); }
    this.lead = lead;
    const same = ( A, B ) => { if ( A === B ) return true; const a = A ? A.elements : STILL, b = B ? B.elements : STILL; for ( let q = 0; q < 16; q ++ ) if ( a[ q ] !== b[ q ] ) return false; return true; };
    const plan = new Map(), ids = [ ...new Set( plans.flatMap( ( p ) => [ ...p.keys() ] ) ) ].filter( ( id ) => v.parts.get( id )?.mesh );
    for ( const id of ids ) {
      const want = plans.map( ( p ) => { const e = p.get( id ); return ! e || turnsToo.has( id ) && ! this._bends( e ) ? null : e.M; } ), fits = ( n ) => want.every( ( M, k ) => same( M, n ? n.at[ k ] : null ) );
      const n = fits( null ) ? null : fits( by.get( id ) || null ) ? by.get( id ) : nodes.find( fits );
      if ( n === undefined ) return null;
      of.set( id, n );
      plan.set( id, { M: n ? n.M : null, bends: [], k: 0, light: true } );
      if ( n ) { turning.push( [ v.parts.get( id ), n ] ); for ( let q = n; q; q = q.from ) q.used = true; }
    }
    for ( const n of nodes ) n.at = null;
    return { nodes: nodes.filter( ( n ) => n.used ), turning, of, ids, plan, bent };
  }
  _turnGroups( G, t ) {
    const turns = this.motions.map( ( m ) => this._turn( m, t ) );
    for ( const n of G.nodes ) if ( n.from ) n.M.multiplyMatrices( turns[ n.i ], n.from.M ); else n.M.copy( turns[ n.i ] );
  }

  // The veins and nerves of a plan that run under the skin: they come after the muscles, on which they stay (js/follow_afloat.js)
  _afloat( plan ) { return new Map( [ ...plan ].filter( ( [ , e ] ) => e.own?.t?.afloat ).map( ( [ id, e ] ) => [ id, e.own ] ) ); }
  // ... lifted clear of the muscles as these are now (shape: _shapeNow)
  * _onTop( plan, late, shape ) {
    const lifted = yield* float( late, shape );
    // (one that is not lifted and goes as a whole, or stands still, does that)
    for ( const id of late.keys() ) { const e = plan.get( id ); if ( ! lifted.has( id ) && e.whole !== undefined ) Object.assign( e, { M: e.whole, own: null, bends: [] } ); }
  }

  // one part as the plan has it: turned as a whole, and what bends of it bent
  _pose( id, e ) {
    const part = this.v.parts.get( id );
    if ( ! part?.mesh ) return;
    this._stand( part, e.M );
    if ( this._bends( e ) ) this._bendMesh( id, part, e );
    else this._restoreMesh( id );
  }

  // the options: highlight the affected muscles; show only them (and the bones)
  look() {
    const v = this.v;
    const tints = new Map();
    if ( this.highlight ) {
      // (in steps of a tenth: a handful of tones, not a new one every frame)
      const k = Math.round( smooth( 0, 0.6, this.t ) * 10 ) / 10;
      for ( const id of this.shortening ) tints.set( id, mixHex( REST_COLOUR, SHORT_COLOUR, 0.35 + 0.65 * k ) );
      for ( const id of this.stretched ) tints.set( id, mixHex( REST_COLOUR, LONG_COLOUR, 0.35 + 0.65 * k ) );
    }
    if ( tints.size || this._tinted ) v.setTints?.( tints.size ? tints : null );
    this._tinted = tints.size > 0;
    const only = this.only ? this.affected : null;
    const key = only ? [ ...only ].sort().join() : '';
    if ( key !== ( this._onlyKey || '' ) ) {
      this._onlyKey = key;
      v._motionOnly = only;
      v.applyVisibility?.();
    }
    v.requestRender?.( true );
  }

  _bendMesh( id, part, e ) {
    const g = part.mesh.geometry;
    let s = this.saved.get( id );
    if ( ! s || s.g !== g ) {
      s = this._rest( id, g );
      this.saved.set( id, s );
      ( this.v._motionRest ||= new Map() ).set( g, s ); // (js/inner-lines.js finds lines on the resting shape)
    }
    const pos = g.getAttribute( 'position' ), nrm = g.getAttribute( 'normal' );
    if ( ! ( this.keys?.put( id, g, pos.array, nrm?.array ) ?? this._bent( id, part, e, g, s, pos.array, nrm?.array ) ) ) {
      if ( s.bent ) { pos.array.set( s.pos ); pos.needsUpdate = true; if ( nrm && s.nrm ) { nrm.array.set( s.nrm ); nrm.needsUpdate = true; } s.bent = false; g.userData.bent = false; }
      return;
    }
    s.bent = true;
    pos.needsUpdate = true;
    if ( nrm ) nrm.needsUpdate = true;
    g.userData.restPos = s.pos; g.userData.bent = true;   // (the landmarks follow: js/follow.js)
    // (perf: the bounds a few times a second, not on every frame; the mesh is not culled while it is bent)
    const now = performance.now();
    if ( ! s.boundsAt || now - s.boundsAt > 250 ) { s.boundsAt = now; g.computeBoundingSphere(); }
    part.mesh.frustumCulled = false;
  }

  // a muscle as this pose has it, for what runs on it: null when it goes as a whole or is not in the view. (One of this
  // movement that stands as at rest just now is given too, at the first moment of a Play as a rule: a line that has moved
  // against it lies on it then as well, and would jump when the muscle begins to change)
  _shapeNow( id, e ) {
    const g = this.v.parts.get( id )?.mesh?.geometry;
    if ( ! g || ! e || e.M ) return null;
    const pos = g.getAttribute( 'position' ).array;
    if ( ! g.userData.bent ) return { g, rest: pos, pos };
    const s = this.saved.get( id );
    return s?.nrm && s.g === g && s.bent ? { g, rest: s.pos, pos } : null;
  }

  // a part's shape at rest, kept from one Play of this motion to the next.
  // (2026-12-28) The rows of numbers it came with stay as they are from now on, and the part gets a copy of them to be bent: what is
  // being found out about a shape a little at a time (js/play_poses.js) holds on to its rows. Play tapped in the middle of looking what
  // lies under a strap bent them meanwhile, and the biceps' aponeurosis lay 5 mm off or nowhere
  _rest( id, g ) {
    const bent = this.saved.get( id );
    if ( bent?.g === g ) return bent;
    const kept = ( this.kept ||= new Map() ).get( id );
    if ( kept?.g === g ) return kept;
    const u = g.userData;
    if ( ! u.atRest ) {
      const pos = g.getAttribute( 'position' ), nrm = g.getAttribute( 'normal' ), apart = u.bent && u.restPos;   // (apart: a sheet of cartilage that stands apart with its bones: js/riders.js has the shape at rest)
      u.atRest = { pos: apart || pos.array, nrm: nrm?.array };
      if ( ! apart ) pos.array = pos.array.slice();
      if ( nrm ) nrm.array = nrm.array.slice();
    }
    const s = { g, ...u.atRest };
    this.kept.set( id, s );
    return s;
  }

  // what is found out once for a whole part of this plan, before its points are asked for (in steps)
  * _ahead( part, e ) {
    if ( e.k > 0 && ! part._others ) yield* this._othersBy( part );   // (it swells as far as there is room)
    if ( e.sheet && ! this._knowsBeneath( part ) ) yield* this._lookBeneath( part );
    if ( ! e.glide ) return;
    const full = this._full.get( part.def.id );
    if ( ! this._glideMap ) yield* this._glidesIn();
    if ( full?.glide && ! full.lift ) yield* this._liftsOf( part, full );
  }
  // what all of its points go by, some more of them; true: that is known, or nothing bends it in this pose
  _goBy( part, e, g, s, some ) {
    const vx = this._vx = { g, n: s.pos.length / 3, i: 0, part: null, ix: null };
    vx.ix = this._ix( part, vx ); vx.part = part;
    return this._lies( e, vx.ix ) || ! e.skin || !! e.drape || !! this._flat( part, e.skin, s.pos, some );
  }

  // (perf pass 2) a muscle that only lies across a joint's plane, none of its points past it (the face's muscles
  // for the jaw's joint: 100 of them, all still): nothing to bend, once its weights are known
  // (and one that follows bones none of which turns in this motion: the face's muscles over the still skull)
  _lies( e, ix ) {
    if ( e.k || e.contract || e.pull || e.rides || e.lifts ) return false;
    if ( e.skin ) return e.skin.bones.every( ( b ) => ! e.skin.M.get( b.id ) );
    return e.bends.length > 0 && e.bends.every( ( b ) => { const a = ix.bw?.get( b.j ); return a && a.left <= 0 && a.max === 0; } );
  }

  // A part's points (and normals) in the plan's pose, from its shape at rest s { pos, nrm } into pos and nrm. False: nothing bends
  // it in this pose. from, to: only some of its points; what the points go by must be known then (_flat)
  _bent( id, part, e, g, s, pos, nrm, from = 0, to = s.pos.length / 3 ) {
    const R0 = new THREE.Vector3(), P = new THREE.Vector3(), N = new THREE.Vector3(), Q = new THREE.Vector3();
    const vx = this._vx = { g, n: s.pos.length / 3, i: 0, part: null, ix: null };
    vx.ix = this._ix( part, vx ); vx.part = part;
    if ( this._lies( e, vx.ix ) ) { this._vx = null; return false; }
    const f = e.skin && ! e.drape && this._flat( part, e.skin, s.pos );
    const up = e.lifts ? this._raised( e.lifts, s.pos, s.nrm ) : s;
    if ( e.drape ) e.drape.mesh( id, s.pos, s.nrm, pos, nrm );
    else if ( e.own ) e.own.move( s.pos, s.nrm, pos, nrm );
    else if ( this._follows( e ) ) { this._carry( e.skin, f, up.pos, pos ); if ( nrm && s.nrm ) this._carryNormals( e.skin, f, up.nrm, nrm ); }
    else for ( let i = from; i < to; i ++ ) {
      const j = i * 3;   // (perf: written down here. Through toArray, which the whole app calls for rows of every kind, it was a third of the time)
      vx.i = i;
      R0.set( s.pos[ j ], s.pos[ j + 1 ], s.pos[ j + 2 ] );
      this._bendPoint( part, e, R0, P );
      pos[ j ] = P.x; pos[ j + 1 ] = P.y; pos[ j + 2 ] = P.z;
      if ( nrm && s.nrm && ! e.sheet && ! e.above && ! e.rides ) {
        N.set( up.nrm[ j ], up.nrm[ j + 1 ], up.nrm[ j + 2 ] );
        if ( e.skin ) {   // (the normal turns with the two bones that carry the point most, each by its share: with the nearest
          // alone a muscle bent over the knee fell into a light and a dark half with a ragged edge between them)
          const at = f.at[ i ], k = f.k[ at ], two = k < 0.98 && f.at[ i + 1 ] - at > 1, m = e.skin.by[ f.b[ at ] ].m || STILL, o = two ? e.skin.by[ f.b[ at + 1 ] ].m || STILL : m;
          if ( m !== STILL || o !== STILL ) {
            const l = two ? f.k[ at + 1 ] : 0, { x, y, z } = N;
            N.set( ( m[ 0 ] * k + o[ 0 ] * l ) * x + ( m[ 4 ] * k + o[ 4 ] * l ) * y + ( m[ 8 ] * k + o[ 8 ] * l ) * z, ( m[ 1 ] * k + o[ 1 ] * l ) * x + ( m[ 5 ] * k + o[ 5 ] * l ) * y + ( m[ 9 ] * k + o[ 9 ] * l ) * z,
              ( m[ 2 ] * k + o[ 2 ] * l ) * x + ( m[ 6 ] * k + o[ 6 ] * l ) * y + ( m[ 10 ] * k + o[ 10 ] * l ) * z ).normalize();
          }
        } else for ( const b of e.bends ) {
          const w = this._bendW( b.j, b.band, R0 );
          if ( w > 0 ) { Q.copy( N ).applyMatrix3( b.nr || ( b.nr = new THREE.Matrix3().setFromMatrix4( b.M ) ) ); N.lerp( Q, w ).normalize(); }
        }
        nrm[ j ] = N.x; nrm[ j + 1 ] = N.y; nrm[ j + 2 ] = N.z;
      }
    }
    this._vx = null;
    if ( ( e.sheet || e.above || e.rides ) && nrm && s.nrm && to === s.pos.length / 3 ) this._face( g, s, pos, nrm );   // (from all of its points)
    return true;
  }

  // the normals of a bent sheet, from its triangles: its own, turned as the surface there has turned
  _face( g, s, pos, nrm ) {
    const ix = g.index.array, unit = ( N ) => { for ( let i = 0; i < N.length; i += 3 ) { const l = Math.sqrt( N[ i ] * N[ i ] + N[ i + 1 ] * N[ i + 1 ] + N[ i + 2 ] * N[ i + 2 ] ) || 1; N[ i ] /= l; N[ i + 1 ] /= l; N[ i + 2 ] /= l; } return N; };
    const of = ( p, N ) => {
      N.fill( 0 );
      for ( let i = 0; i < ix.length; i += 3 ) {
        const a = ix[ i ] * 3, b = ix[ i + 1 ] * 3, c = ix[ i + 2 ] * 3;
        const ux = p[ b ] - p[ a ], uy = p[ b + 1 ] - p[ a + 1 ], uz = p[ b + 2 ] - p[ a + 2 ], vx = p[ c ] - p[ a ], vy = p[ c + 1 ] - p[ a + 1 ], vz = p[ c + 2 ] - p[ a + 2 ];
        const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
        N[ a ] += x; N[ a + 1 ] += y; N[ a + 2 ] += z; N[ b ] += x; N[ b + 1 ] += y; N[ b + 2 ] += z; N[ c ] += x; N[ c + 1 ] += y; N[ c + 2 ] += z;
      }
      return unit( N );
    };
    // (perf: the row for the bent shape is kept from picture to picture)
    const N0 = s.face ||= of( s.pos, new Float32Array( s.pos.length ) ), N1 = of( pos, s.faceNow ||= new Float32Array( pos.length ) ), R = s.nrm;
    for ( let i = 0; i < nrm.length; i ++ ) nrm[ i ] = R[ i ] + N1[ i ] - N0[ i ];
    unit( nrm );
  }

  _restoreMesh( id ) {
    const s = this.saved.get( id );
    // (2026-12-18) the geometry that was bent, whether or not it is still on screen: the first Play turns the view
    // in, the detailed level replaces the light one mid-motion, and the light one stayed bent (seen on zooming out)
    if ( s?.g?.getAttribute( 'position' ) ) {
      const g = s.g;
      if ( s.bent ) {   // (else its points lie as they do at rest: the graphics chip bent it, see _light)
        g.getAttribute( 'position' ).array.set( s.pos ); g.getAttribute( 'position' ).needsUpdate = true;
        if ( s.nrm ) { g.getAttribute( 'normal' ).array.set( s.nrm ); g.getAttribute( 'normal' ).needsUpdate = true; }
        g.computeBoundingSphere();
      }
      s.bent = g.userData.bent = false;
      delete g.userData.fresh;
    }
    if ( s?.g ) this.v._motionRest?.delete( s.g );
    const m = this.v.parts.get( id )?.mesh;
    if ( m ) m.frustumCulled = true;
    this.saved.delete( id );
  }

  // another level of detail came on screen: every bent geometry back to rest, then this pose again on the new one (if it is
  // being shown: a Play may only have been worked out ahead)
  relevel() {
    const on = this.plan.size > 0;
    if ( this.light ) this._notLight();
    for ( const id of [ ...this.saved.keys() ] ) this._restoreMesh( id );
    this._linesBack();
    this.poses = this.keys = this.kept = this.lineKept = null;
    for ( const id of on ? this.plan.keys() : this.v.parts.keys() ) { const part = this.v.parts.get( id ); if ( part ) part._skinBones = part._endBones = part._round = part._freeW = part._touch = part._near = part._ixs = part._others = part._roomW = part._hard = part._beneath = part._over = part._rideHash = null; }
    this._full = this._glides = this._glideMap = this._cartPts = this._known = this._finding = null;
    this.plan = new Map();
    if ( on ) this.set( this.t );
  }

  _reset( id ) {
    const part = this.v.parts.get( id );
    this._restoreMesh( id );
    if ( part?.mesh ) { part.mesh.matrix.identity(); part.hullMesh.matrix.identity(); part.mesh.matrixWorldNeedsUpdate = part.hullMesh.matrixWorldNeedsUpdate = true; }
  }

  // the crease and named lines of the bent parts: each end point moved as the surface under it
  _lines( plan ) {
    const L = this.v.innerLines;
    if ( ! L ) return;
    for ( const mesh of [ L.mesh, L.namedMesh ] ) {
      const g = mesh?.geometry, A = g?.getAttribute( 'aA' ), B = g?.getAttribute( 'aB' );
      if ( ! A || ! B || ! g.getAttribute( 'aPart' ) ) continue;
      const rest = this._lineRest( g );
      this.lineRest.set( g, rest );
      for ( const [ id, e ] of plan ) {
        const slot = L.slot.get( id ), runs = rest.runs.get( slot ), part = this.v.parts.get( id );
        if ( ! runs || ! part ) continue;
        const bends = this._bends( e );
        if ( ! bends && ! rest.moved.has( slot ) ) continue;
        if ( bends ) rest.moved.add( slot ); else rest.moved.delete( slot );   // (else: it only turns now, its lines as they were made)
        const own = this._listed( e, runs );
        for ( const run of runs ) {
          const [ start, n ] = run, ends = this._endsOf( rest, g, slot, run );
          for ( const [ k, dst ] of [ [ 0, A ], [ 1, B ] ] ) {
            if ( ! bends ) dst.array.set( ends[ k ], start * 3 );
            else if ( this.keys?.line( ends, k, dst.array, start * 3 ) ) { if ( e.M ) this._turnEnds( e.M, dst.array, dst.array, start * 3, start * 3, n ); }
            else if ( own ) this._listedEnds( own, plan, ends[ k ], dst.array, start * 3 );
            else this._bentEnds( id, part, e, ends[ k ], dst.array, start * 3 );
            dst.addUpdateRange( start * 3, n * 3 );
            dst.needsUpdate = true;
          }
        }
      }
    }
  }
  // which lines are whose, in one array of lines: each part's lie one after the other (js/inner-lines.js merge); and their ends at rest
  _lineRest( g ) {
    let rest = this.lineRest.get( g ) || this.lineKept?.get( g );
    if ( rest ) return rest;
    rest = { runs: new Map(), saved: new Map(), moved: new Set() };   // (moved: whose lines do not lie as they do at rest)
    const s = g.getAttribute( 'aPart' ).array;
    // (2026-12-19) a part may have more than one run (its baked lines and the creases found on it): every one
    // is kept; with only the last, a turned vertebra left its other lines hanging where it had been
    for ( let i = 0; i < s.length; ) { let k = i; while ( k < s.length && s[ k ] === s[ i ] ) k ++; ( rest.runs.get( s[ i ] ) || rest.runs.set( s[ i ], [] ).get( s[ i ] ) ).push( [ i, k - i ] ); i = k; }
    ( this.lineKept ||= new Map() ).set( g, rest );
    return rest;
  }
  _endsOf( rest, g, slot, [ start, n ] ) {
    const key = slot + ':' + start;
    if ( ! rest.saved.has( key ) ) rest.saved.set( key, [ 'aA', 'aB' ].map( ( name ) => g.getAttribute( name ).array.slice( start * 3, ( start + n ) * 3 ) ) );
    return rest.saved.get( key );
  }
  // what the ends of some lines go by, some more of them; true: that is known (as _goBy)
  _endsGoBy( part, e, src, some ) {
    const vx = this._vx = { g: src, n: src.length / 3, i: 0, part: null, ix: null };
    vx.ix = this._ix( part, vx ); vx.part = part;
    return ! e.skin || !! e.own || !! e.drape || !! this._flat( part, e.skin, src, some );
  }
  // the ends of some lines (src: as they lie at rest) in the plan's pose, into dst from `to` on. first, last: only some of them (_endsGoBy first)
  _bentEnds( id, part, e, src, dst, to, first = 0, last = Infinity ) {
    const n = src.length / 3;
    if ( e.own ) { e.own.lines( this._rest( id, part.mesh.geometry ).pos, src, dst, to ); return; }
    if ( ! this._bends( e ) ) { if ( e.M ) this._turnEnds( e.M, src, dst, 0, to, n ); else dst.set( src, to ); return; }
    // (perf: the end points' weights cached by index, as a mesh's points; src is this run's own resting copy)
    const vx = this._vx = { g: src, n, i: 0, part: null, ix: null }, P = new THREE.Vector3(), R0 = new THREE.Vector3();
    vx.ix = this._ix( part, vx ); vx.part = part;
    const f = e.skin && ! e.drape && this._flat( part, e.skin, src );
    if ( this._follows( e ) ) this._carry( e.skin, f, e.lifts ? this._raised( e.lifts, src ).pos : src, dst, to );
    else for ( let i = first; i < n && i < last; i ++ ) {
      const j = i * 3, k = to + j;
      vx.i = i;
      R0.set( src[ j ], src[ j + 1 ], src[ j + 2 ] );
      this._bendPoint( part, e, R0, P );
      if ( e.M ) P.applyMatrix4( e.M );
      dst[ k ] = P.x; dst[ k + 1 ] = P.y; dst[ k + 2 ] = P.z;
    }
    this._vx = null;
  }
  // (joint-surface cartilage on several bones, see _plan: while its lines are the listed ones, in their one
  // run, each line goes whole with the bone the list names for it) that list, or null
  _listed( e, runs ) { const list = e.skin?.lines; return list && runs.length === 1 && list.reduce( ( a, r ) => a + r[ 1 ], 0 ) === runs[ 0 ][ 1 ] ? list : null; }
  // the ends of listed lines: so many with the turn of this bone, so many with the next one's
  _listedEnds( list, plan, src, dst, to ) {
    let from = 0;
    for ( const [ b, k ] of list ) {
      const M = plan.get( b )?.M;
      if ( M ) this._turnEnds( M, src, dst, from, to + from, k ); else dst.set( src.subarray( from, from + k * 3 ), to + from );
      from += k * 3;
    }
  }
  // (as Vector3.applyMatrix4 does it, division and all)
  _turnEnds( M, src, dst, from, to, n ) {
    const m = M.elements;
    for ( let i = 0, a = from, o = to; i < n; i ++, a += 3, o += 3 ) {
      const x = src[ a ], y = src[ a + 1 ], z = src[ a + 2 ], w = 1 / ( m[ 3 ] * x + m[ 7 ] * y + m[ 11 ] * z + m[ 15 ] );
      dst[ o ] = ( m[ 0 ] * x + m[ 4 ] * y + m[ 8 ] * z + m[ 12 ] ) * w;
      dst[ o + 1 ] = ( m[ 1 ] * x + m[ 5 ] * y + m[ 9 ] * z + m[ 13 ] ) * w;
      dst[ o + 2 ] = ( m[ 2 ] * x + m[ 6 ] * y + m[ 10 ] * z + m[ 14 ] ) * w;
    }
  }

  _linesBack() {
    for ( const [ g, rest ] of this.lineRest ) {
      const A = g.getAttribute( 'aA' ), B = g.getAttribute( 'aB' );
      rest.moved.clear();
      if ( ! A || ! B ) continue;
      for ( const [ key, [ a0, b0 ] ] of rest.saved ) {
        const start = + key.split( ':' )[ 1 ], n = a0.length / 3;
        A.array.set( a0, start * 3 ); B.array.set( b0, start * 3 );
        A.addUpdateRange( start * 3, n * 3 ); B.addUpdateRange( start * 3, n * 3 );
      }
      A.needsUpdate = B.needsUpdate = true;
    }
    this.lineRest.clear();
  }

  stop() {
    if ( this.light ) this._notLight();
    for ( const id of this.plan.keys() ) this._reset( id );
    for ( const id of [ ...this.saved.keys() ] ) this._restoreMesh( id );
    this._linesBack();
    this.plan = new Map();
    this.v._motionParts = this.v._motionLines = null;
    this.v._motionRelines = null;
    this.v._motionGhostOff = false;
    if ( this.v.auxOn ) { this.v.auxOn = null; this.v.applyVisibility?.(); }
    // (the colours put back: none, then whatever the Relations tab paints)
    if ( this._tinted ) { this.v.setTints?.( null ); this._tinted = false; window.skullApp?.relations?.sync?.(); }
    if ( this.v._motionOnly ) { this.v._motionOnly = null; this._onlyKey = ''; this.v.applyVisibility?.(); }
    this.v.requestRender?.( true );
  }
}
