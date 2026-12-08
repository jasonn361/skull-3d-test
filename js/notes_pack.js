// The binary forms of stage 3a's ink (STAGE3A-SPEC 4.4): the points of one stroke (`pts`) and
// the ink of one page in the save file (a "pack"). Pure functions, no state, no network.
//
// Varint: an unsigned whole number in 7-bit groups, lowest first, the top bit set on every byte
// but the last (LEB128); at most 7 bytes (values below 2^49). Zigzag: n >= 0 -> 2n, else -2n - 1.
// Arithmetic only (no 32-bit bit operations): a stamp's wall needs 42 bits.
//
// The readers never throw: they return null for bytes they refuse.

export const PTS_V = 1;
export const PACK_V = 1;
export const VARINT_MAX = 7;
const LIMIT = 562949953421312; // 2^49
const STAMP = /^(\d{1,15}):(\d{1,9}):(.+)$/;
const T_MAX = 2.5e14; // store.js's bound for a stamp's wall
const WRITER = /^[0-9a-z.]{1,40}$/;

// Math.round as JavaScript has it (halves go up), named so a reader sees it is meant
const jsRound = ( v ) => Math.round( v );

export function zigzag( n ) { return n >= 0 ? 2 * n : - 2 * n - 1; }
export function unzigzag( z ) { return z % 2 === 0 ? z / 2 : - ( z + 1 ) / 2; }

// pushes the varint of v (a whole number 0 <= v < 2^49) onto out (an array of bytes)
export function putVarint( out, v ) {
  if ( ! Number.isInteger( v ) || v < 0 || v >= LIMIT ) throw new RangeError( 'varint out of range: ' + v );
  let x = v;
  while ( x >= 128 ) { out.push( ( x % 128 ) + 128 ); x = Math.floor( x / 128 ); }
  out.push( x );
  return out;
}
// reads a varint at r.i of bytes; null when the bytes end inside it or it is longer than 7 bytes
export function getVarint( bytes, r ) {
  let v = 0, mul = 1;
  for ( let k = 0; k < VARINT_MAX; k ++ ) {
    if ( r.i >= bytes.length ) return null;
    const b = bytes[ r.i ++ ];
    v += ( b % 128 ) * mul;
    if ( b < 128 ) return v;
    mul *= 128;
  }
  return null;
}

// points: [ { x, y, p, t } ] in sheet units, p 0..1, t ms from the first sample -> Uint8Array
export function packPoints( points ) {
  const out = [ PTS_V ];
  let X0 = 0, Y0 = 0, T0 = 0;
  points.forEach( ( q, i ) => {
    const X = jsRound( q.x * 4 ), Y = jsRound( q.y * 4 );
    const T = jsRound( q.t );
    let p = jsRound( q.p * 255 );
    if ( ! ( p >= 0 ) ) p = 0;
    if ( p > 255 ) p = 255;
    const dx = i === 0 ? X : X - X0, dy = i === 0 ? Y : Y - Y0;
    const dt = i === 0 ? 0 : Math.max( 0, T - T0 );
    putVarint( out, zigzag( dx ) );
    putVarint( out, zigzag( dy ) );
    out.push( p );
    putVarint( out, dt );
    X0 = X; Y0 = Y;
    // the time base is the rounded time of this point, also when its difference was stored as 0
    T0 = i === 0 ? T : Math.max( T, T0 );
  } );
  return Uint8Array.from( out );
}

// pts (Uint8Array) and the record's n -> [ { x, y, p, t } ], or null when refused (version not 1,
// ends inside a point, bytes left over, point count not n)
export function unpackPoints( pts, n ) {
  if ( ! ( pts instanceof Uint8Array ) || pts.length < 1 || pts[ 0 ] !== PTS_V ) return null;
  if ( ! Number.isInteger( n ) || n < 1 ) return null;
  const r = { i: 1 };
  const out = [];
  let X = 0, Y = 0, T = 0;
  while ( r.i < pts.length ) {
    const zx = getVarint( pts, r ); if ( zx === null ) return null;
    const zy = getVarint( pts, r ); if ( zy === null ) return null;
    if ( r.i >= pts.length ) return null;
    const p = pts[ r.i ++ ];
    const dt = getVarint( pts, r ); if ( dt === null ) return null;
    if ( out.length === 0 ) { X = unzigzag( zx ); Y = unzigzag( zy ); T = dt; } else { X += unzigzag( zx ); Y += unzigzag( zy ); T += dt; }
    out.push( { x: X / 4, y: Y / 4, p: p / 255, t: T } );
    if ( out.length > n ) return null;
  }
  return out.length === n ? out : null;
}

function stampOk( h ) {
  const m = typeof h === 'string' ? STAMP.exec( h ) : null;
  return !! m && Number( m[ 1 ] ) < T_MAX;
}
function splitStamp( h ) {
  const m = STAMP.exec( h );
  return { wall: Number( m[ 1 ] ), n: Number( m[ 2 ] ), w: m[ 3 ] };
}

// strokes: stroke records of one page (4.3), any order -> Uint8Array (strokes in stamp order).
// cmp: review.js's compareHlc. Throws on a stroke it cannot pack (the caller's self-check).
export function packPage( strokes, cmp ) {
  const list = [ ...strokes ].sort( ( a, b ) => cmp( a.hlc, b.hlc ) );
  const writers = [], index = new Map();
  for ( const s of list ) {
    if ( ! stampOk( s.hlc ) ) throw new Error( 'stamp' );
    const w = splitStamp( s.hlc ).w;
    if ( ! WRITER.test( w ) ) throw new Error( 'writer' );
    if ( ! index.has( w ) ) { index.set( w, writers.length ); writers.push( w ); }
  }
  const out = [ PACK_V ];
  putVarint( out, writers.length );
  for ( const w of writers ) { putVarint( out, w.length ); for ( let i = 0; i < w.length; i ++ ) out.push( w.charCodeAt( i ) ); }
  putVarint( out, list.length );
  let wall0 = 0;
  for ( const s of list ) {
    const st = splitStamp( s.hlc );
    putVarint( out, zigzag( st.wall - wall0 ) );
    wall0 = st.wall;
    putVarint( out, st.n );
    putVarint( out, index.get( st.w ) );
    out.push( ( s.tool === 1 ? 1 : 0 ) + ( s.press ? 2 : 0 ) );
    for ( const k of [ 'colour', 'width', 'smooth' ] ) { const v = s[ k ]; if ( ! Number.isInteger( v ) || v < 0 || v > 255 ) throw new Error( k ); out.push( v ); }
    if ( s.smooth < 1 ) throw new Error( 'smooth' );
    putVarint( out, s.n );
    if ( ! ( s.pts instanceof Uint8Array ) ) throw new Error( 'pts' );
    putVarint( out, s.pts.length );
    for ( let i = 0; i < s.pts.length; i ++ ) out.push( s.pts[ i ] );
  }
  return Uint8Array.from( out );
}

// a pack and the page's id ('page:<pageId>') -> stroke records, or null when the pack is refused
// whole (4.4's list)
export function unpackPage( bytes, pageId ) {
  if ( ! ( bytes instanceof Uint8Array ) || bytes.length < 1 || bytes[ 0 ] !== PACK_V ) return null;
  if ( typeof pageId !== 'string' || pageId.indexOf( 'page:' ) !== 0 ) return null;
  const pid = pageId.slice( 5 );
  const r = { i: 1 };
  const W = getVarint( bytes, r ); if ( W === null ) return null;
  const writers = [];
  for ( let k = 0; k < W; k ++ ) {
    const L = getVarint( bytes, r ); if ( L === null || L < 1 || L > 40 ) return null;
    if ( r.i + L > bytes.length ) return null;
    let w = '';
    for ( let i = 0; i < L; i ++ ) w += String.fromCharCode( bytes[ r.i + i ] );
    r.i += L;
    if ( ! WRITER.test( w ) ) return null;
    writers.push( w );
  }
  const S = getVarint( bytes, r ); if ( S === null ) return null;
  const out = [];
  let wall = 0;
  for ( let k = 0; k < S; k ++ ) {
    const zw = getVarint( bytes, r ); if ( zw === null ) return null;
    wall += unzigzag( zw );
    const cnt = getVarint( bytes, r ); if ( cnt === null ) return null;
    const wi = getVarint( bytes, r ); if ( wi === null || wi >= writers.length ) return null;
    if ( wall < 0 || ! Number.isInteger( wall ) ) return null;
    const hlc = wall + ':' + cnt + ':' + writers[ wi ];
    if ( ! stampOk( hlc ) || String( wall ).length > 15 || String( cnt ).length > 9 ) return null;
    if ( r.i + 4 > bytes.length ) return null;
    const flags = bytes[ r.i ++ ];
    if ( flags > 3 ) return null;
    const colour = bytes[ r.i ++ ], width = bytes[ r.i ++ ], smooth = bytes[ r.i ++ ];
    if ( smooth === 0 ) return null;
    const n = getVarint( bytes, r ); if ( n === null || n < 1 ) return null;
    const L = getVarint( bytes, r ); if ( L === null ) return null;
    if ( r.i + L > bytes.length ) return null;
    const pts = bytes.slice( r.i, r.i + L );
    r.i += L;
    if ( unpackPoints( pts, n ) === null ) return null;
    out.push( { id: 'stroke:' + pid + ':' + hlc, type: 'stroke', v: 1, page: pageId, hlc, tool: flags % 2, colour, width, smooth, press: flags >= 2, n, pts } );
  }
  if ( r.i !== bytes.length ) return null;
  return out;
}

// base64 of bytes, and back (null for text that is not base64). Built in chunks: a heavy page's
// pack is several MB and String.fromCharCode cannot take that many arguments at once.
export function toB64( bytes ) {
  let s = '';
  for ( let i = 0; i < bytes.length; i += 32768 ) s += String.fromCharCode.apply( null, bytes.subarray( i, i + 32768 ) );
  return btoa( s );
}
export function fromB64( text ) {
  if ( typeof text !== 'string' || ! /^[A-Za-z0-9+/]*={0,2}$/.test( text ) || text.length % 4 !== 0 ) return null;
  let s;
  try { s = atob( text ); } catch ( e ) { return null; }
  const out = new Uint8Array( s.length );
  for ( let i = 0; i < s.length; i ++ ) out[ i ] = s.charCodeAt( i );
  return out;
}
