// What the view shows (2026-12-28, the steady 60 frames a second goal).
//
// With the whole body on, two thirds of the parts in the view lie hidden behind others, and the chip works through all
// their triangles, twice a frame. Which parts are seen the chip can tell: a small picture of the view in which every part
// has its number for a colour, drawn into a memory of its own and read when the chip is through with it, so that nobody
// waits for it. Here that is called a look.
//
// Two things go by it (js/together.js):
//  - while the model moves, a hidden part is drawn from the lightest of its lists of corners (js/lighter.js), and a little
//    further back than it is, so that nothing of it comes through what lies over it. A third to three quarters fewer triangles;
//  - the full detail of what is looked at closely (viewer.lay) is for the parts that are seen.
// The finished picture is made of the full lists of all parts as ever.
//
// A look is taken when the model has come to rest, in one go and with a dot for every px, for a thin vessel must not be
// missed. While the model moves one follows the other, with larger dots, and each is drawn in PIECES, one with every
// picture: a picture that had to wait for a whole look would come late. Such a look is of the view in which the model will
// stand AHEAD pictures later, going on as it does: what comes out from behind something is known before it shows. A part
// counts as seen as soon as one look finds a dot of it, and as hidden when one at rest, or MISSES of a movement in a
// row, found none (so that it does not count as hidden before it is). When a part is hidden or shown, or turned
// see-through, every part counts as seen until the next look.
import * as THREE from 'three';
import { PLACE_GLSL, POSE, posed } from './cel-material.js';
import { ID_LAYER } from './edge-ink.js';

const REST_CELL = 1;     // px of the screen, each way, for a dot of a look at rest
const CELL = 2;          // and of one of a movement
const PIECES = 5;        // a look of a movement is drawn in so many pieces (the first one, which has no other before it, in FIRST)
const FIRST = 2;
const EVERY_MS = 110;    // from one look of a movement to the next
const PAUSE_MS = 600;    // and where the looks save too little (a fast turn seen from far off: all its parts are light as they are)
const PAYS = 1 / 7;      // that is less than so much of what is drawn: twice what the looks cost
const AHEAD = 14;        // pictures: a look of a movement is of the view so much later (it takes that long until the next one is there)
const AHEAD_TURN = 1;    // radians: but no more of a turn than that
const MISSES = 3;
const LATE_MS = 500;     // an answer that takes longer says nothing about a view that moves
const HOLDS = 0.12;      // a look holds for views from an eye that is so little away from its own, as a share of the distance to the model (for one of a movement: from the way it went, too)
const SOON_MS = 60, AGAIN_MS = 400, TRIES = 40; // after the model has come to rest: a look, or a wait for what it takes
const WORTH = 300000;    // triangles in both pictures of a frame: fewer, and the looks would cost more than they save

// Each point brings its part's number (js/together.js). A part that is drawn light in the pictures is swollen here by as much as
// its light shape may be off (numbers.x): wherever its true shape is seen, something of it is seen here as well. And what those
// pictures push back stands in its own place here (numbers.w).
const whoVert = ( swells ) => /* glsl */`
attribute vec4 color;${ swells ? '\nattribute vec3 snormal;' : '' }
uniform mat4 uAhead;
${ PLACE_GLSL }
varying float vWho;
void main() {
  ivec2 at = partAt( color.r );
  vWho = floor( color.r * 65535.0 + 0.5 ) + 1.0;
  vec4 numbers = texelFetch( uPlaces, at + ivec2( 3, 0 ), 0 );
  vec4 mv = placeOf( at ) * vec4( position${ swells ? ' + snormal * numbers.x' : '' }, 1.0 );
  mv.xyz *= numbers.w;
  gl_Position = projectionMatrix * ( uAhead * mv );
}`;
const WHO_FRAG = /* glsl */`
varying float vWho;
void main() {
  float n = floor( vWho + 0.5 );
  gl_FragColor = vec4( mod( n, 256.0 ), floor( n / 256.0 ), 0.0, 255.0 ) / 255.0;
}`;

const now = () => performance.now();
const _m = new THREE.Matrix4(), _p = new THREE.Vector3();

export class Seen {

  constructor( viewer, { off = false } = {} ) {
    this.v = viewer;
    this.off = off;
    this.why = off ? 'switched off' : '';
    this.none = new Uint8Array( viewer.parts.size );   // by the part's number: so many looks in a row found nothing of it
    this.known = false;      // the looks say something about the view
    this.of = 0;             // the parts shown (and which of them are see-through) that they were taken of
    this.dots = null;        // the last look at rest: { w, h, of: by the part's number, how many dots }
    this.looks = 0; this.late = 0; this.ms = 0; this.fails = 0;
    this.cell = CELL; this.restCell = REST_CELL; this.pieces = PIECES; this.ahead = AHEAD; this.every = EVERY_MS; this.misses = MISSES;
    this.also = null;        // () => is a look wanted also where few triangles are drawn? (js/main.js: full detail close by)
    this._now = null;        // the look that is being drawn, piece by piece
    this._asked = null;      // the one whose answer is not there yet
    this._at = - Infinity;
    this._eye = new THREE.Vector3(); this._reach = 0;  // where the last look was taken from, and how far from there it holds
    this._timer = 0; this._tries = 0; this._key = '';
    this._was = null; this._step = new THREE.Matrix4(); this._view = new THREE.Matrix4();
    this._mats = null;
    this._drawn = new Uint8Array( this.none.length );  // the parts in the lists of this frame, and how far their shape there is off
    this._off = new Float32Array( this.none.length );
    this._count = new Uint32Array( this.none.length + 1 );
    // the looks' own little scene: the rows of js/together.js, with a list of runs and a table of places of their own, for a look
    // goes on while the pictures after it are sorted
    this._stage = new THREE.Scene(); this._cam = new THREE.Camera(); this._of = new WeakMap();
    this._stage.matrixWorldAutoUpdate = this._cam.matrixWorldAutoUpdate = false;
    this._uAhead = { value: new THREE.Matrix4() }; this._places = { value: null };
    this._to = {};
  }

  // what a look is drawn with, made ready while the page rests (js/ahead.js)
  readyAhead( ahead, places, plays ) {
    if ( this.off ) return;
    const { width, height, data } = places.value.image;
    this._places.value = new THREE.DataTexture( new Float32Array( data ), width, height, THREE.RGBAFormat, THREE.FloatType );
    this._places.value.needsUpdate = true;
    const uniforms = { uAhead: this._uAhead, uPlaces: this._places }, all = { name: 'who', fragmentShader: WHO_FRAG, side: THREE.DoubleSide };
    this._mats = {
      row: new THREE.ShaderMaterial( { ...all, vertexShader: whoVert( true ), uniforms } ),
      posed: plays ? new THREE.ShaderMaterial( { ...all, vertexShader: posed( whoVert( false ) ), uniforms: { ...uniforms, uPose: POSE } } ) : null,
    };
    ahead.add( this._mats.row, null, true, { runs: true, layer: ID_LAYER } );
    if ( plays ) {
      const three = [ Float32Array, 3, false ], short = [ Int16Array, 4, true ];
      ahead.add( this._mats.posed, { position: three, normal: short, snormal: three, aux: [ Float32Array, 4, false ], color: [ Uint16Array, 4, true ], position1: three, position2: three, position3: three, normal1: short, normal2: short, normal3: short }, true, { runs: true, layer: ID_LAYER } );
    }
    this._ahead = ahead;
  }
  // (its programs are there: no look makes the page wait for one)
  get ready() { return ! this.off && !! this._mats && ! this._ahead.left.some( ( job ) => job.material === this._mats.row || job.material === this._mats.posed ); }

  // ---- for a frame (js/together.js _begin)

  // The parts that are shown now, as one number. Other ones than those the looks were taken of: all count as seen again.
  begins( shown ) {
    if ( shown !== this.of ) { this.of = shown; this.forget(); }
    this._drawn.fill( 0 );
  }
  draws( n, off ) { this._drawn[ n ] = 1; this._off[ n ] = off; }
  // For a picture seen by cam, by the part's number: this.misses or more, nothing of it is seen. null: not known
  hidden( cam ) {
    if ( ! this.known || this.off ) return null;
    return cam.position.distanceTo( this._eye ) > this._reach * cam.position.distanceTo( this.v.controls.target ) ? null : this.none;
  }

  // What the lists of this frame are shorter by because it is known what is hidden, and how long they are, for both its pictures together.
  saves( by, drawn ) { this._pays = by > PAYS * drawn; }

  forget() {
    this.known = false; this.dots = null; this._key = ''; this._now = null;
    this.none.fill( 0 );
    if ( this._asked ) this._asked.gone = true;
  }

  // ---- the looks

  // A picture of a movement is sorted: time for a look?
  moving( tog, cam ) {
    const view = this._view.copy( cam.matrixWorldInverse ), was = this._was;
    if ( ! was ) { this._was = view.clone(); this._begun = false; this._pays = true; return; }
    this._step.copy( was ).invert().premultiply( view );   // (how the view changed since the frame before)
    was.copy( view );
    if ( this._now || this._asked || now() - this._at < ( this._pays ? this.every : PAUSE_MS ) || ! this.known && tog.last.drawn < WORTH * 3 || ! this.ready ) return;
    const e = this._step.elements, turn = Math.acos( Math.max( - 1, Math.min( 1, ( e[ 0 ] + e[ 5 ] + e[ 10 ] - 1 ) / 2 ) ) );
    const n = Math.max( 1, Math.min( this.ahead, Math.floor( AHEAD_TURN / Math.max( turn, 1e-4 ) ) ) ), to = this._uAhead.value.copy( this._step );
    for ( let i = 1; i < n; i ++ ) to.multiply( this._step );
    // (from where that later view is seen, and so how far the way there is)
    const later = _p.setFromMatrixPosition( _m.multiplyMatrices( to, view ).invert() ), way = 1.5 * later.distanceTo( cam.position ) / Math.max( 1e-3, cam.position.distanceTo( this.v.controls.target ) );
    this._take( tog, cam, { rest: false, key: '', reach: way + HOLDS }, this._begun ? this.pieces : FIRST );
    this._begun = true;
  }
  // that picture is drawn: the next piece of the look goes with it
  goesOn() { if ( this._now ) this._piece( this._now ); }
  // the movement is over: the next one begins anew
  rested() { this._was = this._now = null; }

  // The model has come to rest: a look in a moment, unless one has been taken of this very view.
  restSoon( ms = SOON_MS ) {
    if ( this.off ) return;
    if ( ms === SOON_MS ) this._tries = 0;
    clearTimeout( this._timer );
    this._timer = setTimeout( () => { this._timer = 0; this.atRest(); }, ms );
  }
  atRest() {
    const v = this.v, tog = v.together, cam = v.camera;
    if ( this.off || tog.off || v.moving || v._restTimer || v.suspended || v.stressCount !== 1 || v.contextLost > v.contextRestored ) return;
    if ( ! this.ready || ! tog.table?.done || this._asked ) { if ( this._tries ++ < TRIES ) this.restSoon( AGAIN_MS ); return; }
    if ( tog.last.drawn < WORTH * 3 && ! this.also?.() ) return;
    if ( ! tog.begin( cam, ! v.ink.active ) ) return;   // (sorted as for a finished picture)
    const key = this._keyOf( cam );
    if ( this._key === key ) return;
    this._uAhead.value.identity();
    this._take( tog, cam, { rest: true, key, reach: HOLDS }, 1 );
    this.goesOn();
  }

  // A look begins: it gets the lists of the frame that was sorted last, and the places of its parts. (A part whose points are bent
  // and lie in no row is not in it: it counts as seen, and as hiding nothing.)
  _take( tog, cam, look, pieces ) {
    const T = tog.table, v = this.v, cell = look.rest ? this.restCell : this.cell, runs = [];
    let all = 0;
    for ( const row of [ T, tog.fine, T.live, T.posed ] ) {
      const d = row?.mapDraw, n = d?.visible ? d._multiDrawCount : 0;
      if ( ! n ) continue;
      if ( row.poses && ! this._mats.posed ) return;
      let m = this._of.get( row );
      if ( ! m ) this._of.set( row, m = tog.asOwn( row, row.poses ? this._mats.posed : this._mats.row ) );
      m.starts.set( d._multiDrawStarts.subarray( 0, n ) ); m.counts.set( d._multiDrawCounts.subarray( 0, n ) );
      for ( let i = 0; i < n; i ++ ) all += m.counts[ i ];
      runs.push( { m, n, from: 0 } );
    }
    if ( ! runs.length ) return;
    const t = this._places.value, a = t.image.data;
    a.set( tog.places.value.image.data ); t.needsUpdate = true;
    for ( let i = 0; i < this._off.length; i ++ ) a[ i * 16 + 12 ] = this._off[ i ];
    this._cam.projectionMatrix.copy( cam.projectionMatrix ); this._cam.projectionMatrixInverse.copy( cam.projectionMatrixInverse );
    this._now = Object.assign( look, { gone: false, begun: false, at: now(), drawn: this._drawn.slice(), eye: cam.position.clone(), runs, each: Math.ceil( all / pieces ), w: Math.max( 1, Math.round( v.width / cell ) ), h: Math.max( 1, Math.round( v.height / cell ) ) } );
    this._at = this._now.at; this.looks ++;
  }

  // the memory a look is drawn into and read out to (one at rest, one of a movement)
  _room( { rest, w, h } ) {
    let R = this._to[ rest ];
    if ( ! R || R.t.width !== w || R.t.height !== h ) {
      R?.t.dispose();
      R = this._to[ rest ] = { t: new THREE.WebGLRenderTarget( w, h, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true, stencilBuffer: false, generateMipmaps: false, colorSpace: THREE.NoColorSpace } ), px: new Uint8Array( w * h * 4 ) };
    }
    return R;
  }

  // the next piece of a look; after the last one it is asked for
  _piece( L ) {
    const v = this.v, r = v.renderer, t0 = now(), stage = this._stage, info = r.info.render, { calls, triangles, points, lines } = info;
    if ( v.contextLost > v.contextRestored ) { this._now = null; return; }
    stage.children.length = 0;
    for ( let left = L.each; left > 0 && L.runs.length; ) {
      const q = L.runs[ 0 ], m = q.m, a = q.from;
      while ( q.from < q.n && left > 0 ) left -= m.counts[ q.from ++ ];
      m._multiDrawStarts = m.starts.subarray( a, q.from ); m._multiDrawCounts = m.counts.subarray( a, q.from ); m._multiDrawCount = q.from - a;
      stage.children.push( m );
      if ( q.from === q.n ) L.runs.shift();
    }
    const prev = r.getRenderTarget(), alpha = r.getClearAlpha(), colour = r.getClearColor( this._clear ||= new THREE.Color() ), auto = r.autoClear;
    let reads = null;
    try {
      const R = this._room( L );
      r.setRenderTarget( R.t );
      r.setClearColor( 0, 0 );
      r.autoClear = ! L.begun; L.begun = true;
      r.render( stage, this._cam );
      if ( ! L.runs.length ) { this._now = null; reads = r.readRenderTargetPixelsAsync( R.t, 0, 0, L.w, L.h, L.px = R.px ); }
    } catch ( e ) { this._now = null; this._fail( e ); } finally {
      r.setRenderTarget( prev );
      r.setClearColor( colour, alpha );
      r.autoClear = auto;
      Object.assign( info, { calls, triangles, points, lines } );   // (what counts is the picture)
    }
    this.ms = Math.max( this.ms, now() - t0 );
    if ( ! reads ) return;
    this._asked = L;
    reads.then( () => this._told( L ), ( e ) => { if ( this._asked === L ) this._asked = null; if ( v.contextLost === v.contextRestored ) this._fail( e || 'no answer' ); } );
  }

  _told( L ) {
    if ( this._asked === L ) this._asked = null;
    const v = this.v;
    if ( L.gone || this.off ) { if ( ! v.moving ) this.restSoon(); return; }
    if ( ! L.rest && now() - L.at > LATE_MS ) { this.late ++; return; }
    const { none, misses } = this, dots = this._count.fill( 0 ), px = new Uint32Array( L.px.buffer ), drawn = L.drawn;
    for ( let i = 0; i < px.length; i ++ ) dots[ px[ i ] & 0xffff ] ++;   // (red and green: the number; nothing there: 0)
    if ( dots[ 0 ] === px.length ) { this.forget(); return; }   // (nothing of the model in the view, or a picture that says nothing)
    let came = false;   // is one seen that was taken for hidden?
    for ( let n = 0; n < none.length; n ++ ) {
      if ( dots[ n + 1 ] || ! drawn[ n ] ) { came ||= none[ n ] >= misses && drawn[ n ] === 1; none[ n ] = 0; }   // (one that is not in the view is not known)
      else none[ n ] = L.rest ? 255 : Math.min( 255, none[ n ] + 1 );
    }
    this.known = true;
    this._eye.copy( L.eye ); this._reach = L.reach;
    if ( ! L.rest ) return;
    this._key = L.key;
    this.dots = { w: L.w, h: L.h, of: dots.slice( 1, none.length + 1 ) };
    if ( came && v.together.fine && ! v.moving ) v.requestRender();   // (the finished picture shows it in the lighter shape still)
    v.emit( 'looked' );
  }

  // (a view, what is shown in it and in which shapes)
  _keyOf( cam ) { return [ ...cam.matrixWorldInverse.elements, ...cam.projectionMatrix.elements ].map( Math.fround ).join() + '|' + this.of + '|' + this.v.shapes; }
  // is the last look at rest of the view as it stands?
  get fresh() { return !! this.dots && this._key === this._keyOf( this.v.camera ); }

  // how much of the picture a part fills, as the last look at rest found it (0 to 1); null: not known
  share( id ) { const d = this.dots; return d ? d.of[ this.v._slots.get( id ) ] / ( d.w * d.h ) : null; }

  _fail( e ) {
    if ( this.off ) return;
    this.forget();
    if ( ++ this.fails < 3 ) return;
    this.off = true; this.why = String( e?.message || e );
    clearTimeout( this._timer );
    console.warn( 'what the view shows cannot be told: ' + this.why );
  }

  facts() { return { on: ! this.off, why: this.why, known: this.known, hidden: this.known ? this.none.reduce( ( s, x ) => s + ( x >= this.misses ? 1 : 0 ), 0 ) : 0, looks: this.looks, late: this.late, ms: Math.round( this.ms * 10 ) / 10 }; }
}
