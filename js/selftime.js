// The app times itself (2026-12-23, the steady 60 frames a second goal). What a frame costs on the
// device in the student's hands cannot be measured anywhere else, and nobody is asked to test.
// So once per view and app version, while the page is left alone, the 3D view draws a handful of
// frames and waits for the graphics chip after each: the page's own work for a frame, the
// finished frame, its stages (the outlines' map of the parts, the model, the outlines' pass), the
// same frame with the outlines' pass on the whole screen (as it was drawn before the pass was kept
// to its squares), the frame at the small moving size, and what the change to it and back costs (the
// memory of the smaller picture made anew: js/picture.js). The numbers stay on
// the device (localStorage, one small record per view) and nothing of it shows anywhere but in
// the developer's speed panel (dev=1 in the address).
// One thing is decided by it: the parts that look alike are drawn together (js/together.js), which
// is far less work for the page; should this device's browser be slower at it all the same (one
// can go a long way round without a word, and the tests run in another browser), or make another
// picture of them than of the same parts drawn one by one, the app goes back to drawing them one
// by one here, by itself, until its next version.
//
// Rules kept here:
//  - only while the page is left alone: the model at rest and sharp, nothing loading, no finger
//    down, no touch, key or wheel for a second and a half, the page visible; the work is cut
//    into pieces of a few frames with a pause between them, and it stops at the first sign of
//    use (begun again at a later rest, three times at most per visit);
//  - every piece ends with the finished sharp frame on the canvas, also when something throws:
//    what is on screen never changes;
//  - a frame that takes over 150 ms ends it for good, with the numbers it has by then (a browser
//    that draws in software, or a device far too slow for more of them to matter), once it is
//    known that drawing the parts together is not the reason: such a
//    browser is not timed at all when it says what it is;
//  - a run that never came to its end twice (the page was closed, or died) is not begun again in
//    this version.

const PX = new Uint8Array( 4 );
export const TIME_KEY = 'skull.selftime';
const RUN_KEY = 'skull.selftime.run';
const WAYS_KEY = 'skull.selftime.apart'; // the app version in which this device draws the parts better one by one
// One finished frame slower than this: nothing more is timed. (A piece draws three frames at most, the one with the lighter lists six, the one that
// compares both ways of drawing seven, of a few parts, and none after 450 ms: so the page is never held
// for more than about half a second, and for a fifth of that on a device that is anywhere near 60 frames a second.)
const SLOW_MS = 150;
const QUIET_MS = 1500; // since the last touch, key or wheel
const GAP_MS = 350; // between two pieces
const TRIES = 3; // runs begun per visit
const LOOKS = 30; // looks for a quiet moment after one rest, a second and a half apart
const WAIT_MS = 1000, WAITS = 30; // inside a run: looks, a second apart, while the page is busy with work of its own
const MAX_VIEWS = 12; // records kept (the oldest goes)
const WAYS_PARTS = 60; // so many parts are enough to tell which way of drawing them is faster (one by one, each needs room of its own on the chip)
const WAYS_MS = 2; // ms a frame, and a tenth of it: slower than one by one by more than this, twice
const LOOK_PX = 1024; // so many pixels each way, in the middle of what shows, are looked at to see that both ways draw the same
const LOOK_SHADE = 40, LOOK_SHARE = 0.02, LOOK_LEAST = 2000; // of 255; of the model's pixels there; and so many of these at least
const SOFTWARE = /swiftshader|llvmpipe|softpipe|basic render|software/i;

const now = () => performance.now();
const r1 = ( x ) => ( Number.isFinite( x ) ? Math.round( x * 10 ) / 10 : null );

// every view's record on this device: { v: 1, app, views: { id: record } }, or null
export function readTimes( store ) {
  try {
    const t = JSON.parse( store.getItem( TIME_KEY ) || 'null' );
    return t && typeof t === 'object' && t.v === 1 && t.views && typeof t.views === 'object' && ! Array.isArray( t.views ) ? t : null;
  } catch ( e ) { return null; }
}

// The part of the model's pixels that look different in two pictures of it (RGBA, nothing where there is no model), or
// null where there is too little of it to tell. (The two ways reach a point's place by different sums: a pixel at an edge may go
// to either side of it, and a shade may be off by a little.)
export function otherShare( a, b ) {
  const x = new Uint32Array( a.buffer, a.byteOffset, a.length >> 2 ), y = new Uint32Array( b.buffer, b.byteOffset, b.length >> 2 );
  let seen = 0, other = 0;
  for ( let i = 0; i < x.length; i ++ ) {
    if ( ! x[ i ] && ! y[ i ] ) continue;
    seen ++;
    if ( x[ i ] === y[ i ] ) continue;
    for ( let j = i * 4, k = j + 4; j < k; j ++ ) if ( Math.abs( a[ j ] - b[ j ] ) > LOOK_SHADE ) { other ++; break; }
  }
  return seen < LOOK_LEAST ? null : other / seen;
}

// does this device draw the parts better one by one? (found by the timer in this very version)
export function fasterApart( store, version ) {
  try { return !! store && store.getItem( WAYS_KEY ) === ( version || '-' ); } catch ( e ) { return false; }
}

export class StageTimer {

  // id: the view's id; version: the app's; store: localStorage or the like (may be null, may throw);
  // force: time even a browser that draws in software, however long its frames take (the
  // address's selftime=1, for the tests);
  // busy(): the page's own reasons to wait (the note page open, the developer's speed test, ...);
  // onDone( record ): a run ended with a record
  constructor( viewer, { id, version, store, force = false, off = false, busy, onDone } ) {
    this.v = viewer; this.id = id; this.version = version || ''; this.store = store || null;
    this.busy = busy || ( () => false );
    this.onDone = onDone || null; // called when a run ends with a record
    this.slowMs = force ? Infinity : SLOW_MS; // (forced, for the tests: software frames take seconds)
    this.state = 'wait'; // 'wait', 'run', 'done' or 'off'
    this.why = ''; // why it is off, or why the last run stopped
    this.result = null; // this view's record
    this.tries = 0;
    this.frames = 0; // frames drawn by the timing itself (the tests count them)
    this._timer = 0; this._touch = - Infinity; this._down = 0;
    if ( off || ! this.store ) { this._off( off ? 'switched off' : 'no store' ); return; }
    const all = readTimes( this.store );
    const mine = all && all.app === this.version ? all.views[ id ] : null;
    if ( mine && typeof mine === 'object' ) { this.result = mine; this.state = 'done'; return; }
    let gpu = '';
    try { gpu = String( viewer.gpuString() ); } catch ( e ) { /* not revealed */ }
    if ( ! force && SOFTWARE.test( gpu ) ) { this._off( 'software drawing' ); return; }
    if ( this._unfinished() >= 2 ) { this._off( 'ended twice before it was finished' ); return; }
    const touch = () => { this._touch = now(); };
    const opt = { capture: true, passive: true };
    window.addEventListener( 'pointerdown', () => { this._down ++; touch(); }, opt );
    for ( const n of [ 'pointerup', 'pointercancel' ] ) window.addEventListener( n, () => { this._down = Math.max( 0, this._down - 1 ); touch(); }, opt );
    for ( const n of [ 'wheel', 'keydown', 'touchstart', 'touchmove' ] ) window.addEventListener( n, touch, opt );
    // (a lift that never arrives as a pointer event must not leave a finger counted for the rest of the visit)
    for ( const n of [ 'touchend', 'touchcancel' ] ) window.addEventListener( n, ( e ) => { if ( ! e.touches || ! e.touches.length ) this._down = 0; touch(); }, opt );
    window.addEventListener( 'blur', () => { this._down = 0; } );
  }

  // Call when the 3D view comes to rest: the timing begins a moment later if the page is left
  // alone then. If it is not (a tap on a button, a card being read with a finger on it, work
  // still being done), it looks again every second and a half, for three quarters of a minute
  // at most; the next rest starts the looking anew.
  poke() {
    if ( this.state !== 'wait' || this._timer ) return;
    let looks = 0;
    const look = () => {
      this._timer = 0;
      if ( this.state !== 'wait' ) return;
      if ( this.used() || this.waiting() ) { if ( ++ looks < LOOKS ) this._timer = setTimeout( look, QUIET_MS ); return; }
      this._begin();
    };
    this._timer = setTimeout( look, QUIET_MS );
  }

  // the page is in use: something moves, a finger is down or was a moment ago, the page is hidden
  used() {
    const v = this.v;
    try {
      return ! v.level || v.moving || v.testing || v.suspended || !! v.forcedRatio || document.hidden || v.contextLost > v.contextRestored
        || v.renderer.getPixelRatio() !== v.highRatio || this._down > 0 || now() - this._touch < QUIET_MS;
    } catch ( e ) { return true; }
  }
  // the page is busy with work of its own that will end (a model being parsed, the pick trees, what a
  // spread needs made ahead, the lighter lists of corners, the learning of the screen's refresh, whatever the page itself names)
  waiting() {
    const v = this.v;
    try { return ! v.treesReady || !! v._solidsBusy || !! v.ahead?.left.length || !! v._learn?.sampling || !! v._learnBusy?.() || !! v.together?.lighter?.T || !! this.busy(); } catch ( e ) { return true; }
  }

  _off( why ) { this.state = 'off'; this.why = why; }

  // how many runs of this view and version never came to their end
  _unfinished() {
    try {
      const m = /^(.*)\|(\d+)$/.exec( this.store.getItem( RUN_KEY ) || '' );
      return m && m[ 1 ] === this.version + ' ' + this.id ? + m[ 2 ] : 0;
    } catch ( e ) { return 0; }
  }
  _mark( n ) {
    try { if ( n ) this.store.setItem( RUN_KEY, this.version + ' ' + this.id + '|' + n ); else this.store.removeItem( RUN_KEY ); } catch ( e ) { /* private mode */ }
  }

  _begin() {
    if ( ++ this.tries > TRIES ) { this._off( 'the page was never left alone long enough' ); return; }
    this.state = 'run';
    const before = this._unfinished();
    this._mark( before + 1 );
    const R = { page: Infinity, sharp: Infinity, map: Infinity, noink: Infinity, plain: Infinity, small: Infinity };
    const pieces = [ this._wake, this._ways, this._ways, this._sharp, this._stages, this._plain, this._light, this._small ];
    const names = [ 'first frame', 'both ways of drawing', 'both ways of drawing', 'frame', 'stages', 'outlines on the whole screen', 'lighter lists', 'small picture' ];
    let i = 0, looks = 0;
    const end = ( why ) => {
      this._mark( before ); // (this run came to an end of its own: it does not count as unfinished)
      if ( why === 'done' || why === 'slow' ) { this._keep( R, why === 'slow' ); this.state = 'done'; this.why = ''; try { this.onDone?.( this.result ); } catch ( e ) { /* the page's own */ } }
      else { this.state = 'wait'; this.why = why; this.poke(); } // (looks for the next quiet moment)
    };
    const step = () => {
      if ( this.used() ) { end( 'the page was used' ); return; }
      if ( this.waiting() ) { if ( ++ looks < WAITS ) setTimeout( step, WAIT_MS ); else end( 'the page stayed busy' ); return; }
      let go = false;
      try { go = pieces[ i ].call( this, R ); } catch ( e ) { this._restore(); this._mark( before ); this._off( 'failed: ' + ( e && e.message ) ); return; }
      if ( go === 'slow' ) { R.piece = names[ i ]; end( 'slow' ); return; }
      if ( ++ i >= pieces.length ) { end( 'done' ); return; }
      setTimeout( step, GAP_MS );
    };
    step();
  }

  // the finished sharp frame back on the canvas, whatever a piece was doing
  _restore() {
    const v = this.v;
    try {
      v._noInkPass = false;
      if ( this._masked !== undefined ) { v.ink.masked = this._masked; this._masked = undefined; }
      v.setRatioNow( v.highRatio );
      v.renderNow();
    } catch ( e ) { /* the next frame of the view draws it */ }
  }

  _sync() { const gl = this.v.renderer.getContext(); gl.readPixels( 0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, PX ); }
  // one whole frame as the view draws it; returns [ the page's own ms, ms until the chip has finished it ]
  _frame() {
    const t0 = now();
    this.v.renderNow();
    const t1 = now();
    this._sync();
    this.frames ++;
    return [ t1 - t0, now() - t0 ];
  }
  // how many samples of each kind: two, or one on a device where a frame is long
  _n( R ) { return R.sharp > 60 ? 1 : 2; }
  // a frame over the limit: 'slow' (and the frame's time is noted), else true
  _late( R, ms ) { if ( ms > this.slowMs ) { R.late = ms; return 'slow'; } return true; }

  // 0. a first frame to wake the chip, and to see that this device can be timed at all
  _wake( R ) {
    this._sync();
    R.first = this._frame()[ 1 ];
    return this.v.together?.table ? true : this._late( R, R.first ); // (too slow because the parts are drawn together? The next piece tells)
  }

  // 1. The parts drawn together against each on its own, with some of them (one here and one there of the whole row). It has
  // to be the same picture, and one by one must not be faster; where either is not so, twice, one by one is how this device
  // draws from now on.
  _ways( R ) {
    const v = this.v, tog = v.together;
    if ( ! tog?.table || R.ways && ! R.against ) return true;
    const all = [ ...v.parts.values() ].filter( ( p ) => p.mesh && p.mesh.visible ), every = Math.max( 1, all.length / WAYS_PARTS );
    const few = new Set( Array.from( { length: Math.min( all.length, WAYS_PARTS ) }, ( _, i ) => all[ Math.floor( i * every ) ] ) );
    const rest = all.filter( ( p ) => ! few.has( p ) ).flatMap( ( p ) => [ p.mesh, p.hullMesh ] ).filter( ( m ) => m.visible );
    const best = [ Infinity, Infinity ], page = [ Infinity, Infinity ], seen = [], t0 = now();
    this._sync();
    try {
      for ( const m of rest ) m.visible = false;
      for ( let i = 0; i < 3; i ++ ) {
        const f = [ 0, 1 ].map( ( k ) => { tog.off = k === 1; const ms = this._frame(); seen[ k ] = this._read( seen[ k ] ); return ms; } );
        // (the first two frames also bring what each way needs to the chip: they count only when there is no time for more)
        const more = f[ 0 ][ 1 ] + f[ 1 ][ 1 ] < SLOW_MS && now() - t0 < SLOW_MS * 3;
        if ( i || ! more ) for ( const k of [ 0, 1 ] ) { best[ k ] = Math.min( best[ k ], f[ k ][ 1 ] ); page[ k ] = Math.min( page[ k ], f[ k ][ 0 ] ); }
        if ( ! more ) break;
      }
    } finally { tog.off = false; for ( const m of rest ) m.visible = true; this._restore(); this.frames ++; }
    R.ways = [ ...best, ...page ];
    R.other = otherShare( ...seen );
    const why = R.other > LOOK_SHARE ? 'another picture on this device' : best[ 0 ] > best[ 1 ] * 1.1 + WAYS_MS ? 'slower on this device' : '';
    if ( why ) {
      R.against = ( R.against || 0 ) + 1;
      if ( R.against < 2 ) return true; // (once more)
      tog.leave( why );
      try { this.store.setItem( WAYS_KEY, this.version || '-' ); } catch ( e ) { /* private mode: for this visit */ }
      R.first = this._frame()[ 1 ];
    } else R.against = 0;
    return this._late( R, R.first );
  }
  // the pixels in the middle of what shows, as the chip has drawn them
  _read( to ) {
    const v = this.v, gl = v.renderer.getContext(), W = gl.drawingBufferWidth, H = gl.drawingBufferHeight, w = Math.min( W, LOOK_PX ), h = Math.min( H, LOOK_PX ), q = W / v.width, i = v.insets;
    const at = ( middle, size, whole ) => Math.round( Math.max( 0, Math.min( whole - size, middle * q - size / 2 ) ) );
    to ||= new Uint8Array( w * h * 4 );
    gl.readPixels( at( ( i.left + v.width - i.right ) / 2, w, W ), at( ( i.bottom + v.height - i.top ) / 2, h, H ), w, h, gl.RGBA, gl.UNSIGNED_BYTE, to );
    return to;
  }

  // 2. the frame as it is drawn at rest, twice
  _sharp( R ) {
    this._sync();
    for ( let i = 0; i < 2; i ++ ) {
      const f = this._frame();
      if ( this._late( R, f[ 1 ] ) === 'slow' ) return 'slow';
      R.page = Math.min( R.page, f[ 0 ] ); R.sharp = Math.min( R.sharp, f[ 1 ] );
    }
    return true;
  }

  // 3. its stages: the outlines' map of the parts alone, then the frame without the outlines' pass
  _stages( R ) {
    const v = this.v, ink = v.ink;
    if ( ! ink.active ) { R.map = 0; R.noink = R.sharp; return true; }
    this._sync();
    try {
      for ( let i = 0; i < this._n( R ); i ++ ) {
        const t0 = now();
        v.mapNow();
        v.renderer.readRenderTargetPixels( ink.target, 0, 0, 1, 1, PX );
        R.map = Math.min( R.map, now() - t0 );
      }
      v._noInkPass = true; // (Viewer.renderNow: the frame without the outlines' pass)
      for ( let i = 0; i < this._n( R ); i ++ ) R.noink = Math.min( R.noink, this._frame()[ 1 ] );
    } finally { this._restore(); this.frames ++; }
    return this._late( R, R.noink );
  }

  // 4. the frame with the outlines' pass on the whole screen, as it was drawn before the pass
  // was kept to the squares a line can reach (js/ink-mask.js): what that saves on this device
  _plain( R ) {
    const v = this.v, ink = v.ink;
    if ( ! ink.active || ! ink.masked ) { R.plain = null; return true; }
    this._sync();
    this._masked = ink.masked;
    try {
      ink.masked = false;
      this._frame(); // (the first one makes the switch)
      for ( let i = 0; i < this._n( R ); i ++ ) R.plain = Math.min( R.plain, this._frame()[ 1 ] );
    } finally { this._restore(); this.frames ++; }
    return this._late( R, R.plain );
  }

  // 5. the same frame from the lighter lists (js/lighter.js), as a slow turn draws it: what fewer triangles save on this
  // device. (The lists are there by now: waiting() below.)
  _light( R ) {
    const tog = this.v.together;
    if ( ! tog?.table?.light ) return true;
    this._sync();
    const best = [ Infinity, Infinity ], part = [ 1, 1 ];
    try {
      for ( let i = 0; i <= this._n( R ); i ++ ) for ( const k of [ 0, 1 ] ) {
        tog.onTheMove = k === 1;
        const ms = this._frame()[ 1 ];
        if ( i ) best[ k ] = Math.min( best[ k ], ms ); // (the first of each brings its lists to the chip)
        part[ k ] = tog.last.drawn;
      }
    } finally { tog.onTheMove = false; this._restore(); this.frames ++; }
    R.light = [ best[ 1 ], best[ 0 ], Math.round( 100 * part[ 1 ] / Math.max( 1, part[ 0 ] ) ) ];
    return true;
  }

  // 6. the small moving picture (1 CSS px a pixel), and what the change of size costs on the way there
  // and back (with own=0 in the address: what re-making the canvas costs)
  _small( R ) {
    const v = this.v, base = Math.min( window.devicePixelRatio || 1, 1 ), hi = v.highRatio;
    if ( hi <= base ) { R.small = null; return true; }
    this._sync();
    try {
      let t0 = now();
      v.setRatioNow( base );
      this._frame();
      R.down = now() - t0;
      for ( let i = 0; i < this._n( R ); i ++ ) R.small = Math.min( R.small, this._frame()[ 1 ] );
      t0 = now();
      v.setRatioNow( hi );
      this._frame();
      R.up = now() - t0;
    } finally { if ( v.renderer.getPixelRatio() !== hi ) { this._restore(); this.frames ++; } }
    return true;
  }

  // the record of this view, kept on the device
  _keep( R, slow ) {
    const v = this.v, fin = ( x ) => ( Number.isFinite( x ) ? x : null );
    const rec = { at: new Date().toISOString().slice( 0, 16 ), level: v.level, parts: v.shownCount?.() ?? null, triangles: v.lastInfo.triangles, calls: v.lastInfo.calls,
      canvas: v.renderer.domElement.width + 'x' + v.renderer.domElement.height, refresh: r1( v.fpsMeter.refresh ), learned: !! v.fpsMeter.learned };
    // (stopped at a frame over the limit: which piece it was, that frame's time, and below what was timed before it)
    if ( slow ) { rec.slow = true; rec.piece = R.piece || ''; rec.late = r1( R.late ); rec.first = r1( R.first ); }
    const sharp = fin( R.sharp ), noink = fin( R.noink ), map = fin( R.map ), plain = fin( R.plain ), small = fin( R.small );
    Object.assign( rec, {
      page: r1( R.page ), frame: r1( sharp ),
      map: r1( map ), model: noink !== null && map !== null ? r1( Math.max( 0, noink - map ) ) : null,
      ink: noink !== null && sharp !== null ? r1( Math.max( 0, sharp - noink ) ) : null,
      inkWhole: plain !== null && noink !== null ? r1( Math.max( 0, plain - noink ) ) : null,
      small: r1( small ),
      remade: Number.isFinite( R.down ) && Number.isFinite( R.up ) && small !== null && sharp !== null ? [ r1( Math.max( 0, R.down - small ) ), r1( Math.max( 0, R.up - sharp ) ) ] : null,
      // (some sixty parts drawn together and one by one: the finished frames, then the page's own work in them; and how many
      // in a hundred of the model's pixels the two draw differently)
      // (from the lighter lists, from the full ones, and the triangles that are left, in a hundred)
      light: R.light ? [ r1( R.light[ 0 ] ), r1( R.light[ 1 ] ), R.light[ 2 ] ] : null,
      ways: R.ways ? R.ways.map( r1 ) : null, other: Number.isFinite( R.other ) ? Math.round( R.other * 1e4 ) / 100 : null,
    } );
    if ( v.together && ! v.together.table ) rec.apart = true; // (the parts are drawn one by one here)
    this.result = rec;
    try {
      let all = readTimes( this.store );
      if ( ! all || all.app !== this.version ) all = { v: 1, app: this.version, views: {} };
      all.views[ this.id ] = rec;
      const ids = Object.keys( all.views );
      if ( ids.length > MAX_VIEWS ) {
        ids.sort( ( a, b ) => String( all.views[ a ]?.at ).localeCompare( String( all.views[ b ]?.at ) ) );
        for ( const k of ids.slice( 0, ids.length - MAX_VIEWS ) ) delete all.views[ k ];
      }
      this.store.setItem( TIME_KEY, JSON.stringify( all ) );
    } catch ( e ) { /* private mode: the numbers last for this visit */ }
  }
}

// one record as a line for the developer's panel
export function timeLine( r ) {
  if ( ! r ) return '-';
  const ms = ( x ) => ( Number.isFinite( x ) ? x.toFixed( 1 ) : '-' );
  if ( r.slow && ! Number.isFinite( r.frame ) ) return `too slow to time (a finished frame took ${ ms( r.late ?? r.first ) } ms), ${ r.at }`;
  return ( r.slow ? `stopped at a frame of ${ ms( r.late ) } ms (${ r.piece }); before it: ` : '' ) + `frame ${ ms( r.frame ) } ms finished (the page's own work ${ ms( r.page ) }; model ${ ms( r.model ) }, outlines' map ${ ms( r.map ) }, outlines' pass ${ ms( r.ink ) }`
    + ( r.inkWhole !== null && r.inkWhole !== undefined ? `, on the whole screen ${ ms( r.inkWhole ) }` : '' ) + ')'
    + ( r.ways ? `; ${ WAYS_PARTS } parts drawn together ${ ms( r.ways[ 0 ] ) } ms (the page ${ ms( r.ways[ 2 ] ) }), one by one ${ ms( r.ways[ 1 ] ) } (${ ms( r.ways[ 3 ] ) })${ Number.isFinite( r.other ) ? `, ${ r.other } % of the pixels differ` : '' }` : '' ) + ( r.apart ? '; drawn one by one here' : '' )
    + ( r.light ? `; with ${ r.light[ 2 ] } % of the triangles ${ ms( r.light[ 0 ] ) } ms, with all ${ ms( r.light[ 1 ] ) }` : '' )
    + ( r.small !== null && r.small !== undefined ? `; at the small moving size ${ ms( r.small ) } ms; the change to it and back ${ r.remade ? ms( r.remade[ 0 ] ) + ' and ' + ms( r.remade[ 1 ] ) : '-' } ms` : '' )
    + `; ${ r.canvas }, ${ r.level }, ${ r.parts } parts, ${ r.calls } draws, screen ${ ms( r.refresh ) } ms${ r.learned ? '' : ' (not learned)' }, ${ r.at }`;
}
