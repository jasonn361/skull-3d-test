// Carry-over gate: what a student has on this device from the old build (settings, note pages with ink, a starred
// page, review answers) is the same after the new build was opened and walked through, and the new build shows the
// same settings, the same pages and the same progress numbers. For a release that changes the page's frame.
// And a device on which nothing was ever chosen: it stays in the language it had (js/page_lang.js).
// node tests/ipad/carry_gate.mjs ROOT [landscape|portrait|phone]   (ROOT holds old/ and new/ as for notes_gate.mjs;
// last line CARRY GATE: PASS|FAIL)
import * as L from './lib.mjs';
const [ root, orient = 'landscape' ] = process.argv.slice( 2 );
const { chromium } = L.loadPlaywright();
const srv = await L.serve( root );
const browser = await chromium.launch( { args: L.launchArgs( false ) } );
const PARTS = [ 'humerus_r', 'scapula_r' ];
const bad = [], good = [];
const check = ( name, ok, detail ) => { ( ok ? good : bad ).push( name ); console.log( ( ok ? '  ok ' : '  x  ' ) + name + ( ok ? '' : ': ' + JSON.stringify( detail ).slice( 0, 900 ) ) ); };

const dump = ( page ) => page.evaluate( async () => {
  const out = { ls: {}, idb: {} };
  for ( let i = 0; i < localStorage.length; i ++ ) { const k = localStorage.key( i ); out.ls[ k ] = localStorage.getItem( k ); }
  // (a picture or ink kept as bytes: written out, JSON alone would show it as an empty object)
  const plain = async ( v ) => {
    if ( v instanceof Blob ) return [ 'blob', v.type, [ ...new Uint8Array( await v.arrayBuffer() ) ].reduce( ( a, b ) => ( a * 31 + b ) >>> 0, 7 ), v.size ];
    if ( v instanceof ArrayBuffer ) return [ 'buffer', ...new Uint8Array( v ) ];
    if ( ArrayBuffer.isView( v ) ) return [ v.constructor.name, ...v ];
    if ( Array.isArray( v ) ) return Promise.all( v.map( plain ) );
    if ( v && typeof v === 'object' ) { const o = {}; for ( const k of Object.keys( v ).sort() ) o[ k ] = await plain( v[ k ] ); return o; }
    return v;
  };
  for ( const { name } of await indexedDB.databases() ) {
    out.idb[ name ] = await new Promise( ( ok ) => { const r = indexedDB.open( name ); r.onsuccess = async () => { const db = r.result, o = {};
      for ( const s of db.objectStoreNames ) {
        const get = ( all ) => new Promise( ( k ) => { const q = db.transaction( s ).objectStore( s )[ all ](); q.onsuccess = () => k( q.result ); q.onerror = () => k( [] ); } );
        const keys = await get( 'getAllKeys' ), rows = await get( 'getAll' );
        o[ s ] = {};
        for ( let i = 0; i < keys.length; i ++ ) o[ s ][ JSON.stringify( keys[ i ] ) ] = JSON.stringify( await plain( rows[ i ] ) );
      }
      db.close(); ok( o ); }; r.onerror = () => ok( {} ); } );
  }
  return out;
} );
const settings = ( page ) => page.evaluate( () => { const s = window.skullApp.state; return Object.fromEntries( [ 'lang', 'theme', 'look', 'outlines', 'depth', 'ghost', 'ghostSide', 'crude' ].filter( ( k ) => k in s ).map( ( k ) => [ k, s[ k ] ] ) ); } );
const click = ( page, sel, ms = 500 ) => page.evaluate( ( sel ) => { const e = document.querySelector( sel ); if ( e ) e.click(); return !! e; }, sel ).then( async ( ok ) => { await page.waitForTimeout( ms ); return ok; } );
// what each row of the progress list counts (its regions in the same order, js/dash.js progressTree): the ids of its items
const itemsOf = ( page ) => page.evaluate( () => { const e = window.skullApp.review.engine; return e.studyParts().filter( ( p ) => p.kind === 'region' ).map( ( r ) => e.partItems( r.focus ) ); } );
// the numbers of the dashboard's progress list, row by row
const progress = async ( page ) => {
  await click( page, '#btn-review', 1500 );
  const tabs = await page.locator( '#review-panel .dash-nav-btn' ).count();
  for ( let i = tabs - 1; i >= 0; i -- ) {
    await page.evaluate( ( i ) => document.querySelectorAll( '#review-panel .dash-nav-btn' )[ i ].click(), i ); await page.waitForTimeout( 900 );
    const rows = await page.evaluate( () => [ ...document.querySelectorAll( '#dash-tree .dash-row' ) ].map( ( r ) => [ r.querySelector( '.dash-row-name' )?.textContent, r.querySelector( '.dash-row-line' )?.textContent ].join( ': ' ) ) );
    if ( rows.length ) return rows;
  }
  return [];
};

// ---- the old build: settings, two note pages with a line drawn on each, one starred, answers of a review round ----
const base = srv.url + 'old/';
// (a device in dark mode: the light look has to come from the setting)
const { page } = await L.openApp( browser, base, '?section=upper_limb&home=0', orient, ( page ) => page.emulateMedia( { colorScheme: 'dark' } ) );
await L.dismissHints( page );
for ( const sel of [ '#lang-seg [data-lang="en"]', '#theme-seg [data-theme="light"]', '#look-seg [data-look="coded"]', '#btn-outlines', '#depth-seg [data-depth="all"]', '#ghost-seg [data-ghost="off"]' ] ) await click( page, sel, 400 );
const vp = page.viewportSize();
for ( const [ i, id ] of PARTS.entries() ) {
  await page.goto( base + '?section=upper_limb&home=0&select=' + id ); await L.waitReady( page );
  await click( page, '#card-tab-notes', 700 ); await click( page, '#note-page-add', 700 );
  await click( page, '.note-bg-row[data-bg="' + [ 'lined', 'grid' ][ i ] + '"]', 2500 );
  const finger = await L.visible( page, '#np-finger' );
  if ( finger && await finger.getAttribute( 'aria-pressed' ) !== 'true' ) { await finger.tap(); await page.waitForTimeout( 300 ); }
  await L.fingerPath( page, L.line( vp.width * 0.35, vp.height * 0.4, vp.width * 0.6, vp.height * 0.55 ) );
  await page.waitForTimeout( 1200 );
  if ( i === 0 ) await click( page, '#np-star', 600 );
  await click( page, '.np-back', 1200 );
}
await page.goto( base + '?section=upper_limb&home=0' ); await L.waitReady( page );
await click( page, '#btn-review', 1500 ); await click( page, '#review-start', 1500 );
let answers = 0;
for ( let i = 0; i < 24 && answers < 8; i ++ ) {
  const did = await L.answerStep( page, { x: 80, y: 90, width: vp.width * 0.4, height: vp.height * 0.4 } ).catch( () => null );
  if ( ! did ) break;
  if ( /^(picked|typed|checked|tap)/.test( did ) ) answers ++;
  await page.waitForTimeout( 500 );
}
await page.goto( base + '?section=upper_limb&home=0' ); await L.waitReady( page );
const was = { set: await settings( page ), rows: await progress( page ), items: await itemsOf( page ) };
await page.goto( base + '?section=upper_limb&home=0' ); await L.waitReady( page );
const before = await dump( page ), count = ( d ) => Object.entries( d.idb ).map( ( [ n, o ] ) => n + ' ' + Object.entries( o ).map( ( [ s, r ] ) => s + ' ' + Object.keys( r ).length ).join( ', ' ) ).join( '; ' );
console.log( 'made on the old build:', count( before ), '|', JSON.stringify( was.set ), '| answers', answers );

// ---- the new build: the same settings, pages and numbers; then a walk through its pages that changes nothing ----
const next = srv.url + 'new/';
await page.goto( next + '?section=upper_limb&home=0' ); await L.waitReady( page );
const now = { set: await settings( page ), rows: await progress( page ), items: await itemsOf( page ) };
check( 'the settings are the same', JSON.stringify( now.set ) === JSON.stringify( was.set ), { was: was.set, now: now.set } );
// (what is known and right stays, and nothing leaves the list. A row's total may only grow, and only by items that the new build asks and the
// old one did not: a new landmark, or one that a release moves from All to Core. They are named here.)
const more = now.items.map( ( ids, i ) => ids.filter( ( id ) => ! ( was.items[ i ] || [] ).includes( id ) ) );
const gone = was.items.flatMap( ( ids, i ) => ids.filter( ( id ) => ! ( now.items[ i ] || [] ).includes( id ) ) );
const want = was.rows.map( ( r, i ) => r.replace( '/' + was.items[ i ]?.length + ' ', '/' + ( was.items[ i ]?.length + ( more[ i ] || [] ).length ) + ' ' ) );
if ( more.flat().length ) console.log( 'new in the progress list:', more.flat().join( ', ' ) );
check( 'the progress list has the same numbers (' + was.rows.length + ' rows)', was.rows.length > 3 && was.items.length === was.rows.length && ! gone.length && JSON.stringify( now.rows ) === JSON.stringify( want ),
  { rows: [ was.rows.length, now.rows.length, was.items.length ], gone: gone.slice( 0, 6 ), differ: want.map( ( r, i ) => [ was.rows[ i ], r, now.rows[ i ] ] ).filter( ( [ , a, b ] ) => a !== b ).slice( 0, 6 ) } );
await page.goto( next + '?section=upper_limb&home=0' ); await L.waitReady( page );
await click( page, '#my-notes-quick', 1500 ); await page.locator( '.my-notes-row' ).first().waitFor( { timeout: 20000 } ).catch( () => {} );
const list = await page.evaluate( () => document.querySelectorAll( '.my-notes-row' ).length );
check( 'My notes lists both parts', list >= PARTS.length, list );
for ( const id of PARTS ) {
  await page.goto( next + '?section=upper_limb&home=0&select=' + id ); await L.waitReady( page );
  await click( page, '#card-tab-notes', 900 );
  const opened = await click( page, '#card .note-page-row, #card .note-thumb, #card [data-page]', 2500 );
  const ink = await page.evaluate( async () => { const pg = ( await import( './js/note_page.js' ) ).openPage(); return pg ? { part: pg.part.id, recs: pg.ink.recs.length, kind: pg.page.bg && pg.page.bg.kind } : null; } );
  check( 'the page of ' + id + ' opens with its line', opened && !! ink && ink.part === id && ink.recs === 1, { opened, ink } );
  await click( page, '.np-back', 1200 );
}
await page.goto( next + '?section=upper_limb' ); await L.waitReady( page ).catch( () => {} );
await click( page, '#rail-home', 1200 ); await click( page, '#rail-model', 1200 );
await click( page, '#btn-review', 1200 ); await click( page, '#review-start', 1500 );
await page.goto( next + '?section=upper_limb&home=0' ); await L.waitReady( page );
const after = await dump( page );
const lost = [], changed = [], added = [];
for ( const [ db, stores ] of Object.entries( before.idb ) ) for ( const [ s, rows ] of Object.entries( stores ) ) {
  const b = after.idb[ db ]?.[ s ] || {};
  for ( const [ k, v ] of Object.entries( rows ) ) if ( ! ( k in b ) ) lost.push( db + '/' + s + ' ' + k ); else if ( b[ k ] !== v ) changed.push( db + '/' + s + ' ' + k + ': ' + v.slice( 0, 160 ) + ' > ' + b[ k ].slice( 0, 160 ) );
  for ( const k of Object.keys( b ) ) if ( ! ( k in rows ) ) added.push( db + '/' + s + ' ' + k );
}
check( 'nothing stored on the old build is gone', ! lost.length, lost );
check( 'nothing stored on the old build has changed', ! changed.length, changed );
const keys = Object.keys( before.ls ).filter( ( k ) => after.ls[ k ] !== before.ls[ k ] );
console.log( 'new rows:', added.length ? added.join( '; ' ).slice( 0, 400 ) : 'none', '| localStorage different:', JSON.stringify( keys.map( ( k ) => [ k, String( before.ls[ k ] ).slice( 0, 160 ), String( after.ls[ k ] ).slice( 0, 160 ) ] ) ) );
// back on the old build (a release that has to be taken back): it still reads what the new one left
await page.goto( base + '?section=upper_limb&home=0' ); await L.waitReady( page );
const back = await settings( page );
check( 'the old build still reads the settings after a visit to the new one', JSON.stringify( back ) === JSON.stringify( was.set ), { was: was.set, back } );
check( 'no error on the way', ! page.problems.length, page.problems.slice( 0, 4 ) );

// ---- a student who never touched the language menu: no language is among what the old build left on the device, only that it
// was there (person, 2026-12-28: new readers start in English, "current user's preferences stay the same")
const quiet = await ( await L.newIpad( browser, orient ) ).newPage(), seen = [];
for ( const build of [ 'old', 'new', 'new' ] ) {
  await quiet.goto( srv.url + build + '/' ); await L.waitReady( quiet );
  await quiet.waitForFunction( () => Object.keys( localStorage ).some( ( k ) => k !== 'skull.settings' ), null, { timeout: 15000 } ).catch( () => {} );
  seen.push( await quiet.evaluate( () => document.documentElement.lang + ' ' + document.getElementById( 'rail-home' )?.textContent.trim() ) );
}
check( 'a device on which no language was ever chosen stays in the one it had (' + seen[ 0 ] + ')', /^(vi|en) ./.test( seen[ 0 ] ) && seen.every( ( x ) => x === seen[ 0 ] ), seen );
console.log( 'CARRY GATE:', bad.length ? 'FAIL ' + bad.join( ', ' ) : 'PASS (' + good.length + ' checks)' );
if ( bad.length ) process.exitCode = 1;
await browser.close(); await srv.close();
