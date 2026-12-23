// The notes page's ink, drawn piece by piece (js/ink_pieces.js, 2026-12-23): no browser needed.  usage: node tests/ink_pieces.mjs
// 1. Every pixel that is not right is in a piece, whatever is added, moved and taken: checked against a plain map of
//    the canvas. No piece reaches over the edge of its square or of the canvas. What shows is taken first.
// 2. Wherever the page is scrolled, what shows of the sheet lies on the canvas after the picture has been moved along,
//    in whole pixels; it is moved seldom, and never twice for one place.
import { Pieces, place, slip } from '../js/ink_pieces.js';

let seed = 4711, bad = 0, n = 0;
const rnd = () => { seed = ( seed * 1103515245 + 12345 ) & 0x7fffffff; return seed / 0x7fffffff; };
const between = ( a, b ) => a + ( b - a ) * rnd(), whole = ( a, b ) => Math.floor( between( a, b + 1 ) );
const test = ( name, ok, more ) => { n ++; if ( ! ok ) { bad ++; if ( bad < 20 ) console.log( 'FAIL', name, more === undefined ? '' : JSON.stringify( more ) ); } };

// ---- 1. the pieces against a plain map of the canvas
for ( let round = 0; round < 300; round ++ ) {
  const T = whole( 5, 40 ), w = whole( 1, 90 ), h = whole( 1, 90 ), P = new Pieces( T );
  let map = new Uint8Array( w * h ).fill( 1 ); // 1: not right
  P.reset( w, h );
  const covers = () => { const g = new Uint8Array( w * h ); let fits = true; for ( const r of P.m.values() ) { if ( r[ 0 ] < 0 || r[ 1 ] < 0 || r[ 2 ] > w || r[ 3 ] > h || r[ 2 ] - r[ 0 ] > T || r[ 3 ] - r[ 1 ] > T || r[ 0 ] >= r[ 2 ] || r[ 1 ] >= r[ 3 ] ) fits = false; if ( Math.floor( r[ 0 ] / T ) !== Math.floor( ( r[ 2 ] - 1 ) / T ) || Math.floor( r[ 1 ] / T ) !== Math.floor( ( r[ 3 ] - 1 ) / T ) ) fits = false; for ( let y = r[ 1 ]; y < r[ 3 ]; y ++ ) for ( let x = r[ 0 ]; x < r[ 2 ]; x ++ ) g[ y * w + x ] = 1; } let all = true; for ( let i = 0; i < g.length; i ++ ) if ( map[ i ] && ! g[ i ] ) all = false; return { all, fits }; };
  for ( let step = 0; step < 30; step ++ ) {
    const what = rnd();
    if ( what < 0.35 ) { // a rectangle, over the edges too, not whole numbers
      const x0 = between( - 20, w + 10 ), y0 = between( - 20, h + 10 ), x1 = x0 + between( - 2, 40 ), y1 = y0 + between( - 2, 40 );
      P.add( x0, y0, x1, y1 );
      if ( x1 > x0 && y1 > y0 ) for ( let y = Math.max( 0, Math.floor( y0 ) ); y < Math.min( h, Math.ceil( y1 ) ); y ++ ) for ( let x = Math.max( 0, Math.floor( x0 ) ); x < Math.min( w, Math.ceil( x1 ) ); x ++ ) map[ y * w + x ] = 1;
    } else if ( what < 0.55 ) { // the picture moves
      const dx = whole( - w - 3, w + 3 ), dy = whole( - h - 3, h + 3 ), to = new Uint8Array( w * h ).fill( 1 );
      for ( let y = 0; y < h; y ++ ) for ( let x = 0; x < w; x ++ ) { const a = x - dx, b = y - dy; if ( a >= 0 && b >= 0 && a < w && b < h ) to[ y * w + x ] = map[ b * w + a ]; }
      map = to; P.move( dx, dy );
    } else { // some pieces are drawn
      const a = whole( - 10, w ), b = whole( - 10, h ), see = [ a, b, a + whole( 1, 40 ), b + whole( 1, 40 ) ], only = rnd() < 0.3;
      const inSee = ( r ) => r[ 0 ] < see[ 2 ] && r[ 2 ] > see[ 0 ] && r[ 1 ] < see[ 3 ] && r[ 3 ] > see[ 1 ];
      for ( let k = 0; k < 4; k ++ ) {
        const shows = P.shows( see ), left = [ ...P.m.values() ].map( ( r ) => r.slice() ), r = P.next( see, only );
        test( 'what shows is said to show', shows === left.some( inSee ) );
        if ( ! r ) { test( 'nothing is handed out only when nothing is left', only ? ! shows : ! left.length ); break; }
        test( 'what shows is taken first', ! shows || inSee( r ), { see, r } );
        for ( let y = r[ 1 ]; y < r[ 3 ]; y ++ ) for ( let x = r[ 0 ]; x < r[ 2 ]; x ++ ) map[ y * w + x ] = 0;
      }
    }
    const c = covers();
    test( 'every pixel that is not right is in a piece', c.all, { round, step, T, w, h } );
    test( 'no piece leaves its square or the canvas', c.fits, { round, step, T, w, h } );
  }
}

// ---- 2. the sheet on the canvas
let moves = 0, steps = 0;
for ( let round = 0; round < 4000; round ++ ) {
  const V = between( 300, 2200 ), W = Math.ceil( V + between( 0, 400 ) ), S = between( 200, 9000 );
  // (o: the sheet's edge in the area, as the page may lie: a neighbour page's room lets it leave the area altogether)
  let o = between( V - S - 1500, 1500 ), p = place( o, S, V, W );
  const shows = ( p, o ) => { const v = p - o, a = Math.max( v, p ), b = Math.min( v + V, p + S ); return b <= a ? null : [ a, b ]; };
  const onIt = ( name ) => { const s = shows( p, o ); if ( s ) test( name, s[ 0 ] >= - 1.01 && s[ 1 ] <= W + 1.01, { V, W, S, o, p, s } ); };
  test( 'the sheet lies on whole pixels', Number.isInteger( p ) );
  onIt( 'what shows of the sheet lies on the canvas' );
  test( 'no move is asked for at the place it was given', slip( p, o, S, V, W ) === 0 || W - V < 8, { V, W, S, o, p, d: slip( p, o, S, V, W ) } );
  for ( let k = 0; k < 40; k ++ ) {
    o = Math.min( 1500, Math.max( V - S - 1500, o + between( - 60, 60 ) * ( rnd() < 0.1 ? 20 : 1 ) ) );
    const d = slip( p, o, S, V, W );
    steps ++;
    test( 'a move is whole pixels', Number.isInteger( d ) );
    if ( d ) moves ++;
    p += d;
    onIt( 'what shows of the sheet lies on the canvas after a scroll' );
    test( 'never twice for one place', W - V < 8 || slip( p, o, S, V, W ) === 0, { V, W, S, o, p } );
    if ( S <= W ) test( 'a sheet that fits is never moved', d === 0, { V, W, S, o, p, d } );
  }
}
test( 'the picture is moved seldom', moves / steps < 0.25, { moves, steps } );
console.log( bad ? 'INK PIECES: FAIL (' + bad + ' of ' + n + ')' : 'INK PIECES: PASS (' + n + ' checks, the picture moved along at ' + Math.round( 100 * moves / steps ) + ' % of the scroll steps)' );
process.exit( bad ? 1 : 0 );
