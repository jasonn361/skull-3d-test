// Helpers for the iPad release tests: a static server for the site, an iPad-sized touch browser,
// finger gestures, picture checks done inside the browser (no image library needed) and the
// notes store read straight from the page's IndexedDB.
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire( import.meta.url );
export function loadPlaywright() {
  for ( const name of [ 'playwright', '@playwright/test', 'playwright-core' ] ) {
    try { return require( name ); } catch ( e ) { /* next */ }
  }
  throw new Error( 'Playwright is not installed. Run: npm install (in tests/ipad) and npx playwright install chromium' );
}

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.webmanifest': 'application/manifest+json',
  '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.svg': 'image/svg+xml', '.webp': 'image/webp', '.wasm': 'application/wasm', '.txt': 'text/plain; charset=utf-8', '.ico': 'image/x-icon',
  '.woff2': 'font/woff2', '.ktx2': 'application/octet-stream' };

// Serves `root` on a free port of 127.0.0.1. Returns { url, close }.
export function serve( root ) {
  root = path.resolve( root );
  const server = http.createServer( ( req, res ) => {
    let p = decodeURIComponent( new URL( req.url, 'http://x' ).pathname );
    if ( p.endsWith( '/' ) ) p += 'index.html';
    const file = path.join( root, p );
    if ( ! file.startsWith( root ) ) { res.writeHead( 403 ); res.end(); return; }
    fs.stat( file, ( err, st ) => {
      if ( err || ! st.isFile() ) { res.writeHead( 404 ); res.end( 'not found' ); return; }
      res.writeHead( 200, { 'Content-Type': TYPES[ path.extname( file ).toLowerCase() ] || 'application/octet-stream', 'Content-Length': st.size, 'Cache-Control': 'no-store' } );
      fs.createReadStream( file ).pipe( res );
    } );
  } );
  return new Promise( ( resolve ) => server.listen( 0, '127.0.0.1', () => resolve( { url: 'http://127.0.0.1:' + server.address().port + '/', close: () => new Promise( ( r ) => server.close( r ) ) } ) ) );
}

export const IPAD_UA = 'Mozilla/5.0 (iPad; CPU OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1';
export const ORIENTATIONS = { portrait: { width: 810, height: 1080 }, landscape: { width: 1080, height: 810 }, phone: { width: 390, height: 844 }, phone_side: { width: 844, height: 390 } };
// GPU-less machines (the cloud) draw WebGL with SwiftShader; a real GPU can be used with --gpu
export const launchArgs = ( gpu ) => gpu ? [] : [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ];
// the browser of the tests: Chrome's engine, or 'webkit', the engine of Safari and of every iPad (tests/ipad/webkit.sh fetches Playwright's
// own build of it; WEBKIT names its pw_run.sh when it lies somewhere else)
export function launch( name = 'chromium', gpu = false ) {
  const pw = loadPlaywright(), own = process.env.WEBKIT || path.join( os.homedir(), '.cache', 'ipad-webkit', 'pw_run.sh' );
  if ( name !== 'webkit' ) return pw.chromium.launch( { args: launchArgs( gpu ) } );
  // (Chrome's engine asks the machine for its way out to the web, this one is told: for --url with the live app)
  const way = process.env.HTTPS_PROXY || process.env.https_proxy;
  return pw.webkit.launch( { ...( fs.existsSync( own ) ? { executablePath: own } : {} ), ...( way ? { proxy: { server: way, bypass: '127.0.0.1,localhost' } } : {} ) } );
}

const IGNORED_CONSOLE = [ /GL Driver Message/i, /GPU stall/i, /WebGL.*performance/i, /Automatic fallback to software WebGL/i ];

// A fresh iPad tab (own storage) on the app. Collects page errors, console errors and failed requests.
// setup(page): run before the page opens (a check's network rules: the "flaky" check's simulated 503s).
// wait(page): what counts as open (waitReady: everything is there; the "soon" check looks before that).
// The cloud browser takes larger shaders than a tablet does. A program that asks for more uniform vectors than an iPad has
// fails in every check as it fails there, and the page's own report of it fails the check. (2026-12-22: the whole body
// with every layer had lost its outlines, tendons and smooth shading on an iPad while every check passed.)
const IPAD_UNIFORM_VECTORS = 1024;
function shadersAsOnIpad( most ) {
  const P = window.WebGL2RenderingContext && window.WebGL2RenderingContext.prototype;
  if ( ! P ) return;
  const get = P.getProgramParameter;
  P.getProgramParameter = function ( program, what ) {
    const out = get.call( this, program, what );
    if ( what !== this.LINK_STATUS || ! out ) return out;
    let n = 0;
    for ( let i = 0, all = get.call( this, program, this.ACTIVE_UNIFORMS ); i < all; i ++ ) {
      const u = this.getActiveUniform( program, i );
      n += u.size * ( u.type === this.FLOAT_MAT4 ? 4 : u.type === this.FLOAT_MAT3 ? 3 : 1 );
    }
    return n <= most;
  };
}

// An iPad that has never seen the app: nothing of it is in its storage (the app opens in English there: js/page_lang.js,
// the check `firstlang`).
export async function newIpad( browser, orient ) {
  const ctx = await browser.newContext( { viewport: ORIENTATIONS[ orient ], hasTouch: true, isMobile: true, deviceScaleFactor: 1, userAgent: IPAD_UA, locale: 'vi-VN' } );
  await ctx.addInitScript( shadersAsOnIpad, IPAD_UNIFORM_VECTORS );
  // (Playwright's WebKit takes touches but says that there is no touch screen; an iPad says five fingers)
  if ( browser.browserType().name() === 'webkit' ) await ctx.addInitScript( () => Object.defineProperty( Navigator.prototype, 'maxTouchPoints', { get: () => 5, configurable: true } ) );
  // (WebKit never says what draws; here it is the processor. Told so, the app does as in a Chrome that draws in software: it
  // does not time its own drawing once it is at rest, js/selftime.js, where the checks look that nothing is drawn)
  if ( browser.browserType().name() === 'webkit' ) await ctx.addInitScript( () => {
    const P = window.WebGL2RenderingContext?.prototype, get = P?.getParameter, UNMASKED_RENDERER = 0x9246;
    if ( P ) P.getParameter = function ( what ) { return what === UNMASKED_RENDERER ? 'software (WebKit in the cloud)' : get.call( this, what ); };
  } );
  return ctx;
}

// The app on an iPad set to Vietnamese, the language the checks read the screen in (lang=en in a query: that visit in
// English).
export async function openApp( browser, base, query, orient, setup, wait = waitReady ) {
  const ctx = await newIpad( browser, orient );
  await ctx.addInitScript( () => { try { if ( ! localStorage.getItem( 'skull.settings' ) ) localStorage.setItem( 'skull.settings', '{"lang":"vi"}' ); } catch ( e ) { /* no storage */ } } );
  const page = await ctx.newPage();
  if ( setup ) await setup( page );
  page.problems = [];
  // (the browser drops its own fade between two pages, css @view-transition, when the new one stood there first: no fault)
  // (WebKit reports what was still loading when the page is left, here for the next view, as failed: no fault either)
  const left = ( text ) => inSafari( page ) && /due to access control checks|Load request cancelled/.test( text );
  page.on( 'pageerror', ( e ) => { if ( ! /^Transition was (aborted|skipped)/.test( e.message ) && ! left( e.message ) ) page.problems.push( 'page error: ' + e.message ); } );
  page.on( 'console', ( m ) => { if ( m.type() === 'error' && ! left( m.text() ) && ! IGNORED_CONSOLE.some( ( r ) => r.test( m.text() ) ) ) page.problems.push( 'console error: ' + m.text().slice( 0, 300 ) ); } );
  page.on( 'response', ( r ) => { if ( r.url().startsWith( base ) && r.status() >= 400 ) page.problems.push( 'HTTP ' + r.status() + ' ' + r.url().slice( base.length ) ); } );
  page.on( 'requestfailed', ( r ) => { if ( r.url().startsWith( base ) && ! left( r.failure()?.errorText || '' ) ) page.problems.push( 'request failed: ' + r.url().slice( base.length ) + ' ' + ( r.failure()?.errorText || '' ) ); } );
  await page.goto( base + ( query || '' ) );
  await wait( page );
  return { ctx, page };
}

// (setup of a check) a device with little memory, as an iPad: the page then keeps no more than a million fine triangles (js/main.js smallMemory). Chrome
// says how much there is, Safari does not
export const smallMemory = ( page ) => page.addInitScript( () => { if ( 'deviceMemory' in Navigator.prototype ) Object.defineProperty( Navigator.prototype, 'deviceMemory', { get: () => 4, configurable: true } ); } );

export async function waitReady( page ) {
  await page.waitForFunction( () => { const l = document.getElementById( 'loading' ); return l && l.hidden; }, null, { timeout: 120000 } );
  await page.waitForFunction( () => ! window.__skull || ! window.__skull.failed, null, { timeout: 5000 } ).catch( () => {} );
  // features (review, notes, relations) mount after the first frame: wait for the Review button where the region has one
  const hasReview = await page.evaluate( () => { const s = window.__skull; const r = s && s.registry && s.registry.regions.find( ( x ) => x.id === s.section ); return !! ( r && r.features && r.features.includes( 'review' ) ); } ).catch( () => false );
  if ( hasReview ) await page.waitForFunction( () => { const b = document.getElementById( 'btn-review' ); return b && b.offsetParent; }, null, { timeout: 30000 } ).catch( () => {} );
  await page.waitForTimeout( 2000 );
}

// The "add to Home Screen" hint is a real first-visit card; a user taps "Got it". It comes 4 s after the page has loaded
// (js/install_hint.js). An app that is ready before that had the hint come up in the middle of a check, under a finger of a
// pinch: so a hint that is still to come is waited for.
export async function dismissHints( page ) {
  await page.waitForFunction( () => {
    if ( document.querySelector( '.ih-ok' ) || localStorage.getItem( 'install_hint' ) ) return true;
    const loaded = performance.getEntriesByType( 'navigation' )[ 0 ]?.loadEventEnd;
    return loaded > 0 && performance.now() - loaded > 5500;
  }, null, { timeout: 10000 } ).catch( () => {} );
  for ( const sel of [ '.ih-ok' ] ) {
    const l = page.locator( sel );
    for ( let i = 0; i < await l.count(); i ++ ) if ( await l.nth( i ).isVisible() ) { await l.nth( i ).tap().catch( () => {} ); await page.waitForTimeout( 300 ); }
  }
  // (on a busy machine the card comes later than that, and then lay in the middle of the model: two fingers put on it zoomed
  // nothing, 2026-12-23. It is closed as it comes)
  await page.evaluate( () => {
    if ( ( localStorage.getItem( 'install_hint' ) || '' ).includes( 'ok' ) ) return;
    new MutationObserver( ( _, seen ) => { const ok = document.querySelector( '#install-hint .ih-ok' ); if ( ok ) { seen.disconnect(); ok.click(); } } ).observe( document.body, { childList: true, subtree: true } );
  } );
}

export async function visible( page, sel ) {
  const l = page.locator( sel ), n = await l.count();
  for ( let i = 0; i < n; i ++ ) if ( await l.nth( i ).isVisible().catch( () => false ) ) return l.nth( i );
  return null;
}

// ---- where the page keeps its main buttons
// The parts list: open or closed. Its own button stands on the stage while it is closed, its X inside it.
export async function setList( page, open ) {
  if ( await page.evaluate( () => ! document.getElementById( 'parts-drawer' ).hidden ) === open ) return;
  await page.tap( open ? '#parts-tab' : '#drawer-close', { timeout: 10000 } ); await page.waitForTimeout( 600 );
}
// The region picker: its button is the head of the parts list
export async function openRegions( page ) { await setList( page, true ); await page.tap( '#section-btn' ); await page.waitForTimeout( 900 ); }
// The region picker's rows tapped in turn, then "Show"; the list is closed again where it lies over the model (upright)
export async function pickRegions( page, regions ) {
  await openRegions( page );
  for ( const r of regions ) { await page.tap( '.picker-list .picker-row[data-region="' + r + '"]' ); await page.waitForTimeout( 400 ); }
  await page.tap( '.picker-go' ); await page.waitForTimeout( 300 );
  const { width, height } = page.viewportSize();
  if ( width < height ) await setList( page, false ).catch( () => {} );
}
// The card's sections (overview, landmarks, relations, notes): a row of chips over them; on the wide sheet of an
// upright iPad, where the overview stands beside the others, each section's own heading instead.
export async function cardTabs( page ) {
  return page.evaluate( () => { const shown = ( e ) => !! e && e.getClientRects().length > 0;
    return [ ...document.querySelectorAll( '[id^=card-tab-]' ) ].filter( ( b ) => shown( b ) || shown( document.getElementById( b.id.replace( '-tab-', '-sec-' ) ) ) )
      .map( ( b ) => ( { id: b.id.replace( 'card-tab-', '' ), name: b.textContent.trim() } ) ); } );
}
export async function openCardTab( page, id, wait = 700 ) {
  const head = page.locator( '#card-sec-' + id );
  if ( await page.locator( '#card-tab-' + id ).isVisible().catch( () => false ) || ! await head.isVisible().catch( () => false ) ) await page.tap( '#card-tab-' + id, { timeout: 15000 } );
  else if ( await head.getAttribute( 'aria-expanded' ) !== 'true' ) await head.tap( { timeout: 15000 } );
  await page.waitForTimeout( wait );
}
// The language: a menu on the rail; on a phone in the Display menu
export async function setLanguage( page, lang ) {
  await page.tap( await page.locator( '#btn-lang' ).isVisible() ? '#btn-lang' : '#btn-display' ); await page.waitForTimeout( 400 );
  await page.locator( '#lang-seg button[data-lang="' + lang + '"]' ).tap(); await page.waitForTimeout( 1500 );
}

// the message that a newer version is live (js/update_check.js): the page is told of one
export async function newVersion( page ) {
  await page.route( '**/index.html', async ( route ) => { const r = await route.fetch(); await route.fulfill( { response: r, body: ( await r.text() ).replace( /(<meta\s+name="app-version"\s+content=")[^"]*/, '$1999.0.0' ) } ); } );
  await page.evaluate( () => window.skullApp.update.check() );
  await page.unroute( '**/index.html' );
}
// The review, shut: its X steps back one place at a time (the answers of a test, then the dashboard, then the page)
export async function closeReview( page ) {
  for ( let i = 0; i < 4 && await page.evaluate( () => ! document.getElementById( 'review-panel' )?.hidden ); i ++ ) {
    await page.evaluate( () => document.querySelector( '#review-panel .rv-x' )?.click() ); await page.waitForTimeout( 400 );
  }
}

// ---- touch gestures (real touchstart/move/end and pointer events: Chrome's DevTools, or the same call of Playwright's WebKit)
export const inSafari = ( page ) => page.context().browser().browserType().name() === 'webkit';
async function cdp( page ) { return page._cdp || ( page._cdp = await page.context().newCDPSession( page ) ); }
// ( type, points ) => sent. WebKit wants whole pixels, and at the end the fingers that lift
export async function finger( page ) {
  if ( page._finger ) return page._finger;
  if ( ! inSafari( page ) ) { const c = await cdp( page ); return page._finger = ( type, touchPoints ) => c.send( 'Input.dispatchTouchEvent', { type, touchPoints } ); }
  const s = page._connection.toImpl( page ).delegate._pageProxySession; let last = [];
  return page._finger = ( type, pts ) => { if ( pts.length ) last = pts.map( ( q ) => ( { x: Math.round( q.x ), y: Math.round( q.y ), id: q.id } ) ); return s.send( 'Input.dispatchTouchEvent', { type, modifiers: 0, touchPoints: last } ); };
}
// The touches are sent on a clock, without waiting for each to be handled: a software-drawn page
// (no GPU) takes far longer per frame than an iPad, and waiting would stretch a quick flick into a
// slow drag. The page then sees moves about a frame apart and the lift right after the last one.
export async function fingerPath( page, pts, stepMs = 16, holdMs = 0 ) {
  const touch = await finger( page );
  const tp = ( [ x, y ] ) => [ { x, y, id: 1, radiusX: 6, radiusY: 6, force: 1 } ];
  const sent = [];
  const at = ( ms, type, q ) => sent.push( new Promise( ( r ) => setTimeout( () => touch( type, q ).then( r, r ), ms ) ) );
  at( 0, 'touchStart', tp( pts[ 0 ] ) );
  pts.slice( 1 ).forEach( ( q, i ) => at( stepMs * ( i + 1 ), 'touchMove', tp( q ) ) );
  at( stepMs * pts.length + holdMs, 'touchEnd', [] );
  await Promise.all( sent );
  await page.waitForTimeout( 50 );
}
// the same with the Apple Pencil. WebKit takes no pen from outside: there the page is handed the Pencil's pointer events
export async function penPath( page, pts, stepMs = 16 ) {
  if ( inSafari( page ) ) {
    const ev = ( type, [ clientX, clientY ], down ) => page.evaluate( ( [ type, o ] ) => {
      const to = ( type !== 'pointerdown' && window.__penOn ) || document.elementFromPoint( o.clientX, o.clientY );
      window.__penOn = type === 'pointerup' ? null : to;
      to.dispatchEvent( new PointerEvent( type, { ...o, pointerId: 77, pointerType: 'pen', isPrimary: true, bubbles: true, cancelable: true, composed: true } ) );
    }, [ type, { clientX, clientY, button: type === 'pointermove' ? - 1 : 0, buttons: down ? 1 : 0, pressure: down ? 0.5 : 0 } ] );
    await ev( 'pointerdown', pts[ 0 ], true );
    for ( const q of pts.slice( 1 ) ) { await ev( 'pointermove', q, true ); await page.waitForTimeout( stepMs ); }
    return ev( 'pointerup', pts[ pts.length - 1 ], false );
  }
  const c = await cdp( page ), ev = ( type, [ x, y ], buttons ) => c.send( 'Input.dispatchMouseEvent', { type, x, y, button: 'left', buttons, clickCount: 1, pointerType: 'pen', force: buttons ? 0.5 : 0 } );
  await ev( 'mousePressed', pts[ 0 ], 1 );
  for ( const q of pts.slice( 1 ) ) { await ev( 'mouseMoved', q, 1 ); await page.waitForTimeout( stepMs ); }
  await ev( 'mouseReleased', pts[ pts.length - 1 ], 0 );
}
export const line = ( x0, y0, x1, y1, n = 14 ) => Array.from( { length: n + 1 }, ( _, i ) => [ x0 + ( x1 - x0 ) * i / n, y0 + ( y1 - y0 ) * i / n ] );
// a slow drag (the picture follows and stops) and a quick flick (it should keep gliding)
export const slowDrag = ( page, a, b ) => fingerPath( page, line( ...a, ...b, 20 ), 30, 400 );
export const flick = ( page, a, b ) => fingerPath( page, line( ...a, ...b, 10 ), 16, 0 );
// two fingers brought together in the middle of the model's free area, `times` times: zooms out
export async function pinchOut( page, times = 4 ) {
  const touch = await finger( page );
  for ( let i = 0; i < times; i ++ ) {
    const m = await page.evaluate( () => { const v = window.skullApp.viewer, r = v.canvas.getBoundingClientRect(), n = v.insets; return { x: ( r.left + n.left + r.right - n.right ) / 2, y: ( r.top + n.top + r.bottom - n.bottom ) / 2, r: 0.28 * Math.min( r.width - n.left - n.right, r.height - n.top - n.bottom ) }; } );
    const at = ( r ) => [ { x: m.x - r, y: m.y - r, id: 1, radiusX: 6, radiusY: 6, force: 1 }, { x: m.x + r, y: m.y + r, id: 2, radiusX: 6, radiusY: 6, force: 1 } ];
    await touch( 'touchStart', at( m.r ) );
    for ( let k = 1; k <= 10; k ++ ) await touch( 'touchMove', at( m.r + ( 10 - m.r ) * k / 10 ) );
    await page.waitForTimeout( 150 );
    await touch( 'touchEnd', [] );
    await page.waitForTimeout( 200 );
  }
}
// how far the camera turns (degrees) in `ms` from now: the one look inside the app the tests take
export async function turnDuring( page, ms ) {
  const cam = () => page.evaluate( () => { const v = window.skullApp && window.skullApp.viewer; if ( ! v ) return null; const c = v.camera.position, t = v.controls ? v.controls.target : { x: 0, y: 0, z: 0 }; return [ c.x - t.x, c.y - t.y, c.z - t.z ]; } );
  const a = await cam(); await page.waitForTimeout( ms ); const b = await cam();
  if ( ! a || ! b ) return null;
  const d = Math.hypot( ...a ) * Math.hypot( ...b );
  return Math.acos( Math.min( 1, ( a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ] ) / d ) ) * 180 / Math.PI;
}

// Where the look of one thing hangs on whether another is shown, the code says so with a class (a style rule that asks for it
// itself is dear in Safari: tests/style_rules.mjs). Each of them must say what is so: returns those that do not. Asked at the
// end of every check (run.mjs).
export function classesRight( page ) {
  return page.evaluate( () => {
    const out = [], $ = ( s ) => document.querySelector( s ), up = ( s ) => !! $( s ) && ! $( s ).hidden;
    const same = ( e, name, want ) => { if ( e && e.classList.contains( name ) !== want ) out.push( ( e.id ? '#' + e.id : '.' + e.classList[ 0 ] ) + '.' + name + ( want ? ' is missing' : ' stands there for nothing' ) ); };
    if ( ! window.skullApp?.viewer?.picture ) return out;   // (a build from before these classes)
    same( $( '#notice' )?.parentElement, 'notice-on', up( '#notice' ) );
    same( $( '.card-head' ), 'no-step', ! up( '#card-step' ) );
    same( $( '.card-head' ), 'has-back', up( '#card-back' ) );
    same( $( '#card-path' ), 'and-facts', [ ...$( '#card-facts' )?.children || [] ].some( ( x ) => ! x.hidden ) );
    same( $( '#parts-tree' ), 'all-off', up( '#parts-off' ) );
    if ( document.documentElement.dataset.page === 'home' ) { same( $( '#home-today' ), 'alone', ! up( '#home-last' ) ); same( $( '#home-last' ), 'alone', ! up( '#home-today' ) ); }
    same( $( '#home' ), 'under-news', up( '#update-banner' ) );
    if ( up( '#install-hint' ) ) same( $( '#install-hint' ), 'card-open', up( '#card' ) );
    const all = [ ...document.querySelectorAll( '#card .card-actions > *' ) ], shown = all.filter( ( x ) => ! x.hidden );
    for ( const x of all ) same( x, 'alone', shown.length % 2 === 1 && x === shown[ shown.length - 1 ] );
    return out;
  } );
}

// The 3D view goes on as ever, but nothing is drawn any more: on this machine the processor would draw it, on an iPad the graphics chip does. For checks of
// the page's own work. (Most parts are drawn many in one call, through an extension with calls of its own.)
export const noDrawing = ( page ) => page.evaluate( () => {
  const gl = window.skullApp.viewer.renderer.getContext(), many = gl.getExtension( 'WEBGL_multi_draw' );
  for ( const f of [ 'drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'clear', 'blitFramebuffer' ] ) gl[ f ] = () => {};
  if ( many ) for ( const f of [ 'multiDrawElementsWEBGL', 'multiDrawArraysWEBGL', 'multiDrawElementsInstancedWEBGL', 'multiDrawArraysInstancedWEBGL' ] ) many[ f ] = () => {};
} );
// The longest time (ms) for which the page could do nothing else while `act` and the `ms` after it ran: { own, drawn }. In Safari's engine from its own
// time line, `own` = script, style and layout: this test browser paints the page and puts it together on the processor (up to 0.7 s for one picture of
// an iPad's size), which on an iPad the graphics chip does, so that stands apart, in `drawn`. In Chrome's from a clock that ticks as often as it can
export async function longestHold( page, act, ms = 1200 ) {
  const S = inSafari( page ) ? page._connection?.toImpl?.( page )?.delegate?._session : null;
  if ( S ) {
    const seen = [], on = ( e ) => seen.push( e.record ), long = ( x ) => ( x.endTime - x.startTime ) * 1000, draws = ( x ) => x.type === 'Paint' || x.type === 'Composite';
    S.on( 'Timeline.eventRecorded', on ); await S.send( 'Timeline.enable' ).catch( () => {} ); await S.send( 'Timeline.start', { maxCallStackDepth: 1 } );
    try { await act(); await page.waitForTimeout( ms ); } finally { await S.send( 'Timeline.stop' ).catch( () => {} ); S.off( 'Timeline.eventRecorded', on ); }
    const tasks = seen.filter( ( x ) => x.endTime ).map( ( x ) => ( x.type === 'RenderingFrame' ? ( x.children || [] ).filter( ( c ) => c.endTime ) : [ x ] ) ), most = ( want ) => Math.round( Math.max( 0, ...tasks.map( ( t ) => t.filter( want ).reduce( ( a, x ) => a + long( x ), 0 ) ) ) );
    return { own: most( ( x ) => ! draws( x ) ), drawn: most( draws ), tasks: tasks.length };
  }
  await page.evaluate( () => { const H = window.__held = { at: performance.now(), most: 0, on: true, n: 0 }, beat = () => { const now = performance.now(); H.most = Math.max( H.most, now - H.at ); H.at = now; H.n ++; if ( H.on ) setTimeout( beat, 0 ); }; setTimeout( beat, 0 ); } );
  await act(); await page.waitForTimeout( ms );
  return page.evaluate( () => { const H = window.__held; H.on = false; return { own: Math.round( Math.max( H.most, performance.now() - H.at ) ), drawn: 0, tasks: H.n }; } );
}

// ---- pictures, analysed inside the page (decoded by the browser itself)
export async function shot( page, clip ) { return ( await page.screenshot( clip ? { clip } : {} ) ).toString( 'base64' ); }
// share of pixels that differ clearly between two screenshots of the same size
export async function diff( page, a, b ) {
  return page.evaluate( async ( [ a, b ] ) => {
    const load = ( s ) => new Promise( ( ok, bad ) => { const i = new Image(); i.onload = () => ok( i ); i.onerror = bad; i.src = 'data:image/png;base64,' + s; } );
    const [ A, B ] = await Promise.all( [ load( a ), load( b ) ] );
    const px = ( im ) => { const c = document.createElement( 'canvas' ); c.width = im.width; c.height = im.height; const x = c.getContext( '2d' ); x.drawImage( im, 0, 0 ); return x.getImageData( 0, 0, im.width, im.height ).data; };
    const da = px( A ), db = px( B );
    let n = 0;
    for ( let i = 0; i < da.length; i += 4 ) if ( Math.abs( da[ i ] - db[ i ] ) + Math.abs( da[ i + 1 ] - db[ i + 1 ] ) + Math.abs( da[ i + 2 ] - db[ i + 2 ] ) > 40 ) n ++;
    return n / ( da.length / 4 );
  }, [ a, b ] );
}
// a fill-in page with its answers shown: the numbers of the lines to write on that cannot be told from the paper (each
// line lies just above its answer; it is looked for right of the words)
export async function faintLines( page ) {
  return page.evaluate( async ( s ) => {
    const im = await new Promise( ( ok ) => { const i = new Image(); i.onload = () => ok( i ); i.src = 'data:image/png;base64,' + s; } );
    const c = document.createElement( 'canvas' ); c.width = im.width; c.height = im.height; const g = c.getContext( '2d' ); g.drawImage( im, 0, 0 );
    const light = ( x, y ) => { const d = g.getImageData( x, y, 1, 1 ).data; return ( d[ 0 ] + d[ 1 ] + d[ 2 ] ) / 3; };
    const out = [], paper = document.getElementById( 'np-wrap' );
    document.querySelectorAll( '.np-label-answer' ).forEach( ( a, i ) => {
      const r = a.getBoundingClientRect(), k = r.width / parseFloat( a.style.width ), x = Math.round( r.left + r.width * 0.9 ), y = r.top - 2.5 * k;
      if ( y < 10 || y > innerHeight - 10 || x > innerWidth - 2 ) return;
      const at = document.elementFromPoint( x, y ); if ( ! paper.contains( at ) || at.closest( '#np-pill' ) ) return;         // (the pill with the answers button lies on the paper)
      const bare = light( x, Math.round( y - 9 * k ) );
      let d = 0;
      for ( let yy = Math.floor( y - 3 * k ); yy <= Math.ceil( y + 2 * k ); yy ++ ) d = Math.max( d, bare - light( x, yy ) );
      if ( d < 5 ) out.push( i + 1 );
    } );
    return out;
  }, await shot( page ) );
}
// a point on the bone (cream coloured, not the grey mirror), well inside it, within `box`
export async function bonePoint( page, box ) {
  const vp = page.viewportSize();
  box = box || { x: 0, y: 0, width: vp.width, height: vp.height };
  const s = await shot( page );
  return page.evaluate( async ( [ s, box ] ) => {
    const im = await new Promise( ( ok ) => { const i = new Image(); i.onload = () => ok( i ); i.src = 'data:image/png;base64,' + s; } );
    const c = document.createElement( 'canvas' ); c.width = im.width; c.height = im.height; const x = c.getContext( '2d' ); x.drawImage( im, 0, 0 );
    const d = x.getImageData( 0, 0, im.width, im.height ).data, W = im.width;
    const bone = ( px, py ) => { if ( px < box.x || py < box.y || px >= box.x + box.width || py >= box.y + box.height ) return false; const i = ( py * W + px ) * 4, r = d[ i ], g = d[ i + 1 ], b = d[ i + 2 ]; return r > 185 && g > 160 && r - b > 25 && r >= g - 5; };
    // ignore the UI: anything over the canvas that is not the canvas
    const canvas = document.querySelector( '#view canvas' ) || document.querySelector( 'canvas' );
    const free = ( px, py ) => { const e = document.elementFromPoint( px, py ); return e === canvas || ( e && e.id === 'view' ); };
    let best = null, bestScore = 0;
    for ( let py = box.y + 8; py < box.y + box.height - 8; py += 6 ) for ( let px = box.x + 8; px < box.x + box.width - 8; px += 6 ) {
      if ( ! bone( px, py ) ) continue;
      let k = 0;
      for ( let r = 3; r <= 12; r += 3 ) for ( const [ dx, dy ] of [ [ r, 0 ], [ - r, 0 ], [ 0, r ], [ 0, - r ], [ r, r ], [ - r, - r ], [ r, - r ], [ - r, r ] ] ) if ( bone( px + dx, py + dy ) ) k ++;
      if ( k > bestScore && free( px, py ) ) { bestScore = k; best = { x: px, y: py }; }
      if ( bestScore === 32 ) break;
    }
    return best;
  }, [ s, box ] );
}

// ---- the notes store (IndexedDB "study"): pages and their ink, boxes and sticky notes
export function notesStore( page ) {
  return page.evaluate( () => new Promise( ( resolve ) => {
    const r = indexedDB.open( 'study' );
    r.onerror = () => resolve( { pages: [], blobs: [] } );
    r.onsuccess = async () => {
      const db = r.result, out = {};
      for ( const s of [ 'pages', 'blobs' ] ) {
        if ( ! db.objectStoreNames.contains( s ) ) { out[ s ] = []; continue; }
        out[ s ] = await new Promise( ( ok ) => { const q = db.transaction( s ).objectStore( s ).getAll(); q.onsuccess = () => ok( q.result ); q.onerror = () => ok( [] ); } );
      }
      db.close();
      resolve( { pages: out.pages.map( ( p ) => ( { id: p.id, part: p.part, sec: p.sec, kind: p.bg && p.bg.kind, deleted: !! p.deleted } ) ),
        blobs: out.blobs.map( ( b ) => ( { id: b.id, type: b.type, page: b.page, note: b.note || 0, deleted: !! b.deleted } ) ) } );
    };
  } ) );
}

// ---- review and exam: answer whatever question is showing, like a student who guesses
export async function answerStep( page, modelBox ) {
  const root = '#review-panel';
  const tapHint = await visible( page, root + ' .rv-tap-hint' );
  if ( tapHint ) {
    const pt = await bonePoint( page, modelBox );
    if ( pt ) { await page.touchscreen.tap( pt.x, pt.y ); await page.waitForTimeout( 600 ); }
    if ( await visible( page, root + ' .rv-tap-hint' ) ) { const d = await visible( page, root + ' .rv-dunno' ); if ( d ) await d.tap(); }
    return 'tap the model';
  }
  const inp = await visible( page, root + ' input.rv-input, ' + root + ' input[type=text]' );
  if ( inp && await inp.isEditable() && ! ( await inp.inputValue() ) ) { await inp.tap(); await inp.fill( ( await page.getAttribute( 'html', 'lang' ) ) === 'en' ? 'bone' : 'xương' ); await page.keyboard.press( 'Enter' ); return 'typed'; }
  const check = await visible( page, root + ' .rv-check:not([disabled])' );
  if ( check ) {
    const picked = await page.locator( root + ' .rv-option[aria-pressed="true"]' ).count();
    if ( ! picked ) { const o = await visible( page, root + ' .rv-option' ); if ( o ) { await o.tap(); return 'chose one'; } }
    await check.tap(); return 'checked';
  }
  const opt = await visible( page, root + ' .rv-option:not([disabled]):not(.right):not(.wrong):not(.missed)' );
  if ( opt && ! ( await visible( page, root + ' .rv-after .rv-primary, ' + root + ' .rv-next' ) ) ) { const t = ( await opt.textContent() ).trim().slice( 0, 30 ); await opt.tap(); return 'picked ' + t; }
  const next = await visible( page, root + ' .rv-primary:not([disabled])' ) || await visible( page, root + ' .rv-btn:not([disabled]):not(.rv-skip):not(.rv-exam-finish)' );
  if ( next ) { const t = ( await next.textContent() ).trim().slice( 0, 30 ); await next.tap(); return 'next: ' + t; }
  return null;
}

// Waits until the screen is at rest: three pictures of it in a row, `gap` ms apart, are the same, so a smooth
// scroll, a colour on its way to another and a sheet sliding in are over. After `most` ms it gives up and
// returns false. (2026-12-22: the "readable" check read the review dashboard's tabs while the page was still
// scrolling to the tapped tab's section and the tab's mark was changing on the way, and took a colour halfway
// between two looks for a text that cannot be read. How long that scroll takes depends on the machine.)
export async function atRest( page, most = 8000, gap = 250 ) {
  const end = Date.now() + most;
  let last = await page.screenshot(), same = 0;
  while ( Date.now() < end ) {
    await page.waitForTimeout( gap );
    const now = await page.screenshot();
    same = now.equals( last ) ? same + 1 : 0;
    if ( same >= 2 ) return true;
    last = now;
  }
  return false;
}

// How much of an element lies on top, where a person can see and tap it: a grid of n x n points over its box,
// each asked what the page has there. Returns { points, top, cover: { what: points }, box } (points off the
// screen are left out), or null when the element is not on the page. (2026-12-22: a note page's menus opened
// under the text row, the small 3D window and the full screen 3D.)
export function onTop( page, sel, n = 12 ) {
  return page.evaluate( ( [ sel, n ] ) => {
    const e = document.querySelector( sel );
    if ( ! e ) return null;
    const r = e.getBoundingClientRect(), cover = {};
    let points = 0, top = 0;
    for ( let i = 0; i < n; i ++ ) for ( let j = 0; j < n; j ++ ) {
      const x = r.left + ( i + 0.5 ) * r.width / n, y = r.top + ( j + 0.5 ) * r.height / n;
      if ( x < 0 || y < 0 || x >= innerWidth || y >= innerHeight ) continue;
      points ++;
      const h = document.elementFromPoint( x, y );
      if ( h && e.contains( h ) ) { top ++; continue; }
      let c = h;
      while ( c && ! c.id && c.parentElement ) c = c.parentElement;
      const own = h ? ( h.id ? '#' + h.id : '.' + ( String( h.className && h.className.baseVal !== undefined ? h.className.baseVal : h.className ).split( ' ' )[ 0 ] || h.tagName.toLowerCase() ) ) : 'nothing';
      const k = own + ( c && c !== h && c.id ? ' in #' + c.id : '' );
      cover[ k ] = ( cover[ k ] || 0 ) + 1;
    }
    return { points, top, cover, box: [ r.left, r.top, r.width, r.height ].map( Math.round ) };
  }, [ sel, n ] );
}

// How well every piece of text on screen can be read (2026-12-22: the Home Screen hint card had dark text
// on its dark fill in the Light setting, 1.03:1, and nothing measured it). For each text: its colour as the
// styles give it (faded by any opacity on the way up) against what is really painted behind it, read from a
// picture of the screen, as a WCAG contrast ratio. Text that is not on top at its place (covered, cut off,
// scrolled away), switched-off controls and marks without a letter or digit are left out.
// Returns rows { text, ratio, seen, size, large, where, fg, bg }: ratio = text colour against the
// background; seen = the strongest pixel in the text's box against that background (what the eye gets at
// best); large = 24 px and up, or 18.66 px and up in bold (the size from which 3:1 is enough).
export async function textContrast( page ) {
  const picture = 'data:image/png;base64,' + ( await page.screenshot() ).toString( 'base64' );
  return page.evaluate( async ( picture ) => {
    const im = await new Promise( ( ok, no ) => { const i = new Image(); i.onload = () => ok( i ); i.onerror = no; i.src = picture; } );
    const W = innerWidth, H = innerHeight, cv = document.createElement( 'canvas' );
    cv.width = W; cv.height = H;
    const cx = cv.getContext( '2d', { willReadFrequently: true } );
    cx.drawImage( im, 0, 0, W, H );
    const px = cx.getImageData( 0, 0, W, H ).data;
    const lum = ( c ) => { const f = ( v ) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ( ( v + 0.055 ) / 1.055 ) ** 2.4; }; return 0.2126 * f( c[ 0 ] ) + 0.7152 * f( c[ 1 ] ) + 0.0722 * f( c[ 2 ] ); };
    const ratio = ( a, b ) => { const la = lum( a ), lb = lum( b ); return ( Math.max( la, lb ) + 0.05 ) / ( Math.min( la, lb ) + 0.05 ); };
    const rgba = ( s ) => { const m = ( s || '' ).match( /[\d.]+/g ); if ( ! m ) return null; const v = m.map( Number ); return [ v[ 0 ], v[ 1 ], v[ 2 ], v.length > 3 ? v[ 3 ] : 1 ]; };
    const far = ( a, b ) => Math.max( Math.abs( a[ 0 ] - b[ 0 ] ), Math.abs( a[ 1 ] - b[ 1 ] ), Math.abs( a[ 2 ] - b[ 2 ] ) );
    const whereOf = ( e ) => { const parts = []; for ( let x = e; x && x !== document.body && parts.length < 5; x = x.parentElement ) { if ( x.id ) { parts.unshift( '#' + x.id ); break; } parts.unshift( x.tagName.toLowerCase() + ( x.classList.length ? '.' + [ ...x.classList ].slice( 0, 2 ).join( '.' ) : '' ) ); } return parts.join( ' > ' ); };
    // while we look, every element can be hit, so that elementFromPoint tells what is painted on top
    // (messages and hints let touches through)
    const st = document.createElement( 'style' );
    st.textContent = '* { pointer-events: auto !important; }';
    document.head.append( st );
    const out = [];
    try {
      const walker = document.createTreeWalker( document.body, NodeFilter.SHOW_TEXT ), range = document.createRange();
      // styles are asked once per element (a page holds thousands of texts, most of them not on screen)
      const styles = new Map(), styleOf = ( e ) => { let v = styles.get( e ); if ( ! v ) styles.set( e, v = getComputedStyle( e ) ); return v; };
      for ( let n = walker.nextNode(); n; n = walker.nextNode() ) {
        const el = n.parentElement;
        if ( ! el || ! /[\p{L}\p{N}]/u.test( n.textContent ) || /^(SCRIPT|STYLE|NOSCRIPT|OPTION|TITLE)$/.test( el.tagName ) ) continue;
        // first where it is: its largest line box (none when it is not laid out), on the screen
        range.selectNodeContents( n );
        let box = null;
        for ( const r of range.getClientRects() ) if ( r.width >= 3 && r.height >= 6 && ( ! box || r.width * r.height > box.width * box.height ) ) box = r;
        if ( ! box || box.bottom <= 0 || box.top >= H || box.right <= 0 || box.left >= W ) continue;
        const text = n.textContent.trim(), cs = styleOf( el );
        if ( cs.visibility !== 'visible' || cs.display === 'none' ) continue;
        if ( el.closest( ':disabled, [aria-disabled="true"], [inert], [hidden]' ) ) continue;
        // faded by its own or a parent's opacity; cut by a scrolling or clipping parent
        let alpha = 1, x0 = box.left, y0 = box.top, x1 = box.right, y1 = box.bottom;
        for ( let x = el; x && x !== document.documentElement; x = x.parentElement ) {
          const s = styleOf( x );
          alpha *= + s.opacity;
          if ( /hidden|clip|auto|scroll/.test( s.overflowX + s.overflowY ) ) { const b = x.getBoundingClientRect(); x0 = Math.max( x0, b.left ); y0 = Math.max( y0, b.top ); x1 = Math.min( x1, b.right ); y1 = Math.min( y1, b.bottom ); }
        }
        if ( alpha < 0.05 ) continue;
        x0 = Math.max( 0, x0 ); y0 = Math.max( 0, y0 ); x1 = Math.min( W, x1 ); y1 = Math.min( H, y1 );
        if ( x1 - x0 < 3 || y1 - y0 < 6 || ( x1 - x0 ) * ( y1 - y0 ) < 0.6 * box.width * box.height ) continue;
        const top = document.elementFromPoint( ( x0 + x1 ) / 2, ( y0 + y1 ) / 2 );
        if ( ! top || ! ( top === el || el.contains( top ) ) ) continue;
        const col = rgba( cs.webkitTextFillColor && cs.webkitTextFillColor !== cs.color ? cs.webkitTextFillColor : cs.color );
        if ( ! col ) continue;
        alpha *= col[ 3 ];
        if ( alpha < 0.05 ) continue;
        // behind it: the commonest colour in its box, a little wider than the letters
        const ax = Math.max( 0, Math.floor( x0 - 3 ) ), bx = Math.min( W, Math.ceil( x1 + 3 ) ), ay = Math.max( 0, Math.floor( y0 - 1 ) ), by = Math.min( H, Math.ceil( y1 + 1 ) );
        const bins = new Map();
        let count = 0;
        for ( let y = ay; y < by; y ++ ) for ( let x = ax; x < bx; x ++ ) {
          const i = ( y * W + x ) * 4, k = ( px[ i ] >> 3 ) << 10 | ( px[ i + 1 ] >> 3 ) << 5 | ( px[ i + 2 ] >> 3 );
          let b = bins.get( k );
          if ( ! b ) bins.set( k, b = [ 0, 0, 0, 0 ] );
          b[ 0 ] += px[ i ]; b[ 1 ] += px[ i + 1 ]; b[ 2 ] += px[ i + 2 ]; b[ 3 ] ++; count ++;
        }
        const ranked = [ ...bins.values() ].sort( ( a, b ) => b[ 3 ] - a[ 3 ] ).map( ( b ) => [ b[ 0 ] / b[ 3 ], b[ 1 ] / b[ 3 ], b[ 2 ] / b[ 3 ], b[ 3 ] / count ] );
        let bg = ranked[ 0 ];
        // heavy letters can be the commonest colour themselves: then the next common colour is the background
        if ( far( bg, col ) < 28 ) { const other = ranked.find( ( b ) => b[ 3 ] >= 0.12 && far( b, col ) >= 28 ); if ( other ) bg = other; }
        const fg = [ 0, 1, 2 ].map( ( i ) => col[ i ] * alpha + bg[ i ] * ( 1 - alpha ) );
        let seen = 1;
        for ( let y = ay; y < by; y ++ ) for ( let x = ax; x < bx; x ++ ) { const i = ( y * W + x ) * 4, r = ratio( [ px[ i ], px[ i + 1 ], px[ i + 2 ] ], bg ); if ( r > seen ) seen = r; }
        const size = parseFloat( cs.fontSize ), bold = ( + cs.fontWeight || 400 ) >= 700;
        out.push( { text: text.replace( /\s+/g, ' ' ).slice( 0, 50 ), ratio: Math.round( ratio( fg, bg ) * 100 ) / 100, seen: Math.round( seen * 100 ) / 100, size: Math.round( size * 10 ) / 10, large: size >= 24 || ( size >= 18.66 && bold ), where: whereOf( el ), fg: fg.map( Math.round ).join( ',' ), bg: bg.slice( 0, 3 ).map( Math.round ).join( ',' ) } );
      }
    } finally { st.remove(); }
    return out;
  }, picture );
}
// The texts among textContrast()'s rows that are hard to read: under 4.3:1, or under 2.9:1 for large
// text, by its colour and by every pixel of it. (WCAG AA asks 4.5:1 and 3:1; the small allowance is for
// a background that is not one flat colour under the letters. The weakest text of the app today, the
// credits link on the page's own background, measures 4.5:1.)
export const hardToRead = ( rows ) => rows.filter( ( r ) => { const bar = r.large ? 2.9 : 4.3; return r.ratio < bar && r.seen < bar; } );
export const readingList = ( rows, max = 6 ) => rows.slice( 0, max ).map( ( r ) => r.ratio + ':1 ' + JSON.stringify( r.text ) + ' (' + r.where + ')' ).join( ' | ' ) + ( rows.length > max ? ' | and ' + ( rows.length - max ) + ' more' : '' );

// visible text and labels that contain Vietnamese letters (for the English view)
const VI_LETTERS = '[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]';
export function vietnameseOnScreen( page ) {
  return page.evaluate( ( src ) => {
    const re = new RegExp( src, 'i' ), out = new Set();
    const shown = ( e ) => { if ( ! e ) return false; const r = e.getBoundingClientRect(); if ( ! r.width || ! r.height || r.bottom < 0 || r.top > innerHeight ) return false; const s = getComputedStyle( e ); return s.visibility !== 'hidden' && s.display !== 'none' && + s.opacity !== 0; };
    const w = document.createTreeWalker( document.body, NodeFilter.SHOW_TEXT );
    let n;
    while ( ( n = w.nextNode() ) ) if ( re.test( n.textContent ) && shown( n.parentElement ) ) out.add( n.textContent.trim().slice( 0, 80 ) );
    for ( const e of document.querySelectorAll( '[aria-label],[title],[placeholder]' ) ) {
      if ( ! shown( e ) ) continue;
      for ( const a of [ 'aria-label', 'title', 'placeholder' ] ) { const v = e.getAttribute( a ); if ( v && re.test( v ) ) out.add( a + ': ' + v.slice( 0, 80 ) ); }
    }
    return [ ...out ];
  }, VI_LETTERS );
}

// Capitalization and raw names on screen (person 2026-12-17/18: titles, headers and text in sentence case
// in both languages; no code names such as "show_all"). Returns the problems in what is visible now:
//  raw   a code id or key (snake_case, a dotted id) in visible text or in a label, title or placeholder
//  lower a standalone label (button, heading, tab, chip, list row, option, name) that starts lower case
//  title an English label of a few words in Title Case, or capitals inside a short label that are no
//        proper names (tools/caps/proper_words.json)
//  key   a text key the page asked for that has no text and is on screen
export function textProblems( page, proper ) {
  return page.evaluate( ( proper ) => {
    const P = new Set( proper );
    // a code id or key: snake_case (show_all), a dotted id (muscle.rectus_femoris), and a dotted id whose
    // underscores a builder turned into spaces ("... vào cartilage.costal 5": 22 landmark names, 2026-12-22)
    const RAW = /\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b|\b[a-z]+\.[a-z]+(?:_[a-z0-9]+)+\b|(?<![\p{L}\p{N}_.@/-])[a-z]{3,}\.[a-z]{3,}(?![\p{L}\p{N}_./-])/u;
    const ROMAN = /^(?=[IVXLC])M*(C[MD]|D?C{0,3})(X[CL]|L?X{0,3})(I[XV]|V?I{0,3})$/;
    const WORD = /[\p{L}][\p{L}\p{M}'’]*/gu;
    const okCap = ( w ) => w.length === 1 || w === w.toUpperCase() || ROMAN.test( w ) || /\p{Lu}.*\p{Lu}/u.test( w ) || P.has( w ) || P.has( w.replace( /['’]s$/, '' ) );
    const UNIT = 'button,h1,h2,h3,h4,h5,h6,th,dt,legend,summary,label,option,[role=tab],li,.nm,.picker-name,.layer-name,.rel-row-name,.lg-row-name,.rv-option,.card-name,#card-name,.tr-gname,.tag,.picker-tag,.chip';
    const shown = ( e ) => !! ( e.offsetParent || getComputedStyle( e ).position === 'fixed' ) && getComputedStyle( e ).visibility !== 'hidden';
    const skip = ( e ) => e.closest( '#speed,#selftest,#fps,script,style,svg,textarea,[contenteditable="true"],.note-user,.ink-layer,.np-sheet-text,.sticky-text,input' );
    const out = { raw: new Set(), lower: new Set(), title: new Set(), key: new Set() };
    const missing = window.__skull?.missingText || new Set();
    for ( const e of document.querySelectorAll( 'body *' ) ) {
      if ( skip( e ) ) continue;
      // (the mark between two names has an element of its own: "Vai › Khớp ức – đòn" on the card is two names, no sentence)
      const own = [ ...e.childNodes ].filter( ( n ) => n.nodeType === 3 || n.nodeType === 1 && n.classList.contains( 'sep' ) ).map( ( n ) => n.textContent ).join( ' ' ).trim();
      const vis = shown( e );
      if ( vis && own && RAW.test( own ) ) out.raw.add( own.slice( 0, 80 ) );
      if ( vis ) for ( const a of [ 'aria-label', 'title', 'placeholder' ] ) { const v = e.getAttribute( a ); if ( v && RAW.test( v ) ) out.raw.add( a + ': ' + v.slice( 0, 80 ) ); }
      if ( vis && own && missing.has( own ) ) out.key.add( own );
      // a capital inside a sentence of the page's own text (a name filled into a hint or notice)
      if ( vis && own && own.length > 12 && ! e.closest( '#card-tip, [class*="tip"], [class*="mnem"]' ) ) {
        for ( const m of own.matchAll( WORD ) ) {
          const w = m[ 0 ];
          if ( ! m.index || w[ 0 ] === w[ 0 ].toLowerCase() || okCap( w ) ) continue;
          const pre = own.slice( 0, m.index ).trimEnd();
          if ( ! pre || /[.!?:;“"'‘(\[«—–\-•·/…>+=›‹]$/.test( pre ) ) continue;
          out.title.add( 'in a sentence: "' + w + '" in ' + own.slice( 0, 70 ) ); break;
        }
      }
    }
    for ( const e of document.querySelectorAll( UNIT ) ) {
      if ( skip( e ) || ! shown( e ) ) continue;
      // a unit inside a bigger unit that starts before it is part of a phrase ("Mạch máu · sắp có")
      const up = e.parentElement?.closest( UNIT );
      const txt = ( e.innerText || '' ).trim().split( '\n' )[ 0 ].trim();
      if ( ! txt ) continue;
      if ( up && ! ( up.innerText || '' ).trim().startsWith( txt ) ) continue;
      const m = txt.match( /\p{L}/u );
      if ( m && txt.indexOf( m[ 0 ] ) === 0 && m[ 0 ] !== m[ 0 ].toUpperCase() ) out.lower.add( txt.slice( 0, 60 ) );
      const ws = txt.match( WORD ) || [];
      if ( ws.length > 7 || /[:>]/.test( txt ) ) continue;
      for ( let i = 1; i < ws.length; i ++ ) {
        const w = ws[ i ];
        if ( w[ 0 ] === w[ 0 ].toLowerCase() || okCap( w ) ) continue;
        const at = txt.indexOf( w, txt.indexOf( ws[ i - 1 ] ) + ws[ i - 1 ].length );
        const pre = txt.slice( 0, at ).trimEnd();
        if ( /[.!?:;“"'‘(\[«—–\-•·/…>+=›‹]$/.test( pre ) ) continue;
        out.title.add( txt.slice( 0, 60 ) ); break;
      }
    }
    return { raw: [ ...out.raw ], lower: [ ...out.lower ], title: [ ...out.title ], key: [ ...out.key ] };
  }, proper );
}
