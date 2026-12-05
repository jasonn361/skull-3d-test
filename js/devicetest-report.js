// Device test: the result screen, the plain-text report (always English) and the demo data.
// Every text the learner reads comes from the one table in test.html (window.__dt.t); text goes
// into the page with textContent only.
const DT = window.__dt;
const t = ( k, v ) => DT.t( k, v );
const $ = ( id ) => document.getElementById( id );

// ---- numbers -------------------------------------------------------------------------------
const NB = ' '; // narrow no-break space: 71 594 reads the same in Vietnamese and English
const isNum = ( x ) => typeof x === 'number' && Number.isFinite( x );
export const r0 = ( x ) => ( isNum( x ) ? Math.round( x ) : null );
export const r1 = ( x ) => ( isNum( x ) ? Math.round( x * 10 ) / 10 : null );
export const r2 = ( x ) => ( isNum( x ) ? Math.round( x * 100 ) / 100 : null );
const thousands = ( n ) => ( isNum( n ) ? String( Math.round( n ) ).replace( /\B(?=(\d{3})+(?!\d))/g, NB ) : '?' );
const ms = ( x ) => ( ! isNum( x ) ? '?' : x < 100 ? r1( x ) + NB + 'ms' : Math.round( x ) + NB + 'ms' );
const sec = ( x ) => ( isNum( x ) ? ( x / 1000 ).toFixed( x < 10000 ? 2 : 1 ) + NB + 's' : '?' );
const cellMs = ( x ) => ( ! isNum( x ) ? '–' : x < 100 ? x.toFixed( 1 ) : String( Math.round( x ) ) );
// frame rates (headline, the line under it, the table, the RESULT line): whole numbers; one
// decimal below 10, from 27.5 to under 31 (the Usable line at 28.5, and 30) and within 1 of the
// Smooth line (50), so that the shown figure never sits on the wrong side of a line; "< 0.1"
// below 0.1
export const fpsText = ( x ) => ( ! isNum( x ) ? '–' : x < 0.1 ? '< 0.1'
  : ( x < 10 || ( x >= 27.5 && x < 31 ) || Math.abs( x - 50 ) < 1 ) ? x.toFixed( 1 ) : String( Math.round( x ) ) );
const cellFps = fpsText;

// ---- the rows of the table, in this order ----------------------------------------------------
export const ROWS = [
  { code: 'L', unit: 'low', label: 'row_low' },
  { code: 'M', unit: 'speedM', label: 'row_medium', isDefault: true },
  { code: 'M0', unit: 'speedM0', label: 'row_medium_no' },
  { code: 'F', unit: 'full', label: 'row_full' },
  { code: '2x', unit: 'stress2', label: 'row_stress', n: 2 },
  { code: '4x', unit: 'stress4', label: 'row_stress', n: 4 },
  { code: '8x', unit: 'stress8', label: 'row_stress', n: 8 },
];
// a run of this result, or (marked) one the stopped run before it had measured
function runOf( R, id ) {
  const own = ( R.runs || [] ).find( ( r ) => r.id === id );
  if ( own ) return { run: own, prev: false };
  const p = R.previous && ( R.previous.runs || [] ).find( ( r ) => r.id === id );
  return p ? { run: p, prev: true } : { run: null, prev: false };
}

// ---- headline --------------------------------------------------------------------------------
// The class lines. Usable means "holds 30 frames per second". On a screen that refreshes 60
// times a second, a device that needs between one and two refresh periods per frame is shown at
// 30.0 at most (every frame takes two periods), and every late frame pulls its figure a little
// under that; so the Usable line is drawn at 30 minus 5 percent. A figure from there to under 30
// is marked (edge) and explained, unless the 30 fps hint is shown; the figure itself is always
// shown as measured.
export const SMOOTH_FROM = 50, USABLE_FROM = 28.5;

// Based on the default run (Medium, outlines on), its MOVING phase: in the app every animated
// frame (turning, zooming, flying to a part) is drawn at the low pixel ratio; the high ratio is
// used only for one sharp still frame after the motion stops (js/viewer.js). The resting phase
// (turning at the high ratio) is reported beside it, with its ratio.
// Without a Medium run of its own, the result says why before it falls back to an older figure:
// Medium ran out of its time limit (slow), or the page closed while Medium was loading or being
// measured (in this stored, unfinished run, or in the run before this one). An older Medium
// figure must not become the headline when the page closed at Medium after it was taken.
export function classify( R ) {
  const own = ( R.runs || [] ).some( ( r ) => r.id === 'M' );
  if ( ! own ) {
    const uM = unitRec( R, 'speedM' );
    if ( uM && uM.status === 'timeout' ) return { cls: 'slow', approx: true, why: 'timeout', limit: isNum( uM.limit ) ? Math.round( uM.limit ) : null };
    const unfinished = ( R.status === 'running' || R.status === 'stopped' ) && R.stoppedReason !== 'hidden';
    if ( unfinished && ( R.stoppedAt === 'speedM' || ( R.stoppedAt === 'loadMedium' && R.stoppedPhase !== 'download' ) ) ) return { cls: 'stop', at: R.stoppedAt, now: true };
    const ps = R.previousStop;
    if ( ps && ps.reason !== 'hidden' && ( ps.unit === 'speedM' || ps.unit === 'loadMedium' ) ) {
      const u = unitRec( R, ps.unit );
      if ( u && u.status === 'skipped' && u.why === 'after-stop' ) return { cls: 'stop', at: ps.unit };
    }
  }
  const { run: m, prev } = runOf( R, 'M' );
  const from = prev ? 'previous' : '';
  if ( ! m ) return { cls: 'nm', why: R.contextLostSkip ? 'lost' : 'missing' };
  if ( m.contextLost ) return { cls: 'nm', why: 'lost', from };
  const mv = m.phases[ 0 ], rest = m.phases[ 1 ];
  if ( mv.why === 'no-model' ) return { cls: 'nm', why: 'missing', from };
  if ( ! mv.valid ) {
    // a device too slow to finish a frame in 10 s: slow, with an upper bound
    if ( mv.slowSuspect && isNum( mv.probeMs ) ) return { cls: 'slow', approx: true, fps: Math.max( 1, Math.ceil( 1000 / mv.probeMs ) ), from };
    return { cls: 'nm', why: mv.why === 'hidden' ? 'hidden' : mv.why === 'virtual-clock' ? 'virtual' : 'stalled', from };
  }
  // the stored figure itself is compared with the lines (not a rounded one)
  const v = mv.fps;
  // a 30 fps cap holds every phase at 30: at least one lighter run (no outlines, Low) must sit
  // there too, and so must the animation frames with nothing drawn
  const lighter = [ 'M0', 'L' ].map( ( id ) => runOf( R, id ).run ).filter( ( r ) => r && r.valid && r.phases[ 0 ].valid );
  const capped = !! m.capped30 && rafCapped( R.env ) && lighter.length >= 1 && lighter.every( ( r ) => looksCapped( r.phases[ 0 ] ) );
  return {
    cls: v >= SMOOTH_FROM ? 'smooth' : v >= USABLE_FROM ? 'usable' : 'slow', edge: v >= USABLE_FROM && v < 30, fps: v, exact: v, avg: mv.avgFps ?? null, cut: mv.cut || [], from,
    restFps: rest && rest.valid ? rest.fps : null, ratios: [ mv.ratio, rest ? rest.ratio : null ], capped,
  };
}

// The bare animation-frame rate of step a (nothing drawn) sits at about 30 per second: the
// display or the browser itself is capped (Low Power Mode, energy saving, a 30 Hz screen).
export function rafCapped( env ) {
  const r = env && env.raf;
  return !! r && isNum( r.medianMs ) && r.medianMs >= 31 && r.medianMs <= 35.5;
}

// A phase that sits at 30 frames per second with almost no variation while the CPU time per
// frame is small: probably an animation-frame cap (Low Power Mode on an iPad, energy saving on a
// laptop). Applied to the moving phase of each run; the headline also needs the lighter runs.
export function looksCapped( p ) {
  return !! p && p.valid && p.fps >= 27.5 && p.fps <= 31.5 && p.median >= 31 && p.median <= 35.5 && p.p95 <= 37.5 && isNum( p.renderMs ) && p.renderMs < 8;
}

// ---- the result screen -----------------------------------------------------------------------
let shown = null; // the result now on screen (re-drawn when the language changes)
let hooked = false;

export function renderResult( R ) {
  shown = R;
  if ( ! hooked ) { hooked = true; DT.langHooks.push( () => { if ( shown && DT.screen === 'result' ) draw( shown ); } ); }
  $( 'stage' ).hidden = true;
  draw( R );
  DT.show( 'result' );
  wireButtons();
  wirePen();
}

function draw( R ) {
  $( 'res-demo' ).hidden = ! R.demo;
  const h = classify( R );
  R.headline = h;
  const head = $( 'res-head' );
  head.className = 'cls-' + h.cls;
  const cls = t( 'cls_' + h.cls );
  head.textContent = h.cls === 'nm' ? t( 'head_nm' ) : h.cls === 'stop' ? t( 'head_stop_' + h.at )
    : h.approx ? ( h.why === 'timeout' ? t( 'head_timeout', { cls, s: h.limit ?? '?' } ) : t( 'head_under', { cls, fps: h.fps } ) )
    : t( 'head_fps', { cls, fps: fpsText( h.fps ) } );
  const env = R.env || DT.basicEnv();
  // the two phases of the headline run, each with its pixel ratio
  const sub = $( 'res-sub' );
  sub.hidden = h.cls === 'nm' || h.cls === 'stop' || !! h.approx;
  sub.textContent = sub.hidden ? '' : t( 'head_sub', { lo: h.ratios[ 0 ], a: fpsText( h.fps ), hi: h.ratios[ 1 ] ?? '?', b: fpsText( h.restFps ) } );
  const notes = [];
  if ( h.cls === 'nm' ) notes.push( t( { missing: 'note_missing', lost: 'note_lost' }[ h.why ] || 'note_nm' ) );
  else if ( h.cls === 'stop' ) { if ( ! h.now ) notes.push( t( 'note_stop' ) ); } // the stored unfinished result gets note_partial below
  else notes.push( t( 'note_' + h.cls ) );
  // not beside the 30 fps hint, which already explains a figure at 30
  if ( h.edge && ! h.capped ) notes.push( t( 'note_edge30' ) );
  if ( h.from === 'previous' ) notes.push( t( 'note_from_previous' ) );
  if ( h.cls !== 'nm' && h.cls !== 'stop' && R.contextLostSkip ) notes.push( t( 'note_lost_later' ) );
  if ( R.status === 'interrupted' ) notes.push( t( 'note_interrupted' ) );
  if ( R.status === 'running' || R.status === 'stopped' ) notes.push( t( 'note_partial', { step: DT.unitLabel( R.stoppedAt || '?' ) } ) );
  const skipped = ( R.plan && R.plan.skip ) || [];
  // a run that follows a stop which was more than a hidden page: say so on the screenshot too
  // (not when the headline already says it)
  if ( h.cls !== 'stop' && R.previousStop && R.previousStop.unit && R.previousStop.reason !== 'hidden' ) notes.push( t( 'note_prev_stop', { step: DT.unitLabel( R.previousStop.unit ) } ) );
  if ( skipped.length ) notes.push( t( 'note_skipped', { list: skipped.map( ( id ) => DT.unitLabel( id ) ).join( ', ' ) } ) );
  $( 'res-note' ).textContent = notes.join( ' ' );
  const hint = $( 'res-hint' );
  hint.hidden = ! h.capped;
  hint.textContent = h.capped ? t( env.device === 'iPad' || env.device === 'iPhone' ? 'hint_lowpower' : 'hint_power_pc' ) : '';

  drawTable( R, env );
  $( 'res-legend' ).textContent = t( 'legend', { lo: env.ratios ? env.ratios.low : 1, hi: env.ratios ? env.ratios.high : 2 } );
  drawLoads( R );
  $( 'res-device' ).textContent = DT.deviceLine( env, env.gpu ) + ( env.software ? ' (software)' : '' );
  drawChecks( R );
  $( 'res-meta' ).textContent = t( 'meta_line', { v: R.page, d: DT.utcStamp( new Date( R.startedUtc ) ), s: R.totalSec ?? '?' } ) + ( R.quick ? ' · quick' : '' );
  $( 'res-send-hint' ).textContent = DT.sendHint( env );
  $( 'res-share' ).hidden = ! DT.canShare();
}

function unitRec( R, id ) { return ( R.units || [] ).find( ( u ) => u.id === id ); }

function drawTable( R, env ) {
  const wrap = $( 'res-table-wrap' );
  wrap.textContent = '';
  const table = document.createElement( 'table' );
  table.className = 'runs';
  const thead = table.createTHead().insertRow();
  const pair = '×' + ( env.ratios ? env.ratios.low : 1 ) + ' / ×' + ( env.ratios ? env.ratios.high : 2 );
  for ( const k of [ 'th_run', 'th_tris', 'th_fps', 'th_p95', 'th_worst' ] ) {
    const th = document.createElement( 'th' );
    th.append( t( k ) );
    if ( k === 'th_fps' || k === 'th_p95' || k === 'th_worst' ) {
      const s = document.createElement( 'span' );
      s.className = 'sub';
      s.textContent = pair;
      th.append( document.createElement( 'br' ), s );
    }
    thead.appendChild( th );
  }
  const body = table.createTBody();
  for ( const row of ROWS ) {
    const { run, prev } = runOf( R, row.code );
    const u = unitRec( R, row.unit );
    const tr = body.insertRow();
    if ( row.isDefault ) tr.className = 'default';
    const name = tr.insertCell();
    name.className = 'name';
    const code = document.createElement( 'span' );
    code.className = 'code';
    code.textContent = row.code;
    name.append( code, t( row.label, { n: row.n } ) );
    // the step at which the page closed (not only hidden): in the run before this one (this run
    // skipped it), or in this stored, unfinished run. Its row says so even when an older stopped
    // run had measured it (those figures stay in the copied report); a run of its own is drawn.
    const ps = R.previousStop;
    const closed = ( !! ps && ps.reason !== 'hidden' && ps.unit === row.unit && !! u && u.status === 'skipped' && u.why === 'after-stop' ) ||
      ( ( R.status === 'running' || R.status === 'stopped' ) && R.stoppedAt === row.unit && R.stoppedReason !== 'hidden' );
    if ( run && ! ( closed && prev ) ) {
      const flags = [];
      if ( prev ) flags.push( 'flag_prev' );
      if ( run.capped30 ) flags.push( 'flag_capped' );
      if ( run.resized ) flags.push( 'flag_resized' );
      if ( run.contextLost ) flags.push( 'flag_lost' );
      for ( const f of flags ) {
        const s = document.createElement( 'span' );
        s.className = 'flag' + ( f === 'flag_prev' ? ' prev' : '' );
        s.textContent = t( f );
        name.append( s );
      }
      tr.insertCell().textContent = thousands( isNum( run.modelTriangles ) ? run.modelTriangles : run.triangles );
      const [ a, b ] = run.phases;
      if ( run.valid || ( a.valid && ! run.contextLost ) ) {
        tr.insertCell().textContent = cellFps( a.valid ? a.fps : null ) + ' / ' + cellFps( b.valid ? b.fps : null );
        tr.insertCell().textContent = cellMs( a.valid ? a.p95 : null ) + ' / ' + cellMs( b.valid ? b.p95 : null );
        tr.insertCell().textContent = cellMs( a.valid ? a.worst : null ) + ' / ' + cellMs( b.valid ? b.worst : null );
      } else {
        const c = tr.insertCell();
        c.colSpan = 3;
        c.className = 'na' + ( run.contextLost ? ' err' : '' );
        c.textContent = run.contextLost ? t( 'cell_lost' ) : a.slowSuspect && isNum( a.probeMs ) ? t( 'cell_veryslow', { n: Math.max( 1, Math.ceil( 1000 / a.probeMs ) ) } ) : t( 'cell_nm' );
      }
    } else {
      const c = tr.insertCell();
      c.colSpan = 4;
      const st = closed ? 'cell_closed' : ! u ? 'cell_none' : u.status === 'skipped' ? ( { 'too-slow': 'cell_heavy', 'lighter-failed': 'cell_after_fail', 'context-lost': 'cell_lost' }[ u.why ] || 'cell_skipped' )
        : u.status === 'timeout' ? 'cell_timeout' : u.status === 'error' ? 'cell_error' : 'cell_none';
      c.className = 'na' + ( st === 'cell_error' || st === 'cell_timeout' || st === 'cell_lost' || st === 'cell_closed' ? ' err' : '' );
      c.textContent = t( st );
    }
  }
  wrap.appendChild( table );
}

function line( parent, label, text ) {
  const p = document.createElement( 'div' );
  if ( label ) {
    const s = document.createElement( 'span' );
    s.className = 't';
    s.textContent = label + ': ';
    p.appendChild( s );
  }
  p.append( text );
  parent.appendChild( p );
}

const CACHE_TAG = { cache: 'cache', revalidated: '304', unknown: '?' };
function drawLoads( R ) {
  const box = $( 'res-loads' );
  box.textContent = '';
  const title = document.createElement( 'div' );
  title.className = 't';
  title.textContent = t( 'loads_title' );
  box.appendChild( title );
  const loads = Object.assign( {}, R.previous && R.previous.load || {}, R.load || {} );
  for ( const [ lv, code, key ] of [ [ 'low', 'L', 'row_low' ], [ 'medium', 'M', 'row_medium' ], [ 'full', 'F', 'row_full' ] ] ) {
    const L = loads[ lv ];
    if ( ! L ) continue;
    // dl: a network time only: the first fetch when it came over the network, else the second
    // fetch past the cache (unless a cache answered that one too), else "?"
    const net = isNum( L.networkMs ) && L.networkCache !== 'cache' && L.networkCache !== 'revalidated';
    const dl = L.cache === 'network' ? sec( L.downloadMs ) : net ? sec( L.networkMs ) : '?';
    let s = ( L.bytes / 1e6 ).toFixed( 2 ) + NB + 'MB · dl ' + dl + ' · parse ' + ms( L.parseMs );
    if ( L.cache !== 'network' ) s += ' (' + t( 'first_fetch', { tag: CACHE_TAG[ L.cache ] || '?', s: sec( L.downloadMs ) } ) + ')';
    if ( ! ( R.load && R.load[ lv ] ) ) s += ' · ' + t( 'flag_prev' );
    line( box, code + ' ' + t( key ), s );
  }
  if ( R.firstPicture ) {
    // the Medium model did not come over the network in this run: not a cold start, say so
    const mc = R.load && R.load.medium ? R.load.medium.cache : 'network';
    line( box, '', t( 'first_picture', { s: ( R.firstPicture.fromStartMs / 1000 ).toFixed( 1 ) } ) + ( mc !== 'network' ? ' (' + t( 'first_picture_tag', { tag: CACHE_TAG[ mc ] || '?' } ) + ')' : '' ) );
  }
  const S = R.ratioSwitch;
  if ( S && S.applicable && isNum( S.median ) ) line( box, '', t( 'ratio_line', { lo: S.low, hi: S.high, a: ms( S.median ), b: ms( S.worst ) } ) );
  if ( R.picture && R.picture.ok ) line( box, '', t( 'picture_line', { a: ms( R.picture.fetchMs ), b: ms( R.picture.decodeMs ), c: ms( R.picture.drawMs ) } ) );
}

// The pen box result: true = a pen arrived with a real pressure range, false = a pen arrived
// but its pressure never changed, null = no pen was tried.
function penState( P ) {
  if ( ! P || ! ( P.types || [] ).includes( 'pen' ) ) return null;
  return isNum( P.pressureMin ) && isNum( P.pressureMax ) && P.pressureMax > P.pressureMin;
}
// One line of check marks: true = works, false = does not, null = not tested or unknown,
// 'info' = shown grey (a fact, not a pass or fail).
export function checkList( R ) {
  const C = R.checks || {}, F = R.features || {}, X = F.ext || {};
  const v = ( x ) => ( x === true ? true : x === false ? false : null );
  const ok = ( o ) => ( o && typeof o === 'object' ? v( o.ok ) : null );
  const g3 = ( o ) => ( C.contextLost ? null : ok( o ) ); // the 3D checks are unreliable after a lost context
  const st = F.storage || null;
  return [
    [ 'chk_pick', g3( C.pick ) ], [ 'chk_tone', g3( C.tone ) ], [ 'chk_select', g3( C.select ) ], [ 'chk_capture', g3( C.capture ) ],
    [ 'chk_canvas', ok( C.canvas2d ) ], [ 'chk_big', ok( R.canvas4096 ) ],
    [ 'chk_local', v( F.localStorage ) ], [ 'chk_idb', ok( F.indexedDB ) ], [ 'chk_persist', st ? v( st.persistApi ) : null ],
    [ 'chk_offline', 'serviceWorker' in F ? !! ( F.serviceWorker && F.cacheApi ) : null ],
    [ 'chk_share', v( F.shareFiles ) ], [ 'chk_clip', v( F.clipboardImage ) ], [ 'chk_pointer', v( F.pointerEvents ) ],
    [ 'chk_pen', penState( R.pen ) ], [ 'chk_coal', v( F.coalesced ) ],
    [ 'chk_wake', R.wakeLock ? v( R.wakeLock.obtained ) : null ],
    [ 'chk_bitmap', v( F.createImageBitmap ) ], [ 'chk_offscreen', 'offscreenWebgl2' in F ? !! ( F.offscreenCanvas && F.offscreenWebgl2 ) : v( F.offscreenCanvas ) ], [ 'chk_decomp', v( F.decompressionStream ) ],
    [ 'chk_astc', v( X.WEBGL_compressed_texture_astc ) ], [ 'chk_etc', v( X.WEBGL_compressed_texture_etc ) ], [ 'chk_s3tc', v( X.WEBGL_compressed_texture_s3tc ) ],
    [ 'chk_float', v( X.EXT_color_buffer_float ) ], [ 'chk_parallel', v( X.KHR_parallel_shader_compile ) ],
  ];
}

function drawChecks( R ) {
  const ul = $( 'res-checks' );
  ul.textContent = '';
  for ( const [ key, state ] of checkList( R ) ) {
    const li = document.createElement( 'li' );
    li.className = state === true ? 'ok' : state === false ? 'no' : 'unk';
    const m = document.createElement( 'span' );
    m.className = 'm';
    m.textContent = state === true ? '✓' : state === false ? '✗' : '?';
    li.append( m, t( key ) );
    // the English technical name beside a Vietnamese label: the screenshot is read in English too
    const en = DT.tIn( 'en', key );
    if ( DT.lang() !== 'en' && en !== t( key ) ) {
      const s = document.createElement( 'span' );
      s.className = 'en';
      s.textContent = en;
      li.append( s );
    }
    if ( key === 'chk_pen' && state !== null && R.pen ) li.append( ' ' + R.pen.pressureMin + '–' + R.pen.pressureMax );
    ul.appendChild( li );
  }
}

let wired = false;
function wireButtons() {
  if ( wired ) return;
  wired = true;
  $( 'res-copy' ).addEventListener( 'click', () => DT.copy( buildReport( shown ), 'res-status', 'res-report' ) );
  $( 'res-share' ).addEventListener( 'click', () => DT.share( buildReport( shown ), 'res-status' ) );
  $( 'res-again' ).addEventListener( 'click', () => {
    if ( ! shown || shown.demo ) return;
    // after a stop: back to the choice between a safe and a full new run
    if ( DT.stoppedMarker && ( shown.status === 'running' || shown.status === 'stopped' ) ) { DT.show( 'stopped' ); return; }
    DT.again( DT.fullPlan() );
  } );
}

// ---- the optional pen box --------------------------------------------------------------------
let penWired = false;
function wirePen() {
  if ( penWired ) return;
  penWired = true;
  const pad = $( 'pen-pad' ), wrap = $( 'pen-wrap' ), dl = $( 'pen-facts' );
  const ctx = pad.getContext( '2d' );
  const coalescedApi = 'PointerEvent' in window && 'getCoalescedEvents' in PointerEvent.prototype;
  let st = null, active = null, last = null, frame = 0;
  const reset = () => {
    st = { types: [], pressureMin: null, pressureMax: null, tiltSeen: false, moves: 0, coalesced: 0, strokes: 0, firstT: 0, lastT: 0 };
    const r = wrap.getBoundingClientRect(), d = window.devicePixelRatio || 1;
    pad.width = Math.max( 1, Math.round( r.width * d ) );
    pad.height = Math.max( 1, Math.round( r.height * d ) );
    ctx.setTransform( d, 0, 0, d, 0, 0 );
    ctx.lineCap = 'round';
    ctx.strokeStyle = '#FFD23F';
    show();
  };
  const summary = () => {
    const dur = ( st.lastT - st.firstT ) / 1000;
    return {
      types: st.types.slice(), strokes: st.strokes, pressureMin: r2( st.pressureMin ), pressureMax: r2( st.pressureMax ), tiltSeen: st.tiltSeen,
      eventsPerSec: dur > 0.2 ? r0( st.moves / dur ) : null, coalescedPerSec: dur > 0.2 && coalescedApi ? r0( st.coalesced / dur ) : null, coalescedApi,
    };
  };
  const show = () => {
    frame = 0;
    dl.textContent = '';
    const s = summary();
    const rows = [
      [ 'pen_type', s.types.length ? s.types.join( ', ' ) : t( 'pen_none' ) ],
      [ 'pen_pressure', s.pressureMax === null ? t( 'pen_none' ) : s.pressureMin + ' – ' + s.pressureMax ],
      [ 'pen_tilt', st.strokes ? t( s.tiltSeen ? 'pen_seen' : 'pen_notseen' ) : t( 'pen_none' ) ],
      [ 'pen_rate', s.eventsPerSec === null ? t( 'pen_none' ) : String( s.eventsPerSec ) ],
      [ 'pen_coalesced', ( coalescedApi ? t( 'yes' ) : t( 'no' ) ) + ( s.coalescedPerSec !== null ? ' · ' + s.coalescedPerSec + '/s' : '' ) ],
    ];
    for ( const [ k, v ] of rows ) {
      const dt = document.createElement( 'dt' ), dd = document.createElement( 'dd' );
      dt.textContent = t( k );
      dd.textContent = v;
      dl.append( dt, dd );
    }
  };
  const note = ( e ) => {
    if ( ! st.types.includes( e.pointerType ) ) st.types.push( e.pointerType );
    if ( e.buttons && e.pressure > 0 ) {
      st.pressureMin = st.pressureMin === null ? e.pressure : Math.min( st.pressureMin, e.pressure );
      st.pressureMax = st.pressureMax === null ? e.pressure : Math.max( st.pressureMax, e.pressure );
    }
    if ( e.tiltX || e.tiltY ) st.tiltSeen = true;
  };
  const pos = ( e ) => { const r = pad.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  pad.addEventListener( 'pointerdown', ( e ) => {
    e.preventDefault();
    if ( pad.width < 2 ) reset();
    try { pad.setPointerCapture( e.pointerId ); } catch ( err ) { /* synthetic pointer */ }
    active = e.pointerId;
    last = pos( e );
    st.strokes ++;
    if ( ! st.firstT ) st.firstT = e.timeStamp;
    note( e );
  } );
  pad.addEventListener( 'pointermove', ( e ) => {
    if ( e.pointerId !== active ) return;
    const list = coalescedApi && e.getCoalescedEvents ? e.getCoalescedEvents() : [];
    st.moves ++;
    st.coalesced += list.length || 1;
    st.lastT = e.timeStamp;
    for ( const c of ( list.length ? list : [ e ] ) ) {
      note( c );
      const p = pos( c );
      ctx.lineWidth = 1 + 7 * ( c.pressure || 0.5 );
      ctx.beginPath();
      ctx.moveTo( last.x, last.y );
      ctx.lineTo( p.x, p.y );
      ctx.stroke();
      last = p;
    }
    if ( ! frame ) frame = requestAnimationFrame( show );
  } );
  const end = ( e ) => {
    if ( e.pointerId !== active ) return;
    active = null;
    show();
    if ( shown ) {
      shown.pen = summary();
      if ( ! shown.demo && shown.status !== 'running' ) DT.store.set( 'devtest.result', shown );
      drawChecks( shown ); // the pen mark in the check line (on the screenshot) follows the stroke
    }
  };
  pad.addEventListener( 'pointerup', end );
  pad.addEventListener( 'pointercancel', end );
  $( 'pen-clear' ).addEventListener( 'click', () => { reset(); if ( shown ) { shown.pen = null; drawChecks( shown ); } } );
  DT.langHooks.push( show );
  reset();
  window.addEventListener( 'resize', () => { if ( ! st.strokes ) reset(); } );
}

// ---- the plain-text report (English, for the owner); ends with one line of compact JSON ----------
const f1 = ( x ) => ( isNum( x ) ? x.toFixed( 1 ) : '-' );
const yn = ( x ) => ( x === true ? 'yes' : x === false ? 'no' : 'unknown' );
const CACHE_WORD = { cache: 'the browser cache', revalidated: 'the browser cache after a revalidation (HTTP 304)', network: 'the network', unknown: 'unknown (not told by the browser)' };

function runLines( L, run, label, prefix ) {
  const tri = isNum( run.modelTriangles ) ? run.modelTriangles + ' model triangles (' + ( run.triangles ?? '?' ) + ' drawn per frame' + ( run.outlines ? ', outline passes included)' : ', no outlines)' ) : ( run.triangles ?? '?' ) + ' triangles drawn';
  L.push( prefix + label + ': ' + tri + ', ' + ( run.calls ?? '?' ) + ' draw calls, canvas ' + run.canvas + ( run.contextLost ? ' - 3D CONTEXT LOST: NOT MEASURED' : run.valid ? '' : ' - NOT FULLY MEASURED (see phases)' ) +
    ( run.resized ? ' - window resized or rotated during this run' : '' ) + ( run.capped30 ? ' - possibly capped at 30 (moving phase)' : '' ) );
  for ( const p of run.phases ) {
    let s;
    if ( p.valid ) s = f1( p.fps ) + ' fps (average ' + f1( p.avgFps ) + ' fps' + ( p.cut && p.cut.length ? '; left out: ' + p.cut.map( f1 ).join( ', ' ) + ' ms' : '' ) + '), median ' + f1( p.median ) + ', p95 ' + f1( p.p95 ) + ', worst ' + f1( p.worst ) + ' ms, render ' + ( isNum( p.renderMs ) ? p.renderMs.toFixed( 2 ) : '-' ) + ' ms, ' + p.frames + ' frames' +
      ( p.lateFrames ? ', ' + p.lateFrames + ' frames over 250 ms (a finished frame took ' + f1( p.probeMs ) + ' ms)' : '' );
    else if ( p.why === 'context-lost' ) s = 'NOT MEASURED (the 3D context was lost)';
    else if ( p.why === 'no-model' ) s = 'NOT MEASURED (no model was on screen)';
    else if ( p.slowSuspect ) s = 'VERY SLOW: no animation frame for ' + ( p.probeMs >= 3333 ? Math.round( 3 * p.probeMs / 1000 ) : 10 ) + ' s while one finished frame took ' + f1( p.probeMs ) + ' ms (under ' + Math.max( 1, Math.ceil( 1000 / p.probeMs ) ) + ' fps)';
    else s = 'NOT MEASURED (' + ( { hidden: 'the page was hidden', 'virtual-clock': 'virtual clock of a test browser', stalled: 'animation frames stopped for over 1 s while a finished frame took only ' + f1( p.probeMs ) + ' ms' }[ p.why ] || 'animation frames stalled' ) + '; numbers withheld)';
    L.push( prefix + '      ' + ( p.name + '       ' ).slice( 0, 8 ) + ( isNum( p.sec ) ? p.sec + ' s, ' : '' ) + 'ratio ' + p.ratio + ': ' + s +
      ( p.warmFrames ? ' [warm-up ' + p.warmFrames + ' frames, ' + p.warmMs + ' ms' + ( p.warmStalls ? ', ' + p.warmStalls + ' late' : '' ) + ']' : '' ) );
  }
}
// The second fetch (past the cache) has its own encoding, transfer size and protocol; if a cache
// answered that one too, its time is not a network time and the line says so.
function loadLine( lv, x, prefix ) {
  const again = x.networkCache === 'cache' || x.networkCache === 'revalidated';
  const second = '(first byte ' + ( r0( x.networkTtfbMs ) ?? '?' ) + ' ms; encoding ' + ( x.networkEncoding || 'none' ) + ', transfer ' + ( x.networkTransferSize ?? '?' ) + ' bytes, protocol ' + ( x.networkProtocol || '?' ) + ')';
  return prefix + lv + ': ' + ( x.bytes / 1e6 ).toFixed( 2 ) + ' MB, download ' + r0( x.downloadMs ) + ' ms (first byte ' + r0( x.ttfbMs ) + ' ms) from ' + ( CACHE_WORD[ x.cache ] || x.cache ) +
    ( isNum( x.networkMs ) ? ( again ? '; fetched again past the cache: ' + r0( x.networkMs ) + ' ms ' + second + ' - THIS SECOND FETCH WAS ALSO ANSWERED FROM ' + CACHE_WORD[ x.networkCache ].toUpperCase() + ': NOT A NETWORK TIME'
      : '; NETWORK download (fetched again past the cache) ' + r0( x.networkMs ) + ' ms ' + second ) : x.networkError ? '; network re-fetch failed: ' + x.networkError : '' ) +
    ', parse ' + r0( x.parseMs ) + ' ms, first frame ' + ( r0( x.firstRenderMs ) ?? '-' ) + ' ms, pick trees ' + ( r0( x.treeMs ) ?? '-' ) + ' ms; ' +
    'first fetch: encoding ' + ( x.encoding || 'none' ) + ', transfer ' + ( x.transferSize ?? '?' ) + ' bytes, protocol ' + ( x.protocol || '?' ) + '; model triangles ' + ( x.triangles ?? '?' );
}

export function buildReport( R ) {
  const L = [];
  const h = classify( R );
  const env = R.env || {};
  L.push( 'Skull app device test - result' + ( R.demo ? ' - DEMO, MADE-UP VALUES' : '' ) );
  L.push( 'Page version ' + R.page + ', run at ' + R.startedUtc + ' (UTC), took ' + ( R.totalSec ?? '?' ) + ' s, status ' + R.status + ( R.quick ? ', QUICK MODE (short phases)' : '' ) );
  if ( R.plan && R.plan.skip && R.plan.skip.length ) L.push( 'Safe run after a stop: skipped ' + R.plan.skip.join( ', ' ) );
  if ( R.previousStop ) L.push( 'The run before this one stopped at step ' + R.previousStop.unit + ( R.previousStop.reason ? ' (' + R.previousStop.reason + ')' : '' ) + ( R.previousStop.phase ? ' while ' + R.previousStop.phase + 'ing' : '' ) );
  const fromPrev = h.from === 'previous' ? ' [from the stopped run before this one]' : '';
  if ( h.cls === 'nm' ) L.push( 'RESULT: speed NOT MEASURED (' + ( { missing: 'the Medium run did not run', lost: 'the 3D context was lost', hidden: 'the page was hidden during the Medium run', virtual: 'a test browser on a virtual clock' }[ h.why ] || 'animation frames stopped during the Medium run while the device drew fast' ) + ')' + fromPrev );
  else if ( h.cls === 'stop' ) {
    const what = h.at === 'loadMedium' ? 'LOADING' : 'MEASURING';
    L.push( 'RESULT: THE PAGE CLOSED WHILE ' + what + ' MEDIUM' + ( h.now ? ' (possibly out of memory); this is the unfinished result of that run'
      : ' in the run before this one (possibly out of memory); this run skipped that step, so there is no frame-rate figure' ) );
  } else if ( h.approx && h.why === 'timeout' ) L.push( 'RESULT: SLOW (the Medium run did not finish within ' + ( h.limit ?? '?' ) + ' s; no frame-rate figure)' );
  else if ( h.approx ) L.push( 'RESULT: SLOW, under ' + h.fps + ' fps (Medium, outlines on: animation frames more than 10 s apart)' + fromPrev );
  else L.push( 'RESULT: ' + h.cls.toUpperCase() + ', ' + fpsText( h.fps ) + ' fps (Medium, outlines on, moving phase at pixel ratio ' + h.ratios[ 0 ] + ' = how the app animates; resting phase at ratio ' + h.ratios[ 1 ] + ': ' + fpsText( h.restFps ) + ' fps)' + fromPrev );
  // only the measured case above sets edge (a figure from 28.5 to under 30); a capped device gets
  // the note about the cap further down instead
  if ( h.edge && ! h.capped ) L.push( 'NOTE: ' + fpsText( h.fps ) + ' fps counts as holding 30 fps (Usable): the Usable line is drawn at 28.5 fps (30 minus 5 percent), because on a screen that refreshes 60 times a second a device that needs between one and two refresh periods per frame is shown at 30.0 at most, and every late frame pulls the figure a little under that. How much margin is left shows in the heavier rows (2 skulls): on such a screen the next step down is 20 fps.' );
  if ( h.cls !== 'nm' && h.cls !== 'stop' && ! h.approx ) L.push( 'NOTE: the app draws every moving frame at the low ratio and only one sharp still frame at the high ratio after motion stops; a low resting figure means that still frame comes late (see the pixel ratio switch), not that motion stutters.' );
  if ( isNum( h.fps ) && isNum( h.avg ) && ! h.approx && h.cut && h.cut.length && Math.abs( h.fps - h.avg ) >= 0.5 ) {
    L.push( 'NOTE: the headline figure leaves out the ' + ( h.cut.length === 1 ? 'longest frame interval (' : h.cut.length + ' longest frame intervals (' ) + h.cut.map( f1 ).join( ', ' ) + ' ms); with every frame counted the average is ' + f1( h.avg ) + ' fps' );
  }
  if ( h.capped ) L.push( 'NOTE: Medium and the lighter runs measured (Medium without outlines, Low) sit at 30 fps with almost no variation and little CPU time per frame, and the animation frames arrive at about 30 per second even with nothing drawn: possibly capped at 30 (Low Power Mode on an iPad, energy saving on a laptop)' );
  if ( R.contextLoss && R.contextLoss.lost ) L.push( 'NOTE: the 3D context was lost ' + R.contextLoss.lost + ' time(s) (first during ' + R.contextLoss.firstLostIn + '), restored ' + R.contextLoss.restored + ' time(s)' + ( R.contextLostSkip ? '; not restored within 3 s, so the 3D steps from ' + R.contextLostSkip + ' on were skipped' : '' ) );
  if ( R.status === 'interrupted' ) L.push( 'NOTE: the run was interrupted (the page was hidden or left)' );
  if ( R.virtualClock ) L.push( 'NOTE: this browser ran on a virtual clock (a headless test browser): its times are not real' );
  L.push( '' );
  if ( R.env ) {
    L.push( ...DT.reportEnvLines( env, env.gpu ) );
    const g = env.gl || {};
    L.push( 'Software rendering: ' + yn( env.software ) + '; WebGL: ' + ( g.version || '?' ) + ', max texture ' + ( g.maxTextureSize ?? '?' ) + ', max renderbuffer ' + ( g.maxRenderbufferSize ?? '?' ) +
      ', max samples ' + ( g.maxSamples ?? '?' ) + ', antialias ' + yn( g.antialias ) + ', stencil ' + yn( g.stencil ) + ' (' + ( g.stencilBits ?? '?' ) + ' bits)' );
    L.push( 'CPU threads ' + ( env.cores ?? '?' ) + ', memory ' + ( env.memoryGB ? env.memoryGB + ' GB (browser estimate)' : 'not told' ) + ', language ' + env.language + ', import maps ' + yn( env.importMaps ) +
      ', pixel ratios: moving ' + ( env.ratios ? env.ratios.low : '?' ) + ', resting ' + ( env.ratios ? env.ratios.high : '?' ) + ', 3D area ' + ( env.canvasCss ? env.canvasCss.join( 'x' ) : '?' ) + ' CSS px' );
    const rf = env.raf;
    L.push( 'Animation frames with nothing drawn: ' + ( rf && isNum( rf.medianMs ) ? rf.hz + ' per second (median interval ' + rf.medianMs + ' ms, ' + rf.frames + ' frames)' : 'not measured' ) );
  }
  L.push( '' );
  L.push( 'Speed. Each run: a "moving" phase (the app\'s low pixel ratio, the one it animates at) then a "resting" phase (high ratio, which the app uses only for its sharp still frame), seconds as listed; the model turns at 0.7 rad/s in both. Times are intervals between animation frames, counted from the first frame after ' + ( R.warmSec ?? '?' ) + ' s of warm-up frames that are not counted. fps = frames per second with the longest frame intervals of the phase left out (the two longest from 40 intervals on, one from 20, none below), so that one stall cannot move it; average = every frame counted; p95 = 95th percentile interval; worst = longest interval (never hidden: a frame over 250 ms is kept as it is); render = CPU time inside renderer.render. On screen the triangle column shows MODEL triangles (copies x level); triangles drawn per frame are about twice that with outlines on. Classes, from the moving figure of Medium: Smooth from 50 fps; Usable from 28.5 fps (it holds 30 fps: the line is 30 minus 5 percent, because a 60 Hz screen shows such a device at 30.0 at most); Slow below that.' );
  for ( const row of ROWS ) {
    const { run, prev } = runOf( R, row.code );
    const u = unitRec( R, row.unit );
    const label = ( row.code + '   ' ).slice( 0, 4 ) + ( row.n ? row.n + ' skulls (Medium)' : { L: 'Low', M: 'Medium', M0: 'Medium, no outlines', F: 'Full' }[ row.code ] ) + ( prev ? ' [from the stopped run before this one]' : '' );
    if ( ! run ) { L.push( '  ' + label + ': ' + ( u ? u.status + ( u.why ? ' (' + u.why + ')' : '' ) + ( u.error ? ': ' + u.error : '' ) : 'not run' ) ); continue; }
    runLines( L, run, label, '  ' );
  }
  L.push( '' );
  L.push( 'Loads. Download = from the fetch() call to the last byte; first byte = until the response headers; when the first fetch was not a full network transfer, the file was fetched once more past the cache and that NETWORK time is the one shown on screen ("dl"), or "dl ?" when there is none; parse = GLTF parse and set-up (viewer.install); first picture = from the start (button or automatic) until the first frame was drawn and finished (readPixels).' );
  for ( const lv of [ 'medium', 'low', 'full' ] ) {
    const x = R.load && R.load[ lv ];
    if ( x ) L.push( loadLine( lv, x, '  ' ) );
    else if ( R.previous && R.previous.load && R.previous.load[ lv ] ) L.push( loadLine( lv, R.previous.load[ lv ], '  [from the stopped run] ' ) );
  }
  if ( R.firstPicture ) L.push( '  first picture: ' + r0( R.firstPicture.fromStartMs ) + ' ms after the start button (' + r0( R.firstPicture.fromNavigationMs ) + ' ms after the page began loading, which includes reading the start screen); that first frame took ' + r0( R.firstPicture.renderMs ) + ' ms' +
    ( R.load && R.load.medium && ( R.load.medium.cache === 'cache' || R.load.medium.cache === 'revalidated' ) ? ' [the Medium model came from ' + CACHE_WORD[ R.load.medium.cache ] + ': not a cold start]' : '' ) );
  const K = R.code;
  if ( K && ! K.error ) L.push( '  the page\'s own code (' + K.files + ' .js/.css files, fetched while the start screen was open): ' + K.transferBytes + ' bytes transferred (' + K.encodedBytes + ' encoded, ' + K.decodedBytes + ' decoded, ' + K.fromCache + ' from the cache), the last one finished ' + K.lastEndMs + ' ms after the page began loading' );
  if ( R.shader ) L.push( '  shader: ' + R.shader.path + ( R.shader.error ? ' - error: ' + R.shader.error : '' ) + '; parts found ' + ( R.parts ? R.parts.found + ' of ' + R.parts.total : '?' ) );
  const S = R.ratioSwitch;
  if ( S ) L.push( ! S.applicable ? 'Pixel ratio switch: not applicable (moving and resting ratio are both ' + S.low + ')' : S.contextLost ? 'Pixel ratio switch: not measured (3D context lost)'
    : isNum( S.median ) ? 'Pixel ratio switch = how long the sharp still frame takes after motion stops (' + S.low + ' <-> ' + S.high + '; from the switch until its first frame is finished): ' + S.times.map( r0 ).join( ', ' ) + ' ms; median ' + r0( S.median ) + ', worst ' + r0( S.worst ) + '; a plain finished frame takes ' + r0( S.plainLow ) + ' ms at ' + S.low + ', ' + r0( S.plainHigh ) + ' ms at ' + S.high : 'Pixel ratio switch: no figures' );
  const P = R.picture;
  if ( P ) L.push( P.ok ? 'Picture view probe, 2048x1536 JPEG ' + Math.round( P.bytes / 1000 ) + ' kB: fetch ' + r0( P.fetchMs ) + ' ms (from ' + ( CACHE_WORD[ P.cache ] || '?' ) + '), decode ' + r0( P.decodeMs ) + ' ms (img.decode), draw ' + r0( P.drawMs ) + ' ms into ' + P.canvas + ', createImageBitmap ' + ( r0( P.bitmapMs ) ?? '-' ) + ' ms' : 'Picture view probe failed' + ( P.error ? ': ' + P.error : '' ) );
  if ( R.canvas4096 ) L.push( 'Canvas 4096x4096: ' + ( R.canvas4096.ok ? 'works' : 'FAILED' + ( R.canvas4096.error ? ' (' + R.canvas4096.error + ')' : '' ) ) + ( isNum( R.canvas4096.ms ) ? ', ' + r0( R.canvas4096.ms ) + ' ms' : '' ) );
  const C = R.checks || {};
  L.push( '' );
  L.push( 'Function checks:' + ( C.contextLost ? ' (the 3D context was lost during these checks: the 3D ones are UNRELIABLE)' : '' ) );
  if ( C.pick ) L.push( '  pick at the canvas centre: ' + ( C.pick.ok ? 'ok, ' + C.pick.part : 'NOTHING HIT' ) + ', ' + f1( C.pick.ms ) + ' ms, pick trees ' + ( C.trees && C.trees.ready ? 'ready (' + C.trees.ms + ' ms)' : 'not ready' ) );
  if ( C.tone && C.tone.pixel ) L.push( '  colour read-back (readPixels, frontal bone, front view): ' + ( C.tone.ok ? 'ok' : 'WRONG' ) + ', pixel ' + C.tone.pixel.join( ',' ) + ' vs base ' + C.tone.want + ', max channel difference ' + C.tone.diff );
  if ( C.select ) L.push( '  selection (see-through pass, stencil): ' + ( C.select.ok ? 'ok' : 'PROBLEM' ) + ', WebGL error ' + C.select.glError + ', stencil buffer ' + yn( C.select.stencil ) + ' (' + ( C.select.stencilBits ?? '?' ) + ' bits), see-through drawn ' + yn( C.select.xray ) );
  if ( C.capture ) L.push( '  canvas capture (toDataURL right after a render vs readPixels): ' + ( C.capture.ok ? 'matches' : 'DIFFERS' ) + ', max difference ' + C.capture.maxDiff + ' over ' + C.capture.opaquePoints + ' opaque of ' + C.capture.points + ' points, ' + C.capture.distinct + ' distinct colours, toDataURL ' + r0( C.capture.ms ) + ' ms' );
  if ( C.canvas2d ) L.push( '  2D canvas returns the exact colours drawn: ' + yn( C.canvas2d.ok ) + ' (solid fills: max difference ' + C.canvas2d.maxDiff + ', stable between reads ' + yn( C.canvas2d.stable ) + '; a 4x4 lossless PNG drawn 1:1: ' + ( C.canvas2d.imagePixelsWrong ?? '?' ) + ' of 16 pixels differ, max difference ' + ( C.canvas2d.imageMaxDiff ?? '?' ) + ')' );
  for ( const k of [ 'pick', 'tone', 'select', 'capture', 'canvas2d' ] ) if ( C[ k ] && C[ k ].error ) L.push( '  ' + k + ' error: ' + C[ k ].error );
  const F = R.features;
  if ( F ) {
    const idb = F.indexedDB || {}, st = F.storage || {};
    L.push( 'Features: localStorage ' + yn( F.localStorage ) + ', IndexedDB blob write and read ' + yn( idb.ok ) + ( idb.error ? ' (' + idb.error + ')' : '' ) +
      ', storage quota ' + ( st.quotaMB ?? '?' ) + ' MB, usage ' + ( st.usageMB ?? '?' ) + ' MB, persist() present ' + yn( st.persistApi ) + ', persisted now ' + yn( st.persisted ) + ' (normal: never asked)' +
      ', service worker ' + yn( F.serviceWorker ) + ', Cache API ' + yn( F.cacheApi ) +
      ', Web Share ' + yn( F.share ) + ', share a PNG file ' + yn( F.shareFiles ) + ', clipboard text ' + yn( F.clipboardText ) + ', clipboard image ' + yn( F.clipboardImage ) +
      ', pointer events ' + yn( F.pointerEvents ) + ' (pressure field ' + yn( F.pointerPressureField ) + '; real pen pressure only from the pen box)' + ', getCoalescedEvents ' + yn( F.coalesced ) + ', wake lock ' + yn( F.wakeLock ) +
      ', createImageBitmap ' + yn( F.createImageBitmap ) + ', OffscreenCanvas 2D ' + yn( F.offscreenCanvas ) + ' / WebGL 2 ' + yn( F.offscreenWebgl2 ) + ', DecompressionStream ' + yn( F.decompressionStream ) );
    L.push( 'WebGL extensions: ' + Object.entries( F.ext || {} ).map( ( [ k, x ] ) => k + ' ' + yn( x ) ).join( ', ' ) );
  }
  if ( R.wakeLock ) L.push( 'Screen wake lock during the run: ' + ( R.wakeLock.obtained ? 'held' : 'not held' + ( R.wakeLock.error ? ' (' + R.wakeLock.error + ')' : '' ) ) );
  L.push( R.pen ? 'Pen box: types ' + ( R.pen.types.join( '/' ) || '-' ) + ', strokes ' + R.pen.strokes + ', pressure ' + ( R.pen.pressureMin ?? '-' ) + ' to ' + ( R.pen.pressureMax ?? '-' ) + ', tilt ' + ( R.pen.tiltSeen ? 'seen' : 'not seen' ) +
    ', ' + ( R.pen.eventsPerSec ?? '-' ) + ' move events/s, coalesced ' + ( R.pen.coalescedApi ? ( R.pen.coalescedPerSec ?? '-' ) + '/s' : 'not available' ) : 'Pen box: not used' );
  if ( R.previous && ( R.previous.runs || [] ).length ) {
    L.push( '' );
    L.push( 'The stopped run before this one (started ' + R.previous.startedUtc + ', stopped at ' + R.previous.stoppedAt + ( R.previous.reason ? ', ' + R.previous.reason : '' ) + ') had measured, or carried over from a stop before it:' );
    for ( const run of R.previous.runs ) runLines( L, run, run.id, '  ' );
  }
  L.push( '' );
  L.push( 'Steps: ' + ( R.units || [] ).map( ( u ) => u.letter + ' ' + u.id + ' ' + u.status + ( u.why ? '(' + u.why + ')' : '' ) + ( isNum( u.ms ) ? ' ' + u.ms + 'ms' : '' ) + ( u.resized ? ' (resized)' : '' ) + ( u.contextLost ? ' (3D context lost)' : '' ) ).join( '; ' ) );
  L.push( 'Errors: ' + ( R.errors && R.errors.length ? R.errors.map( ( e ) => e.unit + ': ' + e.type + ': ' + e.message ).join( ' | ' ) : 'none' ) );
  L.push( 'Window errors: ' + ( R.windowErrors && R.windowErrors.length ? R.windowErrors.join( ' | ' ) : 'none' ) );
  L.push( '' );
  L.push( JSON.stringify( R ) );
  return L.join( '\n' );
}

// ---- demo results (?demo=smooth|usable|slow|invalid, and the stored results behind ?demo=stopped) ----
export function makeDemo( kind ) {
  const fpsOf = { smooth: [ 59.6, 60 ], usable: [ 44.1, 38.2 ], slow: [ 21.4, 17.9 ], invalid: [ 0, 0 ], 'stopped-results': [ 30, 30 ] }[ kind ] || [ 60, 60 ];
  const phase = ( name, ratio, fps, k ) => {
    if ( kind === 'invalid' ) return { name, ratio, valid: false, why: 'stalled', frames: 180, fps: null, avgFps: null, median: null, p95: null, worst: null, renderMs: 3.1, probeMs: 6.2, timerMedianMs: 16.8, slowSuspect: false, warmFrames: 12, warmMs: 500, warmStalls: 0 };
    const f = fps * k, med = 1000 / f;
    const capped = kind === 'stopped-results';
    return { name, ratio, valid: true, frames: Math.round( f * 4 ), fps: r1( f ), avgFps: r1( f ), median: r1( med ), p95: r1( capped ? 34.1 : med * 1.25 ), worst: r1( capped ? 35.9 : med * 2.6 ), renderMs: capped ? 2.4 : r2( 2 + 30 / f ), warmFrames: 28, warmMs: 500, warmStalls: 0 };
  };
  const run = ( id, level, stress, outl, tris, k ) => {
    const ph = [ phase( 'moving', 1, fpsOf[ 0 ], k ), phase( 'resting', 2, fpsOf[ 1 ], k ) ];
    const model = { low: 39657, medium: 71594, full: 136583 }[ level ] * stress;
    const r = { id, level, outlines: outl, stress, triangles: tris, modelTriangles: model, calls: 51 * stress * ( outl ? 2 : 1 ), canvas: '2160x1480', valid: kind !== 'invalid', resized: false, contextLost: false, phases: ph };
    r.capped30 = looksCapped( ph[ 0 ] );
    return r;
  };
  const stopped = kind === 'stopped-results';
  const env = Object.assign( DT.basicEnv(), {
    device: 'iPad', os: 'iPadOS', osVersion: '17.5', osGuess: 'safari', browser: 'Safari', browserVersion: '17.5',
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15 (demo)',
    screen: [ 810, 1080 ], viewport: [ 1080, 740 ], dpr: 2, touchPoints: 5, cores: 6, memoryGB: null, gpu: 'Apple GPU', software: false,
    gl: { version: 'WebGL 2.0', maxTextureSize: 16384, maxRenderbufferSize: 16384, maxSamples: 4, antialias: true, stencil: true, stencilBits: 8 }, ratios: { low: 1, high: 2 }, canvasCss: [ 1080, 740 ],
    // bare animation frames: about 30 per second only in the stored results of the stopped demo
    raf: stopped ? { frames: 31, medianMs: 33.3, hz: 30 } : { frames: 61, medianMs: 16.7, hz: 59.9 },
  } );
  const runs = [ run( 'M', 'medium', 1, true, 143188, 1 ), run( 'M0', 'medium', 1, false, 71594, 1.12 ) ];
  if ( ! stopped ) runs.push( run( 'L', 'low', 1, true, 79314, 1.2 ), run( 'F', 'full', 1, true, 273166, 0.78 ), run( '2x', 'medium', 2, true, 286376, 0.62 ), run( '4x', 'medium', 4, true, 572752, 0.38 ) );
  const units = DT.UNITS.map( ( u ) => ( { id: u.id, letter: u.letter, status: 'done', ms: 1000 } ) );
  if ( ! stopped && kind !== 'smooth' ) Object.assign( units.find( ( u ) => u.id === 'stress8' ), { status: 'skipped', why: 'too-slow' } );
  if ( stopped ) { let after = false; for ( const u of units ) { if ( u.id === 'full' ) { u.status = 'pending'; after = true; } else if ( after ) { u.status = 'pending'; u.ms = null; } } }
  if ( kind === 'smooth' ) runs.push( run( '8x', 'medium', 8, true, 1145504, 0.2 ) );
  const load = ( bytes, dlms, parse, tris ) => ( { bytes, downloadMs: dlms, ttfbMs: 180, parseMs: parse, firstRenderMs: 40, treeMs: 300, cache: 'network', encoding: '', transferSize: bytes + 300, protocol: 'h2', triangles: tris } );
  const R = {
    schema: DT.schema, page: DT.version, demo: true, status: stopped ? 'running' : 'complete', stoppedAt: stopped ? 'full' : undefined, quick: false,
    startedUtc: new Date().toISOString(), totalSec: 68, warmSec: 0.5, plan: DT.fullPlan(), env,
    load: stopped ? { medium: load( 2640252, 1830, 160, 71594 ), low: load( 1489620, 1100, 90, 39657 ) } : { medium: load( 2640252, 1830, 160, 71594 ), low: load( 1489620, 1100, 90, 39657 ), full: load( 4980112, 3350, 290, 136583 ) },
    firstPicture: { fromStartMs: 2700, fromNavigationMs: 9100, renderMs: 420 }, shader: { path: 'cel shader', fallback: false, error: '' }, parts: { total: 51, found: 51 },
    code: { files: 15, transferBytes: 612000, encodedBytes: 600000, decodedBytes: 2900000, fromCache: 0, lastEndMs: 2400 },
    checks: { trees: { ready: true, ms: 310 }, pick: { ok: true, part: 'sphenoid_bone', ms: 0.9 }, tone: { ok: true, pixel: [ 240, 228, 203, 255 ], want: '#f0e4cb', diff: 1 }, select: { ok: true, glError: 0, xray: true, stencil: true, stencilBits: 8 },
      capture: { ok: kind !== 'slow', maxDiff: kind === 'slow' ? 37 : 0, points: 63, opaquePoints: 30, distinct: 18, ms: 140 },
      canvas2d: { ok: kind !== 'slow', maxDiff: kind === 'slow' ? 2 : 0, stable: kind !== 'slow', imagePixelsWrong: kind === 'slow' ? 9 : 0, imageMaxDiff: kind === 'slow' ? 3 : 0 } },
    runs, ratioSwitch: { applicable: true, low: 1, high: 2, times: [ 14, 22, 12, 25, 13, 21 ], median: 17.5, worst: 25, plainLow: 7, plainHigh: 12 },
    picture: stopped ? null : { ok: true, bytes: 88791, fetchMs: 240, decodeMs: 38, drawMs: 21, bitmapMs: 35, canvas: '2160x1480', cache: 'network' }, canvas4096: stopped ? null : { ok: true, ms: 60 },
    features: stopped ? null : {
      localStorage: true, indexedDB: { ok: true, ms: 14 }, storage: { api: true, persistApi: true, quotaMB: 1200, usageMB: 1, persisted: false }, serviceWorker: true, cacheApi: true, share: true, shareFiles: true,
      clipboardText: true, clipboardImage: true, pointerEvents: true, pointerPressureField: true, coalesced: kind === 'smooth', wakeLock: true, createImageBitmap: true, offscreenCanvas: true, offscreenWebgl2: true, decompressionStream: true,
      ext: { KHR_parallel_shader_compile: true, EXT_color_buffer_float: true, WEBGL_compressed_texture_astc: true, WEBGL_compressed_texture_etc: true, WEBGL_compressed_texture_s3tc: false },
    },
    wakeLock: { present: true, obtained: true }, units, errors: [], windowErrors: [],
    pen: kind === 'smooth' ? { types: [ 'pen' ], strokes: 1, pressureMin: 0.02, pressureMax: 0.98, tiltSeen: true, eventsPerSec: 120, coalescedPerSec: 240, coalescedApi: true } : null,
  };
  return R;
}
