// The parts drawn together (2026-12-23, the steady 60 frames a second goal).
//
// A part drawn on its own is set up by the page every frame: its colours and settings, its place, the layout of its
// points, its draw; and a frame draws every part twice, into the outlines' map (edge-ink.js) and into the picture. With
// every region and layer on that is 904 parts, and it took most of the time a frame has. So the shapes of all parts of a
// level of detail lie in one row on the graphics chip, parts that look alike side by side, and what is side by side is
// drawn in one go: the whole body takes some thirty draws.
//
// How it stays the picture it was:
//  - each point knows its part, and where the part stands is read from a table of places: the model-view matrix that
//    three.js would have given the part, worked out here in the same way, so every point lands on the same spot;
//  - a look is one set of the settings a part's material has (cel-material.js); parts with the same set share a draw,
//    and where nearly every part has tones of its own (Colour by bone) the tones come from a table as well;
//  - the pale see-through parts (a whole lit by a card's row leaves the other layers so) are drawn from the back to the front, in the
//    very order three.js would have put them in;
//  - what is drawn in a way of its own is drawn on its own, as before: the picked part and the parts a question asks
//    about (their stencil), what lies in front of a muscle that plays, a part that something hangs on (its painted
//    landmarks).
// The parts that a Play bends change with every picture. A Play that was worked out ahead (js/play_poses.js) has them in a
// second row, with their points at every pose (posed): the chip puts each picture together from four of those, and nothing
// is sent to it while the Play runs. Any other movement has a small row (live) whose places and normals are sent anew in
// one go each time, instead of a hundred times a little. Until it is made they are drawn on their own.
// What is looked at closely has the shapes of a finer level (viewer.lay): what is seen of it is drawn from that level's row (fine), all the
// rest from the whole level's, and while the model moves, seen from further off, from its lighter lists as ever.
// A part that lies hidden behind others (js/seen.js) is drawn from its lightest list while the model moves.
// Sorting the parts for a picture has two halves. What a part is (shown, in which look, standing where, drawn from which row) is asked of
// every part (_ask), and does not change while only the view turns: the answers stand (an order) until something about the parts has changed.
// How it is seen (in the picture at all, how far away, from which list) is worked out for every picture (_see), from numbers side by side.
// The parts' meshes stay where they are in the scene (picking, marks, spreads and Plays use them as ever); only
// three.js' walk through the scene leaves out, for the length of a draw, those that are drawn together.
//
// A part's colours and settings may be changed anywhere: stale = true says so, and one that was changed without a word is
// seen all the same (_changed).
//
// Off (together=0 in the address, a shader that does not compile, anything that throws, or a device that is faster at
// drawing them one by one: js/selftime.js finds out while the page rests): every part on its own.
//
// Rules for the shaders (iPads draw WebGL through Metal, which the test browser does not show; memory: ipad-gpu-limits):
//  - never "flat varying": Metal has no such thing the way WebGL wants it, and the browser then writes the corners of
//    every draw anew, every frame. A number that is one for a whole triangle goes through a plain varying and is rounded;
//  - the corners are never written again once they lie on the chip: a browser reads them back to look for wrong ones.
import * as THREE from 'three';
import { celTogether, fadeTogether, leanKind, TONE_NAMES, shared } from './cel-material.js';
import { ID_LAYER } from './edge-ink.js';
import { Lighter, lighterOf } from './lighter.js';
import { Seen } from './seen.js';

const ROOM = 65536;      // points that are sent to the chip at a time
const BLOCK = 131072;    // corners: no run reaches over the end of such a block. The browser looks through a run's corners when it is first drawn, so what comes and goes at the picture's edge must change short runs only
const ROW = 64;          // parts in a row of the table of places (four texels a part)
const TONE_ROW = 32;     // parts in a row of the table of tones (eight texels a part, five in use)
const MANY = 48;         // more looks than this: the tones from the table
const KEPT = 160;        // looks kept for when they come back
const LOOK_EVERY = 16;   // a turning model: one part in so many is looked at a frame for a colour that changed without a word
const ASK_EVERY = 32;    // and one in so many for anything else about it that changed without a word
const PALES = 8;         // colours of the pale see-through parts
const STILL_MS = 400;    // a bent shape has stood still for so long: into the row again
const SLICE_MS = 5;      // work ahead, at a time
// what a row holds of each point, a buffer for each, and one for the corners: name, kind of number, how many, bytes of each, read as shares of 1, whether it is written often
const HOLDS = [ [ 'position', 'FLOAT', 3, 4, false ], [ 'normal', 'FLOAT', 3, 4, false ], [ 'snormal', 'FLOAT', 3, 4, false ], [ 'aux', 'FLOAT', 4, 4, false ], [ 'color', 'UNSIGNED_SHORT', 4, 2, true ], [ 'index', 'UNSIGNED_INT', 1, 4, false ] ];
const LIVE_FROM = 4;     // so many bent parts are worth a row of their own
const FINE_TO = 2.6;     // a part that is so many times as far away as where its full detail comes on (viewer.closeMm), all of it: drawn in the whole level's shape
const POSED_ROOM = 8192; // points of a row of poses that are sent at a time: each of them has all its poses
const POSED_MOST = 2700000; // points of such a row times its poses: 20 bytes each, on the chip

const KNOWN = new Set( [ 'position', 'normal', 'snormal', 'aux', 'color' ] ); // what a part's points carry

const noRaycast = () => {}, NONE = [];
const now = () => performance.now();
const UNIT = new THREE.Matrix4().elements;
const sameNumbers = ( a, b ) => { for ( let i = 0; i < 16; i ++ ) if ( a[ i ] !== b[ i ] ) return false; return true; };
const hangs = ( m ) => { for ( const c of m.children ) if ( c.visible ) return true; return false; };   // is something drawn along with a part?
const ballOf = ( g ) => g.boundingSphere || ( g.computeBoundingSphere(), g.boundingSphere );
// does a ball lie outside one of the six sides P? (r: its radius, less than 0)
const beside = ( P, x, y, z, r ) => { for ( let i = 0; i < 24; i += 4 ) if ( P[ i ] * x + P[ i + 1 ] * y + P[ i + 2 ] * z + P[ i + 3 ] < r ) return true; return false; };

// A mesh that draws some runs of its corners in one call, most of them at most. (three.js draws that way for what it
// takes for a BatchedMesh: these are the fields its renderer reads of one. The tables are our own, in the material.)
export function asRuns( mesh, most ) {
  mesh.isBatchedMesh = true;
  mesh._multiDrawStarts = new Int32Array( most );
  mesh._multiDrawCounts = new Int32Array( most );
  mesh._multiDrawCount = 0;
  mesh._matricesTexture = mesh._indirectTexture = mesh._colorsTexture = null;
  return mesh;
}
class Runs extends THREE.Mesh {
  constructor( T, material, layer, order = 0 ) {
    super( T.geometry, material );
    this.row = T;
    asRuns( this, T.list.length );
    this.renderOrder = order;
    this.upTo = - 1;
    this.look = null;   // (whose parts it draws: _draw)
    this.frustumCulled = false;
    this.matrixAutoUpdate = this.matrixWorldAutoUpdate = false; // (it stands nowhere: the parts' places come from the table)
    this.raycast = noRaycast;
    this.layers.set( layer );
    this.visible = false;
  }
}

// What is known of a part from the last time that it was asked (Together._ask)
class Known {
  constructor( n, id, p ) {
    this.n = n; this.id = id; this.p = p;              // its number
    this.m = null; this.g = null; this.material = null; this.shown = false; this.hung = false; this.order = 0; this.stencil = 0; // as it was then (_other)
    this.whole = null; this.s = null;                  // its places in the rows of the levels: in the whole one, and where its shape of now lies
    this.row = null; this.r = null;                    // the row that it is drawn from, and its place there
    this.free = false;                                 // it may be drawn from the finer row or from the whole level's
    this.plain = false;                                // (nothing speaks against the whole level's shape)
    this.light = false;                                // a lighter list may do while the model moves
    this.pale = false; this.hue = 0; this.alone = false; this.inMap = false; this.culled = true;
    this.at = 0;                                       // where it stands: a number in the order's places
    this.x = 0; this.y = 0; this.z = 0; this.rad = 0;  // the ball round its shape, and the one round the whole level's
    this.X = 0; this.Y = 0; this.Z = 0; this.RAD = 0;
    this.mm = 0;                                       // (viewer.closeMm)
    this.inRow = null; this.inT = null;                // the draws that it belongs to
  }
}

// Those meshes that something is true of in this picture: emptied at once, for every one of a turn's pictures has 1,100 of them
class Now {
  constructor() { this.no = 0; }
  clear() { this.no ++; }
  add( m ) { m.userData.inMapNo = this.no; }
  has( m ) { return m.userData.inMapNo === this.no; }
}

// Do a part's points say nothing of hollows and of bones nearby (js/cel-material.js: aux.y and aux.z are 1)? So in all soft tissue
const isOpen = ( aux ) => { for ( let i = 1; i < aux.length; i += 4 ) if ( aux[ i ] !== 1 || aux[ i + 1 ] !== 1 ) return false; return true; };
const isPlain = ( a, Kind, n, normalized ) => !! a && ! a.isInterleavedBufferAttribute && a.array instanceof Kind && a.itemSize === n && a.normalized === normalized;

export class Together {

  constructor( viewer, { off = false, lighter = true, seen = true } = {} ) {
    this.v = viewer;
    this.lighter = new Lighter( viewer, { off: ! lighter } ); // lighter corner lists for a model that moves
    this.seen = new Seen( viewer, { off: off || ! seen } );   // which parts are seen, which lie hidden
    this.onTheMove = false;     // the next picture is one of a movement (viewer._frame)
    this.sparing = false;       // and only a triangle of each of its lists is drawn: nobody will see it (js/awake.js)
    this.off = off;
    this.why = off ? 'switched off' : ''; // why the parts are drawn one by one, if they are
    this.tables = new Map();    // a level's shapes (viewer._put's set) -> their row on the chip { list, slots, geometry, ... }
    this.table = null;          // the one on screen
    this.fine = null;           // and that of a finer level, some of whose shapes lie over it (viewer.lay)
    this._set = null;           // the shapes on screen, as show() got them
    this.fineMoving = true;     // false: while the model moves everything is drawn in the shape of the whole level (js/main.js: a device that is too slow for more)
    this.stale = true;          // the parts' looks have to be sorted again (their colours or settings changed)
    this.news = true;           // something about the parts may have changed since the last picture (viewer.requestRender)
    this.order = null;          // what they were when they were last asked (_ask): the same one as long as only the view changes
    this.sentAt = - Infinity;   // when shapes were last sent to the chip (performance.now): js/seen.js fetches nothing from it just then
    this.hides = null;          // by the part's number, for the picture that was sorted last: seen.misses or more, it lies hidden (null: not known, or not asked)
    this._known = null; this._askAt = 0; this._V = this._V32 = null; this._sides = new Float64Array( 24 );
    this._sorted = null;        // the row they were last sorted for
    this._lookAt = 0;
    this.looks = new Map();     // hash -> [ look ]
    this.lookCount = 0;
    this.pale = new Map();      // a see-through material -> its colour's number
    this._paleMat = null; this._pales = null; this._paleNow = []; this._between = []; this._curved = [];
    this._bend = null;          // the small row that is being made { T, L }: live, or posed
    this._bending = 0;
    this.open = [];             // the runs that draw something this frame
    this.walkMap = [];          // what is left for three.js to walk through: for the outlines' map, and for the picture
    this.walkMain = [];
    this.walkRest = [];         // and for a picture in which every part is drawn once (js/once.js), when the parts are in it: what comes over them
    this.places = null; this.tones = null;
    this.last = { parts: 0, alone: 0, bent: 0, posed: 0, draws: 0, runs: 0, drawn: 0 };
    this._others = null;
    this._home = new Map();
    this._named = false;        // the parts' numbers for the outlines' map stand in the table of places
    this.inMap = new Now();     // the parts whose face in the outlines' map is drawn together this frame
    this._ps = new THREE.Matrix4(); this._fr = new THREE.Frustum(); this._v4 = new THREE.Vector4();
    this._soon = 0;
    for ( const what of [ 'childadded', 'childremoved' ] ) viewer.root.addEventListener( what, () => { this._others = null; } );
  }

  // ---- the row of shapes ------------------------------------------------

  // parts of the level on screen (set: viewer._put's): made now if they were not made ahead
  show( set ) {
    this.stale = true;
    this._named = false;
    this.table = this.fine = null;
    this._set = set;
    if ( this.off ) return;
    try {
      const T = this._made( set.base || set );
      if ( set.near || T.fined ) { if ( this._bend?.T === T ) this._dropBend(); this._freeRow( T, 'live' ); this._freeRow( T, 'posed' ); }   // (made of the shapes that were on screen)
      T.fined = !! set.near;
      this.fine = set.near ? this._made( set.near ) : null;
      this.table = T;
      this.lighter.want( this.table );
    } catch ( e ) { this.fail( e ); }
  }

  // where a part's shape lies that it has now: its place in the finer row, or in the whole level's
  _slot( T, id ) {
    const f = this.table === T ? this.fine?.slots.get( id ) : null;
    return f && f.g === f.p.mesh?.geometry ? f : T.slots.get( id );
  }

  // a level that has been loaded and is not on screen yet: its row a little at a time, while nothing moves
  ahead( set ) {
    if ( this.off || this.tables.get( set )?.done ) return;
    this._next = set;
    if ( this._soon ) return;
    const step = () => {
      this._soon = 0;
      const next = this._next, v = this.v;
      if ( this.off || ! next || ! v.level ) { this._tell(); return; }
      if ( v.moving || v.suspended || v.contextLost > v.contextRestored ) { this._soon = setTimeout( step, 300 ); return; }
      try { if ( this._make( next, SLICE_MS ).done ) { this._next = null; this._tell(); return; } } catch ( e ) { this.fail( e ); this._tell(); return; }
      this._soon = setTimeout( step, 16 );
    };
    this._soon = setTimeout( step, 60 );
  }

  // Is the row of a loaded level there? If not it is made as above, and `then` is told when it is (or cannot be). In one go it
  // held the page for 80 to 130 ms, just when she had a part shown alone
  rowReady( set, then ) {
    const T = this.tables.get( set );
    if ( this.off || ( T?.done && T.context === this.v.contextRestored ) ) return true;
    if ( then ) this._then = then;
    this.ahead( set );
    return false;
  }
  _tell() { const f = this._then; this._then = null; f?.(); }

  // a level that is not needed any more
  forget( set ) {
    const T = this.tables.get( set );
    if ( this._next === set ) this._next = null;
    if ( ! T ) return;
    this.tables.delete( set );
    if ( this.table === T ) this.table = this.fine = null;
    if ( this.fine === T ) this.fine = null;
    this._free( T );
  }

  _free( T ) {
    this.lighter.forget( T ); this.seen.lacks( T );
    this._freeRow( T, 'live' ); this._freeRow( T, 'posed' );
    T.group.removeFromParent();
    if ( T.context !== this.v.contextRestored || this.v.contextLost > this.v.contextRestored ) return; // (deleting what a lost context had only draws warnings)
    const gl = this.v.renderer.getContext();
    T.geometry?.dispose();
    for ( const b of T.buffers.values() ) gl.deleteBuffer( b.buffer );
  }

  // a small row beside a level's: live, or posed
  _freeRow( T, what ) {
    const L = T[ what ];
    T[ what ] = null;
    this.news = true;
    if ( ! L ) return;
    this.seen.lacks( L );
    for ( const d of [ ...L.draws.values(), L.mapDraw ] ) d?.removeFromParent();
    this.open = this.open.filter( ( d ) => d.row !== L );
    if ( T.context !== this.v.contextRestored || this.v.contextLost > this.v.contextRestored ) return;
    for ( const g of new Set( [ L.geometry, L.held, ...L.frames || [] ] ) ) g?.dispose();
    for ( const b of L.buffers.values() ) this.v.renderer.getContext().deleteBuffer( b.buffer );
  }

  _made( set ) { return this._make( set, Infinity ); }

  // the row of a level, for so many ms (at least one room full)
  _make( set, ms ) {
    const v = this.v, t0 = now();
    let T = this.tables.get( set );
    if ( T && T.context !== v.contextRestored ) { this._free( T ); this.tables.delete( set ); T = null; } // (the chip has lost it)
    if ( ! T ) { T = this._plan( set ); this.tables.set( set, T ); }
    while ( T.at < T.list.length ) {
      if ( T.buffers.size < HOLDS.length ) this._empty( T ); else this._fill( T );
      if ( now() - t0 >= ms ) break;
    }
    T.done = T.at >= T.list.length;
    if ( T.done ) this._room = null;
    T.ms += now() - t0;
    return T;
  }

  // where each part goes in the row: the parts of one look side by side, in the order they are drawn in
  _plan( set ) {
    const v = this.v, list = [], T = { list, slots: new Map(), points: 0, corners: 0, at: 0, geometry: null, holds: HOLDS, buffers: new Map(), draws: new Map(), pales: [], mapDraw: null, done: false, ms: 0, context: v.contextRestored, group: new THREE.Group() };
    let n = - 1;
    for ( const [ id, p ] of v.parts ) {
      n ++;
      const g = set.geoms.get( id ), a = g?.attributes;
      if ( ! g || ! g.index || ! a.position.count ) continue;
      if ( Object.keys( a ).some( ( k ) => ! KNOWN.has( k ) ) ) continue; // (its points carry something that the row does not: on its own)
      if ( ! isPlain( a.position, Float32Array, 3, false ) || ! isPlain( a.normal, Float32Array, 3, false ) || ! isPlain( a.snormal, Float32Array, 3, false )
        || ! isPlain( a.aux, Float32Array, 4, false ) || ! isPlain( a.color, Uint16Array, 4, true ) ) continue;
      list.push( { id, p, n, g, key: this._homeKey( p ), start: 0, count: g.index.count, point: 0, first: false, look: null, pos: a.position, nor: a.normal, posAt: 0, norAt: 0, rest: false, open: false, seenAt: 0, seen: - 1, z: 0 } );
    }
    const first = new Map();
    for ( const s of list ) if ( ! first.has( s.key ) ) first.set( s.key, s.n );
    list.sort( ( a, b ) => first.get( a.key ) - first.get( b.key ) || a.n - b.n );
    let block = 0;
    for ( const s of list ) {
      s.point = T.points; s.start = T.corners;
      T.points += s.pos.count; T.corners += s.count;
      const b = Math.floor( s.start / BLOCK );
      s.first = b !== block; block = b;
      T.slots.set( s.id, s );
    }
    T.group.matrixAutoUpdate = false;
    T.group.visible = false;
    T.group.raycast = noRaycast;
    v.root.add( T.group );
    return T;
  }

  // the look a part has when nothing is picked, tinted or coloured by bone
  _homeKey( p ) {
    const known = this._home.get( p );
    if ( known !== undefined ) return known;
    const u = p.mat.uniforms, t = p.natural, hex = ( c ) => c.getHexString();
    const own = Object.keys( u ).filter( ( k ) => ! ( k in shared ) && ! TONE_NAMES.includes( k ) && ! /^(uMottle|uCavFine|uFx)/.test( k ) );
    const key = [ t.base, t.mid, t.shade, t.cavity, t.line ].map( hex ).join() + ( p.def.mottle ? JSON.stringify( p.def.mottle ) : '' )
      + own.map( ( k ) => { const x = u[ k ].value; return typeof x === 'number' ? x : x.toArray().join(); } ).join( '|' );
    this._home.set( p, key );
    return key;
  }

  // the room in the chip's memory for a whole row, still empty: the next of its buffers (one at a time: each is wiped
  // when it is first written to, 45 ms for all six of the whole body's)
  _empty( T ) {
    this.sentAt = now();
    const holds = T.holds, i = T.buffers.size;
    this._buffer( T, holds[ i ] );
    if ( i + 1 < holds.length ) return;
    if ( ! T.poses ) { T.geometry = this._layout( T, { position: 'position', normal: 'normal' } ); return; }
    // (a Play's: a layout for each four poses that lie side by side)
    const four = ( k ) => ( { position: 'P' + k, position1: 'P' + ( k + 1 ), position2: 'P' + ( k + 2 ), position3: 'P' + ( k + 3 ), normal: 'N' + k, normal1: 'N' + ( k + 1 ), normal2: 'N' + ( k + 2 ), normal3: 'N' + ( k + 3 ) } );
    T.frames = Array.from( { length: T.poses.n - 3 }, ( _, k ) => this._layout( T, four( k ) ) );
    T.geometry = T.frames[ 0 ];
  }

  _buffer( T, [ name, type, n, bytes, normalized, often ] ) {
    const gl = this.v.renderer.getContext(), corners = name === 'index', count = corners ? T.corners : T.points;
    const target = corners ? gl.ELEMENT_ARRAY_BUFFER : gl.ARRAY_BUFFER, b = gl.createBuffer();
    // (the corners' buffer belongs to whatever layout of points is bound: none of three.js' while it is made and filled)
    const bound = gl.getParameter( gl.VERTEX_ARRAY_BINDING );
    gl.bindVertexArray( null );
    gl.bindBuffer( target, b );
    gl.bufferData( target, count * n * bytes, often ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW );
    gl.bufferSubData( target, 0, new Uint8Array( 8 ) );
    gl.bindBuffer( target, null );
    gl.bindVertexArray( bound );
    T.buffers.set( name, new THREE.GLBufferAttribute( b, gl[ type ], n, bytes, count, normalized ) );
  }

  // a way to read a row: which of its buffers the shaders get as the places and the normals; the rest is the same for all
  _layout( T, which ) {
    const g = new THREE.BufferGeometry();
    for ( const [ name, of ] of Object.entries( { ...which, snormal: 'snormal', aux: 'aux', color: 'color' } ) ) g.setAttribute( name, T.buffers.get( of ) );
    g.setIndex( T.buffers.get( 'index' ) );
    g.boundingSphere = new THREE.Sphere(); // (three.js reads its middle to put things in order; one row, one middle)
    return g;
  }

  // the points and corners of the next parts of a row, to the chip
  _fill( T ) {
    this.sentAt = now();
    const gl = this.v.renderer.getContext(), list = T.list, from = T.at, most = T.poses ? POSED_ROOM : ROOM;
    let to = from, points = 0, corners = 0;
    while ( to < list.length && ( to === from || points + list[ to ].pos.count <= most ) ) { points += list[ to ].pos.count; corners += list[ to ].count; to ++; }
    // (the same room for one load after the other)
    let R = this._room;
    if ( ! R || R.points < points ) { const n = Math.max( ROOM, points ); R = this._room = { points: n, P: new Float32Array( n * 3 ), N: new Float32Array( n * 3 ), S: new Float32Array( n * 3 ), A: new Float32Array( n * 4 ), C: new Uint16Array( n * 4 ), I: R?.I }; }
    if ( ! R.I || R.I.length < corners ) R.I = new Uint32Array( Math.ceil( corners * 1.1 ) );
    const { P, N, S, A, C, I } = R, point0 = list[ from ].point, corner0 = list[ from ].start;
    for ( let j = from; j < to; j ++ ) {
      const s = list[ j ], a = s.g.attributes, at = s.point - point0, ix = s.g.index.array, up = s.point;
      if ( ! T.poses ) { P.set( a.position.array, at * 3 ); N.set( a.normal.array, at * 3 ); }
      S.set( a.snormal.array, at * 3 ); A.set( a.aux.array, at * 4 );
      C.set( a.color.array, at * 4 );
      for ( let k = at * 4, end = k + s.pos.count * 4; k < end; k += 4 ) C[ k ] = s.n; // (r: the part's number; the grey that was there is for the fallback look alone)
      for ( let k = 0, i = s.start - corner0, end = ix.length; k < end; k ++, i ++ ) I[ i ] = ix[ k ] + up;
      s.posAt = a.position.version; s.norAt = a.normal.version; s.rest = ! s.g.userData.bent;
      s.open = isOpen( a.aux.array );
    }
    const bound = gl.getParameter( gl.VERTEX_ARRAY_BINDING ); // (as in _buffer)
    gl.bindVertexArray( null );
    const send = ( name, n, bytes, array, at = point0, count = points, target = gl.ARRAY_BUFFER ) => { gl.bindBuffer( target, T.buffers.get( name ).buffer ); gl.bufferSubData( target, at * n * bytes, array, 0, count * n ); gl.bindBuffer( target, null ); };
    if ( T.poses ) for ( let k = 0; k < T.poses.n; k ++ ) {
      const Q = R.Q ||= new Int16Array( R.points * 4 );
      for ( let j = from; j < to; j ++ ) {
        const K = T.poses.parts.get( list[ j ].id ), at = list[ j ].point - point0;
        P.set( K.P[ k ], at * 3 ); Q.set( K.N[ k ], at * 4 );
      }
      send( 'P' + k, 3, 4, P ); send( 'N' + k, 4, 2, Q );
    } else { send( 'position', 3, 4, P ); send( 'normal', 3, 4, N ); }
    send( 'snormal', 3, 4, S );
    send( 'aux', 4, 4, A );
    send( 'color', 4, 2, C );
    send( 'index', 1, 4, I, corner0, corners, gl.ELEMENT_ARRAY_BUFFER );
    gl.bindVertexArray( bound );
    T.at = to;
  }

  // A part whose points changed (a Play bent it, or it is back at rest) and have stood still since: into the row
  // again. Nothing on screen changes by it, so no frame is asked for.
  _resend( T ) {
    if ( this._again ) return;
    this._again = setTimeout( () => {
      this._again = 0;
      const v = this.v, gl = v.renderer.getContext(), t0 = now();
      if ( this.off || this.table !== T || v.contextLost > v.contextRestored ) return;
      let left = false;
      for ( const R of this.fine ? [ T, this.fine ] : [ T ] ) for ( const s of R.slots.values() ) {
        if ( s.posAt === s.pos.version && s.norAt === s.nor.version ) continue;
        const seen = s.pos.version + s.nor.version;
        if ( s.seen !== seen ) { s.seen = seen; s.seenAt = t0; }
        if ( v.moving || t0 - s.seenAt < STILL_MS || now() - t0 > SLICE_MS ) { left = true; continue; }
        gl.bindBuffer( gl.ARRAY_BUFFER, R.buffers.get( 'position' ).buffer ); gl.bufferSubData( gl.ARRAY_BUFFER, s.point * 12, s.pos.array );
        gl.bindBuffer( gl.ARRAY_BUFFER, R.buffers.get( 'normal' ).buffer ); gl.bufferSubData( gl.ARRAY_BUFFER, s.point * 12, s.nor.array );
        gl.bindBuffer( gl.ARRAY_BUFFER, null );
        s.posAt = s.pos.version; s.norAt = s.nor.version; s.rest = ! s.g.userData.bent;
        this.news = true; this.sentAt = t0;
      }
      if ( left ) this._resend( T );
    }, STILL_MS / 2 );
  }

  // ---- the parts that a Play bends ----------------------------------------

  // Those parts (their ids) will change with every picture: their own row, a little at a time. Asked for ahead (a Play got
  // ready), or found while they are drawn.
  bend( ids ) {
    const T = this.table, now_ = T?.live, want = ids.filter( ( id ) => T?.slots.has( id ) );
    if ( this.off || ! T || want.length < LIVE_FROM || now_ && want.every( ( id ) => now_.slots.has( id ) ) ) return;
    this._ahead( T, this._planLive( T, new Set( want ) ), 'live' );
  }

  // A Play whose poses are known (js/play_poses.js): its bent parts with their points at every pose. True: they are on their way
  pose( poses ) {
    const T = this.table;
    if ( this.off || ! T || T.posed?.poses === poses || this._no === poses ) return false;
    if ( this._bend?.L.poses === poses ) return true;
    const ids = poses.bending(), L = this._planLive( T, new Set( ids ), poses );
    if ( L.points * poses.n > POSED_MOST || L.list.length < ids.filter( ( id ) => T.slots.has( id ) ).length ) { this._no = poses; this.bend( ids ); return false; }
    this._ahead( T, L, 'posed' );
    return true;
  }
  // (no Play is open any more)
  unpose() {
    this._no = null;
    if ( this._bend?.L.poses ) this._dropBend();
    for ( const T of this.tables.values() ) this._freeRow( T, 'posed' );
  }
  // a small row that nobody waits for any more, half made
  _dropBend() {
    const { T, L } = this._bend || {};
    this._bend = null;
    if ( L && T.context === this.v.contextRestored && this.v.contextLost <= this.v.contextRestored ) for ( const b of L.buffers.values() ) this.v.renderer.getContext().deleteBuffer( b.buffer );
  }
  // can a picture of it be put together on the chip?
  shows( poses ) { return ! this.off && this.table?.posed?.poses === poses; }

  _ahead( T, L, what ) {
    this._dropBend();
    this._bend = { T, L, what };
    if ( this._bending ) return;
    const step = () => {
      this._bending = 0;
      const { T, L, what } = this._bend || {}, v = this.v;
      if ( ! L || this.off || this.table !== T || T.context !== v.contextRestored || v.contextLost > v.contextRestored ) { this._dropBend(); return; }
      try {
        const t0 = now();
        do if ( L.buffers.size < L.holds.length ) this._empty( L ); else this._fill( L ); while ( L.at < L.list.length && now() - t0 < SLICE_MS );
        if ( L.at < L.list.length ) { this._bending = setTimeout( step, 0 ); return; }
        this._bend = this._room = null;
        this._freeRow( T, what );
        T[ what ] = L;
        this.news = true;   // (from now on they are drawn from it)
        if ( L.poses ) this._freeRow( T, 'live' );
      } catch ( e ) { this.fail( e ); }
    };
    this._bending = setTimeout( step, 0 );
  }

  _planLive( T, ids, poses = null ) {
    const L = { list: [], slots: new Map(), points: 0, corners: 0, at: 0, geometry: null, holds: null, buffers: new Map(), draws: new Map(), mapDraw: null, group: T.group, P: null, N: null, from: Infinity, to: 0, poses, shown: null };
    for ( const { id } of T.list ) {   // (in the order of the big row: parts of one look stay side by side)
      const s = this._slot( T, id );
      if ( ! ids.has( id ) || poses && ( poses.parts.get( s.id ).g !== s.g || ! poses.parts.get( s.id ).s.nrm ) ) continue;
      const l = { ...s, point: L.points, start: L.corners, first: false, posAt: - 1, norAt: - 1 };
      L.points += s.pos.count; L.corners += s.count;
      L.list.push( l ); L.slots.set( s.id, l );
    }
    const [ position, normal, ...same ] = HOLDS;
    if ( poses ) L.holds = [ ...Array.from( { length: poses.n }, ( _, k ) => [ [ 'P' + k, 'FLOAT', 3, 4, false ], [ 'N' + k, 'SHORT', 4, 2, true ] ] ).flat(), ...same ];
    else { L.holds = [ [ ...position, true ], [ ...normal, true ], ...same ]; L.P = new Float32Array( L.points * 3 ); L.N = new Float32Array( L.points * 3 ); }
    return L;
  }

  // its places and normals as they are now, if they are not there yet
  _freshen( L, l, s ) {
    if ( l.posAt === s.pos.version && l.norAt === s.nor.version ) return;
    L.P.set( s.pos.array, l.point * 3 ); L.N.set( s.nor.array, l.point * 3 );
    l.posAt = s.pos.version; l.norAt = s.nor.version;
    L.from = Math.min( L.from, l.point ); L.to = Math.max( L.to, l.point + s.pos.count );
  }
  _sendLive( L ) {
    const gl = this.v.renderer.getContext(), from = L.from * 3, n = ( L.to - L.from ) * 3;
    gl.bindBuffer( gl.ARRAY_BUFFER, L.buffers.get( 'position' ).buffer ); gl.bufferSubData( gl.ARRAY_BUFFER, from * 4, L.P, from, n );
    gl.bindBuffer( gl.ARRAY_BUFFER, L.buffers.get( 'normal' ).buffer ); gl.bufferSubData( gl.ARRAY_BUFFER, from * 4, L.N, from, n );
    gl.bindBuffer( gl.ARRAY_BUFFER, null );
    L.from = Infinity; L.to = 0;
  }

  // which of a posed row's layouts this picture is drawn from: the four poses round the moment, or where the movement stands
  _frameOf( L, at ) {
    if ( ! at.parts ) { L.geometry = L.frames[ at.k ]; return; }
    if ( L.shown !== at ) {
      if ( ! L.held ) {   // (one more layout, for the place where the movement stands still)
        this._buffer( L, [ 'heldP', 'FLOAT', 3, 4, false, true ] ); this._buffer( L, [ 'heldN', 'FLOAT', 3, 4, false, true ] );
        L.held = this._layout( L, { position: 'heldP', position1: 'P0', position2: 'P0', position3: 'P0', normal: 'heldN', normal1: 'N0', normal2: 'N0', normal3: 'N0' } );
      }
      const gl = this.v.renderer.getContext();
      const send = ( name, of ) => { gl.bindBuffer( gl.ARRAY_BUFFER, L.buffers.get( name ).buffer ); for ( const l of L.list ) gl.bufferSubData( gl.ARRAY_BUFFER, l.point * 12, of( at.parts.get( l.id ), L.poses.parts.get( l.id ).s ) ); gl.bindBuffer( gl.ARRAY_BUFFER, null ); };
      send( 'heldP', ( H, s ) => H?.P || s.pos ); send( 'heldN', ( H, s ) => H?.N || s.nrm );
      L.shown = at;
    }
    L.geometry = L.held;
  }

  // ---- the looks --------------------------------------------------------

  // Every part's settings, and the parts that share them. Run once after something changed them.
  _sortLooks( T ) {
    this.stale = false;
    this._sorted = T;
    const v = this.v, list = T.list;
    if ( ! this._own ) {
      const u = list[ 0 ].p.mat.uniforms;
      this._own = [ ...TONE_NAMES, ...Object.keys( u ).filter( ( k ) => ! ( k in shared ) && ! TONE_NAMES.includes( k ) ) ].map( ( k ) => {
        const x = u[ k ].value;
        return { k, n: typeof x === 'number' ? 1 : x.isColor ? 3 : x.toArray().length, colour: !! x.isColor };
      } );
      this._size = this._own.reduce( ( s, o ) => s + o.n, 0 );
      this._toneSize = TONE_NAMES.length * 3;
    }
    const size = this._size, all = this._values?.length === size * list.length ? this._values : this._values = new Float64Array( size * list.length );
    let at = 0;
    for ( const s of list ) {
      const u = s.p.mat.uniforms;
      for ( const o of this._own ) {
        const x = u[ o.k ].value;
        if ( o.n === 1 ) all[ at ++ ] = x;
        else if ( o.colour ) { all[ at ++ ] = x.r; all[ at ++ ] = x.g; all[ at ++ ] = x.b; }
        else { all[ at ++ ] = x.x; all[ at ++ ] = x.y; if ( o.n > 2 ) all[ at ++ ] = x.z; }
      }
    }
    // the same settings, tones and all; or, when hardly any two parts have the same tones, all but the tones
    const kinds = new Set();
    for ( let i = 0; i < list.length && kinds.size <= MANY; i ++ ) kinds.add( this._hash( all, i * size, 0 ) );
    const own = kinds.size > MANY;
    for ( let i = 0; i < list.length; i ++ ) list[ i ].look = this._look( list[ i ].p, all, i * size, own, list[ i ].open );
    if ( own ) this._writeTones( list, all, size );
    // (looks of long ago)
    if ( this.lookCount > KEPT ) {
      const used = new Set( list.map( ( s ) => s.look ) );
      for ( const [ h, bucket ] of this.looks ) {
        const keep = bucket.filter( ( L ) => used.has( L ) );
        for ( const L of bucket ) if ( ! used.has( L ) ) this._dropLook( L );
        if ( keep.length ) this.looks.set( h, keep ); else this.looks.delete( h );
      }
      this.lookCount = used.size;
    }
  }

  // Has something changed a part's settings without saying so (stale)? A picture drawn while nothing moves looks at every
  // part, one of a turn at one part in LOOK_EVERY: there it shows a quarter of a second later.
  _changed( T ) {
    if ( this._sorted !== T ) return true;
    const list = T.list, all = this._values, own = this._own, size = this._size, step = this.v.moving && ! this.v.suspended ? LOOK_EVERY : 1;
    this._lookAt = ( this._lookAt + 1 ) % step;
    for ( let i = this._lookAt; i < list.length; i += step ) {
      const s = list[ i ], u = s.own ||= own.map( ( o ) => s.p.mat.uniforms[ o.k ] );
      let at = i * size;
      for ( let k = 0; k < own.length; k ++ ) {
        const x = u[ k ].value, o = own[ k ];
        if ( o.n === 1 ) { if ( all[ at ++ ] !== x ) return true; }
        else if ( o.colour ) { if ( all[ at ] !== x.r || all[ at + 1 ] !== x.g || all[ at + 2 ] !== x.b ) return true; at += 3; }
        else { if ( all[ at ] !== x.x || all[ at + 1 ] !== x.y || o.n > 2 && all[ at + 2 ] !== x.z ) return true; at += o.n; }
      }
    }
    return false;
  }

  _hash( all, at, from ) {
    let h = 7;
    for ( let i = at + from; i < at + this._size; i ++ ) h = ( Math.imul( h, 31 ) + Math.trunc( all[ i ] * 65536 ) ) | 0;
    return h;
  }

  _look( p, all, at, own, open ) {
    const from = own ? this._toneSize : 0, h = this._hash( all, at, from ) ^ ( own ? 0x5bd1e995 : 0 );
    let bucket = this.looks.get( h );
    if ( ! bucket ) this.looks.set( h, bucket = [] );
    find: for ( const L of bucket ) {
      if ( L.own !== own || L.open !== open ) continue;
      for ( let i = from; i < this._size; i ++ ) if ( L.values[ i ] !== all[ at + i ] ) continue find;
      return L;
    }
    const L = { own, open, kind: leanKind( p.mat, open ), values: all.slice( at, at + this._size ), material: celTogether( p.mat, this._tablePlaces(), own ? this._tableTones() : null ) };
    bucket.push( L );
    this.lookCount ++;
    return L;
  }

  // the number of this see-through material's colour, - 1: no room for one more
  _paleOf( mat ) {
    let i = this.pale.get( mat );
    if ( i !== undefined ) return i;
    if ( ! this._paleMat ) this._paleMat = fadeTogether( mat, this._tablePlaces(), this._pales = { value: Array.from( { length: PALES }, () => new THREE.Color() ) } );
    i = this.pale.size < PALES ? this.pale.size : - 1;
    if ( i >= 0 ) this._pales.value[ i ] = mat.uniforms.uColor.value; // (the very same colour: the page's look changes it there)
    this.pale.set( mat, i );
    return i;
  }

  // What a button may ask for that nothing drew before: made ready while the page rests (js/ahead.js)
  readyAhead( ahead, mat, pale ) {
    if ( this.off ) return;
    try {
      this.seen.readyAhead( ahead, this._tablePlaces(), !! this.v.section.motionsUrl );
      ahead.add( celTogether( mat, this._tablePlaces(), this._tableTones() ), null, true, { runs: true } ); // (Colour by bone)
      if ( pale && this._paleOf( pale ) >= 0 ) ahead.add( this._paleMat, null, true, { runs: true } );      // (a whole that a card's row lights: Viewer.setLit)
      if ( this.v.section.motionsUrl ) {   // (a Play)
        const three = [ Float32Array, 3, false ], short = [ Int16Array, 4, true ], part = { position: three, normal: short, snormal: three, aux: [ Float32Array, 4, false ], color: [ Uint16Array, 4, true ], position1: three, position2: three, position3: three, normal1: short, normal2: short, normal3: short };
        ahead.add( celTogether( mat, this._tablePlaces(), null, true ), part, true, { runs: true } );
        ahead.add( celTogether( mat, this._tablePlaces(), null, true ), { ...part, normal: three }, true, { runs: true } ); // (where it stands: _frameOf)
        ahead.add( this.v.ink.togetherMaterial( this._tablePlaces(), true ), part, true, { runs: true, layer: ID_LAYER } );
      }
    } catch ( e ) { this.fail( e ); }
  }

  _dropLook( L ) {
    for ( const T of this.tables.values() ) for ( const t of [ T, T.live, T.posed ] ) if ( t ) { t.draws.get( L )?.removeFromParent(); t.draws.delete( L ); }
    for ( const m of [ L.material, L.posed, L.once, L.posedOnce ] ) m?.dispose();
  }

  // ---- the tables -------------------------------------------------------

  _tablePlaces() {
    if ( ! this.places ) {
      const n = Math.ceil( this.v.parts.size / ROW ), t = new THREE.DataTexture( new Float32Array( ROW * 4 * 4 * n ), ROW * 4, n, THREE.RGBAFormat, THREE.FloatType );
      for ( let i = 15; i < t.image.data.length; i += 16 ) t.image.data[ i ] = 1;   // (nothing is pushed back)
      t.needsUpdate = true;
      this.places = { value: t };
    }
    return this.places;
  }

  _tableTones() {
    if ( ! this.tones ) {
      const n = Math.ceil( this.v.parts.size / TONE_ROW ), t = new THREE.DataTexture( new Float32Array( TONE_ROW * 8 * 4 * n ), TONE_ROW * 8, n, THREE.RGBAFormat, THREE.FloatType );
      t.needsUpdate = true;
      this.tones = { value: t };
    }
    return this.tones;
  }

  _writeTones( list, all, size ) {
    const t = this._tableTones().value, a = t.image.data;
    list.forEach( ( s, i ) => {
      const to = s.n * 32, from = i * size;
      for ( let k = 0; k < TONE_NAMES.length; k ++ ) { a[ to + k * 4 ] = all[ from + k * 3 ]; a[ to + k * 4 + 1 ] = all[ from + k * 3 + 1 ]; a[ to + k * 4 + 2 ] = all[ from + k * 3 + 2 ]; }
    } );
    t.needsUpdate = true;
  }

  // ---- a frame ----------------------------------------------------------

  // The parts sorted for a frame seen by cam. hulls: the outline hulls are drawn (the ink is off). False: every part on
  // its own, as ever.
  begin( cam, hulls = false ) {
    const T = this.table;
    if ( this.off || ! T ) return false;
    try { return this._begin( T, cam, hulls ); } catch ( e ) { this.fail( e ); return false; }
  }

  _begin( T, cam, hulls ) {
    const v = this.v, root = v.root;
    if ( T.context !== v.contextRestored || this.fine && this.fine.context !== v.contextRestored ) { // (the chip has lost the row: made again)
      const set = this._set;
      this.table = this.fine = null;
      for ( const [ s, t ] of [ ...this.tables ] ) if ( t.context !== v.contextRestored ) { this._free( t ); this.tables.delete( s ); }
      if ( ! set ) return false;
      this.show( set );
      if ( ! this.table ) return false;
      T = this.table;
    }
    const F = this.fine;
    if ( ! this.order || ! this._holds( this.order, T, F, hulls ) ) this.order = this._ask( T, F, hulls );
    this._see( this.order, T, F, cam );
    return true;
  }

  // Has only the view changed since the parts were asked? Whoever changes something about them asks for a picture (viewer.requestRender), and
  // that is news. (Asked for every picture of a turn: nothing here goes through all the parts)
  _holds( O, T, F, hulls ) {
    const v = this.v;
    if ( ! this.onTheMove || this.news || this.stale || O.T !== T || O.F !== F || O.hulls !== hulls || ! this._others || v._motionParts || v._motionPoses || v._motionFresh || v._ap.anim ) return false;
    if ( this._changed( T ) ) { this.stale = true; return false; }
    // (what changed without a word is found all the same, within half a second)
    const all = this._known;
    this._askAt = ( this._askAt + 1 ) % ASK_EVERY;
    for ( let i = this._askAt; i < all.length; i += ASK_EVERY ) if ( this._other( all[ i ], O ) ) return false;
    return true;
  }
  // is this part another than when it was asked?
  _other( q, O ) {
    const m = q.p.mesh || null;
    if ( q.m !== m || m && q.shown !== m.visible ) return true;
    if ( ! m || ! m.visible ) return false;
    return q.g !== m.geometry || q.material !== m.material || q.order !== m.renderOrder || q.stencil !== q.p.mat.stencilRef || q.hung !== hangs( m ) || O.stands && ! sameNumbers( m.matrix.elements, m.matrixWorld.elements );
  }

  // Every part asked: what is it now? The answer is a new order
  _ask( T, F, hulls ) {
    const v = this.v, root = v.root;
    this.news = false;
    if ( this.stale || this._changed( T ) ) {
      this._sortLooks( T );
      if ( F ) for ( const f of F.list ) { const look = T.slots.get( f.id )?.look; f.look = look && look.open === f.open ? look : null; }
    }
    if ( ! this._others ) {
      const own = new Set();
      for ( const p of v.parts.values() ) if ( p.mesh ) { own.add( p.mesh ); own.add( p.hullMesh ); }
      const groups = new Set( [ ...this.tables.values() ].map( ( t ) => t.group ) );
      this._others = root.children.filter( ( o ) => ! own.has( o ) && ! groups.has( o ) );
    }
    const stands = this._stand();
    // a Play that the chip puts together (js/muscle_motion.js _light): what bends is drawn from its row of poses
    const keys = v._motionPoses, play = keys && ! hulls && this.shows( keys ) ? T.posed : null;
    if ( play ) this._frameOf( play, keys.now ); else v._motionFresh?.();
    if ( ! this._named ) {
      this._named = this._write = true;
      const table = this._tablePlaces().value.image.data;
      for ( const s of T.list ) { const u = s.p.mesh?.userData.idMat?.uniforms; if ( u ) { table[ s.n * 16 + 12 ] = u.uId.value; table[ s.n * 16 + 13 ] = u.uNum ? u.uNum.value : 0; } }
    }
    let all = this._known;
    if ( all?.length !== v.parts.size ) { all = this._known = []; for ( const [ id, p ] of v.parts ) all.push( new Known( all.length, id, p ) ); }
    // list: what is drawn from a row, or named in the outlines' map from one; at: the places that they stand in (most stand where the one before stands)
    const O = { T, F, hulls, stands, list: [], at: [], shown: 17, posed: 0, bent: 0, alone: 0 }, at = O.at;
    const map = this.walkMap, main = this.walkMain, over = this.walkRest, between = this._between, curved = this._curved;
    map.length = main.length = over.length = between.length = curved.length = 0;
    map.push( T.group ); main.push( T.group );
    if ( F ) { map.push( F.group ); main.push( F.group ); }
    for ( const o of this._others ) { map.push( o ); main.push( o ); over.push( o ); }
    // (js/once.js: what three.js draws itself; not: why it cannot be)
    const once = O.once = { solo: [], not: hulls ? 'hulls' : '' };
    const solo = ( m, p, pale, hung, s ) => {
      if ( pale ) { over.push( m ); if ( m.layers.isEnabled( ID_LAYER ) ) once.not ||= 'a see-through part in the map: ' + p.def.id; return; }
      const kind = m.material === p.mat ? leanKind( p.mat, !! s?.open && s.g === m.geometry ) : null;
      if ( kind === null || ! m.layers.isEnabled( ID_LAYER ) || ! m.userData.idMat ) once.not ||= 'a look of its own: ' + p.def.id;
      once.solo.push( { m, p, kind } );
      if ( hung ) for ( const c of m.children ) if ( c.visible ) over.push( c );
    };
    this.inMap.clear();
    let bent = false, shown = 17;
    for ( const q of all ) {
      const { id, p } = q, m = q.m = p.mesh || null;
      if ( ! m ) continue;
      if ( hulls && p.hullMesh.visible ) main.push( p.hullMesh );
      q.shown = m.visible;
      if ( ! m.visible ) continue;
      const g = q.g = m.geometry, w = m.matrixWorld.elements, pale = m.material !== p.mat && !! m.material.userData.away, hung = hangs( m );
      q.material = m.material; q.order = m.renderOrder; q.stencil = p.mat.stencilRef; q.hung = hung;
      // (which parts are shown at all, which of them see-through, and where they stand, but for those that a Play moves: the looks at what is seen hold for that)
      shown = Math.imul( shown, 31 ) + q.n * 2 + ( pale ? 1 : 0 ) | 0;
      if ( ! v._motionParts?.has( id ) ) shown = Math.imul( shown, 31 ) + ( w[ 12 ] * 1e5 + w[ 13 ] * 3e6 + w[ 14 ] * 9e7 | 0 ) | 0;
      // What is looked at closely: from the finer level's row. In the shape of the whole level: a see-through part, for those go from the back to the
      // front; and in _see one that lies hidden or so far off that nobody sees the difference, and every one while the model moves if this device is too slow for more
      const whole = T.slots.get( id ) || null, f = F?.slots.get( id ), own = !! f?.look && f.g === g, rests = own && f.rest && !! whole?.rest && ! f.g.userData.bent && ! whole.g.userData.bent;
      const s = own && ! ( rests && pale ) ? f : whole, posed = play?.slots.get( id );
      let row = s === f ? F : T, r = s;
      if ( posed && posed.g === g ) { O.posed ++; row = play; r = posed; }
      else {
        const same = rests || !! s && s.g === g && s.pos === g.attributes.position;
        if ( rests ) { whole.posAt = whole.pos.version; whole.norAt = whole.nor.version; }
        if ( same && s.rest && ! s.g.userData.bent ) { s.posAt = s.pos.version; s.norAt = s.nor.version; }   // (bent, and put back since: the row holds that very shape)
        const still = same && s.posAt === s.pos.version && s.norAt === s.nor.version;
        if ( ! still ) {
          const l = pale ? null : same && T.live?.slots.get( id );   // (bent: it lies in the small row)
          bent ||= same;
          if ( same && ! pale ) curved.push( id );
          if ( ! l || l.pos !== s.pos ) { map.push( m ); main.push( m ); solo( m, p, pale, hung, s ); if ( pale ) between.push( m ); continue; }
          this._freshen( T.live, l, s );
          row = T.live; r = l;
        }
      }
      // (its face in the outlines' map is the same whatever it is drawn with; a see-through one is not in it)
      const inMap = m.layers.isEnabled( ID_LAYER ), hue = ! pale ? 0 : row === T ? this._paleOf( m.material ) : - 1;
      if ( hung ) for ( const c of m.children ) if ( c.visible && c.material?.transparent && c.renderOrder === 2 ) between.push( c ); // (drawn along with it)
      const alone = hung || ( pale ? hue < 0 || m.renderOrder !== 2 : m.material !== p.mat || p.mat.stencilRef !== 0 || m.renderOrder !== 0 );
      if ( inMap ) this.inMap.add( m );
      if ( alone ) {
        if ( row === play ) g.userData.fresh?.();   // (three.js draws its own points)
        main.push( m ); solo( m, p, pale, hung, s ); if ( pale ) between.push( m ); if ( ! inMap ) continue;
      } else if ( ! pale && ( ! inMap || s.look.kind === null ) ) once.not ||= ( inMap ? 'a look of its own: ' : 'not in the map: ' ) + id;
      q.whole = whole; q.s = s; q.row = row; q.r = r; q.pale = pale; q.hue = hue; q.alone = alone; q.inMap = inMap; q.culled = m.frustumCulled;
      q.free = row === F && rests; q.plain = m.material === p.mat && ! hung; q.light = ! alone && whole !== null && ( row === T || q.free );
      q.inRow = q.inT = null;
      if ( ! at.length || w !== at[ at.length - 1 ] && ! sameNumbers( w, at[ at.length - 1 ] ) ) at.push( w );
      q.at = at.length - 1;
      const b = ballOf( g ), B = whole ? ballOf( whole.g ) : b;
      q.x = b.center.x; q.y = b.center.y; q.z = b.center.z; q.rad = b.radius * ( stands ? 1.000001 : m.matrixWorld.getMaxScaleOnAxis() );
      q.X = B.center.x; q.Y = B.center.y; q.Z = B.center.z; q.RAD = B.radius;
      if ( F ) q.mm = v.closeMm( p );
      O.list.push( q );
    }
    O.shown = shown; O.bent = curved.length + O.posed; O.alone = main.length - ( F ? 2 : 1 ) - this._others.length;
    if ( T.live && T.live.to ) this._sendLive( T.live );
    if ( curved.length >= LIVE_FROM && ! this._bend && ! curved.every( ( id ) => T.live?.slots.has( id ) ) ) this.bend( curved );
    if ( bent ) this._resend( T );
    return O;
  }

  // The parts of an order as the camera sees them: which are in the picture, and which list each is drawn from
  _see( O, T, F, cam ) {
    const v = this.v, S = this.seen, places = this._tablePlaces().value, table = places.image.data, P = this._sides, a = cam.matrixWorldInverse.elements;
    cam.updateMatrixWorld();
    this._ps.multiplyMatrices( cam.projectionMatrix, cam.matrixWorldInverse );
    this._fr.setFromProjectionMatrix( cam.projectionMatrix, cam.coordinateSystem, cam.reversedDepth );   // (the sides of the picture, as the camera sees them)
    this._fr.planes.forEach( ( { normal: n, constant }, i ) => { P[ i * 4 ] = n.x; P[ i * 4 + 1 ] = n.y; P[ i * 4 + 2 ] = n.z; P[ i * 4 + 3 ] = constant; } );
    for ( const d of this.open ) { d._multiDrawCount = 0; d.visible = false; }
    this.open.length = 0;
    // The places as three.js works them out: the rows of the model-view matrix
    const n = O.at.length * 12;
    if ( ! this._V || this._V.length < n ) { this._V = new Float64Array( n ); this._V32 = new Float32Array( n ); }
    const V = this._V, V32 = this._V32;
    for ( let k = 0, j = 0; k < O.at.length; k ++ ) {
      const w = O.at[ k ];
      for ( let r = 0; r < 3; r ++ ) for ( let c = 0; c < 16; c += 4, j ++ ) V32[ j ] = V[ j ] = a[ r ] * w[ c ] + a[ r + 4 ] * w[ c + 1 ] + a[ r + 8 ] * w[ c + 2 ] + a[ r + 12 ] * w[ c + 3 ];
    }
    // (a picture of a movement: each part from the lightest list that shows no difference; 0: the full lists)
    const may = this.onTheMove && T.light ? this.lighter.offPerMetre( cam, this._ps, v.picture.tall ) : 0;
    if ( ! may ) { this.lighter.rested(); S.rested(); }
    S.begins( O.shown );
    if ( v._ap.anim ) S.forget();   // (a spread opens or closes)
    const none = this.hides = may && ! O.hulls ? S.hidden( cam ) : null, misses = S.misses;   // (the finished picture does not go by it: thin things that no dot of a look met can be seen in it)
    const reach = F ? v.closeUpTo( FINE_TO ) : 0, coarse = this.onTheMove && ! this.fineMoving, pales = this._paleNow;
    let changed = this._write, parts = 0, fine = 0, out = 0, saved = 0;
    this._write = false;
    pales.length = 0;
    this.last.drawn = 0;
    for ( const q of O.list ) {
      const k = q.at * 12, whole = q.whole, x = V[ k ] * q.x + V[ k + 1 ] * q.y + V[ k + 2 ] * q.z + V[ k + 3 ], y = V[ k + 4 ] * q.x + V[ k + 5 ] * q.y + V[ k + 6 ] * q.z + V[ k + 7 ], z = V[ k + 8 ] * q.x + V[ k + 9 ] * q.y + V[ k + 10 ] * q.z + V[ k + 11 ];
      if ( q.culled && beside( P, x, y, z, - q.rad ) ) { if ( ! q.alone ) parts ++; continue; }
      const near = - ( V[ k + 8 ] * q.X + V[ k + 9 ] * q.Y + V[ k + 10 ] * q.Z + V[ k + 11 ] ) - q.RAD, hid = none !== null && whole !== null && ! q.pale && none[ q.n ] >= misses;
      let row = q.row, list = q.r;
      if ( q.free && q.plain && ( hid || coarse || near > reach * q.mm ) ) { row = T; list = whole; }
      const at = q.n * 16;
      let back = 1, off = 0;
      if ( may && q.light ) {
        let light = lighterOf( whole, near, may );   // (far enough off while the model moves: the finer shape is not needed either)
        if ( hid && whole.least && whole.least.count < light.count ) { saved += light.count - whole.least.count; light = whole.least; }
        if ( light !== whole ) { list = light; row = T; }
        if ( hid ) {
          // (further back, along the line from the eye: by as much as its own surface and that over it may be off)
          off = light === whole ? 0 : light.off;
          back = 1 + ( off + may * Math.max( 0, near ) ) / Math.max( near, ( near + q.RAD ) / 2, 0.05 );
          out ++;
        }
      }
      const by = back === 1 ? 1 : Math.fround( 1 / back );
      if ( ! changed ) { if ( table[ at + 15 ] !== by || back !== 1 ) changed = true; else for ( let i = 0; i < 12; i ++ ) if ( table[ at + i ] !== V32[ k + i ] ) { changed = true; break; } }
      if ( changed ) { if ( back === 1 ) for ( let i = 0; i < 12; i ++ ) table[ at + i ] = V32[ k + i ]; else for ( let i = 0; i < 12; i ++ ) table[ at + i ] = V[ k + i ] * back; table[ at + 15 ] = by; }
      if ( ! q.alone ) {
        parts ++;
        if ( q.pale ) { if ( table[ at + 14 ] !== q.hue ) { table[ at + 14 ] = q.hue; changed = true; } const s = q.s; s.z = this._depth( q.m ); s.now = list; pales.push( s ); }
        else this._add( row === T ? q.inT ||= this._draw( T, whole.look, q.p.mat ) : q.inRow ||= this._draw( row, q.s.look, q.p.mat ), list );
      }
      if ( row === F ) fine ++;
      if ( q.inMap ) { S.draws( q.n, off ); this._add( row.mapDraw ||= this._runs( row, v.ink.togetherMaterial( this._tablePlaces(), !! row.poses ), ID_LAYER ), list ); }
    }
    if ( may && none ) S.saves( saved * 2, this.last.drawn );
    if ( pales.length ) this._fromBehind( T, pales, this._between );
    if ( changed ) places.needsUpdate = true;
    // (sent before the first draw: in the middle of a picture it would cut the chip's work in two)
    const r = v.renderer;
    r.initTexture( places );
    if ( this.tones ) r.initTexture( this.tones.value );
    this.last.parts = parts; this.last.alone = O.alone; this.last.bent = O.bent; this.last.posed = O.posed; this.last.fine = fine; this.last.out = out;
    this.last.draws = this.last.runs = 0;
    for ( const d of this.open ) if ( d.layers.mask === 1 ) { this.last.draws ++; this.last.runs += d._multiDrawCount; }
  }

  // Every part's place in the world. What turns is the camera; the model stands still, and of its parts only those have moved that a spread or a
  // movement moves. (three.js works all of them out for every picture, 2,200 objects.) False: the model itself stands somewhere else (js/speedtest.js)
  _stand() {
    const { root, scene, parts } = this.v;
    root.updateWorldMatrix( true, false );
    if ( ! sameNumbers( root.matrixWorld.elements, UNIT ) ) { scene.updateMatrixWorld(); return false; }
    for ( const p of parts.values() ) {
      const m = p.mesh;
      if ( ! m ) continue;
      const moved = ! sameNumbers( m.matrix.elements, m.matrixWorld.elements );
      if ( moved ) m.matrixWorld.copy( m.matrix );
      if ( m.children.length ) for ( const c of m.children ) c.updateMatrixWorld( moved );
    }
    return true;
  }

  // the see-through parts, the furthest first: the very order three.js puts them in (WebGLRenderLists). What it draws among
  // them itself (between: a part that a Play bends, the red over one) cuts the row in two there.
  _fromBehind( T, list, between ) {
    list.sort( ( a, b ) => b.z - a.z || a.p.mesh.id - b.p.mesh.id );
    const cuts = between.map( ( m ) => ( { z: this._depth( m ), id: m.id } ) ).sort( ( a, b ) => b.z - a.z || a.id - b.id );
    let d = null, k = 0, n = 0;
    for ( const s of list ) {
      let cut = ! d;
      while ( k < cuts.length && ( cuts[ k ].z > s.z || cuts[ k ].z === s.z && cuts[ k ].id < s.p.mesh.id ) ) { k ++; cut = true; }
      if ( cut ) {
        d = T.pales[ n ] ||= this._runs( T, this._paleMat, 0, 2 );
        n ++;
        // (where it stands in the order: its first part's middle)
        ( d.boundingSphere ||= new THREE.Sphere() ).center.copy( s.g.boundingSphere.center ).applyMatrix4( s.p.mesh.matrixWorld );
      }
      this._add( d, s.now );
    }
  }
  _depth( m ) {
    if ( ! m.geometry.boundingSphere ) m.geometry.computeBoundingSphere();
    return this._v4.copy( m.geometry.boundingSphere.center ).applyMatrix4( m.matrixWorld ).applyMatrix4( this._ps ).z;
  }

  // (s: a part, or one of its lighter lists)
  _add( d, s ) {
    const n = d._multiDrawCount;
    this.last.drawn += s.count;
    if ( n && d.upTo === s.start && ! s.first ) d._multiDrawCounts[ n - 1 ] += s.count;
    else { d._multiDrawStarts[ n ] = s.start * 4; d._multiDrawCounts[ n ] = s.count; d._multiDrawCount = n + 1; }
    d.upTo = s.start + s.count;
    if ( ! n ) { d.visible = true; d.geometry = d.row.geometry; this.open.push( d ); }
  }

  // (like: the material of a part that looks so)
  _draw( T, look, like ) {
    let d = T.draws.get( look );
    if ( ! d ) { T.draws.set( look, d = this._runs( T, T.poses ? this.posedOf( look, like ) : look.material, 0 ) ); d.look = look; }
    return d;
  }
  // the same look for the parts that a Play bends on the chip
  posedOf( look, like ) {
    if ( ! look.posed ) {
      look.posed = celTogether( like, this._tablePlaces(), look.own ? this._tableTones() : null, true );
      Object.assign( look.posed.uniforms, look.material.uniforms );   // (as the look has them: the part may have got other colours since, which nobody spoke of)
    }
    return look.posed;
  }
  _runs( T, material, layer, order ) { const d = new Runs( T, material, layer, order ); T.group.add( d ); return d; }
  // a row drawn by somebody else, with lists of runs of its own (js/seen.js)
  asOwn( row, material ) {
    const d = new Runs( row, material, 0 );
    d.starts = d._multiDrawStarts; d.counts = d._multiDrawCounts; d.visible = true;
    return d;
  }

  // draw() with three.js walking only through what is not drawn together
  forMap( draw ) { this._with( this.walkMap, draw ); }
  forPicture( draw ) { this._with( this.walkMain, draw ); }
  // The solid parts alone, each with what once() gives for it (a draw's look, or a part that three.js draws itself), and then all the rest: js/once.js
  forParts( draw, once ) {
    const { solo } = this.order.once, solid = this.open.filter( ( d ) => d.look !== null ), pale = this.open.filter( ( d ) => d.look === null && d.visible ), was = [];
    const wear = ( m, material ) => { was.push( m, m.material, m.children ); m.material = material; m.children = NONE; };
    for ( const d of solid ) wear( d, once( d, null ) );
    for ( const q of solo ) wear( q.m, once( null, q ) );
    for ( const d of pale ) d.visible = false;
    try { this._with( [ this.table.group, ...this.fine ? [ this.fine.group ] : [], ...solo.map( ( q ) => q.m ) ], draw ); } finally {
      for ( let i = 0; i < was.length; i += 3 ) { was[ i ].material = was[ i + 1 ]; was[ i ].children = was[ i + 2 ]; }
      for ( const d of pale ) d.visible = true;
    }
  }
  forRest( draw ) {
    const solid = this.open.filter( ( d ) => d.look !== null && d.visible );
    for ( const d of solid ) d.visible = false;
    try { this._with( [ this.table.group, ...this.walkRest ], draw ); } finally { for ( const d of solid ) d.visible = true; }
  }
  // is there anything but the outlines to be drawn over the parts?
  get hasRest() { return this._paleNow.length > 0 || this.walkRest.some( ( o ) => o.visible ); }
  _with( list, draw ) {
    const root = this.v.root, all = root.children, groups = [ this.table.group, this.fine?.group ];
    const show = ( on ) => { for ( const g of groups ) if ( g ) g.visible = on; };
    const was = this.sparing ? this.open.map( ( d ) => [ d, d._multiDrawCount, d._multiDrawCounts[ 0 ] ] ) : [];   // (js/awake.js: one triangle of each list)
    for ( const [ d ] of was ) { d._multiDrawCount = 1; d._multiDrawCounts[ 0 ] = 3; }
    root.children = list; show( true );
    try { draw(); } finally {
      root.children = all; show( false );
      for ( const [ d, n, first ] of was ) { d._multiDrawCount = n; d._multiDrawCounts[ 0 ] = first; }
    }
  }

  // every part on its own from now on, and why (js/selftime.js: this device is slower at drawing them together)
  leave( why ) {
    if ( this.off ) return;
    this.off = true; this.why = why;
    this.table = null;
    this.lighter.stop();
    setTimeout( () => { for ( const set of [ ...this.tables.keys() ] ) this.forget( set ); this.v.requestRender(); }, 0 ); // (not in the middle of a picture)
  }
  // it does not work here
  fail( e ) {
    if ( this.off ) return;
    const why = String( e && e.message || e );
    this.leave( why );
    console.error( 'parts drawn together failed, drawing them one by one: ' + why );
  }

  facts() { return { on: ! this.off && !! this.table, why: this.why, ...this.last, corners: this.table ? this.table.corners : 0, looks: this.lookCount, ms: this.table ? Math.round( this.table.ms ) : 0, lighter: this.lighter.facts(), seen: this.seen.facts() }; }
}
