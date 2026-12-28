// A nerve or a vessel moves as a hose (2026-12-23). Its model brings its middle lines along: stations a few millimetres
// apart, each with the bones it goes with and their shares (tools/follow). When a joint moves, the stations move first.
// Where the line lies on a bone it goes round the joint with it (the bones' turns blended as dual quaternions, as
// js/follow_shares.js does for a ligament); among the muscles it goes as they go (the mean of the turned places, which is
// how js/muscle_motion.js carries a muscle's points: the short way round a joint). `mean` says how much of each, station
// by station. Then every cross-section is set square on its line again: a point keeps its place in the ring it belongs
// to, and the ring turns with the line. So a tube keeps its width however its line is pressed, drawn out or sheared, and
// it stays on the muscles it lies on. (Before, with shares for every point: a tube whose rings turn with their own bones
// goes flat where its line is sheared, and one that goes round a joint leaves muscles that take the short way.)
// In the model file: the attribute _FOLLOW_AT (for each point: the station before it on its line, plus how far on to the
// next) and, in the primitive's extras, `follow` (the bones) and `tube`: { n: stations, lines: how many each line has,
// x: their places (float32), i and w: their bones and shares as _FOLLOW_I and _FOLLOW_W hold a point's, mean (bytes) },
// the four as base64, and `afloat` for the stretches that run under the skin on a muscle (js/follow_afloat.js).

import { mirrorAfloat, WIDE } from './follow_afloat.js';

const bytes = ( s ) => { const b = atob( s ), u = new Uint8Array( b.length ); for ( let k = 0; k < b.length; k ++ ) u[ k ] = b.charCodeAt( k ); return u; };

// for every station: the one before and the one after it on its line (itself at an end), and the line's direction there
function lay( t ) {
  const { n, lines, x } = t, prev = t.prev = new Uint32Array( n ), next = t.next = new Uint32Array( n ), tan = t.tan = new Float32Array( n * 3 );
  let s = 0;
  for ( const c of lines ) for ( let k = 0; k < c; k ++, s ++ ) { prev[ s ] = k ? s - 1 : s; next[ s ] = k < c - 1 ? s + 1 : s; }
  for ( s = 0; s < n; s ++ ) {
    const a = prev[ s ] * 3, b = next[ s ] * 3, dx = x[ b ] - x[ a ], dy = x[ b + 1 ] - x[ a + 1 ], dz = x[ b + 2 ] - x[ a + 2 ], l = Math.hypot( dx, dy, dz ) || 1;
    tan[ s * 3 ] = dx / l; tan[ s * 3 + 1 ] = dy / l; tan[ s * 3 + 2 ] = dz / l;
  }
  return t;
}

// from the primitive's extras (d) and the points' places (at); null if the two do not fit one another
export function takeTube( d, at ) {
  if ( ! d || ! at || ! Number.isInteger( d.n ) || ! Array.isArray( d.lines ) ) return null;
  let x, i, w, mean;
  try { x = new Float32Array( bytes( d.x ).buffer ); i = bytes( d.i ); w = new Uint16Array( bytes( d.w ).buffer ); mean = bytes( d.mean ); } catch ( e ) { return null; }
  if ( x.length !== d.n * 3 || i.length !== d.n * 4 || w.length !== d.n * 2 || mean.length !== d.n || d.lines.reduce( ( a, c ) => a + c, 0 ) !== d.n ) return null;
  let afloat = null;
  try { if ( d.afloat ) { afloat = { ...d.afloat, at: bytes( d.afloat.at ) }; if ( ! Array.isArray( afloat.on ) || ! Array.isArray( afloat.ties ) || afloat.at.length !== d.n * WIDE ) afloat = null; } } catch ( e ) { afloat = null; }
  const t = lay( { n: d.n, lines: Uint32Array.from( d.lines ), x, i, w, mean, at, afloat } );
  // (every point stands between a station and the next one of the same line)
  for ( let k = 0; k < at.length; k ++ ) { const s = Math.floor( at[ k ] ); if ( ! ( s >= 0 && s < d.n && t.next[ s ] === s + 1 ) ) return null; }
  return t;
}

// the same for the mirror image of a part
export const mirrorTube = ( t, twin ) => { const x = t.x.slice(); for ( let k = 0; k < x.length; k += 3 ) x[ k ] = - x[ k ]; return lay( { ...t, x, afloat: t.afloat && mirrorAfloat( t.afloat, twin ) } ); };

const near = new WeakMap();

// What a hose does with its bones' turns (a Matrix4 each, or null: it stands still). dual( M, q, o ): M as a dual
// quaternion into q from o on (js/follow_shares.js).
export class Hose {
  constructor( f, turns, dual ) {
    const t = this.t = f.tube, n = t.n, { x, i: I, w: W, mean } = t;
    const q = new Float64Array( turns.length * 8 ), m = turns.map( ( M ) => ( M ? M.elements : null ) );
    turns.forEach( ( M, k ) => dual( M, q, k * 8 ) );
    const pos = this.pos = new Float64Array( n * 3 ), fr = this.fr = new Float64Array( n * 4 );
    const sign = ( A, B ) => ( q[ A ] * q[ B ] + q[ A + 1 ] * q[ B + 1 ] + q[ A + 2 ] * q[ B + 2 ] + q[ A + 3 ] * q[ B + 3 ] < 0 ? - 1 : 1 );
    for ( let s = 0; s < n; s ++ ) {
      const a = I[ s * 4 ], b = I[ s * 4 + 1 ], c = I[ s * 4 + 2 ], wa = W[ s * 2 ] / 65535, wb = W[ s * 2 + 1 ] / 65535, wc = Math.max( 0, 1 - wa - wb );
      const A = a * 8, B = b * 8, C = c * 8, sb = wb * sign( A, B ), sc = wc * sign( A, C );
      // the station's turn: its bones' turns, blended (a turn and its opposite are the same turn: each the way round that
      // lies nearer to the heaviest bone's)
      let w = q[ A ] * wa + q[ B ] * sb + q[ C ] * sc, qx = q[ A + 1 ] * wa + q[ B + 1 ] * sb + q[ C + 1 ] * sc, qy = q[ A + 2 ] * wa + q[ B + 2 ] * sb + q[ C + 2 ] * sc, qz = q[ A + 3 ] * wa + q[ B + 3 ] * sb + q[ C + 3 ] * sc;
      const l = 1 / Math.sqrt( w * w + qx * qx + qy * qy + qz * qz );
      const dw = ( q[ A + 4 ] * wa + q[ B + 4 ] * sb + q[ C + 4 ] * sc ) * l, dx = ( q[ A + 5 ] * wa + q[ B + 5 ] * sb + q[ C + 5 ] * sc ) * l, dy = ( q[ A + 6 ] * wa + q[ B + 6 ] * sb + q[ C + 6 ] * sc ) * l, dz = ( q[ A + 7 ] * wa + q[ B + 7 ] * sb + q[ C + 7 ] * sc ) * l;
      w *= l; qx *= l; qy *= l; qz *= l;
      const px = x[ s * 3 ], py = x[ s * 3 + 1 ], pz = x[ s * 3 + 2 ];
      // where that turn takes it (round the joint) ...
      const ux = qy * pz - qz * py + w * px, uy = qz * px - qx * pz + w * py, uz = qx * py - qy * px + w * pz;
      let X = px + 2 * ( qy * uz - qz * uy + w * dx - dw * qx + qy * dz - qz * dy ), Y = py + 2 * ( qz * ux - qx * uz + w * dy - dw * qy + qz * dx - qx * dz ), Z = pz + 2 * ( qx * uy - qy * ux + w * dz - dw * qz + qx * dy - qy * dx );
      // ... and the mean of where each bone alone takes it (the short way), by as much as `mean` says
      const k = mean[ s ] / 255;
      if ( k > 0 && wa < 0.99999 ) {
        let mx = 0, my = 0, mz = 0;
        for ( let j = 0; j < 3; j ++ ) {
          const e = m[ j ? ( j === 1 ? b : c ) : a ], share = j ? ( j === 1 ? wb : wc ) : wa;
          if ( ! share ) continue;
          if ( ! e ) { mx += share * px; my += share * py; mz += share * pz; continue; }
          mx += share * ( e[ 0 ] * px + e[ 4 ] * py + e[ 8 ] * pz + e[ 12 ] ); my += share * ( e[ 1 ] * px + e[ 5 ] * py + e[ 9 ] * pz + e[ 13 ] ); mz += share * ( e[ 2 ] * px + e[ 6 ] * py + e[ 10 ] * pz + e[ 14 ] );
        }
        X += k * ( mx - X ); Y += k * ( my - Y ); Z += k * ( mz - Z );
      }
      pos[ s * 3 ] = X; pos[ s * 3 + 1 ] = Y; pos[ s * 3 + 2 ] = Z;
      fr[ s * 4 ] = w; fr[ s * 4 + 1 ] = qx; fr[ s * 4 + 2 ] = qy; fr[ s * 4 + 3 ] = qz;
    }
  }

  // (its stations may be moved once more until the first point is asked for: js/follow_afloat.js)
  // each ring set square on the moved line: after its station's turn, the least turn that takes the line's direction
  // as that turn left it to the direction the line now has there
  _square() {
    this.square = true;
    const { t: { n, prev, next, tan }, pos, fr } = this;
    for ( let s = 0; s < n; s ++ ) {
      const a = prev[ s ] * 3, b = next[ s ] * 3;
      let tx = pos[ b ] - pos[ a ], ty = pos[ b + 1 ] - pos[ a + 1 ], tz = pos[ b + 2 ] - pos[ a + 2 ];
      const l = Math.hypot( tx, ty, tz );
      if ( l < 1e-12 ) continue;
      tx /= l; ty /= l; tz /= l;
      const F = s * 4, w = fr[ F ], qx = fr[ F + 1 ], qy = fr[ F + 2 ], qz = fr[ F + 3 ], px = tan[ s * 3 ], py = tan[ s * 3 + 1 ], pz = tan[ s * 3 + 2 ];
      const ux = qy * pz - qz * py + w * px, uy = qz * px - qx * pz + w * py, uz = qx * py - qy * px + w * pz;
      const rx = px + 2 * ( qy * uz - qz * uy ), ry = py + 2 * ( qz * ux - qx * uz ), rz = pz + 2 * ( qx * uy - qy * ux );
      let cw = 1 + rx * tx + ry * ty + rz * tz, cx = ry * tz - rz * ty, cy = rz * tx - rx * tz, cz = rx * ty - ry * tx;
      const cl = Math.hypot( cw, cx, cy, cz );
      if ( cl < 1e-6 ) continue;   // (turned right round: no telling which way)
      cw /= cl; cx /= cl; cy /= cl; cz /= cl;
      fr[ F ] = cw * w - cx * qx - cy * qy - cz * qz;
      fr[ F + 1 ] = cw * qx + cx * w + cy * qz - cz * qy;
      fr[ F + 2 ] = cw * qy + cy * w + cz * qx - cx * qz;
      fr[ F + 3 ] = cw * qz + cz * w + cx * qy - cy * qx;
    }
  }

  // the resting points src (and normals) moved into dst from `to` on; at: the mesh point whose place each of them takes (none: its own)
  move( src, srcN, dst, dstN, at = null, to = 0 ) {
    if ( ! this.square ) this._square();
    const { x, at: place } = this.t, { pos, fr } = this, n = src.length / 3;
    for ( let k = 0, o = 0; k < n; k ++, o += 3 ) {
      const p = place[ at ? at[ k ] : k ], s = Math.floor( p ), u = p - s, S = s * 3, F = s * 4;
      // the ring's turn there, between its two stations' (the same way round)
      let w = fr[ F ], qx = fr[ F + 1 ], qy = fr[ F + 2 ], qz = fr[ F + 3 ];
      const g = w * fr[ F + 4 ] + qx * fr[ F + 5 ] + qy * fr[ F + 6 ] + qz * fr[ F + 7 ] < 0 ? - u : u, v = 1 - u;
      w = v * w + g * fr[ F + 4 ]; qx = v * qx + g * fr[ F + 5 ]; qy = v * qy + g * fr[ F + 6 ]; qz = v * qz + g * fr[ F + 7 ];
      const l = 1 / Math.sqrt( w * w + qx * qx + qy * qy + qz * qz );
      w *= l; qx *= l; qy *= l; qz *= l;
      // the point's place in its ring, turned, from the ring's middle where the line now is
      let px = src[ o ] - x[ S ] - u * ( x[ S + 3 ] - x[ S ] ), py = src[ o + 1 ] - x[ S + 1 ] - u * ( x[ S + 4 ] - x[ S + 1 ] ), pz = src[ o + 2 ] - x[ S + 2 ] - u * ( x[ S + 5 ] - x[ S + 2 ] );
      let ux = qy * pz - qz * py + w * px, uy = qz * px - qx * pz + w * py, uz = qx * py - qy * px + w * pz;
      dst[ to + o ] = pos[ S ] + u * ( pos[ S + 3 ] - pos[ S ] ) + px + 2 * ( qy * uz - qz * uy );
      dst[ to + o + 1 ] = pos[ S + 1 ] + u * ( pos[ S + 4 ] - pos[ S + 1 ] ) + py + 2 * ( qz * ux - qx * uz );
      dst[ to + o + 2 ] = pos[ S + 2 ] + u * ( pos[ S + 5 ] - pos[ S + 2 ] ) + pz + 2 * ( qx * uy - qy * ux );
      if ( ! dstN ) continue;
      px = srcN[ o ]; py = srcN[ o + 1 ]; pz = srcN[ o + 2 ];
      ux = qy * pz - qz * py + w * px; uy = qz * px - qx * pz + w * py; uz = qx * py - qy * px + w * pz;
      dstN[ o ] = px + 2 * ( qy * uz - qz * uy ); dstN[ o + 1 ] = py + 2 * ( qz * ux - qx * uz ); dstN[ o + 2 ] = pz + 2 * ( qx * uy - qy * ux );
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
