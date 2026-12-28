// A ligament that brings its own shares (2026-12-22): for every point of its mesh, which bones it goes with when a joint
// moves, and by how much. They are worked out beforehand (tools/ligaments/refit/fit/follow.py): its ends stay on the bones they are
// attached to, the shares run evenly from one end to the other, and where a bone or a deeper ligament would come through it
// in one of the app's movements (content/joints.json) the place is held to that. js/muscle_motion.js asks for them first; a
// part that has none follows the bones nearest to each of its points, as before.
// In the model file: the attributes _FOLLOW_I (up to three bones, the heaviest first) and _FOLLOW_W (the shares of the first
// two; the third has the rest), and the list of the bones in the primitive's extras. js/viewer.js prepGeometry sets them
// aside, so they never go to the graphics card.
// The turns are blended as dual quaternions: a point half way round a joint stays as far from it as it was, where a plain mean
// of the turned places would draw it in (at a knee bent by 120 degrees to half of that).

import { Hose, takeTube, mirrorTube } from './follow_tube.js';

const EPS = 1e-9;

export const ownShares = ( part ) => part?.mesh?.geometry?.userData.follow || null;

// from the loaded attributes (g.userData.follow: the bones' ids, as GLTFLoader leaves the primitive's extras)
export function takeShares( g ) {
  const i = g.getAttribute( '_follow_i' ), w = g.getAttribute( '_follow_w' ), at = g.getAttribute( '_follow_at' ), bones = g.userData.follow;
  if ( i ) g.deleteAttribute( '_follow_i' );
  if ( w ) g.deleteAttribute( '_follow_w' );
  if ( at ) g.deleteAttribute( '_follow_at' );
  // (a nerve or a vessel brings its middle lines instead, with the shares on them: it moves as a hose, js/follow_tube.js)
  const tube = Array.isArray( bones ) ? takeTube( g.userData.tube, at?.array ) : null;
  delete g.userData.tube;
  if ( tube ) g.userData.follow = { bones, tube };
  else if ( i && w && Array.isArray( bones ) ) g.userData.follow = { bones, i: i.array, w: w.array };
  else delete g.userData.follow;
}

// the same for the mirror image of a part: its bones are those of the other side
export function mirrorShares( f ) {
  const twin = ( b ) => b.replace( /_([rl])$/, ( m, s ) => ( s === 'r' ? '_l' : '_r' ) );
  return { ...f, bones: f.bones.map( twin ), ...( f.tube ? { tube: mirrorTube( f.tube, twin ) } : null ) };
}

const alike = ( A, B ) => {
  if ( A === B ) return true;
  const a = A?.elements, b = B?.elements;
  for ( let k = 0; k < 16; k ++ ) if ( Math.abs( ( a ? a[ k ] : k % 5 ? 0 : 1 ) - ( b ? b[ k ] : k % 5 ? 0 : 1 ) ) > EPS ) return false;
  return true;
};

// a turn as a dual quaternion (w, x, y, z of the rotation, then of the way), into q from o on
function dual( M, q, o ) {
  if ( ! M ) { q.fill( 0, o, o + 8 ); q[ o ] = 1; return; }
  const m = M.elements, a = m[ 0 ], b = m[ 5 ], c = m[ 10 ];
  let w = Math.sqrt( Math.max( 0, 1 + a + b + c ) ) / 2, x, y, z;
  if ( w > 0.1 ) { const s = 0.25 / w; x = ( m[ 6 ] - m[ 9 ] ) * s; y = ( m[ 8 ] - m[ 2 ] ) * s; z = ( m[ 1 ] - m[ 4 ] ) * s; }
  else if ( a >= b && a >= c ) { x = Math.sqrt( Math.max( 0, 1 + a - b - c ) ) / 2; const s = 0.25 / x; y = ( m[ 1 ] + m[ 4 ] ) * s; z = ( m[ 8 ] + m[ 2 ] ) * s; w = ( m[ 6 ] - m[ 9 ] ) * s; }
  else if ( b >= c ) { y = Math.sqrt( Math.max( 0, 1 - a + b - c ) ) / 2; const s = 0.25 / y; x = ( m[ 1 ] + m[ 4 ] ) * s; z = ( m[ 6 ] + m[ 9 ] ) * s; w = ( m[ 8 ] - m[ 2 ] ) * s; }
  else { z = Math.sqrt( Math.max( 0, 1 - a - b + c ) ) / 2; const s = 0.25 / z; x = ( m[ 8 ] + m[ 2 ] ) * s; y = ( m[ 6 ] + m[ 9 ] ) * s; w = ( m[ 1 ] - m[ 4 ] ) * s; }
  const l = 1 / Math.hypot( w, x, y, z ), tx = m[ 12 ], ty = m[ 13 ], tz = m[ 14 ];
  w *= l; x *= l; y *= l; z *= l;
  q[ o ] = w; q[ o + 1 ] = x; q[ o + 2 ] = y; q[ o + 3 ] = z;
  q[ o + 4 ] = - 0.5 * ( tx * x + ty * y + tz * z );
  q[ o + 5 ] = 0.5 * ( tx * w + ty * z - tz * y );
  q[ o + 6 ] = 0.5 * ( - tx * z + ty * w + tz * x );
  q[ o + 7 ] = 0.5 * ( tx * y - ty * x + tz * w );
}

// What a part does with its bones' turns (turnOf( bone id ): a Matrix4, or null when it stands still or is not in the view):
// { M } its whole turn, when all of them go alike, or { own } the blend its points go by (hose: that in any case, with the
// whole turn, if it has one, as `whole`)
export function ownTurns( f, turnOf, hose = false ) {
  const turns = f.bones.map( ( b ) => turnOf( b ) || null );
  const whole = turns.every( ( M ) => alike( M, turns[ 0 ] ) ) ? alike( turns[ 0 ], null ) ? null : turns[ 0 ] : undefined;
  if ( ! hose && whole !== undefined ) return { M: whole, own: null };
  return { M: null, own: f.tube ? new Hose( f, turns, dual ) : new Blend( f, turns ), whole };
}

class Blend {
  constructor( f, turns ) {
    this.f = f;
    const n = turns.length, q = this.q = new Float64Array( n * 8 );
    turns.forEach( ( M, i ) => dual( M, q, i * 8 ) );
    // (a turn and its opposite are the same turn: each is taken the way round that lies nearer to the point's heaviest bone)
    this.sign = new Float64Array( n * n );
    for ( let a = 0; a < n; a ++ ) for ( let b = 0; b < n; b ++ ) this.sign[ a * n + b ] = q[ a * 8 ] * q[ b * 8 ] + q[ a * 8 + 1 ] * q[ b * 8 + 1 ] + q[ a * 8 + 2 ] * q[ b * 8 + 2 ] + q[ a * 8 + 3 ] * q[ b * 8 + 3 ] < 0 ? - 1 : 1;
  }

  // the resting points src (and normals) moved into dst from `to` on; at: the mesh point whose shares each of them takes (none: its own)
  move( src, srcN, dst, dstN, at = null, to = 0 ) {
    const { bones, i: I, w: W } = this.f, { q, sign } = this, nb = bones.length, n = src.length / 3;
    for ( let k = 0, o = 0; k < n; k ++, o += 3 ) {
      const v = at ? at[ k ] : k, a = I[ v * 4 ], wa = W[ v * 2 ] / 65535, A = a * 8;
      let w = q[ A ], x = q[ A + 1 ], y = q[ A + 2 ], z = q[ A + 3 ], dw = q[ A + 4 ], dx = q[ A + 5 ], dy = q[ A + 6 ], dz = q[ A + 7 ];
      if ( wa < 0.99999 ) {
        const b = I[ v * 4 + 1 ], c = I[ v * 4 + 2 ], wb = W[ v * 2 + 1 ] / 65535, B = b * 8, C = c * 8, sb = wb * sign[ a * nb + b ], sc = Math.max( 0, 1 - wa - wb ) * sign[ a * nb + c ];
        w = w * wa + q[ B ] * sb + q[ C ] * sc; x = x * wa + q[ B + 1 ] * sb + q[ C + 1 ] * sc; y = y * wa + q[ B + 2 ] * sb + q[ C + 2 ] * sc; z = z * wa + q[ B + 3 ] * sb + q[ C + 3 ] * sc;
        const l = 1 / Math.sqrt( w * w + x * x + y * y + z * z );
        dw = ( dw * wa + q[ B + 4 ] * sb + q[ C + 4 ] * sc ) * l; dx = ( dx * wa + q[ B + 5 ] * sb + q[ C + 5 ] * sc ) * l; dy = ( dy * wa + q[ B + 6 ] * sb + q[ C + 6 ] * sc ) * l; dz = ( dz * wa + q[ B + 7 ] * sb + q[ C + 7 ] * sc ) * l;
        w *= l; x *= l; y *= l; z *= l;
      }
      let px = src[ o ], py = src[ o + 1 ], pz = src[ o + 2 ];
      let ux = y * pz - z * py + w * px, uy = z * px - x * pz + w * py, uz = x * py - y * px + w * pz;
      dst[ to + o ] = px + 2 * ( y * uz - z * uy + w * dx - dw * x + y * dz - z * dy );
      dst[ to + o + 1 ] = py + 2 * ( z * ux - x * uz + w * dy - dw * y + z * dx - x * dz );
      dst[ to + o + 2 ] = pz + 2 * ( x * uy - y * ux + w * dz - dw * z + x * dy - y * dx );
      if ( ! dstN ) continue;
      px = srcN[ o ]; py = srcN[ o + 1 ]; pz = srcN[ o + 2 ];
      ux = y * pz - z * py + w * px; uy = z * px - x * pz + w * py; uz = x * py - y * px + w * pz;
      dstN[ o ] = px + 2 * ( y * uz - z * uy ); dstN[ o + 1 ] = py + 2 * ( z * ux - x * uz ); dstN[ o + 2 ] = pz + 2 * ( x * uy - y * ux );
    }
  }

  // the end points src of the lines drawn on the part (into dst from `to` on), each with the mesh point nearest to it at rest
  lines( rest, src, dst, to ) {
    let at = near.get( src );
    if ( ! at || at.rest !== rest ) {
      at = new Uint32Array( src.length / 3 ); at.rest = rest; near.set( src, at );
      for ( let k = 0; k < at.length; k ++ ) {
        const x = src[ k * 3 ], y = src[ k * 3 + 1 ], z = src[ k * 3 + 2 ];
        let best = Infinity;
        for ( let v = 0; v < rest.length && best > 0; v += 3 ) { const a = rest[ v ] - x, b = rest[ v + 1 ] - y, c = rest[ v + 2 ] - z, d = a * a + b * b + c * c; if ( d < best ) { best = d; at[ k ] = v / 3; } }
      }
    }
    this.move( src, null, dst, null, at, to );
  }
}
const near = new WeakMap();
