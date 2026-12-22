// Where a new picture goes on a note page (js/page_room.js), on its own, without a browser: a second or two.
//   node tests/page_room.mjs        (last line PAGE ROOM: PASS|FAIL)
// Made pages with a known answer first, then hundreds of random pages: every place it gives must be on the page,
// keep the picture's shape and lie clear of everything on it (measured from the strokes themselves, not from the
// squares the search uses), and it may say "no room" only where a finer look finds none either.
import { freePlace } from '../js/page_room.js';

const sheet = { w: 810, h: 1146 }, bad = [];
let done = 0;
const ok = ( what, on, more ) => { done ++; if ( ! on ) { bad.push( what ); console.log( 'FAIL', what, more === undefined ? '' : JSON.stringify( more ) ); } };
const stroke = ( pts, W = 2.5 ) => ( { px: pts.map( ( p ) => p[ 0 ] ), py: pts.map( ( p ) => p[ 1 ] ), n: pts.length, W } );
const line = ( x0, y0, x1, y1, W ) => stroke( [ [ x0, y0 ], [ x1, y1 ] ], W );
const words = ( x0, y0, x1, n, step = 32 ) => Array.from( { length: n }, ( _, i ) => stroke( Array.from( { length: 60 }, ( _, k ) => [ x0 + ( x1 - x0 ) * k / 59, y0 + i * step - 7 + 7 * Math.sin( k * 1.9 + i ) ] ) ) );
const box = ( x0, y0, x1, y1 ) => stroke( [ [ x0, y0 ], [ x1, y0 ], [ x1, y1 ], [ x0, y1 ], [ x0, y0 ] ] );
const want = ( ar = 1, cx = 405, cy = 573 ) => { const w = 360, h = w * ar; return { x: Math.round( cx - w / 2 ), y: Math.round( ( cy - h / 2 ) * 4 ) / 4, w, h }; };
// the least distance from the picture to the strokes' edge and to the boxes, exactly
const segments = ( s ) => ( s.n === 1 ? [ [ 0, 0 ] ] : Array.from( { length: s.n - 1 }, ( _, i ) => [ i, i + 1 ] ) );
const near = ( r, x, y ) => Math.hypot( Math.max( r[ 0 ] - x, 0, x - r[ 2 ] ), Math.max( r[ 1 ] - y, 0, y - r[ 3 ] ) );
const clear = ( r, page ) => {
  let d = Infinity;
  for ( const b of page.solid || [] ) d = Math.min( d, Math.hypot( Math.max( r[ 0 ] - b[ 2 ], 0, b[ 0 ] - r[ 2 ] ), Math.max( r[ 1 ] - b[ 3 ], 0, b[ 1 ] - r[ 3 ] ) ) );
  for ( const s of page.ink || [] ) for ( const [ i, j ] of segments( s ) ) {
    if ( Math.min( s.px[ i ], s.px[ j ] ) > r[ 2 ] + 60 || Math.max( s.px[ i ], s.px[ j ] ) < r[ 0 ] - 60 || Math.min( s.py[ i ], s.py[ j ] ) > r[ 3 ] + 60 || Math.max( s.py[ i ], s.py[ j ] ) < r[ 1 ] - 60 ) continue; // far off
    const L = Math.hypot( s.px[ j ] - s.px[ i ], s.py[ j ] - s.py[ i ] ), n = Math.max( 1, Math.ceil( L ) );
    for ( let k = 0; k <= n; k ++ ) d = Math.min( d, near( r, s.px[ i ] + ( s.px[ j ] - s.px[ i ] ) * k / n, s.py[ i ] + ( s.py[ j ] - s.py[ i ] ) * k / n ) - s.W / 2 );
  }
  return d;
};
// is there a place for a w x h box, clear of everything by m? In squares of 2 px, every place looked at
const finer = ( page, w, h, m ) => {
  const nx = 405, ny = 573, t = new Uint8Array( nx * ny ), n = nx + 1, s = new Int32Array( n * ( ny + 1 ) );
  const take = ( x0, y0, x1, y1 ) => { for ( let y = Math.max( 0, Math.floor( y0 / 2 ) ); y < Math.min( ny, y1 / 2 ); y ++ ) for ( let x = Math.max( 0, Math.floor( x0 / 2 ) ); x < Math.min( nx, x1 / 2 ); x ++ ) t[ y * nx + x ] = 1; };
  for ( const b of page.solid ) take( b[ 0 ] - m, b[ 1 ] - m, b[ 2 ] + m, b[ 3 ] + m );
  for ( const q of page.ink ) for ( const [ i, j ] of segments( q ) ) {
    const k = Math.max( 1, Math.ceil( Math.hypot( q.px[ j ] - q.px[ i ], q.py[ j ] - q.py[ i ] ) / 4 ) ), r = m + q.W / 2;
    for ( let a = 0; a <= k; a ++ ) { const x = q.px[ i ] + ( q.px[ j ] - q.px[ i ] ) * a / k, y = q.py[ i ] + ( q.py[ j ] - q.py[ i ] ) * a / k; take( x - r, y - r, x + r, y + r ); }
  }
  for ( let y = 0; y < ny; y ++ ) for ( let x = 0; x < nx; x ++ ) s[ ( y + 1 ) * n + x + 1 ] = t[ y * nx + x ] + s[ y * n + x + 1 ] + s[ ( y + 1 ) * n + x ] - s[ y * n + x ];
  const a = Math.ceil( w / 2 ), b = Math.ceil( h / 2 );
  for ( let y = 4; y + b <= ny - 4; y ++ ) for ( let x = 4; x + a <= nx - 4; x ++ ) if ( s[ ( y + b ) * n + x + a ] - s[ y * n + x + a ] - s[ ( y + b ) * n + x ] + s[ y * n + x ] === 0 ) return [ x * 2, y * 2 ];
  return null;
};
const rect = ( q, ar ) => [ q.x, q.y, q.x + q.w, q.y + q.w * ar ];
const place = ( page, w, more = {} ) => freePlace( { sheet, want: w, ...page, ...more } );

// ---- made pages ----
{
  const w = want( 0.75 ), q = place( {}, w );
  ok( 'an empty page: the usual place, not a pixel off', q.x === w.x && q.y === w.y && q.w === w.w, q );
}
{
  const w = want( 0.75 ), q = place( { ink: words( 40, 60, 770, 8 ) }, w );
  ok( 'writing at the top, far from the usual place: the usual place', q.x === w.x && q.y === w.y && q.w === w.w, q );
}
{
  const page = { ink: words( 150, 480, 660, 6 ) }, w = want( 0.75 ), q = place( page, w );
  ok( 'writing in the middle: full size, clear of it, below it and in line with the usual place', q && q.w === 360 && q.x === w.x && q.y > 480 + 5 * 32 && clear( rect( q, 0.75 ), page ) >= 12, q );
  ok( '... and near it (not at the foot of the page)', q.y < 480 + 5 * 32 + 40, q );
}
{
  const page = { ink: words( 40, 60, 380, 33 ) }, w = want( 1 ), q = place( page, w );
  ok( 'writing down the left half: the picture stands beside it, at the usual height', q && q.x >= 380 + 12 && Math.abs( q.y + q.w / 2 - 573 ) <= 6 && q.w >= 340 && clear( rect( q, 1 ), page ) >= 12, q );
}
{
  // a heading over the whole width and a column on the left: the free corner is free (not one big box around both)
  const page = { ink: [ ...words( 40, 60, 770, 4 ), ...words( 40, 200, 330, 28 ) ] }, q = place( page, want( 1 ) );
  ok( 'an L of writing: its free corner is used, full size', q && q.w === 360 && q.x > 330 && clear( rect( q, 1 ), page ) >= 12, q );
}
{
  // one long slanted line from corner to corner: its box is the whole page, the paper beside it is free
  const page = { ink: [ line( 20, 20, 790, 1126 ) ] }, q = place( page, want( 0.75 ) );
  ok( 'a line across the page: room beside it', q && q.w === 360 && clear( rect( q, 0.75 ), page ) >= 12, q );
}
{
  // an outline drawn across the usual place, with room for a smaller picture inside it: the picture goes beside it
  const page = { ink: [ box( 260, 420, 560, 900 ) ] }, q = place( page, want( 0.75 ) ), r = q && rect( q, 0.75 );
  ok( 'a sketch in the way: beside it, not inside it', q && q.w === 360 && ( r[ 3 ] < 420 || r[ 1 ] > 900 || r[ 0 ] > 560 || r[ 2 ] < 260 ) && clear( r, page ) >= 12, q );
  // ... inside it only when there is no other room
  const full = { ink: [ ...page.ink, ...words( 40, 60, 770, 11 ), ...words( 40, 460, 240, 14 ), ...words( 580, 460, 770, 14 ), ...words( 40, 940, 770, 7 ) ] }, i = place( full, want( 0.75 ) );
  ok( '... and inside it when nothing else is free', i && i.x > 260 && i.x + i.w < 560 && i.y > 420 && i.y + i.w * 0.75 < 900 && clear( rect( i, 0.75 ), full ) >= 12, i );
  // one that leaves the usual place free: a frame drawn for the picture keeps it
  const w = want( 0.75 ), k = place( { ink: [ box( 150, 300, 660, 800 ) ] }, w );
  ok( 'a frame around the free usual place: the usual place', k && k.x === w.x && k.y === w.y && k.w === w.w, k );
}
{
  // a frame drawn round the whole page: its inside is the page
  const page = { ink: [ box( 20, 20, 790, 1126 ), ...words( 150, 480, 660, 6 ) ] }, q = place( page, want( 0.75 ) );
  ok( 'a frame around the page: inside it, clear of the writing', q && q.w === 360 && clear( rect( q, 0.75 ), page ) >= 12, q );
}
{
  const page = { ink: [ ...words( 40, 60, 770, 14 ), ...words( 40, 760, 770, 12 ) ] }, q = place( page, want( 0.75 ) );
  ok( 'a gap of 240 between two blocks of writing: smaller, in the gap', q && q.w < 360 && q.w >= 180 && q.y > 480 && q.y + q.w * 0.75 < 760 && clear( rect( q, 0.75 ), page ) >= 12, q );
}
ok( 'a page written full: no room', place( { ink: words( 40, 60, 770, 34 ) }, want( 0.75 ) ) === null );
ok( 'a page written full: no room for a small photo either', place( { ink: words( 40, 60, 770, 34 ) }, want( 0.75 ), { least: 0.12 } ) === null );
ok( 'a page wholly covered by a box: no room', place( { solid: [ [ 0, 0, 810, 1146 ] ] }, want( 0.75 ) ) === null );
{
  const w = want( 0.75 ), a = place( {}, w ), solid = [ rect( a, 0.75 ) ], b = place( { solid }, w );
  solid.push( rect( b, 0.75 ) );
  const c = place( { solid }, w );
  ok( 'three pictures one after the other: none over another', b && c && clear( rect( b, 0.75 ), { solid: solid.slice( 0, 1 ) } ) >= 12 && clear( rect( c, 0.75 ), { solid } ) >= 12, [ a, b, c ] );
}
{
  // room for the picture's buttons (its trash over the corner, the words under it) where the page has it, else without
  const around = { t: 24, r: 24, b: 54, l: 0 }, page = { ink: words( 150, 480, 660, 6 ) };
  const q = place( page, want( 0.75 ), { around } );
  ok( 'the buttons have room too', q && q.w === 360 && clear( [ q.x, q.y - 24, q.x + q.w + 24, q.y + q.w * 0.75 + 54 ], page ) >= 0, q );
  const tight = { ink: [ ...words( 40, 60, 770, 14 ), ...words( 40, 800, 770, 11 ) ] }, r = place( tight, want( 0.75 ), { around } );
  ok( '... and cost no more than they must', r && clear( rect( r, 0.75 ), tight ) >= 12, r );
}
{
  // the usual place at the page's very edge (scrolled to the top): taken as it always was
  const w = { x: 225, y: 0, w: 360, h: 270 }, q = place( { ink: words( 40, 600, 770, 4 ) }, w );
  ok( 'the usual place at the edge of the page stays', q.x === 225 && q.y === 0 && q.w === 360, q );
}

// ---- random pages ----
let seed = 7;
const rnd = ( a = 1, b ) => { seed = ( seed * 1103515245 + 12345 ) % 2147483648; const v = seed / 2147483648; return b === undefined ? v * a : a + v * ( b - a ); };
let none = 0, moved = 0, small = 0, slowest = 0;
for ( let i = 0; i < 400; i ++ ) {
  const page = { solid: [], ink: [] }, full = rnd() < 0.35;
  for ( let k = Math.floor( rnd( 0, 4 ) ); k > 0; k -- ) { const x = rnd( 0, 700 ), y = rnd( 0, 1000 ); page.solid.push( [ x, y, x + rnd( 40, 300 ), y + rnd( 30, 260 ) ] ); }
  for ( let k = Math.floor( rnd( 0, full ? 9 : 4 ) ); k > 0; k -- ) { const x = rnd( 20, 500 ), y = rnd( 30, 1000 ); page.ink.push( ...words( x, y, Math.min( 800, x + rnd( 80, 700 ) ), Math.floor( rnd( 1, 14 ) ), rnd( 24, 50 ) ).filter( ( s ) => s.py[ 0 ] < 1140 ) ); }
  for ( let k = Math.floor( rnd( 0, 6 ) ); k > 0; k -- ) page.ink.push( line( rnd( 0, 810 ), rnd( 0, 1146 ), rnd( 0, 810 ), rnd( 0, 1146 ), rnd() < 0.2 ? 28 : 2.5 ) );
  const ar = rnd( 0.3, 2 ), w0 = Math.round( Math.min( 360, 1146 * 0.6 / ar ) ), h0 = w0 * ar;
  const w = { x: Math.round( rnd( 0, 810 - w0 ) ), y: Math.round( rnd( 0, 1146 - h0 ) * 4 ) / 4, w: w0, h: h0 };
  const t = performance.now(), q = place( page, w, { around: rnd() < 0.5 ? { t: 30, r: 30, b: 60, l: 0 } : null } );
  slowest = Math.max( slowest, performance.now() - t );
  if ( q ) {
    const r = rect( q, ar ), usual = q.x === w.x && q.y === w.y && q.w === w.w;
    if ( ! usual ) moved ++;
    if ( q.w < w0 ) small ++;
    ok( 'random page ' + i + ': on the page, whole numbers, clear by 12', r[ 0 ] >= ( usual ? 0 : 8 ) && r[ 1 ] >= ( usual ? 0 : 8 ) && r[ 2 ] <= ( usual ? 810 : 802 ) && r[ 3 ] <= ( usual ? 1146.01 : 1138.01 ) && Number.isInteger( q.x ) && Number.isInteger( q.w ) && Number.isInteger( q.y * 4 ) && q.w >= Math.floor( w0 / 2 ) && clear( r, page ) >= 12 - 1e-6, { q, w, d: clear( r, page ) } );
    if ( ! usual ) ok( 'random page ' + i + ': moved only because the usual place is taken (or nearly)', clear( [ w.x, w.y, w.x + w.w, w.y + w.h ], page ) < 12 + 2 * 6 * Math.SQRT2, { q, w } );
  } else {
    none ++;
    // no room: a finer look (squares of 2 px, half size, clear by 12 and by what the search's squares round up) finds none
    const ws = Math.round( w0 / 2 ), hs = ws * ar, found = finer( page, ws, hs, 12 * Math.SQRT2 + 12 );
    ok( 'random page ' + i + ': "no room" is true', ! found, { w, found } );
  }
}
console.log( done + ' checks; of 400 random pages ' + moved + ' moved the picture, ' + small + ' made it smaller, ' + none + ' had no room; the slowest search ' + Math.round( slowest ) + ' ms' );
console.log( 'PAGE ROOM: ' + ( bad.length ? 'FAIL (' + bad.length + ')' : 'PASS' ) );
process.exitCode = bad.length ? 1 : 0;
