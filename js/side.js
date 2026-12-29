// The side a part is looked at from when it is picked: the middle of the sides it can be seen from, each counted by how
// much of the part shows from there. So the kneecap is seen from the front and the calf from behind, also in a leg, where
// the way from the middle of the view to the part says nothing about the side it lies on. (That was the rule until
// 2026-12-22: 71 of 158 parts of the leg were shown from a side where others cover them.)
// The surfaces are taken as dots spread evenly over them, and looked at from ROUND sides at three heights as small
// pictures: a dot of the part shows where no other part drawn has a dot in front of it.
// In a view of both halves of the body the way from its middle to the part is the side the part lies on. That side stays
// where the part shows well enough, and before it is left the side found is looked at once more with the triangles
// themselves (look of js/play_view.js): the dots have gaps, and a part that lies deep shows through them. So it is in a
// limb too: a part that cannot really be seen from the side found (the supinator under the forearm's muscles, the
// ligaments inside the knee) keeps the side it had, and a Play of it opens from where it did.
// In a view of several regions the side that stays is the angle the view has. A part that cannot be seen from any side is
// looked at there from where the fewest others lie over it (through): the spread moves them out of the way, and a muscle
// under the trapezius picked while the chest was in front had half the body moved.
import * as THREE from 'three';
import { lookSteps as seen } from './play_view.js';

const DOT = 0.004;              // (metres) what is drawn has one dot for each square of this size
const FINEST = 0.004, COARSEST = 0.01, CELLS = 12;   // (metres) the pictures' cells: the part is so many of them long, within these sizes
const OVER = 0.004;             // (metres) in front means at least this much nearer to the eye
const OWN = 300;                // the part itself has so many dots, however small it is
const ROUND = 16, STEP = 2 * Math.PI / ROUND;
const FRONT = 0.25;             // seen about as well from two sides (a lone bone): from the front
const TIE = 0.03;               // ... and so is one of two sides apart from each other of which the other is better by less than this
const BEHIND = 0.12;            // sides next to each other that are better or worse by less than this are one stretch: when it goes from behind round to the front,
const AS_MUCH = 0.93;           // ... and the front really shows at least this share of what the back does, it is the front
const STRAIGHT = 0.6;           // a part in the body's midline is seen straight from the front, or from behind, when at least this share shows there of what shows from its best side
const ENOUGH = 0.5;             // the usual side stays when at least this share shows there of what shows from the best one
const LEAK = 0.4;               // ... and less than this share of what would show with nothing in front may come through the gaps between the dots alone: looked at once more
const OPEN = 0.2;               // ... and it is left only for a side where at least this share of the part really shows
const DEEP = 0.05;              // in a limb: a part of which less than this share really shows from the side found lies deep, and keeps its side
const SURE = 0.003, LEAST = 24, MOST = 96;   // the look that makes sure of it: its cells (metres), and how many of them the part is long
const LAYER = 1 / 3;            // through: what lies under one other part counts as so much of what lies open, under two as the square of it, ...

const kept = new WeakMap();     // the dots of a model at one level of detail

// One dot for each `each` (square metres) of a surface, at rest: x, y, z, and its normal, as long as the piece it stands for is large
function dotsOf( g, each ) {
  const a = g.getAttribute( 'position' ), ix = g.index?.array, m = ix ? ix.length : a.count, rest = g.userData.bent && g.userData.restPos;
  const at = rest ? ( v, i ) => v.fromArray( rest, 3 * i ) : ( v, i ) => v.fromBufferAttribute( a, i );
  const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), n = new THREE.Vector3(), out = [];
  let left = 0, k = 0, area = 0;
  for ( let i = 0; i < m; i += 3 ) {
    at( A, ix ? ix[ i ] : i ); at( B, ix ? ix[ i + 1 ] : i + 1 ); at( C, ix ? ix[ i + 2 ] : i + 2 );
    const size = n.crossVectors( B.sub( A ), C.sub( A ) ).length() / 2, f = each / size / 2;
    area += size; left += size;
    for ( ; left >= each; left -= each ) {
      k ++;
      let s = k * 0.7548776662 % 1, t = k * 0.569840291 % 1;
      if ( s + t > 1 ) { s = 1 - s; t = 1 - t; }
      out.push( A.x + s * B.x + t * C.x, A.y + s * B.y + t * C.y, A.z + s * B.z + t * C.z, n.x * f, n.y * f, n.z * f );
    }
  }
  return { at: new Float32Array( out ), area };
}

const dotsFor = ( g ) => { let dots = kept.get( g ); if ( ! dots ) kept.set( g, ( dots = dotsOf( g, DOT * DOT ) ) ); return dots; };
const boxOf = ( at, box = new THREE.Box3(), v = new THREE.Vector3() ) => { for ( let i = 0; i < at.length; i += 6 ) box.expandByPoint( v.fromArray( at, i ) ); return box; };
const along = ( p, i, a ) => p[ i ] * a.x + p[ i + 1 ] * a.y + p[ i + 2 ] * a.z;

// ids: the part, or several looked at together; usual: the side they have without this. lies: it is the side they lie on
// (a view of both halves of the body), and stays as long as the part shows well enough from there, and when no other side
// really shows more of it; else (a limb) it stays only for a part that lies deep.
// through: a part that cannot be seen from any side is looked at from the one where the fewest others lie over it, unless
// hardly more of them do from the usual one.
// { theta, phi } in the section's frame, within its phiClamp; null when nothing of the part can be seen.
// (Everything counts where it lies at rest, also the layers that go see-through for the part selected before.)
export function openSide( ...a ) { const job = sideSteps( ...a ); for ( ;; ) { const r = job.next(); if ( r.done ) return r.value; } }
// The same a little at a time (it takes as long as a few frames): it stops after each look, and gives the side back at its end
export function* sideSteps( viewer, ids, usual = null, lies = true, through = false ) {
  const own = [], others = [], mine = new Set( ids ), box = new THREE.Box3();
  for ( const [ id, part ] of viewer.parts ) {
    const g = part.mesh?.geometry;
    if ( ! g || part.missing || ( ! mine.has( id ) && ( part.aux || ! part.mesh.visible ) ) ) continue;
    // (the dots of the others only when they are asked for: most of a whole body never stands before a part of it)
    if ( ! mine.has( id ) ) { const { min, max } = part.def.bbox; others.push( { g, ball: new THREE.Box3( new THREE.Vector3( ...min ), new THREE.Vector3( ...max ) ).getBoundingSphere( new THREE.Sphere() ) } ); continue; }
    const { area } = dotsFor( g );
    if ( area > 0 ) own.push( dotsOf( g, area / OWN ).at );
  }
  for ( const at of own ) boxOf( at, box );
  if ( box.isEmpty() ) return null;
  const { radius: r, center: c } = box.getBoundingSphere( new THREE.Sphere() ), cell = THREE.MathUtils.clamp( 2 * r / CELLS, FINEST, COARSEST );
  const every = 6 * Math.max( 1, Math.floor( ( cell / DOT ) ** 2 ) ), n = Math.ceil( 2 * r / cell ) + 1;
  const d = new THREE.Vector3(), u = new THREE.Vector3(), w = new THREE.Vector3(), top = new Float32Array( n * n );
  let facing = 0;   // (what would show of it from the side last looked at with nothing in front)
  // how much of the part shows from a side
  const look = function* ( phi, theta ) {
    d.setFromSphericalCoords( 1, phi, theta ).applyQuaternion( viewer.frameQi );
    u.set( Math.cos( theta ), 0, - Math.sin( theta ) ).applyQuaternion( viewer.frameQi );
    w.crossVectors( d, u );
    const x0 = c.dot( u ) - r, y0 = c.dot( w ) - r, far = c.dot( d ) - r;
    top.fill( - Infinity );
    for ( const { g, ball: b } of others ) {
      // (beside the part, or all of it behind the part: covers nothing)
      if ( Math.abs( b.center.dot( u ) - x0 - r ) > r + b.radius || Math.abs( b.center.dot( w ) - y0 - r ) > r + b.radius || b.center.dot( d ) + b.radius < far ) continue;
      if ( ! kept.has( g ) ) { dotsFor( g ); yield; }
      const { at } = dotsFor( g ), { x: ux, y: uy, z: uz } = u, { x: wx, y: wy, z: wz } = w, { x: dx, y: dy, z: dz } = d;   // (numbers of their own: half the time)
      for ( let i = 0; i < at.length; i += every ) {
        const px = at[ i ], py = at[ i + 1 ], pz = at[ i + 2 ], x = Math.floor( ( px * ux + py * uy + pz * uz - x0 ) / cell );
        if ( x < 0 || x >= n ) continue;
        const y = Math.floor( ( px * wx + py * wy + pz * wz - y0 ) / cell );
        if ( y < 0 || y >= n ) continue;
        const z = px * dx + py * dy + pz * dz, q = y * n + x;
        if ( z > top[ q ] ) top[ q ] = z;
      }
    }
    let shown = 0;
    facing = 0;
    for ( const p of own ) for ( let i = 0; i < p.length; i += 6 ) {
      const f = along( p, i + 3, d );
      if ( f > 0 ) facing += f;
      if ( f > 0 && top[ Math.floor( ( along( p, i, w ) - y0 ) / cell ) * n + Math.floor( ( along( p, i, u ) - x0 ) / cell ) ] <= along( p, i, d ) + OVER ) shown += f;
    }
    return shown;
  };
  // the same for a part under others: the cells of its picture, each counted by how many parts lie over it there (LAYER)
  const veil = function* ( phi, theta ) {
    d.setFromSphericalCoords( 1, phi, theta ).applyQuaternion( viewer.frameQi );
    u.set( Math.cos( theta ), 0, - Math.sin( theta ) ).applyQuaternion( viewer.frameQi );
    w.crossVectors( d, u );
    const x0 = c.dot( u ) - r, y0 = c.dot( w ) - r, far = c.dot( d ) - r, over = new Uint16Array( n * n ), last = new Uint16Array( n * n );
    top.fill( - Infinity );   // (here: the part's own nearest dot in a cell)
    for ( const p of own ) for ( let i = 0; i < p.length; i += 6 ) { const q = Math.floor( ( along( p, i, w ) - y0 ) / cell ) * n + Math.floor( ( along( p, i, u ) - x0 ) / cell ), z = along( p, i, d ); if ( z > top[ q ] ) top[ q ] = z; }
    let nth = 0;
    for ( const { g, ball: b } of others ) {
      nth ++;
      if ( Math.abs( b.center.dot( u ) - x0 - r ) > r + b.radius || Math.abs( b.center.dot( w ) - y0 - r ) > r + b.radius || b.center.dot( d ) + b.radius < far ) continue;
      if ( ! kept.has( g ) ) { dotsFor( g ); yield; }
      const { at } = dotsFor( g );
      for ( let i = 0; i < at.length; i += every ) {
        const x = Math.floor( ( along( at, i, u ) - x0 ) / cell );
        if ( x < 0 || x >= n ) continue;
        const y = Math.floor( ( along( at, i, w ) - y0 ) / cell );
        if ( y < 0 || y >= n ) continue;
        const q = y * n + x;
        if ( top[ q ] > - Infinity && last[ q ] !== nth && along( at, i, d ) > top[ q ] + OVER ) { last[ q ] = nth; over[ q ] ++; }
      }
    }
    let sum = 0;
    for ( let q = 0; q < top.length; q ++ ) if ( top[ q ] > - Infinity ) sum += LAYER ** over[ q ];
    return sum;
  };
  const [ low, high ] = viewer.section.phiClamp, heights = [ low, ( low + high ) / 2, high ];
  const round = function* ( f ) { const out = []; for ( const phi of heights ) for ( let k = 0; k < ROUND; k ++ ) { out.push( yield* f( phi, k * STEP ) ); yield; } return out; };
  const straight = Math.abs( box.min.x + box.max.x ) < 0.15 * ( box.max.x - box.min.x );
  // the side in the middle of what shows from each of them (shows: ROUND sides at each height); null: nothing does
  const middle = ( shows ) => {
    // the middle of what shows from the half of the sides around side k (the best of them count most)
    const half = ( k ) => {
      let x = 0, z = 0, t = 0, sum = 0;
      for ( let i = 0; i < shows.length; i ++ ) {
        const j = i % ROUND, s = Math.cos( ( j - k ) * STEP ) * shows[ i ] ** 3;
        if ( s > 0 ) { sum += s; x += s * Math.sin( j * STEP ); z += s * Math.cos( j * STEP ); t += s * heights[ Math.floor( i / ROUND ) ]; }
      }
      return { sum, theta: Math.atan2( x, z ), phi: t / sum };
    };
    let best = null, most = 0;
    const halves = shows.slice( 0, ROUND ).map( ( _, k ) => half( k ) );
    const worth = halves.map( ( h, k ) => h.sum * ( 1 + FRONT * Math.cos( k * STEP ) ) );
    worth.forEach( ( s, k ) => { if ( s > most ) { most = s; best = halves[ k ]; } } );
    // (which of two such sides was the better one was chance, the dots have gaps: a knee capsule that lay a few tenths of a
    // millimetre deeper, and the femur was looked at from behind)
    const tops = ! best ? [] : halves.filter( ( h, k ) => worth[ k ] >= ( 1 - TIE ) * most && worth[ k ] >= worth[ ( k + 1 ) % ROUND ] && worth[ k ] >= worth[ ( k + ROUND - 1 ) % ROUND ] );
    for ( const h of tops ) if ( Math.cos( h.theta ) > Math.cos( best.theta ) ) best = h;
    if ( best && straight ) for ( const k of [ 0, ROUND / 2 ] ) if ( halves[ k ].sum >= STRAIGHT ** 3 * best.sum ) return { theta: k * STEP, phi: halves[ k ].phi };
    // (the end in front of a stretch of sides that show as much of the part and reach round from the best one, which looks from behind)
    let front = null;
    if ( best && Math.cos( best.theta ) < 0 ) for ( const way of [ 1, - 1 ] ) for ( let i = 0, k = halves.indexOf( best ); i < ROUND && worth[ k ] >= ( 1 - BEHIND ) * most; i ++, k = ( k + way + ROUND ) % ROUND ) if ( Math.cos( halves[ k ].theta ) >= 0.5 && ! ( worth[ k ] <= front?.worth ) ) front = { theta: halves[ k ].theta, phi: halves[ k ].phi, worth: worth[ k ] };
    return best && { theta: best.theta, phi: best.phi, front };
  };
  const shows = yield* round( look );
  // (a side once more, triangle by triangle: n cells of its picture show the part, free of them with nothing in front)
  const drawn = ( id, part ) => part.mesh?.visible && ! part.aux, eye = ( s ) => new THREE.Vector3().setFromSphericalCoords( 1, s.phi, s.theta ).applyQuaternion( viewer.frameQi );
  const cells = THREE.MathUtils.clamp( Math.ceil( Math.max( ...box.getSize( new THREE.Vector3() ).toArray() ) / SURE ), LEAST, MOST );
  const sure = ( s ) => seen( viewer, ids, eye( s ), drawn, cells );   // (the cells of all these looks are the same size)
  const dots = usual && lies && ! through ? yield* look( usual.phi, usual.theta ) : 0;
  let here = null;
  if ( dots && dots >= ENOUGH * Math.max( ...shows ) ) {
    if ( dots >= LEAK * facing ) return usual;
    // (the muscle behind the breastbone would have kept the front, where 0 of its 459 cells show. Of a thin nerve the picture
    // has too few cells to tell)
    here = yield* sure( usual );
    if ( here.n < LEAST || here.free >= OPEN * here.n ) return usual;
  }
  let side = middle( shows );
  // (the femur in a leg with its ligaments, on the medium level, shows as much from everywhere between the back and the outer front:
  // which of these sides the dots called the best changed with every new knee capsule. The triangles themselves say it here)
  if ( side?.front && ( yield* sure( side.front ) ).free >= AS_MUCH * ( yield* sure( side ) ).free ) side = side.front;
  if ( ! side && ! through ) return null;
  // The usual side is left only for one where the part really shows, and twice as much of it: the dots let a part that
  // lies deep be seen through the gaps between them (a sheet with one dot a cell has holes in a third of its cells; in the
  // skull with all its layers 70 parts inside the voice box and the eye sockets left their side for nothing). So the two
  // sides are looked at once more, triangle by triangle, as a Play's view is found (fine cells: the ligaments inside the
  // joints of the ribs' heads are twelve bands of a few millimetres along the whole chest). In a limb the side found is:
  // of 76 bones and muscles of the arm 4 cannot be seen from it, of the leg's 85 it is 10, and their side was chance.
  if ( usual ) {
    const there = side && ( yield* sure( side ) ), deep = ! there || there.free < ( lies ? OPEN : DEEP ) * there.n;
    if ( deep && ! through ) return usual;
    if ( ! deep ) {
      if ( lies ) here ||= yield* sure( usual );
      return here && here.free >= ENOUGH * there.free ? usual : side;
    }
    const under = yield* round( veil ), best = middle( under );
    return ! best || ( yield* veil( usual.phi, usual.theta ) ) >= ENOUGH * Math.max( ...under ) ? usual : best;
  }
  return side;
}
