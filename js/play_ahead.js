// The movement of the card that is open is made ready while the page rests, before anyone asks for it (2026-12-23, the steady
// 60 frames a second goal): worked out at some places (js/play_poses.js), and those sent to the graphics chip (js/together.js pose,
// js/inner-lines.js forPlay), which then puts every picture of it together by itself. One movement at a time, for the muscles'
// Plays (js/motion_ui.js) and the joints' movements (js/joint_motion.js).
// Asked for before that is done, a Play waits for it: a moment later and even is better than at once and by fits and starts.
import { PlayPoses } from './play_poses.js';
import { forgetShapes } from './muscle_motion.js';

const REST_MS = 6;       // of work at a time while nothing is drawn; ASKED_MS: while someone waits for it, too
const ASKED_MS = 12;
const BUSY_MS = 6;       // the least in a frame that is drawn, once someone waits for it
const WAIT_MS = 2000;    // a Play waits no longer than this
const STAND_MS = 160;    // the movement has stood still for so long: its very place, not one put together from the poses round it

export const motionAhead = ( viewer ) => ( viewer.motionAhead ||= new MotionAhead( viewer ) );

class MotionAhead {

  constructor( viewer ) {
    this.v = viewer;
    this.off = viewer.opts?.poses === false;   // (poses=0 in the address: the engine does every frame itself, as before)
    this.key = null;       // what the movement is known by
    this.m = null;         // its motion
    this.done = false;     // all there is to do for it is done
    this.asked = 0;        // when it was asked for (it plays, or waits to), 0: it is not
    this.more = null;      // what else there is to find out for it (also)
    this._timer = this._stand = this._later = 0;
    viewer.on( 'lines', () => this.soon( 60 ) );   // (other lines have come on screen: js/inner-lines.js)
    // another level of detail came on screen, the parts have other shapes now: what was found out about them goes. One that plays or
    // stands goes on, on the new shapes
    viewer.on( 'level', () => { if ( this.m ) { this.m.relevel(); this.done = false; this.soon( 60 ); } else forgetShapes( viewer ); } );
    viewer.on( 'rest', () => { if ( this.m && ! this.done ) this.soon( 60 ); } );   // (it may have waited for how close the view comes)
  }

  // this movement from now on. after: not before that is there
  take( key, m, after = null ) {
    if ( this.off || this.m === m ) return;
    this.drop();
    this.key = key; this.m = m;
    this.v.emit( 'motion', key );   // (js/main.js lookClose: what it reckons with in full detail, when it is looked at closely)
    if ( after ) after.then( () => { if ( this.m === m ) this.soon( 60 ); } ); else this.soon( 60 );
  }
  of( key ) { return key !== null && this.key === key ? this.m : null; }

  // nobody can ask for it any more
  drop() {
    if ( ! this.m ) return;
    clearTimeout( this._timer ); clearTimeout( this._stand );
    this.also( null );
    this.m.poses = null;
    this.key = this.m = null; this.done = false; this.asked = 0;
    this.v.together?.unpose(); this.v.innerLines?.dropPlay();
  }

  // it is to play, and goes on until stands() or drop()
  play() { if ( ! this.m ) return; clearTimeout( this._stand ); this.also( null ); this.asked = performance.now(); this.v.begins( this.m ); this.soon( 0 ); }
  // must it wait a little still?
  get waits() { return !! this.asked && ! this.done && performance.now() - this.asked < WAIT_MS; }

  // It stands still (paused, or the slider let go)
  stands() {
    this.asked = 0;
    clearTimeout( this._stand );
    this._stand = setTimeout( () => { const m = this.m; if ( m?.keys && m.plan.size && m.poses.hold( m.t, m.lead ) ) this.soon( 0 ); }, STAND_MS );
  }

  soon( ms ) { if ( this.m ) { clearTimeout( this._timer ); this._timer = setTimeout( this._work, ms ); } }

  // Something else to find out for it while the page rests, once the movement itself is ready (steps: a generator, js/turns.js; where it
  // is looked at from: js/motion_ui.js). In place of the one before; null: nothing
  also( steps ) { this.more = steps; clearTimeout( this._later ); if ( steps ) this._later = setTimeout( this._also, 60 ); }
  _also = () => {
    const v = this.v, ms = v._raf ? v._spareMs() : REST_MS, t0 = performance.now();
    if ( ! this.more ) return;
    if ( ! this.done || this._busy() ) { this._later = setTimeout( this._also, v.suspended ? 400 : 80 ); return; }
    while ( performance.now() - t0 < ms ) if ( this.more.next().done ) { this.more = null; return; }
    this._later = setTimeout( this._also, v._raf ? 4 : 0 );
  };
  // is something going on that someone waits for: a finger, the spread's plan, another movement's end?
  _busy() { const v = this.v; return v.suspended || ! v.level || ! v.treesReady || v._fingers.size && ! this.asked || v._planJob || v._turn || v.apartPending || v._motionParts && ! this.m.plan.size; }

  _work = () => {
    const v = this.v, m = this.m, asked = !! this.asked;
    if ( ! m ) return;
    if ( v.together?._bend || v._focusWait?.steps ) { this.soon( 10 ); return; }   // (its bent parts are on their way to the chip; or where the camera goes is being looked for: one after the other)
    if ( this._busy() ) { this.soon( v.suspended ? 400 : 80 ); return; }   // (a note or the review over the model: looked at now and then only)
    // (some of what it reckons with is in full detail, some not: js/viewer.js even. The rest is on its way, 'level' comes with it; from far off none is needed)
    if ( ! v.even( m ) ) { if ( asked || ! v.someClose ) v.unlay(); return; }
    const ms = v._raf ? v._spareMs() || ( asked ? BUSY_MS : 0 ) : asked ? ASKED_MS : REST_MS;
    try {
      const poses = m.poses ||= new PlayPoses( m );
      poses.relines();
      if ( ms && poses.go( ms ) ) {
        if ( v.together?.pose( poses ) ) { this.soon( 0 ); return; }   // (its bent parts are on their way)
        v.innerLines?.forPlay( poses );
        this.done = true;
        // (it stands still: shown from its very own pose, once that is there; until then not from one it had for other lines)
        if ( ! asked && m.keys && m.plan.size ) { const own = poses.holds( m.t, m.lead ); if ( own || poses.now?.parts ) m.set( m.t ); if ( ! own ) this.stands(); }
        return;
      }
    } catch ( e ) { console.error( 'a movement could not be worked out ahead: ' + ( e && e.message ) ); m.poses = null; this.done = true; return; }
    this.soon( v._raf ? 4 : 0 );
  };
}
