// Two cards for one place became one: content/renames.json sends the id that went to the one that stays
// (tools/landmark_levels/one_card.py). What a person made on the card that went must stand on the card that stays, with
// nothing lost and nothing they stored changed: pages marked with it, label pages that ask for it, 3D pictures that show it,
// answers of the review and tests. Also for a person who had both cards. Two callers: the iPad check "onecard" (the new build
// only: made on the card that stays, then stored as the older version left it) and joined_gate.mjs (made on the older build).
import * as L from './lib.mjs';
import { noteHand } from './notes_hand.mjs';

export const PAIR = { old: 'scapula.glenoid_process', now: 'scapula.lateral_angle', part: 'scapula_r', sec: 'upper_limb', name: 'Góc ngoài', latin: 'Angulus lateralis' };
const J = JSON.stringify, DAY = 864e5, W = PAIR;

// the app is up, with every landmark on the model and in the review
export async function ready( page ) {
  await L.waitReady( page ); await L.dismissHints( page );
  await page.waitForFunction( () => window.skullApp?.notes?.notes && window.skullApp.review?.engine && window.skullApp.landmarks?.regions, null, { timeout: 120000 } );
  await page.evaluate( () => { const a = window.skullApp, f = a.review; a.landmarks.setDepth( 'all' ); f.saved.landmarks = 'all'; f.writeSettings(); f.useStore( f.store ); } );
  await page.waitForTimeout( 1500 );
}
// what is stored on the device, record by record (the small pictures of the pages are made anew as they are opened)
export const stored = ( page ) => page.evaluate( async () => {
  const out = {}, plain = ( v ) => ( v instanceof Uint8Array ? [ ...v ].join() : Array.isArray( v ) ? v.map( plain ) : v && typeof v === 'object' ? Object.fromEntries( Object.keys( v ).sort().map( ( k ) => [ k, plain( v[ k ] ) ] ) ) : v );
  const db = await new Promise( ( ok, no ) => { const r = indexedDB.open( 'study' ); r.onsuccess = () => ok( r.result ); r.onerror = no; } );
  for ( const s of [ 'items', 'pages', 'blobs' ] ) for ( const r of await new Promise( ( ok ) => { const q = db.transaction( s ).objectStore( s ).getAll(); q.onsuccess = () => ok( q.result ); } ) ) if ( ! /^(thumb|still):/.test( r.id ) ) out[ r.id ] = JSON.stringify( plain( r ) );
  db.close();
  for ( const k of Object.keys( localStorage ) ) if ( k.endsWith( '.tests' ) ) out[ k ] = localStorage.getItem( k );
  return out;
} );
// the stored records with one id in the place of another, as the older version left them. (Not while the app is open:
// the page is a plain file of the same site.)
export const aged = ( page, base ) => page.goto( base + 'content/renames.json' ).then( () => page.evaluate( async ( [ from, to ] ) => {
  const turn = ( v ) => ( v instanceof Uint8Array ? v : Array.isArray( v ) ? v.map( turn ) : v && typeof v === 'object' ? Object.fromEntries( Object.entries( v ).map( ( [ k, x ] ) => [ k, turn( x ) ] ) ) : typeof v === 'string' ? v.split( from ).join( to ) : v );
  const db = await new Promise( ( ok, no ) => { const r = indexedDB.open( 'study' ); r.onsuccess = () => ok( r.result ); r.onerror = no; } );
  for ( const s of [ 'items', 'pages', 'blobs' ] ) await new Promise( ( ok, no ) => {
    const tx = db.transaction( s, 'readwrite' ), o = tx.objectStore( s ), q = o.getAll(); tx.oncomplete = ok; tx.onerror = no;
    q.onsuccess = () => { for ( const r of q.result ) { const n = turn( r ); if ( n.id !== r.id ) o.delete( r.id ); o.put( n ); } };
  } );
  db.close();
  for ( const k of Object.keys( localStorage ) ) if ( k.endsWith( '.tests' ) ) localStorage.setItem( k, turn( localStorage.getItem( k ) ) );
}, [ W.now, W.old ] ) );

const leave = async ( page ) => { await page.tap( '.np-back' ).catch( () => {} ); await page.waitForTimeout( 1200 ); };
const pick = ( page, id ) => page.evaluate( async ( [ part, id ] ) => {
  const a = window.skullApp, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) ); if ( a.review.open ) a.review.close(); a.pickFromList( part ); await wait( 800 ); a.landmarks.closeLandmark?.();
  if ( id ) { a.landmarks.select( id, { source: 'list' } ); await wait( 1200 ); } return a.landmarks.active || null;
}, [ W.part, id ] );
const openPage = ( page, o ) => page.evaluate( async ( [ part, o ] ) => {
  const n = window.skullApp.notes, at = await import( './js/note_page.js' ); if ( at.openPage() ) await at.openPage().close();
  await n.openPageOf( n.partInfo( window.skullApp.manifest.parts.find( ( x ) => x.id === part ) ), o ); await new Promise( ( r ) => setTimeout( r, 1500 ) ); return at.openPage()?.page.id || null;
}, [ W.part, o ] );
const askFor = ( page, id ) => page.evaluate( ( id ) => window.skullApp.notes.notes.list().pages.filter( ( h ) => h.bg?.label?.pins?.some( ( q ) => q.id === id ) ).map( ( h ) => h.id ), id );
const until = async ( page, done, step, n = 40 ) => { for ( let i = 0; i < n && ! await done(); i ++ ) { await step?.(); await page.waitForTimeout( 500 ); } return done(); };

// What a person makes on a landmark's card, by hand: a page written while it is open, with a 3D picture that shows it; label
// pages, one that asks for it written on; answers of the review on some days before today ([ days ago, right ]); a test today.
// And a page that has nothing to do with it.
export async function make( ok, page, id, days, where ) {
  const h = noteHand( page ), pages = [], keep = async ( what, of = true ) => { const s = await h.read(); pages.push( { what: where + ': ' + what, id: s.id, was: J( [ s.strokes, s.boxes ] ), strokes: Object.keys( s.strokes ).length, of } ); };
  await pick( page, null ); await openPage( page, { bg: 'plain' } ); await h.write( [ [ 120, 200, 110 ] ] ); await keep( 'a page on something else', false ); await leave( page );
  ok( await pick( page, id ) === id, where + ': the landmark is opened' );
  await L.openCardTab( page, 'notes' );
  await page.tap( '#note-page-add' ); await page.waitForTimeout( 700 ); await page.locator( '.note-bg-row[data-bg="lined"]' ).tap(); await page.waitForTimeout( 1500 );
  await h.write( [ [ 120, 200, 110 ], [ 260, 200, 110 ] ] );
  const pic = await page.evaluate( async () => { const g = ( await import( './js/note_page.js' ) ).openPage(); return { ok: await g.addPicture( 'part' ), tags: g.page.tags }; } );
  await page.waitForTimeout( 2000 ); await keep( 'the written page' );
  ok( pic.ok && pic.tags.includes( id ), where + ': a page written while it is open, marked with it, with a 3D picture that shows it', J( pic ) );
  await leave( page );
  const had = new Set( await askFor( page, id ) );
  await openPage( page, { bg: 'label' } ); await until( page, async () => ( await askFor( page, id ) ).some( ( x ) => ! had.has( x ) ) ); await leave( page );
  const mine = ( await askFor( page, id ) ).filter( ( x ) => ! had.has( x ) );
  if ( ok( mine.length === 1, where + ': label pages, one of them asks for it', J( mine ) ) ) { await openPage( page, { pageId: mine[ 0 ] } ); await h.write( [ [ 60, 60, 90 ] ] ); await keep( 'the label page' ); await leave( page ); }
  // (the days before today: the app's own way of storing an answer, with its clock put back)
  await page.evaluate( async ( [ id, days, sec, DAY ] ) => {
    const s = window.skullApp.review.store, now = s._now;
    for ( const [ ago, right ] of days ) { s._now = () => Date.now() - ago * DAY; await s.save( { item: id, q: 'mcq.identity:' + id, kind: 'mcq', src: 'review', ok: right, newToday: false, region: sec } ); }
    s._now = now;
  }, [ id, days, W.sec, DAY ] );
  await page.evaluate( async ( id ) => { const f = window.skullApp.review; f.openPanel(); await new Promise( ( r ) => setTimeout( r, 800 ) ); f.beginExam( 3, null, { only: new Set( [ id ] ), kind: 'quick', timed: false } ); }, id ); await page.waitForTimeout( 1200 );
  ok( await until( page, () => page.locator( '#exam-result' ).isVisible(), () => L.answerStep( page ) ), where + ': a test on it, answered by hand' );
  await page.waitForTimeout( 800 );
  return pages;
}

// What of it stands on the card that stays. made: what make() gave; days: how many different days the place was answered on,
// under either id; tests: how many tests there were
export async function look( ok, page, made, { days, tests }, shot = null ) {
  const h = noteHand( page ), before = await stored( page ), raw = /\b[a-z_]+\.[a-z]+_[a-z_]+\b/, seen = [];
  const shows = async ( where ) => { const m = ( await page.evaluate( () => document.body.innerText ) ).match( raw ); if ( m ) seen.push( where + ': ' + m[ 0 ] ); };
  const has = await page.evaluate( ( [ a, b ] ) => [ a, b ].map( ( x ) => window.skullApp.landmarks.byId.has( x ) ), [ W.old, W.now ] );
  ok( ! has[ 0 ] && has[ 1 ], 'one landmark is on the model, the other card is gone', J( has ) );
  ok( await pick( page, W.now ) === W.now, 'the landmark that stays is opened' );
  await L.openCardTab( page, 'notes' ); await page.waitForTimeout( 800 );
  const marked = await page.evaluate( () => Object.fromEntries( [ ...document.querySelectorAll( '#notes-body .note-thumb' ) ].map( ( b ) => [ b.dataset.page, b.classList.contains( 'has-lm' ) ] ) ) );
  ok( made.every( ( m ) => marked[ m.id ] === m.of ), 'the Notes tab lists every page, and those on this landmark are marked (' + made.filter( ( m ) => m.of ).length + ' of ' + Object.keys( marked ).length + ' looked at)', J( [ marked, made.map( ( m ) => [ m.what, m.id, m.of ] ) ] ) );
  await shows( 'the Notes tab' );
  const painted = () => page.evaluate( () => window.skullApp.landmarks.regions.display?.ids || [] );
  for ( const m of made ) {
    await openPage( page, { pageId: m.id } );
    const s = await until( page, async () => J( await h.read().then( ( x ) => x && [ x.strokes, x.boxes ] ) ) === m.was, null, 12 );
    ok( s, m.what + ': it opens as it was made (' + m.strokes + ' strokes)', J( await h.read() ) );
    const pic = h.pics( await h.read() )[ 0 ];
    if ( pic ) {
      await h.choose( pic.id ); await h.tap( '.np-pic-view' );
      await page.waitForFunction( async () => ( await import( './js/note_page.js' ) ).openPage()?.viewEdit?.session?.frames > 0, null, { timeout: 30000 } ).catch( () => {} );
      ok( J( await painted() ) === J( [ W.now ] ), m.what + ': the 3D picture, turned again, shows the place', J( await painted() ) );
      if ( shot ) await shot( 'onecard-picture' );
      await h.tap( '#np-view-cancel', 900 );
    }
    if ( await page.locator( '#np-answers' ).isVisible().catch( () => false ) ) {
      await h.tap( '#np-answers', 700 );
      const q = await page.evaluate( async () => { const g = ( await import( './js/note_page.js' ) ).openPage(); return { pins: g.label.pins.map( ( x ) => x.id ), said: [ ...document.querySelectorAll( '.np-label-answer' ) ].map( ( x ) => x.innerText.trim() ), latin: [ ...document.querySelectorAll( '.np-label-latin' ) ].map( ( x ) => x.innerText.trim() ), tags: document.querySelectorAll( '.np-tag-hit' ).length }; } ), i = q.pins.indexOf( W.now );
      ok( i >= 0 && q.said.length === q.pins.length && q.said.every( Boolean ) && q.said[ i ].toLowerCase() === W.name.toLowerCase() && q.latin.includes( W.latin ), m.what + ': each of its ' + q.pins.length + ' answers has a name, this one "' + q.said[ i ] + '"', J( q ) );
      if ( shot ) await shot( 'onecard-label' );
      await h.tap( '.np-tag-hit[data-pin="' + W.now + '"]', 600 ); await h.tap( '#np-tag-menu [data-pin]', 600 );
      const there = await until( page, () => page.evaluate( async () => ( await import( './js/note_page.js' ) ).openPage()?.lmView?.session?.frames > 0 ) );
      ok( q.tags === q.pins.length && there && J( await painted() ) === J( [ W.now ] ), m.what + ': a tap on its number shows the place on the model', J( [ q.tags, there, await painted() ] ) );
      await h.tap( '#np-lm-close' );
    }
    await shows( m.what ); await leave( page );
  }
  const r = await page.evaluate( async ( [ old, now ] ) => {
    const f = window.skullApp.review, { schedule } = await import( './js/review.js' ); f.openPanel(); await new Promise( ( r ) => setTimeout( r, 800 ) );
    const p = f.runner.plan(), own = ( id ) => f.store.record( id )?.events || [], all = [ ...own( old ), ...own( now ) ], s = schedule( f.store.eventsOf()( now ), f.runner.zone );
    return { counted: f.runner.counted( now ), answers: f.store.eventsOf()( now ).length, all: all.length, due: s.due, s: s.s, fresh: p.fresh.includes( now ), asks: f.engine.items.has( now ), gone: ! f.engine.items.has( old ) };
  }, [ W.old, W.now ] );
  ok( r.asks && r.gone && ! r.fresh && r.counted === days && r.answers === r.all && r.all > days, 'the review counts every answer under either id: ' + r.all + ' answers on ' + r.counted + ' days, not a new item, due ' + r.due, J( r ) );
  for ( let i = 0; i < tests; i ++ ) {
    const x = await page.evaluate( async ( i ) => { const f = window.skullApp.review; f.openHistory( i ); await new Promise( ( r ) => setTimeout( r, 1500 ) ); const n = JSON.parse( localStorage.getItem( f.section.id + '.tests' ) )[ i ].rows.length; if ( f.areview ) f.areview.filter = 'all', f.drawReview(); return { rows: f.areview?.rows.length || 0, n, text: document.getElementById( 'answer-review' )?.innerText || '' }; }, i );
    ok( x.rows > 0 && x.rows <= x.n && ! raw.test( x.text ), 'test ' + ( i + 1 ) + ' of the list opens again with ' + x.rows + ' of its ' + x.n + ' questions, in words', J( x ) );
    if ( shot && ! i ) await shot( 'onecard-test' );
  }
  await page.evaluate( () => { const f = window.skullApp.review; f.close(); } ); await page.waitForTimeout( 500 );
  ok( ! seen.length, 'no id is shown in the place of a name', seen.join( ' | ' ) );
  const same = async () => { const now = await stored( page ); return Object.keys( before ).filter( ( k ) => now[ k ] !== before[ k ] ); };
  ok( ! ( await same() ).length, 'every record on the device is as it was (' + Object.keys( before ).length + ')', J( await same() ) );
  // answered once more: it goes to the card that stays, what was stored under the other id stays as it was
  await page.evaluate( ( [ id, sec ] ) => window.skullApp.review.store.save( { item: id, q: 'mcq.identity:' + id, kind: 'mcq', src: 'review', ok: true, newToday: false, region: sec } ), [ W.now, W.sec ] );
  const off = ( await same() ).filter( ( k ) => k !== 'progress:' + W.now ), more = await page.evaluate( ( id ) => window.skullApp.review.store.eventsOf()( id ).length, W.now );
  ok( ! off.length && more === r.all + 1, 'one more answer is stored with the card that stays, and only there', J( [ off, more ] ) );
}
