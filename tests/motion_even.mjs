// Release check (2026-12-28): what runs under the skin goes evenly when it is lifted over a swelling muscle (js/follow_afloat.js).
// Before, a muscle's face counted fully up to 5 mm beside a place of the line and then not at all, and the far side of a bent
// joint's fold was over the line from one moment to the next: so on the way of about half of all movements a vein or a nerve
// twitched, the small saphenous vein by 10 mm in the bending knee. Held at its end or halfway a movement does not show that
// (tests/motion_afloat.mjs).
// Since 2026-12-29 every other part that moves is looked at as well, by up to 300 of its points: in the bending knee the edges of
// the quadriceps tendon and the vasti twitched by 2 to 4 mm, as they were lifted out of the condyle now to the one side, now to the
// other (js/muscle_motion.js _wayOut).
// Every movement of content/joints.json and every muscle's own Play goes from rest to its end in 50 steps. Of each station of
// each line and of each point: how far the way of one step is another way than that of the step before. Where that is more than a millimetre
// the stretch is gone through once more, ten times as finely. What goes fast but evenly, or is pushed along from the moment
// that a muscle reaches it, does next to nothing there; what jumps does the same again: by more than 1 mm it fails.
// usage: NODE_PATH=$(npm root -g) node tests/motion_even.mjs "URL?section=ID" [movement or muscle ids]  -> "MOTION EVEN: PASS|FAIL"
//        (a view with the bones and the muscles, best with the nerves or vessels too; PART=1/3: every third movement)
import { createRequire } from 'node:module'; const { chromium } = createRequire( import.meta.url )( 'playwright' );
import { noDraw, part, byEngine } from './motion_opts.mjs';
const [ url, ...only ] = process.argv.slice( 2 );
const b = await chromium.launch(); const p = await b.newPage( { viewport: { width: 810, height: 1080 } } );
const errs = []; p.on( 'pageerror', ( e ) => errs.push( e.message ) );
await p.goto( byEngine( url ) );
await p.waitForFunction( () => { const v = window.skullApp?.viewer; return v?.level && window.skullApp.joints && [ ...v.parts.values() ].every( ( x ) => x.mesh || x.missing || x.aux ); }, null, { timeout: 240000 } );
await p.waitForTimeout( 1500 ); await noDraw( p );
const out = await p.evaluate( async ( [ only, [ part, parts ] ] ) => {
  const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
  app.joints.load( () => {} );
  for ( let i = 0; i < 200 && ! app.joints.data; i ++ ) await wait( 100 );
  v.renderNow = () => {};
  const map = JSON.parse( document.querySelector( 'script[type=importmap]' ).textContent ).imports, get = ( f ) => import( new URL( map[ './js/' + f ] || './js/' + f, location.href ).href );
  const { MuscleMotion } = await get( 'muscle_motion.js' ), { JointMotion } = await get( 'joint_motion.js' ), { MuscleDrape } = await get( 'muscle_drape.js' ), { readJson } = await get( 'joined.js' );
  const J = app.joints.data, data = await readJson( app.section.motionsUrl ), isJoint = ( id ) => !! J.motions[ id ];
  const joints = Object.keys( J.motions ).filter( ( id ) => J.motions[ id ].kind !== 'follow' && J.joints[ J.motions[ id ].joint ]?.bones?.some( ( b ) => v.parts.has( b ) ) ), plays = Object.keys( data.muscles || {} ).filter( ( id ) => v.parts.has( id ) );
  const all = ( only.length ? only : [ ...joints, ...plays ] ).filter( ( id, i ) => i % parts === part - 1 );
  const tubes = new Map( [ ...v.parts ].map( ( [ id, q ] ) => [ id, q.mesh?.geometry.userData.follow?.tube ] ).filter( ( [ , t ] ) => t?.afloat ) );
  const rows = [];
  for ( const id of all ) {
    const m = isJoint( id ) ? new JointMotion( v, J, [ id ] ) : new MuscleMotion( v, data, [ id ], data.plays?.[ id ] ), drape = ( isJoint( id ) ? J : data ).drape?.[ id ];
    if ( ! m.ok ) continue;
    if ( drape ) m.drape = new MuscleDrape( await ( await fetch( drape ) ).json(), ! isJoint( id ) && /_l$/.test( id ) );
    m.highlight = false;
    m.set( 0.5 );
    const mine = [ ...m.plan.keys() ].filter( ( q ) => v.parts.get( q )?.mesh ), row = { id, parts: mine.length, step: 0, jump: 0, at: 0, part: '' };
    const by = ( M, x, i, out ) => { for ( let c = 0; c < 3; c ++ ) out.push( M ? M[ c ] * x[ i ] + M[ 4 + c ] * x[ i + 1 ] + M[ 8 + c ] * x[ i + 2 ] + M[ 12 + c ] : x[ i + c ] ); };
    // where a line's stations are now, or a part's points
    const now = ( q ) => {
      const e = m.plan.get( q ), tube = tubes.get( q ), out = [];
      if ( tube && e.own ) return Float64Array.from( e.own.pos );
      const mesh = v.parts.get( q ).mesh, x = tube ? tube.x : mesh.geometry.getAttribute( 'position' ).array, M = tube ? e.M?.elements : mesh.matrix.elements;
      for ( let i = 0, skip = tube ? 3 : 3 * Math.max( 1, Math.floor( x.length / 900 ) ); i < x.length; i += skip ) by( M, x, i, out );
      return out;
    };
    // from one time to another in so many steps: for each part the largest change of its way, in mm, and when
    const go = ( from, to, steps, list ) => {
      const worst = list.map( () => [ 0, from ] );
      let was = [];
      for ( let k = 0; k <= steps; k ++ ) {
        const t = from + ( to - from ) * k / steps;
        m.set( t );
        was = [ ...was.slice( - 2 ), list.map( now ) ];
        if ( k > 1 ) list.forEach( ( _, j ) => { const [ a, b, c ] = was.map( ( w ) => w[ j ] ); for ( let i = 0; i < a.length; i += 3 ) { const d = 1000 * Math.hypot( a[ i ] - 2 * b[ i ] + c[ i ], a[ i + 1 ] - 2 * b[ i + 1 ] + c[ i + 1 ], a[ i + 2 ] - 2 * b[ i + 2 ] + c[ i + 2 ] ); if ( d > worst[ j ][ 0 ] ) worst[ j ] = [ d, t - ( to - from ) / steps ]; } } );
      }
      return worst;
    };
    for ( const [ j, [ d, t ] ] of go( 0, 1, 50, mine ).entries() ) {
      row.step = Math.max( row.step, d );
      if ( d <= 1 ) continue;
      const [ [ jump, at ] ] = go( Math.max( 0, t - 0.03 ), Math.min( 1, t + 0.03 ), 30, [ mine[ j ] ] );
      if ( jump > row.jump ) Object.assign( row, { jump, at, part: mine[ j ] } );
    }
    m.stop();
    if ( mine.length ) rows.push( row );
    await wait( 0 );
  }
  return { rows, lines: tubes.size };
}, [ only, part ] );
await b.close();
const bad = out.rows.filter( ( r ) => r.jump > 1 ).sort( ( a, b ) => b.jump - a.jump ), most = ( k ) => Math.max( 0, ...out.rows.map( ( r ) => r[ k ] ) ).toFixed( 1 );
for ( const r of bad ) console.log( `  ${ r.id }: ${ r.part } jumps by ${ r.jump.toFixed( 1 ) } mm at ${ r.at.toFixed( 3 ) } of the way` );
for ( const e of errs ) console.log( '  page error:', e );
const ok = ! bad.length && ! errs.length && out.rows.length > 0;
console.log( `MOTION EVEN: ${ ok ? 'PASS' : 'FAIL' } (${ bad.length } of ${ out.rows.length } movements and Plays make something jump; ${ most( 'parts' ).replace( '.0', '' ) } parts at most, ${ out.lines } nerves and vessels under the skin among those shown; the largest change of way in a step of 0.02 ${ most( 'step' ) } mm, gone through finely ${ most( 'jump' ) } mm)` );
process.exit( ok ? 0 : 1 );
