#!/usr/bin/env node
// Release check: everything the app can ask also comes up day by day, at the day's pace.
// (2026-12-22: the muscles, ligaments and nerves, 476 parts, came up in tests only, never in the daily review nor under
// "Practise this part"; 211 of the skull's 493 items could never enter the daily review, because their cards name a
// region the parts list calls otherwise; 178 questions were left out unseen because the engine did not know their kind;
// practising the true ribs asked about the group and none of its ribs.)
//
// No browser: the page's own modules and files (tools/page_modules.mjs).
// 1. Every view of the picker, both languages: no question and no item is left out by the engine; every item is listed
//    under a region of the practice list and under a part that can be practised; a group holds all its members.
// 2. Every view: the day's new items, day after day, bring up every item.
// 3. Each region with all its layers, and all regions with all layers, lived through with the app's own store and a
//    fake clock, after a student answered every part in tests before the review asked about them: no pile of due parts,
//    never more than the day's new items however often the review is opened, never more reviews than the day's cap, and
//    every answer given before is still there.
// usage: node tools/review_reach/check.mjs [site folder]     -> "REVIEW REACH: PASS|FAIL", exit code 0 | 1
import { loadPage } from '../page_modules.mjs';

const { views, full, everything, open, review, load } = await loadPage( process.argv[ 2 ] );
const [ { PARTS_FROM }, { planDay, studyDay, addDays, dayDiff, NEW_PER_DAY, CAP }, { focusOf, progressTree, makeStats }, { openStore } ] =
  await Promise.all( [ 'questions', 'review', 'dash', 'store' ].map( load ) );

const faults = [];
const fail = ( view, what ) => { faults.push( view + ': ' + what ); };
const some = ( list ) => list.length + ' (' + list.slice( 0, 4 ).join( ', ' ) + ')';
const DAY = 86400000;
const at = ( day, hour = 12 ) => Date.parse( day + 'T00:00:00Z' ) + hour * 3600000;

if ( dayDiff( PARTS_FROM, studyDay( Date.now(), null ) ) > 0 ) fail( 'js/questions.js', 'PARTS_FROM ' + PARTS_FROM + ' is a day to come: an answer given until then would not count' );

// ---- 1 and 2: every view
const asked = new Set();
let parts = 0;
for ( const id of views ) {
  const v = open( id );
  for ( const lang of [ 'vi', 'en' ] ) {
    const e = review( v, lang ).engine;
    if ( e.problems.length ) fail( id + ' ' + lang, 'left out ' + some( e.problems ) );
    const items = new Set( [ ...e.q.values() ].map( ( q ) => q.item ) );
    for ( const k of items ) asked.add( k );
    const lost = [ ...items ].filter( ( k ) => ! e.order.includes( k ) );
    if ( lost.length ) fail( id + ' ' + lang, 'asked but no item of the review: ' + some( lost ) );
    // the practice list: each region with its items, each part with its own
    const tree = progressTree( e, makeStats( e, { eventsOf: () => () => [] }, null ) );
    const listed = new Set( tree.flatMap( ( r ) => r.ids ) );
    const nowhere = e.order.filter( ( k ) => ! listed.has( k ) );
    if ( nowhere.length ) fail( id + ' ' + lang, 'under no region of the practice list: ' + some( nowhere ) );
    const rows = new Set( tree.flatMap( ( r ) => r.bones.map( ( b ) => b.id ) ) );
    const noRow = e.order.filter( ( k ) => ! [ 'landmark', 'metatarsal' ].includes( e.items.get( k ).type ) && ! rows.has( k ) );
    if ( noRow.length ) fail( id + ' ' + lang, 'parts without a row in the practice list: ' + some( noRow ) );
    const alone = e.order.filter( ( k ) => { const f = focusOf( e, k ); return ! f || ! e.partItems( f ).includes( k ); } );
    const known = alone.filter( ( k ) => e.items.get( k ).type === 'landmark' && ! e.items.has( e.items.get( k ).part ) ); // a landmark of a part that has no question of its own
    if ( alone.length > known.length ) fail( id + ' ' + lang, 'no part to practise holds ' + some( alone.filter( ( k ) => ! known.includes( k ) ) ) );
    for ( const g of e.members.keys() ) {
      const got = new Set( e.partItems( 'bone:' + g ) );
      const missing = e.members.get( g ).filter( ( m ) => e.items.has( m ) && ! got.has( m ) );
      if ( missing.length ) fail( id + ' ' + lang, 'practising ' + g + ' leaves out ' + some( missing ) );
    }
    if ( lang === 'en' ) continue;
    parts += id === everything ? e.order.filter( ( k ) => e.items.get( k ).type === 'part' ).length : 0;
    // the days one after another, everything shown once
    const seen = new Set(), now = at( addDays( PARTS_FROM, 1 ) );
    const event = [ { e: 'x', ok: true, t: now, hlc: now + ':0:a' } ];
    for ( let n = 1; n; ) {
      const p = planDay( { now, zone: 'UTC', order: e.order, info: e.info, eventsOf: ( k ) => ( seen.has( k ) ? event : [] ), newToday: null, region: null, regions: e.regions, added: [] } );
      if ( p.fresh.length > NEW_PER_DAY ) fail( id, p.fresh.length + ' new items in one day' );
      for ( const k of p.fresh ) seen.add( k );
      n = p.fresh.length;
    }
    const never = e.order.filter( ( k ) => ! seen.has( k ) );
    if ( never.length ) fail( id, 'never come up in the daily review: ' + some( never ) );
  }
}

// ---- 3: lived through
let lived = 0, most = 0;
for ( const id of [ ...full, everything ] ) {
  const v = open( id );
  const clock = { t: 0 };
  const store = await openStore( { backend: 'memory', now: () => clock.t, zone: 'UTC' } );
  const { engine: e, runner } = review( v, 'vi', { store, now: () => clock.t, zone: 'UTC', mode: 'detail' } );
  const type = ( k ) => e.items.get( k ).type;
  const answer = ( seq, right ) => {
    const view = seq.current(), q = e.question( view.qid );
    // right: the first answer the judge takes; wrong: one it does not
    const tries = q.kind === 'point_it' ? [ { tap: { part: view.mark.parts[ 0 ], landmark: q.item, dist: 0, area: q.item } }, { show: true } ]
      : q.kind === 'true_false' ? [ { pick: true }, { pick: false } ] : q.kind === 'choose_all' ? [ { picks: q.right }, { picks: q.options.filter( ( k ) => ! q.right.includes( k ) ) } ]
        : view.options ? view.options.map( ( o ) => ( { pick: o.key } ) ) : q.kind === 'fill' && ! right ? [ { show: true } ] : [ { typed: q.kind === 'fill' && q.template === 'number' ? String( q.answer ) : e.names( e.rightOf( q )[ 0 ] ).vi } ];
    const resp = tries.find( ( r ) => e.judge( q, r ).ok === right ) || tries[ 0 ];
    const said = seq.answer( resp );
    if ( ! said.valid || ! said.write ) fail( id, view.qid + ': its answer is not kept' );
    return said.write;
  };
  // tests on the three days before: every part once or twice, every third answer wrong
  const old = e.order.filter( ( k ) => type( k ) === 'part' );
  for ( const back of [ 3, 1 ] ) {
    clock.t = at( addDays( PARTS_FROM, - back ) );
    for ( const [ i, k ] of old.entries() ) if ( back === 3 || i % 2 ) await store.save( { item: k, q: e.questionsOf( k, 'all' )[ 0 ].id, kind: 'name_it', src: 'exam', ok: i % 3 > 0, newToday: false, region: null } );
  }
  const before = store.all().reduce( ( n, r ) => n + r.events.length, 0 );
  const shown = new Set(), days = 30;
  let n = 0;
  for ( let d = 0; d < days; d ++ ) {
    const day = addDays( PARTS_FROM, d );
    let fresh = 0, due = 0;
    // the student opens the review three times that day: the morning's is left half way
    for ( const [ hour, share ] of [ [ 8, 0.5 ], [ 13, 1 ], [ 20, 1 ] ] ) {
      clock.t = at( day, hour );
      const plan = runner.plan();
      const strangers = plan.due.filter( ( k ) => ! shown.has( k ) );
      if ( strangers.length ) { fail( id, day + ': due although the review never showed them: ' + some( strangers ) ); }
      const seq = runner.review(), isNew = new Set( plan.fresh );
      for ( let left = Math.ceil( seq.total * share ); left > 0 && seq.current(); left -- ) {
        const k = seq.current().item;
        if ( isNew.has( k ) ) fresh ++; else due ++;
        shown.add( k );
        await answer( seq, n % 4 > 0 );
        n ++;
        clock.t += 20000;
        seq.next();
      }
    }
    most = Math.max( most, fresh );
    if ( fresh > NEW_PER_DAY ) fail( id, day + ': ' + fresh + ' new items' );
    if ( due > CAP ) fail( id, day + ': ' + due + ' reviews' );
    if ( ! fresh && ! due && shown.size < e.order.length ) fail( id, day + ': nothing to do with ' + ( e.order.length - shown.size ) + ' items never shown' );
  }
  const after = store.all().reduce( ( x, r ) => x + r.events.length, 0 );
  if ( after !== before + n ) fail( id, ( before + n ) + ' answers given, ' + after + ' kept' );
  lived += days;
  store.close?.();
}

for ( const line of faults.slice( 0, 40 ) ) console.log( line );
if ( faults.length > 40 ) console.log( '... and ' + ( faults.length - 40 ) + ' more' );
console.log( views.length + ' views, ' + asked.size + ' items asked, ' + parts + ' of them parts of the soft layers; ' + lived + ' days lived through, at most ' + most + ' new items in one' );
console.log( 'REVIEW REACH: ' + ( faults.length || ! asked.size ? 'FAIL (' + faults.length + ')' : 'PASS' ) );
process.exit( faults.length || ! asked.size ? 1 : 0 );
