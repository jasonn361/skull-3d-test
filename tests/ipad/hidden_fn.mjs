// (2026-12-28, thread "Reach steady 60+ fps everywhere") While the model moves, what lies hidden is drawn light (js/seen.js). Run in the page, for
// the view as it stands: a turn of so many pictures, deg degrees each, every one of them drawn twice at the very same place: as the app does it, and with
// every part taken for seen. The turn has a clock of its own, a picture every 16.7 ms, and an answer of the chip comes three pictures after it was asked for,
// as on a device (the test machine takes a second for a picture). Then the model is put back.
export const hiddenTurn = async ( [ deg, frames ] ) => {
  const v = window.skullApp.viewer, G = v.together, S = G.seen, gl = v.renderer.getContext(), c = v.camera, from = c.position.clone(), wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
  const real = performance.now.bind( performance ), ask = v.requestRender, told = S._told, lag = 3, queue = [], out = { known: S.known, hidden: S.facts().hidden, light: [], all: [], part: [], pieces: 0, looks: S.looks };
  let T = real() + 1000, f = 0, may = 0;
  const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight, A = new Uint8Array( W * H * 4 ), B = new Uint8Array( W * H * 4 ), L = G.lighter, off = L.offPerMetre;
  const shot = ( to ) => { G.onTheMove = true; v.renderNow(); G.onTheMove = false; gl.readPixels( 0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, to ); return G.last.drawn; };
  v.requestRender = () => {}; performance.now = () => T;
  S._told = ( a ) => queue.push( { a, at: f + lag } );
  clearTimeout( S._timer );
  for ( let i = 0; i < 500 && v._raf; i ++ ) await wait( 10 );   // (a frame that the app had asked for before: it would come between the two pictures of a pair)
  try {
    for ( ; f < frames; f ++ ) {
      T += 1000 / 60;
      while ( queue[ 0 ]?.at <= f ) told.call( S, queue.shift().a );
      v.controls._rotateLeft( deg * Math.PI / 180 ); v.controls.update();
      L.offPerMetre = ( ...x ) => ( may = off.apply( L, x ) );
      const had = !! S._now; out.light.push( shot( A ) ); if ( had ) out.pieces ++;
      for ( let i = 0; i < 3000 && S._asked && ! queue.length; i ++ ) await wait( 3 );
      L.offPerMetre = () => may; S.hidden = () => null; S.moving = S.goesOn = () => {};
      out.all.push( shot( B ) );
      delete S.hidden; delete S.moving; delete S.goesOn;
      let n = 0, model = 0;
      for ( let i = 0; i < A.length; i += 4 ) {
        if ( Math.abs( B[ i ] - B[ 0 ] ) + Math.abs( B[ i + 1 ] - B[ 1 ] ) + Math.abs( B[ i + 2 ] - B[ 2 ] ) > 24 ) model ++;
        if ( Math.max( Math.abs( A[ i ] - B[ i ] ), Math.abs( A[ i + 1 ] - B[ i + 1 ] ), Math.abs( A[ i + 2 ] - B[ i + 2 ] ) ) > 16 ) n ++;
      }
      out.part.push( + ( 100 * n / model ).toFixed( 3 ) );
    }
  } finally {
    performance.now = real; delete L.offPerMetre; delete S.hidden; delete S.moving; delete S.goesOn; delete S._told;
    S._asked = S._now = null; v.requestRender = ask;
    c.position.copy( from ); v.controls.update(); v.requestRender();
  }
  out.looks = S.looks - out.looks;
  return out;
};
