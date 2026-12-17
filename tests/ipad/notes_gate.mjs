// Notes-upgrade gate: notes made on the old build stay byte-identical after the new build loads (same origin).
// node tests/ipad/notes_gate.mjs ROOT   (ROOT holds old/ = the live build, new/ = the build about to publish; last line NOTES GATE: PASS|FAIL)
import * as L from './lib.mjs';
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
console.log( 'NOTES GATE:', bad.length || st.pages.length < 3 ? 'FAIL ' + bad.join( ', ' ) : 'PASS', '(idb identical:', ! bad.length, ')' );
await browser.close(); await srv.close();
