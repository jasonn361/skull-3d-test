// The review dashboard's numbers (his ask, 2026-12-15: "a test/review dashboard" with trackers,
// quizzes and tools). Pure: no DOM. Everything is worked out from her answer events in the
// progress store (store.js), so nothing new is stored for the trackers; only the list of her last
// tests (for "answer review" later) is kept, in localStorage, small.
import { schedule, studyDay, addDays } from './review.js';

// an item is "known well" from step 3 of the schedule (right in two spaced reviews in a row)
export const KNOWN_STEP = 3;
export const HISTORY_KEPT = 12;
// the kinds of question she can choose in the filter (never a self-rated reveal: his rule)
export const DASH_KINDS = [ 'mcq', 'true_false', 'choose_all', 'fill', 'name_it', 'point_it' ];

const graded = ( evs ) => evs.filter( ( e ) => e && typeof e.ok === 'boolean' && typeof e.t === 'number' );

// One item: its schedule, how many answers, how many right, its last answer, its state.
// state: 'new' (never answered), 'learning', 'known'; weak: wants practice.
export function itemStat( events, zone ) {
  const g = graded( events ).sort( ( a, b ) => a.t - b.t );
  const s = schedule( events, zone );
  const right = g.filter( ( e ) => e.ok ).length;
  const last = g.length ? g[ g.length - 1 ] : null;
  const state = ! s.s ? 'new' : s.s >= KNOWN_STEP ? 'known' : 'learning';
  const acc = g.length ? right / g.length : null;
  const weak = !! last && ( ! last.ok || ( g.length >= 3 && acc < 0.6 ) || s.lapses >= 2 );
  return { n: g.length, right, acc, last, lastOk: last ? last.ok : null, state, weak, lapses: s.lapses, due: s.due, step: s.s };
}

// Sums for a list of item ids.
export function sumStats( ids, statOf ) {
  const out = { items: ids.length, known: 0, learning: 0, fresh: 0, n: 0, right: 0, weak: 0 };
  for ( const id of ids ) {
    const s = statOf( id );
    if ( s.state === 'known' ) out.known ++; else if ( s.state === 'learning' ) out.learning ++; else out.fresh ++;
    out.n += s.n; out.right += s.right;
    if ( s.weak ) out.weak ++;
  }
  out.acc = out.n ? out.right / out.n : null;
  return out;
}

// The stats of a section's items, memoised for one drawing of the dashboard.
export function makeStats( engine, store, zone ) {
  const evOf = store.eventsOf();
  const cache = new Map();
  const statOf = ( id ) => { let s = cache.get( id ); if ( ! s ) { s = itemStat( evOf( id ), zone ); cache.set( id, s ); } return s; };
  return { statOf, evOf, order: engine.order.slice() };
}

// Every answer of the section's items, as { t, ok, day } (looked up once for one drawing of the dashboard).
function sectionAnswers( stats, zone ) {
  if ( stats.answers?.zone === zone ) return stats.answers.list;
  const out = [];
  stats.answers = { zone, list: out };
  for ( const id of stats.order ) for ( const e of graded( stats.evOf( id ) ) ) out.push( { t: e.t, ok: e.ok, day: studyDay( e.t, zone ), id } );
  return out;
}

// The tiles: days in a row, today's answers and right share, the last 7 days' right share, items
// known well. all: every record of the store (the streak counts any study, in any section).
export function overview( stats, today, zone, all ) {
  const days = new Set();
  for ( const r of all || [] ) for ( const e of ( r && r.events ) || [] ) if ( e && typeof e.t === 'number' ) days.add( studyDay( e.t, zone ) );
  for ( const a of sectionAnswers( stats, zone ) ) days.add( a.day );
  // the streak: today counts when she studied today; a day not yet studied today does not break it
  let streak = 0, d = days.has( today ) ? today : addDays( today, - 1 );
  while ( days.has( d ) ) { streak ++; d = addDays( d, - 1 ); }
  const answers = sectionAnswers( stats, zone );
  const todayA = answers.filter( ( a ) => a.day === today );
  const from7 = addDays( today, - 6 );
  const week = answers.filter( ( a ) => a.day >= from7 );
  const sum = sumStats( stats.order, stats.statOf );
  return {
    streak,
    today: todayA.length, todayRight: todayA.filter( ( a ) => a.ok ).length,
    weekAcc: week.length ? week.filter( ( a ) => a.ok ).length / week.length : null, week: week.length,
    known: sum.known, items: sum.items, learning: sum.learning, fresh: sum.fresh,
  };
}

// The last `days` days: answers and right answers each day (oldest first).
export function activity( stats, today, zone, days = 14 ) {
  const out = [];
  const at = new Map();
  for ( let i = days - 1; i >= 0; i -- ) { const d = addDays( today, - i ); const row = { day: d, n: 0, right: 0 }; out.push( row ); at.set( d, row ); }
  for ( const a of sectionAnswers( stats, zone ) ) { const row = at.get( a.day ); if ( row ) { row.n ++; if ( a.ok ) row.right ++; } }
  return out;
}

// Items whose last answer was wrong (newest miss first): "Retry wrong answers".
export function wrongItems( stats, only = null ) {
  return stats.order.filter( ( id ) => ( ! only || only.has( id ) ) && stats.statOf( id ).lastOk === false )
    .sort( ( a, b ) => stats.statOf( b ).last.t - stats.statOf( a ).last.t );
}

// Weak spots, weakest first: a miss last time, a low right share, or lapses.
export function weakItems( stats, only = null ) {
  const score = ( s ) => ( s.lastOk === false ? 2 : 0 ) + s.lapses + ( s.acc == null ? 0 : ( 1 - s.acc ) * 3 );
  return stats.order.filter( ( id ) => ( ! only || only.has( id ) ) && stats.statOf( id ).weak )
    .sort( ( a, b ) => score( stats.statOf( b ) ) - score( stats.statOf( a ) ) );
}

// The progress tree: regions, the parts placed in each (bones, muscles, ligaments... each with the
// layer it stands in), and each part's landmarks. engine.studyParts() lists the regions, then the
// parts and group cards.
export function progressTree( engine, stats ) {
  const parts = engine.studyParts();
  const regions = parts.filter( ( p ) => p.kind === 'region' );
  const bones = parts.filter( ( p ) => p.kind === 'bone' );
  return regions.map( ( r ) => {
    const ids = engine.partItems( r.focus );
    const inR = new Set( ids );
    const rb = bones.filter( ( b ) => inR.has( b.id ) ).map( ( b ) => {
      const bIds = engine.partItems( b.focus );
      const lms = bIds.filter( ( id ) => id !== b.id && engine.items.get( id )?.type === 'landmark' );
      return { focus: b.focus, id: b.id, layer: b.layer, ids: bIds, sum: sumStats( bIds, stats.statOf ), landmarks: lms };
    } );
    return { focus: r.focus, id: r.id, ids, sum: sumStats( ids, stats.statOf ), bones: rb };
  } );
}

// A region's rows under the headings of the parts list: the rows of one layer together, the first
// of each with `head`, the layer's name (none when the region holds a single layer).
// nameOf( layer ): its name, or '' (its rows then stand without a heading).
export function underLayers( rows, nameOf ) {
  const layers = [ ...new Set( rows.map( ( r ) => r.layer ) ) ];
  if ( layers.length < 2 ) return rows;
  return layers.flatMap( ( l ) => rows.filter( ( r ) => r.layer === l ).map( ( r, i ) => ( i ? r : { ...r, head: nameOf( l ) } ) ) );
}

// The study part ("bone:<id>") of an item or a card: a part of any layer or a group itself (also a
// group that is not asked about itself: a joint with its ligaments); a landmark's part; a bone of
// a group (a metatarsal) its group. null: no part of the review holds it.
export function focusOf( engine, id ) {
  const it = id && engine.items.get( id );
  if ( it && it.type === 'metatarsal' ) return it.group ? 'bone:' + it.group : null;
  if ( it && it.type === 'landmark' ) return it.part ? focusOf( engine, it.part ) : null;
  return id && engine.partItems( 'bone:' + id ).length ? 'bone:' + id : null;
}

// ---- her last tests, for answer review later ----
// a row keeps only what is needed to draw it again: the question id, right or wrong (null: not
// answered), and what she answered (never a tap's screen place)
export function packResp( resp, verdict ) {
  if ( ! resp || typeof resp !== 'object' ) return null;
  if ( resp.show === true ) return { show: true };
  if ( typeof resp.pick === 'boolean' || typeof resp.pick === 'string' ) return { pick: resp.pick };
  if ( typeof resp.typed === 'string' ) return { typed: resp.typed.slice( 0, 80 ) };
  if ( Array.isArray( resp.picks ) ) return { picks: resp.picks.slice( 0, 12 ) };
  if ( resp.tap ) return { tap: true, touched: verdict && typeof verdict.touched === 'string' ? verdict.touched : null };
  return null;
}
export function packTest( { kind, label, rows, at = Date.now(), timeUp = false, took = null, limit = null, over = 0 } ) {
  return { at, kind, label: label || null, timeUp: !! timeUp, took: typeof took === 'number' ? Math.round( took ) : null, limit: typeof limit === 'number' ? limit : null, over: typeof over === 'number' && over > 0 ? Math.round( over ) : 0,
    rows: rows.map( ( r ) => ( { q: r.view.qid, ok: r.verdict ? !! r.verdict.ok : null, resp: r.verdict ? packResp( r.resp, r.verdict ) : null, late: r.late ? true : undefined } ) ) };
}
export function readHistory( key ) {
  try {
    const d = JSON.parse( localStorage.getItem( key ) || '[]' );
    return Array.isArray( d ) ? d.filter( ( x ) => x && Array.isArray( x.rows ) && typeof x.at === 'number' ) : [];
  } catch ( e ) { return []; }
}
export function addHistory( key, test ) {
  const list = readHistory( key );
  list.unshift( test );
  try { localStorage.setItem( key, JSON.stringify( list.slice( 0, HISTORY_KEPT ) ) ); } catch ( e ) { /* full or private: kept for this visit only */ }
  return list.slice( 0, HISTORY_KEPT );
}
