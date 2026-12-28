// Where a Play is looked at from. The person, 2026-12-18: "when playing animation on a part the view should rotate to the
// side where that part is", and the same day: "some buttons make the view switch angles too much". Both hold here: the view
// turns only when there would be nothing to see from where one looks: the muscle is hidden, that is less than a third as much
// of it shows as from its own side, or its movement is (it goes straight towards the eye). Else the angle stays as it is, and
// the view only goes back as far as the movement needs.
// A muscle that others cover from every side: what hides it goes see-through while the Play runs, as the other layers do in
// "Only this", and comes back after; nothing is hidden or switched off (coordinator, 2026-12-22, after the person's "nothing
// moves": the Play of a voice box muscle showed nothing but a blue outline). Only that: the person, the same day: "Some of the
// tendons disappear when the animation play loke the achilles heel", "Some animations ghost adjacent muscles", "Even the
// muscles that are affected". So a part goes see-through only when it alone hides a good share of the muscle and one sees a
// good deal more without it, and even then its tendons stay solid; what lies beside the muscle or just reaches over its edge
// stays as it is, and so does, always, every muscle that works, is stretched or is pulled along, with their tendons, and every
// bone that moves. Where those hide the muscle, the view turns to the side where most of it shows, and where none does, the
// blue layer over the selected part tells where it is.
import * as THREE from 'three';
import { allNow } from './turns.js';

const CELLS = 64;     // the muscles' longest way is this many cells of the picture they are drawn into
const OVER = 0.002;   // (metres) another part hides them where it lies this much nearer to the eye
const ENOUGH = 1 / 3; // seen well enough: at least this share of what shows from their own side ...
const MORE = 0.8;     // ... or, when they are hidden where one looks, this share of it
const CLEAR = 1 / 2, ACROSS = 0.8; // ... and through what goes see-through: at least this much as clearly (sight's clear); from the far side, with their own side turned away, this much
const FLAT = 1 / 2;   // the movement is seen when at least this share of its way does not go straight towards the eye or away from it
const FARTHEST = 8;   // (metres) no Play is looked at from further away
const HIDDEN = 1 / 4; // a muscle is hidden, or deep, when less than this share of its picture shows
const HIDES = 1 / 4;  // what goes see-through for a deep one: a part that alone hides at least this share of it ...
const GAINS = 1 / 8;  // ... without which at least this much more of it is seen ...
const WELL = 0.6;     // ... and no more of them than it takes to see this much of it (none at all where it would stay hidden even so)
const BLUE = 0.2;     // (see sight)
const LESS = 0.4;     // a side they are hidden from, whatever goes see-through there, counts so much less than one that shows them as they are
const NAMED = 3;      // the side the data names stands, unless the muscles are seen so many times better from another
const SEEN = 0.055, SIZE = 0.15; // it can be followed when the movement's way takes up this much of the free screen's shorter side, and the muscle this much ...
const CLOSER = 0.45;  // ... but the view never moves in further than until muscle and movement fill this much of it
const SWEEP = 0.4;    // (metres) a limb that goes this far stays in the picture on all its way, however small the muscle is
const SMALL = 0.15;   // (metres) what moves has to be seen too when it is no larger than this (toes, fingers, the hyoid bone, the voice box's cartilages); a limb is seen by the muscles it carries

// a part's resting points (bent by a Play: js/muscle_motion.js keeps them aside)
const restOf = ( g ) => {
  if ( g.userData.bent && g.userData.restPos ) return g.userData.restPos;
  const a = g.getAttribute( 'position' );
  if ( ! a.isInterleavedBufferAttribute && ! a.normalized && a.itemSize === 3 ) return a.array;
  const out = new Float32Array( a.count * 3 );
  for ( let i = 0; i < a.count; i ++ ) { out[ 3 * i ] = a.getX( i ); out[ 3 * i + 1 ] = a.getY( i ); out[ 3 * i + 2 ] = a.getZ( i ); }
  return out;
};

// The red of a muscle, its belly (js/cel-material.js: the colour's alpha, 1 belly, 0 tendon): a test for a point of it; none
// where there is no such mark
const redOf = ( g ) => { const a = g.getAttribute( 'color' ); return a?.itemSize === 4 ? ( i ) => a.getW( i ) > 0.5 : null; };
// (the belly is what is looked for of a muscle that plays; all of it when it is all tendon)
const bellyOf = ( g ) => {
  const red = redOf( g );
  if ( red && g.userData.belly === undefined ) { const c = g.getAttribute( 'color' ).count; let n = 0; for ( let i = 0; i < c; i ++ ) if ( red( i ) ) n ++; g.userData.belly = n > 0.05 * c; }
  return red && g.userData.belly ? red : null;
};

// The picture of the muscles ids for an eye that stands in the direction dir (the model's own frame): cells of cell x cell
// metres; n of them show the muscles (their bellies), free of those have nothing in front; hides: each part that lies in front
// of some of them, with the list of those; red: of which not its tendon does; over: in how many parts' lists (hides) each cell
// stands. drawn( id, part ): the parts that are, or will be, drawn.
export const look = ( ...a ) => allNow( lookSteps( ...a ) );
// (the same a little at a time: it stops after each part it has drawn)
export function* lookSteps( viewer, ids, dir, drawn, cells = CELLS ) {
  const own = new Set( ids ), e = dir.clone().normalize(), box = new THREE.Box3(), c = new THREE.Vector3();
  const u = new THREE.Vector3( 0, 1, 0 ).cross( e );
  if ( u.lengthSq() < 1e-6 ) u.set( 1, 0, 0 );
  u.normalize();
  const w = e.clone().cross( u );
  const mine = ids.map( ( id ) => viewer.parts.get( id )?.mesh?.geometry ).filter( Boolean );
  for ( const g of mine ) { if ( ! g.boundingBox ) g.computeBoundingBox(); box.union( g.boundingBox ); }
  const hides = new Map(), red = new Map();
  if ( box.isEmpty() ) return { cell: 0, n: 0, free: 0, hides, red, over: [] };
  // the picture: the box's corners give its frame and the size of a cell
  const span = ( b, a ) => {
    let lo = Infinity, hi = - Infinity;
    for ( let k = 0; k < 8; k ++ ) { c.set( k & 1 ? b.max.x : b.min.x, k & 2 ? b.max.y : b.min.y, k & 4 ? b.max.z : b.min.z ); const d = c.dot( a ); lo = Math.min( lo, d ); hi = Math.max( hi, d ); }
    return [ lo, hi ];
  };
  const size = box.getSize( new THREE.Vector3() ), long = Math.max( size.x, size.y, size.z ), cell = long / cells, nearer = Math.min( OVER, long * 0.03 );
  const U = span( box, u ), V = span( box, w ), D = span( box, e );
  const nx = Math.ceil( ( U[ 1 ] - U[ 0 ] ) / cell ) + 1, ny = Math.ceil( ( V[ 1 ] - V[ 0 ] ) / cell ) + 1;
  const depth = new Float32Array( nx * ny ).fill( - Infinity ), last = new Uint16Array( nx * ny ), pale = new Uint16Array( nx * ny ), over = new Uint16Array( nx * ny );
  let n = 0, free = 0, nth = 0;
  // every triangle of a part, drawn into the cells whose middle it covers: at( cell, its distance towards the eye, one of its
  // corners, the nearest ); red: only those with a corner in its belly
  const draw = ( g, at, red = null ) => {
    const p = restOf( g ), n = p.length / 3, q = new Float32Array( n * 3 ), ix = g.index?.array, m = ix ? ix.length : n;
    const { x: ux, y: uy, z: uz } = u, { x: wx, y: wy, z: wz } = w, { x: ex, y: ey, z: ez } = e, u0 = U[ 0 ], v0 = V[ 0 ];
    for ( let i = 0; i < q.length; i += 3 ) {
      const x = p[ i ], y = p[ i + 1 ], z = p[ i + 2 ];
      q[ i ] = ( x * ux + y * uy + z * uz - u0 ) / cell; q[ i + 1 ] = ( x * wx + y * wy + z * wz - v0 ) / cell; q[ i + 2 ] = x * ex + y * ey + z * ez;
    }
    for ( let i = 0; i < m; i += 3 ) {
      const a = 3 * ( ix ? ix[ i ] : i ), b = 3 * ( ix ? ix[ i + 1 ] : i + 1 ), d = 3 * ( ix ? ix[ i + 2 ] : i + 2 );
      if ( red && ! red( a / 3 ) && ! red( b / 3 ) && ! red( d / 3 ) ) continue;
      const ax = q[ a ], ay = q[ a + 1 ], bx = q[ b ], by = q[ b + 1 ], dx = q[ d ], dy = q[ d + 1 ];
      const x0 = Math.max( 0, Math.ceil( Math.min( ax, bx, dx ) ) ), x1 = Math.min( nx - 1, Math.floor( Math.max( ax, bx, dx ) ) );
      if ( x0 > x1 ) continue;
      const y0 = Math.max( 0, Math.ceil( Math.min( ay, by, dy ) ) ), y1 = Math.min( ny - 1, Math.floor( Math.max( ay, by, dy ) ) );
      const area = ( bx - ax ) * ( dy - ay ) - ( by - ay ) * ( dx - ax );
      if ( y0 > y1 || Math.abs( area ) < 1e-9 ) continue;
      for ( let y = y0; y <= y1; y ++ ) for ( let x = x0; x <= x1; x ++ ) {
        const s = ( ( bx - x ) * ( dy - y ) - ( by - y ) * ( dx - x ) ) / area, t = ( ( dx - x ) * ( ay - y ) - ( dy - y ) * ( ax - x ) ) / area;
        if ( s >= 0 && t >= 0 && s + t <= 1 ) at( y * nx + x, s * q[ a + 2 ] + t * q[ b + 2 ] + ( 1 - s - t ) * q[ d + 2 ], ( s > t ? s > 1 - s - t ? a : d : t > 1 - s - t ? b : d ) / 3 );
      }
    }
  };
  for ( const g of mine ) draw( g, ( k, z ) => { if ( z > depth[ k ] ) depth[ k ] = z; }, bellyOf( g ) );
  for ( const [ id, part ] of viewer.parts ) {
    const g = ! own.has( id ) && drawn( id, part ) && part.mesh?.geometry;
    if ( ! g ) continue;
    if ( ! g.boundingBox ) g.computeBoundingBox();
    // (away from the picture, or wholly behind the muscles: covers nothing)
    const pu = span( g.boundingBox, u ), pv = span( g.boundingBox, w );
    if ( pu[ 1 ] < U[ 0 ] || pu[ 0 ] > U[ 1 ] || pv[ 1 ] < V[ 0 ] || pv[ 0 ] > V[ 1 ] || span( g.boundingBox, e )[ 1 ] < D[ 0 ] ) continue;
    const list = [], isRed = redOf( g );
    nth ++;   // (each cell once for a part, however many of its triangles lie there)
    draw( g, ( k, z, i ) => {
      if ( depth[ k ] === - Infinity || z <= depth[ k ] + nearer ) return;
      if ( last[ k ] !== nth ) { last[ k ] = nth; over[ k ] ++; list.push( k ); }
      if ( isRed && ! isRed( i ) ) pale[ k ] = nth;
    } );
    yield;
    if ( ! list.length ) continue;
    hides.set( id, list );
    red.set( id, isRed ? list.filter( ( k ) => pale[ k ] !== nth ) : list );
  }
  for ( let k = 0; k < depth.length; k ++ ) if ( depth[ k ] > - Infinity ) { n ++; if ( ! over[ k ] ) free ++; }
  return { cell, n, free, hides, red, over };
}

// What an eye in the direction dir sees of the muscles ids (square metres). own: all of their picture; shown: what of it
// nothing hides; hidden: that is less than HIDDEN of it; through: the parts that go see-through for it then, a Set (none for
// muscles that can be seen; solid: the parts that never do): their red does, their tendon stays (js/viewer.js setSeeThrough);
// clear: how clearly they are seen so: through one part that goes see-through half as well as with nothing in front, through two
// a third ..., and through what stays as it is, where only the blue layer over the selected part tells where they are, a fifth
// of that. In steps, as all that follows here (js/turns.js): a look at the muscles takes as long as one to three pictures.
export function* sight( viewer, ids, dir, drawn, solid, cells = CELLS ) {
  const l = yield* lookSteps( viewer, ids, dir, drawn, cells ), a = l.cell ** 2, hidden = l.free < HIDDEN * l.n, left = l.over.slice();
  const through = new Set( hidden ? [ ...l.red.keys() ].filter( ( id ) => l.red.get( id ).length >= HIDES * l.n && ! solid.has( id ) ) : [] );
  let seen = l.free;   // (left: in how many parts that stay as they are each cell stands; seen: the cells that stand in none)
  const goes = ( id ) => { for ( const k of l.red.get( id ) ) if ( -- left[ k ] === 0 ) seen ++; };
  const stays = ( id ) => { through.delete( id ); for ( const k of l.red.get( id ) ) if ( left[ k ] ++ === 0 ) seen --; };
  const gain = ( id ) => l.red.get( id ).reduce( ( n, k ) => n + ( left[ k ] === 0 ), 0 );
  through.forEach( goes );
  while ( through.size ) {
    // the one that matters least stays as it is, as long as it hides little of what the others let one see, or enough is seen
    const least = [ ...through ].map( ( id ) => ( { id, gain: gain( id ) } ) ).reduce( ( a, b ) => ( b.gain < a.gain ? b : a ) );
    if ( least.gain >= GAINS * l.n && seen - least.gain < WELL * l.n ) break;
    stays( least.id );
  }
  if ( seen < HIDDEN * l.n ) [ ...through ].forEach( stays );
  let clear = l.free;
  for ( const k of new Set( [ ...l.hides.values() ].flat() ) ) clear += ( left[ k ] ? BLUE : 1 ) / ( 1 + l.over[ k ] );
  return { own: l.n * a, shown: l.free * a, clear: clear * a, hidden, through };
}

const here = ( viewer ) => new THREE.Vector3( ...viewer._eyeDir() );
// what is drawn now, or will be once the Play runs (aux: the hidden regions whose bones it brings along); away: a layer one looks
// through already. What this Play has made see-through counts as drawn, or it would come back at the next look
export const drawnNow = ( viewer ) => new Set( [ ...viewer.parts ].filter( ( [ , p ] ) => ! p.aux && p.mesh?.visible && ! p.away ).map( ( [ id ] ) => id ) );
export const drawnWith = ( aux, now ) => ( id, part ) => ( part.aux ? aux.has( part.aux ) : now.has( id ) );
const lengthOf = ( viewer, ids ) => {
  const box = new THREE.Box3(), size = new THREE.Vector3();
  for ( const id of ids ) { const b = viewer.parts.get( id )?.def.bbox; if ( b ) { box.expandByPoint( size.fromArray( b.min ) ); box.expandByPoint( size.fromArray( b.max ) ); } }
  return box.isEmpty() ? 0 : Math.max( ...box.getSize( size ).toArray() );
};

// the bones and cartilages the muscles ids move, when they are small (keep: the parts that act or move)
const littleOnes = ( viewer, ids, keep ) => {
  const moved = [ ...keep || [] ].filter( ( id ) => ! ids.includes( id ) && viewer.parts.has( id ) && viewer.parts.get( id ).def.layer !== 'muscle' );
  return moved.length && lengthOf( viewer, moved ) <= SMALL ? moved : [];
};

// What eyes in several directions see of the muscles ids (drawn, solid: see sight). From each side they are looked at only once: so
// a look that was got ready while the card was open (js/motion_ui.js) is there at once when Play is tapped.
export class Sights {
  constructor( viewer, ids, drawn, solid ) { Object.assign( this, { viewer, ids, drawn, solid } ); this.known = new Map(); }
  * _once( key, steps ) { if ( ! this.known.has( key ) ) this.known.set( key, yield* steps() ); return this.known.get( key ); }
  from( dir, cells = CELLS ) { return this._once( [ cells, ...dir.toArray() ].join(), () => sight( this.viewer, this.ids, dir, this.drawn, this.solid, cells ) ); }
  // how much of the small things they move an eye in the direction dir sees, past what goes see-through for the muscles
  ofMoved( moved, dir, through, cells = CELLS ) {
    const { viewer, drawn } = this;
    return this._once( [ 'moved', cells, ...dir.toArray(), ...through ].join(), function* () {
      const l = yield* lookSteps( viewer, moved, dir, ( id, part ) => drawn( id, part ) && ! through.has( id ), cells );
      return l.n ? { area: l.free * l.cell ** 2, share: l.free / l.n } : { area: 0, share: 1 };
    } );
  }
}

// how much of a movement's way an eye in the direction dir sees (0: it goes straight towards the eye or away from it, the
// fingers closing seen from their side)
const flat = ( way, dir ) => ( way ? Math.sqrt( Math.max( 0, 1 - ( way.dot( dir ) / way.length() ) ** 2 ) ) : 1 );

// The side a Play is seen from: where the muscles, and the small things they move, can be seen best, with as little as possible
// in front; the present side, or one near it, when it is about as good. axis: the joint's; looking along it the movement is seen
// flat on, so that side gains; way: the movement's (js/muscle_motion.js extent). From below only for what lies there (the sole,
// the pelvic floor). from: the side its data names (tools/motions/known.py), which stands unless they are hidden there and seen
// far better from another.
export function* ownSide( S, { axis = null, way = null, keep = new Set(), from = null } = {} ) {
  const now = here( S.viewer ), sides = [ now ], moved = littleOnes( S.viewer, S.ids, keep ), at = ( d ) => S.from( d, 24 );
  const named = from && ( yield* at( from ) );
  if ( named && ( ! named.hidden || named.clear * NAMED > named.own ) ) return from;
  for ( const x of [ - 1, 0, 1 ] ) for ( const y of [ - 1.5, - 0.5, 0, 0.5 ] ) for ( const z of [ - 1, 0, 1 ] ) if ( x || z ) sides.push( new THREE.Vector3( x, y, z ).normalize() );
  const worth = function* ( d, s, less = LESS ) {
    return s.clear * ( s.shown < ENOUGH * s.own ? less : 1 ) * ( moved.length ? 0.4 + 0.6 * ( yield* S.ofMoved( moved, d, s.through, 24 ) ).share : 1 ) *
      ( 1 + 0.15 * d.dot( now ) ) * ( axis ? 0.65 + 0.35 * Math.abs( d.dot( axis ) ) : 1 ) * Math.min( 1, 0.4 + flat( way, d ) ) * ( 1 + 0.3 * Math.min( 0, d.y ) );
  };
  let best = null, most = 0;
  for ( const d of sides ) { const w = yield* worth( d, yield* at( d ) ); if ( ! best || w > most ) { best = d; most = w; } }
  return named && ( yield* worth( from, named, 1 ) ) * NAMED > most ? from : best;
}

// What goes see-through for the eye where it stands now (the model is turned while a deep muscle plays)
export function* throughNow( viewer, ids, aux, solid ) { return ( yield* sight( viewer, ids, here( viewer ), drawnWith( aux, drawnNow( viewer ) ), solid ) ).through; }

// From how far away a length of so many metres takes up this share of the free screen's shorter side.
function distanceFor( viewer, metres, share ) {
  const i = viewer.insets, tan = Math.tan( THREE.MathUtils.degToRad( viewer.camera.fov / 2 ) );
  return metres / ( share * 2 * tan * Math.min( viewer.width - i.left - i.right, viewer.height - i.top - i.bottom ) / viewer.height );
}

// The view on Play. S: the sights of the muscles that act (their solid: the parts that act or move, keep, and all that never go
// see-through besides, what works with the muscles or against them, what they pull along); to: { dir: from the model towards the eye, the muscles' own side; points: what the picture has to hold (both in
// the model's frame); way: the longest way the movement takes anything (js/muscle_motion.js extent); closer: it turns no joint
// (the face's, the throat's), so the view need not hold a limb's way; must: the least cosine between dir and where one looks
// from, else the view turns, whatever shows from there (the muscles behind the voice box) }.
// Returns { did: 'turned', 'moved' or 'kept', deep: hidden from their own side too, through: what goes see-through where they
// are then looked at (sight), share: how much of the muscles showed from where one looked, of what shows from their own side }.
// ready: only what all this takes to know is looked for; the view stays.
export function* playView( S, to, keep = new Set(), ready = false ) {
  const { viewer, ids } = S, now = here( viewer ), best = yield* S.from( to.dir ), seen = yield* S.from( now ), deep = best.hidden;
  const closer = deep || to.closer, { points, way } = to;
  // the points in the free part of the screen, clear of the bars as the home view is. An arm overhead reaches past its
  // region, so the farthest one may go gives way to it
  const c = viewer.controls;
  const frame = ( s, fill = viewer.section.homeFill ) => {
    const max = c.maxDistance;
    c.maxDistance = Math.max( max, FARTHEST );
    const f = viewer.fitOutline( s.theta, s.phi, fill, points );
    c.maxDistance = max;
    return f;
  };
  const scale = viewer.root.matrixWorld.getMaxScaleOnAxis(), farthest = distanceFor( viewer, lengthOf( viewer, ids ) * scale, SIZE );
  // a small muscle that turns a whole limb (the hip's short rotators): the view goes back only as long as the muscle can
  // still be followed, and the far end of the limb may leave the picture; not when the limb swings (the teres major)
  const whole = ( f ) => {
    if ( f.radius <= farthest || way?.length() > SWEEP ) return f;
    const box = new THREE.Box3(), at = new THREE.Vector3();
    for ( const id of ids ) { const b = viewer.parts.get( id )?.def.bbox; if ( b ) { box.expandByPoint( at.fromArray( b.min ) ); box.expandByPoint( at.fromArray( b.max ) ); } }
    return { radius: farthest, target: box.getCenter( at ).applyMatrix4( viewer.root.matrixWorld ).lerp( f.target, farthest / f.radius ) };
  };
  const fly = ( to ) => { viewer.reach = to.radius; c.maxDistance = Math.max( c.maxDistance, to.radius ); viewer.flyTo( to, 600 ); };
  const share = best.shown > 0 ? seen.shown / best.shown : 1;
  // it turns when the muscles are hidden from where one looks and their own side shows more of them; when they are hidden from
  // there too (the hip's short rotators), only if they show clearly more through what goes see-through there; and when the
  // movement cannot be seen from here but can from there: the small thing they move is hidden (the big toe from behind), or it
  // goes straight towards the eye here and a good deal less so there (the fingers closing, seen from their side)
  const moved = littleOnes( viewer, ids, keep ), sees = function* ( d, s ) { return ( yield* S.ofMoved( moved, d, s.through ) ).area; };
  const turn = ( deep ? seen.clear < ( now.dot( to.dir ) < 0 ? ACROSS : CLEAR ) * best.clear : share < ( seen.hidden ? MORE : ENOUGH ) ) || ( moved.length > 0 && ( yield* sees( now, seen ) ) < CLEAR * ( yield* sees( to.dir, best ) ) ) || ( flat( way, now ) < FLAT && flat( way, to.dir ) > Math.max( FLAT, 1.5 * flat( way, now ) ) ) || now.dot( to.dir ) < ( to.must ?? - 2 );
  if ( ready ) return null;
  const { through } = turn ? best : seen;
  const end = viewer.tween?.b, target = end ? end.target : viewer.controls.target;
  const radius = end ? end.radius : viewer.camera.position.distanceTo( target );
  const dir = turn ? viewer._toFrame( to.dir.clone().transformDirection( viewer.root.matrixWorld ) ) : viewer._direction(), f = whole( frame( dir ) );
  // a small movement or a small muscle (a toe, the hyoid bone, the ball of the thumb from its group's card, a muscle that
  // lies deep): nearer, until it can be followed
  let near = null;
  const close = Math.min( way ? distanceFor( viewer, way.length() * scale, SEEN ) : 0, farthest );
  if ( close < radius * 0.9 ) {
    near = frame( dir, CLOSER );
    near.radius = Math.max( near.radius, close );
    if ( near.radius > radius * 0.9 ) near = null;
  }
  if ( turn ) {
    fly( { theta: dir.theta, phi: dir.phi, radius: near ? near.radius : closer ? Math.max( f.radius, radius ) : f.radius, target: ( near || f ).target } );
    return { did: 'turned', deep, through, share };
  }
  if ( near ) { fly( { theta: dir.theta, phi: dir.phi, radius: near.radius, target: near.target, keepRoll: true } ); return { did: 'moved', deep, through, share }; }
  // the angle stays; the picture is moved and widened only when the movement would leave it
  const aside = f.target.clone().sub( target ), eye = now.transformDirection( viewer.root.matrixWorld );
  aside.addScaledVector( eye, - aside.dot( eye ) );
  if ( aside.length() / Math.tan( THREE.MathUtils.degToRad( viewer.camera.fov / 2 ) ) + f.radius <= radius * 1.02 ) return { did: 'kept', deep, through, share };
  fly( { theta: dir.theta, phi: dir.phi, radius: Math.max( radius, f.radius ), target: f.target, keepRoll: true } );
  return { did: 'moved', deep, through, share };
}
