// Notes-upgrade gate: notes made on the old build stay byte-identical after the new build loads (same origin).
// 2026-12-22: and pages made on the old build with a picture lying over writing that was there before it: on the new
// build the picture is moved, made smaller, turned and deleted, each time undone, with every stroke accounted for.
// 2026-12-22: and notes on a part that the model no longer draws (the sheath of the rectus abdominis): they stand under
// "Phần đã đổi" with the name they were made under, and every page opens as it was made.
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
// My notes is opened in each of four views of the new build. (Until 2026-12-22 this step asked for a button by an id that
// never was, so it clicked nothing and only loaded the views.) The list must come up and name every part that got a page
// on the old build: `listedIn` holds, per view, the parts it does not name, or null where the list did not open.
const seededParts = [ ...new Set( st.pages.map( ( p ) => p.part ) ) ], listedIn = [];
for ( const sec of [ 'pelvis', 'lower_limb', 'vertebral_column', 'skull' ] ) {
  await page.goto( srv.url + 'new/?section=' + sec + '&lang=vi' ); await L.waitReady( page );
  await page.waitForFunction( () => document.getElementById( 'my-notes-quick' ) || document.getElementById( 'my-notes-btn' ), null, { timeout: 20000 } ).catch( () => {} );
  await page.evaluate( () => ( document.getElementById( 'my-notes-quick' ) || document.getElementById( 'my-notes-btn' ) )?.click() );
  await page.waitForFunction( ( ids ) => ids.every( ( id ) => document.querySelector( '#my-notes .my-notes-row[data-part="' + id + '"]' ) ), seededParts, { timeout: 20000 } ).catch( () => {} );
  listedIn.push( [ sec, await page.evaluate( ( ids ) => {
    const p = document.getElementById( 'my-notes' ), r = p?.getBoundingClientRect();
    return p && r.width > 0 && r.height > 0 ? ids.filter( ( id ) => ! p.querySelector( '.my-notes-row[data-part="' + id + '"]' ) ) : null;
  }, seededParts ) ] );
  await page.waitForTimeout( 1500 );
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
ok( seededParts.length >= 3 && listedIn.every( ( [ , missing ] ) => missing && ! missing.length ), 'new build: My notes opens in each of the four views and names every part that got a page on the old build (' + seededParts.length + ')', J( listedIn ) );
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

// ---- a part that the model no longer draws ----
// (person 2026-12-22: "remove the sheath for the rectus abdominus"; a note made on it must still open) While the old
// build still draws it the notes are made by hand: a typed note, a page with writing and a 3D picture, a label page of
// the part, a label page of its group made from the muscle beside it. Once the old build has left it out too, a typed
// note and a written page are put into the store as an older version left them.
const GONE = { id: 'muscle.rectus_sheath_r', beside: 'muscle.rectus_abdominis_r', sec: 'thorax_muscles', view: 'mix-thorax--bone-muscle', name: { vi: 'Bao cơ thẳng bụng (phải)', en: 'Rectus sheath (right)' }, text: 'Bao cơ thẳng bụng: lá trước và lá sau' };
const view = async ( build ) => { await page.goto( srv.url + build + '/?section=' + GONE.view + '&lang=vi' ); await L.waitReady( page ); await L.dismissHints( page ); await page.waitForFunction( () => window.skullApp?.notes?.notes && window.skullApp.viewer?.level, null, { timeout: 240000 } ); await page.waitForTimeout( 2500 ); };
const leave = async () => { await page.tap( '.np-back' ).catch( () => {} ); await page.waitForTimeout( 1200 ); };
const kept = async ( what ) => { const s = await h.read(); return s ? { what, id: s.id, was: J( [ s.strokes, s.boxes ] ), strokes: Object.keys( s.strokes ).length, pics: h.pics( s ).length } : null; };
const gone = { pages: [], group: null, drawn: false };
await view( 'old' );
gone.drawn = await page.evaluate( ( id ) => window.skullApp.viewer.parts.has( id ), GONE.id );
if ( gone.drawn ) {
  const notesOf = async ( id ) => { await page.evaluate( ( id ) => window.skullApp.pickFromList( id ), id ); await page.waitForTimeout( 1500 ); await page.tap( '#card-tab-notes' ); await page.waitForTimeout( 800 ); };
  const addPage = async ( bg ) => { await page.tap( '#note-page-add' ); await page.waitForTimeout( 700 ); await page.locator( '.note-bg-row[data-bg="' + bg + '"]' ).tap(); await page.waitForTimeout( 1500 ); };
  await notesOf( GONE.id );
  await page.locator( '#notes-body textarea' ).first().fill( GONE.text ); await page.evaluate( () => document.activeElement && document.activeElement.blur() ); await page.waitForTimeout( 1500 );
  await addPage( 'lined' );
  await h.write( [ [ 120, 200, 110 ], [ 260, 200, 110 ], [ 120, 240, 110 ] ] );
  await h.mode( 'split' ); await h.on3d( 0.42, 0.42, 0.58, 0.5, 2500 ); await h.off();
  let pg = await kept( 'a page with writing and a 3D picture' );
  if ( ok( pg && pg.strokes >= 4 && pg.pics === 1, 'old build, ' + GONE.id + ': a page with writing and a 3D picture of it', J( pg ) ) ) gone.pages.push( pg );
  await leave();
  await notesOf( GONE.id );
  await addPage( 'label' );
  if ( ! await page.locator( '.lg-go' ).isDisabled() ) {      // (it has landmarks of its own: its label page)
    await page.locator( '.lg-go' ).tap(); await page.waitForTimeout( 6000 );
    await h.write( [ [ 60, 60, 90 ] ] );
    pg = await kept( 'its label page' );
    if ( ok( pg && pg.strokes === 1, 'old build, ' + GONE.id + ': a label page of it, with a stroke', J( pg ) ) ) gone.pages.push( pg );
    await leave();
  }
  await notesOf( GONE.beside );
  await addPage( 'label' );
  await page.locator( '.lg-row' ).nth( 1 ).tap(); await page.waitForTimeout( 400 );
  await page.locator( '.lg-seg-btn[data-depth="names"]' ).tap().catch( () => {} ); await page.waitForTimeout( 300 );
  await page.locator( '.lg-go' ).tap(); await page.waitForTimeout( 8000 );
  await h.write( [ [ 60, 60, 90 ] ] );
  pg = await kept( 'the label page of its group' );
  const among = await page.evaluate( async ( id ) => { const g = ( await import( './js/note_page.js' ) ).openPage(); return !! g?.page.bg.label?.group?.parts.includes( id ); }, GONE.id );
  if ( ok( pg && pg.strokes === 1 && among, 'old build: a label page of the group that ' + GONE.id + ' belongs to, with a stroke', J( pg ) ) ) gone.group = pg;
  await leave();
} else {
  const id = await page.evaluate( async ( G ) => {
    const { packPoints } = await import( './js/notes_pack.js' ), notes = window.skullApp.notes.notes, id = 'page:' + notes.dev + '-' + Date.now() + '-gone';
    await notes.writeStroke( { id, part: G.id, sec: G.sec, name: G.name, tags: [], bg: { kind: 'lined' }, sheet: { w: 810, h: 1146 } },
      { hlc: notes.stamp(), tool: 0, colour: 0, width: 1, smooth: 1, press: false, n: 2, pts: packPoints( [ { x: 120, y: 140, p: 0.5, t: 0 }, { x: 300, y: 180, p: 0.5, t: 16 } ] ) } );
    await notes.writeText( G.id, G.text, null, [], { name: G.name, sec: G.sec } );
    return id;
  }, GONE );
  gone.pages.push( { what: 'a written page', id, was: null, strokes: 1, pics: 0 } );
  await page.waitForTimeout( 1500 );
}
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
// the part the model no longer draws: its notes under "Phần đã đổi", by the name they were made under, each page as it was
await view( 'new' );
ok( ! await page.evaluate( ( id ) => window.skullApp.viewer.parts.has( id ), GONE.id ), 'new build: ' + GONE.id + ' is not drawn' );
const myNotes = async () => {
  if ( ! await page.locator( '#my-notes .my-notes-row' ).first().isVisible().catch( () => false ) ) await page.evaluate( () => document.getElementById( 'my-notes-quick' ).click() );
  await page.waitForFunction( ( id ) => document.querySelector( '#my-notes .my-notes-row[data-part="' + id + '"]' ), GONE.id, { timeout: 20000 } ).catch( () => {} );
  const row = () => page.evaluate( ( id ) => { const r = document.querySelector( '#my-notes .my-notes-row[data-part="' + id + '"]' ), box = r && r.parentElement; return r ? { retired: box.classList.contains( 'my-notes-retired' ), head: r.closest( '.my-notes-sec' ).querySelector( '.my-notes-section' ).innerText.trim(), name: r.querySelector( '.my-notes-name' ).innerText.trim(), open: r.getAttribute( 'aria-expanded' ) === 'true', text: box.querySelector( '.my-notes-text' )?.innerText ?? null, thumbs: box.querySelectorAll( '.note-thumbs button' ).length } : null; }, GONE.id );
  let r = await row();
  if ( r && ! r.open ) { await page.locator( '#my-notes .my-notes-row[data-part="' + GONE.id + '"]' ).tap(); await page.waitForTimeout( 1000 ); r = await row(); }
  return r;
};
const listed = await myNotes();
ok( listed && listed.retired && listed.head === 'Phần đã đổi' && listed.name === GONE.name.vi, 'new build: the notes on ' + GONE.id + ' stand under "Phần đã đổi", by its name', J( listed ) );
ok( listed && listed.text === GONE.text && listed.thumbs === gone.pages.length && gone.pages.length > 0, 'new build: its typed note reads as it was typed, and every page of it is there (' + gone.pages.length + ')', J( listed ) );
for ( let i = 0; listed && i < gone.pages.length; i ++ ) {
  await myNotes();
  await page.locator( '#my-notes .my-notes-retired .note-thumbs button' ).nth( i ).tap(); await page.waitForTimeout( 5000 );
  const s = await h.read(), m = gone.pages.find( ( x ) => s && x.id === s.id );
  ok( m && ( m.was === null ? Object.keys( s.strokes ).length === m.strokes : J( [ s.strokes, s.boxes ] ) === m.was ), 'new build, ' + GONE.id + ', ' + ( m ? m.what : 'page ' + ( i + 1 ) ) + ': it opens as it was made', J( s ) );
  await leave();
}
if ( gone.group ) {
  await page.evaluate( async ( [ id, pid ] ) => { const g = ( await import( './js/note_page.js' ) ).openPage(); if ( g ) await g.close(); const n = window.skullApp.notes; await n.openPageOf( n.partInfo( window.skullApp.manifest.parts.find( ( x ) => x.id === id ) ), { pageId: pid } ); }, [ GONE.beside, gone.group.id ] );
  await page.waitForTimeout( 6000 );
  const s = await h.read();
  ok( s && s.id === gone.group.id && J( [ s.strokes, s.boxes ] ) === gone.group.was, 'new build, ' + gone.group.what + ': it opens as it was made', J( s ) );
  await leave();
}
const now = await raw(), changed = [ ...seeded ].filter( ( [ id, r ] ) => now.get( id ) !== r );
ok( seeded.size > 20 && ! changed.length, 'every stroke, box and picture record made on the old build is still stored, byte for byte (' + seeded.size + ')', J( changed.map( ( x ) => x[ 0 ] ) ) );
ok( ! page.problems.length, 'no errors on the page', page.problems.slice( 0, 5 ).join( ' | ' ) );
console.log( 'NOTES GATE:', bad.length || st.pages.length < 3 || faults.length ? 'FAIL ' + [ ...bad, ...faults ].join( ', ' ) : 'PASS' );
await browser.close(); await srv.close();
