// (person 2026-12-19: "all landmarks should move with the animation") a point given on a part's resting shape (a
// landmark's pin, its name's spot, its anchor), where it is now: a muscle's motion bends the mesh in place
// (js/muscle_motion.js keeps the resting points in geometry.userData.restPos while it is bent), so the point goes
// with the mesh point nearest to it at rest, keeping its offset. The part's own matrix (a whole turn, a spread) is
// applied by the caller as before.
// the points of a part's mesh at rest: as they are, unless a motion has bent it or the spread moved it with its bones
// (js/riders.js)
export const restOf = ( g ) => ( g.userData.bent && g.userData.restPos ) || g.getAttribute( 'position' ).array;
export function followLocal( mesh, local, cache, out ) {
  const g = mesh?.geometry, rest = g?.userData?.restPos;
  out.copy( local );
  if ( ! rest || ! g.userData.bent ) return out;
  g.userData.fresh?.();   // (the graphics chip bends it: its points as they are now, js/muscle_motion.js _light)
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

// a painted area over a part (js/regions.js: the selected part's; js/twins.js: the same landmark on its other side) goes
// along when a motion bends the part: each point of the paint keeps the part's point it sits on (src; -1: the nearest one
// at rest, for a drawn ribbon) and its offset from it. Returns the call for the paint's onBeforeRender.
export function followPaint( paint, mesh, src ) {
  const g = mesh.geometry, position = g.getAttribute( 'position' ), out = paint.geometry.getAttribute( 'position' );
  let own = null, seen = g.userData.bent ? - 1 : position.version;
  paint.frustumCulled = false;   // (its bounds are the resting ones until it is drawn, and the part may bend into view)
  return () => {
    if ( position.version === seen ) return;
    seen = position.version;
    const rest = g.userData.restPos;
    if ( ! rest ) return;
    if ( ! own ) {   // once, at the first motion: the paint's points at rest
      own = out.array.slice();
      for ( let i = 0; i < src.length; i ++ ) {
        if ( src[ i ] >= 0 ) { own.set( rest.subarray( src[ i ] * 3, src[ i ] * 3 + 3 ), i * 3 ); continue; }
        const x = own[ i * 3 ], y = own[ i * 3 + 1 ], z = own[ i * 3 + 2 ];
        let best = 0, bd = Infinity;
        for ( let v = 0; v < rest.length; v += 3 ) { const dx = rest[ v ] - x, dy = rest[ v + 1 ] - y, dz = rest[ v + 2 ] - z, d = dx * dx + dy * dy + dz * dz; if ( d < bd ) { bd = d; best = v / 3; } }
        src[ i ] = best;
      }
      paint.userData.src = src;
    }
    const now = position.array, P = out.array;
    for ( let i = 0; i < src.length; i ++ ) { const v = src[ i ] * 3; for ( let k = 0; k < 3; k ++ ) P[ i * 3 + k ] = now[ v + k ] + own[ i * 3 + k ] - rest[ v + k ]; }
    out.needsUpdate = true;
    paint.geometry.computeBoundingSphere();
  };
}
