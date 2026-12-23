// The small region pictures of the Study page (js/home.js: img/home/<region>.webp), drawn by the app itself.
// Each region of the picker (the registry block of index.html: ready, not made of other regions) is opened alone, bones
// only, in its own start view, and the 3D view is drawn once on no background, cut to the region's own
// bounds in the tile's shape. The tile behind a picture follows the look (css/app.css), so one picture
// serves the light and the dark look.
//
//   node tools/home/make_pictures.mjs [--site DIR] [--out DIR] [--only skull,pelvis]
//
// Needs the iPad tests' Playwright (tests/ipad: npm install, npx playwright install chromium). Run it again
// when a region's bone model or its start view changes, or when a region is added.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname( fileURLToPath( import.meta.url ) );
const arg = ( name, fallback ) => { const i = process.argv.indexOf( '--' + name ); return i > 0 && process.argv[ i + 1 ] ? process.argv[ i + 1 ] : fallback; };
const site = path.resolve( arg( 'site', path.join( here, '..', '..' ) ) );
const out = path.resolve( arg( 'out', path.join( site, 'img', 'home' ) ) );
const only = arg( 'only', '' ).split( ',' ).filter( Boolean );
const TILE = { w: 60, h: 96, ratio: 3 }; // CSS px of the tile, and how many picture pixels to each

const L = await import( path.join( site, 'tests', 'ipad', 'lib.mjs' ) );
const { chromium } = L.loadPlaywright();
const server = await L.serve( site );
const browser = await chromium.launch( { args: L.launchArgs( false ) } );
// the regions as the page itself knows them (the registry block of index.html)
const first = await browser.newPage();
await first.goto( server.url + '?home=0' );
const registry = await first.evaluate( () => window.__skull.registry );
await first.close();
const regions = registry.regions.filter( ( r ) => r.status === 'ready' && r.label && ! ( r.members && r.members.length ) && ! r.mix && ! r.cut_of )
  .filter( ( r ) => ! only.length || only.includes( r.id ) );
if ( ! regions.length ) { console.error( 'no region to draw' ); await browser.close(); await server.close(); process.exit( 1 ); }
fs.mkdirSync( out, { recursive: true } );
let failed = 0;
for ( const r of regions ) {
  // a fresh visit each time: no saved view, layer or look of another region
  const ctx = await browser.newContext( { viewport: L.ORIENTATIONS.landscape, hasTouch: true, isMobile: true, deviceScaleFactor: 1, userAgent: L.IPAD_UA, locale: 'vi-VN' } );
  const page = await ctx.newPage();
  try {
    await page.goto( server.url + '?section=' + r.id + '&home=0&level=full&lang=vi&bg=light' );
    await L.waitReady( page );
    const url = await page.evaluate( async ( tile ) => {
      const app = window.skullApp, v = app.viewer;
      const { takeStill } = await import( './js/still.js' );
      // the region's bounds as the view shows them: the corners of its parts' boxes, in shares of the whole view
      // (a still is drawn with the view's target in the middle)
      const m = v.root.matrixWorld.elements, cam = v.camera;
      cam.updateMatrixWorld();
      const e = cam.matrixWorldInverse.elements, tanV = Math.tan( cam.fov * Math.PI / 360 ), w = v.width, h = v.height;
      let u0 = Infinity, v0 = Infinity, u1 = - Infinity, v1 = - Infinity;
      // (each part's own box: closer to the outline than the one box around them all)
      const boxes = app.manifest.parts.map( ( p ) => p.bbox ).filter( ( b ) => b && b.min && b.max );
      for ( const b of boxes.length ? boxes : [ app.manifest.bbox ] ) for ( const x of [ b.min[ 0 ], b.max[ 0 ] ] ) for ( const y of [ b.min[ 1 ], b.max[ 1 ] ] ) for ( const z of [ b.min[ 2 ], b.max[ 2 ] ] ) {
        const wx = m[ 0 ] * x + m[ 4 ] * y + m[ 8 ] * z + m[ 12 ], wy = m[ 1 ] * x + m[ 5 ] * y + m[ 9 ] * z + m[ 13 ], wz = m[ 2 ] * x + m[ 6 ] * y + m[ 10 ] * z + m[ 14 ];
        const cx = e[ 0 ] * wx + e[ 4 ] * wy + e[ 8 ] * wz + e[ 12 ], cy = e[ 1 ] * wx + e[ 5 ] * wy + e[ 9 ] * wz + e[ 13 ], cz = e[ 2 ] * wx + e[ 6 ] * wy + e[ 10 ] * wz + e[ 14 ];
        if ( ! ( cz < 0 ) ) continue;
        const u = ( cx / ( - cz * tanV * w / h ) + 1 ) / 2, vv = ( 1 - cy / ( - cz * tanV ) ) / 2;
        u0 = Math.min( u0, u ); u1 = Math.max( u1, u ); v0 = Math.min( v0, vv ); v1 = Math.max( v1, vv );
      }
      if ( ! ( u1 > u0 && v1 > v0 ) ) return null;
      // the tile's shape around them, with a little air
      let cw = ( u1 - u0 ) * w * 1.06, ch = ( v1 - v0 ) * h * 1.06;
      if ( cw / ch < tile.w / tile.h ) cw = ch * tile.w / tile.h; else ch = cw * tile.h / tile.w;
      const cu = ( u0 + u1 ) / 2, cv = ( v0 + v1 ) / 2;
      return takeStill( app, null, ( canvas ) => {
        const c = document.createElement( 'canvas' );
        c.width = tile.w * tile.ratio; c.height = tile.h * tile.ratio;
        c.getContext( '2d' ).drawImage( canvas, 0, 0, c.width, c.height );
        return c.toDataURL( 'image/webp', 0.9 );
      }, { crop: [ cu - cw / w / 2, cv - ch / h / 2, cu + cw / w / 2, cv + ch / h / 2 ], w: tile.w, h: tile.h, ratio: tile.ratio } );
    }, TILE );
    if ( ! url || ! url.startsWith( 'data:image/webp;base64,' ) ) throw new Error( 'no picture' );
    const bytes = Buffer.from( url.slice( url.indexOf( ',' ) + 1 ), 'base64' );
    fs.writeFileSync( path.join( out, r.id + '.webp' ), bytes );
    console.log( r.id + '.webp', bytes.length + ' bytes' );
  } catch ( e ) {
    failed ++;
    console.error( r.id + ': ' + e.message.split( '\n' )[ 0 ] );
  }
  await ctx.close();
}
await browser.close();
await server.close();
process.exit( failed ? 1 : 0 );
