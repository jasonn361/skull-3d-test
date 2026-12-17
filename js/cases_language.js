// The language switch reaches every disclaimer, hint, notice and banner, also while it is open
// (the owner, 2026-12-15): the install card, the male-model line of the region picker, a notice
// that is up, the new-version banner, and a sweep of the open UI for text left in the other language.
import { t, textIn, textKeys, getLang } from './i18n.js';
import { showHint } from './install_hint.js';
import * as ui from './ui.js';

const $ = ( id ) => document.getElementById( id );
const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );
const visible = ( el ) => !! el && el.getClientRects().length > 0 && ! el.closest( '[hidden]' );
const DIA = /[\u00c0-\u1ef9]/; // letters with marks (Vietnamese; the page's English never has them)

export async function runCases( app, { check, stage, out } ) {
  const f = out.language = {};
  const test = ( name, ok, detail ) => check( 'language: ' + name, !! ok, detail === undefined ? undefined : JSON.stringify( detail ) );
  stage( 'language' );
  const lang0 = getLang();
  const setTo = async ( l ) => { if ( getLang() !== l ) document.querySelector( `#lang-seg button[data-lang="${ l }"]` ).click(); await wait( 120 ); };
  const picker = $( 'section-list' ), pickBtn = $( 'section-btn' );
  const realFetch = window.fetch;
  let card = null;
  try {
    await setTo( 'vi' );
    app.setPartsOpen?.( false );
    // 1. the install card (forced) and the picker's male-model line, open while the language is switched
    pickBtn.click();
    await wait( 80 );
    card = showHint( { found: { kind: 'ios-safari', ver: 26 }, prompt: null, storage: { getItem: () => null, setItem: () => {} } } );
    const male = () => picker.querySelector( '.picker-male' )?.textContent;
    const keys = [ 'itip_title', 'itip_share_26', 'itip_add_home', 'itip_open_icon', 'itip_one_place', 'itip_more', 'hint_ok' ];
    const has = ( l ) => keys.every( ( k ) => card.textContent.includes( textIn( k, l ) ) );
    test( 'in Vietnamese the install card and the male-model line are Vietnamese', has( 'vi' ) && male() === textIn( 'picker_male', 'vi' ) && card.lang === 'vi' );
    await setTo( 'en' );
    f.en = { card: card.textContent.slice( 0, 80 ), male: male() };
    test( 'switched to English with both open: the card is English, still the same open card', card.isConnected && has( 'en' ) && ! DIA.test( card.textContent.replace( /Giải phẫu 3D/g, '' ) ) && card.lang === 'en', f.en );
    test( 'switched to English: the male-model line is English', male() === textIn( 'picker_male', 'en' ), male() );
    await setTo( 'vi' );
    test( 'and back to Vietnamese: both are Vietnamese again', card.isConnected && has( 'vi' ) && male() === textIn( 'picker_male', 'vi' ) );
    card.remove(); card = null;
    if ( app.sectionMenu.isOpen ) app.sectionMenu.close();
    await wait( 40 );

    // 2. a notice that is up is written again
    ui.notice( () => t( 'context_restored' ), 0 );
    const n = $( 'notice' );
    const said = n.textContent;
    await setTo( 'en' );
    test( 'an open notice follows the switch', said === textIn( 'context_restored', 'vi' ) && n.textContent === textIn( 'context_restored', 'en' ) && ! n.hidden, { said, now: n.textContent } );
    ui.notice( '', 1 );
    await setTo( 'vi' );

    // 3. the new-version banner: a faked newer live version
    const u = app.update;
    test( 'the update check is mounted', !! u );
    if ( u ) {
      const marker = window.__langCaseMarker = Math.random();
      const live = ( v ) => { window.fetch = async () => ( { ok: true, text: async () => '<html><head><meta name="skull-version" content="' + v + '"></head></html>' } ); };
      window.fetch = async () => { throw new Error( 'no connection' ); };
      await u.check();
      test( 'a failed check shows nothing', u.banner.hidden );
      live( app.version );
      await u.check();
      test( 'the same version shows nothing', u.banner.hidden );
      live( '99.0.0' );
      await u.check();
      const text = () => u.banner.querySelector( '.ub-text' )?.textContent;
      const go = () => u.banner.querySelector( '.ub-go' )?.textContent;
      test( 'a newer version shows the banner in Vietnamese', visible( u.banner ) && text() === textIn( 'update_new', 'vi' ) && go() === textIn( 'update_reload', 'vi' ), { t: text() } );
      await setTo( 'en' );
      test( 'the open banner follows the switch to English', visible( u.banner ) && text() === textIn( 'update_new', 'en' ) && go() === textIn( 'update_reload', 'en' ), { t: text() } );
      await wait( 400 );
      test( 'it does not reload by itself', window.__langCaseMarker === marker );
      document.documentElement.classList.add( 'np-open' ); // she is drawing
      u.sync();
      test( 'while she draws the banner is held', u.banner.hidden && u.state().held );
      document.documentElement.classList.remove( 'np-open' );
      await wait( 80 );
      test( 'and it shows when the drawing ends', visible( u.banner ) );
      u.banner.querySelector( '.ub-x' ).click();
      await u.check();
      test( 'closed: it stays closed for the same version', u.banner.hidden );
      live( '99.0.1' );
      await u.check();
      test( 'a still newer version brings it back', visible( u.banner ) );
      u.banner.querySelector( '.ub-x' ).click();
      // release numbers (VERSIONING.md, 2026-12-17): MAJOR.MINOR.PATCH, newer than every old date stamp; the
      // old-style stamp still written into index.html is newer than every old build's, so those builds update
      const { isNewer, versionOf } = await import( './update_check.js' );
      test( 'release numbers compare as numbers', isNewer( '9.0.10', '9.0.9' ) && isNewer( '10.0.0', '9.12.3' ) && isNewer( 'v9.1.0', '9.0.5' ) && ! isNewer( '9.0.0', '9.0.0' ) && ! isNewer( '9.0.0', '9.0.1' ) );
      test( 'a release number is newer than any old stamp', isNewer( '9.0.0', '2026-12-08.999' ) && ! isNewer( '2026-12-08.999', '9.0.0' ) );
      const legacy = document.querySelector( 'meta[name="skull-version"]' )?.content;
      test( 'the old-style stamp still updates builds before 9.0.0', isNewer( legacy, '2026-12-08.999' ), { legacy } );
      test( 'the page names its release number', app.version === document.querySelector( 'meta[name="app-version"]' )?.content && /^\d+\.\d+\.\d+$/.test( app.version )
        && versionOf( '<meta name="skull-version" content="2026-12-09.1"><meta name="app-version" content="9.2.0">' ) === '9.2.0', { v: app.version } );
      const mv = $( 'menu-version' );
      test( 'the Display menu shows the release number in the chosen language', !! mv && mv.textContent === textIn( 'app_version', 'en' ).replace( '{v}', app.version ), { t: mv?.textContent } );
      await setTo( 'vi' );
    }
    window.fetch = realFetch;

    // 4. the sweep: the open UI holds no text in the other language (a menu, the picker, a part card)
    const keysAll = textKeys();
    const strings = ( l, o ) => new Set( keysAll.map( ( k ) => [ textIn( k, l ), textIn( k, o ) ] ).filter( ( [ a, b ] ) => a && b && a !== b && a.length >= 3 && ! /\{/.test( a ) ).map( ( [ a ] ) => a ) );
    const skip = '#notes-panel, .notes-panel, #note-page, textarea, input, .np-text, [data-user], #tri-count, #speed';
    const sweep = ( other ) => {
      const bad = [];
      const wrong = strings( other, other === 'vi' ? 'en' : 'vi' );
      f.sweepWords = wrong.size; // the sweep is not empty: it knows this many texts of the other language
      for ( const el of document.body.querySelectorAll( '*' ) ) {
        if ( el.children.length || ! visible( el ) || el.closest( skip ) || el.closest( '[lang]:not(html)' ) && el.closest( '[lang]:not(html)' ).lang === other ) continue;
        const s = el.textContent.trim();
        if ( s && wrong.has( s ) && ( other === 'vi' ? DIA.test( s ) : true ) ) bad.push( s.slice( 0, 50 ) );
      }
      return bad;
    };
    test( 'the sweep has texts to look for', strings( 'vi', 'en' ).size > 200 && strings( 'en', 'vi' ).size > 200, { vi: strings( 'vi', 'en' ).size } );
    const openUi = async ( name, open, close ) => {
      await open(); await wait( 120 );
      f.sweep = f.sweep || {};
      for ( const l of [ 'en', 'vi' ] ) {
        await setTo( l );
        const bad = sweep( l === 'en' ? 'vi' : 'en' );
        f.sweep[ name + ':' + l ] = bad;
        test( 'sweep, ' + name + ' in ' + l.toUpperCase() + ': no text left in the other language', bad.length === 0, bad.slice( 0, 6 ) );
      }
      await close();
    };
    await setTo( 'vi' );
    await openUi( 'the page', async () => {}, async () => {} );
    await openUi( 'the Display menu', async () => { $( 'btn-display' ).click(); }, async () => { app.menu.close(); } );
    await openUi( 'the region picker', async () => { pickBtn.click(); }, async () => { if ( app.sectionMenu.isOpen ) app.sectionMenu.close(); } );
    await openUi( 'the Parts panel', async () => { app.setPartsOpen( true ); }, async () => { app.setPartsOpen( false ); } );
    const first = [ ...app.viewer.parts.keys() ][ 0 ];
    await openUi( 'a part card', async () => { app.viewer.select( first ); await wait( 600 ); }, async () => { app.viewer.select( null ); await wait( 100 ); } );
  } catch ( e ) {
    test( 'no exception', false, String( e && e.stack ? e.stack : e ).slice( 0, 400 ) );
  } finally {
    window.fetch = realFetch;
    card?.remove();
    ui.notice( '', 1 );
    await setTo( lang0 );
  }
}
