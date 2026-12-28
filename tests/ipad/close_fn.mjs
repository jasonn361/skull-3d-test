// (2026-12-28, thread "Reach steady 60+ fps everywhere") What is looked at from close by stands there in full detail (js/viewer.js closeFiles, lay). Run in the page.

// The camera so close to a part's middle (metres), or further off; then until the full detail that the view asks for is there
export const goClose = async ( [ id, dist ] ) => {
  const v = window.skullApp.viewer, c = v.camera, b = v.parts.get( id ).def.bbox, at = v.controls.target;
  v.root.updateWorldMatrix( true, false );
  at.set( ...[ 0, 1, 2 ].map( ( k ) => ( b.min[ k ] + b.max[ k ] ) / 2 ) ).applyMatrix4( v.root.matrixWorld );
  c.position.set( at.x - dist * 0.35, at.y + dist * 0.1, at.z + dist * 0.93 ); c.up.set( 0, 1, 0 ); c.lookAt( at ); v.controls.update(); v.requestRender();
  for ( let i = 0; i < 900; i ++ ) {   // (first it must be known what is seen from there)
    await new Promise( ( ok ) => setTimeout( ok, 100 ) );
    if ( v.moving || ! v.together.seen.fresh ) continue;
    const f = v.closeFiles( 'full', 1e6 ); if ( ! f || v.shows( 'full', f ) ) return true;
  }
  return false;
};

// The movement of the card that is open: is all that it goes by of one level, is it made ready, and of which level are the muscles and bones that it moves now?
export const goesBy = () => {
  const v = window.skullApp.viewer, a = v.motionAhead, m = a?.m;
  if ( ! m ) return null;
  const files = v._filesOf( m ), laid = v.near ? v._set.laid : new Set(), moves = [ ...( v._motionParts || [] ) ].filter( ( id ) => [ 'muscle', 'bone', 'cartilage' ].includes( v.parts.get( id )?.def.layer || 'bone' ) );
  return { even: v.even( m ), ready: a.done, files: files.length, fine: files.filter( ( i ) => laid.has( i ) ).length, moves: moves.length, levels: [ ...new Set( moves.map( ( id ) => v.levelOf( id ) ) ) ].join( '+' ), t: + m.t.toFixed( 3 ) };
};
