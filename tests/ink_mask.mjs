// The outlines' squares (js/ink-mask.js, 2026-12-23): no browser needed.  usage: node tests/ink_mask.mjs
// The ink pass is drawn only on the squares that lie within the line's reach of a part's box on screen. Whatever the
// eye and the boxes: every pixel that a point of a box falls on, and every pixel within the reach of it, must lie on
// a square that is taken; and the squares must not be the whole screen when the boxes are small. Tried on thousands
// of random boxes and eyes (in front of the eye, beside it, behind it, across its plane), and on the edge cases.
import { InkMask } from '../js/ink-mask.js';

let seed = 12345;
const rnd = () => { seed = ( seed * 1103515245 + 12345 ) & 0x7fffffff; return seed / 0x7fffffff; };
const between = ( a, b ) => a + ( b - a ) * rnd();

// projection x view, column by column (as three keeps a matrix): a perspective eye at `eye` looking at `to`
function eyeMatrix( eye, to, fovDeg, aspect, near, far, up = [ 0.03, 1, 0.02 ] ) {
  const sub = ( a, b ) => [ a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] ], len = ( a ) => Math.hypot( ...a ), unit = ( a ) => a.map( ( x ) => x / len( a ) );
  const cross = ( a, b ) => [ a[ 1 ] * b[ 2 ] - a[ 2 ] * b[ 1 ], a[ 2 ] * b[ 0 ] - a[ 0 ] * b[ 2 ], a[ 0 ] * b[ 1 ] - a[ 1 ] * b[ 0 ] ], dot = ( a, b ) => a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ];
  const z = unit( sub( eye, to ) ), x = unit( cross( up, z ) ), y = cross( z, x );
  const V = [ x[ 0 ], y[ 0 ], z[ 0 ], 0, x[ 1 ], y[ 1 ], z[ 1 ], 0, x[ 2 ], y[ 2 ], z[ 2 ], 0, - dot( x, eye ), - dot( y, eye ), - dot( z, eye ), 1 ];
  const f = 1 / Math.tan( fovDeg * Math.PI / 360 );
  const P = [ f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, ( far + near ) / ( near - far ), - 1, 0, 0, 2 * far * near / ( near - far ), 0 ];
  const M = new Array( 16 ).fill( 0 );
  for ( let c = 0; c < 4; c ++ ) for ( let r = 0; r < 4; r ++ ) for ( let k = 0; k < 4; k ++ ) M[ c * 4 + r ] += P[ k * 4 + r ] * V[ c * 4 + k ];
  return M;
}
// where a point falls on a picture of w x h pixels, or null when it is not in front of the near plane
function pixelOf( e, p, w, h, near ) {
  const x = e[ 0 ] * p[ 0 ] + e[ 4 ] * p[ 1 ] + e[ 8 ] * p[ 2 ] + e[ 12 ], y = e[ 1 ] * p[ 0 ] + e[ 5 ] * p[ 1 ] + e[ 9 ] * p[ 2 ] + e[ 13 ], q = e[ 3 ] * p[ 0 ] + e[ 7 ] * p[ 1 ] + e[ 11 ] * p[ 2 ] + e[ 15 ];
  if ( q < near ) return null;
  return [ ( x / q * 0.5 + 0.5 ) * w, ( y / q * 0.5 + 0.5 ) * h ];
}
// the squares taken, from the triangles that end() made
function squares( M, used ) {
  const g = new Uint8Array( M.cols * M.rows ), P = M.pos;
  for ( let i = 0; i < used; i += 18 ) {
    // (the last square of a row or column can be cut off by the picture's edge)
    const c0 = Math.round( ( P[ i ] + 1 ) / 2 * M.w / M.T ), c1 = Math.min( M.cols, Math.ceil( ( P[ i + 3 ] + 1 ) / 2 * M.w / M.T - 1e-4 ) ), r = Math.round( ( P[ i + 1 ] + 1 ) / 2 * M.h / M.T );
    for ( let c = c0; c < c1; c ++ ) g[ r * M.cols + c ] ++;
  }
  return g;
}

const fails = [];
const ok = ( pass, what ) => { if ( ! pass ) fails.push( what ); };
let boxes = 0, points = 0, across = 0, taken = 0, all = 0, rect = 0, flat = 0, onEdge = 0;
const M = new InkMask();
const WORTH = M.worth;
ok( WORTH > 1000 && WORTH < 1e5, 'a part is taken row by row when that leaves out more than ' + WORTH + ' pixels' );
// (three times over: as the app has it, every larger part row by row, and every part as its rectangle)
for ( const worth of [ WORTH, 0, Infinity ] ) for ( let run = 0; run < 400; run ++ ) {
  M.worth = worth;
  const w = [ 1620, 810, 1353, 37, 2160 ][ run % 5 ], h = [ 2160, 1080, 1804, 53, 1620 ][ run % 5 ], T = [ 16, 16, 16, 16, 32, 8 ][ run % 6 ], reach = 2 + ( run % 7 ), near = 0.01;
  // (most runs: an eye round a body of 1.7 m; some: the eye inside the model, parts beside and behind it;
  // every third eye is rolled, so that long parts lie at every slant)
  const inside = run % 4 === 3, dist = inside ? between( 0.02, 0.3 ) : between( 0.3, 3 ), a = between( 0, 6.28 ), up = between( - 1, 1 );
  const to = [ between( - 0.2, 0.2 ), between( - 0.6, 0.6 ), between( - 0.1, 0.1 ) ], eye = [ to[ 0 ] + dist * Math.cos( a ), to[ 1 ] + dist * up, to[ 2 ] + dist * Math.sin( a ) ];
  const list = [];
  for ( let k = 0, n = 1 + Math.floor( rnd() * 40 ); k < n; k ++ ) {
    const c = [ between( - 0.3, 0.3 ), between( - 0.85, 0.85 ), between( - 0.15, 0.15 ) ], long = rnd() < 0.3, axis = Math.floor( rnd() * 3 );
    const s = [ between( 0, 0.08 ), between( 0, 0.08 ), between( 0, 0.06 ) ];
    if ( long ) { for ( let i = 0; i < 3; i ++ ) s[ i ] = between( 0, 0.02 ); s[ axis ] = between( 0.1, 0.5 ); }
    // (flat boxes too: a sheet, a line, a point)
    const thin = rnd(); if ( thin < 0.12 ) { s[ Math.floor( rnd() * 3 ) ] = 0; flat ++; if ( thin < 0.04 ) s[ Math.floor( rnd() * 3 ) ] = 0; if ( thin < 0.01 ) s[ 0 ] = s[ 1 ] = s[ 2 ] = 0; }
    list.push( [ c[ 0 ] - s[ 0 ], c[ 1 ] - s[ 1 ], c[ 2 ] - s[ 2 ], c[ 0 ] + s[ 0 ], c[ 1 ] + s[ 1 ], c[ 2 ] + s[ 2 ] ] );
  }
  // (some eyes stand exactly in the plane of a face of the first box, or look straight along an axis: faces seen on edge)
  if ( run % 7 === 5 && ! inside ) { const b0 = list[ 0 ]; eye[ 0 ] = b0[ 3 ]; if ( run % 2 ) eye[ 1 ] = b0[ 4 ]; onEdge ++; }
  if ( run % 7 === 6 && ! inside ) { eye[ 0 ] = to[ 0 ]; eye[ 1 ] = to[ 1 ]; eye[ 2 ] = to[ 2 ] + dist; onEdge ++; }
  const e = eyeMatrix( eye, to, 28, w / h, near, 50, run % 3 === 1 ? [ between( - 1, 1 ), between( - 1, 1 ), between( - 0.3, 0.3 ) ] : run % 7 === 6 ? [ 0, 1, 0 ] : undefined );
  M.begin( w, h, T, reach );
  for ( const b of list ) { M.box( e, b ); boxes ++; }
  const used = M.end(), g = squares( M, used );
  ok( used % 18 === 0 && used <= M.pos.length, 'run ' + run + ': the triangles fit their array' );
  ok( ! g.some( ( x ) => x > 1 ), 'run ' + run + ': no square is drawn twice' );
  let on = 0; for ( const x of g ) if ( x ) on ++;
  ok( on === M.on && M.all === M.cols * M.rows, 'run ' + run + ': the count of squares is right (' + on + ' against ' + M.on + ')' );
  taken += on; all += M.all;
  // every point of every box, and the reach round it
  for ( const b of list ) {
    let behind = 0, front = 0;
    for ( let k = 0; k < 60; k ++ ) {
      // corners, points on edges and faces, points inside
      const t = [ 0, 1, 2 ].map( () => k < 8 ? 0 : rnd() < 0.5 ? ( rnd() < 0.5 ? 0 : 1 ) : rnd() );
      if ( k < 8 ) { t[ 0 ] = k & 1; t[ 1 ] = ( k >> 1 ) & 1; t[ 2 ] = ( k >> 2 ) & 1; }
      const p = [ b[ 0 ] + t[ 0 ] * ( b[ 3 ] - b[ 0 ] ), b[ 1 ] + t[ 1 ] * ( b[ 4 ] - b[ 1 ] ), b[ 2 ] + t[ 2 ] * ( b[ 5 ] - b[ 2 ] ) ];
      const at = pixelOf( e, p, w, h, near );
      if ( ! at ) { behind ++; continue; }
      front ++; points ++;
      for ( const [ ox, oy ] of [ [ 0, 0 ], [ - reach, - reach ], [ reach, - reach ], [ - reach, reach ], [ reach, reach ] ] ) {
        const x = Math.floor( at[ 0 ] + ox ), y = Math.floor( at[ 1 ] + oy );
        if ( x < 0 || y < 0 || x >= w || y >= h ) continue;
        if ( ! g[ Math.floor( y / T ) * M.cols + Math.floor( x / T ) ] ) { ok( false, 'run ' + run + ': pixel ' + x + ',' + y + ' of a box (reach ' + reach + ', squares of ' + T + ') lies on no square; box ' + b.map( ( v ) => v.toFixed( 3 ) ) ); break; }
      }
    }
    if ( behind && front ) across ++;
  }
}
// the squares are far fewer than the screen when the boxes are small: a long thin box seen at a slant takes
// less than half of the rectangle round it
{
  const w = 1620, h = 2160, e = eyeMatrix( [ 0, 0, 2.4 ], [ 0, 0, 0 ], 28, w / h, 0.01, 50 );
  M.begin( w, h, 16, 4 );
  const k = 0.5; // (a thin slanted bar is not a box along the axes: many short boxes along a diagonal stand for it)
  for ( let i = 0; i < 40; i ++ ) M.box( e, [ - k + i * 0.025, - k + i * 0.025, 0, - k + i * 0.025 + 0.03, - k + i * 0.025 + 0.03, 0.02 ] );
  M.end();
  ok( M.on > 100 && M.on < M.all * 0.12, 'forty small boxes along a diagonal take ' + M.on + ' of ' + M.all + ' squares (under 12 %)' );
  M.begin( w, h, 16, 4 ); M.end();
  ok( M.on === 0, 'no part, no square' );
  M.begin( w, h, 16, 4 ); M.box( e, [ - 5, - 5, - 1, 5, 5, 0 ] ); const used = M.end();
  ok( M.on === M.all && used === M.rows * 18, 'a box larger than the screen takes every square, one run a row' );
  // one long box, seen at a slant (the eye is rolled): its outline, not the rectangle round it
  M.worth = WORTH;
  const tilt = eyeMatrix( [ 0.4, 0.3, 2.3 ], [ 0, 0, 0 ], 28, w / h, 0.01, 50, [ 1, 1, 0 ] );
  M.begin( w, h, 16, 4 ); M.box( tilt, [ - 0.02, - 0.7, - 0.02, 0.02, 0.7, 0.02 ] ); M.end();
  const slim = M.on;
  let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity;
  for ( let i = 0; i < 8; i ++ ) { const at = pixelOf( tilt, [ i & 1 ? 0.02 : - 0.02, i & 2 ? 0.7 : - 0.7, i & 4 ? 0.02 : - 0.02 ], w, h, 0.01 ); x0 = Math.min( x0, at[ 0 ] ); x1 = Math.max( x1, at[ 0 ] ); y0 = Math.min( y0, at[ 1 ] ); y1 = Math.max( y1, at[ 1 ] ); }
  rect = ( Math.floor( ( x1 + 4 ) / 16 ) - Math.floor( ( x0 - 4 ) / 16 ) + 1 ) * ( Math.floor( ( y1 + 4 ) / 16 ) - Math.floor( ( y0 - 4 ) / 16 ) + 1 );
  ok( slim > 50 && slim < rect * 0.5, 'a long box seen at a slant takes ' + slim + ' squares, under half of the ' + rect + ' of the rectangle round it' );
  // and the same box seen upright fills its rectangle: taken whole, with nothing laid row by row
  const upright = eyeMatrix( [ 0, 0, 2.4 ], [ 0, 0, 0 ], 28, w / h, 0.01, 50, [ 0, 1, 0 ] );
  M.begin( w, h, 16, 4 ); M.box( upright, [ - 0.02, - 0.7, - 0.02, 0.02, 0.7, 0.02 ] ); M.end();
  ok( ! M.rowD.some( ( v ) => v !== 0 ) && M.on > 300, 'the same box seen upright is taken as its rectangle (' + M.on + ' squares)' );
  M.begin( w, h, 16, 4 ); M.box( tilt, [ - 0.02, - 0.7, - 0.02, 0.02, 0.7, 0.02 ] ); M.end();
  ok( M.rowD.some( ( v ) => v !== 0 ), 'and at a slant it is taken row by row' );
  rect = slim + ' of ' + rect;
}
console.log( boxes + ' boxes from 3 x 400 eyes (' + flat + ' flat; ' + onEdge + ' eyes in the plane of a face or along an axis), ' + points + ' points checked with their reach, ' + across + ' boxes across the eye\'s plane; squares taken: ' + ( 100 * taken / all ).toFixed( 1 ) + ' % of the screens; a long box at a slant: ' + rect + ' squares of its rectangle' );
if ( fails.length ) { console.log( fails.length + ' FAILED:\n  ' + fails.slice( 0, 12 ).join( '\n  ' ) ); process.exit( 1 ); }
console.log( 'INK MASK: PASS' );
