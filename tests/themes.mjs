// Release check for themes (person 2026-12-21: users can change the theme and the background).
// A theme may change colours and the background only, and the model must stay as clear as it is today:
//   tokens   every theme, day and night: text readable on its panels (WCAG contrast), and the selection
//            blue, the gold and the focus colour exactly as without a theme
//   layout   under every theme each control stands exactly where it stands without one (VI and EN, with a
//            part card and the Display menu open): nothing wraps, grows or moves
//   model    along the model's outline, the bone against the background and the ink line against the
//            background are at least as clear as the weaker of today's two looks (light, dark); outlines on
//            and off, upright and sideways, bones alone and a view with muscles, ligaments and nerves
//   notes    a 3D picture taken for notes has the theme's two colours and no scenery, and the model is as
//            clear in it
//   own      each theme takes a picture of the student's own and brings it back (one tap apart, and after a
//            reload), kept in the pictures' own database, removed one at a time;
//            the study database (notes, progress) is as it was
//   plain    a page with no theme chosen is untouched (no marks on <html>, the app's own background)
//   boot     a saved theme is on the page before the first paint (no flash of the default look)
// usage: node tests/themes.mjs [--site DIR | --url URL] [--only tokens,layout,...]   -> "THEMES: PASS|FAIL"
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadPlaywright, serve, openApp, launchArgs, dismissHints, bonePoint } from './ipad/lib.mjs';

const args = process.argv.slice( 2 ), arg = ( k ) => { const i = args.indexOf( k ); return i >= 0 ? args[ i + 1 ] : null; };
const only = arg( '--only' ) ? arg( '--only' ).split( ',' ) : null;
const SKINS = [ 'comic', 'sky', 'meadow' ], BRIGHT = [ 'light', 'dark' ];
const PICTURES = SKINS.flatMap( ( s ) => [ `themes/${ s }_day.svg`, `themes/${ s }_night.svg` ] );
const MUSCLE_VIEW = 'mix-upper_limb--bone-muscle-ligament-nerve';

const { chromium } = loadPlaywright();
const site = arg( '--url' ) ? null : await serve( arg( '--site' ) || path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..' ) );
const base = arg( '--url' ) || site.url;
const browser = await chromium.launch( { args: launchArgs( args.includes( '--gpu' ) ) } );
const fails = [], notes = [];
const fail = ( check, text ) => { fails.push( check + ': ' + text ); };

// ---- in the page ------------------------------------------------------------------------------------
// the look as a student sets it: the brightness switch and the theme tile (their own handlers)
const setLook = ( page, skin, bright ) => page.evaluate( async ( [ skin, bright, pictures ] ) => {
  document.querySelector( `#theme-seg button[data-theme="${ bright }"]` ).click();
  window.skullApp.themes.setSkin( skin );
  window.skullApp.themes.setArt( 'theme' );
  // the theme's pictures are in before anything is measured
  await Promise.all( pictures.map( ( u ) => new Promise( ( ok ) => { const i = new Image(); i.onload = i.onerror = ok; i.src = u; } ) ) );
  await new Promise( ( r ) => requestAnimationFrame( () => requestAnimationFrame( r ) ) );
}, [ skin, bright, PICTURES ] ).then( () => page.waitForTimeout( 350 ) );

const tokens = ( page ) => page.evaluate( () => {
  const cs = getComputedStyle( document.documentElement ), out = {};
  for ( const k of [ 'bg1', 'bg2', 'panel', 'panel-solid', 'line', 'text', 'muted', 'hover', 'on-bg', 'on-text', 'hl', 'hl-ink', 'accent', 'focus' ] ) out[ k ] = cs.getPropertyValue( '--' + k ).trim();
  // any CSS colour as [ r, g, b, a ], read back from a canvas
  const c = document.createElement( 'canvas' ); c.width = c.height = 1; const x = c.getContext( '2d', { willReadFrequently: true } );
  const rgba = ( v ) => { x.clearRect( 0, 0, 1, 1 ); x.fillStyle = '#000'; x.fillStyle = v; x.fillRect( 0, 0, 1, 1 ); const d = x.getImageData( 0, 0, 1, 1 ).data; return [ d[ 0 ], d[ 1 ], d[ 2 ], d[ 3 ] / 255 ]; };
  const col = {}; for ( const k of Object.keys( out ) ) col[ k ] = rgba( out[ k ] );
  return { raw: out, col };
} );
const lum = ( [ r, g, b ] ) => { const f = ( u ) => { u /= 255; return u <= 0.04045 ? u / 12.92 : ( ( u + 0.055 ) / 1.055 ) ** 2.4; }; return 0.2126 * f( r ) + 0.7152 * f( g ) + 0.0722 * f( b ); };
const over = ( top, under ) => top.slice( 0, 3 ).map( ( v, i ) => v * top[ 3 ] + under[ i ] * ( 1 - top[ 3 ] ) ); // a see-through colour on a solid one
const contrast = ( a, b ) => { const la = lum( a ), lb = lum( b ); return ( Math.max( la, lb ) + 0.05 ) / ( Math.min( la, lb ) + 0.05 ); };

// where every control stands: its box, by its place in the page
const boxes = ( page ) => page.evaluate( () => {
  const out = [];
  document.querySelectorAll( '#app button, #app a, #app [data-t], #app h2, #app h3, #app p, #app dt, #app dd, #app li' ).forEach( ( el, i ) => {
    if ( ! el.offsetParent ) return;
    const r = el.getBoundingClientRect();
    if ( r.width < 1 || r.height < 1 ) return;
    out.push( [ i, el.id || el.className || el.tagName, Math.round( r.left * 2 ) / 2, Math.round( r.top * 2 ) / 2, Math.round( r.width * 2 ) / 2, Math.round( r.height * 2 ) / 2 ] );
  } );
  return out;
} );

// How clearly the model stands off what is behind it, along its outline (colour difference, CIE76 dE):
// "surface" = the model 9 px inside its edge against the background 9 px outside; "ink" = the edge
// itself (the outline) against the background. picture: null = the page as shown, else a notes picture
// (a JPEG data URL) whose own outline notesPicture() has just noted.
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
    const surf = [], ink = [];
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
      const out = lab( ( oy * W + ox ) * 4 );
      surf.push( dE( out, lab( ( iy * W + ix ) * 4 ) ) );
      // the outline: the darkest of the first pixels inside the edge
      let line = null;
      for ( const k of [ 0.5, 1.5, 2.5, 3.5 ] ) { const q = lab( ( Math.round( y - ny * k ) * W + Math.round( x0 - nx * k ) ) * 4 ); if ( ! line || q[ 0 ] < line[ 0 ] ) line = q; }
      ink.push( dE( out, line ) );
    }
    const p10 = ( a ) => { a = [ ...a ].sort( ( u, v ) => u - v ); return a.length ? Math.round( a[ Math.floor( a.length * 0.1 ) ] * 10 ) / 10 : 0; };
    return { points: surf.length, surface: p10( surf ), ink: p10( ink ) };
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
const near = ( a, b, tol ) => Math.max( ...a.map( ( v, i ) => Math.abs( v - b[ i ] ) ) ) <= tol;
const run = ( name ) => ! only || only.includes( name );
const open = async ( query, orient ) => { const o = await openApp( browser, base, query, orient ); await dismissHints( o.page ); return o; };

// ---- tokens -----------------------------------------------------------------------------------------
if ( run( 'tokens' ) ) {
  const { ctx, page } = await open( '?section=skull&lang=vi', 'portrait' );
  const plain = {};
  for ( const b of BRIGHT ) { await setLook( page, 'default', b ); plain[ b ] = await tokens( page ); }
  // the look without a theme is measured too: the student's own picture can sit behind it
  for ( const skin of [ 'default', ...SKINS ] ) for ( const b of BRIGHT ) {
    await setLook( page, skin, b );
    const t = await tokens( page ), c = t.col, name = ( skin === 'default' ? 'no theme' : skin ) + ' ' + b, solid = c[ 'panel-solid' ];
    for ( const k of [ 'hl', 'hl-ink', 'accent', 'focus' ] ) if ( t.raw[ k ] !== plain[ b ].raw[ k ] ) fail( 'tokens', `${ name } changes --${ k } (${ t.raw[ k ] }, without a theme ${ plain[ b ].raw[ k ] })` );
    const pairs = [ [ 'text on a panel', c.text, solid, 7 ], [ 'muted text on a panel', c.muted, solid, 4.5 ], [ 'text on a pressed button', c[ 'on-text' ], c[ 'on-bg' ], 4.5 ], [ 'the blue link colour on a panel', c[ 'hl-ink' ], solid, 4.5 ], [ 'the focus ring on a panel', c.focus, solid, 3 ] ];
    // the see-through panel over the background's two colours
    for ( const g of [ 'bg1', 'bg2' ] ) { const p = over( c.panel, c[ g ] ); pairs.push( [ `text on a panel over --${ g }`, c.text, p, 7 ], [ `muted text on a panel over --${ g }`, c.muted, p, 4.5 ] ); }
    // ... and over the darkest and the lightest thing a picture can put behind it (scenery, the student's own picture)
    for ( const [ g, under ] of [ [ 'black', [ 0, 0, 0 ] ], [ 'white', [ 255, 255, 255 ] ] ] ) { const p = over( c.panel, under ); pairs.push( [ `text on a panel over ${ g }`, c.text, p, 7 ], [ `muted text on a panel over ${ g }`, c.muted, p, 4.5 ] ); }
    for ( const [ what, a, bkg, min ] of pairs ) { const r = contrast( a, bkg ); notes.push( `tokens ${ name }: ${ what } ${ r.toFixed( 2 ) }:1` ); if ( r < min ) fail( 'tokens', `${ name }: ${ what } ${ r.toFixed( 2 ) }:1 (needs ${ min }:1)` ); }
  }
  if ( page.problems.length ) fail( 'tokens', page.problems.join( '; ' ) );
  await ctx.close();
  console.log( 'tokens', fails.some( ( f ) => f.startsWith( 'tokens' ) ) ? 'FAIL' : 'ok' );
}

// ---- layout -----------------------------------------------------------------------------------------
if ( run( 'layout' ) ) {
  for ( const lang of [ 'vi', 'en' ] ) for ( const orient of [ 'portrait', 'landscape' ] ) {
    const { ctx, page } = await open( `?section=lower_limb&lang=${ lang }`, orient );
    const p = await bonePoint( page );
    if ( p ) { await page.touchscreen.tap( p.x, p.y ); await page.waitForTimeout( 2500 ); } else fail( 'layout', 'no bone to tap' );
    await page.locator( '#btn-display' ).tap(); await page.waitForTimeout( 500 );
    for ( const b of BRIGHT ) {
      await setLook( page, 'default', b );
      const ref = await boxes( page );
      for ( const skin of SKINS ) {
        await setLook( page, skin, b );
        const got = await boxes( page ), moved = [];
        if ( got.length !== ref.length ) moved.push( `${ got.length } controls, ${ ref.length } without a theme` );
        else for ( let i = 0; i < ref.length; i ++ ) if ( ref[ i ].join() !== got[ i ].join() ) moved.push( `${ ref[ i ][ 1 ] } ${ ref[ i ].slice( 2 ).join( ',' ) } -> ${ got[ i ].slice( 2 ).join( ',' ) }` );
        if ( moved.length ) fail( 'layout', `${ skin } ${ b } ${ lang } ${ orient }: ${ moved.length } moved: ${ moved.slice( 0, 3 ).join( '; ' ) }` );
      }
      if ( ref.length < 40 ) fail( 'layout', `only ${ ref.length } controls found (${ lang } ${ orient })` );
    }
    // the new rows are in the page's language, with no key left bare
    const words = await page.evaluate( () => ( { text: [ ...document.querySelectorAll( '#skin-row, #art-row' ) ].map( ( e ) => e.textContent ).join( ' ' ), missing: [ ...( window.__skull.missingText || [] ) ] } ) );
    if ( lang === 'en' && /[ăâđêôơưĂÂĐÊÔƠƯàáảãạèéẻẽẹìíỉĩịòóỏõọùúủũụỳýỷỹỵ]/.test( words.text ) ) fail( 'layout', 'Vietnamese words in the English rows: ' + words.text.replace( /\s+/g, ' ' ).trim().slice( 0, 120 ) );
    if ( /[a-z]+_[a-z_]+/.test( words.text ) || words.missing.some( ( k ) => /^(skin|art|own|calm)_/.test( k ) ) ) fail( 'layout', 'a bare text key in the theme rows: ' + words.missing.join( ', ' ) );
    if ( page.problems.length ) fail( 'layout', page.problems.join( '; ' ) );
    await ctx.close();
  }
  console.log( 'layout', fails.some( ( f ) => f.startsWith( 'layout' ) ) ? 'FAIL' : 'ok' );
}

// ---- model and notes pictures -----------------------------------------------------------------------
if ( run( 'model' ) || run( 'notes' ) ) {
  const views = [ [ 'skull', 'portrait', 1 ], [ 'skull', 'landscape', 1 ], [ 'skull', 'portrait', 0 ], [ MUSCLE_VIEW, 'portrait', 1 ], [ MUSCLE_VIEW, 'landscape', 0 ] ];
  for ( const [ section, orient, outline ] of views ) {
    const { ctx, page } = await open( `?section=${ section }&lang=vi&outline=${ outline }`, orient );
    const where = `${ section === 'skull' ? 'skull' : 'arm with muscles, ligaments, nerves' } ${ orient } outlines ${ outline ? 'on' : 'off' }`;
    const ref = { live: {}, pic: {} };
    const measure = async ( skin, b ) => {
      await setLook( page, skin, b );
      const live = await clarity( page ), still = run( 'notes' ) && section === 'skull' && outline ? await notesPicture( page ) : null;
      return { live, still, pic: still ? await clarity( page, still.url ) : null };
    };
    for ( const b of BRIGHT ) {
      const r = await measure( 'default', b ); ref.live[ b ] = r.live; ref.pic[ b ] = r.pic;
      if ( r.live.points < 60 ) fail( 'model', `${ where }: only ${ r.live.points } points on the outline` );
      if ( r.pic && ( r.pic.points < 60 || r.pic.surface < 8 ) ) fail( 'notes', `${ where }: the notes picture could not be measured (${ r.pic.points } points, ${ r.pic.surface })` );
    }
    // "as clear as today": the weaker of the two looks without a theme (a little slack for the drawing's noise)
    const floor = ( set, k ) => Math.min( set.light[ k ], set.dark[ k ] ) - 0.5;
    notes.push( `${ where }: without a theme surface ${ ref.live.light.surface } / ${ ref.live.dark.surface }, ink ${ ref.live.light.ink } / ${ ref.live.dark.ink } (light / dark)${ ref.pic.light ? `; notes picture surface ${ ref.pic.light.surface } / ${ ref.pic.dark.surface }, ink ${ ref.pic.light.ink } / ${ ref.pic.dark.ink }` : '' }` );
    for ( const skin of SKINS ) for ( const b of BRIGHT ) {
      const r = await measure( skin, b ), name = `${ skin } ${ b }, ${ where }`;
      notes.push( `  ${ skin } ${ b }: surface ${ r.live.surface }, ink ${ r.live.ink }${ r.pic ? `; notes picture surface ${ r.pic.surface }, ink ${ r.pic.ink }` : '' }` );
      if ( run( 'model' ) ) {
        if ( r.live.surface < floor( ref.live, 'surface' ) ) fail( 'model', `${ name }: the model against the background ${ r.live.surface } (needs ${ floor( ref.live, 'surface' ).toFixed( 1 ) })` );
        if ( outline && r.live.ink < floor( ref.live, 'ink' ) ) fail( 'model', `${ name }: the outline against the background ${ r.live.ink } (needs ${ floor( ref.live, 'ink' ).toFixed( 1 ) })` );
      }
      if ( r.still ) {
        const t = ( await tokens( page ) ).col;
        // no scenery: its corners are the theme's two colours (the soft patch does not reach them)
        for ( const [ edge, key ] of [ [ 'top', 'bg1' ], [ 'bottom', 'bg2' ] ] ) for ( const px of r.still.corners[ edge ] ) if ( ! near( px, t[ key ], 14 ) ) fail( 'notes', `${ name }: the notes picture's ${ edge } corner is ${ px } (the theme's --${ key } is ${ t[ key ].slice( 0, 3 ) })` );
        if ( r.pic.surface < floor( ref.pic, 'surface' ) ) fail( 'notes', `${ name }: in the notes picture the model against the background ${ r.pic.surface } (needs ${ floor( ref.pic, 'surface' ).toFixed( 1 ) })` );
        if ( r.pic.ink < floor( ref.pic, 'ink' ) ) fail( 'notes', `${ name }: in the notes picture the outline against the background ${ r.pic.ink } (needs ${ floor( ref.pic, 'ink' ).toFixed( 1 ) })` );
      } else if ( run( 'notes' ) && section === 'skull' && outline ) fail( 'notes', `${ name }: no notes picture was made` );
    }
    if ( page.problems.length ) fail( 'model', page.problems.join( '; ' ) );
    await ctx.close();
  }
  console.log( 'model + notes', fails.some( ( f ) => /^(model|notes)/.test( f ) ) ? 'FAIL' : 'ok' );
}

// ---- the student's own picture, the untouched page, the first paint ------------------------------
if ( run( 'own' ) || run( 'plain' ) || run( 'boot' ) ) {
  const { ctx, page } = await open( '?section=skull&lang=vi', 'portrait' );
  const state = () => page.evaluate( async () => {
    const r = document.documentElement, dbs = indexedDB.databases ? await indexedDB.databases() : [];
    return { skin: r.getAttribute( 'data-skin' ), art: r.getAttribute( 'data-art' ), calm: r.getAttribute( 'data-calm' ), own: r.style.getPropertyValue( '--bg-own' ),
      layers: ( ( v ) => { let depth = 0, n = 1; for ( const ch of v ) { if ( ch === '(' ) depth ++; else if ( ch === ')' ) depth --; else if ( ch === ',' && ! depth ) n ++; } return n; } )( getComputedStyle( document.body ).backgroundImage ), dbs: dbs.map( ( d ) => d.name + '@' + d.version ).sort(), settings: localStorage.getItem( 'skull.settings' ) };
  } );
  const first = await state();
  if ( run( 'plain' ) ) {
    if ( first.skin || first.art || first.calm || first.own ) fail( 'plain', 'a page with no theme chosen carries a theme mark: ' + JSON.stringify( first ) );
    if ( first.layers !== 2 ) fail( 'plain', `the page's background has ${ first.layers } layers without a theme (the app's own has 2)` );
    if ( first.dbs.some( ( d ) => d.startsWith( 'appearance' ) ) ) fail( 'plain', 'the picture database was made before any picture was chosen: ' + first.dbs.join( ', ' ) );
  }
  if ( run( 'own' ) ) {
    const study = first.dbs.filter( ( d ) => d.startsWith( 'study' ) ).join();
    // two pictures drawn here (each its own two colours), chosen through the menu's own file field
    const drawn = async ( top, bottom ) => Buffer.from( ( await page.evaluate( ( [ top, bottom ] ) => { const c = document.createElement( 'canvas' ); c.width = 900; c.height = 1200; const x = c.getContext( '2d' ); const g = x.createLinearGradient( 0, 0, 0, 1200 ); g.addColorStop( 0, top ); g.addColorStop( 1, bottom ); x.fillStyle = g; x.fillRect( 0, 0, 900, 1200 ); return c.toDataURL( 'image/jpeg', 0.9 ); }, [ top, bottom ] ) ).split( ',' )[ 1 ], 'base64' );
    const A = { top: [ 123, 74, 142 ], file: await drawn( '#7b4a8e', '#f08a5d' ) }, B = { top: [ 31, 122, 77 ], file: await drawn( '#1f7a4d', '#2d6cdf' ) };
    const choose = async ( pic ) => { await page.locator( '#own-file' ).setInputFiles( { name: 'picture.jpg', mimeType: 'image/jpeg', buffer: pic.file } ); };
    const shownOwn = ( what ) => page.waitForFunction( () => document.documentElement.getAttribute( 'data-art' ) === 'own', null, { timeout: 15000 } ).then( () => page.waitForTimeout( 400 ), () => fail( 'own', what ) );
    // the colour at the top of the picture now behind the model, and what the menu shows
    const look = () => page.evaluate( async () => {
      const t = window.skullApp.themes, r = document.documentElement, out = { skin: t.skin, art: r.getAttribute( 'data-art' ), calm: r.getAttribute( 'data-calm' ), of: t.own ? t.own.skin : null, top: null };
      if ( t.shown ) { const im = await new Promise( ( ok ) => { const i = new Image(); i.onload = () => ok( i ); i.src = t.own.url; } ); const c = document.createElement( 'canvas' ); c.width = c.height = 4; const x = c.getContext( '2d' ); x.drawImage( im, 0, 0, im.width, 16, 0, 0, 4, 4 ); out.top = [ ...x.getImageData( 1, 1, 1, 1 ).data ].slice( 0, 3 ); }
      out.row = ! document.getElementById( 'own-row' ).hidden; out.pressed = document.querySelector( '#art-seg button[aria-pressed="true"]' )?.dataset.art;
      out.tiles = [ ...document.querySelectorAll( '#skin-grid .skin-view.own' ) ].map( ( v ) => v.parentElement.dataset.skin ).sort().join();
      return out;
    } );
    const is = ( got, pic ) => !! got.top && near( got.top, pic.top, 14 );
    const tile = async ( skin ) => { await page.locator( `#skin-grid button[data-skin="${ skin }"]` ).tap(); await page.waitForTimeout( 500 ); };
    await page.locator( '#btn-display' ).tap(); await page.waitForTimeout( 400 );
    // a picture for the look without a theme
    await choose( A ); await shownOwn( 'the chosen picture was not put behind the model' );
    let got = await look();
    if ( ! is( got, A ) || ! got.row || got.pressed !== 'own' ) fail( 'own', 'the menu or the page does not show the picture chosen: ' + JSON.stringify( got ) );
    await page.locator( '#calm-seg button[data-calm="soft"]' ).tap(); await page.waitForTimeout( 200 );
    // another theme has no picture of its own yet: it shows its own background; then it gets a second picture
    await tile( 'comic' ); got = await look();
    if ( got.art || got.row || got.pressed !== 'theme' ) fail( 'own', 'a theme with no picture of its own took another theme\'s: ' + JSON.stringify( got ) );
    await choose( B ); await shownOwn( 'the second theme\'s picture was not put behind the model' );
    got = await look();
    if ( ! is( got, B ) || got.calm ) fail( 'own', 'the second theme does not show its own picture at its own strength: ' + JSON.stringify( got ) );
    // each theme brings its own picture back, one tap apart
    await tile( 'default' ); await shownOwn( 'the first picture did not come back with its theme' ); got = await look();
    if ( ! is( got, A ) || got.calm !== 'soft' || got.tiles !== 'comic,default' ) fail( 'own', 'back on the first theme: ' + JSON.stringify( got ) );
    await tile( 'sky' ); got = await look();
    if ( got.art || got.row ) fail( 'own', 'a theme with no picture of its own shows one: ' + JSON.stringify( got ) );
    await tile( 'default' ); await shownOwn( 'the first picture did not come back the second time' );
    // all of it is kept over a reload, in the pictures' own database
    await page.reload(); await page.waitForFunction( () => { const l = document.getElementById( 'loading' ); return l && l.hidden; }, null, { timeout: 120000 } ); await page.waitForTimeout( 1500 );
    const back = await state(), lit = await clarity( page ); got = await look();
    if ( back.art !== 'own' || ! back.own || back.calm !== 'soft' || ! is( got, A ) ) fail( 'own', 'the own picture or its strength was not kept over a reload: ' + JSON.stringify( back ) + ' ' + JSON.stringify( got ) );
    if ( ! back.dbs.some( ( d ) => d.startsWith( 'appearance@' ) ) ) fail( 'own', 'the own pictures are not in their own database: ' + back.dbs.join( ', ' ) );
    if ( back.dbs.filter( ( d ) => d.startsWith( 'study' ) ).join() !== study ) fail( 'own', `the study database changed: ${ study } -> ${ back.dbs.join( ', ' ) }` );
    notes.push( `own picture (soft, ${ await page.evaluate( () => document.documentElement.getAttribute( 'data-theme' ) ) }): surface ${ lit.surface }, ink ${ lit.ink }` );
    await page.locator( '#btn-display' ).tap(); await page.waitForTimeout( 400 );
    await tile( 'comic' ); await shownOwn( 'the second theme\'s picture did not come back after a reload' ); got = await look();
    if ( ! is( got, B ) || got.tiles !== 'comic,default' ) fail( 'own', 'after a reload the second theme: ' + JSON.stringify( got ) );
    // taking one theme's picture away leaves the other's
    const kept = () => page.evaluate( async () => { const d = await new Promise( ( ok ) => { const r = indexedDB.open( 'appearance' ); r.onsuccess = () => ok( r.result ); } ); const keys = await new Promise( ( ok ) => { const q = d.transaction( 'files' ).objectStore( 'files' ).getAllKeys(); q.onsuccess = () => ok( q.result ); } ); d.close(); return keys.sort().join(); } );
    await page.locator( '#own-remove' ).tap(); await page.waitForTimeout( 500 ); got = await look();
    let keys = await kept();
    if ( got.art || got.row || keys !== 'background:default,thumb:default' ) fail( 'own', 'one theme\'s picture was not taken away alone: ' + JSON.stringify( got ) + ' kept: ' + keys );
    await tile( 'default' ); await shownOwn( 'the first picture went with the second' ); got = await look();
    if ( ! is( got, A ) ) fail( 'own', 'the first picture is not the one shown after the second was removed: ' + JSON.stringify( got ) );
    await page.locator( '#own-remove' ).tap(); await page.waitForTimeout( 500 ); got = await look(); keys = await kept();
    if ( got.art || got.row || keys || got.tiles ) fail( 'own', 'the last picture was not removed: ' + JSON.stringify( got ) + ' kept: ' + keys );
    await page.locator( '#btn-display' ).tap().catch( () => {} ); await page.waitForTimeout( 300 );
  }
  if ( run( 'boot' ) ) {
    // a theme saved on the device is on <html> when the page's own first script has run, before any module
    await page.evaluate( () => { window.skullApp.themes.setSkin( 'meadow' ); } );
    await page.addInitScript( () => { document.addEventListener( 'DOMContentLoaded', () => { window.__skinAtStart = document.documentElement.getAttribute( 'data-skin' ); } ); } );
    await page.reload(); await page.waitForFunction( () => { const l = document.getElementById( 'loading' ); return l && l.hidden; }, null, { timeout: 120000 } );
    const at = await page.evaluate( () => window.__skinAtStart );
    if ( at !== 'meadow' ) fail( 'boot', `the saved theme was not on the page before the first paint (${ at })` );
  }
  if ( page.problems.length ) fail( 'own', page.problems.join( '; ' ) );
  await ctx.close();
  console.log( 'own + plain + boot', fails.some( ( f ) => /^(own|plain|boot)/.test( f ) ) ? 'FAIL' : 'ok' );
}

await browser.close();
if ( site ) await site.close();
if ( args.includes( '--numbers' ) || fails.length ) for ( const n of notes ) console.log( n );
for ( const f of fails ) console.log( 'FAIL', f );
console.log( 'THEMES: ' + ( fails.length ? `FAIL (${ fails.length })` : 'PASS' ) );
process.exit( fails.length ? 1 : 0 );
