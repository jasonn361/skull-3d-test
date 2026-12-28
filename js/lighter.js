// Lighter corner lists for a model that moves (2026-12-23, the steady 60 frames a second goal).
//
// With the whole body in view most triangles are smaller than a pixel of the screen, and the chip works through every one
// of them twice a frame. So each part of the row of parts drawn together (js/together.js) gets some lighter lists of
// corners beside its own: fewer, larger triangles between the same points. With each list goes how far its surface may be
// off (STEPS). While the model moves a part is drawn with the lightest list that is off by less than half a pixel where
// the part stands, so far away it is a light one and close up the full one; nothing jumps when one takes the place of the
// other. A model that is turned fast, its picture moving by several pixels from one frame to the next, may be off by up to
// one and a half: nobody sees that in such a picture, and it is back at half a pixel before the turn has come to its end.
// The finished picture, drawn when the model rests, is made of the full lists as ever.
//
// The lists are made on the device, by a worker (js/lighter_worker.js) while the page rests. So there are no files that
// would have to be made anew with every change of a model, and nothing more to download but the worker's own code.
// They come to lie behind the full lists in a new buffer for the corners, which takes the old one's place in one go: the
// corners of a buffer that is drawn from are never written again (js/together.js, rules for the shaders).
//
// Off (lighter=0 in the address, no worker, anything that goes wrong): every frame from the full lists.
import * as THREE from 'three';

const STEPS = [ 0.0002, 0.0004, 0.0008, 0.0016 ]; // so far (metres on the model) the surface of each lighter list may be off, the finest first
const OFF_PX = 0.5;      // so many pixels of the picture a surface may be off while the model moves
const OFF_FAST = 1.5;    // ... while it moves fast
const SLOW = 2, FAST = 12; // what is slow and fast: pixels from one frame to the next
const STRAND = 2;        // nerves and vessels, thin as they are: half as many
const HID = 0.0016, HID_STRAND = 0.0008; // the shape of a part that lies hidden (js/seen.js) may be so far off
const SEND = 131072;     // corners sent to the chip at a time
const AHEAD = 3;         // parts the worker has at a time
const SLICE_MS = 4;      // work on the page at a time
const WAIT_MS = 1500;    // after the row is there: the picture, the search trees and the shaders come first
const PART_MS = 20000;   // no answer for so long: the worker is given up

const now = () => performance.now();
const stamp = new URL( import.meta.url ).search; // (the page's version, so that no old worker is kept)

export class Lighter {

  constructor( viewer, { off = false } = {} ) {
    this.v = viewer;
    this.off = off || typeof Worker !== 'function';
    this.why = off ? 'switched off' : '';
    this.T = null;           // the row being worked on
    this.ms = 0; this.took = 0;
    this._worker = null; this._timer = 0; this._watch = 0;
    this._was = null; this._now = new THREE.Matrix4(); this._p = new THREE.Vector3(); this._q = new THREE.Vector3();
    this.moved = 0;          // how far the last picture moved from the one before it, in pixels
  }

  // the lists of this row: made from now on, while nothing moves
  want( T ) {
    if ( this.off || T.light || this.T === T ) return;
    this.stop();
    this.T = T;
    this._at = 0; this._out = 0; this._lists = new Array( T.list.length ).fill( null ); this._from = now(); this._big = null;
    this._soon( WAIT_MS );
  }

  // a row that is gone
  forget( T ) { if ( this.T === T ) this.stop(); }

  stop() {
    clearTimeout( this._timer ); clearTimeout( this._watch );
    this._timer = this._watch = 0;
    if ( this._worker ) { this._worker.terminate(); this._worker = null; }
    if ( this._big?.buffer && this.T?.context === this.v.contextRestored && this.v.contextLost === this.v.contextRestored ) this.v.renderer.getContext().deleteBuffer( this._big.buffer );
    this.T = this._lists = this._big = null;
  }

  _fail( why ) {
    this.stop();
    this.off = true; this.why = why;
    console.warn( 'lighter lists: none, ' + why );
  }

  _soon( ms ) { clearTimeout( this._timer ); this._timer = setTimeout( () => { this._timer = 0; try { this._step(); } catch ( e ) { this._fail( String( e?.message || e ) ); } }, ms ); }

  _step() {
    const v = this.v, T = this.T;
    if ( ! T ) return;
    if ( v.contextLost > v.contextRestored || T.context !== v.contextRestored ) { this.stop(); return; } // (the row is made anew, and asks again)
    if ( ! T.done || v.moving || v.suspended || ! v.treesReady || v._solidsBusy || document.hidden ) { this._soon( 300 ); return; }
    if ( ! this._worker && ! this._big ) this._begin();
    if ( this._big ) this._send(); else this._feed();
  }

  _begin() {
    const w = this._worker = new Worker( new URL( './lighter_worker.js' + stamp, import.meta.url ), { type: 'module' } );
    const still = () => { clearTimeout( this._watch ); this._watch = setTimeout( () => this._fail( 'the worker does not answer' ), PART_MS ); };
    still();
    w.onerror = ( e ) => { e.preventDefault?.(); this._fail( 'the worker: ' + ( e.message || 'does not start' ) ); };
    w.onmessage = ( { data } ) => {
      if ( this._worker !== w ) return;
      if ( data.type === 'error' ) { this._fail( data.message ); return; }
      still();
      if ( data.type !== 'lists' ) return;
      this._lists[ data.n ] = data.lists;
      this._out --;
      if ( this._at >= this.T.list.length && ! this._out ) { clearTimeout( this._watch ); w.terminate(); this._worker = null; this.took = now() - this._from; this._place(); }
      if ( ! this._timer ) this._soon( 0 );
    };
  }

  // the next parts to the worker, copies of what they are made of
  _feed() {
    const list = this.T.list, t0 = now();
    while ( this._at < list.length && this._out < AHEAD ) {
      const n = this._at ++, s = list[ n ], a = s.g.attributes;
      const m = { type: 'part', n, steps: STEPS, point: s.point, index: new Uint32Array( s.g.index.array ), position: a.position.array.slice(), normal: a.normal.array.slice(), snormal: a.snormal.array.slice(), aux: a.aux.array.slice(), color: a.color.array.slice() };
      this._worker.postMessage( m, [ m.index, m.position, m.normal, m.snormal, m.aux, m.color ].map( ( x ) => x.buffer ) );
      this._out ++;
      if ( now() - t0 > SLICE_MS ) break;
    }
    this.ms += now() - t0;
    if ( this._at < list.length && this._out < AHEAD ) this._soon( 16 ); // (else the next answer goes on)
  }

  // where each list goes: behind the full ones, all the parts' lists of one step side by side
  _place() {
    const T = this.T, parts = [];
    let at = T.corners;
    T.list.forEach( ( s ) => parts.push( { s, at: s.start, list: null } ) );
    const lists = T.list.map( () => [] );
    STEPS.forEach( ( off, k ) => T.list.forEach( ( s, n ) => {
      const list = this._lists[ n ]?.[ k ];
      if ( ! list ) return;
      lists[ n ].push( { start: at, count: list.length, first: false, off } );
      parts.push( { s, at, list } );
      at += list.length;
    } ) );
    this._lists = null;
    this._big = { corners: at, parts, next: 0, lists, buffer: null, room: null };
  }

  // the new buffer, a piece at a time; when it is full it takes the place of the row's
  _send() {
    const T = this.T, B = this._big, v = this.v, gl = v.renderer.getContext(), t0 = now();
    const bound = gl.getParameter( gl.VERTEX_ARRAY_BINDING );
    gl.bindVertexArray( null );
    if ( ! B.buffer ) { B.buffer = gl.createBuffer(); gl.bindBuffer( gl.ELEMENT_ARRAY_BUFFER, B.buffer ); gl.bufferData( gl.ELEMENT_ARRAY_BUFFER, B.corners * 4, gl.STATIC_DRAW ); }
    gl.bindBuffer( gl.ELEMENT_ARRAY_BUFFER, B.buffer );
    while ( B.next < B.parts.length ) {
      const from = B.parts[ B.next ].at;
      let to = B.next, n = 0;
      const size = ( x ) => x.list ? x.list.length : x.s.count;
      while ( to < B.parts.length && ( to === B.next || n + size( B.parts[ to ] ) <= SEND ) ) n += size( B.parts[ to ++ ] );
      if ( ! B.room || B.room.length < n ) B.room = new Uint32Array( Math.max( SEND, n ) );
      for ( let j = B.next, i = 0; j < to; j ++ ) {
        const x = B.parts[ j ];
        if ( x.list ) { B.room.set( x.list, i ); i += x.list.length; x.list = null; continue; }
        const ix = x.s.g.index.array, up = x.s.point;
        for ( let k = 0; k < ix.length; k ++ ) B.room[ i ++ ] = ix[ k ] + up;
      }
      gl.bufferSubData( gl.ELEMENT_ARRAY_BUFFER, from * 4, B.room, 0, n );
      B.next = to;
      if ( now() - t0 > SLICE_MS ) break;
    }
    gl.bindBuffer( gl.ELEMENT_ARRAY_BUFFER, null );
    gl.bindVertexArray( bound );
    this.ms += now() - t0;
    if ( B.next < B.parts.length ) { this._soon( 16 ); return; }
    // (no picture is drawn between these two lines)
    const old = T.buffers.get( 'index' ), all = new THREE.GLBufferAttribute( B.buffer, gl.UNSIGNED_INT, 1, 4, B.corners );
    T.buffers.set( 'index', all );
    T.geometry.setIndex( all );
    gl.deleteBuffer( old.buffer );
    T.list.forEach( ( s, n ) => {
      const strand = /^(nerve|vessel)$/.test( s.p.def.layer || '' );
      s.lighter = B.lists[ n ].length ? B.lists[ n ] : null; s.off = strand ? STRAND : 1;
      s.least = B.lists[ n ].filter( ( x ) => x.off <= ( strand ? HID_STRAND : HID ) ).at( - 1 ) || null;
    } );
    T.light = { corners: B.corners - T.corners };
    B.buffer = null;
    this.stop();
  }

  // The next picture is one of a movement, seen with ps (projection and view), so many pixels high. How far may a surface be
  // off, for each metre it is away from the camera?
  offPerMetre( cam, ps, height ) {
    const c = this.v.controls.target, far = cam.position.distanceTo( c ), size = 1 / cam.projectionMatrix.elements[ 5 ], r = Math.min( far * size, this.v.radius || Infinity );
    // how far the picture has moved: the middle of the view and six points around it, there and now
    let moved = 0;
    if ( this._was ) for ( let i = 0; i < 7; i ++ ) {
      const p = this._p.copy( c );
      if ( i ) p.setComponent( i - 1 >> 1, p.getComponent( i - 1 >> 1 ) + ( i & 1 ? r : - r ) );
      const q = this._q.copy( p ).applyMatrix4( this._was );
      p.applyMatrix4( ps );
      moved = Math.max( moved, Math.hypot( ( p.x - q.x ) * cam.aspect, p.y - q.y ) * height / 2 );
    }
    this._was = this._now.copy( ps );
    this.moved = moved;
    const px = OFF_PX + ( OFF_FAST - OFF_PX ) * Math.min( 1, Math.max( 0, ( moved - SLOW ) / ( FAST - SLOW ) ) );
    return px * 2 * size / height;
  }
  // a finished picture: the next movement begins anew
  rested() { this._was = null; }

  facts() { return { on: ! this.off, why: this.why, corners: this.v.together.table?.light?.corners || 0, busy: !! this.T, ms: Math.round( this.ms ), took: Math.round( this.took ) }; }
}

// How far away the nearest point of a part is, the model-view matrix being e
export function nearestOf( s, e ) {
  const { center: c, radius } = s.g.boundingSphere;
  return - ( e[ 2 ] * c.x + e[ 6 ] * c.y + e[ 10 ] * c.z + e[ 14 ] ) - radius;
}

// The list of a part's corners to draw, the model-view matrix being e: the lightest that is off by less than most for each
// metre of distance, measured at the part's nearest point. The part itself: the full list.
export function lighterOf( s, e, most ) {
  if ( ! s.lighter ) return s;
  if ( ! s.g.boundingSphere ) return s;
  const may = most * nearestOf( s, e ) / s.off;
  let r = s;
  for ( const x of s.lighter ) { if ( ! ( x.off <= may ) ) break; r = x; }
  return r;
}
