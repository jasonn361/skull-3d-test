// Automatic detail: the governor. It decides, from the measured frame rate of real movement,
// two things: L, the detail level of everything shown at once (0 low, 1 medium, 2 full), and s,
// the size of the picture while the model moves (a factor on the moving pixel ratio). The
// frame drawn at rest is always sharp, so a smaller moving picture costs nothing at rest.
// Pure logic: no imports, no page, no timers and no clock of its own. The caller passes the
// time ( now ) with every call that needs it, so the same calls always give the same answers.
// Rules in short: when movement is slow, first make the moving picture smaller, then lower the
// level; keep a reduction only if it really made movement faster, measured before, after and
// before again; when movement is comfortably fast, try one step richer and keep it only if it
// stays fast (the next level, a larger moving picture, or last the next level with a smaller
// moving picture, one size smaller, then two); never flip back and forth (a state that failed is
// blocked for a while, and longer every time it fails again). What the device taught (the counts
// of the marks) can be carried from one visit to the next: snapshot().save gives it, the
// constructor's start takes it back.

export const LEVELS = [ 'low', 'medium', 'full' ];
export const SCALES = [ 0.6, 0.75, 1 ];

const START = { L: 1, s: 2 }; // medium, full-size moving picture
const KEEP_MS = 12000; // evidence older than this (summed window lengths) is dropped
// Evidence needed to call movement slow, to judge a reduction and to judge its control. At about
// 13 fps, 1.5 s held some 20 frames and single windows ranged from 9 to 15 fps: a reduction that
// changed nothing could look helpful. 3 s halves that noise.
const SLOW_MS = 3000;
const EARLY_MS = 800; // a trial that is plainly slow this soon ends at once
const TRIAL_MS = 2500; // evidence needed to pass a trial
const FAST_MS = 4000; // fast evidence needed before a trial ...
const FAST_STRUCK_MS = 8000; // ... or before a trial of a state that has one strike
// A reduction helped only when it made movement at least 25 % faster: a coarser model or a
// softer moving picture is only worth its cost when the gain is clear, and a 12 % line sat
// inside the noise of slow devices.
const HELPED = 1.25;
const MAX_COUNT = 9; // carried counts above this count as this (the mark length is capped anyway)
const MARK_MS = 10 * 60 * 1000; // the first mark of a kind lasts 10 minutes ...
const MARK_MAX_MS = 160 * 60 * 1000; // ... every further one twice as long, at most 160 minutes

function isNumber( v ) { return typeof v === 'number' && Number.isFinite( v ); }
function isIndex( v ) { return Number.isInteger( v ) && v >= 0 && v <= 2; }
function stateKey( L, s ) { return L + ',' + s; }
function markLength( n ) { return Math.min( MARK_MAX_MS, MARK_MS * Math.pow( 2, n - 1 ) ); }
function fixed( v ) { return isNumber( v ) ? v.toFixed( 1 ) : '-'; }
function isPlain( v ) { return !! v && typeof v === 'object' && ! Array.isArray( v ); }
// A carried count: a whole number of at least 1 (above 9 counts as 9); anything else is null.
function count( n ) { return Number.isInteger( n ) && n >= 1 ? Math.min( n, MAX_COUNT ) : null; }

export class DetailGovernor {

  // triangles: { low, medium, full } of the whole model; start: { L, s, heavy, useless } (each of
  // L and s that is not 0, 1 or 2 takes its default: L 1, s 2; heavy: { 'L,s': n } and useless:
  // { scale: n, level: n } are the counts of the marks from an earlier visit, see _carry); most: a
  // richer level of the whole model with more triangles than this is not tried (js/main.js: what a
  // tablet's memory takes; fps say nothing about it); log: optional, log( text ) gets one short
  // line for every change of state (the page's detail=log option).
  constructor( { triangles, start, most, log } = {} ) {
    // Copies only: the governor keeps no reference to what it was given.
    const t = triangles && typeof triangles === 'object' ? triangles : {};
    // Without valid triangle counts nothing can be compared: then every part set is drawn at
    // the governed level itself and every movement counts as representative.
    this._tri = LEVELS.every( ( n ) => isNumber( t[ n ] ) && t[ n ] > 0 ) ? LEVELS.map( ( n ) => t[ n ] ) : null;
    this._most = isNumber( most ) && most > 0 ? most : Infinity;
    const st = start && typeof start === 'object' ? start : {};
    this._L = isIndex( st.L ) ? st.L : START.L;
    this._s = isIndex( st.s ) ? st.s : START.s;
    this._log = typeof log === 'function' ? log : null;
    // 'normal', 'verify' (a reduction is judged), 'confirm' (back in the state left, to measure it
    // again as a control) or 'trial' (a richer state is judged)
    this._mode = 'normal';
    this._probe = null; // in verify: { axis, from: { L, s }, before }; in confirm also { after, to: { L, s } }
    this._trialOf = null; // in trial: { from: { L, s }, to: { L, s } }
    this._ev = []; // evidence: accepted windows { fps, ms } since the last change of state, newest last
    this._evMs = 0;
    this._ok = [ true, true, true ]; // which levels can be loaded
    this._strikes = {}; // state key -> strikes (0 or 1; the second one makes the state heavy)
    this._heavy = {}; // state key -> { n, until }: n-th heavy mark of that state, blocks until 'until'
    this._useless = { scale: null, level: null }; // axis -> { n, until }
    // Counts carried from an earlier visit wait here until the first call that brings the time.
    this._carried = this._carry( st );
  }

  get L() { return this._L; }
  get s() { return this._s; }
  get mode() { return this._mode; }
  get level() { return LEVELS[ this._L ]; }
  get scale() { return SCALES[ this._s ]; }

  // The level to draw for the parts shown: shown = { low, medium, full }, their triangles per
  // level. The richest available level whose triangles fit the budget of the governed level, so
  // one part alone (or a few teeth) is drawn in full detail at no extra cost.
  wanted( shown ) { return LEVELS[ this._want( this._shownOf( shown ), this._L ) ]; }

  // One measured window: { fps, ms, level, scale, shown, refresh, now }. Returns true when L or
  // s changed (the caller then shows the new state).
  window( w ) {
    if ( ! w || typeof w !== 'object' ) return false;
    const { fps, ms, level, scale, refresh, now } = w;
    this._arm( now );
    // Only real windows measured in the governor's own state count: a window drawn at another
    // level or picture size says nothing about the state being judged.
    if ( ! isNumber( fps ) || fps <= 0 || ! isNumber( ms ) || ms < 100 || ! isNumber( now ) ) return false;
    const shown = this._shownOf( w.shown );
    const onScreen = this._want( shown, this._L );
    if ( level !== LEVELS[ onScreen ] ) return false;
    if ( ! isNumber( scale ) || Math.abs( scale - SCALES[ this._s ] ) > 1e-6 ) return false;
    this._push( fps, ms );
    // The lines are drawn against what the screen can show: a 30 Hz screen (or a 30 fps cap)
    // is not slow at 30 fps.
    const R = isNumber( refresh ) && refresh > 0 ? Math.min( 60, 1000 / refresh ) : 60;
    const lines = { slow: 0.75 * R, trial: 0.83 * R, fast: 0.9 * R };
    if ( this._mode === 'verify' ) return this._verify( shown, lines, now );
    if ( this._mode === 'confirm' ) return this._confirm( shown, lines, now );
    if ( this._mode === 'trial' ) return this._judgeTrial( lines, now );
    return this._normal( shown, onScreen, lines, now );
  }

  // The set of shown parts changed: what was measured no longer applies. A reduction, its
  // control or a trial in progress is abandoned without any mark (it was not the state's fault).
  // During a control the state is already the one left behind, so nothing moves.
  shownChanged( now ) {
    this._arm( now );
    this._clear();
    if ( this._mode === 'normal' ) return false;
    const from = this._mode === 'trial' ? this._trialOf.from : this._probe.from;
    const changed = this._go( from );
    this._normalMode();
    this._say( 'shown changed: back to ' + this._name() + ', no mark' );
    return changed;
  }

  // A level's file cannot be loaded (ok false) or can again (ok true). Returns true when L or s
  // changed.
  setAvailable( level, ok, now ) {
    this._arm( now );
    const i = LEVELS.indexOf( level );
    if ( i < 0 ) return false;
    this._ok[ i ] = !! ok;
    if ( ok ) return false;
    const L0 = this._L, s0 = this._s;
    if ( this._mode === 'trial' && this._trialOf.to.L === i ) {
      // The richer state cannot be reached: count it as a failed trial.
      const to = this._trialOf.to;
      this._go( this._trialOf.from );
      this._setHeavy( to.L, to.s, now );
      this._clear();
      this._normalMode();
      this._say( level + ' unavailable: trial ends, ' + stateKey( to.L, to.s ) + ' heavy, back to ' + this._name() );
    } else if ( this._mode === 'verify' && this._probe.axis === 'level' && this._L === i ) {
      // The poorer level cannot be reached: the level axis cannot help for now.
      this._go( this._probe.from );
      this._setUseless( 'level', now );
      this._clear();
      this._normalMode();
      this._say( level + ' unavailable: level step undone, level axis useless, ' + this._name() );
    } else if ( this._mode === 'confirm' && this._probe.axis === 'level' && this._probe.to.L === i ) {
      // The poorer level the control would lead to cannot be reached: the state stays where it
      // is (the one left behind), and the level axis cannot help for now.
      this._setUseless( 'level', now );
      this._normalMode();
      this._say( level + ' unavailable: control ends, level axis useless, ' + this._name() );
    }
    if ( ! this._ok[ this._L ] ) {
      // The governed level itself is gone (not covered by the three rules above). Leave any
      // judgement in progress without marks, then govern the nearest level that exists, so that
      // the level axis keeps working and L always names what is drawn for the whole model.
      if ( this._mode !== 'normal' ) {
        this._go( this._mode === 'trial' ? this._trialOf.from : this._probe.from );
        this._normalMode();
      }
      const L = this._nearestAvailable( this._L );
      if ( L !== this._L && L >= 0 ) this._L = L;
      this._clear();
      this._say( level + ' unavailable: governing ' + this._name() );
    }
    return this._L !== L0 || this._s !== s0;
  }

  // A plain object for read-outs and tests. With now, every mark also says whether it is active.
  // save: what is worth keeping for the next visit: the state and the counts of the marks (0 for
  // no mark); counts carried in but not armed yet are included.
  snapshot( now ) {
    const mark = ( m ) => m ? { n: m.n, until: m.until, active: isNumber( now ) ? now < m.until : undefined } : null;
    const heavy = {}, saveHeavy = {};
    for ( const k in this._heavy ) { heavy[ k ] = mark( this._heavy[ k ] ); saveHeavy[ k ] = this._heavy[ k ].n; }
    const saveUseless = { scale: this._useless.scale ? this._useless.scale.n : 0, level: this._useless.level ? this._useless.level.n : 0 };
    const c = this._carried;
    if ( c ) {
      for ( const k in c.heavy ) if ( ! saveHeavy[ k ] ) saveHeavy[ k ] = c.heavy[ k ];
      for ( const a in c.useless ) if ( ! saveUseless[ a ] ) saveUseless[ a ] = c.useless[ a ];
    }
    const p = this._probe;
    return {
      L: this._L, s: this._s, level: this.level, scale: this.scale, mode: this._mode,
      probe: p ? { axis: p.axis, from: { ...p.from }, before: p.before, ...( p.to ? { after: p.after, to: { ...p.to } } : {} ) } : null,
      trialOf: this._trialOf ? { from: { ...this._trialOf.from }, to: { ...this._trialOf.to } } : null,
      evidenceMs: this._evMs, evidenceN: this._ev.length,
      available: { low: this._ok[ 0 ], medium: this._ok[ 1 ], full: this._ok[ 2 ] },
      marks: { strikes: { ...this._strikes }, heavy, useless: { scale: mark( this._useless.scale ), level: mark( this._useless.level ) } },
      save: { L: this._L, s: this._s, heavy: saveHeavy, useless: saveUseless },
    };
  }

  // ---- modes

  _normal( shown, onScreen, lines, now ) {
    const r = this._rate( SLOW_MS );
    if ( r !== null && r < lines.slow ) {
      // Slow. The picture size goes first (it costs nothing at rest), then the level.
      const axis = this._reduceAxis( shown, now );
      if ( ! axis ) return false; // nothing left to try (both axes spent or marked useless)
      this._probe = { axis, from: { L: this._L, s: this._s }, before: r };
      this._stepDown( axis );
      this._clear();
      this._mode = 'verify';
      this._say( 'slow ' + fixed( r ) + ' < ' + fixed( lines.slow ) + ': ' + axis + ' down to ' + this._name() + ', verify' );
      return true;
    }
    // Movement of a small part says little about the whole model: only movement of at least half
    // the governed budget may start a trial.
    if ( this._tri && shown[ onScreen ] < 0.5 * this._tri[ this._L ] ) return false;
    const to = this._candidate( now );
    if ( ! to ) return false;
    // A state that already proved slow once must show twice the fast evidence before it is tried.
    const need = ( this._strikes[ stateKey( to.L, to.s ) ] || 0 ) >= 1 ? FAST_STRUCK_MS : FAST_MS;
    const rf = this._rate( need );
    if ( rf === null || rf < lines.fast ) return false;
    this._trialOf = { from: { L: this._L, s: this._s }, to };
    this._go( to );
    this._clear();
    this._mode = 'trial';
    this._say( 'fast ' + fixed( rf ) + ' >= ' + fixed( lines.fast ) + ': trial of ' + this._name() );
    return true;
  }

  _verify( shown, lines, now ) {
    const r = this._rate( SLOW_MS );
    if ( r === null ) return false;
    const p = this._probe;
    if ( r >= HELPED * p.before || r >= lines.fast ) {
      // It looks helped, but the 'before' figure came from an earlier stretch of movement (often
      // the end of a long drag) and this one from a later one: the device may simply have got
      // faster on its own. Go back to the state left behind and measure it again as a control;
      // the reduction is kept only if it beat both measurements of that state.
      p.after = r;
      p.to = { L: this._L, s: this._s };
      this._go( p.from );
      this._clear();
      this._mode = 'confirm';
      this._say( 'looks helped ' + fixed( r ) + ' (before ' + fixed( p.before ) + '): control at ' + this._name() );
      return true;
    }
    if ( this._canStep( p.axis, shown ) ) {
      // One step may be too small to show (vsync makes frame rates jump in steps): take a second
      // step on the same axis before giving the axis up.
      this._stepDown( p.axis );
      this._clear();
      this._say( 'no gain ' + fixed( r ) + ': ' + p.axis + ' down again to ' + this._name() );
      return true;
    }
    // It did not help: undo it and leave this axis alone for a while.
    this._go( p.from );
    this._setUseless( p.axis, now );
    this._clear();
    this._normalMode();
    this._say( 'no gain ' + fixed( r ) + ': back to ' + this._name() + ', ' + p.axis + ' axis useless' );
    return true;
  }

  // Back in the state left behind (A) after the reduced state (B) looked helped.
  _confirm( shown, lines, now ) {
    const r = this._rate( SLOW_MS );
    if ( r === null ) return false;
    const p = this._probe;
    // B must beat the control clearly too; or B is fast while A is still slow (at the top of
    // the scale a 25 % gain may not fit under the screen's refresh).
    if ( p.after >= HELPED * r || ( p.after >= lines.fast && r < lines.slow ) ) {
      const to = p.to;
      this._go( to );
      // The state left behind proved slow twice: one strike. The axis has just proved useful, so
      // an old useless mark of it (from this visit or an earlier one) is forgotten altogether.
      this._strike( p.from.L, p.from.s, now );
      this._useless[ p.axis ] = null;
      if ( this._carried ) delete this._carried.useless[ p.axis ];
      this._clear();
      this._normalMode();
      this._say( 'confirmed (control ' + fixed( r ) + '): keep ' + this._name() );
      return true;
    }
    // Not confirmed, but this state is not comfortably fast either. The first 'before' was taken
    // the moment the mean first fell under the line, so it tends to be low, and a first step can
    // look helped only through it; the control is an honest measure of this state. Before the
    // axis is given up, its next step is tried from here, judged against the control (then the
    // usual rules: verify, a control, kept only if confirmed). The trial line, not the slow one:
    // the control is noisy too, and one that reads just over the slow line on a slow device
    // would otherwise give the axis up for good.
    if ( r < lines.trial && this._canStep( p.axis, shown, p.to ) ) {
      const reduced = p.after;
      this._go( p.to );
      this._stepDown( p.axis );
      this._probe = { axis: p.axis, from: p.from, before: r };
      this._clear();
      this._mode = 'verify';
      this._say( 'not confirmed (control ' + fixed( r ) + ', reduced ' + fixed( reduced ) + '): ' + p.axis + ' down again to ' + this._name() );
      return true;
    }
    // Not confirmed: the gain was not real (or not clear). Stay here and leave the axis alone
    // for a while. The evidence is about this state, the one we are in, so it stays: a state that
    // is still slow moves on to the other axis at the next window, without waiting again.
    this._setUseless( p.axis, now );
    this._normalMode();
    this._say( 'not confirmed (control ' + fixed( r ) + ', reduced ' + fixed( p.after ) + '): stay at ' + this._name() + ', ' + p.axis + ' axis useless' );
    return false;
  }

  _judgeTrial( lines, now ) {
    const early = this._rate( EARLY_MS );
    let passed = null;
    if ( early !== null && early < lines.slow ) passed = false; // plainly slow: no need to wait
    else {
      const r = this._rate( TRIAL_MS );
      if ( r === null ) return false;
      passed = r >= lines.trial;
    }
    const t = this._trialOf;
    if ( passed ) {
      // The state reached is fast enough: whatever it was blamed for before (a heavy mark, a
      // strike, from this visit or an earlier one) no longer holds.
      const k = stateKey( t.to.L, t.to.s );
      delete this._heavy[ k ];
      delete this._strikes[ k ];
      if ( this._carried ) delete this._carried.heavy[ k ];
      this._normalMode();
      this._say( 'trial passed: keep ' + this._name() );
      return false;
    }
    // Failed: back, and the state tried is heavy (blocked for a while, and so is every state
    // at least as rich on both axes).
    this._go( t.from );
    this._setHeavy( t.to.L, t.to.s, now );
    this._clear();
    this._normalMode();
    this._say( 'trial failed: ' + stateKey( t.to.L, t.to.s ) + ' heavy, back to ' + this._name() );
    return true;
  }

  // ---- axes and candidates

  _reduceAxis( shown, now ) {
    if ( this._s > 0 && ! this._active( this._useless.scale, now ) ) return 'scale';
    if ( this._L > 0 && ! this._active( this._useless.level, now ) && this._levelStepDraws( shown, this._L ) ) return 'level';
    return null;
  }

  // One more step down on the axis exists from the state st (the current one when not given).
  _canStep( axis, shown, st ) {
    const at = st || { L: this._L, s: this._s };
    if ( axis === 'scale' ) return at.s > 0;
    return at.L > 0 && this._levelStepDraws( shown, at.L );
  }

  // A level step down from L that would not change what is drawn (one part alone) would measure
  // nothing.
  _levelStepDraws( shown, L ) { return this._want( shown, L - 1 ) !== this._want( shown, L ); }

  _stepDown( axis ) { if ( axis === 'scale' ) this._s --; else this._L --; }

  // One step richer: the level first (more detail is what the user sees), then the picture size.
  // Then, only when both are blocked or do not exist: the next level with the moving picture one
  // size smaller, and last two sizes smaller. At rest the picture is always sharp, so the level
  // is what the user studies; without this a device that was taken down to Low while hot or
  // busy, and on which Medium x1 then failed once, never got back to Medium, although Medium
  // with a smaller moving picture would have run fast enough (from x1 the size one smaller may
  // still be too slow where the smallest is not).
  _candidate( now ) {
    const list = [];
    if ( this._L < 2 ) list.push( { L: this._L + 1, s: this._s } );
    if ( this._s < 2 ) list.push( { L: this._L, s: this._s + 1 } );
    if ( this._L < 2 && this._s > 0 ) list.push( { L: this._L + 1, s: this._s - 1 } );
    if ( this._L < 2 && this._s > 1 ) list.push( { L: this._L + 1, s: this._s - 2 } );
    for ( const c of list ) if ( ! this._blocked( c.L, c.s, now ) ) return c;
    return null;
  }

  // Blocked: the level cannot be loaded or is too much for this device, or a heavy state is at most
  // as rich on both axes (if that one is too slow, a richer one is too).
  _blocked( L, s, now ) {
    if ( ! this._ok[ L ] ) return true;
    if ( L > this._L && this._tri && this._tri[ L ] > this._most ) return true;
    for ( const k in this._heavy ) {
      const [ hL, hs ] = k.split( ',' ).map( Number );
      if ( hL <= L && hs <= s && this._active( this._heavy[ k ], now ) ) return true;
    }
    return false;
  }

  // ---- marks

  // A mark blocks until its end; at its end exactly it no longer blocks.
  _active( m, now ) { return !! m && now < m.until; }

  _strike( L, s, now ) {
    const k = stateKey( L, s );
    const n = ( this._strikes[ k ] || 0 ) + 1;
    if ( n >= 2 ) this._setHeavy( L, s, now ); // two strikes make the state heavy
    else this._strikes[ k ] = n;
  }

  // The n-th heavy mark of a state lasts 10 minutes x 2^(n-1) (at most 160). The state keeps one
  // strike, so when the mark ends it must show twice the evidence before it is tried again.
  _setHeavy( L, s, now ) {
    const k = stateKey( L, s );
    const n = ( this._heavy[ k ] ? this._heavy[ k ].n : 0 ) + 1;
    this._heavy[ k ] = { n, until: now + markLength( n ) };
    this._strikes[ k ] = 1;
  }

  _setUseless( axis, now ) {
    const n = ( this._useless[ axis ] ? this._useless[ axis ].n : 0 ) + 1;
    this._useless[ axis ] = { n, until: now + markLength( n ) };
  }

  // The counts of an earlier visit, checked piece by piece: a key that is not a state, or a count
  // that is not a whole number of at least 1, is left out; the rest is kept. Never throws.
  _carry( st ) {
    const heavy = {}, useless = {};
    try {
      if ( isPlain( st.heavy ) ) {
        for ( const k of Object.keys( st.heavy ) ) {
          const n = count( st.heavy[ k ] );
          if ( n && /^[0-2],[0-2]$/.test( k ) ) heavy[ k ] = n;
        }
      }
      if ( isPlain( st.useless ) ) {
        for ( const a of [ 'scale', 'level' ] ) {
          const n = Object.prototype.hasOwnProperty.call( st.useless, a ) ? count( st.useless[ a ] ) : null;
          if ( n ) useless[ a ] = n;
        }
      }
    } catch ( e ) { return null; } // a getter that throws, or the like: nothing is carried
    return Object.keys( heavy ).length || Object.keys( useless ).length ? { heavy, useless } : null;
  }

  // Carried counts start to count at the first call that brings the time. A heavy state and a
  // useless axis are both left alone for the first 10 minutes of this visit only, whatever their
  // count: a state that failed on a hot or busy day, or an axis that did not help then, would
  // otherwise be blocked for the whole of every later visit (20 minutes at n = 2), for good,
  // since only a passed trial or a confirmed reduction removes the mark. So each gets one honest
  // try per visit. The count stays, so the next failure in this visit is number n + 1 with its
  // usual length. An armed heavy state has one strike, as any heavy state: it is tried only after
  // twice the fast evidence.
  _arm( now ) {
    const c = this._carried;
    if ( ! c || ! isNumber( now ) ) return;
    this._carried = null;
    for ( const k in c.heavy ) {
      if ( this._heavy[ k ] ) continue;
      this._heavy[ k ] = { n: c.heavy[ k ], until: now + MARK_MS };
      this._strikes[ k ] = 1;
    }
    for ( const a in c.useless ) {
      if ( ! this._useless[ a ] ) this._useless[ a ] = { n: c.useless[ a ], until: now + MARK_MS };
    }
  }

  // ---- levels

  // Index of the level to draw for shown (an array per level) when the governed level is L.
  _want( shown, L ) {
    const budget = this._tri ? this._tri[ L ] : - 1;
    for ( let X = 2; X >= 0; X -- ) {
      if ( ! this._ok[ X ] ) continue;
      // The governed level always fits, and so does anything poorer.
      if ( X <= L || ( this._tri && shown[ X ] <= budget ) ) return X;
    }
    // Nothing at or below L can be loaded and nothing richer fits: the nearest richer level.
    for ( let X = L + 1; X <= 2; X ++ ) if ( this._ok[ X ] ) return X;
    return L; // no level at all can be loaded: keep naming the governed one
  }

  _nearestAvailable( L ) {
    for ( let X = L; X >= 0; X -- ) if ( this._ok[ X ] ) return X;
    for ( let X = L + 1; X <= 2; X ++ ) if ( this._ok[ X ] ) return X;
    return - 1;
  }

  // shown as an array per level; anything missing or malformed means the whole model.
  _shownOf( shown ) {
    if ( shown && typeof shown === 'object' && LEVELS.every( ( n ) => isNumber( shown[ n ] ) && shown[ n ] >= 0 ) ) {
      return LEVELS.map( ( n ) => shown[ n ] );
    }
    return this._tri ? this._tri.slice() : [ 0, 0, 0 ];
  }

  // ---- evidence

  _push( fps, ms ) {
    this._ev.push( { fps, ms } );
    this._evMs += ms;
    // Drop the oldest window once the newer ones alone hold 12 s.
    while ( this._ev.length > 1 && this._evMs - this._ev[ 0 ].ms >= KEEP_MS ) this._evMs -= this._ev.shift().ms;
  }

  _clear() { this._ev = []; this._evMs = 0; }

  // Frames per second over the newest windows that hold at least T ms; null while there is less.
  _rate( T ) {
    let frames = 0, ms = 0;
    for ( let i = this._ev.length - 1; i >= 0 && ms < T; i -- ) {
      frames += this._ev[ i ].fps * this._ev[ i ].ms;
      ms += this._ev[ i ].ms;
    }
    return ms >= T ? frames / ms : null;
  }

  // ---- small helpers

  _go( st ) {
    const changed = st.L !== this._L || st.s !== this._s;
    this._L = st.L; this._s = st.s;
    return changed;
  }

  _normalMode() { this._mode = 'normal'; this._probe = null; this._trialOf = null; }

  _name() { return LEVELS[ this._L ] + ' x' + SCALES[ this._s ]; }

  _say( text ) { if ( this._log ) this._log( 'detail: ' + text ); }

}
