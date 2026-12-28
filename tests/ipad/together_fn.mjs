// (2026-12-23, thread "Reach steady 60+ fps everywhere") The parts that look alike are drawn together (js/together.js).
// Run in the page, for the view as it stands at this very moment: the finished picture and the outlines' map with the
// parts drawn together and with every part drawn on its own, compared to the pixel.
// Where two parts have a surface at the very same depth, the one drawn later shows, so there alone the order may decide:
// such pixels are found by drawing every part on its own once more in the opposite order, and counted apart (ties).
// others: pixels that differ and are no ties (by: the largest step of one, of 255); map: the same in the outlines' map.
// (2026-12-28) A Play that the graphics chip puts together: it mixes the poses with shorter numbers than the page does, so a point lies
// a thousandth of a millimetre elsewhere, and the outlines' map holds distances that fine (24 bits; a nerve's or a vessel's in steps of
// 0.007 % of the distance). So with such parts in the picture a pixel of the map counts when it names another part or lies more than
// MAP_MM further or nearer, and as in the finished picture a few on the very rim of a part are let through.
// Without such parts a pixel of the map counts when it is off by more than the smallest step of what is written there (0.0012 mm): Safari's engine
// rounds a point's place the other way by that much when it comes out of a table.
export const togetherSame = () => {
  const v = window.skullApp.viewer, R = v.renderer, gl = R.getContext(), T = v.together, ask = v.requestRender;
  const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight;
  const draw = ( off, back = false ) => {
    T.off = off;
    if ( back ) R.setOpaqueSort( ( a, b ) => a.groupOrder - b.groupOrder || a.renderOrder - b.renderOrder || b.material.id - a.material.id || b.id - a.id );
    v.renderNow(); v.renderNow(); // (twice: what follows a part bent this moment is in its place from the second on)
    if ( back ) R.setOpaqueSort( null );
    const a = new Uint8Array( W * H * 4 ), t = v.ink.target, m = v.ink.active ? new Uint8Array( t.width * t.height * 4 ) : null;
    gl.readPixels( 0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, a );
    if ( m ) R.readRenderTargetPixels( t, 0, 0, t.width, t.height, m );
    return { a, m, calls: v.lastInfo.calls };
  };
  const same = ( A, B, i ) => A[ i ] === B[ i ] && A[ i + 1 ] === B[ i + 1 ] && A[ i + 2 ] === B[ i + 2 ] && A[ i + 3 ] === B[ i + 3 ];
  // (a pixel of the outlines' map read as js/edge-ink.js writes it: the part in r, 127 for a strand with its number in g; the distance, in metres)
  const MAP_MM = 0.1, strand = ( M, i ) => M[ i ] === 127;
  const metres = ( M, i ) => ( strand( M, i ) ? 0.002 * 2 ** ( ( ( M[ i + 1 ] > 127 ? 65536 : 0 ) + M[ i + 2 ] * 256 + M[ i + 3 ] ) / 131071 * 13.5 ) : ( M[ i + 1 ] / 255 + M[ i + 2 ] / 65025 + M[ i + 3 ] / 16581375 ) * v.ink.far.value );
  const steps = ( M, i ) => ( strand( M, i ) ? ( M[ i + 1 ] > 127 ? 65536 : 0 ) + M[ i + 2 ] * 256 + M[ i + 3 ] : M[ i + 1 ] * 65025 + M[ i + 2 ] * 255 + M[ i + 3 ] );
  const named = ( A, B, i ) => A[ i ] === B[ i ] && ( ! strand( A, i ) || ( A[ i + 1 ] & 127 ) === ( B[ i + 1 ] & 127 ) );
  const step = ( A, B, i ) => same( A, B, i ) || named( A, B, i ) && Math.abs( steps( A, i ) - steps( B, i ) ) <= 1;
  const close = ( A, B, i ) => same( A, B, i ) || named( A, B, i ) && Math.abs( metres( A, i ) - metres( B, i ) ) * 1000 <= MAP_MM;
  const count = ( A, B ) => { let n = 0; for ( let i = 0; i < A.length; i += 4 ) if ( ! same( A, B, i ) ) n ++; return n; };
  // A and B differ here, and nothing within `near` pixels changes with the order of drawing
  const others = ( A, B, C, w, near, alike = same ) => {
    let n = 0, by = 0; const h = A.length / 4 / w, at = [];
    for ( let i = 0; i < A.length; i += 4 ) {
      if ( alike( A, B, i ) ) continue;
      const x = ( i / 4 ) % w, y = Math.floor( i / 4 / w );
      let tie = false;
      for ( let Y = Math.max( 0, y - near ); Y <= Math.min( h - 1, y + near ) && ! tie; Y ++ ) for ( let X = Math.max( 0, x - near ); X <= Math.min( w - 1, x + near ) && ! tie; X ++ ) tie = ! same( A, C, ( Y * w + X ) * 4 );
      if ( tie ) continue;
      n ++;
      for ( let c = 0; c < 4; c ++ ) by = Math.max( by, Math.abs( A[ i + c ] - B[ i + c ] ) );
      if ( at.length < 4 ) at.push( x + ',' + y );
    }
    return { n, by, at };
  };
  const was = T.off;
  v.requestRender = () => {};
  try {
    const B = draw( false ), facts = T.facts(), A = draw( true );
    const out = { on: facts.on, parts: facts.parts, alone: facts.alone, bent: facts.bent, posed: facts.posed, calls: B.calls, before: A.calls, drawn: count( A.a, new Uint8Array( A.a.length ) ), differ: count( A.a, B.a ), others: 0, by: 0, at: [], map: 0, ties: 0 };
    const inMap = A.m ? count( A.m, B.m ) : 0;
    if ( out.differ || inMap ) {
      const C = draw( true, true ), o = others( A.a, B.a, C.a, W, 3 );
      out.others = o.n; out.by = o.by; out.at = o.at; out.ties = count( A.a, C.a );
      if ( A.m ) out.map = others( A.m, B.m, C.m, v.ink.target.width, 1, facts.posed ? close : step ).n;
    }
    return out;
  } finally { T.off = was; v.requestRender = ask; v.renderNow(); }
};
// (a pixel or two that rounds the other way by a few steps aside; posed: a Play put together by the graphics chip, see above)
// (the test machine draws for Safari's engine with colours that are rounded by 1 or 2 of 255 differently from one way to the other)
export const togetherFine = ( r ) => r.on && ( r.posed ? r.map <= 6 && r.others <= 12 : r.map === 0 && ( r.others <= 6 && r.by <= 6 || r.others <= 150 && r.by <= 2 ) );
export const togetherSaid = ( r ) => r.differ + ' of ' + r.drawn + ' pixels differ, ' + ( r.differ ? ( r.differ - r.others ) + ' of them where two parts share a surface, the others by ' + r.by + ' of 255 at most' + ( r.at.length ? ' (at ' + r.at.join( ' ' ) + ')' : '' ) + '; ' : '' ) + r.calls + ' draws in place of ' + r.before;
