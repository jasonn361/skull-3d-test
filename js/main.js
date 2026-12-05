// Start-up and wiring between the 3D view and the page controls.
import { Viewer, THREE } from './viewer.js';
import { initText, setLang, getLang, t, applyText, nameOf } from './i18n.js';
import * as ui from './ui.js';
import { runSpeedTest, formatReport } from './speedtest.js';
import { shared } from './cel-material.js';
import { loadTips } from './tips.js';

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
const state = { ...prefs, level: 'medium' };
const urlOverrides = {
  lang: oneOf( params.get( 'lang' ), [ 'vi', 'en' ] ),
  look: oneOf( params.get( 'look' ), [ 'natural', 'coded' ] ),
  theme: oneOf( params.get( 'bg' ), [ 'dark', 'light' ] ),
  outlines: params.has( 'outline' ) ? params.get( 'outline' ) !== '0' : null,
  level: oneOf( params.get( 'level' ), LEVELS ),
  tipOpen: params.has( 'tip' ) ? params.get( 'tip' ) === '1' : null,
};
for ( const [ k, v ] of Object.entries( urlOverrides ) ) if ( v !== null ) state[ k ] = v;
// Saves only the setting the user just changed (URL presets stay out of storage).
const save = ( key ) => {
  if ( SELFTEST || ! key ) return;
  prefs[ key ] = state[ key ];
  try { localStorage.setItem( 'skull.settings', JSON.stringify( prefs ) ); } catch ( e ) { /* private mode */ }
};

const timings = { moduleStart: performance.now() };
let manifest, viewer;
const results = [];
let busy = false;

start().catch( ( e ) => {
  console.error( e );
  if ( ! viewer ) window.__skullFail?.( 'start failed: ' + ( e && e.message ) );
  else showLoadError( state.level, e );
} );

async function start() {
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
  window.skullApp = { viewer, manifest, state, setLevel, setLook, setOutlines, results, timings, tipsReady };
  viewer.setTheme( state.theme );
  viewer.setLook( state.look );
  viewer.setOutlines( state.outlines );
  viewer.on( 'select', onSelect );
  viewer.on( 'visibility', () => ui.refreshPartsList( manifest, viewer ) );
  let lostTimer = 0;
  viewer.on( 'context', ( c ) => {
    clearTimeout( lostTimer );
    if ( c.lost ) {
      ui.notice( t( 'context_lost' ), 0 );
      // iOS often never gives the context back: offer a reload
      lostTimer = setTimeout( () => ui.notice( t( 'context_failed' ), 0, { label: t( 'reload' ), fn: () => location.reload() } ), 6000 );
    } else ui.notice( t( 'context_restored' ), 2500 );
    refreshSpeedFacts();
  } );
  viewer.on( 'fallback', () => { ui.notice( t( 'fallback_note' ) ); refreshSpeedFacts(); } );
  viewer.on( 'firstframe', ( tm ) => {
    timings.firstFrame = tm;
    $( 'loading' ).hidden = true;
    ui.setProgress( null );
    showHint();
    refreshSpeedFacts();
  } );
  wireControls();
  wirePointer();
  applyPanelPresets();
  updateInsets( false );

  lock( true );
  try {
    await loadLevel( state.level, early );
  } finally { lock( false ); }
  applyViewPresets();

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
  ui.setProgress( 0.02 );
  try {
    const dl = await viewer.download( level, ( f ) => ui.setProgress( 0.02 + f * 0.93 ), early );
    const info = await viewer.install( level, dl );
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
async function setLevel( level ) {
  if ( ! LEVELS.includes( level ) || level === viewer.level || busy ) return;
  const first = ! viewer.level;
  lock( true );
  try {
    await loadLevel( level );
    if ( first ) applyViewPresets();
  } catch ( e ) {
    showLoadError( level, e );
  } finally { lock( false ); }
}
function showLoadError( level, e ) {
  console.warn( 'load failed', e );
  ui.notice( t( 'load_error' ), 0, { label: t( 'retry' ), fn: () => { ui.notice( '', 1 ); setLevel( level ); } } );
}
function lock( on ) {
  busy = on;
  document.querySelectorAll( '#detail-seg button' ).forEach( ( b ) => { b.disabled = on; } );
  [ 'btn-run', 'btn-runall' ].forEach( ( id ) => { $( id ).disabled = on; } );
}

function setLook( look ) { state.look = look === 'coded' ? 'coded' : 'natural'; viewer.setLook( state.look ); save( 'look' ); syncControls(); }
function setOutlines( on, persist = true ) { state.outlines = !! on; viewer.setOutlines( state.outlines ); if ( persist ) save( 'outlines' ); syncControls(); }
function applyTheme() { document.documentElement.setAttribute( 'data-theme', state.theme ); viewer?.setTheme( state.theme ); }

// ---- controls ----
function syncControls() {
  ui.setPressed( 'detail-seg', 'level', state.level );
  ui.setPressed( 'look-seg', 'look', state.look );
  ui.setPressed( 'lang-seg', 'lang', state.lang );
  ui.setPressed( 'stress-seg', 'stress', viewer ? viewer.stressCount : 1 );
  $( 'btn-outlines' ).setAttribute( 'aria-pressed', String( state.outlines ) );
  const bg = t( 'background' ) + ': ' + t( state.theme );
  $( 'btn-theme' ).setAttribute( 'aria-label', bg );
  $( 'btn-theme' ).title = bg;
  const tris = viewer?.levelTriangles;
  const loc = getLang() === 'vi' ? 'vi-VN' : 'en-GB';
  $( 'tri-count' ).textContent = tris ? `${ t( 'detail_' + state.level ) } · ${ tris.toLocaleString( loc ) } ${ t( 'triangles' ) }` : '';
  document.title = SELFTEST && /SELFTEST/.test( document.title ) ? document.title : t( 'title' );
}

function wireControls() {
  document.querySelectorAll( '#detail-seg button' ).forEach( ( b ) => b.addEventListener( 'click', () => setLevel( b.dataset.level ) ) );
  document.querySelectorAll( '#look-seg button' ).forEach( ( b ) => b.addEventListener( 'click', () => setLook( b.dataset.look ) ) );
  document.querySelectorAll( '#lang-seg button' ).forEach( ( b ) => b.addEventListener( 'click', () => {
    state.lang = b.dataset.lang; setLang( state.lang ); applyText(); save( 'lang' ); syncControls();
    ui.refreshPartsList( manifest, viewer );
    onSelect( viewer.selected, true );
    refreshSpeedFacts();
    requestAnimationFrame( () => updateInsets() );
  } ) );
  document.querySelectorAll( '#views button' ).forEach( ( b ) => b.addEventListener( 'click', () => viewer.view( b.dataset.view ) ) );
  $( 'btn-outlines' ).addEventListener( 'click', () => setOutlines( ! state.outlines ) );
  $( 'btn-theme' ).addEventListener( 'click', () => { state.theme = state.theme === 'dark' ? 'light' : 'dark'; applyTheme(); save( 'theme' ); syncControls(); } );
  $( 'card-close' ).addEventListener( 'click', () => viewer.select( null ) );
  $( 'btn-hide' ).addEventListener( 'click', () => viewer.selected && viewer.hide( viewer.selected ) );
  $( 'btn-isolate' ).addEventListener( 'click', () => viewer.selected && viewer.isolate( viewer.selected ) );
  $( 'btn-showall' ).addEventListener( 'click', () => viewer.showAll() );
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

function pickFromList( id ) {
  const p = viewer.parts.get( id );
  if ( p?.hidden ) { p.hidden = false; viewer.applyVisibility(); viewer.emit( 'visibility' ); }
  viewer.select( id );
  viewer.focusPart( id );
}

function onSelect( id, quiet ) {
  const part = id ? manifest.parts.find( ( p ) => p.id === id ) : null;
  ui.renderCard( manifest, part, state.tipOpen );
  $( 'side' ).classList.toggle( 'has-card', !! part );
  ui.refreshPartsList( manifest, viewer );
  if ( id && ! quiet ) { ui.scrollPartIntoView( id ); hideHint(); }
  updateInsets();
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
    downs.set( e.pointerId, { x: e.clientX, y: e.clientY, t: e.timeStamp, button: e.button } );
    if ( downs.size > 1 ) multi = true;
  } );
  window.addEventListener( 'pointerup', ( e ) => {
    penUp( e );
    const d = downs.get( e.pointerId );
    downs.delete( e.pointerId );
    if ( d && ! multi && d.button === 0 && e.timeStamp - d.t <= 300 && Math.hypot( e.clientX - d.x, e.clientY - d.y ) <= 8 ) {
      if ( ! viewer.testing ) viewer.select( viewer.pick( e.clientX, e.clientY ) );
    }
    if ( ! downs.size ) multi = false;
  } );
  window.addEventListener( 'pointercancel', ( e ) => { penUp( e ); downs.delete( e.pointerId ); if ( ! downs.size ) multi = false; } );
  // no page zoom, no double-tap zoom, no context menu on the model
  document.addEventListener( 'gesturestart', ( e ) => e.preventDefault() );
  document.addEventListener( 'dblclick', ( e ) => e.preventDefault() );
  canvas.addEventListener( 'contextmenu', ( e ) => e.preventDefault() );
}

// ---- layout: keep the skull in the middle of the free area ----
function updateInsets( animate = true ) {
  const app = $( 'app' ).getBoundingClientRect();
  const W = app.width, H = app.height;
  // panels below the top bar start under it, however many rows it takes
  const barB = Math.round( $( 'topbar' ).getBoundingClientRect().bottom - app.top );
  document.documentElement.style.setProperty( '--bar-b', barB + 'px' );
  if ( ! viewer ) return;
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
  // a part framed from the list or select= stays framed when the free area changes (the card
  // grows with "more", the tips arrive, the list opens, the iPad turns), until the user moves the camera
  const changed = [ 'left', 'right', 'top', 'bottom' ].some( ( k ) => Math.abs( ( prev[ k ] || 0 ) - viewer.insets[ k ] ) > 0.5 );
  if ( changed && viewer.focusId && viewer.focusId === viewer.selected && ! viewer.testing && viewer.level ) viewer.focusPart( viewer.focusId, animate ? 350 : 0 );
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
    [ 'Last frame', `${ v.lastInfo.triangles.toLocaleString( 'en-GB' ) } triangles drawn (outlines included), ${ v.lastInfo.calls } draw calls, ${ v.lastRenderMs.toFixed( 2 ) } ms in render` ],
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
function refreshSpeedFacts() {
  if ( ! viewer || $( 'speed' ).hidden ) return;
  ui.renderFacts( $( 'speed-facts' ), speedFacts() );
}

// One measurement; the caller holds the lock.
async function measure( moveSec = 6, restSec = 3 ) {
  const r = await runSpeedTest( viewer, { moveSec, restSec, onStatus: ( s ) => { $( 'speed-status' ).textContent = s; } } );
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
    try { if ( viewer.level !== keep.level ) await loadLevel( keep.level ); } catch ( e ) { showLoadError( keep.level, e ); }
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
