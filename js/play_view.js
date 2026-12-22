// Where a Play is looked at from. The person, 2026-12-18: "when playing animation on a part the view should rotate to the
// side where that part is", and the same day: "some buttons make the view switch angles too much". Both hold here: the view
// turns only when the muscle is hidden from where one looks, that is when less than a third as much of it shows as from its
// own side. Else the angle stays as it is, and the view only goes back as far as the movement needs.
import * as THREE from 'three';

const CELLS = 64;     // the muscles' longest way is this many cells of the picture they are drawn into
const OVER = 0.002;   // (metres) another part hides them where it lies this much nearer to the eye
const ENOUGH = 1 / 3; // seen well enough: at least this share of what shows from their own side
const FARTHEST = 8;   // (metres) no Play is looked at from further away

// a part's resting points (bent by a Play: js/muscle_motion.js keeps them aside)
const restOf = ( g ) => {
  if ( g.userData.bent && g.userData.restPos ) return g.userData.restPos;
  const a = g.getAttribute( 'position' );
  if ( ! a.isInterleavedBufferAttribute && ! a.normalized && a.itemSize === 3 ) return a.array;
  const out = new Float32Array( a.count * 3 );
  for ( let i = 0; i < a.count; i ++ ) { out[ 3 * i ] = a.getX( i ); out[ 3 * i + 1 ] = a.getY( i ); out[ 3 * i + 2 ] = a.getZ( i ); }
  return out;
};

// How much of the muscles ids shows to an eye that stands in the direction dir (the model's own frame): the area, in
// square metres, of their picture that no other part covers. drawn( id, part ): the parts that are, or will be, drawn.
export function shownArea( viewer, ids, dir, drawn ) {
  const own = new Set( ids ), e = dir.clone().normalize(), box = new THREE.Box3(), c = new THREE.Vector3();
  const u = new THREE.Vector3( 0, 1, 0 ).cross( e );
  if ( u.lengthSq() < 1e-6 ) u.set( 1, 0, 0 );
  u.normalize();
  const w = e.clone().cross( u );
  const mine = ids.map( ( id ) => viewer.parts.get( id )?.mesh?.geometry ).filter( Boolean );
  for ( const g of mine ) { if ( ! g.boundingBox ) g.computeBoundingBox(); box.union( g.boundingBox ); }
  if ( box.isEmpty() ) return 0;
  // the picture: the box's corners give its frame and the size of a cell
  const span = ( b, a ) => {
    let lo = Infinity, hi = - Infinity;
    for ( let k = 0; k < 8; k ++ ) { c.set( k & 1 ? b.max.x : b.min.x, k & 2 ? b.max.y : b.min.y, k & 4 ? b.max.z : b.min.z ); const d = c.dot( a ); lo = Math.min( lo, d ); hi = Math.max( hi, d ); }
    return [ lo, hi ];
  };
  const size = box.getSize( new THREE.Vector3() ), cell = Math.max( size.x, size.y, size.z ) / CELLS;
  const U = span( box, u ), V = span( box, w ), D = span( box, e ), nx = Math.ceil( ( U[ 1 ] - U[ 0 ] ) / cell ) + 1, ny = Math.ceil( ( V[ 1 ] - V[ 0 ] ) / cell ) + 1;
  const depth = new Float32Array( nx * ny ).fill( - Infinity ), hidden = new Uint8Array( nx * ny );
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
    draw( g, ( k, z ) => { if ( z > depth[ k ] + OVER ) hidden[ k ] = 1; } );
  }
  let shown = 0;
  for ( let k = 0; k < depth.length; k ++ ) if ( depth[ k ] > - Infinity && ! hidden[ k ] ) shown ++;
  return shown * cell * cell;
}

// The view on Play. ids: the muscles that act; aux: the hidden regions whose bones the Play brings along; to: { dir: from
// the model towards the eye, the muscles' own side (the scene's frame), and what the picture has to hold: points (the
// model's frame, js/muscle_motion.js extent) or a target and a radius }. Returns 'turned', 'moved' or 'kept'.
export function playView( viewer, ids, to, aux = new Set() ) {
  const M = viewer.root.matrixWorld.clone().invert(), now = new THREE.Vector3( ...viewer._eyeDir() );
  const drawn = ( id, part ) => ( part.aux ? aux.has( part.aux ) : part.mesh?.visible && ! part.faded );
  // the points in the free part of the screen, clear of the bars as the home view is. An arm overhead reaches past its
  // region, so the farthest one may go gives way to it
  const c = viewer.controls;
  const frame = ( s ) => {
    if ( ! to.points ) return to;
    const max = c.maxDistance;
    c.maxDistance = Math.max( max, FARTHEST );
    const f = viewer.fitOutline( s.theta, s.phi, viewer.section.homeFill, to.points );
    c.maxDistance = max;
    return f || to;
  };
  const fly = ( to ) => { viewer.reach = to.radius; c.maxDistance = Math.max( c.maxDistance, to.radius ); viewer.flyTo( to, 600 ); };
  const best = shownArea( viewer, ids, to.dir.clone().transformDirection( M ), drawn );
  if ( best && shownArea( viewer, ids, now, drawn ) < ENOUGH * best ) {
    const s = viewer._toFrame( to.dir ), f = frame( s );
    fly( { theta: s.theta, phi: s.phi, radius: f.radius, target: f.target } );
    return 'turned';
  }
  // the angle stays; the picture is moved and widened only when the movement would leave it
  const { theta, phi } = viewer._direction(), f = frame( { theta, phi } ), end = viewer.tween?.b, target = end ? end.target : viewer.controls.target;
  const radius = end ? end.radius : viewer.camera.position.distanceTo( target ), eye = now.transformDirection( viewer.root.matrixWorld );
  const aside = f.target.clone().sub( target );
  aside.addScaledVector( eye, - aside.dot( eye ) );
  if ( aside.length() / Math.tan( THREE.MathUtils.degToRad( viewer.camera.fov / 2 ) ) + f.radius <= radius * 1.02 ) return 'kept';
  fly( { theta, phi, radius: Math.max( radius, f.radius ), target: f.target, keepRoll: true } );
  return 'moved';
}
