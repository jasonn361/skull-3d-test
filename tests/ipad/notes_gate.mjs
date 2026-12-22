// Notes-upgrade gate: notes made on the old build stay byte-identical after the new build loads (same origin).
// 2026-12-22: and pages made on the old build with a picture lying over writing that was there before it: on the new
// build the picture is moved, made smaller, turned and deleted, each time undone, with every stroke accounted for.
// node tests/ipad/notes_gate.mjs ROOT   (ROOT holds old/ = the live build, new/ = the build about to publish; last line NOTES GATE: PASS|FAIL)
import * as L from './lib.mjs';
import { noteHand } from './notes_hand.mjs';
const [ root ] = process.argv.slice( 2 );
const { chromium } = L.loadPlaywright();
const srv = await L.serve( root );
const browser = await chromium.launch( { args: L.launchArgs( false ) } );
const dump = ( page ) => page.evaluate( async () => {
  const out = { ls: {}, idb: {} };
  for ( let i = 0; i < localStorage.length; i ++ ) { const k = localStorage.key( i ); out.ls[ k ] = localStorage.getItem( k ); }
  for ( const { name } of await indexedDB.databases() ) {
    out.idb[ name ] = await new Promise( ( ok ) => { const r = indexedDB.open( name ); r.onsuccess = async () => { const db = r.result, o = {};
      for ( const s of db.objectStoreNames ) o[ s ] = await new Promise( ( k ) => { const q = db.transaction( s ).objectStore( s ).getAll(); q.onsuccess = () => k( q.result ); q.onerror = () => k( 'ERR' ); } );
      db.close(); ok( o ); }; r.onerror = () => ok( 'ERR' ); } );
  }
  return JSON.stringify( out );
} );
const { ctx, page } = await L.openApp( browser, srv.url + 'old/', '?section=lower_limb&lang=vi', 'portrait' );
await L.dismissHints( page );
const vp = page.viewportSize();
for ( const sec of [ 'lower_limb', 'vertebral_column', 'skull' ] ) {
  await page.goto( srv.url + 'old/?section=' + sec + '&lang=vi' ); await L.waitReady( page ); await L.dismissHints( page );
  const pt = await L.bonePoint( page );
  if ( ! pt ) { console.log( 'no bone', sec ); continue; }
  await page.touchscreen.tap( pt.x, pt.y ); await page.waitForTimeout( 1500 );
  await page.tap( '#card-tab-notes' ); await page.waitForTimeout( 700 );
  await page.tap( '#note-page-add' ); await page.waitForTimeout( 700 );
  await page.locator( '.note-bg-row' ).first().tap(); await page.waitForTimeout( 1500 );
  const finger = await L.visible( page, '#np-finger' );
  if ( finger && await finger.getAttribute( 'aria-pressed' ) !== 'true' ) { await finger.tap(); await page.waitForTimeout( 300 ); }
  await L.fingerPath( page, L.line( vp.width * 0.35, vp.height * 0.3, vp.width * 0.6, vp.height * 0.45 ) );
  await page.waitForTimeout( 1500 );
  await page.tap( '.np-back' ).catch( () => {} ); await page.waitForTimeout( 1000 );
}
const before = await dump( page );
const st = await L.notesStore( page );
console.log( 'seeded pages', st.pages.length, 'blobs', st.blobs.length, st.pages.map( ( p ) => p.part + '@' + p.sec ).join( ' ' ) );
for ( const sec of [ 'pelvis', 'lower_limb', 'vertebral_column', 'skull' ] ) {
  await page.goto( srv.url + 'new/?section=' + sec + '&lang=vi' ); await L.waitReady( page );
  await page.evaluate( () => document.getElementById( 'btn-mynotes' )?.click() ); await page.waitForTimeout( 1500 );
}
const after = await dump( page );
const a = JSON.parse( before ), b = JSON.parse( after );
const bad = [];
for ( const [ db, stores ] of Object.entries( a.idb ) ) for ( const [ s, rows ] of Object.entries( stores ) ) if ( JSON.stringify( rows ) !== JSON.stringify( b.idb[ db ]?.[ s ] ) ) bad.push( 'idb ' + db + '/' + s );
const lsChanged = Object.keys( a.ls ).filter( ( k ) => a.ls[ k ] !== b.ls[ k ] );
console.log( 'idb stores', Object.entries( a.idb ).map( ( [ d, s ] ) => d + ':' + Object.keys( s ).join( ',' ) ).join( ' ' ) );
console.log( 'localStorage changed', JSON.stringify( lsChanged.map( ( k ) => [ k, String( a.ls[ k ] ).slice( 0, 120 ), String( b.ls[ k ] ).slice( 0, 120 ) ] ) ) );
console.log( bad.length || st.pages.length < 3 ? 'FAIL ' + bad.join( ', ' ) : 'ok', '(idb identical:', ! bad.length, ')' );

// ---- a picture over writing that was there before it, made by hand on the old build ----
const h = noteHand( page ), J = JSON.stringify, inside = ( q, r ) => q[ 0 ] >= r[ 0 ] - 3 && q[ 2 ] <= r[ 2 ] + 3 && q[ 1 ] >= r[ 1 ] - 3 && q[ 3 ] <= r[ 3 ] + 3;
const faults = [], ok = ( c, what, more = '' ) => { if ( ! c ) faults.push( what ); console.log( '  ' + ( c ? 'ok   ' : 'FAIL ' ) + what + ( c ? '' : ' -- ' + more ) ); return !! c; };
const go = async ( build ) => { await page.goto( srv.url + build + '/?section=lower_limb&lang=vi' ); await L.waitReady( page ); await L.dismissHints( page ); await page.waitForFunction( () => window.skullApp?.notes, null, { timeout: 60000 } ); };
const open = async ( id ) => {
  await page.evaluate( async ( id ) => {
    localStorage.setItem( 'skull.notes.view3d', 'off' );
    const n = window.skullApp.notes, mp = window.skullApp.manifest.parts.find( ( x ) => x.id === 'femur_r' ), g = ( await import( './js/note_page.js' ) ).openPage();
    if ( g ) await g.close();
    await n.openPageOf( n.partInfo( mp ), id ? { pageId: id } : { bg: 'lined' } );
  }, id );
  await page.waitForTimeout( 1200 );
  return h.read();
};
const words = ( x, y ) => [ 0, 1, 2 ].flatMap( ( j ) => [ 0, 1 ].map( ( i ) => [ x + i * 130, y + j * 34, 100 ] ) );
// the writing, a 3D picture with a stroke on it (from the split 3D), the picture over the writing (where the old
// build put it, or dragged there by hand), one more stroke on the picture: answers what the page holds then
const make = async ( name, at, recolour ) => {
  await open();
  const older = await h.write( words( ...at ) );
  await h.mode( 'split' ); await h.on3d( 0.42, 0.42, 0.58, 0.5, 2500 ); await h.off();
  let s = await h.read(), q = h.pics( s )[ 0 ];
  const under = () => older.filter( ( id ) => s.strokes[ id ] && inside( s.strokes[ id ], q.rect ) );
  if ( q && under().length < 4 ) {   // not over the writing yet: dragged there
    await h.choose( q.id ); await h.move( q.id, at[ 0 ] - 20 - q.rect[ 0 ], at[ 1 ] - 20 - q.rect[ 1 ] );
    s = await h.read(); q = h.pics( s )[ 0 ];
  }
  if ( ! ok( !! q && under().length >= 4, 'old build, ' + name + ': the picture lies over the writing (' + ( q ? under().length : 0 ) + ' words under it)', J( s ) ) ) return null;
  await h.write( [ [ q.rect[ 0 ] + 240, q.rect[ 3 ] - 14, 80 ] ] );
  let seen = older;
  if ( recolour ) {
    // the words are chosen with the lasso and made blue: new strokes, stored after the picture
    await h.tap( '.np-tool[data-tool="select"]' );
    const a = await h.spot( at[ 0 ] - 12, at[ 1 ] - 14 ), b = await h.spot( at[ 0 ] + 112, at[ 1 ] + 82 );
    await L.fingerPath( page, [ ...L.line( a[ 0 ], a[ 1 ], b[ 0 ], a[ 1 ], 6 ), ...L.line( b[ 0 ], a[ 1 ], b[ 0 ], b[ 1 ], 6 ), ...L.line( b[ 0 ], b[ 1 ], a[ 0 ], b[ 1 ], 6 ), ...L.line( a[ 0 ], b[ 1 ], a[ 0 ], a[ 1 ], 6 ) ], 24, 100 );
    await page.waitForTimeout( 500 );
    await page.locator( '#np-sel .np-quick' ).nth( 1 ).tap(); await page.waitForTimeout( 500 );
    s = await h.read();
    seen = older.filter( ( id ) => s.strokes[ id ] );
    ok( seen.length === older.length - 3, 'old build, ' + name + ': three of the words were given another colour after the picture came', J( { older: older.length, asTheyWere: seen.length } ) );
    await h.pen();
  }
  s = await h.read(); q = h.pics( s )[ 0 ];
  await page.waitForTimeout( 1500 );
  return { name, id: s.id, older: seen, own: Object.keys( s.strokes ).filter( ( id ) => ! older.includes( id ) && inside( s.strokes[ id ], q.rect ) ), was: J( [ s.strokes, s.boxes ] ), strokes: Object.keys( s.strokes ).length };
};
const raw = async () => new Map( JSON.parse( await dump( page ) ).idb.study.blobs.filter( ( r ) => r.type === 'stroke' || r.type === 'box' || r.type === 'pic' ).map( ( r ) => [ r.id, J( r ) ] ) );
await go( 'old' );
const made = [];
made.push( await make( 'a picture where the app put it', [ 250, 520 ] ) );
made.push( await make( 'a picture dragged over writing', [ 100, 160 ] ) );
made.push( await make( 'words coloured after the picture came', [ 250, 520 ], true ) );
const seeded = await raw();
await go( 'new' );
for ( const m of made ) {
  if ( ! m ) continue;
  const s = await open( m.id );
  ok( J( [ s.strokes, s.boxes ] ) === m.was, 'new build, ' + m.name + ': the page opens as it was made (' + m.strokes + ' strokes)' );
  if ( m !== made[ 2 ] ) { ok( m.own.length === 2, 'new build, ' + m.name + ': two strokes were drawn on the picture', String( m.own.length ) ); await h.changePicture( ok, 'new build, ' + m.name, m.older, m.own ); }
  else {
    // stored after the picture: nothing tells that they were there first. They go with it, as on the old build, and Undo brings all back
    const plain = ( x ) => J( [ x.strokes, x.boxes ] );
    for ( const op of [ 'move', 'remove' ] ) {
      const pic = h.pics( await h.read() )[ 0 ];
      await h.choose( pic.id ); if ( op === 'move' ) await h.move( pic.id, 0, 90 ); else await h.remove();
      const b = await h.read();
      ok( m.older.every( ( id ) => b.strokes[ id ] ) && plain( b ) !== m.was, 'new build, ' + m.name + ', picture ' + op + 'd: the words that show they were there first stay' );
      await h.undo();
      ok( plain( await h.read() ) === m.was, 'new build, ' + m.name + ', picture ' + op + 'd: Undo brings back every stroke as it was' );
    }
  }
}
// deleted for good, then the app started again: the writing is there, the picture and its own strokes are not
if ( made[ 0 ] ) {
  const s0 = await open( made[ 0 ].id );
  await h.choose( h.pics( s0 )[ 0 ].id ); await h.remove(); await page.waitForTimeout( 1200 );
  await go( 'new' );
  const s = await open( made[ 0 ].id );
  ok( ! h.pics( s ).length && J( Object.keys( s.strokes ).sort() ) === J( [ ...made[ 0 ].older ].sort() ), 'new build: a picture deleted for good, the app started again: all the writing is there and nothing else', J( s ) );
}
const now = await raw(), changed = [ ...seeded ].filter( ( [ id, r ] ) => now.get( id ) !== r );
ok( seeded.size > 20 && ! changed.length, 'every stroke, box and picture record made on the old build is still stored, byte for byte (' + seeded.size + ')', J( changed.map( ( x ) => x[ 0 ] ) ) );
ok( ! page.problems.length, 'no errors on the page', page.problems.slice( 0, 5 ).join( ' | ' ) );
console.log( 'NOTES GATE:', bad.length || st.pages.length < 3 || faults.length ? 'FAIL ' + [ ...bad, ...faults ].join( ', ' ) : 'PASS' );
await browser.close(); await srv.close();
