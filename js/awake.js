// What the next picture is made of, kept at hand on the graphics chip.
//
// Where nothing has been drawn for about a second, the chip puts aside what it drew from: the model's points, the memory of
// the picture and that of the outlines' map, some 200 MB with the whole body on. The next picture then waits until all of it
// is back: on a Mac (28 December 2026) 60 to 380 ms, just as the model has begun to turn under the finger, and at a tap, and
// at the begin of a Play. After a pause of half a second the same turn began without a stop. And a single triangle out of
// each of those buffers, drawn as the finger landed or now and then while nothing happened, did as well as a whole picture.
//
// So the moment a finger lands, and for a minute after a picture, a picture of a movement is gone through with one
// triangle of each of its lists. It is drawn into the picture's own memory and never put onto the canvas: nobody sees
// anything of it, the chip has next to nothing to do, the page about a millisecond. After that minute the device may rest:
// nothing at all is done until a finger lands again.
// (And what the chip builds at the first use, a program for the very memory it draws into, is built by then: js/once.js.)
//
// awake=0 in the address: none of this (to compare).
import * as THREE from 'three';

const OFTEN_MS = 450;    // no longer than this without being used (after a second the chip has put it aside)
const FOR_MS = 60000;    // for so long after a picture, or after a finger (as long as one reads a card)
const CONTROL = 'button,input,summary,a,label,[role]'; // a finger on one of these may bring a picture; one that scrolls a text does not

const now = () => performance.now();

export class Awake {

  constructor( viewer, { off = false } = {} ) {
    this.v = viewer;
    this.off = off; this.why = off ? 'switched off' : '';
    this.times = 0; this.ms = 0; this.fails = 0;
    this._at = - Infinity;   // the last time that everything was used
    this._until = 0; this._timer = 0;
    if ( off ) return;
    viewer.on( 'frame', () => { this._at = now(); this._goOn(); } );
    window.addEventListener( 'pointerdown', ( e ) => {
      if ( e.target !== viewer.canvas && ! e.target?.closest?.( CONTROL ) ) return;
      if ( now() - this._at > OFTEN_MS ) this.use();
      this._goOn();
    }, { capture: true, passive: true } );
  }

  _goOn() { this._until = now() + FOR_MS; if ( ! this._timer ) this._timer = setTimeout( this._tick, OFTEN_MS ); }
  _tick = () => {
    this._timer = 0;
    const t = now(), left = OFTEN_MS - ( t - this._at );
    if ( this.off || t > this._until ) return;
    if ( left < 10 ) this.use();
    this._timer = setTimeout( this._tick, left < 10 ? OFTEN_MS : left );
  };

  // Everything once. False: not now (a picture is on its way anyway, or something else has the view)
  use() {
    const v = this.v, G = v.together, P = v.picture, t0 = now();
    if ( this.off || ! P.gl || ! G.table || G.off || ! v.ink.active || v._raf || v.moving || v.suspended || v.testing || v.lent || v._still || ! v.level || document.hidden || v.contextLost > v.contextRestored ) return false;
    const ratio = v.renderer.getPixelRatio(), last = { ...G.last };
    G.onTheMove = G.sparing = true;
    try {
      v.setRatioNow( v.forcedRatio || v._lowAt( v.moveSize.turn.step ) );   // (the next movement's memory)
      this._played = false;
      v._draw();
      if ( ! this._played ) this.play();
    } catch ( e ) {
      if ( ++ this.fails >= 3 ) { this.off = true; this.why = String( e?.message || e ); console.warn( 'the model is not kept at hand: ' + this.why ); }
    } finally {
      G.onTheMove = G.sparing = false; G.lighter.rested(); Object.assign( G.last, last );
      P.leave(); v._order = null;
      v.setRatioNow( ratio );
      P.atHand();   // (a tap draws the finished picture)
      P.gl.flush();
    }
    this._at = now(); this.times ++; this.ms = Math.max( this.ms, this._at - t0 );
    return true;
  }

  // The Play that is ready (js/together.js pose): its points at every pose, four of them in each draw. once: along with the outlines' map
  // (js/once.js), if the chip can do that already
  play( once = null ) {
    const G = this.v.together, row = G.table.posed, s = row?.list[ 0 ], look = s && G.table.slots.get( s.id )?.look;
    if ( ! row?.frames || ! look || this.v._motionPoses || once !== null && ! once.knows( look, row ) ) return;
    this._played = true;
    if ( this._of !== row ) {
      this._of = row;
      this._stage = new THREE.Scene(); this._stage.matrixWorldAutoUpdate = false;
      for ( let k = 0; k < row.frames.length + 3; k += 4 ) {
        const d = G.asOwn( row, G.posedOf( look, s.p.mat ) );
        d.usual = d.material;
        d.geometry = row.frames[ Math.min( k, row.frames.length - 1 ) ];
        d._multiDrawStarts[ 0 ] = 0; d._multiDrawCounts[ 0 ] = 3; d._multiDrawCount = 1;
        this._stage.add( d );
      }
    }
    for ( const d of this._stage.children ) d.material = once !== null ? once.lookOf( look, row ) : d.usual;
    this.v.renderer.render( this._stage, this.v.camera );
  }

  facts() { return { on: ! this.off, why: this.why, times: this.times, ms: Math.round( this.ms * 10 ) / 10 }; }
}
