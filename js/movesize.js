// The size of the picture while the model moves (Viewer.lowRatio): step 0 is the sharp picture,
// the last step 1 CSS px a pixel. Moving frames that come late make it one step smaller; frames
// that come fast again bring it back, one step at a time. Two things were added (2026-12-23, the
// steady 60 frames a second goal), so that the app finds its limits once and not on every visit:
//  - what was learned is kept: the step, how often a step back up failed, how often a smaller
//    picture turned out not to help, and that the smallest one did help though it is still slow
//    (save() gives it, the constructor's start takes it);
//  - a smaller picture is kept only if it made frames faster. When the smallest picture is still
//    slow, the top one is measured once more (a control); only when the smallest picture took at
//    most 85 % of the control's time is it kept. Else the page's own work is what holds the
//    frames back (a Play that moves many muscles), and the picture stays sharp: a soft picture
//    that buys nothing is not shown, and nothing is tried again for a while (10 minutes, twice
//    as long every further time).
// Pure logic: no imports, no page, no timers and no clock of its own. The caller passes the time
// ( now, ms ) with every frame, so the same calls always give the same answers.

export const SLOW = 1.3; // frames slower than this many refresh intervals: one step smaller
export const FAST = 1.1; // frames faster than this many: one step back
const WAIT_MS = 400; // at most one step in this time
const UP_MS = 2000; // so long at a step, and fast, before a step back up
// Slow again this soon after a step up: that step failed and is not tried again for a while,
// 20 s the first time and twice as long every further time in a row (at most 16 minutes).
// (Until 2026-12-23 only a failure within 1.5 s counted: a view on the border went up and down
// every four seconds for good, each change a re-made canvas.)
const FAIL_MS = 6000;
const HOLD_MS = 20000, HOLD_MAX_MS = 16 * 60 * 1000;
const JUDGE_N = 8; // frames at a step before its time is believed
const HELPED = 0.85; // the smallest picture helped when its frames took at most this share of the control's
const NO_MS = 10 * 60 * 1000, NO_MAX_MS = 160 * 60 * 1000; // no descent after one that did not help
const GAP_MS = 1000; // a pause this long between counted frames ends a judgement (the load may be another one)
const SURE_MS = 10 * 60 * 1000; // the smallest picture was found to help: not judged again for this long
const RETRY_MS = 30000; // a control that a pause cut short: the next one not before this long
const EMA_MAX = 250; // one frame counts as this at most in the running average (as before)
const DT_MAX = 2000; // ... and as this at most in a step's own time
const MAX_COUNT = 9;

const isCount = ( n ) => Number.isInteger( n ) && n >= 0;
const twice = ( first, n, max ) => Math.min( max, first * Math.pow( 2, Math.max( 0, n - 1 ) ) );

export class MoveSize {

  // steps: the number of steps under the sharp picture; start: { d, f, n, h } from save() of an
  // earlier visit (each piece is checked; anything else counts as nothing learned)
  constructor( { steps = 3, start } = {} ) {
    this.steps = Number.isInteger( steps ) && steps > 0 ? steps : 3;
    const st = start && typeof start === 'object' ? start : {};
    this._d = Number.isInteger( st.d ) && st.d >= 0 && st.d <= this.steps ? st.d : 0;
    this._fails = isCount( st.f ) ? Math.min( st.f, MAX_COUNT ) : 0; // steps up that failed, in a row
    this._noN = isCount( st.n ) ? Math.min( st.n, MAX_COUNT ) : 0; // descents that did not help, in a row
    this._helped = st.h === 1 ? 1 : 0; // the smallest picture was judged, and it helped
    this._armed = false; // the carried counts start to count at the first frame (it brings the time)
    this._hold = 0; // no step up before this time
    this._no = 0; // no step down before this time
    this._ema = 0; this._n = 0; // running average of the frame intervals and their number since the last change
    this._ring = new Float32Array( JUDGE_N ); this._rn = 0; // the last intervals at this step
    this._at = - Infinity; // time of the last change
    this._moved = 0; // ms of movement counted since the last change
    this._last = - Infinity; // time of the last frame counted
    this._run = 0; // frames counted since the last pause in the movement
    this._up = false; // the last change was a step up that has not yet lasted FAIL_MS of movement
    this._sure = 0; // the smallest picture is not judged again before this time
    this._mode = 'normal'; // 'down' (on the way to smaller pictures), 'control' (the top measured again)
    this._top = 0; // in 'down' and 'control': the step the descent began at
    this._bottomMs = 0; // in 'control': what a frame took at the smallest picture
    this.verdict = ''; // the last judgement, for the developer's panel: 'helped', 'useless' or ''
  }

  get step() { return this._d; }
  get mode() { return this._mode; }
  // no step down is taken for now (a descent did not help)
  blocked( now ) { return now < this._no; }

  // What the next visit starts from: the step that is known to hold (not one being tried) and
  // the two counts.
  save() {
    const d = this._mode !== 'normal' ? this._top : this._up ? Math.min( this.steps, this._d + 1 ) : this._d;
    return { d, f: this._fails, n: this._noN, h: this._helped };
  }

  // One moving frame, drawn dt ms after the moving frame before it; R: the screen's refresh
  // interval, ms. Returns true when the step changed.
  frame( dt, R, now ) {
    if ( ! ( dt > 0 ) || ! ( R > 0 ) || ! Number.isFinite( now ) ) return false;
    if ( ! this._armed ) {
      // One honest try per visit (as the detail governor does with its marks): whatever the
      // counts, a carried failure holds for one first length only; the counts stay, so the next
      // failure of this visit is one longer.
      this._armed = true;
      if ( this._fails ) this._hold = now + Math.min( twice( HOLD_MS, this._fails, HOLD_MAX_MS ), 5 * 60 * 1000 );
      if ( this._noN ) this._no = now + NO_MS;
      if ( this._helped ) this._sure = now + SURE_MS;
    }
    // A pause in the movement (the frame before this one was drawn long before this one's own
    // interval began). What is measured after it may be another load, so a control in progress
    // is dropped without a mark: back to the smallest picture, to be judged again later.
    if ( now - this._last > dt + GAP_MS ) {
      this._run = 0;
      if ( this._mode === 'control' ) {
        this._mode = 'normal';
        this._sure = now + RETRY_MS;
        this._set( this.steps, false, now );
        this._last = now;
        return true;
      }
    }
    this._run ++;
    this._last = now;
    this._ema = this._ema ? this._ema * 0.75 + Math.min( dt, EMA_MAX ) * 0.25 : Math.min( dt, EMA_MAX );
    this._n ++;
    this._moved += Math.min( dt, EMA_MAX );
    this._ring[ this._rn ++ % JUDGE_N ] = Math.min( dt, DT_MAX );
    // a step up that has lasted is a good one: the failures in a row end
    if ( this._up && this._moved >= FAIL_MS ) { this._up = false; this._fails = 0; }
    if ( this._n < 4 || now - this._at < WAIT_MS ) return false;
    const d = this._d, slow = this._ema > R * SLOW, fast = this._ema < R * FAST;

    if ( this._mode === 'control' ) {
      if ( this._n < JUDGE_N ) return false;
      const topMs = this._mean();
      this._mode = 'normal';
      if ( topMs < DT_MAX * 0.9 && this._bottomMs > HELPED * topMs ) {
        // the small picture bought nothing: the sharp one stays, and no descent for a while
        this._noN = Math.min( MAX_COUNT, this._noN + 1 );
        this._no = now + twice( NO_MS, this._noN, NO_MAX_MS );
        this._helped = 0;
        this.verdict = 'useless';
        return false;
      }
      this._noN = 0;
      this._sure = now + SURE_MS;
      this._helped = 1;
      this.verdict = 'helped';
      this._set( this.steps, false, now );
      return true;
    }

    if ( slow && d < this.steps && now >= this._no ) {
      // slow again soon after a step up: back to the step that held, and that step up is not
      // tried again for a while (a descent begins only if the step that held is slow too)
      if ( this._up ) { this._failed( now ); this._set( d + 1, false, now ); return true; }
      if ( this._mode !== 'down' ) { this._mode = 'down'; this._top = d; }
      this._set( d + 1, false, now );
      return true;
    }
    // the descent ended at a step that is fast enough: it helped
    if ( this._mode === 'down' && ! slow ) { this._mode = 'normal'; this._noN = 0; this.verdict = 'helped'; }
    if ( slow && d === this.steps && d > 0 ) {
      // The smallest picture is still slow: is it the picture's size at all? The top (where the
      // descent began; the sharp picture when this visit began at the smallest one) is measured
      // once more.
      if ( now < this._sure || now < this._no ) { this._mode = 'normal'; return false; }
      if ( this._n < JUDGE_N || this._run < JUDGE_N ) return false;
      this._bottomMs = this._mean();
      if ( this._mode !== 'down' ) this._top = 0;
      this._mode = 'control';
      this._set( this._top, false, now );
      return true;
    }
    if ( fast && d > 0 && now - this._at > UP_MS && now > this._hold ) {
      this._set( d - 1, true, now );
      return true;
    }
    return false;
  }

  _set( d, up, now ) {
    this._d = d; this._up = up; this._at = now;
    this._ema = 0; this._n = 0; this._rn = 0; this._moved = 0;
  }

  _failed( now ) {
    this._fails = Math.min( MAX_COUNT, this._fails + 1 );
    this._hold = now + twice( HOLD_MS, this._fails, HOLD_MAX_MS );
    this._up = false;
  }

  // what a frame takes at this step: the last intervals without their longest one (a single
  // hitch says nothing about the step)
  _mean() {
    const n = Math.min( this._rn, JUDGE_N );
    if ( n < 2 ) return n ? this._ring[ 0 ] : 0;
    let sum = 0, max = 0;
    for ( let i = 0; i < n; i ++ ) { const v = this._ring[ i ]; sum += v; if ( v > max ) max = v; }
    return ( sum - max ) / ( n - 1 );
  }
}

// The two ladders of a view as one text for the device's store, and back (anything malformed
// counts as nothing learned).
export function moveText( turn, play ) { return JSON.stringify( { v: 1, t: turn.save(), p: play.save() } ); }
export function readMove( text ) {
  try {
    const m = JSON.parse( text || 'null' );
    if ( ! m || typeof m !== 'object' || m.v !== 1 ) return null;
    const one = ( s ) => ( s && typeof s === 'object' && ! Array.isArray( s ) ? { d: s.d, f: s.f, n: s.n, h: s.h } : null );
    return { t: one( m.t ), p: one( m.p ) };
  } catch ( e ) { return null; }
}
