// Release check (2026-12-22): a nerve or a vessel keeps its width when a joint moves. Before its points went each with the
// bones nearest to it, so the near and the far side of a tube parted where a joint bent far: the femoral vein swelled to a
// lump in the groin, the vessels behind the knee to a tangle. Now each of them brings its middle lines (tools/follow): the
// lines move, and every cross-section stays square on its line and keeps its size (js/follow_tube.js).
// Every movement of content/joints.json is held at its end. For each nerve and vessel, up to 300 of its points are taken, and
// for each the place straight across on the far wall of the same tube (along the point's normal, at rest; only where that
// wall faces the point squarely and is the only one on the way: a glancing hit, the wall of the next branch in a fork, or the
// other leg of a tube that bends back on itself is not a width; that a branch stays on its trunk is the affair of
// tools/follow/check.py). The distance of
// the two is the tube's width there. A tube that is stretched or bent keeps it but for a little, a tube that swells or goes
// flat does not: at most 3 in 100 of a part's widths may end more than a tenth larger or smaller than at rest, and none by
// more than half (and half a millimetre: the cleft of a fork is not a tube's width, and a hair of a nerve cannot swell).
// The widths are read at the finest level of detail, unless the address names another: the light models are only for far
// away, their tubes have triangles 7 to 14 mm long and bend in straight pieces, which changes a width there by itself.
// usage: NODE_PATH=$(npm root -g) node tests/motion_width.mjs "URL?section=ID" [movement ids]  -> "MOTION WIDTH: PASS|FAIL"
//        (a view with the bones and the nerves or vessels; without the muscles it takes about a minute; AT=0.5: every
//        movement held halfway instead of at its end)
import { createRequire } from 'node:module'; const { chromium } = createRequire( import.meta.url )( 'playwright' );
import { noDraw, at, byEngine } from './motion_opts.mjs';
const [ url, ...only ] = process.argv.slice( 2 );
const b = await chromium.launch(); const p = await b.newPage( { viewport: { width: 810, height: 1080 } } );
const errs = []; p.on( 'pageerror', ( e ) => errs.push( e.message ) );
await p.goto( byEngine( url + ( url.includes( 'level=' ) ? '' : '&level=full' ) ) );
await p.waitForFunction( () => { const v = window.skullApp?.viewer; return v?.level && window.skullApp.joints && [ ...v.parts.values() ].every( ( x ) => x.mesh || x.missing || x.aux ); }, null, { timeout: 240000 } );
await p.waitForTimeout( 1500 ); await noDraw( p );
const out = await p.evaluate( async ( [ only, at ] ) => {
  const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
  app.joints.load( () => {} );
  for ( let i = 0; i < 100 && ! app.joints.data; i ++ ) await wait( 100 );
  await wait( 1000 );
  // at rest: for up to 300 points of each part, the place straight across on the far wall of the same tube
  const tubes = [];
  for ( const [ id, q ] of v.parts ) {
    if ( ! q.mesh || ! /^(nerve|artery|vein)\./.test( id ) ) continue;      // (by what the part is, not by its layer: a layer may hold more than tubes)
    const g = q.mesh.geometry, P = g.getAttribute( 'position' ).array, N = g.getAttribute( 'normal' ).array, n = P.length / 3, pairs = []; let folded = 0;
    const ix = g.index ? g.index.array : Uint32Array.from( { length: n }, ( _, i ) => i ), nt = ix.length / 3;
    // which points belong to one tube: a part's branches are separate pieces, and two of them may lie side by side
    const piece = new Int32Array( n ), seen = new Map();
    const top = ( i ) => { while ( piece[ i ] !== i ) i = piece[ i ] = piece[ piece[ i ] ]; return i; };
    for ( let i = 0; i < n; i ++ ) {   // (points at the same place are one point: seams)
      const key = Math.round( P[ i * 3 ] * 1e6 ) + ',' + Math.round( P[ i * 3 + 1 ] * 1e6 ) + ',' + Math.round( P[ i * 3 + 2 ] * 1e6 );
      piece[ i ] = seen.has( key ) ? seen.get( key ) : ( seen.set( key, i ), i );
    }
    for ( let k = 0; k < ix.length; k += 3 ) { const a = top( ix[ k ] ); piece[ top( ix[ k + 1 ] ) ] = a; piece[ top( ix[ k + 2 ] ) ] = a; }
    const of = new Int32Array( nt ); for ( let k = 0; k < nt; k ++ ) of[ k ] = top( ix[ k * 3 ] );
    for ( let i = 0, step = Math.max( 1, Math.floor( n / 300 ) ); i < n; i += step ) {
      // a ray from the point into the tube, against its normal: the nearest wall it leaves through
      const ox = P[ i * 3 ], oy = P[ i * 3 + 1 ], oz = P[ i * 3 + 2 ], dx = - N[ i * 3 ], dy = - N[ i * 3 + 1 ], dz = - N[ i * 3 + 2 ], mine = top( i );
      let far = 0.014, hit = null; const met = [];
      for ( let k = 0; k < nt; k ++ ) {
        if ( of[ k ] !== mine ) continue;
        const a = ix[ k * 3 ] * 3, b = ix[ k * 3 + 1 ] * 3, c = ix[ k * 3 + 2 ] * 3;
        const e1x = P[ b ] - P[ a ], e1y = P[ b + 1 ] - P[ a + 1 ], e1z = P[ b + 2 ] - P[ a + 2 ], e2x = P[ c ] - P[ a ], e2y = P[ c + 1 ] - P[ a + 1 ], e2z = P[ c + 2 ] - P[ a + 2 ];
        const px = dy * e2z - dz * e2y, py = dz * e2x - dx * e2z, pz = dx * e2y - dy * e2x, det = e1x * px + e1y * py + e1z * pz;
        if ( Math.abs( det ) < 1e-14 ) continue;
        const tx = ox - P[ a ], ty = oy - P[ a + 1 ], tz = oz - P[ a + 2 ], u = ( tx * px + ty * py + tz * pz ) / det;
        if ( u < 0 || u > 1 ) continue;
        const qx = ty * e1z - tz * e1y, qy = tz * e1x - tx * e1z, qz = tx * e1y - ty * e1x, w = ( dx * qx + dy * qy + dz * qz ) / det;
        if ( w < 0 || u + w > 1 ) continue;
        const t = ( e2x * qx + e2y * qy + e2z * qz ) / det;
        if ( t > 0.0003 && t < 0.014 ) met.push( t );
        if ( t > 0.0003 && t < far ) { far = t; hit = [ i, a / 3, b / 3, c / 3, u, w, t ]; }
      }
      if ( ! hit ) continue;
      // (a second wall on the way: the tube bends back on itself there, or a branch starts inside it)
      if ( met.some( ( t ) => t > far + 0.0001 ) ) { folded ++; continue; }
      // ... which has to face the point: the far wall's normal there against the point's own
      const [ , a, b, c, u, w ] = hit, o = 1 - u - w, nn = ( k ) => o * N[ a * 3 + k ] + u * N[ b * 3 + k ] + w * N[ c * 3 + k ];
      const fx = nn( 0 ), fy = nn( 1 ), fz = nn( 2 );
      if ( ( fx * dx + fy * dy + fz * dz ) / ( Math.hypot( fx, fy, fz ) || 1 ) >= 0.9 ) pairs.push( hit );
    }
    tubes.push( { id, q, pairs, folded, own: !! g.userData.follow, worst: 0, at: '', bad: 0, moved: 0, most: 0, from: 0, to: 0 } );
  }
  // (what only goes along with a movement, the kneecap's glide with the knee's bend, is held with that movement, not alone)
  const ids = only.length ? only : Object.keys( app.joints.data.motions ).filter( ( m ) => app.joints.data.motions[ m ].kind !== 'follow' );
  let held = 0;
  for ( const m of ids ) {
    if ( ! app.joints.hold( m, at ) ) continue;
    held ++;
    for ( const t of tubes ) {
      const g = t.q.mesh.geometry;
      if ( ! g.userData.bent ) continue;   // (it did not bend in this movement: at rest, or carried as one piece)
      const P = g.getAttribute( 'position' ).array;
      let bad = 0;
      for ( const [ i, a, b, c, u, w, was ] of t.pairs ) {
        const o = 1 - u - w, x = ( k ) => o * P[ a * 3 + k ] + u * P[ b * 3 + k ] + w * P[ c * 3 + k ] - P[ i * 3 + k ];
        const now = Math.hypot( x( 0 ), x( 1 ), x( 2 ) ), off = Math.abs( now / was - 1 );
        if ( off > 0.1 ) bad ++;
        if ( off > t.most ) t.most = off;
        if ( Math.abs( now - was ) > 0.0005 && off > t.worst ) { t.worst = off; t.at = m; t.from = was; t.to = now; }
      }
      t.moved ++;
      t.bad = Math.max( t.bad, bad );
    }
    app.joints.stop();
  }
  return { held, level: v.level, tubes: tubes.map( ( t ) => ( { id: t.id, own: t.own, pairs: t.pairs.length, folded: t.folded, bad: t.bad, worst: t.worst, most: t.most, at: t.at, from: t.from, to: t.to, moved: t.moved } ) ) };
}, [ only, at ] );
await b.close();
const fail = out.tubes.filter( ( t ) => t.pairs && ( t.bad > 0.03 * t.pairs || t.worst > 0.5 ) );
const mm = ( x ) => ( x * 1000 ).toFixed( 1 );
for ( const t of fail.sort( ( a, c ) => c.worst - a.worst || c.bad / c.pairs - a.bad / a.pairs ).slice( 0, 12 ) ) console.log( `  ${ t.id }: ${ t.bad } of ${ t.pairs } widths change by more than a tenth` + ( t.worst ? `, the most by ${ Math.round( t.worst * 100 ) } in 100 (${ mm( t.from ) } to ${ mm( t.to ) } mm, ${ t.at })` : '' ) + ( t.own ? '' : ', no shares of its own' ) );
const none = out.tubes.filter( ( t ) => ! t.own ).length, pairs = out.tubes.reduce( ( s, t ) => s + t.pairs, 0 ), most = Math.max( 0, ...out.tubes.map( ( t ) => t.most ) );
const folded = out.tubes.reduce( ( s, t ) => s + t.folded, 0 ), bare = out.tubes.filter( ( t ) => ! t.pairs ).map( ( t ) => t.id );
if ( errs.length ) console.log( 'page errors:', errs.slice( 0, 3 ) );
if ( bare.length ) console.log( '  no width could be measured on:', bare.join( ', ' ) );
const bad = fail.length || errs.length || ! pairs || ! out.held || bare.length;
console.log( `MOTION WIDTH: ${ bad ? 'FAIL' : 'PASS' } (${ fail.length } of ${ out.tubes.length } nerves and vessels change their width; ${ out.held } movements${ at < 1 ? ' at ' + at + ' of the way' : '' }, ${ pairs } widths measured, the largest change ${ Math.round( most * 1000 ) / 10 } in 100; ${ folded } places left out where the tube bends back on itself or a branch starts; ${ none } parts without shares of their own; level ${ out.level })` );
process.exit( bad ? 1 : 0 );
