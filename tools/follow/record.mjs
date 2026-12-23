// Step 2 of tools/follow (see README.md): what the muscles beside the nerves and vessels do in every movement of a joint.
// The app itself is asked (js/muscle_motion.js moves the muscles, so nothing of it is written a second time here): the view
// with bones and muscles is opened, every movement of content/joints.json that the view has is held at its end (with what
// it brings along: the kneecap's glide with the knee's bend), and the
// places of the muscles' points near the given stations are written down, with the turn of every bone.
// usage: NODE_PATH=$(npm root -g) node tools/follow/record.mjs BASE_URL SECTION WORK
//   BASE_URL  where the app is served (python3 -m http.server in the repository), e.g. http://127.0.0.1:8765/
//   SECTION   the view: the regions round the set, bones and muscles, e.g. mix-vertebral_column-thorax-pelvis-lower_limb--bone-muscle
//   WORK      the set's work folder: reads stations.json, writes record.json, record.rest.bin, record.area.bin, record.moved.bin
// record.json: { section, level, radius, parts: [ [ muscle id, points ] ], moves: [ { id, M: { bone id: 16 numbers, column by
// column }, at: its place in record.moved.bin, or -1 when none of the points moved } ] }; the .bin files hold 32-bit floats.
import { createRequire } from 'node:module';
import fs from 'node:fs';
const { chromium } = createRequire( import.meta.url )( 'playwright' );
const [ base, section, work ] = process.argv.slice( 2 );
if ( ! work ) { console.log( 'usage: node tools/follow/record.mjs BASE_URL SECTION WORK' ); process.exit( 2 ); }
const places = JSON.parse( fs.readFileSync( work + '/stations.json', 'utf8' ) ).places, R = + ( process.env.R || 0.018 );
const browser = await chromium.launch(), page = await browser.newPage( { viewport: { width: 600, height: 600 } } );
page.on( 'pageerror', ( e ) => console.log( 'ERR', e.message ) );
await page.goto( `${ base }?section=${ section }&level=medium` );
await page.waitForFunction( () => { const v = window.skullApp?.viewer; return v?.level && window.skullApp.joints && [ ...v.parts.values() ].every( ( x ) => x.mesh || x.missing || x.aux ); }, null, { timeout: 240000 } );
await page.waitForTimeout( 1500 );
await page.evaluate( () => { window.skullApp.viewer.renderer.render = () => {}; } );
const info = await page.evaluate( async ( [ P, R ] ) => {
  const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
  app.joints.load( () => {} );
  for ( let i = 0; i < 100 && ! app.joints.data; i ++ ) await wait( 100 );
  await wait( 1500 );
  // (a muscle that does a movement grows thicker, its opposite thinner: that is the muscle's own change, not where it is carried)
  const src = performance.getEntriesByType( 'resource' ).map( ( e ) => e.name ).find( ( n ) => n.includes( 'muscle_motion.js' ) ) || new URL( 'js/muscle_motion.js', location.href ).href;
  const C = ( await import( src ) ).MuscleMotion, own = C.prototype._plan;
  C.prototype._plan = function ( t ) { const plan = own.call( this, t ); for ( const e of plan.values() ) e.k = 0; window.__plan = this; return plan; };
  // the muscles' points within R of a station (one of each place), with the area of surface each stands for
  const hash = new Set(), key = ( x, y, z ) => Math.floor( x / R ) + ',' + Math.floor( y / R ) + ',' + Math.floor( z / R );
  for ( const q of P ) for ( let a = - 1; a <= 1; a ++ ) for ( let c = - 1; c <= 1; c ++ ) for ( let d = - 1; d <= 1; d ++ ) hash.add( key( q[ 0 ] + a * R, q[ 1 ] + c * R, q[ 2 ] + d * R ) );
  const pick = window.__pick = [], parts = [], areas = [];
  for ( const [ id, q ] of v.parts ) {
    if ( ! q.mesh || q.def.layer !== 'muscle' ) continue;
    const g = q.mesh.geometry, a = g.getAttribute( 'position' ).array, ix = g.index?.array, n = a.length / 3, area = new Float64Array( n );
    for ( let t = 0; t < ( ix ? ix.length : n ); t += 3 ) {
      const i = ix ? ix[ t ] : t, j = ix ? ix[ t + 1 ] : t + 1, k = ix ? ix[ t + 2 ] : t + 2;
      const ux = a[ j * 3 ] - a[ i * 3 ], uy = a[ j * 3 + 1 ] - a[ i * 3 + 1 ], uz = a[ j * 3 + 2 ] - a[ i * 3 + 2 ], wx = a[ k * 3 ] - a[ i * 3 ], wy = a[ k * 3 + 1 ] - a[ i * 3 + 1 ], wz = a[ k * 3 + 2 ] - a[ i * 3 + 2 ];
      const s = Math.hypot( uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx ) / 6;
      area[ i ] += s; area[ j ] += s; area[ k ] += s;
    }
    const l = [], seen = new Map();
    for ( let i = 0; i < n; i ++ ) {
      const x = a[ i * 3 ], y = a[ i * 3 + 1 ], z = a[ i * 3 + 2 ];
      if ( ! hash.has( key( x, y, z ) ) ) continue;
      const k = Math.round( x * 1e4 ) + ',' + Math.round( y * 1e4 ) + ',' + Math.round( z * 1e4 ), at = seen.get( k );
      if ( at !== undefined ) { areas[ at ] += area[ i ]; continue; }
      seen.set( k, areas.length ); areas.push( area[ i ] ); l.push( i );
    }
    if ( l.length ) { pick.push( [ id, l ] ); parts.push( [ id, l.length ] ); }
  }
  const rest = new Float32Array( areas.length * 3 );
  let o = 0;
  for ( const [ id, l ] of pick ) { const a = v.parts.get( id ).mesh.geometry.getAttribute( 'position' ).array; for ( const i of l ) { rest[ o ++ ] = a[ i * 3 ]; rest[ o ++ ] = a[ i * 3 + 1 ]; rest[ o ++ ] = a[ i * 3 + 2 ]; } }
  const b64 = window.__b64 = ( f ) => { const u = new Uint8Array( f.buffer ); let s = ''; for ( let i = 0; i < u.length; i += 32768 ) s += String.fromCharCode( ...u.subarray( i, i + 32768 ) ); return btoa( s ); };
  window.__rest = rest;
  return { parts, rest: b64( rest ), area: b64( new Float32Array( areas ) ), motions: Object.keys( app.joints.data.motions ).filter( ( m ) => app.joints.data.motions[ m ].kind !== 'follow' ), level: v.level };   // (what only goes along with a movement, the kneecap with the knee, is no movement of its own)
}, [ places, R ] );
fs.writeFileSync( work + '/record.rest.bin', Buffer.from( info.rest, 'base64' ) );
fs.writeFileSync( work + '/record.area.bin', Buffer.from( info.area, 'base64' ) );
const fd = fs.openSync( work + '/record.moved.bin', 'w' ), rows = [], t0 = Date.now();
let at = 0;
for ( const id of info.motions ) {
  const r = await page.evaluate( async ( id ) => {
    const app = window.skullApp, v = app.viewer;
    if ( ! app.joints.hold( id, 1 ) ) return null;
    const mm = window.__plan, M = {};
    for ( const [ k, e ] of mm.plan ) { const layer = v.parts.get( k )?.def.layer || 'bone'; if ( e.M && ( layer === 'bone' || layer === 'cartilage' ) ) M[ k ] = e.M.elements.map( ( x ) => + x.toFixed( 8 ) ); }
    const rest = window.__rest, f = new Float32Array( rest.length );
    let o = 0, far = 0;
    for ( const [ k, l ] of window.__pick ) {
      const q = v.parts.get( k ).mesh, a = q.geometry.getAttribute( 'position' ).array, m = q.matrix.elements;
      for ( const i of l ) {
        const x = a[ i * 3 ], y = a[ i * 3 + 1 ], z = a[ i * 3 + 2 ];
        f[ o ] = m[ 0 ] * x + m[ 4 ] * y + m[ 8 ] * z + m[ 12 ]; f[ o + 1 ] = m[ 1 ] * x + m[ 5 ] * y + m[ 9 ] * z + m[ 13 ]; f[ o + 2 ] = m[ 2 ] * x + m[ 6 ] * y + m[ 10 ] * z + m[ 14 ];
        far = Math.max( far, Math.abs( f[ o ] - rest[ o ] ), Math.abs( f[ o + 1 ] - rest[ o + 1 ] ), Math.abs( f[ o + 2 ] - rest[ o + 2 ] ) );
        o += 3;
      }
    }
    app.joints.stop();
    return { M, far, f: far > 1e-6 ? window.__b64( f ) : null };
  }, id );
  if ( ! r ) continue;   // (a joint the view does not have)
  if ( r.f ) fs.writeSync( fd, Buffer.from( r.f, 'base64' ) );
  rows.push( { id, M: r.M, at: r.f ? at ++ : - 1 } );
}
fs.closeSync( fd );
fs.writeFileSync( work + '/record.json', JSON.stringify( { section, level: info.level, radius: R, parts: info.parts, moves: rows } ) );
console.log( 'recorded', rows.length, 'movements (' + at, 'move a muscle here),', info.parts.reduce( ( s, x ) => s + x[ 1 ], 0 ), 'points of', info.parts.length, 'muscles,', ( ( Date.now() - t0 ) / 1000 ).toFixed( 0 ) + ' s ->', work );
await browser.close();
