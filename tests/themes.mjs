// Release check for the backgrounds (person 2026-12-22: no built-in themes of other people's characters;
// the student puts pictures of their own behind the model, kept on their device, and the app has its own
// cats and its own painted scenes; the app's colours stay as they are).
// Only the page's background may change, and the model must stay clear:
//   files    the cats' two pictures are there, open as pictures and bring nothing in from outside; each
//            painted scene (js/themes.js SCENES) has its day and night picture and their small copies,
//            the stylesheet shows them and the page's first script knows its name
//   tokens   with the cats, a scene or a picture of the student's own, every colour token of the app is
//            exactly what it is without; text on the app's see-through panels is readable over the darkest
//            and the lightest thing a picture can put behind them; no words stand bare on a picture; a
//            scene's night picture is the dark one
//   layout   with the cats each control stands exactly where it stands without (VI and EN, with a part
//            card and the Display menu open); with a scene or a picture of the student's own nothing
//            outside the menu moves; the new rows are in the page's language, no name is cut short, and no
//            Vietnamese line is taller than its English one
//   stage    the picture follows the stage: with the parts list open or folded away, a card open, both, on an
//            iPad either way up and on a phone, it stands behind the middle of the free stage, as the model
//            does, and covers all of it; the cats can be seen in every one of these (a panel that opened over
//            the window's lower edge once hid them) and sit just above the view buttons, or above the spread's
//            slider while that stands over them; it glides with the model when a panel comes or goes, and
//            jumps when the iPad is turned, when the background is changed and with "reduce motion"; it stands
//            still from the first paint on, whether the list opens with the page or was folded away
//   model    with the cats, the bone against the background and the ink line against the background are
//            at least as clear along the model's outline as the weaker of today's two looks (outlines on
//            and off, upright and sideways, bones alone and a view with muscles, ligaments and nerves);
//            with the hardest pictures a student could choose (one in the model's own colour, black,
//            white, a chessboard) and the outlines on, at every point of the model's edge the bone or
//            its ink line stands off the picture, at every strength; the same is asked of every scene,
//            at its strongest and its softest
//   notes    a 3D picture taken for notes is the same with the cats, a scene or a picture behind the
//            model: the page's two colours, nothing of the background in it
//   own      a scene is one tap away and has a strength of its own and nothing to remove; several
//            pictures are added in one go, each gets its tile, one tap changes between them, each keeps
//            its own strength, all are kept over a reload in the pictures' own database and removed one
//            at a time; the study database (notes, progress) is as it was
//   plain    a page with no background chosen is untouched (no marks on <html>, the app's own background,
//            no pictures' database)
//   boot     the saved cats, and a saved scene at its strength, are on the page before the first paint;
//            both pictures of the scene are fetched, so that a change of look swaps them at once;
//            a change of region brings up the page's cover, opens the other region with the background
//            on from the start, and the cover goes; the address's backdrop=... shows a background
//            without saving it
// usage: node tests/themes.mjs [--site DIR | --url URL] [--only tokens,layout,stage,...] [--numbers]   -> "THEMES: PASS|FAIL"
//        --fast   every part, side by side in browsers of their own (about a third of the time)
//        --views skull,arm,...   of the parts model and notes only these views (see VIEWS)
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { loadPlaywright, serve, openApp, launchArgs, dismissHints, bonePoint, setList, openRegions } from './ipad/lib.mjs';

const args = process.argv.slice( 2 ), arg = ( k ) => { const i = args.indexOf( k ); return i >= 0 ? args[ i + 1 ] : null; };
const only = arg( '--only' ) ? arg( '--only' ).split( ',' ) : null;
const BRIGHT = [ 'light', 'dark' ], CALMS = [ 'vivid', 'medium', 'soft' ];
const CATS = [ 'themes/cats_day.svg', 'themes/cats_night.svg' ];
const MUSCLE_VIEW = 'mix-upper_limb--bone-muscle-ligament-nerve';
// The least the model's edge may stand off a picture of the student's own: at each point of the edge the
// better of the two (the bone against the picture, the ink line against the picture; colour difference,
// CIE76 dE), then the weakest tenth of the edge. Under about 10 two colours are hard to tell apart at a
// glance. Where today's own weaker look gives less than this (a dark muscle view on the dark page), nine
// tenths of that is asked.
const OWN_EDGE = 20;
// where the model is measured: the section, how the iPad is held, outlines on or off, and whether the
// hardest pictures a student could choose are tried there too
const VIEWS = {
  skull: [ 'skull', 'portrait', 1, true ], 'skull-wide': [ 'skull', 'landscape', 1, false ], 'skull-plain': [ 'skull', 'portrait', 0, true ],
  arm: [ MUSCLE_VIEW, 'portrait', 1, true ], 'arm-wide': [ MUSCLE_VIEW, 'landscape', 0, false ]
};
const views = arg( '--views' ) ? arg( '--views' ).split( ',' ) : Object.keys( VIEWS );

// --fast: each part (and each view) in a process of its own. A browser keeps one core busy (it draws in
// software here), so as many run at once as there are cores, less one
if ( args.includes( '--fast' ) ) {
  const pick = [ '--only', '--views' ], rest = args.filter( ( a, i ) => a !== '--fast' && ! pick.includes( a ) && ! pick.includes( args[ i - 1 ] ) ); // it runs every part
  const jobs = [ ...Object.keys( VIEWS ).filter( ( v ) => VIEWS[ v ][ 3 ] ).map( ( v ) => [ '--only', 'model,notes', '--views', v ] ), [ '--only', 'files,tokens,layout' ], [ '--only', 'stage' ], [ '--only', 'own,plain,boot' ],
    ...Object.keys( VIEWS ).filter( ( v ) => ! VIEWS[ v ][ 3 ] ).map( ( v ) => [ '--only', 'model,notes', '--views', v ] ) ]; // the long ones first
  let bad = 0;
  const one = ( job ) => new Promise( ( ok ) => {
    const t0 = Date.now(), child = spawn( process.execPath, [ fileURLToPath( import.meta.url ), ...rest, ...job ] );
    let out = ''; child.stdout.on( 'data', ( d ) => { out += d; } ); child.stderr.on( 'data', ( d ) => { out += d; } );
    child.on( 'close', ( code ) => {
      if ( code !== 0 ) bad ++;
      console.log( out.trim().split( '\n' ).filter( ( l ) => ! l.startsWith( 'THEMES:' ) ).join( '\n' ) + `\n(${ job.slice( 1 ).join( ' ' ) }: ${ code === 0 ? 'passed' : 'FAILED' }, ${ Math.round( ( Date.now() - t0 ) / 1000 ) } s)` );
      ok();
    } );
  } );
  await Promise.all( Array.from( { length: Math.max( 1, Math.min( jobs.length, os.cpus().length - 1 ) ) }, async () => { while ( jobs.length ) await one( jobs.shift() ); } ) );
  console.log( 'THEMES: ' + ( bad ? `FAIL (${ bad } of its runs)` : 'PASS' ) );
  process.exit( bad ? 1 : 0 );
}

const { chromium } = loadPlaywright();
const site = arg( '--url' ) ? null : await serve( arg( '--site' ) || path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..' ) );
const base = arg( '--url' ) || site.url;
const browser = await chromium.launch( { args: launchArgs( args.includes( '--gpu' ) ) } );
const fails = [], notes = [];
const fail = ( check, text ) => { fails.push( check + ': ' + text ); };
const read = async ( file ) => { const res = await fetch( new URL( file, base ) ).catch( () => null ); return res && res.ok ? res.text() : ''; };
// the app's painted scenes, by the names js/themes.js gives them; each has a day and a night picture
const SCENES = ( /export const SCENES = \[([^\]]*)\]/.exec( await read( 'js/themes.js' ) ) || [ 0, '' ] )[ 1 ].split( ',' ).map( ( v ) => v.trim().replace( /['"]/g, '' ) ).filter( Boolean );
const sceneFiles = ( scene ) => [ `themes/${ scene }_day.jpg`, `themes/${ scene }_night.jpg` ];
const small = ( file ) => file.replace( '.jpg', '_s.jpg' ); // its copy for the menu's tile
const PICTURES = [ ...CATS, ...SCENES.flatMap( sceneFiles ) ];

// ---- in the page ------------------------------------------------------------------------------------
// the look as a student sets it: the brightness switch, then a background ('default', 'cats', a scene's
// name, or 'own' + the place of one of their pictures: 'own0' is the first) through the tiles' own handler
const setLook = ( page, backdrop, bright, calm = null ) => page.evaluate( async ( [ backdrop, bright, calm, pictures ] ) => {
  document.querySelector( `#theme-seg button[data-theme="${ bright }"]` ).click();
  const th = window.skullApp.themes, own = /^own(\d+)$/.exec( backdrop );
  th.setBackdrop( own ? 'pic:' + th.pics[ + own[ 1 ] ] : backdrop );
  if ( calm ) th.setCalm( calm );
  // the pictures are in before anything is measured: the app's own files, or the student's picture from its database
  const loaded = ( u ) => new Promise( ( ok ) => { const i = new Image(); i.onload = i.onerror = ok; i.src = u; } );
  await Promise.all( pictures.map( loaded ) );
  for ( let i = 0; i < 300 && th.picId && ! th.shown; i ++ ) await new Promise( ( r ) => setTimeout( r, 50 ) );
  if ( th.shown ) await loaded( th.own.url );
  await new Promise( ( r ) => requestAnimationFrame( () => requestAnimationFrame( r ) ) );
  // a change of look fades in (the buttons, the panels): wait until nothing is on its way any more, so that
  // a busy machine reads the same colours as a quiet one
  const moving = () => document.getAnimations().some( ( a ) => a.playState === 'running' && a.effect && a.effect.getComputedTiming().iterations !== Infinity );
  for ( let i = 0; i < 80 && moving(); i ++ ) await new Promise( ( r ) => setTimeout( r, 50 ) );
  return { backdrop: document.documentElement.getAttribute( 'data-backdrop' ), shown: th.shown };
}, [ backdrop, bright, calm, PICTURES ] ).then( async ( r ) => { await page.waitForTimeout( 350 ); return r; } );

// every custom property the app's own stylesheet sets on :root, as the page has it now, and the colours
// the contrast is worked out from as [ r, g, b, a ]
const tokens = ( page ) => page.evaluate( () => {
  const names = new Set( [ 'bg1', 'bg2', 'bg-spot', 'panel', 'panel-solid', 'line', 'text', 'muted', 'hover', 'on-bg', 'on-text', 'hl', 'hl-ink', 'accent', 'focus' ] );
  for ( const sheet of document.styleSheets ) {
    if ( ! /\/css\/app\.css/.test( sheet.href || '' ) ) continue;
    let rules = []; try { rules = [ ...sheet.cssRules ]; } catch ( e ) { /* not readable */ }
    for ( const r of rules ) if ( r.selectorText && /^:root(\[data-theme="?light"?\])?$/.test( r.selectorText.trim() ) ) for ( const k of r.style ) if ( k.startsWith( '--' ) ) names.add( k.slice( 2 ) );
  }
  const cs = getComputedStyle( document.documentElement ), raw = {};
  for ( const k of names ) raw[ k ] = cs.getPropertyValue( '--' + k ).trim();
  // any CSS colour as [ r, g, b, a ], read back from a canvas
  const c = document.createElement( 'canvas' ); c.width = c.height = 1; const x = c.getContext( '2d', { willReadFrequently: true } );
  const rgba = ( v ) => { x.clearRect( 0, 0, 1, 1 ); x.fillStyle = '#000'; x.fillStyle = v; x.fillRect( 0, 0, 1, 1 ); const d = x.getImageData( 0, 0, 1, 1 ).data; return [ d[ 0 ], d[ 1 ], d[ 2 ], d[ 3 ] / 255 ]; };
  const col = {}; for ( const k of [ 'bg1', 'bg2', 'panel', 'panel-solid', 'text', 'muted', 'on-bg', 'on-text', 'hl-ink', 'focus' ] ) col[ k ] = rgba( raw[ k ] );
  return { raw, col };
} );
const lum = ( [ r, g, b ] ) => { const f = ( u ) => { u /= 255; return u <= 0.04045 ? u / 12.92 : ( ( u + 0.055 ) / 1.055 ) ** 2.4; }; return 0.2126 * f( r ) + 0.7152 * f( g ) + 0.0722 * f( b ); };
const over = ( top, under ) => top.slice( 0, 3 ).map( ( v, i ) => v * top[ 3 ] + under[ i ] * ( 1 - top[ 3 ] ) ); // a see-through colour on a solid one
const contrast = ( a, b ) => { const la = lum( a ), lb = lum( b ); return ( Math.max( la, lb ) + 0.05 ) / ( Math.min( la, lb ) + 0.05 ); };

// words that stand straight on the page's background: no fill of their own or of anything they are in
const bare = ( page ) => page.evaluate( () => {
  const out = [], vw = innerWidth, vh = innerHeight;
  const filled = ( el ) => { for ( let e = el; e && e !== document.body; e = e.parentElement ) { const s = getComputedStyle( e ); if ( s.backgroundImage !== 'none' || ! /rgba\(\s*0,\s*0,\s*0,\s*0\s*\)|transparent/.test( s.backgroundColor ) ) return true; } return false; };
  const walk = document.createTreeWalker( document.body, NodeFilter.SHOW_TEXT );
  for ( let n = walk.nextNode(); n; n = walk.nextNode() ) {
    const words = n.nodeValue.trim(), el = n.parentElement;
    if ( ! words || ! el || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE)$/.test( el.tagName ) || ! el.offsetParent ) continue;
    const s = getComputedStyle( el );
    if ( s.visibility === 'hidden' || + s.opacity === 0 ) continue;
    const range = document.createRange(); range.selectNodeContents( n ); const r = range.getBoundingClientRect();
    if ( r.width < 1 || r.height < 1 || r.right <= 0 || r.bottom <= 0 || r.left >= vw || r.top >= vh ) continue;
    if ( ! filled( el ) ) out.push( ( el.id ? '#' + el.id : el.tagName.toLowerCase() + ( el.className && typeof el.className === 'string' ? '.' + el.className.split( ' ' )[ 0 ] : '' ) ) + ' "' + words.slice( 0, 24 ) + '"' );
  }
  return out;
} );

// where every control stands: its box, in the page's order. outside: only what is not in the Display menu
const boxes = ( page, outside = false ) => page.evaluate( ( outside ) => {
  const out = [], menu = document.getElementById( 'display-menu' );
  document.querySelectorAll( '#app button, #app a, #app [data-t], #app h2, #app h3, #app p, #app dt, #app dd, #app li' ).forEach( ( el ) => {
    if ( ! el.offsetParent || ( outside && menu && menu.contains( el ) ) ) return;
    const r = el.getBoundingClientRect();
    if ( r.width < 1 || r.height < 1 ) return;
    out.push( [ el.id || el.className || el.tagName, Math.round( r.left * 2 ) / 2, Math.round( r.top * 2 ) / 2, Math.round( r.width * 2 ) / 2, Math.round( r.height * 2 ) / 2 ] );
  } );
  return out;
}, outside );
const moved = ( ref, got ) => {
  if ( got.length !== ref.length ) return [ `${ got.length } controls, ${ ref.length } before` ];
  const out = [];
  for ( let i = 0; i < ref.length; i ++ ) if ( ref[ i ].join() !== got[ i ].join() ) out.push( `${ ref[ i ][ 0 ] } ${ ref[ i ].slice( 1 ).join( ',' ) } -> ${ got[ i ].slice( 1 ).join( ',' ) }` );
  return out;
};

// How clearly the model stands off what is behind it, along its outline (colour difference, CIE76 dE):
// "surface" = the model 9 px inside its edge against the background 9 px outside; "ink" = the edge
// itself (the outline) against the background; "edge" = the better of the two at each point; each is the
// weakest tenth of the outline. "inside" = the model's usual colour just inside its edge.
// picture: null = the page as shown, else a notes picture (a JPEG data URL) whose own outline
// notesPicture() has just noted.
async function clarity( page, picture = null ) {
  if ( ! picture ) await page.evaluate( () => {
    const v = window.skullApp.viewer; v.renderNow();
    const W = v.width, H = v.height, c = document.createElement( 'canvas' ); c.width = W; c.height = H;
    const x = c.getContext( '2d' ); x.drawImage( v.canvas, 0, 0, W, H );
    const d = x.getImageData( 0, 0, W, H ).data, m = new Uint8Array( W * H );
    for ( let i = 0; i < W * H; i ++ ) m[ i ] = d[ i * 4 + 3 ] > 200 ? 1 : 0;
    window.__themesMask = { m, W, H };
  } );
  const shot = picture || 'data:image/png;base64,' + ( await page.screenshot() ).toString( 'base64' );
  return page.evaluate( async ( [ shot, live ] ) => {
    const im = await new Promise( ( ok ) => { const i = new Image(); i.onload = () => ok( i ); i.src = shot; } );
    const { m, W, H } = window.__themesMask;
    const c = document.createElement( 'canvas' ); c.width = W; c.height = H; const x = c.getContext( '2d' ); x.drawImage( im, 0, 0, W, H );
    const d = x.getImageData( 0, 0, W, H ).data;
    const lab = ( i ) => {
      const f = ( u ) => { u /= 255; return u <= 0.04045 ? u / 12.92 : ( ( u + 0.055 ) / 1.055 ) ** 2.4; };
      const r = f( d[ i ] ), g = f( d[ i + 1 ] ), b = f( d[ i + 2 ] );
      const X = ( 0.4124 * r + 0.3576 * g + 0.1805 * b ) / 0.95047, Y = 0.2126 * r + 0.7152 * g + 0.0722 * b, Z = ( 0.0193 * r + 0.1192 * g + 0.9505 * b ) / 1.08883;
      const k = ( t ) => t > 0.008856 ? Math.cbrt( t ) : 7.787 * t + 16 / 116;
      return [ 116 * k( Y ) - 16, 500 * ( k( X ) - k( Y ) ), 200 * ( k( Y ) - k( Z ) ) ];
    };
    const dE = ( a, b ) => Math.hypot( a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] );
    const canvas = document.getElementById( 'view' );
    const free = ( px, py ) => { if ( ! live ) return true; const e = document.elementFromPoint( px, py ); return e === canvas || ( !! e && e.id === 'app' ); }; // not under a button or a panel
    const surf = [], ink = [], edge = [], rgb = [ [], [], [] ];
    for ( let y = 12; y < H - 12; y += 2 ) for ( let x0 = 12; x0 < W - 12; x0 += 2 ) {
      const i = y * W + x0;
      if ( ! m[ i ] || ( m[ i - 1 ] && m[ i + 1 ] && m[ i - W ] && m[ i + W ] ) ) continue; // an edge pixel of the model
      let sx = 0, sy = 0, n = 0;
      for ( let dy = - 6; dy <= 6; dy ++ ) for ( let dx = - 6; dx <= 6; dx ++ ) if ( m[ ( y + dy ) * W + x0 + dx ] ) { sx += dx; sy += dy; n ++; }
      const len = Math.hypot( sx, sy );
      if ( ! n || len / n < 1.2 ) continue; // a thin or ragged bit: no clear inside
      const nx = - sx / len, ny = - sy / len; // pointing out of the model
      const ox = Math.round( x0 + nx * 9 ), oy = Math.round( y + ny * 9 ), ix = Math.round( x0 - nx * 9 ), iy = Math.round( y - ny * 9 );
      if ( m[ oy * W + ox ] || ! m[ iy * W + ix ] || ! free( ox, oy ) || ! free( ix, iy ) ) continue;
      const out = lab( ( oy * W + ox ) * 4 ), at = ( iy * W + ix ) * 4;
      const bone = dE( out, lab( at ) );
      surf.push( bone );
      for ( let k = 0; k < 3; k ++ ) rgb[ k ].push( d[ at + k ] );
      // the outline: the darkest of the first pixels inside the edge
      let line = null;
      for ( const k of [ 0.5, 1.5, 2.5, 3.5 ] ) { const q = lab( ( Math.round( y - ny * k ) * W + Math.round( x0 - nx * k ) ) * 4 ); if ( ! line || q[ 0 ] < line[ 0 ] ) line = q; }
      ink.push( dE( out, line ) );
      edge.push( Math.max( bone, dE( out, line ) ) );
    }
    const p10 = ( a ) => { a = [ ...a ].sort( ( u, v ) => u - v ); return a.length ? Math.round( a[ Math.floor( a.length * 0.1 ) ] * 10 ) / 10 : 0; };
    const mid = ( a ) => { a = [ ...a ].sort( ( u, v ) => u - v ); return a.length ? a[ a.length >> 1 ] : 0; };
    return { points: surf.length, surface: p10( surf ), ink: p10( ink ), edge: p10( edge ), inside: rgb.map( mid ) };
  }, [ shot, ! picture ] );
}
// the app's own picture for notes (js/still.js), at the view's size; its outline is noted for clarity()
// (a notes picture centres the model in the whole picture, so its outline is not the live view's)
const notesPicture = ( page ) => page.evaluate( async () => {
  const m = await import( './js/still.js' ), v = window.skullApp.viewer, size = { w: v.width, h: v.height };
  const mask = m.takeStill( window.skullApp, size, ( canvas ) => {
    const W = size.w, H = size.h, c = document.createElement( 'canvas' ); c.width = W; c.height = H;
    const x = c.getContext( '2d' ); x.drawImage( canvas, 0, 0, W, H );
    const d = x.getImageData( 0, 0, W, H ).data, mm = new Uint8Array( W * H );
    for ( let i = 0; i < W * H; i ++ ) mm[ i ] = d[ i * 4 + 3 ] > 200 ? 1 : 0;
    return { m: mm, W, H };
  } );
  const s = m.takeStill( window.skullApp, size );
  if ( ! s || ! mask ) return null;
  window.__themesMask = mask;
  const im = await new Promise( ( ok ) => { const i = new Image(); i.onload = () => ok( i ); i.src = s.url; } );
  const c = document.createElement( 'canvas' ); c.width = im.width; c.height = im.height; const x = c.getContext( '2d' ); x.drawImage( im, 0, 0 );
  const px = ( u, w ) => [ ...x.getImageData( Math.round( u * ( im.width - 1 ) ), Math.round( w * ( im.height - 1 ) ), 1, 1 ).data ].slice( 0, 3 );
  return { url: s.url, corners: { top: [ px( 0.01, 0.01 ), px( 0.99, 0.01 ) ], bottom: [ px( 0.01, 0.99 ), px( 0.99, 0.99 ) ] } };
} );

// a picture drawn here, as a student's file: { top, bottom } = two colours from top to bottom (one = flat),
// { squares } = a black and white chessboard with squares of that many pixels
const picture = async ( page, how ) => Buffer.from( ( await page.evaluate( ( how ) => {
  const W = 900, H = 1200, c = document.createElement( 'canvas' ); c.width = W; c.height = H; const x = c.getContext( '2d' );
  if ( how.squares ) { for ( let y = 0, j = 0; y < H; y += how.squares, j ++ ) for ( let x0 = 0, i = 0; x0 < W; x0 += how.squares, i ++ ) { x.fillStyle = ( i + j ) % 2 ? '#000' : '#fff'; x.fillRect( x0, y, how.squares, how.squares ); } }
  else { const g = x.createLinearGradient( 0, 0, 0, H ); g.addColorStop( 0, how.top ); g.addColorStop( 1, how.bottom || how.top ); x.fillStyle = g; x.fillRect( 0, 0, W, H ); }
  return c.toDataURL( 'image/jpeg', 0.92 );
}, how ) ).split( ',' )[ 1 ], 'base64' );
// the student chooses these files in one go, through the menu's own file field; done when all are kept
const addPictures = async ( page, files ) => {
  const before = await page.evaluate( () => window.skullApp.themes.pics.length );
  await page.locator( '#own-file' ).setInputFiles( files.map( ( buffer, i ) => ( { name: `picture${ i + 1 }.jpg`, mimeType: 'image/jpeg', buffer } ) ) );
  await page.waitForFunction( ( n ) => { try { return ( JSON.parse( localStorage.getItem( 'skull.settings' ) || '{}' ).backdropPics || [] ).length === n; } catch ( e ) { return false; } }, before + files.length, { timeout: 90000 } );
  await page.waitForTimeout( 300 );
};
const near = ( a, b, tol ) => Math.max( ...a.map( ( v, i ) => Math.abs( v - b[ i ] ) ) ) <= tol;
const run = ( name ) => ! only || only.includes( name );
const open = async ( query, orient ) => { const o = await openApp( browser, base, query, orient ); await dismissHints( o.page ); return o; };
const loaded = ( page ) => page.waitForFunction( () => { const l = document.getElementById( 'loading' ); return l && l.hidden; }, null, { timeout: 120000 } );
const done = ( ...names ) => console.log( names.join( ' + ' ), fails.some( ( f ) => names.some( ( n ) => f.startsWith( n + ':' ) ) ) ? 'FAIL' : 'ok' );

// ---- files ------------------------------------------------------------------------------------------
if ( run( 'files' ) ) {
  for ( const file of CATS ) {
    const res = await fetch( new URL( file, base ) ).catch( () => null );
    if ( ! res || ! res.ok ) { fail( 'files', `${ file } is not there (${ res ? res.status : 'no answer' })` ); continue; }
    const text = await res.text();
    if ( ! /^<svg[\s>]/.test( text.trim() ) ) fail( 'files', `${ file } is not an SVG picture` );
    // a drawing of this app's own: no picture, page or script brought in from anywhere
    const outside = text.match( /<image|<script|<foreignObject|<use[^>]+href="(?!#)|(?:href|src)="(?!#)[^"]*|url\((?!#)[^)]*\)|@import/gi );
    if ( outside ) fail( 'files', `${ file } brings something in from outside itself: ${ outside.slice( 0, 3 ).join( ' ' ) }` );
    notes.push( `files ${ file }: ${ text.length } bytes` );
  }
  // a scene: a day and a night painting, the same square, and a small copy of each for its tile
  const jpeg = ( buf ) => { // the size of a JPEG picture, from its frame header
    if ( buf[ 0 ] !== 0xFF || buf[ 1 ] !== 0xD8 ) return null;
    for ( let i = 2; i + 9 < buf.length; ) {
      if ( buf[ i ] !== 0xFF ) return null;
      const mark = buf[ i + 1 ];
      if ( mark >= 0xC0 && mark <= 0xCF && mark !== 0xC4 && mark !== 0xC8 && mark !== 0xCC ) return { w: buf.readUInt16BE( i + 7 ), h: buf.readUInt16BE( i + 5 ) };
      i += 2 + buf.readUInt16BE( i + 2 );
    }
    return null;
  };
  const sheet = await read( 'css/themes.css' ), first = /\/\^\(([a-z0-9_|]+)\)\$\/\.test\(backdrop\)/.exec( await read( 'index.html' ) );
  for ( const scene of SCENES ) {
    const sizes = {};
    for ( const [ file, most ] of [ ...sceneFiles( scene ).map( ( f ) => [ f, 700 ] ), ...sceneFiles( scene ).map( ( f ) => [ small( f ), 30 ] ) ] ) {
      const res = await fetch( new URL( file, base ) ).catch( () => null );
      if ( ! res || ! res.ok ) { fail( 'files', `${ file } is not there (${ res ? res.status : 'no answer' })` ); continue; }
      const buf = Buffer.from( await res.arrayBuffer() ), size = jpeg( buf );
      if ( ! size ) { fail( 'files', `${ file } is not a JPEG picture` ); continue; }
      sizes[ file ] = size;
      if ( buf.length > most * 1024 ) fail( 'files', `${ file } is ${ Math.round( buf.length / 1024 ) } KB (at most ${ most } KB)` );
      if ( ! sheet.includes( file ) ) fail( 'files', `css/themes.css does not show ${ file }` );
      notes.push( `files ${ file }: ${ size.w } x ${ size.h }, ${ Math.round( buf.length / 1024 ) } KB` );
    }
    const [ day, night ] = sceneFiles( scene ).map( ( f ) => sizes[ f ] );
    if ( day && night && ( day.w !== night.w || day.h !== night.h || day.w !== day.h || day.w < 1536 ) ) fail( 'files', `${ scene }: its day and night picture must be the same square, 1536 px or more (${ day.w } x ${ day.h }, ${ night.w } x ${ night.h })` );
  }
  // the page's first script puts a saved background on before the first paint: it must know every name
  const known = first ? first[ 1 ].split( '|' ).sort().join() : '';
  if ( known !== [ 'cats', ...SCENES ].sort().join() ) fail( 'files', `the first script in index.html knows "${ known }", the backgrounds are ${ [ 'cats', ...SCENES ].join() }` );
  done( 'files' );
}

// ---- tokens -----------------------------------------------------------------------------------------
if ( run( 'tokens' ) ) {
  const { ctx, page } = await open( '?section=skull&lang=vi', 'portrait' );
  await addPictures( page, [ await picture( page, { squares: 75 } ) ] );
  for ( const b of BRIGHT ) {
    await setLook( page, 'default', b );
    const plain = await tokens( page ), c = plain.col, solid = c[ 'panel-solid' ];
    if ( Object.keys( plain.raw ).length < 20 ) fail( 'tokens', `only ${ Object.keys( plain.raw ).length } of the app's tokens were found` );
    for ( const back of [ 'cats', ...SCENES, 'own0' ] ) {
      const set = await setLook( page, back, b );
      if ( set.backdrop !== ( back === 'own0' ? 'own' : back ) ) { fail( 'tokens', `${ back } ${ b } was not put behind the model (${ set.backdrop })` ); continue; }
      const now = await tokens( page ), changed = Object.keys( plain.raw ).filter( ( k ) => now.raw[ k ] !== plain.raw[ k ] );
      if ( changed.length ) fail( 'tokens', `${ back } ${ b } changes ${ changed.map( ( k ) => `--${ k } (${ now.raw[ k ] }, without ${ plain.raw[ k ] })` ).slice( 0, 4 ).join( '; ' ) }` );
      // nothing is written straight on a picture
      const words = await bare( page );
      if ( words.length ) fail( 'tokens', `${ back } ${ b }: words stand bare on the background: ${ words.slice( 0, 4 ).join( ', ' ) }` );
      // the words shown while the model loads would stand on a scene or a picture: there they have a fill of their own
      if ( back !== 'cats' && /rgba\(\s*0,\s*0,\s*0,\s*0\s*\)|transparent/.test( await page.evaluate( () => getComputedStyle( document.getElementById( 'loading' ) ).backgroundColor ) ) ) fail( 'tokens', `${ back } ${ b }: the loading words have no fill of their own over the picture` );
    }
    // the app's own panels with a picture behind: text on a solid panel, and on the see-through panel over
    // the darkest and the lightest thing a picture can put behind it
    const pairs = [ [ 'text on a panel', c.text, solid, 7 ], [ 'muted text on a panel', c.muted, solid, 4.5 ], [ 'text on a pressed button', c[ 'on-text' ], c[ 'on-bg' ], 4.5 ], [ 'the blue link colour on a panel', c[ 'hl-ink' ], solid, 4.5 ], [ 'the focus ring on a panel', c.focus, solid, 3 ] ];
    for ( const [ g, under ] of [ [ 'black', [ 0, 0, 0 ] ], [ 'white', [ 255, 255, 255 ] ] ] ) { const p = over( c.panel, under ); pairs.push( [ `text on a see-through panel over ${ g }`, c.text, p, 7 ], [ `muted text on a see-through panel over ${ g }`, c.muted, p, 4.5 ] ); }
    for ( const [ what, a, bkg, min ] of pairs ) { const r = contrast( a, bkg ); notes.push( `tokens ${ b }: ${ what } ${ r.toFixed( 2 ) }:1` ); if ( r < min ) fail( 'tokens', `${ b }: ${ what } ${ r.toFixed( 2 ) }:1 (needs ${ min }:1)` ); }
  }
  // a scene's night picture is the dark one (the two files are not the wrong way round)
  for ( const scene of SCENES ) {
    const [ day, night ] = await page.evaluate( ( files ) => Promise.all( files.map( ( f ) => new Promise( ( ok ) => {
      const i = new Image(); i.onerror = () => ok( null );
      i.onload = () => { const c = document.createElement( 'canvas' ); c.width = c.height = 32; const x = c.getContext( '2d' ); x.drawImage( i, 0, 0, 32, 32 ); const d = x.getImageData( 0, 0, 32, 32 ).data; let sum = 0; for ( let k = 0; k < d.length; k += 4 ) sum += 0.2126 * d[ k ] + 0.7152 * d[ k + 1 ] + 0.0722 * d[ k + 2 ]; ok( sum / ( d.length / 4 ) / 255 ); };
      i.src = f;
    } ) ) ), sceneFiles( scene ).map( small ) );
    notes.push( `tokens ${ scene }: brightness of the day picture ${ day == null ? '?' : day.toFixed( 2 ) }, of the night picture ${ night == null ? '?' : night.toFixed( 2 ) }` );
    if ( day == null || night == null || night > 0.45 || day < night + 0.2 ) fail( 'tokens', `${ scene }: the night picture must be the dark one (brightness: day ${ day }, night ${ night })` );
  }
  if ( page.problems.length ) fail( 'tokens', page.problems.join( '; ' ) );
  await ctx.close();
  done( 'tokens' );
}

// ---- layout -----------------------------------------------------------------------------------------
if ( run( 'layout' ) ) {
  const tall = {}, named = {}; // the new rows' lines, how tall each is: { 'portrait what': { vi, en } }; the tiles' names in each language
  for ( const lang of [ 'vi', 'en' ] ) for ( const orient of [ 'portrait', 'landscape' ] ) {
    const { ctx, page } = await open( `?section=lower_limb&lang=${ lang }`, orient ), where = `${ lang } ${ orient }`;
    const p = await bonePoint( page );
    if ( p ) { await page.touchscreen.tap( p.x, p.y ); await page.waitForTimeout( 2500 ); } else fail( 'layout', 'no bone to tap' );
    await page.locator( '#btn-display' ).tap(); await page.waitForTimeout( 500 );
    const ref = {}, out = {};
    for ( const b of BRIGHT ) {
      await setLook( page, 'default', b );
      ref[ b ] = await boxes( page ); out[ b ] = await boxes( page, true );
      if ( ref[ b ].length < 40 ) fail( 'layout', `only ${ ref[ b ].length } controls found (${ where })` );
      await setLook( page, 'cats', b );
      const m = moved( ref[ b ], await boxes( page ) );
      if ( m.length ) fail( 'layout', `cats ${ b } ${ where }: ${ m.length } moved: ${ m.slice( 0, 3 ).join( '; ' ) }` );
    }
    // a scene adds its strength to the menu: nothing outside the menu moves
    for ( const scene of SCENES ) for ( const b of BRIGHT ) {
      const set = await setLook( page, scene, b );
      if ( set.backdrop !== scene ) fail( 'layout', `${ scene } was not put behind the model (${ b } ${ where })` );
      const m = moved( out[ b ], await boxes( page, true ) );
      if ( m.length ) fail( 'layout', `${ scene } ${ b } ${ where }: ${ m.length } moved outside the menu: ${ m.slice( 0, 3 ).join( '; ' ) }` );
    }
    // pictures of the student's own add tiles and a picture's controls to the menu: nothing outside it moves
    await addPictures( page, [ await picture( page, { top: '#7b4a8e', bottom: '#f08a5d' } ), await picture( page, { top: '#1f7a4d', bottom: '#2d6cdf' } ) ] );
    for ( const b of BRIGHT ) {
      const set = await setLook( page, 'own0', b );
      if ( ! set.shown ) fail( 'layout', `the student's picture was not put behind the model (${ b } ${ where })` );
      const m = moved( out[ b ], await boxes( page, true ) );
      if ( m.length ) fail( 'layout', `own picture ${ b } ${ where }: ${ m.length } moved outside the menu: ${ m.slice( 0, 3 ).join( '; ' ) }` );
    }
    // the new rows: in the page's language, no key left bare, no name cut short, every button a finger wide
    const rows = await page.evaluate( () => {
      const row = document.getElementById( 'backdrop-row' ), lines = {}, cut = [], small = [];
      const add = ( name, el ) => { if ( el && el.offsetParent ) lines[ name ] = Math.round( el.getBoundingClientRect().height ); };
      add( 'label', row.querySelector( '.menu-label' ) ); add( 'strength label', row.querySelector( '#own-row .menu-label' ) ); add( 'remove', row.querySelector( '#own-remove' ) ); add( 'note', row.querySelector( '.own-note' ) );
      row.querySelectorAll( '#backdrop-grid button' ).forEach( ( b, i ) => { const s = b.lastElementChild; add( 'tile ' + ( i + 1 ), b ); if ( s.scrollWidth > s.clientWidth + 0.5 ) cut.push( s.textContent ); } );
      row.querySelectorAll( '#calm-seg button' ).forEach( ( b ) => add( 'strength ' + b.dataset.calm, b ) );
      row.querySelectorAll( 'button' ).forEach( ( b ) => { if ( ! b.offsetParent ) return; const r = b.getBoundingClientRect(); if ( r.height < 43.5 || r.width < 43.5 ) small.push( ( b.id || b.dataset.backdrop || b.dataset.calm ) + ' ' + Math.round( r.width ) + 'x' + Math.round( r.height ) ); } );
      const menu = document.getElementById( 'display-menu' ), mr = menu.getBoundingClientRect();
      return { text: row.textContent.replace( /\s+/g, ' ' ).trim(), lines, cut, small, missing: [ ...( window.__skull.missingText || [] ) ], names: [ ...row.querySelectorAll( '#backdrop-grid button' ) ].map( ( b ) => b.textContent.trim() ),
        menu: { top: Math.round( mr.top ), bottom: Math.round( mr.bottom ), scrolls: menu.scrollHeight > menu.clientHeight + 1, screen: innerHeight } };
    } );
    if ( lang === 'en' && /[ăâđêôơưĂÂĐÊÔƠƯàáảãạèéẻẽẹìíỉĩịòóỏõọùúủũụỳýỷỹỵ]/.test( rows.text ) ) fail( 'layout', 'Vietnamese words in the English rows: ' + rows.text.slice( 0, 120 ) );
    if ( lang === 'vi' && /\b(Default|Cats|Picture|Add|Vivid|Medium|Soft|Remove|Wallpaper|Your)\b/.test( rows.text ) ) fail( 'layout', 'English words in the Vietnamese rows: ' + rows.text.slice( 0, 120 ) );
    if ( /[a-z]+_[a-z_]+/.test( rows.text ) || rows.missing.some( ( k ) => /^(backdrop|own|calm)_/.test( k ) ) ) fail( 'layout', `a bare text key in the new rows (${ where }): ${ rows.missing.join( ', ' ) } ${ rows.text.slice( 0, 80 ) }` );
    if ( rows.cut.length ) fail( 'layout', `a tile's name is cut short (${ where }): ${ rows.cut.join( ', ' ) }` );
    if ( rows.small.length ) fail( 'layout', `a button is smaller than a finger (${ where }): ${ rows.small.join( ', ' ) }` );
    if ( rows.names.length !== 5 + SCENES.length ) fail( 'layout', `the row has ${ rows.names.length } tiles with two pictures added (${ where }): ${ rows.names.join( ' | ' ) }` );
    named[ lang ] = rows.names;
    // the menu stays on the screen (it scrolls inside itself when it is taller)
    if ( rows.menu.bottom > rows.menu.screen || rows.menu.top < 0 ) fail( 'layout', `the Display menu runs off the screen (${ where }): ${ rows.menu.top } to ${ rows.menu.bottom } of ${ rows.menu.screen }` );
    for ( const [ k, v ] of Object.entries( rows.lines ) ) ( tall[ orient + ' ' + k ] ||= {} )[ lang ] = v;
    notes.push( `layout ${ where }: tiles ${ rows.names.join( ' | ' ) }; menu ${ rows.menu.top } to ${ rows.menu.bottom } of ${ rows.menu.screen }${ rows.menu.scrolls ? ', scrolls' : '' }` );
    if ( page.problems.length ) fail( 'layout', page.problems.join( '; ' ) );
    await ctx.close();
  }
  // every scene has its own name in each language
  SCENES.forEach( ( scene, i ) => { const vi = named.vi && named.vi[ 2 + i ], en = named.en && named.en[ 2 + i ]; if ( ! vi || ! en || vi === en ) fail( 'layout', `the scene ${ scene } is not named in both languages (${ vi } / ${ en })` ); } );
  // a Vietnamese line is never taller than the English one (it must not wrap where English fits)
  for ( const [ what, h ] of Object.entries( tall ) ) if ( h.vi > h.en ) fail( 'layout', `${ what }: the Vietnamese line is ${ h.vi } px tall, the English ${ h.en }` );
  done( 'layout' );
}

// ---- stage ------------------------------------------------------------------------------------------
if ( run( 'stage' ) ) {
  // where the picture stands (its layer's shift), the room the panels take from the stage, and the model's own shift;
  // slider: the spread's slider stands over the view buttons; up: the cats' own way up over it; clear: the room
  // between the cats' feet (20 of the board's 1600 units over its lower edge) and the uppermost of the two
  const place = ( page ) => page.evaluate( () => {
    const css = getComputedStyle( document.documentElement ), px = ( k ) => parseFloat( css.getPropertyValue( k ) ) || 0, layer = getComputedStyle( document.body, '::before' );
    const m = new DOMMatrix( layer.transform ), app = document.getElementById( 'app' ).getBoundingClientRect(), v = window.skullApp.viewer;
    const up = - ( parseFloat( String( layer.translate ).split( ' ' )[ 1 ] ) || 0 ), over = /calc\(100% - ([\d.]+)px\)/.exec( layer.backgroundPosition );
    const box = ( q ) => { const el = document.querySelector( q ); return el && el.getClientRects().length ? el.getBoundingClientRect() : null; }, slider = box( '#spread-amount' ), views = box( '#views .views-six' );
    const feet = app.height + m.m42 - up - ( over ? + over[ 1 ] : 0 ) - 20 * Math.max( app.width, app.height ) / 1600;
    return { x: m.m41, y: m.m42, l: px( '--stage-l' ), r: px( '--stage-r' ), b: px( '--stage-b' ), W: app.width, H: app.height, model: v.offsetGoal.x, up, slider: !! slider, clear: ( slider || views ).top - app.top - feet };
  } );
  const seat = ( s, name ) => { if ( s.clear < 4 || s.clear > 24 ) fail( 'stage', `${ name }: the cats' feet stand ${ Math.round( s.clear ) } px above the ${ s.slider ? 'slider' : 'view buttons' } (should be 4 to 24)` ); };
  // how much of the cats is in sight: the points of the free stage that change when they come (a paw print is too faint to count)
  const catsSeen = async ( page, at ) => {
    const shots = [];
    for ( const back of [ 'default', 'cats' ] ) { await setLook( page, back, 'light' ); shots.push( 'data:image/png;base64,' + ( await page.screenshot() ).toString( 'base64' ) ); }
    return page.evaluate( async ( [ shots, at ] ) => {
      const [ a, b ] = await Promise.all( shots.map( ( u ) => new Promise( ( ok ) => { const i = new Image(); i.onload = () => { const c = document.createElement( 'canvas' ); c.width = at.W; c.height = at.H; const x = c.getContext( '2d' ); x.drawImage( i, 0, 0, at.W, at.H ); ok( x.getImageData( 0, 0, at.W, at.H ).data ); }; i.src = u; } ) ) );
      let n = 0;
      for ( let y = 0; y < at.H - at.b; y ++ ) for ( let x = at.l; x < at.W - at.r; x ++ ) { const i = ( y * at.W + x ) * 4; if ( Math.abs( a[ i ] - b[ i ] ) + Math.abs( a[ i + 1 ] - b[ i + 1 ] ) + Math.abs( a[ i + 2 ] - b[ i + 2 ] ) > 60 ) n ++; }
      return 100 * n / ( ( at.W - at.l - at.r ) * ( at.H - at.b ) );
    }, [ shots, at ] );
  };
  const tapBone = async ( page ) => {
    const p = await bonePoint( page );
    if ( p ) { await page.touchscreen.tap( p.x, p.y ); await page.waitForTimeout( 2500 ); }
    if ( await page.evaluate( () => document.getElementById( 'card' ).hidden ) ) fail( 'stage', 'no part was picked, so no card opened' );
    else if ( ! ( await place( page ) ).slider ) fail( 'stage', 'the parts were not spread, so the slider did not come' );
  };
  const look = async ( page, where ) => {
    const seen = await catsSeen( page, await place( page ) );
    notes.push( `stage ${ where }: the cats in sight take ${ seen.toFixed( 1 ) } % of the free stage` );
    if ( seen < 1.5 ) fail( 'stage', `${ where }: the cats are hardly to be seen (${ seen.toFixed( 1 ) } % of the free stage; at least 1.5)` );
    for ( const back of [ 'cats', ...SCENES.slice( 0, 1 ), 'own0' ] ) {
      await setLook( page, back, 'light' );
      const s = await place( page ), name = `${ back }, ${ where }`, lift = back === 'cats' ? s.b : s.b / 2, all = JSON.stringify( s );
      if ( Math.abs( s.x - ( s.l - s.r ) / 2 ) > 0.6 || Math.abs( s.x - s.model ) > 1 ) fail( 'stage', `${ name }: the picture is not behind the middle of the stage, or not where the model is: ${ all }` );
      if ( Math.abs( s.y + lift ) > 0.6 ) fail( 'stage', `${ name }: the picture stands ${ Math.round( - s.y ) } px higher, should be ${ Math.round( lift ) }: ${ all }` );
      if ( s.x > s.l + 0.6 || s.x < - s.r - 0.6 || s.y > 0.6 || s.y < - s.b - 0.6 ) fail( 'stage', `${ name }: a strip of the stage is without the picture: ${ all }` );
      if ( back === 'cats' ) seat( s, name ); else if ( s.up ) fail( 'stage', `${ name }: only the cats go up over the slider: ${ all }` );
    }
  };
  // does the picture glide (for as long as the model does) or jump when this is done? (prop: its way with the
  // stage, or the cats' own way over the slider)
  const glides = async ( page, what, want, act, prop = 'transform' ) => {
    await page.evaluate( ( prop ) => {
      window.__glides = []; window.__glideProp = prop;
      if ( window.__glideWatch ) return;
      window.__glideWatch = true;
      const its = ( e ) => e.target === document.body && e.pseudoElement === '::before' && e.propertyName === window.__glideProp;
      document.addEventListener( 'transitionrun', ( e ) => {
        if ( ! its( e ) ) return;
        const a = document.getAnimations().find( ( x ) => x.transitionProperty === window.__glideProp && x.effect && x.effect.target === document.body );
        window.__glides.push( a ? a.effect.getTiming().duration : 0 );
      } );
      document.addEventListener( 'transitioncancel', ( e ) => { if ( its( e ) ) window.__glides.push( 'cut short' ); } );
    }, prop );
    const from = await place( page ); await act(); await page.waitForTimeout( 300 );
    // (counted in frames: a software renderer may need half a second for one)
    await page.evaluate( () => new Promise( ( ok ) => { let n = 0; const step = () => { if ( ++ n > 4 && ! document.getAnimations().some( ( a ) => a.effect && a.effect.target === document.body ) ) ok(); else requestAnimationFrame( step ); }; requestAnimationFrame( step ); } ) );
    const to = await place( page ), got = await page.evaluate( () => window.__glides.join( ' ms, ' ) );
    if ( prop === 'transform' ? from.x === to.x && from.y === to.y : from.up === to.up ) fail( 'stage', `${ what }: the picture did not move at all` );
    else if ( got !== want ) fail( 'stage', `${ what }: the picture ${ got ? 'glides for ' + got + ' ms' : 'jumps' } (should ${ want ? 'glide for ' + want + ' ms' : 'jump' })` );
  };
  const putBack = async ( page ) => { await page.tap( '#btn-apart' ); await page.waitForFunction( () => document.getElementById( 'spread-amount' ).hidden, null, { timeout: 20000 } ).catch( () => fail( 'stage', 'the parts put back: the slider stays' ) ); };
  for ( const orient of [ 'landscape', 'portrait', 'phone' ] ) {
    const { ctx, page } = await open( '?section=skull&lang=vi', orient );
    await addPictures( page, [ await picture( page, { top: '#7b4a8e', bottom: '#f08a5d' } ) ] );
    if ( orient === 'landscape' ) {
      await look( page, 'landscape, the list open' );
      await glides( page, 'the list folded away', '180', () => setList( page, false ) ); await look( page, 'landscape, the list away' );
      await tapBone( page ); await look( page, 'landscape, a card open' );
      await setList( page, true ); await page.waitForTimeout( 600 ); await look( page, 'landscape, the list and a card open' );
      await setLook( page, 'cats', 'light' ); await glides( page, 'the parts put back', '180', () => putBack( page ), 'translate' ); seat( await place( page ), 'cats, landscape, the parts put back' );
    } else {
      await look( page, orient );
      await tapBone( page ); await look( page, orient + ', a card open' );
      if ( orient === 'portrait' ) {
        await setLook( page, 'cats', 'light' ); if ( SCENES.length ) await glides( page, 'another background', '', () => page.evaluate( ( scene ) => window.skullApp.themes.setBackdrop( scene ), SCENES[ 0 ] ) );
        await glides( page, 'the iPad turned', '', () => page.setViewportSize( { width: 1080, height: 810 } ) ); await look( page, 'turned to landscape' );
        await page.emulateMedia( { reducedMotion: 'reduce' } ); await glides( page, 'the list folded away with "reduce motion"', '', () => setList( page, false ) );
        await setLook( page, 'cats', 'light' ); await glides( page, 'the parts put back with "reduce motion"', '', () => putBack( page ), 'translate' );
      }
    }
    if ( page.problems.length ) fail( 'stage', page.problems.join( '; ' ) );
    await ctx.close();
  }
  // nothing of it moves by itself from the first paint on: beside the list that opens with the page, with the
  // list folded away on an earlier visit, upright and on a phone
  for ( const [ orient, folded ] of [ [ 'landscape', false ], [ 'landscape', true ], [ 'portrait', false ], [ 'phone', false ] ] ) {
    const o = await openApp( browser, base, '?section=skull&lang=vi&backdrop=' + ( SCENES[ 0 ] || 'cats' ), orient, async ( page ) => page.addInitScript( ( folded ) => {
      if ( folded ) localStorage.setItem( 'skull.settings', JSON.stringify( { listFolded: true } ) );
      const seen = window.__places = [];
      const read = () => { if ( document.body ) { const at = getComputedStyle( document.body, '::before' ).transform; if ( at !== seen[ seen.length - 1 ] ) seen.push( at ); } requestAnimationFrame( read ); };
      requestAnimationFrame( read );
    }, folded ) );
    await dismissHints( o.page ); await o.page.waitForTimeout( 1200 );
    const seen = await o.page.evaluate( () => window.__places.map( ( m ) => m.replace( /matrix\(1, 0, 0, 1, |\)/g, '' ) ) );
    if ( seen.length !== 1 ) fail( 'stage', `${ orient }${ folded ? ', the list folded away' : '' }: the picture moved after the first paint: ${ seen.join( ' -> ' ) }` );
    await o.ctx.close();
  }
  done( 'stage' );
}

// ---- model and notes pictures -----------------------------------------------------------------------
if ( run( 'model' ) || run( 'notes' ) ) {
  for ( const v of views ) if ( ! VIEWS[ v ] ) fail( 'model', `there is no view "${ v }" (${ Object.keys( VIEWS ).join( ', ' ) })` );
  for ( const [ section, orient, outline, hard ] of views.map( ( v ) => VIEWS[ v ] ).filter( Boolean ) ) {
    const { ctx, page } = await open( `?section=${ section }&lang=vi&outline=${ outline }`, orient );
    const where = `${ section === 'skull' ? 'skull' : 'arm with muscles, ligaments, nerves' } ${ orient } outlines ${ outline ? 'on' : 'off' }`;
    const pics = run( 'notes' ) && section === 'skull' && !! outline, ref = { live: {}, pic: {} };
    const measure = async ( back, b, calm = null ) => {
      const set = await setLook( page, back, b, calm );
      const live = await clarity( page ), still = pics ? await notesPicture( page ) : null;
      return { set, live, still, pic: still ? await clarity( page, still.url ) : null };
    };
    for ( const b of BRIGHT ) {
      const r = await measure( 'default', b ); ref.live[ b ] = r.live; ref.pic[ b ] = r.pic;
      if ( r.live.points < 60 ) fail( 'model', `${ where }: only ${ r.live.points } points on the outline` );
      if ( r.pic && ( r.pic.points < 60 || r.pic.surface < 8 ) ) fail( 'notes', `${ where }: the notes picture could not be measured (${ r.pic.points } points, ${ r.pic.surface })` );
    }
    // "as clear as today": the weaker of the two looks without a picture (a little slack for the drawing's noise)
    const floor = ( set, k ) => Math.min( set.light[ k ], set.dark[ k ] ) - 0.5;
    notes.push( `${ where }: without a picture surface ${ ref.live.light.surface } / ${ ref.live.dark.surface }, ink ${ ref.live.light.ink } / ${ ref.live.dark.ink } (light / dark)${ ref.pic.light ? `; notes picture surface ${ ref.pic.light.surface } / ${ ref.pic.dark.surface }, ink ${ ref.pic.light.ink } / ${ ref.pic.dark.ink }` : '' }` );
    // a notes picture is the one made without a background picture: its corners are the page's two colours, and the model is as clear in it
    const notesSame = async ( r, name, b ) => {
      if ( ! r.still ) { if ( pics ) fail( 'notes', `${ name }: no notes picture was made` ); return; }
      const t = ( await tokens( page ) ).col;
      for ( const [ edge, key ] of [ [ 'top', 'bg1' ], [ 'bottom', 'bg2' ] ] ) for ( const px of r.still.corners[ edge ] ) if ( ! near( px, t[ key ], 14 ) ) fail( 'notes', `${ name }: the notes picture's ${ edge } corner is ${ px } (the page's --${ key } is ${ t[ key ].slice( 0, 3 ) })` );
      for ( const k of [ 'surface', 'ink' ] ) if ( Math.abs( r.pic[ k ] - ref.pic[ b ][ k ] ) > 0.5 ) fail( 'notes', `${ name }: in the notes picture the model's ${ k } is ${ r.pic[ k ] }, without a background picture ${ ref.pic[ b ][ k ] }` );
    };
    for ( const b of BRIGHT ) {
      const r = await measure( 'cats', b ), name = `cats ${ b }, ${ where }`;
      notes.push( `  cats ${ b }: surface ${ r.live.surface }, ink ${ r.live.ink }${ r.pic ? `; notes picture surface ${ r.pic.surface }, ink ${ r.pic.ink }` : '' }` );
      if ( r.set.backdrop !== 'cats' ) fail( 'model', `${ name }: the cats were not put behind the model` );
      if ( run( 'model' ) ) {
        if ( r.live.surface < floor( ref.live, 'surface' ) ) fail( 'model', `${ name }: the model against the background ${ r.live.surface } (needs ${ floor( ref.live, 'surface' ).toFixed( 1 ) })` );
        if ( outline && r.live.ink < floor( ref.live, 'ink' ) ) fail( 'model', `${ name }: the outline against the background ${ r.live.ink } (needs ${ floor( ref.live, 'ink' ).toFixed( 1 ) })` );
      }
      await notesSame( r, name, b );
    }
    // the least the model's edge may stand off a scene or a picture (see OWN_EDGE)
    const least = Math.round( Math.min( OWN_EDGE, 0.9 * Math.min( ref.live.light.edge, ref.live.dark.edge ) ) * 10 ) / 10;
    notes.push( `  without a picture the edge stands off by ${ ref.live.light.edge } / ${ ref.live.dark.edge } (light / dark); with a scene or a picture at least ${ least } is asked${ outline ? '' : ' (outlines off: told, not asked)' }` );
    // the app's own scenes, at their strongest (the thinnest veil) and their softest
    for ( const scene of SCENES ) for ( const b of BRIGHT ) {
      const line = [];
      for ( const calm of [ 'vivid', 'soft' ] ) {
        const r = await measure( scene, b, calm ), name = `${ scene } (${ calm }) ${ b }, ${ where }`;
        line.push( `${ calm } edge ${ r.live.edge } (surface ${ r.live.surface }, ink ${ r.live.ink })` );
        if ( r.set.backdrop !== scene ) { fail( 'model', `${ name }: the scene was not put behind the model` ); continue; }
        if ( run( 'model' ) && outline && r.live.edge < least ) fail( 'model', `${ name }: the model's edge against the scene ${ r.live.edge } (needs ${ least })` );
        if ( calm === 'vivid' ) await notesSame( r, name, b );
      }
      notes.push( `  ${ scene } ${ b }: ${ line.join( '; ' ) }` );
    }
    // the hardest pictures a student could choose: one in the model's own colour, black, white, a chessboard
    if ( hard ) {
      const bone = 'rgb(' + ref.live.light.inside.join( ',' ) + ')';
      const hardest = [ [ 'a picture in the model\'s colour', { top: bone } ], [ 'a black picture', { top: '#000' } ], [ 'a white picture', { top: '#fff' } ], [ 'a chessboard', { squares: 75 } ] ];
      const files = []; for ( const [ , how ] of hardest ) files.push( await picture( page, how ) );
      await addPictures( page, files );
      for ( let i = 0; i < hardest.length; i ++ ) for ( const b of BRIGHT ) {
        const line = [];
        for ( const calm of CALMS ) {
          const r = await measure( 'own' + i, b, calm ), name = `${ hardest[ i ][ 0 ] } (${ calm }) ${ b }, ${ where }`;
          line.push( `${ calm } edge ${ r.live.edge } (surface ${ r.live.surface }, ink ${ r.live.ink })` );
          if ( ! r.set.shown ) { fail( 'model', `${ name }: the picture was not put behind the model` ); continue; }
          if ( run( 'model' ) && outline && r.live.edge < least ) fail( 'model', `${ name }: the model's edge against the picture ${ r.live.edge } (needs ${ least })` );
          if ( calm === 'medium' ) await notesSame( r, name, b );
        }
        notes.push( `  ${ hardest[ i ][ 0 ] } ${ b }: ${ line.join( '; ' ) }` );
      }
    }
    if ( page.problems.length ) fail( 'model', page.problems.join( '; ' ) );
    await ctx.close();
  }
  done( 'model', 'notes' );
}

// ---- the student's own pictures, the untouched page, the first paint ------------------------------
if ( run( 'own' ) || run( 'plain' ) || run( 'boot' ) ) {
  // (hold=0: a change of region brings up the page's cover, which `boot` looks at; else the old page's picture stays there, js/next_view.js)
  const { ctx, page } = await open( '?section=skull&lang=vi&bg=light&hold=0', 'portrait' );
  const state = () => page.evaluate( async () => {
    const r = document.documentElement, dbs = indexedDB.databases ? await indexedDB.databases() : [];
    return { backdrop: r.getAttribute( 'data-backdrop' ), calm: r.getAttribute( 'data-calm' ), own: r.style.getPropertyValue( '--bg-own' ), glide: r.hasAttribute( 'data-glide' ), slider: r.hasAttribute( 'data-slider' ),
      layer: getComputedStyle( document.body, '::before' ).content,
      layers: ( ( v ) => { let depth = 0, n = 1; for ( const ch of v ) { if ( ch === '(' ) depth ++; else if ( ch === ')' ) depth --; else if ( ch === ',' && ! depth ) n ++; } return n; } )( getComputedStyle( document.body ).backgroundImage ), dbs: dbs.map( ( d ) => d.name + '@' + d.version ).sort(), settings: localStorage.getItem( 'skull.settings' ) };
  } );
  const first = await state();
  if ( run( 'plain' ) ) {
    if ( first.backdrop || first.calm || first.own || first.glide || first.slider ) fail( 'plain', 'a page with no background chosen carries a mark: ' + JSON.stringify( first ) );
    if ( first.layers !== 2 || first.layer !== 'none' ) fail( 'plain', `the page's background has ${ first.layers } layers with no background chosen (the app's own has 2), and a picture's layer on it: ${ first.layer }` );
    if ( first.dbs.some( ( d ) => d.startsWith( 'appearance' ) ) ) fail( 'plain', 'the pictures\' database was made before any picture was chosen: ' + first.dbs.join( ', ' ) );
    if ( /backdrop/.test( first.settings || '' ) ) fail( 'plain', 'a background was written before one was chosen: ' + first.settings );
  }
  if ( run( 'own' ) ) {
    const study = first.dbs.filter( ( d ) => d.startsWith( 'study' ) ).join();
    const A = { top: [ 123, 74, 142 ], file: await picture( page, { top: '#7b4a8e', bottom: '#f08a5d' } ) }, B = { top: [ 31, 122, 77 ], file: await picture( page, { top: '#1f7a4d', bottom: '#2d6cdf' } ) };
    // the colour at the top of the picture now behind the model, and what the menu shows
    const look = () => page.evaluate( async () => {
      const t = window.skullApp.themes, r = document.documentElement, out = { backdrop: r.getAttribute( 'data-backdrop' ), calm: r.getAttribute( 'data-calm' ), place: t.picId ? t.pics.indexOf( t.picId ) : - 1, top: null };
      if ( t.shown ) { const im = await new Promise( ( ok ) => { const i = new Image(); i.onload = () => ok( i ); i.src = t.own.url; } ); const c = document.createElement( 'canvas' ); c.width = c.height = 4; const x = c.getContext( '2d' ); x.drawImage( im, 0, 0, im.width, 16, 0, 0, 4, 4 ); out.top = [ ...x.getImageData( 1, 1, 1, 1 ).data ].slice( 0, 3 ); }
      out.row = ! document.getElementById( 'own-row' ).hidden; out.remove = ! document.getElementById( 'own-remove' ).hidden; out.strength = document.querySelector( '#calm-seg button[aria-pressed="true"]' )?.dataset.calm;
      const tiles = [ ...document.querySelectorAll( '#backdrop-grid button' ) ];
      out.tiles = tiles.map( ( b ) => b.textContent.trim().replace( /^\+/, '' ) ).join( ' | ' );
      out.pressed = tiles.filter( ( b ) => b.getAttribute( 'aria-pressed' ) === 'true' ).map( ( b ) => b.textContent.trim() ).join();
      out.small = tiles.filter( ( b ) => b.classList.contains( 'own' ) ).map( ( b ) => /url\(/.test( b.firstElementChild.style.backgroundImage ) ? 1 : 0 ).join( '' );
      return out;
    } );
    const is = ( got, pic ) => !! got.top && near( got.top, pic.top, 14 );
    const tap = async ( sel ) => { await page.locator( sel ).tap(); await page.waitForTimeout( 500 ); };
    const ownTile = ( n ) => `#backdrop-grid button.own >> nth=${ n }`;
    const behind = ( what ) => page.waitForFunction( () => document.documentElement.getAttribute( 'data-backdrop' ) === 'own', null, { timeout: 15000 } ).then( () => page.waitForTimeout( 400 ), () => fail( 'own', what ) );
    const kept = () => page.evaluate( async () => { const d = await new Promise( ( ok ) => { const r = indexedDB.open( 'appearance' ); r.onsuccess = () => ok( r.result ); } ); const keys = await new Promise( ( ok ) => { const q = d.transaction( 'files' ).objectStore( 'files' ).getAllKeys(); q.onsuccess = () => ok( q.result ); } ); d.close(); return keys.map( ( k ) => k.replace( /:.*/, '' ) ).sort().join(); } );
    const tile = ( v ) => `#backdrop-grid button[data-backdrop="${ v }"]`;
    // the tiles as they stand: the plain page, the cats, the scenes, then the student's pictures, then "add"
    const names = await page.evaluate( ( scenes ) => scenes.map( ( v ) => { const b = document.querySelector( `#backdrop-grid button[data-backdrop="${ v }"]` ); return b ? b.textContent.trim() : '(no tile)'; } ), SCENES );
    const row = ( ...own ) => [ 'Mặc định', 'Mèo', ...names, ...own, 'Thêm ảnh' ].join( ' | ' );
    await tap( '#btn-display' );
    let got = await look();
    if ( got.tiles !== row() || got.pressed !== 'Mặc định' || got.row ) fail( 'own', 'the row before any picture: ' + JSON.stringify( got ) );
    // a scene is one tap away; it has a strength of its own and nothing to remove
    for ( const [ i, scene ] of SCENES.entries() ) {
      await tap( tile( scene ) ); got = await look();
      if ( got.backdrop !== scene || got.pressed !== names[ i ] || ! got.row || got.remove || got.strength !== 'medium' || got.calm ) fail( 'own', `the scene ${ scene } after one tap: ` + JSON.stringify( got ) );
    }
    if ( SCENES.length ) {
      const scene = SCENES[ 0 ];
      await tap( tile( scene ) ); await tap( '#calm-seg button[data-calm="soft"]' ); got = await look();
      if ( got.backdrop !== scene || got.calm !== 'soft' || got.strength !== 'soft' ) fail( 'own', `the scene ${ scene } made soft: ` + JSON.stringify( got ) );
      // the cats have no strength; the scene's comes back with it
      await tap( tile( 'cats' ) ); got = await look();
      if ( got.backdrop !== 'cats' || got.calm || got.row ) fail( 'own', 'the cats after a soft scene: ' + JSON.stringify( got ) );
      await tap( tile( scene ) ); got = await look();
      if ( got.backdrop !== scene || got.calm !== 'soft' ) fail( 'own', `the scene ${ scene } did not keep its strength: ` + JSON.stringify( got ) );
      // back at "medium" and on the plain page nothing of it is left on the device
      await tap( '#calm-seg button[data-calm="medium"]' ); await tap( tile( 'default' ) ); got = await look();
      const left = ( await state() ).settings;
      if ( got.backdrop || got.calm || got.row || /backdrop/.test( left || '' ) ) fail( 'own', 'the plain page after a scene: ' + JSON.stringify( got ) + ' settings: ' + left );
    }
    // two pictures chosen in one go: two tiles, the first is behind the model
    await addPictures( page, [ A.file, B.file ] ); await behind( 'the first picture chosen was not put behind the model' );
    got = await look();
    if ( got.tiles !== row( 'Ảnh 1', 'Ảnh 2' ) || got.pressed !== 'Ảnh 1' || ! is( got, A ) || ! got.row || ! got.remove || got.strength !== 'medium' || got.small !== '11' ) fail( 'own', 'after two pictures were added in one go: ' + JSON.stringify( got ) );
    await tap( '#calm-seg button[data-calm="soft"]' );
    // one tap to the second picture, which has its own strength
    await tap( ownTile( 1 ) ); await behind( 'the second picture was not put behind the model' ); got = await look();
    if ( ! is( got, B ) || got.pressed !== 'Ảnh 2' || got.calm || got.strength !== 'medium' ) fail( 'own', 'the second picture does not show at its own strength: ' + JSON.stringify( got ) );
    await tap( '#calm-seg button[data-calm="vivid"]' );
    await tap( ownTile( 0 ) ); await behind( 'the first picture did not come back' ); got = await look();
    if ( ! is( got, A ) || got.calm !== 'soft' ) fail( 'own', 'back on the first picture: ' + JSON.stringify( got ) );
    // the cats and the plain page are one tap away, and the pictures stay in the row
    await tap( tile( 'cats' ) ); got = await look();
    if ( got.backdrop !== 'cats' || got.row || got.pressed !== 'Mèo' || got.small !== '11' ) fail( 'own', 'the cats after a picture: ' + JSON.stringify( got ) );
    await tap( tile( 'default' ) ); got = await look();
    if ( got.backdrop || got.row || got.pressed !== 'Mặc định' ) fail( 'own', 'the plain page after the cats: ' + JSON.stringify( got ) );
    await tap( ownTile( 0 ) ); await behind( 'the first picture did not come back after the plain page' );
    // all of it is kept over a reload, in the pictures' own database
    await page.reload(); await loaded( page ); await behind( 'the picture did not come back after a reload' ); await page.waitForTimeout( 1200 );
    const back = await state(), lit = await clarity( page ); got = await look();
    if ( back.backdrop !== 'own' || ! back.own || back.calm !== 'soft' || ! is( got, A ) ) fail( 'own', 'the picture or its strength was not kept over a reload: ' + JSON.stringify( back ) + ' ' + JSON.stringify( got ) );
    if ( ! back.dbs.some( ( d ) => d.startsWith( 'appearance@' ) ) ) fail( 'own', 'the pictures are not in their own database: ' + back.dbs.join( ', ' ) );
    if ( back.dbs.filter( ( d ) => d.startsWith( 'study' ) ).join() !== study ) fail( 'own', `the study database changed: ${ study } -> ${ back.dbs.join( ', ' ) }` );
    notes.push( `own picture after a reload (soft, light): surface ${ lit.surface }, ink ${ lit.ink }` );
    let keys = await kept();
    if ( keys !== 'background,background,thumb,thumb' ) fail( 'own', 'kept in the pictures\' database: ' + keys );
    await tap( '#btn-display' ); got = await look();
    if ( got.tiles !== row( 'Ảnh 1', 'Ảnh 2' ) || got.small !== '11' ) fail( 'own', 'the row after a reload: ' + JSON.stringify( got ) );
    await tap( ownTile( 1 ) ); await behind( 'the second picture did not come back after a reload' ); got = await look();
    if ( ! is( got, B ) || got.calm !== 'vivid' ) fail( 'own', 'after a reload the second picture: ' + JSON.stringify( got ) );
    // taking one picture away leaves the other
    await tap( '#own-remove' ); got = await look(); keys = await kept();
    if ( got.backdrop || got.row || got.tiles !== row( 'Ảnh 1' ) || got.pressed !== 'Mặc định' || keys !== 'background,thumb' ) fail( 'own', 'one picture was not taken away alone: ' + JSON.stringify( got ) + ' kept: ' + keys );
    await tap( ownTile( 0 ) ); await behind( 'the first picture went with the second' ); got = await look();
    if ( ! is( got, A ) || got.calm !== 'soft' ) fail( 'own', 'the first picture is not the one shown after the second was removed: ' + JSON.stringify( got ) );
    await tap( '#own-remove' ); got = await look(); keys = await kept();
    const end = await state();
    if ( got.backdrop || got.row || keys || got.tiles !== row() || /backdrop/.test( end.settings || '' ) ) fail( 'own', 'the last picture was not removed: ' + JSON.stringify( got ) + ' kept: ' + keys + ' settings: ' + end.settings );
    // a file that is not a picture is turned down with a message, and adds nothing
    await page.locator( '#own-file' ).setInputFiles( [ { name: 'notes.jpg', mimeType: 'image/jpeg', buffer: Buffer.from( 'not a picture' ) } ] );
    await page.waitForFunction( () => { const n = document.getElementById( 'notice' ); return n && ! n.hidden && n.textContent.trim(); }, null, { timeout: 15000 } ).catch( () => fail( 'own', 'no message for a file that is not a picture' ) );
    got = await look();
    const said = await page.evaluate( () => document.getElementById( 'notice' ).textContent.trim() );
    if ( said !== 'Có ảnh không mở được.' || got.tiles !== row() || got.backdrop ) fail( 'own', `a file that is not a picture: "${ said }" ${ JSON.stringify( got ) }` );
    await tap( '#btn-display' ).catch( () => {} );
  }
  if ( run( 'boot' ) ) {
    // what is saved on the device is on <html> as soon as the page's body begins (its first script has run,
    // no module has): the cats, and each scene at its strength
    await page.addInitScript( () => { new MutationObserver( ( list, o ) => {
      if ( ! document.body ) return;
      o.disconnect(); const r = document.documentElement;
      window.__backdropAtStart = [ r.getAttribute( 'data-backdrop' ), r.getAttribute( 'data-calm' ), window.skullApp ? 'the app had started' : null ].join();
    } ).observe( document, { childList: true, subtree: true } ); } );
    for ( const [ back, calm ] of [ [ 'cats', null ], ...SCENES.map( ( scene, i ) => [ scene, i % 2 ? 'vivid' : 'soft' ] ) ] ) {
      await page.evaluate( ( [ back, calm ] ) => { const t = window.skullApp.themes; t.setBackdrop( back ); if ( calm ) t.setCalm( calm ); }, [ back, calm ] );
      await page.reload(); await loaded( page );
      const at = await page.evaluate( () => window.__backdropAtStart ), want = [ back, calm, null ].join();
      if ( at !== want ) fail( 'boot', `the saved ${ back } was not on the page before the first paint ("${ at }", should be "${ want }")` );
    }
    // both pictures of a scene are fetched soon after the start, so a change of look swaps them at once
    const last = SCENES[ SCENES.length - 1 ];
    if ( last && ! await page.waitForFunction( ( files ) => files.every( ( f ) => performance.getEntriesByType( 'resource' ).some( ( e ) => e.name.endsWith( f ) && e.responseEnd > 0 ) ), sceneFiles( last ), { timeout: 30000 } ).then( () => true, () => false ) ) fail( 'boot', `the ${ last }'s day and night picture are not both there after the start` );
    // a change of region goes through the page's own cover (index.html) and a new load: with a background
    // saved, the cover comes up, the other region opens, the cover goes, and the background was there from the start
    const from = await page.evaluate( () => window.skullApp.section.id );
    const want = await page.evaluate( () => [ document.documentElement.getAttribute( 'data-backdrop' ), document.documentElement.getAttribute( 'data-calm' ), null ].join() );
    await openRegions( page );
    const rows = await page.evaluate( () => [ ...document.querySelectorAll( '.picker-list .picker-row[data-region]' ) ].filter( ( b ) => b.offsetParent && ! b.classList.contains( 'soon' ) ).map( ( b ) => [ b.dataset.region, b.getAttribute( 'aria-checked' ) === 'true' ] ) );
    const to = ( rows.find( ( [ r, on ] ) => ! on && r === 'pelvis' ) || rows.find( ( [ , on ] ) => ! on ) || [] )[ 0 ];
    if ( ! to ) fail( 'boot', 'the region picker offers no other region: ' + JSON.stringify( rows ) );
    else {
      const row = ( r ) => `.picker-list .picker-row[data-region="${ r }"]`;
      await page.locator( row( to ) ).tap(); await page.waitForTimeout( 300 );
      for ( const [ r, on ] of rows ) if ( on ) { await page.locator( row( r ) ).tap(); await page.waitForTimeout( 300 ); }
      await page.locator( '.picker-go' ).tap();
      const cover = await page.waitForSelector( '#switch-cover', { state: 'attached', timeout: 20000 } ).then( () => true, () => false );
      await page.waitForFunction( ( from ) => window.skullApp && window.skullApp.section && window.skullApp.section.id !== from, from, { timeout: 120000 } ).catch( () => {} );
      await loaded( page ).catch( () => {} ); await page.waitForTimeout( 1500 );
      const after = await page.evaluate( () => ( { section: window.skullApp && window.skullApp.section && window.skullApp.section.id, start: window.__backdropAtStart, cover: !! document.getElementById( 'switch-cover' ) } ) );
      if ( ! cover ) fail( 'boot', `a change of region (${ from } to ${ to }) did not bring up the page's cover` );
      if ( ! after.section || after.section === from ) fail( 'boot', `a change of region (${ from } to ${ to }) with a background on did not open the other region (${ after.section })` );
      else if ( after.start !== want ) fail( 'boot', `after a change of region the saved background was not on the page before the first paint ("${ after.start }", should be "${ want }")` );
      if ( after.cover ) fail( 'boot', 'after a change of region the cover stays over the page' );
      notes.push( `boot: a change of region ${ from } to ${ after.section } with ${ want.split( ',' )[ 0 ] } on: cover ${ cover ? 'shown' : 'not shown' }, gone after the load: ${ ! after.cover }` );
    }
  }
  if ( page.problems.length ) fail( 'own', page.problems.join( '; ' ) );
  await ctx.close();
  if ( run( 'boot' ) ) {
    // the address's own choice shows a background on a device that never chose one, and is not written
    for ( const back of [ 'cats', ...SCENES.slice( - 1 ) ] ) {
      const o = await openApp( browser, base, '?section=skull&lang=vi&backdrop=' + back, 'portrait' );
      const at = await o.page.evaluate( () => ( { backdrop: document.documentElement.getAttribute( 'data-backdrop' ), pressed: document.querySelector( '#backdrop-grid button[aria-pressed="true"]' )?.dataset.backdrop, settings: localStorage.getItem( 'skull.settings' ) } ) );
      if ( at.backdrop !== back || at.pressed !== back ) fail( 'boot', `backdrop=${ back } in the address does not show it: ` + JSON.stringify( at ) );
      if ( /backdrop/.test( at.settings || '' ) ) fail( 'boot', 'the address\'s choice was written to the device: ' + at.settings );
      if ( o.page.problems.length ) fail( 'boot', o.page.problems.join( '; ' ) );
      await o.ctx.close();
    }
  }
  done( 'own', 'plain', 'boot' );
}

await browser.close();
if ( site ) await site.close();
if ( args.includes( '--numbers' ) || fails.length ) for ( const n of notes ) console.log( n );
for ( const f of fails ) console.log( 'FAIL', f );
console.log( 'THEMES: ' + ( fails.length ? `FAIL (${ fails.length })` : 'PASS' ) );
process.exit( fails.length ? 1 : 0 );
