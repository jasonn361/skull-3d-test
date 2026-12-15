// The first-run install hint card (brief 04 Part B). ON since 2026-12-15 (the owner's
// answer to Q3: live now, never when opened from the Home Screen icon): HINT_ON is the one switch.
// - Only in a browser tab: never when opened from the Home Screen icon or as an installed app.
// - At most once a day; after "Đã hiểu" (or a tap on the guide link) never again on this device.
//   Stored in localStorage as `install_hint`: { ok: true } once dismissed, else { day: 'YYYY-MM-DD' }.
// - An iPad or iPhone gets hint_home_screen, any other browser hint_install_laptop (the device rule
//   of store.js). Both carry the link to the guide cai-dat.html (at least 44 px high); on the laptop
//   the quoted words of install_guide_link inside the sentence are the link, the quotes outside it.
// - Never at the same time as another notice: if one is up when the hint's turn comes, it waits
//   for the next visit.
import { t, getLang } from './i18n.js';
import { deviceHint, isStandalone } from './store.js';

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

// The card's content: the sentence, with the guide link (laptop: the quoted words in it)
export function hintContent( kind ) {
  const frag = document.createDocumentFragment();
  const p = document.createElement( 'p' );
  p.className = 'ih-text';
  const label = t( 'install_guide_link' );
  const link = () => {
    const a = document.createElement( 'a' );
    a.className = 'ih-link';
    a.href = 'cai-dat.html';
    a.textContent = label;
    return a;
  };
  if ( kind === 'laptop' ) {
    const text = t( 'hint_install_laptop' );
    const at = text.indexOf( label );
    if ( at >= 0 ) {
      // the link and the closing quote after it never part at a line break
      const rest = text.slice( at + label.length );
      const keep = document.createElement( 'span' );
      keep.className = 'ih-keep';
      keep.append( link(), rest.slice( 0, 2 ) );
      p.append( text.slice( 0, at ), keep, rest.slice( 2 ) );
      frag.append( p );
      return frag;
    }
    p.textContent = text;
  } else p.textContent = t( 'hint_home_screen' );
  frag.append( p );
  const row = document.createElement( 'p' );
  row.className = 'ih-row';
  row.append( link() );
  frag.append( row );
  return frag;
}

const CSS = `
#install-hint { pointer-events: auto; max-width: min(440px, calc(100% - 24px)); width: max-content; text-align: left;
  padding: 12px 14px 8px 16px; border-radius: 18px; z-index: 16; }
#install-hint .ih-text { margin: 0 0 4px; line-height: 1.45; }
#install-hint .ih-row { margin: 0; }
#install-hint .ih-link { display: inline-block; min-height: 44px; padding: 12px 2px; color: inherit; font-weight: 600; text-underline-offset: 3px; }
#install-hint .ih-text .ih-link { display: inline; min-height: 0; padding: 13px 0; }
#install-hint .ih-keep { white-space: nowrap; }
#install-hint .ih-foot { display: flex; justify-content: flex-end; }
#install-hint .ih-ok { min-height: 44px; min-width: 44px; padding: 0 18px; border-radius: 999px; border: 0;
  background: var(--on-bg); color: var(--on-text); font: inherit; font-weight: 600; cursor: pointer; }
#install-hint:has(~ #notice:not([hidden])), #notice:not([hidden]) ~ #install-hint { display: none; }
@media (forced-colors: active) { #install-hint .ih-ok { border: 1px solid ButtonText; } }
`;

// Puts the card up (no rule check: see start). Returns the card.
export function showHint( { win = window, storage = win.localStorage, kind } = {} ) {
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
  card.append( hintContent( kind || deviceHint( win.navigator ) ) );
  const foot = doc.createElement( 'div' );
  foot.className = 'ih-foot';
  const ok = doc.createElement( 'button' );
  ok.type = 'button';
  ok.className = 'ih-ok';
  ok.textContent = t( 'hint_ok' );
  const done = () => { writeState( storage, { ok: true } ); card.remove(); };
  ok.addEventListener( 'click', done );
  // the guide link counts as the dismiss button, then opens the guide
  for ( const a of card.querySelectorAll( '.ih-link' ) ) a.addEventListener( 'click', () => writeState( storage, { ok: true } ) );
  foot.append( ok );
  card.append( foot );
  const notice = doc.getElementById( 'notice' );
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
    writeState( storage, { day: today( now ) } );
    showHint( { win, storage } );
  }, delay );
  return true;
}
