// A vein or a nerve under the skin stays on top of the muscle it runs on (2026-12-23). Its line goes with the bones
// (js/follow_tube.js), and so do the muscles; but a muscle that acts also swells, and what ran on it lay buried: at the end
// of the calf's Play the small saphenous vein 8 mm deep, a skin nerve 12. So when the muscles have the shape of a pose, the
// line is looked at every few millimetres: how far would the tube have to go along its way out, away from the muscles, until
// it lies on their faces? Where that is further than at rest it is lifted by the difference. Along the line the lift runs
// out evenly; nothing is lifted where the line lies on a bone or runs beneath something, and a branch goes with its trunk.
// All of this grows and fades by degrees as the muscles move (2026-12-28): where something counted from one moment to the next
// the line twitched on the way (tests/motion_even.mjs).
// In the model file, beside the tube's stations (tools/follow/afloat.py): afloat: { on: the muscles, at: seven bytes a station
// as base64: the three muscles that may swell against it (1 for the first of `on`, 0 for none; HELD in the first place: it
// stays), the tube's radius there in UNITs, and the way out (x, y, z: signed bytes, 127 the whole of it), ties: for each end of
// a line that lies on another line [ its station, the other line's part ('': the same), the place there (as _FOLLOW_AT says
// one), its turn: a trunk before its branches ] }.

export const WIDE = 7;
const HELD = 255, UNIT = 0.00005;
const STEP = 0.005;     // the line is looked at every so much of its length
const WIDTH = 5;        // so many points of a muscle's face are taken beneath the line there, side by side: ...
const SIDE = 0.004;     // ... right under it, at its two sides, and so far beside these
const REACH = 0.018;    // no further off than this
const SLIDE = 6;        // a shortening muscle slides along the line by up to so many of the places that are looked at
const GAP = 0.0002;     // so far off the muscle a lifted tube lies
const MOST = 0.016;     // the furthest that a station is lifted
const HOLD = 0.45;      // so much of the way from a station that stays the next ones may be lifted by
const FALL = 0.25;      // so much of the way along the line the lift runs out by
const ROUND = 0.012;    // and it is rounded over so much of the line to either side
const STIFF = 0.012;    // a point of a muscle's face lifts the line there, and beside it the less the further: as if the line bent no tighter than in a circle of this radius
const EDGE = 0.003;     // what stands beside the tube lifts it as if the tube were as round as this ...
const STEEP = 2;        // ... and had sides no steeper than so
const LEAVES = 0.015;   // a part of the face that has slid to where the line does not run on this muscle counts the less the further it is from there: from here on not at all
const SLIPS = 0.016;    // and neither does one that has slipped so far to the side of the line
const ASIDE = 0.025;    // in the fold of a bent joint the other side is over a line up to so far to the side, ...
const WIDE_ON = 0.03;   // ... the less the further: it is round as a circle of this radius
const FACING = 0.7;     // ... and all of it once the line comes back by more than 45 degrees (its cosine), ...
const TILT = 0.12;      // ... before that the less by so much for each 1 of the cosine
const SOFT = 0.001;     // a fold holds back a line that is lifted by more than this

// the same for the mirror image of a part
export const mirrorAfloat = ( f, twin ) => { const at = f.at.slice(); for ( let k = 4; k < at.length; k += WIDE ) at[ k ] = - at[ k ]; return { on: f.on.map( twin ), at, ties: f.ties.map( ( [ s, part, ...rest ] ) => [ s, twin( part ), ...rest ] ) }; };

const kept = new WeakMap();   // for each tube: how its lines run, and the faces beneath them for each mesh of a muscle

// How the lines run. Of the stations: how far along its line each one is (arc), how far it may be lifted at most, less and
// less towards one that stays (most), its way out (out) and the nearest of the places that are looked at (by). Of these
// places: their stations (look), the first and the last one of their line (first, last), how thick the tube is there (R) and
// how they stand at rest (rest)
function ways( t ) {
  const { n, x, prev, next, afloat: { at } } = t, arc = new Float64Array( n ), most = new Float64Array( n ).fill( MOST ), out = new Float64Array( n * 3 ), by = new Uint32Array( n );
  const look = [], first = [], last = [];
  for ( let s = 0; s < n; s ++ ) {
    const o = s * WIDE + 4, a = at[ o ] << 24 >> 24, b = at[ o + 1 ] << 24 >> 24, c = at[ o + 2 ] << 24 >> 24, d = Math.hypot( a, b, c ) || 1;
    out[ s * 3 ] = a / d; out[ s * 3 + 1 ] = b / d; out[ s * 3 + 2 ] = c / d;
    if ( prev[ s ] !== s ) {
      arc[ s ] = arc[ s - 1 ] + Math.hypot( x[ s * 3 ] - x[ s * 3 - 3 ], x[ s * 3 + 1 ] - x[ s * 3 - 2 ], x[ s * 3 + 2 ] - x[ s * 3 - 1 ] );
      most[ s ] = Math.min( MOST, most[ s - 1 ] + HOLD * ( arc[ s ] - arc[ s - 1 ] ) );
    }
    if ( at[ s * WIDE ] === HELD ) most[ s ] = 0;
    if ( prev[ s ] === s || next[ s ] === s || arc[ s ] - arc[ look[ look.length - 1 ] ] >= STEP ) { first.push( prev[ s ] === s ? look.length : first[ look.length - 1 ] ); look.push( s ); }
  }
  for ( let s = n - 1; s >= 0; s -- ) if ( next[ s ] !== s ) most[ s ] = Math.min( most[ s ], most[ s + 1 ] + HOLD * ( arc[ s + 1 ] - arc[ s ] ) );
  for ( let q = look.length - 1; q >= 0; q -- ) last[ q ] = first[ q + 1 ] === first[ q ] ? last[ q + 1 ] : q;
  for ( let s = 0, q = 0; s < n; s ++ ) {
    while ( q + 1 < look.length && ( look[ q + 1 ] <= s || ( q < last[ q ] && look[ q ] <= s && arc[ look[ q + 1 ] ] - arc[ s ] < arc[ s ] - arc[ look[ q ] ] ) ) ) q ++;
    by[ s ] = q;
  }
  const w = { arc, most, out, by, look: Uint32Array.from( look ), first: Uint32Array.from( first ), last: Uint32Array.from( last ), R: Float64Array.from( look, ( s ) => at[ s * WIDE + 3 ] * UNIT ), faces: new WeakMap() };
  w.rest = rings( w, t, x, out );
  return w;
}

// The places as the lines (their stations pos, their ways out U) stand now: where they are (C), the way out there (V), the
// way across the tube (B) and the way along it (A), the three square to one another
function rings( { look }, { prev, next }, pos, U ) {
  const m = look.length, C = new Float64Array( m * 3 ), V = new Float64Array( m * 3 ), A = new Float64Array( m * 3 ), B = new Float64Array( m * 3 );
  for ( let q = 0, i = 0; q < m; q ++, i += 3 ) {
    const o = look[ q ] * 3, a = prev[ look[ q ] ] * 3, b = next[ look[ q ] ] * 3, x = pos[ b ] - pos[ a ], y = pos[ b + 1 ] - pos[ a + 1 ], z = pos[ b + 2 ] - pos[ a + 2 ];
    const u = V[ i ] = U[ o ], v = V[ i + 1 ] = U[ o + 1 ], w = V[ i + 2 ] = U[ o + 2 ];
    let c = y * w - z * v, d = z * u - x * w, e = x * v - y * u;
    const l = Math.sqrt( c * c + d * d + e * e ) || 1;
    B[ i ] = c /= l; B[ i + 1 ] = d /= l; B[ i + 2 ] = e /= l;
    A[ i ] = v * e - w * d; A[ i + 1 ] = w * c - u * e; A[ i + 2 ] = u * d - v * c;
    C[ i ] = pos[ o ]; C[ i + 1 ] = pos[ o + 1 ]; C[ i + 2 ] = pos[ o + 2 ];
  }
  return { C, V, A, B };
}

// how far to the side of a tube's middle (its radius r) the point number j of a muscle's face beneath it lies
const aside = ( j, r ) => ( j === 2 ? 0 : ( j < 2 ? - 1 : 1 ) * ( Math.max( r, 0.001 ) + ( j % 4 ? 0 : SIDE ) ) );

// The face of a muscle (its mesh g, its points P at rest) beneath the lines, a strip of its own points under each place where the
// tube runs on it and some way on to either side, WIDTH of them side by side: { on: 1 for a place where the tube runs on it,
// beside: how far each place is from the nearest of these, of: each point's number (- 1: no muscle there), rows: two numbers
// for each row of the strip that has a point: its place, and which of its points (the middle one, or else the next to it) says
// where the row is, tri: the three points of the mesh between which each point lies, w: their weights, Q: room for where the
// points are now, free: how deep the tube may lie in the face at each place before it is lifted: as deep as at rest }
function faceOf( t, k, g, P, w ) {
  const { n, afloat: { at } } = t, { first, last, by, R, rest: { C, V, A, B } } = w, m = first.length, on = new Uint8Array( m ), near = new Uint8Array( m ), cells = new Map();
  for ( let s = 0; s < n; s ++ ) { const o = s * WIDE; if ( at[ o ] !== HELD && ( at[ o ] === k || at[ o + 1 ] === k || at[ o + 2 ] === k ) ) on[ by[ s ] ] = 1; }
  for ( let q = 0; q < m; q ++ ) if ( on[ q ] ) near.fill( 1, Math.max( first[ q ], q - SLIDE ), Math.min( last[ q ], q + SLIDE ) + 1 );
  // (these places by the cells of a grid that they are near to)
  const key = ( x, y, z ) => ( Math.floor( x / REACH ) + 512 ) * 1048576 + ( Math.floor( y / REACH ) + 512 ) * 1024 + Math.floor( z / REACH ) + 512;
  for ( let q = 0; q < m; q ++ ) if ( near[ q ] ) for ( let i = 0; i < 27; i ++ ) {
    const c = key( C[ q * 3 ] + ( i % 3 - 1 ) * REACH, C[ q * 3 + 1 ] + ( Math.floor( i / 3 ) % 3 - 1 ) * REACH, C[ q * 3 + 2 ] + ( Math.floor( i / 9 ) - 1 ) * REACH ), l = cells.get( c );
    if ( l ) l.push( q ); else cells.set( c, [ q ] );
  }
  const top = new Float64Array( m * WIDTH ).fill( - REACH ), of = new Int32Array( m * WIDTH ).fill( - 1 ), tri = [], ws = [], I = g.index?.array, all = I ? I.length : P.length / 3;
  for ( let i = 0; i < all; i += 3 ) {
    let a = ( I ? I[ i ] : i ) * 3;
    const here = cells.get( key( P[ a ], P[ a + 1 ], P[ a + 2 ] ) );
    if ( ! here ) continue;
    const b = ( I ? I[ i + 1 ] : i + 1 ) * 3, c = ( I ? I[ i + 2 ] : i + 2 ) * 3;
    for ( const q of here ) {
      // (where the plane across the line cuts the triangle: g the corner on the one side of it, h and l the two on the other)
      const o = q * 3, along = ( v ) => ( P[ v ] - C[ o ] ) * A[ o ] + ( P[ v + 1 ] - C[ o + 1 ] ) * A[ o + 1 ] + ( P[ v + 2 ] - C[ o + 2 ] ) * A[ o + 2 ], d = along( a ), e = along( b ), f = along( c );
      let [ g, h, l, G, H, L ] = [ a, b, c, d, e, f ];
      if ( d >= 0 === e >= 0 ) { if ( e >= 0 === f >= 0 ) continue; [ g, l, G, L ] = [ c, a, f, d ]; } else if ( d >= 0 === f >= 0 ) [ g, h, G, H ] = [ b, a, e, d ];
      const u = G / ( G - H ), v = G / ( G - L ), at = ( X, to, r ) => { let x = 0; for ( let c = 0; c < 3; c ++ ) x += ( P[ g + c ] + r * ( P[ to + c ] - P[ g + c ] ) - C[ o + c ] ) * X[ o + c ]; return x; };
      const y1 = at( B, h, u ), h1 = at( V, h, u ), y2 = at( B, l, v ), h2 = at( V, l, v );
      for ( let j = 0; j < WIDTH; j ++ ) {
        const y = aside( j, R[ q ] ), r = ( y - y1 ) / ( y2 - y1 ), up = h1 + r * ( h2 - h1 ), p = q * WIDTH + j;
        if ( ! ( r >= 0 && r <= 1 && up > top[ p ] && up < SIDE + R[ q ] ) ) continue;
        top[ p ] = up;
        if ( of[ p ] < 0 ) of[ p ] = tri.length / 3;
        tri.splice( of[ p ] * 3, 3, g, h, l ); ws.splice( of[ p ] * 3, 3, ( 1 - r ) * ( 1 - u ) + r * ( 1 - v ), ( 1 - r ) * u, r * v );
      }
    }
  }
  const rows = [];
  for ( let q = 0; q < m; q ++ ) { const j = [ 2, 1, 3, 0, 4 ].find( ( j ) => of[ q * WIDTH + j ] >= 0 ); if ( j !== undefined ) rows.push( q, j ); }
  const f = { on, beside: beside( on, w ), rows: Uint32Array.from( rows ), of, tri: Uint32Array.from( tri ), w: Float64Array.from( ws ), Q: new Float64Array( tri.length ), free: new Float64Array( m ).fill( - GAP ) };
  stand( w, f, P, w.rest, null );
  return f;
}

// how far each place is, along its line, from the nearest one that is `on` (LEAVES: so far or further)
function beside( on, { arc, look, first, last } ) {
  const far = Float64Array.from( on, ( v ) => ( v ? 0 : LEAVES ) ), way = ( a, b ) => Math.abs( arc[ look[ a ] ] - arc[ look[ b ] ] );
  for ( let q = 1; q < far.length; q ++ ) if ( q > first[ q ] ) far[ q ] = Math.min( far[ q ], far[ q - 1 ] + way( q, q - 1 ) );
  for ( let q = far.length - 2; q >= 0; q -- ) if ( q < last[ q ] ) far[ q ] = Math.min( far[ q ], far[ q + 1 ] + way( q, q + 1 ) );
  return far;
}

// by how much less a point lifts what lies at the distance d from it: as over a circle of the radius r, and where that is as steep as `steep` straight on
const fall = ( d, r, steep ) => ( ( d = Math.abs( d ) ) < r * steep ? d * d / ( 2 * r ) : steep * ( d - r * steep / 2 ) );

// How far the tube has to go along its way out until it lies on a muscle's face (its points P now), further than at rest: into D
// goes the greatest for each place where it runs on this muscle. Each row of the strip is looked at from where it is along the
// line now, since a muscle that shortens slides along it. (D null: at rest, for f.free)
function stand( w, f, P, { C, V, A, B }, D ) {
  const { on, beside, rows, of, tri, w: W, Q, free } = f, { arc, look, first, last, R } = w;
  for ( let i = 0; i < Q.length; i += 3 ) {
    const a = tri[ i ], b = tri[ i + 1 ], c = tri[ i + 2 ], u = W[ i ], v = W[ i + 1 ], z = W[ i + 2 ];
    Q[ i ] = u * P[ a ] + v * P[ b ] + z * P[ c ]; Q[ i + 1 ] = u * P[ a + 1 ] + v * P[ b + 1 ] + z * P[ c + 1 ]; Q[ i + 2 ] = u * P[ a + 2 ] + v * P[ b + 2 ] + z * P[ c + 2 ];
  }
  const by = ( X, q, k ) => ( Q[ k ] - C[ q * 3 ] ) * X[ q * 3 ] + ( Q[ k + 1 ] - C[ q * 3 + 1 ] ) * X[ q * 3 + 1 ] + ( Q[ k + 2 ] - C[ q * 3 + 2 ] ) * X[ q * 3 + 2 ];
  for ( let i = 0; i < rows.length; i += 2 ) {
    const p = rows[ i ], k = of[ p * WIDTH + rows[ i + 1 ] ] * 3, a = first[ p ], b = last[ p ], from = Math.max( arc[ look[ a ] ], arc[ look[ p ] ] - SLIDE * STEP ), to = Math.min( arc[ look[ b ] ], arc[ look[ p ] ] + SLIDE * STEP );
    // (where the row is: s along the line, between the places q and n, r of the way; twice, as the line may bend; off: what is left)
    let s = arc[ look[ p ] ], q = p, n = p, r = 0, off = by( A, p, k );
    for ( let c = 0; c < 2 && off; c ++ ) {
      s = Math.min( to, Math.max( from, s + off ) );
      while ( q < b && arc[ look[ q + 1 ] ] <= s ) q ++;
      while ( q > a && arc[ look[ q ] ] > s ) q --;
      n = Math.min( q + 1, b ); r = n > q ? ( s - arc[ look[ q ] ] ) / ( arc[ look[ n ] ] - arc[ look[ q ] ] ) : 0;
      off = ( 1 - r ) * by( A, q, k ) + r * by( A, n, k );
    }
    let most = - Infinity;
    for ( let j = 0, was = false, y0 = 0, h0 = 0; j < WIDTH; j ++ ) {
      const k = of[ p * WIDTH + j ] * 3;
      if ( k < 0 ) { was = false; continue; }
      const y = ( 1 - r ) * by( B, q, k ) + r * by( B, n, k ), h = Math.min( MOST, ( 1 - r ) * by( V, q, k ) + r * by( V, n, k ) );
      most = Math.max( most, h - fall( y, EDGE, STEEP ) );
      // (or between this point of the row and the one before: where the tube's round side touches the slope from the one to the other)
      const m = ( h - h0 ) / ( y - y0 ), c = m * EDGE, v = ( c - y0 ) / ( y - y0 );
      if ( was && v > 0 && v < 1 && Math.abs( m ) < STEEP ) most = Math.max( most, h0 + v * ( h - h0 ) - fall( c, EDGE, STEEP ) );
      was = true; y0 = y; h0 = h;
    }
    most += ( 1 - r ) * R[ q ] + r * R[ n ];
    if ( ! D ) { free[ p ] = Math.max( - GAP, most ); continue; }
    most = ( most - ( 1 - r ) * free[ q ] - r * free[ n ] - fall( off, STIFF, 1 ) ) * ( 1 - ( ( 1 - r ) * beside[ q ] + r * beside[ n ] ) / LEAVES ) * Math.min( 1, Math.max( 0, 2 - 2 * Math.abs( by( B, p, k ) ) / SLIPS ) );
    for ( let c = q, d; c >= a && ( d = most - fall( s - arc[ look[ c ] ], STIFF, 1 ) ) > 0; c -- ) if ( on[ c ] && d > D[ c ] ) D[ c ] = d;
    for ( let c = q + 1, d; c <= b && ( d = most - fall( s - arc[ look[ c ] ], STIFF, 1 ) ) > 0; c ++ ) if ( on[ c ] && d > D[ c ] ) D[ c ] = d;
  }
}

// How far the tube at the place q can go along its way out in the fold of a bent joint: the line itself comes back over it there,
// on the flesh of the other side, and that flesh stands out from it as far as it lifts the line (D). Infinity: it does not.
// (beyond its ends the line is taken to go straight on for a bit, and to count the less there)
function room( { first, last, R }, { C, V, A, B }, D, q ) {
  const o = q * 3, a = first[ q ], b = last[ q ], from = ( i, X ) => ( C[ i ] - C[ o ] ) * X[ o ] + ( C[ i + 1 ] - C[ o + 1 ] ) * X[ o + 1 ] + ( C[ i + 2 ] - C[ o + 2 ] ) * X[ o + 2 ], along = ( i, X ) => A[ i ] * X[ o ] + A[ i + 1 ] * X[ o + 1 ] + A[ i + 2 ] * X[ o + 2 ];
  let low = Infinity;
  // (there: it comes back through the plane across the place so far up and so far to the side, turned by the cosine `turn`, lifted by d, at x beyond its end)
  const there = ( up, side, turn, d, x ) => { if ( side < ASIDE && side > - ASIDE ) low = Math.min( low, Math.abs( up ) - 2 * R[ q ] - d + side * side / ( 2 * WIDE_ON * ( 1 - side * side / ( ASIDE * ASIDE ) ) ) + Math.max( 0, TILT * ( FACING + turn ) ) + x ); };
  let was = from( a * 3, A );
  if ( was <= 0 ) { const i = a * 3, t = along( i, A ), x = t < 0 ? was / t : Infinity; if ( x < 2 * MOST ) there( from( i, V ) - x * along( i, V ), from( i, B ) - x * along( i, B ), t, D[ a ], x ); }
  for ( let p = a + 1; p <= b; p ++ ) {
    const e = from( p * 3, A );
    if ( was > 0 && e <= 0 ) { const i = p * 3, h = i - 3, r = was / ( was - e ), at = ( f, X ) => ( 1 - r ) * f( h, X ) + r * f( i, X ); there( at( from, V ), at( from, B ), at( along, A ), D[ p - 1 ] + r * ( D[ p ] - D[ p - 1 ] ), 0 ); }
    was = e;
  }
  if ( was > 0 ) { const i = b * 3, t = along( i, A ), x = t < 0 ? - was / t : Infinity; if ( x < 2 * MOST ) there( from( i, V ) + x * along( i, V ), from( i, B ) + x * along( i, B ), t, D[ b ], x ); }
  return low;
}

// d, but no more than m: it is not stopped there all at once
const upTo = ( d, m ) => { const b = Math.min( 0.003, m / 2 ), x = d - m + b; return x <= 0 ? d : x >= 2 * b ? m : d - x * x / ( 4 * b ); };

// How far each station of a hose (its stations pos, their turns fr) is lifted, three numbers a station, or null: nothing is.
// shape( id ): a muscle as it is now, { g: its mesh, rest: its points at rest, pos: now }, or null (not in the view, or it
// keeps its shape)
function * rise( { t, pos, fr }, shape ) {
  const { n, afloat: { on } } = t;
  let w = kept.get( t ), D = null, U = null, now = null;
  for ( let k = 0; k < on.length; k ++ ) {
    const m = shape( on[ k ] );
    if ( ! m ) continue;
    if ( ! w ) kept.set( t, w = ways( t ) );
    let faces = w.faces.get( m.g );
    if ( ! faces ) w.faces.set( m.g, faces = [] );
    if ( ! faces[ k ] ) { faces[ k ] = faceOf( t, k + 1, m.g, m.rest, w ); yield; }
    const f = faces[ k ];
    if ( ! f.tri.length ) continue;
    if ( ! D ) { D = new Float64Array( w.look.length ); U = turned( w.out, fr, n ); now = rings( w, t, pos, U ); }
    stand( w, f, m.pos, now, D );
  }
  if ( ! D || ! D.some( ( d ) => d > 0.0001 ) ) return null;
  const { arc, most, look, first, last, by } = w, m = look.length;
  // (in the fold of a bent joint the flesh of the one side comes to lie on that of the other: no further than to that, and
  // where the two press into one another to the middle between them)
  const held = D.slice();
  for ( let q = 0; q < m; q ++ ) {
    const d = D[ q ], l = d > SOFT / 2 ? room( w, now, D, q ) : Infinity;
    held[ q ] = upTo( l < d ? d - Math.min( 1, 2 * d / SOFT - 1 ) * Math.min( d, ( d - l ) / 2 ) : d, most[ look[ q ] ] );
  }
  D = held;
  // it runs out along the line to either side ...
  for ( let q = 1; q < m; q ++ ) if ( q > first[ q ] ) D[ q ] = Math.max( D[ q ], D[ q - 1 ] - FALL * ( arc[ look[ q ] ] - arc[ look[ q - 1 ] ] ) );
  for ( let q = m - 2; q >= 0; q -- ) if ( q < last[ q ] ) D[ q ] = Math.max( D[ q ], D[ q + 1 ] - FALL * ( arc[ look[ q + 1 ] ] - arc[ look[ q ] ] ) );
  // ... and is rounded; what that takes off the heights is laid on once more
  const even = ( L, s ) => {
    const p = by[ s ];
    let sum = 0, all = 0;
    for ( let q = p, v; q <= last[ p ] && ( ( v = 1 - Math.abs( arc[ look[ q ] ] - arc[ s ] ) / ROUND ) > 0 || q === p ); q ++ ) if ( v > 0 ) { sum += v; all += v * L[ q ]; }
    for ( let q = p - 1, v; q >= first[ p ] && ( v = 1 - ( arc[ s ] - arc[ look[ q ] ] ) / ROUND ) > 0; q -- ) { sum += v; all += v * L[ q ]; }
    return sum ? all / sum : L[ p ];
  };
  const L = D.map( ( d, q ) => d + Math.max( 0, d - even( D, look[ q ] ) ) );
  for ( let s = 0; s < n; s ++ ) { const l = Math.min( even( L, s ), most[ s ] ); U[ s * 3 ] *= l; U[ s * 3 + 1 ] *= l; U[ s * 3 + 2 ] *= l; }
  return U;
}

// All hoses of a picture that run under the skin (hoses: part id -> { t: its tube, pos: its stations as the bones have moved them,
// fr: their turns }; pos changes) lifted clear of the muscles they run on. Returned: how far, by the ids of those that are lifted
// (in steps: the faces beneath the lines take some 3 ms each when they are first looked for)
export function * float( hoses, shape ) {
  const off = new Map(), ties = [];
  for ( const [ id, h ] of hoses ) { const d = h.t.afloat.on.length && ( yield* rise( h, shape ) ); if ( d ) off.set( id, d ); }
  yield;
  if ( ! off.size ) return off;
  // the end of a line that lies on another line goes as that one does there, and what it goes more or less than it would by
  // itself runs out along it: before its other end, where that lies on a line too, and before the next place that stays
  for ( const [ id, { t } ] of hoses ) for ( const tie of t.afloat.ties ) ties.push( [ id, t, ...tie ] );
  for ( const [ id, t, s, to, at ] of ties.sort( ( a, b ) => a[ 5 ] - b[ 5 ] ) ) {
    const on = off.get( to || id ), p = Math.floor( at ), u = at - p, was = off.get( id ), d = [ 0, 1, 2 ].map( ( c ) => ( on ? on[ p * 3 + c ] * ( 1 - u ) + ( u && on[ p * 3 + 3 + c ] * u ) : 0 ) - ( was ? was[ s * 3 + c ] : 0 ) ), far = Math.hypot( ...d );
    if ( ! ( far > 0.00005 ) ) continue;
    const own = was || new Float64Array( t.n * 3 ), way = t.next[ s ] === s ? t.prev : t.next, held = t.afloat.at;
    if ( ! was ) off.set( id, own );
    let long = 0, end = s;
    for ( let a = s, q = way[ s ]; q !== a && long < 1.5 * far / FALL; a = q, q = way[ q ] ) { long += Math.hypot( t.x[ q * 3 ] - t.x[ a * 3 ], t.x[ q * 3 + 1 ] - t.x[ a * 3 + 1 ], t.x[ q * 3 + 2 ] - t.x[ a * 3 + 2 ] ); end = q; if ( held[ q * WIDE ] === HELD && long > STEP ) break; }
    if ( long > 1.5 * far / FALL || ( way[ end ] === end && held[ end * WIDE ] !== HELD && ! t.afloat.ties.some( ( [ e ] ) => e === end ) ) ) long = 1.5 * far / FALL;
    for ( let a = - 1, q = s, l = 0; q !== a && l < long; ) {
      const v = l / long, w = 1 - v * v * ( 3 - 2 * v );
      own[ q * 3 ] += w * d[ 0 ]; own[ q * 3 + 1 ] += w * d[ 1 ]; own[ q * 3 + 2 ] += w * d[ 2 ];
      a = q; q = way[ q ]; l += Math.hypot( t.x[ q * 3 ] - t.x[ a * 3 ], t.x[ q * 3 + 1 ] - t.x[ a * 3 + 1 ], t.x[ q * 3 + 2 ] - t.x[ a * 3 + 2 ] );
    }
  }
  for ( const [ id, d ] of off ) { const { pos } = hoses.get( id ); for ( let k = 0; k < pos.length; k ++ ) pos[ k ] += d[ k ]; }
  return off;
}

// each station's way out, turned as the station is
function turned( out, fr, n ) {
  const U = new Float64Array( n * 3 );
  for ( let s = 0; s < n; s ++ ) {
    const w = fr[ s * 4 ], x = fr[ s * 4 + 1 ], y = fr[ s * 4 + 2 ], z = fr[ s * 4 + 3 ], a = out[ s * 3 ], b = out[ s * 3 + 1 ], c = out[ s * 3 + 2 ];
    const p = y * c - z * b + w * a, q = z * a - x * c + w * b, r = x * b - y * a + w * c;
    U[ s * 3 ] = a + 2 * ( y * r - z * q ); U[ s * 3 + 1 ] = b + 2 * ( z * p - x * r ); U[ s * 3 + 2 ] = c + 2 * ( x * q - y * p );
  }
  return U;
}
