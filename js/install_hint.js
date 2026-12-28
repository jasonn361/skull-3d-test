// The install tip card (brief 04 Part B; 2026-12-15 the owner's ask: a short tip with pictures on
// screen instead of the long guide page, matched to the device and browser).
// - Only in a browser tab: never when opened from the Home Screen icon or as an installed app.
// - At most once a day; after "Đã hiểu" (or a tap on its links) never again on this device.
//   Stored in localStorage as `install_hint`: { ok: true } once dismissed, else { day: 'YYYY-MM-DD' }.
// - detectBrowser() picks the steps: Safari or Chrome on iPad/iPhone, other iPad browsers (open it in
//   Safari), Android, Chrome or Edge on a computer, Safari on a Mac, others (open it in Chrome or Edge).
//   When the browser offers its own install prompt (beforeinstallprompt, kept by index.html in
//   window.__installPrompt) the card shows one install button instead of the pictures.
// - Each step is a small drawn picture of the button to tap, with its name under it.
// - Never at the same time as another notice: if one is up when the hint's turn comes, it waits
//   for the next visit.
import { t, getLang } from './i18n.js';
import { isStandalone } from './store.js';

export const HINT_ON = true;
const KEY = 'install_hint';
const DELAY_MS = 4000;

function today( now ) {
  const d = new Date( now );
  return d.getFullYear() + '-' + String( d.getMonth() + 1 ).padStart( 2, '0' ) + '-' + String( d.getDate() ).padStart( 2, '0' );
}
function readState( storage ) {
  try { return JSON.parse( storage.getItem( KEY ) || 'null' ) || {}; } catch ( e ) { return {}; }
}
function writeState( storage, v ) {
  try { storage.setItem( KEY, JSON.stringify( v ) ); } catch ( e ) { /* storage refused: the hint may show again */ }
}

// Whether the hint shows now (pure, for the cases): env { win, storage, now, on }
export function shouldShow( { win, storage, now, on = HINT_ON } ) {
  if ( ! on ) return false;
  let standalone = false;
  try { standalone = isStandalone( win ); } catch ( e ) { standalone = false; }
  if ( standalone ) return false;
  const s = readState( storage );
  if ( s.ok ) return false;
  return s.day !== today( now );
}

// Which device and browser (pure, for the cases): nav = { userAgent, platform, maxTouchPoints }
// Returns { kind, ver }: kind one of ios-safari, ios-chrome, ios-other, android, chrome, edge,
// mac-safari, other; ver = Safari's major version on iOS (0 when unknown).
export function detectBrowser( nav ) {
  const read = ( k ) => { try { return nav ? nav[ k ] : undefined; } catch ( e ) { return undefined; } };
  const ua = String( read( 'userAgent' ) || '' );
  const touch = read( 'maxTouchPoints' );
  // iPadOS Safari says it is a Mac; a Mac has no touch screen
  const ios = /iPad|iPhone|iPod/.test( ua ) || ( read( 'platform' ) === 'MacIntel' && typeof touch === 'number' && touch > 1 );
  if ( ios ) {
    if ( /CriOS\//.test( ua ) ) return { kind: 'ios-chrome', ver: 0 };
    if ( /FxiOS\/|EdgiOS\/|OPiOS\/|OPT\/|GSA\/|YaBrowser|Line\/|FBAN|FBAV|Instagram|Zalo/i.test( ua ) ) return { kind: 'ios-other', ver: 0 };
    const m = /Version\/(\d+)/.exec( ua );
    return { kind: 'ios-safari', ver: m ? Number( m[ 1 ] ) : 0 };
  }
  if ( /Android/.test( ua ) ) return { kind: /Firefox\//.test( ua ) ? 'other' : 'android', ver: 0 };
  if ( /Edg\//.test( ua ) ) return { kind: 'edge', ver: 0 };
  if ( /OPR\/|Firefox\//.test( ua ) ) return { kind: 'other', ver: 0 };
  if ( /Chrome\//.test( ua ) ) return { kind: 'chrome', ver: 0 };
  if ( /Macintosh/.test( ua ) && /Version\/\d+.*Safari\//.test( ua ) ) {
    const m = /Version\/(\d+)/.exec( ua );
    // Add to Dock is in Safari 17 and later
    return { kind: m && Number( m[ 1 ] ) >= 17 ? 'mac-safari' : 'other', ver: m ? Number( m[ 1 ] ) : 0 };
  }
  return { kind: 'other', ver: 0 };
}

// ---- the little pictures (drawn, 48 x 48, in the text colour)
const SVG = {
  share: '<path d="M24 8v22M16 16l8-8 8 8" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><path d="M18 22h-6v20h24V22h-6" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"/>',
  more: '<circle cx="12" cy="24" r="3.5" fill="currentColor"/><circle cx="24" cy="24" r="3.5" fill="currentColor"/><circle cx="36" cy="24" r="3.5" fill="currentColor"/>',
  kebab: '<circle cx="24" cy="12" r="3.5" fill="currentColor"/><circle cx="24" cy="24" r="3.5" fill="currentColor"/><circle cx="24" cy="36" r="3.5" fill="currentColor"/>',
  addHome: '<rect x="9" y="9" width="30" height="30" rx="7" fill="none" stroke="currentColor" stroke-width="3"/><path d="M24 17v14M17 24h14" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>',
  install: '<rect x="6" y="9" width="36" height="24" rx="3" fill="none" stroke="currentColor" stroke-width="3"/><path d="M18 40h12" stroke="currentColor" stroke-width="3" stroke-linecap="round"/><path d="M24 14v12M19 21l5 5 5-5" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
  apps: '<rect x="8" y="8" width="13" height="13" rx="3" fill="none" stroke="currentColor" stroke-width="3"/><rect x="27" y="8" width="13" height="13" rx="3" fill="none" stroke="currentColor" stroke-width="3"/><rect x="8" y="27" width="13" height="13" rx="3" fill="none" stroke="currentColor" stroke-width="3"/><path d="M33.5 28v11M28 33.5h11" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>',
  file: '<path d="M13 6h15l9 9v27H13z" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"/><path d="M28 6v9h9" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"/>',
  dock: '<rect x="5" y="30" width="38" height="11" rx="4" fill="none" stroke="currentColor" stroke-width="3"/><path d="M24 7v16M17 16l7 7 7-7" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
  compass: '<circle cx="24" cy="24" r="17" fill="none" stroke="currentColor" stroke-width="3"/><path d="M30 18l-4 8-8 4 4-8z" fill="currentColor"/>',
};

function picture( name ) {
  const span = document.createElement( 'span' );
  span.className = 'ih-pic';
  span.setAttribute( 'aria-hidden', 'true' );
  if ( name === 'icon' ) {
    const img = document.createElement( 'img' );
    img.src = 'icons/icon-180.png';
    img.alt = '';
    img.className = 'ih-appicon';
    span.append( img );
  } else if ( name === 'button' ) {
    span.classList.add( 'ih-pic-btn' );
  } else {
    span.innerHTML = '<svg viewBox="0 0 48 48" width="34" height="34">' + SVG[ name ] + '</svg>';
  }
  return span;
}

// The steps for a device: [ [picture, label key, button text key?], ... ] and an optional foot key
export function stepsFor( { kind, ver } ) {
  switch ( kind ) {
    case 'ios-safari': return { steps: [
      [ 'share', ( ver >= 26 || ! ver ) ? 'itip_share_26' : 'itip_share' ], [ 'addHome', 'itip_add_home' ],
      [ 'button', 'itip_add', 'itip_add_btn' ], [ 'icon', 'itip_open_icon' ] ], foot: 'itip_one_place' };
    case 'ios-chrome': return { steps: [
      [ 'share', 'itip_share_chrome' ], [ 'addHome', 'itip_add_home' ],
      [ 'button', 'itip_add', 'itip_add_btn' ], [ 'icon', 'itip_open_icon' ] ], foot: 'itip_one_place' };
    case 'ios-other': return { steps: [ [ 'compass', 'itip_open_safari' ] ] };
    case 'android': return { steps: [
      [ 'kebab', 'itip_menu' ], [ 'addHome', 'itip_add_android' ], [ 'button', 'itip_confirm', 'itip_install_btn' ], [ 'icon', 'itip_open_icon' ] ] };
    case 'chrome': return { steps: [
      [ 'install', 'itip_chrome_bar' ], [ 'button', 'itip_confirm', 'itip_install_btn' ], [ 'icon', 'itip_open_app' ] ], foot: 'itip_chrome_else' };
    case 'edge': return { steps: [
      [ 'more', 'itip_menu_edge' ], [ 'apps', 'itip_edge_apps' ], [ 'button', 'itip_confirm', 'itip_install_btn' ], [ 'icon', 'itip_open_app' ] ] };
    case 'mac-safari': return { steps: [
      [ 'file', 'itip_mac_file' ], [ 'dock', 'itip_mac_dock' ], [ 'button', 'itip_add', 'itip_add_btn' ] ] };
    default: return { steps: [ [ 'compass', 'itip_open_other' ] ] };
  }
}

// The card's content for a device (and the browser's own install prompt, if it gave one)
export function hintContent( found, prompt, onDone ) {
  const frag = document.createDocumentFragment();
  const h = document.createElement( 'p' );
  h.className = 'ih-title';
  h.textContent = t( 'itip_title' );
  frag.append( h );
  // only browsers that offer their own install (never on an iPad, whatever it claims)
  if ( prompt && typeof prompt.prompt === 'function' && /^(chrome|edge|android)$/.test( found.kind ) ) {
    const b = document.createElement( 'button' );
    b.type = 'button';
    b.className = 'ih-ok ih-install';
    b.textContent = t( 'itip_install_now' );
    b.addEventListener( 'click', () => {
      try { prompt.prompt(); } catch ( e ) { /* the browser refused: the steps stay in the guide */ }
      onDone && onDone();
    } );
    const row = document.createElement( 'p' );
    row.className = 'ih-row';
    row.append( b );
    frag.append( row );
    return frag;
  }
  const { steps, foot } = stepsFor( found );
  const ol = document.createElement( 'ol' );
  ol.className = 'ih-steps';
  steps.forEach( ( [ pic, key, btn ] ) => {
    const li = document.createElement( 'li' );
    const p = picture( pic );
    if ( btn ) p.textContent = t( btn );
    const cap = document.createElement( 'span' );
    cap.className = 'ih-cap';
    cap.textContent = t( key );
    li.append( p, cap );
    ol.append( li );
  } );
  frag.append( ol );
  if ( foot ) {
    const f = document.createElement( 'p' );
    f.className = 'ih-note';
    f.textContent = t( foot );
    frag.append( f );
  }
  return frag;
}

const CSS = `
#install-hint { pointer-events: auto; max-width: min(560px, calc(100% - 24px)); width: max-content; text-align: left;
  padding: 12px 14px 8px 16px; border-radius: 18px; z-index: 16; }
/* The card is dark whichever look the page has (like the new-version banner), so it carries the dark
   look's own colours for its text, line, button, focus ring and shadow instead of the page's. */
#install-hint { --text: #E9EDF3; --muted: #A3AEBC; --line: rgba(255, 255, 255, 0.09); --on-bg: #E9EDF3; --on-text: #151A22;
  --focus: #7CC4FF; --shadow: 0 6px 24px rgba(0, 0, 0, 0.35); color: var(--text); color-scheme: dark;
  background: rgba(24, 29, 39, 0.97); -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); }
@media (max-width: 520px) {
  #install-hint .ih-steps { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 8px; }
  #install-hint .ih-steps li { width: auto; }
  #install-hint .ih-steps li + li::before { display: none; }
}
#install-hint .ih-title { margin: 0 0 8px; line-height: 1.4; font-weight: 600; }
#install-hint .ih-steps { list-style: none; display: flex; flex-wrap: wrap; gap: 6px 4px; margin: 0; padding: 0; counter-reset: ihs; }
#install-hint .ih-steps li { counter-increment: ihs; display: flex; flex-direction: column; align-items: center; gap: 5px;
  width: 116px; text-align: center; font-size: 0.86em; line-height: 1.3; }
#install-hint .ih-steps li + li { position: relative; }
#install-hint .ih-steps li + li::before { content: '\\203A'; position: absolute; left: -9px; top: 13px; font-size: 22px; opacity: 0.55; }
#install-hint .ih-cap::before { content: counter(ihs) '. '; font-weight: 600; }
#install-hint .ih-pic { display: inline-flex; align-items: center; justify-content: center; width: 50px; height: 50px;
  border-radius: 13px; background: rgba(255,255,255,0.10); box-shadow: inset 0 0 0 1px rgba(255,255,255,0.16); }
#install-hint .ih-pic-btn { width: auto; min-width: 50px; padding: 0 12px; border-radius: 999px; font-weight: 700; color: #6EC1FF; }
#install-hint .ih-appicon { width: 50px; height: 50px; border-radius: 12px; display: block; }
#install-hint .ih-note { margin: 8px 0 0; font-size: 0.86em; line-height: 1.4; opacity: 0.85; }
#install-hint .ih-row { margin: 0; }
#install-hint .ih-foot { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-top: 4px; }
#install-hint .ih-link { display: inline-block; min-height: 44px; padding: 12px 2px; color: inherit; font-size: 0.86em; opacity: 0.85; text-underline-offset: 3px; }
#install-hint .ih-ok { min-height: 44px; min-width: 44px; padding: 0 18px; border-radius: 999px; border: 0;
  background: var(--on-bg); color: var(--on-text); font: inherit; font-weight: 600; cursor: pointer; }
#install-hint .ih-install { background: #6EC1FF; color: #10202c; }
#hint:has(~ #install-hint) { visibility: hidden; }
html.np-open #install-hint { display: none; }
/* a phone has no room for it beside the card, the list, My notes or the review (its first line stood past the edge of the
   screen): it waits while one of them is open and is there on the model and on the Study page */
@media (max-width: 599px), (max-height: 480px) {
  html:not([data-page="home"]) body:is(.list-open, .reviewing, .my-notes-open) #install-hint, html:not([data-page="home"]) #install-hint.card-open { display: none; }
}
.notice-on > #install-hint { display: none; }
@media (forced-colors: active) { #install-hint .ih-ok, #install-hint .ih-pic { border: 1px solid ButtonText; } }
`;

// Puts the card up (no rule check: see start). Returns the card.
export function showHint( { win = window, storage = win.localStorage, found, prompt } = {} ) {
  const doc = win.document;
  if ( ! doc.getElementById( 'install-hint-css' ) ) {
    const st = doc.createElement( 'style' );
    st.id = 'install-hint-css';
    st.textContent = CSS;
    doc.head.append( st );
  }
  doc.getElementById( 'install-hint' )?.remove();
  const card = doc.createElement( 'div' );
  card.id = 'install-hint';
  card.className = 'toast';
  card.setAttribute( 'role', 'status' );
  card.lang = getLang();
  const done = () => { writeState( storage, { ok: true } ); card.remove(); };
  if ( prompt === undefined ) prompt = win.__installPrompt;
  const kind = found || detectBrowser( win.navigator );
  // (re)written in the current language: at the start and whenever <html lang> changes, so a card
  // that is open follows the VI/EN switch (the same hook as the notes panel: main.js setLang)
  const write = () => {
    card.lang = getLang();
    card.textContent = '';
    card.append( hintContent( kind, prompt, done ) );
    const foot = doc.createElement( 'div' );
    foot.className = 'ih-foot';
    const more = doc.createElement( 'a' );
    more.className = 'ih-link';
    more.href = 'cai-dat.html';
    more.textContent = t( 'itip_more' );
    more.addEventListener( 'click', () => writeState( storage, { ok: true } ) );
    const ok = doc.createElement( 'button' );
    ok.type = 'button';
    ok.className = 'ih-ok';
    ok.textContent = t( 'hint_ok' );
    ok.addEventListener( 'click', done );
    foot.append( more, ok );
    card.append( foot );
  };
  write();
  if ( win.MutationObserver ) {
    const mo = new win.MutationObserver( () => { if ( ! card.isConnected ) { mo.disconnect(); return; } if ( card.lang !== getLang() ) write(); } );
    mo.observe( doc.documentElement, { attributes: true, attributeFilter: [ 'lang' ] } );
  }
  const notice = doc.getElementById( 'notice' );
  // (it stands where the notices do: main.js placeToasts)
  for ( const name of [ '--toast-x', '--toast-w', '--toast-b' ] ) if ( notice?.style.getPropertyValue( name ) ) card.style.setProperty( name, notice.style.getPropertyValue( name ) );
  card.classList.toggle( 'card-open', doc.getElementById( 'card' )?.hidden === false ); // (main.js updateInsets from here on)
  ( notice?.parentNode || doc.body ).insertBefore( card, notice || null );
  return card;
}

// The page's start: after the first frame, if the rules allow and no notice is up
export function startInstallHint( { win = window, storage, now = Date.now(), on = HINT_ON, delay = DELAY_MS } = {} ) {
  try { storage = storage || win.localStorage; } catch ( e ) { return false; }
  if ( ! shouldShow( { win, storage, now, on } ) ) return false;
  win.setTimeout( () => {
    const n = win.document.getElementById( 'notice' );
    if ( n && ! n.hidden ) return; // another notice is up: the hint waits for the next visit
    if ( win.document.documentElement.classList.contains( 'np-open' ) ) return; // a note page is open: next visit
    writeState( storage, { day: today( now ) } );
    showHint( { win, storage } );
  }, delay );
  return true;
}
