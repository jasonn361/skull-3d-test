// The daily review: the spacing of the items and the plan of a study day.
// Pure: no clock, no storage, no page and no timers. Every call is given the time (epoch ms) and
// the time zone it needs, so the same calls always give the same answers and the self-test can
// run whole weeks with a fake clock.
// The events of an item are the truth (they are only ever added, never changed); its schedule is
// always worked out again from them, here, so a merged file or a second device can never leave a
// stale schedule behind.
// The zone: null or undefined means the device's own zone (the normal case on her devices); a
// zone name such as 'Asia/Ho_Chi_Minh' is used through Intl, for tests and read-outs.

export const GAPS = [ 1, 3, 7, 14, 30 ]; // days, by step
export const MAX_STEP = 5;
export const DAY_START_HOURS = 4; // a study day starts at 04:00 local time
export const CAP = 40; // reviews a day at most (the new items come on top)
export const NEW_PER_DAY = 10;
export const MODES = [ 'names', 'detail' ];

// The kind order of one item, by its type, in "names only". A kind the item has no question for
// is left out. The first is a reveal wherever the item has one, so a new item is shown before
// it is asked. In "names + detail" the item's detail kinds follow (questions.js finds them).
export const KIND_ORDER = {
  landmark: [ 'reveal', 'name_it', 'true_false', 'mcq', 'point_it', 'fill' ],
  bone: [ 'reveal', 'orientation', 'name_it', 'true_false', 'choose_all', 'point_it' ],
  group: [ 'reveal', 'name_it', 'true_false', 'point_it' ],
  metatarsal: [ 'name_it', 'point_it' ],
  part: [ 'reveal', 'name_it', 'true_false', 'mcq', 'point_it', 'fill' ], // any other part: a muscle, a ligament, a nerve...
};
// Landmarks, bones and other parts have detail questions (6.3); where a muscle arises and inserts is one.
const HAS_DETAIL = { landmark: true, bone: true, part: true };

const HOUR = 60 * 60 * 1000;
const DAY = 24 * HOUR;
const DAY_RE = /^(\d{4})-(\d{2})-(\d{2})$/;

const isNumber = ( v ) => typeof v === 'number' && Number.isFinite( v );
const pad = ( n, w ) => String( n ).padStart( w, '0' );

// ---- days

const formats = new Map();
function zoneFormat( zone ) {
  let f = formats.get( zone );
  if ( ! f ) {
    f = new Intl.DateTimeFormat( 'en-US', { timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit' } );
    formats.set( zone, f );
  }
  return f;
}

// The study day of the moment t: the local date of ( t - 4 h ), as 'YYYY-MM-DD'.
// An unknown zone name falls back to the device's zone rather than failing an answer.
export function studyDay( t, zone ) {
  const at = t - DAY_START_HOURS * HOUR;
  if ( zone ) {
    try {
      const p = {};
      for ( const x of zoneFormat( zone ).formatToParts( new Date( at ) ) ) p[ x.type ] = x.value;
      if ( p.year && p.month && p.day ) return pad( p.year, 4 ) + '-' + pad( p.month, 2 ) + '-' + pad( p.day, 2 );
    } catch ( e ) { /* unknown zone: the device's own below */ }
  }
  const d = new Date( at );
  return pad( d.getFullYear(), 4 ) + '-' + pad( d.getMonth() + 1, 2 ) + '-' + pad( d.getDate(), 2 );
}

export function isDay( s ) { return typeof s === 'string' && DAY_RE.test( s ); }
function dayMs( s ) {
  const m = DAY_RE.exec( s );
  return Date.UTC( + m[ 1 ], + m[ 2 ] - 1, + m[ 3 ] );
}
// Calendar arithmetic on day strings (no zone is involved: a date plus n dates).
export function addDays( day, n ) { return new Date( dayMs( day ) + n * DAY ).toISOString().slice( 0, 10 ); }
export function dayDiff( a, b ) { return Math.round( ( dayMs( a ) - dayMs( b ) ) / DAY ); }

// ---- the order of events

// A hybrid logical clock stamp 'wallMs:counter:dev'. A malformed stamp sorts first.
function stampParts( h ) {
  const p = typeof h === 'string' ? h.split( ':' ) : [];
  const wall = Number( p[ 0 ] ), n = Number( p[ 1 ] );
  return p.length >= 3 && Number.isFinite( wall ) && Number.isInteger( n ) ? [ wall, n, p.slice( 2 ).join( ':' ) ] : [ - Infinity, 0, '' ];
}
export function compareHlc( a, b ) {
  const x = stampParts( a ), y = stampParts( b );
  if ( x[ 0 ] !== y[ 0 ] ) return x[ 0 ] < y[ 0 ] ? - 1 : 1;
  if ( x[ 1 ] !== y[ 1 ] ) return x[ 1 ] < y[ 1 ] ? - 1 : 1;
  return x[ 2 ] < y[ 2 ] ? - 1 : x[ 2 ] > y[ 2 ] ? 1 : 0;
}
// Events in hlc order; equal stamps (two tabs of one store in one millisecond) by event id.
export function compareEvents( a, b ) {
  const c = compareHlc( a.hlc, b.hlc );
  if ( c ) return c;
  const ea = String( a.e ), eb = String( b.e );
  return ea < eb ? - 1 : ea > eb ? 1 : 0;
}

// A graded event: ok is true or false. Anything else (a reveal without a mark could never be
// stored, but a damaged record might hold one) moves nothing.
export function isGraded( ev ) { return !! ev && typeof ev === 'object' && typeof ev.ok === 'boolean' && isNumber( ev.t ); }

// The counted events: the FIRST graded event of each study day (in hlc order within the day,
// ties by event id), whatever its src, returned in the order of their study days. Later events
// of the same day are kept in the record but ignored here. The days, not the stamps, give the
// order: a device whose clock once ran ahead stamps its later events high for good, and a replay
// by stamp could end on an older day and leave an item due all day whatever she answers.
export function countedEvents( events, zone ) {
  const list = Array.isArray( events ) ? events.filter( isGraded ).sort( compareEvents ) : [];
  const days = new Set();
  const out = [];
  for ( const ev of list ) {
    const day = studyDay( ev.t, zone );
    if ( days.has( day ) ) continue;
    days.add( day );
    out.push( { ev, day } );
  }
  return out.sort( ( a, b ) => ( a.day < b.day ? - 1 : a.day > b.day ? 1 : 0 ) );
}

// True when the item has a counted event on the study day `day`: answered that day. Not "the
// last counted day is that day": an event from a device whose clock runs ahead can be dated
// after today (D9 keeps it), and the item is still answered today.
export function answeredOn( events, zone, day ) { return countedEvents( events, zone ).some( ( c ) => c.day === day ); }

// ---- the spacing

// The schedule after the counted events, replayed from step 0:
//   the first counted event (right or wrong): s 1, gap 1, due the next day, no lapse;
//   right at step s: due today + GAPS[ min( s, 4 ) ], then s + 1 (at most 5, the gap stays 30);
//   wrong (or "not yet"): s 1, gap 1, due the next day, lapses + 1.
// With before (a day), only the counted events of earlier days are replayed: the schedule as it
// stood when that day began.
// Returns { s, gap, due, lapses, first, n, last }: n counted events, last the day of the last;
// s 0 and due null for an item never seen.
export function schedule( events, zone, before ) {
  let s = 0, gap = 0, due = null, lapses = 0, first = null, n = 0, last = null;
  for ( const { ev, day } of countedEvents( events, zone ) ) {
    if ( before && day >= before ) continue;
    if ( s === 0 ) {
      s = 1; gap = 1; first = day;
    } else if ( ev.ok ) {
      gap = GAPS[ Math.min( s, GAPS.length - 1 ) ];
      s = Math.min( s + 1, MAX_STEP );
    } else {
      s = 1; gap = 1; lapses ++;
    }
    due = addDays( day, gap );
    n ++;
    last = day;
  }
  return { s, gap, due, lapses, first, n, last };
}

// The schedule as it is stored in a record (7.1): the fields of 6.3 only.
export function storedSched( events, zone ) {
  const c = schedule( events, zone );
  return c.s ? { s: c.s, gap: c.gap, due: c.due, lapses: c.lapses, first: c.first } : null;
}

// ---- kinds

// The kind list of an item for a mode. have: the kinds the item has questions for (a Set or an
// array); detail: the item's detail kinds in questions.json order (used in 'detail' mode only).
export function kindList( type, mode, have, detail ) {
  const h = have instanceof Set ? have : new Set( have || [] );
  const base = ( KIND_ORDER[ type ] || [] ).filter( ( k ) => h.has( k ) );
  if ( mode === 'detail' && HAS_DETAIL[ type ] && Array.isArray( detail ) ) for ( const k of detail ) if ( ! base.includes( k ) ) base.push( k );
  return base;
}
// Which kind comes up: the number of counted events, modulo the list's length. When a kind has
// several questions they take turns: one step further every time the whole list has gone round.
export function pickKind( counted, list ) {
  if ( ! list.length ) return null;
  return { kind: list[ counted % list.length ], turn: Math.floor( counted / list.length ) };
}

// ---- the day

// The plan of a study day.
//   now, zone: the time and the zone;
//   order: every item id in tree order;
//   info: id -> { type, regions: [ region ids ], core: bool, group: id or null (a metatarsal's
//     group card), from: a study day or null }. from: the day the review began to ask about such an
//     item. Answered only before it (in tests), the item is no due one: it is new to the review and
//     enters with the day's new items, so a release that adds parts brings no pile of due ones;
//   eventsOf( id ): the item's events (an array; empty for an item never seen);
//   newToday: the stored { day, count } (7.1) or null;
//   region: the region to take new items from first (or null: from the first region);
//   regions: the region ids in tree order (hip to foot);
//   added: item ids added by hand today ("Add to today's review"), in the order added.
// Returns { day, due, fresh, added, list, remaining, reviewsToday, dueNow, dueAtStart, paused,
//   newLeft, nextDue, nextReview, head: { due, new } }:
//   due: the due items to ask now, most at risk first, at most `remaining`;
//   fresh: the new items to show today (none while new items pause);
//   list: due, then fresh, then added (a metatarsal never before its group card's reveal);
//   head: the numbers of the line "Today: {due} to review, {new} new" (due never above 40).
export function planDay( { now, zone, order, info, eventsOf, newToday, region, regions, added } ) {
  const today = studyDay( now, zone );
  const ids = Array.isArray( order ) ? order : [];
  const pos = new Map( ids.map( ( id, i ) => [ id, i ] ) );
  const st = new Map();
  let entered = 0; // new to the review today, though a test had asked them before (the store counts no such item)
  for ( const id of ids ) {
    const ev = ( eventsOf && eventsOf( id ) ) || [];
    const from = ( info && info[ id ] && info[ id ].from ) || null;
    const days = from && ev.length ? countedEvents( ev, zone ) : null;
    const since = ( before ) => ( ! days || days.some( ( c ) => c.day >= from && ( ! before || c.day < before ) ) ? ev : [] );
    const all = schedule( since( null ), zone );
    const start = schedule( since( today ), zone, today );
    st.set( id, { all, start, today: answeredOn( ev, zone, today ) } );
    if ( days && start.s === 0 && days.some( ( c ) => c.day < today ) && days.some( ( c ) => c.day === today && c.ev.src === 'review' ) ) entered ++;
  }
  // reviews today: items with a counted event today that were due when the day began; items new
  // today (no schedule before today) and items not due do not count. Nor do items added by hand
  // (6.3), unless the item was also among the CAP due items the day began with (it would have
  // been asked as a due item anyway)
  const hand = new Set( Array.isArray( added ) ? added : [] );
  const startRisk = ( id ) => { const a = st.get( id ).start; return dayDiff( today, a.due ) / a.gap; };
  const inCap = new Set( ids.filter( ( id ) => { const a = st.get( id ).start; return a.s > 0 && a.due <= today; } )
    .sort( ( a, b ) => ( startRisk( b ) - startRisk( a ) ) || ( pos.get( a ) - pos.get( b ) ) ).slice( 0, CAP ) );
  let reviewsToday = 0, dueAtStart = 0;
  const dueNow = [];
  for ( const id of ids ) {
    const x = st.get( id );
    const wasDue = x.start.s > 0 && x.start.due <= today;
    if ( wasDue ) dueAtStart ++;
    if ( wasDue && x.today && ( ! hand.has( id ) || inCap.has( id ) ) ) reviewsToday ++;
    if ( x.all.s > 0 && x.all.due <= today ) dueNow.push( id );
  }
  // most at risk first: ( today - due ) / gap, largest first; ties in tree order
  const risk = ( id ) => { const a = st.get( id ).all; return dayDiff( today, a.due ) / a.gap; };
  dueNow.sort( ( a, b ) => ( risk( b ) - risk( a ) ) || ( pos.get( a ) - pos.get( b ) ) );
  const remaining = Math.max( 0, Math.min( dueNow.length, CAP - reviewsToday ) );
  const due = dueNow.slice( 0, remaining );
  // new items pause for the whole day when more than CAP items were due as the day began (the
  // same number at every open of the day, so a reload cannot change the decision)
  const paused = dueAtStart > CAP;
  const used = newToday && newToday.day === today && Number.isInteger( newToday.count ) ? Math.max( 0, newToday.count ) : 0;
  const newLeft = paused ? 0 : Math.max( 0, NEW_PER_DAY - used - entered );
  const handAdded = [];
  const taken = new Set( due );
  for ( const id of Array.isArray( added ) ? added : [] ) {
    if ( ! st.has( id ) || taken.has( id ) || st.get( id ).today ) continue;
    taken.add( id );
    handAdded.push( id );
  }
  const fresh = pickNew( { ids, info, st, taken, newLeft, region, regions } );
  const list = groupFirst( due.concat( fresh, handAdded ), info );
  // nextDue: the earliest due date after today, of the items due after today only.
  // nextReview: the date the line of a finished day names (review_done, D22): the earliest due
  // study day after today, at least tomorrow. An item still due today or overdue (the cap of 40
  // ended the day before it) comes up again tomorrow, so the line never names today or a day
  // already past. null when no item has been seen.
  const tomorrow = addDays( today, 1 );
  let nextDue = null, nextReview = null;
  for ( const id of ids ) {
    const a = st.get( id ).all;
    if ( a.s > 0 && a.due > today && ( ! nextDue || a.due < nextDue ) ) nextDue = a.due;
    const at = a.s > 0 ? ( a.due > today ? a.due : tomorrow ) : null;
    if ( at && ( ! nextReview || at < nextReview ) ) nextReview = at;
  }
  return { day: today, due, fresh, added: handAdded, list, remaining, reviewsToday, dueNow: dueNow.length, dueAtStart, paused,
    newLeft, nextDue, nextReview, head: { due: remaining, new: fresh.length } };
}

// New items: never seen, region by region in tree order starting at the chosen region (then the
// regions after it, then those before it), core first within a region. A metatarsal as a single
// bone is taken only after its group card has been seen or is taken today.
function pickNew( { ids, info, st, taken, newLeft, region, regions } ) {
  const out = [];
  if ( newLeft <= 0 ) return out;
  const rs = Array.isArray( regions ) && regions.length ? regions : [ null ];
  const start = Math.max( 0, rs.indexOf( region ) );
  const inf = ( id ) => ( info && info[ id ] ) || {};
  const unseen = ( id ) => st.get( id ).all.s === 0 && ! taken.has( id ) && ! out.includes( id );
  const ready = ( id ) => {
    const g = inf( id ).group;
    return ! g || ! st.has( g ) || st.get( g ).all.s > 0 || out.includes( g );
  };
  for ( let k = 0; k < rs.length && out.length < newLeft; k ++ ) {
    const r = rs[ ( start + k ) % rs.length ];
    const inR = ( id ) => r === null || ( Array.isArray( inf( id ).regions ) && inf( id ).regions.includes( r ) );
    for ( const core of [ true, false ] ) {
      for ( const id of ids ) {
        if ( out.length >= newLeft ) break;
        if ( !! inf( id ).core === core && inR( id ) && unseen( id ) && ready( id ) ) out.push( id );
      }
    }
  }
  return out;
}

// The group card's reveal comes before its single bones in the day's order.
function groupFirst( list, info ) {
  const out = list.slice();
  for ( let i = 0; i < out.length; i ++ ) {
    const g = info && info[ out[ i ] ] && info[ out[ i ] ].group;
    if ( ! g ) continue;
    const j = out.indexOf( g );
    if ( j > i ) { out.splice( j, 1 ); out.splice( i, 0, g ); }
  }
  return out;
}
