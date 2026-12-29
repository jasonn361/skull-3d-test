// The layout's own checks (the redesign, 2026-12-22): Home, the light and dark look, the menus and how they move, the
// note page beside the rail, "My notes" in the card's place, a round of questions, a phone both ways round, and the fit
// of every label in both languages. Written like the others (checks.mjs), which lists them after its own.
import * as L from './lib.mjs';
import { fitAudit } from './fit_audit.mjs';

const j = ( x ) => JSON.stringify( x );
const click = ( p, sel ) => p.evaluate( ( s ) => document.querySelector( s ).click(), sel );
const tap = async ( p, sel, ms = 900 ) => { await p.tap( sel ); await p.waitForTimeout( ms ); };
const noHint = ( p ) => p.addInitScript( () => { try { localStorage.setItem( 'install_hint', JSON.stringify( { ok: true } ) ); } catch ( e ) { /* private mode */ } } );
const pageOpen = ( p ) => p.evaluate( async () => !! ( await import( './js/note_page.js' ) ).openPage() );
const waitPage = ( p, want ) => p.waitForFunction( async ( want ) => !! ( await import( './js/note_page.js' ) ).openPage() === want, want, { polling: 200, timeout: 60000 } );

// ---- a button pressed and an element looked at in one go: whether it is there, and what moves on it (each animation or
// transition, the properties it moves, how long). In one go, because a menu comes and goes in a sixth of a second: on a
// busy machine it was over before a second question reached the page.
const press = ( p, btn, sel ) => p.evaluate( async ( [ btn, sel ] ) => {
  document.querySelector( btn ).click();
  let el = null;
  for ( let i = 0; i < 100 && ! ( el = document.querySelector( sel ) ); i ++ ) await new Promise( ( r ) => setTimeout( r, 5 ) );
  if ( ! el ) return null;
  const c = getComputedStyle( el );
  return { hidden: el.hidden, display: c.display, taps: c.pointerEvents, inert: el.inert, named: !! el.id || !! el.querySelector( '[id]' ),
    moves: el.getAnimations().map( ( a ) => ( { kind: a.transitionProperty ? 'transition:' + a.transitionProperty : 'animation:' + ( a.animationName || '' ),
      props: [ ...new Set( a.effect.getKeyframes().flatMap( ( k ) => Object.keys( k ) ) ) ].filter( ( k ) => ! [ 'offset', 'easing', 'composite', 'computedOffset' ].includes( k ) ), ms: a.effect.getTiming().duration } ) ) };
}, [ btn, sel ] );
// (only what the device draws without laying the page out again, and short)
const cheap = ( seen, name ) => !! seen && seen.moves.some( ( a ) => a.kind === name ) && seen.moves.every( ( a ) => a.props.every( ( x ) => [ 'opacity', 'transform', 'display' ].includes( x ) ) && a.ms <= 200 );
// run what moves under an element to its end (a machine without a GPU draws too few frames to wait by the clock)
const finish = ( p, sel ) => p.evaluate( ( sel ) => { for ( const el of document.querySelectorAll( sel ) ) { for ( const a of document.getAnimations() ) if ( el.contains( a.effect?.target ) ) { try { a.finish(); } catch ( e ) { /* endless */ } } void getComputedStyle( el ).opacity; } }, sel );

export const LAYOUT_CHECKS = [
  {
    id: 'home', title: 'Home: a plain start opens it, the choice there opens the model, "continue" goes back to the part', query: '?lang=vi',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      const state = () => p.evaluate( () => { const $ = ( id ) => document.getElementById( id ); return { page: document.documentElement.dataset.page, home: $( 'rail-home' ).getAttribute( 'aria-current' ), model: $( 'rail-model' ).getAttribute( 'aria-current' ), shown: !! $( 'home' ).offsetParent,
        section: window.skullApp?.section?.id, selected: window.skullApp?.viewer?.selected || null, card: ! $( 'card' ).hidden, review: !! window.skullApp?.review?.open, sum: $( 'home-sum' ).textContent, ticked: [ ...document.querySelectorAll( '.home-region.cur' ) ].map( ( b ) => b.dataset.region ).join(),
        layers: [ ...document.querySelectorAll( '.home-layers .picker-layer.on' ) ].map( ( b ) => b.dataset.layer ).join(), last: $( 'home-last' ).hidden ? '' : $( 'home-last-name' ).textContent, pic: /^data:image\//.test( $( 'home-last-img' ).getAttribute( 'src' ) || '' ), start: $( 'home-start' ).hidden ? '' : $( 'home-start' ).textContent,
        question: !! document.querySelector( '#review-panel .rv-q' ), notes: !! $( 'my-notes' )?.offsetParent }; } );
      const show = async () => { await Promise.all( [ p.waitForNavigation( { timeout: 60000 } ), p.tap( '#home-go' ) ] ); await L.waitReady( p ); };
      let s = await state();
      t.ok( s.page === 'home' && s.shown && s.home === 'page' && ! s.model, 'a plain start opens Home, marked on the rail', j( s ) );
      t.ok( s.ticked === 'skull' && /\d/.test( s.start ), 'the region of the last visit is ticked, today\'s review is offered (' + s.start.trim() + ')', j( s ) );
      await t.shot( 'home' );
      await tap( p, '#rail-model' ); s = await state();
      t.ok( s.page === 'model' && ! s.shown && s.model === 'page' && ! s.home, '"Model" on the rail shows the model', j( s ) );
      await p.reload(); await L.waitReady( p ); s = await state();
      t.ok( s.page === 'model', 'a reload on the model stays there', j( s ) );
      await tap( p, '#rail-home' ); await p.reload(); await L.waitReady( p ); s = await state();
      t.ok( s.page === 'home' && s.shown, 'a reload on Home stays there', j( s ) );
      await tap( p, '.home-region[data-region="upper_limb"]' ); await tap( p, '.home-region[data-region="skull"]' ); await tap( p, '.home-layers .picker-layer[data-layer="muscle"]' ); s = await state();
      t.ok( s.ticked === 'upper_limb' && s.layers === 'bone,muscle', 'regions and layers are ticked one by one (' + s.sum + ')', j( s ) );
      t.ok( s.sum === 'Chi trên · 2 lớp', 'the foot says the choice\'s short name', s.sum );
      await show(); s = await state();
      t.ok( s.page === 'model' && /upper_limb|arm_muscles/.test( s.section || '' ), '"Show" opens that choice on the model (' + s.section + ')', j( s ) );
      await p.evaluate( () => window.skullApp.pickFromList( 'humerus_r' ) ); await p.waitForTimeout( 3000 );
      await tap( p, '#rail-home', 1500 ); s = await state();
      t.ok( /cánh tay/i.test( s.last ) && s.pic, 'the part picked last stands on the "continue" card with its picture', j( s ) );
      await tap( p, '#home-last', 1800 ); s = await state();
      t.ok( s.page === 'model' && s.selected === 'humerus_r' && s.card, '"continue" goes back to that part and its card', j( s ) );
      await tap( p, '#rail-home', 1200 ); await tap( p, '#home-start', 2000 ); s = await state();
      t.ok( s.review && s.question, 'the start button opens a question', j( s ) );
      await tap( p, '#review-exit', 1200 ); s = await state();
      t.ok( s.page === 'home' && ! s.review && s.shown, 'leaving the round goes back to Home', j( s ) );
      await tap( p, '#my-notes-quick', 1500 ); s = await state();
      t.ok( s.page === 'model' && s.notes, '"Notes" on the rail leaves Home and opens the notes', j( s ) );
      // the review's numbers come a moment after the page: nothing on Home moves for them (upright: on a phone, one column)
      const { ctx, page: h } = await t.open( '?lang=vi', async ( x ) => { await noHint( x ); await x.addInitScript( () => { const seen = window.__tops = new Set(), f = () => { const r = document.querySelector( '#home-pick .home-region' )?.getBoundingClientRect(); if ( r?.height ) seen.add( Math.round( r.top ) ); requestAnimationFrame( f ); }; requestAnimationFrame( f ); } ); }, t.orient === 'portrait' ? 'phone' : 'landscape' );
      await h.waitForSelector( '#home-start:not([data-wait])', { state: 'visible', timeout: 60000 } ); await h.waitForTimeout( 600 );
      const tops = await h.evaluate( () => [ ...window.__tops ] ); await ctx.close();
      t.ok( tops.length > 0 && Math.max( ...tops ) - Math.min( ...tops ) <= 4, 'the regions stand still while the review\'s numbers come in', j( tops ) );
      await tap( p, '#rail-home', 1200 ); await L.setLanguage( p, 'en' );
      const vi = await L.vietnameseOnScreen( p );
      t.ok( ! vi.length, 'Home in English has no Vietnamese words', vi.slice( 0, 8 ).join( ' | ' ) );
      await t.shot( 'home-en' );
      const link = await t.open( '?section=pelvis&select=sacrum' ), q = await link.page.evaluate( () => ( { page: document.documentElement.dataset.page, sec: window.skullApp.section.id, sel: window.skullApp.viewer.selected } ) );
      t.ok( q.page === 'model' && q.sec === 'pelvis' && q.sel === 'sacrum', 'a link to a part opens the model, not Home', j( q ) );
      await link.ctx.close();
    },
  },
  {
    // person, 2026-12-28: "English for new users, current user's preferences stay the same" (js/page_lang.js)
    id: 'firstlang', title: 'The language at the start: English on a new device, on every other the one it had', orientations: [ 'portrait' ], query: '?src=home',
    async run( t ) {
      const browser = t.page.context().browser(), base = new URL( '.', t.page.url() ).href, ctxs = [];
      const APP = 'index.html', PAGES = [ APP, 'cai-dat.html', 'credits.html', 'test.html' ];
      // a device of its own: { p, open, go }. open( address, storage ): a page as it stands before the app's code has come
      // (held back until go()), on a device that holds just that storage (none given: what is there already)
      const device = async ( { apple = false, storage = true } = {} ) => {
        const ctx = await L.newIpad( browser, t.orient ), p = await ctx.newPage(); ctxs.push( ctx );
        if ( apple ) await p.addInitScript( () => Object.defineProperty( Navigator.prototype, 'vendor', { get: () => 'Apple Computer, Inc.' } ) );
        if ( ! storage ) await p.addInitScript( () => Object.defineProperty( window, 'localStorage', { get() { throw new DOMException( 'no storage', 'SecurityError' ); } } ) );
        let held = [], hold = true;
        await p.route( /\/js\/(main|devicetest)\.js/, ( r ) => ( hold ? held.push( r ) : r.continue() ) );
        const open = async ( address, kept ) => {
          held = []; hold = true;
          if ( kept ) { await p.goto( base + 'icons/favicon-32.png' ); await p.evaluate( ( kept ) => { localStorage.clear(); for ( const k in kept ) localStorage.setItem( k, kept[ k ] ); }, kept ); }
          await p.goto( base + address, { waitUntil: 'commit' } );
          await p.waitForFunction( () => document.readyState !== 'loading', null, { timeout: 20000 } );
          return read( p );
        };
        const go = async () => { hold = false; for ( const r of held.splice( 0 ) ) await r.continue().catch( () => {} ); await L.waitReady( p ); return read( p ); };
        return { ctx, p, open, go };
      };
      const read = async ( p ) => ( { ...await p.evaluate( () => {
        const shown = ( e ) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle( e ).visibility === 'visible'; };
        let kept = null, keys = [];
        try { keys = Object.keys( localStorage ); kept = JSON.parse( localStorage.getItem( 'skull.settings' ) ); } catch ( e ) { /* no storage, or no settings */ }
        return { lang: document.documentElement.lang, kept, keys, page: document.documentElement.dataset.page, code: document.getElementById( 'lang-now' )?.textContent, manifest: document.querySelector( 'link[rel=manifest]' )?.getAttribute( 'href' ),
          words: Object.fromEntries( [ ...document.querySelectorAll( '[data-t]' ) ].filter( shown ).map( ( e ) => [ e.dataset.t, e.textContent ] ) ) };
      } ), vi: await L.vietnameseOnScreen( p ) } );
      // (the app's own name is Vietnamese in both languages: "How to install Giải phẫu 3D", the name under the icon)
      const inEnglish = ( s ) => s.lang === 'en' && ! s.vi.filter( ( x ) => ! /Giải phẫu 3D/.test( x ) ).length;
      const inVietnamese = ( s ) => s.lang === 'vi' && s.vi.length > 0;
      try {
        // ---- nothing of the app on the device: English, from the first paint on, words and all
        const d = await device();
        for ( const page of PAGES ) { const s = await d.open( page, {} ); t.ok( inEnglish( s ) && s.kept?.lang === 'en', page + ': a new device has it in English before any code has come, and keeps that', j( s ) ); }
        for ( const address of [ '', '?section=lower_limb' ] ) {
          const first = await d.open( address, {} ), n = Object.keys( first.words ).length;
          if ( ! address ) await t.shot( 'new-device-first', d.p );
          t.ok( inEnglish( first ) && first.code === 'EN' && n >= 10, 'the app ("' + address + '"): its buttons have their words at once, ' + n + ' of them', j( first ) );
          const s = await d.go(), other = await d.p.evaluate( async ( words ) => { const { t } = await import( './js/i18n.js' ); return Object.keys( words ).filter( ( k ) => t( k ) !== words[ k ] ).map( ( k ) => k + ': ' + words[ k ] + ' -> ' + t( k ) ); }, first.words );
          t.ok( inEnglish( s ) && ! other.length, 'the app ("' + address + '"): and the same words once its code is there', j( [ other, s.lang, s.vi ] ) );
        }
        // ---- the second visit: by now the device holds things of the app's
        let s = await d.open( '' );
        t.ok( s.keys.some( ( k ) => k !== 'skull.settings' ) && inEnglish( s ), 'the second visit is in English too, with ' + s.keys.length + ' things of the app on the device', j( s ) );
        await d.go(); await L.dismissHints( d.p ); await t.shot( 'new-device', d.p );
        await L.setLanguage( d.p, 'vi' ); s = await d.open( '' );
        t.ok( inVietnamese( s ) && s.kept?.lang === 'vi', 'Vietnamese chosen in the language menu: the next visit is in Vietnamese', j( s ) );

        // ---- used before, no language kept (the app was in Vietnamese then): one thing of the app's is enough
        const e = await device();
        for ( const [ key, value ] of [ [ 'skull.guard', '{"v":1}' ], [ 'anatomy-app.notes-lease.v1|study|abc', '1766000000000' ], [ 'skull.keepHintVisits', '1' ], [ 'lower_limb.review', '{}' ], [ 'mix-skull--bone.tests', '[]' ], [ 'devtest.result', '{}' ], [ 'install_hint', '{"ok":true}' ], [ 'skull.settings', '{"theme":"light","listFolded":true}' ], [ 'skull.settings', 'no settings' ] ] ) {
          s = await e.open( APP, { [ key ]: value } );
          t.ok( inVietnamese( s ) && s.code === 'VI' && s.kept?.lang === 'vi' && ( ! value.includes( 'listFolded' ) || ( s.kept.theme === 'light' && s.kept.listFolded === true ) ), 'a device that holds only ' + key + ' (' + value + ') stays in Vietnamese, and keeps that beside what it had', j( s ) );
        }
        s = await e.open( APP, { 'chem.settings': '{}', theme: 'dark' } );
        t.ok( inEnglish( s ), 'things of another site at this address do not count', j( s ) );
        for ( const page of PAGES ) {
          s = await e.open( page, { 'skull.guard': '{"v":1}' } ); const a = inVietnamese( s ) && s.kept?.lang === 'vi';
          s = await e.open( page, { 'skull.settings': '{"lang":"en"}' } ); const b = inEnglish( s );
          s = await e.open( page, { 'skull.settings': '{"lang":"vi"}' } ); const c = inVietnamese( s );
          s = await e.open( page + '?lang=en' ); const f = inEnglish( s ) && s.kept?.lang === 'vi';
          s = await e.open( page + '?lang=vi', {} ); const g = inVietnamese( s ) && s.kept?.lang === 'en';
          s = await e.open( page + '?lang=fr' ); const h = inEnglish( s );
          t.ok( a && b && c && f && g && h, page + ': used before = Vietnamese, the kept language, a link with lang= for that visit alone, one that means nothing', j( { used: a, en: b, vi: c, 'lang=en': f, 'lang=vi': g, 'lang=fr': h } ) );
        }
        s = await e.open( APP + '?selftest=1', {} ); t.ok( ! s.keys.length, 'the self-test keeps nothing', j( s.keys ) );
        const none = await device( { storage: false } ), blocked = await none.open( APP );
        t.ok( inEnglish( blocked ), 'a browser that lets the page keep nothing: English', j( blocked ) );

        // ---- the icon on an iPad's Home Screen starts with an empty storage: added from a page in Vietnamese, in Vietnamese
        const [ plain, viet ] = await e.p.evaluate( ( base ) => Promise.all( [ 'manifest.webmanifest', 'manifest.vi.webmanifest' ].map( ( f ) => fetch( base + f ).then( ( r ) => r.json() ) ) ), base );
        t.ok( viet.start_url === plain.start_url + '&start=vi' && j( { ...viet, start_url: 0 } ) === j( { ...plain, start_url: 0 } ), 'the two manifests are the same but for the start', j( [ plain, viet ] ) );
        const a = await device( { apple: true } ), links = [];
        for ( const page of PAGES.slice( 0, 3 ) ) for ( const lang of [ 'vi', 'en' ] ) links.push( [ ( await a.open( page, { 'skull.settings': '{"lang":"' + lang + '"}' } ) ).manifest, ( await e.open( page, { 'skull.settings': '{"lang":"' + lang + '"}' } ) ).manifest ].join() );
        t.ok( j( links ) === j( [ 0, 1, 2 ].flatMap( () => [ 'manifest.vi.webmanifest,' + ( L.inSafari( t.page ) ? 'manifest.vi.webmanifest' : 'manifest.webmanifest' ), 'manifest.webmanifest,manifest.webmanifest' ] ) ), 'Safari finds the manifest of the page\'s language first; other browsers the one they had', j( links ) );
        const start = viet.start_url.replace( './', '' );
        s = await a.open( start, {} ); t.ok( inVietnamese( s ) && s.page === 'home' && s.kept?.lang === 'vi', 'such an icon opens the Study page in Vietnamese', j( s ) );
        s = await a.open( start, { 'skull.settings': '{"lang":"en"}' } ); t.ok( inEnglish( s ) && s.page === 'home', 'and in English once that was chosen there', j( s ) );
        s = await a.open( plain.start_url.replace( './', '' ), {} ); t.ok( inEnglish( s ) && s.page === 'home', 'the icon of a new reader opens it in English', j( s ) );

        // ---- a reader who has Vietnamese and changes to English
        s = await read( t.page ); t.ok( inVietnamese( s ), 'a device set to Vietnamese: the app is in Vietnamese', j( s ) ); await L.dismissHints( t.page ); await t.shot( 'vietnamese' );
        await L.setLanguage( t.page, 'en' ); await t.page.reload(); await L.waitReady( t.page );
        s = await read( t.page ); t.ok( inEnglish( s ) && s.kept?.lang === 'en', 'English chosen in the menu stays after a reload', j( s ) );
      } finally { for ( const c of ctxs ) await c.close().catch( () => {} ); }
    },
  },
  {
    id: 'looks', title: 'Light and dark: the look follows the device, a choice is kept', orientations: [ 'landscape' ], query: '?section=upper_limb',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      const look = () => p.evaluate( () => ( { theme: document.documentElement.dataset.theme, on: document.getElementById( 'mode-toggle' ).getAttribute( 'aria-checked' ), model: window.skullApp.viewer.theme, row: document.querySelector( '#theme-seg button[aria-pressed="true"]' )?.dataset.theme } ) );
      const is = ( l, theme, row ) => l.theme === theme && l.on === String( theme === 'dark' ) && l.model === theme && l.row === row;
      const device = async ( colorScheme ) => { await p.emulateMedia( { colorScheme } ); await p.waitForTimeout( 500 ); };
      await device( 'light' ); let l = await look(); t.ok( is( l, 'light', 'auto' ), 'a first visit follows the device: light', j( l ) );
      await device( 'dark' ); l = await look(); t.ok( is( l, 'dark', 'auto' ), 'the device goes dark, the app with it', j( l ) );
      await t.shot( 'dark' );
      await device( 'light' ); await tap( p, '#mode-toggle', 700 ); l = await look(); t.ok( is( l, 'dark', 'dark' ), 'the switch on the rail: dark, on a light device', j( l ) );
      await p.reload(); await L.waitReady( p ); l = await look(); t.ok( is( l, 'dark', 'dark' ), 'the choice is kept after a reload', j( l ) );
      await tap( p, '#btn-display', 600 ); await tap( p, '#theme-seg button[data-theme="auto"]', 600 ); l = await look(); t.ok( is( l, 'light', 'auto' ), 'Display: "Auto" follows the device again', j( l ) );
      await tap( p, '#theme-seg button[data-theme="light"]', 500 ); await device( 'dark' ); l = await look(); t.ok( is( l, 'light', 'light' ), 'Display: "Light" stays light on a dark device', j( l ) );
    },
  },
  {
    // person, 2026-12-22: "Add menu animations too and also on notes page but make sure its optimized and performant"
    id: 'menus', title: 'Menus grow out of their button and fade away, on the note page too, at no cost to the 3D view', orientations: [ 'landscape' ], query: '?section=upper_limb&select=clavicle_r',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p ); await p.waitForTimeout( 2500 );
      const cdp = L.inSafari( p ) ? null : await p.context().newCDPSession( p ); await cdp?.send( 'Performance.enable' ); // (Safari's engine does not count its layouts)
      const layouts = async () => cdp ? ( await cdp.send( 'Performance.getMetrics' ) ).metrics.find( ( m ) => m.name === 'LayoutCount' ).value : 0;
      const shown = ( sel ) => p.evaluate( ( s ) => { const e = document.querySelector( s ); return { hidden: e.hidden, display: getComputedStyle( e ).display }; }, sel );
      // ---- menus that are hidden and shown
      const fades = await p.evaluate( () => CSS.supports( 'transition-behavior', 'allow-discrete' ) );
      for ( const [ name, btn, menu ] of [ [ 'Display', '#btn-display', '#display-menu' ], [ 'the languages', '#btn-lang', '#lang-menu' ], [ 'the region picker', '#section-btn', '#section-list' ] ] ) {
        const a = await press( p, btn, menu ), l0 = await layouts(); await p.waitForTimeout( 220 ); const n = await layouts() - l0; await finish( p, menu );
        t.ok( cheap( a, 'animation:pop-in' ) && n <= 1, name + ': comes in by opacity and size alone, without laying the page out again', j( { a, layouts: n } ) );
        const at = await p.evaluate( ( s ) => document.querySelector( s ).style.getPropertyValue( '--pop-o' ), menu );
        t.ok( /^(0|100%) (0|100%)$/.test( at ), name + ': grows from the corner at its button (' + at + ')' );
        const b = await press( p, btn, menu );
        t.ok( b.hidden && ( fades ? b.display !== 'none' && cheap( b, 'transition:opacity' ) : b.display === 'none' ), name + ': closed for the page at once, fading on the screen', j( b ) );
        await finish( p, menu ); await p.waitForTimeout( 80 );
        t.ok( ( await shown( menu ) ).display === 'none', name + ': gone after the fade' );
      }
      // ---- the 3D view draws nothing for a menu
      const frames = ( open ) => p.evaluate( async ( open ) => { const v = window.skullApp.viewer, f0 = v.frameCount, b = document.getElementById( 'btn-display' ); if ( open ) { b.click(); setTimeout( () => b.click(), 500 ); } await new Promise( ( r ) => setTimeout( r, 1500 ) ); return v.frameCount - f0; }, open );
      const rest = await frames( false ), used = await frames( true );
      t.ok( used <= rest + 1, 'opening and closing a menu asks the 3D view for no frame (' + used + '; at rest ' + rest + ')' );
      // ---- the switch: its knob slides, every colour changes at once
      const sw = await p.evaluate( () => { document.getElementById( 'mode-toggle' ).click(); const all = document.getAnimations(), own = all.filter( ( x ) => x.effect?.target?.closest?.( '.mode-track' ) ); return { own: own.map( ( x ) => x.transitionProperty + ' ' + x.effect.getTiming().duration ), others: all.length - own.length }; } );
      t.ok( sw.own.length >= 3 && sw.own.every( ( x ) => /^(transform|opacity) (3[0-4]0|[12]\d\d|\d\d)$/.test( x ) ) && ! sw.others, 'the light and dark switch: the knob slides, all colours change in one frame', j( sw ) );
      await finish( p, '#mode-toggle' ); await click( p, '#mode-toggle' ); await finish( p, '#mode-toggle' );
      // ---- the note page: its menu is taken out of the page, a still copy fades
      const ghosts = () => p.evaluate( () => document.querySelectorAll( '.pop-out' ).length );
      await click( p, '#card-tab-notes' ); await p.waitForSelector( '#note-page-add', { state: 'visible' } );
      t.ok( cheap( await press( p, '#note-page-add', '#note-bg-menu' ), 'animation:pop-in' ), 'the new page menu comes in the same way' );
      await finish( p, '#note-bg-menu' );
      await p.locator( '.note-bg-row', { hasText: /kẻ dòng|lined/i } ).first().tap(); await p.waitForSelector( '#np-more', { state: 'visible' } ); await p.waitForTimeout( 1200 );
      const a = await press( p, '#np-more', '#np-menu' ); await finish( p, '#np-menu' );
      const out = await press( p, '#np-more', '.pop-out' );
      t.ok( cheap( a, 'animation:pop-in' ) && cheap( out, 'animation:pop-out' ), 'the note page\'s menu comes and goes the same way', j( { a, out } ) );
      t.ok( !! out && ! out.named && out.inert && out.taps === 'none', 'what fades away takes no tap and has no name', j( out ) );
      await finish( p, '.pop-out' ); for ( let i = 0; i < 6; i ++ ) await click( p, '#np-more' ); await p.waitForTimeout( 500 );
      const left = await p.evaluate( () => ( { menus: document.querySelectorAll( '.np-pop' ).length, open: document.getElementById( 'np-more' ).getAttribute( 'aria-expanded' ) } ) );
      t.ok( ! left.menus && left.open === 'false' && ! await ghosts(), 'six quick taps on its button leave nothing behind', j( left ) );
      await p.emulateMedia( { reducedMotion: 'reduce' } );
      const r = await press( p, '#np-more', '#np-menu' ); await click( p, '#np-more' );
      t.ok( !! r && ! r.moves.length && ! await ghosts(), 'with "reduce motion" on, a menu comes and goes at once', j( r ) );
    },
  },
  {
    id: 'rail', title: 'A note page beside the rail: every place on the rail leaves it, what was drawn stays', orientations: [ 'landscape' ], query: '?section=upper_limb&select=clavicle_r',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      const rail = () => p.evaluate( () => { const $ = ( id ) => document.getElementById( id ); return { at: [ 'rail-home', 'rail-model', 'my-notes-quick' ].filter( ( id ) => $( id ).getAttribute( 'aria-current' ) ).join(), display: $( 'btn-display' ).inert, lang: $( 'btn-lang' ).inert, page: document.documentElement.dataset.page }; } );
      const kept = async () => { const s = await L.notesStore( p ); return { strokes: s.blobs.filter( ( b ) => b.type === 'stroke' && ! b.deleted ).length, pages: s.pages.filter( ( x ) => ! x.deleted ).length, all: s.pages.length }; };
      const again = async () => { await p.waitForSelector( 'button.note-thumb', { state: 'visible' } ); await click( p, 'button.note-thumb' ); await waitPage( p, true ); await p.waitForTimeout( 1200 ); };
      await L.openCardTab( p, 'notes' ); await tap( p, '#note-page-add' ); await p.locator( '.note-bg-row', { hasText: /kẻ dòng|lined/i } ).first().tap(); await waitPage( p, true ); await p.waitForTimeout( 1500 );
      const g = await p.evaluate( () => { const r = ( s ) => document.querySelector( s ).getBoundingClientRect(), hit = ( s ) => { const q = r( s ), e = document.elementFromPoint( q.left + q.width / 2, q.top + q.height / 2 ); return !! e?.closest( s ); }, bar = document.getElementById( 'np-bar' );
        return { gap: Math.round( r( '#note-page' ).left - r( '#rail' ).right ), right: Math.round( innerWidth - r( '#note-page' ).right ), taps: [ '.np-back', '#np-more', '#rail-model', '#rail-home', '#mode-toggle' ].filter( ( s ) => ! hit( s ) ), cut: bar.scrollWidth > bar.clientWidth }; } );
      t.ok( g.gap === 0 && g.right === 0, 'the page stands between the rail and the window\'s edge', j( g ) );
      t.ok( ! g.taps.length && ! g.cut, 'its bar and the rail can be tapped, nothing is cut', j( g ) );
      let r = await rail();
      t.ok( r.at === 'my-notes-quick' && r.display && r.lang, 'the rail marks "Notes"; Display and the languages wait until the page is closed', j( r ) );
      const vp = p.viewportSize(), x0 = vp.width * 0.42, x1 = vp.width * 0.66, y0 = vp.height * 0.35, y1 = vp.height * 0.5;
      await L.fingerPath( p, L.line( x0, y0, x1, y1 ) ); await L.fingerPath( p, L.line( x0, y1, x1, y0 ) ); await p.waitForTimeout( 1500 );
      const drawn = await kept(); t.ok( drawn.strokes >= 2 && drawn.pages === 1, 'finger strokes are saved (' + drawn.strokes + ')', j( drawn ) );
      await tap( p, '#mode-toggle', 700 ); t.ok( await pageOpen( p ) && await p.evaluate( () => document.documentElement.dataset.theme ) === 'dark', 'the light and dark switch works beside the page' );
      await t.shot( 'note-page-dark' );
      // the page's own model follows the switch at once (its background stayed in the old look until it was turned), and the
      // names on it are white boxes like on the main model, in both looks (they were dark in the light one)
      // (what stands on the screen: the names are drawn over the 3D view's own canvas, js/pic_view.js)
      const pane = async () => {
        const q = await p.locator( '#np-full .np-full-canvas' ).boundingBox(), png = await p.screenshot( { clip: { x: q.x, y: q.y, width: q.width, height: q.height } } );
        return p.evaluate( async ( src ) => {
          const im = new Image(); im.src = 'data:image/png;base64,' + src; await im.decode();
          const c = document.createElement( 'canvas' ), W = c.width = im.width, H = c.height = im.height, x2 = c.getContext( '2d' ); x2.drawImage( im, 0, 0 );
          const d = x2.getImageData( 0, 0, W, H ).data, at = ( 3 * W + 3 ) * 4;
          let rows = 0; for ( let y = 0; y < H; y += 2 ) for ( let x = 0, run = 0; x < W; x ++ ) { const i = ( y * W + x ) * 4; run = d[ i ] === 255 && d[ i + 1 ] === 255 && d[ i + 2 ] === 255 ? run + 1 : 0; if ( run >= 12 ) { rows ++; break; } }
          return { rows, back: Math.round( ( d[ at ] + d[ at + 1 ] + d[ at + 2 ] ) / 3 ) };
        }, png.toString( 'base64' ) );
      };
      const mode = ( m ) => p.evaluate( async ( m ) => ( await import( './js/note_page.js' ) ).openPage().setMode( m ), m );
      await mode( 'split' ); await p.waitForTimeout( 3000 ); const nd = await pane(); await tap( p, '#mode-toggle', 1200 ); const nl = await pane();
      t.ok( nd.back < 90 && nl.back > 200, 'the model beside the page follows the light and dark switch (its background: ' + nd.back + ', ' + nl.back + ')' );
      t.ok( nd.rows >= 8 && nl.rows >= 8, 'the landmark names on it stand in white boxes in both looks (rows of pure white: ' + nd.rows + ', ' + nl.rows + ')' );
      await t.shot( 'note-page-names' ); await mode( 'off' ); await p.waitForTimeout( 600 );
      const left = await p.evaluate( () => [ window.skullApp.viewer.theme, document.documentElement.dataset.theme ] ); t.ok( left[ 0 ] === left[ 1 ], 'with it closed the main model is drawn for the page\'s look', left.join( ' ' ) );
      await tap( p, '#rail-model' ); await waitPage( p, false ); await p.waitForTimeout( 1000 ); r = await rail();
      t.ok( r.at === 'rail-model' && ! r.display && ! r.lang && r.page === 'model', '"Model" leaves the page for the model', j( r ) );
      await again(); await tap( p, '#rail-home' ); await waitPage( p, false ); await p.waitForTimeout( 1000 ); r = await rail();
      t.ok( r.at === 'rail-home' && r.page === 'home', '"Study" leaves the page for Home', j( r ) );
      await tap( p, '#rail-model' ); await again(); await tap( p, '#my-notes-quick' ); await waitPage( p, false ); await p.waitForTimeout( 1200 );
      t.ok( !! await L.visible( p, '#my-notes' ), '"Notes" leaves the page for the list of all notes' );
      await tap( p, '#my-notes-quick' ); await again(); await tap( p, '#btn-review' ); await waitPage( p, false ); await p.waitForTimeout( 1500 );
      t.ok( await p.evaluate( () => !! window.skullApp.review?.open ), '"Review" leaves the page for the review' );
      const end = await kept(); t.ok( end.strokes === drawn.strokes && end.pages === 1 && end.all === 1, 'after four ways out the page and its strokes are all there', j( { drawn, end } ) );
    },
  },
  {
    id: 'mynotes', title: '"My notes" stands in the card\'s place and gives it back', query: '?section=upper_limb&select=clavicle_r',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p ); await p.waitForTimeout( 800 );
      const state = () => p.evaluate( () => { const r = ( s ) => { const e = document.querySelector( s ); if ( ! e || ! e.getClientRects().length ) return null; const b = e.getBoundingClientRect(); return [ b.left, b.top, b.right, b.bottom ].map( Math.round ); };
        const hit = ( s ) => { const b = document.querySelector( s ).getBoundingClientRect(), h = document.elementFromPoint( ( b.left + b.right ) / 2, ( b.top + b.bottom ) / 2 ); return !! h?.closest( s ); }, c = document.getElementById( 'card' );
        return { my: r( '#my-notes' ), at: r( '#card' ), card: ! c.hidden && getComputedStyle( c ).visibility === 'visible', free: hit( '#views .reset' ) && hit( '#views .views-six' ), rail: r( '#rail' ), name: document.getElementById( 'card-name' ).textContent, review: ! document.getElementById( 'review-panel' ).hidden, H: innerHeight }; } );
      const same = ( a, b ) => !! a && !! b && a.every( ( v, i ) => Math.abs( v - b[ i ] ) <= 1 );
      const a = await state(); await tap( p, '#my-notes-quick' ); let b = await state();
      t.ok( b.my && ! b.card, 'it opens and the card is put away', j( b ) );
      t.ok( t.orient === 'landscape' ? same( b.my, a.at ) : b.my?.[ 0 ] === b.rail[ 2 ] && b.my[ 3 ] === b.H, 'it stands ' + ( t.orient === 'landscape' ? 'exactly in the card\'s place' : 'beside the rail, down to the bottom' ), j( { b, a } ) );
      t.ok( b.free, 'the view buttons and Reset are free of it', j( b ) );
      await t.shot( 'my-notes' );
      await p.keyboard.press( 'Escape' ); await p.waitForTimeout( 500 ); b = await state();
      t.ok( ! b.my && b.card && b.name === a.name && same( b.at, a.at ), 'Escape closes it and leaves the card as it was', j( b ) );
      await tap( p, '#my-notes-quick' ); await p.evaluate( () => window.skullApp.pickFromList( 'scapula_r' ) ); await p.waitForTimeout( 1200 ); b = await state();
      t.ok( ! b.my && b.card && b.name !== a.name, 'a part picked meanwhile shows its card', j( b ) );
      await tap( p, '#my-notes-quick' ); await tap( p, '#btn-review', 1200 ); b = await state();
      t.ok( ! b.my && b.review, 'the review opens in its place', j( b ) );
    },
  },
  {
    // (redesign, 2026-12-22: upright, the review's dashboard and My notes take the lower half of the screen; the top of the
    // head stood past the screen's edge behind the layer buttons)
    id: 'standwhole', title: 'A model that stood whole on the screen stands whole beside the review\'s dashboard and My notes, and goes back', query: '?section=mix-skull--bone-muscle',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      await p.waitForFunction( () => window.skullApp?.review?.runner && window.skullApp.viewer.treesReady, null, { timeout: 90000 } );
      const calm = async () => { await p.waitForTimeout( 700 ); await p.waitForFunction( () => ! window.skullApp.viewer.moving, null, { timeout: 60000 } ).catch( () => {} ); };
      // every part's points on the screen, against the model's free area
      const state = () => p.evaluate( () => {
        const v = window.skullApp.viewer, c = v.canvas.getBoundingClientRect(), ins = v.insets, q = v.poseNow(), P = v.camera.position.clone(); let l = 1e9, t = 1e9, r = - 1e9, b = - 1e9;
        v.camera.updateMatrixWorld();
        for ( const [ , x ] of v.parts ) { if ( ! x.mesh?.visible ) continue; const at = x.mesh.geometry.getAttribute( 'position' ); x.mesh.updateWorldMatrix( true, false );
          for ( let i = 0, n = Math.max( 1, Math.floor( at.count / 80 ) ); i < at.count; i += n ) { P.fromBufferAttribute( at, i ).applyMatrix4( x.mesh.matrixWorld ).project( v.camera ); const X = ( P.x + 1 ) / 2 * c.width, Y = ( 1 - P.y ) / 2 * c.height; l = Math.min( l, X ); r = Math.max( r, X ); t = Math.min( t, Y ); b = Math.max( b, Y ); } }
        return { box: [ l, t, r, b ].map( Math.round ), free: [ ins.left, ins.top, v.width - ins.right, v.height - ins.bottom ].map( Math.round ), pose: [ q.theta, q.phi, q.radius, ...q.target.toArray() ].map( ( x ) => + x.toFixed( 3 ) ) };
      } );
      const whole = ( s ) => s.box[ 0 ] >= s.free[ 0 ] - 2 && s.box[ 1 ] >= s.free[ 1 ] - 2 && s.box[ 2 ] <= s.free[ 2 ] + 2 && s.box[ 3 ] <= s.free[ 3 ] + 2;
      const back = ( a, b ) => a.pose.every( ( x, i ) => Math.abs( x - b.pose[ i ] ) < 0.004 );
      await calm(); const a = await state(); let s;
      t.ok( whole( a ), 'the model opens whole', j( a ) );
      await tap( p, '#btn-review', 900 ); await calm(); s = await state();
      t.ok( whole( s ), 'the dashboard open: the whole model in the area left free', j( s ) );
      await t.shot( 'dashboard' );
      await p.evaluate( () => window.skullApp.review.begin() ); await calm(); await p.evaluate( () => window.skullApp.review.backToDash() ); await calm(); s = await state();
      t.ok( whole( s ), 'back from a round of questions: whole again', j( s ) );
      await L.closeReview( p ); await calm(); s = await state();
      t.ok( back( a, s ), 'the review closed: the view is the one before it', j( [ a, s ] ) );
      await tap( p, '#my-notes-quick', 900 ); await calm(); s = await state();
      t.ok( whole( s ), 'My notes open: the whole model in the area left free', j( s ) );
      await tap( p, '#my-notes-quick', 900 ); await calm(); s = await state();
      t.ok( back( a, s ), 'My notes closed: the view is the one before it', j( [ a, s ] ) );
      // come closer to something: the view is the student's own, no panel changes its distance
      await p.evaluate( () => { const v = window.skullApp.viewer, q = v.poseNow(); v.flyTo( { ...q, radius: q.radius * 0.5 }, 0 ); } ); await calm(); const near = await state();
      await tap( p, '#my-notes-quick', 900 ); await calm(); s = await state();
      t.ok( Math.abs( s.pose[ 2 ] - near.pose[ 2 ] ) < 0.004, 'a view come closer to keeps its distance beside My notes', j( [ near.pose, s.pose ] ) );
    },
  },
  {
    id: 'besidelist', title: 'Upright, the parts list open: what is picked from it stands beside it, also when its layer was off and when a layer is added', orientations: [ 'portrait' ], query: '?section=upper_limb&lang=vi',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      const calm = async () => { await p.waitForTimeout( 900 ); await p.waitForFunction( () => { const v = window.skullApp?.viewer, still = v?.level && ! v.moving && ! v._offT && ! v.tween && ! v._planJob && ! v._turn && ! v._ap?.anim; window.__still = still ? ( window.__still || 0 ) + 1 : 0; return window.__still >= 3; }, null, { timeout: 90000, polling: 200 } ); };
      const view = async ( layer ) => { await p.waitForFunction( ( l ) => window.skullApp?.section?.id?.includes( l ) && window.skullApp.viewer?.parts?.size > 0 && window.skullApp.viewer.level, layer, { timeout: 90000 } ); await L.waitReady( p ); await calm(); };
      // the picked part's points on the screen, and the open list's right edge
      const state = () => p.evaluate( () => {
        const v = window.skullApp.viewer, x = v.parts.get( v.selected ), P = v.camera.position.clone(), at = x?.mesh.geometry.getAttribute( 'position' ), d = document.getElementById( 'parts-drawer' ); let l = 1e9, r = - 1e9, n = 0, under = 0;
        if ( ! x ) return null;
        const edge = d.hidden ? 0 : d.getBoundingClientRect().right;
        v.camera.updateMatrixWorld(); x.mesh.updateWorldMatrix( true, false );
        for ( let i = 0, k = Math.max( 1, Math.floor( at.count / 400 ) ); i < at.count; i += k ) { P.fromBufferAttribute( at, i ).applyMatrix4( x.mesh.matrixWorld ).project( v.camera ); const X = ( P.x + 1 ) / 2 * v.width; l = Math.min( l, X ); r = Math.max( r, X ); n ++; if ( X < edge ) under ++; }
        return { id: v.selected, x: [ Math.round( l ), Math.round( r ) ], list: Math.round( edge ), under: Math.round( 100 * under / n ), off: Math.round( ( l + r ) / 2 - ( edge + v.width ) / 2 ), spread: v.apart.on };
      } );
      await L.setList( p, true );
      await p.locator( '#parts-search' ).fill( 'cơ nhị đầu cánh tay' ); await p.waitForTimeout( 900 );
      await p.locator( '#parts-other button' ).filter( { hasText: /^Cơ nhị đầu cánh tay/i } ).first().tap();
      await view( 'muscle' ); let s = await state(); await t.shot( 'found' );
      // (its middle at most 60 px off the middle of what the list leaves free: without the list counted it is about 160)
      t.ok( s?.id === 'muscle.biceps_brachii_r' && s.list > 0 && s.under === 0 && Math.abs( s.off ) < 60, 'a muscle found in a layer that was off stands in the middle of the area beside the open list', j( s ) );
      await p.evaluate( () => { const v = window.skullApp.viewer; if ( v.apart.on ) v.setApart( false, 0 ); } ); await calm();
      s = await state(); t.ok( s.under === 0 && Math.abs( s.off ) < 60, 'put back: still beside the list', j( s ) );
      await p.locator( '#layer-slot .layer-bar-chip' ).filter( { hasText: /^Thần kinh/i } ).tap();
      await view( 'nerve' ); const n = await state(); await t.shot( 'layer-added' );
      t.ok( n?.id === s.id && Math.abs( n.x[ 0 ] - s.x[ 0 ] ) <= 6 && Math.abs( n.x[ 1 ] - s.x[ 1 ] ) <= 6, 'the nerves added from the list: the muscle stays where it stood', j( [ s, n ] ) );
    },
  },
  {
    id: 'round', title: 'A round of questions fills the screen; leaving it goes back to where it was started', query: '?lang=vi',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      const calm = () => p.evaluate( async () => { const v = window.skullApp.viewer; let q = 0; const t0 = performance.now(); while ( q < 4 && performance.now() - t0 < 12000 ) { await new Promise( ( r ) => setTimeout( r, 90 ) ); q = v.tween || v.apartPending ? 0 : q + 1; } } );
      const state = () => p.evaluate( () => { const $ = ( id ) => document.getElementById( id ), vis = ( e ) => !! e && e.getClientRects().length > 0 && getComputedStyle( e ).visibility !== 'hidden', b = ( e ) => { const r = e.getBoundingClientRect(); return [ r.left, r.top, r.right, r.bottom ].map( Math.round ); }, f = $( 'review-stage' );
        return { round: document.body.classList.contains( 'rv-focus' ), page: $( 'review-panel' ).dataset.page || '', open: !! window.skullApp.review?.open, away: [ 'rail', 'topbar', 'parts-drawer', 'home', 'card' ].filter( ( id ) => vis( $( id ) ) ).join(), home: vis( $( 'home' ) ), card: vis( $( 'card' ) ), count: document.querySelector( '.rv-count' )?.textContent || '', apart: window.skullApp.viewer.apart.on,
          frame: vis( f ) ? b( f ) : null, views: b( $( 'views' ) ), exit: $( 'review-exit' )?.textContent || '', title: document.querySelector( '#review-panel .rv-title' )?.textContent || '', part: $( 'card-name' )?.textContent.trim() || '' }; } );
      await p.waitForFunction( () => window.skullApp?.review?.runner && document.querySelector( '#home-start:not([data-wait])' )?.offsetParent, null, { timeout: 60000 } );
      await tap( p, '#home-start', 1200 ); await calm(); let s = await state();
      t.ok( s.round && s.page === 'ask' && ! s.away, 'a question takes the whole screen: rail, list, Home and card are away', j( s ) );
      t.ok( !! s.frame && s.views[ 0 ] >= s.frame[ 0 ] && s.views[ 2 ] <= s.frame[ 2 ] && s.views[ 3 ] <= s.frame[ 3 ], 'the model has its own frame, the view buttons inside it', j( s ) );
      await t.shot( 'question' );
      await p.touchscreen.tap( ( s.frame[ 0 ] + s.frame[ 2 ] ) / 2, ( s.frame[ 1 ] + s.frame[ 3 ] ) / 2 ); await p.waitForTimeout( 700 ); s = await state();
      t.ok( s.round && ! s.card, 'a tap on the model gives nothing away: no card', j( s ) );
      if ( await L.visible( p, '#review-apart' ) ) {
        await tap( p, '#review-apart', 400 ); await p.waitForFunction( () => window.skullApp.viewer.apart.on, null, { timeout: 15000 } ).catch( () => {} ); await calm();
        t.ok( ( await state() ).apart, '"Spread apart" works in a question' );
      }
      const first = s.count;
      for ( let i = 0; i < 4 && ! await L.visible( p, '#review-panel .rv-next' ); i ++ ) { await L.answerStep( p, { x: s.frame[ 0 ], y: s.frame[ 1 ], width: s.frame[ 2 ] - s.frame[ 0 ], height: s.frame[ 3 ] - s.frame[ 1 ] } ); await p.waitForTimeout( 500 ); }
      const n = await p.evaluate( () => { const b = document.querySelector( '#review-panel .rv-next' ), r = b?.getBoundingClientRect(); return r && { bottom: Math.round( r.bottom ), H: innerHeight, says: document.querySelector( '.rv-verdict' )?.textContent }; } );
      t.ok( !! n && n.bottom <= n.H && !! n.says, 'the answer says right or wrong, "Next" is in view', j( n ) );
      await t.shot( 'answered' );
      await tap( p, '#review-panel .rv-next', 800 ); await calm(); s = await state();
      t.ok( s.round && s.count !== first && ! s.apart, 'the next question starts with every part in its place (' + s.count.trim() + ')', j( s ) );
      await tap( p, '#review-exit', 800 ); s = await state();
      t.ok( ! s.round && ! s.open && s.home, 'leaving goes back to Home, where it was started', j( s ) );
      await tap( p, '#rail-model' ); await p.evaluate( () => { const v = window.skullApp.viewer; window.skullApp.pickFromList( v.parts.has( 'mandible' ) ? 'mandible' : [ ...v.parts.keys() ][ 0 ] ); } ); await p.waitForTimeout( 1500 ); await calm();
      await p.locator( '#card-review-part' ).scrollIntoViewIfNeeded(); await tap( p, '#card-review-part', 1200 ); s = await state();
      t.ok( s.round && s.page === 'ask', '"Review this part" on a card opens its questions', j( s ) );
      const own = ( x ) => x.part && x.title && ! x.title.toLowerCase().includes( x.part.toLowerCase() );
      t.ok( own( s ), 'the part\'s own name, asked for in the round, is not written over its questions', j( [ s.part, s.title ] ) );
      await tap( p, '#review-exit', 900 ); s = await state(); t.ok( ! s.round && s.card, 'leaving goes back to that card', j( s ) );
      // a test asks once before it is given up
      await p.evaluate( () => window.skullApp.review.openPanel() ); await p.evaluate( () => { const a = window.skullApp; a.review.beginExam( 5, a.review.cardFocus() ); } ); await p.waitForTimeout( 900 ); s = await state();
      t.ok( s.round && own( s ), 'nor over a test of that part', j( [ s.part, s.title ] ) );
      await p.evaluate( () => window.skullApp.review.beginExam( 10 ) ); await p.waitForTimeout( 1200 );
      const exit = ( await state() ).exit; // (one question answered: which kind it is depends on the day)
      for ( let i = 0; i < 4 && ! await L.visible( p, '#review-panel .rv-next' ); i ++ ) { await L.answerStep( p, null ).catch( () => {} ); await p.waitForTimeout( 500 ); }
      await tap( p, '#review-exit', 300 ); s = await state(); t.ok( s.round && s.exit !== exit, 'leaving a running test asks once (' + s.exit.trim() + ')', j( s ) );
      await p.waitForTimeout( 4600 ); t.ok( ( await state() ).exit === exit, 'and stops asking after a few seconds' );
    },
  },
  {
    // (2026-12-23: the question's own line, half of it gone under the model's frame, on a phone after most answers)
    id: 'answered', title: 'After an answer no line of the question is cut in half; the answer and "Next" are in view', query: '?section=mix-lower_limb--bone-muscle&home=0&lang=vi',
    async run( t ) {
      const p = t.page, own = p.viewportSize();
      await L.dismissHints( p );
      for ( const [ w, h ] of t.orient === 'portrait' ? [ [ 390, 844 ], [ 375, 667 ], [ own.width, own.height ] ] : [ [ 844, 390 ], [ own.width, own.height ] ] ) {
        await p.setViewportSize( { width: w, height: h } ); await p.waitForTimeout( 900 );
        // one question of every sort, each answered (wrong where it can be: that says the most)
        const n = await p.evaluate( () => {
          const f = window.skullApp.review, sorts = new Map();
          for ( const q of f.engine.q.values() ) { const k = q.kind + ' ' + q.template; if ( ! sorts.has( k ) ) sorts.set( k, q ); }
          if ( ! f.open ) f.openPanel();
          f.beginExam( 1, null, { kind: 'quick', timed: false } );
          f.seq = new f.seq.constructor( f.runner, 'exam', [ ...sorts.values() ].map( ( q ) => ( { id: q.item, q } ) ), {} );
          f.showCurrent();
          return sorts.size;
        } );
        const bad = [];
        for ( let i = 0; i < n; i ++ ) {
          await p.waitForTimeout( 480 ); // (a new question takes no tap in its first 400 ms)
          const s = await p.evaluate( async () => {
            const $ = ( s ) => document.querySelector( '#review-panel ' + s ), box = $( '.rv-q' ), body = $( '.rv-body' );
            if ( $( '.rv-input' ) ) { $( '.rv-input' ).value = 'x'; $( '.rv-check' ).click(); } else if ( $( '.rv-multi' ) ) { $( '.rv-multi' ).children[ 0 ].click(); $( '.rv-check' ).click(); }
            else ( $( '.rv-dunno' ) || $( '.rv-option:nth-child(2)' ) || $( '.rv-option' ) ).click();
            await new Promise( ( ok ) => setTimeout( ok, 260 ) );
            const edge = body.getBoundingClientRect().top, cut = [];
            for ( const x of box.querySelectorAll( ':scope > p' ) ) { const g = document.createRange(); g.selectNodeContents( x ); for ( const l of g.getClientRects() ) if ( l.top < edge - 5 && l.bottom > edge + 5 ) cut.push( x.className + ' ' + Math.round( edge - l.top ) + ' px gone, ' + Math.round( l.bottom - edge ) + ' left' ); }
            const after = $( '.rv-after' ), said = ( after.querySelector( '.rv-latin' ) || after.children[ 1 ] || after.children[ 0 ] ).getBoundingClientRect(), foot = $( '.rv-foot' ).getBoundingClientRect(), next = $( '.rv-next' ).getBoundingClientRect();
            return { sort: box.dataset.kind, cut, hidden: said.bottom > foot.top + 1, next: next.top > 0 && next.bottom <= innerHeight + 1 };
          } );
          if ( s.cut.length || s.hidden || ! s.next ) bad.push( s );
          if ( ! i ) await t.shot( w + 'x' + h );
          await p.evaluate( () => document.querySelector( '#review-panel .rv-next' ).click() );
        }
        t.ok( n >= 8 && ! bad.length, w + 'x' + h + ': ' + n + ' sorts of question answered, no line of any cut in half, the answer over the foot, "Next" in view', j( bad.slice( 0, 4 ) ) );
        await p.evaluate( () => window.skullApp.review.close() ); await p.waitForTimeout( 400 );
      }
    },
  },
  {
    // (2026-12-23) A layer or region that is not in the page yet brings the page's next view, and there Notes, Review, the
    // card's sections and "Review this part" stood blank until the last file had come (8 s for the leg with its muscles on
    // the test machine). Here the notes' code, which the review waits for as well, is held back as long as the check wants.
    id: 'soon', title: 'Notes, Review and the card\'s sections stand there from the first moment, and a tap that comes too early is kept', query: '?section=lower_limb&select=femur_r&home=0&lang=vi',
    async run( t ) {
      { // the Home Screen hint stands over the spread's slider, which comes and goes (2026-12-23: it covered the slider)
        const p = t.page, tops = () => p.evaluate( () => { const r = ( id ) => { const e = document.getElementById( id ); return e && e.getClientRects().length ? e.getBoundingClientRect() : null; }; return { hint: r( 'install-hint' )?.bottom, slider: r( 'spread-amount' )?.top, views: r( 'views' )?.top }; } );
        await p.waitForSelector( '#install-hint', { state: 'visible', timeout: 15000 } ).catch( () => {} );
        const l = [ await tops() ]; for ( let i = 0; i < 2; i ++ ) { await tap( p, '#btn-apart', 1300 ); l.push( await tops() ); }
        t.ok( l.every( ( r, i ) => !! r.slider === ( i !== 1 ) && r.hint <= ( r.slider || r.views ) ), 'the Home Screen hint stands clear of the spread\'s slider, which comes and goes', j( l ) );
      }
      const early = async ( size, query, how = 'continue' ) => {
        let go; const gate = new Promise( ( ok ) => { go = ok; } );
        const { ctx, page } = await t.open( query, async ( p ) => { await noHint( p ); await p.route( '**/js/notes_ui.js*', async ( r ) => { await gate; await r[ how ]().catch( () => {} ); } ); }, size,
          async ( p ) => { await p.waitForFunction( () => document.getElementById( 'loading' )?.hidden, null, { timeout: 120000 } ); await p.waitForSelector( '#card', { state: 'visible', timeout: 30000 } ); await p.waitForTimeout( 3500 ); } );
        return { ctx, page, go };
      };
      // what stands on the rail and on the card, and where (a section: its chip, or its heading on a sheet in two columns)
      const seen = ( p ) => p.evaluate( () => {
        const at = ( e ) => { const r = e.getBoundingClientRect(); return e.getClientRects().length && getComputedStyle( e ).visibility !== 'hidden' ? [ r.left, r.width, r.height ].map( ( x ) => Math.round( x * 2 ) / 2 ) : null; }, rail = {}, card = {};
        for ( const b of document.querySelectorAll( '#rail > .rail-btn' ) ) { const w = at( b ); if ( w ) rail[ b.dataset.for || b.id ] = [ ...w, Math.round( b.getBoundingClientRect().top ) ].join(); }
        for ( const b of document.querySelectorAll( '#card-tabs > button, .card-side .sec-head' ) ) { const w = at( b ); if ( w ) card[ b.id ] = w.join(); }
        const part = document.getElementById( 'card-review-part' ), w = at( part ); if ( w ) card[ part.id ] = w.join();
        return { rail, card, busy: [ ...document.querySelectorAll( '[aria-busy="true"]' ) ].map( ( b ) => b.dataset.for || b.id ).join(), waits: !! at( document.querySelector( '#card-panel-notes .sec-wait' ) || document.createElement( 'i' ) ), open: !! window.skullApp.review?.open };
      } );
      for ( const size of t.orient === 'portrait' ? [ 'portrait', 'phone' ] : [ 'landscape' ] ) {
        const { ctx, page: p, go } = await early( size, '?section=lower_limb&select=femur_r&home=0&lang=vi' );
        const was = await seen( p ), secs = Object.keys( was.card ).filter( ( id ) => /-(landmarks|relations|notes)$/.test( id ) );
        t.ok( was.rail[ 'my-notes-quick' ] && was.rail[ 'btn-review' ] && secs.length >= 3 && was.card[ 'card-review-part' ], size + ': before they are ready, Notes and Review stand on the rail, three sections and "Review this part" on the card', j( was ) );
        await tap( p, '.rail-soon[data-for="my-notes-quick"]', 300 ); let s = await seen( p ); await t.shot( size + '-tapped', p );
        t.ok( s.busy === 'my-notes-quick', size + ': "Notes" tapped too early shows that it was', j( s.busy ) );
        const m = await p.evaluate( () => { const v = window.skullApp.viewer, r = v.canvas.getBoundingClientRect(), n = v.insets; return [ r.left + n.left + 24, ( r.top + n.top + r.bottom - n.bottom ) / 2 ]; } );
        await p.touchscreen.tap( ...m ); await p.waitForTimeout( 400 ); s = await seen( p );
        t.ok( ! s.busy, size + ': a tap somewhere else lets go of it', j( s.busy ) );
        if ( await p.evaluate( () => document.getElementById( 'card' ).hidden ) ) { await p.evaluate( () => window.skullApp.pickFromList( 'femur_r' ) ); await p.waitForTimeout( 900 ); }
        await L.openCardTab( p, 'notes' ); s = await seen( p );
        t.ok( s.waits, size + ': the card\'s Notes opened too early waits in its place' ); await t.shot( size + '-section-waits', p );
        await tap( p, '.rail-soon[data-for="btn-review"]', 300 ); go();
        const came = await p.waitForFunction( () => window.skullApp.review?.open, null, { timeout: 60000 } ).then( () => true, () => false ); await p.waitForTimeout( 900 );
        t.ok( came, size + ': "Review", tapped too early, opens when it is ready' );
        await L.closeReview( p ); await p.waitForTimeout( 700 ); s = await seen( p );
        const moved = Object.entries( was.rail ).filter( ( [ id, at ] ) => s.rail[ id ] !== at ).concat( Object.entries( was.card ).filter( ( [ id, at ] ) => s.card[ id ] !== at ) );
        t.ok( ! moved.length && ! await p.evaluate( () => document.querySelector( '.rail-soon' ) ), size + ': the real buttons stand exactly where their stand-ins stood', j( [ moved, s ] ) );
        t.ok( ! s.waits && await L.visible( p, '#card-panel-notes textarea' ), size + ': the waiting section is filled in', j( s ) );
        t.ok( ! p.problems.length, size + ': no errors', p.problems.slice( 0, 5 ).join( ' | ' ) );
        await ctx.close();
      }
      { const { ctx, page: p, go } = await early( t.orient, '?section=lower_limb&select=femur_r&home=0&lang=en' );
        await p.locator( '#card-review-part' ).scrollIntoViewIfNeeded(); await tap( p, '#card-review-part', 300 ); const s = await seen( p ); go();
        const round = await p.waitForFunction( () => window.skullApp.review?.seq && document.body.classList.contains( 'rv-focus' ), null, { timeout: 60000 } ).then( () => true, () => false );
        t.ok( s.busy === 'card-review-part' && round, '"Review this part" tapped too early starts the part\'s questions when they are there', j( [ s.busy, round ] ) ); await t.shot( 'round', p ); await ctx.close(); }
      if ( t.orient === 'landscape' ) { // the notes do not come at all: their places go, the review is there without them
        const { ctx, page: p, go } = await early( t.orient, '?section=lower_limb&select=femur_r&home=0&lang=vi', 'abort' ); go();
        await p.waitForSelector( '#btn-review', { state: 'visible', timeout: 60000 } ); await p.waitForTimeout( 500 ); const s = await seen( p );
        t.ok( ! s.rail[ 'my-notes-quick' ] && ! Object.keys( s.card ).some( ( id ) => /notes/.test( id ) ) && s.rail[ 'btn-review' ] && s.card[ 'card-review-part' ], 'without the notes their places are gone, the review is there', j( s ) ); await ctx.close(); }
    },
  },
  {
    id: 'musclecard', title: 'A muscle\'s card: Play in reach at once, the facts in a table that says no label twice', query: '?section=mix-lower_limb--muscle-ligament&select=muscle.gluteus_maximus_r&lang=vi',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p ); await p.waitForSelector( '#motion-play', { state: 'visible', timeout: 30000 } ); await p.waitForTimeout( 1500 );
      const play = () => p.evaluate( () => { const b = document.getElementById( 'motion-play' ), r = b.getBoundingClientRect(), hit = document.elementFromPoint( r.left + r.width / 2, r.top + r.height / 2 );
        return { seen: b.contains( hit ), at: [ r.left, r.top, r.right, r.bottom ].map( Math.round ), w: r.width, says: b.innerText.trim(), more: ! document.querySelector( '.motion-more' ).hidden, t: + document.getElementById( 'motion-range' ).value }; } );
      const table = () => p.evaluate( () => [ ...document.querySelectorAll( '#card .fact-table .fact-row' ) ].map( ( r ) => [ r.querySelector( 'dt' ).textContent, r.querySelector( 'dd' ).innerText ] ) );
      const rest = await play();
      t.ok( rest.seen && ! rest.more, 'Play stands on the card without scrolling; its switches wait', j( rest ) );
      // the section names have room beside them (coordinator, 2026-12-22: "the words nearly touch the edges"), all in one row
      const room = () => p.evaluate( () => { const l = [ ...document.querySelectorAll( '#card-tabs [role="tab"]' ) ].filter( ( b ) => b.getClientRects().length ).map( ( b ) => { const g = document.createRange(); g.selectNodeContents( b.firstChild ); const w = g.getBoundingClientRect(), r = b.getBoundingClientRect(); return { word: g.toString().trim(), left: w.left - r.left, right: r.right - w.right, top: r.top }; } );
        return { n: l.length, least: Math.min( ...l.flatMap( ( x ) => [ x.left, x.right ] ) ), rows: new Set( l.map( ( x ) => Math.round( x.top ) ) ).size, l }; } );
      await t.shot( 'muscle-card' );
      await tap( p, '#motion-play', 1200 ); const on = await play();
      t.ok( on.says !== rest.says && on.more && Math.abs( on.w - rest.w ) < 0.6, 'playing: the button says "Pause" at the same width, the switches are there', j( { rest, on } ) );
      const moved = await p.waitForFunction( () => + document.getElementById( 'motion-range' ).value > 0.02, null, { timeout: 15000 } ).then( () => true, () => false );
      t.ok( moved, 'the slider goes with the movement' );
      await tap( p, '#motion-play', 500 ); const off = await play();
      t.ok( off.says === rest.says && off.more, 'a second tap stops it; the switches stay', j( off ) );
      for ( const lang of [ 'vi', 'en' ] ) {
        if ( lang === 'en' ) await L.setLanguage( p, 'en' );
        const r = await room(); t.ok( ! r.n || ( r.least >= 8 && r.rows === 1 ), lang + ': ' + ( r.n ? 'at least 8 px beside each section name, all in one row (' + r.least.toFixed( 1 ) + ' px)' : 'a sheet in two columns has headings, no section buttons' ), j( r ) );
        for ( const [ id, least ] of [ [ 'muscle.gluteus_maximus_r', 5 ], [ 'lig.iliofemoral_r', 2 ] ] ) {
          await p.evaluate( ( id ) => window.skullApp.pickFromList( id ), id ); await p.waitForTimeout( 1200 );
          const rows = await table();
          t.ok( rows.length >= least && rows.every( ( [ k, v ] ) => k && v && ! v.toLowerCase().startsWith( k.toLowerCase() + ':' ) && v[ 0 ] === v[ 0 ].toUpperCase() ), lang + ', ' + id + ': each fact under its label, the label not said again', j( rows ) );
        }
      }
    },
  },
  {
    // the iPad is the main device; a phone gets the same app: the rail as a bar at the foot, the layers behind one button
    id: 'phone', title: 'A phone, upright and on its side: list, card, layers, look, language, turning it', orientations: [ 'portrait' ], query: '?section=upper_limb',
    async run( t ) {
      for ( const [ size, lang ] of [ [ 'phone', 'vi' ], [ 'phone_side', 'en' ] ] ) {
        const { ctx, page: p } = await t.open( '?section=upper_limb&lang=' + lang, noHint, size ), up = size === 'phone', w = lang + ', ' + ( up ? 'upright' : 'on its side' ) + ': ';
        const state = () => p.evaluate( () => ( { list: ! document.getElementById( 'parts-drawer' ).hidden, card: ! document.getElementById( 'card' ).hidden, sel: window.skullApp.viewer.selected, on: document.querySelectorAll( '#layer-bar .layer-bar-chip.on' ).length, badge: document.getElementById( 'layers-on' )?.textContent.trim(), theme: document.documentElement.dataset.theme, lang: document.documentElement.lang } ) );
        const box = ( s ) => p.evaluate( ( s ) => { const r = document.querySelector( s ).getBoundingClientRect(); return [ r.left, r.top, r.right, r.bottom ].map( Math.round ); }, s );
        const vp = p.viewportSize(), r = await box( '#rail' );
        t.ok( up ? r[ 1 ] > vp.height / 2 && r[ 2 ] === vp.width : r[ 0 ] === 0 && r[ 3 ] === vp.height && r[ 2 ] < 80, w + 'the rail is ' + ( up ? 'a bar at the foot' : 'a column at the left' ), j( r ) );
        await tap( p, '#parts-tab' ); let s = await state(); t.ok( s.list, w + 'the list opens', j( s ) );
        const row = p.locator( '#parts-tree .tr:visible', { hasText: lang === 'vi' ? 'Xương đòn' : 'Clavicle' } );
        if ( ! await row.count() ) await p.locator( '#parts-tree .tr:visible' ).first().tap(); await p.waitForTimeout( 900 );
        await t.shot( size + '-list', p );
        await row.first().tap(); await p.waitForTimeout( 1500 ); s = await state(); t.ok( ! s.list && s.card && /clavicle/.test( s.sel || '' ), w + 'a part picked there closes the list and shows its card', j( s ) );
        const c = await box( '#card' ); t.ok( up ? c[ 0 ] === 0 && c[ 2 ] === vp.width && c[ 3 ] === r[ 1 ] : c[ 2 ] === vp.width && c[ 1 ] === 0 && c[ 0 ] > r[ 2 ] + 200, w + 'the card is ' + ( up ? 'a sheet above the bar' : 'at the side, the model between it and the rail' ), j( { c, r } ) );
        await t.shot( size + '-card', p );
        await tap( p, '#btn-layers', 500 ); await p.locator( '#layer-pop .layer-bar-chip:not(.on)' ).first().tap(); await p.waitForTimeout( 1500 ); await L.waitReady( p ); await p.waitForTimeout( 1500 ); s = await state();
        t.ok( s.on === 2 && s.badge === '2' && /clavicle/.test( s.sel || '' ), w + 'a layer turned on in the layers menu: counted on its button, the part stays chosen', j( s ) );
        // (the layer was not in the page: it came with the page's next view, and there the menu is closed. A tap on the model
        // beside the open menu closes it and picks nothing, whatever lies under the finger)
        if ( ! await L.visible( p, '#layer-pop' ) ) await tap( p, '#btn-layers', 500 );
        const m = await box( '#layer-pop' ), at = m[ 0 ] - ( up ? 0 : r[ 2 ] ) > 60 ? [ m[ 0 ] - 30, m[ 1 ] + 90 ] : [ m[ 0 ] + 50, m[ 3 ] + 30 ];
        const under = await p.evaluate( ( [ x, y ] ) => document.elementFromPoint( x, y )?.tagName, at );
        await p.touchscreen.tap( ...at ); await p.waitForTimeout( 500 ); s = await state();
        t.ok( m[ 3 ] > 0 && under === 'CANVAS' && ! await L.visible( p, '#layer-pop' ) && /clavicle/.test( s.sel || '' ) && s.on === 2, w + 'a tap on the model beside the layers menu closes it, and does nothing else', j( { m, at, under, s } ) );
        const theme = s.theme; if ( up ) await tap( p, '#btn-display', 500 ); await tap( p, '#mode-toggle', 700 ); s = await state(); t.ok( s.theme !== theme, w + 'the light and dark switch works', j( s ) );
        if ( up ) await tap( p, '#btn-display', 500 );
        await L.setLanguage( p, lang === 'vi' ? 'en' : 'vi' ); s = await state(); t.ok( s.lang !== lang && /clavicle/.test( s.sel || '' ), w + 'the language changes, the part stays chosen', j( s ) );
        if ( up ) await tap( p, '#btn-display', 500 );
        await p.setViewportSize( { width: vp.height, height: vp.width } ); await p.waitForTimeout( 1500 ); s = await state(); const r2 = await box( '#rail' ), c2 = await box( '#card' );
        t.ok( s.card && /clavicle/.test( s.sel || '' ) && ( up ? r2[ 2 ] < 80 && c2[ 2 ] === vp.height : r2[ 1 ] > vp.width / 2 && c2[ 0 ] === 0 ), w + 'turned: rail and card take their other places, the part stays chosen', j( { r2, c2, s } ) );
        await t.shot( size + '-turned', p );
        // a row of a layer that is off opens another page view: the list closes for it as well, and keeps its search text
        await p.setViewportSize( vp ); await p.waitForTimeout( 900 ); await tap( p, '#parts-tab' ); await p.locator( '#parts-search' ).fill( s.lang === 'vi' ? 'thần kinh giữa' : 'median nerve' ); await p.waitForTimeout( 1100 );
        await p.locator( '#parts-other button:visible' ).first().tap(); await p.waitForFunction( () => /median/.test( window.skullApp?.viewer?.selected || '' ), null, { timeout: 60000 } ); await L.waitReady( p ); await p.waitForTimeout( 1200 ); s = await state();
        t.ok( ! s.list && s.card && /median|giữa/i.test( await p.evaluate( () => document.getElementById( 'parts-search' ).value ) ), w + 'a nerve found in a layer that was off: the list closes, the nerve and its card are in view', j( s ) );
        await t.shot( size + '-found', p );
        t.ok( ! p.problems.length, w + 'no errors', p.problems.slice( 0, 5 ).join( ' | ' ) );
        await ctx.close();
      }
      { // the bar at the foot, when it was solid, cost the 3D picture as high a strip at its top in a browser that puts the
        // page together without a graphics card (this one): the arm was cut in a straight line under the buttons
        const { ctx, page: p } = await t.open( '?section=upper_limb&select=humerus_r&home=0&lang=vi&bg=light', noHint, 'phone' ); await p.waitForTimeout( 1500 );
        const rows = await p.evaluate( async ( s ) => {
          const im = new Image(); im.src = 'data:image/png;base64,' + s; await im.decode();
          const c = document.createElement( 'canvas' ); c.width = im.width; c.height = im.height; const g = c.getContext( '2d' ); g.drawImage( im, 0, 0 );
          const bar = Math.round( document.getElementById( 'rail' ).getBoundingClientRect().height ), out = { bar, rows: [] };
          for ( let y = bar - 6; y < bar + 6; y ++ ) { const d = g.getImageData( 0, y, im.width, 1 ).data; let n = 0; for ( let x = 0; x < im.width; x ++ ) { const [ r, gr, b ] = d.slice( 4 * x, 4 * x + 3 ); if ( Math.max( r, gr, b ) - Math.min( r, gr, b ) > 34 && document.elementFromPoint( x, y )?.id === 'view' ) n ++; } out.rows.push( n ); }
          return out;
        }, await L.shot( p ) );
        t.ok( rows.rows[ 6 ] > 20 && rows.rows[ 5 ] > 20, 'phone: the model goes on up to the edge of the picture, it is not cut in a straight line as high as the bar', j( rows ) );
        await t.shot( 'phone-top', p ); await ctx.close();
      }
      // the install hint of a browser tab stands whole on the screen; beside a card there is no room for it (its first line
      // stood past the top edge): it waits until the card closes
      for ( const size of [ 'phone', 'phone_side' ] ) {
        const { ctx, page: p } = await t.open( '?section=upper_limb&home=0&lang=vi', null, size ), seen = {};
        const hint = () => p.evaluate( () => { const e = document.getElementById( 'install-hint' ); if ( ! e || ! e.getClientRects().length ) return 'away'; const r = e.getBoundingClientRect(); return r.top >= 0 && r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight ? 'whole' : 'cut ' + [ r.left, r.top, r.right, r.bottom ].map( Math.round ); } );
        await p.waitForSelector( '#install-hint', { timeout: 20000 } ).catch( () => {} ); await p.waitForTimeout( 400 ); seen.model = await hint();
        await p.evaluate( () => window.skullApp.pickFromList( 'clavicle_r' ) ); await p.waitForTimeout( 1200 ); seen.card = await hint();
        await p.evaluate( () => document.getElementById( 'card-close' ).click() ); await p.waitForTimeout( 500 ); seen.closed = await hint();
        await p.evaluate( () => document.getElementById( 'rail-home' ).click() ); await p.waitForTimeout( 600 ); seen.study = await hint();
        t.ok( seen.model === 'whole' && seen.card === 'away' && seen.closed === 'whole' && seen.study === 'whole', size + ': the install hint is whole on the model and on the Study page, and waits beside a card', j( seen ) );
        await ctx.close();
      }
    },
  },
  {
    // person, 2026-12-22: "make sure the text fit into its container, no overlap, and any highlight of the container
    // should be the correct size ... Just make sure the words in English and in Vietnamese fit". What is not a fault:
    // the part's name in the note page's bar may end in "…" (person, 2026-12-17), a row of chips may scroll sideways.
    id: 'fit', title: 'Every label fits its box in Vietnamese and in English, nothing overlaps, highlights sit right', query: '?section=upper_limb',
    async run( t ) {
      const sizes = t.orient === 'landscape' ? [ 'landscape', 'phone_side' ] : [ 'portrait', 'phone' ], lines = {}; let screens = 0;
      for ( const size of sizes ) for ( const lang of [ 'vi', 'en' ] ) {
        const found = [], counts = lines[ size + lang ] = {};
        const setup = async ( p ) => { await noHint( p ); await p.emulateMedia( { reducedMotion: 'reduce' } ); };
        const scan = async ( p, name ) => { screens ++; await p.waitForTimeout( 350 );
          await p.evaluate( () => { const v = window.skullApp?.viewer; if ( v?.renderNow && document.documentElement.dataset.page !== 'home' ) try { v.renderNow(); } catch ( e ) { /* no 3D */ } } );
          const a = await p.evaluate( fitAudit ); counts[ name ] = a.count;
          for ( const i of a.issues ) if ( i.kind !== 'hscroll' && ! ( i.kind === 'ellipsis' && /np-bar|np-place/.test( i.key ) ) ) found.push( name + ': ' + i.kind + ' "' + i.text + '" ' + i.key + ( i.with ? ' ~ ' + i.with : '' ) + ( i.px ? ' (' + i.px + ' px)' : '' ) );
          if ( a.pageWide ) found.push( name + ': the page is ' + a.pageWide + ' px wide' ); };
        const { ctx: c0, page: h } = await t.open( '?lang=' + lang, setup, size ); await scan( h, 'home' ); await c0.close();
        const { ctx, page: p } = await t.open( '?section=upper_limb&select=clavicle_r&lang=' + lang, setup, size );
        const go = async ( name, fn ) => { try { await fn(); await scan( p, name ); } catch ( e ) { found.push( name + ': could not get there (' + String( e.message ).split( '\n' )[ 0 ].slice( 0, 120 ) + ')' ); } };
        await scan( p, 'card' );
        for ( const x of [ 'landmarks', 'relations', 'notes' ] ) await go( 'card ' + x, () => click( p, '#card-tab-' + x ) );
        // (the message that a newer version is live: its words and its buttons on one line each, on a phone too)
        await go( 'new version', async () => { await p.waitForFunction( () => !! window.skullApp.update ); await L.newVersion( p );
          const n = await p.$$eval( '#update-banner > *', ( es ) => es.map( ( e ) => { const r = document.createRange(); r.selectNodeContents( e ); return new Set( [ ...r.getClientRects() ].map( ( c ) => Math.round( c.top ) ) ).size; } ) );
          if ( n.length !== 3 || n.some( ( k ) => k !== 1 ) ) found.push( 'new version: the message, its button and its X take ' + n.join( ', ' ) + ' lines' ); } );
        // (it stays up through the menus, the list, My notes and the Study page: it may not lie over any of them)
        if ( await L.visible( p, '#card-fold' ) ) { await go( 'card folded', () => click( p, '#card-fold' ) ); await click( p, '#card-fold' ); }
        await go( 'display', () => click( p, '#btn-display' ) ); await p.keyboard.press( 'Escape' );
        if ( await L.visible( p, '#btn-lang' ) ) { await go( 'languages', () => click( p, '#btn-lang' ) ); await p.keyboard.press( 'Escape' ); }
        if ( await L.visible( p, '#btn-layers' ) ) { await go( 'layers', () => click( p, '#btn-layers' ) ); await p.keyboard.press( 'Escape' ); }
        await go( 'list', () => L.setList( p, true ) );
        await go( 'regions', async () => { await click( p, '#section-btn' ); await p.waitForTimeout( 500 );
          // (a region with many layers beside its name: the name keeps one line, the layers share two)
          const two = await p.$$eval( '#section-list .picker-name', ( es ) => es.filter( ( e ) => { const r = document.createRange(); r.selectNodeContents( e ); return new Set( [ ...r.getClientRects() ].map( ( c ) => Math.round( c.top ) ) ).size > 1; } ).map( ( e ) => e.textContent ) );
          for ( const n of two ) found.push( 'regions: "' + n + '" stands on two lines beside its layers' ); } ); await p.keyboard.press( 'Escape' );
        if ( size !== 'landscape' ) await L.setList( p, false ).catch( () => {} );
        await go( 'my notes', () => click( p, '#my-notes-quick' ) );
        await go( 'study, new version', async () => { await click( p, '#rail-home' ); await p.waitForTimeout( 500 );
          if ( ! await L.visible( p, '#update-banner' ) ) found.push( 'study: the message that a newer version is live is not there' ); } );
        await p.locator( '#update-banner .ub-x' ).tap().catch( () => {} ); await click( p, '#rail-model' ); await p.waitForTimeout( 500 );
        await go( 'review', async () => { await click( p, '#btn-review' ); await p.waitForTimeout( 900 ); } );
        for ( const i of [ 1, 2, 3 ] ) await go( 'review ' + ( i + 1 ), () => p.evaluate( ( i ) => document.querySelectorAll( '.dash-nav-btn' )[ i ].click(), i ) );
        await go( 'question', async () => { await p.evaluate( () => { document.querySelectorAll( '.dash-nav-btn' )[ 0 ].click(); document.getElementById( 'review-start' ).click(); } ); await p.waitForTimeout( 900 ); } );
        await go( 'answered', async () => { for ( let i = 0; i < 4 && ! await L.visible( p, '#review-panel .rv-next' ); i ++ ) { await L.answerStep( p, null ).catch( () => {} ); await p.waitForTimeout( 500 ); } } );
        await go( 'back on the card', async () => { await click( p, '#review-exit' ); await p.waitForTimeout( 400 ); await p.evaluate( () => { window.skullApp.review.close?.(); window.skullApp.pickFromList( 'clavicle_r' ); } ); await p.waitForTimeout( 1200 ); } );
        await go( 'new page', async () => { await click( p, '#card-tab-notes' ); await p.waitForTimeout( 400 ); await click( p, '#note-page-add' ); } );
        await go( 'note page', async () => { await p.evaluate( () => document.querySelectorAll( '.note-bg-row' )[ 3 ].click() ); await p.waitForSelector( '#np-more', { state: 'visible' } ); await p.waitForTimeout( 1000 ); } );
        await go( 'note page menu', () => click( p, '#np-more' ) );
        await t.shot( 'fit-' + size + '-' + lang, p );
        const once = [ ...new Set( found ) ];
        t.ok( ! once.length, size + ', ' + lang + ': every label fits, nothing overlaps', once.length + ' found: ' + once.slice( 0, 12 ).join( ' | ' ) );
        await ctx.close();
      }
      // a button's words take no more lines in Vietnamese than in English (names of parts are as long as they are)
      const more = new Set(), NAMES = /step-next|\.tr\b|names|rv-option|home-last|card-name|rel-|lm-|note-thumb|crumb|h[1-4]|legend/;
      for ( const size of sizes ) for ( const name in lines[ size + 'vi' ] ) for ( const [ k, a ] of Object.entries( lines[ size + 'vi' ][ name ] ) ) { const b = lines[ size + 'en' ][ name ]?.[ k ]; if ( b && b.n === 1 && a.n > 1 && ! NAMES.test( k ) ) more.add( size + ' ' + name + ': "' + a.text + '" ' + a.n + ' lines, "' + b.text + '" 1' ); }
      t.ok( ! more.size, 'no button is on two lines in Vietnamese where English has one (' + screens + ' screens)', [ ...more ].slice( 0, 10 ).join( ' | ' ) );
    },
  },
];
