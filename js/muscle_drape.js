// The muscles' own shapes while a Play runs (2026-12-22). js/muscle_motion.js carries a muscle's points along with the
// bones nearest to them; over a large movement (the arm from overhead to the side) a broad muscle crumpled that way,
// or let a bone through. For such a Play the shapes are worked out beforehand (tools/motions/drape.py: every muscle
// held at its attachments, stretching along its fibres, sliding over the bones and the muscles under it) and played
// back here: each muscle has a few dozen small frames (a point and a 3x3 matrix) per step of the Play, and each of
// its points goes with a blend of the four nearest ones. That works for every level of detail, the drawn lines and
// the painted landmarks alike.
// File (content/drape/<muscle>.json): { steps: [from rest to the start, from the start to the end], back: true when the
// Play ends at rest (it goes back the same way), parts: { part id: { n: frames, p: their resting points, f: every
// step's matrices and points } } }, p and f as base64 of 16-bit whole numbers (POS and MAT to the unit). (2026-12-28) For what is
// only millimetres long (the muscles of the ear bones) the file names a finer unit of its own (`unit` to the metre) and the
// point its places are counted from (`at`).
const POS = 10000, MAT = 8192, NEAR = 4;

const ints = ( b64 ) => {
  const s = atob( b64 ), u = new Uint8Array( s.length );
  for ( let i = 0; i < s.length; i ++ ) u[ i ] = s.charCodeAt( i );
  return new Int16Array( u.buffer );
};

export class MuscleDrape {
  // left: the right side's shapes, mirrored
  constructor( data, left = false ) {
    this.toStart = data.steps[ 0 ]; this.toEnd = data.steps[ 1 ]; this.back = !! data.back;
    this.parts = new Map();
    this.u = null;
    const POS_ = data.unit || POS, at = data.at || [ 0, 0, 0 ];
    for ( const [ id, d ] of Object.entries( data.parts ) ) {
      const n = d.n, p0 = ints( d.p ), f0 = ints( d.f ), steps = f0.length / ( n * 12 ), s = left ? - 1 : 1;
      const p = new Float32Array( n * 3 );
      for ( let i = 0; i < n * 3; i ++ ) p[ i ] = ( p0[ i ] / POS_ + at[ i % 3 ] ) * ( i % 3 ? 1 : s );
      // frames as [matrix | shift] so that a point goes to M x + t; step 0 is rest
      const f = new Float32Array( ( steps + 1 ) * n * 12 );
      for ( let i = 0; i < n; i ++ ) f[ i * 12 ] = f[ i * 12 + 4 ] = f[ i * 12 + 8 ] = 1;
      for ( let k = 0; k < steps; k ++ ) for ( let i = 0; i < n; i ++ ) {
        const a = ( k * n + i ) * 12, o = ( ( k + 1 ) * n + i ) * 12;
        for ( let r = 0; r < 3; r ++ ) {
          let t = ( f0[ a + 9 + r ] / POS_ + at[ r ] ) * ( r ? 1 : s );
          for ( let c = 0; c < 3; c ++ ) {
            const m = f0[ a + r * 3 + c ] / MAT * ( ( r === 0 ) !== ( c === 0 ) ? s : 1 );
            f[ o + r * 3 + c ] = m; t -= m * p[ i * 3 + c ];
          }
          f[ o + 9 + r ] = t;
        }
      }
      this.parts.set( left ? id.replace( /_r$/, '_l' ) : id, { n, p, f, now: new Float32Array( n * 12 ), near: new WeakMap() } );
    }
  }

  has( id ) { return this.parts.has( id ); }

  // u: -1 at rest .. 0 the Play's start .. 1 its end
  pose( u ) {
    if ( u === this.u ) return this;
    this.u = u;
    const A = this.toStart, B = this.toEnd;
    let x, lo = 0, hi = A;
    if ( u <= 0 ) x = ( u + 1 ) * A;
    else if ( this.back ) x = ( 1 - u ) * A;
    else { lo = A; hi = A + B; x = A + u * B; }
    // (a Play that begins at rest has no step before its start: lo and hi are the same there)
    const i = Math.max( lo, Math.min( hi - 1, Math.floor( x ) ) ), t = x - i;
    // a smooth curve through the steps (Catmull-Rom)
    const k = [ Math.max( lo, i - 1 ), i, i + 1, Math.min( hi, i + 2 ) ], t2 = t * t, t3 = t2 * t;
    const w = [ - 0.5 * t3 + t2 - 0.5 * t, 1.5 * t3 - 2.5 * t2 + 1, - 1.5 * t3 + 2 * t2 + 0.5 * t, 0.5 * t3 - 0.5 * t2 ];
    // (there is no step before the first and none after the last: the curve goes on there as it comes. With the end step taken twice
    // instead, the shapes left it and came to it at half their speed and trailed up to 9 mm behind the bones, seen at the elbow)
    const on = ( out, a, b, c ) => {
      const x = w[ out ]; w[ out ] = 0;
      if ( hi - lo > 1 ) { w[ a ] += 3 * x; w[ b ] -= 3 * x; w[ c ] += x; } else { w[ a ] += 2 * x; w[ b ] -= x; }
    };
    if ( i - 1 < lo ) on( 0, 1, 2, 3 );
    if ( i + 2 > hi ) on( 3, 2, 1, 0 );
    for ( const d of this.parts.values() ) {
      const m = d.n * 12, now = d.now, f = d.f, [ a, b, c, e ] = k.map( ( q ) => q * m );
      for ( let j = 0; j < m; j ++ ) now[ j ] = w[ 0 ] * f[ a + j ] + w[ 1 ] * f[ b + j ] + w[ 2 ] * f[ c + j ] + w[ 3 ] * f[ e + j ];
    }
    return this;
  }

  // a resting point's nearest frames and their shares, written at i of ix and sh
  _near( d, x, y, z, i, ix, sh ) {
    const p = d.p, best = [ - 1, - 1, - 1, - 1, - 1 ], bd = [ Infinity, Infinity, Infinity, Infinity, Infinity ];
    for ( let k = 0, o = 0; k < d.n; k ++, o += 3 ) {
      const a = p[ o ] - x, b = p[ o + 1 ] - y, c = p[ o + 2 ] - z, dd = a * a + b * b + c * c;
      if ( dd >= bd[ NEAR ] ) continue;
      let j = NEAR;
      while ( j > 0 && bd[ j - 1 ] > dd ) { bd[ j ] = bd[ j - 1 ]; best[ j ] = best[ j - 1 ]; j --; }
      bd[ j ] = dd; best[ j ] = k;
    }
    const far = Math.sqrt( bd[ NEAR ] );
    let sum = 0;
    for ( let j = 0; j < NEAR; j ++ ) { const w = Math.max( 0, 1 - Math.sqrt( bd[ j ] ) / far ) ** 2 + 1e-9; ix[ i * NEAR + j ] = best[ j ] * 12; sh[ i * NEAR + j ] = w; sum += w; }
    for ( let j = 0; j < NEAR; j ++ ) sh[ i * NEAR + j ] /= sum;
  }

  // the same for a whole array of resting points (kept by the array: a mesh's points, a run of drawn lines)
  _all( d, rest ) {
    let c = d.near.get( rest );
    if ( ! c ) {
      const n = rest.length / 3;
      c = { ix: new Uint16Array( n * NEAR ), sh: new Float32Array( n * NEAR ) };
      for ( let i = 0; i < n; i ++ ) this._near( d, rest[ i * 3 ], rest[ i * 3 + 1 ], rest[ i * 3 + 2 ], i, c.ix, c.sh );
      d.near.set( rest, c );
    }
    return c;
  }

  // every point (and normal) of a muscle's mesh, from its resting ones
  mesh( id, rest, restN, out, outN ) {
    const d = this.parts.get( id ), now = d.now, { ix, sh } = this._all( d, rest );
    for ( let i = 0, o = 0, q = 0; o < rest.length; i ++, o += 3 ) {
      let a = 0, b = 0, c = 0, e = 0, f = 0, g = 0, h = 0, k = 0, l = 0, r = 0, s = 0, t = 0;
      for ( let j = 0; j < NEAR; j ++, q ++ ) {
        const w = sh[ q ], m = ix[ q ];
        a += w * now[ m ]; b += w * now[ m + 1 ]; c += w * now[ m + 2 ]; e += w * now[ m + 3 ]; f += w * now[ m + 4 ]; g += w * now[ m + 5 ];
        h += w * now[ m + 6 ]; k += w * now[ m + 7 ]; l += w * now[ m + 8 ]; r += w * now[ m + 9 ]; s += w * now[ m + 10 ]; t += w * now[ m + 11 ];
      }
      const x = rest[ o ], y = rest[ o + 1 ], z = rest[ o + 2 ];
      out[ o ] = a * x + b * y + c * z + r; out[ o + 1 ] = e * x + f * y + g * z + s; out[ o + 2 ] = h * x + k * y + l * z + t;
      if ( ! outN || ! restN ) continue;
      const u = restN[ o ], v = restN[ o + 1 ], n = restN[ o + 2 ];   // (a normal turns with the matrix's cofactors)
      const X = ( f * l - g * k ) * u + ( g * h - e * l ) * v + ( e * k - f * h ) * n;
      const Y = ( c * k - b * l ) * u + ( a * l - c * h ) * v + ( b * h - a * k ) * n;
      const Z = ( b * g - c * f ) * u + ( c * e - a * g ) * v + ( a * f - b * e ) * n;
      const len = Math.hypot( X, Y, Z ) || 1;
      outN[ o ] = X / len; outN[ o + 1 ] = Y / len; outN[ o + 2 ] = Z / len;
    }
  }

  // one resting point R0 to P; vx: { g: the array it stands in, i: its place there } when it is one of many
  point( id, vx, R0, P ) {
    const d = this.parts.get( id ), now = d.now;
    let c, i = 0;
    if ( vx?.g instanceof Float32Array ) { c = this._all( d, vx.g ); i = vx.i * NEAR; }
    else { c = { ix: new Uint16Array( NEAR ), sh: new Float32Array( NEAR ) }; this._near( d, R0.x, R0.y, R0.z, 0, c.ix, c.sh ); }
    let x = 0, y = 0, z = 0;
    for ( let j = 0; j < NEAR; j ++ ) {
      const w = c.sh[ i + j ], m = c.ix[ i + j ];
      x += w * ( now[ m ] * R0.x + now[ m + 1 ] * R0.y + now[ m + 2 ] * R0.z + now[ m + 9 ] );
      y += w * ( now[ m + 3 ] * R0.x + now[ m + 4 ] * R0.y + now[ m + 5 ] * R0.z + now[ m + 10 ] );
      z += w * ( now[ m + 6 ] * R0.x + now[ m + 7 ] * R0.y + now[ m + 8 ] * R0.z + now[ m + 11 ] );
    }
    return P.set( x, y, z );
  }
}
