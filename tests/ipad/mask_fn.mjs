// (2026-12-23, thread "Reach steady 60+ fps in 3D") The outlines' pass is drawn only on the squares of the screen that
// a line can reach (js/edge-ink.js, MASK_TILE), no longer on every pixel. Run in the page: the finished picture with the
// squares and with the whole screen, from `turns` sides (0.8 rad apart); the two must be the same to the pixel.
// differ: pixels that are not; inked: pixels the outlines change at all, from the first side (the comparison means
// something only while they draw lines); masked: of how many sides the pass was drawn on squares; squares: the largest
// share of the screen it took.
export const maskSame = ( turns ) => {
  const v = window.skullApp.viewer, R = v.renderer, gl = R.getContext(), ink = v.ink, was = ink.masked, lines = v.outlines;
  const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight;
  const grab = ( masked, outlines ) => {
    ink.masked = masked; ink._maskRest = 0;
    if ( v.outlines !== outlines ) { v.outlines = outlines; v.applyVisibility(); }
    v.renderNow();
    const a = new Uint8Array( W * H * 4 );
    gl.readPixels( 0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, a );
    return a;
  };
  const out = { active: ink.active, differ: 0, inked: 0, masked: 0, squares: 0, at: [] };
  for ( let k = 0; k < turns; k ++ ) {
    if ( k ) { v.controls._rotateLeft( 0.8 ); v.controls.update(); }
    // (one frame first: what follows a part that a muscle's motion has just bent, the blue edge of the selected muscle,
    // is drawn in its new place only from the second frame on, with or without the squares)
    v.renderNow();
    const A = grab( false, true ), B = grab( true, true ), m = ink.lastMask, onSquares = ink.mesh.geometry !== ink._whole;
    const C = k ? null : grab( true, false );
    if ( onSquares && m ) { out.masked ++; out.squares = Math.max( out.squares, +( m.on / m.all ).toFixed( 3 ) ); }
    for ( let i = 0; i < A.length; i += 4 ) {
      if ( A[ i ] !== B[ i ] || A[ i + 1 ] !== B[ i + 1 ] || A[ i + 2 ] !== B[ i + 2 ] || A[ i + 3 ] !== B[ i + 3 ] ) { out.differ ++; if ( out.at.length < 5 ) out.at.push( ( i / 4 ) % W + ',' + Math.floor( i / 4 / W ) ); }
      if ( C && ( A[ i ] !== C[ i ] || A[ i + 1 ] !== C[ i + 1 ] || A[ i + 2 ] !== C[ i + 2 ] ) ) out.inked ++;
    }
  }
  if ( turns > 1 ) { v.controls._rotateLeft( - 0.8 * ( turns - 1 ) ); v.controls.update(); }
  ink.masked = was; ink._maskRest = 0;
  if ( v.outlines !== lines ) { v.outlines = lines; v.applyVisibility(); }
  v.renderNow();
  return out;
};
// the same as one line of a report
export const maskSaid = ( r ) => r.differ + ' pixels differ' + ( r.at.length ? ' (at ' + r.at.join( ' ' ) + ')' : '' ) + ', the lines change ' + r.inked + ' pixels, the pass takes at most ' + Math.round( r.squares * 100 ) + ' % of the screen';
