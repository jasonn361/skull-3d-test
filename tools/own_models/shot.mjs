// usage: node shot.mjs SITE OUTPNG PART VIEW [lang]  (level=full, part isolated, light background)
import { createRequire } from 'module';
const require = createRequire( '/home/user/repo/tests/ipad/' );
const { chromium } = require( 'playwright' );
import http from 'http'; import fs from 'fs'; import path from 'path';
const [ site, out, part, view, lang = 'vi' ] = process.argv.slice( 2 );
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.glb': 'model/gltf-binary', '.svg': 'image/svg+xml', '.png': 'image/png', '.webmanifest': 'application/json' };
const server = http.createServer( ( q, r ) => { let p = decodeURIComponent( q.url.split( '?' )[ 0 ] ); if ( p.endsWith( '/' ) ) p += 'index.html'; const f = path.join( site, p ); fs.readFile( f, ( e, b ) => { if ( e ) { r.writeHead( 404 ); r.end(); return; } r.writeHead( 200, { 'Content-Type': types[ path.extname( f ) ] || 'application/octet-stream', 'Cache-Control': 'no-store' } ); r.end( b ); } ); } );
await new Promise( ( r ) => server.listen( 0, '127.0.0.1', r ) );
const base = 'http://127.0.0.1:' + server.address().port + '/';
const browser = await chromium.launch( { args: [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ] } );
const ctx = await browser.newContext( { viewport: { width: 810, height: 1080 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true, locale: 'vi-VN' } );
const page = await ctx.newPage(); const errs = [];
page.on( 'pageerror', ( e ) => errs.push( e.message ) );
await page.goto( base + 'index.html?section=lower_limb&level=full&bg=light&lang=' + lang );
page.on( 'console', ( m ) => { if ( m.type() === 'error' || m.type() === 'warning' ) errs.push( m.text() ); } ); await page.waitForFunction( () => { const l = document.getElementById( 'loading' ); return l && l.hidden; }, null, { timeout: 40000 } ).catch( async () => { console.log( 'LOAD FAIL', errs.join( ' | ' ).slice( 0, 1500 ), await page.evaluate( () => document.getElementById( 'loading' )?.innerText ) ); process.exit( 1 ); } );
await page.waitForTimeout( 2500 );
await page.waitForTimeout( 1500 ); for ( let k = 0; k < 3; k ++ ) { const b = page.getByText( /Đã hiểu|Got it/ ); for ( const l of await b.all() ) if ( await l.isVisible() ) await l.tap().catch( () => {} ); await page.waitForTimeout( 500 ); }
let ok = '';
for ( const vw of view.split( ',' ) ) {
  ok = await page.evaluate( async ( [ part, view ] ) => { const v = window.skullApp.viewer; const ids = part.split( '+' ); for ( const id of ids ) if ( ! v.parts.has( id ) ) return 'no part ' + id;
    if ( ids.length === 1 ) v.isolate( ids[ 0 ] ); else { for ( const [ k, p ] of v.parts ) p.hidden = ! ids.includes( k ); v.keeping = true; v.applyVisibility(); }
    await new Promise( ( r ) => setTimeout( r, 600 ) ); v.view( view, 0 ); await new Promise( ( r ) => setTimeout( r, 1500 ) ); v.view( view, 0 ); await new Promise( ( r ) => setTimeout( r, 2000 ) ); v.requestRender(); return 'ok ' + v.level; }, [ part, vw ] );
  await page.waitForTimeout( 1200 );
  await page.screenshot( { path: out + '_' + vw + '.png' } );
}
console.log( out, ok, errs.length ? 'ERRORS ' + errs.join( ' | ' ).slice( 0, 300 ) : '' );
await browser.close(); server.close();
