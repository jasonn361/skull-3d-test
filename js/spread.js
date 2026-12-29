// "Spread apart", the solid model behind it: each part as a block of small cubes (a voxel
// solid), a count of how far two parts lie inside each other, and the search for the places the
// parts take around a selected part. No drawing here, and nothing of the page: the viewer hands
// in points and gets offsets back, and the self-test's cases call the same functions with
// made-up shapes.
//
// All lengths are metres, in the model's own space. Every solid lies on one shared lattice of
// cubes with side VOX, so the cube ( i, j, k ) covers [ i VOX, ( i + 1 ) VOX ) along x, and so on.

export const LOCAL_FROM = 80; // parts in a world above which a plan looks only at the parts near the selected one (aside)
const LOCAL_MIN = 0.12; // m: the least reach of that neighbourhood
const MERGE_TRIES = 400; // the most pairs of pieces the piece-joining tries in a large world (aside)
const GAP_PTS = 600; // cubes of each part compared in apartness (perf: 1500 x 1500 took 0.3 s a pair)
const VOX = 0.002;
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

// A solid made ahead and stored as runs (the region's spread file, `solids`): the same record as
// buildSolid gives. d: { lo, n, min, max, runs: "<3 x length + value, base 36> ..." }, h: the side.
// With it a spread is the same at every level of detail, whatever triangles are drawn.
export function solidFromRuns( d, h ) {
  const lo = d.lo, n = d.n, nx = n[ 0 ], nxy = nx * n[ 1 ], size = nxy * n[ 2 ], g = new Uint8Array( size );
  let at = 0, m = 0, filled = 0;
  for ( const t of d.runs.split( ' ' ) ) {
    const x = parseInt( t, 36 ), s = x % 3, l = ( x - s ) / 3;
    if ( s ) { g.fill( s, at, at + l ); filled += l; if ( s === 1 ) m += l; }
    at += l;
  }
  if ( at !== size ) return null;
  const pts = new Float32Array( m * 3 ), cells = new Int32Array( filled );
  let w = 0, k = 0, cx = 0, cy = 0, cz = 0;
  for ( let q = 0; q < size; q ++ ) {
    if ( ! g[ q ] ) continue;
    cells[ k ++ ] = q;
    if ( g[ q ] !== 1 ) continue;
    const iz = Math.floor( q / nxy ), r = q - iz * nxy, iy = Math.floor( r / nx ), ix = r - iy * nx;
    const x = ( lo[ 0 ] + ix + 0.5 ) * h, y = ( lo[ 1 ] + iy + 0.5 ) * h, z = ( lo[ 2 ] + iz + 0.5 ) * h;
    pts[ w ++ ] = x; pts[ w ++ ] = y; pts[ w ++ ] = z;
    cx += x; cy += y; cz += z;
  }
  return { h, lo, n, solid: g, cells, pts, m, min: d.min, max: d.max, c: m ? [ cx / m, cy / m, cz / m ] : [ 0, 0, 0 ], stride: Math.max( 1, Math.ceil( m / THIN ) ) };
}

// A part's solid from its shape as the page has it: the stored one ( { runs, lo, n, min, max, h } ) or a mesh ( { pos, index } ).
export const solidOfShape = ( s ) => ( s.runs ? solidFromRuns( s, s.h ) : buildSolid( s.pos, s.index ) );

// The number of A's first surface cube (they run from low z to high) that, with oz added, lies at layer z or above: only
// those between two layers of B are asked about in overlap and into.
function fromLayer( A, inv, oz, z ) {
  const p = A.pts; let a = 0, b = A.m;
  while ( a < b ) { const k = ( a + b ) >> 1; if ( Math.floor( p[ 3 * k + 2 ] * inv + oz ) < z ) a = k + 1; else b = k; }
  return a;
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
  const d = 3 * stride, e = 3 * fromLayer( A, inv, oz, nz );
  for ( let i = d * Math.ceil( fromLayer( A, inv, oz, 0 ) / stride ); i < e; i += d ) {
    const ix = Math.floor( p[ i ] * inv + ox );
    if ( ix < 0 || ix >= nx ) continue;
    const iy = Math.floor( p[ i + 1 ] * inv + oy );
    if ( iy < 0 || iy >= ny ) continue;
    const iz = Math.floor( p[ i + 2 ] * inv + oz );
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
  // (every eighth cube first, then the ones between: where they are in each other at all it is mostly one patch, found
  // sooner so; the answer is the same)
  const one = 3 * stride, st = 8 * one, i0 = one * Math.ceil( fromLayer( A, inv, oz, 0 ) / stride ), e = 3 * fromLayer( A, inv, oz, nz );
  for ( let turn = 0; turn < 8; turn ++ ) for ( let i = i0 + turn * one; i < e; i += st ) {
    const ix = Math.floor( p[ i ] * inv + ox );
    if ( ix < 0 || ix >= nx ) continue;
    const iy = Math.floor( p[ i + 1 ] * inv + oy );
    if ( iy < 0 || iy >= ny ) continue;
    const iz = Math.floor( p[ i + 2 ] * inv + oz );
    const s = g[ ix + nx * ( iy + ny * iz ) ];
    if ( s && ( ++ c > stopAll || ( s === 2 && ++ d > stopDeep ) ) ) return true;
  }
  return false;
}

// Adds to acc ( x, y, z, count; in cubes ) the cubes of X that lie within three cubes of a cube
// of Y along x, y or z: the side of X that faces Y.
const PROBE = [ [ 0, 0, 0 ] ];
for ( let s = 1; s <= 3; s ++ ) for ( let k = 0; k < 3; k ++ ) for ( const d of [ - s, s ] ) { const o = [ 0, 0, 0 ]; o[ k ] = d; PROBE.push( o ); }
export function facingSum( X, Y, acc ) {
  const nx = X.n[ 0 ], nxy = nx * X.n[ 1 ], mx = Y.n[ 0 ], my = Y.n[ 1 ], mz = Y.n[ 2 ], g = Y.solid;
  const dx = X.lo[ 0 ] - Y.lo[ 0 ], dy = X.lo[ 1 ] - Y.lo[ 1 ], dz = X.lo[ 2 ] - Y.lo[ 2 ];
  if ( dx > mx + 3 || dx + X.n[ 0 ] < - 3 || dy > my + 3 || dy + X.n[ 1 ] < - 3 || dz > mz + 3 || dz + X.n[ 2 ] < - 3 ) return;
  const cells = X.cells;
  for ( let i = 0; i < cells.length; i ++ ) {
    const q = cells[ i ], iz = Math.floor( q / nxy ), r = q - iz * nxy, iy = Math.floor( r / nx ), ix = r - iy * nx;
    const jx = ix + dx, jy = iy + dy, jz = iz + dz;
    if ( jx < - 3 || jx >= mx + 3 || jy < - 3 || jy >= my + 3 || jz < - 3 || jz >= mz + 3 ) continue;
    for ( let p = 0; p < PROBE.length; p ++ ) {
      const o = PROBE[ p ], a = jx + o[ 0 ], b = jy + o[ 1 ], c = jz + o[ 2 ];
      if ( a < 0 || a >= mx || b < 0 || b >= my || c < 0 || c >= mz || ! g[ a + mx * ( b + my * c ) ] ) continue;
      acc[ 0 ] += X.lo[ 0 ] + ix; acc[ 1 ] += X.lo[ 1 ] + iy; acc[ 2 ] += X.lo[ 2 ] + iz; acc[ 3 ] ++;
      break;
    }
  }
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

// in a view of several layers (rule front) a part is asked for its solid only when its box (the model's) comes this
// near to what is asked about: a solid may reach a cube beyond that box, and two parts touch up to a cube apart
const LAX = 0.01;
const EYES_KEPT = 8; // the plans made for that many eyes before this one stay (_planFor)
// two boxes ( { min, max } ) no further apart than d along any axis
const nearBoxes = ( A, B, d ) => ! ( A.min[ 0 ] > B.max[ 0 ] + d || B.min[ 0 ] > A.max[ 0 ] + d || A.min[ 1 ] > B.max[ 1 ] + d || B.min[ 1 ] > A.max[ 1 ] + d || A.min[ 2 ] > B.max[ 2 ] + d || B.min[ 2 ] > A.max[ 2 ] + d );

// ---- the rules ----------------------------------------------------------------------------
// gap: how far a part that touches the selected one leaves it: gapK x the half diagonal of the
//   smaller of the two boxes, between gapMin and gapMax.
// rail: how far the selected part may slide along its way out: railK x its half diagonal,
//   between railMin and railMax; railClear more is opened in front of it; a rail shorter than
//   railShort is not offered. railStep: the step of every sweep. railKeep: when the way out
//   comes out shorter than this share of its full length, what stops it is sent further along
//   it (the last push).
// tolAbs, tolRel, tolCap: two parts collide when either has more surface cubes in the other
//   than it has at home + tolAbs + the smaller of tolRel x that number and tolCap; counted
//   twice, in any cube of the other and in the cubes inside it (see into()).
// Every part gets a way out. The page compares the cube's 26 directions by the work of clearing
//   them: the weight of the units that stand in the rail's length (they are moved aside along
//   the way, as one block) times how far they must go, plus beyond x the weight of the units
//   that stand further on (they hide the part), less viewK for a direction turned towards one
//   of the usual views and outK for an outward one. The best `tries` are worked out in turn
//   until one gives a rail. A way out given in the data is taken first, whatever stands in it.
// hide0, hide1, wide: how enclosed a part is (see hidden): above hide0 the parts around it
//   leave it by a wider gap, growing evenly to wide x the gap at hide1 and above; around it are
//   then, besides the parts that touch it, its walls: the parts that at least the share `wall`
//   of its lines meet first. look: about how many surface cubes are asked for that.
// mid: a centre nearer than this to the midline is on it. scan: about how many surface cubes
//   of the selected part are asked while directions are compared.
// radius: the selected part pushes what lies within radK x its half diagonal of its surface
//   (between radMin and radMax): a part that touches it by the whole gap, a part further off by
//   less, evenly down to nothing at the radius.
// popClear: a part that sits in a socket (a way out and a base in the data) comes out along its
//   way until none of it is in its base any more, and this much further.
export const RULES = { even: 0, clear: 0, gapK: 0.5, gapMin: 0.004, gapMax: 0.010, railK: 1.2, railMin: 0.010, railMax: 0.024, railClear: 0.002, railShort: 0.006, railStep: 0.002, railKeep: 0.6,
  tolAbs: 2, tolRel: 0.1, tolCap: 4, mid: 0.001, scan: 400,
  beyond: 0.25, viewK: 0.03, outK: 0.02, tries: 4, hide0: 0.8, hide1: 0.95, wide: 3, wall: 0.03, look: 240,
  radK: 0.15, radMin: 0.002, radMax: 0.006, popClear: 0.002,
  // popOut: a region may have every selected part come out on its first rail at once, this far
  // at most (0: only a part in its socket does, as far as takes it out of its base)
  popOut: 0,
  // aside: 1: the selected part stays and the others go aside, each on its own line away from
  // it, until none covers it from where the camera looks (see aside); the figures below are its own
  aside: 0, seeCell: 0.003, seeEdge: 0.004, seeLeft: 0.02, seeStep: 0.004, seeTurn: 1, seeThrough: 8, seePush: 1.5, seeAgain: 0.15, seeGroup: 0.7, seeRow: 12, seeFurther: 0.02, seeGapK: 0.4, seeGapMin: 0.006, seeGapMax: 0.028,
  // seeSweep: on the way from home a part may have this many more of its cubes inside the selected
  // part than at home (a tooth drawn out of its socket brushes the wall cube by cube) before it
  // counts as passing through it (see SpreadWorld.sweeps)
  seeSweep: 6,
  // seeRowCone: the members of a selected base leave it within this cosine (about 20 degrees) of their way out
  seeRowCone: 0.94,
  // seePieces: 1: what hangs together goes as one piece where it can (see aside, _pieces); 0: the older joining of units by pairs
  seePieces: 1, seeLead: 0.85,
  // seeHang: in a view of several regions, what touches nothing (the hyoid, the coccyx, a floating
  // rib) hangs on the part nearest to it, no further than this, and goes along with it (see hanging)
  seeHang: 0.02,
  // seeFar: a part of another region this far from the selected part or further only goes along
  // with what it hangs on, as long as it does not cover the selected part (see aside, idle)
  seeFar: 0.2,
  // still: 1 in the file of a region that lies round the trunk (ribcage, spine): what its parts hang on goes far when
  // it all goes, so the calmer plans of _aside are made there on its own too, and for its soft layers
  // calmTouch, calmLeft: in the still plan (see _aside) the parts that touch the selected one stay as long as they
  // hide less than this share of it all together, and those that do not touch it as long as they hide less than
  // calmLeft more; calmHold: with one that could only leave far away. calmPart, calmFar, showOver: what a part that
  // goes, the way (squared, in these metres) and all of the selected part hidden count against a plan, an open joint
  // being 1; calmFew, calmGood: a plan that counts no more than this is taken without asking for the next one
  // showMost, showSoft: how far a part may go to uncover the selected one (see _unhide), a bone or a soft part;
  // showTries: how many places are looked at for that
  still: 0, calmTouch: 0.25, calmLeft: 0.08, calmPart: 0.5, calmFar: 0.028, calmHold: 0.35, calmFew: 20, calmGood: 80,
  showMost: 0.1, showSoft: 0.4, showOver: 2500, showTries: 160, calmLoose: 10,
  // front: 1: a view of several layers as one world: only what stands in front of the selected part goes aside (see
  // _front); the figures below are its own. frontOpen: before that, the selected part's region opens up around it:
  // how far a part goes at most (0: not at all), frontReach: the distance at which it has gone about two thirds of that,
  // frontOn: how much farther a bone goes at most to stand in no bone nearer to the selected part; frontAlong: a
  // neighbouring region whose bones the opened ones would stand in by this many cubes or more goes along with them,
  // whole (0: none does, see _alongSteps): the way of one of these bones, or their mean where they differ from it by
  // more than the share frontOne of it, and up to frontSide beside that; with it every region that hangs on it, no
  // further off than frontBeside; frontInto: how many times a cube of theirs in the selected part itself counts there;
  // frontOnward, frontOnMore: how far a bone in the way goes on along its own line at most, times its shortest way aside,
  // and a length more; frontGive: how far a bone goes at most to come out of another one it would be left in;
  // frontSlim: a soft part with fewer cubes inside than this share of its surface is slim (see _front, the rail).
  // frontEdge: the edge around the selected part that is kept clear too;
  // frontTol: a part that hides less than this share of it (edge and all) does not count; frontVeil: a part that lies over
  // more than this share of its own picture goes aside, too, however thin the two are, until it lies over no more than
  // frontVeilLeft of it; frontSoft: a soft part
  // (with its set) stays where it hides less than this share of the selected part's own picture; frontHard: so does
  // a bone (with its group) before a soft part, times the root of how many times larger than that part it is in the
  // picture: a bone takes along what lies on it, so the edge of one over the end of a muscle is no reason to move it
  // (before a bone or a tooth every bone in front goes: the jaw off the root of a tooth); frontLeft: what all that
  // stays may hide together; frontMost: how far a part may go; frontOwn: how much a
  // way off a part's own line counts (0: the shortest way out), for a part whose middle is at least frontOff of the
  // selected part's half width off its middle; frontPiece: what one piece more counts (metres of way), frontJoin: how
  // near two parts' boxes are that may go as one piece; frontLift, frontLiftHard: how far a soft part, a rigid piece
  // may come towards the eye (a soft part only where that sets it free, see liftAt), the latter in steps of frontLiftStep; frontHang: the most bones that follow a piece they
  // hang on (a limb does, half a body does not; 0: none do); frontTries: the ways tried for a rigid piece; frontPerLift, frontPerPart, frontPerBad: what a metre
  // towards the eye, a bone taken along and a piece left standing in a bone count (metres of way)
  front: 0, frontOpen: 0, frontReach: 0.09, frontOn: 0.04, frontAlong: 250, frontOne: 0.5, frontSide: 0.024, frontBeside: 0.012, frontInto: 4, frontSlim: 0.1, frontOnward: 2.5, frontOnMore: 0.01, frontGive: 0.024, frontEdge: 0.003, frontTol: 0.003, frontVeil: 0.15, frontVeilLeft: 0.05, frontSoft: 0.01, frontHard: 0.05, frontLeft: 0.1, frontMost: 0.6, frontOwn: 0.6, frontOff: 0.25, frontPiece: 0.06, frontJoin: 0.006, frontLift: 0.03, frontLiftHard: 0.06, frontLiftStep: 0.006,
  frontHang: 40, frontTries: 6, frontPerLift: 0.5, frontPerPart: 0.003, frontPerBad: 0.1 };

const sub = ( a, b ) => [ a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] ];
const mix = ( a, b, t ) => [ a[ 0 ] + ( b[ 0 ] - a[ 0 ] ) * t, a[ 1 ] + ( b[ 1 ] - a[ 1 ] ) * t, a[ 2 ] + ( b[ 2 ] - a[ 2 ] ) * t ];
const plus3 = ( a, b ) => [ a[ 0 ] + b[ 0 ], a[ 1 ] + b[ 1 ], a[ 2 ] + b[ 2 ] ];
const mul = ( a, k ) => [ a[ 0 ] * k, a[ 1 ] * k, a[ 2 ] * k ];
const dot = ( a, b ) => a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ];
const cross = ( a, b ) => [ a[ 1 ] * b[ 2 ] - a[ 2 ] * b[ 1 ], a[ 2 ] * b[ 0 ] - a[ 0 ] * b[ 2 ], a[ 0 ] * b[ 1 ] - a[ 1 ] * b[ 0 ] ];
const len = ( a ) => Math.sqrt( dot( a, a ) );
const unit = ( a ) => { const l = len( a ); return l > 1e-12 ? mul( a, 1 / l ) : null; };
const clamp = ( x, a, b ) => Math.min( b, Math.max( a, x ) );
const still = ( a ) => a[ 0 ] === 0 && a[ 1 ] === 0 && a[ 2 ] === 0;
const same = ( a, b ) => a[ 0 ] === b[ 0 ] && a[ 1 ] === b[ 1 ] && a[ 2 ] === b[ 2 ];
// Two costs that differ by less than this are even, and the first one is taken. (Seen from the front, a part in the middle
// of the body can go with the left side or with the right one, and both cost the same but for the last digit. Safari and
// Chrome end a sum with another digit there: the linea alba went to the right in the one, to the left in the other.)
const EVEN = 1e-9, costs = ( a, b ) => ( Math.abs( a - b ) > EVEN ? a - b : 0 );
// runs the steps of a generator (see _aside) to the end; its value
const run = ( g ) => { for ( ;; ) { const r = g.next(); if ( r.done ) return r.value; } };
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
//     out: { id: [ x, y, z ] },                              a part's own way out (a direction)
//     rules: { gapMax: 0.03, ... },                          the region's own values of RULES
//     soft: [ id, ... ],                                     the soft parts (muscles, ligaments, nerves, vessels) of
//                                                            a view of several layers (rule front)
//     riders: [ { id, c, min, max, on: id } ],               parts that lie on others and go where those go (the
//                                                            sheets of joint cartilage, js/riders.js): no parts of
//                                                            the world, but for the one a spread is around (around)
//     homes: [ { parts: [ id, ... ], rules, side, midline } ] }  a view of several regions: the parts of
//                                                            each, with that region's own rules, side and
//                                                            midline (js/joined.js joinSpread)
//   Without it every part is its own unit, a way out is looked for by trying directions, and
//   there is no symmetry rule.
// solidOf( id ): the part's solid (see buildSolid), or null when it has no shape yet.
// world.shown( id ), world.shownKey(): set by the viewer for a view of several layers (rule front): whether the part is
//   drawn now, and a number that changes whenever that changes for any part (null: every part counts).
// up: the direction taken when nothing else gives one.
// eyes: the directions from the region towards the camera in its usual views ( [ [ x, y, z ] ] ;
//   the data's `views` come first); with a midline their mirror images count too.
export class SpreadWorld {
  constructor( parts, data, solidOf, up = [ 0, 1, 0 ], eyes = [] ) {
    this.parts = new Map( parts.map( ( p ) => [ p.id, { id: p.id, c: p.c.slice(), min: p.min.slice(), max: p.max.slice(), R: 0.5 * len( sub( p.max, p.min ) ) } ] ) );
    this.solidOf = solidOf;
    this.up = up;
    data = data || {};
    // the region's own lengths (data.rules: any of RULES, e.g. a limb's longer gaps and rails);
    // what it does not give is read from RULES as it stands (the self-test changes RULES)
    const overOf = ( rules ) => { const o = rules && typeof rules === 'object' ? Object.fromEntries( Object.entries( rules ).filter( ( [ k, x ] ) => k in RULES && typeof x === 'number' && isFinite( x ) ) ) : null; return o && Object.keys( o ).length ? o : null; };
    const rulesWith = ( over ) => ( over ? Object.assign( Object.create( RULES ), over ) : RULES );
    this.over = overOf( data.rules );
    this.R = rulesWith( this.over );
    const lo = [ Infinity, Infinity, Infinity ], hi = [ - Infinity, - Infinity, - Infinity ];
    for ( const p of this.parts.values() ) for ( let k = 0; k < 3; k ++ ) { lo[ k ] = Math.min( lo[ k ], p.min[ k ] ); hi[ k ] = Math.max( hi[ k ], p.max[ k ] ); }
    this.min = lo; this.max = hi;
    this.mc = mix( lo, hi, 0.5 );
    this.groups = ( data.groups || [] ).map( ( g ) => ( { base: g.base, members: ( g.members || [] ).filter( ( k ) => this.parts.has( k ) ) } ) ).filter( ( g ) => this.parts.has( g.base ) && g.members.length );
    this.groupOf = new Map();
    // sets of parts that always go as one piece (data.units: a toe's bones with their metatarsal);
    // without the selected part, what is left of a set goes in the pieces that still hang together
    this.sets = ( Array.isArray( data.units ) ? data.units : [] ).map( ( u ) => ( Array.isArray( u ) ? u : [] ).filter( ( k ) => this.parts.has( k ) ) ).filter( ( u ) => u.length > 1 );
    for ( const g of this.groups ) for ( const k of [ g.base, ...g.members ] ) this.groupOf.set( k, g );
    this.soft = new Set( ( Array.isArray( data.soft ) ? data.soft : [] ).filter( ( k ) => this.parts.has( k ) ) );
    this.out = new Map();
    for ( const k of Object.keys( data.out || {} ) ) { const u = Array.isArray( data.out[ k ] ) && unit( data.out[ k ] ); if ( u && this.parts.has( k ) ) this.out.set( k, u ); }
    const ax = data.midline ? [ 'x', 'y', 'z' ].indexOf( data.midline.axis ) : - 1;
    this.mid = ax >= 0 ? { axis: ax, at: + data.midline.at || 0 } : null;
    // one half of a body: its mirror image stands beyond the plane `side` (drawn, but no part of
    // the region), so no part crosses it while spread (see crosses)
    const sideOf = ( side, mc ) => { const sx = side ? [ 'x', 'y', 'z' ].indexOf( side.axis ) : - 1, at = side ? + side.at || 0 : 0; return sx >= 0 ? { axis: sx, at, s: mc[ sx ] < at ? 1 : - 1 } : null; }; // (s: the way towards the plane)
    // The homes: the regions the parts come from. A region on its own is one home. In a view of several
    // regions (person, 2026-12-22: "the spread is broken if there are multiple regions toggled on") every
    // part keeps what its own region says: how far things go around it (rules), whether it has a mirror
    // image (midline) or a drawn one beyond the side plane (side), and the region's own width (outer).
    // Joined into one description, the arm's side plane held back every part of the body, and a skull part
    // was spread by the arm's long distances.
    this.homes = []; this._homeOf = new Map();
    for ( const d of Array.isArray( data.homes ) ? data.homes : [] ) {
      const mine = ( d.parts || [] ).filter( ( k ) => this.parts.has( k ) && ! this._homeOf.has( k ) );
      if ( ! mine.length ) continue;
      const a = [ Infinity, Infinity, Infinity ], b = [ - Infinity, - Infinity, - Infinity ];
      for ( const k of mine ) { const p = this.parts.get( k ); for ( let i = 0; i < 3; i ++ ) { a[ i ] = Math.min( a[ i ], p.min[ i ] ); b[ i ] = Math.max( b[ i ], p.max[ i ] ); } }
      const h = { R: rulesWith( overOf( d.rules ) ), min: a, max: b, side: sideOf( d.side, mix( a, b, 0.5 ) ), mid: !! this.mid && !! d.midline };
      this.homes.push( h );
      for ( const k of mine ) this._homeOf.set( k, h );
    }
    const whole = { R: this.R, min: lo, max: hi, side: sideOf( data.side, this.mc ), mid: !! this.mid };
    if ( ! this.homes.length ) this.homes.push( whole );
    for ( const k of this.parts.keys() ) if ( ! this._homeOf.has( k ) ) this._homeOf.set( k, this.homes.length > 1 ? { ...whole, side: null } : this.homes[ 0 ] );
    this.side = this.homes.length === 1 ? this.homes[ 0 ].side : null; // (plan's own reading of it; else by part: crosses)
    // a limb drawn on one side only beside a region with two: the way round the left rib is not the mirror image
    // of the way round the right one, where the arm is (see plannedSteps)
    this.many = this.homes.length > 1 || this.homes[ 0 ].R.still > 0; // (what stands in nobody's way stays: several regions, or a region that asks for it, see _aside)
    this.oneSided = this.homes.length > 1 && this.homes.some( ( h ) => ! h.mid );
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
    this.eyes = [];
    for ( const e of [ ...( Array.isArray( data.views ) ? data.views : [] ), ...( eyes || [] ) ] ) {
      const u = Array.isArray( e ) && unit( e );
      if ( ! u ) continue;
      this.eyes.push( u );
      if ( this.mid && u[ this.mid.axis ] !== 0 ) this.eyes.push( this.mirror( u ) );
    }
    this._solid = new Map();
    this._plans = new Map();
    this._more = null;       // planFrom's answer made elsewhere (see take): { key, answer }
    this._shelf = new Map(); // key -> [ sel, plan ]: the plans of the part spread around, for the eyes before this one (_planFor)
    this.sel = null;         // that part (the viewer tells)
    this._views = new Map(); // what a part shows to an eye (see _seen)
    this.eye = null; this._eyeKey = '';
    this.shown = null; this.shownKey = null;
    this._hidden = new Map();
    this._walls = new Map();
    this._all = null;
    this._home = new Map();
    this._near = new Map();
    this._con = new Map();
    this._hits = new Map(); // which two parts run into each other where (see hits)
    this._gap = new Map();
    this._hanging = null;
    this._scene = null;
    this.riders = new Map( ( Array.isArray( data.riders ) ? data.riders : [] ).map( ( r ) => [ r.id, r ] ) );
    this._around = new Map();
  }

  // The world for a spread around the part id: this one, or when id is one of the riders, the same with that one in it
  // as a soft part of its bone's region. It has its own plans and lists (kept, for the next time), the solids are shared.
  around( id ) {
    const r = this.riders.get( id );
    if ( ! r ) return this;
    let W = this._around.get( id );
    if ( W ) return W;
    W = Object.create( this );
    W.whole = this;
    W.parts = new Map( this.parts ).set( id, { id, c: r.c.slice(), min: r.min.slice(), max: r.max.slice(), R: 0.5 * len( sub( r.max, r.min ) ) } );
    W.soft = new Set( this.soft ).add( id );
    W._homeOf = new Map( this._homeOf ).set( id, this._homeOf.get( r.on ) );
    for ( const k of [ '_plans', '_shelf', '_views', '_hidden', '_walls', '_home', '_near', '_con', '_hits', '_gap' ] ) W[ k ] = new Map();
    W._all = W._hanging = W._scene = null;
    W.riders = new Map(); // (it is the world around this one)
    this._around.set( id, W );
    return W;
  }

  // the region the part comes from (see homes), and the rules that hold around it
  homeOf( id ) { return this._homeOf.get( id ); }
  rulesOf( id ) { const h = this._homeOf.get( id ); return h ? h.R : this.R; }

  // How far (metres) the parts ids, moved by v, reach beyond the side plane of their region, more
  // than they do at home (0: not at all, or no plane).
  crosses( ids, v ) {
    let o = 0;
    for ( const k of ids ) {
      const sd = this._homeOf.get( k ).side;
      if ( ! sd || ! ( v[ sd.axis ] * sd.s > 0 ) ) continue;
      const p = this.parts.get( k ), edge = sd.s > 0 ? p.max[ sd.axis ] : - p.min[ sd.axis ], lim = Math.max( edge, sd.s * sd.at );
      o = Math.max( o, edge + sd.s * v[ sd.axis ] - lim );
    }
    return o > 0.0005 ? o : 0;
  }

  // dir without its share towards the side plane of the parts ids (when one of them has one; null:
  // nothing left)
  flatSide( dir, ids ) {
    let sd = null;
    for ( const k of ids ) if ( ( sd = this._homeOf.get( k ).side ) ) break;
    if ( ! sd || ! ( dir[ sd.axis ] * sd.s > 0 ) ) return dir;
    const d = dir.slice();
    d[ sd.axis ] = 0;
    return unit( d );
  }

  // how far the part id, standing at offset o, may go along dir before it crosses the side plane
  sideRoom( id, o, dir ) {
    const sd = this._homeOf.get( id ).side;
    if ( ! sd || ! ( dir[ sd.axis ] * sd.s > 1e-9 ) ) return Infinity;
    const p = this.parts.get( id ), edge = sd.s > 0 ? p.max[ sd.axis ] : - p.min[ sd.axis ], lim = Math.max( edge, sd.s * sd.at );
    return Math.max( 0, ( lim - edge - sd.s * o[ sd.axis ] ) / ( sd.s * dir[ sd.axis ] ) );
  }

  onMid( id ) { return !! this.mid && Math.abs( this.parts.get( id ).c[ this.mid.axis ] - this.mid.at ) <= this.R.mid; }

  // a vector mirrored in the midline (point: a place, not a direction)
  mirror( v, point = false ) {
    const o = v.slice(), a = this.mid.axis;
    o[ a ] = point ? 2 * this.mid.at - o[ a ] : - o[ a ];
    return o;
  }

  solid( id ) {
    let s = this._solid.get( id );
    if ( s === undefined ) { s = this.solidOf( id ) || null; if ( s ) { this._solid.set( id, s ); this._plans.clear(); this._shelf.clear(); this._hidden.clear(); this._hits.clear(); this._all = null; } }
    return s || null;
  }

  // The plan around sel, kept: worked out once (see plan) and handed out again as long as the
  // rules have not changed. The viewer makes them ahead, one at a time (unplanned), so that a
  // selection finds its spread ready.
  planned( sel ) { return run( this.plannedSteps( sel ) ); }

  // (shownKey: a view of several layers plans for the parts that are drawn, see _front; the viewer counts their changes)
  _planKey( eyeKey = this._eyeKey ) { return JSON.stringify( RULES ) + JSON.stringify( this.over || null ) + ( this.R.aside > 0 || this.R.front > 0 ? eyeKey : '' ) + ( this.shownKey ? '|' + this.shownKey() : '' ); }

  // A plan around sel made elsewhere (js/spread_worker.js: the same parts, solids and rules) for the question this world
  // stands at, key: kept like one made here. more: planFrom's answer to the question more (see more). False when this world
  // stands at another question by now.
  take( sel, key, plan, more = null, answer = null ) {
    if ( key !== this._planKey() ) return false;
    this._planFor( key );
    this._plans.set( sel, plan );
    this._more = more && answer ? { key: this._moreKey( sel, more ), answer } : null;
    return true;
  }

  // The plans go with their key. Those of the part spread around (sel, set by the viewer) stay for the last few eyes: a view
  // turned there and back, or the buttons Front, Back, Front, are planned once each.
  _planFor( key ) {
    if ( this._plansKey === key ) return;
    const p = this._plans.get( this.sel ), was = this._shelf.get( key );
    if ( p ) { this._shelf.delete( this._plansKey ); this._shelf.set( this._plansKey, [ this.sel, p ] ); }
    for ( const k of this._shelf.keys() ) { if ( this._shelf.size <= EYES_KEPT ) break; this._shelf.delete( k ); }
    this._plans = new Map( was ? [ was ] : [] );
    this._hidden.clear(); this._hits.clear(); this._plansKey = key;
  }

  // the plan around sel is kept already (planned hands it out at once)
  ready( sel ) { const key = this._planKey(); return this._plansKey === key ? this._plans.has( sel ) : this._shelf.get( key )?.[ 0 ] === sel; }

  // planned as steps (see _aside); its value is the plan
  *plannedSteps( sel ) {
    this._planFor( this._planKey() );
    const kept = this._plans; // (another eye may be asked about before these steps have ended)
    let p = kept.get( sel );
    if ( ! p && this.R.front > 0 ) {
      // (a view of several layers: made for this very eye, with the solids it needs; kept until another solid is made)
      p = yield* this._front( sel, this.eye || this.eyes[ 0 ] || [ 0, 0, 1 ] );
      if ( this.solid( sel ) ) kept.set( sel, p );
    } else if ( ! p && this.R.aside > 0 ) {
      // (a mirrored pair: one side is worked out, the other is its mirror image)
      const tw = ! this.oneSided && this.twin.get( sel ), other = tw && this.solid( tw ) && this.parts.get( sel ).c[ this.mid.axis ] < this.mid.at;
      const eye = this.eye || this.eyes[ 0 ] || [ 0, 0, 1 ], out = this.outer( sel );
      // (in a view of several regions a plan is made for what this eye sees alone, what stands in its way and what
      // does not: the other side's is right only from the mirror of it)
      const both = ! out && ( ! this.many || ! this.mid || Math.abs( eye[ this.mid.axis ] ) < 1e-6 );
      p = other ? this.mirrorPlan( yield* this._aside( tw, both ? eye : this.mirror( eye ) ) ) : yield* this._aside( sel, eye );
      if ( this.solid( sel ) && ! this.missing().length ) { kept.set( sel, p ); if ( tw && this.solid( tw ) && both ) kept.set( tw, this.mirrorPlan( p ) ); }
    } else if ( ! p ) {
      // A mirrored pair spreads as mirror images of each other: both sides are worked out on
      // their own (the small differences of the two meshes can send their neighbours different
      // ways), and the side whose spread moves its neighbours further (the one that shows more)
      // is kept; the other side takes it in the mirror. (The inferior nasal conchae: one side
      // moved its maxilla 30 mm outwards, the other only 22 mm forwards, towards the eye.)
      const tw = this.twin.get( sel );
      if ( tw && ! this._pairing ) {
        this._pairing = true;
        let a, b;
        try { a = this.plan( sel ); b = this.plan( tw ); } finally { this._pairing = false; }
        const far = ( P ) => { let n = 0; for ( const [ k, x ] of P.to ) if ( k !== P.sel ) n += len( x ); return n; };
        const fa = far( a ), fb = far( b );
        const keepA = fa > fb + 1e-6 || ( Math.abs( fa - fb ) <= 1e-6 && this.parts.get( sel ).c[ this.mid.axis ] >= this.mid.at );
        p = keepA ? a : this.mirrorPlan( b );
        if ( this.solid( tw ) && ! this.missing().length ) kept.set( tw, keepA ? this.mirrorPlan( a ) : b );
      } else p = this.plan( sel );
      if ( this.solid( sel ) && ! this.missing().length ) kept.set( sel, p );
    }
    return p;
  }

  // Where the camera looks from (a direction from the model to the eye, model space), in steps of
  // about ten degrees: the plans of aside are made for it. True when that is a new direction.
  // (with several regions, and round the trunk, little goes and a rib may stand far in front of the selected part,
  // where a few degrees are centimetres: there the plan is made for the very direction, within two degrees)
  look( dir ) {
    const e = this.eyeOf( dir );
    if ( ! e || e === this.eye ) return false;
    this.eye = e; this._eyeKey = this._keyOf( e );
    return true;
  }
  // The eye a plan for that direction is made for; `from` itself where it is no other one.
  eyeOf( dir, from = this.eye ) {
    const u = dir && unit( dir );
    if ( ! u ) return from;
    if ( this.many || this.R.front > 0 ) {
      if ( from && dot( u, from ) > 0.9994 ) return from;
      if ( this.mid && Math.abs( u[ this.mid.axis ] ) < 0.035 ) u[ this.mid.axis ] = 0;
      // (several layers: to the four digits of its key. A view's last digits hang on how many pictures the flight there took,
      // and 1e-15 was enough for another plan now and then: the same view gives the same spread)
      return unit( this.R.front > 0 ? u.map( ( x ) => Math.round( x * 1e4 ) / 1e4 ) : u );
    }
    const q = unit( u.map( ( x ) => Math.round( x * 5 ) / 5 ) );
    return from && this._keyOf( q ) === this._keyOf( from ) ? from : q;
  }
  _keyOf( eye ) { return eye.map( ( x ) => x.toFixed( this.many || this.R.front > 0 ? 4 : 2 ) ).join(); }

  // What the parts ids show to the eye e: their surface cubes on a grid square to e, for every
  // square the depth of the cube nearest to the eye. axes: the grid's two directions; c: its squares.
  _seen( ids, e, axes, c = this.R.seeCell ) {
    const key = ids.join() + '|' + e.map( ( x ) => x.toFixed( 4 ) ).join() + '|' + c;
    let r = this._views.get( key );
    if ( r ) return r;
    const m = new Map(), [ u, w ] = axes;
    for ( const k of ids ) {
      const A = this.solid( k );
      if ( ! A ) continue;
      for ( let i = 0, n = A.m * 3, p = A.pts; i < n; i += 3 ) {
        const x = p[ i ], y = p[ i + 1 ], z = p[ i + 2 ];
        const q = ( Math.round( ( x * u[ 0 ] + y * u[ 1 ] + z * u[ 2 ] ) / c ) + 4096 ) * 8192 + Math.round( ( x * w[ 0 ] + y * w[ 1 ] + z * w[ 2 ] ) / c ) + 4096;
        const d = x * e[ 0 ] + y * e[ 1 ] + z * e[ 2 ], was = m.get( q );
        if ( was === undefined || d > was ) m.set( q, d );
      }
    }
    r = { n: m.size, q: Int32Array.from( m.keys() ), d: Float32Array.from( m.values() ), m };
    if ( this._views.size > 600 ) this._views.clear();
    this._views.set( key, r );
    return r;
  }

  // the two ways along the part's length (its points' main axis); none for a part about as wide
  longWays( id ) {
    const A = this.solid( id ), m = [ 0, 0, 0, 0, 0, 0 ];
    if ( ! A || A.m < 4 ) return [];
    for ( let i = 0, p = A.pts; i < A.m * 3; i += 3 ) {
      const x = p[ i ] - A.c[ 0 ], y = p[ i + 1 ] - A.c[ 1 ], z = p[ i + 2 ] - A.c[ 2 ];
      m[ 0 ] += x * x; m[ 1 ] += x * y; m[ 2 ] += x * z; m[ 3 ] += y * y; m[ 4 ] += y * z; m[ 5 ] += z * z;
    }
    let d = [ 0.3, 0.9, 0.2 ];
    for ( let i = 0; i < 40; i ++ ) d = unit( [ m[ 0 ] * d[ 0 ] + m[ 1 ] * d[ 1 ] + m[ 2 ] * d[ 2 ], m[ 1 ] * d[ 0 ] + m[ 3 ] * d[ 1 ] + m[ 4 ] * d[ 2 ], m[ 2 ] * d[ 0 ] + m[ 4 ] * d[ 1 ] + m[ 5 ] * d[ 2 ] ] ) || d;
    const along = m[ 0 ] * d[ 0 ] * d[ 0 ] + m[ 3 ] * d[ 1 ] * d[ 1 ] + m[ 5 ] * d[ 2 ] * d[ 2 ] + 2 * ( m[ 1 ] * d[ 0 ] * d[ 1 ] + m[ 2 ] * d[ 0 ] * d[ 2 ] + m[ 4 ] * d[ 1 ] * d[ 2 ] );
    return along > 0.5 * ( m[ 0 ] + m[ 3 ] + m[ 5 ] ) ? [ d, mul( d, - 1 ) ] : [];
  }

  // a part of a pair that stands on the outside of its region, not near the midline
  outer( id ) { const m = this.mid, h = this._homeOf.get( id ); return !! m && Math.abs( this.parts.get( id ).c[ m.axis ] - m.at ) > 0.2 * ( h.max[ m.axis ] - h.min[ m.axis ] ); }

  // the two directions of the grid square to the eye e
  _axes( e ) { const u = unit( cross( Math.abs( dot( e, this.up ) ) > 0.95 ? [ 1, 0, 0 ] : this.up, e ) ); return [ u, cross( e, u ) ]; }

  // The share (0 to 1) of what the part sel shows to the eye that other parts cover, as they
  // stand (pos: id -> offset; skip( id ): a part that is not drawn).
  covered( sel, dir, pos, skip ) { return run( this.coveredSteps( sel, dir, pos, skip ) ); }

  // covered as steps, one for each part looked at; its value is the share
  *coveredSteps( sel, dir, pos, skip = () => false ) {
    // (several layers: squares that fit the part, as the plan measures with (_front). A small ligament is a few squares
    // of 3 mm, and what only stands beside it was counted as covering half of it: all moved again at a turn, for nothing.)
    const e = unit( dir ), axes = this._axes( e ), c = this.R.front > 0 ? Math.min( this.R.seeCell, Math.max( 0.0015, this.parts.get( sel ).R / 14 ) ) : this.R.seeCell;
    const zero = [ 0, 0, 0 ], own = this._seen( [ sel ], e, axes, c ), over = new Set(), at = pos.get( sel ) || zero;
    // (a view of several layers: a part whose box, where it stands, is beside the selected part's picture or behind
    // it is not asked for its solid)
    let lax = null;
    if ( this.R.front > 0 ) {
      const span = ( p, o, ax ) => { let lo = Infinity, hi = - Infinity; for ( let n = 0; n < 8; n ++ ) { const d = ( ( n & 1 ? p.max[ 0 ] : p.min[ 0 ] ) + o[ 0 ] ) * ax[ 0 ] + ( ( n & 2 ? p.max[ 1 ] : p.min[ 1 ] ) + o[ 1 ] ) * ax[ 1 ] + ( ( n & 4 ? p.max[ 2 ] : p.min[ 2 ] ) + o[ 2 ] ) * ax[ 2 ]; if ( d < lo ) lo = d; if ( d > hi ) hi = d; } return [ lo, hi ]; };
      const S = this.parts.get( sel ), su = span( S, zero, axes[ 0 ] ), sw = span( S, zero, axes[ 1 ] ), sd = span( S, zero, e ), pad = 2 * this.R.seeCell;
      lax = ( k, v ) => { const p = this.parts.get( k ), a = span( p, v, axes[ 0 ] ), b = span( p, v, axes[ 1 ] ); return a[ 1 ] < su[ 0 ] - pad || a[ 0 ] > su[ 1 ] + pad || b[ 1 ] < sw[ 0 ] - pad || b[ 0 ] > sw[ 1 ] + pad || span( p, v, e )[ 1 ] < sd[ 0 ] - pad; };
    }
    for ( const k of this.parts.keys() ) {
      if ( k === sel || skip( k ) ) continue;
      if ( lax && lax( k, sub( pos.get( k ) || zero, at ) ) ) continue;
      const v = sub( pos.get( k ) || zero, at ), P = this._seen( [ k ], e, axes, c ), by = Math.round( dot( v, axes[ 0 ] ) / c ) * 8192 + Math.round( dot( v, axes[ 1 ] ) / c ), dd = dot( v, e );
      const thin = []; let n = 0; // (what lies over it by less than two cubes counts where a part does so with frontVeil of it: that one goes aside, see _front)
      for ( let i = 0; i < P.n; i ++ ) { const d = own.m.get( P.q[ i ] + by ), up = P.d[ i ] + dd - d; if ( up > 2 * VOX ) { over.add( P.q[ i ] + by ); n ++; } else if ( up > 0 ) thin.push( P.q[ i ] + by ); }
      if ( this.R.front > 0 && n + thin.length > this.R.frontVeil * own.n ) for ( const q of thin ) over.add( q );
      yield;
    }
    return own.n ? over.size / own.n : 0;
  }

  // The regions that go along when the region home opens up (rule frontAlong). Its bones would end in theirs, the
  // thigh bone in the hip bone, the ribs in the shoulder blade: such a region goes too, whole, the way of the opened
  // bone that leaves the least of them in each other. Where their ways differ too much for that (the ribs, up and down
  // along the spine) it takes their mean. Then a little to the side, where that leaves less: the collar bone lies
  // across two ribs that go two ways. It goes where that halves what stands in each other at least. What hangs on it
  // goes the same way, the spine on the pelvis, the chest on the spine, the arm on the chest: beyond the region that
  // opens the body stays whole, and what goes keeps out of the selected part, bone or not (that counts frontInto times).
  // opened: the bones of the region that opens; O( k ): where a part stands by now; keep: the selected part with its own
  // members; here( k ): whether a part is drawn; aside( k ): whether it hides the selected part from where it stands. Such
  // a bone goes aside from there anyway and takes no region along, unless the bone it runs into goes aside, too
  // (goesToo( k ): also one that hides only a sliver, where the slivers together are too much): the two would go one way
  // and stay in each other, the thigh bone in the hip bone. As steps (see _front); the value: Map region -> way, and
  // plan.along tells what was found: of, on: a bone of the region and of the one it hangs on, cubes, left: in each other
  // before and after.
  *_alongSteps( home, opened, O, keep, here, aside, goesToo, plan ) {
    const R = this.R, self = this, zero = [ 0, 0, 0 ], goes = new Map(), others = this.homes.filter( ( H ) => H !== home ), bones = new Map( others.map( ( H ) => [ H, [] ] ) );
    for ( const k of this.parts.keys() ) if ( ! this.soft.has( k ) && here( k ) ) bones.get( this.homeOf( k ) )?.push( k );
    const times = new Map( keep.map( ( k ) => [ k, R.frontInto ] ) ), known = new Map(), leaves = ( k ) => { let x = known.get( k ); if ( x === undefined ) known.set( k, ( x = aside( k ) ) ); return x; };
    let mark = now();
    const due = () => now() - mark > 3;
    // the pairs of a part of ours and a bone of the regions list that can meet while these go by anything from lo to hi
    const pairsOf = function* ( list, lo, hi ) {
      const out = [], theirs = list.flatMap( ( H ) => bones.get( H ) );
      for ( const a of [ ...keep, ...opened ] ) {
        const P = self.parts.get( a ), o = O( a );
        for ( const b of theirs ) { const Q = self.parts.get( b ); let apart = false; for ( let x = 0; x < 3 && ! apart; x ++ ) apart = P.min[ x ] + o[ x ] > Q.max[ x ] + hi[ x ] + LAX || Q.min[ x ] + lo[ x ] > P.max[ x ] + o[ x ] + LAX; if ( ! apart ) out.push( [ a, b ] ); }
        if ( due() ) { yield; mark = now(); }
      }
      return out;
    };
    // how much of them stands in each other when the regions go by v, and in which of our parts (counted up to most)
    const crossing = function* ( pairs, v, most = Infinity ) {
      let n = 0; const by = new Map();
      for ( const [ a, b ] of pairs ) {
        if ( due() ) { yield; mark = now(); }
        const x = self.inside( a, O( a ), b, v ) * ( times.get( a ) || 1 );
        if ( x <= 0 || ( ! times.has( a ) && leaves( a ) && ! leaves( b ) && ! ( yield* goesToo( b ) ) ) ) continue;
        n += x; by.set( a, ( by.get( a ) || 0 ) + x );
        if ( n > most ) break;
      }
      return { n, by };
    };
    // the way that leaves the least: of the ways given, and then to the side of the best of them
    const search = function* ( list, ways ) {
      let best = { n: Infinity, v: zero }, pairs = yield* pairsOf( list, ...[ Math.min, Math.max ].map( ( f ) => zero.map( ( _, x ) => f( ...ways.map( ( v ) => v[ x ] ) ) ) ) );
      const better = function* ( v ) { const { n } = yield* crossing( pairs, v, best.n ), is = n < best.n || ( n === best.n && len( v ) < len( best.v ) ); if ( is ) best = { n, v }; return is; };
      for ( const v of ways.filter( ( q, i ) => ways.findIndex( ( x ) => same( x, q ) ) === i ) ) yield* better( v );
      const from = best.v, most = 0.2 * R.frontAlong;
      if ( best.n > most ) pairs = yield* pairsOf( list, ...[ - R.frontSide, R.frontSide ].map( ( d ) => from.map( ( x ) => x + d ) ) );
      for ( const step of [ 0.012, 0.006 ] ) for ( let round = 0, on = true; on && round < 4 && best.n > most; round ++ ) {
        const p = best.v; on = false;
        for ( let i = 0; i < 6; i ++ ) { const v = p.slice(); v[ i >> 1 ] += i & 1 ? - step : step; if ( len( sub( v, from ) ) <= R.frontSide + 1e-9 && ( yield* better( v ) ) ) on = true; }
      }
      return best;
    };
    const pushed = [], body = new Map(); // body: region -> [ the pushed region it goes with, the one it hangs on ]
    for ( const H of others ) { const x = yield* crossing( yield* pairsOf( [ H ], zero, zero ), zero ); if ( x.n >= R.frontAlong ) { pushed.push( { H, ...x } ); body.set( H, [ H, null ] ); } }
    for ( const [ H, [ P ] ] of body ) for ( const X of others ) if ( ! body.has( X ) && ( yield* this._besideSteps( H, X ) ) ) body.set( X, [ P, H ] );
    for ( const { H, n, by } of pushed ) {
      const list = [ ...body.keys() ].filter( ( X ) => body.get( X )[ 0 ] === H );
      let mean = zero, dev = 0;
      for ( const [ a, x ] of by ) mean = plus3( mean, mul( O( a ), x / n ) );
      for ( const [ a, x ] of by ) dev += x / n * len( sub( O( a ), mean ) );
      const best = yield* search( list, dev <= R.frontOne * len( mean ) ? [ ...by.keys() ].map( O ) : [ mean ] ), go = best.n <= 0.5 * n;
      plan.along.push( { of: bones.get( H )[ 0 ], cubes: n, left: go ? best.n : n, v: go ? best.v : null } );
      if ( ! go ) continue;
      for ( const X of list ) { goes.set( X, best.v ); if ( X !== H ) plan.along.push( { of: bones.get( X )[ 0 ], on: bones.get( body.get( X )[ 1 ] )[ 0 ], v: best.v } ); }
    }
    return goes;
  }

  // how many of their cubes two parts have in each other, moved by oa and ob, beyond those at home
  inside( a, oa, b, ob ) {
    if ( ! this.hits( a, oa, b, ob ) ) return 0;
    const A = this.solid( a ), B = this.solid( b ), r = sub( oa, ob );
    return Math.max( overlap( A, B, ...r ) - overlap( A, B ), overlap( B, A, ...mul( r, - 1 ) ) - overlap( B, A ) );
  }

  // whether two regions hang together at home: a bone of the one no further than frontBeside from a bone of the other
  *_besideSteps( H, X ) {
    const all = ( this._beside ||= new Map() ), at = this.homes.indexOf( H ) < this.homes.indexOf( X ) ? [ H, X ] : [ X, H ], key = at.map( ( q ) => this.homes.indexOf( q ) ).join();
    if ( all.has( key ) ) return all.get( key );
    const lim = this.R.frontBeside, [ p, q ] = at.map( ( h ) => [ ...this.parts.keys() ].filter( ( k ) => ! this.soft.has( k ) && this.homeOf( k ) === h ) );
    let is = false;
    for ( const a of p ) { for ( const b of q ) { if ( ! nearBoxes( this.parts.get( a ), this.parts.get( b ), lim + LAX ) ) continue; is = this.apartness( a, b, lim ) < lim; yield; if ( is ) break; } if ( is ) break; }
    all.set( key, is );
    return is;
  }

  // ---- a view of several layers: only what stands in front goes aside (rule front) -------------------
  // (Person, 2026-12-22, of the whole body with every layer on: "The spread was never correct", "all regions should
  // spread correctly when everything is all toggled on". Until then such a view spread one kind of parts at a time,
  // the others drawn see-through: a picked bone moved the bones of its region under a haze of muscles, a picked
  // muscle sent the muscles of its region flying one by one.)
  // Bones, teeth, cartilage, muscles, ligaments, nerves and vessels are one world here (data.soft: the soft ones).
  // The selected part stays. Only what stands in front of it, seen from the eye, goes: sideways in the picture, on
  // its own line away from the selected part where that clears it soon, else the shortest way out, and no further
  // than it has to. What lies together goes as one piece, where that costs less than each going its own way.
  //   - Bones, teeth and cartilage go as rigid pieces. A piece comes towards the eye until it stands in no bone that
  //     stays (frontLiftHard at most), and takes along the bones that would be left hanging in the air (the hand with
  //     the radius; frontHang at most: a limb follows, half a body does not).
  //   - A soft part held more by the bones that go than by those that stay rides with them, and so do the soft parts
  //     held more by what goes than by what stays (a nerve between the arm's muscles).
  //   - The soft parts in the way that did not go with a bone slide aside and come towards the eye a little
  //     (frontLift at most), so that a sheet lies on what it slides over.
  // What stands in front of nothing stays where it is, whatever region or layer it is of. Only shapes, places and
  // the eye are used. A solid is asked for only where a part's box says it may matter, so a pick does not wait
  // for the solids of the whole body.
  // As steps (see _aside): a generator that yields every few milliseconds; its value is the plan.
  *_front( sel, from ) {
    const t0 = now(), self = this, R = this.R, S = this.parts.get( sel ), A = this.solid( sel ), zero = [ 0, 0, 0 ];
    const plan = { sel, to: new Map(), kind: new Map(), units: [], rails: [], boxed: true, way: null, hidden: 0, wide: 1, stops: [], pushes: [], left: [], rounds: 0, shift: null, pull: 0, aside: true, near: true, front: true, over: 0, pieces: [], went: [], along: [], ms: { near: 0, way: 0, ripple: 0, rails: 0, total: 0 } };
    if ( ! A || ! S ) return plan;
    const e = unit( from || this.eyes[ 0 ] || [ 0, 0, 1 ] ), [ u, w ] = this._axes( e );
    plan.eye = e.slice();
    let mark = now();
    const due = () => now() - mark > 3; // (then: yield, and mark = now())
    const c = clamp( S.R / 14, 0.0015, 0.004 ), K = ( i, j ) => ( i + 8192 ) * 16384 + ( j + 8192 );
    const NDIR = 16, WAYS = Array.from( { length: NDIR }, ( _, n ) => [ Math.cos( 2 * Math.PI * n / NDIR ), Math.sin( 2 * Math.PI * n / NDIR ) ] );
    const isSoft = ( k ) => this.soft.has( k );
    // (a part that is not drawn, hidden or of a layer that is off, stands in nobody's way and holds nothing)
    const here = ( k ) => ! this.shown || this.shown( k );
    // what a part shows to the eye: per cell of the picture its nearest and its farthest depth
    const projs = new Map();
    const proj = ( k ) => {
      let r = projs.get( k );
      if ( r !== undefined ) return r;
      const B = this.solid( k );
      if ( ! B ) { projs.set( k, null ); return null; }
      const m = new Map(), lo = [], hi = [], I = [], J = [];
      for ( let n = 0, p = B.pts, N = B.m * 3; n < N; n += 3 ) {
        const x = p[ n ], y = p[ n + 1 ], z = p[ n + 2 ];
        const i = Math.round( ( x * u[ 0 ] + y * u[ 1 ] + z * u[ 2 ] ) / c ), j = Math.round( ( x * w[ 0 ] + y * w[ 1 ] + z * w[ 2 ] ) / c ), d = x * e[ 0 ] + y * e[ 1 ] + z * e[ 2 ], q = K( i, j ), at = m.get( q );
        if ( at === undefined ) { m.set( q, lo.length ); lo.push( d ); hi.push( d ); I.push( i ); J.push( j ); }
        else { if ( d < lo[ at ] ) lo[ at ] = d; if ( d > hi[ at ] ) hi[ at ] = d; }
      }
      r = { lo, hi, I, J, n: lo.length };
      projs.set( k, r );
      return r;
    };
    // a part's box in the picture (cells) and its nearest depth, from its corners
    const boxes = new Map(), pad = Math.ceil( LAX / c );
    const boxOf = ( k ) => {
      let b = boxes.get( k );
      if ( b ) return b;
      const p = this.parts.get( k );
      let i0 = Infinity, i1 = - Infinity, j0 = Infinity, j1 = - Infinity, d1 = - Infinity;
      for ( let n = 0; n < 8; n ++ ) { const x = [ n & 1 ? p.max[ 0 ] : p.min[ 0 ], n & 2 ? p.max[ 1 ] : p.min[ 1 ], n & 4 ? p.max[ 2 ] : p.min[ 2 ] ], i = dot( x, u ) / c, j = dot( x, w ) / c, d = dot( x, e ); if ( i < i0 ) i0 = i; if ( i > i1 ) i1 = i; if ( j < j0 ) j0 = j; if ( j > j1 ) j1 = j; if ( d > d1 ) d1 = d; }
      boxes.set( k, ( b = { i0: i0 - pad, i1: i1 + pad, j0: j0 - pad, j1: j1 + pad, d1: d1 + LAX } ) ); // (a solid may reach a little beyond the model's box)
      return b;
    };
    // the selected part's picture (own), and the same with an edge around it that is kept clear too (SM)
    const mine0 = proj( sel ), own = new Map(), SM = new Map(), edge = Math.max( 1, Math.round( R.frontEdge / c ) );
    let si0 = Infinity, si1 = - Infinity, sj0 = Infinity, sj1 = - Infinity, sBack = Infinity;
    for ( let n = 0; n < mine0.n; n ++ ) {
      const h = mine0.hi[ n ]; if ( h < sBack ) sBack = h;
      own.set( K( mine0.I[ n ], mine0.J[ n ] ), h );
      for ( let a = - edge; a <= edge; a ++ ) for ( let b = - edge; b <= edge; b ++ ) { const q = K( mine0.I[ n ] + a, mine0.J[ n ] + b ), v = SM.get( q ); if ( v === undefined || h > v ) SM.set( q, h ); }
      si0 = Math.min( si0, mine0.I[ n ] - edge ); si1 = Math.max( si1, mine0.I[ n ] + edge ); sj0 = Math.min( sj0, mine0.J[ n ] - edge ); sj1 = Math.max( sj1, mine0.J[ n ] + edge );
    }
    const sR = 0.5 * Math.hypot( si1 - si0, sj1 - sj0 ), cS = S.c, tol = Math.max( 1, Math.round( R.frontTol * SM.size ) );
    // what always goes together (the data's groups and sets); the selected part's own members stay with it
    const unitOf = new Map(), mine = new Set( [ sel ] );
    for ( const g of this.groups ) { const all = [ g.base, ...g.members ]; if ( g.base === sel ) { for ( const k of all ) mine.add( k ); continue; } const l = all.filter( ( k ) => k !== sel ); if ( l.length > 1 ) for ( const k of l ) if ( ! unitOf.has( k ) ) unitOf.set( k, l ); }
    // (a set without the selected part, a finger round the bone picked in it: the pieces of it that still hang together)
    for ( const s of this.sets ) {
      const left = s.slice(), at = left.indexOf( sel ), pieces = at < 0 ? [ left ] : [];
      if ( at >= 0 ) for ( left.splice( at, 1 ); left.length; ) {
        const l = [ left.shift() ]; pieces.push( l );
        for ( let i = 0; i < l.length; i ++ ) { const n = yield* this._nearSteps( l[ i ] ); for ( const k of left.filter( ( x ) => n.includes( x ) ) ) l.push( ...left.splice( left.indexOf( k ), 1 ) ); }
      }
      for ( const l of pieces ) for ( const k of l ) if ( ! unitOf.has( k ) ) unitOf.set( k, l );
    }
    const idsOf = ( k ) => { let l = unitOf.get( k ); if ( ! l ) unitOf.set( k, ( l = [ k ] ) ); return l; };
    const off = new Map(), O = ( k ) => off.get( k ) || zero;
    const keep = [ ...mine ].filter( ( k ) => here( k ) ); // (the selected part with its own members: nothing that goes may end in them)
    const cellsAt = ( o ) => [ Math.round( dot( o, u ) / c ), Math.round( dot( o, w ) / c ), dot( o, e ) ], cellsOf = ( k ) => cellsAt( O( k ) );
    // how many cells of the part k, moved by ( di, dj ) cells and dd towards the eye, stand in front of the selected part (up to stop)
    const cover = ( k, di, dj, dd, stop = Infinity ) => {
      const b = boxOf( k );
      if ( b.i1 + di < si0 - 1 || b.i0 + di > si1 + 1 || b.j1 + dj < sj0 - 1 || b.j0 + dj > sj1 + 1 || b.d1 + dd < sBack ) return 0;
      const P = proj( k );
      if ( ! P ) return 0;
      let n = 0;
      for ( let x = 0; x < P.n; x ++ ) { const s = SM.get( K( P.I[ x ] + di, P.J[ x ] + dj ) ); if ( s !== undefined && P.hi[ x ] + dd > s + 2 * VOX && ++ n >= stop ) break; }
      return n;
    };
    // how many cells of the selected part's own picture the part k lies over there, however thinly: cover counts from two
    // cubes on, and a membrane on the breastbone, or the vein beside an artery, is nearer to it than that
    const veils = ( k, di, dj, dd ) => {
      const b = boxOf( k );
      if ( b.i1 + di < si0 - 1 || b.i0 + di > si1 + 1 || b.j1 + dj < sj0 - 1 || b.j0 + dj > sj1 + 1 || b.d1 + dd < sBack ) return 0;
      const P = proj( k ); let n = 0;
      if ( P ) for ( let x = 0; x < P.n; x ++ ) { const s = own.get( K( P.I[ x ] + di, P.J[ x ] + dj ) ); if ( s !== undefined && P.hi[ x ] + dd > s ) n ++; }
      return n;
    };
    // (whether k, on its way aside, still hides something of the selected part at the cells to)
    const shuts = ( k, to ) => cover( k, ...to, 1 ) > 0 || veils( k, ...to ) > R.frontVeilLeft * own.size;
    // (how many cells of the selected part's own picture the part k hides, where it stands)
    const hides = ( k ) => { const P = proj( k ), [ di, dj, dd ] = cellsOf( k ); let n = 0; for ( let x = 0; x < P.n; x ++ ) { const s = own.get( K( P.I[ x ] + di, P.J[ x ] + dj ) ); if ( s !== undefined && P.hi[ x ] + dd > s + 2 * VOX ) n ++; } return n; };
    // (and from which share of it on the parts ids go aside; size: the cells of their own pictures; see frontSoft, frontHard)
    const softSel = isSoft( sel ), need = ( ids, size ) => ! ids.some( ( k ) => ! isSoft( k ) ) ? R.frontSoft : softSel ? R.frontHard * Math.sqrt( Math.max( 1, size / own.size ) ) : 0;
    // What stands in front of the selected part and goes aside: unit (its id list) -> cells in front. What hides a sliver
    // stays (see frontSoft, frontHard). All that stays may hide frontLeft of the selected part together; beyond that the
    // largest of them go too.
    const inWay = function* () {
      const front = new Map(); // unit -> [ cells in front, cells of the selected part's own picture it hides, cells of the pictures of its parts that are in front ]
      for ( const k of self.parts.keys() ) {
        if ( mine.has( k ) || ! here( k ) ) continue;
        if ( due() ) { yield; mark = now(); }
        const at = cellsOf( k ), n = cover( k, ...at ), veil = n > tol ? 0 : veils( k, ...at );
        if ( n > tol || veil > R.frontVeil * own.size ) { const ids = idsOf( k ), b = front.get( ids ) || [ 0, 0, 0 ]; b[ 0 ] += Math.max( n, veil ); b[ 1 ] += Math.max( hides( k ), veil ); b[ 2 ] += proj( k ).n; front.set( ids, b ); }
      }
      const blocks = new Map(), slivers = [];
      for ( const [ ids, [ n, n0, size ] ] of front ) {
        if ( n0 >= need( ids, size ) * own.size ) blocks.set( ids, n ); else slivers.push( [ ids, n, n0 ] );
      }
      slivers.sort( ( a, b ) => b[ 2 ] - a[ 2 ] );
      for ( let sum = slivers.reduce( ( a, x ) => a + x[ 2 ], 0 ); slivers.length && sum > R.frontLeft * own.size; ) { const x = slivers.shift(); sum -= x[ 2 ]; blocks.set( x[ 0 ], x[ 1 ] ); }
      return blocks;
    };
    // ---- 0. everything around the selected part opens up (rule frontOpen. Person, 2026-12-23, of the two ways shown
    // to them, this one and "only what is in the way moves": "I think b look better".) Each part of the selected
    // part's own region, with what always goes together with it, goes away from the selected part on its own line,
    // from that part's middle through its own: the farther off it is the farther it goes, frontOpen at most. So the
    // order is kept and every part comes a little apart from its neighbours. The other regions stay where they are.
    // What then still stands in front of the selected part goes aside as below, from where it stands by now.
    const along = new Set(), gave = new Set();
    if ( R.frontOpen > 0 ) {
      const home = this.homeOf( sel ), done = new Set(), opened = [], stepOn = 0.004;
      const inFront = ( ids, o ) => { const a = Math.round( dot( o, u ) / c ), b = Math.round( dot( o, w ) / c ), d = dot( o, e ); let n = 0; for ( const x of ids ) if ( here( x ) ) n += cover( x, a, b, d ); return n; };
      // (how many cells of the selected part's own picture the parts ids lie over at home, however thinly: a sheet of
      // muscle on a bone is before it by less than cover counts, and is seen before it all the same)
      const liesOn = ( ids ) => ids.reduce( ( n, x ) => n + ( here( x ) ? veils( x, 0, 0, 0 ) : 0 ), 0 );
      const mayCover = ( ids ) => inFront( ids, zero ) > tol || liesOn( ids ) > tol, less = [ 0.75, 0.5, 0.25, 0 ]; // (less: the shares of its way a part goes that must not go all of it)
      // (a tooth has its own way out of the jaw, see out: the jaw draws back off it along that way, as far as the tooth
      // can be slid at least, and the other jaw, which the tooth would meet on it, goes ahead of it. Off to the side
      // on its own line the jaw left the tooth in front of its wall)
      const G = this.groupOf.get( sel ), socket = G && G.base !== sel ? this.out.get( sel ) : null, deep = clamp( R.railK * S.R, R.railMin, R.railMax );
      const meets = ( ids ) => { for ( let t = stepOn; t <= deep + 1e-9; t += stepOn ) for ( const x of ids ) if ( ! isSoft( x ) && this.hits( sel, mul( socket, t ), x, zero ) ) return true; return false; };
      for ( const k of this.parts.keys() ) {
        if ( mine.has( k ) || done.has( k ) || this.homeOf( k ) !== home ) continue;
        if ( due() ) { yield; mark = now(); }
        const ids = idsOf( k ); let cu = [ 0, 0, 0 ];
        for ( const x of ids ) { cu = plus3( cu, this.parts.get( x ).c ); done.add( x ); }
        const r = sub( mul( cu, 1 / ids.length ), cS ), d = len( r );
        if ( d < 1e-6 ) continue;
        const way = socket && ( ids.includes( G.base ) ? - 1 : meets( ids ) ? 1 : 0 ), dir = way ? mul( socket, way ) : mul( r, 1 / d ), far = R.frontOpen * ( 1 - Math.exp( - d / R.frontReach ) );
        let o = mul( dir, way ? Math.max( far, deep ) : far );
        const over = this.crosses( ids, o );
        if ( over ) { const sd = home.side; o[ sd.axis ] -= sd.s * over; } // (not over to the body's other half, see crosses)
        // (the opening puts nothing in front of the selected part that is not there at home: such a part, one in the
        // hollow of a deltoid say, goes only as far on its line as it stays out of the way. A part that lies on the
        // selected part, the forehead's muscle on the frontal bone, is before it at home: it opens like the rest, and
        // goes aside below)
        const hard = ids.filter( ( x ) => ! isSoft( x ) && here( x ) ), before = inFront( ids, o ) > tol && ! mayCover( ids );
        if ( before && ! hard.length ) o = less.slice( 0, 3 ).map( ( f ) => mul( o, f ) ).find( ( q ) => inFront( ids, q ) <= tol ) || zero;
        if ( still( o ) ) continue;
        for ( const x of ids ) off.set( x, o );
        opened.push( { ids, hard, d, o, dir, before } );
      }
      // (A part's own line is drawn through its middle. So two bones that lie in each other, the jaws or the small
      // bones inside the face, can be sent into one another, and a part beside a long selected part, a shin bone
      // beside a muscle of the calf, into the selected part itself. Such a one goes on along its line, frontOn at
      // most, to where it stands in nothing it must not stand in; where that does not free it, it goes less far
      // than the opening would send it. A bone must stand in no bone nearer to the selected part than itself; no
      // part, soft or not, in the selected part.
      // A bone goes behind the selected part, too, frontOn at most, where it would come before it or into it: in the
      // picture it opens like the rest. The lumbar vertebrae, sent down along the ligament in front of the spine,
      // meet it where it curves back; going less far they ended in each other. Where nothing keeps it out of the way
      // it goes where it stands in no bone, and aside from there as below.)
      opened.sort( ( a, b ) => a.d - b.d );
      const set = keep.slice(), on = new Map(); // (on: how much farther than the opening sent it a bone has gone)
      const place = function* ( U ) {
        const bones = U.hard.length > 0, inOne = ( o ) => { for ( const a of U.ids ) { if ( ! here( a ) ) continue; for ( const b of isSoft( a ) ? keep : set ) if ( self.hits( a, o, b, O( b ) ) ) return true; } return false; }, hit = inOne( U.o );
        if ( hit || ( bones && U.before ) ) {
          // (a bone goes so much farther as the one it would stand in has gone on, too)
          let most = R.frontOn, to = null; const line = [], back = [], short = less.map( ( f ) => mul( U.o, f ) ), may = ! bones || ( ! U.before && mayCover( U.ids ) );
          for ( const a of hit ? U.hard : [] ) for ( const [ b, t ] of on ) if ( R.frontOn + t > most && self.hits( a, U.o, b, O( b ) ) ) most = R.frontOn + t;
          for ( let t = stepOn; t <= most + 1e-9; t += stepOn ) line.push( plus3( U.o, mul( U.dir, t ) ) );
          if ( ! may ) for ( let t = stepOn; t <= R.frontOn + 1e-9; t += stepOn ) back.push( plus3( U.o, mul( e, - t ) ) );
          const tries = ( hit ? [ line, back, short ] : [ back, short, line ] ).flat().filter( ( o ) => ! self.crosses( U.ids, o ) );
          let covers = hit ? null : U.o; // the first place that is free of all, but before the selected part
          for ( const o of tries ) {
            if ( due() ) { yield; mark = now(); }
            if ( inOne( o ) ) continue;
            if ( may || inFront( U.ids, o ) <= tol ) { to = o; break; }
            covers ||= o;
          }
          // (a bone, free nowhere: the way of the one it would stand in, so the two stay to each other as they are at home:
          // the thigh bone goes with the hip bone, seen from a toe their own ways differ by just enough to run into each other)
          if ( ! to && ! covers && bones ) {
            const tried = new Set();
            for ( const a of U.hard ) for ( const b of set ) {
              if ( to || tried.has( b ) || mine.has( b ) || ! self.hits( a, U.o, b, O( b ) ) ) continue;
              tried.add( b );
              if ( due() ) { yield; mark = now(); }
              const o = O( b ).slice(), over = self.crosses( U.ids, o );
              if ( over ) o[ home.side.axis ] -= home.side.s * over; // (not over to the body's other half)
              if ( len( sub( o, U.o ) ) > R.frontOn || ( ! may && inFront( U.ids, o ) > tol ) ) continue;
              if ( inOne( o ) ) tries.unshift( o ); else to = o;
            }
          }
          // (a bone, free nowhere: a little behind one of those places, which the eye does not see)
          if ( ! to && ! covers && bones ) for ( const o of [ U.o, ...line ] ) {
            for ( let t = stepOn; ! to && t <= R.frontOn + 1e-9; t += stepOn ) {
              if ( due() ) { yield; mark = now(); }
              const b = plus3( o, mul( e, - t ) );
              if ( self.crosses( U.ids, b ) || inOne( b ) ) continue;
              if ( may || inFront( U.ids, b ) <= tol ) to = b; else covers ||= b;
            }
            if ( to ) break;
          }
          to ||= covers;
          // (else where it stands the least in the bones nearer to the selected part, and in that part)
          if ( ! to && bones ) for ( let least = Infinity, x = - 1; x < tries.length; x ++ ) {
            if ( due() ) { yield; mark = now(); }
            const o = x < 0 ? U.o : tries[ x ]; let n = 0;
            for ( const a of U.hard ) for ( const b of set ) if ( n < least ) n += Math.max( 0, self.inside( a, o, b, O( b ) ) );
            if ( n < least ) { least = n; to = o; }
          }
          if ( to && to !== U.o ) { for ( const x of U.ids ) off.set( x, to ); const t = dot( sub( to, U.o ), U.dir ); if ( t > 1e-9 ) for ( const x of U.hard ) on.set( x, t ); }
        }
      };
      for ( const U of opened ) { yield* place( U ); set.push( ...U.hard ); }
      if ( R.frontAlong > 0 ) {
        const aside = ( ids ) => { let n0 = 0, size = 0; for ( const x of ids ) if ( here( x ) && cover( x, ...cellsOf( x ) ) > tol ) { n0 += hides( x ); size += proj( x ).n; } return size > 0 && n0 >= need( ids, size ) * own.size; };
        let way = null; const goesToo = function* ( k ) { way ||= yield* inWay(); return way.has( idsOf( k ) ); };
        for ( const [ H, v ] of yield* this._alongSteps( home, opened.flatMap( ( U ) => U.hard ), O, keep, here, ( k ) => aside( idsOf( k ) ), goesToo, plan ) ) for ( const k of this.parts.keys() ) if ( this.homeOf( k ) === H ) { off.set( k, v ); along.add( k ); }
        // (a soft part of such a region that would end in the selected part: on along its line, or less far)
        const seen = new Set();
        for ( const k of along ) {
          if ( seen.has( k ) || ! isSoft( k ) ) continue;
          const ids = idsOf( k ); let cu = [ 0, 0, 0 ];
          for ( const x of ids ) { cu = plus3( cu, this.parts.get( x ).c ); seen.add( x ); }
          const r = sub( mul( cu, 1 / ids.length ), cS ), d = len( r );
          if ( d > 1e-6 && ids.every( ( x ) => isSoft( x ) && along.has( x ) ) ) yield* place( { ids, hard: [], d, o: O( k ), dir: mul( r, 1 / d ), before: false } );
        }
      }
    }
    const blocks = yield* inWay();
    // the least number of cells along dir at which none of ids (brought towards the eye by up) covers the selected part
    const smax = Math.ceil( R.frontMost / c );
    const clearAt = function* ( ids, dir, from = 1, up = 0 ) {
      const at = ids.map( cellsOf );
      for ( let s = from; s <= smax; s ++ ) {
        const a = Math.round( s * dir[ 0 ] ), b = Math.round( s * dir[ 1 ] );
        let hit = false;
        for ( let x = 0; x < ids.length && ! hit; x ++ ) hit = shuts( ids[ x ], [ at[ x ][ 0 ] + a, at[ x ][ 1 ] + b, at[ x ][ 2 ] + up ] );
        if ( ! hit ) return s;
        if ( due() ) { yield; mark = now(); }
      }
      return Infinity;
    };
    // each one's own line: from the selected part's middle through its own, in the picture
    const lam = R.frontOwn, pref = ( U, dir ) => 1 + ( U.ownDir ? lam * ( 1 - ( dir[ 0 ] * U.ownDir[ 0 ] + dir[ 1 ] * U.ownDir[ 1 ] ) ) : 0 );
    const units = [];
    for ( const [ ids, n ] of blocks ) {
      let cu = [ 0, 0, 0 ]; const lo = [ Infinity, Infinity, Infinity ], hi = [ - Infinity, - Infinity, - Infinity ];
      for ( const k of ids ) { const p = this.parts.get( k ), o = O( k ); cu = plus3( cu, plus3( p.c, o ) ); for ( let a = 0; a < 3; a ++ ) { lo[ a ] = Math.min( lo[ a ], p.min[ a ] + o[ a ] ); hi[ a ] = Math.max( hi[ a ], p.max[ a ] + o[ a ] ); } }
      const r = sub( mul( cu, 1 / ids.length ), cS ), r2 = [ dot( r, u ) / c, dot( r, w ) / c ], rl = Math.hypot( r2[ 0 ], r2[ 1 ] );
      const U = { ids, n, lo, hi, ownDir: rl > R.frontOff * sR ? [ r2[ 0 ] / rl, r2[ 1 ] / rl ] : null, hard: ids.some( ( k ) => ! isSoft( k ) ), ts: [] };
      for ( let d = 0; d < NDIR; d ++ ) U.ts.push( yield* clearAt( ids, WAYS[ d ] ) );
      if ( ! U.ts.some( isFinite ) ) { plan.left.push( ...ids ); continue; }
      units.push( U );
    }
    // What lies together goes together, where that costs less than each going its own way. What a piece costs: all of
    // it goes as far as the member that has to go farthest, and every member counts that way by its parts and by how
    // far the way is off its own line. One piece more costs frontPiece. (Counted by the piece alone, the whole chest
    // went 18 cm as one block to show a ligament at the head of a rib: one piece, however many parts.)
    const wayOf = ( list ) => { let d = - 1, cost = Infinity, far = 0; for ( let x = 0; x < NDIR; x ++ ) { let t = 0, sum = 0; for ( const U of list ) { if ( U.ts[ x ] > t ) t = U.ts[ x ]; sum += U.ids.length * pref( U, WAYS[ x ] ); } if ( t * sum < cost - EVEN ) { cost = t * sum; d = x; far = t; } } return { d, cost, t: far }; };
    const gap = R.frontJoin, nearBox = ( a, b ) => { for ( let x = 0; x < 3; x ++ ) if ( a.lo[ x ] > b.hi[ x ] + gap || b.lo[ x ] > a.hi[ x ] + gap ) return false; return true; };
    const joined = function* ( list ) {
      const P = list.map( ( U ) => ( { list: [ U ], ...wayOf( [ U ] ) } ) ), alpha = R.frontPiece / c;
      const adj = ( a, b ) => a.list.some( ( x ) => b.list.some( ( y ) => nearBox( x, y ) ) );
      for ( ;; ) {
        let best = null;
        for ( let i = 0; i < P.length; i ++ ) {
          if ( due() ) { yield; mark = now(); }
          for ( let j = i + 1; j < P.length; j ++ ) {
            if ( ! adj( P[ i ], P[ j ] ) ) continue;
            const m = wayOf( [ ...P[ i ].list, ...P[ j ].list ] ), gain = P[ i ].cost + P[ j ].cost + alpha - m.cost;
            if ( gain > EVEN && ( ! best || gain > best.gain + EVEN ) ) best = { i, j, m, gain };
          }
        }
        if ( ! best ) break;
        P[ best.i ] = { list: [ ...P[ best.i ].list, ...P[ best.j ].list ], ...best.m };
        P.splice( best.j, 1 );
      }
      return P;
    };

    // ---- 1. bones, teeth and cartilage in the way go as rigid pieces
    const hardAll = [ ...this.parts.keys() ].filter( ( k ) => ! isSoft( k ) && here( k ) ), isHard = ( k ) => ! isSoft( k ), solidAll = hardAll.concat( keep.filter( isSoft ) );
    const pieceOf = new Map(), hardPieces = []; // part -> the piece it goes with
    const vecOf = ( dir, t, h = 0 ) => plus3( plus3( mul( u, Math.round( t * dir[ 0 ] ) * c ), mul( w, Math.round( t * dir[ 1 ] ) * c ) ), mul( e, h ) );
    // the bones that would be left in the air once ids are gone: they touch the piece and reach, through what stays,
    // neither the selected part nor its region, where every bone has its own line, nor more than frontHang others (the
    // shin and the foot go with a thigh bone that makes way for the hip bone)
    const hangMost = R.frontHang, home1 = this.homeOf( sel );
    const hanging = function* ( ids ) {
      const seen = new Map(), out = [], stays = ( k ) => isHard( k ) && here( k ) && ! ids.has( k ) && ! pieceOf.has( k );
      for ( const m of [ ...ids ] ) {
        if ( ! isHard( m ) || ! hangMost || self.homeOf( m ) === home1 ) continue;
        for ( const n of yield* self._nearSteps( m ) ) {
          if ( ! stays( n ) || seen.has( n ) ) continue;
          const comp = [ n ]; seen.set( n, false ); let held = self.homeOf( n ) === home1;
          for ( let i = 0; i < comp.length && ! held; i ++ ) {
            for ( const x of yield* self._nearSteps( comp[ i ] ) ) {
              if ( ! stays( x ) ) continue;
              if ( seen.has( x ) ) { if ( seen.get( x ) ) { held = true; break; } continue; }
              seen.set( x, false ); comp.push( x );
              if ( self.homeOf( x ) === home1 || comp.length > hangMost ) { held = true; break; }
            }
          }
          if ( held ) for ( const x of comp ) seen.set( x, true ); else out.push( ...comp );
        }
      }
      return out;
    };
    // how far a rigid piece has to come towards the eye, where it goes, to stand in no bone that stays and not in
    // the selected part, whatever that is ( [ the lift, it still stands in one ] )
    const liftHard = R.frontLiftHard, liftStep = R.frontLiftStep, farStep = Math.max( 1, Math.round( 2 * liftStep / c ) );
    const liftOff = function* ( ids, dir, t ) {
      const flat = vecOf( dir, t ), pairs = [];
      for ( const m of ids ) {
        if ( ! isHard( m ) && ! here( m ) ) continue;
        const P = self.parts.get( m ), oa = plus3( O( m ), flat );
        for ( const b of isHard( m ) ? solidAll : keep ) { // (a bone: in no bone that stays; any part of the piece: not in the selected part)
          if ( ids.has( b ) ) continue;
          const B = self.parts.get( b ), ob = O( b ); let apart = false;
          for ( let x = 0; x < 3 && ! apart; x ++ ) { const up = e[ x ] * liftHard; apart = P.min[ x ] + oa[ x ] + Math.min( 0, up ) > B.max[ x ] + ob[ x ] + 0.002 || B.min[ x ] + ob[ x ] > P.max[ x ] + oa[ x ] + Math.max( 0, up ) + 0.002; }
          if ( ! apart ) pairs.push( [ m, b ] );
        }
      }
      for ( let h = 0; h <= liftHard + 1e-9; h += liftStep ) {
        const up = mul( e, h ); let hit = false;
        for ( let x = 0; x < pairs.length && ! hit; x ++ ) { if ( due() ) { yield; mark = now(); } hit = self.hits( pairs[ x ][ 0 ], plus3( plus3( O( pairs[ x ][ 0 ] ), flat ), up ), pairs[ x ][ 1 ], O( pairs[ x ][ 1 ] ) ); }
        if ( ! hit ) return [ h, false ];
      }
      return [ liftHard, true ];
    };
    const grow = function* ( ids0, pf, dir, from, h0 ) {
      const ids = new Set( ids0 );
      for ( const x of yield* hanging( ids ) ) for ( const y of idsOf( x ) ) if ( ! ids.has( y ) && ! pieceOf.has( y ) && ! mine.has( y ) ) ids.add( y );
      let t = from, h = h0, over = false;
      for ( let round = 0; round < 6; round ++ ) {
        const t2 = yield* clearAt( [ ...ids ], dir, t, h );
        if ( ! isFinite( t2 ) ) return null;
        const l = yield* liftOff( ids, dir, t2 ), h2 = Math.max( h0, l[ 0 ] ); over = l[ 1 ];
        if ( t2 === t && h2 === h ) break;
        t = t2; h = h2;
      }
      // (still in a bone that stays, however far it comes forward: it goes on along its way to where it is in none,
      // frontPerBad farther at most: a bone does not stop inside another)
      if ( over ) for ( let s = t + farStep, most = Math.min( smax, t + Math.round( R.frontPerBad / c ) ); s <= most; s += farStep ) {
        const l = yield* liftOff( ids, dir, s );
        if ( l[ 1 ] ) continue;
        const h2 = Math.max( h0, l[ 0 ] );
        if ( ( yield* clearAt( [ ...ids ], dir, s, h2 ) ) !== s ) continue;
        t = s; h = h2; over = false;
        break;
      }
      return { ids: [ ...ids ], dir, t, h, v: vecOf( dir, t, h ), over, cost: t * c * pf( dir ) + R.frontPerLift * h + R.frontPerPart * ( ids.size - ids0.length ) + ( over ? R.frontPerBad : 0 ) };
    };
    // (whether one of them hides a cell of the selected part where v takes it. The whole way is rounded to cells at once,
    // as it will be measured once it stands there: rounded in two steps it came out a cell off now and then)
    const coversAt = ( ids, v ) => ids.some( ( k ) => shuts( k, cellsAt( plus3( O( k ), v ) ) ) );
    const cells = ( G ) => G.list.reduce( ( a, U ) => a + U.n, 0 );
    // First each bone of the selected part's own region that is in the way goes on along its own line, from that part's
    // middle through its own, to where it hides nothing of it, and those beyond it that it would run into go on along
    // theirs, just as far as they have to: a row of vertebrae stays a row. It goes frontOnMore and frontOnward times its
    // shortest way aside farther at most, or as far as a nearer bone of its direction has gone. All of them or none: where
    // one would end in another bone, or on the body's other side, all go aside below. (One left over would go aside with
    // what stands beside it, across the others' lines.)
    if ( R.frontOnward > 0 ) {
      const home = this.homeOf( sel ), row = [], seen = new Set(), step = Math.max( c, 0.002 );
      for ( const k of hardAll ) {
        if ( seen.has( k ) || mine.has( k ) || this.homeOf( k ) !== home ) continue;
        const ids = idsOf( k ); let cu = [ 0, 0, 0 ];
        for ( const x of ids ) { cu = plus3( cu, this.parts.get( x ).c ); seen.add( x ); }
        const r = sub( mul( cu, 1 / ids.length ), cS ), d = len( r );
        if ( d > 1e-6 ) row.push( { ids, bones: ids.filter( ( x ) => isHard( x ) && here( x ) ), d, dir: mul( r, 1 / d ), on: 0, way: units.find( ( U ) => U.ids === ids ) || null } ); // (on: how much farther than the opening it has gone; way: it is in the way)
      }
      row.sort( ( a, b ) => a.d - b.d );
      const others = hardAll.filter( ( k ) => this.homeOf( k ) !== home ), at = ( U, t ) => mul( U.dir, t - U.on ); // (at: from where it stands to t)
      const go = ( U, t ) => { const v = at( U, t ); for ( const k of U.ids ) off.set( k, plus3( O( k ), v ) ); U.on = t; };
      const over = ( U, t ) => self.crosses( U.ids, plus3( O( U.ids[ 0 ] ), at( U, t ) ) ), hides = ( U, t ) => coversAt( U.ids, at( U, t ) );
      const into = function* ( U, t, list ) { const v = at( U, t ); for ( const a of U.bones ) for ( const b of list ) { if ( due() ) { yield; mark = now(); } if ( self.hits( a, plus3( O( a ), v ), b, O( b ) ) ) return true; } return false; };
      // (in the bones of the other regions by frontAlong cubes or more; one that is only pushed on: and by more than where it stands)
      const beside = function* ( U, t, pushed = false ) {
        const v = at( U, t ); let n = 0, n0 = 0;
        for ( const a of U.bones ) for ( const b of others ) { if ( due() ) { yield; mark = now(); } const x = self.inside( a, plus3( O( a ), v ), b, O( b ) ); if ( x > 0 ) { n += x; n0 += Math.max( 0, self.inside( a, O( a ), b, O( b ) ) ); } }
        return n >= Math.max( 1, R.frontAlong ) && ! ( pushed && n <= n0 );
      };
      // those of the list that the bones moved (the last ones just now) stand in go on, too, the nearest first; false: one
      // of them cannot
      const push = function* ( list, moved, t ) {
        for ( const X of list ) {
          if ( ! ( yield* into( X, X.on, moved ) ) ) continue;
          let q = X.on + step;
          while ( q <= X.on + t + 1e-9 && ( ( yield* into( X, q, moved ) ) || over( X, q ) ) ) q += step;
          if ( q > X.on + t + 1e-9 || ( yield* into( X, q, keep ) ) || ( yield* beside( X, q, true ) ) || ( ! X.way && hides( X, q ) ) ) return false;
          go( X, q ); moved.push( ...X.bones );
        }
        return true;
      };
      const stood = new Map( off ); let all = true;
      for ( const [ n, U ] of row.entries() ) {
        if ( ! U.way ) continue;
        const nearer = row.slice( 0, n ), solid = keep.concat( nearer.flatMap( ( X ) => X.bones ) );
        const most = Math.max( U.on + R.frontOnMore + R.frontOnward * c * Math.min( ...U.way.ts ), ...nearer.filter( ( X ) => dot( X.dir, U.dir ) > 0.7 ).map( ( X ) => X.on ) ) + 1e-9;
        let t = U.on;
        while ( t <= most && hides( U, t ) ) t += step;
        while ( t <= most && ! hides( U, t ) && ! over( U, t ) && ( ( yield* into( U, t, solid ) ) || ( yield* beside( U, t ) ) ) ) t += step;
        all = t <= most && ! hides( U, t ) && ! over( U, t );
        if ( all ) { go( U, t ); all = yield* push( row.slice( n + 1 ), solid.concat( U.bones ), t ); }
        if ( ! all ) break;
      }
      if ( ! all || row.some( ( U ) => U.way && hides( U, U.on ) ) ) { off.clear(); for ( const [ k, o ] of stood ) off.set( k, o ); }
      else for ( const U of row ) if ( U.on > 0 ) {
        const v = mul( U.dir, U.on ), a = dot( v, u ), b = dot( v, w ), l = Math.hypot( a, b ), P = { ids: U.ids.slice(), dir: l > 1e-9 ? [ a / l, b / l ] : [ 1, 0 ], t: Math.round( l / c ), h: dot( v, e ), v, over: 0, own: true };
        hardPieces.push( P ); for ( const k of U.ids ) pieceOf.set( k, P );
      }
    }
    for ( const G of ( yield* joined( units.filter( ( U ) => U.hard && ! U.ids.some( ( k ) => pieceOf.has( k ) ) ) ) ).sort( ( a, b ) => cells( b ) - cells( a ) ) ) {
      const ids0 = G.list.flatMap( ( U ) => U.ids ).filter( ( k ) => ! pieceOf.has( k ) );
      if ( ! ids0.length ) continue;
      const pf = ( dir ) => G.list.reduce( ( a, U ) => Math.max( a, pref( U, dir ) ), 1 ), far = ( d ) => G.list.reduce( ( a, U ) => Math.max( a, U.ts[ d ] ), 0 );
      // its ways: the ones that clear it soonest near its own line, and the ways of the pieces that go already
      const ways = WAYS.map( ( dir, d ) => ( { dir, t: far( d ), s: far( d ) * pf( dir ) } ) ).filter( ( x ) => isFinite( x.t ) ).sort( ( a, b ) => costs( a.s, b.s ) ).slice( 0, R.frontTries );
      for ( const P of hardPieces ) { if ( P.own ) continue; const q = yield* clearAt( ids0, P.dir, 1, P.h ); if ( isFinite( q ) && q <= P.t ) ways.unshift( { dir: P.dir, t: P.t, with: P } ); }
      let best = null;
      for ( const x of ways ) {
        const g = yield* grow( ids0, pf, x.dir, x.t, x.with ? x.with.h : 0 );
        if ( ! g ) continue;
        g.with = x.with && g.t === x.with.t && Math.abs( g.h - x.with.h ) < 1e-9 ? x.with : null;
        if ( g.with ) g.cost -= R.frontPiece; // (going with a piece that goes anyway is no new piece)
        if ( ! best || g.cost < best.cost - EVEN ) best = g;
      }
      if ( ! best ) { plan.left.push( ...ids0 ); continue; }
      const P = best.with || { ids: [], dir: best.dir, t: best.t, h: best.h, v: best.v, over: 0 };
      if ( ! best.with ) hardPieces.push( P );
      if ( best.over ) P.over ++;
      for ( const k of best.ids ) { P.ids.push( k ); pieceOf.set( k, P ); off.set( k, plus3( O( k ), P.v ) ); }
      // (it still stands in bones of another region than the selected part's, the shoulder blade in the bone of the
      // upper arm: that region goes with it, whole, as beside a region that opens, and so does the one this one would
      // end in; as far as that leaves less of them in each other)
      if ( best.over && R.frontAlong > 0 ) {
        const crossing = function* () { const at = new Map(); let n = 0; for ( const a of P.ids ) if ( isHard( a ) && here( a ) ) for ( const b of hardAll ) { if ( pieceOf.has( b ) || mine.has( b ) ) continue; if ( due() ) { yield; mark = now(); } const x = self.inside( a, O( a ), b, O( b ) ), H = self.homeOf( b ); if ( x > 0 ) { n += x; if ( H !== home1 ) at.set( H, ( at.get( H ) || 0 ) + x ); } } return { n, at }; };
        // the region it stands in most, by frontAlong cubes or more, and what of it goes with nothing yet
        const most = ( at ) => { const [ H, n ] = [ ...at ].sort( ( a, b ) => b[ 1 ] - a[ 1 ] )[ 0 ] || [ null, 0 ]; return n < R.frontAlong ? [ null, [] ] : [ H, [ ...this.parts.keys() ].filter( ( k ) => this.homeOf( k ) === H && ! pieceOf.has( k ) && ! mine.has( k ) ) ]; };
        const move = ( ids, v ) => { for ( const k of ids ) off.set( k, plus3( O( k ), v ) ); }, bones = ( ids ) => ids.filter( ( k ) => isHard( k ) && here( k ) );
        const rides = ( k ) => isHard( k ) || ! here( k ) || ! ( coversAt( [ k ], P.v ) || keep.some( ( b ) => this.hits( k, plus3( O( k ), P.v ), b, zero ) ) );
        const join = ( ids ) => { for ( const k of ids ) { P.ids.push( k ); pieceOf.set( k, P ); } move( ids, P.v ); };
        const taken = []; let x = yield* crossing(), least = x.n, good = 0;
        while ( taken.length < 4 ) {
          const rest = most( x.at )[ 1 ];
          if ( ! rest.length || coversAt( bones( rest ), P.v ) ) break; // (not where it would hide the selected part)
          taken.push( rest.filter( rides ) );
          join( taken.at( - 1 ) );
          x = yield* crossing();
          if ( x.n < least ) { least = x.n; good = taken.length; }
        }
        const back = taken.slice( good ).flat();
        for ( const k of back ) { P.ids.splice( P.ids.indexOf( k ), 1 ); pieceOf.delete( k ); }
        move( back, mul( P.v, - 1 ) );
        // (That region would hide the selected part there: the skull does a ligament under it, for which the sphenoid and the
        // occipital bone were drawn out of its middle. Then all of it goes as one piece, those of its bones that went already
        // too, on to where it hides nothing and stands in no bone, frontPerBad farther at most.)
        const [ H, rest ] = least < R.frontAlong || best.with ? [ null, [] ] : most( ( yield* crossing() ).at );
        if ( rest.length ) {
          const parts = hardPieces.filter( ( Q ) => Q === P || ( ! Q.own && Q.ids.every( ( k ) => this.homeOf( k ) === H ) ) ), all = bones( [ ...parts.flatMap( ( Q ) => Q.ids ), ...rest ] ), ways = [];
          for ( const Q of parts ) { move( Q.ids, mul( Q.v, - 1 ) ); for ( const k of Q.ids ) pieceOf.delete( k ); }
          for ( const dir of WAYS ) { const t = yield* clearAt( all, dir ); if ( isFinite( t ) ) ways.push( { dir, t, s: t * pf( dir ) } ); }
          let g = null;
          for ( const way of ways.sort( ( a, b ) => costs( a.s, b.s ) ).slice( 0, R.frontTries ) ) { const q = yield* grow( all, pf, way.dir, way.t, 0 ); if ( q && ! q.over && ( ! g || q.cost < g.cost - EVEN ) ) g = q; }
          if ( g && ( g.t - P.t ) * c <= R.frontPerBad ) {
            const ids = new Set( [ ...g.ids, ...parts.flatMap( ( Q ) => Q.ids ), ...rest ] );
            for ( const Q of parts ) if ( Q !== P ) hardPieces.splice( hardPieces.indexOf( Q ), 1 );
            Object.assign( P, { ids: [], dir: g.dir, t: g.t, h: g.h, v: g.v, over: 0 } );
            join( [ ...ids ].filter( rides ) );
          } else for ( const Q of parts ) { move( Q.ids, Q.v ); for ( const k of Q.ids ) pieceOf.set( k, Q ); }
        }
      }
    }

    // Where a bone still ends in another, by too little to take its region along (a vertebra that went down, in the head of
    // a rib), one of the two gives way by itself: the one that comes free by the shorter way, to where it stands in no bone
    // and hides no more of the selected part, frontGive at most. Where neither does, both stay.
    if ( R.frontGive > 0 ) {
      const most = R.frontGive, tight = new Map(), went = [], go = ( T, o ) => { for ( const x of T.ids ) off.set( x, plus3( O( x ), o ) ); };
      const count = ( k, n ) => { if ( mine.has( k ) ) return; const ids = idsOf( k ), T = tight.get( ids ) || tight.set( ids, { ids, n: 0, own: this.homeOf( k ) === home1, near: null } ).get( ids ); T.n += n; };
      for ( let i = 0; i < solidAll.length; i ++ ) for ( let j = i + 1; j < solidAll.length; j ++ ) {
        const a = solidAll[ i ], b = solidAll[ j ];
        if ( ! this.within( a, O( a ), b, O( b ), LAX ) || idsOf( a ) === idsOf( b ) || ! this.hits( a, O( a ), b, O( b ) ) ) continue;
        if ( due() ) { yield; mark = now(); }
        const n = Math.max( 1, this.inside( a, O( a ), b, O( b ) ) ); count( a, n ); count( b, n );
      }
      // (whether the parts of T, moved by o, stand in a bone)
      const stands = function* ( T, o ) {
        T.near ||= T.ids.filter( here ).flatMap( ( x ) => solidAll.filter( ( b ) => ! T.ids.includes( b ) && self.within( x, O( x ), b, O( b ), 2 * most + LAX ) ).map( ( b ) => [ x, b ] ) );
        for ( const [ x, b ] of T.near ) { if ( due() ) { yield; mark = now(); } if ( self.hits( x, plus3( O( x ), o ), b, O( b ) ) ) return true; }
        return false;
      };
      const shades = ( T, o ) => { let n = 0; for ( const x of T.ids ) if ( here( x ) ) n += cover( x, ...cellsAt( plus3( O( x ), o ) ) ); return n; }; // (cells of the selected part and its edge it stands before there)
      const list = [ ...tight.values() ].sort( ( a, b ) => b.own - a.own || a.n - b.n ); // (one of the region that opened up first, the others stay where they can)
      for ( let t = 0.002; list.length && t <= most + 1e-9; t += 0.002 ) for ( const T of list.slice() ) {
        const free = ! ( yield* stands( T, zero ) ); let to = null; // (free: the other one gave way)
        if ( ! free ) for ( const d of DIRS ) { const o = mul( d, t ); if ( this.crosses( T.ids, plus3( O( T.ids[ 0 ] ), o ) ) || ( yield* stands( T, o ) ) || shades( T, o ) > Math.max( tol, T.shade ??= shades( T, zero ) ) ) continue; to = o; break; }
        if ( to ) { go( T, to ); T.back = mul( to, - 1 ); went.unshift( T ); }
        if ( to || free ) list.splice( list.indexOf( T ), 1 );
      }
      // (one that need not have, now that the other has gone, too, stays)
      for ( const T of went ) if ( yield* stands( T, T.back ) ) for ( const x of T.ids ) gave.add( x ); else go( T, T.back );
    }

    // ---- 2. what lies on a piece that goes, goes with it
    const fixed = new Set();
    if ( hardPieces.length ) for ( let round = 0; round < 6; round ++ ) {
      const cands = new Set(); let any = false;
      for ( const k of [ ...pieceOf.keys() ] ) for ( const n of yield* this._nearSteps( k ) ) if ( isSoft( n ) && here( n ) && ! pieceOf.has( n ) && ! mine.has( n ) && ! fixed.has( n ) ) cands.add( idsOf( n ) );
      for ( const ids of cands ) {
        if ( ids.some( ( k ) => pieceOf.has( k ) || mine.has( k ) || isHard( k ) ) ) continue;
        if ( due() ) { yield; mark = now(); }
        const by = new Map(); let stay = 0, bones = 0;
        for ( const k of ids ) yield* this._nearSteps( k );
        for ( const k of ids ) for ( const [ n, x ] of this.con( k ) ) {
          if ( ids.includes( n ) || ! here( n ) ) continue;
          if ( round === 0 && isSoft( n ) ) continue; // (first the bones decide)
          if ( isHard( n ) ) bones += x;
          const P = pieceOf.get( n );
          if ( P ) by.set( P, ( by.get( P ) || 0 ) + x ); else stay += x;
        }
        let P = null, n = 0; for ( const [ Q, x ] of by ) if ( x > n ) { n = x; P = Q; }
        if ( ! P || n <= stay ) { if ( round === 0 && bones > 0 ) for ( const k of ids ) fixed.add( k ); continue; } // (held by bones that stay: it stays, whatever its neighbours do)
        // (it would stand in the way there, or in the selected part: it finds its own way below, or stays)
        if ( coversAt( ids, P.v ) || ids.some( ( k ) => here( k ) && keep.some( ( b ) => this.hits( k, plus3( O( k ), P.v ), b, zero ) ) ) ) { for ( const k of ids ) fixed.add( k ); continue; }
        for ( const k of ids ) { pieceOf.set( k, P ); P.ids.push( k ); off.set( k, plus3( O( k ), P.v ) ); }
        any = true;
      }
      if ( ! any && round > 0 ) break;
    }
    for ( const P of hardPieces ) { plan.pieces.push( P.ids.slice() ); plan.went.push( { ids: P.ids.slice(), v: P.v.slice(), hard: P.ids.filter( isHard ).length, far: P.t * c, lift: P.h, over: P.over } ); }

    // ---- 3. the soft parts in the way that did not go with a bone
    const softGroups = yield* joined( units.filter( ( U ) => ! U.hard && ! U.ids.some( ( k ) => pieceOf.has( k ) ) ) );
    const flying = new Set(); for ( const G of softGroups ) for ( const U of G.list ) for ( const k of U.ids ) flying.add( k );
    // a part that would stand in something where it goes comes towards the eye, as far as puts its front before that:
    // a thin sheet stays on the bone it slides over. Where frontLift is not enough for that (a thick muscle among
    // others) it stays at its depth: nearer the eye it would only stand before more.
    const liftAt = function* ( ids, dir, t ) {
      const a = Math.round( t * dir[ 0 ] ), b = Math.round( t * dir[ 1 ] );
      let i0 = Infinity, i1 = - Infinity, j0 = Infinity, j1 = - Infinity, dBack = Infinity;
      const front = new Map(); // the part's own front, where it will stand
      for ( const k of ids ) { const Q = proj( k ), [ di, dj, dd ] = cellsOf( k ); if ( ! Q ) continue; for ( let x = 0; x < Q.n; x ++ ) { const i = Q.I[ x ] + di + a, j = Q.J[ x ] + dj + b, q = K( i, j ), f = Q.hi[ x ] + dd, v = front.get( q ); if ( v === undefined || f > v ) front.set( q, f ); if ( i < i0 ) i0 = i; if ( i > i1 ) i1 = i; if ( j < j0 ) j0 = j; if ( j > j1 ) j1 = j; if ( Q.lo[ x ] + dd < dBack ) dBack = Q.lo[ x ] + dd; } }
      const over = []; // the cells of what stays that lie under it: [ its own front, the other's back, the other's front ]
      for ( const k of self.parts.keys() ) {
        if ( flying.has( k ) || k === sel || ! here( k ) ) continue;
        const bx = boxOf( k ), [ di, dj, dd ] = cellsOf( k );
        if ( bx.i1 + di < i0 || bx.i0 + di > i1 || bx.j1 + dj < j0 || bx.j0 + dj > j1 || bx.d1 + dd < dBack ) continue;
        if ( due() ) { yield; mark = now(); }
        const Q = proj( k ); if ( ! Q ) continue;
        for ( let x = 0; x < Q.n; x ++ ) { const f = front.get( K( Q.I[ x ] + di, Q.J[ x ] + dj ) ); if ( f !== undefined && Q.hi[ x ] + dd > dBack ) over.push( f, Q.lo[ x ] + dd, Q.hi[ x ] + dd ); }
      }
      const most = R.frontLift;
      let h = 0;
      for ( let again = true, n = 0; again && n < 12 && h < most; n ++ ) { again = false; for ( let x = 0; x < over.length; x += 3 ) if ( over[ x + 1 ] < over[ x ] + h - VOX && over[ x + 2 ] + VOX > over[ x ] + h ) { h = over[ x + 2 ] + VOX - over[ x ]; again = true; } }
      return h > most ? 0 : h;
    };
    // a group on the way dir, from t cells out: how far it goes, how far each of its units comes forward, and whether
    // it still lies in the selected part there
    const settle = function* ( G, dir, t ) {
      const hs = G.list.map( () => 0 );
      for ( let n = 0; n < 6; n ++ ) {
        let t2 = t;
        for ( let x = 0; x < G.list.length; x ++ ) {
          const U = G.list[ x ];
          hs[ x ] = yield* liftAt( U.ids, dir, t );
          let q = yield* clearAt( U.ids, dir, t, hs[ x ] );
          // (nearer the eye it would hide the selected part from farther out: a thick muscle round a bone. It comes
          // forward only where that does not send it farther aside than it comes forward)
          if ( hs[ x ] > 0 && ( q - t ) * c > hs[ x ] ) { hs[ x ] = 0; q = yield* clearAt( U.ids, dir, t, 0 ); }
          if ( isFinite( q ) ) t2 = Math.max( t2, q );
        }
        if ( t2 === t ) break;
        t = t2;
      }
      // (Out of the way it may still lie in the selected part: a nerve slid along a muscle crosses it elsewhere, a
      // ligament slid off a vertebra's arch ends in its body. It goes on along its way to where it is in none of it,
      // frontPerBad farther at most.)
      const inSel = ( s ) => G.list.some( ( U, x ) => { const v = vecOf( dir, s, hs[ x ] ); return U.ids.some( ( k ) => here( k ) && keep.some( ( b ) => self.hits( k, plus3( O( k ), v ), b, zero ) ) ); } );
      let bad = inSel( t );
      if ( bad ) for ( let s = t + farStep, most = Math.min( smax, t + Math.round( R.frontPerBad / c ) ); s <= most; s += farStep ) {
        if ( due() ) { yield; mark = now(); }
        if ( inSel( s ) ) continue;
        let clear = true;
        for ( let x = 0; x < G.list.length && clear; x ++ ) clear = ( yield* clearAt( G.list[ x ].ids, dir, s, hs[ x ] ) ) === s;
        if ( ! clear ) continue;
        t = s; bad = false;
        break;
      }
      return { dir, t, hs, bad };
    };
    for ( const G of softGroups ) {
      let at = yield* settle( G, WAYS[ G.d ], G.t );
      // (in the selected part on that way, as far as it may go: the next best ways are tried, frontTries of them, and
      // one is taken that frees it no farther out than that. Else it stays on its own way: a part of the far side,
      // seen through the body, would fly off to get out of a muscle it lies under.)
      if ( at.bad ) {
        const most = at.t + Math.round( R.frontPerBad / c );
        const ways = WAYS.map( ( dir, d ) => { let t = 0, sum = 0; for ( const U of G.list ) { if ( U.ts[ d ] > t ) t = U.ts[ d ]; sum += U.ids.length * pref( U, dir ); } return { d, t, cost: t * sum }; } ).filter( ( x ) => x.d !== G.d && x.t <= most ).sort( ( a, b ) => costs( a.cost, b.cost ) ).slice( 0, R.frontTries );
        for ( const x of ways ) { const q = yield* settle( G, WAYS[ x.d ], x.t ); if ( ! q.bad && q.t <= most ) { at = q; break; } }
      }
      const { dir, t, hs } = at;
      G.list.forEach( ( U, x ) => { const v = vecOf( dir, t, hs[ x ] ); for ( const k of U.ids ) off.set( k, plus3( O( k ), v ) ); } );
      plan.pieces.push( G.list.flatMap( ( U ) => U.ids ) ); plan.went.push( { ids: G.list.flatMap( ( U ) => U.ids ), v: vecOf( dir, t ), hard: 0, far: t * c, lift: Math.max( 0, ...hs ), over: 0 } );
    }
    // the rail: the free way of the selected part, for her own hand (its set way out, else the longest, towards the
    // eye first), as in _goAside; only the parts whose boxes are within its reach are asked. What stays with it goes
    // along: a lower jaw's teeth (js/viewer.js, _withIt)
    const t1 = now(), R0 = this.rulesOf( sel ), L = clamp( R0.railK * S.R, R0.railMin, R0.railMax ), given = this.out.get( sel ) || null, onMid = this.onMid( sel );
    const goes = [ sel, ...[ ...mine ].filter( ( k ) => k !== sel && here( k ) ) ], runs = ( v, k, o ) => goes.some( ( g ) => this.hits( g, v, k, o ) );
    const reach = [ ...this.parts.keys() ].filter( ( k ) => ! mine.has( k ) && goes.some( ( g ) => this.within( g, zero, k, O( k ), L + LAX ) ) );
    const ahead = onMid && this.mid ? unit( e.map( ( x, k ) => ( k === this.mid.axis ? 0 : x ) ) ) || e : e;
    const dirs = [ ...( given ? [ given ] : [] ), ...DIRS.filter( ( x ) => ! onMid || Math.abs( x[ this.mid.axis ] ) < 1e-9 ).sort( ( a, b ) => dot( b, ahead ) - dot( a, ahead ) ) ];
    // how far it goes on the way d, before it runs into one of the parts list
    const free = function* ( d, list ) {
      const most = Math.min( L, self.sideRoom( sel, zero, d ) );
      let t = 0;
      while ( t < most - 1e-9 ) {
        const n = Math.min( most, t + R0.railStep ), v = mul( d, n );
        let hit = false;
        for ( let x = 0; x < list.length && ! hit; x ++ ) { if ( due() ) { yield; mark = now(); } hit = runs( v, list[ x ], O( list[ x ] ) ); }
        if ( hit ) break;
        t = n;
      }
      return t;
    };
    const longest = function* ( list ) {
      let best = null;
      for ( const d of dirs ) { const n = yield* free( d, list ); if ( n >= R0.railShort - 1e-9 && ( ! best || n > best.len + 1e-9 ) ) best = { dir: d.slice(), len: n }; if ( best && best.len >= L - 1e-9 ) break; }
      return best;
    };
    let rail = yield* longest( reach );
    // (Boxed in by nothing but a nerve or a vessel: the one that winds round the neck of the humerus comes off it with
    // the opening, stands round the head of the bone there, and the bone could not be slid any way at all. Such slim soft
    // parts of its own region, no larger than the selected part, give way: the longest way they alone shut is taken, and
    // each of them that stands in it goes aside by the shortest way that leaves it neither there nor in a bone nor in
    // front of the selected part, frontOn at most. One that finds none ends the way where it stands.)
    if ( ! rail ) {
      const slim = reach.filter( ( k ) => isSoft( k ) && this.homeOf( k ) === this.homeOf( sel ) && this.slim( k, A.m ) );
      rail = slim.length ? yield* longest( reach.filter( ( k ) => ! slim.includes( k ) ) ) : null;
      if ( rail ) {
        const step = 0.004, bones = reach.filter( ( k ) => ! isSoft( k ) && here( k ) ), done = new Set();
        const shuts = ( U, o ) => { for ( let t = R0.railStep; t <= rail.len + 1e-9; t += R0.railStep ) { const v = mul( rail.dir, t ); if ( U.some( ( x ) => runs( v, x, plus3( O( x ), o ) ) ) ) return true; } return false; };
        const stands = ( x, o ) => { const v = plus3( O( x ), o ); return cover( x, Math.round( dot( v, u ) / c ), Math.round( dot( v, w ) / c ), dot( v, e ) ); };
        for ( const k of slim ) {
          const U = idsOf( k );
          if ( done.has( k ) || ! rail ) continue;
          for ( const x of U ) done.add( x );
          if ( ! shuts( U, zero ) ) continue;
          const own = unit( O( k ) ) || zero, ways = DIRS.slice().sort( ( a, b ) => dot( b, own ) - dot( a, own ) );
          let to = null;
          for ( let t = step; ! to && t <= R.frontOn + 1e-9; t += step ) for ( const d of ways ) {
            if ( due() ) { yield; mark = now(); }
            const o = mul( d, t );
            if ( U.some( ( x ) => runs( zero, x, plus3( O( x ), o ) ) || stands( x, o ) > Math.max( tol, stands( x, zero ) ) ) || this.crosses( U, plus3( O( k ), o ) ) || shuts( U, o ) ) continue;
            if ( U.some( ( x ) => bones.some( ( b ) => this.hits( x, plus3( O( x ), o ), b, O( b ) ) && ! this.hits( x, O( x ), b, O( b ) ) ) ) ) continue;
            to = o; break;
          }
          if ( to ) for ( const x of U ) off.set( x, plus3( O( x ), to ) );
          else { rail.len = Math.min( rail.len, yield* free( rail.dir, U ) ); if ( rail.len < R0.railShort - 1e-9 ) rail = null; }
        }
      }
    }
    if ( rail ) { plan.rails.push( rail ); plan.boxed = false; plan.way = { dir: rail.dir, given: rail.dir.every( ( x, k ) => !! given && x === given[ k ] ), blockers: [], tried: 1 }; }
    plan.ms.rails = now() - t1;
    for ( const [ k, o ] of off ) if ( len( o ) > 1e-6 ) { plan.to.set( k, o.slice() ); plan.kind.set( k, blocks.has( idsOf( k ) ) ? 'front' : pieceOf.has( k ) ? 'with' : gave.has( k ) ? 'gave' : along.has( k ) ? 'along' : 'open' ); }
    // (the plan's units, as the other plans have them: what went by one offset; a spread that goes on from where the
    // parts stand reads them, see planFrom)
    const byWay = new Map();
    for ( const [ k, o ] of plan.to ) { const q = o.map( ( x ) => Math.round( x * 1e6 ) ).join(); if ( ! byWay.has( q ) ) byWay.set( q, { key: k, ids: [], v: o.slice(), kind: plan.kind.get( k ), rank: 1, wall: false, far: false } ); byWay.get( q ).ids.push( k ); }
    plan.units = [ ...byWay.values() ];
    // what is left in front of the selected part (a share of what it shows): the little things that each hide too little to go
    const hid = new Set();
    for ( const k of this.parts.keys() ) {
      if ( mine.has( k ) || ! here( k ) ) continue;
      const [ di, dj, dd ] = cellsOf( k ), b = boxOf( k );
      if ( b.i1 + di < si0 - 1 || b.i0 + di > si1 + 1 || b.j1 + dj < sj0 - 1 || b.j0 + dj > sj1 + 1 || b.d1 + dd < sBack ) continue;
      if ( due() ) { yield; mark = now(); }
      const P = proj( k ); if ( ! P ) continue;
      for ( let x = 0; x < P.n; x ++ ) { const q = K( P.I[ x ] + di, P.J[ x ] + dj ), s = own.get( q ); if ( s !== undefined && P.hi[ x ] + dd > s + 2 * VOX ) hid.add( q ); }
    }
    plan.over = own.size ? hid.size / own.size : 0;
    plan.ms.total = now() - t0;
    return plan;
  }

  // The other parts go aside. The selected part stays where it is. Every other part (a group of
  // the data as one) has its own line: from the centre of the selected part through its own
  // centre. It goes back along that line until
  //   - it does not cover the selected part from where the camera looks (and from the mirrored
  //     side, so that the two halves of the body spread alike),
  //   - it stands off the selected part by the gap, when it touches it, and
  //   - it is in none of the parts nearer to the selected part, which have gone before it.
  // A part that does none of this at home stays there. When a part's line points at the eye (it
  // would come nearer and still cover), or leads through the selected part, the line is turned
  // to the nearest of the cube's directions that clears it sooner. Only shapes, places and the
  // eye are used: nothing in here knows a part.
  // aside, worked out all at once
  aside( sel, from = this.eye ) { return run( this._aside( sel, from ) ); }

  // aside as steps (perf, 2026-12-19): a generator that yields between units, so that the viewer can work a
  // large world's plan out over many frames (plannedSteps) without freezing the page; its value is the plan
  //
  // In a view of several regions (person, 2026-12-22: "Some regions get affected even though its not blocking the
  // part at all in another region") a region of which nothing stands in front of the selected part stays where it
  // is, and the others go round it. In the skull and the limbs there is room for that, so a part of theirs spreads its
  // own region as on its own. Between the vertebrae and the ribs (rule still) there is not always: everything around
  // a vertebra holds together, and went far to get out of the way. Where the plan sends anything far, or moves
  // another region, a second one is made in which only what stands in front of the selected part, and what hangs on
  // nothing but it, moves at all (still); the calmer one is taken.
  *_aside( sel, from = this.eye ) {
    const soft = ! ( this.R.seePieces > 0 );
    if ( ! this.many || ! this.solid( sel ) || ! ( this.rulesOf( sel ).still > 0 ) ) return yield* this._goAside( sel, from );
    const R = this.rulesOf( sel ), me = this.homeOf( sel ), far = ( P ) => Math.max( 0, ...[ ...P.to.values() ].map( len ) );
    // (how much a plan upsets the view: its open joints, the parts that go, how far, and what is left in front of the
    // selected part)
    const cost = ( P ) => {
      const v = ( k ) => P.to.get( k ) || [ 0, 0, 0 ];
      let n = 0;
      for ( const a of this.parts.keys() ) if ( a !== sel ) for ( const b of this.near( a ) ) if ( a < b && b !== sel && len( sub( v( a ), v( b ) ) ) > 1e-4 ) n ++;
      return n + P.to.size * R.calmPart + ( far( P ) / R.calmFar ) ** 2 + P.over * R.showOver + 100 * P.left.length;
    };
    const eye = from || this.eyes[ 0 ] || [ 0, 0, 1 ], other = this.homes.some( ( h ) => h !== me && this.covered( sel, eye, new Map(), ( k ) => this.homeOf( k ) !== h ) > R.seeLeft );
    let best = null, least = Infinity;
    const ask = function* ( calm ) { const P = yield* this._goAside( sel, from, calm ), n = cost( P ); if ( n < least ) { best = P; least = n; } }.bind( this );
    // (a soft layer that lies round the trunk, muscles, ligaments and nerves of the chest wall: only what hides the
    // selected one goes, as far as it has to; every other one stays on its bones)
    if ( soft ) { yield* ask( 2 ); if ( best.over > R.calmTouch ) { yield* ask( 0 ); best.near = true; } return best; }
    // (nothing of another region in front, nothing sent far, and nothing taken off another region, the ribs off a
    // spine that stays: as in a region on its own)
    const at = ( k ) => best.to.get( k ) || [ 0, 0, 0 ], torn = () => [ ...best.to.keys() ].some( ( a ) => a !== sel && this.near( a ).some( ( b ) => b !== sel && this.homeOf( a ) !== this.homeOf( b ) && len( sub( at( a ), at( b ) ) ) > 1e-4 ) );
    if ( ! other ) { yield* ask( 0 ); if ( far( best ) <= R.seeGapMax + R.seeFurther && ! torn() ) return best; }
    yield* ask( 1 );
    if ( least > R.calmFew ) yield* ask( 2 );
    if ( other && least > R.calmGood ) yield* ask( 0 );
    return best;
  }

  *_goAside( sel, from, calm = 0 ) {
    const t0 = now(), S = this.parts.get( sel ), A = this.solid( sel ), zero = [ 0, 0, 0 ], R = this.rulesOf( sel ), mid = this.onMid( sel );
    const none = { sel, to: new Map(), kind: new Map(), units: [], rails: [], boxed: true, way: null, hidden: 0, wide: 1, stops: [], pushes: [], left: [], rounds: 0, shift: null, pull: 0, aside: true, ms: { near: 0, way: 0, ripple: 0, rails: 0 } };
    if ( ! A ) return none;
    const eye = from || this.eyes[ 0 ] || [ 0, 0, 1 ], eyes = [ eye ];
    // (the mirrored side too, but not for a part on the outside of the body seen from its own
    // side: through the whole model from the other side, its neighbours would have to go far)
    const facing = this.outer( sel ) && eye[ this.mid.axis ] * ( S.c[ this.mid.axis ] - this.mid.at ) > 0;
    // (nor for a part of a region with no mirror image of its own, a limb beside the trunk)
    if ( this.homeOf( sel ).mid && ! facing && Math.abs( eye[ this.mid.axis ] ) > 1e-6 ) eyes.push( this.mirror( eye ) );
    // the selected part as each eye sees it, with an edge around it that is kept clear too
    const views = eyes.map( ( e ) => {
      const axes = this._axes( e ), [ u, w ] = axes;
      const own = this._seen( [ sel ], e, axes ), r = Math.round( R.seeEdge / R.seeCell ), m = new Map();
      let u0 = Infinity, u1 = - Infinity, w0 = Infinity, w1 = - Infinity;
      for ( const [ q, d ] of own.m ) for ( let i = - r; i <= r; i ++ ) for ( let j = - r; j <= r; j ++ ) {
        const k = q + i * 8192 + j, was = m.get( k );
        if ( was === undefined || d > was ) m.set( k, d );
        const a = k >> 13, b = k & 8191;
        if ( a < u0 ) u0 = a; if ( a > u1 ) u1 = a; if ( b < w0 ) w0 = b; if ( b > w1 ) w1 = b;
      }
      const W = w1 - w0 + 1, grid = new Float32Array( ( u1 - u0 + 1 ) * W ).fill( Infinity );
      for ( const [ k, d ] of m ) grid[ ( ( k >> 13 ) - u0 ) * W + ( k & 8191 ) - w0 ] = d + 2 * VOX;
      return { e, u, w, axes, grid, u0, u1, w0, w1, W, most: Math.max( 2, Math.floor( R.seeLeft * own.n ) ) };
    } );
    // the parts ids, moved by v, cover more than a trace of the selected part
    const stay = new Set(), slight = new Set(); // (the parts that may stay at home though they hide a little of it, see _aside; those that do when they cannot leave but far)
    const covers = ( ids, v, share = 1 ) => {
      if ( stay.size && still( v ) ) { ids = ids.filter( ( k ) => ! stay.has( k ) ); if ( ! ids.length ) return false; }
      for ( const V of views ) {
        const P = this._seen( ids, V.e, V.axes ), du = Math.round( dot( v, V.u ) / R.seeCell ), dw = Math.round( dot( v, V.w ) / R.seeCell ), dd = dot( v, V.e );
        let n = 0;
        for ( let i = 0; i < P.n; i ++ ) {
          const q = P.q[ i ], a = ( q >> 13 ) + du, b = ( q & 8191 ) + dw;
          if ( a < V.u0 || a > V.u1 || b < V.w0 || b > V.w1 ) continue;
          if ( P.d[ i ] + dd > V.grid[ ( a - V.u0 ) * V.W + b - V.w0 ] && ++ n > V.most * share ) return true;
        }
      }
      return false;
    };
    // the units, the nearest to the selected part first
    const units = [], used = new Set( [ sel ] ), near = this.near( sel );
    // (2026-12-18, perf: the whole body with every layer took up to a minute on one pick, the piece-joining
    // below growing with the square of the parts.) In a large world only the parts that can matter take part:
    // those within reach of the selected part (what touches it and what a part going aside could run into) and
    // those in front of it in a view. The rest stays where it is and is not asked about. A small region, every
    // region on its own, is planned whole as before.
    // (2026-12-22) Only where every part goes on its own (the soft layers). Where what hangs together goes as one
    // piece (the bones), the whole body is planned: a part out of reach stayed at home while what it hangs on went,
    // so the hand came off the forearm and the ribcage was torn in two; and it takes well under a second.
    const reach = this.parts.size > LOCAL_FROM && ! ( R.seePieces > 0 ) ? LOCAL_MIN : Infinity, big = reach !== Infinity;
    const local = ( k ) => {
      if ( reach === Infinity || near.includes( k ) ) return true;
      const p = this.parts.get( k ), d = sub( p.c, S.c );
      if ( len( d ) - p.R - S.R < reach ) return true;
      // (in front of the selected part as a view sees it: its box, seen from there, meets what the view sees of the part)
      const mc = mul( plus3( p.min, p.max ), 0.5 ), hx = mul( sub( p.max, p.min ), 0.5 ), c = R.seeCell, pad = 0.02;
      const ext = ( a ) => Math.abs( a[ 0 ] ) * hx[ 0 ] + Math.abs( a[ 1 ] ) * hx[ 1 ] + Math.abs( a[ 2 ] ) * hx[ 2 ];
      for ( const V of views ) {
        if ( dot( sub( mc, S.c ), V.e ) + ext( V.e ) < 0 ) continue;
        const pu = dot( mc, V.u ), eu = ext( V.u ), pw = dot( mc, V.w ), ew = ext( V.w );
        if ( pu + eu >= ( V.u0 - 4096 ) * c - pad && pu - eu <= ( V.u1 - 4096 ) * c + pad && pw + ew >= ( V.w0 - 4096 ) * c - pad && pw - ew <= ( V.w1 - 4096 ) * c + pad ) return true;
      }
      return false;
    };
    const add = ( key, ids ) => {
      ids = ids.filter( ( k ) => ! used.has( k ) && this.solid( k ) );
      if ( ! ids.length ) return;
      if ( ! ids.some( local ) ) { for ( const k of ids ) used.add( k ); return; }
      for ( const k of ids ) used.add( k );
      const lead = this.parts.get( ids.includes( key ) ? key : ids[ 0 ] );
      units.push( { key: lead.id, ids, c: lead.c, R: lead.R, v: zero, kind: null, d: len( sub( lead.c, S.c ) ) } );
    };
    for ( const g of this.groups ) if ( g.base !== sel ) add( g.base, [ g.base, ...g.members ] );
    // (the members of the selected base, a jaw's teeth, leave it as one row, along the mean of
    // their ways out; the row may stand in front of a little more of its base than other parts)
    for ( const g of this.groups ) if ( g.base === sel ) {
      const n = units.length;
      add( g.members[ 0 ], g.members );
      const U = units[ n ];
      if ( ! U ) continue;
      let c = zero, o = zero;
      for ( const k of U.ids ) { const p = this.parts.get( k ).c, w = this.out.get( k ) || zero; c = c.map( ( x, i ) => x + p[ i ] / U.ids.length ); o = o.map( ( x, i ) => x + w[ i ] ); }
      U.c = c; U.d = len( sub( c, S.c ) ); U.way = unit( o ); U.row = true;
    }
    // (a set without the selected part: the pieces of it that still hang together)
    for ( const set of this.sets ) {
      const rest = set.filter( ( k ) => k !== sel );
      while ( rest.length ) {
        const piece = [ rest.shift() ];
        for ( let i = 0; i < piece.length; i ++ ) { const n = this.near( piece[ i ] ); for ( let j = rest.length - 1; j >= 0; j -- ) if ( n.includes( rest[ j ] ) ) piece.push( rest.splice( j, 1 )[ 0 ] ); }
        add( piece[ 0 ], piece );
      }
    }
    for ( const k of this.parts.keys() ) add( k, [ k ] );
    units.sort( ( a, b ) => a.d - b.d || ( a.key < b.key ? - 1 : 1 ) );
    const unitOf = new Map();
    for ( const U of units ) for ( const k of U.ids ) unitOf.set( k, U );
    const placed = [], step = R.seeStep;
    // (several regions: the regions that stay, and in the still plan the parts that do, see _aside. fixed: it stays;
    // held: it stays unless what it hangs on takes it along, see _rejoin)
    if ( this.many ) {
      const hides = ( has ) => this.covered( sel, eye, new Map(), ( k ) => ! has( k ) );
      const keep = ( U, as ) => { U[ as ] = U.done = true; U.touch = as === 'held' && U.ids.some( ( k ) => near.includes( k ) ); placed.push( U ); };
      for ( const h of this.homes ) if ( h !== this.homeOf( sel ) && ! ( hides( ( k ) => this.homeOf( k ) === h ) > R.seeLeft ) ) for ( const U of units ) if ( this.homeOf( U.key ) === h ) keep( U, 'fixed' );
      if ( calm ) {
        // what hangs together without the selected part; the rest of the body is where something stays, else the largest
        const pool = units.slice(), sets = [];
        while ( pool.length ) {
          const g = [ pool.shift() ];
          for ( let i = 0; i < g.length; i ++ ) { const n = new Set( g[ i ].ids.flatMap( ( k ) => this.near( k ) ) ); for ( let j = pool.length - 1; j >= 0; j -- ) if ( pool[ j ].ids.some( ( k ) => n.has( k ) ) ) g.push( pool.splice( j, 1 )[ 0 ] ); }
          sets.push( g );
        }
        const most = Math.max( ...sets.map( ( g ) => g.length ) ), any = units.some( ( U ) => U.fixed );
        const rest = sets.filter( ( g ) => ( any ? g.some( ( U ) => U.fixed ) : g.length === most ) || ! g.some( ( U ) => U.ids.some( ( k ) => near.includes( k ) ) ) ).flat().filter( ( U ) => ! U.fixed && ! U.row );
        const by = new Map( rest.map( ( U ) => [ U, hides( ( k ) => U.ids.includes( k ) ) ] ) );
        rest.sort( ( P, Q ) => by.get( P ) - by.get( Q ) );
        const may = ( U ) => { for ( const k of U.ids ) stay.add( k ); };
        if ( calm === 2 ) { for ( const U of units ) if ( ! U.fixed && ! U.row ) { may( U ); keep( U, 'held' ); } rest.length = 0; }
        // (the least first, as long as they hide no more than most all together)
        const fill = ( list, most_ ) => { for ( const U of list ) { may( U ); if ( by.get( U ) > 0 && hides( ( k ) => stay.has( k ) ) > most_ ) { for ( const k of U.ids ) stay.delete( k ); break; } } };
        const touch = ( U ) => U.ids.some( ( k ) => near.includes( k ) );
        fill( rest.filter( touch ), R.calmTouch );
        fill( rest.filter( ( U ) => ! touch( U ) ), hides( ( k ) => stay.has( k ) ) + R.calmLeft );
        for ( const U of rest ) if ( stay.has( U.key ) ) keep( U, 'held' ); else if ( touch( U ) ) slight.add( U );
      }
    }
    const inSel = ( U, v ) => U.ids.some( ( k ) => this.hits( k, v, sel, zero ) );
    // the straight way from home to v (the animation's) does not pass through the selected part:
    // asked every cube's length on the way
    const path = ( U, v ) => { const n = Math.ceil( len( v ) / VOX ); for ( let i = 1; i < n; i ++ ) { const x = mul( v, i / n ); if ( U.ids.some( ( k ) => this.sweeps( k, x, sel ) ) ) return false; } return true; };
    const selOut = this.out.get( sel ) || null;
    const selGroup = this.groupOf.get( sel ), selBase = selGroup && selGroup.base !== sel ? selGroup.base : null;
    // none of it is left in the selected part (a tooth in its socket: out of it altogether)
    const out = ( U, v ) => ! U.touch || ! U.ids.some( ( k ) => overlap( this.solid( k ), A, v[ 0 ], v[ 1 ], v[ 2 ], 2 ) > 2 );
    const inside = ( U, v ) => U.ids.reduce( ( n, k ) => n + overlap( this.solid( k ), A, v[ 0 ], v[ 1 ], v[ 2 ] ), 0 );
    // (what stands beyond a row leaves a visible gap to it: it is clear a little nearer too)
    const short = ( v ) => { const l = len( v ); return l > R.seeGapMin ? mul( v, 1 - R.seeGapMin / l ) : zero; };
    const free = ( U, v ) => ! placed.some( ( Q ) => ! same( Q.v, v ) && this.unitsHit( U, v, Q, Q.v ) || Q.row && ! still( v ) && this.unitsHit( U, short( v ), Q, Q.v ) );
    for ( const U of units ) {
      if ( U.done ) continue;
      yield;
      const T = mid && ! U.row ? unitOf.get( this.twin.get( U.key ) ) : null, pair = T && T !== U && T.ids.length === U.ids.length ? T : null;
      const touch = U.touch = U.ids.some( ( k ) => near.includes( k ) );
      if ( pair ) pair.touch = touch;
      // (a region with `even`, a foot: what stands around goes too, so that no bone is left
      // standing between two that move)
      const gap = touch || R.even > 0 && U.ids.some( ( k ) => this.apartness( sel, k, 4 * S.R ) < 4 * S.R ) ? clamp( R.seeGapK * Math.min( S.R, U.R ), R.seeGapMin, R.seeGapMax ) : 0;
      // (idle: a part of another region than the selected part's that need not go, out of the gap's reach or further
      // than seeFar, and not in front of the selected part: the body under a skull; also all of a limb (a region
      // without a mirror image) that does not touch it, so that the arm beside a vertebra stays in one piece. It
      // goes along with what it hangs on and has no say in where that goes, see _pieces: it pulled half of the skull
      // to itself, away from the half that made room for a tooth)
      if ( R.seePieces > 0 && ! touch && this.homeOf( U.key ) !== this.homeOf( sel ) && ( gap === 0 || ! this.homeOf( U.key ).mid || ! U.ids.some( ( k ) => this.apartness( sel, k, R.seeFar ) < R.seeFar ) ) && ! covers( U.ids, zero ) ) { U.idle = U.done = true; continue; }
      // (a mirrored pair goes as mirror images: a place is right when it is right for both)
      const ok1 = ( X, v ) => ! inSel( X, v ) && out( X, v ) && free( X, v ) && ! covers( X.ids, v, X.row ? R.seeRow : 1 );
      const ok = ( v ) => ok1( U, v ) && ! ( pair && ( ! ok1( pair, still( v ) ? zero : this.mirror( v ) ) || ! still( v ) && this.unitsHit( U, v, pair, this.mirror( v ) ) ) );
      U.gap = gap; if ( pair ) pair.gap = gap;
      if ( gap > 0 || ! ok( zero ) ) {
        // its own line, and the directions near it
        let own = unit( sub( U.c, S.c ) ) || unit( sub( U.c, this.mc ) ) || this.up;
        const flat = ( d ) => { if ( d && mid && ! pair && ( U.row || this.onMid( U.key ) ) ) { d = d.slice(); d[ this.mid.axis ] = 0; d = unit( d ); } return d && this.flatSide( d, U.ids ); };
        own = flat( U.way || own ) || this.up;
        const ways = [ own ];
        for ( const x of [ ...eyes.map( ( e ) => unit( sub( own, mul( e, dot( own, e ) ) ) ) ), ...( touch ? this.longWays( U.key ) : [] ), ...DIRS ] ) { const d = flat( x ); if ( d && ! ways.some( ( y ) => dot( y, d ) > 0.995 ) ) ways.push( d ); }
        const cost = ( d ) => 1 + R.seeTurn * ( 1 - dot( d, own ) );
        ways.sort( ( a, b ) => cost( a ) - cost( b ) );
        const most = 1.5 * ( S.R + U.R ) + 0.1, home = touch ? inside( U, zero ) : 0;
        // (the selected part's own way out, the other way round: what holds it, a jaw around its
        // tooth, lets it go by drawing back along that way)
        if ( touch && selOut ) { const d = flat( mul( selOut, - 1 ) ); if ( d && ! ways.some( ( y ) => dot( y, d ) > 0.995 ) ) ways.push( d ); }
        ways.sort( ( a, b ) => cost( a ) - cost( b ) );
        let best = null, further = null;
        // A part moves to its place on a straight line from home (the animation): first only the
        // ways on which it never passes through the selected part on the way (a jaw does not
        // slide through its tooth, nor the teeth through their jaw); only when there is none, as
        // before, also the ways that pass through and come out beyond.
        // A part in a socket (a member of a group of the data, with its own way out: a tooth) is
        // let go by what holds it, the group's base, drawing back along that way, or near it
        // (sock); first so that nothing of the unit passes through it, then so that at least the
        // base does not (the teeth beside it may brush it).
        const sock = selBase && selOut && U.ids.includes( selBase ) ? flat( mul( selOut, - 1 ) ) : null;
        // What stands in front of the selected part's way out and touches it (the other jaw in
        // front of a tooth's crown) gives way along that way, ahead of it: the mirror of sock.
        const faceDir = touch && selOut && ! sock ? this.facing( sel, U.ids ) || unit( sub( U.c, S.c ) ) : null;
        const ahead = faceDir && dot( faceDir, selOut ) > 0.2 ? flat( selOut ) : null;
        // The members of a selected base (a jaw's teeth, a row) leave it along their own way out
        // (the mean of the data's ways out: straight out of their sockets), within about 20
        // degrees of it (row), the way itself first by far, never a way that scores better only
        // because it is shorter; only when none of those is clear, the other ways as before.
        const rowWay = ! sock && U.row && U.way ? flat( U.way ) : null, axis = sock || ahead || rowWay;
        const cone = axis ? [ axis ] : [];
        if ( axis ) {
          const wide = sock || ahead;
          for ( const k of wide ? [ 0.35, 0.7 ] : [ 0.12, 0.24, 0.36 ] ) for ( const e of DIRS ) { const d = flat( [ axis[ 0 ] + k * e[ 0 ], axis[ 1 ] + k * e[ 1 ], axis[ 2 ] + k * e[ 2 ] ] ); if ( d && dot( d, axis ) >= ( wide ? 0 : R.seeRowCone ) && ! cone.some( ( y ) => dot( y, d ) > 0.995 ) ) cone.push( d ); }
          cone.sort( ( a, b ) => dot( b, axis ) - dot( a, axis ) );
        }
        for ( const mode of sock ? [ 'sock', 'sockBase', 'strict', 'loose' ] : ahead ? [ 'ahead', 'strict', 'loose' ] : rowWay ? [ 'row', 'strict', 'loose' ] : [ 'strict', 'loose' ] ) {
          const strict = mode !== 'loose', only = mode === 'sockBase' ? [ selBase ] : U.ids, inCone = mode !== 'strict' && mode !== 'loose';
          const pathOk = ( X, v ) => { const n = Math.ceil( len( v ) / VOX ); for ( let i = 1; i < n; i ++ ) { const x = mul( v, i / n ); if ( X.ids.some( ( k ) => only.includes( k ) && this.sweeps( k, x, sel ) ) ) return false; } return true; };
          for ( const d of inCone ? cone : ways ) {
            if ( best && mode === 'row' ) break; // (the way nearest the way out wins, however far it has to go)
            const f = inCone ? 1 + ( mode === 'row' || mode === 'ahead' ? 10 : R.seeTurn ) * ( 1 - dot( d, axis ) ) : cost( d );
            let through = 0, push = 0;
            // (ahead: as far as the selected part's own rail is long, so that it can come out on it)
            const t0 = mode === 'ahead' ? Math.max( gap, clamp( R.railK * S.R, R.railMin, R.railMax ) ) : gap;
            for ( let t = t0; t <= most; t += step ) {
              if ( best && ( t + R.seeThrough * through + R.seePush * push ) * f >= best.f ) break;
              const v = mul( d, t );
              if ( touch && inside( U, v ) > 1.3 * home + 4 || inSel( U, v ) ) { if ( strict && only.some( ( k ) => U.ids.includes( k ) && this.sweeps( k, v, sel ) ) ) break; through += step; if ( inSel( U, v ) ) continue; }
              if ( U.ids.some( ( k ) => this.crosses( [ k ], v ) ) ) break;
              if ( ok( v ) ) {
                if ( strict && ! ( pathOk( U, v ) && ( ! pair || path( pair, this.mirror( v ) ) ) ) ) break; // (the way in between runs through it: so does every longer one)
                best = { v, f: ( t + R.seeThrough * through + R.seePush * push ) * f }; break;
              }
              // (a way through parts that have not gone yet would push them all: a free way is better)
              if ( units.some( ( Q ) => ! Q.done && Q !== U && Q !== pair && this.unitsHit( U, v, Q, zero ) ) ) push += step;
            }
          }
          // (several regions: what holds the selected part may have to go a long way along its line to get round a
          // region that stays, the jaw round the neck; another way is taken then, where one is much shorter)
          if ( best && inCone && this.many && len( best.v ) > R.seeGapMax + 2 * R.seeFurther ) { further = further || best; best = null; continue; }
          if ( best ) break;
        }
        const turned = further && best && len( best.v ) < 0.6 * len( further.v );
        if ( further && ! turned ) best = further;
        // (the still plan: the vertebra above, held by the ribs and the rest of the spine, could only leave far away: it stays)
        if ( best && slight.has( U ) && len( best.v ) > R.seeGapMax + 2 * R.seeFurther && this.covered( sel, eye, new Map(), ( k ) => ! stay.has( k ) && ! U.ids.includes( k ) ) <= R.calmHold ) { best = null; for ( const X of pair ? [ U, pair ] : [ U ] ) { X.held = true; X.gap = 0; for ( const k of X.ids ) stay.add( k ); } }
        U.lead = ! turned && ! U.held && ( sock || ahead ) || null; if ( pair ) pair.lead = U.lead && this.mirror( U.lead );
        if ( best ) { U.v = best.v; U.kind = touch ? 'near' : 'out'; }
        else if ( ! U.held && gap > 0 && ! inSel( U, mul( own, gap ) ) && free( U, mul( own, gap ) ) ) { U.v = mul( own, gap ); U.kind = 'near'; }
      }
      U.done = true; placed.push( U );
      if ( pair && ! pair.done ) { pair.v = still( U.v ) ? zero : this.mirror( U.v ); pair.kind = U.kind; pair.done = true; placed.push( pair ); }
    }
    // The pieces (seePieces, the default): what hangs together goes together. Every set of parts
    // that touch each other (all of the region but the selected part, at first) tries to go as one
    // piece by one offset: along the way most of it wants to go (the mean of the units' own
    // offsets above, by size), else along one unit's own way, as short as clears the selected
    // part, the view and what has gone before, without passing through the selected part on the
    // way. A piece that cannot is split in two by the ways its units want to go (two means of
    // their directions; each half again in the parts that still hang together), and so on, down
    // to single units, which keep their own offsets. So the skull goes away from a cheekbone in
    // one piece, and splits in two at a tooth: the upper skull up, the jaw down.
    // (a unit with a mirror image, or on the midline; a limb drawn on one side only has none and goes its own way)
    const mirrors = ( U ) => this.homeOf( U.key ).mid;
    // (a limb of another region than the selected part's stays in one piece: the collar bone takes the arm along)
    const tied = ( P, Q ) => R.seePieces > 0 && this.homeOf( P.key ) === this.homeOf( Q.key ) && ! mirrors( P ) && this.homeOf( P.key ) !== this.homeOf( sel );
    let pieceList;
    if ( R.seePieces > 0 ) pieceList = yield* this._pieces( { sel, S, R, units, unitOf, mid, mirrors, inSel, out, covers, path, short, each: calm ? R.calmPart : 0, tied } );
    else {
    // The groups: parts that touch each other and go much the same way go as one piece, by one
      // offset (the line from the selected part to the middle of the group first, then the mean of
      // their own offsets, then the longest). Two pieces become one, the most alike first, when the
      // whole piece still clears the selected part and everything around it, and none of its parts
      // goes off its own line by more than about 45 degrees (seeGroup: the cosine) or much further
      // than it had to. Around a part on the midline the mirrored pieces are joined together.
      let blocks = units.filter( ( U ) => ! still( U.v ) ).map( ( U ) => ( { us: [ U ], v: U.v } ) );
      const own = new Map( blocks.map( ( B ) => [ B.us[ 0 ], B.v ] ) ), blockOf = new Map( blocks.map( ( B ) => [ B.us[ 0 ], B ] ) );
      // (a part whose own way did not pass through the selected part keeps to such ways in a piece too)
      const keeps = ( U, x ) => { if ( U.clean === undefined ) U.clean = ! own.has( U ) || path( U, own.get( U ) ); return ! U.clean || path( U, x ); };
      const mate = ( U ) => ( mid ? unitOf.get( this.twin.get( U.key ) ) || U : U );
      const pairs = [], plus = ( a, b ) => [ a[ 0 ] + b[ 0 ], a[ 1 ] + b[ 1 ], a[ 2 ] + b[ 2 ] ];
      for ( let i = 0; i < blocks.length; i ++ ) for ( let j = i + 1; j < blocks.length; j ++ ) {
        const P = blocks[ i ].us[ 0 ], Q = blocks[ j ].us[ 0 ];
        if ( P.row || Q.row ) continue; // (a row stays a piece of its own)
        if ( dot( unit( P.v ), unit( Q.v ) ) >= 0.3 && P.ids.some( ( k ) => this.near( k ).some( ( n ) => Q.ids.includes( n ) ) ) ) pairs.push( [ P, Q ] );
      }
      const apart = ( [ P, Q ] ) => len( sub( blockOf.get( P ).v, blockOf.get( Q ).v ) );
      // the piece us goes by v: every part of it is clear of the selected part, the view and the rest
      const fits = ( us, v, others ) => us.every( ( U ) => {
        const o = own.get( U ), a = len( v ), b = len( o );
        return dot( v, o ) >= R.seeGroup * a * b && a <= 1.5 * b + R.seeFurther && a >= U.gap - 1e-9 && ! U.ids.some( ( k ) => this.crosses( [ k ], v ) )
          && ! inSel( U, v ) && out( U, v ) && keeps( U, v ) && ! covers( U.ids, v, U.row ? R.seeRow : 1 ) && ! others.some( ( [ X, w ] ) => ! same( w, v ) && this.unitsHit( U, v, X, w ) || X.row && this.unitsHit( U, short( v ), X, w ) );
      } );
      // (in a large world, perf: two pieces that did not fit together are not asked again until one of them
      // changes, and the joining stops after MERGE_TRIES tries; what is left goes as the pieces it already is)
      const failed = big ? new WeakMap() : null;
      let tries = 0;
      const tried = ( A1, B1 ) => failed && ( failed.get( A1 ) || new Set() ).has( B1 );
      const fail = ( A1, B1 ) => { if ( ! failed ) return; if ( ! failed.has( A1 ) ) failed.set( A1, new Set() ); failed.get( A1 ).add( B1 ); };
      for ( let again = true; again && ! ( big && tries > MERGE_TRIES ); ) {
        again = false;
        pairs.sort( ( a, b ) => apart( a ) - apart( b ) );
        for ( let i = 0; i < pairs.length; i ++ ) {
          const A1 = blockOf.get( pairs[ i ][ 0 ] ), B1 = blockOf.get( pairs[ i ][ 1 ] );
          if ( A1 === B1 ) { pairs.splice( i --, 1 ); continue; }
          if ( tried( A1, B1 ) ) continue;
          if ( big && ++ tries > MERGE_TRIES ) break;
          yield;
          let us = [ ...A1.us, ...B1.us ], ms = us.filter( mirrors ).map( mate );
          const both = mid && ms.some( ( U ) => us.includes( U ) ); // (the piece reaches over the midline)
          if ( both ) { us = [ ...new Set( [ ...us, ...ms ].flatMap( ( U ) => ( blockOf.get( U ) ? blockOf.get( U ).us : [ U ] ) ) ) ]; ms = null; } else if ( ! mid || ! ms.length ) ms = null;
          if ( us.some( ( U ) => ! own.has( U ) ) || ms && ms.some( ( U ) => ! own.has( U ) ) ) continue;
          const flat = ( x ) => { const d = x.slice(); if ( both ) d[ this.mid.axis ] = 0; return unit( d ); };
          let c = zero, m = zero, far = zero, w = 0;
          for ( const U of us ) { c = plus( c, mul( U.c, U.R ) ); w += U.R; m = plus( m, own.get( U ) ); if ( len( blockOf.get( U ).v ) > len( far ) ) far = blockOf.get( U ).v; }
          const set = new Set( ms ? [ ...us, ...ms ] : us ), others = units.filter( ( U ) => ! set.has( U ) ).map( ( U ) => [ U, U.v ] );
          let v = null;
          for ( const d of [ flat( sub( mul( c, 1 / w ), S.c ) ), flat( m ), flat( far ) ] ) {
            for ( const f of d ? [ 1, 1.25, 1.5 ] : [] ) {
              const x = mul( d, len( far ) * f );
              if ( fits( us, x, ms ? [ ...others, ...ms.map( ( U ) => [ U, this.mirror( x ) ] ) ] : others ) && ( ! ms || fits( ms, this.mirror( x ), others ) ) ) { v = x; break; }
            }
            if ( v ) break;
          }
          if ( ! v ) { fail( A1, B1 ); continue; }
          const join = ( list, x ) => { const B = { us: list, v: x }; for ( const U of list ) { U.v = x; blockOf.set( U, B ); } };
          join( us, v );
          if ( ms ) join( ms, this.mirror( v ) );
          again = true;
          break;
        }
      }
      // What hangs on a larger piece goes with it: a piece (or parts still at home that hang
      // together) that does not touch the selected part, beside a moved piece at least twice its
      // size, takes that piece's offset when it is clear of everything there. So a foot is not
      // torn because only some of its bones stood in the way.
      const size = ( us ) => us.reduce( ( n, U ) => n + U.ids.reduce( ( x, k ) => x + this.solid( k ).m, 0 ), 0 );
      const meets = ( P, Q ) => P.ids.some( ( k ) => this.near( k ).some( ( n ) => Q.ids.includes( n ) ) );
      for ( let again = true, n = 0; again && n < 100; n ++ ) {
        again = false;
        const all = [ ...new Set( blockOf.values() ) ], home = units.filter( ( U ) => still( U.v ) && ! U.fixed );
        while ( home.length ) {
          const us = [ home.shift() ];
          for ( let i = 0; i < us.length; i ++ ) for ( let j = home.length - 1; j >= 0; j -- ) if ( meets( us[ i ], home[ j ] ) ) us.push( home.splice( j, 1 )[ 0 ] );
          all.push( { us, v: zero } );
        }
        for ( const B of all ) B.n = size( B.us );
        all.sort( ( a, b ) => a.n - b.n );
        for ( const B of all ) {
          if ( B.us.some( ( U ) => U.touch ) ) continue;
          yield;
          const mine = mid ? B.us.filter( mirrors ).map( mate ) : [], ms = mine.length ? mine : null, both = ms && ms.some( ( U ) => B.us.includes( U ) );
          for ( const Q of all.filter( ( x ) => x.n >= 2 * B.n && ! still( x.v ) && x.us.some( ( X ) => B.us.some( ( U ) => meets( U, X ) ) ) ).sort( ( a, b ) => b.n - a.n ) ) {
            const v = Q.v;
            if ( same( v, B.v ) || both && Math.abs( v[ this.mid.axis ] ) > 1e-9 || dot( v, B.v ) < 0 ) continue;
            const set = new Set( both || ! ms ? B.us : [ ...B.us, ...ms ] ), others = units.filter( ( U ) => ! set.has( U ) ).map( ( U ) => [ U, U.v ] );
            const clear = ( us, x, o ) => us.every( ( U ) => ! inSel( U, x ) && keeps( U, x ) && ! covers( U.ids, x ) && ! U.ids.some( ( k ) => this.crosses( [ k ], x ) ) && ! o.some( ( [ X, w ] ) => ! same( w, x ) && this.unitsHit( U, x, X, w ) ) );
            const two = ms && ! both, mv = two && this.mirror( v );
            if ( ! clear( B.us, v, two ? [ ...others, ...ms.map( ( U ) => [ U, mv ] ) ] : others ) || two && ! clear( ms, mv, others ) ) continue;
            const take = ( us, x, P ) => { for ( const U of us ) { U.v = x; U.kind = U.kind || 'pushed'; blockOf.set( U, P ); } P.us.push( ...us ); };
            take( B.us, v, Q );
            if ( two ) take( ms, mv, all.find( ( x ) => x.us.includes( mate( Q.us[ 0 ] ) ) ) );
            again = true;
            break;
          }
          if ( again ) break;
        }
      }
      blocks = [ ...new Set( blockOf.values() ) ];
      pieceList = blocks;
    }
    if ( this.many && ( R.seePieces > 0 || calm ) && ( yield* this._unhide( { sel, eye, R, units, unitOf, mid, mirrors, inSel, out, path, tied } ) ) ) {
      // (and again as few joints open as these places allow; nothing goes back in front of the selected part)
      stay.clear();
      if ( ! ( R.seePieces > 0 ) ) pieceList = units.map( ( U ) => ( { us: [ U ], v: U.v } ) );
      else {
        const near_ = ( v, w ) => len( sub( v, w ) ) < 1e-6;
        pieceList = [];
        for ( const U of units ) { const P = pieceList.find( ( B ) => near_( B.v, U.v ) ); if ( P ) P.us.push( U ); else pieceList.push( { us: [ U ], v: U.v } ); }
        yield* this._rejoin( { units, placed: pieceList, each: calm ? R.calmPart : 0, tied, mid, mirrors, inSel, out, covers, path, short, near_, meets: ( P, Q ) => P.ids.some( ( k ) => this.near( k ).some( ( n ) => Q.ids.includes( n ) ) ), mate: ( U ) => ( mid ? unitOf.get( this.twin.get( U.key ) ) || U : U ) } );
      }
    }
    if ( calm && R.seePieces > 0 ) yield* this._unhide( { sel, eye, R, units, unitOf, mid, mirrors, inSel, out, path, tied }, true );
    const t1 = now(), to = new Map(), kind = new Map();
    for ( const U of units ) if ( ! still( U.v ) ) for ( const k of U.ids ) { to.set( k, U.v.slice() ); kind.set( k, U.kind ); }
    const left = [];
    for ( let i = 0; i < units.length; i ++ ) { yield; for ( let j = i + 1; j < units.length; j ++ ) if ( this.unitsHit( units[ i ], units[ i ].v, units[ j ], units[ j ].v ) ) left.push( [ units[ i ].key, units[ j ].key ] ); }
    // the rail: the free way of the selected part, for her own hand (its set way out, else the
    // longest, towards the eye first)
    const L = clamp( R.railK * S.R, R.railMin, R.railMax ), given = this.out.get( sel ) || null, rails = [];
    const front = mid && this.mid ? unit( eye.map( ( x, k ) => ( k === this.mid.axis ? 0 : x ) ) ) || eye : eye;
    const free1 = ( d ) => {
      const most = Math.min( L, this.sideRoom( sel, zero, d ) );
      let t = 0;
      while ( t + R.railStep <= most + 1e-9 ) {
        const v = mul( d, t + R.railStep );
        let hit = false;
        for ( const k of this.parts.keys() ) if ( k !== sel && this.solid( k ) && this.hits( sel, v, k, to.get( k ) || zero ) ) { hit = true; break; }
        if ( hit ) break;
        t += R.railStep;
      }
      return t >= most - R.railStep ? most : t;
    };
    let rail = null;
    for ( const d of [ ...( given ? [ given ] : [] ), ...DIRS.filter( ( x ) => ! mid || Math.abs( x[ this.mid.axis ] ) < 1e-9 ).sort( ( a, b ) => dot( b, front ) - dot( a, front ) ) ] ) {
      const n = free1( d );
      if ( n >= R.railShort - 1e-9 && ( ! rail || n > rail.len + 1e-9 ) ) rail = { dir: d.slice(), len: n };
      if ( rail && rail.len >= L - 1e-9 ) break;
    }
    if ( rail ) rails.push( rail );
    return { ...none, near: !! calm, to, kind, units: units.filter( ( U ) => ! still( U.v ) ).map( ( U ) => ( { key: U.key, ids: U.ids, v: U.v.slice(), kind: U.kind, rank: 1, wall: false, far: false } ) ),
      rails, boxed: ! rails.length, way: rail ? { dir: rail.dir, given: rail.dir.every( ( x, k ) => !! given && x === given[ k ] ), blockers: [], tried: 1 } : null, left, eye: eye.slice(), over: this.covered( sel, eye, to ), pieces: pieceList.filter( ( B ) => ! still( B.v ) ).map( ( B ) => B.us.flatMap( ( U ) => U.ids ) ),
      ms: { near: t1 - t0, way: 0, ripple: 0, rails: now() - t1 } };
  }

  // The pieces of aside (see there). c: what aside knows (its closures). Sets every unit's v;
  // its value is the pieces [ { us, v } ] (steps, as _aside's).
  *_pieces( c ) {
    const { sel, S, R, units, unitOf, mid, mirrors, inSel, out, covers, path, short } = c, zero = [ 0, 0, 0 ], step = R.seeStep;
    const own0 = new Map( units.map( ( U ) => [ U, U.v.slice() ] ) );
    const size = new Map( units.map( ( U ) => [ U, U.ids.reduce( ( n, k ) => n + ( this.solid( k ) ? this.solid( k ).m : 0 ), 0 ) ] ) );
    const meets = ( P, Q ) => P.ids.some( ( k ) => this.near( k ).some( ( n ) => Q.ids.includes( n ) ) );
    const mate = ( U ) => ( mid ? unitOf.get( this.twin.get( U.key ) ) || U : U );
    const dirOf = ( U ) => unit( own0.get( U ) ) || unit( sub( U.c, S.c ) ) || this.up;
    const comps = ( list ) => {
      const pool = list.slice(), out_ = [];
      while ( pool.length ) {
        const g = [ pool.shift() ];
        for ( let i = 0; i < g.length; i ++ ) for ( let j = pool.length - 1; j >= 0; j -- ) if ( meets( g[ i ], pool[ j ] ) ) g.push( pool.splice( j, 1 )[ 0 ] );
        out_.push( g );
      }
      return out_;
    };
    const placed = [], done = new Set();
    for ( const U of units ) if ( U.row ) { placed.push( { us: [ U ], v: U.v } ); done.add( U ); }
    const stays = units.filter( ( U ) => U.fixed || U.held );
    if ( stays.length ) { placed.push( { us: stays, v: zero } ); for ( const U of stays ) done.add( U ); }
    const hitsPlaced = ( us, v ) => placed.some( ( P ) => us.some( ( U ) => P.us.some( ( Q ) => this.unitsHit( U, v, Q, P.v ) || Q.row && ! still( v ) && this.unitsHit( U, short( v ), Q, P.v ) ) ) );
    // the piece us (and its mirror image ms, moved by the mirror) by v: clear of everything
    const clear = ( us, v ) => {
      if ( us.some( ( U ) => this.crosses( U.ids, v ) || inSel( U, v ) || ! out( U, v ) ) ) return false;
      if ( covers( us.flatMap( ( U ) => U.ids ), v ) ) return false;
      if ( hitsPlaced( us, v ) ) return false;
      return us.every( ( U ) => path( U, v ) );
    };
    const tryPiece = ( us ) => {
      const two = mid ? us.filter( mirrors ) : [], sym = two.length > 0 && two.every( ( U ) => us.includes( mate( U ) ) );
      const ms = two.length && ! sym ? two.map( mate ) : null;
      if ( ms && ( ms.some( ( U ) => us.includes( U ) || done.has( U ) ) ) ) return null;
      const fl = ( d ) => { if ( ! d ) return null; if ( sym ) { d = d.slice(); d[ this.mid.axis ] = 0; d = unit( d ); } return d && this.flatSide( d, us.flatMap( ( U ) => U.ids ) ); };
      const maxOwn = Math.max( ...us.map( ( U ) => len( own0.get( U ) ) ) );
      if ( maxOwn < 1e-9 && ! hitsPlaced( us, zero ) && ! ( ms && hitsPlaced( ms, zero ) ) ) return { v: zero, ms };
      let m = zero, cc = zero, w = 0;
      for ( const U of us ) { const n = size.get( U ); m = m.map( ( x, i ) => x + own0.get( U )[ i ] * n ); cc = cc.map( ( x, i ) => x + U.c[ i ] * n ); w += n; }
      const mean = fl( unit( m ) ), cands = [];
      const push = ( d ) => { if ( d && ! cands.some( ( y ) => dot( y, d ) > 0.98 ) ) cands.push( d ); };
      push( mean );
      for ( const U of [ ...us ].sort( ( a, b ) => size.get( b ) * len( own0.get( b ) ) - size.get( a ) * len( own0.get( a ) ) ) ) if ( ! still( own0.get( U ) ) ) push( fl( unit( own0.get( U ) ) ) );
      push( fl( unit( sub( mul( cc, 1 / w ), S.c ) ) ) );
      if ( this.many && us.length > 1 ) for ( const d of DIRS ) push( fl( d ) );
      const gap = Math.max( 0, ...us.map( ( U ) => ( U.touch ? U.gap || 0 : 0 ) ) );
      // (no further than the parts that touch the selected part had to go on their own, by half
      // again: a piece that would have to go further is split instead)
      const touching_ = us.filter( ( U ) => U.touch ), ref = touching_.length ? Math.max( ...touching_.map( ( U ) => len( own0.get( U ) ) ) ) : maxOwn;
      const most = Math.max( 1.5 * ref, R.seeGapMax ) + R.seeFurther + gap;
      // (a part that leads, below, goes at least as far as it went on its own)
      let best = null;
      // (what holds the selected part in its socket, or stands in front of its way out, goes that
      // way, or near it: seeLead, about 30 degrees; so a jaw drops off a tooth, never sideways)
      const bound = us.filter( ( U ) => U.lead && ! still( own0.get( U ) ) );
      const along = ( d ) => bound.every( ( U ) => dot( d, U.lead ) >= R.seeLead );
      for ( const d of cands ) {
        if ( ! along( d ) ) continue;
        const f = 1 + R.seeTurn * ( 1 - ( mean ? dot( d, mean ) : 1 ) );
        const least = Math.max( gap, step, ...bound.map( ( U ) => dot( own0.get( U ), d ) ) );
        for ( let t = least; t <= most + 1e-9; t += step ) {
          if ( best && t * f >= best.f ) break;
          const v = mul( d, t );
          if ( us.some( ( U ) => this.crosses( U.ids, v ) ) ) break;
          if ( ! clear( us, v ) ) continue;
          if ( ms && ( ! clear( ms, this.mirror( v ) ) || ms.some( ( U ) => us.some( ( Q ) => this.unitsHit( U, this.mirror( v ), Q, v ) ) ) ) ) continue;
          best = { v, f: t * f };
          break;
        }
      }
      return best ? { v: best.v, ms } : null;
    };
    // two halves of us by the ways their units want to go
    const split = ( us ) => {
      const fold = ( x ) => { if ( ! mid ) return x; const y = x.slice(); y[ this.mid.axis ] = Math.abs( y[ this.mid.axis ] ); return y; };
      const xs = new Map( us.map( ( U ) => [ U, fold( dirOf( U ) ) ] ) );
      const all = us, rest = us.filter( ( U ) => U.idle ); // (the idle follow what they hang on, below)
      if ( rest.length < us.length ) us = us.filter( ( U ) => ! U.idle ); else rest.length = 0;
      const big = [ ...us ].sort( ( a, b ) => size.get( b ) - size.get( a ) )[ 0 ];
      let ca = xs.get( big ), cb = null, lo = 2;
      for ( const U of us ) { const d = dot( xs.get( U ), ca ); if ( d < lo ) { lo = d; cb = xs.get( U ); } }
      if ( lo > 0.98 ) return null;
      let A = [], B = [];
      for ( let it = 0; it < 10; it ++ ) {
        A = []; B = [];
        for ( const U of us ) ( dot( xs.get( U ), ca ) >= dot( xs.get( U ), cb ) ? A : B ).push( U );
        if ( ! A.length || ! B.length ) return null;
        const mean = ( L ) => unit( L.reduce( ( s_, U ) => s_.map( ( x, i ) => x + xs.get( U )[ i ] * size.get( U ) ), zero ) ) || ca;
        ca = mean( A ); cb = mean( B );
      }
      for ( let more = rest.length > 0; more; ) {
        more = false;
        for ( const H of [ A, B ] ) for ( const U of rest.filter( ( X ) => ! A.includes( X ) && ! B.includes( X ) && H.some( ( Y ) => meets( X, Y ) ) ) ) { H.push( U ); more = true; }
      }
      for ( const U of all ) if ( ! A.includes( U ) && ! B.includes( U ) ) ( dot( xs.get( U ), ca ) >= dot( xs.get( U ), cb ) ? A : B ).push( U );
      return [ ...comps( A ), ...comps( B ) ];
    };
    const byNear = ( a, b ) => Math.min( ...a.map( ( U ) => U.d ) ) - Math.min( ...b.map( ( U ) => U.d ) );
    const queue = comps( units.filter( ( U ) => ! done.has( U ) ) ).sort( byNear );
    const put = ( us, v ) => { for ( const U of us ) { U.v = v.slice(); if ( ! still( v ) ) U.kind = U.kind || 'pushed'; done.add( U ); } placed.push( { us, v } ); };
    let guard = 0;
    while ( queue.length && guard ++ < 400 ) {
      yield;
      const us = queue.shift().filter( ( U ) => ! done.has( U ) );
      if ( ! us.length ) continue;
      const r = tryPiece( us );
      if ( r ) { put( us, r.v ); if ( r.ms ) put( r.ms, still( r.v ) ? zero : this.mirror( r.v ) ); continue; }
      // (with the parts of other regions along it cannot: without them)
      const own = us.filter( ( U ) => ! U.idle );
      if ( own.length && own.length < us.length ) {
        const sets = comps( own ), go = sets.length === 1 ? tryPiece( own ) : null;
        if ( go ) { put( own, go.v ); if ( go.ms ) put( go.ms, still( go.v ) ? zero : this.mirror( go.v ) ); queue.unshift( ...comps( us.filter( ( U ) => U.idle ) ) ); continue; }
      }
      const parts_ = us.length > 1 ? split( us ) : null;
      if ( parts_ && parts_.length > 1 ) { queue.unshift( ...parts_.sort( byNear ) ); continue; }
      if ( us.length > 1 ) { queue.unshift( ...us.map( ( U ) => [ U ] ) ); continue; }
      // (a single unit keeps its own place, or the nearest place on its own line that is clear of
      // what has gone before)
      const U0 = us[ 0 ], o = own0.get( U0 ), d0 = unit( o ) || unit( sub( U0.c, S.c ) ) || this.up;
      let v0 = o;
      if ( hitsPlaced( us, o ) ) {
        // (else with a piece beside it, where that is clear)
        // (else with a piece beside it, then with any piece, the nearest to its own place first,
        // where that is clear; else the nearest clear place along its own line or any of the
        // cube's directions: a part wedged between two pieces, the vomer between the upper jaw
        // and the sphenoid, is never left inside one of them)
        // (first a place where it does not stand in front of the selected part; any other only when there is none)
        let see = true, at_ = null;
        const okAt = ( v ) => ! hitsPlaced( us, v ) && ! inSel( U0, v ) && out( U0, v ) && path( U0, v ) && ! this.crosses( U0.ids, v ) && ( ! see || ! covers( U0.ids, v ) );
        const byNear_ = placed.filter( ( P ) => ! P.us.some( ( Y ) => Y.row ) ).sort( ( a, b ) => ( P => P.us.some( ( Y ) => meets( U0, Y ) ) ? 0 : 1 )( a ) - ( P => P.us.some( ( Y ) => meets( U0, Y ) ) ? 0 : 1 )( b ) || len( sub( a.v, o ) ) - len( sub( b.v, o ) ) );
        for ( ; ; see = false ) {
          const Q = byNear_.find( ( P ) => okAt( P.v ) );
          if ( Q ) at_ = Q.v;
          else {
            let best_ = null;
            for ( const d of [ d0, ...DIRS ] ) for ( let t = step; t <= len( o ) + 0.1 && ( ! best_ || len( sub( mul( d, t ), o ) ) < best_.f ); t += step ) {
              const v = mul( d, t );
              if ( okAt( v ) ) { const f = len( sub( v, o ) ); if ( ! best_ || f < best_.f ) best_ = { v, f }; break; }
            }
            if ( best_ ) at_ = best_.v;
          }
          if ( at_ || ! see ) break;
        }
        if ( at_ ) v0 = at_;
      }
      put( us, v0 );
    }
    for ( const U of units ) if ( ! done.has( U ) ) put( [ U ], own0.get( U ) );
    // Then what was left behind on its own joins the larger piece beside it, where it is clear
    // there too (a palatine bone with the upper skull, the back of the skull with the vault, not
    // with the jaw): one part at a time, the smallest first, so that no piece is torn needlessly.
    const sizeOfP = ( P ) => P.us.reduce( ( n, U ) => n + ( U.idle ? 0 : size.get( U ) ), 0 );
    const pieceOf = ( U ) => placed.find( ( P ) => P.us.includes( U ) );
    const near_ = ( v, w ) => len( sub( v, w ) ) < 1e-6;
    const clearOne = ( U, v, skip ) => ! this.crosses( U.ids, v ) && ! inSel( U, v ) && out( U, v ) && ! covers( U.ids, v ) && path( U, v )
      && ! placed.some( ( X ) => X.us.some( ( Y ) => ! skip.includes( Y ) && ( this.unitsHit( U, v, Y, X.v ) || Y.row && ! still( v ) && this.unitsHit( U, short( v ), Y, X.v ) ) ) );
    for ( let again = true, n = 0; again && n < 200; n ++ ) {
      again = false;
      const list = units.filter( ( U ) => ! U.row && ! U.lead && ! U.idle && ! U.fixed && ! U.held ).sort( ( a, b ) => sizeOfP( pieceOf( a ) ) - sizeOfP( pieceOf( b ) ) || size.get( a ) - size.get( b ) );
      for ( const U of list ) {
        yield;
        const P = pieceOf( U ), M = mate( U ), twin = M !== U && ! M.lead ? M : null, PM = twin && pieceOf( twin );
        const others = placed.filter( ( Q ) => Q !== P && ! Q.us.some( ( Y ) => Y.row ) && ! near_( Q.v, P.v ) && sizeOfP( Q ) > sizeOfP( P ) && Q.us.some( ( Y ) => meets( U, Y ) ) ).sort( ( a, b ) => sizeOfP( b ) - sizeOfP( a ) );
        for ( const Q of others ) {
          let QM = null;
          if ( twin ) { const mv = this.mirror( Q.v ); QM = placed.find( ( X ) => near_( X.v, mv ) && X !== PM ); if ( ! QM ) continue; }
          const skip = twin ? [ U, twin ] : [ U ];
          if ( ! clearOne( U, Q.v, skip ) || twin && ( ! clearOne( twin, QM.v, skip ) || this.unitsHit( U, Q.v, twin, QM.v ) ) ) continue;
          const move = ( X, from, to ) => { from.us.splice( from.us.indexOf( X ), 1 ); to.us.push( X ); X.v = to.v.slice(); if ( ! still( X.v ) ) X.kind = X.kind || 'pushed'; };
          move( U, P, Q );
          if ( twin ) move( twin, PM, QM );
          for ( let i = placed.length - 1; i >= 0; i -- ) if ( ! placed[ i ].us.length ) placed.splice( i, 1 );
          again = true;
          break;
        }
        if ( again ) break;
      }
    }
    // In a view of several regions, then: as few joints open as these places allow.
    if ( this.many ) yield* this._rejoin( { units, placed, each: c.each, tied: c.tied, mid, mirrors, inSel, out, covers, path, short, meets, mate, near_ } );
    // Last, what touches nothing (the hyoid, the coccyx, a floating rib without its vertebra) goes along with
    // the part it hangs on (see hanging), where it is clear there, so that it is not left behind in the air.
    // All of them at once, one hangs on another; one that is not clear stays, with what hangs on it and its
    // mirror image, and the rest is asked again. What hangs on the selected part keeps its own place.
    let hang = this.hanging().map( ( H ) => ( { ...H, us: units.filter( ( U ) => H.ids.includes( U.key ) ) } ) )
      .filter( ( H ) => H.on !== sel && ! H.ids.includes( sel ) && H.us.length && ! H.us.some( ( U ) => U.touch || U.row || U.lead || U.fixed ) );
    while ( hang.length ) {
      yield;
      const at = new Map();
      for ( const H of hang ) { const on = unitOf.get( H.on ), v = at.get( on ) || on.v; for ( const U of H.us ) at.set( U, v ); }
      const go = [ ...at.keys() ], bad = hang.find( ( H ) => H.us.some( ( U ) => ! near_( U.v, at.get( U ) ) && ! clearOne( U, at.get( U ), go ) || go.some( ( Q ) => this.unitsHit( U, at.get( U ), Q, at.get( Q ) ) ) ) );
      if ( bad ) { const tw = mid && this.twin.get( bad.ids[ 0 ] ); hang = hang.filter( ( H ) => H !== bad && ! ( tw && H.ids.includes( tw ) ) ); continue; }
      for ( const [ U, v ] of at ) {
        if ( near_( U.v, v ) ) continue;
        const P = pieceOf( U ), Q = placed.find( ( X ) => near_( X.v, v ) );
        P.us.splice( P.us.indexOf( U ), 1 );
        U.v = v.slice(); if ( ! still( v ) ) U.kind = U.kind || 'pushed';
        if ( Q ) Q.us.push( U ); else placed.push( { us: [ U ], v: U.v } );
      }
      for ( let i = placed.length - 1; i >= 0; i -- ) if ( ! placed[ i ].us.length ) placed.splice( i, 1 );
      break;
    }
    return placed;
  }

  // In a view of several regions, after the pieces are placed: for the place v of each piece in turn, the set of parts
  // (with their mirror images at the mirror of v) that should go there too, so that the fewest joints are open. A
  // smallest cut finds it exactly: a joint between a part that goes and one that stays costs one, a part that is not
  // clear of the selected part there cannot go, and a part takes along what it would run into there. What cannot go
  // and what runs into what is asked only of the parts that the cut wants to move, and the cut made again with the
  // answers. The place that closes the most joints goes first, until none closes any.
  *_rejoin( c ) {
    const { units, placed, each, tied, mid, mirrors, inSel, out, covers, path, short, meets, mate, near_ } = c, N = units.length, INF = 1e6;
    const no = new Map( units.map( ( U, i ) => [ U, i ] ) ), twin = units.map( ( U ) => ( mid && mirrors( U ) ? no.get( mate( U ) ) : - 1 ) ); // (-1: no mirror image; itself: on the midline)
    const pairs = [];
    for ( let i = 0; i < N; i ++ ) for ( let j = i + 1; j < N; j ++ ) if ( meets( units[ i ], units[ j ] ) ) pairs.push( [ i, j ] );
    // (the places, by number: what was asked of a part at one of them is asked once)
    const spots = [], spot = ( v ) => { const i = spots.findIndex( ( w ) => near_( v, w ) ); return i >= 0 ? i : spots.push( v ) - 1; };
    const at = units.map( ( U ) => spot( U.v ) ), other = [], mirrored = ( a ) => ( other[ a ] ??= spot( this.mirror( spots[ a ] ) ) );
    const away = ( a ) => ! still( spots[ a ] ); // (each: in the still plan a part that goes from home counts too, not only the joints)
    const mayGo = new Map(), runs = new Map();
    const may = ( i, a ) => {
      const k = i * 1024 + a; let r = mayGo.get( k );
      if ( r === undefined ) { const U = units[ i ], v = spots[ a ]; mayGo.set( k, r = ! U.row && ! U.lead && ! U.fixed && ! ( U.touch && len( v ) < ( U.gap || 0 ) - 1e-9 ) && ! this.crosses( U.ids, v ) && ! inSel( U, v ) && out( U, v ) && ! covers( U.ids, v ) && path( U, v ) ); }
      return r;
    };
    const hit = ( i, a, j, b ) => {
      const k = ( ( i * N + j ) * 1024 + a ) * 1024 + b; let r = runs.get( k );
      if ( r === undefined ) { const U = units[ i ], Q = units[ j ], v = spots[ a ], w = spots[ b ]; runs.set( k, r = !! ( this.unitsHit( U, v, Q, w ) || Q.row && ! still( v ) && this.unitsHit( U, short( v ), Q, w ) ) ); }
      return r;
    };
    // the parts to go so that the fewest joints are open: to[ i ] the place of part i, can[ i ] whether it may go
    // there, along: [ i, j ] j goes if i goes
    const cut = ( to, can, along ) => {
      const src = N, end = N + 1, cap = Array.from( { length: N + 2 }, () => new Map() ), one = new Float64Array( N );
      const arc = ( a, b, x ) => { if ( x > 0 ) { cap[ a ].set( b, ( cap[ a ].get( b ) || 0 ) + x ); if ( ! cap[ b ].has( a ) ) cap[ b ].set( a, 0 ); } };
      for ( const [ i, j ] of pairs ) {
        const A = at[ i ] !== at[ j ], B = can[ j ] ? at[ i ] !== to[ j ] : A, C = can[ i ] ? to[ i ] !== at[ j ] : A, D = can[ i ] ? ( can[ j ] ? to[ i ] !== to[ j ] : C ) : B;
        one[ i ] += C - A; one[ j ] += D - C; arc( j, i, B + C - A - D );
      }
      if ( each ) for ( let i = 0; i < N; i ++ ) if ( can[ i ] ) one[ i ] += each * ( away( to[ i ] ) - away( at[ i ] ) );
      for ( let i = 0; i < N; i ++ ) {
        if ( ! can[ i ] ) arc( i, end, INF ); else if ( at[ i ] === to[ i ] ) arc( src, i, INF );
        if ( one[ i ] > 0 ) arc( i, end, one[ i ] ); else arc( src, i, - one[ i ] );
      }
      for ( const [ i, j ] of along ) arc( i, j, INF );
      for ( ;; ) {
        const from = new Map( [ [ src, - 1 ] ] ), q = [ src ];
        for ( let h = 0; h < q.length && ! from.has( end ); h ++ ) for ( const [ b, x ] of cap[ q[ h ] ] ) if ( x > 0 && ! from.has( b ) ) { from.set( b, q[ h ] ); q.push( b ); }
        if ( ! from.has( end ) ) return units.map( ( U, i ) => i ).filter( ( i ) => from.has( i ) && can[ i ] && at[ i ] !== to[ i ] );
        let f = Infinity; for ( let b = end; b !== src; b = from.get( b ) ) f = Math.min( f, cap[ from.get( b ) ].get( b ) );
        if ( f >= INF ) return [];
        for ( let b = end; b !== src; b = from.get( b ) ) { const a = from.get( b ); cap[ a ].set( b, cap[ a ].get( b ) - f ); cap[ b ].set( a, cap[ b ].get( a ) + f ); }
      }
    };
    for ( let n = 0; n < 60; n ++ ) {
      let best = null;
      const vs = new Set(); placed.forEach( ( P ) => { if ( ! P.us.some( ( U ) => U.row ) ) vs.add( spot( P.v ) ); } );
      for ( const a of vs ) {
        const flat = ! mid || Math.abs( spots[ a ][ this.mid.axis ] ) < 1e-6;
        for ( const s of flat ? [ 0 ] : [ 1, - 1 ] ) {
          // (a place to a side: the parts of that side to it, those of the other side to its mirror, none of the midline)
          const to = units.map( ( U, i ) => ( flat ? a : twin[ i ] < 0 ? ( s > 0 ? a : - 1 ) : twin[ i ] === i ? - 1 : s * ( U.c[ this.mid.axis ] - this.mid.at ) > 0 ? a : mirrored( a ) ) );
          const can = to.map( ( x ) => x >= 0 ), along = []; twin.forEach( ( j, i ) => { if ( j >= 0 && j !== i ) along.push( [ i, j ] ); } );
          if ( each ) for ( const [ i, j ] of pairs ) if ( at[ i ] === at[ j ] && tied( units[ i ], units[ j ] ) ) along.push( [ i, j ], [ j, i ] );
          for ( let ask = 0; ask < 200; ask ++ ) {
            yield;
            const go = cut( to, can, along ), now = at.slice(); for ( const i of go ) now[ i ] = to[ i ];
            const gain = pairs.reduce( ( g, [ i, j ] ) => g + ( at[ i ] !== at[ j ] ) - ( now[ i ] !== now[ j ] ), 0 ) - each * go.reduce( ( g, i ) => g + away( now[ i ] ) - away( at[ i ] ), 0 );
            if ( gain < 1 || best && gain <= best.gain ) break;
            const bad = go.filter( ( i ) => ! may( i, to[ i ] ) );
            if ( bad.length ) { for ( const i of bad ) can[ i ] = false; continue; }
            let more = false;
            for ( const i of go ) for ( let j = 0; j < N; j ++ ) if ( now[ j ] === at[ j ] && now[ j ] !== now[ i ] && hit( i, now[ i ], j, now[ j ] ) ) { along.push( [ i, j ] ); more = true; }
            if ( more ) continue;
            if ( ! flat && go.some( ( i ) => go.some( ( j ) => j > i && now[ i ] !== now[ j ] && hit( i, now[ i ], j, now[ j ] ) ) ) ) break;
            // (what together stands in front of the selected part there: again without the part that covers most of it)
            const b = [ a, ...( flat ? [] : [ mirrored( a ) ] ) ].find( ( x ) => covers( units.filter( ( U, i ) => now[ i ] === x && ! U.row ).flatMap( ( U ) => U.ids ), spots[ x ] ) );
            if ( b === undefined ) { best = { gain, go: go.map( ( i ) => [ i, to[ i ] ] ) }; break; }
            let most; for ( const share of [ 0.5, 0.25, 0.1, 0 ] ) most ??= go.find( ( i ) => now[ i ] === b && covers( units[ i ].ids, spots[ b ], share ) );
            if ( most === undefined ) break;
            can[ most ] = false;
          }
        }
      }
      if ( ! best ) return;
      for ( const [ i, b ] of best.go ) {
        const U = units[ i ], v = spots[ b ], P = placed.find( ( X ) => X.us.includes( U ) ), Q = placed.find( ( X ) => near_( X.v, v ) );
        P.us.splice( P.us.indexOf( U ), 1 );
        U.v = v.slice(); at[ i ] = b; if ( ! still( v ) ) U.kind = U.kind || 'pushed';
        if ( Q ) Q.us.push( U ); else placed.push( { us: [ U ], v: U.v } );
      }
      for ( let i = placed.length - 1; i >= 0; i -- ) if ( ! placed[ i ].us.length ) placed.splice( i, 1 );
    }
  }

  // In a view of several regions, last: what still stands in front of the selected part goes too, with as little of the
  // rest as can be. For a set of the parts that hide it (each alone, all, those to one side) and a way, the nearest
  // place where they no longer do; what they would run into there goes along, and what hangs on them; a region that
  // stays (fixed) is never moved, so a way that leads into one is none. Of all those the one that upsets the view the
  // least (see _aside) is taken, then the next part that hides, until nothing does or none can go.
  // loose: instead, what touches the selected part and still stands there leaves it by the smallest gap, in the same way,
  // where that takes no more than calmLoose: a part that is selected comes free of its neighbours, whether they hide it or not
  *_unhide( c, loose = false ) {
    const { sel, eye, R, units, unitOf, mid, mirrors, inSel, out, path, tied } = c, zero = [ 0, 0, 0 ], e = unit( eye ), axes = this._axes( e ), cell = R.seeCell;
    const own = this._seen( [ sel ], e, axes ), S = this.parts.get( sel ), plus = ( a, b ) => [ a[ 0 ] + b[ 0 ], a[ 1 ] + b[ 1 ], a[ 2 ] + b[ 2 ] ];
    if ( ! own.n ) return false;
    // (what goes keeps clear of an edge around the selected part too, as everywhere in here: the eye may stand a few
    // degrees off the direction that the plan is made for, see look)
    const wide = new Map(), r = Math.round( R.seeEdge / cell );
    for ( const [ q, d ] of own.m ) for ( let i = - r; i <= r; i ++ ) for ( let j = - r; j <= r; j ++ ) { const k = q + i * 8192 + j, was = wide.get( k ); if ( was === undefined || d > was ) wide.set( k, d ); }
    // (the two as grids of depths, for asking quickly; W cells to a row)
    let u0 = Infinity, u1 = - Infinity, w0 = Infinity, w1 = - Infinity;
    for ( const q of wide.keys() ) { const a = q >> 13, b = q & 8191; if ( a < u0 ) u0 = a; if ( a > u1 ) u1 = a; if ( b < w0 ) w0 = b; if ( b > w1 ) w1 = b; }
    const W = w1 - w0 + 1, grid = ( m ) => { const g = new Float32Array( ( u1 - u0 + 1 ) * W ).fill( Infinity ); for ( const [ q, d ] of m ) g[ ( ( q >> 13 ) - u0 ) * W + ( q & 8191 ) - w0 ] = d + 2 * VOX; return g; };
    const mine = grid( own.m ), edge = grid( wide );
    // (the cells of the selected part that the unit hides at v; or how many of it and its edge, no more than most asked for)
    const over = ( U, v, g, hit ) => {
      const P = this._seen( U.ids, e, axes ), du = Math.round( dot( v, axes[ 0 ] ) / cell ) - u0, dw = Math.round( dot( v, axes[ 1 ] ) / cell ) - w0, dd = dot( v, e ), nu = u1 - u0 + 1;
      for ( let i = 0, n = P.n, Q = P.q, D = P.d; i < n; i ++ ) {
        const a = ( Q[ i ] >> 13 ) + du, b = ( Q[ i ] & 8191 ) + dw;
        if ( a >= 0 && a < nu && b >= 0 && b < W && D[ i ] + dd > g[ a * W + b ] && hit( a * W + b ) ) return;
      }
    };
    const no = new Map( units.map( ( U, i ) => [ U, i ] ) ), few = R.seeLeft * own.n;
    // (each of these is asked again and again for the same unit and place: worked out once)
    const once = ( f ) => { const m = units.map( () => new Map() ); return ( U, v ) => { const k = ( ( Math.round( v[ 0 ] * 4000 ) + 4000 ) * 8001 + Math.round( v[ 1 ] * 4000 ) + 4000 ) * 8001 + Math.round( v[ 2 ] * 4000 ) + 4000, l = m[ no.get( U ) ]; let r = l.get( k ); if ( r === undefined ) l.set( k, r = f( U, v ) ); return r; }; };
    const cells = once( ( U, v ) => { const l = []; over( U, v, mine, ( q ) => { l.push( q ); } ); return l; } );
    const some = once( ( U, v ) => { let n = 0; over( U, v, edge, () => ++ n > few ); return n; } );
    const mark = new Uint32Array( mine.length ); let turn = 0;
    const share = ( lists ) => { let n = 0; turn ++; for ( const l of lists ) for ( const q of l ) if ( mark[ q ] !== turn ) { mark[ q ] = turn; n ++; } return n / own.n; };
    const hung = new Map(), pairs = units.map( () => [] ), twin = ( U ) => ( mid && mirrors( U ) ? unitOf.get( this.twin.get( U.key ) ) || U : null );
    if ( R.seePieces > 0 ) for ( const H of this.hanging() ) { const on = unitOf.get( H.on ), us = units.filter( ( U ) => H.ids.includes( U.key ) ); if ( on && us.length && ! us.some( ( U ) => U.fixed || U.row ) ) hung.set( on, [ ...( hung.get( on ) || [] ), ...us ] ); }
    for ( const U of units ) for ( const k of U.ids ) for ( const n of this.near( k ) ) { const Q = unitOf.get( n ); if ( Q && Q !== U ) pairs[ no.get( U ) ].push( Q ); }
    const ways = DIRS.slice(), add = ( d ) => { d = unit( d ); if ( ! ways.some( ( x ) => dot( x, d ) > 0.98 ) ) ways.push( d ); };
    for ( let i = 0; i < 8; i ++ ) for ( const b of [ 0, - 1 ] ) { const a = i * Math.PI / 4; add( plus( plus( mul( axes[ 0 ], Math.cos( a ) ), mul( axes[ 1 ], Math.sin( a ) ) ), mul( e, b ) ) ); }
    // (whether two units run into each other depends only on how far one is moved against the other: asked once,
    // and only where their boxes meet)
    const met = new Map(), box = units.map( ( U ) => [ 0, 1, 2 ].map( ( i ) => [ Math.min( ...U.ids.map( ( k ) => this.solid( k ).min[ i ] ) ) - VOX, Math.max( ...U.ids.map( ( k ) => this.solid( k ).max[ i ] ) ) + VOX ] ) );
    const meet = ( a, v, b, w ) => {
      const A = box[ a ], B = box[ b ], x = v[ 0 ] - w[ 0 ], y = v[ 1 ] - w[ 1 ], z = v[ 2 ] - w[ 2 ];
      if ( A[ 0 ][ 0 ] + x > B[ 0 ][ 1 ] || A[ 0 ][ 1 ] + x < B[ 0 ][ 0 ] || A[ 1 ][ 0 ] + y > B[ 1 ][ 1 ] || A[ 1 ][ 1 ] + y < B[ 1 ][ 0 ] || A[ 2 ][ 0 ] + z > B[ 2 ][ 1 ] || A[ 2 ][ 1 ] + z < B[ 2 ][ 0 ] ) return false;
      const n = a * units.length + b; let m = met.get( n ); if ( ! m ) met.set( n, m = new Map() );
      const k = ( ( Math.round( x * 4000 ) + 2000 ) * 4001 + Math.round( y * 4000 ) + 2000 ) * 4001 + Math.round( z * 4000 ) + 2000;
      let r = m.get( k ); if ( r === undefined ) m.set( k, r = this.unitsHit( units[ a ], v, units[ b ], w ) );
      return r;
    };
    // (and whether a unit may stand at v, and go there)
    const may = once( ( U, v ) => ! this.crosses( U.ids, v ) && ! inSel( U, v ) && out( U, v ) ), way = once( path );
    const first = units.map( ( U, i ) => i ).sort( ( a, b ) => !! ( units[ b ].fixed || units[ b ].row ) - !! ( units[ a ].fixed || units[ a ].row ) ); // (what cannot go is asked first: most ways end there)
    const stuck = new Set(), most = R.seePieces > 0 ? R.showMost : R.showSoft, step = R.seePieces > 0 ? R.seeStep : 2 * R.seeStep, tries_ = ( R.seePieces > 0 ? 5 : 1 ) * R.showTries; let moved = false, lately = [];
    const here = loose ? units.filter( ( U ) => ! U.fixed && ! U.row && this.homeOf( U.key ) === this.homeOf( sel ) && U.ids.some( ( k ) => this.near( sel ).includes( k ) ) ) : [];
    for ( let n = 0; n < 24; n ++ ) {
      const hides = new Map(); for ( const U of units ) { const l = cells( U, U.v ); if ( l.length ) hides.set( U, l ); }
      const before = share( hides.values() );
      if ( before <= R.seeLeft && ! loose ) break;
      // (a soft part deep behind the others: where the last four asked about did not show more of it, the rest will not
      // either; with much of it hidden still, _aside asks for the full plan)
      if ( ! ( R.seePieces > 0 ) && n >= 4 && lately[ n - 4 ] - before < ( before > R.calmTouch ? 0.05 : 0.002 ) ) break;
      lately.push( before );
      const list = loose ? here.filter( ( U ) => ! stuck.has( U ) && len( U.v ) < R.gapMin - 1e-6 ) : [ ...hides.keys() ].filter( ( U ) => ! U.fixed && ! U.row && ! stuck.has( U ) ).sort( ( a, b ) => hides.get( b ).length - hides.get( a ).length );
      if ( ! list.length ) break;
      const U0 = list[ 0 ], from = [ [ U0 ] ], side = ( U, x ) => dot( sub( U.c, S.c ), x ) > 0;
      const start = ( us ) => { if ( ! from.some( ( f ) => f.length === us.length && f.every( ( U ) => us.includes( U ) ) ) ) from.push( us ); };
      if ( ! loose ) start( list );
      if ( ! loose ) for ( const x of axes ) start( list.filter( ( U ) => side( U, x ) === side( U0, x ) ) );
      // (every set and way with the least it can cost, the nearest place where the set no longer hides anything;
      // asked in that order, so that most of them never are)
      const tries = [], least = ( us, d, t ) => ( len( plus( U0.v, mul( d, t ) ) ) / R.calmFar ) ** 2 + us.length * R.calmPart;
      const clears = ( us, by ) => { let m = 0; for ( const U of us ) if ( ( m += some( U, plus( U.v, by ) ) ) > few ) return false; return true; };
      for ( const us of from ) for ( const d of ways ) { yield; for ( let t = loose ? R.gapMin : step; t <= most + 1e-9; t += step ) if ( clears( us, mul( d, t ) ) ) { tries.push( { us, d, t, f: least( us, d, t ) } ); break; } }
      tries.sort( ( a, b ) => a.f - b.f );
      let best = null, asked = 0;
      for ( const { us, d, t: t0, f: f0 } of tries ) {
        if ( best && f0 >= best.f || asked > ( best ? 1 : stuck.size && ! ( R.seePieces > 0 ) ? 5 : 25 ) * tries_ ) break;
        yield;
        for ( let t = t0; t <= most + 1e-9; t += step ) {
          if ( best && least( us, d, t ) >= best.f ) break;
          const by = mul( d, t );
          if ( t > t0 && ! clears( us, by ) ) continue;
          yield;
          // what goes along: each unit that goes -> its new place
          asked ++;
          const go = new Map(), q = []; let bad = false, far = 0;
          const take = ( U, b ) => {
            if ( bad || U.fixed || U.row ) { bad = true; return; }
            const v = plus( U.v, b ), was = go.get( U );
            if ( was ) { if ( ! same( was.v, v ) ) bad = true; return; }
            const T = twin( U );
            if ( T === U && Math.abs( b[ this.mid.axis ] ) > 1e-9 || U.lead && dot( unit( v ) || zero, U.lead ) < R.seeLead || ! may( U, v ) ) { bad = true; return; }
            go.set( U, { v, b } ); q.push( U ); far = Math.max( far, len( v ) );
            if ( ( far / R.calmFar ) ** 2 + go.size * R.calmPart >= ( best ? best.f : loose ? R.calmLoose : Infinity ) ) { bad = true; return; }
            if ( T && T !== U ) take( T, this.mirror( b ) );
            for ( const H of hung.get( U ) || [] ) if ( same( H.v, U.v ) ) take( H, b );
            for ( const L of pairs[ no.get( U ) ] ) if ( ! go.has( L ) && same( L.v, U.v ) && tied( U, L ) ) take( L, b );
          };
          for ( const U of us ) take( U, by );
          for ( let i = 0; i < q.length && ! bad; i ++ ) {
            const { v, b } = go.get( q[ i ] ), a = no.get( q[ i ] );
            for ( const j of first ) {
              if ( bad ) break;
              const g = go.get( units[ j ] );
              if ( j !== a && meet( a, v, j, g ? g.v : units[ j ].v ) ) { if ( g ) bad = true; else take( units[ j ], b ); }
            }
          }
          if ( bad ) continue;
          const after = share( units.map( ( U ) => ( go.has( U ) ? cells( U, go.get( U ).v ) : hides.get( U ) || [] ) ) );
          if ( loose ? after > Math.max( before, R.seeLeft ) : after >= before - 0.005 ) continue;
          let open = 0;
          for ( const [ U, g ] of go ) for ( const Q of pairs[ no.get( U ) ] ) { const h = go.get( Q ), x = ( ! same( g.v, h ? h.v : Q.v ) ) - ( ! same( U.v, Q.v ) ); open += h ? x / 2 : x; }
          const f = open + go.size * R.calmPart + ( far / R.calmFar ) ** 2 + after * R.showOver;
          if ( best && f >= best.f || ! [ ...go ].every( ( [ U, g ] ) => way( U, g.v ) ) ) continue;
          best = { f, go }; break;
        }
      }
      if ( ! best || best.f >= ( loose ? R.calmLoose + before * R.showOver : before * R.showOver ) ) { stuck.add( U0 ); continue; }
      for ( const [ U, g ] of best.go ) { U.v = g.v; U.kind = U.kind || 'pushed'; }
      moved = true;
    }
    return moved;
  }

  // A plan in the mirror of the midline: every part named by its twin (a part with none, on the
  // midline, by itself), every direction and offset mirrored, the lengths as they are.
  mirrorPlan( P ) {
    const id = ( k ) => this.twin.get( k ) || k, M = ( v ) => ( v ? this.mirror( v ) : v );
    const map = ( m ) => new Map( [ ...m ].map( ( [ k, x ] ) => [ id( k ), Array.isArray( x ) ? M( x ) : x ] ) );
    return {
      ...P, sel: id( P.sel ), to: map( P.to ), kind: map( P.kind ),
      units: P.units.map( ( U ) => ( { ...U, key: id( U.key ), ids: U.ids.map( id ), v: M( U.v ) } ) ),
      rails: P.rails.map( ( r ) => ( { ...r, dir: M( r.dir ) } ) ),
      way: P.way ? { ...P.way, dir: M( P.way.dir ), blockers: ( P.way.blockers || [] ).map( id ) } : null,
      stops: ( P.stops || [] ).map( ( [ k, f ] ) => [ id( k ), f ] ),
      pushes: ( P.pushes || [] ).map( ( [ k, ...r ] ) => [ id( k ), ...r ] ),
      left: ( P.left || [] ).map( ( pair ) => pair.map( id ) ),
      shift: M( P.shift ), pieces: P.pieces && P.pieces.map( ( g ) => g.map( id ) ), mirrored: true };
  }

  unplanned() { return this.missing().length ? [] : [ ...this.parts.keys() ].filter( ( k ) => ! this._plans.has( k ) ); }

  // One grid for the whole region at home: in every cube the number (from 1) of the part that
  // fills it.
  _homeGrid() {
    if ( this._all ) return this._all;
    const h = VOX, pad = 2;
    const lo = this.min.map( ( x ) => Math.floor( x / h ) - pad ), n = this.max.map( ( x, k ) => Math.floor( x / h ) - lo[ k ] + 1 + pad );
    const g = new Uint16Array( n[ 0 ] * n[ 1 ] * n[ 2 ] ), nx = n[ 0 ], nxy = n[ 0 ] * n[ 1 ];
    const index = new Map();
    let pi = 0;
    for ( const id of this.parts.keys() ) {
      index.set( id, ++ pi );
      const B = this.solid( id );
      if ( ! B ) continue;
      const bx = B.n[ 0 ], bxy = B.n[ 0 ] * B.n[ 1 ], c = B.cells;
      const dx = B.lo[ 0 ] - lo[ 0 ], dy = B.lo[ 1 ] - lo[ 1 ], dz = B.lo[ 2 ] - lo[ 2 ];
      for ( let i = 0; i < c.length; i ++ ) {
        const q = c[ i ], iz = Math.floor( q / bxy ), r = q - iz * bxy, iy = Math.floor( r / bx ), ix = r - iy * bx;
        g[ ix + dx + nx * ( iy + dy ) + nxy * ( iz + dz ) ] = pi;
      }
    }
    return ( this._all = { g, lo, n, index } );
  }

  // How enclosed the part is, 0 to 1: of the straight lines from its surface cubes (about
  // RULES.look of them) along the cube's 26 directions, the share that meets another part before
  // it leaves the region, everything at home. A part that lies open on one side has about half
  // of them shut; a part inside the region nearly all. walls( id ): the parts those lines meet
  // first, each with its share of all the lines: [ [ id, share ] ], largest first.
  walls( id ) { this.hidden( id ); return this._walls.get( id ) || []; }

  hidden( id ) {
    let hid = this._hidden.get( id );
    if ( hid !== undefined ) return hid;
    const A = this.solid( id );
    if ( ! A || ! A.m ) return 0;
    const first = new Map();
    const { g, lo, n, index } = this._homeGrid(), me = index.get( id ), inv = 1 / VOX, nx = n[ 0 ], ny = n[ 1 ], nz = n[ 2 ], p = A.pts;
    const d = 3 * Math.max( 1, Math.ceil( A.m / this.R.look ) );
    let asked = 0, shut = 0;
    for ( let i = 0, e = A.m * 3; i < e; i += d ) {
      const x0 = p[ i ] * inv - lo[ 0 ], y0 = p[ i + 1 ] * inv - lo[ 1 ], z0 = p[ i + 2 ] * inv - lo[ 2 ];
      for ( let k = 0; k < DIRS.length; k ++ ) {
        const u = DIRS[ k ];
        asked ++;
        for ( let t = 0; ; t ++ ) {
          const ix = Math.floor( x0 + u[ 0 ] * t ), iy = Math.floor( y0 + u[ 1 ] * t ), iz = Math.floor( z0 + u[ 2 ] * t );
          if ( ix < 0 || ix >= nx || iy < 0 || iy >= ny || iz < 0 || iz >= nz ) break;
          const c = g[ ix + nx * ( iy + ny * iz ) ];
          if ( c && c !== me ) { shut ++; first.set( c, ( first.get( c ) || 0 ) + 1 ); break; }
        }
      }
    }
    hid = asked ? shut / asked : 0;
    const ids = [ ...index.keys() ];
    this._walls.set( id, [ ...first ].map( ( [ c, k ] ) => [ ids[ c - 1 ], k / asked ] ).sort( ( a, b ) => b[ 1 ] - a[ 1 ] ) );
    this._hidden.set( id, hid );
    return hid;
  }

  // the lists of touching parts that are still to be made (made ahead too, one at a time)
  unlisted() { return [ ...this.parts.keys() ].filter( ( k ) => this._solid.has( k ) && ! this._near.has( k ) ); }

  // the parts whose solid is still to be made (the viewer makes them ahead, a few at a time)
  missing() { return [ ...this.parts.keys() ].filter( ( k ) => ! this._solid.has( k ) ); }

  // a slim part, a nerve or a vessel: hardly a cube of it lies inside, and it has no more of them than `most`
  slim( k, most ) { const B = this.solid( k ); return !! B && B.m <= most && B.cells.length - B.m <= this.R.frontSlim * B.m; }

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
    // (a view of several layers: two parts whose boxes are well apart there are not asked for their solids)
    if ( this.R.front > 0 ) { const P = this.parts.get( a ), Q = this.parts.get( b ), d = LAX; if ( P.min[ 0 ] + rx > Q.max[ 0 ] + d || Q.min[ 0 ] > P.max[ 0 ] + rx + d || P.min[ 1 ] + ry > Q.max[ 1 ] + d || Q.min[ 1 ] > P.max[ 1 ] + ry + d || P.min[ 2 ] + rz > Q.max[ 2 ] + d || Q.min[ 2 ] > P.max[ 2 ] + rz + d ) return false; }
    const A = this.solid( a ), B = this.solid( b );
    if ( ! A || ! B ) return false;
    const h = A.h;
    if ( A.min[ 0 ] + rx - h > B.max[ 0 ] || A.max[ 0 ] + rx + h < B.min[ 0 ] || A.min[ 1 ] + ry - h > B.max[ 1 ] || A.max[ 1 ] + ry + h < B.min[ 1 ]
      || A.min[ 2 ] + rz - h > B.max[ 2 ] || A.max[ 2 ] + rz + h < B.min[ 2 ] ) return false;
    // (the same two at the same distance are asked about again and again while a plan is made: kept)
    const pair = a + '|' + b; let kept = this._hits.get( pair );
    if ( ! kept ) { if ( this._hits.size > 4000 ) this._hits.clear(); this._hits.set( pair, kept = new Map() ); }
    const at = ( Math.round( rx * 1e5 ) * 200003 + Math.round( ry * 1e5 ) ) * 200003 + Math.round( rz * 1e5 ), was = kept.get( at );
    if ( was !== undefined ) return was;
    const tol = ( n ) => n + this.R.tolAbs + Math.min( n * this.R.tolRel, this.R.tolCap );
    let hm = this.home( a, b, A.stride ), hit = into( A, B, rx, ry, rz, tol( hm[ 0 ] ), tol( hm[ 1 ] ), A.stride );
    if ( ! hit ) { hm = this.home( b, a, B.stride ); hit = into( B, A, - rx, - ry, - rz, tol( hm[ 0 ] ), tol( hm[ 1 ] ), B.stride ); }
    if ( kept.size > 2000 ) kept.clear();
    kept.set( at, hit );
    return hit;
  }
  // whether the boxes of two parts, moved by va and vb, are nearer to each other than d
  within( a, va, b, vb, d ) {
    const P = this.parts.get( a ), Q = this.parts.get( b );
    for ( let x = 0; x < 3; x ++ ) if ( P.min[ x ] + va[ x ] > Q.max[ x ] + vb[ x ] + d || Q.min[ x ] + vb[ x ] > P.max[ x ] + va[ x ] + d ) return false;
    return true;
  }

  // part a moved by va passes through part b (at home) there: more of their cubes in each other
  // than at home (the tolerance of hits), or more cubes inside the other than seeSweep beyond
  // those at home. Looser than hits about the cubes inside, so that a part drawn straight out of
  // its socket, which brushes the wall on the way, does not count; one that cuts through it does.
  sweeps( a, va, b ) {
    const A = this.solid( a ), B = this.solid( b );
    if ( ! A || ! B || still( va ) ) return false;
    const [ rx, ry, rz ] = va, h = A.h;
    if ( A.min[ 0 ] + rx - h > B.max[ 0 ] || A.max[ 0 ] + rx + h < B.min[ 0 ] || A.min[ 1 ] + ry - h > B.max[ 1 ] || A.max[ 1 ] + ry + h < B.min[ 1 ]
      || A.min[ 2 ] + rz - h > B.max[ 2 ] || A.max[ 2 ] + rz + h < B.min[ 2 ] ) return false;
    const tol = ( n ) => n + this.R.tolAbs + Math.min( n * this.R.tolRel, this.R.tolCap );
    let hm = this.home( a, b, A.stride );
    if ( into( A, B, rx, ry, rz, tol( hm[ 0 ] ) + this.R.seeSweep, hm[ 1 ] + this.R.seeSweep, A.stride ) ) return true;
    hm = this.home( b, a, B.stride );
    return into( B, A, - rx, - ry, - rz, tol( hm[ 0 ] ) + this.R.seeSweep, hm[ 1 ] + this.R.seeSweep, B.stride );
  }

  // the parts that touch the part id
  near( id ) { return this._near.get( id ) || run( this._nearSteps( id ) ); }

  // near as steps: a generator that yields after every part it had to look at closely (a broad muscle has
  // dozens of neighbours, and each may need its solid made first); its value is the list
  *_nearSteps( id ) {
    let n = this._near.get( id );
    if ( n ) return n;
    n = [];
    const A = this.solid( id ), con = new Map(), P = this.parts.get( id ), lax = this.R.front > 0;
    if ( A ) for ( const k of this.parts.keys() ) {
      // (a view of several layers: a part whose box is well off this one's is not asked for its solid, so that a
      // pick does not wait for the solids of the whole body)
      if ( lax && k !== id && ! nearBoxes( P, this.parts.get( k ), LAX ) ) continue;
      const B = k !== id && this.solid( k );
      if ( B && touching( A, B ) ) { n.push( k ); con.set( k, Math.max( 1, overlap( A, B ) + overlap( B, A ) ) ); }
      if ( B ) yield;
    }
    this._near.set( id, n );
    this._con.set( id, con );
    return n;
  }

  // What touches nothing else of the world, or only a few parts (the hyoid, the larynx, the coccyx, a floating
  // rib): [ { ids: the parts that hang together, on: the part nearest to them, no further than seeHang } ], from
  // the largest set of parts that hang together outwards, so that `on` stands before what hangs on it.
  // Only in a view of several regions, where the rest of the body goes from under it; a region on its own is
  // left as it was.
  hanging() {
    if ( this._hanging ) return this._hanging;
    if ( ! this.many ) return ( this._hanging = [] );
    const pool = [ ...this.parts.keys() ].filter( ( k ) => this.solid( k ) ), sets = [];
    while ( pool.length ) {
      const g = [ pool.shift() ];
      for ( let i = 0; i < g.length; i ++ ) { const n = this.near( g[ i ] ); for ( let j = pool.length - 1; j >= 0; j -- ) if ( n.includes( pool[ j ] ) ) g.push( pool.splice( j, 1 )[ 0 ] ); }
      sets.push( g );
    }
    sets.sort( ( a, b ) => b.length - a.length );
    const list = [];
    // (sets further off than that from everything stand on their own: the arm beside the skull)
    while ( sets.length ) {
      const held = sets.shift();
      for ( ;; ) {
        let best = null, gap = this.R.seeHang;
        for ( const g of sets ) for ( const a of g ) for ( const b of held ) { const d = this.apartness( a, b, gap ); if ( d < gap ) { gap = d; best = { g, on: b }; } }
        if ( ! best ) break;
        sets.splice( sets.indexOf( best.g ), 1 );
        held.push( ...best.g );
        list.push( { ids: best.g, on: best.on } );
      }
    }
    return ( this._hanging = list );
  }

  // how firmly the parts that touch the part id hold it: id -> the surface cubes the two share
  // at home (at least 1 for a part that touches). The same number both ways.
  con( id ) { this.near( id ); return this._con.get( id ); }

  // How far apart the surfaces of the parts a and b are at home (metres, between cube centres;
  // 0 when they touch), as long as that is under lim; Infinity otherwise.
  apartness( a, b, lim ) {
    if ( this.near( a ).includes( b ) ) return 0;
    const key = a < b ? a + '|' + b : b + '|' + a, c = this._gap.get( key );
    if ( c && c[ 0 ] >= lim ) return c[ 1 ] < lim ? c[ 1 ] : Infinity;
    let A = this.solid( a ), B = this.solid( b ), d = Infinity;
    if ( A && B ) {
      if ( A.m > B.m ) { const t = A; A = B; B = t; }
      // (of the larger part only the cubes within lim of the smaller part's box)
      const x0 = A.min[ 0 ] - lim, y0 = A.min[ 1 ] - lim, z0 = A.min[ 2 ] - lim, x1 = A.max[ 0 ] + lim, y1 = A.max[ 1 ] + lim, z1 = A.max[ 2 ] + lim;
      if ( ! ( B.min[ 0 ] > x1 || B.max[ 0 ] < x0 || B.min[ 1 ] > y1 || B.max[ 1 ] < y0 || B.min[ 2 ] > z1 || B.max[ 2 ] < z0 ) ) {
        const q = B.pts, in_ = [];
        for ( let i = 0, e = B.m * 3; i < e; i += 3 ) if ( q[ i ] >= x0 && q[ i ] <= x1 && q[ i + 1 ] >= y0 && q[ i + 1 ] <= y1 && q[ i + 2 ] >= z0 && q[ i + 2 ] <= z1 ) in_.push( i );
        const p = A.pts, sa = 3 * Math.max( 1, Math.ceil( A.m / GAP_PTS ) ), sb = Math.max( 1, Math.ceil( in_.length / GAP_PTS ) );
        let dd = Infinity;
        for ( let i = 0, e = A.m * 3; i < e; i += sa ) for ( let j = 0; j < in_.length; j += sb ) {
          const k = in_[ j ], dx = p[ i ] - q[ k ], dy = p[ i + 1 ] - q[ k + 1 ], dz = p[ i + 2 ] - q[ k + 2 ], w = dx * dx + dy * dy + dz * dz;
          if ( w < dd ) dd = w;
        }
        d = Math.max( 0, Math.sqrt( dd ) - A.h ); // (between the cubes' faces, about)
      }
    }
    this._gap.set( key, [ lim, d ] );
    return d < lim ? d : Infinity;
  }

  // The direction in which the parts ids face away from the part a: from the side of a that faces
  // them to the side of them that faces a (null when they are not within three cubes of it). For
  // two long bones side by side this is straight across, wherever their centres lie.
  facing( a, ids ) {
    const A = this.solid( a ), mine = [ 0, 0, 0, 0 ], theirs = [ 0, 0, 0, 0 ];
    if ( ! A ) return null;
    for ( const k of ids ) { const B = this.solid( k ); if ( B ) { facingSum( B, A, theirs ); facingSum( A, B, mine ); } }
    if ( ! mine[ 3 ] || ! theirs[ 3 ] ) return null;
    const w = [ theirs[ 0 ] / theirs[ 3 ] - mine[ 0 ] / mine[ 3 ], theirs[ 1 ] / theirs[ 3 ] - mine[ 1 ] / mine[ 3 ], theirs[ 2 ] / theirs[ 3 ] - mine[ 2 ] / mine[ 3 ] ];
    return len( w ) < 0.5 ? null : unit( w );
  }

  // How far the part a goes along dir until none of it is in the part b any more (no more than
  // two of its surface cubes in a cube of b), in steps of the rail's step, up to most.
  exit( a, b, dir, most ) {
    const A = this.solid( a ), B = this.solid( b ), step = this.R.railStep;
    if ( ! A || ! B ) return 0;
    for ( let t = 0; t <= most + 1e-9; t += step ) if ( overlap( A, B, dir[ 0 ] * t, dir[ 1 ] * t, dir[ 2 ] * t, 2 ) <= 2 ) return t;
    return most;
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
    const d = 3 * Math.max( 1, Math.ceil( A.m / this.R.scan ) );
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
      if ( first ) { for ( let u = 1; u <= scene.count; u ++ ) base[ u ] = cnt[ u ] * ( 1 + this.R.tolRel ) + 2; continue; }
      for ( let u = 1; u <= scene.count; u ++ ) if ( cnt[ u ] > base[ u ] && ! met.has( u - 1 ) ) met.set( u - 1, t - step );
      if ( ! inside ) break;
    }
    return met;
  }

  // The spread goes on from where the parts stand now. pos: id -> offset now (the parts not in it
  // are at home). The plan around sel (worked out at home, see plan) is added to those offsets,
  // each unit by as much as it is not yet away from sel along its offset; `again`: it was added
  // before (nothing is added a second time). sel itself stays where it is.
  // Then, until nothing collides: of two parts that have come to collide, and of which one moved
  // in this call, the one further from sel goes a step further away from the other and from sel,
  // with the parts of its group that stand with it. A pair that stands as the plan around sel
  // put it is not asked (the plan vouches for it). When that does not end, the plan around sel
  // is laid out afresh around the place where sel stands (`fell`).
  // The rails: the plan's, each as long as sel can slide from where it stands before the first
  // touch; with none left, the longest of the cube's 26 directions; and, for a part that is off
  // its home, one more straight back to it (`home`: true when the way is clear to the end).
  // Returns { sel, to: id -> offset (every part off its home), rails: [ { dir, len, home? } ],
  //   rest: the offset of sel, left: pairs still colliding, rounds, fell, base: the plan, ms }.
  // hold: ids that stay where they stand, like sel (the parts she moved by hand): the plan is
  //   not added to them, the other part of a colliding pair gives way, and two held parts are
  //   not asked against each other (optional; none by default).
  // own: ids that go along when sel slides, kin: ids that went along with sel when the part they belong to was moved (an
  //   opening world only; none by default).
  planFrom( sel, pos, again = false, hold = null, own = [], kin = [] ) {
    if ( this.R.front > 0 ) return this._frontFrom( sel, pos, again, hold || new Set(), own, kin );
    const t0 = now(), base = this.planned( sel ), R = this.rulesOf( sel ), step = R.railStep, zero = [ 0, 0, 0 ], S = this.parts.get( sel );
    const ids = [ ...this.parts.keys() ].filter( ( k ) => this.solid( k ) );
    const v = new Map(), ver = new Map(), moved = new Set();
    const at = ( k ) => v.get( k ) || zero, bt = ( k ) => ( k === sel ? zero : base.to.get( k ) || zero );
    const plus = ( a, b ) => [ a[ 0 ] + b[ 0 ], a[ 1 ] + b[ 1 ], a[ 2 ] + b[ 2 ] ];
    const set = ( k, o ) => { v.set( k, o ); ver.set( k, ( ver.get( k ) || 0 ) + 1 ); moved.add( k ); };
    for ( const [ k, o ] of pos ) if ( this.parts.has( k ) ) v.set( k, o.slice() );
    const rest = at( sel ).slice();
    const held = ( k ) => k === sel || !! ( hold && hold.has( k ) && pos.has( k ) );
    // (a unit of the plan goes only as much further as it is not already away from sel along its
    // offset, so that the parts do not wander off as one part after another is selected)
    if ( ! again ) for ( const U of base.units ) {
      const a = len( U.v ), d = a > 0 && mul( U.v, 1 / a );
      if ( ! d ) continue;
      let need = 0;
      for ( const k of U.ids ) need = Math.max( need, a - dot( sub( at( k ), rest ), d ) );
      need = Math.min( a, Math.ceil( need / step - 1e-9 ) * step );
      let add = need === a ? U.v : mul( d, need );
      if ( need > 0 && this.crosses( U.ids, plus( at( U.key ), add ) ) ) { const f = this.flatSide( d, U.ids ); add = f ? mul( f, need * dot( f, d ) ) : zero; }
      if ( need > 0 ) for ( const k of U.ids ) if ( ! held( k ) ) set( k, plus( at( k ), add ) );
    }
    const cen = ( k ) => plus( this.parts.get( k ).c, at( k ) );
    const vouched = ( a, b ) => len( sub( sub( at( a ), at( b ) ), sub( bt( a ), bt( b ) ) ) ) < 1e-9;
    const seen = new Map();
    const hit = ( a, b ) => {
      if ( ! moved.has( a ) && ! moved.has( b ) ) return false;
      const k = a + '|' + b, c = seen.get( k ), va = ver.get( a ) || 0, vb = ver.get( b ) || 0;
      if ( c && c[ 0 ] === va && c[ 1 ] === vb ) return c[ 2 ];
      const r = ! vouched( a, b ) && ! ( held( a ) && held( b ) ) && this.hits( a, at( a ), b, at( b ) );
      seen.set( k, [ va, vb, r ] );
      return r;
    };
    const first = () => { for ( let i = 0; i < ids.length; i ++ ) for ( let j = i + 1; j < ids.length; j ++ ) if ( hit( ids[ i ], ids[ j ] ) ) return [ ids[ i ], ids[ j ] ]; return null; };
    let rounds = 0, fell = false;
    const settle = () => {
      const far = new Map();
      let pair = null;
      for ( rounds = 0; ( pair = first() ) && rounds < 400; rounds ++ ) {
        const [ a, b ] = pair, cs = cen( sel );
        const m = held( a ) ? b : held( b ) ? a : len( sub( cen( a ), cs ) ) >= len( sub( cen( b ), cs ) ) ? a : b, o = m === a ? b : a;
        const d1 = unit( sub( cen( m ), cen( o ) ) ) || this.up, d2 = unit( sub( cen( m ), cs ) ) || d1;
        const g = this.groupOf.get( m ), vm = at( m ), bm = bt( m );
        // (a piece of the plan goes whole: the parts it moved as one and that still stand as one)
        const go = ! still( bm ) ? ids.filter( ( k ) => ! held( k ) && same( bt( k ), bm ) && same( at( k ), vm ) )
          : g ? [ g.base, ...g.members ].filter( ( k ) => ! held( k ) && same( at( k ), vm ) ) : [ m ];
        let d = mul( unit( plus( d1, d2 ) ) || d1, step );
        // (never across the side plane: along it instead)
        if ( this.crosses( go, plus( vm, d ) ) ) d = mul( this.flatSide( unit( d ), go ) || this.up, step );
        for ( const k of go ) set( k, plus( at( k ), d ) );
        far.set( m, ( far.get( m ) || 0 ) + step );
        if ( far.get( m ) > 0.08 ) { rounds = 400; break; }
      }
      return ! pair || ! first();
    };
    if ( ! settle() ) {
      // afresh, around the place where sel stands
      fell = true;
      const keep = new Map( ids.filter( ( k ) => k !== sel && held( k ) ).map( ( k ) => [ k, at( k ) ] ) );
      const afresh = () => {
        v.clear();
        for ( const k of ids ) { const o = keep.get( k ) || plus( rest, bt( k ) ); if ( ! still( o ) ) v.set( k, o ); }
        for ( const k of ids ) { ver.set( k, ( ver.get( k ) || 0 ) + 1 ); moved.add( k ); }
      };
      afresh();
      // (and what stands where a held part is makes room for it, as above; when that does not end either, it stays)
      if ( keep.size && ! settle() ) afresh();
    }
    const left = [];
    for ( let i = 0; i < ids.length; i ++ ) for ( let j = i + 1; j < ids.length; j ++ ) if ( hit( ids[ i ], ids[ j ] ) ) left.push( [ ids[ i ], ids[ j ] ] );
    // the rails, from where sel stands
    const L = clamp( R.railK * S.R, R.railMin, R.railMax ), myGroup = this.groupOf.get( sel );
    const slide = ( dir, most, given ) => {
      for ( let t = step; t <= most + 1e-9; t += step ) {
        const o = plus( rest, mul( dir, t ) );
        for ( const k of ids ) {
          if ( k === sel ) continue;
          if ( vouched( sel, k ) && ( given && myGroup && k === myGroup.base || base.kind.get( k ) === 'out' && dot( dir, this.out.get( k ) || zero ) <= 1e-9 ) ) continue;
          if ( this.hits( sel, o, k, at( k ) ) ) return t - step;
        }
      }
      return Infinity;
    };
    const rails = [];
    const measure = ( dir, given ) => { const f = Math.min( slide( dir, L + step, given ) - step, this.sideRoom( sel, rest, dir ) ); return f >= R.railShort - 1e-9 ? { dir: dir.slice(), len: Math.min( L, f ) } : null; };
    base.rails.forEach( ( r, i ) => { const m = measure( r.dir, i === 0 && base.way && base.way.given ); if ( m ) rails.push( m ); } );
    // a buried part's way through (see plan): as long here as in the plan around it
    if ( base.rails[ 0 ] && base.rails[ 0 ].through && rails[ 0 ] && len( sub( rails[ 0 ].dir, base.rails[ 0 ].dir ) ) < 1e-9 ) rails[ 0 ] = { ...rails[ 0 ], len: Math.max( rails[ 0 ].len, base.rails[ 0 ].len ), through: true };
    if ( ! rails.length ) {
      let best = null;
      for ( const dir of DIRS ) { const m = measure( dir, false ); if ( m && ( ! best || m.len > best.len ) ) best = m; }
      if ( best ) rails.push( best );
    }
    const back = len( rest );
    if ( back >= 0.0005 ) {
      const dir = mul( rest, - 1 / back ), f = slide( dir, back, false ), n = f === Infinity ? back : f - step;
      if ( n >= Math.min( back, R.railShort ) - 1e-9 && n > 0 ) { rails.length = Math.min( rails.length, 1 ); rails.push( { dir, len: n, home: f === Infinity } ); } // (two arrows at most)
    }
    const to = new Map();
    for ( const [ k, o ] of v ) if ( ! still( o ) ) to.set( k, o );
    return { sel, to, rails, rest, left, rounds, fell, base, ms: now() - t0 };
  }

  // planFrom in a view of several layers. As after any pick there, sel goes home and the others stand as the plan around it
  // has them; only what was moved by hand (hold) stays where it was put. When one of those stands in sel's place, sel stops
  // on its way home where it is free of it, and the others stand around it there. Another part that would stand in one goes
  // on, with its group or set, until it does not, frontOn at most: on its own line, or away from that part, whichever frees
  // it sooner. A bone that neither frees goes any way that does, a little farther if it has to: it must not end in the one
  // that was slid. again: this spread was laid out before, and nothing moves. kin: a tooth picked in a jaw that was moved by
  // hand stays where it went with it, and the jaw and its other teeth open up around it there.
  // (Until 2026-12-23 the plan was added to the last one, and all that ran into anything was pushed on step by step. Soft
  // parts lie in one another in every opening, so that never came to its end: it held the page for one to three seconds, and
  // then the whole body was laid out around the place where sel stood, a few centimetres away from the part moved by hand.)
  _frontFrom( sel, pos, again, hold, own, kin ) {
    const t0 = now(), base = this.planned( sel ), R = this.rulesOf( sel ), step = R.railStep, on = 0.004, zero = [ 0, 0, 0 ], S = this.parts.get( sel ), ids = [ ...this.parts.keys() ];
    const held = ( k ) => hold.has( k ) && pos.has( k ), here = ( k ) => ! this.shown || this.shown( k ), stay = again ? [] : ids.filter( ( k ) => k !== sel && held( k ) );
    let rest = again || held( sel ) ? pos.get( sel ) || zero : zero, shift = zero;
    if ( ! again && ! held( sel ) && pos.has( sel ) ) {
      const p = pos.get( sel ), d = len( p );
      for ( let t = 0; stay.some( ( h ) => this.hits( sel, shift, h, pos.get( h ) ) ) && t < d; ) { t = Math.min( d, t + on ); shift = mul( p, t / d ); }
      rest = shift;
    }
    const v = new Map(), left = [], done = new Set(), at = ( k ) => v.get( k ) || zero, mine = this.groupOf.get( sel );
    for ( const k of ids ) { const o = k === sel ? rest : again || held( k ) ? pos.get( k ) : plus3( kin.includes( k ) ? rest : shift, base.to.get( k ) || zero ); if ( o && ! still( o ) ) v.set( k, o.slice() ); }
    const bones = stay.length + kin.length ? ids.filter( ( k ) => ! this.soft.has( k ) && here( k ) ) : [];
    for ( const h of [ ...stay, ...( again ? [] : kin ) ] ) for ( const k of ids ) {
      if ( k === sel || done.has( k ) || held( k ) || kin.includes( k ) || ! here( k ) || ( mine && mine.base === sel && mine.members.includes( k ) ) || ! this.hits( k, at( k ), h, at( h ) ) ) continue;
      const g = this.groupOf.get( k ), U = ( g ? [ g.base, ...g.members ] : this.sets.find( ( l ) => l.includes( k ) ) || [ k ] ).filter( ( x ) => x !== sel && ! held( x ) );
      let c = zero; for ( const x of U ) { c = plus3( c, mul( this.parts.get( x ).c, 1 / U.length ) ); done.add( x ); }
      const lines = [ sub( c, S.c ), sub( plus3( c, at( k ) ), plus3( this.parts.get( h ).c, at( h ) ) ) ].map( unit ).filter( Boolean );
      // (a bone goes into no other bone for it)
      const free = ( o ) => U.every( ( x ) => { const p = plus3( at( x ), o ); return ! this.hits( x, p, sel, rest ) && ! stay.some( ( b ) => this.hits( x, p, b, at( b ) ) ) && ! kin.some( ( b ) => this.hits( x, p, b, at( b ) ) )
        && ( this.soft.has( x ) || ! bones.some( ( b ) => ! U.includes( b ) && this.hits( x, p, b, at( b ) ) && ! this.hits( x, at( x ), b, at( b ) ) ) ); } );
      // (nor does it come to stand before sel, as long as there is a way on which it does not)
      const hides = ( o ) => this.covered( sel, this.eye || this.eyes[ 0 ] || [ 0, 0, 1 ], new Map( [ [ sel, rest ], ...U.map( ( x ) => [ x, plus3( at( x ), o ) ] ) ] ), ( x ) => ! U.includes( x ) || ! here( x ) ), most0 = Math.max( hides( zero ), this.R.frontVeilLeft ), clear = ( o ) => hides( o ) <= most0;
      const look = ( dirs, most ) => { let any = null; for ( let t = on; t <= most + 1e-9; t += on ) for ( const d of dirs ) { const o = mul( d, t ); if ( this.crosses( U, plus3( at( k ), o ) ) || ! free( o ) ) continue; if ( clear( o ) ) return o; any ||= o; } return any; };
      let to = look( lines, this.R.frontOn );
      if ( ( ! to || ! clear( to ) ) && U.some( ( x ) => ! this.soft.has( x ) ) ) { const o = look( DIRS, 1.25 * this.R.frontOn ); if ( o && ( ! to || clear( o ) ) ) to = o; }
      if ( to ) for ( const x of U ) v.set( x, plus3( at( x ), to ) ); else left.push( [ k, h ] );
    }
    // the rails, from where sel stands: the plan's own, else the longest free way; and one straight back home. (own goes along)
    const L = clamp( R.railK * S.R, R.railMin, R.railMax ), back = len( rest ), goes = [ sel, ...own ];
    const about = ids.filter( ( k ) => ! goes.includes( k ) && goes.some( ( g ) => this.within( g, rest, k, at( k ), Math.max( L, back ) + LAX ) ) );
    const room = ( dir, most ) => { let t = 0; while ( t < most - 1e-9 ) { const n = Math.min( most, t + step ), o = plus3( rest, mul( dir, n ) ); if ( about.some( ( k ) => goes.some( ( g ) => this.hits( g, o, k, at( k ) ) ) ) ) break; t = n; } return t; };
    const measure = ( dir ) => { const n = room( dir, Math.min( L, this.sideRoom( sel, rest, dir ) ) ); return n >= R.railShort - 1e-9 ? { dir: dir.slice(), len: n } : null; };
    const rails = base.rails.map( ( r ) => measure( r.dir ) ).filter( Boolean );
    if ( ! rails.length && base.rails.length ) { const best = DIRS.map( measure ).reduce( ( a, r ) => ( r && ( ! a || r.len > a.len + 1e-9 ) ? r : a ), null ); if ( best ) rails.push( best ); }
    if ( back >= 0.0005 ) { const dir = mul( rest, - 1 / back ), n = room( dir, back ); if ( n > 0 && n >= Math.min( back, R.railShort ) - 1e-9 ) { rails.length = Math.min( rails.length, 1 ); rails.push( { dir, len: n, home: n >= back } ); } }
    return { sel, to: v, rails, rest: rest.slice(), left, rounds: done.size, fell: ! again, base, ms: now() - t0 };
  }

  // planFrom as the viewer asks it: { pos, back, again, hold, own, kin }. back (or null): sel was slid out before, from this place. Where
  // that place is still free, sel counts from there: its rails are measured from it, not from where it stands, so that
  // selecting it again never makes a rail longer (back: true in the answer). When other parts have come to stand there, it
  // counts from where it stands, like any part that is off its home.
  more( sel, ask ) {
    if ( this.moreKept( sel, ask ) ) return this._more.answer;
    const pos = new Map( ask.pos );
    if ( ask.back ) pos.delete( sel );
    // (several layers: the others stand elsewhere in a moment, only what was moved by hand stays, see _frontFrom)
    const back = !! ask.back && this.free( sel, ask.back, this.R.front > 0 ? new Map( [ ...pos ].filter( ( [ k ] ) => ask.hold.includes( k ) ) ) : pos );
    if ( back && dot( ask.back, ask.back ) >= 1e-18 ) pos.set( sel, ask.back );
    return { ...this.planFrom( sel, back ? pos : ask.pos, ask.again, new Set( ask.hold ), ask.own, ask.kin ), back };
  }
  // its answer is there already (made elsewhere, see take)
  moreKept( sel, ask ) { return !! this._more && this._more.key === this._moreKey( sel, ask ); }
  _moreKey( sel, ask ) { return JSON.stringify( [ sel, [ ...ask.pos ], ask.back, ask.again, ask.hold, ask.own, ask.kin ] ) + this._planKey(); }

  // The part sel, moved by off, is in no other part as they stand (pos: id -> offset; the parts
  // not in it are at home). Not asked: its own group's base, and the members of the group it is
  // the base of (the data vouches for the sockets).
  free( sel, off, pos ) {
    const zero = [ 0, 0, 0 ], g = this.groupOf.get( sel );
    for ( const k of this.parts.keys() ) {
      if ( k === sel || ( ! ( this.R.front > 0 ) && ! this._solid.get( k ) ) ) continue; // (several layers: a solid is made when the boxes are near, see hits)
      if ( g && g === this.groupOf.get( k ) && ( g.base === sel || g.base === k ) ) continue;
      if ( this.hits( sel, off, k, pos.get( k ) || zero ) ) return false;
    }
    return true;
  }

  // The places of every part around the selected part sel.
  // 1. Units: a group of the data moves as one; when sel is its base, every member is on its own;
  //    when sel is a member, the others stay one unit.
  // 2. Every unit has one direction, away from sel: from the point of sel's surface nearest to
  //    the unit's centre towards that centre (then from sel's centre, from the region's centre,
  //    up); a member around its own base goes along its own way out when the data gives one.
  //    Around a part on the midline a unit on the midline keeps to it, and mirrored units have
  //    mirrored directions. A unit only ever moves along its direction, by some distance.
  // 3. Every unit that touches sel leaves it by the gap, and by a wider gap the more enclosed sel
  //    is (see hidden). Around a part that has its own way out in the data nothing leaves by the
  //    gap: the part comes out along its rail instead, and only what stands in that way moves.
  // 4. The way out of sel: the data's, or the cube's 26 directions (in the midline plane for a
  //    part on it) in the order of the work of clearing them (see RULES), tried one after
  //    another until one gives a rail. The units that stand in the rail's length move along the
  //    way out instead of their own directions, together, as far as the sweep needs and no
  //    further. The members that left the selected base are not moved: a direction they stand in
  //    is not taken, and one that leads away from them is not asked against them.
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
  //    is one, each as long as the selected part can slide before it touches anything. A unit
  //    that still stops the way out too early is sent further along it, with everything it runs
  //    into (the last push); when that cannot be, the next direction is tried.
  // Returns { to: id -> offset (moved parts only), kind: id -> 'near' | 'out' | 'way' | 'pushed',
  //   units: [ { key, ids, v, kind, rank } ], rails: [ { dir, len } ], boxed: true when no
  //   direction gave a rail (a part hooked into its neighbours every way), way: { dir, given,
  //   blockers, tried: how many directions were worked out } or null, hidden: how enclosed sel
  //   is, wide: the gap's factor, left: pairs still colliding (none, as a rule), rounds,
  //   ms: { near, way, ripple, rails } }.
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
    for ( const set of this.sets ) {
      const left = set.filter( ( k ) => k !== sel && ! unitOf.has( k ) );
      while ( left.length ) {
        const piece = [ left.shift() ];
        for ( let i = 0; i < piece.length; i ++ ) {
          const n = this.near( piece[ i ] );
          for ( let j = left.length - 1; j >= 0; j -- ) if ( n.includes( left[ j ] ) ) piece.push( left.splice( j, 1 )[ 0 ] );
        }
        if ( piece.length > 1 ) add( piece[ 0 ], piece );
      }
    }
    for ( const k of this.parts.keys() ) if ( ! unitOf.has( k ) ) add( k, [ k ] );
    const A = this.solid( sel );
    if ( ! A ) return { sel, to: new Map(), kind: new Map(), units: [], rails: [], boxed: true, way: null, hidden: 0, wide: 1, stops: [], pushes: [], left: [], rounds: 0, ms: { near: 0, way: 0, ripple: 0, rails: 0 } };
    const myGroup = this.groupOf.get( sel ), myOut = this.out.get( sel ) || null;
    // the more enclosed, the wider the gap
    const hid = myOut ? 0 : Math.max( this.hidden( sel ), this.twin.has( sel ) ? this.hidden( this.twin.get( sel ) ) : 0 ), wide = 1 + ( this.R.wide - 1 ) * clamp( ( hid - this.R.hide0 ) / Math.max( 1e-9, this.R.hide1 - this.R.hide0 ), 0, 1 );
    // 2. directions
    const plain = ( U ) => {
      if ( myGroup && myGroup.base === sel && this.groupOf.get( U.key ) === myGroup && this.out.has( U.key ) ) { U.kind = 'out'; return this.out.get( U.key ); }
      if ( this.R.even ) { const f = this.facing( sel, U.ids ); if ( f ) return f; }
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
      // (a unit that would cross the side plane goes along it instead)
      if ( U.kind !== 'out' && this.crosses( U.ids, mul( d, this.R.even ? 1.5 * wide * clamp( this.R.gapK * S.R, this.R.gapMin, this.R.gapMax ) : this.R.gapMax * this.R.wide ) ) ) d = this.flatSide( d, U.ids ) || this.up;
      return ( U.dir = d );
    };
    const put = ( U, a ) => { U.a = a; U.v = a > 0 ? mul( U.dir, a ) : [ 0, 0, 0 ]; };
    // 3. the units that touch
    const step = this.R.railStep;
    const rad = clamp( this.R.radK * S.R, this.R.radMin, this.R.radMax ), pullMost = Math.max( this.R.railMax, 0.03 );
    for ( const k of this.near( sel ) ) {
      const U = unitOf.get( k );
      if ( U === me || U.rank === 1 ) continue;
      if ( myOut ) break; // a part with its own way out comes out along its rail: nothing leaves it
      dirOf( U );
      U.kind = U.kind || 'near'; U.rank = 1;
      U.gap = Math.round( wide * clamp( this.R.gapK * ( this.R.even ? S.R : Math.min( S.R, U.R ) ), this.R.gapMin, this.R.gapMax ) * 1e6 ) / 1e6;
      // a member that sits in the selected base (a tooth in its jaw) comes right out of it
      if ( U.kind === 'out' ) { const x = this.exit( U.key, sel, U.dir, pullMost ); if ( x > 0 ) U.gap = Math.max( U.gap, x + this.R.popClear ); }
      put( U, U.gap );
    }
    // Members that would cut into each other on their ways out (two teeth side by side whose axes
    // lean together) go side by side instead: along the mean of their ways, equally far.
    {
      const outs = units.filter( ( U ) => U.kind === 'out' && U.rank === 1 && U.a > 0 ), set = new Map( outs.map( ( U ) => [ U, [ U ] ] ) );
      for ( let n = 0; n < 60 && outs.length > 1; n ++ ) {
        let P = null, Q = null;
        find: for ( let i = 0; i < outs.length; i ++ ) for ( let j = i + 1; j < outs.length; j ++ ) {
          if ( set.get( outs[ i ] ) !== set.get( outs[ j ] ) && this.unitsHit( outs[ i ], outs[ i ].v, outs[ j ], outs[ j ].v ) ) { P = outs[ i ]; Q = outs[ j ]; break find; }
        }
        if ( ! P ) break;
        const all = [ ...set.get( P ), ...set.get( Q ) ];
        let m = [ 0, 0, 0 ], far = 0;
        for ( const U of all ) { const d = this.out.get( U.key ); m = [ m[ 0 ] + d[ 0 ], m[ 1 ] + d[ 1 ], m[ 2 ] + d[ 2 ] ]; far = Math.max( far, U.gap ); }
        const d = unit( m ) || P.dir;
        for ( const U of all ) { set.set( U, all ); U.dir = d; U.gap = far; put( U, far ); }
      }
    }
    // The radius: a unit that does not touch the selected part and lies within the radius of its
    // surface is pushed too, by less the further off it is (weak: only when nothing that moves
    // holds it, see the tails)
    const weak = [];
    if ( ! myOut ) for ( const U of units ) {
      if ( U === me || U.rank === 1 ) continue;
      let d = Infinity;
      for ( const k of U.ids ) d = Math.min( d, this.apartness( sel, k, rad ) );
      if ( ! ( d < rad ) ) continue;
      const g = Math.round( wide * clamp( this.R.gapK * ( this.R.even ? S.R : Math.min( S.R, U.R ) ), this.R.gapMin, this.R.gapMax ) * ( 1 - d / rad ) * 1e6 ) / 1e6;
      if ( g < step ) continue;
      dirOf( U );
      U.wgap = g;
      weak.push( U );
    }
    // around an enclosed part its walls leave too, by the same rule
    if ( wide > 1 ) for ( const [ k, share ] of this.walls( sel ) ) {
      const U = unitOf.get( k );
      if ( share < this.R.wall || U === me || U.rank === 1 ) continue;
      dirOf( U );
      U.kind = U.kind || 'near'; U.rank = 1; U.wall = true;
      U.gap = Math.round( wide * clamp( this.R.gapK * ( this.R.even ? S.R : Math.min( S.R, U.R ) ), this.R.gapMin, this.R.gapMax ) * 1e6 ) / 1e6;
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
    const L = clamp( this.R.railK * S.R, this.R.railMin, this.R.railMax ), reach = L + this.R.railClear;
    // how far sel slides along dir before it meets the unit U standing at v (up to far)
    const firstHit = ( dir, U, v, far ) => {
      for ( let t = step; t <= far + 1e-9; t += step ) if ( this.unitsHit( me, mul( dir, t ), U, v ) ) return t - step;
      return Infinity;
    };
    const scene = this._stamp( units, me );
    // The directions the page finds itself, best first: the wholly free ones (nothing in them up
    // to the edge of the region), the most outward first, then the others by the work of clearing
    // them. A member that left the selected base is not moved: a direction it stands in is left
    // out, one that leads away from it is not asked against it.
    const weigh = ( U ) => { if ( U.w === undefined ) { U.w = 0; for ( const k of U.ids ) { const B = this.solid( k ); if ( B ) U.w += B.cells.length; } } return U.w; };
    const scored = () => {
      const outward = unit( sub( S.c, this.mc ) ) || this.up, list = [];
      let total = 0;
      for ( const U of units ) if ( U !== me ) total += weigh( U );
      total = total || 1;
      for ( const dir of DIRS ) {
        if ( mid && dir[ this.mid.axis ] !== 0 ) continue;
        const met = this._scan( A, scene, dir, reach, step );
        let must = 0, far = 0, first = reach, n = 0, bad = false;
        for ( const [ ui, t ] of met ) {
          const U = units[ ui ];
          if ( U.kind === 'out' ) {
            if ( dot( dir, U.dir ) <= 1e-9 ) { met.delete( ui ); continue; }
            if ( t < reach ) { bad = true; break; }
          }
          n ++;
          if ( t < reach ) { must += weigh( U ); if ( t < first ) first = t; } else far += weigh( U );
        }
        if ( bad || this.sideRoom( sel, zero, dir ) < reach ) continue; // (nor across the side plane)
        let view = 0;
        for ( const e of this.eyes ) view = Math.max( view, dot( dir, e ) );
        const out = dot( dir, outward );
        list.push( { dir, met, free: ! n, must, out, cost: ( must / total ) * ( reach - first ) / reach + this.R.beyond * far / total - this.R.viewK * view - this.R.outK * out } );
      }
      return list.sort( ( a, b ) => ( a.free ? 0 : 1 ) - ( b.free ? 0 : 1 ) || ( this.R.clear ? ( a.must ? 1 : 0 ) - ( b.must ? 1 : 0 ) : 0 ) || ( a.free ? b.out - a.out : a.cost - b.cost ) );
    };
    let cands = myOut ? [ { dir: myOut, given: true, met: this._scan( A, scene, myOut, reach, step ) } ] : scored(), all = ! myOut;
    // a mirrored part first tries the mirror image of the way its twin took (the twin on the
    // midline's far side is worked out on its own)
    const tw = ! myOut && ! this._pairing && this.twin.get( sel );
    if ( tw && S.c[ this.mid.axis ] < this.mid.at ) {
      const other = this.planned( tw ), d = other.way && ! other.boxed ? this.mirror( other.way.dir ) : null;
      const i = d ? cands.findIndex( ( c ) => len( sub( c.dir, d ) ) < 1e-6 ) : - 1;
      if ( i > 0 ) cands.unshift( cands.splice( i, 1 )[ 0 ] );
    }
    T.push( now() );
    // the units as they stand now: every direction that is tried starts from here
    const start = units.map( ( U ) => ( { v: U.v, a: U.a, dir: U.dir, rank: U.rank, kind: U.kind } ) );
    const ms = { ripple: 0, rails: 0 };
    // how firmly two units hold each other: the surface cubes their parts share at home
    units.forEach( ( U, i ) => { U.i = i; } );
    const links = new Map();
    const link = ( P, Q ) => {
      const k = P.i < Q.i ? P.i * 4096 + Q.i : Q.i * 4096 + P.i;
      let x = links.get( k );
      if ( x === undefined ) {
        x = 0;
        for ( const a of P.ids ) { const c = this.con( a ); if ( c ) for ( const b of Q.ids ) x += c.get( b ) || 0; }
        links.set( k, x );
      }
      return x;
    };
    let total = 0;
    for ( const U of units ) total += weigh( U );
    // What makes room for a socket (for a tooth that comes out, for the teeth of a selected jaw)
    // goes straight along the region's up axis, the jaws opening, not along the tooth's own slant
    // (unless the way out lies more across that axis than along it).
    const giveOf = ( d ) => { const c = dot( this.up, d ); return Math.abs( c ) >= 0.5 ? mul( this.up, c > 0 ? 1 : - 1 ) : d; };
    const attempt = ( way ) => {
    const T = [ now() ];
    const gives = way && way.given && myGroup ? giveOf( way.dir ) : null;
    units.forEach( ( U, i ) => { const o = start[ i ]; U.v = o.v.slice(); U.a = o.a; U.dir = o.dir ? o.dir.slice() : null; U.rank = o.rank; U.kind = o.kind; U.joined = 0; } );
    const others = way && ! way.given ? cands.filter( ( t ) => t !== way && t.free && Math.abs( dot( t.dir, way.dir ) ) <= 0.5 + 1e-9 ) : [];
    const blockers = [];
    const train = [];
    if ( way ) {
      // What stands in the rail's length moves along the way out, all of it together and as far
      // as the one that needs most, measured from its own place.
      // Along a way out given in the data the part's own unit is not asked: the data vouches for it.
      let a = 0;
      for ( let ui = 0; ui < units.length; ui ++ ) {
        const U = units[ ui ], seen = way.met.has( ui ) && way.met.get( ui ) < reach;
        if ( U === me || U.kind === 'out' || ( way.given && myGroup && U.key === myGroup.base ) ) continue;
        // (a unit that has left by the gap and still stands in the way is looked at closely)
        if ( ! seen && ( U.rank !== 1 || firstHit( way.dir, U, U.v, reach ) >= reach ) ) continue;
        const t0 = firstHit( way.dir, U, zero, reach );
        a = Math.max( a, Math.ceil( ( reach - Math.min( t0, reach ) ) / step - 1e-9 ) * step, U.gap || 0 );
        U.t0 = t0;
        train.push( U );
      }
      train.sort( ( p, q ) => p.t0 - q.t0 || p.d - q.d );
      if ( gives ) a = Math.ceil( a / dot( gives, way.dir ) / step - 1e-9 ) * step;
      for ( const U of train ) { U.dir = ( gives || way.dir ).slice(); put( U, a ); U.rank = 1; U.kind = 'way'; blockers.push( U.key ); }
    }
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
    const into = ( U, B ) => {
      const was = U.b;
      if ( B && mid && ! B.fixed && this.onMid( U.key ) ) flatten( B ); if ( B && ! B.fixed && this.crosses( U.ids, B.v ) ) { B.dir = this.flatSide( B.dir, U.ids ) || this.up; sync( B ); } U.b = B; U.v = B ? B.v : [ 0, 0, 0 ]; U.ver ++; if ( B && U.rank === Infinity ) { U.rank = 2; U.kind = 'pushed'; U.joined = ++ joins; }
      // what hangs on it (its tails, still in the block it leaves) goes with it
      if ( was && was !== B ) for ( const K of U.kids ) if ( K.b === was ) { for ( const x of U.ban ) K.ban.add( x ); if ( U.anchor ) K.anchor = true; into( K, B ); }
    };
    let joins = 0;
    // a block with no set way that has come to carry a unit across the side plane goes along the plane
    const sideFix = ( B ) => {
      if ( ! this.side || B.fixed ) return;
      for ( const U of units ) if ( U.b === B && this.crosses( U.ids, B.v ) ) { B.dir = this.flatSide( B.dir, U.ids ) || this.up; sync( B ); return; }
    };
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
    for ( const U of units ) { U.b = null; U.ver = 0; U.anchor = false; U.moves = 0; U.ban = new Set(); U.up = null; U.kids = []; U.cut = false; }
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
    // what stands in the way out is one block, led by the unit that is met first
    let room = null; // the block that makes room for a socket (see the anchor)
    if ( train.length && train[ 0 ].a > 0 ) { const B = block( train[ 0 ].dir, train[ 0 ].a, true, train[ 0 ] ); for ( const U of train ) { U.b = B; U.v = B.v; } if ( gives ) room = B; }
    for ( const U of units.slice().sort( ( a, b ) => a.d - b.d ) ) {
      if ( U.rank !== 1 || ! ( U.a > 0 ) || U.b ) continue;
      U.b = block( U.dir, U.a, U.kind !== 'near', U );
      U.v = U.b.v;
      if ( U.kind === 'out' ) outs.push( U );
    }
    if ( outs.length > 1 ) { // what the members of the selected base push goes one common way
      let m = [ 0, 0, 0 ];
      for ( const U of outs ) m = [ m[ 0 ] + U.v[ 0 ] / outs.length, m[ 1 ] + U.v[ 1 ] / outs.length, m[ 2 ] + U.v[ 2 ] / outs.length ];
      if ( mid ) m[ this.mid.axis ] = 0;
      // (far enough for each of them: what stands before a member is clear of it all along its way)
      const cd = giveOf( unit( m ) || this.up );
      let ca = len( m );
      for ( const U of outs ) ca = Math.max( ca, U.a / Math.max( 0.5, dot( cd, U.dir ) ) );
      const C = block( cd, Math.ceil( ( ca + this.R.railClear ) / step - 1e-9 ) * step, true, null );
      for ( const U of outs ) U.b.train = C;
      room = C;
    }
    // The tails. The region keeps together: every unit that would stand still hangs on the unit it
    // holds most firmly among those that move already or hang on one (the strongest hold first),
    // and moves with it as one piece; so a bone that leaves takes along what is joined on behind
    // it. Around a part in its socket its base stays, with what hangs on the base. A unit within
    // the radius that nothing holds is pushed on its own.
    const baseU = way && way.given && myGroup ? unitOf.get( myGroup.base ) : null, tree = new Set(), tails = [];
    for ( const U of units ) if ( U !== me && U.kind !== 'out' && ( U.b || U === baseU ) ) tree.add( U );
    const grow = () => {
      for ( ; ; ) {
        let best = 0, bp = null, bq = null;
        for ( const Q of units ) {
          if ( Q === me || Q.kind === 'out' || tree.has( Q ) ) continue;
          for ( const P of tree ) {
            let x = link( P, Q );
            // (where the rule `even` is set, a hold counts for more, up to four times, the more the
            // unit lies beyond the piece as seen from the selected part: what stands behind a
            // neighbour goes with that neighbour)
            if ( x > 0 && this.R.even ) {
              const r = P.root || P, d = r.b && r.b.a > 0 ? r.b.dir : null, w = d && unit( sub( Q.c, S.c ) );
              if ( w ) x *= 1 + 3 * Math.max( 0, dot( d, w ) );
            }
            if ( x > best ) { best = x; bp = P; bq = Q; }
          }
        }
        if ( ! bq ) return;
        bq.up = bp; bq.root = bp.root || bp; bp.kids.push( bq ); tree.add( bq ); tails.push( bq );
      }
    };
    grow();
    for ( const U of weak ) {
      if ( tree.has( U ) ) continue;
      U.rank = 1; U.kind = 'near'; U.gap = U.wgap; put( U, U.wgap );
      U.b = block( U.dir, U.a, false, U ); U.v = U.b.v;
      tree.add( U );
      grow();
    }
    for ( const Q of tails ) {
      let r = Q, cut = false;
      while ( r.up ) { r = r.up; if ( r.cut ) cut = true; }
      if ( ! r.b || ! ( r.b.a > 0 ) ) continue;
      // (not across the side plane with a block whose way is set: it stays, with what hangs on it)
      if ( cut || r.b.fixed && this.crosses( Q.ids, r.b.v ) ) { Q.cut = true; continue; }
      Q.rank = 2; Q.kind = 'tail';
      into( Q, r.b );
    }
    const seen = new Map();
    // the members of the selected base leave it along the data's ways: they are not asked against
    // the base, nor against each other (neighbours in one row, each along its own axis), nor
    // against what they push together (the data vouches for the ways)
    const kin = ( X, Y ) => ( X === me && Y.kind === 'out' ) || ( Y === me && X.kind === 'out' ) || ( X.kind === 'out' && Y.kind === 'out' ) || ( !! X.b && !! Y.b && ( X.b.train && X.b.train === Y.b || Y.b.train && Y.b.train === X.b ) );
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
        if ( Y.ban.has( B ) || Y.anchor && ! B.fixed ) shrink( B );
        else {
          // with what it hangs together with and stands still too, when all of that can go the same way
          const comp = [ Y ];
          for ( let i = 0; i < comp.length; i ++ ) for ( const K of [ comp[ i ].up, ...comp[ i ].kids ] ) if ( K && K !== me && ! K.b && ! K.anchor && K.kind !== 'out' && ! K.ban.has( B ) && ! comp.includes( K ) ) comp.push( K );
          const whole = comp.length > 1 && comp.every( ( U ) => ! this.unitsHit( U, B.v, me, zero ) );
          for ( const U of whole ? comp : [ Y ] ) if ( ! U.b ) into( U, B );
        }
      } else {
        // two blocks: the one whose way is set (by the data, or as a way out) is the stronger, then
        // the one that came first. Of the weaker block: a pushed unit changes over to the stronger
        // (twice at most, then it stays for good); its leader brings the whole block over when its
        // own way is not set, and gives way step by step when it is.
        const strong = ( BX.fixed ? 1 : 0 ) >= ( BY.fixed ? 1 : 0 ) ? BX : BY, weak = strong === BX ? BY : BX, W = weak === BY ? Y : X;
        const target = strong.train || strong;
        // A piece keeps together. Two pieces with no set way that meet through a tail become one
        // (as two neighbours do, below); a piece with no set way that is met by one whose way is
        // set goes with it whole, when none of it would run into the selected part there.
        const tail = weak.lead !== W && W.kind === 'tail';
        const whole = ! weak.fixed && strong.fixed && target !== weak && units.every( ( U ) => U.b !== weak || ! U.ban.has( target ) && ! this.crosses( U.ids, target.v ) && ! this.unitsHit( U, target.v, me, zero ) );
        // Two pieces with no set way that go against each other (the neighbours on either side of
        // the selected part) cannot become one: the tail that was run into changes over to the
        // piece that ran into it, with what hangs on it (a ray of the foot goes sideways whole).
        const against = ! weak.fixed && ! strong.fixed && dot( strong.dir, weak.dir ) < - 0.2;
        const isTail = ( U ) => U.kind === 'tail' && U.b && U.b.lead !== U;
        const T = against ? ( isTail( W ) ? W : isTail( W === Y ? X : Y ) ? ( W === Y ? X : Y ) : null ) : null;
        const O = T ? ( T === X ? BY : BX ) : null;
        if ( T && T.moves < 2 && ! T.ban.has( O ) ) {
          T.moves ++; T.kind = 'pushed';
          into( T, O );
        } else if ( whole ) {
          for ( const U of units ) if ( U.b === weak ) { U.b = target; U.v = target.v; U.ver ++; }
          weak.a = 0;
        } else if ( weak.lead !== W && ! tail && ! this.unitsHit( W === Y ? X : Y, ( W === Y ? X : Y ).v, W, zero ) && ! W.ban.has( weak ) ) {
          // a pushed unit that is clear of the stronger block in its own place goes back there; its
          // old block has to do without it
          W.ban.add( weak ); into( W, null );
        } else if ( weak.lead !== W && ! ( tail && ! weak.fixed && ! strong.fixed ) ) {
          if ( ( W.moves < 2 || target.fixed ) && target !== weak && ! W.ban.has( target ) ) { W.moves ++; if ( W.kind === 'tail' ) W.kind = 'pushed'; into( W, target ); } else { W.anchor = true; into( W, null ); }
        } else if ( weak.fixed && weak.lead === W ) shrink( weak );
        else if ( ! strong.fixed ) {
          // two neighbours: one block, half way between their directions
          const flat = mid && ( strong.dir[ this.mid.axis ] === 0 || weak.dir[ this.mid.axis ] === 0 || strong.lead && weak.lead && this.twin.get( strong.lead.key ) === weak.lead.key );
          strong.dir = unit( mix( strong.dir, weak.dir, 0.5 ) ) || strong.dir;
          strong.a = Math.min( strong.a, weak.a );
          for ( const U of units ) if ( U.b === weak ) U.b = strong;
          weak.a = 0;
          if ( flat ) { flatten( weak ); flatten( strong ); }
          sync( strong );
          sideFix( strong );
        } else for ( const U of units ) if ( U.b === weak ) { U.b = target; U.v = target.v; U.ver ++; }
      }
    }
    // every pushed unit goes back to its own place when it can (the last to join first)
    const clear = ( Q ) => { for ( const H of units ) if ( H !== Q && ! kin( H, Q ) && this.unitsHit( H, H.v, Q, Q.v ) ) return false; return true; };
    for ( let again = true, n = 0; again && n < 4; n ++ ) {
      again = false;
      for ( const Q of units.filter( ( U ) => U.b && U.b.lead !== U && U.joined && ! U.up && ! U.kids.length ).sort( ( a, b ) => b.joined - a.joined ) ) {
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
        const tk = U.kind === 'pushed' && ! still( U.v ) && ! U.up && ! U.kids.length && this.twin.get( U.key ), W = tk && unitOf.get( tk );
        if ( ! W || W === U || W.key !== tk || W.kind !== 'pushed' || W.up || W.kids.length ) continue;
        const a0 = U.v, b0 = W.v;
        U.v = [ 0, 0, 0 ]; W.v = [ 0, 0, 0 ];
        if ( clear( U ) && clear( W ) ) { U.kind = W.kind = null; U.rank = W.rank = Infinity; } else { U.v = a0; W.v = b0; }
      }
    }
    T.push( now() );
    // a unit that still crosses the side plane comes back to it when it is clear there
    if ( this.side ) for ( const U of units ) {
      const o = U === me ? 0 : this.crosses( U.ids, U.v );
      if ( ! o ) continue;
      const was = U.v, w = U.v.slice();
      w[ this.side.axis ] -= this.side.s * o;
      U.v = w;
      if ( ! clear( U ) ) U.v = was;
    }
    // 6. the rails
    const rails = [], stops = [], pushes = [];
    // how far sel slides along dir before the first touch, and the unit it touches
    const reachOf = ( dir ) => {
      let far = L + step, stop = null;
      for ( const U of units ) {
        // along a way out given in the data the part's own unit is not asked: the data vouches
        // for it; nor is a member that left the selected base, when the way leads away from it
        if ( U === me || ( way.given && dir === way.dir && myGroup && U.key === myGroup.base ) || ( U.kind === 'out' && dot( dir, U.dir ) <= 1e-9 ) ) continue;
        const t = firstHit( dir, U, U.v, far );
        if ( t < far ) { far = t; stop = U; }
      }
      return { far, stop };
    };
    // The last push: the unit Q, and with it its mirror image around a part on the midline, goes
    // by `more` further along the way out, and every unit that it would run into then goes with
    // it by as much, as one block (so those that go keep their places to each other). False (and
    // nothing moved) when one of them would run into the selected part, or is a member that left
    // the selected base.
    const push = ( Q, more ) => {
      const d = gives ? mul( gives, Math.ceil( more / dot( gives, way.dir ) / step - 1e-9 ) * step ) : mul( way.dir, more ), plus = ( U ) => [ U.v[ 0 ] + d[ 0 ], U.v[ 1 ] + d[ 1 ], U.v[ 2 ] + d[ 2 ] ];
      const go = [ Q ], tk = mid && this.twin.get( Q.key ), W = tk && unitOf.get( tk );
      if ( W && W !== Q && W.key === tk ) go.push( W );
      // (a piece goes whole: what moves as one with any of them)
      for ( const X of go.slice() ) if ( X.b ) for ( const U of units ) if ( U.b === X.b && U !== me && ! go.includes( U ) && same( U.v, X.v ) ) go.push( U );
      for ( let i = 0; i < go.length; i ++ ) {
        const X = go[ i ], vx = plus( X );
        if ( X.kind === 'out' || this.crosses( X.ids, vx ) || this.unitsHit( X, vx, me, zero ) ) return false;
        for ( const Y of units ) if ( Y !== me && ! go.includes( Y ) && this.unitsHit( X, vx, Y, Y.v ) ) go.push( Y );
      }
      for ( const X of go ) { X.v = plus( X ); if ( ! X.kind ) { X.kind = 'pushed'; X.rank = Math.min( X.rank, 2 ); } }
      pushes.push( [ Q.key, more, go.length ] );
      return true;
    };
    const measure = ( dir, mayPush ) => {
      const room = this.sideRoom( sel, zero, dir ); // (not across the side plane)
      const reachIn = () => { const r = reachOf( dir ); return room < r.far - step ? { far: room + step, stop: null } : r; };
      let m = reachIn();
      for ( let n = 0; mayPush && n < 6 && m.stop && m.far - step < this.R.railKeep * L - 1e-9; n ++ ) {
        if ( ! push( m.stop, Math.ceil( ( L + step - m.far ) / step - 1e-9 ) * step ) ) break;
        m = reachIn();
      }
      if ( m.stop ) stops.push( [ m.stop.key, m.far ] );
      const far = m.far - step; // one step short of the first touch
      if ( far >= this.R.railShort - 1e-9 ) rails.push( { dir: dir.slice(), len: Math.min( L, far ) } );
    };
    if ( way ) {
      measure( way.dir, true );
      if ( rails.length && others.length ) measure( others[ 0 ].dir, false );
      // after a last push: a unit that was only pushed goes back to its own place when it is
      // clear there, also of the selected part all along its way out
      if ( pushes.length && rails.length ) {
        const inWay = ( Q ) => { for ( let t = step; t <= rails[ 0 ].len + step + 1e-9; t += step ) if ( this.unitsHit( me, mul( way.dir, t ), Q, Q.v ) ) return true; return false; };
        for ( let again = true, n = 0; again && n < 3; n ++ ) {
          again = false;
          for ( const Q of units ) {
            if ( Q === me || Q.kind !== 'pushed' || still( Q.v ) || Q.up || Q.kids.length ) continue;
            const was = Q.v;
            Q.v = [ 0, 0, 0 ];
            if ( clear( Q ) && ! inWay( Q ) ) { Q.kind = null; Q.rank = Infinity; Q.b = null; again = true; } else Q.v = was;
          }
        }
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
    ms.ripple += T[ 1 ] - T[ 0 ]; ms.rails += T[ 2 ] - T[ 1 ];
    const to = new Map(), kind = new Map();
    for ( const U of units ) {
      if ( U === me || still( U.v ) ) continue;
      for ( const k of U.ids ) { to.set( k, U.v.slice() ); kind.set( k, U.kind ); }
    }
    // The anchor. Where a socket is opened (a tooth is selected, or the base of teeth), the piece
    // that had to make room may be most of the region (the whole cranium above a lower tooth): then
    // that piece is the one that stays, and everything else, the selected part too, goes the other
    // way instead (shift: what the page adds to every part; the plan itself stays as worked out
    // around a selected part that does not move).
    let shift = null;
    // (what was carried off by the piece that makes room was pushed by it, whatever it hung on before)
    if ( room ) for ( const U of units ) if ( U.b === room && U.kind === 'tail' && units.some( ( O ) => O.kind === 'out' && this.unitsHit( O, O.v, U, zero ) ) ) U.kind = 'pushed';
    if ( room && room.a > 0 ) {
      // (where it stands in the end: a last push may have sent it further)
      let H = null, w = 0;
      for ( const U of units ) if ( U !== me && U.b === room && ! still( U.v ) && ( ! H || weigh( U ) > weigh( H ) ) ) H = U;
      if ( H ) for ( const U of units ) if ( U !== me && same( U.v, H.v ) ) w += weigh( U );
      if ( H && w > 0.5 * total ) shift = mul( H.v, - 1 );
    }
    // The pull: a part in its socket comes out along its way as far as takes it out of its base
    // (the page slides it there on its rail).
    let pull = 0;
    if ( way && way.given && myGroup && rails.length && rails[ 0 ].dir.every( ( x, k ) => x === way.dir[ k ] ) ) {
      const x = this.exit( sel, myGroup.base, way.dir, pullMost );
      if ( x > 0 ) pull = Math.min( rails[ 0 ].len, x + this.R.popClear );
    }
    // the region's popOut: the selected part comes out of the model on its first rail at once
    if ( this.R.popOut > 0 && rails.length ) pull = Math.max( pull, Math.min( rails[ 0 ].len, this.R.popOut ) );
    return { sel, to, kind, units: units.filter( ( U ) => U !== me ).map( ( U ) => ( { key: U.key, ids: U.ids, v: U.v.slice(), kind: U.kind, rank: U.rank, wall: !! U.wall, far: U.wgap !== undefined && U.rank === 1 } ) ), rails,
      boxed: ! rails.length, way: way ? { dir: way.dir, given: !! way.given, blockers } : null, hidden: hid, wide, stops, pushes, left, rounds, shift, pull };
    };
    // one direction after another until one gives a rail; with none, the plain spread
    let got = null, tried = 0;
    for ( let i = 0; i < this.R.tries && ! got; i ++ ) {
      if ( i >= cands.length && ! all ) { cands = cands.concat( scored() ); all = true; }
      if ( i >= cands.length ) break;
      tried ++;
      const r = attempt( cands[ i ] );
      if ( r.rails.length ) got = r;
    }
    if ( ! got ) got = attempt( null );
    if ( got.way ) got.way.tried = tried;
    got.ms = { near: T[ 1 ] - T[ 0 ], way: T[ 2 ] - T[ 1 ], ripple: ms.ripple, rails: ms.rails };
    return got;
  }
}
