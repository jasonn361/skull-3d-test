// Start-up and wiring between the 3D view and the page controls.
import './page_lang.js'; // (window.PageLang; as a rule the page's head has loaded it already)
import { Viewer, THREE, partLayer } from './viewer.js';
import { initText, sidesText, setLang, getLang, t, textIn, applyText, nameOf, nameCap, fill, listOf } from './i18n.js';
import * as ui from './ui.js';
import { runSpeedTest, formatReport } from './speedtest.js';
import { shared } from './cel-material.js';
import { DetailGovernor } from './detail.js';
import { readMove } from './movesize.js';
import { StageTimer, timeLine, fasterApart } from './selftime.js';
import { Guard, GUARD_KEY, RISK_KEY, readGuard, offAt, firstLevel } from './guard.js';
import { PartsTree, checkTree, fallbackTree } from './tree.js';
import { DisplayMenu } from './menu.js';
import { RailArrows } from './rails.js';
import { SECTIONS, REGISTRY, chooseSection, sectionById, sectionFromRegion, homeOf } from './sections.js';
import { RegionPicker, LayerChips, LayerBar, OtherRegions, layerOf } from './region_picker.js';
import { FindIndex, loadShort, found as findLoaded } from './find_index.js';
import { loadAltNames, loadLatinNames, loadRelations, loadSectionContent, loadRenames, loaded as contentLoaded, mapId } from './content.js';
import { SectionCard } from './card.js';
import { readJson, readSpread, joinManifests, addTwins, allUrls } from './joined.js';
import { fetchRetry } from './net.js';
import { NextView } from './next_view.js';
import { nextTurn, byHand, afterPaint } from './turns.js';
import { CARTILAGE_COLOUR, isCartilage } from './tissue.js';
import { Themes } from './themes.js';
import { Home, partPicture } from './home.js';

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
// the release number MAJOR.MINOR.PATCH (VERSIONING.md); builds before 9.0.0 only had the skull-version stamp
const VERSION = document.querySelector( 'meta[name="app-version"]' )?.content || document.querySelector( 'meta[name="skull-version"]' )?.content || '';
if ( DEV ) document.documentElement.classList.add( 'dev' );

const section = chooseSection( S.section );
// renames.json (tools/ID-RULES.md), early: a saved selection or a select= link may name a retired id
loadRenames();
// alt_names.json: the "còn gọi: …" line under a Vietnamese name; a card drawn before it arrived is redrawn
loadAltNames().then( ( table ) => { if ( table?.size ) sectionCard?.refresh(); } );
// latin_names.json: the "Tên Latin: …" / "Latin: …" line; a card drawn before it arrived is redrawn
loadLatinNames().then( ( table ) => { if ( table?.size ) sectionCard?.refresh(); } );
const SETTINGS_KEY = 'skull.settings';
// The look of the app: light, dark, or "auto" = as the device is set (and it follows the device while the page is open)
const THEME_MODES = [ 'light', 'dark', 'auto' ];
const deviceDark = ( () => { try { return window.matchMedia?.( '(prefers-color-scheme: dark)' ) || null; } catch ( e ) { return null; } } )();
const lookOf = ( mode ) => ( mode === 'light' || mode === 'dark' ? mode : deviceDark?.matches ? 'dark' : 'light' );
const objectRecord = ( value ) => value && typeof value === 'object' && ! Array.isArray( value ) ? value : {};

function readSettings() {
  try { return objectRecord( JSON.parse( localStorage.getItem( SETTINGS_KEY ) || '{}' ) ); }
  catch ( e ) { return {}; }
}
function applyPalette( manifest ) {
  for ( const p of [ ...manifest.parts, ...( manifest.auxParts || [] ) ] ) if ( isCartilage( p ) ) p.color = p.natural = CARTILAGE_COLOUR;
  if ( ! section.toothPalette ) return;
  for ( const p of manifest.parts ) {
    if ( p.fdi ) {
      const n = p.fdi % 10;
      p.color = section.toothPalette[ n <= 2 ? 'incisor' : n === 3 ? 'canine' : n <= 5 ? 'premolar' : 'molar' ];
    } else {
      p.color = section.palette[ p.id.replace( /_[lr]$/, '' ) ] || p.color;
    }
  }
}

// ---- settings: localStorage, then URL presets (URL presets are not saved) ----
const prefs = ( () => {
  const s = readSettings();
  return {
    lang: window.PageLang.kept, // the one kept on this device, or the start: English on a new device (js/page_lang.js)
    look: s.look === 'coded' ? 'coded' : 'natural',
    outlines: s.outlines !== false,
    // the look: `themeMode` is the choice made (light, dark, auto), kept only once one was made; without it the
    // page follows the device. `theme` is the look last chosen by name (older copies of the app read it). They wrote
    // their own start, "dark", along with every other setting, so "dark" there says nothing, but "light" was a
    // tap on Light: it stays (index.html, credits.html and cai-dat.html read the two the same way).
    theme: s.theme === 'light' ? 'light' : 'dark',
    themeMode: oneOf( s.themeMode, THEME_MODES ) || ( s.theme === 'light' ? 'light' : undefined ),
    tipOpen: s.tipOpen === true, // memory tip on the name card: "more" left open last time
    open: readOpen( s.open ), // the parts tree's open groups, per section: { skull: [ group ids ] }
  };
} )();
// Automatic detail (see applyDetail): the governor's state from the last visit and what the
// device taught it, { v: 2, L, s, h: { 'L,s': n }, u: [ nScale, nLevel ] } (the counts of its
// marks); an older { v: 1, L, s } is still read. The whole state is ignored when L or s is
// malformed; the governor checks the counts piece by piece. The inline script in index.html
// reads L the same way.
const DETAIL_KEY = section.detailKey;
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
// The moving picture's steps (js/movesize.js): what this device learned in this view, kept beside the detail
// state, { v: 1, t: { d, f, n, h }, p: { d, f, n, h } } (plain movement, a Play's frames). The self-test reads
// and stores nothing.
const MOVE_KEY = DETAIL_KEY.replace( /\.detail$/, '' ) + '.move';
const savedMove = SELFTEST ? null : ( () => { try { return readMove( localStorage.getItem( MOVE_KEY ) ); } catch ( e ) { return null; } } )();
let movedKey = null; // the text of the steps last stored, or this visit began with (see saveMove)
let stageTimer = null; // the app times its own frame once per view, while the page is left alone (js/selftime.js)
const studySettings = readSettings();
const state = {
  ...prefs,
  section: section.id,
  ghost: studySettings.ghost === 'off' ? 'off' : 'faint',
  bothSides: studySettings.bothSides !== false, // the opposite arm and leg are shown, in every view and in movements
  // every visit opens on Core (the textbook landmarks); All lasts only for the visit it was chosen in
  depth: 'core',
  crude: studySettings.crude !== false,
  restPale: studySettings.restPale === true, // "Only this": the other layers stand pale round the part (else hidden)
  // (redesign) wide, the parts list stands beside the rail unless it was folded away (kept on this device)
  listFolded: studySettings.listFolded === true,
  level: firstModel( null, SELFTEST, savedDetail, [] ),
};
const urlOverrides = {
  lang: oneOf( params.get( 'lang' ), [ 'vi', 'en' ] ),
  look: oneOf( params.get( 'look' ), [ 'natural', 'coded' ] ),
  theme: oneOf( params.get( 'bg' ), [ 'dark', 'light' ] ),
  outlines: params.has( 'outline' ) ? params.get( 'outline' ) !== '0' : null,
  level: oneOf( params.get( 'level' ), LEVELS ),
  tipOpen: params.has( 'tip' ) ? params.get( 'tip' ) === '1' : null,
  ghost: oneOf( params.get( 'ghost' ), [ 'faint', 'off' ] ),
  bothSides: params.has( 'both' ) ? params.get( 'both' ) !== '0' : null,
};
for ( const [ k, v ] of Object.entries( urlOverrides ) ) if ( v !== null ) state[ k ] = v;
// (bg= in the address is the look of this visit; else the choice made; else as the device)
state.themeMode = urlOverrides.theme || prefs.themeMode || 'auto';
state.theme = lookOf( state.themeMode );
// automatic detail is on unless level= in the address pins a level, or the self-test runs (it
// pins Medium unless level= says otherwise)
let auto = ! urlOverrides.level && ! SELFTEST;
// The crash guard (js/guard.js): a level that ended the page on an earlier visit is left alone
// for a while. Off, completely, with level= in the address (a level= in the address must always work)
// and in the self-test (its own cases switch it on through a test hook).
const storageOf = ( name ) => { try { return window[ name ]; } catch ( e ) { return null; } };
function sectionStorage( name, guardKey, sectionKey ) {
  const store = storageOf( name );
  if ( ! store || guardKey === sectionKey ) return store;
  const keyOf = ( key ) => key === guardKey ? sectionKey : key;
  return {
    getItem: ( key ) => store.getItem( keyOf( key ) ),
    setItem: ( key, value ) => store.setItem( keyOf( key ), value ),
    removeItem: ( key ) => store.removeItem( keyOf( key ) ),
  };
}
const guard = new Guard( { on: ! urlOverrides.level && ! SELFTEST,
  local: sectionStorage( 'localStorage', GUARD_KEY, section.guardKeys.guard ),
  session: sectionStorage( 'sessionStorage', RISK_KEY, section.guardKeys.risk ),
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
// Saves only the setting the user just changed (URL presets stay out of storage). The text it
// writes is noted (skullApp.savedSettings); the self-test stores nothing, it only notes the text.
let savedSettings = null;
const save = ( key ) => {
  if ( ! key ) return;
  prefs[ key ] = state[ key ];
  savedSettings = JSON.stringify( { ...prefs, ...readSettings(), [ key ]: state[ key ] } );
  if ( SELFTEST ) return;
  try { localStorage.setItem( SETTINGS_KEY, savedSettings ); } catch ( e ) { /* private mode */ }
};
// The saved open groups: an object of section id -> list of group ids; anything else is left out,
// value by value (the ids are checked against the tree when it is built).
function readOpen( v ) {
  const out = {};
  if ( ! v || typeof v !== 'object' || Array.isArray( v ) ) return out;
  for ( const [ k, list ] of Object.entries( v ) ) {
    if ( Array.isArray( list ) ) out[ k ] = [ ...new Set( list.filter( ( x ) => typeof x === 'string' && x ) ) ];
  }
  return out;
}

const timings = { moduleStart: performance.now() };
const SLOW_MODEL_MS = 45000; // the model's notice (slowModel)
let slowTimer = 0;
let slowNote = null; // the notice's first line while it is up
let manifest, viewer, governor;
let tree, menu, sectionMenu, langMenu, layerMenu, sectionCard, treeReady; // the parts tree (tree.js) and the menus (menu.js): Display, the regions, the languages, the layers (a phone)
let themes = null; // the background chosen (js/themes.js)
const closeMenus = ( but = null ) => { for ( const m of [ menu, sectionMenu, langMenu, layerMenu ] ) if ( m && m !== but ) m.close(); };
let railArrows = null; // the spread's arrows (js/rails.js)
let treeLayers = null; // content/layers.json: null = not asked for, undefined = on its way
let layersLoad = null; // its promise (the tree's layer headings, the picker's and the layer buttons' names)
let picker, chips, others; // the region picker, the layer buttons, the search in other regions (region_picker.js)
let treeBuilds = 0; // how many times its rows were built (the self-test reads it: once on a plain visit)
const results = [];
const featureHandles = [];
let busy = false;

// A file that did not arrive (the manifest, a module loaded later) is the connection, not the
// device: the card of kind 'timeout' ("did not load this time ... reload").
const NET_FAULT = /failed to fetch|load failed|networkerror|dynamically imported module|importing a module script failed/i;
start().catch( ( e ) => {
  clearTimeout( slowTimer );
  console.error( e );
  const net = !! e && ( e.net === true || NET_FAULT.test( String( e.message || '' ) ) );
  if ( ! viewer ) window.__skullFail?.( 'start failed: ' + ( e && e.message ), net ? 'timeout' : undefined );
  else showLoadError( state.level, e );
} );

// a JSON file of the page; a failure to get it (no answer, an HTTP error, a body cut short) is
// marked as the connection's (e.net)
async function fetchJson( url ) {
  try {
    const r = await fetchRetry( url, { cache: 'no-cache' } );
    if ( ! r.ok ) throw new Error( url + ': HTTP ' + r.status );
    return await r.json();
  } catch ( e ) {
    const err = e instanceof Error ? e : new Error( String( e ) );
    err.net = true;
    throw err;
  }
}

// (2026-12-18) The members' models lists of a view made of regions. A layer (a member region with status
// "member": muscles, nerves, ligaments, the larynx cartilages) whose list cannot be had even after the retries
// is left out of the view: the section is made again from the members that came, the rest of the app starts as
// usual, and a small note says which layer is missing with a "Try again". A region's own bones (status
// "ready") still stop the start, as before. Notes are filed under each part's home region, so nothing of them changes.
// early: the inline script's requests for a region that brings member regions with it (the skull): its own list is one
async function readMemberLists( early ) {
  let got = await Promise.allSettled( section.manifestUrl.map( ( url, i ) => ( early && ! i ? early.manifest.catch( () => fetchJson( url ) ) : fetchJson( url ) ) ) );
  const members = section.members || [];
  // (2026-12-21) the hidden bones a Play needs (auxMembers, after the members): one that cannot be had is left out
  // quietly (that Play then moves what is in the view, as before)
  const aux = section.auxMembers || [];
  if ( aux.length ) {
    const n = members.length, keepAux = aux.filter( ( m, i ) => got[ n + i ].status === 'fulfilled' );
    if ( keepAux.length < aux.length ) {
      const base = section.manifestUrl.slice( 0, n ), level = section.levelUrl;
      got = [ ...got.slice( 0, n ), ...got.slice( n ).filter( ( g ) => g.status === 'fulfilled' ) ];
      section.manifestUrl = [ ...base, ...keepAux.map( ( m ) => m.manifestUrl ) ];
      section.levelUrl = ( l ) => [ ...level( l ).slice( 0, n ), ...keepAux.map( ( m ) => m.levelUrl( l ) ) ];
      section.auxMembers = keepAux;
    }
  }
  const lost = members.filter( ( m, i ) => got[ i ].status === 'rejected' );
  if ( ! lost.length ) return got.map( ( g ) => g.value );
  const firstError = got.find( ( g ) => g.status === 'rejected' ).reason;
  const region = ( REGISTRY.regions || [] ).find( ( r ) => r.id === section.id );
  if ( lost.some( ( m ) => m.status !== 'member' ) || ! region || lost.length === members.length ) throw firstError;
  const keep = members.filter( ( m ) => ! lost.includes( m ) );
  const has = ( layer ) => keep.some( ( m ) => ( m.layers || [] ).includes( layer ) );
  const rebuilt = sectionFromRegion( { ...region, members: keep.map( ( m ) => m.id ), layers: ( region.layers || [ 'bone' ] ).filter( has ) }, REGISTRY.regions );
  // (packed: the view's own files, its ghost, come as the whole view's do)
  for ( const k of [ 'default', 'guardKeys', 'detailKey', 'labelKey', 'titleKey', 'packed' ] ) delete rebuilt[ k ];
  Object.assign( section, rebuilt );
  for ( const m of lost ) console.warn( 'layer left out:', m.id, got[ members.indexOf( m ) ].reason?.message );
  noteSkipped( lost.map( ( m ) => m.id ) );
  return got.filter( ( g ) => g.status === 'fulfilled' ).map( ( g ) => g.value );
}

// The note for layers left out (their names in the page's language), shown once the model is on screen so that
// no loading notice takes its place; "Try again" loads the page again (the same view, the same settings).
const skippedLayers = new Set();
let skippedShown = false;
const SKIP_NAMES = { cartilage: { vi: 'sụn', en: 'cartilage' }, muscle: { vi: 'cơ', en: 'muscle' }, ligament: { vi: 'dây chằng', en: 'ligament' },
  nerve: { vi: 'thần kinh', en: 'nerve' }, vessel: { vi: 'mạch máu', en: 'vessel' }, organ: { vi: 'tạng', en: 'organ' }, bone: { vi: 'xương', en: 'bone' } };
function noteSkipped( ids ) {
  for ( const id of ids ) skippedLayers.add( id );
  if ( viewer?.firstFrameAt ) showSkipped(); else if ( viewer && ! skippedShown ) viewer.on( 'firstframe', () => showSkipped() );
}
function showSkipped() {
  if ( ! skippedLayers.size ) return;
  skippedShown = true;
  const text = () => {
    const lang = getLang() === 'en' ? 'en' : 'vi';
    const names = [ ...new Set( [ ...skippedLayers ].map( ( id ) => ( REGISTRY.regions || [] ).find( ( r ) => r.id === id )?.layers?.[ 0 ] ) ) ]
      .map( ( l ) => SKIP_NAMES[ l ]?.[ lang ] ).filter( Boolean );
    return names.length ? t( names.length > 1 ? 'layer_skipped_many' : 'layer_skipped' ).replace( '{layers}', listOf( names, lang ) ) : t( 'layer_skipped_any' );
  };
  ui.notice( text, 0, { label: () => t( 'retry' ), fn: () => location.reload() } );
}

function featureAction( name, ...args ) {
  for ( const feature of featureHandles ) {
    const result = feature[ name ]?.( ...args );
    if ( result ) return result;
  }
}

async function start() {
  // no level is allowed (the 3D model ended the page on earlier visits): the guard's own card with
  // its "Try again now" button (the inline script has shown it already, without downloading
  // anything), and nothing else runs
  if ( ! state.level ) { window.__skullFail?.( 'the 3D model ended the page on earlier visits', 'guard' ); return; }
  if ( S.failed ) return; // the watchdog already showed the "no 3D" card
  // the model not on screen 45 s after the 3D code started (a model file that is only slow): a calm
  // notice in both languages, Vietnamese first, that stays until the model arrives
  slowTimer = setTimeout( slowModel, Math.max( 0, timings.moduleStart + SLOW_MODEL_MS - performance.now() ) );
  // shot=WxH pins the app to a fixed CSS size (headless screenshots resize the
  // viewport just before capture without running scripts, which would stretch the canvas)
  const shot = ( params.get( 'shot' ) || '' ).match( /^(\d+)x(\d+)$/ );
  if ( shot ) Object.assign( $( 'app' ).style, { right: 'auto', bottom: 'auto', width: shot[ 1 ] + 'px', height: shot[ 2 ] + 'px' } );
  const early = S.early;
  // (2026-12-18) a view made of regions: the members' models lists first, so that a layer whose list cannot
  // be had is left out of everything below (its tree, cards, landmarks, models)
  const memberLists = Array.isArray( section.manifestUrl ) ? await readMemberLists( early ) : null;
  // Prepare optional data alongside the base model without holding up its first frame.
  const featureLoads = ( section.featureModules || [] ).map( ( url ) => import( url )
    .then( ( module ) => module.prepareFeature( section, { level: state.level } ) )
    .catch( ( error ) => { console.warn( 'study feature not loaded:', error.message ); } ) );
  // the parts tree: fetched before the manifest is awaited, never waited for. Its rows are built
  // once, when the file arrives; only when the tree is needed before that (the drawer opens), or
  // when the file fails, one flat group per class is built instead (see needTree)
  const treeLoad = loadTreeFile();
  manifest = early && ! memberLists ? await early.manifest.catch( () => null ) : null;
  // (a region made of other regions, brief 64: its members' lists joined)
  if ( ! manifest ) manifest = Array.isArray( section.manifestUrl )
    ? joinManifests( section, memberLists ) : await fetchJson( section.manifestUrl );
  if ( ! memberLists ) addTwins( section, manifest ); // (the opposite arm or leg; a view of several regions has it already)
  timings.manifest = performance.now();
  applyPalette( manifest );
  initText( manifest.ui_text, section.modelStrings, state.bothSides );
  setLang( state.lang );
  applyTheme();
  // the background picture (Display menu); nothing is stored in the self-test
  themes = new Themes( { params, persist: ! SELFTEST, notice: ( key ) => ui.notice( t( key ), 5000 ) } );
  themes.mount( $( 'display-menu' ) );
  applyText();
  refreshTree(); // the count on the tab (the tree itself comes with its file)
  treeReady = treeLoad.then( ( d ) => buildTree( d ) );
  menu = new DisplayMenu( { button: $( 'btn-display' ), menu: $( 'display-menu' ), side: 'beside',
    onChange: ( open ) => { if ( open ) closeMenus( menu ); } } );
  // (redesign) the languages: a small menu beside the rail's language button
  langMenu = new DisplayMenu( { button: $( 'btn-lang' ), menu: $( 'lang-menu' ), side: 'beside', maxWidth: 232,
    onChange: ( open ) => { if ( open ) closeMenus( langMenu ); } } );
  layerMenu = new DisplayMenu( { button: $( 'btn-layers' ), menu: $( 'layer-pop' ), maxWidth: 300, onChange: ( open ) => { if ( open ) closeMenus( layerMenu ); } } );
  placeSettings( isPhone() );
  wireSectionControls();
  wireCutViews();
  // (twoCol: as placeCard last found it. Measured in the middle of a card being written, it cost a layout of the half-written card)
  if ( section.cardsUrl ) sectionCard = new SectionCard( { onSetting: saveStudySetting, onLayout: () => updateInsets(), twoCol: () => ! isWide() && $( 'card' ).classList.contains( 'two-col' ) } );
  // (a view of a whole region has landmarks and relations; a cut view, one part from the inside, has its notes alone)
  sectionCard?.expect( section.features?.includes( 'landmarks' ) ? [ 'landmarks', 'relations', 'notes' ] : [ 'notes' ] );
  syncControls();

  try {
    viewer = new Viewer( $( 'view' ), manifest, {
      section, layerOff: ( params.get( 'off' ) || '' ).split( ',' ).filter( ( l ) => /^[a-z_]+$/.test( l ) ),
      bothSides: state.bothSides, antialias: params.get( 'aa' ) !== '0', forceToon: params.get( 'shader' ) === 'toon', ink: params.get( 'ink' ) !== '0',
      inkMask: params.get( 'inkmask' ) !== '0', // (inkmask=0: the ink pass on the whole screen, to compare)
      ownPicture: params.get( 'own' ) !== '0', // (own=0: drawn straight into the browser's canvas, as before: js/picture.js)
      // (together=0: every part drawn on its own, to compare: js/together.js. So does a device that turned out to be faster that way)
      lighter: params.get( 'lighter' ) !== '0', // (js/lighter.js: 0 = every moving picture from the full lists)
      seen: params.get( 'seen' ) !== '0', // (js/seen.js: 0 = nothing is asked about which parts are hidden)
      awake: params.get( 'awake' ) !== '0', // (js/awake.js: 0 = the chip may put the model aside at any time)
      once: params.get( 'once' ) !== '0', // (js/once.js: 0 = while the model moves every part is drawn twice, for the outlines and for the picture)
      together: params.has( 'together' ) ? params.get( 'together' ) !== '0' : ! fasterApart( storageOf( 'localStorage' ), VERSION ),
      poses: params.get( 'poses' ) !== '0', // (poses=0: the engine does every frame of a Play itself: js/play_ahead.js)
      moveStart: savedMove,
      style: oneOf( params.get( 'style' ), [ 'a', 'b', 'c' ] ), debug: params.get( 'debug' ),
      stream: SELFTEST ? params.get( 'stream' ) === '1' : params.get( 'stream' ) !== '0',
      keepLevels: true, // levels stay in memory: changing level costs nothing visible
    } );
    viewer.keepAngle = regionsOf( section.id ).length > 1; // (several regions on: a pick from the list keeps the angle where the part shows from it)
    saveMove(); // (notes the moving picture's steps as this visit begins with them)
    // (selftime=0 in the address: no timing; selftime=1: also in a browser that draws in software, for the tests)
    stageTimer = new StageTimer( viewer, { id: section.id, version: VERSION, store: storageOf( 'localStorage' ),
      off: SELFTEST || params.get( 'selftime' ) === '0', force: params.get( 'selftime' ) === '1',
      // (busy: a note page or the new layout's Study page covers the model, or the developer's speed test runs)
      busy: () => notePageOpen || speedRunning || document.documentElement.dataset.page === 'home', onDone: () => refreshSpeedFacts() } );
    // a layer's model file that could not be had (the viewer drew the rest): the same note
    viewer.on( 'skipped', ( ids ) => noteSkipped( ids ) );
    if ( skippedLayers.size ) viewer.on( 'firstframe', () => showSkipped() );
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
  // the spread's data: asked for now, used when it is there (a spread that is on is worked out again)
  const spreadReady = loadSpreadFile().then( ( d ) => { if ( d ) viewer.setSpreadData( d ); return d; } );
  // (a view that goes on from another one: the text is read at once. The old page's picture stands there until the picked
  // part's card and its landmarks are back too, endCover)
  const text = sectionCard && window.__skull?.cover?.holds() ? loadSectionContent( section ) : null;
  text?.catch( () => {} ); // (told below)
  const contentReady = sectionCard ? new Promise( ( resolve ) => {
    viewer.on( 'firstframe', () => {
      // Request study text once a frame has actually been drawn.
      queueMicrotask( () => ( text || loadSectionContent( section ) ).then( ( content ) => {
        sectionCard.content = content;
        onSelect( viewer.selected, true );
        refreshTree(); // the intro lines of the Parts panel come from the cards
        if ( tree && $( 'parts-search' ).value ) tree.setFilter( $( 'parts-search' ).value );
        resolve( content );
      }, ( error ) => { console.warn( 'study content not loaded:', error.message ); resolve( null ); } ) );
    } );
  } ) : Promise.resolve( null );
  // the memory tips come with the section's content (content/<pack>/tips.json, js/tips_view.js)
  const tipsReady = contentReady;
  const app = window.skullApp = { viewer, manifest, state, section, sectionCard, contentReady, setLevel, setLook, setOutlines, themes, results, timings, tipsReady, spreadReady, version: VERSION, pickFromList,
    // (another module's opening or closing of the parts list is not the student's own choice: it is not remembered)
    showHome: () => setPage( 'home' ),
    setPartsOpen: ( open ) => setPartsOpen( open, { remember: false } ), setDrawerOpen: ( open ) => setPartsOpen( open, { remember: false } ),
    restoreParts: () => setPartsOpen( listStays() && ! state.listFolded, { remember: false } ), openGroupCard, menu, sectionMenu, treeReady, WIDE, FEW, PHONE, switchUrl, endCover, prefetch,
    switchSection, regions: () => ( { picker, chips, others } ),
    // (redesign) a feature's own button stands in the side rail, above the gap ("Ôn tập": feat_review.js)
    topbar: { addButton: ( button ) => $( 'rail-gap' ).before( button ) },
    tree: { get data() { return needTree().data; }, build: ( d ) => buildTree( d ), get ui() { return needTree(); }, get builds() { return treeBuilds; } },
    get savedSettings() { return savedSettings; },
    sheet: { get height() { return ! isWide() && ! $( 'card' ).hidden ? cardState.sheet : null; }, heights: () => ( cardState.px ? { ...cardState.px } : null ) },
    detail: { get governor() { return governor; }, get auto() { return auto; }, setAuto, apply: applyDetail, get saved() { return savedKey; },
      restart: ( text ) => { startGovernor( readDetail( text ) ); applyDetail( 'restart' ); return governor.snapshot(); },
      guard: guardHook } };
  app.selfTime = stageTimer; // (js/selftime.js; the tests look at it)
  startPrefetch();
  viewer.setTheme( state.theme );
  viewer.setLook( state.look );
  // (a cut view is drawn without ink lines: its fine structures, the trabeculae, would be lost under them)
  viewer.setOutlines( state.outlines && ! section.cutOf, state.outlines );
  // (soft tissue, 2026-12-17) a muscle's action, played from its card (a new selection puts the model back at rest)
  if ( section.motionsUrl && sectionCard ) import( './motion_ui.js' ).then( ( m ) => { window.__motion = m.mountMotion( viewer, sectionCard, section.motionsUrl ); viewer.playAhead(); } ).catch( ( e ) => console.warn( 'motion not loaded:', e.message ) );
  // (2026-12-18) every joint's movements, played from the joint's card (content/joints.json)
  import( './joint_motion.js' ).then( ( m ) => { app.joints = m.mountJointMotion( viewer, app ); } ).catch( ( e ) => console.warn( 'joints not loaded:', e.message ) );
  viewer.on( 'select', ( id, moving ) => onSelect( id, false, moving ) );
  // (a tap's pick is told to the page a frame later, viewer.select: whatever she does next finds the page as the pick leaves it)
  for ( const type of [ 'pointerdown', 'keydown' ] ) window.addEventListener( type, () => viewer.tellNow(), true );
  // the free area is measured again only when the card's line under the buttons changed its form:
  // a measurement here, in the middle of a click's changes to the page, costs a forced layout
  viewer.on( 'sides', sidesChanged );
  viewer.on( 'visibility', () => { refreshTree(); const formChanged = syncKeep(), switched = syncRest(); onShownChanged(); if ( formChanged || switched ) updateInsets(); syncGuard(); } );
  // the marked view button (aria-pressed) follows the viewer
  viewer.on( 'viewname', syncViewMark );
  wireDetail();
  let lostTimer = 0;
  viewer.on( 'context', ( c ) => {
    clearTimeout( lostTimer );
    if ( c.lost ) {
      ui.notice( () => t( 'context_lost' ), 0 );
      // iOS often never gives the context back: offer a reload
      lostTimer = setTimeout( () => ui.notice( () => t( 'context_failed' ), 0, { label: () => t( 'reload' ), fn: () => location.reload() } ), 6000 );
    } else ui.notice( () => t( 'context_restored' ), 2500 );
    refreshSpeedFacts();
    syncGuard(); // nothing is drawn while the context is lost: the proving waits for it
  } );
  viewer.on( 'fallback', () => { ui.notice( () => t( 'fallback_note' ) ); refreshSpeedFacts(); } );
  // (2026-12-18) a layer turned on from elsewhere (a notes page of a part whose layer was off): the buttons follow
  viewer.on( 'layers', () => { chips?.sync(); layerBar?.sync(); syncStep(); } );
  layerBar?.sync(); // (the dots take the model's own colours now that the viewer is there)
  viewer.on( 'firstframe', ( tm ) => {
    timings.firstFrame = tm;
    clearTimeout( slowTimer );
    if ( section.ghost && state.ghost === 'faint' ) queueMicrotask( updateGhost );
    slowModelDone();
    $( 'loading' ).hidden = true;
    ui.setProgress( null );
    // (a view that goes on with one layer more: she knows how to pick a part)
    if ( window.__skull?.cover?.holds() ) $( 'hint' ).hidden = true; else showHint();
    endCover();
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
  booting = false;
  // the web font arrives after the first layout: the widths it changes are measured again
  document.fonts?.ready?.then( () => { viewsWidth.clear(); fitTitle(); updateInsets( false, false ); restOfFonts(); }, () => {} );

  lock( true );
  try {
    await loadLevel( state.level, early );
  } finally { lock( false ); }
  applyViewPresets();
  syncViewMark( viewer.viewName() );
  applyDetail( 'start' );

  const host = { params, savedSettings: studySettings, setSetting: saveStudySetting, selectPart, jumpTo, jumpToMark, findUnloaded, openFound, openWhole,
    layout: updateInsets, startFraming: framingStarts, refreshCard: ( soon = false ) => onSelect( viewer.selected, true, soon ),
    // stage 3a: the sheet's height by name; the flag of an open note page (E3); the tree's marks
    sheetTo: ( name ) => { if ( ! isWide() && ! $( 'card' ).hidden && cardState.px ) sheetTo( name ); },
    setNotePage: ( open ) => { notePageOpen = !! open; if ( ! open ) { viewer.fpsMeter.drop(); updateInsets( false ); } syncGuard(); syncRail(); },
    refreshTree, closeMenus: () => closeMenus(),
    // (redesign) the answers changed: the marks of the parts list are read again
    progressChanged: readProgress,
    revealCard: () => {
      if ( isWide() && $( 'card' ).classList.contains( 'folded' ) ) setFold( false );
      else if ( ! isWide() && cardState.sheet === 'peek' ) sheetTo( 'half' );
    } };
  // Relations ("Liên quan"): a section that content/packs.json lists gets the tab. The list is
  // asked for after the first frame and the feature's code only when the section is listed, so
  // a section without a pack downloads one small file and nothing else.
  app.relationsReady = ( async () => {
    try {
      if ( ! viewer.firstFrameAt ) await new Promise( ( resolve ) => viewer.on( 'firstframe', resolve ) );
      const content = await contentReady;
      if ( SELFTEST && params.get( 'packs' ) ) section.packsUrl = 'test-assets/' + params.get( 'packs' ).replace( /[^\w-]/g, '' ) + '/packs.json';
      const near = window.SkullMix?.membersOf( REGISTRY, regionsOf( section.id ), window.SkullMix.LAYERS ) || [];
      // (a member region's parts, the leg's muscles, are of the regions it is a layer of; a cut bone's of its bone's region)
      const layersOf = ( id ) => {
        const home = homeOf( section, id, manifest ), region = REGISTRY.regions.find( ( r ) => r.id === home );
        return ( region?.layer_of || [ region?.cut_home || home ] ).flatMap( ( r ) => window.SkullMix?.layersOf( REGISTRY, r ) || [] );
      };
      const index = await loadRelations( section, { content, parts: manifest.parts, near, layersOf } );
      if ( ! index ) return null;
      await app.featuresReady;
      const { mountRelations } = await import( './feat_relations.js' );
      const feature = mountRelations( app, host, index );
      featureHandles.push( feature );
      feature.sync();
      return feature;
    } catch ( error ) { console.warn( 'relations not loaded:', error.message ); return null; }
  } )();
  // The teeth's numbering and occlusion cards show what they are about on the model (js/dental_marks.js);
  // asked for after the first frame, only where a section has such cards (the skull).
  app.dentalReady = ( async () => {
    try {
      if ( section.id !== 'skull' || ! sectionCard ) return null;
      if ( ! viewer.firstFrameAt ) await new Promise( ( resolve ) => viewer.on( 'firstframe', resolve ) );
      await contentReady;
      const { mountDentalMarks } = await import( './dental_marks.js' );
      const marks = await mountDentalMarks( app, 'models/skull/occlusion_marks.json' );
      if ( ! marks ) return null;
      sectionCard.onGroupView = ( id, panel ) => marks.show( id, panel );
      if ( sectionCard.group ) sectionCard.refresh();
      return marks;
    } catch ( error ) { console.warn( 'tooth marks not loaded:', error.message ); return null; }
  } )();
  // Her notes (stage 3a): the Notes tab, the note page, My notes. Asked for after the first frame,
  // as the Relations tab; without it the page is the page it was.
  app.notesReady = ( async () => {
    try {
      if ( ! viewer.firstFrameAt ) await new Promise( ( resolve ) => viewer.on( 'firstframe', resolve ) );
      await contentReady;
      await app.relationsReady;
      const { mountNotes } = await import( './notes_ui.js' );
      const feature = await mountNotes( app, host, { selftest: SELFTEST } );
      if ( feature ) featureHandles.push( feature );
      return feature;
    } catch ( error ) { console.warn( 'notes not loaded:', error.message ); return null; }
  } )();
  if ( featureLoads.length ) {
    app.featuresReady = Promise.all( featureLoads.map( async ( load ) => {
      try {
        const mount = await load;
        const feature = await mount?.( app, host );
        if ( feature ) { featureHandles.push( feature ); feature.sync?.(); }
      } catch ( error ) { console.warn( 'study feature not ready:', error.message ); }
    } ) );
  }

  // the Study page's numbers: once the review has read the answers, or when it will not come
  // (the marks of the parts list come a step later, with progressChanged: readProgress)
  const reviewIn = () => { readHomeData( true ); if ( ! app.review?.runner ) { marksIn = true; refreshTree(); notComing( 'btn-review' ); ui.showAction( $( 'card-review-part' ), false ); } };
  Promise.resolve( app.featuresReady ).then( () => { sectionCard?.settle( 'landmarks' ); return app.review?.ready; } ).then( reviewIn, reviewIn );
  app.relationsReady.then( ( feature ) => { if ( ! feature ) sectionCard?.settle( 'relations' ); } );
  app.notesReady.then( ( feature ) => { if ( ! feature ) { notesGone = true; refreshTree(); notComing( 'my-notes-quick' ); sectionCard?.settle( 'notes' ); } } );

  // the new-version banner: a check on focus and every ten minutes (the self-test only gets the hooks)
  import( './update_check.js' ).then( ( m ) => {
    app.update = m.startUpdateCheck( { current: VERSION, auto: ! SELFTEST } );
    // (it lies over the top of the stage: "Put back", the arrows and the names on the model keep clear of it)
    new MutationObserver( () => { aroundNotices(); viewer.requestRender(); } ).observe( app.update.banner, { attributes: true, attributeFilter: [ 'hidden' ], childList: true } );
  } ).catch( ( e ) => console.warn( 'update check not loaded:', e.message ) );
  if ( SELFTEST ) {
    const { runSelfTest } = await import( './selftest.js' );
    runSelfTest( window.skullApp );
  } else if ( params.get( 'autotest' ) === '1' ) {
    setTimeout( () => runOne( 1.5, 0.7 ), 300 );
  }
}

// (SLOW_MODEL_MS and slowNote are declared above start(): it reads them before its first await)
function slowModel() {
  // only while a download is really running: after a failed load the error notice with its
  // Try again button stays
  if ( timings.firstFrame || S.failed || ! manifest || ! busy ) return;
  // one language at a time (brief 55): the notice is in the page's language only
  // (state.lang, not getLang(): the page may not have set its language yet while the model is late)
  ui.notice( () => [ [ textIn( 'slow_model', state.lang ), state.lang ] ], 0 );
  slowNote = $( 'notice' ).firstChild;
}
// the model is on screen: the notice goes, unless another one has taken its place
function slowModelDone() {
  if ( slowNote?.isConnected ) ui.notice( '', 1 );
  slowNote = null;
}

// ---- level loading ----
// The caller holds the lock (busy), so a run of several loads stays locked throughout.
async function loadLevel( level, early ) {
  // the background load of the same level is still busy: wait for it (one download, one parse)
  if ( loads[ level ]?.busy ) await loads[ level ].p.catch( () => {} );
  // a level kept in memory comes back at once: no download, no parsing, no progress bar
  if ( viewer.whole( level ) && viewer.show( level ) ) { state.level = level; syncControls(); refreshSpeedFacts(); return; }
  ui.setProgress( 0.02 );
  try {
    const dl = await viewer.download( level, ( f ) => ui.setProgress( 0.02 + f * 0.93 ), early );
    // the crash guard's marker is set just before a parse (install parses unless the level is in
    // memory) and follows what is on screen afterwards
    const parses = ! viewer.whole( level );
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
  clearTimeout( slowTimer );
  console.warn( 'load failed', e );
  ui.notice( () => t( 'load_error' ), 0, { label: () => t( 'retry' ), fn: () => { ui.notice( '', 1 ); setLevel( level, ! auto ); } } );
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

// (2026-12-23) With its parts drawn together (js/together.js) even the whole body turns fast enough for the governor to
// try the next level, and with every layer on the detailed one has 2 million triangles: some 80 MB to load and a few
// hundred to hold, more than a tablet with 3 GB gives a page. Such a device does not try more than this for a whole view.
// (Few parts of it shown alone still come in full detail, as ever: governor.wanted.)
const TRY_MOST = 1000000;
const smallMemory = navigator.deviceMemory ? navigator.deviceMemory <= 4 : navigator.maxTouchPoints > 1; // (Safari does not say how much there is)

// A new governor from a saved state (null: as on a first visit). Also used by the self-test
// (skullApp.detail.restart) to start from a given saved text, as a reload would.
function startGovernor( start ) {
  const tri = ( n ) => manifest.levels[ n ]?.triangles;
  governor = new DetailGovernor( {
    triangles: { low: tri( 'low' ), medium: tri( 'medium' ), full: tri( 'full' ) },
    start,
    most: smallMemory ? TRY_MOST : Infinity,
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
    if ( ! viewer.near ) lookCloseSoon();
  } );
  viewer.together.seen.also = () => mayLookClose() && viewer.someClose;
  viewer.on( 'looked', () => lookCloseSoon() ); // (it is known which parts are seen: js/seen.js)
  viewer.on( 'motion', () => lookCloseSoon() ); // (a card with a movement: js/play_ahead.js)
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
    closeTries = 0;
    lookCloseSoon();
    saveMove();
    stageTimer?.poke();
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
    // (redesign) the app goes to the background on the model: the part in view is kept with its picture,
    // for the Study page's "continue" card of the next visit
    else if ( ! pageIs( 'home' ) && ! SELFTEST ) rememberPart( viewer.selected, true );
    syncGuard(); // hidden: the marker is cleared (a page that dies in the background is not the level's fault)
  } );
  // the page is left (reload, close, another address, the back-forward cache): the marker is
  // cleared, so only a page that dies keeps it; back from the cache: as on becoming visible
  window.addEventListener( 'pagehide', () => { pageGone = true; syncGuard(); keepPage(); } );
  window.addEventListener( 'pageshow', () => { pageGone = false; syncGuard(); } );
}

// ---- crash guard (js/guard.js) ----
let pageGone = false; // between pagehide and pageshow
// Tells the guard what is on screen: the level, the share of the whole model's triangles shown at
// that level (none while the WebGL context is lost: nothing is drawn, so nothing is proved; the
// marker stays), and whether the page can be seen.
let notePageOpen = false; // stage 3a: a note page covers the window (the 3D view does not draw)
function syncGuard() {
  if ( ! guard.on || ! viewer ) return;
  const lv = viewer.level || null;
  const total = lv ? manifest.levels[ lv ]?.triangles : 0;
  const drawn = viewer.contextLost <= viewer.contextRestored, near = viewer.near;
  // (some parts in the shapes of a finer level: that one is what may be too much now, and so few of its parts prove nothing)
  guard.screen( near ? near.name : lv, total && drawn && ! near ? viewer.shownTriangles()[ lv ] / total : 0, ! document.hidden && ! pageGone && ! notePageOpen && ! pageIs( 'home' ) );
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

const FULL_PRELOAD_MAX = 310000; // triangles of a view's detailed level above which it is not loaded ahead (the skull with its ear bones, nose and ear cartilages: about 267,900; the leg with its muscles 297,700 and the arm with its muscles 306,100, the hidden bones of their Plays counted)
function preloadFull() {
  if ( preloaded || ! auto ) return;
  preloaded = true;
  // not on a data saver, and not when the device ended at Low last time (the slowest devices,
  // where Full would mostly cost memory): Full is then loaded only when it is wanted (applyDetail)
  if ( navigator.connection?.saveData || savedDetail?.L === 0 || guard.isOff( 'full' ) ) return;
  // (2026-12-18, perf pass 2) nor for a very large view (several regions with several layers): its detailed copy is
  // tens of megabytes to download and hundreds to hold, parsed on the page while she works; it is loaded when the
  // detail governor asks for it
  if ( ( manifest.levels.full?.triangles || 0 ) > FULL_PRELOAD_MAX ) return;
  loadInBackground( 'full' );
}

// One measured window of real movement goes to the governor, when it can say something about
// the governor's own state.
function onWindow( f ) {
  if ( notePageOpen ) return;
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
  const key = [ ...viewer.parts.values() ].map( ( p ) => ( p.hidden ? viewer.isRest( p ) ? 2 : 0 : 1 ) ).join( '' );
  if ( key === shownKey ) return;
  shownKey = key;
  if ( ! auto || ! governor ) return;
  governor.shownChanged( performance.now() );
  saveDetail();
  applyDetail( 'visibility' );
  lookCloseSoon();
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

// What the moving picture's steps learned, saved at rest when it changed (never during a movement; a visit
// that learned nothing new stores nothing).
function saveMove() {
  const text = viewer.moveMemory();
  if ( movedKey === null ) { movedKey = text; return; } // (the state this visit began with)
  if ( text === movedKey ) return;
  movedKey = text;
  if ( SELFTEST ) return;
  try { localStorage.setItem( MOVE_KEY, text ); } catch ( e ) { /* private mode */ }
}

// (2026-12-28) A movement that stands still (a Play that is paused, or held by its slider) has to be worked out anew on a finer level, at
// once: 0.3 to 0.8 s with the whole body on, and it came just when she had tapped Pause. So it comes when the page has not been touched for so long.
const STOOD_MS = 4000;
let stoodTimer = 0;

// Shows what the governor decided: the moving picture size, and the level wanted for the parts
// shown (from memory; a level not yet loaded is loaded in the background first).
function applyDetail( reason ) {
  if ( notePageOpen ) return;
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
  if ( ! poorer && ! viewer.rowReady( want, () => applyDetail( 'ready' ) ) ) return;
  if ( ! poorer && viewer._motionParts?.size ) {
    if ( viewer.moving ) return; // (it plays: 'rest' comes back here)
    clearTimeout( stoodTimer );
    const left = lastTouch + STOOD_MS - performance.now();
    if ( left > 0 ) { stoodTimer = setTimeout( () => applyDetail( 'stood' ), left ); return; }
  }
  const from = viewer.level;
  viewer.show( want );
  detailLog( 'shows ' + want + ' (was ' + from + ', ' + reason + ')' );
}

// Full detail for what is looked at closely (js/viewer.js closeFiles, lay): with much of the body on, everything is drawn on a lighter level, close
// up too. Once the page has stood still for a moment, the files with what is seen from close by are loaded; when all that drawing them takes
// is ready they come on screen in one go. They stay on when the view moves on, for the next look.
const CLOSE_MS = 700;
const CLOSE = params.get( 'near' ) !== '0'; // (near=0: never)
let closeTimer = 0, closeTries = 0, closePaint = null;   // (closePaint: true once the landmarks' paint is there, or will not come)
// (not in the middle of a judgement, whose stages would hold different things; and a movement that stands would have to be worked out anew)
const mayLookClose = () => CLOSE && auto && governor?.mode === 'normal' && governor.L > 0 && !! viewer?.level && viewer.level !== 'full' && ! guard.isOff( 'full' ) && ! navigator.connection?.saveData
  && ! speedRunning && ! notePageOpen && ! document.hidden && ! pageIs( 'home' ) && ! viewer.moving && ! viewer.suspended && ! viewer.lent && viewer.stressCount === 1 && ! viewer._motionParts?.size && ! viewer.motionAhead?.asked
  && governor.wanted( viewer.shownTriangles() ) === viewer.level;
function lookCloseSoon( ms = CLOSE_MS ) { if ( ! CLOSE ) return; clearTimeout( closeTimer ); closeTimer = setTimeout( lookClose, ms ); }
function lookClose() {
  closeTimer = 0;
  if ( ! mayLookClose() ) return;
  const left = lastTouch + CLOSE_MS - performance.now();
  if ( left > 0 ) { lookCloseSoon( left ); return; }
  const files = viewer.closeFiles( 'full', smallMemory ? TRY_MOST : Infinity );
  if ( ! files || viewer.shows( 'full', files ) ) return;
  if ( ! viewer.holds( 'full', files ) ) { loadInBackground( 'full', files ); return; }
  // (a landmark's paint lies on the triangles of one level: read before the shapes change under it. At the opening the landmarks themselves come first)
  const study = window.skullApp;
  closePaint ||= Promise.resolve( study.featuresReady ).then( () => study.landmarks?.regions.loadLevel( 'full' ) ).catch( () => {} ).then( () => { closePaint = true; lookCloseSoon( 0 ); } );
  if ( closePaint !== true ) return;
  if ( ! viewer.layReady( 'full', files ) ) { if ( closeTries ++ < 200 ) lookCloseSoon( 150 ); return; }
  closeTries = 0;
  if ( viewer.lay( 'full', files ) ) detailLog( 'full detail close by, files ' + [ ...viewer._set.laid ].join() );
}

// Download and parse a level without a word on screen. One load per level at a time; a failure
// is tried again after 5 s, 20 s and 60 s; after the third the governor no longer wants it.
// files: only these, for what is looked at closely
function loadInBackground( name, files = null ) {
  // a level the crash guard does not allow in this visit is never downloaded
  if ( guard.isOff( name ) ) return;
  const L = loads[ name ] ||= { busy: false, fails: 0, timer: 0, unavailable: false };
  const there = () => ( files ? viewer.holds( name, files ) : viewer.loaded( name ) );
  if ( L.busy || L.timer || there() ) return;
  L.busy = true;
  // (a large view: only the files that hold what is shown now)
  const only = files ? viewer.missingFiles( name, files ) : ( manifest.levels[ name ]?.triangles || 0 ) > FULL_PRELOAD_MAX ? viewer.missingFiles( name ) : null;
  detailLog( 'loading ' + name + ' in the background' + ( only ? ', files ' + [ ...only ].join() : '' ) );
  // kept, so that a pinned load of the same level (loadLevel) waits for it instead of downloading
  // the file a second time
  L.p = ( async () => {
    const dl = await viewer.download( name, null, null, false, only );
    await atRest();
    // the parse counts for the crash guard (the preload of Full included): marked while it runs,
    // and for 2 s after it while the level is not on screen
    if ( there() ) return;
    guard.parsing( name );
    try { await viewer.prepare( name, dl, smallMemory ? TRY_MOST : Infinity, files || undefined ); } finally { guard.parsed( name ); }
  } )();
  L.p.then( () => {
    L.busy = false;
    L.fails = 0;
    settleLeft = SETTLE_MS;
    if ( L.unavailable ) { L.unavailable = false; governor.setAvailable( name, true, performance.now() ); }
    detailLog( name + ' loaded' );
    applyDetail( 'loaded' );
    lookCloseSoon( 0 );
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
    if ( wait ) L.timer = setTimeout( () => { L.timer = 0; if ( files ) lookClose(); else loadInBackground( name ); }, wait );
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
function setOutlines( on, persist = true ) { state.outlines = !! on; viewer.setOutlines( state.outlines && ! section.cutOf, state.outlines ); if ( persist ) save( 'outlines' ); syncControls(); }
// (redesign) The look changes in one frame, everywhere at once. The short colour fades that buttons and panels
// have for their own states would each run their own way through it (light words on a panel that is still
// light), so they are off while it changes: html.look-flip, css/app.css. The rail's switch keeps its own motion.
let lookFlip = 0;
function applyTheme() {
  const root = document.documentElement;
  if ( root.getAttribute( 'data-theme' ) !== state.theme ) {
    root.classList.add( 'look-flip' );
    const mine = ++ lookFlip, end = () => { if ( mine === lookFlip ) root.classList.remove( 'look-flip' ); };
    requestAnimationFrame( () => requestAnimationFrame( end ) ); // (two frames: the first one paints the new look)
    setTimeout( end, 250 );                                       // (a page that draws no frame: not left on)
  }
  root.setAttribute( 'data-theme', state.theme );
  viewer?.setTheme( state.theme );
}
// The choice of look: light, dark, or auto (as the device). Kept on this device.
function setThemeMode( mode ) {
  state.themeMode = oneOf( mode, THEME_MODES ) || 'auto';
  state.theme = lookOf( state.themeMode );
  applyTheme();
  save( 'themeMode' );
  if ( state.themeMode !== 'auto' ) save( 'theme' );
  syncControls();
}
// "Auto": the device went dark or light while the page is open
deviceDark?.addEventListener?.( 'change', () => {
  if ( state.themeMode !== 'auto' || state.theme === lookOf( 'auto' ) ) return;
  state.theme = lookOf( 'auto' );
  applyTheme();
  syncControls();
} );

// ---- controls ----
// the layers of a section to turn off at the start: those it holds that the choice left out (the skull's teeth)
function offFor( id, layers ) {
  const M = window.SkullMix, sel = M?.selectionOf( REGISTRY, id );
  if ( ! sel ) return '';
  const has = new Set( sel.layers );
  for ( const r of sel.regions ) for ( const l of M.layersOf( REGISTRY, r ) ) if ( l === 'bone' ) has.add( l );
  return [ ...has ].filter( ( l ) => ! ( layers || [] ).includes( l ) ).join( ',' );
}
// The cut views ("See inside", person 2026-12-18 and 2026-12-21): a part whose textbook cut has been built opens it
// from its card. A cut view is a small region of the registry with "cut_of" (the parts it opens from) and "cut_home"
// (the region to go back to when the address does not say where the student came from); it is not in the picker.
const cutOf = ( partId ) => ( partId && ! section.cutOf && ( REGISTRY.regions || [] ).find( ( r ) => r.status === 'ready' && Array.isArray( r.cut_of ) && r.cut_of.includes( partId ) ) ) || null;
function wireCutViews() {
  $( 'btn-inside' ).addEventListener( 'click', () => {
    const part = viewer?.selected, region = cutOf( part ), entry = region && sectionById( region.id );
    if ( entry ) switchSection( entry, null, { from: section.id, fsel: part } );
  } );
  const bar = $( 'cut-bar' );
  bar.hidden = ! section.cutOf;
  if ( ! section.cutOf ) return;
  $( 'cut-back' ).addEventListener( 'click', () => {
    const entry = ( params.get( 'from' ) && sectionById( params.get( 'from' ) ) ) || sectionById( section.cutHome );
    const part = params.get( 'fsel' ) || section.cutOf[ 0 ];
    if ( entry && entry !== section ) switchSection( entry, part );
  } );
}

function wireSectionControls() {
  const button = $( 'section-btn' ), list = $( 'section-list' ), row = $( 'region-row' );
  // the region picker (brief 06 B4): every region of the registry, the coming ones faint
  // (redesign: its button heads the parts list; the rail's "Study" opens the Study page, which shows the same choice as cards)
  sectionMenu = new DisplayMenu( { button, menu: list, align: 'left', maxWidth: 640,
    onChange: ( open ) => {
      row.setAttribute( 'aria-expanded', String( open ) );
      if ( open ) { closeMenus( sectionMenu ); loadLayers(); picker?.reset(); picker?.sync(); } else picker?.unsay();
    } } );
  // a choice of regions and layers is opened (the popover's and the Study page's "Show")
  const pickRegion = ( id, layers ) => {
    // the same section: its layers are turned on or off where they are
    if ( id === section.id ) { const off = offFor( id, layers ).split( ',' ); for ( const l of [ 'bone', ...( window.SkullMix?.LAYERS || [] ) ] ) viewer?.setLayerOff( l, off.includes( l ) ); sectionMenu.close(); setPage( 'model' ); return; }
    const entry = sectionById( id ); if ( entry ) switchSection( entry, null, { off: offFor( id, layers ), carry: true } );
  };
  picker = new RegionPicker( { panel: list, registry: REGISTRY, current: section.id, layerName, extra: { colour: layerColour, short: layerShort }, layersOff: () => [ ...( viewer?.layerOff || [] ) ],
    onPick: pickRegion, onClose: () => sectionMenu.close() } );
  // a view with no questions: its cards have no "Review this part" to wait for
  if ( ! section.questionsUrl ) ui.showAction( $( 'card-review-part' ), false );
  // the Study page: the same choice as cards, with today's review, the part last studied and the numbers
  home = new Home( { box: $( 'home' ), registry: REGISTRY, current: section.id, hasReview: !! section.questionsUrl,
    sectionName: () => t( section.labelKey ), layerName, layerShort, layerColour, layersOff: () => [ ...( viewer?.layerOff || [] ) ],
    onPick: pickRegion,
    onReview: () => { const review = window.skullApp?.review; if ( ! review?.runner ) return; setPage( 'model', false ); review.startDaily(); },
    onPart: openLast } );
  if ( pageIs( 'home' ) ) home.show( true );
  // the "Region" line of the Parts panel opens the same picker
  row.querySelector( '.region-row-v' ).textContent = t( section.labelKey );
  row.hidden = REGISTRY.regions.length < 2;
  row.addEventListener( 'click', () => sectionMenu.toggle() );
  // the search also lists what this page has not loaded: the parts of the other ready regions and of the layers
  // that are not in the view (js/find_index.js); a tap opens the view that shows the part, with it selected
  const findFile = { index: 'content/index.json', book: 'content/textbook_regions.json' };
  others = new OtherRegions( { box: $( 'parts-other' ), none: $( 'parts-none' ), drawer: $( 'parts-drawer' ),
    index: new FindIndex( { registry: REGISTRY, read: ( what ) => ( what === 'alt' ? loadAltNames() : what === 'latin' ? loadLatinNames() : what === 'short' ? loadShort() : readJson( findFile[ what ] ) ) } ),
    view: { packs: new Set( [ section.id, ...( section.members || [] ).map( ( m ) => m.id ) ] ),
      regions: window.SkullMix?.selectionOf( REGISTRY, section.id )?.regions || [ section.id ] },
    regions: REGISTRY.regions, layerName, needLayers: loadLayers, onGo: openFound,
    // (the parts of the layers that are turned off, each with the member of the view that holds it)
    notShown: () => ( viewer?.layerOff.size && tree ? { rows: tree.offRows().map( ( x ) => ( { ...x, pack: homeOf( section, x.part, manifest ), layer: partLayer( viewer.parts.get( x.part )?.def ) } ) ) } : null ) } );
  wireLayerChips();
  $( 'ghost-row' ).hidden = ! section.ghost;
  $( 'sides-row' ).hidden = ! manifest.parts.some( ( p ) => p.mirror_of );
  $( 'crude-row' ).hidden = $( 'depth-row' ).hidden = ! section.cardsUrl;
  // the reload button and row are wired in wireControls (07.14's own, kept at the merge)
}

// The cuts of the web font that no text on the page has yet (37 KB) are read now, while the model is on its way. The bold one of the card's
// name and the slanted one of the Latin name came with the first tap: they stood in another typeface for a moment, and at each file that comes
// Safari works out the style of the whole page again.
// Then the card is laid out once, unseen: the first card of a visit took 15 to 25 ms longer than any other, right after the first tap.
function restOfFonts() {
  const tryCard = () => {
    const card = $( 'card' ), name = $( 'card-name' );
    if ( ! card.hidden || name.textContent || viewer.moving ) return;
    card.style.visibility = 'hidden';
    name.textContent = nameOf( section );
    card.hidden = false;
    void card.offsetHeight;
    card.hidden = true;
    name.textContent = '';
    card.style.visibility = '';
  };
  Promise.all( [ ...document.fonts ].map( ( face ) => ( face.status === 'unloaded' ? face.load().catch( () => {} ) : null ) ) ).then( tryCard );
}

// The region's name at the head of the parts list: one line, or as many as it needs (several regions in view);
// a word too long even then takes the chevron's room (the button still opens the picker and says so to a screen
// reader).
function fitTitle() {
  const btn = $( 'section-btn' ), name = btn?.querySelector( '.section-name' );
  if ( ! name ) return;
  const brand = btn.closest( '.brand' );
  if ( brand && ! brand.dataset.fitWatch ) {
    // measured again when the button comes in, when the fonts arrive and when the name's room changes
    brand.dataset.fitWatch = '1';
    if ( typeof MutationObserver === 'function' ) new MutationObserver( () => fitTitle() ).observe( brand, { childList: true } );
    if ( typeof ResizeObserver === 'function' ) new ResizeObserver( () => requestAnimationFrame( fitTitle ) ).observe( name );
    document.fonts?.ready?.then( () => fitTitle(), () => {} );
  }
  btn.classList.remove( 'tight', 'two' );
  const over = () => name.scrollWidth > name.clientWidth + 0.5 || name.scrollHeight > name.clientHeight + 1;
  if ( over() ) btn.classList.add( 'two' );
  if ( over() ) btn.classList.add( 'tight' );
}

// The address of the other section: the section and the language, and what the student has open
// (the Parts panel and its search text, the card's sheet height), so the new page opens the same.
function switchUrl( entry, select = null, extra = null ) {
  const p = { section: entry.id, lang: state.lang };
  // a part found in another region (the search's "In other regions"): the new page opens it
  if ( select ) p.select = select;
  // brief 38: a note page's band of the other region: its Notes tab and that page (tab, notes)
  // (whole: a row of the Relations tab that names a whole of the other view, js/feat_relations.js openAsked; side:
  // the side of the part whose row it is, see partFor)
  if ( extra ) for ( const k of [ 'tab', 'notes', 'pic', 'off', 'from', 'fsel', 'whole', 'side' ] ) if ( typeof extra[ k ] === 'string' && extra[ k ] ) p[ k ] = extra[ k ];
  if ( drawerOpen() ) {
    // (a phone: the list is a page over the model, so a part picked there closes it here as well, see leaveListPage;
    // its search text is kept for when it is opened again)
    if ( ! select || ! matchMedia( FEW ).matches ) p.panel = 'parts';
    const find = $( 'parts-search' ).value.slice( 0, 80 );
    if ( find ) p.find = find;
  }
  if ( ! isWide() && ! $( 'card' ).hidden && cardState.sheet ) p.sheet = cardState.sheet;
  const url = new URL( location.href );
  url.search = new URLSearchParams( p ).toString();
  url.hash = '';
  return url.href;
}

// (person 2026-12-19, again 2026-12-22: "when loading new regions the view resets and the selected part get unselected")
// regions or layers added or removed in the picker or the layer bar open another page: the view as it stands (the
// camera, the selected part, what is hidden, "only this", spread and its distance) goes along in the session's own
// store and is put back once the new model is in (takeView, in applyViewPresets). Only parts the new view has.
const CARRY_KEY = 'skull.carryView';
function carryView() {
  try {
    const v = viewer, c = v.camera, sel = v.selected || null;
    // (keep: the parts "Only this" keeps, and nothing else in whatever comes. A bone that stands alone only because its
    // neighbours cover the landmark that is open is not kept: what was shown before it goes along)
    const now = window.skullApp?.landmarks?.before?.() || v.shownNow(), shown = new Set( now.ids ), ids = [ ...v.parts ].filter( ( [ , p ] ) => ! p.aux ).map( ( [ k ] ) => k );
    sessionStorage.setItem( CARRY_KEY, JSON.stringify( { at: Date.now(), regions: regionsOf( section.id ), selected: sel,
      keep: now.keeping ? ids.filter( ( k ) => shown.has( k ) ) : null, kind: now.rest?.kind || null, gone: [ ...now.rest?.gone || [] ], hidden: ids.filter( ( k ) => ! shown.has( k ) ),
      apart: !! v.apart?.on, around: v.apart?.around || null, scale: v.spreadScale || 1, stood: v.apart?.on ? [ ...v._ap.cur ].map( ( [ k, o ] ) => [ k, ...o.toArray().map( ( x ) => + x.toFixed( 6 ) ) ] ) : null,
      marks: !! window.skullApp?.landmarks?.byPart.has( sel ), beside: uprightInset, list: tree && ! tree.data.fallback ? tree.place() : null,
      cam: { p: c.position.toArray(), t: v.controls.target.toArray(), up: c.up.toArray(), zoom: c.zoom } } ) );
  } catch ( e ) { /* (no store: the new page opens as before) */ }
}
// the regions a view is made of (a picker choice, a joined view, or one region)
function regionsOf( id ) { return window.SkullMix?.selectionOf( REGISTRY, id )?.regions || [ id ]; }
// the carried view, once (not older than a minute: a page opened later starts as usual). (2026-12-22, found on live
// 9.26.1: from the skull to the lower limb the old camera looked at empty space) Only between views that share a
// region: adding or removing regions and layers keeps the view; a wholly different choice opens with its own.
function takeView() {
  const d = carriedView();
  try { sessionStorage.removeItem( CARRY_KEY ); } catch ( e ) { /* (no store) */ }
  return d;
}
let carryRead = null; // (read once: the parts list asks before the model is there)
function carriedView() {
  if ( carryRead ) return carryRead.d;
  carryRead = { d: null };
  try {
    const d = JSON.parse( sessionStorage.getItem( CARRY_KEY ) || 'null' ), now = regionsOf( section.id );
    if ( d && Date.now() - d.at < 60000 && ( d.regions || [] ).some( ( r ) => now.includes( r ) ) ) carryRead.d = d;
  } catch ( e ) { /* (nothing carried) */ }
  return carryRead.d;
}

const SPREAD_KEY = 'skull.spreadScale';
function setSpread( k ) {
  viewer.setSpreadScale( k );
  syncApart();
  try { localStorage.setItem( SPREAD_KEY, String( viewer.spreadScale ) ); } catch ( e ) { /* private mode */ }
}
// (person, 2026-12-28: "Actually keep the ghosting but allow toggle")
function setRestPale( on ) {
  if ( on !== state.restPale ) { state.restPale = on; save( 'restPale' ); }
  viewer.setRestPale( on );
  syncRest();
}
// The one switch of the opposite arm and leg (person, 2026-12-28: "allow the option to hide oppsing limbs in settings", "Even in animations allow
// singular universal option to show or hide opposing limb"): every region, every layer, every movement; kept on this device
function setBothSides( on ) {
  if ( on !== state.bothSides ) { state.bothSides = on; save( 'bothSides' ); }
  syncControls();
  viewer?.setBothSides( on );
}
// (it also comes on when a link or a row leads to a left arm or leg: for this visit, the setting stays)
function sidesChanged( on ) {
  state.bothSides = on;
  if ( sidesText( on ) ) applyText();
  syncControls();
}
// Reset (person, 2026-12-28: "The viewport reset should reset all views and toggles right now it doesnt reset “only this”"):
// everything about the view as it was at first: the card closed and nothing picked, a Play at rest, the spread together and
// its slider at 1, "Only this" over and its switch off, no part hidden, "Show on model" as at first, the home view. What is
// loaded and which layers are on stays, and so do the settings of the Display menu and the notes.
// A round of the review (a question, the answers gone through) or open notes have the model for themselves: there only the
// parts and the view come back
function resetView() {
  framingStarts();
  const whole = ! document.body.classList.contains( 'rv-focus' ) && ! window.skullApp?.partLock;
  window.skullApp?.review?.viewReset?.( whole );
  if ( whole ) {
    window.__motion?.reset?.();
    window.skullApp?.joints?.stop?.();
    viewer.cancelApartSoon();
    window.skullApp?.landmarks?.reset?.();
    navStack.length = 0;
    if ( sectionCard?.closeGroup() && ! viewer.selected ) onSelect( null, true );
    viewer.select( null );
    relationsFeature()?.reset?.();
    setRestPale( false );
  }
  viewer.reset();
  if ( whole && viewer.spreadScale !== 1 ) setSpread( 1 );   // (the parts are on their way home by now: no jump)
}

const reducedMotion = () => !! window.matchMedia?.( '(prefers-reduced-motion: reduce)' ).matches;

function switchSection( entry, select = null, extra = null ) {
  sectionMenu.close();
  if ( entry === section ) { nextView?.drop(); return; }
  if ( window.skullApp?.notes?.holdsUnsaved( () => switchSection( entry, select, extra ) ) ) return;
  const want = { entry, select, extra };
  // (2026-12-23) layers or regions added or removed while she looks at the model: she keeps it in hand until the new
  // page's files have come (js/next_view.js), then its picture stays until the new page has drawn its own
  if ( extra?.carry && ! SELFTEST && params.get( 'ahead' ) !== '0' && viewer?.firstFrameAt && pageIs( 'model' ) && ! notePageOpen ) { nextOne().open( want ); return; }
  nextView?.drop();
  leaveFor( want );
}

let nextView = null;
function nextOne() {
  const stored = ( key ) => { try { return localStorage.getItem( key ); } catch ( e ) { return null; } };
  return nextView = nextView || new NextView( {
    // (as the script in index.html picks the first level of that page)
    level: ( e ) => window.__skull.guard.pick( null, false, stored( e.detailKey ), stored( e.guardKeys.guard ), Date.now() ),
    have: () => [ section.manifestUrl, section.treeUrl, section.levelUrl( state.level ) ].flat( Infinity ),
    page: ( want ) => switchUrl( want.entry, want.select, want.extra && { ...want.extra, off: offOf( want ) } ),
    code: ( e ) => ( e.motionsUrl && ! section.motionsUrl ? import.meta.resolve?.( './motion_ui.js' ) : null ),
    show: ( want, share ) => {
      ui.setProgress( want ? 0.02 + share * 0.96 : null );
      const off = want ? offOf( want ).split( ',' ) : [];
      layerBar?.come( want ? ( want.entry.layers || [] ).filter( ( l ) => ! off.includes( l ) && ! layerBar.loaded( l ) ) : null, share );
    },
    calm: () => {
      if ( ! pageIs( 'model' ) || notePageOpen || featureAction( 'blockPartPick' ) || window.skullApp?.partLock ) return null;
      if ( document.hidden || viewer._fingers.size ) return undefined;
      return ! viewer.moving && ! document.querySelector( '#motion-play.playing, .joint-move.playing' );
    },
    leave: ( want ) => { if ( ! want.extra?.changed?.() ) leaveFor( want ); },
    failed: ( want ) => ui.notice( () => t( 'load_error' ), 0, { label: () => t( 'retry' ), fn: () => { ui.notice( '', 1 ); switchSection( want.entry, want.select, want.extra ); } } ),
  } );
}
// (a choice's layers to turn off, as they stand when the page changes: she may have turned one off meanwhile)
const offOf = ( { extra } ) => ( typeof extra?.off === 'function' ? extra.off() : extra?.off || '' );

// the page changes. The new one is covered until its first frame: by this page's last picture where the browser can keep
// it, else by the app's own background and the new section's name (index.html, cover)
function leaveFor( want ) {
  const { entry, select } = want, extra = want.extra && { ...want.extra, off: offOf( want ) };
  state.section = entry.id;
  save( 'section' );
  if ( extra?.carry ) carryView();
  const href = switchUrl( entry, select, extra );
  // the self-test sets skullApp.navigate to see the address without leaving the page
  const go = () => ( window.skullApp?.navigate ? window.skullApp.navigate( href ) : location.assign( href ) );
  const cover = window.__skull?.cover;
  if ( cover ) cover.leave( t( entry.labelKey ), ! reducedMotion(), !! extra?.carry && ! SELFTEST, () => { if ( window.__skull.cover.keeps ) stillStage(); go(); } ); else go();
}
// The model's last picture as a plain one over its canvas, just before the page goes: a browser that keeps the page's
// picture may paint it from the page's elements, and the 3D canvas holds nothing once its frame is on the screen.
function stillStage() {
  try {
    const gl = viewer.renderer.domElement, c = document.createElement( 'canvas' );
    if ( viewer.contextLost > viewer.contextRestored || ! gl.parentNode ) return;
    c.width = gl.width; c.height = gl.height; c.id = 'view-still';
    viewer.renderNow();
    c.getContext( '2d' ).drawImage( gl, 0, 0 );
    gl.after( c );
    window.addEventListener( 'pageshow', () => c.remove(), { once: true } );   // (the page comes back out of the browser's own store)
  } catch ( e ) { /* (the 3D canvas itself is in the picture then) */ }
}

// A thing the search found that this page has not loaded (js/find_index.js): the view that shows it, opened with
// it selected. In a region of the view, its layer is added to the view (as the layer's own button does); in
// another region that region is opened, with its layer when the thing is not of the bones' model.
// (hit.whole: the thing is the first part of this whole, which the new view opens; hit.side: the side of the part
// whose row leads to it, '_l' or '_r': js/feat_relations.js)
// (hit.here: it is in this page, its layer only turned off: that comes back on where it is, and the thing opens as
// from the parts list)
function openFound( hit ) {
  if ( hit.here ) { openTurnedOff( hit ); return; }
  const extra = { whole: hit.whole || null, side: hit.side === '_l' ? 'l' : null };
  if ( hit.near && addLayer?.( hit.layer, hit.id, extra ) ) return;
  const M = window.SkullMix, layers = [ ...new Set( [ 'bone', hit.layer ] ) ];
  const id = hit.pack === hit.region || ! M ? hit.region : M.resolve( REGISTRY, [ hit.region ], layers );
  const entry = id && sectionById( id );
  if ( entry ) switchSection( entry, hit.id, hit.pack === hit.region ? extra : { off: offFor( id, layers ), ...extra } );
}

function openTurnedOff( hit ) {
  // (a review runs, or a note page holds the model to its own part: a tap picks nothing, so it turns nothing on)
  blurSearch();
  if ( featureAction( 'blockPartPick' ) || window.skullApp?.partLock ) { pickFromTree( hit.part ); return; }
  for ( const layer of viewer.layersOffOf( hit.part ) ) viewer.setLayerOff( layer, false );
  hit.pick();
}

// A row of the Relations tab that leads to a thing the page has not loaded (js/feat_relations.js): the thing as
// the part search lists it (js/find_index.js hit: held is true when a pack of this page has it), so the row
// opens it the way a hit of the search opens (openFound). Null when the app has none. Undefined when that is
// not known: the list is being read (again() is called once it is in) or it could not be read.
function findUnloaded( id, again ) {
  const index = others?.index;
  if ( ! index ) return null;
  if ( ! index.entries ) { const read = index.load(); if ( again ) read.then( again, () => {} ); return undefined; }
  return index.entries.length ? index.hit( id, others.view ) : undefined;
}

// A row of the Relations tab that names a whole the app has a card for (the carpal bones, the upper teeth, the
// iliopsoas: js/feat_relations.js wholeOf). The whole is shown as the review shows a group of parts
// (js/review_model.js tintParts): nothing selected, so the model is in one piece, its parts shown; the feature
// tints them and brings them into view. Its card opens as it does from the parts list. The way back is kept as
// for a jump to a part: the back button of the card returns to the part and its row (coordinator, 2026-12-22:
// "open that whole and light up all of it").
function openWhole( card, ids, back = true ) {
  const from = back ? viewer.selected : null, parts = ids.filter( ( id ) => viewer.parts.has( id ) );
  const type = sectionCard?.content?.cards.get( card )?.type;
  if ( ( back && ! from ) || ! parts.length || ( type !== 'group' && type !== 'region' ) || featureAction( 'blockPartPick' ) ) return false;
  const lock = window.skullApp?.partLock;
  if ( lock ) { partLocked( lock ); return false; }
  if ( back ) navStack.push( { part: from, tab: sectionCard.active || null, state: relationsFeature()?.snapshot() || null } );
  while ( navStack.length > 5 ) navStack.shift();
  jumping = true;
  try {
    viewer.setPartsHidden( parts.filter( ( id ) => viewer.parts.get( id ).hidden ), false );
    viewer.select( null );
    // the model in one piece, as during the review: a whole is seen where it is (going back selects the part
    // again, which spreads the model again if that is how she has it)
    if ( viewer.apartPending ) viewer.cancelApartSoon();
    if ( viewer.apart.on ) viewer.setApart( false, 0 );
  } finally { jumping = false; }
  sectionCard.openGroup( card, manifest, state, null );
  cardSelected();
  syncBack();
  updateInsets();
  return true;
}

// content/layers.json, once: the names of the layers (tree headings, picker rows, layer buttons)
function loadLayers() {
  if ( ! layersLoad ) {
    treeLayers = undefined;
    layersLoad = fetch( section.layersUrl || 'content/layers.json', { cache: 'no-cache' } )
      .then( ( r ) => { if ( ! r.ok ) throw new Error( 'HTTP ' + r.status ); return r.json(); } )
      .then( ( d ) => { treeLayers = Array.isArray( d?.layers ) ? d.layers : []; } )
      .catch( ( e ) => { console.warn( 'layer names not loaded:', e && e.message ); treeLayers = []; } )
      .then( () => { refreshTree(); picker?.refresh(); chips?.sync(); layerBar?.build(); home?.refresh(); } );
  }
  return layersLoad;
}
const layerRow = ( id ) => ( Array.isArray( treeLayers ) ? treeLayers : [] ).find( ( l ) => l.id === id );
const layerName = ( id ) => nameOf( layerRow( id ) );
// on a button: the layer's short name where the file gives one ("short": { vi, en }), so that many layers fit
const layerShort = ( id ) => nameOf( layerRow( id )?.short ) || layerName( id );

// The layer buttons of the Parts panel and the layer bar in the view (two layers or more): a layer on or off
// (person, 2026-12-17: only these toggles hide a layer, "Show all" does not bring it back)
let layerBar = null;
let addLayer = null; // ( layer, select, extra ): the view with that layer added, opened (with a part selected, or a whole opened); false when there is none
function wireLayerChips() {
  const partsOf = ( id ) => manifest.parts.filter( ( p ) => layerOf( p ) === id ).map( ( p ) => p.id );
  // (looked up: the chips ask it for every part at every pick, and searching the list each time took 2 ms with the whole body on)
  let byId = null, listed = null;
  const layerOfId = ( pid ) => {
    if ( listed !== manifest.parts ) { listed = manifest.parts; byId = new Map( listed.map( ( p ) => [ p.id, p ] ) ); }
    const p = byId.get( pid );
    return p ? layerOf( p ) : null;
  };
  const setOff = ( id, off ) => { if ( viewer ) { blurSearch(); viewer.setLayerOff( id, off ); } chips?.sync(); layerBar?.sync(); };
  chips = new LayerChips( { box: $( 'layer-chips' ), layers: section.layers, parts: partsOf, layerName,
    isHidden: ( pid ) => !! viewer?.layerOff.has( layerOfId( pid ) ),
    setHidden: ( ids, hidden ) => { const l = layerOfId( ids[ 0 ] ); if ( l ) setOff( l, hidden ); } } );
  // the bar: the layers of the regions shown (a layer they have but this view has not loaded opens it)
  const M = window.SkullMix, sel = M?.selectionOf( REGISTRY, section.id ) || { regions: [ section.id ], layers: [] };
  const offered = new Set();
  for ( const r of sel.regions ) for ( const l of M?.layersOf( REGISTRY, r ) || [] ) offered.add( l );
  for ( const l of section.layers || [] ) offered.add( l );
  const loaded = ( id ) => partsOf( id ).length > 0;
  // (select: a part found by the search in a layer that is not in the view, opened in the new one with that part
  // selected and in view; extra: { whole, side }, the whole it stands for, opened there, and the side it is opened
  // on: see openFound. Either way the view as it stands goes along: carry, see carryView)
  const openWith = ( more, select, extra ) => {
    const now = () => [ ...offered ].filter( ( l ) => more.includes( l ) || ( loaded( l ) && ! viewer?.layerOff.has( l ) ) );
    const view = () => M?.resolve( REGISTRY, sel.regions, now() ), target = view(), entry = target && sectionById( target );
    if ( ! entry || entry === section ) return false;
    // (more: the layers whose files are on their way; changed(): she turned another layer on or off meanwhile, so
    // another view shows them all)
    switchSection( entry, select, { off: () => offFor( target, now() ), carry: true, more, changed: () => view() !== target && openWith( more, select, extra ), ...extra } );
    return true;
  };
  addLayer = ( id, select = null, extra = null ) => {
    // (a layer whose files are on their way, pressed again: not wanted any more)
    const way = nextView?.want?.extra?.more || [], more = ! select && way.includes( id ) ? way.filter( ( l ) => l !== id ) : [ ...new Set( [ ...way, id ] ) ];
    if ( ! more.length ) { nextView.drop(); return true; }
    return openWith( more, select, extra );
  };
  layerBar = new LayerBar( { box: $( 'layer-bar' ), layerName, short: layerShort, colour: layerColour, onSync: syncLayerButton,
    layers: () => ( M?.LAYERS || [ ...offered ] ).filter( ( l ) => offered.has( l ) ),
    loaded, isOff: ( id ) => !! viewer?.layerOff.has( id ), setOff,
    add: ( id ) => addLayer( id ) } );
  if ( chips.shown || ! $( 'layer-bar' ).hidden ) loadLayers();
}

// The dot on a layer's button: the colour most of the layer's parts have on the model in the
// natural look; a layer this view has not loaded: a usual colour of its kind. A "colour" in content/layers.json goes first.
// The ligaments' button has their white in every region: not the blue of the discs and joint cartilage shown with them.
const LAYER_DOT = { bone: '#e8dcc0', tooth: '#f2efe6', joint: '#9fb4c8', ligament: '#edebe7', muscle: '#b9544a', nerve: '#e2c044', vessel: '#c0392f', organ: '#c98f7c' };
const layerDots = new Map();
function layerColour( id ) {
  const own = layerRow( id )?.colour;
  if ( own ) return own;
  if ( layerDots.has( id ) ) return layerDots.get( id );
  if ( ! viewer ) return LAYER_DOT[ id ] || '';
  const count = new Map();
  for ( const p of manifest.parts ) {
    if ( layerOf( p ) !== id || ( id === 'ligament' && isCartilage( p ) ) ) continue;
    const base = viewer.parts.get( p.id )?.natural?.base;
    if ( base?.getHexString ) { const hex = '#' + base.getHexString(); count.set( hex, ( count.get( hex ) || 0 ) + 1 ); }
  }
  let best = '', most = 0;
  for ( const [ hex, n ] of count ) if ( n > most ) { best = hex; most = n; }
  const colour = best || LAYER_DOT[ id ] || '';
  layerDots.set( id, colour );
  return colour;
}

// Where the layers' buttons stand: in the parts list while it is open beside the rail (wide), on
// the stage's top strip otherwise (the list folded away, or upright where it lies over the stage).
// The layers' bar changed size (longer names in the other language, a second row): on the stage, the model's free area
// starts under it
let layerBarWatch = null;
function watchLayerBar() {
  if ( layerBarWatch || ! window.ResizeObserver ) return;
  let last = '';
  layerBarWatch = new ResizeObserver( () => {
    const bar = $( 'layer-bar' ), now = bar.parentNode.id + ':' + bar.offsetWidth + 'x' + bar.offsetHeight;
    if ( now === last ) return;
    last = now;
    if ( viewer && bar.parentNode === $( 'topbar' ) ) updateInsets( false, false );
  } );
  layerBarWatch.observe( $( 'layer-bar' ) );
}
function placeLayerBar( listed, few ) {
  watchLayerBar();
  const bar = $( 'layer-bar' ), slot = listed ? $( 'layer-slot' ) : few ? $( 'layer-pop' ) : null;
  if ( slot ) { if ( bar.parentNode !== slot ) { layerMenu?.close(); slot.append( bar ); } }
  else if ( bar.parentNode !== $( 'topbar' ) ) { layerMenu?.close(); $( 'parts-tab' ).after( bar ); }
}
// a phone: the layers' buttons open from one button of the top strip, which says how many layers are on
function syncLayerButton() {
  const b = $( 'btn-layers' ), bar = $( 'layer-bar' ), n = bar.querySelectorAll( '.layer-bar-chip.on' ).length;
  b.hidden = bar.hidden;
  const text = n > 1 ? String( n ) : '';
  if ( $( 'layers-on' ).textContent !== text ) $( 'layers-on' ).textContent = text;
}
// a phone: the languages and the look's switch stand in the Display menu (the rail's foot has no room there)
function placeSettings( phone ) {
  const seg = $( 'lang-seg' ), home = phone ? $( 'lang-row' ) : $( 'lang-menu' );
  if ( seg.parentNode !== home ) { langMenu?.close(); home.append( seg ); }
  $( 'lang-row' ).hidden = ! phone;
  const mode = $( 'mode-toggle' ), row = $( 'mode-row' );
  if ( phone ) { if ( mode.parentNode !== row ) row.append( mode ); }
  else if ( mode.parentNode === row ) $( 'btn-lang' ).before( mode );
}

// The cover goes once the first frame is drawn (and the Parts tree, when the drawer is to be open).
async function endCover() {
  const cover = window.__skull?.cover;
  if ( ! cover?.element() ) return;
  if ( drawerOpen() && treeReady ) await Promise.race( [ treeReady.catch( () => {} ), new Promise( ( r ) => setTimeout( r, 1500 ) ) ] );
  // 2026-12-18 (his report): a notes page asked for by the address (My notes, a page of another region):
  // the cover lifts on the open page, not on the 3D view first (at most 8 s)
  if ( /^page:/.test( params.get( 'notes' ) || '' ) ) {
    const until = performance.now() + 8000;
    while ( ! window.skullApp?.notesReady && performance.now() < until ) await new Promise( ( r ) => setTimeout( r, 50 ) );
    const ready = window.skullApp?.notesReady;
    if ( ready ) await Promise.race( [ ready.then( ( n ) => n?.addressOpen ).catch( () => {} ), new Promise( ( r ) => setTimeout( r, Math.max( 0, until - performance.now() ) ) ) ] );
  }
  await new Promise( ( r ) => requestAnimationFrame( () => r() ) );
  // (the old page's picture stands there: it goes when all is back as it was in it, the camera, the spread and the picked
  // part's landmarks too, their colours on it and their rows on its card. Parts that stand where they stood in the old page
  // have not to wait for this page's own plan)
  if ( cover.holds() ) {
    const back = carriedView(), until = performance.now() + 2500;
    const waits = () => viewer.apartPending || ( viewer._planJob && ! viewer.apart.offsets.size ) || viewer._ap.anim || viewer.tween || ( back?.marks && ! window.skullApp?.landmarks );
    while ( performance.now() < until && waits() ) await new Promise( ( r ) => setTimeout( r, 30 ) );
    if ( back?.list && tree ) tree.toPlace( back.list );
    await new Promise( ( r ) => requestAnimationFrame( () => r() ) );
  }
  cover.hide( ! reducedMotion() );
}

// ---- the other section, in the HTTP cache before the student asks for it ----
// After the first frame, in idle time, never while she is working, never on a connection that is
// slow or asked to save data: its manifest, tree, pack and Low model, with a low-priority fetch.
const prefetch = {
  started: false, startedAt: null, fetched: [], failed: [],
  list: ( entry ) => entry ? [ ...allUrls( entry.manifestUrl ), ...allUrls( entry.treeUrl ), ...allUrls( entry.treeUrl ).map( ( u ) => u.replace( /[^/]*$/, 'pack.json' ) ), ...allUrls( entry.levelUrl( 'low' ) ) ].filter( Boolean ) : [],
  other: () => SECTIONS.find( ( e ) => e !== section ) || null,
  // why not (null: go ahead)
  skip: ( conn = navigator.connection, firstFrame = viewer?.firstFrameAt ) => ! firstFrame ? 'no first frame'
    : conn?.saveData ? 'save-data' : [ 'slow-2g', '2g' ].includes( conn?.effectiveType ) ? 'slow connection' : null,
};
let lastTouch = - 1e9;
function startPrefetch() {
  for ( const type of [ 'pointerdown', 'pointermove', 'keydown', 'wheel', 'touchstart' ] ) window.addEventListener( type, () => { lastTouch = performance.now(); }, { passive: true, capture: true } );
  const idle = ( fn ) => ( window.requestIdleCallback ? window.requestIdleCallback( fn, { timeout: 4000 } ) : setTimeout( fn, 300 ) );
  const pause = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
  const busy = () => document.hidden || performance.now() - lastTouch < 2000;
  prefetch.run = async () => {
    if ( prefetch.started || prefetch.skip() ) return false;
    prefetch.started = true; prefetch.startedAt = performance.now();
    for ( const url of prefetch.list( prefetch.other() ) ) {
      for ( let i = 0; i < 20 && busy(); i ++ ) await pause( 1000 );
      try {
        const r = await fetch( url, { priority: 'low' } );
        if ( ! r.ok ) throw new Error( 'HTTP ' + r.status );
        await r.arrayBuffer(); // read to the end, so that the cache keeps it
        prefetch.fetched.push( url );
      } catch ( error ) { prefetch.failed.push( url ); }
    }
    return true;
  };
  if ( SELFTEST ) return; // the self-test calls run() itself
  viewer.on( 'firstframe', () => setTimeout( () => idle( () => prefetch.run() ), 2500 ) );
}

function saveStudySetting( key, value ) {
  state[ key ] = value;
  save( key );
  syncControls();
}

function setStudySetting( key, value ) {
  if ( state[ key ] === value ) return;
  saveStudySetting( key, value );
  if ( key === 'ghost' ) updateGhost();
  else {
    onSelect( viewer.selected, true );
  }
}

function updateGhost() {
  if ( ! section.ghost || ! viewer.firstFrameAt ) return;
  viewer.setGhost( state.ghost === 'faint' ).catch( ( error ) => console.warn( 'comparison model not loaded:', error.message ) );
}

function syncControls() {
  ui.setPressed( 'look-seg', 'look', state.look );
  // (the parts list shows each part's colour dot only while the parts are colour-coded: css/app.css)
  if ( document.documentElement.dataset.look !== state.look ) document.documentElement.dataset.look = state.look;
  ui.setPressed( 'lang-seg', 'lang', state.lang );
  ui.setPressed( 'stress-seg', 'stress', viewer ? viewer.stressCount : 1 );
  $( 'btn-outlines' ).setAttribute( 'aria-pressed', String( state.outlines ) );
  $( 'btn-outlines' ).hidden = !! section.cutOf;
  ui.setPressed( 'theme-seg', 'theme', state.themeMode );
  $( 'mode-toggle' ).setAttribute( 'aria-checked', String( state.theme === 'dark' ) );
  $( 'lang-now' ).textContent = state.lang.toUpperCase();
  $( 'mode-note' ).hidden = state.themeMode !== 'auto';
  ui.setPressed( 'ghost-seg', 'ghost', state.ghost );
  $( 'btn-sides' ).setAttribute( 'aria-pressed', String( state.bothSides ) );
  ui.setPressed( 'depth-seg', 'depth', state.depth );
  $( 'btn-crude' ).setAttribute( 'aria-pressed', String( state.crude ) );
  const title = t( section.titleKey || section.labelKey ), several = window.SkullMix?.selectionOf( REGISTRY, section.id ).regions || [];
  $( 'section-btn' ).querySelector( '.section-name' ).textContent = title;
  // (several regions stand there as their number: which ones they are is read out, and shown at a mouse's rest)
  if ( several.length > 1 ) { const all = title + ': ' + nameOf( window.SkullMix.listOf( REGISTRY, several ) ); $( 'section-btn' ).setAttribute( 'aria-label', all ); $( 'section-btn' ).title = all; }
  S.titleReady = true;
  fitTitle();
  // developer read-out (dev=1): version · auto or pinned · level · triangles · moving picture size
  const tris = viewer?.levelTriangles;
  const loc = getLang() === 'vi' ? 'vi-VN' : 'en-GB';
  const bits = VERSION ? [ 'v' + VERSION ] : [];
  bits.push( auto ? 'auto' : 'pinned' );
  if ( tris ) bits.push( t( 'detail_' + state.level ), `${ tris.toLocaleString( loc ) } ${ t( 'triangles' ) }`, 'moving x' + ( viewer?.moveScale ?? 1 ) );
  $( 'tri-count' ).textContent = bits.join( ' · ' );
  const ver = $( 'menu-version' );
  if ( ver ) { ver.textContent = VERSION ? t( 'app_version' ).replace( '{v}', VERSION ) : ''; ver.hidden = ! VERSION; }
  document.title = SELFTEST && /SELFTEST/.test( document.title ) ? document.title : t( section.labelKey );
  syncApart();
}

function wireControls() {
  document.querySelectorAll( '#ghost-seg button, #depth-seg button' ).forEach( ( button ) => {
    const key = button.dataset.ghost !== undefined ? 'ghost' : 'depth';
    button.addEventListener( 'click', () => setStudySetting( key, button.dataset[ key ] ) );
  } );
  $( 'btn-sides' ).addEventListener( 'click', () => setBothSides( ! state.bothSides ) );
  $( 'btn-crude' ).addEventListener( 'click', () => setStudySetting( 'crude', ! state.crude ) );
  document.querySelectorAll( '#look-seg button' ).forEach( ( b ) => b.addEventListener( 'click', () => setLook( b.dataset.look ) ) );
  document.querySelectorAll( '#lang-seg button' ).forEach( ( b ) => b.addEventListener( 'click', () => {
    state.lang = b.dataset.lang;
    if ( ! SELFTEST && params.has( 'lang' ) ) {
      params.set( 'lang', state.lang );
      const url = new URL( location.href );
      url.searchParams.set( 'lang', state.lang );
      history.replaceState( history.state, '', url.href );
    }
    setLang( state.lang ); applyText(); save( 'lang' ); syncControls();
    window.PageLang.icon( state.lang ); // (an iPad's Home Screen icon added from here starts in this language)
    langMenu?.close(); // (the choice is made: the menu goes, the button says the language in use)
    // a notice that is up is written again (the slow-model note keeps its mark: it goes when the model arrives)
    { const was = slowNote?.isConnected; ui.refreshNotice(); if ( was ) slowNote = $( 'notice' ).firstChild; }
    refreshTree();
    picker?.refresh(); layerBar?.build(); home?.refresh();
    $( 'region-row' ).querySelector( '.region-row-v' ).textContent = t( section.labelKey );
    // a search text is read again in the new language (a short form counts Vietnamese first letters on the
    // Vietnamese page only); the list of other regions and layers follows the tree
    if ( tree && $( 'parts-search' ).value ) tree.setFilter( $( 'parts-search' ).value );
    else if ( others?.hits.length ) others.update( $( 'parts-search' ).value );
    syncDrawerLabel();
    onSelect( viewer.selected, true );
    refreshSpeedFacts();
    requestAnimationFrame( () => updateInsets() );
  } ) );
  // the views; "Reset" puts everything about the view back (resetView)
  document.querySelectorAll( '#views button' ).forEach( ( b ) => b.addEventListener( 'click', () => {
    framingStarts();
    if ( b.classList.contains( 'reset' ) ) resetView(); else viewer.view( b.dataset.view );
  } ) );
  $( 'btn-outlines' ).addEventListener( 'click', () => setOutlines( ! state.outlines ) );
  document.querySelectorAll( '#theme-seg button' ).forEach( ( b ) => b.addEventListener( 'click', () => setThemeMode( b.dataset.theme ) ) );
  // the rail's switch: the other look (a choice of its own, as a tap on Light or Dark in the menu)
  $( 'mode-toggle' ).addEventListener( 'click', () => setThemeMode( state.theme === 'dark' ? 'light' : 'dark' ) );
  $( 'card-close' ).addEventListener( 'click', closeCard );
  $( 'btn-hide' ).addEventListener( 'click', () => { if ( ! viewer.selected ) return; if ( viewer.keeping && viewer.framed ) framingStarts(); viewer.hide( viewer.selected ); } );
  $( 'btn-isolate' ).addEventListener( 'click', () => { if ( ! viewer.selected ) return; framingStarts(); viewer.isolate( viewer.selected ); } );
  $( 'btn-showall' ).addEventListener( 'click', () => { framingStarts(); viewer.showAll(); } );
  $( 'btn-apart' ).addEventListener( 'click', () => {
    if ( ! viewer.selected ) return;
    // pressed before the preparation was done: the spread starts when it is (the button reads
    // "Put back" meanwhile); pressed again before that, nothing starts
    if ( viewer.apart.on ) viewer.setApart( false );
    else if ( viewer.apartPending ) viewer.cancelApartSoon();
    else viewer.setApartSoon();
    syncApart();
  } );
  // the spread's slider: how far the other parts stand off (kept on this device)
  const range = $( 'spread-range' );
  let k0 = 1;
  try { k0 = + localStorage.getItem( SPREAD_KEY ) || 1; } catch ( e ) { /* private mode */ }
  viewer.setSpreadScale( k0 );
  range.value = String( viewer.spreadScale );
  range.addEventListener( 'input', () => setSpread( + range.value ) );
  // "Only this": the other layers pale round the part, or not at all
  viewer.setRestPale( state.restPale );
  $( 'rest-pale' ).addEventListener( 'click', () => setRestPale( ! viewer.restPale ) );
  viewer.on( 'apart', syncApart );
  viewer.on( 'rails', placePutBack );
  // the floating "Put back": every part home (the card's own "Put back" does the same)
  $( 'btn-putback' ).addEventListener( 'click', () => {
    viewer.cancelApartSoon();
    viewer.setApart( false );
    syncApart();
  } );
  railArrows = new RailArrows( {
    layer: $( 'rails' ), viewer, avoid: () => [ $( 'card' ), $( 'rail' ), $( 'parts-tab' ), $( 'stage-search' ), $( 'layer-bar' ), $( 'btn-layers' ), $( 'cut-bar' ), $( 'parts-drawer' ), $( 'views' ), $( 'spread-amount' ), $( 'rest-pale' ), $( 'hint' ), $( 'notice' ), $( 'update-banner' ), $( 'btn-putback' ) ],
    // the arrows went away with the keyboard focus: to the card's spread button, else the model
    focusOut: () => { const b = $( 'btn-apart' ); return ! $( 'card' ).hidden && ! b.disabled && b.getClientRects().length ? b : $( 'view' ); },
    // a tap on "back in place": a second tap of a double tap where it stood picks nothing
    homed: ( r ) => { sheetLeft = { at: performance.now(), top: r.top, bottom: r.bottom, left: r.left, right: r.right }; },
  } );
  // the landmark names keep clear of the arrows (regions.js reads this when it places them)
  // the landmark names keep clear of the arrow buttons and, wide, of a folded side card (the model
  // then uses the whole width, so a name could slide under it: audit row 6), and of the message
  // that a newer version is live
  viewer.labelAvoid = () => {
    const boxes = ( railArrows.boxes || [] ).concat( putBackBox || [], footBoxes ), card = $( 'card' ), news = $( 'update-banner' );
    const over = [ isWide() && ! card.hidden && card.classList.contains( 'folded' ) ? card : null, news && ! news.hidden ? news : null ].filter( Boolean );
    if ( ! over.length ) return boxes;
    const c = $( 'view' ).getBoundingClientRect();
    return boxes.concat( over.map( ( el ) => el.getBoundingClientRect() ).filter( ( r ) => r.width > 0 ).map( ( r ) => ( { l: r.left - c.left - 8, t: r.top - c.top - 8, r: r.right - c.left + 8, b: r.bottom - c.top + 8 } ) ) );
  };
  // a hint or a notice came or went (no frame is drawn for that): the arrows keep clear of it
  for ( const id of [ 'hint', 'notice' ] ) new MutationObserver( aroundNotices ).observe( $( id ), { attributes: true, attributeFilter: [ 'hidden' ], childList: true } );
  wireCard();
  // (redesign) the card's stepper: the part before or after this one, in the order of the parts list
  $( 'step-prev' ).addEventListener( 'click', ( e ) => step( - 1, e.isTrusted ) );
  $( 'step-next' ).addEventListener( 'click', ( e ) => step( 1, e.isTrusted ) );
  wireRail();
  wireSoon();
  // the line under the buttons: opens the parts drawer and scrolls the tree to the selected part
  // (a search that hides that row stays, and nothing scrolls)
  $( 'keep-hint' ).addEventListener( 'click', () => {
    if ( ! drawerOpen() ) setPartsOpen( true );
    if ( viewer.selected ) needTree().scrollTo( viewer.selected );
  } );
  wireDrawer();
  $( 'btn-speed' ).addEventListener( 'click', () => { menu.close(); setSpeedOpen( $( 'speed' ).hidden ); } );
  // Reload: a row of the Display menu always; a round button in the top bar when the page runs
  // as a Home Screen app (no browser button there; standalone=1 in the address shows it too).
  // What she has saved is in the browser's storage: a reload loses nothing of it.
  const standalone = params.get( 'standalone' ) === '1' || navigator.standalone === true || ( window.matchMedia && matchMedia( '(display-mode: standalone)' ).matches );
  // 2026-12-17 (his ask: it looked like Reset, right beside it): no round button in the bar any more; the
  // Display menu's row (another icon and name) and the new-version check that reloads by itself
  $( 'btn-reload' ).hidden = true;
  document.documentElement.classList.toggle( 'standalone', standalone );
  fitTitle();
  for ( const id of [ 'btn-reload', 'menu-reload' ] ) $( id ).addEventListener( 'click', () => location.reload() );
  $( 'speed-close' ).addEventListener( 'click', () => setSpeedOpen( false ) );
  $( 'btn-run' ).addEventListener( 'click', () => runOne() );
  $( 'btn-runall' ).addEventListener( 'click', () => runAll() );
  $( 'btn-copy' ).addEventListener( 'click', copyReport );
  document.querySelectorAll( '#stress-seg button' ).forEach( ( b ) => b.addEventListener( 'click', () => {
    viewer.setStress( Number( b.dataset.stress ) ); syncControls(); refreshSpeedFacts();
  } ) );
  window.addEventListener( 'resize', () => { fitTitle(); updateInsets( false ); refreshSpeedFacts(); } );
  // Escape closes one thing per press: the Display menu, the speed panel, the search text (only
  // while the drawer is open and the field holds text), the drawer, the card
  window.addEventListener( 'keydown', ( e ) => {
    if ( e.key !== 'Escape' ) return;
    const field = $( 'parts-search' );
    if ( sectionMenu.isOpen ) sectionMenu.close();
    else if ( langMenu?.isOpen ) langMenu.close();
    else if ( layerMenu?.isOpen ) layerMenu.close();
    else if ( menu.isOpen ) menu.close();
    else if ( ! $( 'speed' ).hidden ) setSpeedOpen( false );
    else if ( drawerOpen() && field.value ) { e.preventDefault(); setSearch( '' ); }
    // (the list over the stage, upright, closes; beside the rail it is part of the page and stays)
    else if ( drawerOpen() && ! isWide() ) setPartsOpen( false );
    else if ( ! featureAction( 'closeLandmark' ) ) closeCard();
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

// ---- the side rail (redesign): Study (the Study page, js/home.js), Model, then the features' own
// buttons (Notes: notes_ui.js; Review: feat_review.js); at its foot Display, the look and the language.
// "Model" is the page in view, unless the Study page, the notes list or the review is open; a tap on it
// closes them and brings the model back. ----
let syncRail = () => {};
function wireRail() {
  const rail = $( 'rail' ), model = $( 'rail-model' ), study = $( 'rail-home' );
  model.addEventListener( 'click', () => {
    closeMenus();
    const app = window.skullApp;
    try { app?.notes?.closeMyNotes?.( false ); } catch ( e ) { /* nothing open */ }
    try { if ( app?.review?.open ) app.review.close(); } catch ( e ) { /* nothing open */ }
    setPage( 'model', false );
    $( 'view' ).focus( { preventScroll: true } );
  } );
  study.addEventListener( 'click', () => setPage( 'home' ) );
  // the notes list and the review lie on the stage: a tap on their buttons leaves the Study page first
  // (a phone: the open parts list is a page too, and any of the places leaves it)
  rail.addEventListener( 'click', ( e ) => {
    if ( e.target.closest?.( '#rail-home, #rail-model, #my-notes-quick, #btn-review' ) ) leaveListPage();
    if ( pageIs( 'home' ) && e.target.closest?.( '#my-notes-quick, #btn-review' ) ) setPage( 'model', false );
  }, true );
  // (redesign) a note page is open beside the rail: a tap on one of the rail's places leaves the page first, by
  // the page's own close (its ink is flushed and its picture kept, as with its back button), and then goes there
  let leaving = false;
  rail.addEventListener( 'click', ( e ) => {
    const b = e.target.closest?.( '#rail-home, #rail-model, #my-notes-quick, #btn-review' );
    if ( ! b || ! notePageOpen ) return;
    e.stopPropagation(); e.preventDefault();
    if ( leaving ) return;
    leaving = true;
    import( './note_page.js' ).then( ( m ) => m.openPage()?.close() ).catch( () => {} )
      .then( () => { leaving = false; if ( ! notePageOpen ) b.click(); } );
  }, true );
  syncRail = () => {
    const onHome = pageIs( 'home' );
    // (a note page open beside the rail: "Ghi chú" is the place in view)
    const quick = $( 'my-notes-quick' );
    if ( quick && notePageOpen !== quick.hasAttribute( 'aria-current' ) ) { if ( notePageOpen ) quick.setAttribute( 'aria-current', 'page' ); else quick.removeAttribute( 'aria-current' ); }
    const elsewhere = onHome || notePageOpen || [ ...rail.querySelectorAll( '.rail-btn[aria-expanded="true"]' ) ].some( ( b ) => b.id !== 'btn-display' && b.id !== 'btn-lang' );
    if ( onHome !== study.hasAttribute( 'aria-current' ) ) { if ( onHome ) study.setAttribute( 'aria-current', 'page' ); else study.removeAttribute( 'aria-current' ); }
    if ( elsewhere === ! model.hasAttribute( 'aria-current' ) ) return;
    if ( elsewhere ) model.removeAttribute( 'aria-current' ); else model.setAttribute( 'aria-current', 'page' );
  };
  new MutationObserver( syncRail ).observe( rail, { subtree: true, attributes: true, attributeFilter: [ 'aria-expanded' ], childList: true } );
  syncRail();
}

// ---- What comes some seconds after the page: the notes and the review are fetched once the model shows. Their buttons
// (two on the rail, "Review this part" on the card) stand there from the first moment all the same; a tap before they
// are ready is kept (js/ui.js wish) and carried out then. The rail's are stand-ins (index.html), each of which gives
// its place to the real button when that comes, or goes with it when it does not (notComing). ----
const standIn = ( id ) => $( 'rail' ).querySelector( '.rail-soon[data-for="' + id + '"]' );
function notComing( id ) { standIn( id )?.remove(); }
function wireSoon() {
  const rail = $( 'rail' ), part = $( 'card-review-part' );
  rail.addEventListener( 'click', ( e ) => { const b = e.target.closest?.( '.rail-soon' ); if ( b ) ui.wish( b ); } );
  part.addEventListener( 'click', () => { if ( 'wait' in part.dataset ) ui.wish( part ); } );
  const come = ( id ) => {
    const b = standIn( id ), real = $( id );
    if ( ! b || ! real || real.hidden ) return;
    const focused = document.activeElement === b, tapped = ui.granted( b );
    b.remove();
    if ( focused ) real.focus( { preventScroll: true } );
    if ( tapped ) real.click();
  };
  new MutationObserver( () => { come( 'my-notes-quick' ); come( 'btn-review' ); } )
    .observe( rail, { subtree: true, childList: true, attributes: true, attributeFilter: [ 'hidden' ] } );
}

// ---- the Study page (js/home.js) and the model: which of the two shows (html[data-page], set before the
// first paint by index.html), kept for this tab so that a reload stays on the same page ----
let home = null;
function pageIs( name ) { return document.documentElement.dataset.page === name; }
// (kept with the address it was seen at: a reload of that address opens the same page, any other address
// opens what it names; written again as the page is left, since the address can change under it)
function keepPage() { try { sessionStorage.setItem( 'skull.page', JSON.stringify( { page: pageIs( 'home' ) ? 'home' : 'model', search: location.search } ) ); } catch ( e ) { /* private mode: not kept */ } }
function setPage( name, focus = true ) {
  const on = name === 'home';
  if ( on === pageIs( 'home' ) ) return;
  // (a note page covers the whole window: it is closed by its own button first)
  if ( on && notePageOpen ) return;
  if ( on ) {
    closeMenus();
    const app = window.skullApp;
    try { app?.notes?.closeMyNotes?.( false ); } catch ( e ) { /* nothing open */ }
    try { if ( app?.review?.open ) app.review.close(); } catch ( e ) { /* nothing open */ }
    rememberPart( viewer?.selected, true ); // the part being left, with its picture as the view shows it now
    // an animation that plays would run on behind the page: it is paused where it is
    try { window.__motion?.pause?.(); app?.joints?.pause?.(); } catch ( e ) { /* nothing playing */ }
  }
  document.documentElement.dataset.page = on ? 'home' : 'model';
  keepPage();
  syncRail();
  home?.show( on );
  if ( viewer ) {
    if ( ! on ) { viewer.fpsMeter.drop(); viewer.requestRender(); }
    syncGuard();
  }
  if ( focus ) ( on ? $( 'home' ) : $( 'view' ) ).focus( { preventScroll: true } );
}
// The part in view, for the Study page's "continue" card: where it is (the section, its region), its name
// and the groups above it in both languages, its place among its group's parts; with a small picture of it
// when asked (the Study page opens, the app goes to the background). Not while the review or a note page
// has the model, and not before the parts list is read.
function rememberPart( id, picture = false ) {
  if ( ! home || ! id || ! tree || ! viewer || notePageOpen || window.skullApp?.review?.open ) return;
  if ( ! tree.rows.has( id ) || sectionCard?.group ) return;
  const order = stepOrder(), row = tree.rows.get( id );
  const mates = row.parent ? row.parent.parts.filter( ( k ) => order.includes( k ) ) : order;
  const member = homeOf( section, id, manifest ), reg = REGISTRY.regions.find( ( r ) => r.id === member );
  const rec = { section: section.id, part: id, region: reg?.layer_of?.[ 0 ] || member,
    name: { vi: tree.labelIn( id, 'vi' ), en: tree.labelIn( id, 'en' ) }, way: tree.wayOf( id ),
    i: mates.indexOf( id ) + 1, n: mates.length };
  let pic = null;
  if ( picture ) { try { pic = partPicture( window.skullApp, id ); } catch ( e ) { pic = null; } }
  home.remember( rec, pic );
}
// "Continue": the part last studied is opened again (in its own section, which is loaded first when another is in view)
function openLast( last ) {
  if ( last.section !== section.id ) {
    const entry = sectionById( last.section );
    if ( entry ) { switchSection( entry, last.part ); return; }
  }
  setPage( 'model', false );
  if ( viewer?.parts.has( last.part ) ) {
    if ( viewer.selected !== last.part ) { framingStarts(); pickFromList( last.part ); }
    else if ( $( 'card' ).hidden ) onSelect( last.part );
  }
  $( 'view' ).focus( { preventScroll: true } );
}

// ---- the marks of the parts list (redesign): how far the review has got with each part
// (feat_review.js partStates: 'new', 'learning', 'known'); the legend at the list's foot shows with them ----
let partProgress = null;
let marksIn = false, notesGone = false; // the review's marks are in, or will not come; the notes will not come (tree.js refresh)
// (now: all of it at once, for a page that is put away)
async function readProgress( now = false ) {
  let next = null;
  try { next = window.skullApp?.review?.partStates?.() || null; } catch ( e ) { next = null; }
  partProgress = next && next.size ? next : null;
  marksIn = true;
  const legend = $( 'tree-legend' );
  if ( legend && legend.hidden === !! partProgress ) {
    // (it takes a line of the list: the chosen part, if it stood in view, still does)
    const id = drawerOpen() && viewer?.selected, seen = id && tree?.inView( id );
    legend.hidden = ! partProgress;
    if ( seen ) tree.scrollTo( id );
  }
  refreshTree();
  if ( ! now ) await new Promise( nextTurn );
  readHomeData();
}
// the Study page's numbers (feat_review.js homeData); done: the review has started, or there is none
function readHomeData( done = false ) {
  if ( ! home ) return;
  let data = null;
  try { data = window.skullApp?.review?.homeData?.() || null; } catch ( e ) { data = null; }
  home.setData( data, done );
}

// The parts list opens or closes (its chip on the stage, its fold button, the search button, Escape,
// the line under the card's buttons, panel=parts and drawer=1 in the address).
// Wide, it stands beside the rail and is open unless it was folded away (remember: the student's own choice is
// kept on this device); upright, it lies over the stage and starts closed. layout: false when the
// caller measures the page itself.
let booting = true; // until the page's first layout: the list then waits for the tree's file rather than build a stand-in
function setPartsOpen( open, { remember = true, layout = true } = {} ) {
  open = !! open;
  if ( remember && listStays() && state.listFolded !== ! open ) { state.listFolded = ! open; save( 'listFolded' ); }
  if ( open === drawerOpen() ) return;
  const app = $( 'app' ).getBoundingClientRect();   // (asked for before anything changes: after that the whole page would be laid out for it)
  const field = $( 'parts-search' ), drawer = $( 'parts-drawer' );
  // focus inside the closing list would be lost: it goes to the chip that opens it
  const focusBack = ! open && drawer.contains( document.activeElement );
  if ( ! open && document.activeElement === field ) field.blur();
  if ( open ) { if ( ! booting || tree ) needTree(); lowerSheetForDrawer(); }
  drawer.hidden = ! open;
  document.body.classList.toggle( 'list-open', open );
  $( 'parts-tab' ).setAttribute( 'aria-expanded', String( open ) );
  $( 'parts-tab' ).classList.toggle( 'open', open );
  syncDrawerLabel();
  // upright: the framing inset of a list that was open goes when it closes
  if ( ! open ) uprightInset = false;
  if ( layout ) updateInsets( true, true, app );
  if ( focusBack ) $( 'parts-tab' ).focus( { preventScroll: true } );
  // (its rows were kept up while it was closed; they are gone through once more, by hand after the picture that shows the list)
  const rows = () => { if ( ! open || ! tree || ! drawerOpen() ) return; refreshTree(); if ( viewer?.selected ) tree.scrollTo( viewer.selected ); };
  if ( open && byHand() ) afterPaint( rows ); else rows();
}

// Upright in a short window: the list opening over a sheet at half (or tall) leaves it too
// little room above the sheet, so the sheet goes down to peek (not remembered as the user's height). If
// that is still too little, the list reaches down over the sheet (placePanels).
const DRAWER_ROOM = 280; // px from the window's top to the sheet's top that the list wants
function lowerSheetForDrawer() {
  const el = $( 'card' );
  if ( isWide() || isPhone() || el.hidden || ! cardState.px || ! cardState.sheet || cardState.sheet === 'peek' || cardState.drag ) return;
  // the sheet's top once the list is open (a tall sheet comes down to half then)
  const px = cardState.px, h = cardState.sheet === 'tall' ? px.half || px.peek : px[ cardState.sheet ];
  if ( el.getBoundingClientRect().bottom - h - $( 'app' ).getBoundingClientRect().top < DRAWER_ROOM ) cardState.sheet = 'peek';
}

// ---- the parts drawer: tab, tree, eyes, search (tree.js holds the tree itself) ----
// The two layouts: wide is this media query (a low window, a phone on its side, is wide too: a sheet of a third of
// its height would show the card's name and little else), upright is every other window. The style sheets use the
// same string, and for "upright" its opposite.
const WIDE = '(min-width: 900px) and (min-aspect-ratio: 1/1), (min-width: 600px) and (max-height: 480px)';
// (2026-12-17: the notes split upright puts the card at the right of the 3D view, as when wide: js/note_page.js)
const isWide = () => matchMedia( WIDE ).matches || document.documentElement.classList.contains( 'np-split-v' );
// (redesign) a phone, or an iPad's slide-over and narrow split (the style sheets use the same string): the rail is a bar
// at the window's foot, the parts list, the notes list and the review's dashboard are pages over the stage, the layers
// open from a button of the top strip, and the card stays a sheet, above the bar
const PHONE = '(max-width: 599px)';
// the windows whose top strip has no room for the layers' buttons: they open from one button there (css/app.css)
const FEW = '(max-width: 599px), (max-height: 480px)';
// the parts list stands open beside the stage by itself: wide, but not on a phone's side, where list, model and card
// do not fit side by side (it is opened for a pick there, and closes with it)
const listStays = () => isWide() && ! matchMedia( FEW ).matches;
const isPhone = () => matchMedia( PHONE ).matches;
// that bar's height (0: the rail is a column, or is put away)
const barHeight = () => { const r = $( 'rail' ); return r && r.getClientRects().length && r.offsetWidth > r.offsetHeight ? r.offsetHeight : 0; };
const drawerOpen = () => ! $( 'parts-drawer' ).hidden;
// upright: a framing that started while the drawer was open frames into the area right of the
// drawer and its tab, until the drawer closes
let uprightInset = false;

// The region's own description for "Spread apart" (which parts move as one, a part's own way
// out, the midline). The page works without it: every part is then its own unit.
function loadSpreadFile() {
  if ( ! section.spreadUrl ) return Promise.resolve( null );
  return readSpread( section ).catch( () => null );
}

function loadTreeFile() {
  if ( ! section.treeUrl ) return Promise.resolve( null );
  // (a region with members: their trees one after the other, each member a group of its own)
  return readJson( section.treeUrl )
    .then( ( d ) => ( d && section.members ? { ...d, section: { id: section.id }, label: section.label || d.label } : d ) )
    .catch( ( e ) => { console.warn( 'parts tree not loaded:', e && e.message ); return null; } );
}

// Builds the tree from the file's data, or (data missing or wrong) one flat group per class. The
// search text, the open groups and the selection carry over.
function buildTree( data ) {
  let checked = data ? checkTree( data, manifest, !! section.members ) : null;
  if ( data && ! checked ) console.warn( 'parts tree: the file does not match the manifest; one flat group per class is shown' );
  if ( ! checked ) checked = fallbackTree( manifest, section );
  if ( sectionCard ) {
    sectionCard.groups = checked.groupCards;
    if ( sectionCard.content ) { sectionCard.refresh(); updateInsets(); }
  }
  if ( ! tree ) {
    tree = new PartsTree( { root: $( 'parts-tree' ), none: $( 'parts-none' ), manifest, viewer: () => viewer,
      onPick: pickFromTree, onEye: eyeTap, onSave: saveOpen, beforeTap: blurSearch, beforeOpen: leaveListPage,
      content: () => sectionCard?.content, depth: () => state.depth, onCard: ( id, names ) => { leaveListPage(); openGroupCard( id, names ); }, layers: () => treeLayers,
      hasNotes: ( id ) => !! window.skullApp?.notes?.hasNotes( id ),
      groupNotes: ( id ) => window.skullApp?.notes?.groupNotes?.( id ) ?? null,
      onGroupNotes: ( id ) => window.skullApp?.notes?.openGroupNotes?.( id ),
      allOff: $( 'parts-off' ),
      short: () => findLoaded.short,
      onFilter: ( text, n, sure, follows ) => others?.update( text, sure, follows ),
      progress: () => partProgress, progressComes: () => ! marksIn && !! section.questionsUrl, notesCome: () => ! notesGone && ! window.skullApp?.notes?.treeData,
      onGroupOpen: ( id, ids ) => {
        if ( ! viewer?.selected ) { framingStarts(); viewer?.frameRegion( ids ); }
      } } );
  }
  // (a view that goes on with a layer or a region more or less: the groups that were open there)
  const saved = ( ! SELFTEST && carriedView()?.list?.open ) || state.open[ checked.section ];
  tree.build( checked, Array.isArray( saved ) ? saved.slice() : [] );
  treeBuilds ++;
  // the layer headings' names: asked for only when a region shows two layers or more
  if ( treeLayers === null && [ ...tree.groups.values() ].some( ( g ) => g.node.kind === 'layer' ) ) loadLayers();
  if ( viewer?.selected ) tree.reveal( viewer.selected, drawerOpen() );
  refreshTree();
  // (the card's stepper and path come with the tree: the head may grow)
  if ( syncStep() ) updateInsets();
  return tree.data;
}

// The tree, built now if its file has not arrived yet (one flat group per class until it does).
function needTree() {
  if ( ! tree ) buildTree( null );
  return tree;
}

// names, counts and eyes of the tree, and the count on the tab ("51", or "3/51")
// (a round of the review fills the screen, the list is put away: it follows when the round ends, updateInsets)
let treeWaits = false;
function refreshTree() {
  treeWaits = document.body.classList.contains( 'rv-focus' );
  if ( treeWaits ) return;
  const { n: shown, total } = ui.partCounts( manifest, viewer );
  const text = shown >= total ? String( total ) : shown + '/' + total;
  if ( $( 'parts-count' ).textContent !== text ) $( 'parts-count' ).textContent = text;
  if ( tree ) tree.refresh();
  chips?.sync();
}

// only the user's own taps on a chevron or a group's name come here; the flat list shown while
// the tree file is missing never writes over the remembered open groups of the real tree
function saveOpen( ids ) {
  if ( tree.data.fallback ) return;
  const open = SELFTEST ? state.open : { ...state.open, ...readOpen( readSettings().open ) };
  state.open = { ...open, [ tree.data.section ]: ids };
  save( 'open' );
}

function syncDrawerLabel() {
  const tab = $( 'parts-tab' );
  tab.dataset.tAria = drawerOpen() ? 'parts_close' : 'parts_open';
  const s = t( tab.dataset.tAria );
  tab.setAttribute( 'aria-label', s );
  tab.title = s;
}

// a tap on a part row or an eye while the field has focus takes the focus off it (the on-screen
// keyboard closes); the filter stays
function blurSearch() {
  const f = $( 'parts-search' );
  if ( document.activeElement === f ) f.blur();
}

let shortAsked = false;
function setSearch( text ) {
  const f = $( 'parts-search' );
  if ( f.value !== text ) f.value = text;
  $( 'search-clear' ).hidden = ! f.value;
  needTree().setFilter( f.value );
  // the short forms ("tmj": content/search_abbr.json) are read at the first search text; when they are in,
  // the text then in the field is searched again
  if ( f.value && ! shortAsked ) { shortAsked = true; if ( ! findLoaded.short ) loadShort().then( () => { if ( f.value ) tree.setFilter( f.value ); } ); }
}

// A framing is about to start (a pick from the tree, an eye while parts are kept, "Only this", a
// view button, Reset, "Show all"): upright with the drawer open, it frames into the area right of
// the drawer and its tab from now on.
function framingStarts() {
  if ( isWide() || isPhone() || ! drawerOpen() || uprightInset ) return;
  uprightInset = true;
  updateInsets( true, false );
}

function pickFromTree( id, soon = false ) {
  leaveListPage();
  framingStarts();
  pickFromList( id, { soon } );
}
// a phone: the list is a page over the model, so a row that opens something on the model closes it
function leaveListPage() { if ( matchMedia( FEW ).matches && drawerOpen() ) setPartsOpen( false ); }

// An eye: shows or hides the part (or the group) without selecting it, in one batch. Hiding the
// selected part closes its card (the viewer deselects it, as Hide does). The viewer refuses a
// batch that would leave nothing on screen; the eyes are disabled then anyway.
function eyeTap( ids, hidden ) {
  if ( viewer.keeping && viewer.framed ) framingStarts();
  viewer.setPartsHidden( ids, hidden, true );
}

function wireDrawer() {
  const tab = $( 'parts-tab' ), field = $( 'parts-search' );
  // the tab acts on a tap only: a press that ends within 10 px of where it began (or the keyboard)
  let press = null, tapOk = false;
  tab.addEventListener( 'pointerdown', ( e ) => { press = { x: e.clientX, y: e.clientY }; tapOk = false; } );
  tab.addEventListener( 'pointerup', ( e ) => { tapOk = !! press && Math.hypot( e.clientX - press.x, e.clientY - press.y ) <= 10; press = null; } );
  tab.addEventListener( 'pointercancel', () => { press = null; tapOk = false; } );
  tab.addEventListener( 'click', ( e ) => {
    const ok = e.detail === 0 || tapOk; // detail 0: Enter or Space
    tapOk = false;
    if ( ok ) setPartsOpen( ! drawerOpen() );
  } );
  $( 'drawer-close' ).addEventListener( 'click', () => setPartsOpen( false ) );
  // the stage's search button (shown while the list is put away): the list opens with the field ready
  $( 'stage-search' ).addEventListener( 'click', () => { setPartsOpen( true ); field.focus( { preventScroll: true } ); } );
  // (what it looks through is made ready while the keyboard comes up)
  field.addEventListener( 'focus', () => { tree?.warm(); others?.index.load(); } );
  field.addEventListener( 'input', () => setSearch( field.value ) );
  field.addEventListener( 'keydown', ( e ) => {
    // Enter (the on-screen keyboard's Search key) takes the focus off the field and keeps the filter
    if ( e.key === 'Enter' ) { e.preventDefault(); field.blur(); }
  } );
  // a change of the window's height skipped while the field had focus (see updateInsets) is
  // caught up when the focus has left it (after the blur: during it the field may still count as
  // focused)
  field.addEventListener( 'blur', () => setTimeout( () => {
    if ( document.activeElement !== field && lastSize.h !== $( 'app' ).getBoundingClientRect().height ) updateInsets();
  }, 0 ) );
  $( 'search-clear' ).addEventListener( 'click', () => { setSearch( '' ); field.focus( { preventScroll: true } ); } );
  // while the field has focus, the drawer's visible bottom follows the visual viewport (the
  // on-screen keyboard), so results are not hidden under it
  const vv = window.visualViewport;
  if ( vv ) {
    const follow = () => {
      const d = $( 'parts-drawer' );
      const cover = document.activeElement === field ? Math.max( 0, window.innerHeight - vv.offsetTop - vv.height ) : 0;
      d.style.setProperty( '--kb', cover + 'px' );
    };
    vv.addEventListener( 'resize', follow );
    field.addEventListener( 'focus', follow );
    field.addEventListener( 'blur', follow );
  }
}

// the view buttons: the one of the marked view is pressed (Reset never is)
function syncViewMark( name ) {
  document.querySelectorAll( '#views button[data-view]' ).forEach( ( b ) => {
    if ( b.classList.contains( 'reset' ) ) return;
    const on = String( b.dataset.view === name );
    if ( b.getAttribute( 'aria-pressed' ) !== on ) b.setAttribute( 'aria-pressed', on );
  } );
}

let factsTimer = 0;
function setSpeedOpen( open ) {
  $( 'speed' ).hidden = ! open;
  $( 'btn-speed' ).setAttribute( 'aria-expanded', String( open ) );
  $( 'btn-speed' ).classList.toggle( 'on', open );
  $( 'card' ).style.visibility = open ? 'hidden' : '';
  clearInterval( factsTimer );
  if ( open ) { refreshSpeedFacts(); factsTimer = setInterval( refreshSpeedFacts, 700 ); }
  updateInsets();
}

// A pick from the parts list brings the part back if it was hidden and selects it. While parts
// are kept ("Only this" was used) it joins them and all the parts shown are framed together
// (focusPart does that itself while keeping); otherwise the part is turned towards the user with
// the whole skull in view, or, with several regions on, brought into view from the angle as it is.
// soon: by her finger (see Viewer.select): the part is lit first, then its card comes, then the camera goes to it
function pickFromList( id, { soon = false } = {} ) {
  // a review or a test running: the model is part of the question, nothing is picked (feat_review.js)
  if ( featureAction( 'blockPartPick' ) ) return;
  featureAction( 'beforePartPick' );
  if ( selectPart( id, { soon: soon && ! document.body.classList.contains( 'reviewing' ) } ) ) viewer.focusPart( id );
}

function selectPart( id, { transient = false, soon = false } = {} ) {
  const p = viewer.parts.get( id );
  if ( ! p ) return false;
  // 2026-12-17 (his ask): while a part's notes are open (corner model, split, full) the model is that
  // part's: another part is not chosen; closing the notes frees the choice again
  const lock = window.skullApp?.partLock;
  if ( lock && ( Array.isArray( lock ) ? ! lock.includes( id ) : id !== lock ) ) { partLocked( lock ); return false; }
  // (a group's card gives way to the part's: drawn here only when the part stays the same one, else the pick draws it)
  if ( id === viewer.selected && sectionCard?.closeGroup() ) onSelect( id, true );
  if ( p.hidden ) { p.hidden = false; viewer.applyVisibility(); viewer.emit( 'visibility' ); }
  const prev = applyingViewPresets;
  if ( transient ) applyingViewPresets = true;
  try { viewer.select( id, { soon } ); } finally { applyingViewPresets = prev; }
  return true;
}

function partLocked( lock ) {
  const named = window.skullApp?.partLockName, p = viewer.parts.get( Array.isArray( lock ) ? lock[ 0 ] : lock );
  ui.notice( () => fill( t( 'np_lock' ), { part: named ? nameOf( named ) : p ? nameOf( p.def ) : '' } ), 3500 );
}

// ---- the card's stepper and path (redesign): "Part 2 / 5" inside the part's own group of the
// parts list, the part before and the part after it in the list's order (the textbook's), and the
// groups the part stands under. Parts of a layer that is turned off are passed over. ----
function stepOrder() {
  if ( ! tree || ! viewer ) return [];
  const off = viewer.layerOff;
  return [ ...tree.rows.keys() ].filter( ( id ) => { const p = viewer.parts.get( id ); return p && ! p.missing && ! ( off.size && off.has( layerOf( p.def ) ) ); } );
}
function stepFrom( id, by, order = stepOrder() ) {
  const i = order.indexOf( id );
  return i < 0 || order.length < 2 ? null : order[ ( i + by + order.length ) % order.length ];
}
// a part's or a group's name as its row of the parts list shows it
function stepName( id ) {
  return tree?.nameAt( id ) || '';
}
// Fills the stepper and the path for the selected part (none on a group's card, or before the
// parts list is read). True when the stepper came or went (the card's head changed its height).
// fit: false: the page is not laid out for it here; the caller does that itself (fitStep), once all is written.
function syncStep( fit = true ) {
  const box = $( 'card-step' ), path = $( 'card-path' );
  if ( ! box || ! path ) return false;
  const id = viewer?.selected, row = id && ! sectionCard?.group ? tree?.rows.get( id ) : null;
  // the groups above the part, the outermost first (a layer's heading is not part of the way)
  path.textContent = '';
  const way = [];
  for ( let g = row?.parent; g; g = g.parent ) if ( g.node.kind !== 'layer' && g.nm.textContent ) way.unshift( g.nm.textContent );
  // (the kind of part, first of the facts that stand next in the line, is not said again after a way that names it)
  const kind = $( 'card-facts' ).firstElementChild;
  if ( kind ) kind.hidden = way.includes( kind.querySelector( 'dt.quiet + dd' )?.textContent );
  ui.markFacts();
  way.forEach( ( name, i ) => {
    if ( i ) { const sep = document.createElement( 'span' ); sep.className = 'sep'; sep.setAttribute( 'aria-hidden', 'true' ); sep.textContent = '›'; path.append( sep ); }
    path.append( name );
  } );
  path.hidden = ! way.length;
  const order = row ? stepOrder() : [];
  const next = row ? stepFrom( id, 1, order ) : null, prev = row ? stepFrom( id, - 1, order ) : null;
  const was = box.hidden;
  box.hidden = ! next;
  box.parentElement.classList.toggle( 'no-step', ! next );
  if ( next ) {
    // counted inside the part's own group (the whole list for a part that stands in none)
    const mates = row.parent ? row.parent.parts.filter( ( k ) => order.includes( k ) ) : order;
    stepCount = { i: mates.indexOf( id ) + 1, n: mates.length };
    box.classList.remove( 'long' );
    $( 'step-pos' ).textContent = fill( t( 'step_pos' ), stepCount );
    ui.writeName( $( 'step-next-name' ), stepName( next ), 15 ); // (the pill is narrower than a row of the list)
    if ( fit ) fitStep();
    for ( const [ b, key, to ] of [ [ $( 'step-prev' ), 'step_prev', prev ], [ $( 'step-next' ), 'step_next', next ] ] ) {
      const said = fill( t( key ), { name: stepName( to ) } );
      b.setAttribute( 'aria-label', said ); b.title = said;
    }
  }
  return was !== box.hidden;
}
// a long name gets the room of the count's word ("22 / 23"): in Vietnamese "Thần kinh bì cẳng tay trong"
// stood on three lines where the English name stood on two; the longest get the whole row, the count above it
// ("Collateral ligaments of the interphalangeal joints of the foot" stood on five)
let stepCount = null; // { i, n } as syncStep wrote it
function fitStep() {
  const box = $( 'card-step' ), name = $( 'step-next-name' );
  if ( ! box || box.hidden || ! stepCount ) return;
  const lines = () => Math.round( name.offsetHeight / parseFloat( getComputedStyle( name ).lineHeight ) );
  if ( lines() > 2 ) $( 'step-pos' ).textContent = fill( t( 'step_pos_short' ), stepCount );
  if ( lines() > 3 ) { box.classList.add( 'long' ); $( 'step-pos' ).textContent = fill( t( 'step_pos' ), stepCount ); }
}
function step( by, soon = false ) {
  const to = viewer?.selected && stepFrom( viewer.selected, by );
  if ( ! to || featureAction( 'blockPartPick' ) ) return;
  framingStarts();
  pickFromList( to, { soon } );
}

// ---- Relations: a jump to another part keeps the way back (up to five steps). The back button
// sits at the top of the card; any other choice of a part forgets the way back. ----
const navStack = [];
let jumping = false;
function relationsFeature() { return featureHandles.find( ( feature ) => feature.snapshot && feature.restore ) || null; }
function jumpTo( id ) {
  const from = viewer.selected;
  if ( ! viewer.parts.has( id ) || ! from || from === id ) return false;
  navStack.push( { part: from, tab: sectionCard?.active || null, state: relationsFeature()?.snapshot() || null } );
  while ( navStack.length > 5 ) navStack.shift();
  jumping = true;
  try { if ( selectPart( id ) ) viewer.focusPart( id ); } finally { jumping = false; }
  syncBack();
  return true;
}
// The same for a landmark (a space or a joint painted on the bones): it opens as it does from the parts list, and
// the way back leads to the row, on another bone or on the same one, and to the model as it was: the bones that the
// place hid (one that its neighbours cover is shown on its bone alone) and the spread come back.
function jumpToMark( id ) {
  const from = viewer.selected, lm = window.skullApp?.landmarks, lock = window.skullApp?.partLock;
  if ( ! from || ! lm?.byId.has( id ) || featureAction( 'blockPartPick' ) ) return false;
  if ( lock ) { partLocked( lock ); return false; }
  const step = { part: from, tab: sectionCard?.active || null, state: relationsFeature()?.snapshot() || null, mark: id, apart: viewer.apart.on };
  for ( const layer of viewer.layersOffOf( lm.byId.get( id ).part ) ) viewer.setLayerOff( layer, false ); // (as a row that leads to a part does)
  const shown = viewer.shownNow();
  jumping = true;
  let ok = false;
  try { ok = lm.select( id, { source: 'relation' } ); } finally { jumping = false; }
  if ( ! ok ) return false;
  if ( shown.ids.some( ( key ) => viewer.parts.get( key ).hidden ) ) step.shown = shown;
  navStack.push( step );
  while ( navStack.length > 5 ) navStack.shift();
  syncBack();
  return true;
}
function goBack() {
  const step = navStack.pop();
  if ( ! step ) return;
  jumping = true;
  const lm = window.skullApp?.landmarks;
  if ( step.mark && lm?.active === step.mark ) lm.clearSelection();
  if ( step.shown ) viewer.showAgain( step.shown );
  for ( const layer of viewer.layersOffOf( step.part ) ) viewer.setLayerOff( layer, false ); // (turned off meanwhile)
  try { if ( selectPart( step.part ) ) viewer.focusPart( step.part ); } finally { jumping = false; }
  if ( step.apart && ! viewer.apart.on && ! viewer.apartPending ) viewer.setApartSoon();
  if ( step.tab && step.tab !== 'relations' ) sectionCard?.showTab( step.tab );
  if ( step.state ) relationsFeature()?.restore( step.state );
  syncBack();
  $( 'card-back' )?.focus( { preventScroll: true } );
  if ( ! navStack.length ) $( 'card-close' ).focus( { preventScroll: true } );
}
// layout: false: the caller lays the page out itself, right after.
function syncBack( layout = true ) {
  let back = $( 'card-back' );
  const step = navStack[ navStack.length - 1 ];
  const show = ( on ) => { back.hidden = back.parentElement.hidden = ! on; back.closest( '.card-head' ).classList.toggle( 'has-back', on ); };
  if ( ! step ) { if ( back && ! back.hidden ) { show( false ); if ( layout ) updateInsets(); } return; }
  if ( ! back ) {
    back = document.createElement( 'button' );
    back.type = 'button';
    back.id = 'card-back';
    back.addEventListener( 'click', goBack );
    // (above the name, in the card's head: upright the head stays on top while the sheet scrolls)
    const row = document.createElement( 'div' );
    row.className = 'card-back-row';
    row.append( back );
    $( 'card' ).querySelector( '.card-head' ).prepend( row );
    show( true );
  }
  const text = fill( t( 'rel_back' ), { name: nameCap( viewer.parts.get( step.part )?.def ) } );
  if ( back.textContent !== text ) back.textContent = text;
  back.dataset.to = step.part;
  if ( back.hidden ) { show( true ); if ( layout ) updateInsets(); }
}

// the card of a region or a group (the intro line of the Parts panel); names: the row's own
// names, for a card that carries none (a region's)
function openGroupCard( id, names ) {
  if ( featureAction( 'blockPartPick' ) ) return;
  if ( ! sectionCard?.openGroup( id, manifest, state, names ) ) return;
  syncStep();
  forgetWhole();
  cardSelected();
  updateInsets();
}
// With nothing selected the way back belongs to the whole a row opened (openWhole): it goes when that card is
// closed or another group's card is opened.
function forgetWhole() {
  if ( viewer.selected || ! navStack.length ) return;
  navStack.length = 0;
  syncBack();
}

function closeCard() {
  if ( sectionCard?.closeGroup() ) { forgetWhole(); onSelect( viewer.selected, true ); }
  else viewer.select( null );
}

let applyingViewPresets = false;
function rememberSelection( id ) {
  if ( applyingViewPresets || SELFTEST ) return;
  state.selected = { ...objectRecord( readSettings().selected ) };
  if ( id ) state.selected[ section.id ] = id;
  else delete state.selected[ section.id ];
  save( 'selected' );
}

let lastSelected = null; // the part selected before this selection (or none)
function onSelect( id, quiet, moving = false ) {
  const part = id ? manifest.parts.find( ( p ) => p.id === id ) : null;
  const card = $( 'card' ), was = lastSelected;
  lastSelected = id || null;
  // focus inside the card when it closes would be lost (see below)
  const focusBack = ! id && ! card.hidden && card.contains( document.activeElement );
  // Everything is written first and the page is laid out once, at the end: each size read in between would have the
  // browser lay out the half-written page again (up to ten times at one pick)
  const fresh = !! id && ! quiet; // (another part's card starts at its top: see below)
  if ( sectionCard ) {
    if ( ! quiet ) sectionCard.closeGroup();
    const side = part?.side;
    sectionCard.render( manifest, part, state, side, { top: fresh } );
  } else ui.renderCard( manifest, part );
  for ( const feature of featureHandles ) feature.afterCard?.( part );
  syncStep( false );
  if ( ! quiet && ! jumping && navStack.length ) navStack.length = 0;
  syncBack( false );
  if ( ! quiet ) {
    rememberSelection( id );
    if ( id ) cardSelected( false );
    rememberPart( id );
  }
  syncKeep( false );
  // the groups above a newly selected row open (not remembered); in view when the drawer is
  // open. A quiet refresh (the language, the tips arriving) opens nothing: a group the user
  // closed stays closed.
  // (the list beside the rail is open from the start, before the tree's file has come: it then reveals the row itself, buildTree)
  const list = () => { refreshTree(); if ( fresh && tree ) tree.reveal( id, false ); }, inView = () => { if ( fresh && tree && drawerOpen() ) tree.scrollTo( id ); };
  if ( ! moving ) list();
  fitStep();
  if ( fresh ) ui.scrollCard();
  if ( moving ) window.skullApp?.landmarks?.soon();
  updateInsets();
  // (right after a tap the model still moves: the card has its turn now, the landmarks and the list theirs after the next frame)
  if ( ! moving ) inView(); else viewer._afterDrawn( () => { if ( viewer.selected === ( id || null ) ) { list(); inView(); } } );
  if ( fresh ) hideHint();
  // the card closed with the focus in it: the focus goes to the row of the part that was
  // selected (drawer open), else to the model
  if ( focusBack ) {
    const row = drawerOpen() && was && tree?.rowVisible( was ) ? tree.rows.get( was ).name : null;
    ( row || $( 'view' ) ).focus( { preventScroll: true } );
  }
}

// The card's line under the buttons follows what is shown; "Hide" is off while the selected part
// is the only one shown (the screen must never become empty that way).
// True when the line changed its form (see ui.renderKeepHint).
// place: false: the caller lays the page out itself, right after.
function syncKeep( place = true ) {
  if ( ! viewer ) return false;
  const formChanged = ui.renderKeepHint( manifest, viewer );
  const sel = viewer.selected;
  $( 'btn-hide' ).disabled = !! sel && ui.shownParts( manifest, viewer ) === 1 && ! viewer.parts.get( sel )?.hidden;
  ui.showAction( $( 'btn-inside' ), !! cutOf( sel ) );
  syncApart( place );
  return formChanged;
}

// ---- "Spread apart": the card's third button follows the viewer (the event 'apart'), whatever
// changed it: "Put back" and pressed while spread; greyed while fewer than two parts are shown ----
function syncApart( place = true ) {
  const b = $( 'btn-apart' );
  if ( ! b || ! viewer ) return;
  // a region with no spread (the inside of bone): no button
  if ( section.noSpread ) { if ( ! b.hidden ) b.hidden = true; return; }
  const on = viewer.apart.on || viewer.apartPending;
  const pressed = String( on ), key = on ? 'together' : 'apart', w = b.querySelector( '.apart-word' );
  if ( b.getAttribute( 'aria-pressed' ) !== pressed ) b.setAttribute( 'aria-pressed', pressed );
  b.disabled = ! on && ! viewer.canApart();
  if ( w.dataset.t !== key || w.textContent !== t( key ) ) { w.dataset.t = key; w.textContent = t( key ); }
  // (the button keeps the width of the longer of its two words: css/app.css #btn-apart::after)
  const other = t( on ? 'apart' : 'together' );
  if ( b.dataset.other !== other ) b.dataset.other = other;
  const amt = $( 'spread-amount' );
  if ( amt ) {
    const show = !! viewer.apart.on, turns = amt.hidden === show;
    if ( turns ) amt.hidden = ! show;
    const out = $( 'spread-value' ), txt = '×' + viewer.spreadScale.toLocaleString( state.lang === 'en' ? 'en' : 'vi' );
    if ( out.textContent !== txt ) out.textContent = txt;
    const r = $( 'spread-range' );
    r.setAttribute( 'aria-label', t( 'spread_amount' ) );
    if ( + r.value !== viewer.spreadScale ) r.value = String( viewer.spreadScale );
    // (measured only when the slider comes or goes: in the middle of a click a measurement costs a forced layout)
    if ( turns ) footChanged();
  }
  if ( place ) placePutBack();
}
// something came or went over the row of views: what floats on the stage keeps clear of it
function footChanged() { placeFootBoxes(); placeToasts(); if ( ! $( 'hint' ).hidden ) placeHint( $( 'hint' ) ); }

// ---- the switch of "Only this", at the stage's foot as long as it has something to show: whether the other layers that
// are on stand pale round the part. True: it came or went ----
function syncRest() {
  const b = $( 'rest-pale' );
  if ( ! b || ! viewer ) return false;
  // (a page's picture may have brought its own: that is over with its "Only this")
  if ( ! viewer.keeping && viewer.restPale !== state.restPale ) viewer.restPale = state.restPale;
  const on = String( viewer.restPale ), show = viewer.hasRest, turns = b.hidden === show;
  if ( b.getAttribute( 'aria-checked' ) !== on ) b.setAttribute( 'aria-checked', on );
  if ( ! turns ) return false;
  const had = document.activeElement === b;
  b.hidden = ! show;
  if ( had ) $( 'view' ).focus( { preventScroll: true } );
  footChanged();
  return true;
}

// The floating "Put back" (owner, 2026-12-07): shown while any part is off its home and the card
// does not show its own "Put back" (closed, or that button out of sight: a sheet at its lowest);
// at a corner of the free area, the first one clear of the parts tab, the drawer, the card or
// sheet, the hint and notices, the corner row and the Display menu (top right, bottom right,
// top left, bottom left); the arrows keep clear of it (see RailArrows' avoid). A focus on it
// when it goes moves to the model.
const PUTBACK_GAP = 12;
// The spread's slider and the switch of "Only this" (and Reset, where it stands over the row of views) lie on the model's free
// area: they come and go, so the area does not count them (but for the switch, see updateInsets). The names on
// the model keep clear of them.
let footBoxes = [];
function placeFootBoxes( app = $( 'app' ).getBoundingClientRect() ) {
  const shown = ( el ) => !! el && ! el.hidden && el.getClientRects().length > 0;
  const views = $( 'views' ), row = views.querySelector( '.views-six' );
  const top = shown( row ) ? row.getBoundingClientRect().top : Infinity;
  const now = [ $( 'rest-pale' ), $( 'spread-amount' ), views.querySelector( '.reset' ) ].filter( shown ).map( ( el ) => el.getBoundingClientRect() )
    .filter( ( r ) => r.height > 0 && r.bottom <= top + 1 ).map( ( r ) => ( { l: r.left - app.left - 4, t: r.top - app.top - 4, r: r.right - app.left + 4, b: r.bottom - app.top + 4 } ) );
  if ( JSON.stringify( now ) !== JSON.stringify( footBoxes ) ) { footBoxes = now; viewer?.requestRender(); }
}
let putBackBox = null; // where it stands on the stage: the names on the model keep clear of it
// a hint, a notice or the message that a newer version is live came or went: what floats on the stage keeps clear of it
function aroundNotices() { placePutBack(); railArrows?.layout(); }
function placePutBack() {
  const b = $( 'btn-putback' );
  if ( ! b || ! viewer ) return;
  const ap = viewer.apart, off = ap.on && ap.offsets.size > 0;
  const own = $( 'btn-apart' ), card = $( 'card' );
  let cardShows = false;
  if ( off && ! card.hidden && own && own.getClientRects().length && own.getAttribute( 'aria-pressed' ) === 'true' ) {
    const r = own.getBoundingClientRect(), c = card.getBoundingClientRect();
    cardShows = r.height > 0 && r.top >= Math.max( 0, c.top ) - 0.5 && r.bottom <= Math.min( window.innerHeight, c.bottom ) + 0.5;
  }
  const show = off && ! cardShows;
  if ( ! show ) {
    if ( ! b.hidden ) {
      const had = document.activeElement === b;
      b.hidden = true;
      putBackBox = null;
      if ( had ) $( 'view' ).focus( { preventScroll: true } );
      railArrows?.layout();
    }
    return;
  }
  const was = b.hidden;
  b.hidden = false;
  const app = $( 'app' ).getBoundingClientRect(), W = app.width, H = app.height, ins = viewer.insets;
  const w = b.offsetWidth, h = b.offsetHeight;
  const boxes = [ 'rail', 'parts-tab', 'stage-search', 'layer-bar', 'btn-layers', 'cut-bar', 'parts-drawer', 'card', 'hint', 'notice', 'update-banner', 'display-menu', 'speed', 'views', 'spread-amount', 'rest-pale' ]
    .map( ( id ) => $( id ) ).filter( ( el ) => el && ! el.hidden && el.getClientRects().length )
    .map( ( el ) => el.getBoundingClientRect() ).filter( ( r ) => r.width > 0 && r.height > 0 )
    .map( ( r ) => ( { l: r.left - app.left, r: r.right - app.left, t: r.top - app.top, b: r.bottom - app.top } ) );
  const g = PUTBACK_GAP, fl = ins.left, fr = W - ins.right, ft = ins.top, fb = H - ins.bottom;
  // (where the message that a newer version is live reaches into the first corner, on a phone, the button stands under it)
  const news = $( 'update-banner' ), under = news && ! news.hidden ? news.getBoundingClientRect().bottom - app.top + g : 0;
  const spots = [ [ fr - g - w, ft + g ], ...( under ? [ [ fr - g - w, Math.max( under, ft + g ) ] ] : [] ), [ fr - g - w, fb - g - h ], [ fl + g, ft + g ], [ fl + g, fb - g - h ] ]
    .map( ( [ x, y ] ) => [ Math.max( g, Math.min( x, W - g - w ) ), Math.max( g, Math.min( y, H - g - h ) ) ] );
  const clear = ( [ x, y ] ) => boxes.every( ( r ) => x + w + 6 <= r.l || x - 6 >= r.r || y + h + 6 <= r.t || y - 6 >= r.b );
  const [ x, y ] = spots.find( clear ) || spots[ 0 ];
  const tf = `translate(${ Math.round( x ) }px, ${ Math.round( y ) }px)`;
  if ( b.style.transform !== tf ) b.style.transform = tf;
  const box = { l: Math.round( x ) - 4, t: Math.round( y ) - 4, r: Math.round( x ) + w + 4, b: Math.round( y ) + h + 4 };
  if ( ! putBackBox || [ 'l', 't', 'r', 'b' ].some( ( k ) => box[ k ] !== putBackBox[ k ] ) ) { putBackBox = box; viewer.requestRender(); }
  if ( was ) railArrows?.layout();
}

// ---- the card: the side panel (wide, with its fold) or the bottom sheet (upright) ----
// Nothing of it is saved: every visit starts unfolded, at half, so the memory tip is in view.
const SHEET = [ 'peek', 'half', 'tall' ];
const cardState = {
  userFold: false, // the user folded the side card (lasts for the visit)
  autoFold: false, // the page folded it (the drawer open and too little room)
  keepOpen: false, // the user unfolded a card the page had folded: it stays so until the drawer closes
  sheet: null, // the sheet's height now, while it is shown
  last: oneOf( params.get( 'sheet' ), SHEET ) || 'half', // the height used last in this visit
  // sheet= in the address: that height as soon as it exists (tall needs content: the tips), for
  // the first selection, until the user changes the height
  want: oneOf( params.get( 'sheet' ), SHEET ),
  first: true, // no selection yet in this visit
  px: null, // the heights in px { peek, half, tall } (null where a height does not exist)
  wide: null, // the layout the card was placed in last
  drag: null,
};
// The six views in the width the stage's foot has: as they are, closer together (English on a small iPad with the list
// and a card open), or, beside the list open on an upright screen, away until it closes: never squeezed so that one
// word lies over the next. On a phone's side beside the card, where they stay: as close as they go, and when that is
// still too wide Reset stands over the row's end (the list open too: no room for the six at all). Their widths are measured once for each language (and again when the
// font has come).
const viewsWidth = new Map();
const VIEWS_FIT = [ 'views-tight', 'views-least', 'views-own', 'views-gone', 'foot-narrow' ];
function fitViews( width, mayGo ) {
  const foot = $( 'stage-foot' ), six = $( 'views' ).querySelector( '.views-six' ), reset = $( 'views' ).querySelector( '.reset' );
  const own = $( 'review-apart' ), more = own && own.getClientRects().length && getComputedStyle( own ).position !== 'absolute' ? 1 : 0; // ("Spread apart" of a review question; on a phone it stands over the row)
  if ( ! six || ! reset || $( 'app' ).clientWidth < 600 ) { foot.classList.remove( ...VIEWS_FIT ); return; } // (a phone: css/app.css)
  const key = ( document.fonts?.status || '' ) + six.textContent + more;
  let w = viewsWidth.get( key );
  if ( ! w ) {
    foot.classList.remove( ...VIEWS_FIT );
    // (its longer word, whichever it shows)
    const side = () => reset.offsetWidth + 8 + ( more ? ownWidth( own ) + 8 : 0 ), full = six.offsetWidth, w0 = full + side();
    foot.classList.add( 'views-tight' );
    const tight = six.offsetWidth + side();
    foot.classList.add( 'views-least' );
    six.style.flex = 'none';
    const least = six.offsetWidth + side();
    foot.classList.add( 'views-own' );
    w = { full: w0, tight, least, alone: six.offsetWidth };
    six.style.flex = '';
    if ( full ) viewsWidth.set( key, w ); // (0: the stage is not shown yet)
  }
  const tight = w.full > width - 24, over = tight && w.tight > width - 12, gone = over && ( mayGo || w.alone > width - 12 );
  foot.classList.toggle( 'views-tight', tight );
  foot.classList.toggle( 'views-gone', gone );
  foot.classList.toggle( 'views-least', over && ! gone );
  foot.classList.toggle( 'views-own', over && ! gone && w.least > width - 12 );
  foot.classList.toggle( 'foot-narrow', width < 320 ); // (the spread's slider keeps its length, without its words)
}
// the width of a button that says one of two words ("Spread apart" / "Put back"), with the longer of them
function ownWidth( b ) {
  const word = b.lastElementChild, was = word.textContent, on = b.getAttribute( 'aria-pressed' ) === 'true', w = b.offsetWidth;
  word.textContent = t( on ? 'apart' : 'together' );
  const w2 = b.offsetWidth;
  word.textContent = was;
  return Math.max( w, w2 );
}
// the side card's width: a little under a third of the window, at most 420 px; at least 356 (an iPad sideways, 1080), so
// that its four section names stand in one row in English too, with room beside each word (320 on a phone on its side,
// where they are smaller)
const cardWidth = ( W ) => Math.round( Math.min( 420, Math.max( W < 900 ? 320 : 356, 0.315 * W ) ) );
// the rail's width while it is a column at the left edge (0: no rail there)
const railWidth = () => { const r = $( 'rail' ); return r && r.getClientRects().length && r.offsetHeight > r.offsetWidth ? r.offsetLeft + r.offsetWidth : 0; };
// the sheet in two columns (the overview left, the other sections right): upright, a sheet at least 700 px wide
const sheetTwoCol = () => ! isWide() && $( 'app' ).clientWidth - railWidth() >= 700;
const lowerOf = ( a, b ) => ( SHEET.indexOf( a ) <= SHEET.indexOf( b ) ? a : b );

// a new part is selected (not a refresh of the card's text): the sheet opens at half the first
// time in a visit, later at the height used last, never taller than half
// top: false: the caller brings the card to its top, once the page is laid out
function cardSelected( top = true ) {
  // "My notes" stands in the card's place: a part or a group picked meanwhile shows its card, so the list closes
  window.skullApp?.notes?.closeMyNotes?.( false );
  if ( ! cardState.first ) cardState.want = null;
  cardState.sheet = cardState.first ? cardState.last : lowerOf( cardState.last, 'half' );
  cardState.first = false;
  sectionCard?.endTail();
  if ( top ) ui.scrollCard();
}

// The heights a sheet can take now; while the drawer is open the sheet goes no higher than half.
function sheetNames() {
  const px = cardState.px || {};
  return SHEET.filter( ( n ) => px[ n ] && ! ( n === 'tall' && drawerOpen() && ! isPhone() ) );
}
// the height of that name, or the nearest that exists below it (else the lowest)
function sheetFit( name ) {
  const list = sheetNames();
  for ( let i = SHEET.indexOf( name ); i >= 0; i -- ) if ( list.includes( SHEET[ i ] ) ) return SHEET[ i ];
  return list[ 0 ] || 'peek';
}

// Places the card for the layout (called by updateInsets before the card is measured): the side
// card's fold (the user's own, or the page's auto-fold), or the sheet's heights worked out again from
// its content and the window.
function placeCard( W, H, barB, wide ) {
  const el = $( 'card' ), open = ! el.hidden;
  if ( cardState.wide !== null && cardState.wide !== wide && open && ! wide ) {
    // the device turned: the side card becomes the sheet at the visit's last height, never taller than half
    cardState.sheet = lowerOf( cardState.last, 'half' );
  }
  cardState.wide = wide;
  // two columns on a wide sheet: the card's text is drawn again when that changes (card.js reads the same)
  const two = sheetTwoCol();
  if ( el.classList.contains( 'two-col' ) !== two ) { el.classList.toggle( 'two-col', two ); if ( open ) sectionCard?.refresh(); }
  fitButtons( W, wide );
  // a drag of the sheet in progress ends when the card stops being a sheet (closed, or the
  // layout turned wide): nothing of it stays on the card
  if ( cardState.drag && ( wide || ! open ) ) dropDrag();
  if ( wide ) {
    if ( el.style.height ) el.style.height = '';
    el.classList.remove( 'peek' );
    cardState.px = null;
    autoFold( W );
    const folded = open && ( cardState.userFold || cardState.autoFold );
    el.classList.toggle( 'folded', folded );
    syncFoldButton( ! folded );
    return;
  }
  el.classList.remove( 'folded' );
  if ( ! open ) { cardState.sheet = null; cardState.px = null; return; }
  if ( cardState.drag ) return; // set on release
  cardState.px = sheetHeights( H, barB );
  // sheet= in the address: its height once it exists (once only)
  const want = cardState.want;
  if ( want && cardState.sheet && sheetNames().includes( want ) ) { cardState.want = null; cardState.sheet = want; cardState.last = want; }
  setSheet( sheetFit( cardState.sheet || lowerOf( cardState.last, 'half' ) ) );
}

// ends a drag of the sheet without a release: the card keeps nothing of it
function dropDrag() {
  const el = $( 'card' );
  cardState.drag = null;
  el.classList.remove( 'dragging', 'drag-up' );
  el.style.removeProperty( '--sheet-under' );
  el.style.transform = '';
}

let viewsHeight = 52; // (the row of views, also while it is put away)
// The sheet's natural height and its height at its lowest, added up from its rows as they stand: nothing about the card
// changes for it. (Measured with its height let go, then with everything under the buttons put away, the browser made
// every line of the card twice more at each pick.) null where the rows alone do not tell: at its lowest the way back
// goes and, on a phone, the buttons; and a scrollbar that takes room narrows the text only while the sheet scrolls.
const PEEK_AWAY = [ 'card-tabs', 'card-body', 'keep-hint' ]; // (and .card-meta: css/app.css, #card.peek)
function sheetRows( el ) {
  const s = getComputedStyle( el ), px = ( v ) => parseFloat( v ) || 0;
  if ( isPhone() || el.querySelector( '#card-back:not([hidden])' ) || el.offsetWidth - el.clientWidth > px( s.borderLeftWidth ) + px( s.borderRightWidth ) + 0.5 ) return null;
  let full = px( s.borderTopWidth ) + px( s.borderBottomWidth ) + px( s.paddingTop ) + px( s.paddingBottom ), peek = full;
  for ( const row of el.children ) {
    const r = getComputedStyle( row );
    if ( ! row.getClientRects().length || r.position === 'absolute' || r.position === 'fixed' ) continue;
    const h = row.getBoundingClientRect().height + px( r.marginTop ) + px( r.marginBottom );
    full += h;
    if ( ! PEEK_AWAY.includes( row.id ) && ! row.classList.contains( 'card-meta' ) ) peek += h;
  }
  const side = sectionCard?.side; // (the room left free under the last section is not the card's own: card.js scrollToTab)
  if ( side?.getClientRects().length && ! el.classList.contains( 'two-col' ) ) full -= px( getComputedStyle( side ).paddingBottom );
  return { full: Math.round( full ), peek: Math.round( peek ) };
}
function sheetMeasured( el ) {
  el.classList.add( 'measuring' );
  const full = el.offsetHeight;
  el.classList.add( 'peek' );
  const peek = el.offsetHeight;
  el.classList.remove( 'measuring', 'peek' );
  return { full, peek };
}
// peek: the handle, the head, the buttons and the line under them; half: a third of the window's
// height (a phone: about half); tall: the top 140 px under the top bar. Each at most what the content needs:
// a height that adds nothing does not exist.
function sheetHeights( H, barB ) {
  const el = $( 'card' );
  el.classList.remove( 'peek' );
  const low = parseFloat( getComputedStyle( el ).bottom ), { full, peek } = sheetRows( el ) || sheetMeasured( el );
  // (audit idea 3: half is 46 % of the height whatever the tab holds, so the model stays still
  // from tab to tab; it no longer shrinks to a short tab's content)
  // a third of the height, like the review panel (his ask, 2026-12-16; was 46 %)
  // (a phone: about half, as drawn for it, the model keeping 200 px between the top strip and the views)
  viewsHeight = $( 'views' ).offsetHeight || viewsHeight;
  const views = viewsHeight + 18;
  const half = full > peek + 1 ? Math.max( peek, Math.round( isPhone() ? Math.min( 0.46 * H, H - low - barB - views - 200 ) : H / 3 ) ) : null;
  // (the tallest sheet leaves the model 140 px between the stage's top strip and the views; on a phone, where the
  // views wait under it, 120 px)
  const tallCap = H - low - ( barB + ( isPhone() ? 120 : 140 + views ) );
  const top = half || peek;
  const tall = full > top + 1 && tallCap > top + 1 ? Math.min( full, Math.round( tallCap ) ) : null;
  return { peek, half, tall };
}

function setSheet( name ) {
  const el = $( 'card' );
  cardState.sheet = name;
  const h = cardState.px[ name ] + 'px';
  if ( el.style.height !== h ) el.style.height = h;
  el.classList.toggle( 'peek', name === 'peek' );
  syncFoldButton( name !== 'peek' );
}

// the chevron: open (it folds or lowers the card) or folded (it opens it)
function syncFoldButton( open ) {
  const b = $( 'card-fold' ), key = open ? 'card_fold' : 'card_unfold';
  b.setAttribute( 'aria-expanded', String( open ) );
  if ( b.dataset.tAria !== key ) { b.dataset.tAria = key; b.setAttribute( 'aria-label', t( key ) ); b.title = t( key ); }
}

// The card's buttons: on the sheet in one row, each at its own width; when they do not fit so, two
// rows of three. Wide: two in a row (css/app.css). A label is never cut and never shrunk.
const buttonsFit = new Map(); // what the row was measured for (see `now`) -> two rows or not: each case is measured once
function fitButtons( W, wide ) {
  const row = document.querySelector( '#card .card-actions' );
  // (a phone: two in a row, as wide)
  if ( wide || isPhone() || $( 'card' ).hidden || row.hidden ) { row.classList.remove( 'two-rows', 'fit-test' ); return; }
  const now = [ W, railWidth(), document.fonts?.status, ...[ ...row.children ].filter( ( b ) => ! b.hidden ).map( ( b ) => b.textContent + '|' + ( b.dataset.other || '' ) ) ].join( '/' );
  if ( ! buttonsFit.has( now ) ) {
    row.classList.remove( 'two-rows' );
    row.classList.add( 'fit-test' );
    buttonsFit.set( now, row.scrollWidth > row.clientWidth + 0.5 );
    row.classList.remove( 'fit-test' );
  }
  row.classList.toggle( 'two-rows', buttonsFit.get( now ) );
}

// The page's own fold of the side card, from numbers only: with the parts list open beside the rail,
// a card open and a free width (window - rail - list - card) under 340 px, the page folds the card;
// when that no longer holds, it unfolds a card it folded itself (never one the user folded). A card
// the user unfolded stays unfolded until the list closes.
function autoFold( W ) {
  const open = ! $( 'card' ).hidden, drawer = drawerOpen();
  if ( ! drawer ) cardState.keepOpen = false;
  const left = railWidth() + ( drawer ? drawerWidth( W, true ) : 0 );
  const want = drawer && open && W - left - cardWidth( W ) < 340;
  if ( want && ! cardState.autoFold && ! cardState.userFold && ! cardState.keepOpen ) cardState.autoFold = true;
  else if ( ! want && cardState.autoFold ) cardState.autoFold = false;
}

// the user's own fold or unfold of the side card (the chevron; the name opens a folded card)
function setFold( fold ) {
  if ( fold ) cardState.userFold = true;
  else {
    cardState.userFold = false;
    if ( cardState.autoFold ) { cardState.autoFold = false; if ( drawerOpen() ) cardState.keepOpen = true; }
  }
  updateInsets();
}

// the sheet goes to a height the user chose (a tap, a drag, a flick, the chevron, the keyboard)
let settleTimer = 0;
function sheetTo( name, fromTop ) {
  const el = $( 'card' );
  // where it was (from the layout: a box still moving is not counted) and where it was seen
  const top0 = el.offsetTop, seen = fromTop === undefined ? top0 : fromTop;
  name = sheetFit( name );
  cardState.want = null;
  cardState.last = name;
  setSheet( name );
  const to = el.offsetTop;
  // from where the finger left it to its new place (a transition, nothing that runs at rest); the
  // class goes at the transition's end, or a little later when no transition runs (no distance,
  // reduced motion)
  if ( fromTop !== undefined && Math.round( fromTop - to ) !== 0 ) {
    el.style.transform = 'translateY(' + Math.round( fromTop - to ) + 'px)';
    void el.offsetHeight;
    el.classList.add( 'settling' );
    el.style.transform = '';
    clearTimeout( settleTimer );
    settleTimer = setTimeout( () => el.classList.remove( 'settling' ), 260 );
  }
  // gone lower (a tap, a drag, the chevron, the keyboard): a second tap of a quick double tap may
  // land where the sheet was a moment ago; such a tap picks nothing (see inSheetLeft)
  if ( top0 < to ) {
    const app = $( 'app' ).getBoundingClientRect();
    sheetLeft = { at: performance.now(), top: app.top + Math.min( top0, seen ), bottom: app.top + to, left: app.left + el.offsetLeft, right: app.left + el.offsetLeft + el.offsetWidth };
  }
  updateInsets();
}

function sheetNext( from ) {
  const list = sheetNames(), i = list.indexOf( from );
  return list[ i + 1 ] || list[ 0 ];
}

function wireCard() {
  const el = $( 'card' ), handle = $( 'sheet-handle' ), head = el.querySelector( '.card-head' );
  // the open sheet scrolls as one (css/app.css, "content first"): the handle, the name and the tabs
  // stay on top at their own heights, read here
  if ( window.ResizeObserver ) {
    const rows = [ [ '--sh-handle', handle ], [ '--sh-head', head ], [ '--sh-tabs', $( 'card-tabs' ) ] ].filter( ( [ , x ] ) => x );
    const ro = new ResizeObserver( () => { for ( const [ name, x ] of rows ) setLength( el, name, x.offsetHeight ); } );
    for ( const [ , x ] of rows ) ro.observe( x );
  }
  // the card's own Put back can scroll out of sight: the floating one stands in (placePutBack)
  let putbackQueued = false;
  el.addEventListener( 'scroll', () => { if ( putbackQueued ) return; putbackQueued = true; requestAnimationFrame( () => { putbackQueued = false; placePutBack(); } ); }, { passive: true } );
  $( 'card-fold' ).addEventListener( 'click', () => {
    if ( isWide() ) setFold( ! el.classList.contains( 'folded' ) );
    else sheetTo( cardState.sheet === 'peek' ? 'half' : 'peek' );
  } );
  // the name opens a folded side card (on the sheet the name is a tap of the drag code below)
  el.querySelector( '.card-title' ).addEventListener( 'click', () => {
    if ( isWide() && el.classList.contains( 'folded' ) ) setFold( false );
  } );
  // the handle is a button: Enter or Space does what a tap does (a pointer's tap is handled below)
  handle.addEventListener( 'click', ( e ) => {
    if ( e.detail === 0 && ! isWide() && cardState.sheet ) sheetTo( sheetNext( cardState.sheet ) );
  } );
  const settled = ( e ) => { if ( e.target === el && e.propertyName === 'transform' ) { clearTimeout( settleTimer ); el.classList.remove( 'settling' ); } };
  el.addEventListener( 'transitionend', settled );
  el.addEventListener( 'transitioncancel', settled );
  // A press that begins where the sheet was a moment ago (it has just gone lower) is the second
  // tap of a double tap on its handle or chevron: its click is swallowed, whatever is there now
  // (a row or an eye of the parts list uncovered by the lower sheet). On the model, wirePointer
  // does the same for the tap itself.
  // The spread's arrows act on the press itself, not on a click: such a press on an arrow (one
  // that followed the sheet down, or stands where "back in place" was) does nothing at all.
  let leftPressAt = - Infinity;
  window.addEventListener( 'pointerdown', ( e ) => {
    leftPressAt = inSheetLeft( e.clientX, e.clientY ) ? performance.now() : - Infinity;
    if ( leftPressAt > 0 && e.target.closest && e.target.closest( '#rails' ) ) { e.stopImmediatePropagation(); e.preventDefault(); }
  }, true );
  window.addEventListener( 'click', ( e ) => {
    const left = performance.now() - leftPressAt < 1000;
    leftPressAt = - Infinity;
    if ( left && e.detail > 0 ) { e.stopImmediatePropagation(); e.preventDefault(); }
  }, true );
  // The sheet's drag: the handle or the head (not its buttons) moves it with the finger, the pen or
  // the mouse; on release it snaps to the nearest height, a flick (over 0.5 px/ms in the last
  // 100 ms) goes one height in its direction; a press under 8 px and 300 ms is a tap. Only the
  // transform changes during the drag (the strip under a sheet dragged up is sized once, at the
  // press, and shown by a class while the sheet is above its place); the height and the model's
  // inset are set on release.
  const down = ( e ) => {
    if ( isWide() || cardState.drag || ! cardState.px || ! cardState.sheet || e.button > 0 ) return;
    if ( e.currentTarget === head && e.target.closest( 'button, a' ) ) return;
    const names = sheetNames(), px = cardState.px, h0 = px[ cardState.sheet ];
    el.classList.remove( 'settling' );
    el.style.transform = '';
    cardState.drag = { id: e.pointerId, kind: e.pointerType, x0: e.clientX, y0: e.clientY, t0: e.timeStamp, from: cardState.sheet, h0, top0: el.offsetTop,
      min: h0 - px[ names[ names.length - 1 ] ] - 16, max: h0 - px.peek + 48, dy: 0, up: false, ys: [ [ e.timeStamp, e.clientY ] ],
      tapTarget: e.currentTarget === handle || !! e.target.closest( '.card-title' ) };
    el.style.setProperty( '--sheet-under', Math.max( 0, - cardState.drag.min ) + 'px' );
    try { e.currentTarget.setPointerCapture( e.pointerId ); } catch ( err ) { /* synthetic, or gone */ }
  };
  handle.addEventListener( 'pointerdown', down );
  head.addEventListener( 'pointerdown', down );
  window.addEventListener( 'pointermove', ( e ) => {
    const d = cardState.drag;
    if ( ! d || e.pointerId !== d.id ) return;
    // a mouse moving with no button held: its release was lost (the window lost the focus
    // during the drag); the drag ends there, as a cancelled one
    if ( e.pointerType === 'mouse' && e.buttons === 0 ) { end( e, true ); return; }
    d.dy = Math.min( d.max, Math.max( d.min, e.clientY - d.y0 ) );
    d.ys.push( [ e.timeStamp, e.clientY ] );
    // kept: the samples of the last 100 ms and the one before them (where it was 100 ms ago)
    while ( d.ys.length > 1 && e.timeStamp - d.ys[ 1 ][ 0 ] >= 100 ) d.ys.shift();
    el.classList.add( 'dragging' );
    if ( ( d.dy < 0 ) !== d.up ) { d.up = d.dy < 0; el.classList.toggle( 'drag-up', d.up ); }
    el.style.transform = 'translateY(' + d.dy + 'px)';
  } );
  const end = ( e, cancelled ) => {
    const d = cardState.drag;
    if ( ! d || e.pointerId !== d.id ) return;
    // the card stopped being a sheet during the drag (closed, or the layout turned wide):
    // nothing of the drag stays, and the visit's last height is left as it was
    if ( ! cardState.px || el.hidden || isWide() ) { dropDrag(); return; }
    cardState.drag = null;
    el.classList.remove( 'dragging', 'drag-up' );
    const moved = Math.hypot( e.clientX - d.x0, e.clientY - d.y0 ), top = d.top0 + d.dy;
    let to = d.from;
    if ( cancelled ) to = d.from;
    else if ( moved < 8 && e.timeStamp - d.t0 < 300 ) to = d.tapTarget ? sheetNext( d.from ) : d.from;
    else {
      const names = sheetNames(), px = cardState.px, bottom = d.top0 + d.h0;
      // the speed over the last 100 ms (px/ms; down is positive): from where it was 100 ms ago
      // (a drag shorter than that: from its start)
      while ( d.ys.length > 1 && e.timeStamp - d.ys[ 1 ][ 0 ] >= 100 ) d.ys.shift();
      const a = d.ys[ 0 ];
      const v = e.timeStamp - a[ 0 ] >= 100 ? ( e.clientY - a[ 1 ] ) / 100 : ( e.clientY - d.y0 ) / Math.max( 1, e.timeStamp - d.t0 );
      if ( Math.abs( v ) > 0.5 ) {
        // a flick: one height in its direction (down from peek: back to peek; it never closes)
        const i = names.indexOf( d.from ) + ( v < 0 ? 1 : - 1 );
        to = names[ Math.max( 0, Math.min( names.length - 1, i ) ) ];
      } else {
        to = names.reduce( ( best, n ) => ( Math.abs( bottom - px[ n ] - top ) < Math.abs( bottom - px[ best ] - top ) ? n : best ), names[ 0 ] );
      }
    }
    el.style.removeProperty( '--sheet-under' );
    sheetTo( to, top );
    if ( to === d.from ) return;
    // The height changed under the finger. A touch (or a pen) gets its click after the lift, aimed
    // at whatever is under it then, which may be a row of the parts list the lower sheet has just
    // uncovered: that next click is swallowed. (A second tap of a quick double tap, where the
    // sheet was, picks nothing: sheetTo notes the area it left.)
    if ( d.kind !== 'mouse' ) swallowNextClick();
  };
  window.addEventListener( 'pointerup', ( e ) => end( e, false ) );
  window.addEventListener( 'pointercancel', ( e ) => end( e, true ) );
}

// The area the sheet has just left by going lower, and when (for 400 ms a tap that starts there
// picks nothing).
let sheetLeft = null;
const SHEET_LEFT_MS = 400;
function inSheetLeft( x, y ) {
  const s = sheetLeft;
  return !! s && performance.now() - s.at < SHEET_LEFT_MS && x >= s.left && x <= s.right && y >= s.top && y <= s.bottom;
}

// The next click is swallowed, once: the swallowing ends with that click, at the next press, or
// 400 ms from now.
let swallowEnd = null;
function swallowNextClick() {
  if ( swallowEnd ) swallowEnd();
  let timer = 0;
  const onClick = ( ev ) => { ev.stopImmediatePropagation(); ev.preventDefault(); end(); };
  const end = () => {
    clearTimeout( timer );
    window.removeEventListener( 'click', onClick, true );
    window.removeEventListener( 'pointerdown', end, true );
    if ( swallowEnd === end ) swallowEnd = null;
  };
  swallowEnd = end;
  window.addEventListener( 'click', onClick, true );
  window.addEventListener( 'pointerdown', end, true );
  timer = setTimeout( end, 400 );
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
    downs.set( e.pointerId, { x: e.clientX, y: e.clientY, t: e.timeStamp, button: e.button, pen: e.pointerType === 'pen', left: inSheetLeft( e.clientX, e.clientY ) } );
    if ( downs.size > 1 ) multi = true;
    // (what a tap here would ask for is worked out from now on; not in the review, where a tap answers)
    if ( downs.size === 1 && e.isTrusted && e.button === 0 && ! document.body.classList.contains( 'reviewing' ) ) viewer.tapAhead( e.clientX, e.clientY ); else viewer.tapOff();
  } );
  window.addEventListener( 'pointermove', ( e ) => {
    const d = viewer._tap && downs.get( e.pointerId );
    if ( d && Math.hypot( e.clientX - d.x, e.clientY - d.y ) > 8 ) viewer.tapOff();
  }, { passive: true } );
  window.addEventListener( 'pointerup', ( e ) => {
    penUp( e );
    const d = downs.get( e.pointerId );
    downs.delete( e.pointerId );
    let picked = null; // (the part this tap picked)
    if ( d && ! multi && d.button === 0 && e.timeStamp - d.t <= 300 && Math.hypot( e.clientX - d.x, e.clientY - d.y ) <= 8 ) {
      // only a part changes the selection: a tap on empty space (often a slip while turning the
      // model) keeps the part and its card; the card's X (or Escape) closes it. A tap that moved
      // a pixel or two is still a tap: it picks where it went down, seen as it was then, and the
      // viewer puts back the framing (and a flight) it held. A pen tap has no gesture of its own.
      // A tap that began where the sheet was a moment ago (it has just gone lower) is the second
      // tap of a double tap on its handle or its chevron: it picks nothing.
      if ( ! viewer.testing ) {
        const resolve = featureHandles.length && ! d.left ? ( ...hit ) => featureAction( 'tapAction', ...hit ) : null;
        const pick = viewer.tap( d.x, d.y, d.pen, resolve );
        if ( pick && ! d.left ) {
          if ( typeof pick === 'function' ) pick();
          else if ( ! featureAction( 'blockPartPick' ) ) {
            featureAction( 'beforePartPick', pick );
            // (the highlight first, the card right after it. In the review a pick is a choice made there: at once. A made-up tap, the self-test's, as well)
            selectPart( pick, { soon: e.isTrusted && ! document.body.classList.contains( 'reviewing' ) } );
            picked = pick;
          }
        }
        // beside the bone, a tap may still be on a landmark's name (a section with landmarks)
        else if ( ! pick && ! d.left ) featureAction( 'tapEmpty', d.x, d.y )?.();
      }
    }
    if ( ! downs.size ) multi = false;
    viewer.tapOff( picked );
  } );
  // a palm resting on the screen is cancelled by the system, often only after the Pencil has
  // landed: with only pens left down, the Pencil's tap is a tap again
  window.addEventListener( 'pointercancel', ( e ) => {
    penUp( e );
    downs.delete( e.pointerId );
    viewer.tapOff();
    if ( ! downs.size || [ ...downs.values() ].every( ( d ) => d.pen ) ) multi = false;
  } );
  // no page zoom, no double-tap zoom, no context menu on the model
  document.addEventListener( 'gesturestart', ( e ) => e.preventDefault() );
  document.addEventListener( 'dblclick', ( e ) => e.preventDefault() );
  canvas.addEventListener( 'contextmenu', ( e ) => e.preventDefault() );
}

// ---- layout: keep the model in the middle of the free stage ----
// The page's pieces (css/app.css): the rail at the left edge; the parts list beside it (wide: the
// stage begins at its right edge; upright: it lies over the stage); the card at the right (wide) or
// as a sheet at the bottom (upright). The stage is what is left: its top strip (the list's chip, the
// layers, the search button), the model, its foot (the spread's slider, the views). The canvas
// fills the window; the viewer's insets put the model into the stage.
// a length that the style sheet reads ("--stage-r"), written only when it is another one
function setLength( el, name, px ) { if ( el && el.style.getPropertyValue( name ) !== px + 'px' ) el.style.setProperty( name, px + 'px' ); }
const rootLength = ( name, px ) => setLength( document.documentElement, name, px );
const lastSize = { w: 0, h: 0 }; // the app's size at the last call
let lastWide = null; // the layout at the last call
let stripKept = null; // upright: the top strip's bottom while the parts list was last closed
let frameOwed = false; // a framing left out while a note page covered the view
// framing: false when a framing of the page's own follows at once (it is not done twice); app: the app's place, if it is known
function updateInsets( animate = true, framing = true, app = $( 'app' ).getBoundingClientRect() ) {
  const W = app.width, H = app.height;
  // while the search field has focus, a change of the window's height alone (the on-screen
  // keyboard) moves nothing: no re-framing, no new insets
  if ( viewer && document.activeElement === $( 'parts-search' ) && W === lastSize.w && H !== lastSize.h ) return;
  const wide = isWide(), phone = isPhone();
  // the layout turned: the parts list takes the new layout's own state (see setPartsOpen)
  if ( lastWide !== null && lastWide !== wide ) { lastWide = wide; setPartsOpen( listStays() && ! state.listFolded, { remember: false, layout: false } ); }
  lastWide = wide;
  placeSettings( phone );
  themes?.glides( animate ); // (a background picture glides, or jumps, with the model: css/themes.css. Said before the stage's edges are set)
  const rect = ( el ) => ( el && ! el.hidden && el.getClientRects().length ? layoutRect( el, app ) : null );
  const fromRight = ( box ) => Math.round( W - ( box.left - app.left ) );
  // (redesign) a round of the review fills the screen: the model stands in the review's frame, and the rail, the
  // list, the top strip and the card are put away (css/review.css: body.rv-focus)
  const round = document.body.classList.contains( 'rv-focus' ), frame = round ? rect( $( 'review-stage' ) ) : null;
  if ( treeWaits && ! round ) { treeWaits = false; nextTurn( refreshTree ); }
  // the stage's left edge: the rail, and the parts list beside it when wide
  const railR = railWidth(), dw = drawerWidth( W, wide );
  const listed = wide && drawerOpen();
  const stageL = frame ? Math.round( frame.left - app.left ) : railR + ( listed ? dw : 0 );
  rootLength( '--drawer-w', dw );
  rootLength( '--card-w', cardWidth( W ) );
  rootLength( '--stage-l', stageL );
  // the layers' buttons stand in the open list (upright it would cover them on the stage). Not on a phone on its
  // side: they took half the list's height there, so they stay behind their button on the stage beside it
  const few = matchMedia( FEW ).matches;
  placeLayerBar( drawerOpen() && ! ( few && wide ), few );
  // upright, the open list lies over the stage: the stage's foot (the views, the spread's slider) moves
  // beside the list. With hardly any room there (a phone) it stays where it is, under the list
  let footL = stageL, footUnder = false;
  if ( ! frame && ! wide && drawerOpen() && W - ( railR + dw ) >= 224 ) { footL = railR + dw; footUnder = true; }
  rootLength( '--foot-l', footL );
  // wide: the card's fold comes first (numbers only), for the stage's right edge; upright: the
  // sheet is placed further down, once the top strip's bottom is known
  if ( wide ) placeCard( W, H, 0, true );
  const speed = rect( $( 'speed' ) );
  // while the review panel is open it takes the card's place: the model keeps the free 2/3 beside
  // it (wide) or above it (upright) (review dashboard, 2026-12-15)
  // (on a phone the dashboard and My notes are pages over the whole stage: the model stays behind them as it was)
  const reviewPanel = ! phone && document.body.classList.contains( 'reviewing' ) ? rect( $( 'review-panel' ) ) : null;
  // (redesign) so does My notes: it stands in the card's column (wide) or as the card's sheet (upright)
  const myNotes = phone || reviewPanel ? null : rect( $( 'my-notes' ) );
  let stageR = 0, topR = 0;
  if ( wide ) {
    const side = reviewPanel || myNotes || rect( $( 'card' ) );
    const folded = ! reviewPanel && ! myNotes && $( 'card' ).classList.contains( 'folded' );
    // the card: its width while open and unfolded; folded, the model does not count it, but the
    // top strip ends before it
    stageR = Math.max( speed ? fromRight( speed ) + 6 : 0, side && ! folded ? fromRight( side ) : 0 );
    topR = Math.max( stageR, side && folded ? fromRight( side ) : 0 );
  }
  if ( frame ) stageR = topR = Math.round( W - ( frame.right - app.left ) );
  rootLength( '--stage-r', stageR );
  rootLength( '--top-r', topR );
  // (a phone on its side: the folded card reaches down to the stage's foot, which then ends before it as the top strip does)
  const footR = wide && few ? topR : stageR;
  rootLength( '--foot-r', footR );
  fitViews( W - footL - footR, footUnder );
  // the top strip's bottom (0: nothing stands in it): panels under it start there (the notes' and
  // the review's panels read --bar-b), and the tallest sheet keeps clear of it
  const strip = [ ...$( 'topbar' ).children ].filter( ( el ) => ! el.hidden && el.getClientRects().length && el.offsetHeight > 0 );
  const stripB = strip.length ? Math.round( Math.max( ...strip.map( ( el ) => el.getBoundingClientRect().bottom ) ) - app.top ) : 0;
  let barB = stripB;
  // the model's free area begins under ONE row of the strip. A second row (the chip of a fifth layer) is as wide as
  // that chip and comes with a region or a layer, and neither may move the model. (The names on the model do keep
  // clear of it: coverTop below.)
  const oneRow = Math.round( ( parseFloat( getComputedStyle( $( 'topbar' ) ).top ) || 10 ) + 44 );
  // upright, the open list lies over the strip (and holds the layers meanwhile): the strip's place is
  // kept as it was, so the model does not move when the list opens or closes
  if ( frame ) barB = Math.round( frame.top - app.top );
  else if ( ! wide && drawerOpen() ) barB = stripKept ?? oneRow; else stripKept = wide ? null : barB;
  rootLength( '--bar-b', barB );
  if ( ! wide ) placeCard( W, H, barB, false );
  const card = wide ? null : reviewPanel || myNotes || rect( $( 'card' ) );
  const sheet = wide ? null : [ speed, card ].filter( Boolean ).sort( ( a, b ) => a.top - b.top )[ 0 ] || null;
  // the stage's bottom edge: the sheet's top (upright), or the bar of a phone
  const stageB = frame ? Math.round( H - ( frame.bottom - app.top ) ) : sheet ? Math.max( 0, Math.round( H - ( sheet.top - app.top ) ) ) : barHeight();
  rootLength( '--stage-b', stageB );
  if ( ! phone ) placePanels( { app, H, wide, sheet } );
  // (a phone's tall sheet is for reading: the views and the spread's slider wait under it)
  document.body.classList.toggle( 'sheet-tall', phone && ! frame && ! $( 'card' ).hidden && cardState.sheet === 'tall' );
  $( 'install-hint' )?.classList.toggle( 'card-open', ! $( 'card' ).hidden ); // (a phone has no room for both: js/install_hint.js)
  if ( ! viewer ) return;
  // the window's resize event comes before the canvas' own resize observer: take the new canvas
  // size first, so a turned iPad is framed for its new shape (returns at once when unchanged)
  viewer.resize();
  // the model's free area: right of the rail and the list, left of the card, under the top strip,
  // above the views (the spread's slider above them is not counted: it comes and goes)
  const views = rect( $( 'views' ) );
  let left = stageL;
  const topB = frame ? barB : wide ? Math.min( barB, oneRow ) : oneRow;
  const right = stageR, top = topB + ( topB ? 6 : 8 );
  let bottom = views ? Math.round( H - ( views.top - app.top ) ) + 6 : stageB + 6;
  // a stage too short for them (a tall sheet; a phone's sheet at half): the spread's slider and the switch are put away
  document.body.classList.toggle( 'stage-short', H - bottom - top < ( phone ? 230 : 150 ) );
  document.body.classList.toggle( 'stage-least', H - bottom - top < 150 ); // (the switch of "Only this" needs less)
  // (the switch of "Only this" counts: what is shown on its own would reach under it, and where the slider comes as well
  // the two hid the lower end of two parts)
  if ( $( 'rest-pale' ).getClientRects().length ) bottom += 56;
  // upright: the list lies over the model; a framing that starts while it is open keeps clear of it (see framingStarts)
  if ( ! frame && ! wide && ! phone && drawerOpen() && uprightInset ) left = railR + dw + 6;
  // (the names on the model keep clear of it at once: one stood half under the list, its first letters covered)
  const under = ! frame && ! wide && drawerOpen() ? railR + dw : 0;
  const over = frame ? 0 : stripB;
  if ( ( viewer.coverLeft || 0 ) !== under || ( viewer.coverTop || 0 ) !== over ) { viewer.coverLeft = under; viewer.coverTop = over; viewer.requestRender(); }
  placeToasts( { app, H, left: ! frame && ! wide && ! phone && drawerOpen() ? railR + dw + 6 : left, right, bottom } );
  const prev = viewer.insets;
  viewer.setInsets( { left, right, top, bottom }, animate );
  // a part framed from the list or select=, or the parts shown on their own ("Only this", and the
  // parts added to it from the list), stay framed when the free area changes (the card grows with
  // "more", the tips arrive, the list opens, the iPad turns) or the window changes shape with the
  // same insets (a laptop window, an iPad in Split View), until the user moves the camera
  const resized = W !== lastSize.w || H !== lastSize.h;
  lastSize.w = W; lastSize.h = H;
  const changed = resized || [ 'left', 'right', 'top', 'bottom' ].some( ( k ) => Math.abs( ( prev[ k ] || 0 ) - viewer.insets[ k ] ) > 0.5 );
  // (the iPad turned while a note page covers the view: a canvas without a size frames nothing; it is done when the page closes)
  if ( viewer.width < 8 || viewer.height < 8 ) frameOwed ||= changed && framing;
  else if ( ( changed && framing || frameOwed ) && ! viewer.testing && viewer.level ) {
    frameOwed = false;
    if ( viewer.framed ) viewer.reframe( animate ? 350 : 0 );
    else if ( viewer.focusId && viewer.focusId === viewer.selected ) viewer.focusPart( viewer.focusId, animate ? 350 : 0 );
    else if ( viewer.placed && viewer.placed.part === viewer.selected ) viewer.placed.again( animate ? 350 : 0 );
  }
  // the spread's arrows keep clear of the panels also when nothing in the model moves (upright,
  // the list lies over it); the floating "Put back" first (the arrows keep clear of it)
  placeFootBoxes( app ); placePutBack();
  if ( railArrows ) railArrows.layout();
  for ( const feature of featureHandles ) feature.sync?.();
}

// A panel's place without its transform (the card and the speed panel rise 6 px as they appear:
// the free area is worked out from where they come to rest).
function layoutRect( el, app ) {
  if ( el.offsetParent !== $( 'app' ) ) return el.getBoundingClientRect();
  const left = app.left + el.offsetLeft, top = app.top + el.offsetTop;
  return { left, top, right: left + el.offsetWidth, bottom: top + el.offsetHeight, width: el.offsetWidth, height: el.offsetHeight };
}

// The parts list: 260 px wide beside the rail in windows up to 1180 px, 300 px above; upright (over
// the stage) 320 px, at most 85 % of the room right of the rail; on a phone the whole width.
function drawerWidth( W, wide ) {
  if ( isPhone() ) return Math.round( W );
  return wide ? ( W > 1180 ? 300 : 260 ) : Math.min( 320, Math.floor( ( W - railWidth() ) * 0.85 ) );
}

// Upright, the parts list ends at the sheet's top; with under 260 px left for it there, it reaches
// down to the window's bottom, over the sheet. (Wide, it stands beside the rail, top to bottom.)
function placePanels( { app, H, wide, sheet } ) {
  let bottom = 0;
  if ( ! wide && sheet ) { const low = sheet.top - app.top; if ( low >= 260 ) bottom = Math.round( H - low ); }
  rootLength( '--drawer-bottom', bottom );
}

// The first-visit hint and the notices: centred in the free area (the list counts upright too, where
// it lies over the stage), at most the free width less 24 px wide, 6 px above the stage's foot: the views, and
// the spread's slider while it shows (it comes and goes without a new free area: syncApart asks again, with nothing).
// (on them alone: a value of the root is taken on by every element, 1400 with the parts list open)
let toastsAt = null;
function placeToasts( at = toastsAt ) {
  if ( ! at ) return;
  toastsAt = at;
  const { app, H, left, right } = at, W = app.width, foot = $( 'stage-foot' );
  const bottom = Math.max( at.bottom, foot.getClientRects().length ? Math.round( H - ( layoutRect( foot, app ).top - app.top ) ) + 6 : 0 );
  const to = { '--toast-x': Math.round( left + ( W - left - right ) / 2 ), '--toast-w': Math.max( 120, Math.round( W - left - right - 24 ) ), '--toast-b': Math.round( bottom + 6 ) };
  for ( const id of [ 'hint', 'notice', 'install-hint' ] ) for ( const [ name, v ] of Object.entries( to ) ) setLength( $( id ), name, v );
}

// ---- hint toast ----
let hintTimer = 0;
function showHint() {
  const h = $( 'hint' );
  if ( SELFTEST ) { h.hidden = true; return; }
  // 2026-12-16 (his ask): right under the view buttons (Front, Back, ... Below), where it is seen,
  // not in the corner among the toasts
  placeHint( h );
  h.hidden = false;
  hintTimer = setTimeout( hideHint, 6000 );
}
// (redesign: the views stand at the stage's foot, so the hint stands right above them; the class keeps its old name)
function placeHint( h ) {
  const v = $( 'views' ), r = v && v.getClientRects().length ? v.getBoundingClientRect() : null;
  if ( ! r ) { h.classList.remove( 'under-views' ); return; }
  const app = $( 'app' ).getBoundingClientRect(), foot = $( 'stage-foot' ).getBoundingClientRect();
  h.classList.add( 'under-views' );
  h.style.setProperty( '--hint-b', Math.round( app.bottom - Math.min( r.top, foot.top ) + 10 ) + 'px' );
  h.style.setProperty( '--hint-x', Math.round( r.left - app.left + r.width / 2 ) + 'px' );
}
function hideHint() {
  clearTimeout( hintTimer );
  const h = $( 'hint' );
  h.classList.add( 'fade' );
  setTimeout( () => { h.hidden = true; }, 320 );
}

// ---- URL presets for screenshots ----
function applyPanelPresets() {
  // the parts list: beside the rail when wide (unless it was folded away), closed when upright;
  // panel=parts or drawer=1 in the address opens it, drawer=0 closes it (none of them is remembered)
  const asked = params.get( 'panel' ) === 'parts' || params.get( 'drawer' ) === '1' ? true : params.get( 'drawer' ) === '0' ? false : null;
  lastWide = isWide();
  setPartsOpen( asked ?? ( listStays() && ! state.listFolded ), { remember: false, layout: false } );
  // find=<text>: the Parts search text carried over from the other section
  const find = params.get( 'find' );
  if ( find ) treeReady.then( () => setSearch( find.slice( 0, 80 ) ) );
  if ( params.get( 'menu' ) === '1' ) menu.open();
  if ( params.get( 'panel' ) === 'speed' && DEV ) setSpeedOpen( true );
}
// Runs once the geometry is installed, before the first frame is drawn.
function applyViewPresets() {
  applyingViewPresets = true;
  try {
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
    const region = params.get( 'region' );
    if ( region ) treeReady.then( () => {
      const group = tree?.groups.get( region );
      if ( group?.node.kind === 'region' && ! viewer.selected ) viewer.frameRegion( group.parts, 0 );
    } );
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
    // spread=button: a selection does not spread by itself (the card's button alone does)
    if ( params.get( 'spread' ) === 'button' || section.noSpread ) viewer.spreadOnSelect = false;
    // (kept: a part that the search found in a layer that was not in the view comes with a carried view too. What was
    // hidden, "only this" and the spread's distance stay as they were; the found part, named by select, is then selected
    // and brought into view like a pick from the list. carried: a layer or region alone, where the selection and the
    // camera stay as well)
    const kept = SELFTEST ? null : takeView(), carried = params.has( 'select' ) ? null : kept;
    // (upright, the list open over the stage: the part it found in another layer or region is framed beside the list, and
    // a view that stood beside it on the page before does so here: see framingStarts)
    if ( ( kept?.beside || params.has( 'select' ) ) && drawerOpen() && ! isWide() && ! isPhone() ) { uprightInset = true; updateInsets( false, false ); }
    if ( kept ) {
      // (nothing of what "Only this" kept is here, its layer or region was taken out: only what was hidden before it is)
      const there = ( kept.keep ? kept.gone : kept.hidden ).filter( ( k ) => viewer.parts.has( k ) ), keep = ( kept.keep || [] ).filter( ( k ) => viewer.parts.has( k ) );
      if ( keep.length ) {
        viewer.keepOnly( keep, kept.kind, kept.gone );
        if ( keep.length === 1 && keep[ 0 ] === kept.selected ) viewer.frameShown(); // (its picture: until the camera stands where it was)
      } else if ( there.length ) { for ( const k of there ) viewer.parts.get( k ).hidden = true; viewer.applyVisibility(); viewer.emit( 'visibility' ); }
      if ( kept.scale !== 1 ) viewer.setSpreadScale?.( kept.scale );
    }
    const addressed = params.has( 'select' );
    const asked = carried ? ( viewer.parts.has( carried.selected ) ? carried.selected : null )
      : addressed ? params.get( 'select' ) : ! SELFTEST && objectRecord( studySettings.selected )[ section.id ];
    // through renames.json (loaded long before the model; not yet loaded: the id as it is)
    const sel = partFor( asked ? mapId( asked, contentLoaded.renames ) : asked );
    // a part that moved to another cut view (the skull-wall parts once shown beside the femur): an old link or a
    // note filed under the old view opens the view that holds the part now
    if ( addressed && asked && ! viewer.parts.has( sel || asked ) && section.movedParts?.[ asked ] ) {
      const entry = sectionById( section.movedParts[ asked ] );
      if ( entry ) { const extra = {}; for ( const k of [ 'tab', 'notes', 'from', 'fsel' ] ) if ( params.get( k ) ) extra[ k ] = params.get( k ); switchSection( entry, asked, extra ); return; }
    }
    if ( sel && viewer.parts.has( sel ) ) {
      const p = viewer.parts.get( sel );
      if ( p.hidden ) { p.hidden = false; viewer.applyVisibility(); viewer.emit( 'visibility' ); }
      // (a carried view: the selection does not spread by itself; spread is put back as it was, below)
      const spreads = viewer.spreadOnSelect;
      if ( carried ) viewer.spreadOnSelect = false;
      viewer.select( sel );
      viewer.spreadOnSelect = spreads;
      // selecting spreads around the part (animated); apart=1: at once, apart=0: not spread
      if ( params.get( 'apart' ) === '1' ) { viewer.cancelApartSoon(); viewer.setApart( false, 0 ); viewer.setApart( true, 0 ); }
      else if ( params.get( 'apart' ) === '0' ) { viewer.cancelApartSoon(); viewer.setApart( false, 0 ); }
      // like picking from the list: turn the part towards the viewer (unless a view was asked for)
      // (several regions on: found by the search in a layer that was off, seen from the angle the view had before where it shows from there)
      const had = viewer.keepAngle && kept?.cam ? viewer._toFrame( new THREE.Vector3( ...kept.cam.p ).sub( new THREE.Vector3( ...kept.cam.t ) ) ) : null;
      if ( addressed && ! v && ! ( zoom > 0 ) && ! hasPan ) { updateInsets( false ); viewer.focusPart( sel, 0, null, had ); }
    }
    if ( carried?.cam ) {
      const c = viewer.camera, k = carried.cam;
      const start = { p: c.position.toArray(), up: c.up.toArray(), t: viewer.controls.target.toArray(), zoom: c.zoom, min: viewer.controls.minDistance, tween: viewer.tween, name: viewer._viewName };
      // (the closest look allowed is worked out again for what is shown now, so it does not push the carried view back;
      // a view allowed where it came from is allowed here: the same part is selected)
      viewer._zoomLimit?.();
      const far = Math.hypot( k.p[ 0 ] - k.t[ 0 ], k.p[ 1 ] - k.t[ 1 ], k.p[ 2 ] - k.t[ 2 ] );
      if ( viewer.controls.minDistance > far ) viewer.controls.minDistance = far;
      c.position.fromArray( k.p ); c.up.fromArray( k.up ); viewer.controls.target.fromArray( k.t );
      if ( k.zoom ) { c.zoom = k.zoom; c.updateProjectionMatrix(); }
      viewer._updateMaxDistance?.( viewer.controls.target );   // (nor is it pulled nearer: where the camera stands is allowed)
      c.lookAt( viewer.controls.target ); viewer.controls.update();
      viewer.tween = null;   // ("only this" put back above starts a move to frame the part: not wanted here)
      viewer._viewName = null;
      // (the region the camera looked at was taken away, the arm from arm + leg: nothing of what is left is in the
      // picture) then the new view's own start, not an empty stage
      c.updateMatrixWorld(); const V = new THREE.Vector3();
      const seen = [ ...viewer.parts.values() ].some( ( q ) => { if ( ! q.mesh || q.hidden || q.aux || ! q.def.center ) return false; V.fromArray( q.def.center ).project( c ); return Math.abs( V.x ) < 1 && Math.abs( V.y ) < 1 && V.z > - 1 && V.z < 1; } );
      if ( ! seen ) {
        c.position.fromArray( start.p ); c.up.fromArray( start.up ); viewer.controls.target.fromArray( start.t ); viewer.controls.minDistance = start.min;
        c.zoom = start.zoom; c.updateProjectionMatrix(); c.lookAt( viewer.controls.target ); viewer.controls.update();
        viewer.tween = start.tween; viewer._viewName = start.name;
      }
      window.__skull.carriedView = carried;   // (the checks read it)
    }
    // (the spread, once the camera stands where it was: the others go aside for what is seen from there. Before, the plan
    // was made for the opening view first and then once more)
    // (with no part selected, a tap beside the model after a pick: the same. The parts stand where they stood until the plan is there)
    if ( carried?.apart && sel && viewer.selected === sel ) { if ( ! viewer.apartFrom( sel, carried.stood ) ) viewer.setApartSoon(); }
    else if ( carried?.apart && ! carried.selected && carried.around && ! viewer.apartFrom( carried.around, carried.stood ) ) viewer.apartAround( carried.around );
    viewer.requestRender();
  } finally { applyingViewPresets = false; }
}

// A select= id as a model part: the part itself, else the part of that entity id (a pair: the right
// one, as the leg is the right leg; side=l: the left one, where the model has it), else a landmark's bone
// (<part>.<landmark>; feat_landmarks.js then opens the landmark itself)
function partFor( id ) {
  if ( ! id || viewer.parts.has( id ) ) return id;
  const sides = params.get( 'side' ) === 'l' ? [ '_l', '_r' ] : [ '_r', '_l' ];
  for ( const base of [ id, id.split( '.' )[ 0 ] ] ) {
    for ( const c of [ base, ...sides.map( ( side ) => base + side ) ] ) if ( viewer.parts.has( c ) ) return c;
  }
  return id;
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
    [ 'Moving picture', moveLine() ],
    [ 'Parts drawn together', togetherLine() ],
    [ 'Timed while idle', stageTimer?.result ? timeLine( stageTimer.result ) : stageTimer ? stageTimer.state + ( stageTimer.why ? ' (' + stageTimer.why + ')' : '' ) : '-' ],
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
// how the parts are drawn, in one line (js/together.js)
function togetherLine() {
  const f = viewer.together.facts();
  return f.on ? `${ f.parts } parts in ${ f.draws } draws (${ f.runs } runs), ${ f.alone } on their own; their row made in ${ f.ms } ms` : 'no, one by one' + ( f.why ? ' (' + f.why + ')' : '' );
}
// the moving picture's two ladders in one line (js/movesize.js)
function moveLine() {
  const one = ( name, m ) => `${ name } step ${ m.step } of ${ m.steps }` + ( m.mode !== 'normal' ? ', ' + m.mode : '' ) + ( m.verdict ? ', last trial ' + m.verdict : '' )
    + ( m.blocked( performance.now() ) ? ', no smaller picture for now' : '' ) + ` ${ JSON.stringify( m.save() ) }`;
  return one( 'plain', viewer.moveSize.turn ) + '; ' + one( 'Play', viewer.moveSize.play ) + '; now ' + viewer._dynKind;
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
