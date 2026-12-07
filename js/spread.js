// "Spread apart", the solid model behind it: each part as a block of small cubes (a voxel
// solid), a count of how far two parts lie inside each other, and the search for the places the
// parts take around a selected part. No drawing here, and nothing of the page: the viewer hands
// in points and gets offsets back, and the self-test's cases call the same functions with
// made-up shapes.
//
// All lengths are metres, in the model's own space. Every solid lies on one shared lattice of
// cubes with side VOX, so the cube ( i, j, k ) covers [ i VOX, ( i + 1 ) VOX ) along x, and so on.

export const VOX = 0.002;
// a part with more surface cubes than this is asked through every second, third, ... of them
const THIN = 1000;

// A part as a solid. pos: its points (x, y, z after each other; any array), index: three point
// numbers per triangle, or null when every three points are one triangle; h: the cube's side.
// Returns { h, lo: [ i, j, k ] of the first cube of its grid, n: the grid's size in cubes,
// solid: one byte per cube (0: outside, 1: the surface passes through it, 2: inside), cells: the numbers of those cubes, pts: the centres
// of the cubes its surface passes through (x, y, z after each other), m: how many, min, max: its
// box (metres), c: the mean of pts, stride: see THIN }.
// The surface cubes are marked from points spread over every triangle less than half a cube
// apart; what the outside cannot reach from the grid's corner without crossing them is solid too
// (a part whose surface has holes larger than a cube stays a shell: still good for touching).
export function buildSolid( pos, index, h = VOX ) {
  const nv = Math.floor( pos.length / 3 );
  let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = - Infinity, y1 = - Infinity, z1 = - Infinity;
  for ( let i = 0; i < nv * 3; i += 3 ) {
    const x = pos[ i ], y = pos[ i + 1 ], z = pos[ i + 2 ];
    if ( x < x0 ) x0 = x; if ( x > x1 ) x1 = x;
    if ( y < y0 ) y0 = y; if ( y > y1 ) y1 = y;
    if ( z < z0 ) z0 = z; if ( z > z1 ) z1 = z;
  }
  if ( ! nv ) x0 = y0 = z0 = x1 = y1 = z1 = 0;
  // one empty cube all round, for the flood from the corner
  const lo = [ Math.floor( x0 / h ) - 1, Math.floor( y0 / h ) - 1, Math.floor( z0 / h ) - 1 ];
  const n = [ Math.floor( x1 / h ) - lo[ 0 ] + 2, Math.floor( y1 / h ) - lo[ 1 ] + 2, Math.floor( z1 / h ) - lo[ 2 ] + 2 ];
  const nx = n[ 0 ], ny = n[ 1 ], nxy = nx * ny, size = nxy * n[ 2 ];
  const g = new Uint8Array( size ); // 0 unknown, 1 surface, 2 outside
  const ox = lo[ 0 ] * h, oy = lo[ 1 ] * h, oz = lo[ 2 ] * h, inv = 1 / h;
  const nt = index ? Math.floor( index.length / 3 ) : Math.floor( nv / 3 );
  const step = 0.45 * h;
  let m = 0;
  for ( let t = 0; t < nt; t ++ ) {
    const a = ( index ? index[ 3 * t ] : 3 * t ) * 3, b = ( index ? index[ 3 * t + 1 ] : 3 * t + 1 ) * 3, c = ( index ? index[ 3 * t + 2 ] : 3 * t + 2 ) * 3;
    const ax = pos[ a ] - ox, ay = pos[ a + 1 ] - oy, az = pos[ a + 2 ] - oz;
    const ux = pos[ b ] - ox - ax, uy = pos[ b + 1 ] - oy - ay, uz = pos[ b + 2 ] - oz - az;
    const vx = pos[ c ] - ox - ax, vy = pos[ c + 1 ] - oy - ay, vz = pos[ c + 2 ] - oz - az;
    const lu = Math.sqrt( ux * ux + uy * uy + uz * uz ), lv = Math.sqrt( vx * vx + vy * vy + vz * vz );
    const k = Math.max( 1, Math.ceil( Math.max( lu, lv ) / step ) ), ik = 1 / k;
    for ( let i = 0; i <= k; i ++ ) {
      const s = i * ik, px = ax + ux * s, py = ay + uy * s, pz = az + uz * s;
      for ( let j = 0; j <= k - i; j ++ ) {
        const r = j * ik;
        const q = Math.floor( ( px + vx * r ) * inv ) + nx * Math.floor( ( py + vy * r ) * inv ) + nxy * Math.floor( ( pz + vz * r ) * inv );
        if ( ! g[ q ] ) { g[ q ] = 1; m ++; }
      }
    }
  }
  // the outside, from the corner (six directions)
  const stack = new Int32Array( size );
  let top = 0;
  stack[ top ++ ] = 0; g[ 0 ] = 2;
  const nz = n[ 2 ];
  while ( top ) {
    const q = stack[ -- top ], iz = Math.floor( q / nxy ), r = q - iz * nxy, iy = Math.floor( r / nx ), ix = r - iy * nx;
    if ( ix > 0 && ! g[ q - 1 ] ) { g[ q - 1 ] = 2; stack[ top ++ ] = q - 1; }
    if ( ix < nx - 1 && ! g[ q + 1 ] ) { g[ q + 1 ] = 2; stack[ top ++ ] = q + 1; }
    if ( iy > 0 && ! g[ q - nx ] ) { g[ q - nx ] = 2; stack[ top ++ ] = q - nx; }
    if ( iy < ny - 1 && ! g[ q + nx ] ) { g[ q + nx ] = 2; stack[ top ++ ] = q + nx; }
    if ( iz > 0 && ! g[ q - nxy ] ) { g[ q - nxy ] = 2; stack[ top ++ ] = q - nxy; }
    if ( iz < nz - 1 && ! g[ q + nxy ] ) { g[ q + nxy ] = 2; stack[ top ++ ] = q + nxy; }
  }
  const pts = new Float32Array( m * 3 );
  let w = 0, cx = 0, cy = 0, cz = 0;
  for ( let q = 0; q < size; q ++ ) {
    const s = g[ q ];
    if ( s === 1 ) {
      const iz = Math.floor( q / nxy ), r = q - iz * nxy, iy = Math.floor( r / nx ), ix = r - iy * nx;
      const x = ( lo[ 0 ] + ix + 0.5 ) * h, y = ( lo[ 1 ] + iy + 0.5 ) * h, z = ( lo[ 2 ] + iz + 0.5 ) * h;
      pts[ w ++ ] = x; pts[ w ++ ] = y; pts[ w ++ ] = z;
      cx += x; cy += y; cz += z;
    }
    g[ q ] = s === 2 ? 0 : s === 1 ? 1 : 2;
  }
  let filled = 0;
  for ( let q = 0; q < size; q ++ ) if ( g[ q ] ) filled ++;
  const cells = new Int32Array( filled );
  for ( let q = 0, k = 0; q < size; q ++ ) if ( g[ q ] ) cells[ k ++ ] = q;
  const c = m ? [ cx / m, cy / m, cz / m ] : [ 0, 0, 0 ];
  return { h, lo, n, solid: g, cells, pts, m, min: [ x0, y0, z0 ], max: [ x1, y1, z1 ], c, stride: Math.max( 1, Math.ceil( m / THIN ) ) };
}

// How many of A's surface cubes, with A moved by ( rx, ry, rz ) against B, have their centre in
// a cube of B. Stops counting above `stop` (the answer is then just more than stop). stride: only
// every so-many-th cube of A is asked (a quick look). least: 1 counts any cube of B, 2 only the
// cubes inside it.
export function overlap( A, B, rx = 0, ry = 0, rz = 0, stop = Infinity, stride = 1, least = 1 ) {
  const pad = A.h;
  if ( A.min[ 0 ] + rx - pad > B.max[ 0 ] || A.max[ 0 ] + rx + pad < B.min[ 0 ] || A.min[ 1 ] + ry - pad > B.max[ 1 ] || A.max[ 1 ] + ry + pad < B.min[ 1 ]
    || A.min[ 2 ] + rz - pad > B.max[ 2 ] || A.max[ 2 ] + rz + pad < B.min[ 2 ] ) return 0;
  const inv = 1 / B.h, nx = B.n[ 0 ], ny = B.n[ 1 ], nz = B.n[ 2 ], g = B.solid, p = A.pts;
  const ox = rx * inv - B.lo[ 0 ], oy = ry * inv - B.lo[ 1 ], oz = rz * inv - B.lo[ 2 ];
  let c = 0;
  for ( let i = 0, e = A.m * 3, d = 3 * stride; i < e; i += d ) {
    const ix = Math.floor( p[ i ] * inv + ox );
    if ( ix < 0 || ix >= nx ) continue;
    const iy = Math.floor( p[ i + 1 ] * inv + oy );
    if ( iy < 0 || iy >= ny ) continue;
    const iz = Math.floor( p[ i + 2 ] * inv + oz );
    if ( iz < 0 || iz >= nz ) continue;
    if ( g[ ix + nx * ( iy + ny * iz ) ] >= least && ++ c > stop ) return c;
  }
  return c;
}

// A moved by ( rx, ry, rz ) has gone into B: more than stopAll of A's surface cubes have their
// centre in a cube of B, or more than stopDeep of them in a cube inside B (not on its surface).
// The second count sees what the first cannot: a part that sits in a hollow of another (a peg in
// its hole) has all its cubes in the other's cubes already, and still must not cut into the wall.
export function into( A, B, rx, ry, rz, stopAll, stopDeep, stride = 1 ) {
  const pad = A.h;
  if ( A.min[ 0 ] + rx - pad > B.max[ 0 ] || A.max[ 0 ] + rx + pad < B.min[ 0 ] || A.min[ 1 ] + ry - pad > B.max[ 1 ] || A.max[ 1 ] + ry + pad < B.min[ 1 ]
    || A.min[ 2 ] + rz - pad > B.max[ 2 ] || A.max[ 2 ] + rz + pad < B.min[ 2 ] ) return false;
  const inv = 1 / B.h, nx = B.n[ 0 ], ny = B.n[ 1 ], nz = B.n[ 2 ], g = B.solid, p = A.pts;
  const ox = rx * inv - B.lo[ 0 ], oy = ry * inv - B.lo[ 1 ], oz = rz * inv - B.lo[ 2 ];
  let c = 0, d = 0;
  for ( let i = 0, e = A.m * 3, st = 3 * stride; i < e; i += st ) {
    const ix = Math.floor( p[ i ] * inv + ox );
    if ( ix < 0 || ix >= nx ) continue;
    const iy = Math.floor( p[ i + 1 ] * inv + oy );
    if ( iy < 0 || iy >= ny ) continue;
    const iz = Math.floor( p[ i + 2 ] * inv + oz );
    if ( iz < 0 || iz >= nz ) continue;
    const s = g[ ix + nx * ( iy + ny * iz ) ];
    if ( s && ( ++ c > stopAll || ( s === 2 && ++ d > stopDeep ) ) ) return true;
  }
  return false;
}

// Two parts touch: at least two surface cubes of one lie in the other where they are, or with
// one part nudged half a cube along x, y or z (surfaces up to about 1 mm apart).
export function touching( A, B ) {
  if ( overlap( A, B, 0, 0, 0, 1 ) + overlap( B, A, 0, 0, 0, 1 ) >= 2 ) return true;
  const s = 0.5 * A.h;
  let c = 0;
  for ( let k = 0; k < 6 && c < 2; k ++ ) {
    const d = k & 1 ? - s : s, x = k < 2 ? d : 0, y = k > 1 && k < 4 ? d : 0, z = k > 3 ? d : 0;
    c += overlap( A, B, x, y, z, 1, A.stride ) + overlap( B, A, - x, - y, - z, 1, B.stride );
  }
  return c >= 2;
}

// ---- the rules ----------------------------------------------------------------------------
// gap: how far a part that touches the selected one leaves it: gapK x the half diagonal of the
//   smaller of the two boxes, between gapMin and gapMax.
// rail: how far the selected part may slide along its way out: railK x its half diagonal,
//   between railMin and railMax; railClear more is opened in front of it; a rail shorter than
//   railShort is not offered. railStep: the step of every sweep.
// tolAbs, tolRel, tolCap: two parts collide when either has more surface cubes in the other
//   than it has at home + tolAbs + the smaller of tolRel x that number and tolCap; counted
//   twice, in any cube of the other and in the cubes inside it (see into()).
// blockers: a way out that the page finds itself may have this many units standing in it
//   (they are moved); with more in every direction the part is boxed in. A way out given in the
//   data is taken whatever stands in it.
// mid: a centre nearer than this to the midline is on it. scan: about how many surface cubes
//   of the selected part are asked while directions are compared.
export const RULES = { gapK: 0.5, gapMin: 0.004, gapMax: 0.010, railK: 1.2, railMin: 0.010, railMax: 0.024, railClear: 0.002, railShort: 0.006, railStep: 0.002,
  tolAbs: 2, tolRel: 0.1, tolCap: 4, blockers: 0, mid: 0.001, scan: 400 };

const sub = ( a, b ) => [ a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] ];
const mix = ( a, b, t ) => [ a[ 0 ] + ( b[ 0 ] - a[ 0 ] ) * t, a[ 1 ] + ( b[ 1 ] - a[ 1 ] ) * t, a[ 2 ] + ( b[ 2 ] - a[ 2 ] ) * t ];
const mul = ( a, k ) => [ a[ 0 ] * k, a[ 1 ] * k, a[ 2 ] * k ];
const dot = ( a, b ) => a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ];
const len = ( a ) => Math.sqrt( dot( a, a ) );
const unit = ( a ) => { const l = len( a ); return l > 1e-12 ? mul( a, 1 / l ) : null; };
const clamp = ( x, a, b ) => Math.min( b, Math.max( a, x ) );
const still = ( a ) => a[ 0 ] === 0 && a[ 1 ] === 0 && a[ 2 ] === 0;
const same = ( a, b ) => a[ 0 ] === b[ 0 ] && a[ 1 ] === b[ 1 ] && a[ 2 ] === b[ 2 ];
const now = () => ( typeof performance !== 'undefined' ? performance.now() : Date.now() );

// the 26 directions of a cube's faces, edges and corners
const DIRS = [];
for ( let x = - 1; x <= 1; x ++ ) for ( let y = - 1; y <= 1; y ++ ) for ( let z = - 1; z <= 1; z ++ ) if ( x || y || z ) DIRS.push( unit( [ x, y, z ] ) );

// A region's parts and what is known about them, for planning spreads. Nothing in here knows
// which region it is.
// parts: [ { id, c: centre, min, max: box } ] (the manifest's figures);
// data: the region's own description, or null. All of it is optional:
//   { midline: { axis: 'x' | 'y' | 'z', at: number },      the plane of symmetry
//     groups: [ { base: id, members: [ id, ... ] } ],        parts that move as one unit
//     out: { id: [ x, y, z ] } }                             a part's own way out (a direction)
//   Without it every part is its own unit, a way out is looked for by trying directions, and
//   there is no symmetry rule.
// solidOf( id ): the part's solid (see buildSolid), or null when it has no shape yet.
// up: the direction taken when nothing else gives one.
export class SpreadWorld {
  constructor( parts, data, solidOf, up = [ 0, 1, 0 ] ) {
    this.parts = new Map( parts.map( ( p ) => [ p.id, { id: p.id, c: p.c.slice(), min: p.min.slice(), max: p.max.slice(), R: 0.5 * len( sub( p.max, p.min ) ) } ] ) );
    this.solidOf = solidOf;
    this.up = up;
    data = data || {};
    const lo = [ Infinity, Infinity, Infinity ], hi = [ - Infinity, - Infinity, - Infinity ];
    for ( const p of this.parts.values() ) for ( let k = 0; k < 3; k ++ ) { lo[ k ] = Math.min( lo[ k ], p.min[ k ] ); hi[ k ] = Math.max( hi[ k ], p.max[ k ] ); }
    this.min = lo; this.max = hi;
    this.mc = mix( lo, hi, 0.5 );
    this.groups = ( data.groups || [] ).map( ( g ) => ( { base: g.base, members: ( g.members || [] ).filter( ( k ) => this.parts.has( k ) ) } ) ).filter( ( g ) => this.parts.has( g.base ) && g.members.length );
    this.groupOf = new Map();
    for ( const g of this.groups ) for ( const k of [ g.base, ...g.members ] ) this.groupOf.set( k, g );
    this.out = new Map();
    for ( const k of Object.keys( data.out || {} ) ) { const u = Array.isArray( data.out[ k ] ) && unit( data.out[ k ] ); if ( u && this.parts.has( k ) ) this.out.set( k, u ); }
    const ax = data.midline ? [ 'x', 'y', 'z' ].indexOf( data.midline.axis ) : - 1;
    this.mid = ax >= 0 ? { axis: ax, at: + data.midline.at || 0 } : null;
    // mirrored parts: the centre of one, mirrored in the midline, is the centre of the other
    this.twin = new Map();
    if ( this.mid ) {
      const list = [ ...this.parts.values() ];
      for ( const p of list ) {
        if ( this.onMid( p.id ) ) continue;
        const m = this.mirror( p.c, true );
        let best = null, bd = 0.004;
        for ( const q of list ) { const d = len( sub( q.c, m ) ); if ( q !== p && d < bd ) { bd = d; best = q; } }
        if ( best ) this.twin.set( p.id, best.id );
      }
      for ( const [ a, b ] of [ ...this.twin ] ) if ( this.twin.get( b ) !== a ) this.twin.delete( a );
    }
    this._solid = new Map();
    this._home = new Map();
    this._near = new Map();
    this._scene = null;
  }

  onMid( id ) { return !! this.mid && Math.abs( this.parts.get( id ).c[ this.mid.axis ] - this.mid.at ) <= RULES.mid; }

  // a vector mirrored in the midline (point: a place, not a direction)
  mirror( v, point = false ) {
    const o = v.slice(), a = this.mid.axis;
    o[ a ] = point ? 2 * this.mid.at - o[ a ] : - o[ a ];
    return o;
  }

  solid( id ) {
    let s = this._solid.get( id );
    if ( s === undefined ) { s = this.solidOf( id ) || null; if ( s ) this._solid.set( id, s ); }
    return s || null;
  }

  // the lists of touching parts that are still to be made (made ahead too, one at a time)
  unlisted() { return [ ...this.parts.keys() ].filter( ( k ) => this._solid.has( k ) && ! this._near.has( k ) ); }

  // the parts whose solid is still to be made (the viewer makes them ahead, a few at a time)
  missing() { return [ ...this.parts.keys() ].filter( ( k ) => ! this._solid.has( k ) ); }

  // surface cubes of a in b's cubes with both at home (every stride-th of a's): [ in any cube of
  // b, in a cube inside b ]
  home( a, b, stride ) {
    const k = a + '|' + b + '|' + stride;
    let h = this._home.get( k );
    if ( h === undefined ) {
      const A = this.solid( a ), B = this.solid( b ), deep = overlap( A, B, 0, 0, 0, Infinity, stride, 2 );
      // (the cubes inside are few: counted first, and the rest only where the boxes meet at all)
      h = [ deep || this._boxes( A, B ) ? overlap( A, B, 0, 0, 0, Infinity, stride ) : 0, deep ];
      this._home.set( k, h );
    }
    return h;
  }

  _boxes( A, B ) { return ! ( A.min[ 0 ] > B.max[ 0 ] || A.max[ 0 ] < B.min[ 0 ] || A.min[ 1 ] > B.max[ 1 ] || A.max[ 1 ] < B.min[ 1 ] || A.min[ 2 ] > B.max[ 2 ] || A.max[ 2 ] < B.min[ 2 ] ); }

  // part a moved by va and part b moved by vb collide: one has gained surface cubes in the other
  hits( a, va, b, vb ) {
    const rx = va[ 0 ] - vb[ 0 ], ry = va[ 1 ] - vb[ 1 ], rz = va[ 2 ] - vb[ 2 ];
    if ( rx === 0 && ry === 0 && rz === 0 ) return false;
    const A = this.solid( a ), B = this.solid( b );
    if ( ! A || ! B ) return false;
    const h = A.h;
    if ( A.min[ 0 ] + rx - h > B.max[ 0 ] || A.max[ 0 ] + rx + h < B.min[ 0 ] || A.min[ 1 ] + ry - h > B.max[ 1 ] || A.max[ 1 ] + ry + h < B.min[ 1 ]
      || A.min[ 2 ] + rz - h > B.max[ 2 ] || A.max[ 2 ] + rz + h < B.min[ 2 ] ) return false;
    const tol = ( n ) => n + RULES.tolAbs + Math.min( n * RULES.tolRel, RULES.tolCap );
    let hm = this.home( a, b, A.stride );
    if ( into( A, B, rx, ry, rz, tol( hm[ 0 ] ), tol( hm[ 1 ] ), A.stride ) ) return true;
    hm = this.home( b, a, B.stride );
    return into( B, A, - rx, - ry, - rz, tol( hm[ 0 ] ), tol( hm[ 1 ] ), B.stride );
  }

  // the parts that touch the part id
  near( id ) {
    let n = this._near.get( id );
    if ( n ) return n;
    n = [];
    const A = this.solid( id );
    if ( A ) for ( const k of this.parts.keys() ) { const B = k !== id && this.solid( k ); if ( B && touching( A, B ) ) n.push( k ); }
    this._near.set( id, n );
    return n;
  }

  // two units (lists of parts that move as one), moved by vp and vq, collide
  unitsHit( P, vp, Q, vq ) {
    if ( same( vp, vq ) ) return false;
    for ( const a of P.ids ) for ( const b of Q.ids ) if ( this.hits( a, vp, b, vq ) ) return true;
    return false;
  }

  // One grid for the whole region with, in every cube, the number of the unit that fills it
  // where it stands now (offsets to the nearest cube). For comparing directions quickly.
  _stamp( units, me ) {
    const h = VOX, pad = 2;
    const lo = this.min.map( ( x ) => Math.floor( x / h ) - pad ), n = this.max.map( ( x, k ) => Math.floor( x / h ) - lo[ k ] + 1 + pad );
    // room for the offsets too
    let far = 0;
    for ( const U of units ) far = Math.max( far, Math.abs( U.v[ 0 ] ), Math.abs( U.v[ 1 ] ), Math.abs( U.v[ 2 ] ) );
    const m = Math.ceil( far / h ) + 1;
    for ( let k = 0; k < 3; k ++ ) { lo[ k ] -= m; n[ k ] += 2 * m; }
    const size = n[ 0 ] * n[ 1 ] * n[ 2 ];
    let g = this._scene;
    if ( ! g || g.length < size ) g = this._scene = new Uint16Array( size ); else g.fill( 0, 0, size );
    const nx = n[ 0 ], nxy = n[ 0 ] * n[ 1 ];
    units.forEach( ( U, ui ) => {
      if ( U === me ) return;
      const ox = Math.round( U.v[ 0 ] / h ), oy = Math.round( U.v[ 1 ] / h ), oz = Math.round( U.v[ 2 ] / h );
      for ( const id of U.ids ) {
        const B = this.solid( id );
        if ( ! B ) continue;
        const bx = B.n[ 0 ], bxy = B.n[ 0 ] * B.n[ 1 ], c = B.cells;
        const dx = B.lo[ 0 ] + ox - lo[ 0 ], dy = B.lo[ 1 ] + oy - lo[ 1 ], dz = B.lo[ 2 ] + oz - lo[ 2 ];
        for ( let i = 0; i < c.length; i ++ ) {
          const q = c[ i ], iz = Math.floor( q / bxy ), r = q - iz * bxy, iy = Math.floor( r / bx ), ix = r - iy * bx;
          g[ ix + dx + nx * ( iy + dy ) + nxy * ( iz + dz ) ] = ui + 1;
        }
      }
    } );
    return { g, lo, n, count: units.length };
  }

  // The units in the way of the part A sliding along dir, by the grid of _stamp: [ unit number,
  // the distance at which it is first met ] for each, up to `reach` in steps of `step`, and
  // beyond that in double steps until A has left the grid (those count as in the way too: a way
  // out must lead out). A unit is met when more of A's cubes are in it than at the start.
  _scan( A, scene, dir, reach, step ) {
    const { g, lo, n } = scene, inv = 1 / VOX, nx = n[ 0 ], ny = n[ 1 ], nz = n[ 2 ], p = A.pts;
    const d = 3 * Math.max( 1, Math.ceil( A.m / RULES.scan ) );
    const base = new Float32Array( scene.count + 1 ), cnt = new Uint16Array( scene.count + 1 );
    const met = new Map();
    const extent = len( sub( this.max, this.min ) );
    for ( let t = 0, first = true; t <= extent; t += t < reach - 1e-9 ? step : 2 * step, first = false ) {
      const ox = dir[ 0 ] * t * inv - lo[ 0 ], oy = dir[ 1 ] * t * inv - lo[ 1 ], oz = dir[ 2 ] * t * inv - lo[ 2 ];
      cnt.fill( 0 );
      let inside = 0;
      for ( let i = 0, e = A.m * 3; i < e; i += d ) {
        const ix = Math.floor( p[ i ] * inv + ox );
        if ( ix < 0 || ix >= nx ) continue;
        const iy = Math.floor( p[ i + 1 ] * inv + oy );
        if ( iy < 0 || iy >= ny ) continue;
        const iz = Math.floor( p[ i + 2 ] * inv + oz );
        if ( iz < 0 || iz >= nz ) continue;
        inside ++;
        const u = g[ ix + nx * ( iy + ny * iz ) ];
        if ( u ) cnt[ u ] ++;
      }
      if ( first ) { for ( let u = 1; u <= scene.count; u ++ ) base[ u ] = cnt[ u ] * ( 1 + RULES.tolRel ) + 2; continue; }
      for ( let u = 1; u <= scene.count; u ++ ) if ( cnt[ u ] > base[ u ] && ! met.has( u - 1 ) ) met.set( u - 1, t - step );
      if ( ! inside ) break;
    }
    return met;
  }

  // The places of every part around the selected part sel.
  // 1. Units: a group of the data moves as one; when sel is its base, every member is on its own;
  //    when sel is a member, the others stay one unit.
  // 2. Every unit has one direction, away from sel: from the point of sel's surface nearest to
  //    the unit's centre towards that centre (then from sel's centre, from the region's centre,
  //    up); a member around its own base goes along its own way out when the data gives one.
  //    Around a part on the midline a unit on the midline keeps to it, and mirrored units have
  //    mirrored directions. A unit only ever moves along its direction, by some distance.
  // 3. Every unit that touches sel leaves it by the gap. Around a part that has its own way out
  //    in the data nothing leaves by the gap: the part comes out along its rail instead, and only
  //    what stands in that way moves.
  // 4. The way out of sel: the data's, or the best of the cube's 26 directions (in the midline
  //    plane for a part on it): fewest units in the way (to the edge of the region), then the
  //    longest free start, then the most outward. With more than RULES.blockers units in the way
  //    the part is boxed in and gets no rail. Every unit that stands in the rail's length
  //    moves along the way out instead of its own direction, as a whole, as far as the sweep
  //    needs and no further.
  // 5. The ripple, in blocks. A block is a set of units with one offset: a unit that touches
  //    sel (or stands in the way out) leads its own. Until nothing collides, the first colliding
  //    pair, strongest first, is settled: a unit that stood still joins the block that ran into
  //    it; a block that runs into sel, or into a unit that cannot join it, goes one step less
  //    far; of two blocks the one whose way is set (the data's, or the way out) is the stronger,
  //    then the older one: a pushed unit of the weaker goes back to its place when that is clear
  //    and changes over otherwise, a weaker leader whose way is set gives way step by step, and
  //    two plain neighbours become one block half way between their directions. Then every pushed
  //    unit goes back to its own place when it can, and around a part on the midline mirrored
  //    units end as mirror images.
  // 6. The rails: the way out, and one more free direction 60 to 120 degrees from it when there
  //    is one, each as long as the selected part can slide before it touches anything.
  // Returns { to: id -> offset (moved parts only), kind: id -> 'near' | 'out' | 'way' | 'pushed',
  //   units: [ { key, ids, v, kind, rank } ], rails: [ { dir, len } ], boxed: true when sel has
  //   no way out, way: { dir, given, blockers } or null, left: pairs still colliding (none, as a
  //   rule), rounds, ms: { near, way, ripple, rails } }.
  plan( sel ) {
    const T = [ now() ];
    const S = this.parts.get( sel ), mid = this.onMid( sel ), zero = [ 0, 0, 0 ];
    // 1. units
    const units = [], unitOf = new Map();
    const add = ( key, ids ) => {
      const P = this.parts.get( key );
      const u = { key, ids, v: [ 0, 0, 0 ], a: 0, dir: null, rank: Infinity, kind: null, c: P.c, R: P.R, d: len( sub( P.c, S.c ) ) };
      units.push( u );
      for ( const k of ids ) unitOf.set( k, u );
      return u;
    };
    const me = add( sel, [ sel ] );
    me.rank = 0;
    for ( const g of this.groups ) {
      if ( g.base === sel ) continue;
      add( g.base, [ g.base, ...g.members ].filter( ( k ) => k !== sel ) );
    }
    for ( const k of this.parts.keys() ) if ( ! unitOf.has( k ) ) add( k, [ k ] );
    const A = this.solid( sel );
    if ( ! A ) return { sel, to: new Map(), kind: new Map(), units: [], rails: [], boxed: true, way: null, left: [], rounds: 0, ms: { near: 0, way: 0, ripple: 0, rails: 0 } };
    const myGroup = this.groupOf.get( sel ), myOut = this.out.get( sel ) || null;
    // 2. directions
    const plain = ( U ) => {
      if ( myGroup && myGroup.base === sel && this.groupOf.get( U.key ) === myGroup && this.out.has( U.key ) ) { U.kind = 'out'; return this.out.get( U.key ); }
      let bd = Infinity, bi = - 1;
      const p = A.pts, c = U.c;
      for ( let i = 0; i < A.m * 3; i += 3 ) { const dx = p[ i ] - c[ 0 ], dy = p[ i + 1 ] - c[ 1 ], dz = p[ i + 2 ] - c[ 2 ], dd = dx * dx + dy * dy + dz * dz; if ( dd < bd ) { bd = dd; bi = i; } }
      let w = bi >= 0 ? [ c[ 0 ] - p[ bi ], c[ 1 ] - p[ bi + 1 ], c[ 2 ] - p[ bi + 2 ] ] : zero;
      if ( len( w ) < 1.5 * A.h ) w = sub( c, S.c );
      if ( len( w ) < 0.001 ) w = sub( c, this.mc );
      return len( w ) < 0.001 ? this.up : unit( w );
    };
    const dirOf = ( U ) => {
      if ( U.dir ) return U.dir;
      let d = plain( U );
      if ( mid && U.kind !== 'out' ) {
        if ( this.onMid( U.key ) ) { d = d.slice(); d[ this.mid.axis ] = 0; d = unit( d ) || this.up; }
        else {
          const tk = this.twin.get( U.key ), W = tk && unitOf.get( tk );
          if ( W && W !== U && W.key === tk ) {
            d = unit( mix( d, this.mirror( W.dir || plain( W ) ), 0.5 ) ) || d;
            W.dir = this.mirror( d );
          }
        }
      }
      return ( U.dir = d );
    };
    const put = ( U, a ) => { U.a = a; U.v = a > 0 ? mul( U.dir, a ) : [ 0, 0, 0 ]; };
    // 3. the units that touch
    const step = RULES.railStep;
    for ( const k of this.near( sel ) ) {
      const U = unitOf.get( k );
      if ( U === me || U.rank === 1 ) continue;
      if ( myOut ) break; // a part with its own way out comes out along its rail: nothing leaves it
      dirOf( U );
      U.kind = U.kind || 'near'; U.rank = 1;
      U.gap = clamp( RULES.gapK * Math.min( S.R, U.R ), RULES.gapMin, RULES.gapMax );
      put( U, U.gap );
    }
    if ( mid ) for ( const U of units ) { // mirrored units take the same gap
      const tk = U.rank === 1 && this.twin.get( U.key ), W = tk && unitOf.get( tk );
      if ( W && W.key === tk && W !== U && W.rank !== 1 ) { dirOf( W ); W.kind = W.kind || 'near'; W.rank = 1; W.gap = U.gap; put( W, U.gap ); }
    }
    // A unit that cannot leave along its own direction without going into the selected part (the
    // two are hooked into each other) takes the nearest of the cube's 26 directions that is
    // free, no more than 75 degrees off; with none, it goes less far. A member leaving its base
    // along the data's way is not asked.
    for ( const U of units ) {
      if ( U.rank !== 1 || U.kind === 'out' || ! this.unitsHit( U, U.v, me, zero ) ) continue;
      const onMid = mid && this.onMid( U.key ), tk = mid && this.twin.get( U.key ), W = tk && unitOf.get( tk );
      const tries = DIRS.filter( ( d ) => dot( d, U.dir ) >= 0.25 && ! ( onMid && d[ this.mid.axis ] !== 0 ) ).sort( ( a, b ) => dot( b, U.dir ) - dot( a, U.dir ) );
      const free = tries.find( ( d ) => ! this.unitsHit( U, mul( d, U.a ), me, zero ) );
      if ( free ) {
        U.dir = free; put( U, U.a );
        if ( W && W !== U && W.key === tk && W.rank === 1 ) { W.dir = this.mirror( free ); put( W, W.a ); }
      } else while ( U.a > 0 && this.unitsHit( U, U.v, me, zero ) ) put( U, Math.max( 0, U.a - step ) );
    }
    T.push( now() );
    // 4. the way out
    const L = clamp( RULES.railK * S.R, RULES.railMin, RULES.railMax ), reach = L + RULES.railClear;
    // how far sel slides along dir before it meets the unit U standing at v (up to far)
    const firstHit = ( dir, U, v, far ) => {
      for ( let t = step; t <= far + 1e-9; t += step ) if ( this.unitsHit( me, mul( dir, t ), U, v ) ) return t - step;
      return Infinity;
    };
    let way = null, others = [];
    const scene = this._stamp( units, me );
    if ( myOut ) way = { dir: myOut, given: true, met: this._scan( A, scene, myOut, reach, step ) };
    else {
      const outward = unit( sub( S.c, this.mc ) ) || this.up;
      const tried = [];
      for ( const dir of DIRS ) {
        if ( mid && dir[ this.mid.axis ] !== 0 ) continue;
        const met = this._scan( A, scene, dir, reach, step );
        let free = reach;
        for ( const t of met.values() ) free = Math.min( free, t );
        tried.push( { dir, out: dot( dir, outward ), met, free } );
      }
      tried.sort( ( a, b ) => a.met.size - b.met.size || b.free - a.free || b.out - a.out );
      if ( tried.length && tried[ 0 ].met.size <= RULES.blockers ) {
        way = tried[ 0 ];
        others = tried.filter( ( t ) => t !== way && ! t.met.size && Math.abs( dot( t.dir, way.dir ) ) <= 0.5 + 1e-9 );
      }
    }
    const blockers = [];
    if ( way ) {
      // What stands in the rail's length moves along the way out, measured from its own place.
      // Along a way out given in the data the part's own unit is not asked: the data vouches for it.
      for ( let ui = 0; ui < units.length; ui ++ ) {
        const U = units[ ui ], seen = way.met.has( ui ) && way.met.get( ui ) < reach;
        if ( U === me || U.kind === 'out' || ( way.given && myGroup && U.key === myGroup.base ) ) continue;
        if ( ! seen ) continue;
        const t0 = firstHit( way.dir, U, zero, reach );
        U.dir = way.dir.slice();
        if ( mid && ! way.given && this.onMid( U.key ) ) { U.dir[ this.mid.axis ] = 0; U.dir = unit( U.dir ) || this.up; }
        put( U, Math.max( Math.ceil( ( reach - Math.min( t0, reach ) ) / step - 1e-9 ) * step, U.gap || 0 ) );
        U.rank = 1; U.kind = 'way';
        blockers.push( U.key );
      }
    }
    T.push( now() );
    // 5. the ripple, in blocks
    const blocks = [];
    const block = ( dir, a, fixed, lead ) => { const B = { dir, a, v: mul( dir, a ), fixed, lead, order: blocks.length, train: null }; blocks.push( B ); return B; };
    const sync = ( B ) => { B.v = B.a > 0 ? mul( B.dir, B.a ) : [ 0, 0, 0 ]; for ( const U of units ) if ( U.b === B ) { U.v = B.v; U.ver ++; } };
    const shrink = ( B ) => {
      B.a = Math.max( 0, B.a - step );
      sync( B );
      if ( B.a === 0 ) for ( const U of units ) if ( U.b === B ) U.b = null; // the block is no more
      // what the members push together goes no further than they do
      if ( ! B.lead ) for ( const O of blocks ) if ( O.train === B && O.a > 0 ) { O.a = Math.max( 0, O.a - step ); sync( O ); if ( O.a === 0 ) for ( const U of units ) if ( U.b === O ) U.b = null; }
    };
    const into = ( U, B ) => { if ( B && mid && ! B.fixed && this.onMid( U.key ) ) flatten( B ); U.b = B; U.v = B ? B.v : [ 0, 0, 0 ]; U.ver ++; if ( B && U.rank === Infinity ) { U.rank = 2; U.kind = 'pushed'; U.joined = ++ joins; } };
    let joins = 0;
    // Around a part on the midline a block that takes in a unit on the midline, or that joins a
    // block led from the midline, keeps to the midline itself, together with its mirrored block.
    const flatten = ( B ) => {
      if ( ! mid || B.dir[ this.mid.axis ] === 0 ) return B;
      const tk = B.lead && this.twin.get( B.lead.key ), W = tk && unitOf.get( tk ), O = W && W.b && W.b.lead === W ? W.b : null;
      B.dir = B.dir.slice(); B.dir[ this.mid.axis ] = 0; B.dir = unit( B.dir ) || this.up;
      if ( O && O !== B ) { B.a = Math.max( B.a, O.a ); for ( const U of units ) if ( U.b === O ) U.b = B; O.a = 0; }
      sync( B );
      return B;
    };
    for ( const U of units ) { U.b = null; U.ver = 0; U.anchor = false; U.moves = 0; U.ban = new Set(); }
    // A block whose leader has come to run into the selected part (its direction changed when
    // blocks became one) turns, once, to the nearest of the cube's 26 directions in which its
    // leader is clear of the selected part, no more than 75 degrees off; false when there is none.
    const turn = ( B, U ) => {
      const flat = mid && B.dir[ this.mid.axis ] === 0;
      const tries = DIRS.filter( ( d ) => dot( d, B.dir ) >= 0.25 && ! ( flat && d[ this.mid.axis ] !== 0 ) ).sort( ( a, b ) => dot( b, B.dir ) - dot( a, B.dir ) );
      const free = tries.find( ( d ) => ! this.unitsHit( U, mul( d, B.a ), me, zero ) );
      if ( ! free ) return false;
      B.dir = free; sync( B );
      return true;
    };
    const outs = [];
    for ( const U of units.slice().sort( ( a, b ) => a.d - b.d ) ) {
      if ( U.rank !== 1 || ! ( U.a > 0 ) ) continue;
      U.b = block( U.dir, U.a, U.kind !== 'near', U );
      U.v = U.b.v;
      if ( U.kind === 'out' ) outs.push( U );
    }
    if ( outs.length > 1 ) { // what the members of the selected base push goes one common way
      let m = [ 0, 0, 0 ];
      for ( const U of outs ) m = [ m[ 0 ] + U.v[ 0 ] / outs.length, m[ 1 ] + U.v[ 1 ] / outs.length, m[ 2 ] + U.v[ 2 ] / outs.length ];
      if ( mid ) m[ this.mid.axis ] = 0;
      const T = block( unit( m ) || this.up, len( m ), true, null );
      for ( const U of outs ) U.b.train = T;
    }
    const seen = new Map();
    // the members of the selected base leave it along the data's ways: they are not asked against
    // the base, nor against what they push together (the data vouches for the ways)
    const kin = ( X, Y ) => ( X === me && Y.kind === 'out' ) || ( Y === me && X.kind === 'out' ) || ( !! X.b && !! Y.b && ( X.b.train && X.b.train === Y.b || Y.b.train && Y.b.train === X.b ) );
    const hit = ( X, Y ) => {
      if ( same( X.v, Y.v ) || kin( X, Y ) ) return false;
      const i = units.indexOf( X ), j = units.indexOf( Y ), k = i < j ? i * 4096 + j : j * 4096 + i, c = seen.get( k );
      const vi = i < j ? X.ver : Y.ver, vj = i < j ? Y.ver : X.ver;
      if ( c && c[ 0 ] === vi && c[ 1 ] === vj ) return c[ 2 ];
      const r = this.unitsHit( X, X.v, Y, Y.v );
      seen.set( k, [ vi, vj, r ] );
      return r;
    };
    const prio = ( U ) => ( U === me ? - 1 : U.b ? U.b.order : Infinity );
    let rounds = 0;
    for ( ; rounds < 600; rounds ++ ) {
      const list = units.slice().sort( ( a, b ) => prio( a ) - prio( b ) || ( a.b && a.b.lead === a ? - 1 : 0 ) - ( b.b && b.b.lead === b ? - 1 : 0 ) || a.d - b.d );
      let X = null, Y = null;
      find: for ( let i = 0; i < list.length; i ++ ) {
        if ( list[ i ] !== me && ! list[ i ].b ) break; // the rest stands still
        for ( let j = i + 1; j < list.length; j ++ ) if ( hit( list[ i ], list[ j ] ) ) { X = list[ i ]; Y = list[ j ]; break find; }
      }
      if ( ! X ) break;
      const BX = X.b, BY = Y.b;
      if ( X === me ) {
        // into the selected part: a leader's block gives way; a unit that was pushed stays where it was, for good
        if ( BY.lead === Y && ! BY.fixed && ! BY.turned && turn( BY, Y ) ) BY.turned = true;
        else if ( BY.lead === Y ) shrink( BY ); else { Y.ban.add( BY ); into( Y, null ); }
      } else if ( ! BY ) {
        const B = BX.train || BX;
        // a unit that stays for good gives way all the same to a block whose way is set
        if ( Y.ban.has( B ) || Y.anchor && ! B.fixed ) shrink( B ); else into( Y, B );
      } else {
        // two blocks: the one whose way is set (by the data, or as a way out) is the stronger, then
        // the one that came first. Of the weaker block: a pushed unit changes over to the stronger
        // (twice at most, then it stays for good); its leader brings the whole block over when its
        // own way is not set, and gives way step by step when it is.
        const strong = ( BX.fixed ? 1 : 0 ) >= ( BY.fixed ? 1 : 0 ) ? BX : BY, weak = strong === BX ? BY : BX, W = weak === BY ? Y : X;
        const target = strong.train || strong;
        if ( weak.lead !== W && ! this.unitsHit( W === Y ? X : Y, ( W === Y ? X : Y ).v, W, zero ) && ! W.ban.has( weak ) ) {
          // a pushed unit that is clear of the stronger block in its own place goes back there; its
          // old block has to do without it
          W.ban.add( weak ); into( W, null );
        } else if ( weak.lead !== W ) {
          if ( ( W.moves < 2 || target.fixed ) && target !== weak && ! W.ban.has( target ) ) { W.moves ++; into( W, target ); } else { into( W, null ); W.anchor = true; }
        } else if ( weak.fixed ) shrink( weak );
        else if ( ! strong.fixed ) {
          // two neighbours: one block, half way between their directions
          const flat = mid && ( strong.dir[ this.mid.axis ] === 0 || weak.dir[ this.mid.axis ] === 0 || strong.lead && weak.lead && this.twin.get( strong.lead.key ) === weak.lead.key );
          strong.dir = unit( mix( strong.dir, weak.dir, 0.5 ) ) || strong.dir;
          strong.a = Math.min( strong.a, weak.a );
          for ( const U of units ) if ( U.b === weak ) U.b = strong;
          weak.a = 0;
          if ( flat ) { flatten( weak ); flatten( strong ); }
          sync( strong );
        } else for ( const U of units ) if ( U.b === weak ) { U.b = target; U.v = target.v; U.ver ++; }
      }
    }
    // every pushed unit goes back to its own place when it can (the last to join first)
    const clear = ( Q ) => { for ( const H of units ) if ( H !== Q && ! kin( H, Q ) && this.unitsHit( H, H.v, Q, Q.v ) ) return false; return true; };
    for ( let again = true, n = 0; again && n < 4; n ++ ) {
      again = false;
      for ( const Q of units.filter( ( U ) => U.b && U.b.lead !== U && U.joined ).sort( ( a, b ) => b.joined - a.joined ) ) {
        const was = Q.v, B = Q.b;
        Q.v = [ 0, 0, 0 ]; Q.b = null;
        if ( clear( Q ) ) { Q.kind = null; Q.rank = Infinity; again = true; } else { Q.v = was; Q.b = B; }
      }
    }
    // around a part on the midline: a unit on the midline keeps to it, mirrored units end as mirror images
    if ( mid ) {
      const a = this.mid.axis;
      for ( const U of units ) {
        if ( U === me || still( U.v ) && ! this.twin.has( U.key ) ) continue;
        if ( this.onMid( U.key ) ) {
          if ( U.v[ a ] !== 0 ) { const was = U.v, v = U.v.slice(); v[ a ] = 0; U.v = v; if ( ! clear( U ) ) U.v = was; }
          continue;
        }
        const tk = this.twin.get( U.key ), W = tk && unitOf.get( tk );
        if ( ! W || W === U || W.key !== tk || ! ( U.c[ a ] > this.mid.at ) ) continue;
        const m = this.mirror( W.v );
        if ( len( sub( m, U.v ) ) < 1e-9 ) continue;
        // the one that moved further decides, when the other can follow
        const [ F, G ] = len( U.v ) >= len( W.v ) ? [ U, W ] : [ W, U ];
        const was = G.v, wasF = F.v;
        G.v = this.mirror( F.v );
        if ( clear( G ) ) { G.kind = G.kind || F.kind; G.rank = Math.min( G.rank, F.rank ); continue; }
        // or the one that moved less, when the first can come back to that
        G.v = was; F.v = this.mirror( was );
        if ( ! clear( F ) ) F.v = wasF;
      }
      // a mirrored pair that was only pushed, and is clear at home now, goes home together
      for ( const U of units ) {
        const tk = U.kind === 'pushed' && ! still( U.v ) && this.twin.get( U.key ), W = tk && unitOf.get( tk );
        if ( ! W || W === U || W.key !== tk || W.kind !== 'pushed' ) continue;
        const a0 = U.v, b0 = W.v;
        U.v = [ 0, 0, 0 ]; W.v = [ 0, 0, 0 ];
        if ( clear( U ) && clear( W ) ) { U.kind = W.kind = null; U.rank = W.rank = Infinity; } else { U.v = a0; W.v = b0; }
      }
    }
    for ( const U of units ) if ( U !== me && still( U.v ) ) { U.kind = U.rank === 1 ? U.kind : null; }
    const left = [];
    for ( let i = 0; i < units.length; i ++ ) {
      for ( let j = i + 1; j < units.length; j ++ ) {
        if ( ! kin( units[ i ], units[ j ] ) && this.unitsHit( units[ i ], units[ i ].v, units[ j ], units[ j ].v ) ) left.push( [ units[ i ].key, units[ j ].key ] );
      }
    }
    T.push( now() );
    // 6. the rails
    const rails = [], stops = [];
    const measure = ( dir ) => {
      let far = L + step;
      for ( const U of units ) {
        // along a way out given in the data the part's own unit is not asked: the data vouches for it
        if ( U === me || ( way.given && dir === way.dir && myGroup && U.key === myGroup.base ) ) continue;
        const t = firstHit( dir, U, U.v, far );
        if ( t < far ) { far = t; stops.push( [ U.key, t ] ); }
      }
      far -= step; // one step short of the first touch
      if ( far >= RULES.railShort - 1e-9 ) rails.push( { dir: dir.slice(), len: Math.min( L, far ) } );
    };
    if ( way ) {
      measure( way.dir );
      if ( rails.length && others.length ) measure( others[ 0 ].dir );
    }
    T.push( now() );
    const to = new Map(), kind = new Map();
    for ( const U of units ) {
      if ( U === me || still( U.v ) ) continue;
      for ( const k of U.ids ) { to.set( k, U.v.slice() ); kind.set( k, U.kind ); }
    }
    return { sel, to, kind, units: units.filter( ( U ) => U !== me ).map( ( U ) => ( { key: U.key, ids: U.ids, v: U.v, kind: U.kind, rank: U.rank } ) ), rails,
      boxed: ! way, way: way ? { dir: way.dir, given: !! way.given, blockers } : null, stops, left, rounds,
      ms: { near: T[ 1 ] - T[ 0 ], way: T[ 2 ] - T[ 1 ], ripple: T[ 3 ] - T[ 2 ], rails: T[ 4 ] - T[ 3 ] } };
  }
}
