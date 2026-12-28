// The squares of the screen that the ink outlines' pass is drawn on (2026-12-23, speed; used by edge-ink.js).
//
// The pass ran on every pixel of the picture: the pixel and a ring of eight reads round it, also where nothing
// but background is near; with the body seen whole that is three quarters of the screen and more than half of
// all the pass's reads. A pixel takes ink only when one of its reads meets a part, and a read is at most the
// heavy line's reach away. So the pass is drawn on the squares of a grid that lie within that reach of a part
// on screen, of the box round its points as they are now, and on no other: every pixel left out is one the
// pass threw away. The picture is the same to the pixel.
//
// Nothing here knows three or the page (so it can be tried on its own, tests/ink_mask.mjs): begin() for a
// frame, box() for every part drawn into the off-screen picture, end() for the squares as triangles.

// the twelve edges of a box, as pairs of its corners (corner i: bit 0 = x, 1 = y, 2 = z at the far end)
const EDGES = [ 0, 1, 2, 3, 4, 5, 6, 7, 0, 2, 1, 3, 4, 6, 5, 7, 0, 4, 1, 5, 2, 6, 3, 7 ];
// its six faces (x near, x far, y near, y far, z near, z far): the corners of each in turn, the same way
// round for all six when seen from outside the box
const FACES = [ 0, 4, 6, 2, 1, 3, 7, 5, 0, 1, 5, 4, 2, 6, 7, 3, 0, 2, 3, 1, 4, 5, 7, 6 ];
// and for each of the twelve edges, in the order of EDGES, the two faces it lies between
const SIDES = [ 2, 4, 3, 4, 2, 5, 3, 5, 0, 4, 1, 4, 0, 5, 1, 5, 0, 2, 1, 2, 0, 3, 1, 3 ];
// a face smaller than this on screen (twice its area, pixels) counts as seen on edge
const FLAT = 1e-2;
// a corner counts as in front of the eye from this far on (clip w, the distance along the view)
const FRONT = 1e-5;
const BIG = 1e9;

export class InkMask {

  constructor() {
    this.cols = 0; this.rows = 0; this.w = 0; this.h = 0; this.T = 16; this.reach = 0;
    this.rowD = null;   // per row: + 1 where a run of squares starts, - 1 after its end (parts taken row by row)
    this.boxD = null;   // the same in both directions at once (parts taken as their whole rectangle)
    this.acc = null;    // boxD summed down the rows so far, per column
    this.lo = null; this.hi = null;   // per row: the left and right end of the part in hand
    this.pos = null;    // the triangles: x, y, 0 per corner
    this.cx = new Float64Array( 8 ); this.cy = new Float64Array( 8 ); this.cw = new Float64Array( 8 );
    this.sx = new Float64Array( 8 ); this.sy = new Float64Array( 8 ); this.fa = new Float64Array( 6 );
    // A part is taken row by row only where that leaves out more than this many pixels of the rectangle
    // round it (a large part seen at a slant: 64 squares of 16). Any other part takes its rectangle,
    // which costs four additions. Measured with every part on (906), in ten views: all but a hundredth
    // of what row by row saves for every part, at half the work.
    this.worth = 16384;
    this.on = 0; this.all = 0;
  }

  // a new frame. w, h: the picture's size in device pixels; T: the side of a square; reach: how far from a
  // part's box (pixels) a pixel can still take ink
  begin( w, h, T, reach ) {
    const cols = Math.ceil( w / T ), rows = Math.ceil( h / T );
    if ( cols !== this.cols || rows !== this.rows ) {
      this.cols = cols; this.rows = rows;
      this.rowD = new Int16Array( rows * ( cols + 1 ) );
      this.boxD = new Int16Array( ( rows + 1 ) * ( cols + 1 ) );
      this.acc = new Int32Array( cols + 1 );
      this.lo = new Float64Array( rows ); this.hi = new Float64Array( rows );
    } else { this.rowD.fill( 0 ); this.boxD.fill( 0 ); }
    this.w = w; this.h = h; this.T = T; this.reach = reach;
  }

  // every square that the rectangle x0..x1, y0..y1 (pixels, the reach not yet added) touches
  _rect( x0, x1, y0, y1 ) {
    const T = this.T, reach = this.reach, cols = this.cols, rows = this.rows;
    if ( ! ( x1 + reach >= 0 && y1 + reach >= 0 && x0 - reach < this.w && y0 - reach < this.h ) ) return;
    const r0 = Math.max( 0, Math.floor( ( y0 - reach ) / T ) ), r1 = Math.min( rows - 1, Math.floor( ( y1 + reach ) / T ) );
    const c0 = Math.max( 0, Math.floor( ( x0 - reach ) / T ) ), c1 = Math.min( cols - 1, Math.floor( ( x1 + reach ) / T ) );
    const D = this.boxD, n = cols + 1;
    D[ r0 * n + c0 ] ++; D[ r0 * n + c1 + 1 ] --; D[ ( r1 + 1 ) * n + c0 ] --; D[ ( r1 + 1 ) * n + c1 + 1 ] ++;
  }

  // One part. e: the sixteen numbers of projection x view x the part's own place (column by column, as
  // three keeps them); b: the box round its points, [ min x, y, z, max x, y, z ], from the k-th number on.
  box( e, b, k = 0 ) {
    const cx = this.cx, cy = this.cy, cw = this.cw, sx = this.sx, sy = this.sy, w = this.w, h = this.h;
    // the eight corners before the division: the first one, and what each side of the box adds
    const bx = b[ k ], by = b[ k + 1 ], bz = b[ k + 2 ], dx = b[ k + 3 ] - bx, dy = b[ k + 4 ] - by, dz = b[ k + 5 ] - bz;
    const X0 = e[ 0 ] * bx + e[ 4 ] * by + e[ 8 ] * bz + e[ 12 ], Y0 = e[ 1 ] * bx + e[ 5 ] * by + e[ 9 ] * bz + e[ 13 ], W0 = e[ 3 ] * bx + e[ 7 ] * by + e[ 11 ] * bz + e[ 15 ];
    const Xx = e[ 0 ] * dx, Yx = e[ 1 ] * dx, Wx = e[ 3 ] * dx, Xy = e[ 4 ] * dy, Yy = e[ 5 ] * dy, Wy = e[ 7 ] * dy, Xz = e[ 8 ] * dz, Yz = e[ 9 ] * dz, Wz = e[ 11 ] * dz;
    let front = 0;
    for ( let i = 0; i < 8; i ++ ) {
      let x = X0, y = Y0, q = W0;
      if ( i & 1 ) { x += Xx; y += Yx; q += Wx; }
      if ( i & 2 ) { x += Xy; y += Yy; q += Wy; }
      if ( i & 4 ) { x += Xz; y += Yz; q += Wz; }
      cx[ i ] = x; cy[ i ] = y; cw[ i ] = q;
      if ( q > FRONT ) front ++;
    }
    if ( front === 0 ) return;                    // all of it behind the eye: not in the picture
    let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity;
    if ( front < 8 ) {
      // It reaches beside or behind the eye. What is in front of the eye lies between the corners in
      // front and the points where its edges pass the eye's plane (those fall far outside the screen):
      // the rectangle round them all.
      const take = ( x, y, q ) => {
        const X = Math.max( - BIG, Math.min( BIG, ( x / q * 0.5 + 0.5 ) * w ) ), Y = Math.max( - BIG, Math.min( BIG, ( y / q * 0.5 + 0.5 ) * h ) );
        if ( X < x0 ) x0 = X; if ( X > x1 ) x1 = X; if ( Y < y0 ) y0 = Y; if ( Y > y1 ) y1 = Y;
      };
      for ( let i = 0; i < 8; i ++ ) if ( cw[ i ] > FRONT ) take( cx[ i ], cy[ i ], cw[ i ] );
      for ( let k = 0; k < 24; k += 2 ) {
        const i = EDGES[ k ], j = EDGES[ k + 1 ];
        if ( ( cw[ i ] > FRONT ) === ( cw[ j ] > FRONT ) ) continue;
        const t = ( cw[ i ] - FRONT ) / ( cw[ i ] - cw[ j ] );
        take( cx[ i ] + t * ( cx[ j ] - cx[ i ] ), cy[ i ] + t * ( cy[ j ] - cy[ i ] ), FRONT );
      }
      this._rect( x0, x1, y0, y1 );
      return;
    }
    for ( let i = 0; i < 8; i ++ ) {
      const X = ( cx[ i ] / cw[ i ] * 0.5 + 0.5 ) * w, Y = ( cy[ i ] / cw[ i ] * 0.5 + 0.5 ) * h;
      sx[ i ] = X; sy[ i ] = Y;
      if ( X < x0 ) x0 = X; if ( X > x1 ) x1 = X;
      if ( Y < y0 ) y0 = Y; if ( Y > y1 ) y1 = Y;
    }
    const T = this.T, reach = this.reach, cols = this.cols, rows = this.rows;
    if ( ! ( x1 + reach >= 0 && y1 + reach >= 0 && x0 - reach < w && y0 - reach < h ) ) return;
    const r0 = Math.max( 0, Math.floor( ( y0 - reach ) / T ) ), r1 = Math.min( rows - 1, Math.floor( ( y1 + reach ) / T ) );
    const c0 = Math.max( 0, Math.floor( ( x0 - reach ) / T ) ), c1 = Math.min( cols - 1, Math.floor( ( x1 + reach ) / T ) );
    let byRow = r1 - r0 >= 2 && c1 - c0 >= 2;
    const fa = this.fa;
    if ( byRow ) {
      // The six faces on screen: twice the area of each, with the sign of the way round its corners
      // run there (from its two diagonals). Every point inside the outline lies under one face turned
      // to the eye and one turned away, so the outline's area is a quarter of the six sizes added up.
      let sum = 0;
      for ( let f = 0, k = 0; f < 6; f ++, k += 4 ) {
        const i = FACES[ k ], j = FACES[ k + 1 ], m = FACES[ k + 2 ], o = FACES[ k + 3 ];
        const v = ( sx[ m ] - sx[ i ] ) * ( sy[ o ] - sy[ j ] ) - ( sy[ m ] - sy[ i ] ) * ( sx[ o ] - sx[ j ] );
        fa[ f ] = v; sum += v < 0 ? - v : v;
      }
      byRow = ( x1 - x0 ) * ( y1 - y0 ) - sum / 4 > this.worth;
    }
    if ( ! byRow ) {
      // a small part, or one that all but fills its rectangle: every square the rectangle touches
      const D = this.boxD, n = cols + 1;
      D[ r0 * n + c0 ] ++; D[ r0 * n + c1 + 1 ] --; D[ ( r1 + 1 ) * n + c0 ] --; D[ ( r1 + 1 ) * n + c1 + 1 ] ++;
      return;
    }
    // A large one seen at a slant, row by row: from the left end to the right end of the box's outline
    // on screen within the row, so it does not take its whole rectangle. The outline is made of the
    // edges that lie between a face turned to the eye and one turned away (the way round tells which);
    // each is laid over the rows it passes, and a row's ends are the outermost of what the edges left
    // there. An edge of a face seen on edge is laid too: every edge lies within the outline, so one
    // more never takes a square away. (A row here is the row of squares and the reach above and below.)
    const lo = this.lo, hi = this.hi;
    for ( let r = r0; r <= r1; r ++ ) { lo[ r ] = Infinity; hi[ r ] = - Infinity; }
    for ( let k = 0; k < 24; k += 2 ) {
      const fA = fa[ SIDES[ k ] ], fB = fa[ SIDES[ k + 1 ] ];
      if ( ( fA > FLAT && fB > FLAT ) || ( fA < - FLAT && fB < - FLAT ) ) continue;
      let i = EDGES[ k ], j = EDGES[ k + 1 ];
      if ( sy[ i ] > sy[ j ] ) { const t = i; i = j; j = t; }
      const ax = sx[ i ], ay = sy[ i ], bX = sx[ j ], bY = sy[ j ], s = bY - ay > 1e-9 ? ( bX - ax ) / ( bY - ay ) : 0;
      // the rows whose band (r * T - reach .. ( r + 1 ) * T + reach) the edge passes
      const ra = Math.max( r0, Math.floor( ( ay - reach ) / T ) ), rb = Math.min( r1, Math.floor( ( bY + reach ) / T ) );
      for ( let r = ra; r <= rb; r ++ ) {
        const ya = r * T - reach, yb = ( r + 1 ) * T + reach;
        if ( bY < ya || ay > yb ) continue;
        const p = ay < ya ? ax + s * ( ya - ay ) : ax, q = bY > yb ? bX - s * ( bY - yb ) : bX;
        if ( p < q ) { if ( p < lo[ r ] ) lo[ r ] = p; if ( q > hi[ r ] ) hi[ r ] = q; }
        else { if ( q < lo[ r ] ) lo[ r ] = q; if ( p > hi[ r ] ) hi[ r ] = p; }
      }
    }
    const D = this.rowD, n = cols + 1;
    for ( let r = r0; r <= r1; r ++ ) {
      if ( hi[ r ] < lo[ r ] ) continue;
      const a = Math.max( 0, Math.floor( ( lo[ r ] - reach ) / T ) ), c = Math.min( cols - 1, Math.floor( ( hi[ r ] + reach ) / T ) );
      if ( c >= a ) { D[ r * n + a ] ++; D[ r * n + c + 1 ] --; }
    }
  }

  // The frame's squares, as runs along each row, two triangles a run: this.pos holds them (x, y, 0 per
  // corner, - 1 to 1 across the picture); returns how many of its numbers are used. this.on of this.all
  // squares are taken.
  end() {
    const cols = this.cols, rows = this.rows, T = this.T, w = this.w, h = this.h, n = cols + 1;
    const cap = rows * ( ( cols + 1 ) >> 1 ) * 18;
    if ( ! this.pos || this.pos.length < cap ) this.pos = new Float32Array( cap );
    const P = this.pos, rowD = this.rowD, boxD = this.boxD, acc = this.acc;
    acc.fill( 0 );
    let used = 0, on = 0;
    for ( let r = 0; r < rows; r ++ ) {
      const ya = r * T / h * 2 - 1, yb = Math.min( 1, ( r + 1 ) * T / h * 2 - 1 ), o = r * n;
      let inRow = 0, inBox = 0, from = - 1;
      for ( let c = 0; c <= cols; c ++ ) {
        acc[ c ] += boxD[ o + c ];
        inBox += acc[ c ]; inRow += rowD[ o + c ];
        const taken = c < cols && inRow + inBox > 0;
        if ( taken ) { if ( from < 0 ) from = c; continue; }
        if ( from < 0 ) continue;
        on += c - from;
        const xa = from * T / w * 2 - 1, xb = Math.min( 1, c * T / w * 2 - 1 );
        P[ used ] = xa; P[ used + 1 ] = ya; P[ used + 3 ] = xb; P[ used + 4 ] = ya; P[ used + 6 ] = xb; P[ used + 7 ] = yb;
        P[ used + 9 ] = xa; P[ used + 10 ] = ya; P[ used + 12 ] = xb; P[ used + 13 ] = yb; P[ used + 15 ] = xa; P[ used + 16 ] = yb;
        used += 18;
        from = - 1;
      }
    }
    this.on = on; this.all = cols * rows;
    return used;
  }
}
