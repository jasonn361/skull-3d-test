// What the view shows (2026-12-28, the steady 60 frames a second goal).
//
// With the whole body on, two thirds of the parts in the view lie hidden behind others, and the chip works through all
// their triangles, twice a frame. Which parts are seen the chip can tell: a small picture of the view in which every part
// has its number for a colour (a dot for CELL px of the screen), drawn into a memory of its own and read when the chip is
// through with it, so that nobody waits for it. Here that is called a look.
//
// Two things go by it (js/together.js):
//  - while the model moves, a hidden part is drawn from the lightest of its lists of corners (js/lighter.js), and a little further
//    back than it is, so that nothing of it comes through what lies over it. A third to three quarters fewer triangles;
//  - the full detail of what is looked at closely (viewer.lay) is for the parts that are seen.
// The finished picture is made of the full lists of all parts as ever.
//
// A look is taken when the model has come to rest, and every EVERY_MS while it moves. One of a movement is drawn as the
// model will stand AHEAD frames later, going on as it does: what comes out from behind something is known before it shows. A
// part counts as hidden once a look at rest, or two of a movement in a row, found nothing of it, and as seen as soon as one
// finds a single dot. When a part is hidden or shown, or turned see-through, every part counts as seen until the next look.
import * as THREE from 'three';
import { PLACE_GLSL, POSE, posed } from './cel-material.js';
import { ID_LAYER } from './edge-ink.js';

const CELL = 3;          // px of the screen, each way, for a dot of the small picture
const EVERY_MS = 110;    // from one look to the next while the model moves
const AHEAD = 10;        // frames: a look of a movement is of the view so much later
const AHEAD_TURN = 1;    // radians: but no more of a turn than that
const LATE_MS = 500;     // an answer that takes longer says nothing about a view that moves
const HOLDS = 0.12;      // a look holds for views from an eye that is so little away from its own, as a share of the distance to the model (for one of a movement: from the way it went, too)
const SOON_MS = 60, AGAIN_MS = 400, TRIES = 40; // after the model has come to rest: a look, or a wait for what it takes
const WORTH = 300000;    // triangles in both pictures of a frame: fewer, and the looks would cost more than they save
const HIDDEN = 2;        // looks in a row that found nothing

// each point brings its part's number (js/together.js); undo: what the picture of a movement pushed back stands in its own place here
const WHO_VERT = /* glsl */`
attribute vec4 color;
uniform mat4 uAhead;
${ PLACE_GLSL }
varying float vWho;
void main() {
  ivec2 at = partAt( color.r );
  vWho = floor( color.r * 65535.0 + 0.5 ) + 1.0;
  vec4 mv = placeOf( at ) * vec4( position, 1.0 );
  mv.xyz *= texelFetch( uPlaces, at + ivec2( 3, 0 ), 0 ).w;
  gl_Position = projectionMatrix * ( uAhead * mv );
}`;
const WHO_FRAG = /* glsl */`
varying float vWho;
void main() {
  float n = floor( vWho + 0.5 );
  gl_FragColor = vec4( mod( n, 256.0 ), floor( n / 256.0 ), 0.0, 255.0 ) / 255.0;
}`;
// a part that is drawn on its own
const WHO_VERT_ALONE = /* glsl */`
uniform mat4 uAhead;
uniform float uWho;
varying float vWho;
void main() {
  vWho = uWho;
  gl_Position = projectionMatrix * ( uAhead * ( modelViewMatrix * vec4( position, 1.0 ) ) );
}`;

const now = () => performance.now();
const _m = new THREE.Matrix4(), _p = new THREE.Vector3();

export const hides = ( none, n ) => none[ n ] >= HIDDEN;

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
    this.also = null;        // () => is a look wanted also where few triangles are drawn? (js/main.js: full detail close by)
    this._asked = null;      // the look whose answer is not there yet
    this._at = - Infinity;
    this._eye = new THREE.Vector3(); this._reach = 0;  // where the last look was taken from, and how far from there it holds
    this._timer = 0; this._tries = 0; this._key = '';
    this._uAhead = { value: new THREE.Matrix4() };
    this._was = null; this._step = new THREE.Matrix4(); this._view = new THREE.Matrix4();
    this._mats = null; this._alone = [];
    this._drawn = new Uint8Array( this.none.length );  // the parts in the lists of this frame
  }

  // what a look is drawn with, made ready while the page rests (js/ahead.js)
  readyAhead( ahead, places, plays ) {
    if ( this.off ) return;
    const uniforms = { uAhead: this._uAhead, uPlaces: places }, name = 'who', side = THREE.DoubleSide;
    this._mats = {
      row: new THREE.ShaderMaterial( { name, vertexShader: WHO_VERT, fragmentShader: WHO_FRAG, side, uniforms } ),
      posed: plays ? new THREE.ShaderMaterial( { name, vertexShader: posed( WHO_VERT ), fragmentShader: WHO_FRAG, side, uniforms: { ...uniforms, uPose: POSE } } ) : null,
    };
    ahead.add( this._mats.row, null, true, { runs: true, layer: ID_LAYER } );
    ahead.add( this._aloneMat( 0 ), null, true, { layer: ID_LAYER } );
    if ( plays ) {
      const three = [ Float32Array, 3, false ], short = [ Int16Array, 4, true ];
      ahead.add( this._mats.posed, { position: three, normal: short, snormal: three, aux: [ Float32Array, 4, false ], color: [ Uint16Array, 4, true ], position1: three, position2: three, position3: three, normal1: short, normal2: short, normal3: short }, true, { runs: true, layer: ID_LAYER } );
    }
    this._ahead = ahead;
  }
  _aloneMat( i ) {
    return this._alone[ i ] ||= new THREE.ShaderMaterial( { name: 'who', vertexShader: WHO_VERT_ALONE, fragmentShader: WHO_FRAG, side: THREE.DoubleSide, uniforms: { uAhead: this._uAhead, uWho: { value: 0 } } } );
  }
  // (its programs are there: no look makes the page wait for one)
  get ready() { return ! this.off && !! this._mats && ! this._ahead.left.some( ( job ) => job.material === this._mats.row || job.material === this._mats.posed || job.material === this._alone[ 0 ] ); }

  // ---- for a frame (js/together.js _begin)

  // The parts that are shown now, as one number. Other ones than those the looks were taken of: all count as seen again.
  begins( shown ) {
    if ( shown !== this.of ) { this.of = shown; this.forget(); }
    this._drawn.fill( 0 );
  }
  draws( n ) { this._drawn[ n ] = 1; }
  // For a picture seen by cam, by the part's number: HIDDEN or more, nothing of it is seen. null: not known
  hidden( cam ) {
    if ( ! this.known || this.off ) return null;
    return cam.position.distanceTo( this._eye ) > this._reach * cam.position.distanceTo( this.v.controls.target ) ? null : this.none;
  }

  forget() {
    this.known = false; this.dots = null; this._key = '';
    this.none.fill( 0 );
    if ( this._asked ) this._asked.gone = true;
  }

  // ---- the looks

  // A picture of a movement is being drawn (the outlines' map is done, the picture itself comes next): a look, if it is time for one.
  moving( tog, cam ) {
    const view = this._view.copy( cam.matrixWorldInverse ), was = this._was;
    if ( ! was ) { this._was = view.clone(); return; }
    this._step.copy( was ).invert().premultiply( view );   // (how the view changed since the frame before)
    was.copy( view );
    if ( this._asked || now() - this._at < EVERY_MS || ! this.known && tog.last.drawn < WORTH * 3 || ! this.ready ) return;
    const e = this._step.elements, turn = Math.acos( Math.max( - 1, Math.min( 1, ( e[ 0 ] + e[ 5 ] + e[ 10 ] - 1 ) / 2 ) ) );
    const n = Math.max( 1, Math.min( AHEAD, Math.floor( AHEAD_TURN / Math.max( turn, 1e-4 ) ) ) ), to = this._uAhead.value.copy( this._step );
    for ( let i = 1; i < n; i ++ ) to.multiply( this._step );
    // (from where that later view is seen, and so how far the way there is)
    const later = _p.setFromMatrixPosition( _m.multiplyMatrices( to, view ).invert() );
    this._look( tog, cam, false, '', 1.5 * later.distanceTo( cam.position ) / Math.max( 1e-3, cam.position.distanceTo( this.v.controls.target ) ) );
  }
  // the movement is over: the next one begins anew
  rested() { this._was = null; }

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
    const key = [ ...cam.matrixWorldInverse.elements, ...cam.projectionMatrix.elements ].map( Math.fround ).join() + '|' + this.of + '|' + v.shapes;
    if ( this._key === key ) return;
    this._uAhead.value.identity();
    this._look( tog, cam, true, key );
  }

  // The small picture, drawn from the lists of the frame that was sorted last. rest: of a model at rest, key: this very view of it; way: how far
  // from here the view lies that it is of
  _look( tog, cam, rest, key, way = 0 ) {
    const v = this.v, r = v.renderer, t0 = now(), T = tog.table;
    if ( T.posed?.mapDraw && ! this._mats.posed ) return;
    const w = Math.max( 1, Math.round( v.width / CELL ) ), h = Math.max( 1, Math.round( v.height / CELL ) );
    if ( ! this._to ) this._to = new THREE.WebGLRenderTarget( w, h, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true, stencilBuffer: false, generateMipmaps: false, colorSpace: THREE.NoColorSpace } );
    if ( this._to.width !== w || this._to.height !== h ) this._to.setSize( w, h );
    const swapped = [], swap = ( o, m ) => { swapped.push( o, o.material ); o.material = m; };
    let one = 0;
    for ( const row of [ T, tog.fine, T.live, T.posed ] ) if ( row?.mapDraw ) swap( row.mapDraw, row.poses ? this._mats.posed : this._mats.row );
    for ( const o of tog.walkMap ) if ( o.userData.idMat ) {
      const m = this._aloneMat( one ++ ), n = v._slots.get( o.userData.partId );
      m.uniforms.uWho.value = n === undefined ? 0 : n + 1;
      swap( o, m );
    }
    const mask = cam.layers.mask, prev = r.getRenderTarget(), alpha = r.getClearAlpha(), colour = r.getClearColor( this._clear ||= new THREE.Color() );
    let reads = null;
    try {
      cam.layers.set( ID_LAYER );
      r.setRenderTarget( this._to );
      r.setClearColor( 0, 0 );
      tog.forMap( () => r.render( v.scene, cam ) );
      const n = w * h * 4;
      if ( ! this._px || this._px.length !== n ) this._px = new Uint8Array( n );
      reads = r.readRenderTargetPixelsAsync( this._to, 0, 0, w, h, this._px );
    } catch ( e ) { this._fail( e ); } finally {
      r.setRenderTarget( prev );
      r.setClearColor( colour, alpha );
      cam.layers.mask = mask;
      for ( let i = 0; i < swapped.length; i += 2 ) swapped[ i ].material = swapped[ i + 1 ];
    }
    if ( ! reads ) return;
    const asked = this._asked = { gone: false, rest, key, at: t0, drawn: this._drawn.slice(), w, h, eye: cam.position.clone(), reach: way + HOLDS };
    this._at = t0; this.looks ++;
    this.ms = Math.max( this.ms, now() - t0 );
    reads.then( () => this._told( asked ), ( e ) => { if ( this._asked === asked ) this._asked = null; if ( v.contextLost === v.contextRestored ) this._fail( e || 'no answer' ); } );
  }

  _told( asked ) {
    if ( this._asked === asked ) this._asked = null;
    const v = this.v;
    if ( asked.gone || this.off ) { if ( ! v.moving ) this.restSoon(); return; }
    if ( ! asked.rest && now() - asked.at > LATE_MS ) { this.late ++; return; }
    const { none } = this, dots = new Uint32Array( none.length + 1 ), px = new Uint32Array( this._px.buffer ), drawn = asked.drawn;
    for ( let i = 0; i < px.length; i ++ ) dots[ px[ i ] & 0xffff ] ++;   // (red and green: the number; nothing there: 0)
    let any = 0;
    for ( let n = 0; n < none.length; n ++ ) any += dots[ n + 1 ];
    if ( ! any ) { this.forget(); return; }   // (nothing of the model in the view, or a picture that says nothing)
    let came = false;   // is one seen that was taken for hidden?
    for ( let n = 0; n < none.length; n ++ ) {
      if ( dots[ n + 1 ] || ! drawn[ n ] ) { came ||= none[ n ] >= HIDDEN && drawn[ n ] === 1; none[ n ] = 0; }   // (one that is not in the view is not known)
      else none[ n ] = asked.rest ? HIDDEN : Math.min( HIDDEN, none[ n ] + 1 );
    }
    this.known = true;
    this._eye.copy( asked.eye ); this._reach = asked.reach;
    if ( ! asked.rest ) return;
    this._key = asked.key;
    this.dots = { w: asked.w, h: asked.h, of: dots.subarray( 1 ) };
    if ( came && v.together.fine && ! v.moving ) v.requestRender();   // (the finished picture shows it in the lighter shape still)
    v.emit( 'looked' );
  }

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

  facts() { return { on: ! this.off, why: this.why, known: this.known, hidden: this.known ? this.none.reduce( ( s, x ) => s + ( x >= HIDDEN ? 1 : 0 ), 0 ) : 0, looks: this.looks, late: this.late, ms: Math.round( this.ms * 10 ) / 10 }; }
}
