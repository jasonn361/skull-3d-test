// Where a Play is looked at from. The person, 2026-12-18: "when playing animation on a part the view should rotate to the
// side where that part is", and the same day: "some buttons make the view switch angles too much". Both hold here: the view
// turns only when the muscle is hidden from where one looks, that is when less than a third as much of it shows as from its
// own side. Else the angle stays as it is, and the view only goes back as far as the movement needs.
// A muscle that lies deep, covered from every side (the voice box's, the tongue's): its Play showed nothing but a blue
// outline. What lies in front of it goes see-through while the Play runs, as the other layers do in "Only this", and the
// view moves in as far as needed; nothing is hidden or switched off (coordinator, 2026-12-22, after the person's "nothing
// moves"). It turns only when the muscle still cannot be seen.
import * as THREE from 'three';

const CELLS = 64;     // the muscles' longest way is this many cells of the picture they are drawn into
const OVER = 0.002;   // (metres) another part hides them where it lies this much nearer to the eye
const ENOUGH = 1 / 3; // seen well enough: at least this share of what shows from their own side
const FARTHEST = 8;   // (metres) no Play is looked at from further away
const DEEP = 1 / 3;   // a muscle lies deep when less than this share of it shows even from its own side
const COVERS = 0.01;  // what lies in front of at least this share of it goes see-through
const SEEN = 0.055, SIZE = 0.15; // it can be followed when the movement's way takes up this much of the free screen's shorter side, and the muscle this much ...
const CLOSER = 0.45;  // ... but the view never moves in further than until muscle and movement fill this much of it

// a part's resting points (bent by a Play: js/muscle_motion.js keeps them aside)
const restOf = ( g ) => {
  if ( g.userData.bent && g.userData.restPos ) return g.userData.restPos;
  const a = g.getAttribute( 'position' );
  if ( ! a.isInterleavedBufferAttribute && ! a.normalized && a.itemSize === 3 ) return a.array;
  const out = new Float32Array( a.count * 3 );
  for ( let i = 0; i < a.count; i ++ ) { out[ 3 * i ] = a.getX( i ); out[ 3 * i + 1 ] = a.getY( i ); out[ 3 * i + 2 ] = a.getZ( i ); }
  return out;
};

// How the muscles ids look to an eye that stands in the direction dir (the model's own frame): own, the area of their
// picture in square metres with nothing in front of them; shown, what of it no other part covers; covers, each part that
// covers some of it with the share it covers. drawn( id, part ): the parts that are, or will be, drawn.
export function look( viewer, ids, dir, drawn, cells = CELLS ) {
  const own = new Set( ids ), e = dir.clone().normalize(), box = new THREE.Box3(), c = new THREE.Vector3();
  const u = new THREE.Vector3( 0, 1, 0 ).cross( e );
  if ( u.lengthSq() < 1e-6 ) u.set( 1, 0, 0 );
  u.normalize();
  const w = e.clone().cross( u );
  const mine = ids.map( ( id ) => viewer.parts.get( id )?.mesh?.geometry ).filter( Boolean );
  for ( const g of mine ) { if ( ! g.boundingBox ) g.computeBoundingBox(); box.union( g.boundingBox ); }
  const covers = new Map();
  if ( box.isEmpty() ) return { own: 0, shown: 0, covers };
  // the picture: the box's corners give its frame and the size of a cell
  const span = ( b, a ) => {
    let lo = Infinity, hi = - Infinity;
    for ( let k = 0; k < 8; k ++ ) { c.set( k & 1 ? b.max.x : b.min.x, k & 2 ? b.max.y : b.min.y, k & 4 ? b.max.z : b.min.z ); const d = c.dot( a ); lo = Math.min( lo, d ); hi = Math.max( hi, d ); }
    return [ lo, hi ];
  };
  const size = box.getSize( new THREE.Vector3() ), long = Math.max( size.x, size.y, size.z ), cell = long / cells, over = Math.min( OVER, long * 0.03 );
  const U = span( box, u ), V = span( box, w ), D = span( box, e ), nx = Math.ceil( ( U[ 1 ] - U[ 0 ] ) / cell ) + 1, ny = Math.ceil( ( V[ 1 ] - V[ 0 ] ) / cell ) + 1;
  const depth = new Float32Array( nx * ny ).fill( - Infinity ), hidden = new Uint16Array( nx * ny );
  let own_ = 0, shown = 0, n = 0;
  // every triangle of a part, drawn into the cells whose middle it covers: at( cell, its distance towards the eye )
  const draw = ( g, at ) => {
    const p = restOf( g ), n = p.length / 3, q = new Float32Array( n * 3 ), ix = g.index?.array, m = ix ? ix.length : n;
    for ( let i = 0; i < n; i ++ ) {
      const x = p[ 3 * i ], y = p[ 3 * i + 1 ], z = p[ 3 * i + 2 ];
      q[ 3 * i ] = ( x * u.x + y * u.y + z * u.z - U[ 0 ] ) / cell; q[ 3 * i + 1 ] = ( x * w.x + y * w.y + z * w.z - V[ 0 ] ) / cell; q[ 3 * i + 2 ] = x * e.x + y * e.y + z * e.z;
    }
    for ( let i = 0; i < m; i += 3 ) {
      const a = 3 * ( ix ? ix[ i ] : i ), b = 3 * ( ix ? ix[ i + 1 ] : i + 1 ), d = 3 * ( ix ? ix[ i + 2 ] : i + 2 );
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
  for ( const g of mine ) draw( g, ( k, z ) => { if ( z > depth[ k ] ) depth[ k ] = z; } );
  for ( const [ id, part ] of viewer.parts ) {
    const g = ! own.has( id ) && drawn( id, part ) && part.mesh?.geometry;
    if ( ! g ) continue;
    if ( ! g.boundingBox ) g.computeBoundingBox();
    // (away from the picture, or wholly behind the muscles: covers nothing)
    const pu = span( g.boundingBox, u ), pv = span( g.boundingBox, w );
    if ( pu[ 1 ] < U[ 0 ] || pu[ 0 ] > U[ 1 ] || pv[ 1 ] < V[ 0 ] || pv[ 0 ] > V[ 1 ] || span( g.boundingBox, e )[ 1 ] < D[ 0 ] ) continue;
    let hides = 0;
    n ++;   // (each cell once for a part, however many of its triangles lie there)
    draw( g, ( k, z ) => { if ( z > depth[ k ] + over && depth[ k ] > - Infinity && hidden[ k ] !== n ) { hidden[ k ] = n; hides ++; } } );
    if ( hides ) covers.set( id, hides );
  }
  for ( let k = 0; k < depth.length; k ++ ) if ( depth[ k ] > - Infinity ) { own_ ++; if ( ! hidden[ k ] ) shown ++; }
  for ( const [ id, c ] of covers ) covers.set( id, c / own_ );
  return { own: own_ * cell * cell, shown: shown * cell * cell, covers };
}

const here = ( viewer ) => new THREE.Vector3( ...viewer._eyeDir() );
// what is drawn, or will be once the Play runs (aux: the hidden regions whose bones it brings along); away: a layer she looks
// through already. What this Play has made see-through counts as drawn, or it would come back at the next look
const drawnWith = ( aux ) => ( id, part ) => ( part.aux ? aux.has( part.aux ) : part.mesh?.visible && ! part.away );
const coversOf = ( l, keep ) => new Set( [ ...l.covers ].filter( ( [ id, share ] ) => share > COVERS && ! keep.has( id ) ).map( ( [ id ] ) => id ) );
const lengthOf = ( viewer, ids ) => {
  const box = new THREE.Box3(), size = new THREE.Vector3();
  for ( const id of ids ) { const b = viewer.parts.get( id )?.def.bbox; if ( b ) { box.expandByPoint( size.fromArray( b.min ) ); box.expandByPoint( size.fromArray( b.max ) ); } }
  return box.isEmpty() ? 0 : Math.max( ...box.getSize( size ).toArray() );
};

// What has to go see-through for an eye in the direction dir to see the muscles ids, and to see what they move when that is
// as small as they are (the voice box's cartilages, the hyoid bone); keep: the parts that act or move. A Set of part ids,
// with layers: how many of them lie over the muscles on average.
function throughFor( viewer, ids, dir, drawn, keep, seen = look( viewer, ids, dir, drawn ) ) {
  const out = coversOf( seen, keep );
  out.layers = [ ...out ].reduce( ( n, id ) => n + seen.covers.get( id ), 0 );
  const moved = [ ...keep ].filter( ( id ) => ! ids.includes( id ) && viewer.parts.get( id )?.def.layer !== 'muscle' );
  if ( moved.length && lengthOf( viewer, moved ) <= 1.5 * lengthOf( viewer, ids ) ) {
    const l = look( viewer, moved, dir, ( id, part ) => drawn( id, part ) && ! out.has( id ) );
    if ( l.shown < ENOUGH * l.own ) for ( const id of coversOf( l, keep ) ) out.add( id );
  }
  return out;
}

// The side a Play is seen from when nothing else says it (the muscles that move no joint): where most of the muscles shows,
// or, when they lie deep, where their picture is largest; the present side, or one near it, when it is about as good.
export function ownSide( viewer, ids, aux = new Set() ) {
  const now = here( viewer ), drawn = drawnWith( aux ), sides = [ now ];
  for ( const x of [ - 1, 0, 1 ] ) for ( const y of [ - 0.5, 0.5 ] ) for ( const z of [ - 1, 0, 1 ] ) if ( x || z ) sides.push( new THREE.Vector3( x, y, z ).normalize() );
  const seen = sides.map( ( d ) => ( { d, ...look( viewer, ids, d, drawn, 24 ) } ) ), most = Math.max( ...seen.map( ( q ) => q.own ) );
  const deep = Math.max( ...seen.map( ( q ) => q.shown ) ) < DEEP * most, worth = ( q ) => ( deep ? q.own : q.shown ) * ( 1 + 0.15 * q.d.dot( now ) );
  return seen.reduce( ( a, b ) => ( worth( b ) > worth( a ) ? b : a ) ).d;
}

// What goes see-through for the eye where it stands now (she turns the model while a deep muscle plays)
export function coversNow( viewer, ids, aux, keep ) { return throughFor( viewer, ids, here( viewer ), drawnWith( aux ), keep ); }

// From how far away a length of so many metres takes up this share of the free screen's shorter side.
function distanceFor( viewer, metres, share ) {
  const i = viewer.insets, tan = Math.tan( THREE.MathUtils.degToRad( viewer.camera.fov / 2 ) );
  return metres / ( share * 2 * tan * Math.min( viewer.width - i.left - i.right, viewer.height - i.top - i.bottom ) / viewer.height );
}

// The view on Play. ids: the muscles that act; aux: the hidden regions whose bones the Play brings along; keep: the parts that
// never go see-through (those that act or move); to: { dir: from the model towards the eye, the muscles' own side (the model's
// frame), and what the picture has to hold: points (the model's frame), or a target and a radius; extent(): those points and
// how far the movement goes (js/muscle_motion.js); closer: a small movement is come nearer to, also when the muscle does not
// lie deep }.
// Returns { did: 'turned', 'moved' or 'kept', deep, through: what goes see-through (throughFor) }.
export function playView( viewer, ids, to, aux = new Set(), keep = new Set() ) {
  const now = here( viewer ), drawn = drawnWith( aux );
  const best = look( viewer, ids, to.dir, drawn ), seen = look( viewer, ids, now, drawn ), deep = best.shown < DEEP * best.own;
  const closer = deep || to.closer, e = closer ? to.extent() : null, points = e?.points || to.points;
  // the points in the free part of the screen, clear of the bars as the home view is. An arm overhead reaches past its
  // region, so the farthest one may go gives way to it
  const c = viewer.controls;
  const frame = ( s, fill = viewer.section.homeFill ) => {
    if ( ! points ) return to;
    const max = c.maxDistance;
    c.maxDistance = Math.max( max, FARTHEST );
    const f = viewer.fitOutline( s.theta, s.phi, fill, points );
    c.maxDistance = max;
    return f || to;
  };
  const fly = ( to ) => { viewer.reach = to.radius; c.maxDistance = Math.max( c.maxDistance, to.radius ); viewer.flyTo( to, 600 ); };
  let turn = best.shown > 0 && seen.shown < ENOUGH * best.shown, through = new Set();
  if ( deep ) {
    // from where she looks, with what lies in front see-through; from the muscle's own side when that is not enough
    through = throughFor( viewer, ids, now, drawn, keep, seen );
    turn = look( viewer, ids, now, ( id, part ) => drawn( id, part ) && ! through.has( id ) ).shown < ENOUGH * best.own;
    if ( turn ) through = throughFor( viewer, ids, to.dir, drawn, keep, best );
  }
  const end = viewer.tween?.b, target = end ? end.target : viewer.controls.target;
  const radius = end ? end.radius : viewer.camera.position.distanceTo( target );
  const dir = turn ? viewer._toFrame( to.dir.clone().transformDirection( viewer.root.matrixWorld ) ) : viewer._direction(), f = frame( dir );
  // a small movement of a deep muscle: nearer, until it can be followed
  let near = null;
  if ( closer ) {
    const s = viewer.root.matrixWorld.getMaxScaleOnAxis();
    near = frame( dir, CLOSER );
    near.radius = Math.max( near.radius, Math.min( e.moves ? distanceFor( viewer, e.moves * s, SEEN ) : 0, distanceFor( viewer, lengthOf( viewer, ids ) * s, SIZE ) ) );
    if ( near.radius > radius * 0.9 ) near = null;
  }
  if ( turn ) {
    fly( { theta: dir.theta, phi: dir.phi, radius: near ? near.radius : closer ? Math.max( f.radius, radius ) : f.radius, target: ( near || f ).target } );
    return { did: 'turned', deep, through };
  }
  if ( near ) { fly( { theta: dir.theta, phi: dir.phi, radius: near.radius, target: near.target, keepRoll: true } ); return { did: 'moved', deep, through }; }
  // the angle stays; the picture is moved and widened only when the movement would leave it
  const aside = f.target.clone().sub( target ), eye = now.transformDirection( viewer.root.matrixWorld );
  aside.addScaledVector( eye, - aside.dot( eye ) );
  if ( aside.length() / Math.tan( THREE.MathUtils.degToRad( viewer.camera.fov / 2 ) ) + f.radius <= radius * 1.02 ) return { did: 'kept', deep, through };
  fly( { theta: dir.theta, phi: dir.phi, radius: Math.max( radius, f.radius ), target: f.target, keepRoll: true } );
  return { did: 'moved', deep, through };
}
