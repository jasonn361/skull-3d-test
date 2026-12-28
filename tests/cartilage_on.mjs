// Joint-surface cartilage check (2026-12-22): a part that lies on bones and says so (the model list's "on",
// tools/cartilage) must go exactly with its own bone in every movement, and be back as it was afterwards.
// usage: node tests/cartilage_on.mjs URL_WITH_?section=ID   (NODE_PATH = where playwright is)
// For every movement of content/joints.json that turns a bone of the view, at its full range and at each detail
// level: every point of such a part must be where its own bone's turn puts it (within 0.01 mm), its points must be
// read in the runs the model list gives (within 0.01 mm of its bone at rest is not asked: the sheet has a thickness),
// and after the movement stops the part must be exactly as before. A part that does not move although its bone
// does fails too. The same for the ink lines drawn on such a part (its border, models/<member>/baked_lines.json):
// both ends of every line must be where the turn of the line's own bone puts them (the model list's "on_lines" says
// which bone that is on a part that lies on several), and back as they were afterwards.
// Run it for every view with such parts before asking for a merge.
// The long views in parts side by side: PART=1/3 ... PART=3/3 takes every third movement, LEVELS=full,medium only those levels.
import { byEngine } from './motion_opts.mjs';
import { createRequire } from 'node:module'; const { chromium } = createRequire( import.meta.url )( 'playwright' );
const url = process.argv[ 2 ];
const [ share, shares ] = ( process.env.PART || '1/1' ).split( '/' ).map( Number ), only = process.env.LEVELS ? process.env.LEVELS.split( ',' ) : null;
if ( ! url ) { console.log( 'usage: node tests/cartilage_on.mjs URL_WITH_?section=ID' ); process.exit( 2 ); }
const b = await chromium.launch(); const p = await b.newPage( { viewport: { width: 1080, height: 810 } } );
const errors = [];
p.on( 'pageerror', ( e ) => errors.push( e.message ) );
await p.goto( byEngine( url ) );
await p.waitForFunction( () => [ ...( window.skullApp?.viewer?.parts?.values() || [] ) ].some( ( q ) => q.def?.on && q.mesh ), null, { timeout: 240000 } );
await p.waitForTimeout( 1500 );
const out = await p.evaluate( async ( [ share, shares, only ] ) => {
  const app = window.skullApp, v = app.viewer;
  const { JointMotion } = await import( new URL( 'js/joint_motion.js', document.baseURI ).href );
  const data = await ( await fetch( new URL( 'content/joints.json', document.baseURI ).href, { cache: 'no-cache' } ) ).json();
  const ap = ( m, a, i ) => { const x = a[ i ], y = a[ i + 1 ], z = a[ i + 2 ]; return [ m[ 0 ] * x + m[ 4 ] * y + m[ 8 ] * z + m[ 12 ], m[ 1 ] * x + m[ 5 ] * y + m[ 9 ] * z + m[ 13 ], m[ 2 ] * x + m[ 6 ] * y + m[ 10 ] * z + m[ 14 ] ]; };
  const rows = [], levels = [ 'low', 'medium', 'full' ].filter( ( l ) => ! only || only.includes( l ) );
  const start = v.level;
  for ( const level of levels ) {
    if ( v.level !== level ) { try { await app.setLevel( level ); } catch ( e ) { rows.push( { level, problem: 'level not loaded: ' + e.message } ); continue; } }
    await new Promise( ( r ) => setTimeout( r, 600 ) );
    const parts = [ ...v.parts ].filter( ( [ , q ] ) => q.def.on && q.mesh );
    // the runs of each part at this level, and its resting points
    const info = new Map();
    for ( const [ id, q ] of parts ) {
      const pos = q.mesh.geometry.getAttribute( 'position' ), n = pos.count, on = q.def.on;
      const runs = typeof on === 'string' ? [ [ on, n ] ] : Object.values( on ).find( ( rr ) => rr.reduce( ( a, r ) => a + r[ 1 ], 0 ) === n );
      if ( ! runs ) { rows.push( { level, id, problem: 'no run list adds up to its ' + n + ' points' } ); continue; }
      const missing = runs.map( ( r ) => r[ 0 ] ).filter( ( bid ) => ! v.parts.get( bid )?.mesh );
      if ( missing.length ) { rows.push( { level, id, problem: 'its bone is not in the view: ' + missing.join( ', ' ) } ); continue; }
      info.set( id, { runs, rest: pos.array.slice() } );
    }
    // the ink lines of this level: laid on its surfaces, and the ones on screen
    const L = v.innerLines, sleep = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
    const linesReady = () => { const lv = L?.levels.get( v.level ); return !! lv && ! lv.raw && L._ready( v.level, L._src( v.level ) ) && L.mesh.geometry === lv.geom; };
    // (a frame now and then, not marked as a motion: the lines are found and laid only while nothing moves)
    for ( let k = 0; k < 600 && ! linesReady(); k ++ ) { v.requestRender?.(); await sleep( 200 ); }
    if ( ! linesReady() ) rows.push( { level, problem: 'the ink lines of this level were not ready' } );
    let lineCount = 0;
    if ( linesReady() ) {
      const g = L.mesh.geometry, A = g.getAttribute( 'aA' ).array, B = g.getAttribute( 'aB' ).array, S = g.getAttribute( 'aPart' ).array;
      for ( const [ id, o ] of info ) {
        const slot = L.slot.get( id ), q = v.parts.get( id );
        let from = - 1, n = 0, runsFound = 0;
        for ( let i = 0; i < S.length; i ++ ) if ( S[ i ] === slot ) { if ( i === 0 || S[ i - 1 ] !== slot ) { runsFound ++; from = i; } n ++; }
        const listed = L.baked?.get( id )?.n;
        if ( ! listed ) { rows.push( { level, id, problem: 'no listed ink lines (baked_lines.json)' } ); continue; }
        if ( runsFound !== 1 || n !== listed ) { rows.push( { level, id, problem: `its ink lines are not its ${ listed } listed ones in one run (${ n } in ${ runsFound })` } ); continue; }
        const on = q.def.on, ol = typeof on === 'string' ? [ [ on, n ] ] : q.def.on_lines;
        if ( ! ol || ol.reduce( ( a, r ) => a + r[ 1 ], 0 ) !== n ) { rows.push( { level, id, problem: 'the model list does not say which bone each of its ' + n + ' lines lies on' } ); continue; }
        o.lines = { from, n, ol, a: A.slice( from * 3, ( from + n ) * 3 ), b: B.slice( from * 3, ( from + n ) * 3 ) };
        lineCount += n;
      }
    }
    let tested = 0, seen = 0;
    for ( const [ mid, m ] of Object.entries( data.motions ) ) {
      if ( m.kind === 'posture' ) continue;
      const j = data.joints[ m.joint ];
      if ( ! j || ! ( m.moving || j.moving || [] ).some( ( bid ) => v.parts.has( bid ) ) ) continue;
      if ( seen ++ % shares !== share - 1 ) continue;
      const motion = new JointMotion( v, data, [ mid ] );
      motion.set( 1 );
      tested ++;
      for ( const [ id, { runs, rest } ] of info ) {
        const q = v.parts.get( id ), pos = q.mesh.geometry.getAttribute( 'position' ).array, W = q.mesh.matrix.elements;
        let at = 0, worst = 0, moved = 0, should = 0;
        for ( const [ bid, k ] of runs ) {
          const B = v.parts.get( bid ).mesh.matrix.elements;
          const turns = B.some( ( x, i ) => Math.abs( x - ( i % 5 === 0 ? 1 : 0 ) ) > 1e-9 );
          for ( let i = at; i < at + k; i ++ ) {
            const now = ap( W, pos, i * 3 ), want = ap( B, rest, i * 3 );
            const d = Math.hypot( now[ 0 ] - want[ 0 ], now[ 1 ] - want[ 1 ], now[ 2 ] - want[ 2 ] );
            if ( d > worst ) worst = d;
            if ( turns ) { should ++; if ( Math.hypot( now[ 0 ] - rest[ i * 3 ], now[ 1 ] - rest[ i * 3 + 1 ], now[ 2 ] - rest[ i * 3 + 2 ] ) > 1e-7 ) moved ++; }
          }
          at += k;
        }
        if ( worst > 1e-5 ) rows.push( { level, id, motion: mid, problem: 'off its bone by ' + ( worst * 1000 ).toFixed( 3 ) + ' mm' } );
        else if ( should && ! moved ) rows.push( { level, id, motion: mid, problem: 'its bone turns but it stays' } );
      }
      // the ink lines: each end with its own bone (on a part that bends each end is put where it belongs; on one that turns whole they
      // stay as at rest and are turned with it as they are drawn: js/inner-lines.js)
      for ( const [ id, o ] of info ) {
        if ( ! o.lines ) continue;
        const g = L.mesh.geometry, A = g.getAttribute( 'aA' ).array, B = g.getAttribute( 'aB' ).array, { from, ol, a, b } = o.lines, W = v._motionLines?.has( id ) ? null : v.parts.get( id ).mesh.matrix.elements;
        let at = 0, worst = 0, off = 0;
        for ( const [ bid, k ] of ol ) {
          const M = v.parts.get( bid ).mesh.matrix.elements;
          for ( let i = at; i < at + k; i ++ ) for ( const [ now, rest ] of [ [ A, a ], [ B, b ] ] ) {
            const want = ap( M, rest, i * 3 ), o3 = ( from + i ) * 3, is = W ? ap( W, now, o3 ) : now.subarray( o3, o3 + 3 );
            const d = Math.hypot( is[ 0 ] - want[ 0 ], is[ 1 ] - want[ 1 ], is[ 2 ] - want[ 2 ] );
            if ( d > worst ) worst = d;
            if ( d > 1e-5 ) off ++;
          }
          at += k;
        }
        if ( worst > 1e-5 ) rows.push( { level, id, motion: mid, problem: `${ off } ends of its ink lines are off their bone, by up to ${ ( worst * 1000 ).toFixed( 3 ) } mm` } );
      }
      motion.stop();
      for ( const [ id, { rest } ] of info ) {
        const q = v.parts.get( id ), pos = q.mesh.geometry.getAttribute( 'position' ).array, W = q.mesh.matrix.elements;
        const same = rest.every( ( x, i ) => x === pos[ i ] ) && W.every( ( x, i ) => x === ( i % 5 === 0 ? 1 : 0 ) );
        if ( ! same ) rows.push( { level, id, motion: mid, problem: 'not back as it was after the movement' } );
      }
      for ( const [ id, o ] of info ) {
        if ( ! o.lines ) continue;
        const g = L.mesh.geometry, A = g.getAttribute( 'aA' ).array, B = g.getAttribute( 'aB' ).array, { from, n, a, b } = o.lines;
        let same = true;
        for ( let i = 0; i < n * 3 && same; i ++ ) same = A[ from * 3 + i ] === a[ i ] && B[ from * 3 + i ] === b[ i ];
        if ( ! same ) rows.push( { level, id, motion: mid, problem: 'its ink lines are not back as they were after the movement' } );
      }
    }
    rows.push( { level, parts: info.size, motions: tested, lines: lineCount } );
  }
  if ( v.level !== start ) await app.setLevel( start );
  return rows;
}, [ share, shares, only ] );
await b.close();
const bad = out.filter( ( r ) => r.problem ), sums = out.filter( ( r ) => ! r.problem );
for ( const r of sums ) console.log( `level ${ r.level }: ${ r.parts } parts on bones, ${ r.lines } ink lines on them, ${ r.motions } movements` );
for ( const r of bad.slice( 0, 60 ) ) console.log( 'FAIL', r.level, r.id || '', r.motion || '', r.problem );
for ( const e of errors ) console.log( 'ERR', e );
// (a page with fewer movements than parts to share them out to, the pelvis: a part can be left with none)
const ok = ! bad.length && ! errors.length && sums.length && sums.every( ( r ) => r.parts && ( r.motions || share > 1 ) && r.lines );
console.log( ok ? 'CARTILAGE ON BONES: PASS' : `CARTILAGE ON BONES: FAIL (${ bad.length } problems)` );
process.exit( ok ? 0 : 1 );
