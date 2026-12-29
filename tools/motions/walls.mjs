// What stands between a bone and the muscles that are kept off it on the way of a movement: motions.json "walls"
// (js/muscle_motion.js _high).
//
// A tendon that a movement draws over the end of a bone, and the muscles that lie on it, are lifted off that bone: as high as
// they lay over it at rest, at most 3 mm. That is enough where only a thin capsule lies in between. Over the lower end of the
// femur the cartilage, the capsule and the bands beside the kneecap stand up to 14 mm high, and as the knee bent the lower tip
// of the vastus medialis went under the medial patellar retinaculum (2026-12-29: at the full bend 289 mm2 of it were hidden in
// one view, now 9). How high they stand hardly depends on the bend (1 to 2 mm at one place), so one map does for all of it:
// points of the bone, 4 mm apart, each with the height of what stands over it, in whole tenths of a millimetre.
//
// The app itself is asked where everything lies (as tools/follow/record.mjs does): the movement is held at the places AT, and
// from each point of the bone that one of these muscles comes near to, a line straight out finds the outermost face of the wall.
//
// usage: NODE_PATH=$(npm root -g) node tools/motions/walls.mjs [--check]     (some 30 s; needs playwright. Run it again when the
//   bone, a part of the wall or the movement in content/joints.json changes; --check says whether that is needed)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { serve, launchArgs, loadPlaywright } from '../../tests/ipad/lib.mjs';

const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' ), check = process.argv.includes( '--check' );
const WALLS = [ {
  file: 'content/lower_limb_muscles/motions.json', section: 'mix-lower_limb--bone-muscle-ligament', movement: 'knee_flexion', at: [ 0.25, 0.5, 0.65, 0.85, 1 ], bone: 'femur_r',
  wall: [ 'lig.knee_capsule_r', 'lig.medial_patellar_retinaculum_r', 'lig.lateral_patellar_retinaculum_r' ],
  over: [ 'muscle.quadriceps_tendon_r', 'muscle.rectus_femoris_r', 'muscle.vastus_medialis_r', 'muscle.vastus_lateralis_r', 'muscle.vastus_intermedius_r' ] } ];
// (mm) how far apart the points are; how near one of the muscles has to come; how high a wall may stand; from what height on it
// counts (below it the 3 mm of the engine do); what is added to it; over what way the heights are evened out
const APART = 4, NEAR = 20, HIGH = 14, LEAST = 3, MORE = 0.2, EVEN = 5;

const { chromium } = loadPlaywright(), site = await serve( ROOT ), browser = await chromium.launch( { args: launchArgs( false ) } );
let bad = 0;
for ( const w of WALLS ) {
  const rows = mapOf( await posed( w ) ), file = path.join( ROOT, w.file ), data = JSON.parse( fs.readFileSync( file, 'utf8' ) ), old = data.walls?.[ w.bone ] || [];
  const off = old.length === rows.length ? rows.reduce( ( m, x, i ) => Math.max( m, Math.abs( x - old[ i ] ) ), 0 ) : Infinity, tops = rows.filter( ( x, i ) => i % 4 === 3 );
  if ( check ) {
    if ( off > 0.3 ) bad ++;
    console.log( `${ w.bone }: ${ off > 0.3 ? 'NOT AS BUILT (run tools/motions/walls.mjs)' : 'as built' }` );
    continue;
  }
  if ( off === 0 ) { console.log( `${ w.bone }: as it was` ); continue; }
  ( data.walls ||= {} )[ w.bone ] = rows;
  fs.writeFileSync( file, JSON.stringify( data ) );
  console.log( `${ w.bone }: ${ rows.length / 4 } points, up to ${ Math.max( ...tops ) } mm high` );
}
await browser.close(); await site.close();
process.exit( bad ? 1 : 0 );

// where the bone, the wall and the muscles lie at each of the places (mm, as the bone lies at rest)
async function posed( w ) {
  const page = await browser.newPage( { viewport: { width: 400, height: 400 }, serviceWorkers: 'block' } );
  page.on( 'pageerror', ( e ) => { console.log( 'ERR', e.message ); process.exit( 1 ); } );
  // (without the map that is there already: with it the muscles lie further out, and others of the bone's points would count)
  await page.route( ( u ) => u.pathname.endsWith( w.file ), ( r ) => { const d = JSON.parse( fs.readFileSync( path.join( ROOT, w.file ), 'utf8' ) ); delete d.walls; return r.fulfill( { json: d } ); } );
  await page.goto( `${ site.url }?section=${ w.section }&level=full&lang=en` );
  await page.waitForFunction( () => { const v = window.skullApp?.viewer; return v?.level && window.skullApp.joints && [ ...v.parts.values() ].every( ( x ) => x.mesh || x.missing || x.aux ); }, null, { timeout: 240000 } );
  const got = await page.evaluate( async ( w ) => {
    const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
    v.renderer.render = () => {};
    app.joints.load( () => {} );
    for ( let i = 0; i < 200 && ! app.joints.data; i ++ ) await wait( 100 );
    const map = JSON.parse( document.querySelector( 'script[type=importmap]' ).textContent ).imports || {};
    const { JointMotion } = await import( new URL( map[ './js/joint_motion.js' ] || './js/joint_motion.js', location.href ).href );
    const m = new JointMotion( v, app.joints.data, [ w.movement ] ), B = v.parts.get( w.bone ).mesh, out = { bone: null, turns: [], wall: [], over: [] };
    m.highlight = false;
    const all = ( id ) => v.parts.get( id ).mesh, plain = ( a ) => Array.from( a, ( x ) => Math.round( x * 1e7 ) / 1e4 );
    // (the bone's own points, before it goes anywhere, with the way out there)
    B.geometry.computeBoundingBox(); out.bone = { P: plain( B.geometry.getAttribute( 'position' ).array ), N: Array.from( B.geometry.getAttribute( 'normal' ).array, ( x ) => Math.round( x * 1e4 ) / 1e4 ) };
    const X = v.controls.target.clone(), points = ( mesh, back ) => { const p = mesh.geometry.getAttribute( 'position' ), a = new Float64Array( p.count * 3 ); for ( let i = 0; i < p.count; i ++ ) X.fromBufferAttribute( p, i ).applyMatrix4( mesh.matrix ).applyMatrix4( back ).toArray( a, i * 3 ); return plain( a ); };
    const rest = B.matrix.clone();
    for ( const t of w.at ) {
      m.set( t );
      const back = rest.clone().multiply( B.matrix.clone().invert() );
      out.wall.push( w.wall.map( ( id ) => ( { P: points( all( id ), back ), F: Array.from( all( id ).geometry.index.array ) } ) ) );
      out.over.push( w.over.flatMap( ( id ) => points( all( id ), back ) ) );
    }
    return out;
  }, w );
  await page.close();
  return got;
}

function mapOf( { bone, wall, over } ) {
  const at = places( bone, over ), high = new Float64Array( at.length );
  for ( const parts of wall ) { const f = faces( parts ); at.forEach( ( o, k ) => { high[ k ] = Math.max( high[ k ], outmost( o, f ) ); } ); }
  const near = at.map( ( o, k ) => at.map( ( q, j ) => [ d2( o.p, q.p ), j ] ).sort( ( a, b ) => a[ 0 ] - b[ 0 ] || a[ 1 ] - b[ 1 ] ).slice( 0, 60 ) );
  // (beside a rim a line slips past the wall, or meets a fold of it: the middle one of seven heights)
  const mid = near.map( ( l ) => { const h = l.slice( 0, 7 ).map( ( [ , j ] ) => high[ j ] ).sort( ( a, b ) => a - b )[ 3 ]; return h > 0.5 ? h + MORE : 0; } );
  const even = near.map( ( l, k ) => { let s = 0, h = 0; for ( const [ d, j ] of l ) { if ( dot( at[ k ].n, at[ j ].n ) <= 0 ) continue; const u = Math.exp( - d / ( EVEN * EVEN ) ); s += u; h += u * mid[ j ]; } return Math.min( HIGH, h / s ); } );
  // those that count, and round them the ones it runs out to
  const keep = new Set();
  even.forEach( ( h, k ) => { if ( h > LEAST ) for ( const [ , j ] of near[ k ].slice( 0, 7 ) ) keep.add( j ); } );
  return [ ...keep ].sort( ( a, b ) => a - b ).flatMap( ( k ) => [ ...at[ k ].p, even[ k ] ].map( ( x ) => Math.round( x * 10 ) / 10 + 0 ) );
}

// points of the bone that a muscle comes near to at one of the places AT: where, and the way out there
function places( bone, over ) {
  const near = ( p ) => over.some( ( P ) => { for ( let j = 0; j < P.length; j += 3 ) if ( ( P[ j ] - p[ 0 ] ) ** 2 + ( P[ j + 1 ] - p[ 1 ] ) ** 2 + ( P[ j + 2 ] - p[ 2 ] ) ** 2 < NEAR * NEAR ) return true; return false; } ), out = [];
  for ( let i = 0; i < bone.P.length; i += 3 ) {
    const p = [ bone.P[ i ], bone.P[ i + 1 ], bone.P[ i + 2 ] ];
    if ( out.some( ( o ) => d2( o.p, p ) < APART * APART ) || ! near( p ) ) continue;
    const n = [ bone.N[ i ], bone.N[ i + 1 ], bone.N[ i + 2 ] ], s = Math.hypot( ...n );
    out.push( { p, n: n.map( ( x ) => x / s ) } );
  }
  return out;
}

// the faces of some parts: a corner, the two edges from it, the longer of their lengths
function faces( parts ) {
  const out = [];
  for ( const { P, F } of parts ) for ( let i = 0; i < F.length; i += 3 ) {
    const [ a, b, c ] = [ 0, 1, 2 ].map( ( j ) => [ P[ F[ i + j ] * 3 ], P[ F[ i + j ] * 3 + 1 ], P[ F[ i + j ] * 3 + 2 ] ] ), e = less( b, a ), f = less( c, a );
    out.push( [ a, e, f, Math.max( Math.hypot( ...e ), Math.hypot( ...f ) ) ] );
  }
  return out;
}

// how far out from a point the last of the faces stands, at most HIGH (0: none does)
function outmost( { p, n }, list ) {
  let far = 0;
  for ( const [ a, e, f, l ] of list ) {
    const s = less( p, a );
    if ( dot( s, s ) > ( HIGH + l ) ** 2 ) continue;
    const h = cross( n, f ), det = dot( e, h );
    if ( Math.abs( det ) < 1e-12 ) continue;
    const u = dot( s, h ) / det;
    if ( u < 0 || u > 1 ) continue;
    const q = cross( s, e ), v = dot( n, q ) / det;
    if ( v < 0 || u + v > 1 ) continue;
    const t = dot( f, q ) / det;
    if ( t > far && t < HIGH ) far = t;
  }
  return far;
}
function d2( a, b ) { return ( a[ 0 ] - b[ 0 ] ) ** 2 + ( a[ 1 ] - b[ 1 ] ) ** 2 + ( a[ 2 ] - b[ 2 ] ) ** 2; }
function less( a, b ) { return [ a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] ]; }
function dot( a, b ) { return a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ]; }
function cross( a, b ) { return [ a[ 1 ] * b[ 2 ] - a[ 2 ] * b[ 1 ], a[ 2 ] * b[ 0 ] - a[ 0 ] * b[ 2 ], a[ 0 ] * b[ 1 ] - a[ 1 ] * b[ 0 ] ]; }
