// Start-up and wiring between the 3D view and the page controls.
import { Viewer, THREE } from './viewer.js';
import { initText, setLang, getLang, t, applyText, nameOf } from './i18n.js';
import * as ui from './ui.js';
import { runSpeedTest, formatReport } from './speedtest.js';
import { shared } from './cel-material.js';
import { loadTips } from './tips.js';
import { DetailGovernor } from './detail.js';
import { Guard, readGuard, offAt, firstLevel } from './guard.js';

const S = window.__skull || ( window.__skull = { errors: [] } );
S.started = true; // the watchdog in index.html waits for this
clearTimeout( S.watchdog );
S.consoleErrors = [];
const origError = console.error.bind( console );
console.error = ( ...a ) => { S.consoleErrors.push( a.map( ( x ) => ( x && x.message ) || String( x ) ).join( ' ' ).slice( 0, 300 ) ); origError( ...a ); };

const $ = ui.$;
const params = new URLSearchParams( location.search );
const SELFTEST = params.get( 'selftest' ) === '1';
const DEV = params.get( 'dev' ) === '1' || SELFTEST;
const LEVELS = [ 'low', 'medium', 'full' ];
const oneOf = ( v, list ) => ( list.includes( v ) ? v : null );
// the version mark of this page (a meta tag in index.html)
const VERSION = document.querySelector( 'meta[name="skull-version"]' )?.content || '';
if ( DEV ) document.documentElement.classList.add( 'dev' );

// "Colour by bone" palette, chosen in OKLCH: one lightness for the bones (L 0.80; the
// frontal, a butter yellow, L 0.855, because a yellow of the same L looks duller) and a
// moderate chroma (0.085), so no bone shouts louder than another; bones that touch are at
// least about 50 degrees apart in hue (sphenoid and parietal 70, most 90 or more); no hue
// between 168 and 272 degrees, well clear of the selection cyan (about 225). Teeth: four
// soft colours, lighter (L 0.89; incisors near-white ivory, L 0.935), none shared with the
// bone they sit in. Shade and line tones are derived from each colour; the cavity tone is
// one shared neutral (see viewer.js).
const PALETTE = {
  frontal_bone: '#E6CD8A', parietal_bone: '#BEB4F1', occipital_bone: '#96CEA1', temporal_bone: '#EBAE8D',
  sphenoid_bone: '#EDA7B9', ethmoid_bone: '#B6C688', zygomatic_bone: '#8DCFAB', maxilla: '#BEB4F1',
  nasal_bone: '#E6A8CA', lacrimal_bone: '#EEAC94', palatine_bone: '#E7B186', inferior_nasal_concha: '#E8A8C5',
  vomer: '#96CEA1', mandible: '#E1A9D4', hyoid_bone: '#E7B186',
};
const TOOTH_PALETTE = { incisor: '#F0EAD4', canine: '#FFCEAC', premolar: '#BDE8C4', molar: '#DDDFAA' };
function applyPalette( manifest ) {
  for ( const p of manifest.parts ) {
    if ( p.fdi ) {
      const n = p.fdi % 10;
      p.color = TOOTH_PALETTE[ n <= 2 ? 'incisor' : n === 3 ? 'canine' : n <= 5 ? 'premolar' : 'molar' ];
    } else {
      p.color = PALETTE[ p.id.replace( /_[lr]$/, '' ) ] || p.color;
    }
  }
}

// ---- settings: localStorage, then URL presets (URL presets are not saved) ----
const prefs = ( () => {
  let s = {};
  try { s = JSON.parse( localStorage.getItem( 'skull.settings' ) || '{}' ) || {}; } catch ( e ) { s = {}; }
  return {
    lang: s.lang === 'en' ? 'en' : 'vi',
    look: s.look === 'coded' ? 'coded' : 'natural',
    outlines: s.outlines !== false,
    theme: s.theme === 'light' ? 'light' : 'dark',
    tipOpen: s.tipOpen === true, // memory tip on the name card: "more" left open last time
  };
} )();
// Automatic detail (see applyDetail): the governor's state from the last visit and what the
// device taught it, { v: 2, L, s, h: { 'L,s': n }, u: [ nScale, nLevel ] } (the counts of its
// marks); an older { v: 1, L, s } is still read. The whole state is ignored when L or s is
// malformed; the governor checks the counts piece by piece. The inline script in index.html
// reads L the same way.
const DETAIL_KEY = 'skull.detail';
function readDetail( text ) {
  try {
    const d = JSON.parse( text || 'null' );
    const ok = ( v ) => Number.isInteger( v ) && v >= 0 && v <= 2;
    if ( ! d || typeof d !== 'object' || ( d.v !== 1 && d.v !== 2 ) || ! ok( d.L ) || ! ok( d.s ) ) return null;
    const start = { L: d.L, s: d.s };
    if ( d.v === 2 && d.h && typeof d.h === 'object' && ! Array.isArray( d.h ) ) start.heavy = d.h;
    if ( d.v === 2 && Array.isArray( d.u ) ) start.useless = { scale: d.u[ 0 ], level: d.u[ 1 ] };
    return start;
  } catch ( e ) { return null; }
}
const savedDetail = ( () => { try { return readDetail( localStorage.getItem( DETAIL_KEY ) ); } catch ( e ) { return null; } } )();
const state = { ...prefs, level: firstModel( null, SELFTEST, savedDetail, [] ) };
const urlOverrides = {
  lang: oneOf( params.get( 'lang' ), [ 'vi', 'en' ] ),
  look: oneOf( params.get( 'look' ), [ 'natural', 'coded' ] ),
  theme: oneOf( params.get( 'bg' ), [ 'dark', 'light' ] ),
  outlines: params.has( 'outline' ) ? params.get( 'outline' ) !== '0' : null,
  level: oneOf( params.get( 'level' ), LEVELS ),
  tipOpen: params.has( 'tip' ) ? params.get( 'tip' ) === '1' : null,
};
for ( const [ k, v ] of Object.entries( urlOverrides ) ) if ( v !== null ) state[ k ] = v;
// automatic detail is on unless level= in the address pins a level, or the self-test runs (it
// pins Medium unless level= says otherwise)
let auto = ! urlOverrides.level && ! SELFTEST;
// The crash guard (js/guard.js): a level that ended the page on an earlier visit is left alone
// for a while. Off, completely, with level= in the address (the owner's level= must always work)
// and in the self-test (its own cases switch it on through a test hook).
const storageOf = ( name ) => { try { return window[ name ]; } catch ( e ) { return null; } };
const guard = new Guard( { on: ! urlOverrides.level && ! SELFTEST, local: storageOf( 'localStorage' ), session: storageOf( 'sessionStorage' ),
  warn: ( text ) => console.warn( text ) } );
guard.start();
// The first model: Low when the device ended at Low last time, else Medium; a level= in the
// address wins (the guard is then off); then the richest level the guard allows that is not
// richer than that, else the poorest allowed level above it; null when no level is allowed (the
// guard's card). off: the levels not allowed in this visit. The inline script in index.html
// chooses the same way (the self-test compares the two).
function firstModel( urlLevel, selftest, detailStart, off ) {
  if ( urlLevel ) return urlLevel;
  const base = ! selftest && detailStart?.L === 0 ? 'low' : 'medium';
  return selftest ? base : firstLevel( base, off );
}
state.level = firstModel( urlOverrides.level, SELFTEST, savedDetail, guard.on ? guard.off : [] );
const DETAIL_LOG = params.get( 'detail' ) === 'log';
// Saves only the setting the user just changed (URL presets stay out of storage).
const save = ( key ) => {
  if ( SELFTEST || ! key ) return;
  prefs[ key ] = state[ key ];
  try { localStorage.setItem( 'skull.settings', JSON.stringify( prefs ) ); } catch ( e ) { /* private mode */ }
};

const timings = { moduleStart: performance.now() };
let manifest, viewer, governor;
const results = [];
let busy = false;

start().catch( ( e ) => {
  console.error( e );
  if ( ! viewer ) window.__skullFail?.( 'start failed: ' + ( e && e.message ) );
  else showLoadError( state.level, e );
} );

async function start() {
  // no level is allowed (the 3D model ended the page on earlier visits): the guard's own card with
  // its "Try again now" button (the inline script has shown it already, without downloading
  // anything), and nothing else runs
  if ( ! state.level ) { window.__skullFail?.( 'the 3D model ended the page on earlier visits', 'guard' ); return; }
  if ( S.failed ) return; // the watchdog already showed the "no 3D" card
  // shot=WxH pins the app to a fixed CSS size (headless screenshots resize the
  // viewport just before capture without running scripts, which would stretch the canvas)
  const shot = ( params.get( 'shot' ) || '' ).match( /^(\d+)x(\d+)$/ );
  if ( shot ) Object.assign( $( 'app' ).style, { right: 'auto', bottom: 'auto', width: shot[ 1 ] + 'px', height: shot[ 2 ] + 'px' } );
  const early = S.early;
  // memory tips: fetched alongside, never waited for (the page works without them)
  const tipsLoad = loadTips();
  manifest = early ? await early.manifest.catch( () => null ) : null;
  if ( ! manifest ) manifest = await ( await fetch( 'models/manifest.json' ) ).json();
  timings.manifest = performance.now();
  applyPalette( manifest );
  initText( manifest.ui_text );
  setLang( state.lang );
  applyTheme();
  applyText();
  ui.buildPartsList( manifest, pickFromList );
  syncControls();
  const tipsReady = tipsLoad.then( ( d ) => {
    if ( ! d ) return null;
    ui.refreshPartsList( manifest, viewer );
    if ( viewer?.selected ) { onSelect( viewer.selected, true ); ui.scrollPartIntoView( viewer.selected ); }
    return d;
  } );

  try {
    viewer = new Viewer( $( 'view' ), manifest, {
      antialias: params.get( 'aa' ) !== '0', forceToon: params.get( 'shader' ) === 'toon',
      style: oneOf( params.get( 'style' ), [ 'a', 'b', 'c' ] ), debug: params.get( 'debug' ),
      stream: SELFTEST ? params.get( 'stream' ) === '1' : params.get( 'stream' ) !== '0',
      keepLevels: true, // levels stay in memory: changing level costs nothing visible
    } );
  } catch ( e ) {
    window.__skullFail?.( 'WebGL 2 context could not be created: ' + ( e && e.message ) );
    return;
  }
  // shading tuning from the URL (for look development; after the style's own defaults)
  const TUNING = [
    [ 't1', 'uT1' ], [ 'ao', 'uAoBias' ], [ 'aot', 'uAoT' ], [ 'aotopen', 'uAoTOpen' ], [ 'aottooth', 'uAoTTooth' ], [ 'aosoft', 'uAoSoft' ], [ 'isoaot', 'uIsoAoT' ],
    [ 'soft', 'uSoft' ], [ 'softt', 'uSoftT' ], [ 'softw', 'uSoftW' ], [ 'isosoft', 'uIsoSoft' ], [ 'softy', 'uSoftY' ],
    [ 'cav', 'uCavT' ], [ 'hollow', 'uHollowT' ], [ 'hole', 'uHoleT' ], [ 'facet', 'uFaceT' ], [ 'nmix', 'uNormalMix' ],
    [ 'sut', 'uSutPx' ], [ 'sutmin', 'uSutMinMm' ], [ 'sutmax', 'uSutMaxMm' ], [ 'sutoff', 'uSutOffMm' ], [ 'sutk', 'uSutK' ], [ 'sutrise', 'uSutRise' ],
    [ 'glint', 'uGlintK' ], [ 'glintt', 'uGlintT' ], [ 'push', 'uDepthPush' ], [ 'hullsn', 'uHullSn' ],
  ];
  for ( const [ k, u ] of TUNING ) {
    const x = parseFloat( params.get( k ) );
    if ( Number.isFinite( x ) ) { shared[ u ].value = x; viewer.pinned.add( u ); }
  }
  startGovernor( SELFTEST ? null : savedDetail );
  window.skullApp = { viewer, manifest, state, setLevel, setLook, setOutlines, results, timings, tipsReady, version: VERSION, pickFromList, setPartsOpen,
    detail: { get governor() { return governor; }, get auto() { return auto; }, setAuto, apply: applyDetail, get saved() { return savedKey; },
      restart: ( text ) => { startGovernor( readDetail( text ) ); applyDetail( 'restart' ); return governor.snapshot(); },
      guard: guardHook } };
  viewer.setTheme( state.theme );
  viewer.setLook( state.look );
  viewer.setOutlines( state.outlines );
  viewer.on( 'select', onSelect );
  // the free area is measured again only when the card's line under the buttons changed its form:
  // a measurement here, in the middle of a click's changes to the page, costs a forced layout
  viewer.on( 'visibility', () => { ui.refreshPartsList( manifest, viewer ); const formChanged = syncKeep(); onShownChanged(); if ( formChanged ) updateInsets(); syncGuard(); } );
  wireDetail();
  let lostTimer = 0;
  viewer.on( 'context', ( c ) => {
    clearTimeout( lostTimer );
    if ( c.lost ) {
      ui.notice( t( 'context_lost' ), 0 );
      // iOS often never gives the context back: offer a reload
      lostTimer = setTimeout( () => ui.notice( t( 'context_failed' ), 0, { label: t( 'reload' ), fn: () => location.reload() } ), 6000 );
    } else ui.notice( t( 'context_restored' ), 2500 );
    refreshSpeedFacts();
    syncGuard(); // nothing is drawn while the context is lost: the proving waits for it
  } );
  viewer.on( 'fallback', () => { ui.notice( t( 'fallback_note' ) ); refreshSpeedFacts(); } );
  viewer.on( 'firstframe', ( tm ) => {
    timings.firstFrame = tm;
    $( 'loading' ).hidden = true;
    ui.setProgress( null );
    showHint();
    refreshSpeedFacts();
  } );
  // frame-rate readout (bottom left corner): the viewer reports about twice a second while the
  // model moves and once more when the movement is over; fps=0 in the address hides it
  const fpsEl = $( 'fps' );
  if ( fpsEl && params.get( 'fps' ) === '0' ) fpsEl.hidden = true;
  else if ( fpsEl ) {
    let fpsText = '';
    viewer.on( 'fps', ( f ) => {
      const s = f.fps > 0 ? Math.round( f.fps ) + ' fps' : '\u2013 fps';
      if ( s !== fpsText ) { fpsText = s; fpsEl.textContent = s; }
      fpsEl.classList.toggle( 'live', !! f.live );
    } );
  }
  wireControls();
  wirePointer();
  applyPanelPresets();
  updateInsets( false );

  lock( true );
  try {
    await loadLevel( state.level, early );
  } finally { lock( false ); }
  applyViewPresets();
  applyDetail( 'start' );

  if ( SELFTEST ) {
    const { runSelfTest } = await import( './selftest.js' );
    runSelfTest( window.skullApp );
  } else if ( params.get( 'autotest' ) === '1' ) {
    setTimeout( () => runOne( 1.5, 0.7 ), 300 );
  }
}

// ---- level loading ----
// The caller holds the lock (busy), so a run of several loads stays locked throughout.
async function loadLevel( level, early ) {
  // the background load of the same level is still busy: wait for it (one download, one parse)
  if ( loads[ level ]?.busy ) await loads[ level ].p.catch( () => {} );
  // a level kept in memory comes back at once: no download, no parsing, no progress bar
  if ( viewer.show( level ) ) { state.level = level; syncControls(); refreshSpeedFacts(); return; }
  ui.setProgress( 0.02 );
  try {
    const dl = await viewer.download( level, ( f ) => ui.setProgress( 0.02 + f * 0.93 ), early );
    // the crash guard's marker is set just before a parse (install parses unless the level is in
    // memory) and follows what is on screen afterwards
    const parses = ! viewer.loaded( level );
    if ( parses ) guard.parsing( level );
    let info;
    try { info = await viewer.install( level, dl ); } finally { if ( parses ) guard.parsed( level ); }
    state.level = level;
    timings.downloadMs = info.downloadMs;
    timings.parseMs = info.parseMs;
    if ( info.missing.length ) console.warn( 'parts missing from the GLB:', info.missing.join( ', ' ) );
  } finally {
    ui.setProgress( null );
    syncControls();
    refreshSpeedFacts();
  }
}
// Pins that level (automatic detail off) and loads it with the progress bar. pin false: the
// retry after a failed first load, which leaves automatic detail as it was.
async function setLevel( level, pin = true ) {
  if ( ! LEVELS.includes( level ) ) return;
  if ( pin && auto ) setAuto( false );
  if ( level === viewer.level || busy ) return;
  const first = ! viewer.level;
  lock( true );
  try {
    await loadLevel( level );
    if ( first ) { applyViewPresets(); applyDetail( 'start' ); }
  } catch ( e ) {
    showLoadError( level, e );
  } finally { lock( false ); }
}
function showLoadError( level, e ) {
  console.warn( 'load failed', e );
  ui.notice( t( 'load_error' ), 0, { label: t( 'retry' ), fn: () => { ui.notice( '', 1 ); setLevel( level, ! auto ); } } );
}
function lock( on ) {
  busy = on;
  [ 'btn-run', 'btn-runall' ].forEach( ( id ) => { $( id ).disabled = on; } );
}

// ---- automatic detail ----
// The governor (detail.js) decides the level L and the moving picture size s from the measured
// frame rate of real movement; this part shows what it decided, loads levels in the background
// (no progress bar, no message: nothing is shown on screen) and feeds it the meter's windows.
let lastShowAt = 0; // when a level was last put on screen (show or install)
// Movement measured (ms) still to be left out after the page started, a level was parsed or put
// on screen, or the picture came to rest (every movement that follows a rest): the first frames
// of movement after that are often slow for reasons that have nothing to do with drawing (memory
// being tidied up, code warming up); seen in tests as about half a second of frames at half
// speed. Such a start would make a reduction look helpful.
const SETTLE_MS = 1500;
let settleLeft = SETTLE_MS;
let quietUntil = 0; // no windows before this time (the page was hidden)
let speedRunning = false; // the developer speed test is running
let savedKey = ''; // the text saved last (in the self-test: the text that would have been saved)
let shownKey = ''; // which parts are shown, to tell a real change of the set
let preloaded = false;
const loads = {}; // level -> { busy, p (the load in progress), fails, timer, unavailable }
const restWaiters = [];
const detailLog = ( text ) => { if ( DETAIL_LOG ) console.log( 'detail page: ' + text ); };
// What is kept for the next visit: the state and the counts of the governor's marks.
const detailText = () => {
  const v = governor.snapshot().save;
  return JSON.stringify( { v: 2, L: v.L, s: v.s, h: v.heavy, u: [ v.useless.scale, v.useless.level ] } );
};

// A new governor from a saved state (null: as on a first visit). Also used by the self-test
// (skullApp.detail.restart) to start from a given saved text, as a reload would.
function startGovernor( start ) {
  const tri = ( n ) => manifest.levels[ n ]?.triangles;
  governor = new DetailGovernor( {
    triangles: { low: tri( 'low' ), medium: tri( 'medium' ), full: tri( 'full' ) },
    start,
    log: DETAIL_LOG ? ( text ) => console.log( text ) : null,
  } );
  // the levels the crash guard does not allow in this visit (banned, or held back by a ban of a
  // poorer level) cannot be had; the text noted as saved is taken after this, so that alone never
  // writes the governor's saved state
  for ( const name of guard.on ? guard.off : [] ) governor.setAvailable( name, false, performance.now() );
  savedKey = detailText();
}

function wireDetail() {
  viewer.on( 'level', ( e ) => {
    lastShowAt = performance.now();
    settleLeft = SETTLE_MS;
    viewer.fpsMeter.drop(); // what is drawn has just changed
    state.level = e.level;
    syncControls();
    refreshSpeedFacts();
    syncGuard();
  } );
  viewer.on( 'rest', () => {
    // the picture is at rest: the first second and a half of the next movement is left out too
    // (after a rest the device may be slower, clocked down, or faster, cooler, for a second or two;
    // the stages of a judgement would hold different numbers of such starts). A drag that begins
    // while the picture still glides is the same movement: no rest came in between.
    settleLeft = SETTLE_MS;
    // work that waits for rest (a parse of a level loaded in the background)
    while ( restWaiters.length ) restWaiters.shift()();
    if ( ! preloaded && timings.firstFrame && performance.now() - timings.firstFrame >= 2000 ) preloadFull();
    applyDetail( 'rest' );
  } );
  viewer.on( 'fps', onWindow );
  viewer.on( 'firstframe', () => {
    // Full in memory soon after the start: at the first rest 2 s after the first frame, or after
    // 2.5 s without any movement
    setTimeout( () => { if ( ! viewer.moving ) preloadFull(); }, 2500 );
  } );
  document.addEventListener( 'visibilitychange', () => {
    // a hidden page draws nothing: what the meter holds is not a frame time, and the first
    // movements after coming back are often slow for other reasons (nothing was drawn while it
    // was hidden: that is a rest, so the settle time starts again too)
    viewer.fpsMeter.drop();
    if ( ! document.hidden ) { quietUntil = performance.now() + 1000; settleLeft = SETTLE_MS; }
    syncGuard(); // hidden: the marker is cleared (a page that dies in the background is not the level's fault)
  } );
  // the page is left (reload, close, another address, the back-forward cache): the marker is
  // cleared, so only a page that dies keeps it; back from the cache: as on becoming visible
  window.addEventListener( 'pagehide', () => { pageGone = true; syncGuard(); } );
  window.addEventListener( 'pageshow', () => { pageGone = false; syncGuard(); } );
}

// ---- crash guard (js/guard.js) ----
let pageGone = false; // between pagehide and pageshow
// Tells the guard what is on screen: the level, the share of the whole model's triangles shown at
// that level (none while the WebGL context is lost: nothing is drawn, so nothing is proved; the
// marker stays), and whether the page can be seen.
function syncGuard() {
  if ( ! guard.on || ! viewer ) return;
  const lv = viewer.level || null;
  const total = lv ? manifest.levels[ lv ]?.triangles : 0;
  const drawn = viewer.contextLost <= viewer.contextRestored;
  guard.screen( lv, total && drawn ? viewer.shownTriangles()[ lv ] / total : 0, ! document.hidden && ! pageGone );
}
// For tests: the state ({ ok, bad, risk, ... }), the proving time, the first model the page would
// choose for given stored texts (the inline script's own choice is window.__skull.guard.pick),
// and a switch that turns the guard on for the self-test's own cases only.
const guardHook = {
  state: () => guard.state(),
  get proveMs() { return guard.proveMs; },
  set proveMs( ms ) { guard.proveMs = ms; },
  first: ( detailText, guardText, now, urlLevel = null, selftest = false ) => {
    const on = ! urlLevel && ! selftest;
    return firstModel( urlLevel, selftest, readDetail( detailText ), on ? offAt( readGuard( guardText, now ), now ) : [] );
  },
  test: ( on ) => { guard.setOn( on ); syncGuard(); return guard.state(); },
};

function atRest() {
  return new Promise( ( resolve ) => { if ( ! viewer.moving ) resolve(); else restWaiters.push( resolve ); } );
}

function preloadFull() {
  if ( preloaded || ! auto ) return;
  preloaded = true;
  // not on a data saver, and not when the device ended at Low last time (the slowest devices,
  // where Full would mostly cost memory): Full is then loaded only when it is wanted (applyDetail)
  if ( navigator.connection?.saveData || savedDetail?.L === 0 || guard.isOff( 'full' ) ) return;
  loadInBackground( 'full' );
}

// One measured window of real movement goes to the governor, when it can say something about
// the governor's own state.
function onWindow( f ) {
  if ( ! auto || ! governor || ! f.fresh || document.hidden || speedRunning ) return;
  const now = performance.now();
  if ( now < quietUntil || viewer.stressCount !== 1 || ! viewer.treesReady || now - lastShowAt < 800 ) return;
  if ( settleLeft > 0 ) { settleLeft -= f.ms; return; }
  const changed = governor.window( {
    fps: Number.isFinite( f.steady ) && f.steady > 0 ? f.steady : f.fps, ms: f.ms,
    level: viewer.level, scale: viewer.moveScale, shown: viewer.shownTriangles(), refresh: viewer.fpsMeter.refresh, now,
  } );
  saveDetail();
  if ( changed ) applyDetail( 'governor' );
}

// The set of shown parts changed: what was measured no longer applies.
function onShownChanged() {
  const key = [ ...viewer.parts.values() ].map( ( p ) => ( p.hidden ? 0 : 1 ) ).join( '' );
  if ( key === shownKey ) return;
  shownKey = key;
  if ( ! auto || ! governor ) return;
  governor.shownChanged( performance.now() );
  saveDetail();
  applyDetail( 'visibility' );
}

// The governor's state and the counts of its marks, saved when they changed and the governor is
// settled (NORMAL mode: never half-way through a judgement); never while a level is pinned. The
// self-test stores nothing: it only notes the text (skullApp.detail.saved).
function saveDetail() {
  if ( ! auto || ! governor || governor.mode !== 'normal' ) return;
  const text = detailText();
  if ( text === savedKey ) return;
  savedKey = text;
  if ( SELFTEST ) return;
  try { localStorage.setItem( DETAIL_KEY, text ); } catch ( e ) { /* private mode */ }
}

// Shows what the governor decided: the moving picture size, and the level wanted for the parts
// shown (from memory; a level not yet loaded is loaded in the background first).
function applyDetail( reason ) {
  if ( ! auto || ! governor || ! viewer?.level || speedRunning ) return;
  if ( viewer.moveScale !== governor.scale ) {
    viewer.moveScale = governor.scale;
    viewer.fpsMeter.drop();
    detailLog( 'moving picture x' + governor.scale + ' (' + reason + ')' );
    syncControls();
  }
  const want = governor.wanted( viewer.shownTriangles() );
  if ( want === viewer.level || guard.isOff( want ) ) return;
  if ( ! viewer.loaded( want ) ) { loadInBackground( want ); return; }
  // poorer, or what is shown changed: at once; richer (asked for by the governor, or a level that
  // has just been loaded): at rest, so a movement never stutters for it
  const poorer = LEVELS.indexOf( want ) < LEVELS.indexOf( viewer.level );
  if ( ! poorer && reason !== 'visibility' && viewer.moving ) return; // the next 'rest' comes back here
  const from = viewer.level;
  viewer.show( want );
  detailLog( 'shows ' + want + ' (was ' + from + ', ' + reason + ')' );
}

// Download and parse a level without a word on screen. One load per level at a time; a failure
// is tried again after 5 s, 20 s and 60 s; after the third the governor no longer wants it.
function loadInBackground( name ) {
  // a level the crash guard does not allow in this visit is never downloaded
  if ( guard.isOff( name ) ) return;
  const L = loads[ name ] ||= { busy: false, fails: 0, timer: 0, unavailable: false };
  if ( L.busy || L.timer || viewer.loaded( name ) ) return;
  L.busy = true;
  detailLog( 'loading ' + name + ' in the background' );
  // kept, so that a pinned load of the same level (loadLevel) waits for it instead of downloading
  // the file a second time
  L.p = ( async () => {
    const dl = await viewer.download( name );
    await atRest();
    // the parse counts for the crash guard (the preload of Full included): marked while it runs,
    // and for 2 s after it while the level is not on screen
    if ( viewer.loaded( name ) ) return;
    guard.parsing( name );
    try { await viewer.prepare( name, dl ); } finally { guard.parsed( name ); }
  } )();
  L.p.then( () => {
    L.busy = false;
    L.fails = 0;
    settleLeft = SETTLE_MS;
    if ( L.unavailable ) { L.unavailable = false; governor.setAvailable( name, true, performance.now() ); }
    detailLog( name + ' loaded' );
    applyDetail( 'loaded' );
  }, ( e ) => {
    L.busy = false;
    L.fails ++;
    console.warn( 'detail: background load of ' + name + ' failed (' + L.fails + ')', e );
    if ( L.fails === 3 && ! L.unavailable ) {
      L.unavailable = true;
      if ( governor.setAvailable( name, false, performance.now() ) ) applyDetail( 'unavailable' );
      saveDetail();
    }
    const wait = [ 5000, 20000, 60000 ][ L.fails - 1 ];
    if ( wait ) L.timer = setTimeout( () => { L.timer = 0; loadInBackground( name ); }, wait );
  } );
}

// Automatic detail on, or off: off pins the level now on screen, with the full moving picture.
function setAuto( on ) {
  auto = !! on;
  if ( auto ) {
    applyDetail( 'auto' );
  } else if ( viewer ) {
    if ( viewer.moveScale !== 1 ) { viewer.moveScale = 1; viewer.fpsMeter.drop(); }
    if ( viewer.level ) state.level = viewer.level;
  }
  syncControls();
}

function setLook( look ) { state.look = look === 'coded' ? 'coded' : 'natural'; viewer.setLook( state.look ); save( 'look' ); syncControls(); }
function setOutlines( on, persist = true ) { state.outlines = !! on; viewer.setOutlines( state.outlines ); if ( persist ) save( 'outlines' ); syncControls(); }
function applyTheme() { document.documentElement.setAttribute( 'data-theme', state.theme ); viewer?.setTheme( state.theme ); }

// ---- controls ----
function syncControls() {
  ui.setPressed( 'look-seg', 'look', state.look );
  ui.setPressed( 'lang-seg', 'lang', state.lang );
  ui.setPressed( 'stress-seg', 'stress', viewer ? viewer.stressCount : 1 );
  $( 'btn-outlines' ).setAttribute( 'aria-pressed', String( state.outlines ) );
  const bg = t( 'background' ) + ': ' + t( state.theme );
  $( 'btn-theme' ).setAttribute( 'aria-label', bg );
  $( 'btn-theme' ).title = bg;
  // developer read-out (dev=1): version · auto or pinned · level · triangles · moving picture size
  const tris = viewer?.levelTriangles;
  const loc = getLang() === 'vi' ? 'vi-VN' : 'en-GB';
  const bits = VERSION ? [ 'v' + VERSION ] : [];
  bits.push( auto ? 'auto' : 'pinned' );
  if ( tris ) bits.push( t( 'detail_' + state.level ), `${ tris.toLocaleString( loc ) } ${ t( 'triangles' ) }`, 'moving x' + ( viewer?.moveScale ?? 1 ) );
  $( 'tri-count' ).textContent = bits.join( ' · ' );
  document.title = SELFTEST && /SELFTEST/.test( document.title ) ? document.title : t( 'title' );
}

function wireControls() {
  document.querySelectorAll( '#look-seg button' ).forEach( ( b ) => b.addEventListener( 'click', () => setLook( b.dataset.look ) ) );
  document.querySelectorAll( '#lang-seg button' ).forEach( ( b ) => b.addEventListener( 'click', () => {
    state.lang = b.dataset.lang; setLang( state.lang ); applyText(); save( 'lang' ); syncControls();
    ui.refreshPartsList( manifest, viewer );
    onSelect( viewer.selected, true );
    refreshSpeedFacts();
    requestAnimationFrame( () => updateInsets() );
  } ) );
  // the views; "Reset" also brings every hidden part back
  document.querySelectorAll( '#views button' ).forEach( ( b ) => b.addEventListener( 'click', () => {
    if ( b.classList.contains( 'reset' ) ) viewer.reset(); else viewer.view( b.dataset.view );
  } ) );
  $( 'btn-outlines' ).addEventListener( 'click', () => setOutlines( ! state.outlines ) );
  $( 'btn-theme' ).addEventListener( 'click', () => { state.theme = state.theme === 'dark' ? 'light' : 'dark'; applyTheme(); save( 'theme' ); syncControls(); } );
  $( 'card-close' ).addEventListener( 'click', () => viewer.select( null ) );
  $( 'btn-hide' ).addEventListener( 'click', () => viewer.selected && viewer.hide( viewer.selected ) );
  $( 'btn-isolate' ).addEventListener( 'click', () => viewer.selected && viewer.isolate( viewer.selected ) );
  $( 'btn-showall' ).addEventListener( 'click', () => viewer.showAll() );
  // the line under the buttons: opens the parts list at the selected part
  $( 'keep-hint' ).addEventListener( 'click', () => {
    if ( $( 'parts-list' ).hidden ) setPartsOpen( true );
    if ( viewer.selected ) ui.scrollPartIntoView( viewer.selected );
  } );
  // memory tip: More / Less; the choice carries over to the next part (and is saved)
  $( 'card-tip-toggle' ).addEventListener( 'click', () => {
    state.tipOpen = ! state.tipOpen;
    save( 'tipOpen' );
    ui.renderCardTip( manifest.parts.find( ( p ) => p.id === viewer.selected ), state.tipOpen );
    updateInsets();
    ui.scrollPartIntoView( viewer.selected ); // the open list may have become shorter
  } );
  $( 'parts-toggle' ).addEventListener( 'click', () => setPartsOpen( $( 'parts-list' ).hidden ) );
  $( 'btn-speed' ).addEventListener( 'click', () => setSpeedOpen( $( 'speed' ).hidden ) );
  $( 'speed-close' ).addEventListener( 'click', () => setSpeedOpen( false ) );
  $( 'btn-run' ).addEventListener( 'click', () => runOne() );
  $( 'btn-runall' ).addEventListener( 'click', () => runAll() );
  $( 'btn-copy' ).addEventListener( 'click', copyReport );
  document.querySelectorAll( '#stress-seg button' ).forEach( ( b ) => b.addEventListener( 'click', () => {
    viewer.setStress( Number( b.dataset.stress ) ); syncControls(); refreshSpeedFacts();
  } ) );
  window.addEventListener( 'resize', () => { updateInsets( false ); refreshSpeedFacts(); } );
  window.addEventListener( 'keydown', ( e ) => {
    if ( e.key === 'Escape' ) { if ( ! $( 'speed' ).hidden ) setSpeedOpen( false ); else viewer.select( null ); }
  } );
  // keyboard on the focused model: arrows turn it, + and - zoom
  $( 'view' ).addEventListener( 'keydown', ( e ) => {
    if ( viewer.testing || e.altKey || e.ctrlKey || e.metaKey ) return;
    const step = 0.26;
    const k = { ArrowLeft: [ - step, 0, 1 ], ArrowRight: [ step, 0, 1 ], ArrowUp: [ 0, - step, 1 ], ArrowDown: [ 0, step, 1 ], '+': [ 0, 0, 0.85 ], '=': [ 0, 0, 0.85 ], '-': [ 0, 0, 1.18 ] }[ e.key ];
    if ( ! k ) return;
    e.preventDefault();
    viewer.nudge( ...k );
  } );
}

function setPartsOpen( open ) {
  $( 'parts-list' ).hidden = ! open;
  $( 'parts-toggle' ).setAttribute( 'aria-expanded', String( open ) );
  $( 'side' ).classList.toggle( 'parts-open', open );
  if ( open ) { ui.refreshPartsList( manifest, viewer ); if ( viewer.selected ) ui.scrollPartIntoView( viewer.selected ); }
  updateInsets();
}

let factsTimer = 0;
function setSpeedOpen( open ) {
  $( 'speed' ).hidden = ! open;
  $( 'btn-speed' ).setAttribute( 'aria-expanded', String( open ) );
  $( 'btn-speed' ).classList.toggle( 'on', open );
  $( 'side' ).style.visibility = open ? 'hidden' : '';
  clearInterval( factsTimer );
  if ( open ) { refreshSpeedFacts(); factsTimer = setInterval( refreshSpeedFacts, 700 ); }
  updateInsets();
}

// A pick from the parts list brings the part back if it was hidden and selects it. While parts
// are kept ("Only this" was used) it joins them and all the parts shown are framed together
// (focusPart does that itself while keeping); otherwise the part is turned towards the user with
// the whole skull in view.
function pickFromList( id ) {
  const p = viewer.parts.get( id );
  if ( p?.hidden ) { p.hidden = false; viewer.applyVisibility(); viewer.emit( 'visibility' ); }
  viewer.select( id );
  viewer.focusPart( id );
}

function onSelect( id, quiet ) {
  const part = id ? manifest.parts.find( ( p ) => p.id === id ) : null;
  ui.renderCard( manifest, part, state.tipOpen );
  syncKeep();
  $( 'side' ).classList.toggle( 'has-card', !! part );
  ui.refreshPartsList( manifest, viewer );
  if ( id && ! quiet ) { ui.scrollPartIntoView( id ); hideHint(); }
  updateInsets();
}

// The card's line under the buttons follows what is shown; "Hide" is off while the selected part
// is the only one shown (the screen must never become empty that way).
// True when the line changed its form (see ui.renderKeepHint).
function syncKeep() {
  if ( ! viewer ) return false;
  const formChanged = ui.renderKeepHint( manifest, viewer );
  const sel = viewer.selected;
  $( 'btn-hide' ).disabled = !! sel && ui.shownParts( manifest, viewer ) === 1 && ! viewer.parts.get( sel )?.hidden;
  return formChanged;
}

// ---- pointer: tap to select, pen never orbits ----
function wirePointer() {
  const canvas = $( 'view' );
  const downs = new Map();
  let multi = false;
  const pens = new Set();
  const syncEnabled = () => { if ( ! viewer.testing ) viewer.controls.enabled = ! pens.size; };
  // capture phase on window runs before OrbitControls' own listener on the canvas
  window.addEventListener( 'pointerdown', ( e ) => {
    if ( e.pointerType === 'pen' && e.target === canvas ) {
      pens.add( e.pointerId );
      // capture the pen so its pointerup arrives even when it is lifted outside the window
      try { canvas.setPointerCapture( e.pointerId ); } catch ( err ) { /* synthetic or already gone */ }
      syncEnabled();
    } else if ( e.pointerType !== 'pen' && pens.size ) {
      pens.clear(); // a pen that never reported going up must not block mouse and touch
      syncEnabled();
    }
  }, true );
  const penUp = ( e ) => {
    if ( e.pointerType === 'pen' && pens.delete( e.pointerId ) ) syncEnabled();
  };
  canvas.addEventListener( 'lostpointercapture', penUp );
  canvas.addEventListener( 'pointerdown', ( e ) => {
    downs.set( e.pointerId, { x: e.clientX, y: e.clientY, t: e.timeStamp, button: e.button, pen: e.pointerType === 'pen' } );
    if ( downs.size > 1 ) multi = true;
  } );
  window.addEventListener( 'pointerup', ( e ) => {
    penUp( e );
    const d = downs.get( e.pointerId );
    downs.delete( e.pointerId );
    if ( d && ! multi && d.button === 0 && e.timeStamp - d.t <= 300 && Math.hypot( e.clientX - d.x, e.clientY - d.y ) <= 8 ) {
      // only a part changes the selection: a tap on empty space (often a slip while turning the
      // model) keeps the part and its card; the card's X (or Escape) closes it. A tap that moved
      // a pixel or two is still a tap: it picks where it went down, seen as it was then, and the
      // viewer puts back the framing (and a flight) it held. A pen tap has no gesture of its own.
      if ( ! viewer.testing ) {
        const id = viewer.tap( d.x, d.y, d.pen );
        if ( id ) viewer.select( id );
      }
    }
    if ( ! downs.size ) multi = false;
  } );
  // a palm resting on the screen is cancelled by the system, often only after the Pencil has
  // landed: with only pens left down, the Pencil's tap is a tap again
  window.addEventListener( 'pointercancel', ( e ) => {
    penUp( e );
    downs.delete( e.pointerId );
    if ( ! downs.size || [ ...downs.values() ].every( ( d ) => d.pen ) ) multi = false;
  } );
  // no page zoom, no double-tap zoom, no context menu on the model
  document.addEventListener( 'gesturestart', ( e ) => e.preventDefault() );
  document.addEventListener( 'dblclick', ( e ) => e.preventDefault() );
  canvas.addEventListener( 'contextmenu', ( e ) => e.preventDefault() );
}

// ---- layout: keep the skull in the middle of the free area ----
const lastSize = { w: 0, h: 0 }; // the app's size at the last call
function updateInsets( animate = true ) {
  const app = $( 'app' ).getBoundingClientRect();
  const W = app.width, H = app.height;
  // panels below the top bar start under it, however many rows it takes
  const barB = Math.round( $( 'topbar' ).getBoundingClientRect().bottom - app.top );
  document.documentElement.style.setProperty( '--bar-b', barB + 'px' );
  if ( ! viewer ) return;
  // the window's resize event comes before the canvas' own resize observer: take the new canvas
  // size first, so a turned iPad is framed for its new shape (returns at once when unchanged)
  viewer.resize();
  const portrait = matchMedia( '(orientation: portrait) and (max-width: 1100px)' ).matches;
  const rect = ( el ) => ( el && ! el.hidden && el.getClientRects().length ? el.getBoundingClientRect() : null );
  const speed = rect( $( 'speed' ) );
  const card = rect( $( 'card' ) );
  const list = $( 'parts-list' ).hidden ? null : rect( $( 'parts' ) );
  let left = 0, right = 0, top = barB + 6, bottom = 0;
  if ( portrait ) {
    // views and tools sit in one row under the top bar; panels form a bottom sheet
    top = Math.max( $( 'views' ).getBoundingClientRect().bottom, $( 'tools' ).getBoundingClientRect().bottom ) - app.top + 6;
    const tops = [ speed, card, list ].filter( Boolean ).map( ( r ) => r.top );
    tops.push( $( 'parts' ).getBoundingClientRect().top );
    bottom = H - ( Math.min( ...tops ) - app.top ) + 6;
  } else {
    left = $( 'views' ).getBoundingClientRect().right - app.left + 6;
    const lefts = [ speed, card, list ].filter( Boolean ).map( ( r ) => r.left - app.left );
    right = lefts.length ? W - Math.min( ...lefts ) + 6 : 0;
  }
  const prev = viewer.insets;
  viewer.setInsets( { left, right, top, bottom }, animate );
  // a part framed from the list or select=, or the parts shown on their own ("Only this", and the
  // parts added to it from the list), stay framed when the free area changes (the card grows with
  // "more", the tips arrive, the list opens, the iPad turns) or the window changes shape with the
  // same insets (a laptop window, an iPad in Split View), until the user moves the camera
  const resized = W !== lastSize.w || H !== lastSize.h;
  lastSize.w = W; lastSize.h = H;
  const changed = resized || [ 'left', 'right', 'top', 'bottom' ].some( ( k ) => Math.abs( ( prev[ k ] || 0 ) - viewer.insets[ k ] ) > 0.5 );
  if ( changed && ! viewer.testing && viewer.level ) {
    if ( viewer.framed ) viewer.reframe( animate ? 350 : 0 );
    else if ( viewer.focusId && viewer.focusId === viewer.selected ) viewer.focusPart( viewer.focusId, animate ? 350 : 0 );
  }
}

// ---- hint toast ----
let hintTimer = 0;
function showHint() {
  const h = $( 'hint' );
  if ( SELFTEST ) { h.hidden = true; return; }
  h.hidden = false;
  hintTimer = setTimeout( hideHint, 5000 );
}
function hideHint() {
  clearTimeout( hintTimer );
  const h = $( 'hint' );
  h.classList.add( 'fade' );
  setTimeout( () => { h.hidden = true; }, 320 );
}

// ---- URL presets for screenshots ----
function applyPanelPresets() {
  if ( params.get( 'panel' ) === 'parts' ) setPartsOpen( true );
  if ( params.get( 'panel' ) === 'speed' && DEV ) setSpeedOpen( true );
}
// Runs once the geometry is installed, before the first frame is drawn.
function applyViewPresets() {
  const hide = params.get( 'hide' );
  if ( hide ) viewer.setHidden( hide.split( ',' ) );
  // only=<part id>: that part on its own, like "Only this" on the name card
  const only = params.get( 'only' );
  if ( only && viewer.parts.has( only ) ) viewer.isolate( only );
  const stress = Number( params.get( 'stress' ) );
  if ( [ 2, 4, 8 ].includes( stress ) ) { viewer.setStress( stress, false ); syncControls(); }
  updateInsets( false );
  const v = params.get( 'view' );
  viewer.view( v || 'home', 0 );
  const zoom = Number( params.get( 'zoom' ) );
  const pan = ( params.get( 'pan' ) || '' ).split( ',' ).map( Number );
  const hasPan = pan.length === 3 && pan.every( Number.isFinite );
  if ( zoom > 0 || hasPan ) {
    const c = viewer.controls;
    const off = viewer.camera.position.clone().sub( c.target ).multiplyScalar( zoom > 0 ? zoom : 1 );
    if ( hasPan ) c.target.add( new THREE.Vector3( pan[ 0 ], pan[ 1 ], pan[ 2 ] ).multiplyScalar( 0.001 ) );
    viewer.camera.position.copy( c.target ).add( off );
    viewer.camera.lookAt( c.target );
    c.update();
  }
  const sel = params.get( 'select' );
  if ( sel && viewer.parts.has( sel ) ) {
    const p = viewer.parts.get( sel );
    if ( p.hidden ) { p.hidden = false; viewer.applyVisibility(); viewer.emit( 'visibility' ); }
    viewer.select( sel );
    // like picking from the list: turn the part towards the viewer (unless a view was asked for)
    if ( ! v && ! ( zoom > 0 ) && ! hasPan ) { updateInsets( false ); viewer.focusPart( sel, 0 ); }
  }
  viewer.requestRender();
}

// ---- speed panel ----
function speedFacts() {
  const v = viewer, r = v.renderer;
  const ms = ( x ) => ( Number.isFinite( x ) ? Math.round( x ) + ' ms' : '-' );
  return [
    [ 'Device pixel ratio', String( window.devicePixelRatio ) ],
    [ 'Ratio in use', `${ r.getPixelRatio() } (moving ${ v.lowRatio }, resting ${ v.highRatio })` ],
    [ 'Canvas', `${ r.domElement.width } x ${ r.domElement.height } px (${ v.width } x ${ v.height } CSS)` ],
    [ 'Antialias', v.antialias ? 'on' : 'off' ],
    [ 'GPU', String( v.gpuString() ) ],
    [ 'three.js', 'r' + THREE.REVISION ],
    [ 'Level', `${ v.level } (${ ( v.levelTriangles || 0 ).toLocaleString( 'en-GB' ) } triangles in the file)` ],
    [ 'Detail', detailLine() ],
    [ 'Last frame', `${ v.lastInfo.triangles.toLocaleString( 'en-GB' ) } triangles drawn (outlines included), ${ v.lastInfo.calls } draw calls, ${ v.lastRenderMs.toFixed( 2 ) } ms in render` ],
    [ 'Frame rate, moving', v.fpsMeter.value ? v.fpsMeter.value.toFixed( 1 ) + ' fps' + ( v.fpsMeter.live ? '' : ' (last movement)' ) : '-' ],
    [ 'Parts shown', `${ v.shownCount() } of ${ manifest.parts.length }` + ( v.stressCount > 1 ? `, ${ v.stressCount } copies` : '' ) ],
    [ 'First frame', timings.firstFrame ? ms( timings.firstFrame ) + ' after navigation start' : '-' ],
    [ 'Download', ms( timings.downloadMs ) + ( v.lastLoad ? ` (${ ( v.lastLoad.bytes / 1e6 ).toFixed( 2 ) } MB)` : '' ) ],
    [ 'Parse', ms( timings.parseMs ) ],
    [ 'Pick trees', v.treesReady ? `ready (${ ms( v.treeMs ) })` : 'building, plain raycasting' ],
    [ 'Shader', v.shaderPath + ( v.fallback ? '' : `, style ${ v.style }` ) ],
    [ 'Outlines', v.outlines ? 'on' : 'off' ],
    [ 'Context lost / restored', `${ v.contextLost } / ${ v.contextRestored }` ],
    [ 'Previous visit', S.prevCrash ? 'ended unexpectedly' : 'closed normally' ],
  ];
}
// the governor's snapshot in one line
function detailLine() {
  if ( ! governor ) return '-';
  const now = performance.now(), s = governor.snapshot( now );
  const marks = [];
  for ( const [ k, n ] of Object.entries( s.marks.strikes ) ) if ( n ) marks.push( 'strike ' + k );
  for ( const [ k, m ] of Object.entries( s.marks.heavy ) ) if ( m?.active ) marks.push( 'heavy ' + k + ' ' + Math.ceil( ( m.until - now ) / 60000 ) + ' min' );
  for ( const [ k, m ] of Object.entries( s.marks.useless ) ) if ( m?.active ) marks.push( k + ' useless ' + Math.ceil( ( m.until - now ) / 60000 ) + ' min' );
  const off = Object.entries( s.available ).filter( ( [ , ok ] ) => ! ok ).map( ( [ k ] ) => k );
  return `${ auto ? 'auto' : 'pinned' }, L ${ s.level }, moving x${ s.scale }, ${ s.mode }, evidence ${ ( s.evidenceMs / 1000 ).toFixed( 1 ) } s`
    + ( marks.length ? ', ' + marks.join( ', ' ) : '' ) + ( off.length ? ', unavailable ' + off.join( ' ' ) : '' )
    + `, in memory ${ LEVELS.filter( ( l ) => viewer.loaded( l ) ).join( ' ' ) }` + guardLine();
}
// the crash guard: the levels proved on this device, the ones left alone (days left), the marker
function guardLine() {
  if ( ! guard.on ) return ', guard off';
  const g = guard.state(), now = Date.now();
  const bad = Object.entries( g.bad ).filter( ( [ , b ] ) => b.until > now ).map( ( [ k, b ] ) => k + ' ' + Math.ceil( ( b.until - now ) / 86400000 ) + ' d' );
  const held = g.off.filter( ( k ) => ! g.banned.includes( k ) );
  return ', proved ' + ( g.ok.join( ' ' ) || 'none' ) + ( bad.length ? ', bad ' + bad.join( ' ' ) : '' ) + ( held.length ? ', held back ' + held.join( ' ' ) : '' )
    + ( g.risk ? ', at risk ' + g.risk : '' );
}
function refreshSpeedFacts() {
  if ( ! viewer || $( 'speed' ).hidden ) return;
  ui.renderFacts( $( 'speed-facts' ), speedFacts() );
}

// One measurement; the caller holds the lock.
// It runs with the full moving picture; the governor's picture size comes back afterwards.
async function measure( moveSec = 6, restSec = 3 ) {
  const was = speedRunning;
  speedRunning = true;
  viewer.moveScale = 1;
  let r;
  try {
    r = await runSpeedTest( viewer, { moveSec, restSec, onStatus: ( s ) => { $( 'speed-status' ).textContent = s; } } );
  } finally {
    speedRunning = was;
    viewer.moveScale = auto && ! was ? governor.scale : 1;
    viewer.fpsMeter.drop();
  }
  results.push( r );
  ui.renderResults( results );
  $( 'speed-status' ).textContent = r.valid ? 'Done.' : 'Done, but animation frames stalled: this result is not valid (marked "timer").';
  refreshSpeedFacts();
  return r;
}

async function runOne( moveSec = 6, restSec = 3 ) {
  if ( busy ) return null;
  lock( true );
  try { return await measure( moveSec, restSec ); } finally { lock( false ); }
}

async function runAll() {
  if ( busy ) return;
  lock( true );
  const keep = { level: viewer.level, outlines: state.outlines };
  speedRunning = true;
  try {
    for ( const level of LEVELS ) {
      await loadLevel( level );
      for ( const outl of [ true, false ] ) {
        setOutlines( outl, false );
        await new Promise( ( r ) => setTimeout( r, 250 ) );
        await measure();
      }
    }
    $( 'speed-status' ).textContent = 'Run all: done.';
  } catch ( e ) {
    $( 'speed-status' ).textContent = 'Run all stopped: ' + ( e && e.message );
  } finally {
    setOutlines( keep.outlines, false );
    speedRunning = false;
    // automatic detail: the level the governor wants (from memory); pinned: the level as before
    if ( auto ) { viewer.moveScale = governor.scale; applyDetail( 'speed test' ); }
    else try { if ( viewer.level !== keep.level ) await loadLevel( keep.level ); } catch ( e ) { showLoadError( keep.level, e ); }
    lock( false );
  }
}

async function copyReport() {
  const text = formatReport( speedFacts(), results );
  const ta = $( 'speed-report' );
  ta.value = text;
  ta.hidden = false;
  let ok = false;
  try { await navigator.clipboard.writeText( text ); ok = true; } catch ( e ) {
    // iOS: select() alone does not select a read-only textarea; setSelectionRange does
    ta.focus();
    ta.select();
    ta.setSelectionRange( 0, text.length );
    try { ok = document.execCommand( 'copy' ); } catch ( e2 ) { ok = false; }
  }
  $( 'speed-status' ).textContent = ok ? 'Copied to the clipboard.' : 'Copy failed: select the text below and copy it.';
}

export { state, nameOf };
