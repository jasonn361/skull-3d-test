// A line of sight through the model is tried on every part drawn, 900 of them in the whole body, and nearly all it costs
// is getting ready to try: the part's matrix turned round, the line brought into it, the part's search tree opened. A tap
// on a landmark tries some fifty lines (60 ms), the names on the model a few in every frame. So a part is tried only when
// the line passes the ball round the outermost box of its tree. What a line meets is the same: all of the part's surface
// lies in that box.
import { acceleratedRaycast } from 'three-mesh-bvh';

const boxes = new WeakMap(); // a tree's stored nodes -> its outermost box, read in place (a part that bends moves it)

// the line from near to far comes as near to the ball as its radius (wide: and so much more)
function passes( tree, m, o, d, near, far, wide = 0 ) {
  const grow = Math.max( m[ 0 ] * m[ 0 ] + m[ 1 ] * m[ 1 ] + m[ 2 ] * m[ 2 ], m[ 4 ] * m[ 4 ] + m[ 5 ] * m[ 5 ] + m[ 6 ] * m[ 6 ], m[ 8 ] * m[ 8 ] + m[ 9 ] * m[ 9 ] + m[ 10 ] * m[ 10 ] );
  for ( const root of tree._roots ) {
    let b = boxes.get( root );
    if ( ! b ) boxes.set( root, b = new Float32Array( root, 0, 6 ) );
    const cx = ( b[ 0 ] + b[ 3 ] ) / 2, cy = ( b[ 1 ] + b[ 4 ] ) / 2, cz = ( b[ 2 ] + b[ 5 ] ) / 2, hx = b[ 3 ] - cx, hy = b[ 4 ] - cy, hz = b[ 5 ] - cz;
    const x = m[ 0 ] * cx + m[ 4 ] * cy + m[ 8 ] * cz + m[ 12 ] - o.x, y = m[ 1 ] * cx + m[ 5 ] * cy + m[ 9 ] * cz + m[ 13 ] - o.y, z = m[ 2 ] * cx + m[ 6 ] * cy + m[ 10 ] * cz + m[ 14 ] - o.z;
    const along = Math.min( far, Math.max( near, x * d.x + y * d.y + z * d.z ) ), ex = x - along * d.x, ey = y - along * d.y, ez = z - along * d.z;
    let r2 = ( hx * hx + hy * hy + hz * hz ) * grow;
    if ( wide ) r2 = ( Math.sqrt( r2 ) + wide ) ** 2;
    if ( ! ( ex * ex + ey * ey + ez * ez > r2 * 1.0002 + 1e-12 ) ) return true;
  }
  return false;
}

// THREE.Mesh.raycast (js/viewer.js)
export function raycastNear( raycaster, hits ) {
  const tree = this.geometry?.boundsTree, { origin, direction: d } = raycaster.ray;
  // (a direction that is not of length 1: near and far mean something else)
  if ( tree?._roots && Math.abs( d.x * d.x + d.y * d.y + d.z * d.z - 1 ) < 1e-4 && ! passes( tree, this.matrixWorld.elements, origin, d, raycaster.near, raycaster.far ) ) return;
  acceleratedRaycast.call( this, raycaster, hits );
}

// Of these parts the ones that a line from one place (eye) to any of these points can meet at all, for many lines that go
// the same way: they run no farther from the line to the points' middle than the points lie round it (past: the lines go so
// much farther than the points).
export function between( meshes, eye, points, past = 0 ) {
  const middle = points[ 0 ].clone().set( 0, 0, 0 ), way = middle.clone();
  for ( const p of points ) middle.add( p );
  middle.divideScalar( points.length );
  let wide = 0;
  for ( const p of points ) wide = Math.max( wide, p.distanceTo( middle ) );
  wide += past;
  const far = way.subVectors( middle, eye ).length();
  if ( far > 0 ) way.divideScalar( far );
  return meshes.filter( ( mesh ) => ! mesh.geometry?.boundsTree?._roots || passes( mesh.geometry.boundsTree, mesh.matrixWorld.elements, eye, way, 0, far, wide ) );
}

const found = [];
// the first of these parts that the line meets, as they are given (its place in the list; -1: none)
export function meets( raycaster, meshes ) {
  for ( let i = 0; i < meshes.length; i ++ ) {
    if ( ! meshes[ i ].layers.test( raycaster.layers ) ) continue;
    meshes[ i ].raycast( raycaster, found );
    if ( found.length ) { found.length = 0; return i; }
  }
  return - 1;
}
