// Where a Play is looked at from. The person, 2026-12-18: "when playing animation on a part the view should rotate to the
// side where that part is", and the same day: "some buttons make the view switch angles too much". Both hold here: the view
// turns only when there would be nothing to see from where one looks: the muscle is hidden, that is less than a third as much
// of it shows as from its own side, or its movement is (it goes straight towards the eye). Else the angle stays as it is, and
// the view only goes back as far as the movement needs.
// A muscle that others cover, also from its own side: what lies in front of it goes see-through while the Play runs, as the
// other layers do in "Only this", and comes back after; nothing is hidden or switched off (coordinator, 2026-12-22, after the
// person's "nothing moves": the Play of a voice box muscle showed nothing but a blue outline). The view turns only when the
// muscle still cannot be seen that way, or hardly, and moves in as far as needed for one that lies deep.
import * as THREE from 'three';

const CELLS = 64;     // the muscles' longest way is this many cells of the picture they are drawn into
const OVER = 0.002;   // (metres) another part hides them where it lies this much nearer to the eye
const ENOUGH = 1 / 3; // seen well enough: at least this share of what shows from their own side ...
const CLEAR = 1 / 2, ACROSS = 0.8; // ... and through what goes see-through: at least this much as clearly (look's clear); from the far side, with their own side turned away, this much
const FLAT = 1 / 2;   // the movement is seen when at least this share of its way does not go straight towards the eye or away from it
const FARTHEST = 8;   // (metres) no Play is looked at from further away
const COVERED = 1 / 2; // a muscle is covered when less than this share of it shows ...
const DEEP = 1 / 3;   // ... and lies deep when less than this does even from its own side
// what stands well in front of a covered muscle's surroundings goes see-through too: the picture this far around it (a share of
// its length, and at least so many metres), a part that hides this share of that, this much nearer to the eye than all of it
const AROUND = 0.6, ROOM = 0.05, ASIDE = 0.2, BEFORE = 0.02;
const COVERS = 0.04;  // what lies in front of at least this share of it goes see-through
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

// A muscle's belly, the red that is looked for (js/cel-material.js: the colour's alpha, 1 belly, 0 tendon): a test for a point
// of it; none for a part that is all tendon
const bellyOf = ( g ) => {
  const a = g.getAttribute( 'color' ), red = ( i ) => a.getW( i ) > 0.5;
  if ( a?.itemSize !== 4 ) return null;
  if ( g.userData.belly === undefined ) { let n = 0; for ( let i = 0; i < a.count; i ++ ) if ( red( i ) ) n ++; g.userData.belly = n > 0.05 * a.count; }
  return g.userData.belly ? red : null;
};

// How the muscles ids look to an eye that stands in the direction dir (the model's own frame): own, the area of their
// picture (their bellies') in square metres with nothing in front of them; shown, what of it no other part covers; clear, the same with what
// one looks at through see-through parts (behind one part counts half, behind two a third ...; keep: the parts that never go
// see-through); covers, each part that covers some of it with the share it covers; aside, each part that stands well in front
// of what lies around it (around: how wide, a share of its length) with the share of that it hides. drawn( id, part ): the
// parts that are, or will be, drawn.
export function look( viewer, ids, dir, drawn, cells = CELLS, keep = null, around = 0 ) {
  const own = new Set( ids ), e = dir.clone().normalize(), box = new THREE.Box3(), c = new THREE.Vector3();
  const u = new THREE.Vector3( 0, 1, 0 ).cross( e );
  if ( u.lengthSq() < 1e-6 ) u.set( 1, 0, 0 );
  u.normalize();
  const w = e.clone().cross( u );
  const mine = ids.map( ( id ) => viewer.parts.get( id )?.mesh?.geometry ).filter( Boolean );
  for ( const g of mine ) { if ( ! g.boundingBox ) g.computeBoundingBox(); box.union( g.boundingBox ); }
  const covers = new Map(), aside = new Map();
  if ( box.isEmpty() ) return { own: 0, shown: 0, clear: 0, covers, aside };
  // the picture: the box's corners give its frame and the size of a cell
  const span = ( b, a ) => {
    let lo = Infinity, hi = - Infinity;
    for ( let k = 0; k < 8; k ++ ) { c.set( k & 1 ? b.max.x : b.min.x, k & 2 ? b.max.y : b.min.y, k & 4 ? b.max.z : b.min.z ); const d = c.dot( a ); lo = Math.min( lo, d ); hi = Math.max( hi, d ); }
    return [ lo, hi ];
  };
  const size = box.getSize( new THREE.Vector3() ), long = Math.max( size.x, size.y, size.z ), cell = long / cells, over = Math.min( OVER, long * 0.03 );
  const U = span( box, u ), V = span( box, w ), D = span( box, e ), rim = Math.round( cells * around ) * cell;
  for ( const s of [ U, V ] ) { s[ 0 ] -= rim; s[ 1 ] += rim; }
  const nx = Math.ceil( ( U[ 1 ] - U[ 0 ] ) / cell ) + 1, ny = Math.ceil( ( V[ 1 ] - V[ 0 ] ) / cell ) + 1;
  const depth = new Float32Array( nx * ny ).fill( - Infinity ), hidden = new Uint16Array( nx * ny ), over_ = new Uint8Array( nx * ny );
  let own_ = 0, shown = 0, clear = 0, n = 0;
  // every triangle of a part, drawn into the cells whose middle it covers: at( cell, its distance towards the eye )
  const draw = ( g, at, red = null ) => {
    const p = restOf( g ), n = p.length / 3, q = new Float32Array( n * 3 ), ix = g.index?.array, m = ix ? ix.length : n;
    for ( let i = 0; i < n; i ++ ) {
      const x = p[ 3 * i ], y = p[ 3 * i + 1 ], z = p[ 3 * i + 2 ];
      q[ 3 * i ] = ( x * u.x + y * u.y + z * u.z - U[ 0 ] ) / cell; q[ 3 * i + 1 ] = ( x * w.x + y * w.y + z * w.z - V[ 0 ] ) / cell; q[ 3 * i + 2 ] = x * e.x + y * e.y + z * e.z;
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
        if ( s >= 0 && t >= 0 && s + t <= 1 ) at( y * nx + x, s * q[ a + 2 ] + t * q[ b + 2 ] + ( 1 - s - t ) * q[ d + 2 ] );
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
    const solid = keep?.has( id );
    let hides = 0, before = 0;
    n ++;   // (each cell once for a part, however many of its triangles lie there)
    draw( g, ( k, z ) => {
      if ( hidden[ k ] === n ) return;
      if ( depth[ k ] === - Infinity ) { if ( rim && z > D[ 1 ] + BEFORE ) { hidden[ k ] = n; before ++; } return; }
      if ( z > depth[ k ] + over ) { hidden[ k ] = n; hides ++; over_[ k ] = solid ? 255 : Math.max( over_[ k ], Math.min( 254, over_[ k ] + 1 ) ); }
    } );
    if ( hides ) covers.set( id, hides );
    if ( before ) aside.set( id, before );
  }
  for ( let k = 0; k < depth.length; k ++ ) if ( depth[ k ] > - Infinity ) { own_ ++; if ( ! hidden[ k ] ) shown ++; if ( over_[ k ] < 255 ) clear += 1 / ( 1 + over_[ k ] ); }
  for ( const [ id, c ] of covers ) covers.set( id, c / own_ );
  for ( const [ id, c ] of aside ) aside.set( id, c / ( depth.length - own_ ) );
  return { own: own_ * cell * cell, shown: shown * cell * cell, clear: clear * cell * cell, covers, aside };
}

const here = ( viewer ) => new THREE.Vector3( ...viewer._eyeDir() );
// what is drawn, or will be once the Play runs (aux: the hidden regions whose bones it brings along); away: a layer one looks
// through already. What this Play has made see-through counts as drawn, or it would come back at the next look
const drawnWith = ( aux ) => ( id, part ) => ( part.aux ? aux.has( part.aux ) : part.mesh?.visible && ! part.away );
const coversOf = ( l, keep ) => new Set( [ ...l.covers ].filter( ( [ id, share ] ) => share > COVERS && ! keep.has( id ) ).map( ( [ id ] ) => id ) );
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

// What has to go see-through for an eye in the direction dir to see the muscles ids, and to see what they move when that is
// as small as they are (the voice box's cartilages, the hyoid bone); and what stands well in front of the place round them
// (the other half of the scalp, where one looks at the voice box from above). keep: the parts that act or move.
// along: the parts the muscles pull with them. Those have to be seen moving (the person, 2026-12-22: "If muscles pull other
// muscles then show it"): they stay as they are, unless they alone hide more than half of the muscles; then they go half
// see-through. A Set of ids, with layers: how many of them lie over the muscles on average, and led: { ids, layers }, the same
// for what goes half see-through.
function throughFor( viewer, ids, dir, drawn, keep, along ) {
  const seen = look( viewer, ids, dir, drawn ), out = coversOf( seen, keep ), over = ( l ) => l.reduce( ( n, id ) => n + seen.covers.get( id ), 0 );
  const led = [ ...out ].filter( ( id ) => along.has( id ) );
  if ( led.length ) {
    const l = look( viewer, ids, dir, ( id, part ) => led.includes( id ) && drawn( id, part ) );
    if ( l.shown < COVERED * l.own ) out.led = { ids: new Set( led ), layers: over( led ) };
    else for ( const id of led ) out.delete( id );
  }
  out.layers = over( [ ...out ].filter( ( id ) => ! along.has( id ) ) );
  const round = look( viewer, ids, dir, drawn, 16, null, Math.max( AROUND, ROOM / Math.max( 0.01, lengthOf( viewer, ids ) ) ) );
  for ( const [ id, share ] of round.aside ) if ( share > ASIDE && ! keep.has( id ) && ! along.has( id ) ) out.add( id );
  const moved = littleOnes( viewer, ids, keep );
  if ( moved.length && lengthOf( viewer, moved ) <= 1.5 * lengthOf( viewer, ids ) ) {
    const l = look( viewer, moved, dir, ( id, part ) => drawn( id, part ) && ! out.has( id ) );
    if ( l.shown < ENOUGH * l.own ) for ( const id of coversOf( l, keep ) ) out.add( id );
  }
  return out;
}

// how much of a movement's way an eye in the direction dir sees (0: it goes straight towards the eye or away from it, the
// fingers closing seen from their side)
const flat = ( way, dir ) => ( way ? Math.sqrt( Math.max( 0, 1 - ( way.dot( dir ) / way.length() ) ** 2 ) ) : 1 );

// The side a Play is seen from when its data does not name one: where the muscles, and the small things they move, can be seen
// best, through as little as possible; the present side, or one near it, when it is about as good. axis: the joint's; looking
// along it the movement is seen flat on, so that side gains; way: the movement's (js/muscle_motion.js extent). From below only
// for what lies there (the sole, the pelvic floor).
export function ownSide( viewer, ids, { aux = new Set(), axis = null, way = null, keep = null } = {} ) {
  const now = here( viewer ), drawn = drawnWith( aux ), sides = [ now ];
  for ( const x of [ - 1, 0, 1 ] ) for ( const y of [ - 1.5, - 0.5, 0, 0.5 ] ) for ( const z of [ - 1, 0, 1 ] ) if ( x || z ) sides.push( new THREE.Vector3( x, y, z ).normalize() );
  const moved = littleOnes( viewer, ids, keep ), seen = ( d ) => { const l = look( viewer, moved, d, drawn, 24 ); return l.own ? l.clear / l.own : 1; };
  const worth = ( d ) => look( viewer, ids, d, drawn, 24, keep ).clear * ( moved.length ? 0.4 + 0.6 * seen( d ) : 1 ) * ( 1 + 0.15 * d.dot( now ) ) * ( axis ? 0.65 + 0.35 * Math.abs( d.dot( axis ) ) : 1 ) * Math.min( 1, 0.4 + flat( way, d ) ) * ( 1 + 0.3 * Math.min( 0, d.y ) );
  return sides.map( ( d ) => ( { d, worth: worth( d ) } ) ).reduce( ( a, b ) => ( b.worth > a.worth ? b : a ) ).d;
}

// What goes see-through for the eye where it stands now (the model is turned while a deep muscle plays)
export function coversNow( viewer, ids, aux, keep, along ) { return throughFor( viewer, ids, here( viewer ), drawnWith( aux ), keep, along ); }

// From how far away a length of so many metres takes up this share of the free screen's shorter side.
function distanceFor( viewer, metres, share ) {
  const i = viewer.insets, tan = Math.tan( THREE.MathUtils.degToRad( viewer.camera.fov / 2 ) );
  return metres / ( share * 2 * tan * Math.min( viewer.width - i.left - i.right, viewer.height - i.top - i.bottom ) / viewer.height );
}

// The view on Play. ids: the muscles that act; aux: the hidden regions whose bones the Play brings along; keep: the parts that
// never go see-through (those that act or move); along: those the muscles pull with them; to: { dir: from the model towards the eye, the muscles' own side; points: what
// the picture has to hold (both in the model's frame); way: the longest way the movement takes anything (js/muscle_motion.js
// extent); closer: it turns no joint (the face's, the throat's), so the view need not hold a limb's way; must: the least cosine
// between dir and where one looks from, else the view turns, whatever shows from there (the muscles behind the voice box) }.
// Returns { did: 'turned', 'moved' or 'kept', covered: hidden by more than half where it is then looked at, deep, through: what
// goes see-through for that (throughFor), share: how much of the muscles showed from where one looked, of what shows from
// their own side }.
export function playView( viewer, ids, to, aux = new Set(), keep = new Set(), along = new Set() ) {
  const now = here( viewer ), drawn = drawnWith( aux ), best = look( viewer, ids, to.dir, drawn, CELLS, keep ), seen = look( viewer, ids, now, drawn, CELLS, keep );
  const under = ( l, share ) => l.shown < share * l.own, deep = under( best, DEEP );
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
  // from where one looks, a covered muscle with what lies in front see-through; from the muscles' own side when that is not
  // enough (the hip's short rotators from the front: through the whole thigh and the hip bone); and when the movement cannot
  // be seen from here but can from there: the small thing they move is hidden (the big toe from behind), or it goes straight
  // towards the eye (the fingers closing, seen from their side)
  const moved = littleOnes( viewer, ids, keep ), sees = ( d ) => look( viewer, moved, d, drawn ).clear;
  const turn = ( under( best, COVERED ) ? seen.clear < ( now.dot( to.dir ) < 0 ? ACROSS : CLEAR ) * best.clear : share < ENOUGH ) || ( moved.length > 0 && sees( now ) < CLEAR * sees( to.dir ) ) || ( flat( way, now ) < FLAT && flat( way, to.dir ) > FLAT ) || now.dot( to.dir ) < ( to.must ?? - 2 );
  const covered = under( turn ? best : seen, COVERED ), through = covered ? throughFor( viewer, ids, turn ? to.dir : now, drawn, keep, along ) : new Set();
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
    return { did: 'turned', covered, deep, through, share };
  }
  if ( near ) { fly( { theta: dir.theta, phi: dir.phi, radius: near.radius, target: near.target, keepRoll: true } ); return { did: 'moved', covered, deep, through, share }; }
  // the angle stays; the picture is moved and widened only when the movement would leave it
  const aside = f.target.clone().sub( target ), eye = now.transformDirection( viewer.root.matrixWorld );
  aside.addScaledVector( eye, - aside.dot( eye ) );
  if ( aside.length() / Math.tan( THREE.MathUtils.degToRad( viewer.camera.fov / 2 ) ) + f.radius <= radius * 1.02 ) return { did: 'kept', covered, deep, through, share };
  fly( { theta: dir.theta, phi: dir.phi, radius: Math.max( radius, f.radius ), target: f.target, keepRoll: true } );
  return { did: 'moved', covered, deep, through, share };
}
