// (person 2026-12-19: "all landmarks should move with the animation") a point given on a part's resting shape (a
// landmark's pin, its name's spot, its anchor), where it is now: a muscle's motion bends the mesh in place
// (js/muscle_motion.js keeps the resting points in geometry.userData.restPos while it is bent), so the point goes
// with the mesh point nearest to it at rest, keeping its offset. The part's own matrix (a whole turn, a spread) is
// applied by the caller as before.
export function followLocal( mesh, local, cache, out ) {
  const g = mesh?.geometry, rest = g?.userData?.restPos;
  out.copy( local );
  if ( ! rest || ! g.userData.bent ) return out;
  let vi = cache.get( local );
  if ( vi === undefined || cache.g !== g ) {
    if ( cache.g !== g ) { cache.clear(); cache.g = g; }
    let bd = Infinity; vi = 0;
    for ( let v = 0; v < rest.length; v += 3 ) { const dx = rest[ v ] - local.x, dy = rest[ v + 1 ] - local.y, dz = rest[ v + 2 ] - local.z, d = dx * dx + dy * dy + dz * dz; if ( d < bd ) { bd = d; vi = v; } }
    cache.set( local, vi );
  }
  const a = g.getAttribute( 'position' ).array;
  out.x += a[ vi ] - rest[ vi ]; out.y += a[ vi + 1 ] - rest[ vi + 1 ]; out.z += a[ vi + 2 ] - rest[ vi + 2 ];
  return out;
}
