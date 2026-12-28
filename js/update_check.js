// The new-version banner (2026-12-15, his ask: "a new notification when a new version is live").
// - The page knows its own version from <meta name="skull-version"> (main.js VERSION). Every ~10
//   minutes while the page is visible, and when it comes back to the front (visibilitychange,
//   focus), index.html is fetched again with no cache and its meta is read. No service worker is
//   used (there is none), so this works the same in a tab and from the Home Screen icon.
// - Newer version (MAJOR.MINOR.PATCH compared; see parseVersion): a small banner with "Reload". It
//   never reloads by itself. While she draws (a note page is open) or a review / exam is open,
//   the banner waits and shows when that ends.
// - "Reload" first makes sure her notes are saved (the notes feature's holdsUnsaved, which tries
//   the kept writes once more and shows its own line when they cannot be written), then reloads.
// - A failed check (no connection, an error, no meta) shows nothing. The close button hides the banner
//   until a version newer than that one is live.
// - The words follow the VI/EN switch (<html lang>, as the install card and the notes panel).
import { t, getLang } from './i18n.js';

const EVERY_MS = 10 * 60 * 1000;
const CSS = `
/* Over the free part of the model, under the top strip and as far from the sides as it (js/main.js updateInsets: --foot-l, --top-r).
   It lies on the model only: menus, the list, My notes and the pages of a phone cover it (it lay on open menus, and on a phone on
   its side over the card's title). (max-content: a box put at 50% is else half the window wide at most, and on a phone the words
   stood in four lines) */
#update-banner { position: absolute; z-index: 10; left: calc((var(--foot-l, 0px) + 100% - var(--top-r, 0px)) / 2); transform: translateX(-50%); top: calc(var(--bar-b, 62px) + 10px);
  display: flex; align-items: center; gap: 10px; width: max-content; max-width: min(520px, calc(100% - var(--foot-l, 0px) - var(--top-r, 0px) - 24px));
  padding: 4px 4px 4px 16px; border-radius: 999px; background: rgba(24, 29, 39, 0.97); color: #E9EDF3;
  box-shadow: 0 6px 24px rgba(0,0,0,0.35); -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); font-size: 15px; }
#update-banner[hidden] { display: none; }
/* the Study page has no model: a strip of its own at the top, and the page begins under it */
html[data-page="home"] #update-banner { z-index: 14; top: calc(var(--safe-t, 0px) + 8px); left: calc(50% + (var(--safe-l, 0px) + var(--rail-w, 0px)) / 2);
  max-width: min(520px, calc(100% - var(--safe-l, 0px) - var(--rail-w, 0px) - 24px)); }
#home.under-news { padding-top: calc(var(--safe-t, 0px) + 48px); }
#update-banner .ub-text { line-height: 1.3; }
#update-banner button { flex: none; white-space: nowrap; min-height: 40px; min-width: 44px; padding: 0 16px; border: 0; border-radius: 999px; font: inherit; font-weight: 600;
  cursor: pointer; background: #E9EDF3; color: #151A22; }
#update-banner button.ub-x { background: transparent; color: inherit; padding: 0 12px; opacity: 0.8; }
html.np-open #update-banner { display: none; }
@media (forced-colors: active) { #update-banner, #update-banner button { border: 1px solid ButtonText; } }
`;

// Versions (2026-12-17, his ask "Lets do versioning please"): releases are numbered MAJOR.MINOR.PATCH
// from 9.0.0 on (see VERSIONING.md, bumped with tools/bump_version.mjs). The page names it in
// <meta name="app-version">. Builds before 9.0.0 were stamped "YYYY-MM-DD.N" in <meta name="skull-version">;
// that meta is still written (a stamp derived from the version, always newer than every old one) so an
// iPad still running an old build sees the new one as newer and takes it.
// "9.1.2" or "v9.1.2" -> [ 1, 9, 1, 2 ]; "2026-12-08.73" -> [ 0, 2026, 12, 8, 73 ]; null when neither
export function parseVersion( v ) {
  const s = String( v || '' ).trim();
  let m = /^v?(\d+)\.(\d+)\.(\d+)$/.exec( s );
  if ( m ) return [ 1, ...m.slice( 1 ).map( Number ) ];
  m = /^(\d{4})-(\d{2})-(\d{2})\.(\d+)$/.exec( s );
  return m ? [ 0, ...m.slice( 1 ).map( Number ) ] : null;
}
// whether `live` is newer than `mine` (false when either is not a version); any MAJOR.MINOR.PATCH is
// newer than any old date stamp
export function isNewer( live, mine ) {
  const a = parseVersion( live ), b = parseVersion( mine );
  if ( ! a || ! b ) return false;
  for ( let i = 0; i < Math.max( a.length, b.length ); i ++ ) if ( ( a[ i ] ?? 0 ) !== ( b[ i ] ?? 0 ) ) return ( a[ i ] ?? 0 ) > ( b[ i ] ?? 0 );
  return false;
}
// the version a page's text names (null when none): app-version first, the old skull-version stamp else
export function versionOf( html ) {
  const s = String( html || '' );
  const m = /<meta\s+name="app-version"\s+content="([^"]*)"/.exec( s ) || /<meta\s+name="skull-version"\s+content="([^"]*)"/.exec( s );
  return m ? m[ 1 ] : null;
}

// env: { win, current, url, every, auto, busy() } ; returns { check(), banner, state() }
export function startUpdateCheck( { win = window, current, url, every = EVERY_MS, auto = true, busy } = {} ) {
  const doc = win.document;
  const mine = current || versionOf( doc.head.innerHTML ) || doc.querySelector( 'meta[name="app-version"]' )?.content || doc.querySelector( 'meta[name="skull-version"]' )?.content || '';
  const st = { live: null, dismissed: null, shown: false, held: false, checking: false };
  if ( ! doc.getElementById( 'update-banner-css' ) ) {
    const style = doc.createElement( 'style' );
    style.id = 'update-banner-css';
    style.textContent = CSS;
    doc.head.append( style );
  }
  const banner = doc.createElement( 'div' );
  banner.id = 'update-banner';
  banner.setAttribute( 'role', 'status' );
  banner.hidden = true;
  ( doc.getElementById( 'app' ) || doc.body ).append( banner ); // (inside the app's own levels: css above)
  const isBusy = () => {
    if ( doc.documentElement.classList.contains( 'np-open' ) ) return true; // she is drawing or writing a note
    if ( busy ) { try { return !! busy(); } catch ( e ) { return false; } }
    return !! win.skullApp?.review?.open; // a review or an exam is open
  };

  const write = () => {
    banner.lang = getLang();
    banner.textContent = '';
    const text = doc.createElement( 'span' );
    text.className = 'ub-text';
    text.textContent = t( 'update_new' );
    const go = doc.createElement( 'button' );
    go.type = 'button';
    go.className = 'ub-go';
    go.textContent = t( 'update_reload' );
    go.addEventListener( 'click', reload );
    const x = doc.createElement( 'button' );
    x.type = 'button';
    x.className = 'ub-x';
    x.setAttribute( 'aria-label', t( 'close' ) );
    x.textContent = '\u2715';
    x.addEventListener( 'click', () => { st.dismissed = st.live; sync(); } );
    banner.append( text, go, x );
  };
  // the banner shows when a newer version is live, it was not closed for that version, and she is not busy
  const sync = () => {
    const want = isNewer( st.live, mine ) && ! ( st.dismissed && ! isNewer( st.live, st.dismissed ) );
    st.held = want && isBusy();
    const show = want && ! st.held;
    if ( show && ! st.shown ) write();
    st.shown = show;
    banner.hidden = ! show;
    doc.getElementById( 'home' )?.classList.toggle( 'under-news', show );
  };
  // her notes are saved first: holdsUnsaved tries the kept writes once more and runs go() only when
  // nothing is left; it shows its own line (and the page stays) when something could not be written
  const reload = () => {
    const go = () => { try { win.location.reload(); } catch ( e ) { /* nothing to do */ } };
    let held = false;
    try { held = !! win.skullApp?.notes?.holdsUnsaved( go ); } catch ( e ) { held = false; }
    if ( ! held ) go();
  };
  const check = async () => {
    if ( st.checking ) return st.live;
    st.checking = true;
    try {
      const base = new URL( url || 'index.html', doc.baseURI ).href;
      const r = await win.fetch( base, { cache: 'no-store', headers: { 'Cache-Control': 'no-cache' } } );
      if ( r && r.ok ) {
        const v = versionOf( await r.text() );
        if ( v ) st.live = v;
      }
    } catch ( e ) { /* no connection or refused: nothing is shown */ }
    st.checking = false;
    sync();
    return st.live;
  };
  if ( win.MutationObserver ) {
    new win.MutationObserver( () => { if ( st.shown && banner.lang !== getLang() ) write(); } ).observe( doc.documentElement, { attributes: true, attributeFilter: [ 'lang' ] } );
    // a note page or review closing frees a held banner
    new win.MutationObserver( () => { if ( st.held ) sync(); } ).observe( doc.documentElement, { attributes: true, attributeFilter: [ 'class' ] } );
  }
  if ( auto ) {
    const visible = () => doc.visibilityState !== 'hidden';
    // 2026-12-17 (his report: the iPad kept an old version until he refreshed; the friend will not know to):
    // the new version is taken by itself where nothing is lost or cut off: right after the app opens,
    // before she touches it, and when she comes back to the app (not while a note page, a review or an
    // exam is open); her notes are saved first (reload). Otherwise the banner, as before.
    let touched = false, away = false;
    doc.addEventListener( 'pointerdown', () => { touched = true; }, { capture: true, passive: true } );
    const take = async ( fresh ) => { await check(); if ( fresh() && isNewer( st.live, mine ) && ! isBusy() ) reload(); };
    win.setInterval( () => { if ( visible() ) check(); else if ( st.held ) sync(); }, every );
    doc.addEventListener( 'visibilitychange', () => {
      if ( ! visible() ) { away = true; return; }
      if ( away ) { away = false; take( () => doc.visibilityState !== 'hidden' ); } else check();
    } );
    win.addEventListener( 'focus', () => check() );
    win.addEventListener( 'pageshow', ( e ) => { if ( e && e.persisted ) take( () => true ); else check(); } );
    win.setTimeout( () => take( () => ! touched ), 1500 ); // once right after the start
  }
  // a review or exam that closes does not change the class: look again now and then while held
  win.setInterval( () => { if ( st.held ) sync(); }, 3000 );
  return { check, banner, sync, state: () => ( { ...st, mine, busy: isBusy() } ), reload };
}
