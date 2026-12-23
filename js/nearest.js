// The points of a shape in a tree of boxes (2026-12-23): how far a place is from the nearest of them, without going
// through them all. A Play (js/muscle_motion.js) asks that for every point of every part that bends, of every bone near
// it. One tree for a shape, kept for as long as the shape is there and shared by all who ask.
// The ways are worked out in the same steps as by going through all the points, so the answers are the same to the last bit.

const LEAF = 12;                        // points in a box of the lowest row, at most
const S = new Int32Array( 64 ), D = new Float64Array( 64 );   // (boxes still to be looked into, and how far off they are)

export class PointTree {
  // xyz: the points side by side; read once, not kept
  constructor( xyz ) {
    this.hit = - 1;                     // the point that the last question found (its place in P), - 1: none
    const n = this.n = xyz.length / 3 | 0;
    let depth = 0;
    while ( n >> depth > LEAF ) depth ++;
    const leaves = 1 << depth;
    this.first = leaves - 1;            // the first box of the lowest row; box i holds the boxes 2 i + 1 and 2 i + 2
    this.P = Float32Array.from( xyz );  // the points in the order of the boxes
    this.order = new Uint32Array( n );  // which of the given ones each is
    for ( let i = 0; i < n; i ++ ) this.order[ i ] = i;
    this.from = new Uint32Array( leaves + 1 );
    for ( let i = 0; i <= leaves; i ++ ) this.from[ i ] = Math.floor( i * n / leaves );
    this.B = new Float32Array( ( 2 * leaves - 1 ) * 6 );   // each box: the least x, y, z, the most x, y, z
    this._split( 0, 0, leaves );
  }

  _split( i, a, b ) {
    const { P, B, from } = this, lo = from[ a ], hi = from[ b ], o = i * 6;
    let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = - Infinity, y1 = - Infinity, z1 = - Infinity;
    for ( let k = lo * 3, end = hi * 3; k < end; k += 3 ) {
      const x = P[ k ], y = P[ k + 1 ], z = P[ k + 2 ];
      if ( x < x0 ) x0 = x; if ( x > x1 ) x1 = x;
      if ( y < y0 ) y0 = y; if ( y > y1 ) y1 = y;
      if ( z < z0 ) z0 = z; if ( z > z1 ) z1 = z;
    }
    B[ o ] = x0; B[ o + 1 ] = y0; B[ o + 2 ] = z0; B[ o + 3 ] = x1; B[ o + 4 ] = y1; B[ o + 5 ] = z1;
    if ( b - a < 2 ) return;
    const m = ( a + b ) / 2, w = x1 - x0, h = y1 - y0, d = z1 - z0;
    this._halve( lo, hi - 1, from[ m ], w >= h && w >= d ? 0 : h >= d ? 1 : 2 );
    this._split( 2 * i + 1, a, m );
    this._split( 2 * i + 2, m, b );
  }

  // the points lo to hi so that those before k lie before those from k on, along one axis
  _halve( lo, hi, k, axis ) {
    const { P, order } = this;
    while ( lo < hi ) {
      const p = P[ ( ( lo + hi ) >> 1 ) * 3 + axis ];
      let i = lo, j = hi;
      while ( i <= j ) {
        while ( P[ i * 3 + axis ] < p ) i ++;
        while ( P[ j * 3 + axis ] > p ) j --;
        if ( i > j ) break;
        const a = i * 3, b = j * 3, x = P[ a ], y = P[ a + 1 ], z = P[ a + 2 ], o = order[ i ];
        P[ a ] = P[ b ]; P[ a + 1 ] = P[ b + 1 ]; P[ a + 2 ] = P[ b + 2 ]; order[ i ] = order[ j ];
        P[ b ] = x; P[ b + 1 ] = y; P[ b + 2 ] = z; order[ j ] = o;
        i ++; j --;
      }
      if ( k <= j ) hi = j; else if ( k >= i ) lo = i; else return;
    }
  }

  // how many of the points lie in the box lo to hi
  count( lo, hi ) {
    const { B, P, first, from, n } = this;
    if ( ! n ) return 0;
    let sum = 0, top = 1;
    S[ 0 ] = 0;
    while ( top ) {
      const i = S[ -- top ], o = i * 6;
      if ( B[ o ] > hi[ 0 ] || B[ o + 3 ] < lo[ 0 ] || B[ o + 1 ] > hi[ 1 ] || B[ o + 4 ] < lo[ 1 ] || B[ o + 2 ] > hi[ 2 ] || B[ o + 5 ] < lo[ 2 ] ) continue;
      if ( B[ o ] >= lo[ 0 ] && B[ o + 3 ] <= hi[ 0 ] && B[ o + 1 ] >= lo[ 1 ] && B[ o + 4 ] <= hi[ 1 ] && B[ o + 2 ] >= lo[ 2 ] && B[ o + 5 ] <= hi[ 2 ] ) {
        let a = i, b = i;
        while ( a < first ) { a = 2 * a + 1; b = 2 * b + 2; }
        sum += from[ b - first + 1 ] - from[ a - first ];
      } else if ( i >= first ) {
        for ( let k = from[ i - first ] * 3, end = from[ i - first + 1 ] * 3; k < end; k += 3 ) if ( ! ( P[ k ] < lo[ 0 ] || P[ k ] > hi[ 0 ] || P[ k + 1 ] < lo[ 1 ] || P[ k + 1 ] > hi[ 1 ] || P[ k + 2 ] < lo[ 2 ] || P[ k + 2 ] > hi[ 2 ] ) ) sum ++;
      } else { S[ top ++ ] = 2 * i + 1; S[ top ++ ] = 2 * i + 2; }
    }
    return sum;
  }

  // the way to the nearest point, squared, when it is less than m; else m
  near( x, y, z, m ) {
    const { B, P, first, from } = this;
    let i = 0, top = 0, hit = - 1;
    this.hit = - 1;
    {
      const a = Math.max( B[ 0 ] - x, 0, x - B[ 3 ] ), b = Math.max( B[ 1 ] - y, 0, y - B[ 4 ] ), c = Math.max( B[ 2 ] - z, 0, z - B[ 5 ] );
      if ( ! ( a * a + b * b + c * c < m ) || ! this.n ) return m;
    }
    for ( ;; ) {
      if ( i >= first ) {
        for ( let k = from[ i - first ] * 3, end = from[ i - first + 1 ] * 3; k < end; k += 3 ) {
          const dx = P[ k ] - x, dy = P[ k + 1 ] - y, dz = P[ k + 2 ] - z, d = dx * dx + dy * dy + dz * dz;
          if ( d < m ) { m = d; hit = k; }
        }
      } else {
        const l = 2 * i + 1, p = l * 6, q = p + 6;
        const a = Math.max( B[ p ] - x, 0, x - B[ p + 3 ] ), b = Math.max( B[ p + 1 ] - y, 0, y - B[ p + 4 ] ), c = Math.max( B[ p + 2 ] - z, 0, z - B[ p + 5 ] ), u = a * a + b * b + c * c;
        const e = Math.max( B[ q ] - x, 0, x - B[ q + 3 ] ), f = Math.max( B[ q + 1 ] - y, 0, y - B[ q + 4 ] ), g = Math.max( B[ q + 2 ] - z, 0, z - B[ q + 5 ] ), v = e * e + f * f + g * g;
        if ( u <= v ) {
          if ( v < m ) { S[ top ] = l + 1; D[ top ++ ] = v; }
          if ( u < m ) { i = l; continue; }
        } else {
          if ( u < m ) { S[ top ] = l; D[ top ++ ] = u; }
          if ( v < m ) { i = l + 1; continue; }
        }
      }
      do { if ( ! top ) { this.hit = hit; return m; } i = S[ -- top ]; } while ( D[ top ] >= m );
    }
  }

  // the same among the points in the box lo to hi alone, and (take: a mark for each point, in the tree's order) the marked ones
  nearIn( x, y, z, m, lo, hi, take = null ) {
    const { B, P, first, from } = this, l0 = lo[ 0 ], l1 = lo[ 1 ], l2 = lo[ 2 ], h0 = hi[ 0 ], h1 = hi[ 1 ], h2 = hi[ 2 ];
    this.hit = - 1;
    {
      const a = Math.max( B[ 0 ] - x, 0, x - B[ 3 ] ), b = Math.max( B[ 1 ] - y, 0, y - B[ 4 ] ), c = Math.max( B[ 2 ] - z, 0, z - B[ 5 ] );
      if ( ! ( a * a + b * b + c * c < m ) || ! this.n ) return m;
    }
    let top = 1, hit = - 1;
    S[ 0 ] = 0; D[ 0 ] = 0;
    while ( top ) {
      const i = S[ -- top ];
      if ( D[ top ] >= m ) continue;
      if ( i >= first ) {
        for ( let j = from[ i - first ], end = from[ i - first + 1 ]; j < end; j ++ ) {
          const k = j * 3, px = P[ k ], py = P[ k + 1 ], pz = P[ k + 2 ], dx = px - x, dy = py - y, dz = pz - z, d = dx * dx + dy * dy + dz * dz;
          if ( d < m && ! ( px < l0 || px > h0 || py < l1 || py > h1 || pz < l2 || pz > h2 ) && ( ! take || take[ j ] ) ) { m = d; hit = k; }
        }
        continue;
      }
      const l = 2 * i + 1, p = l * 6, q = p + 6;
      let u = Infinity, v = Infinity;
      if ( ! ( B[ p ] > h0 || B[ p + 3 ] < l0 || B[ p + 1 ] > h1 || B[ p + 4 ] < l1 || B[ p + 2 ] > h2 || B[ p + 5 ] < l2 ) ) { const a = Math.max( B[ p ] - x, 0, x - B[ p + 3 ] ), b = Math.max( B[ p + 1 ] - y, 0, y - B[ p + 4 ] ), c = Math.max( B[ p + 2 ] - z, 0, z - B[ p + 5 ] ); u = a * a + b * b + c * c; }
      if ( ! ( B[ q ] > h0 || B[ q + 3 ] < l0 || B[ q + 1 ] > h1 || B[ q + 4 ] < l1 || B[ q + 2 ] > h2 || B[ q + 5 ] < l2 ) ) { const a = Math.max( B[ q ] - x, 0, x - B[ q + 3 ] ), b = Math.max( B[ q + 1 ] - y, 0, y - B[ q + 4 ] ), c = Math.max( B[ q + 2 ] - z, 0, z - B[ q + 5 ] ); v = a * a + b * b + c * c; }
      // (the nearer one is looked into first)
      if ( u <= v ) { if ( v < m ) { S[ top ] = l + 1; D[ top ++ ] = v; } if ( u < m ) { S[ top ] = l; D[ top ++ ] = u; } }
      else { if ( u < m ) { S[ top ] = l; D[ top ++ ] = u; } if ( v < m ) { S[ top ] = l + 1; D[ top ++ ] = v; } }
    }
    this.hit = hit;
    return m;
  }
}

// a shape's tree, made when it is first asked for. rest: its points at rest (a Play bends the shape's own)
const trees = new WeakMap();
export function treeOf( geometry, rest ) {
  let t = trees.get( geometry );
  if ( ! t ) trees.set( geometry, t = new PointTree( rest ) );
  return t;
}
