// Release check (2026-12-23): a vein or a nerve that runs under the skin on a muscle stays on top of it when the muscle
// swells (js/follow_afloat.js, tools/follow/afloat.py). Before, the small saphenous vein lay 8 mm deep in the calf at the end
// of the calf's Play, and the skin nerves beside it 12.
// Every movement of content/joints.json and every muscle's own Play is held at its end. About every 5 mm along each line, where
// its model says that it runs on a muscle, a ray goes from the middle of the tube out to the skin: does it start inside a
// muscle (any that is shown, not only the one it is said to run on), and how far is it to that muscle's face? A place that at
// rest was not as deep is buried by the difference. In the fold of a joint that is bent all the way flesh closes over flesh:
// what lies open in the hollow of the knee or in the groin at rest is hidden there then. So a few places may end deep: at most
// 3 in 100 of a movement's places by more than 3 mm, and of no line (of 5 places or more) more than half of them.
// And a branch goes with its trunk: where the end of one line lies on another line, the two may part by no more than 1 mm.
// usage: NODE_PATH=$(npm root -g) node tests/motion_afloat.mjs "URL?section=ID" [movement or muscle ids]  -> "MOTION AFLOAT: PASS|FAIL"
//        (a view with the bones, the muscles and the nerves or vessels; AT=0.5: every movement held halfway instead of at its
//        end; PART=1/3: every third movement; at the finest level of detail, unless the address names another)
import { createRequire } from 'node:module'; const { chromium } = createRequire( import.meta.url )( 'playwright' );
import { noDraw, at, part } from './motion_opts.mjs';
const SHARE = 0.03;
const [ url, ...only ] = process.argv.slice( 2 );
const b = await chromium.launch(); const p = await b.newPage( { viewport: { width: 810, height: 1080 } } );
const errs = []; p.on( 'pageerror', ( e ) => errs.push( e.message ) );
await p.goto( url + ( url.includes( 'level=' ) ? '' : '&level=full' ) );
await p.waitForFunction( () => { const v = window.skullApp?.viewer; return v?.level && window.skullApp.joints && [ ...v.parts.values() ].every( ( x ) => x.mesh || x.missing || x.aux ); }, null, { timeout: 240000 } );
await p.waitForTimeout( 1500 ); await noDraw( p );
const out = await p.evaluate( async ( [ only, at, [ part, parts ] ] ) => {
  const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
  app.joints.load( () => {} );
  for ( let i = 0; i < 100 && ! app.joints.data; i ++ ) await wait( 100 );
  await wait( 1000 );
  const src = performance.getEntriesByType( 'resource' ).map( ( e ) => e.name ).find( ( n ) => n.includes( 'muscle_motion.js' ) ), { MuscleMotion } = await import( src );
  const set = MuscleMotion.prototype.set;
  let now = null;
  MuscleMotion.prototype.set = function ( t ) { now = this; return set.call( this, t ); };
  // the places that are looked at: the stations that run on a muscle, 5 mm apart
  const lines = [], muscles = [ ...v.parts ].filter( ( [ , q ] ) => q.mesh && q.def.layer === 'muscle' ).map( ( [ id, q ] ) => ( { id, g: q.mesh.geometry, m: q.mesh } ) );
  for ( const [ id, q ] of v.parts ) {
    const t = q.mesh?.geometry.userData.follow?.tube;
    if ( ! t?.afloat ) continue;
    const { at } = t.afloat, look = [], o = [];
    let from = null;
    for ( let s = 0; s < t.n; s ++ ) {
      if ( t.prev[ s ] === s ) from = null;
      if ( at[ s * 7 ] === 255 || ! ( at[ s * 7 ] || at[ s * 7 + 1 ] || at[ s * 7 + 2 ] ) ) continue;
      if ( from !== null && Math.hypot( t.x[ s * 3 ] - t.x[ from * 3 ], t.x[ s * 3 + 1 ] - t.x[ from * 3 + 1 ], t.x[ s * 3 + 2 ] - t.x[ from * 3 + 2 ] ) < 0.005 ) continue;
      const d = [ 4, 5, 6 ].map( ( c ) => at[ s * 7 + c ] << 24 >> 24 ), l = Math.hypot( ...d ) || 1;
      look.push( from = s ); o.push( ...d.map( ( x ) => x / l ) );
    }
    lines.push( { id, q, t, look, out: o, was: null } );
  }
  // where the stations of a line are now, and how they are turned there
  const stand = ( { id, t, q } ) => {
    const e = now?.plan.get( id );
    if ( e?.own?.t === t ) return { x: e.own.pos, fr: e.own.fr };
    const M = q.mesh.matrix.elements, x = new Float64Array( t.n * 3 );
    for ( let i = 0; i < x.length; i += 3 ) for ( let c = 0; c < 3; c ++ ) x[ i + c ] = M[ c ] * t.x[ i ] + M[ 4 + c ] * t.x[ i + 1 ] + M[ 8 + c ] * t.x[ i + 2 ] + M[ 12 + c ];
    return { x, M };
  };
  // how deep each place of a line lies in a muscle: the way out to the first face, when that is one the ray leaves through
  const LONG = 0.03;
  const depth = ( line, { x, fr, M } ) => {
    const { look, out } = line, n = look.length, deep = new Float64Array( n ), inside = new Array( n ).fill( '' ), O = new Float64Array( n * 3 ), D = new Float64Array( n * 3 );
    const lo = [ 1e9, 1e9, 1e9 ], hi = [ - 1e9, - 1e9, - 1e9 ];
    look.forEach( ( s, i ) => {
      let [ a, b, c ] = [ out[ i * 3 ], out[ i * 3 + 1 ], out[ i * 3 + 2 ] ];
      if ( fr ) {
        const [ w, X, Y, Z ] = fr.subarray( s * 4, s * 4 + 4 ), p = Y * c - Z * b + w * a, q = Z * a - X * c + w * b, r = X * b - Y * a + w * c;
        [ a, b, c ] = [ a + 2 * ( Y * r - Z * q ), b + 2 * ( Z * p - X * r ), c + 2 * ( X * q - Y * p ) ];
      } else if ( M ) [ a, b, c ] = [ 0, 1, 2 ].map( ( k ) => M[ k ] * a + M[ 4 + k ] * b + M[ 8 + k ] * c );
      [ a, b, c ].forEach( ( d, k ) => { D[ i * 3 + k ] = d; const u = O[ i * 3 + k ] = x[ s * 3 + k ]; lo[ k ] = Math.min( lo[ k ], u - LONG ); hi[ k ] = Math.max( hi[ k ], u + LONG ); } );
    } );
    if ( ! n ) return { deep, inside };
    for ( const { id, g, m } of muscles ) {
      if ( ! g.userData.box ) { g.computeBoundingBox(); g.userData.box = g.boundingBox.clone().expandByScalar( 0.15 ); }
      const e = m.matrix.elements, P = g.getAttribute( 'position' ).array, I = g.index.array, W = new Float32Array( P.length ), first = new Float64Array( n ).fill( LONG ), leaves = new Uint8Array( n );
      const L = [ 1e9, 1e9, 1e9 ], H = [ - 1e9, - 1e9, - 1e9 ];
      for ( let i = 0; i < P.length; i += 3 ) for ( let c = 0; c < 3; c ++ ) { const u = W[ i + c ] = e[ c ] * P[ i ] + e[ 4 + c ] * P[ i + 1 ] + e[ 8 + c ] * P[ i + 2 ] + e[ 12 + c ]; if ( u < L[ c ] ) L[ c ] = u; if ( u > H[ c ] ) H[ c ] = u; }
      if ( L.some( ( u, c ) => u > hi[ c ] || H[ c ] < lo[ c ] ) ) continue;
      const mine = [];
      for ( let i = 0; i < n; i ++ ) if ( [ 0, 1, 2 ].every( ( c ) => { const u = O[ i * 3 + c ], w = u + LONG * D[ i * 3 + c ]; return Math.max( u, w ) >= L[ c ] && Math.min( u, w ) <= H[ c ]; } ) ) mine.push( i );
      if ( ! mine.length ) continue;
      for ( let k = 0; k < I.length; k += 3 ) {
        const a = I[ k ] * 3, b = I[ k + 1 ] * 3, c = I[ k + 2 ] * 3, ax = W[ a ], ay = W[ a + 1 ], az = W[ a + 2 ];
        const ex = W[ b ] - ax, ey = W[ b + 1 ] - ay, ez = W[ b + 2 ] - az, fx = W[ c ] - ax, fy = W[ c + 1 ] - ay, fz = W[ c + 2 ] - az, nx = ey * fz - ez * fy, ny = ez * fx - ex * fz, nz = ex * fy - ey * fx;
        for ( const i of mine ) {
          const o = i * 3, dx = D[ o ], dy = D[ o + 1 ], dz = D[ o + 2 ], det = dx * nx + dy * ny + dz * nz, tx = ax - O[ o ], ty = ay - O[ o + 1 ], tz = az - O[ o + 2 ], l = ( tx * nx + ty * ny + tz * nz ) / det;
          if ( ! ( l >= 0 && l < first[ i ] ) ) continue;
          const qx = l * dx - tx, qy = l * dy - ty, qz = l * dz - tz, ff = fx * fx + fy * fy + fz * fz, ee = ex * ex + ey * ey + ez * ez, ef = ex * fx + ey * fy + ez * fz, qe = qx * ex + qy * ey + qz * ez, qf = qx * fx + qy * fy + qz * fz, w = ee * ff - ef * ef, u = ( ff * qe - ef * qf ) / w, h = ( ee * qf - ef * qe ) / w;
          if ( u >= 0 && h >= 0 && u + h <= 1 ) { first[ i ] = l; leaves[ i ] = det > 0; }
        }
      }
      for ( const i of mine ) if ( leaves[ i ] && first[ i ] < LONG && first[ i ] > deep[ i ] ) { deep[ i ] = first[ i ]; inside[ i ] = id; }
    }
    return { deep, inside };
  };
  for ( const l of lines ) l.was = depth( l, stand( l ) ).deep;
  // where a line's end lies on another line: how far apart the two are
  const by = new Map( lines.map( ( l ) => [ l.id, l ] ) );
  const apart = ( l, [ s, to, p ], at ) => { const o = at( by.get( to || l.id ) ), x = at( l ), k = Math.floor( p ), u = p - k; return Math.hypot( ...[ 0, 1, 2 ].map( ( c ) => x[ s * 3 + c ] - o[ k * 3 + c ] * ( 1 - u ) - ( u && o[ k * 3 + 3 + c ] * u ) ) ); };
  const rows = [], bare = [];
  const look = ( id ) => {
    const row = { id, places: 0, buried: 0, worst: 0, at: '', under: [], ends: 0, open: 0, off: 0, end: '' };
    const spots = new Map( lines.map( ( l ) => [ l, stand( l ) ] ) );
    for ( const l of lines ) {
      if ( ! now?.plan.has( l.id ) ) continue;
      const { deep, inside } = depth( l, spots.get( l ) );
      let mine = 0;
      deep.forEach( ( d, i ) => {
        const by = ( d - l.was[ i ] ) * 1000;
        row.places ++;
        if ( by > 3 ) mine ++;
        if ( by > row.worst ) { row.worst = by; row.at = `${ l.id } in ${ inside[ i ] }`; }
      } );
      row.buried += mine;
      if ( deep.length >= 5 && mine > deep.length / 2 ) row.under.push( `${ l.id } (${ mine } of ${ deep.length } places)` );
      for ( const tie of l.t.afloat.ties ) {
        if ( ! by.has( tie[ 1 ] || l.id ) ) continue;
        const off = 1000 * ( apart( l, tie, ( x ) => spots.get( x ).x ) - apart( l, tie, ( x ) => x.t.x ) );
        row.ends ++;
        if ( off > 1 ) row.open ++;
        if ( off > row.off ) { row.off = off; row.end = `${ l.id } on ${ tie[ 1 ] || 'itself' }`; }
      }
    }
    rows.push( row );
  };
  const joints = Object.keys( app.joints.data.motions ).filter( ( m ) => app.joints.data.motions[ m ].kind !== 'follow' ), acting = muscles.map( ( m ) => m.id );
  const all = ( only.length ? only : [ ...joints, ...acting ] ).filter( ( id, i ) => i % parts === part - 1 );
  let data = null;
  for ( const id of all ) {
    if ( ! v.parts.has( id ) ) { if ( app.joints.hold( id, at ) ) { look( id ); app.joints.stop(); } continue; }
    // (a muscle's own Play: the data that they go by are the card's; the first card is opened for them)
    if ( ! data ) {
      for ( const m of acting ) {
        app.pickFromList( m ); await wait( 1500 );
        const r = document.getElementById( 'motion-range' );
        if ( ! r ) continue;
        now = null; r.value = '0'; r.dispatchEvent( new Event( 'input' ) ); await wait( 300 );
        if ( now?.data ) { data = now.data; r.value = '0'; break; }
      }
      app.viewer.select?.( null ); await wait( 800 );
      if ( ! data ) return { rows, lines: lines.length, bare: [ 'no muscle has a Play' ] };
    }
    const play = new MuscleMotion( v, data, [ id ], data.plays?.[ id ] );
    if ( ! data.muscles?.[ id ]?.length || ! play.ok || data.drape?.[ id ] ) continue;
    play.set( at ); look( id ); play.stop();
  }
  return { rows, lines: lines.length, level: v.level };
}, [ only, at, part ] );
await b.close();
const bad = out.rows.filter( ( r ) => r.buried > SHARE * r.places || r.under.length || r.open );
const mm = ( x ) => x.toFixed( 1 ), sum = ( k ) => out.rows.reduce( ( s, r ) => s + r[ k ], 0 );
for ( const r of ( process.env.ALL ? out.rows : bad ) ) console.log( `  ${ r.id }: ${ r.buried } of ${ r.places } places buried by more than 3 mm` + ( r.worst > 0.05 ? `, the deepest by ${ mm( r.worst ) } (${ r.at })` : '' ) + ( r.under.length ? `; under the flesh: ${ r.under.join( ', ' ) }` : '' ) + ( r.off > 0.05 ? `; ${ r.open } of ${ r.ends } branches off their trunks, the furthest by ${ mm( r.off ) } mm (${ r.end })` : '' ) );
if ( errs.length ) console.log( 'page errors:', errs.slice( 0, 3 ) );
if ( out.bare ) console.log( out.bare.join() );
const fail = bad.length || errs.length || ! sum( 'places' ) || out.bare;
console.log( `MOTION AFLOAT: ${ fail ? 'FAIL' : 'PASS' } (${ bad.length } of ${ out.rows.length } movements and Plays${ at < 1 ? ' at ' + at + ' of the way' : '' } bury a line or part a branch; ${ out.lines } nerves and vessels, ${ sum( 'places' ) } places looked at, ${ sum( 'buried' ) } buried by more than 3 mm, the deepest by ${ mm( Math.max( 0, ...out.rows.map( ( r ) => r.worst ) ) ) }; ${ sum( 'ends' ) } branches, the furthest off by ${ mm( Math.max( 0, ...out.rows.map( ( r ) => r.off ) ) ) } mm; ${ out.level })` );
process.exit( fail ? 1 : 0 );
