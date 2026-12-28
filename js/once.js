// While the model moves, every part is drawn once.
//
// A picture needs each part twice: in the outlines' map (js/edge-ink.js: which part is nearest at a point, and how far it is) and in its colours.
// So all shapes went through the graphics chip two times, and each point of the picture was worked out from four samples for its smooth edges.
// On an Apple M1 with the whole body and every layer on (28 December 2026) those were 5.5 of the 14.5 ms of a picture; the chip of the iPad that
// this is made for (8th generation) is about a third as fast, and 16.7 ms is all the time there is.
// A picture of a movement is drawn another way: the parts write their colours and the map in one go, into one memory (js/picture.js: both),
// one sample a point. The outlines go over it as ever, and then whatever else lies over the parts: lines, marks, landmarks, see-through layers.
// What is lost are the four samples. They show where two colours meet without an outline between them, which is only at the thinnest nerves and
// vessels: the outline covers the edge of everything else, and is as smooth as it was. The picture that stays has them all.
//
// The parts wear a look of their own for it (js/cel-material.js celOnce): the same look to the eye, with all that is switched off in every day's
// view left out of its sums.
//
// As before where that does not do: a part that is drawn in a way of its own (a cut view, marrow, a muscle gone see-through but for its tendons ...),
// the outline hulls; and until the chip has the programs, which are made one at a time while the page rests (js/ahead.js). A movement that began the
// one way goes on that way: the other needs a memory of its own.
//
// once=0 in the address: always as before (to compare).
import * as THREE from 'three';
import { celOnce, asEver } from './cel-material.js';
import { MAP_GLSL } from './edge-ink.js';

export class Once {

  constructor( viewer, { off = false } = {} ) {
    this.v = viewer;
    this.off = off; this.why = off ? 'switched off' : '';
    this.has = new Set();     // the programs that the chip has, by the kind of look and how its points come
    this._asked = new Set();
    this._other = false;      // the movement that goes on began the other way
    this.times = 0;           // pictures drawn so
  }

  // may a movement be drawn so at all, whatever is shown?
  get can() { const v = this.v; return ! this.off && this._there && v.ink.active && !! v.level && !! v.together.table && ! v.together.off; }

  // (a chip that has lost everything draws nothing until it is given back)
  get _there() { const gl = this.v.picture.gl; return !! gl && ! gl.isContextLost(); }

  // the chip has lost all it had
  again() { this.has.clear(); this._other = false; }   // (js/ahead.js makes the programs again)

  // Is this picture drawn so? G: the parts, sorted for it (js/together.js)
  begins( G ) {
    if ( this.off || ! G || ! this._there ) return false;
    if ( ! G.onTheMove ) { this._other = false; return false; }
    const why = this._cannot( G );
    if ( G.sparing ) return why === '';   // (js/awake.js: no movement, only what the next one needs)
    this.why = why || ( this._other ? 'this movement began the other way' : '' );
    if ( this.why ) this._other = true; else this.times ++;
    return this.why === '';
  }
  // and would the next movement's be, as far as one can tell? Asked while the page rests (js/picture.js makes its memory ahead): what the
  // chip lacks for it is made then
  next() {
    const G = this.v.together;
    if ( ! this.can || G.order?.T !== G.table ) return false;
    this._readyAhead( G );
    return this._cannot( G ) === '';
  }

  _cannot( G ) {
    const { solo, not } = G.order.once;
    if ( not ) return not;
    if ( ! asEver() ) return 'the look is not the one of every day';
    let why = '';
    for ( const d of G.open ) if ( d.look !== null ) { const key = this._key( d.look, d.row ); if ( ! this.has.has( key ) ) { why = 'no program yet: ' + key; this._forLook( d.look, d.row.poses ); } }
    for ( const q of solo ) { const key = 'alone ' + q.kind; if ( ! this.has.has( key ) ) { why = 'no program yet: ' + key; this._forPart( q.kind ); } }
    return why;
  }
  _key( look, row ) {
    const name = ( look.onceName ||= look.kind + ( look.own ? ', tones' : '' ) );
    return row.poses ? ( look.posedName ||= name + ', posed' ) : name;
  }

  // ---- the looks ----

  knows( look, row ) { return look.kind !== null && this.has.has( this._key( look, row ) ); }
  lookOf( look, row ) {
    if ( ! row.poses ) return look.once ||= celOnce( look.material, look.kind, MAP_GLSL, this.v.ink.far );
    return look.posedOnce ||= celOnce( look.material, look.kind, MAP_GLSL, this.v.ink.far, { inPoses: true } );
  }
  _ofPart( p, kind ) {
    if ( p.once?.kind !== kind ) { p.once?.material.dispose(); p.once = { kind, material: celOnce( p.mat, kind, MAP_GLSL, this.v.ink.far, { id: p.mesh.userData.idMat.uniforms } ) }; }
    p.once.material.stencilRef = p.mat.stencilRef;
    return p.once.material;
  }

  // ---- the programs, made ahead ----

  // Every kind of look that is here: drawn together, on its own (a picked part), and bent by a Play
  _readyAhead( G ) {
    for ( const bucket of G.looks.values() ) for ( const L of bucket ) if ( L.kind !== null ) {
      this._forLook( L, false );
      this._forPart( L.kind );
      if ( L.kind === 'soft' && this.v.section.motionsUrl ) this._forLook( L, true );
    }
  }
  _forLook( look, poses ) {
    this._ask( this._key( look, { poses } ), poses ? 'posed' : 'row', () => celOnce( look.material, look.kind, MAP_GLSL, this.v.ink.far, { inPoses: !! poses } ) );
  }
  _forPart( kind ) {
    this._ask( 'alone ' + kind, 'part', () => { const p = this._some ||= [ ...this.v.parts.values() ].find( ( p ) => p.mesh?.userData.idMat ); return celOnce( p.mat, kind, MAP_GLSL, this.v.ink.far, { id: p.mesh.userData.idMat.uniforms } ); } );
  }
  // (a material for that alone, which stays: a program goes with the last one that uses it)
  _ask( key, points, material ) {
    if ( this.off || this.has.has( key ) || this._asked.has( key ) ) return;
    this._asked.add( key );
    const three = [ Float32Array, 3, false ], short = [ Int16Array, 4, true ], ahead = this.v.ahead;
    const poses = { position: three, normal: short, snormal: three, aux: [ Float32Array, 4, false ], color: [ Uint16Array, 4, true ], position1: three, position2: three, position3: three, normal1: short, normal2: short, normal3: short };
    try {
      const m = material();
      ahead.add( m, points === 'posed' ? poses : null, false, { runs: points !== 'part', once: key } );
      if ( points === 'posed' ) ahead.add( m, { ...poses, normal: three }, true, { runs: true, once: key + ', standing' } );   // (js/together.js _frameOf)
    } catch ( e ) { this.fail( e ); }
  }
  // One triangle of no size into the memory of the next movement: the chip builds a program for the very pictures it writes into.
  // key: with such a look, into both pictures; '': something that lies over the parts, into the one
  warm( mesh, key ) {
    const v = this.v, P = v.picture, r = v.renderer;
    if ( ! this.can ) { this._asked.delete( key ); return; }   // (asked for again when it is needed)
    const ratio = r.getPixelRatio(), auto = r.autoClear, stage = new THREE.Scene();
    stage.matrixWorldAutoUpdate = false;
    try {
      v.setRatioNow( v.forcedRatio || v._lowAt( v.moveSize.turn.step ) );
      P.begin( v.ink.mapFor( P.w, P.h ) );
      if ( ! key ) P.only( true );
      r.autoClear = false;
      stage.children.push( mesh );
      r.render( stage, v.camera );
      if ( key ) this.has.add( key );
    } catch ( e ) { this.fail( e ); } finally {
      stage.children.length = 0;
      r.autoClear = auto;
      P.leave();
      v.setRatioNow( ratio );
    }
  }

  // ---- a picture ----

  // The parts into the picture and into the map (the chip's texture for it). From here on only the picture is drawn into
  parts( G, map ) {
    const v = this.v, P = v.picture, r = v.renderer, scene = v.scene, all = scene.children, auto = r.autoClear;
    P.begin( map );
    v.camera.layers.set( 0 );
    r.autoClear = false;
    scene.children = [ v.root ];
    try {
      G.forParts( () => r.render( scene, v.camera ), ( d, q ) => d !== null ? this.lookOf( d.look, d.row ) : this._ofPart( q.p, q.kind ) );
      if ( G.sparing ) v.awake.play( this );
    } finally { scene.children = all; r.autoClear = auto; }
    P.only( G.hasRest || v._ghosted() );
    return [ r.info.render.calls, r.info.render.triangles ];
  }

  // it does not work here: from now on as before
  fail( e ) {
    if ( this.off || ! this._there ) return;
    this.off = true; this.why = String( e && e.message || e );
    console.error( 'the parts could not be drawn once, drawing them twice: ' + this.why );
  }

  facts() { return { on: ! this.off, why: this.why, times: this.times, has: [ ...this.has ] }; }
}
