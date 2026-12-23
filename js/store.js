// Her progress on this device (7.1, 7.2): every answer is an event added to its item's record,
// and the events are the truth (the schedule is worked out again from them). Losing progress is
// the worst thing this file can do, so:
//   - each answer is ONE readwrite transaction over `items` and `meta` (the item's events and,
//     for a new item's first answer, the new-items count): all of it is written or none of it;
//   - a transaction that fails is tried once more on a reopened database; if that fails too, the
//     event is kept in memory, the caller is told "not saved", and the kept events are written
//     again (in order, each in its own transaction) at the next answer, at every flush(), and by
//     itself while anything is kept: every 30 s and when the page is hidden (D21);
//   - nothing is ever deleted or replaced: a write reads the record inside its own transaction
//     and adds to it, so a second tab's events are never overwritten; a loaded file is merged
//     (the union of the events by id), never replacing anything;
//   - when IndexedDB is missing or will not open, progress is kept in memory for the visit and
//     the caller is told "not saved"; every flush() tries the database again and, once it opens,
//     merges what was kept in memory into it;
//   - one event id stands in one record, in the database, in memory and in every file she saves
//     (a file holding one id twice would be refused for good). Where the database holds an id in
//     another record or with other contents, the database's copy stands and the other copy is
//     let go, whoever's it was, an answer of hers too (D16, D17): only an edited or damaged copy
//     of her file can cause that, and that one answer then counts as the edited file has it. A
//     database that damage left with one id in two records is read taking each id once (D19).
// The self-test chooses the memory backend: then IndexedDB is never touched at all (not even
// looked up), so a self-test on her device can neither write into nor wipe her progress.
// Transactions are kept alive only by their own requests: nothing inside one waits for anything
// else (Safari ends a transaction at the first await of something that is not its own request).
// The pure parts (the record rules, the file's shape, the device rule of 7.4) are exported for
// the self-test.

import { storedSched, compareEvents, studyDay } from './review.js';
import { mapId } from './content.js';

export const DB_NAME = 'study';
export const DB_VERSION = 1; // the version this page creates; a newer database is used as it is
export const STORES = [ 'items', 'meta', 'snapshots' ];
export const FORMAT = 'giaiphau-progress';
export const FORMAT_V = 1;
export const SNAPSHOTS_KEPT = 7;
const OPEN_MS = 5000; // an open that has not answered by then counts as failed (it is tried again later)
// A later try to open (the retry at a flush while the visit runs in memory) waits less: the page
// waits for flush(), and the first open of the visit has already shown that the database is slow.
const RETRY_MS = 2000;
// While an event is kept unwritten the store tries again by itself this often (D21): the line
// storage_none promises that it keeps trying, also when she stops answering.
const KEEP_TRYING_MS = 30000;
const SOURCES = [ 'review', 'tab', 'station', 'exam', 'study' ]; // exam: the mock exam (exam.js); study: "Study one part"
// An event's time must have a study day of the form YYYY-MM-DD (the years 100 to 9891): outside
// that range the day arithmetic would throw or count the years from 1900.
const T_MIN = - 5.9e13;
const T_MAX = 2.5e14;
// A hybrid logical clock stamp, 'wall:counter:dev': at most 15 and 9 digits, so that the number
// written back is always the same digits (a longer one would come back as '1e+21').
const STAMP = /^(\d{1,15}):(\d{1,9}):(.+)$/;

const isPlain = ( v ) => !! v && typeof v === 'object' && ! Array.isArray( v );
const isNumber = ( v ) => typeof v === 'number' && Number.isFinite( v );
const clone = ( v ) => v === undefined ? undefined : JSON.parse( JSON.stringify( v ) );
const pad = ( n ) => String( n ).padStart( 2, '0' );

// ---- the record rules (pure)

export function itemKey( item ) { return 'progress:' + item; }

// The wall time and counter of a stamp, or null for a stamp outside the bounds (the wall must lie
// below the largest accepted time). The clock takes in only what this accepts.
export function stampOf( h ) {
  const m = typeof h === 'string' ? STAMP.exec( h ) : null;
  if ( ! m ) return null;
  const wall = Number( m[ 1 ] );
  return wall < T_MAX ? { wall, n: Number( m[ 2 ] ) } : null;
}

// An event as 7.1 has it, checked field by field. Extra fields (a later version's) are kept. A
// time without a study day, or an hlc that is not a stamp within the bounds, or one whose wall
// is before the event's own time (no clock of this app writes that), makes it no event. Times
// are judged no further, and src and kind are not restricted: device clocks differ, and nothing
// is ever deleted.
export function isEvent( ev ) {
  if ( ! ( isPlain( ev ) && typeof ev.e === 'string' && ev.e.length > 0 && typeof ev.q === 'string' && typeof ev.kind === 'string' &&
    typeof ev.src === 'string' && typeof ev.ok === 'boolean' && isNumber( ev.t ) && ev.t > T_MIN && ev.t < T_MAX &&
    typeof ev.dev === 'string' ) ) return false;
  const s = stampOf( ev.hlc );
  return !! s && s.wall >= ev.t;
}
export function isRecord( r ) {
  return isPlain( r ) && typeof r.id === 'string' && r.id.indexOf( 'progress:' ) === 0 && typeof r.part === 'string' &&
    r.id === itemKey( r.part ) && Array.isArray( r.events ) && r.events.every( isEvent );
}
// A stored record that the rules use as it is: of 7.1's shape, and no event id twice in it (the
// store never writes that; only damage can, and then it is read like a record of another shape).
// A file's record is judged by isRecord and parseFile, which this does not change.
function isWhole( r ) {
  if ( ! isRecord( r ) ) return false;
  const ids = new Set();
  for ( const x of r.events ) { if ( ids.has( x.e ) ) return false; ids.add( x.e ); }
  return true;
}

// The record with its derived fields set again from its events: events in hlc order, sched and
// the record's hlc (the newest event's). Unknown fields of the record are kept.
function settle( rec, zone ) {
  rec.events.sort( compareEvents );
  rec.sched = storedSched( rec.events, zone );
  rec.hlc = rec.events.length ? rec.events[ rec.events.length - 1 ].hlc : null;
  return rec;
}
function blank( part ) { return { id: itemKey( part ), type: 'progress', v: 1, body: 'm', part, events: [], sched: null, hlc: null }; }

// A stored record as the rules can use it. A record of 7.1's shape is used as it is; anything
// else under a progress key (damaged, or a shape this version does not know, or a record of
// 7.1's shape that holds one event id twice) becomes a record of its valid events, one copy per
// id (the first in the record), so one odd record can neither throw inside a write nor hide the
// item's progress from the plan. null for no record. Never throws.
export function readRecord( r, zone ) {
  if ( r === undefined || r === null ) return null;
  if ( isWhole( r ) ) return r;
  if ( ! isPlain( r ) || typeof r.id !== 'string' || r.id.indexOf( 'progress:' ) !== 0 ) return null;
  const rec = blank( r.id.slice( 'progress:'.length ) );
  const ids = new Set();
  const once = ( x ) => { if ( ! isEvent( x ) || ids.has( x.e ) ) return false; ids.add( x.e ); return true; };
  rec.events = Array.isArray( r.events ) ? clone( r.events.filter( once ) ) : [];
  return settle( rec, zone );
}
// Every stored record as memory holds it (D19): each event id taken once, so that one id never
// stands in two records of memory or of a file she saves, even when damage has put it into two
// stored records. Records of 7.1's shape are read before the others, each of the two in the order
// of their keys, and the first copy met stands. Every record's derived fields (sched, hlc) are set
// again from the events it keeps (7.1: the events are the truth; an old or hand-made record's
// stored sched is never shown as it is). The stored records themselves are not changed (the raw
// copy stays on the device). Returns copies of the records in that order.
export function readAll( records, zone ) {
  const byKey = ( a, b ) => ( a.id < b.id ? - 1 : a.id > b.id ? 1 : 0 );
  const list = [ ...records ].filter( ( r ) => isPlain( r ) && typeof r.id === 'string' && r.id.indexOf( 'progress:' ) === 0 );
  const first = list.filter( isWhole ).sort( byKey ), then = list.filter( ( r ) => ! isWhole( r ) ).sort( byKey );
  const taken = new Set(), out = [];
  for ( const r of first.concat( then ) ) {
    const x = readRecord( r, zone );
    if ( ! x ) continue;
    const keep = x.events.filter( ( e ) => ! taken.has( e.e ) );
    for ( const e of keep ) taken.add( e.e );
    out.push( settle( Object.assign( clone( x ), { events: clone( keep ) } ), zone ) );
  }
  return out;
}
// When a write replaces such a record, its raw form is kept in meta (nothing is ever deleted).
function damagedCopy( raw, id, tag ) { return { id: 'damaged:' + id + ':' + tag, record: raw }; }
// A stored record that is not whole, as memory reads it among all the stored records (readAll);
// null for a whole record or none. A write into such a record writes only these events (and the
// new ones): an id that the rule of readAll gives to another record is left out of it, so it can
// never come to stand in two whole records, where it would move to the first key and take its
// answer from a record that damage never touched (D19).
function viewOf( stored, all, zone ) {
  if ( stored === undefined || stored === null || isWhole( stored ) ) return null;
  for ( const x of readAll( all, zone ) ) if ( x.id === stored.id ) return x;
  return null;
}

// One answer added to a record (or to a new one). added false when the event is already there
// (a retry of a write that did land): then nothing changes. damaged: the meta record to put when
// the stored record was not of 7.1's shape or held one event id twice (else null): the record is
// written with each id once, and its raw form stays on the device. view: such a record as
// readAll reads it among every stored record (viewOf); without it, its own valid events.
export function applyAnswer( existing, ev, zone, view ) {
  const raw = existing && ! isWhole( existing ) ? existing : null;
  const base = raw ? ( view || readRecord( raw, zone ) || blank( ev.part ) ) : existing;
  if ( base && base.events.some( ( x ) => x.e === ev.e ) ) return { record: base, added: false, damaged: null };
  const rec = base ? clone( base ) : blank( ev.part );
  const copy = clone( ev );
  delete copy.part;
  rec.events.push( copy );
  return { record: settle( rec, zone ), added: true, damaged: raw ? damagedCopy( raw, rec.id, ev.e ) : null };
}

// The union of two records' events by id. added: how many of incoming's events were new.
// damaged and view as in applyAnswer.
export function mergeRecord( existing, incoming, zone, view ) {
  const raw = existing && ! isWhole( existing ) ? existing : null;
  if ( raw ) existing = view || readRecord( raw, zone );
  if ( ! existing ) existing = Object.assign( clone( incoming ), { events: [] } );
  const have = new Set( existing.events.map( ( x ) => x.e ) );
  const fresh = incoming.events.filter( ( x ) => ! have.has( x.e ) );
  if ( ! fresh.length ) return { record: existing, added: 0, damaged: null };
  const rec = clone( existing );
  const seen = new Set( have );
  for ( const x of fresh ) if ( ! seen.has( x.e ) ) { seen.add( x.e ); rec.events.push( clone( x ) ); }
  return { record: settle( rec, zone ), added: seen.size - have.size, damaged: raw ? damagedCopy( raw, rec.id, fresh[ 0 ].e ) : null };
}

// An event as text that does not depend on the order of its fields, with the id of its record:
// one event id names one answer, so two copies of it must be equal in both.
function eventKey( recId, ev ) {
  const o = {};
  for ( const k of Object.keys( ev ).sort() ) if ( k !== 'part' ) o[ k ] = ev[ k ];
  return recId + '\n' + JSON.stringify( o );
}
// True when an incoming record holds an event id that the stored records hold with other
// contents or in another record (only a damaged or edited file can: a file with it is refused
// whole, since the union by id would keep whichever copy came first).
export function clashes( incoming, stored ) {
  const have = storedKeys( stored );
  for ( const r of incoming ) for ( const ev of r.events ) { const k = have.get( ev.e ); if ( k !== undefined && k !== eventKey( r.id, ev ) ) return true; }
  return false;
}
// The key of every event the stored records hold (their valid events), by event id. Where damage
// has put one id into two stored records, the copy that stands is the one memory takes (readAll,
// D19), so a file she saved from that memory is never refused by the records it came from.
function storedKeys( records, zone ) {
  const known = new Map();
  for ( const x of readAll( records, zone ) ) for ( const e of x.events ) known.set( e.e, eventKey( x.id, e ) );
  return known;
}
// One event id stands in one record (D12). True when a copy of ev filed under recId must give way
// to the stored copy (its key k): whenever the stored copy is filed under another record or has
// other contents, whoever's the copy is, an answer of hers included (D17). Only an edited or
// damaged file can make two copies differ; keeping both would put one id into two records (and
// every file saved from then on would be refused), and in the same record the union by id keeps
// the stored copy anyway.
function givesWay( k, recId, ev ) {
  return k !== undefined && k !== eventKey( recId, ev );
}
function conflictError() { const e = new Error( 'an event id is already stored with other contents' ); e.name = 'ConflictError'; e.conflict = true; return e; }

// True when an answer is the first event of the item's stored record (none, or one without a
// valid event): only then does the new-items count go up, so one item answered in two tabs
// counts once.
function isFirst( stored, zone ) { const r = readRecord( stored, zone ); return ! r || ! r.events.length; }

// The new-items count after a new item's first answer on day: the same day counts on; a later
// day starts again at 1; an older day (a kept event written late) leaves a newer count alone.
export function applyNewToday( rec, day, region ) {
  const r = isPlain( rec ) && typeof rec.day === 'string' && Number.isInteger( rec.count ) ? rec : null;
  if ( r && r.day === day ) return { id: 'new_today', day, count: r.count + 1, region: region === undefined ? ( r.region || null ) : region };
  if ( r && r.day > day ) return r;
  return { id: 'new_today', day, count: 1, region: region === undefined ? null : region };
}

// The progress file (7.2). parseFile never throws: { ok: true, file } or { ok: false, why }.
// All or nothing: one malformed record refuses the whole file, and so do one record twice and one
// event id in two records or twice with other contents (the same event twice in one record is
// one event).
export function parseFile( text ) {
  let d;
  try { d = JSON.parse( String( text ) ); } catch ( e ) { return { ok: false, why: 'not json' }; }
  if ( ! isPlain( d ) || d.format !== FORMAT || d.v !== FORMAT_V ) return { ok: false, why: 'format' };
  if ( ! Array.isArray( d.items ) ) return { ok: false, why: 'items' };
  const ids = new Set(), evs = new Map();
  for ( const r of d.items ) {
    if ( ! isRecord( r ) ) return { ok: false, why: 'record' };
    if ( ids.has( r.id ) ) return { ok: false, why: 'twice' };
    ids.add( r.id );
    for ( const ev of r.events ) {
      const k = eventKey( r.id, ev ), was = evs.get( ev.e );
      if ( was !== undefined && was !== k ) return { ok: false, why: 'event twice' };
      evs.set( ev.e, k );
    }
  }
  return { ok: true, file: d };
}
export function fileName( now ) {
  const d = new Date( now );
  return 'tien-do-' + d.getFullYear() + '-' + pad( d.getMonth() + 1 ) + '-' + pad( d.getDate() ) + '.json';
}

// ---- the device rule of 7.4 (pure)

// 'home_screen' on an iPad or iPhone (an iPadOS Safari calls itself a Mac, so a Mac platform
// with more than one touch point counts too), else 'laptop'. env: { userAgent, platform,
// maxTouchPoints }, or a navigator. A property that cannot be read counts as missing.
export function deviceHint( env ) {
  const read = ( k ) => { try { return env ? env[ k ] : undefined; } catch ( e ) { return undefined; } };
  const ua = read( 'userAgent' );
  if ( typeof ua === 'string' && /iPad|iPhone|iPod/.test( ua ) ) return 'home_screen';
  const touch = read( 'maxTouchPoints' );
  if ( read( 'platform' ) === 'MacIntel' && typeof touch === 'number' && touch > 1 ) return 'home_screen';
  return 'laptop';
}
// Opened from the Home Screen icon (or as an installed app): display-mode standalone, or
// Safari's own navigator.standalone. win: a window (or { matchMedia, navigator }).
export function isStandalone( win ) {
  try { if ( win && win.matchMedia && win.matchMedia( '(display-mode: standalone)' ).matches ) return true; } catch ( e ) { /* missing */ }
  try { if ( win && win.navigator && win.navigator.standalone === true ) return true; } catch ( e ) { /* missing */ }
  return false;
}

// ---- small edges

function randomId( n, random ) {
  let s = '';
  for ( let i = 0; i < n; i ++ ) s += Math.floor( random() * 36 ).toString( 36 );
  return s;
}
function defaultRandom() {
  try {
    const c = globalThis.crypto;
    if ( c && c.getRandomValues ) return () => { const a = new Uint32Array( 1 ); c.getRandomValues( a ); return a[ 0 ] / 4294967296; };
  } catch ( e ) { /* none */ }
  return Math.random;
}

// The text of a File or Blob (FileReader: older Safari has no Blob.text). Rejects on a file that
// cannot be read.
export function readFileText( file ) {
  return new Promise( ( resolve, reject ) => {
    try {
      const r = new FileReader();
      r.onload = () => resolve( String( r.result ) );
      r.onerror = () => reject( r.error || new Error( 'read' ) );
      r.readAsText( file );
    } catch ( e ) { reject( e ); }
  } );
}

// Hands a saved file to her (7.2): the share sheet when the browser can share this file, else a
// link to a Blob with `download`. MUST be called straight from the tap's handler, with nothing
// awaited before it (the share sheet needs the tap). exp: from store.exportFile(). env: { navigator,
// document, URL, Blob, File } (defaults: the page's). Resolves 'share', 'cancelled', 'download'
// or 'failed'; never rejects.
export function deliverFile( exp, env ) {
  const g = globalThis;
  const e = env || {};
  const nav = e.navigator || g.navigator, doc = e.document || g.document, U = e.URL || g.URL;
  const B = e.Blob || g.Blob, F = e.File || g.File;
  const download = () => {
    try {
      const url = U.createObjectURL( new B( [ exp.text ], { type: exp.type } ) );
      const a = doc.createElement( 'a' );
      a.href = url;
      a.download = exp.name;
      a.rel = 'noopener';
      a.style.display = 'none';
      doc.body.appendChild( a );
      a.click();
      a.remove();
      setTimeout( () => { try { U.revokeObjectURL( url ); } catch ( x ) { /* gone */ } }, 60000 );
      return 'download';
    } catch ( x ) { return 'failed'; }
  };
  let file = null;
  try { file = F ? new F( [ exp.text ], exp.name, { type: exp.type } ) : null; } catch ( x ) { file = null; }
  let can = false;
  try { can = !! ( file && nav && nav.share && nav.canShare && nav.canShare( { files: [ file ] } ) ); } catch ( x ) { can = false; }
  if ( ! can ) return Promise.resolve( download() );
  let p;
  try { p = nav.share( { files: [ file ] } ); } catch ( x ) { return Promise.resolve( download() ); }
  return Promise.resolve( p ).then( () => 'share', ( x ) => ( x && x.name === 'AbortError' ? 'cancelled' : download() ) );
}

// ---- backends: the same small set of operations, each all or nothing

// In memory: the self-test's backend, and the fallback when IndexedDB will not open. Copies in
// and out, so nothing outside can change what is kept. faults.fail: a number of operations that
// fail before they change anything (for tests).
export function memoryBackend() {
  const items = new Map(), meta = new Map(), snaps = new Map();
  const b = {
    kind: 'memory',
    faults: { fail: 0 },
    _check() { if ( b.faults.fail > 0 ) { b.faults.fail --; throw new Error( 'memory fault' ); } },
    open() { return Promise.resolve(); },
    close() {},
    load() { return Promise.resolve( { items: [ ...items.values() ].map( clone ), meta: [ ...meta.values() ].map( clone ) } ); },
    answer( ev, upd, zone ) {
      try {
        b._check();
        const had = items.get( itemKey( ev.part ) );
        const r = applyAnswer( had, ev, zone );
        let nt = null; // as the database's: the count only when this answer changed it
        if ( r.added ) {
          items.set( r.record.id, clone( r.record ) );
          if ( r.damaged ) meta.set( r.damaged.id, clone( r.damaged ) );
          if ( upd && isFirst( had, zone ) ) { nt = applyNewToday( meta.get( 'new_today' ), upd.day, upd.region ); meta.set( 'new_today', nt ); }
        }
        return Promise.resolve( { record: clone( r.record ), added: r.added, newToday: clone( nt ) } );
      } catch ( e ) { return Promise.reject( e ); }
    },
    merge( list, zone, metaPut, strict ) {
      try {
        b._check();
        if ( strict && clashes( list, items.values() ) ) throw conflictError();
        let added = 0;
        const out = [];
        for ( const inc of list ) {
          const r = mergeRecord( items.get( inc.id ), inc, zone );
          if ( r.added ) { added += r.added; out.push( r.record ); }
          if ( r.damaged ) meta.set( r.damaged.id, clone( r.damaged ) );
        }
        for ( const r of out ) items.set( r.id, clone( r ) );
        for ( const m of metaPut || [] ) meta.set( m.id, clone( m ) );
        return Promise.resolve( { added, records: out.map( clone ) } );
      } catch ( e ) { return Promise.reject( e ); }
    },
    putMeta( rec ) {
      try { b._check(); meta.set( rec.id, clone( rec ) ); return Promise.resolve(); } catch ( e ) { return Promise.reject( e ); }
    },
    snapshot( day ) {
      try {
        b._check();
        if ( ! snaps.has( day ) ) snaps.set( day, { day, items: [ ...items.values() ].map( clone ) } );
        const keys = [ ...snaps.keys() ].sort();
        while ( keys.length > SNAPSHOTS_KEPT ) snaps.delete( keys.shift() );
        return Promise.resolve();
      } catch ( e ) { return Promise.reject( e ); }
    },
    snapshotDays() { return Promise.resolve( [ ...snaps.keys() ].sort() ); },
  };
  return b;
}

// One transaction as a promise: run( tx, done ) issues the requests, every next step inside a
// request's callback; done( value ) names what the promise resolves with once the transaction
// has completed. Any error thrown inside aborts the transaction and rejects with that error.
function txn( db, names, mode, run ) {
  return new Promise( ( resolve, reject ) => {
    let tx, value, err = null, settled = false;
    const fail = ( e ) => { if ( settled ) return; settled = true; reject( e ); };
    try { tx = db.transaction( names, mode ); } catch ( e ) { fail( e ); return; }
    const abort = ( e ) => { if ( ! err ) err = e; try { tx.abort(); } catch ( x ) { /* already over */ } };
    tx.oncomplete = () => { if ( settled ) return; settled = true; resolve( value ); };
    tx.onabort = () => fail( err || tx.error || new Error( 'transaction aborted' ) );
    tx.onerror = ( ev ) => { if ( ! err ) err = ( ev && ev.target && ev.target.error ) || tx.error || null; };
    const step = ( fn ) => function () { try { fn.apply( this, arguments ); } catch ( e ) { abort( e ); } };
    try { run( tx, ( v ) => { value = v; }, step ); } catch ( e ) { abort( e ); }
  } );
}

// IndexedDB. factory: the page's indexedDB. The database is opened without a version: a new one
// is made at version 1 with the three stores; an existing one is used at its own version (a
// newer page's database keeps working here), and a store that is missing is added by a version
// step that changes nothing else. versionchange closes this connection at once, so a newer page
// in another tab is never blocked; the next write opens again.
export function idbBackend( factory, opts ) {
  const o = opts || {};
  const name = o.name || DB_NAME;
  const setT = o.setTimer || ( ( fn, ms ) => setTimeout( fn, ms ) );
  const clearT = o.clearTimer || ( ( id ) => clearTimeout( id ) );
  const openMs = isNumber( o.openMs ) ? o.openMs : OPEN_MS;
  const b = { kind: 'idb', db: null, name };

  const upgrade = ( db ) => { for ( const s of STORES ) if ( ! db.objectStoreNames.contains( s ) ) db.createObjectStore( s, { keyPath: s === 'snapshots' ? 'day' : 'id' } ); };
  // An answer that comes after the wait has ended is closed at once: the visit has gone on in
  // memory, and the next try opens again and merges what memory kept (an unwatched connection
  // would also hold off another tab's version upgrade).
  const openOnce = ( version, ms ) => new Promise( ( resolve, reject ) => {
    let done = false, timer = null, req;
    const finish = ( fn, v ) => { if ( done ) return false; done = true; if ( timer !== null ) clearT( timer ); fn( v ); return true; };
    try { req = version ? factory.open( name, version ) : factory.open( name ); } catch ( e ) { reject( e ); return; }
    timer = setT( () => finish( reject, new Error( 'open timed out' ) ), ms );
    req.onupgradeneeded = () => { try { upgrade( req.result ); } catch ( e ) { try { req.transaction.abort(); } catch ( x ) { /* over */ } } };
    req.onsuccess = () => { const db = req.result; if ( ! finish( resolve, db ) ) { try { db.close(); } catch ( x ) { /* closed */ } } };
    req.onerror = () => finish( reject, req.error || new Error( 'open failed' ) );
    req.onblocked = () => { /* another tab holds an older version open: wait for it, the timer still runs */ };
  } );
  const watch = ( db ) => {
    db.onversionchange = () => { try { db.close(); } catch ( x ) { /* closed */ } if ( b.db === db ) b.db = null; };
    db.onclose = () => { if ( b.db === db ) b.db = null; };
    return db;
  };
  // ms: how long to wait for the open (default openMs)
  b.open = ( ms ) => {
    if ( b.db ) return Promise.resolve();
    const wait = isNumber( ms ) ? ms : openMs;
    return openOnce( 0, wait ).then( ( db ) => {
      if ( STORES.every( ( s ) => db.objectStoreNames.contains( s ) ) ) { b.db = watch( db ); return; }
      const v = db.version + 1;
      db.close();
      return openOnce( v, wait ).then( ( db2 ) => { b.db = watch( db2 ); } );
    } );
  };
  b.close = () => { if ( b.db ) { try { b.db.close(); } catch ( x ) { /* closed */ } b.db = null; } };
  const db = () => { if ( ! b.db ) throw new Error( 'database closed' ); return b.db; };
  const run = ( names, mode, fn ) => { try { return txn( db(), names, mode, fn ); } catch ( e ) { return Promise.reject( e ); } };

  b.load = () => run( [ 'items', 'meta' ], 'readonly', ( tx, done, step ) => {
    const out = { items: [], meta: [] };
    const a = tx.objectStore( 'items' ).getAll();
    a.onsuccess = step( () => { out.items = a.result || []; } );
    const m = tx.objectStore( 'meta' ).getAll();
    m.onsuccess = step( () => { out.meta = m.result || []; } );
    done( out );
  } );

  // get the item, add the event, put it back; for a new item's first answer the count of new
  // items in the same transaction. An ordinary answer reads its own record only (D18: an id of
  // hers could stand elsewhere only if a file had guessed it; a read of every record at every
  // tap would cost her old iPad time). check (an answer that has been in a file before it was
  // written): every record is read in this transaction, and when the stored copy of its id is
  // filed under another record or has other contents (an edited copy of her file, loaded
  // elsewhere) it is not written (out.left; D12, D17: the stored copy stays). out.stands names
  // that stored copy, so memory lets go only of the copies that give way to it. A stored record
  // that is not whole (only damage makes one) is written as readAll reads it, which needs every
  // record: then they are read too, in the same transaction (D19).
  b.answer = ( ev, upd, zone, check ) => run( [ 'items', 'meta' ], 'readwrite', ( tx, done, step ) => {
    const items = tx.objectStore( 'items' ), meta = tx.objectStore( 'meta' );
    const out = { record: null, added: false, newToday: null, left: [], stands: {} };
    done( out );
    const key = itemKey( ev.part );
    const write = ( stored, all ) => {
      const r = applyAnswer( stored, ev, zone, all ? viewOf( stored, all, zone ) : null );
      out.record = r.record;
      out.added = r.added;
      if ( ! r.added ) return;
      items.put( r.record );
      if ( r.damaged ) meta.put( r.damaged );
      if ( ! upd || ! isFirst( stored, zone ) ) return;
      const m = meta.get( 'new_today' );
      m.onsuccess = step( () => {
        const next = applyNewToday( m.result, upd.day, upd.region );
        out.newToday = next;
        if ( next !== m.result ) meta.put( next );
      } );
    };
    if ( ! check ) {
      const g = items.get( key );
      g.onsuccess = step( () => {
        if ( g.result === undefined || g.result === null || isWhole( g.result ) ) { write( g.result ); return; }
        const a = items.getAll();
        a.onsuccess = step( () => write( g.result, a.result || [] ) );
      } );
      return;
    }
    const a = items.getAll();
    a.onsuccess = step( () => {
      const all = a.result || [];
      const stored = all.find( ( r ) => isPlain( r ) && r.id === key );
      const k = storedKeys( all, zone ).get( ev.e );
      if ( givesWay( k, key, ev ) ) { out.stands[ ev.e ] = k; out.record = stored === undefined ? null : readRecord( stored, zone ); out.left = [ ev.e ]; return; }
      write( stored, all );
    } );
  } );

  // a loaded file (or the memory kept while the database would not open): every record in one
  // transaction, so a file lands whole or not at all. strict (a file): every stored record is
  // read first, and an event id stored with other contents aborts the whole transaction.
  // back (the way back from the memory fallback, and the write-back of events the database
  // lost): { count: [ [ part, upd ] ] the items memory counted as new }. Inside this one
  // transaction, so that nothing another tab writes can come between the read and the write: an
  // event whose id is stored in another record or with other contents is left out (out.left;
  // the stored copy stays, whoever's the other copy was, so one event id is never in two
  // records), and the count of new items goes up for each item whose stored record holds no
  // valid event and that still gets an event here. A stored record that is not whole is written
  // as readAll reads it among every stored record (D19; see b.answer).
  b.merge = ( list, zone, metaPut, strict, back ) => run( [ 'items', 'meta' ], 'readwrite', ( tx, done, step ) => {
    const items = tx.objectStore( 'items' ), meta = tx.objectStore( 'meta' );
    const out = { added: 0, records: [], left: [] };
    done( out );
    const join = ( stored, inc, all ) => {
      const r = mergeRecord( stored, inc, zone, all ? viewOf( stored, all, zone ) : null );
      if ( ! r.added ) return;
      out.added += r.added;
      out.records.push( r.record );
      items.put( r.record );
      if ( r.damaged ) meta.put( r.damaged );
    };
    if ( strict || back ) {
      const m = back ? meta.get( 'new_today' ) : null; // answered before the getAll below
      const a = items.getAll();
      a.onsuccess = step( () => {
        const all = a.result || [];
        if ( strict && clashes( list, all ) ) throw conflictError();
        const byId = new Map();
        for ( const r of all ) if ( isPlain( r ) && typeof r.id === 'string' ) byId.set( r.id, r );
        let use = list;
        if ( back ) {
          const known = storedKeys( all, zone );
          const keep = ( inc, e ) => ! givesWay( known.get( e.e ), inc.id, e );
          use = list.map( ( inc ) => Object.assign( {}, inc, { events: inc.events.filter( ( e ) => keep( inc, e ) || ( out.left.push( e.e ), false ) ) } ) );
          const gets = new Set( use.filter( ( inc ) => inc.events.length ).map( ( inc ) => inc.id ) );
          let next = m.result || null;
          for ( const [ part, upd ] of back.count ) if ( gets.has( itemKey( part ) ) && isFirst( byId.get( itemKey( part ) ), zone ) ) next = applyNewToday( next, upd.day, upd.region );
          if ( next && next !== m.result ) meta.put( next );
        }
        for ( const inc of use ) join( byId.get( inc.id ), inc, all );
      } );
    } else {
      for ( const inc of list ) {
        const g = items.get( inc.id );
        g.onsuccess = step( () => {
          if ( g.result === undefined || g.result === null || isWhole( g.result ) ) { join( g.result, inc ); return; }
          const a = items.getAll();
          a.onsuccess = step( () => join( g.result, inc, a.result || [] ) );
        } );
      }
    }
    for ( const m of metaPut || [] ) meta.put( m );
  } );

  b.putMeta = ( rec ) => run( [ 'meta' ], 'readwrite', ( tx ) => { tx.objectStore( 'meta' ).put( rec ); } );

  // the day's copy of the whole items store, made once; the last SNAPSHOTS_KEPT are kept
  b.snapshot = ( day ) => run( [ 'items', 'snapshots' ], 'readwrite', ( tx, done, step ) => {
    const snaps = tx.objectStore( 'snapshots' );
    const k = snaps.get( day );
    k.onsuccess = step( () => {
      if ( k.result ) return;
      const a = tx.objectStore( 'items' ).getAll();
      a.onsuccess = step( () => {
        snaps.put( { day, items: a.result || [] } );
        const keys = snaps.getAllKeys();
        keys.onsuccess = step( () => {
          const all = ( keys.result || [] ).map( String );
          if ( ! all.includes( day ) ) all.push( day );
          all.sort();
          while ( all.length > SNAPSHOTS_KEPT ) snaps.delete( all.shift() );
        } );
      } );
    } );
  } );
  b.snapshotDays = () => run( [ 'snapshots' ], 'readonly', ( tx, done, step ) => {
    const out = [];
    done( out );
    const keys = tx.objectStore( 'snapshots' ).getAllKeys();
    keys.onsuccess = step( () => { for ( const x of keys.result || [] ) out.push( String( x ) ); out.sort(); } );
  } );
  return b;
}

// ---- the store

// opts: { backend: 'idb' (default) or 'memory', indexedDB (the factory; default the page's),
//   name (default 'study'), now(): epoch ms, zone (null: the device's), random(): 0..1,
//   setTimer, clearTimer, openMs (the visit's first open, default 5 s), retryMs (a later try to
//   open at a flush in the fallback, default 2 s), onStatus( status ), retryEvery (the retry by
//   itself while something is kept, default 30 s), setRetryTimer and clearRetryTimer (its timer;
//   default the page's setTimeout and clearTimeout), document and window (where a hidden page is
//   heard; default the page's) }.
// Never rejects: when IndexedDB is missing or fails, the store works in memory and says so.
export async function openStore( opts ) {
  const s = new Store( opts || {} );
  await s._start();
  return s;
}

export class Store {

  constructor( o ) {
    this._o = o;
    this._now = o.now || ( () => Date.now() );
    this._zone = o.zone || null;
    this._random = o.random || defaultRandom();
    this._onStatus = typeof o.onStatus === 'function' ? o.onStatus : null;
    this._want = o.backend === 'memory' ? 'memory' : 'idb';
    this._b = null;
    this._fallback = false;
    this._reason = null;
    this._cache = new Map(); // item id ('progress:...') -> record, kept events included
    this._meta = new Map();
    this._pending = []; // [ { ev, upd } ] not yet written, oldest first
    this._memNew = new Map(); // item -> upd: the items the memory fallback counted as new
    this._held = false; // the fallback's memory holds an event of this visit (an answer, or a file's)
    this._retryMs = isNumber( o.retryMs ) ? o.retryMs : RETRY_MS;
    // the retries by itself while something is kept (D21): one timer and two page listeners,
    // present only while something is kept, gone after close()
    this._every = isNumber( o.retryEvery ) && o.retryEvery > 0 ? o.retryEvery : KEEP_TRYING_MS;
    this._timer = null;
    this._trying = false;
    this._closed = false;
    this._hideOn = null;
    this._setRetry = typeof o.setRetryTimer === 'function' ? o.setRetryTimer : ( fn, ms ) => globalThis.setTimeout( fn, ms );
    this._clearRetry = typeof o.clearRetryTimer === 'function' ? o.clearRetryTimer : ( id ) => globalThis.clearTimeout( id );
    this._doc = null;
    this._win = null;
    try { this._doc = 'document' in o ? o.document : globalThis.document; } catch ( e ) { this._doc = null; }
    try { this._win = 'window' in o ? o.window : globalThis; } catch ( e ) { this._win = null; }
    this._queue = Promise.resolve();
    this._wall = 0; // the hybrid logical clock
    this._count = 0;
    this._snapDay = null;
    this.dev = null;
  }

  async _start() {
    if ( this._want === 'idb' ) {
      const b = this._idb();
      if ( b ) {
        try { await b.open(); await this._adopt( b ); return; } catch ( e ) { b.close(); this._reason = String( e && e.name || e ); }
      } else this._reason = 'no indexedDB';
      this._fallback = true;
    }
    await this._adopt( memoryBackend() );
  }
  _idb() {
    let f = null;
    try { f = 'indexedDB' in this._o ? this._o.indexedDB : globalThis.indexedDB; } catch ( e ) { f = null; }
    if ( ! f || typeof f.open !== 'function' ) return null;
    return idbBackend( f, { name: this._o.name, setTimer: this._o.setTimer, clearTimer: this._o.clearTimer, openMs: this._o.openMs } );
  }
  async _adopt( b ) {
    const got = await b.load();
    this._b = b;
    this._cache = new Map();
    // each event id once (D19), so that a database damaged before can never stop her saving
    for ( const x of readAll( got.items, this._zone ) ) this._cache.set( x.id, x );
    this._meta = new Map();
    for ( const m of got.meta ) if ( isPlain( m ) && typeof m.id === 'string' ) this._meta.set( m.id, m );
    for ( const p of this._pending ) {
      this._cacheAdd( p.ev );
      if ( p.upd ) this._meta.set( 'new_today', applyNewToday( this._meta.get( 'new_today' ), p.upd.day, p.upd.region ) );
    }
    for ( const r of this._cache.values() ) for ( const ev of r.events ) this._see( ev.hlc );
    let d = this._meta.get( 'device' );
    // a device name that cannot end a stamp would make every answer one the store refuses
    if ( ! d || typeof d.dev !== 'string' || ! stampOf( '0:0:' + d.dev ) ) {
      d = { id: 'device', dev: randomId( 8, this._random ).replace( /[^0-9a-z]/g, '0' ), created: new Date( this._now() ).toISOString() };
      this._meta.set( 'device', d );
      try { await b.putMeta( d ); } catch ( e ) { /* kept for this visit; a later visit makes its own (every event carries its dev) */ }
    }
    if ( ! this._meta.has( 'schema' ) ) {
      const sc = { id: 'schema', v: 1 };
      this._meta.set( 'schema', sc );
      try { await b.putMeta( sc ); } catch ( e ) { /* written again at a later visit */ }
    }
    this.dev = d.dev;
    this._tell();
  }

  // ---- read-outs (from memory: never waits)

  // { backend: 'idb' | 'memory', fallback, pending, notSaved, reason }. notSaved: at least one
  // event is kept in memory and not yet written to the database (the line storage_none shows
  // while it is true, 7.2 "No storage"): a kept event after a failed write, or, when the
  // database did not open, from the first answer or the first file that adds an event, not
  // before; it goes when the database comes back. The memory backend chosen on purpose (the
  // self-test) is not "not saved". pending counts the kept events (a write that failed); an
  // answer whose first write is still queued is not one of them.
  status() {
    const kept = this._pending.filter( ( p ) => p.tried ).length;
    return { backend: this._b ? this._b.kind : 'none', fallback: this._fallback, pending: kept,
      notSaved: kept > 0 || ( this._fallback && this._held ), reason: this._reason };
  }
  // The events of an item (copies, in hlc order); [] for an item never seen.
  events( item ) { const r = this._cache.get( itemKey( item ) ); return r ? clone( r.events ) : []; }
  // an item's events are its own and those stored under any old id that content/renames.json
  // renames to it (tools/ID-RULES.md); her records are never rewritten, new answers go under the new id
  eventsOf() {
    const from = this._renamedFrom;
    return ( item ) => {
      const r = this._cache.get( itemKey( item ) );
      let evs = r ? r.events : [];
      for ( const old of ( from && from.get( item ) ) || [] ) {
        const o = this._cache.get( itemKey( old ) );
        if ( o ) evs = evs.concat( o.events );
      }
      return evs;
    };
  }
  // the renames table (content.js parseRenames), or null: nothing is renamed
  setRenames( table ) {
    const from = new Map();
    if ( table && typeof table === 'object' ) {
      for ( const old of Object.keys( table ) ) {
        const now = mapId( old, table );
        if ( now !== old ) { if ( ! from.has( now ) ) from.set( now, [] ); from.get( now ).push( old ); }
      }
    }
    this._renamedFrom = from.size ? from : null;
  }
  record( item ) { const r = this._cache.get( itemKey( item ) ); return r ? clone( r ) : null; }
  // Everything the answers say, in one word: the same word, the same answers (a page drawn from them need not be drawn
  // again after a flush, which reads the database anew and mostly brings nothing).
  mark() {
    let s = '';
    for ( const r of this._cache.values() ) s += r.id + ' ' + r.events.length + ' ' + ( r.events[ r.events.length - 1 ]?.e || '' ) + '|';
    return s + JSON.stringify( this._meta.get( 'new_today' ) || null );
  }
  all() { return [ ...this._cache.values() ].map( clone ); }
  meta( id ) { return clone( this._meta.get( id ) || null ); }
  newToday() { return this.meta( 'new_today' ); }

  // ---- writing

  // One answer: { item, q, kind, src, ok, newToday, region }. newToday true when this is the
  // first answer of an item taken from today's new items (questions.js says so); region: the
  // region new items are taken from. Resolves { saved, event, status }; never rejects. A
  // refused answer (ok not true or false, an unknown src, or a device clock outside the years 100
  // to 9891, where the event would be one the store's own reading refuses) resolves { saved:
  // false, event: null }. newToday counts only when the item has no event in memory yet.
  // The event joins memory (and the new-items count) at once, in this call: a plan or a review
  // made before the write has landed already sees the answer, so an item is never offered twice
  // on one day. Only the write waits for its turn.
  save( a ) {
    const t = Math.floor( this._now() ); // the moment of the answer, not of the write; whole ms, as a stamp has them
    const no = () => Promise.resolve( { saved: false, event: null, status: this.status() } );
    if ( ! isPlain( a ) || typeof a.item !== 'string' || ! a.item || typeof a.ok !== 'boolean' || ! SOURCES.includes( a.src ) ||
      typeof a.q !== 'string' || typeof a.kind !== 'string' || ! ( t > T_MIN && t < T_MAX ) ) return no();
    const ev = { e: '', q: a.q, kind: a.kind, src: a.src, ok: a.ok, t, dev: this.dev, hlc: this._stamp( t ), part: a.item };
    ev.e = this.dev + '-' + t + '-' + randomId( 6, this._random );
    if ( ! isEvent( ev ) ) return no();
    const had = this._cache.get( itemKey( a.item ) );
    const upd = a.newToday && ! ( had && had.events.length ) ? { day: studyDay( t, this._zone ), region: a.region === undefined ? undefined : a.region } : null;
    this._cacheAdd( ev );
    if ( this._fallback ) this._held = true;
    if ( upd ) this._meta.set( 'new_today', applyNewToday( this._meta.get( 'new_today' ), upd.day, upd.region ) );
    this._pending.push( { ev, upd } );
    const job = this._queue.then( () => this._save( ev ) );
    this._queue = job.catch( () => {} );
    return job;
  }
  async _save( ev ) {
    await this._drain();
    const saved = ! this._pending.some( ( p ) => p.ev === ev ) && ! this._fallback;
    const out = clone( ev );
    delete out.part;
    return { saved, event: out, status: this.status() };
  }

  // Writes the kept events, tries IndexedDB again after a fallback, and reads every record again
  // (another tab may have written). Call it when the review panel opens. Resolves the status.
  flush() {
    const job = this._queue.then( async () => {
      if ( this._fallback ) await this._retryIdb();
      await this._drain();
      await this._reload();
      this._keepTrying();
      return this.status();
    } );
    this._queue = job.catch( () => {} );
    return job;
  }

  // the events not yet written, oldest first, each in its own transaction (tried once more on a
  // reopened database); the first that still fails stops the round, so the order is kept. The
  // day's copy is made before the day's first write.
  async _drain() {
    while ( this._pending.length ) {
      const p = this._pending[ 0 ];
      await this._snap( p.ev.t );
      let r;
      // an answer that has been in a file (saved while it waited) is checked against every
      // record: an edited copy of that file may have put it into another record meanwhile
      try { r = await this._retry( () => this._b.answer( p.ev, p.upd, this._zone, p.tried || p.shown ) ); } catch ( e ) {
        // every event still waiting is now a kept one (its answer resolves "not saved")
        for ( const x of this._pending ) x.tried = true;
        this._reason = String( e && e.name || e );
        break;
      }
      this._pending.shift();
      // the database holds this event id in another record or with other contents (D12, D17):
      // memory lets go of its own copy, and keeps the database's if it has read it already
      if ( r && r.left && r.left.length ) this._letGo( r.left, r.stands );
      if ( r && r.record ) this._cacheSet( r.record );
      // the fallback's memory starts empty, so it counts as new items the database may already
      // hold: remembered here, and judged against the database on the way back (_retryIdb)
      if ( this._fallback && r && r.newToday && p.upd && ! this._memNew.has( p.ev.part ) ) this._memNew.set( p.ev.part, p.upd );
      if ( r && r.newToday ) {
        // the database's count, plus the answers that memory already counts and that wait
        let nt = r.newToday;
        for ( const x of this._pending ) if ( x.upd ) nt = applyNewToday( nt, x.upd.day, x.upd.region );
        this._meta.set( 'new_today', nt );
      } else if ( r && p.upd ) {
        // the item's record had events by the time it was written (another tab, a loaded file;
        // or the event itself, from a file saved while it was kept): the database did not count
        // it, so memory, which counted it on that day, takes it back
        this._takeBack( p.upd );
      }
    }
    this._tell();
  }
  _takeBack( upd ) {
    const nt = this._meta.get( 'new_today' );
    if ( isPlain( nt ) && nt.day === upd.day && Number.isInteger( nt.count ) && nt.count > 0 ) this._meta.set( 'new_today', Object.assign( {}, nt, { count: nt.count - 1 } ) );
  }
  // memory lets go of its copies of these event ids that give way to the database's copy (D12:
  // the database holds them in another record or with other contents). stands: the database's
  // copy of each (its key); a copy equal to it, which memory may already have read, stays.
  _letGo( ids, stands ) {
    const left = new Set( ids );
    if ( ! left.size ) return;
    const goes = ( rid, x ) => left.has( x.e ) && ( ! stands || stands[ x.e ] === undefined || givesWay( stands[ x.e ], rid, x ) );
    for ( const [ id, rec ] of [ ...this._cache ] ) {
      if ( ! rec.events.some( ( x ) => goes( id, x ) ) ) continue;
      const rest = rec.events.filter( ( x ) => ! goes( id, x ) );
      if ( rest.length ) this._cache.set( id, settle( Object.assign( clone( rec ), { events: clone( rest ) } ), this._zone ) ); else this._cache.delete( id );
    }
  }
  // a failed operation: reopen once and try again. A closed store opens nothing again: close()
  // lets the database go for good, also when it comes while the reopen waits.
  async _retry( fn ) {
    try { return await fn(); } catch ( e ) {
      if ( this._closed || this._b.kind !== 'idb' || ( e && e.conflict ) ) throw e;
      this._b.close();
      await this._b.open();
      if ( this._closed ) { this._b.close(); throw e; }
      return await fn();
    }
  }
  async _retryIdb() {
    const b = this._closed ? null : this._idb();
    if ( ! b ) return;
    try {
      await b.open( this._retryMs );
      // close() came while the open waited: the connection is let go and nothing is written
      if ( this._closed ) { b.close(); return; }
      // what was kept in memory goes into the database first (a union: nothing there is lost)
      const mem = this._b;
      const got = await mem.load();
      const there = await b.load();
      const has = ( id ) => there.meta.find( ( m ) => m.id === id );
      const metaPut = [];
      // a database that never had this visit's device takes it, so the visit keeps one dev
      for ( const id of [ 'device', 'schema', 'persist' ] ) { const m = got.meta.find( ( x ) => x.id === id ); if ( m && ! has( id ) ) metaPut.push( m ); }
      // inside the merge's own transaction: the new-items count (the database's, plus the items
      // memory counted that the database holds no valid event of: one item answered here and
      // elsewhere counts once, D7), and a file loaded here was checked against memory only, so an
      // event of memory whose id the database holds in another record or with other contents is
      // left out, here and in memory (only a damaged or edited file can do that; the database's
      // copy stays, whoever's the other copy was, D12, D17)
      const r = await b.merge( got.items, this._zone, metaPut, false, { count: [ ...this._memNew ] } );
      this._letGo( r.left );
      // the database now holds what memory kept, so it is the backend from here on, even if
      // reading it back fails (memory still holds everything but the copies left out; a second
      // merge would add the new-items count again). The day's copy is made again, in the database.
      this._b = b;
      this._fallback = false;
      this._memNew = new Map();
      this._reason = null;
      this._snapDay = null;
      // close() came while the merge ran (it has written; the connection is let go)
      if ( this._closed ) { b.close(); return; }
      try { await this._adopt( b ); } catch ( e ) { /* read again at the next flush() */ }
      this._tell();
    } catch ( e ) {
      b.close();
    }
  }
  async _reload() {
    try {
      const got = await this._retry( () => this._b.load() );
      const old = this._cache;
      // one event id stands in one record (D12, D16, D17): a copy memory holds that gives way to
      // the database's copy is not joined in and not written back, an answer of hers included; a
      // waiting answer whose id the database already holds (an edited copy of her file, loaded
      // elsewhere) waits no longer. Memory is built again from the database taking each id once
      // (D19, readAll); the raw records are not changed.
      const known = storedKeys( got.items, this._zone );
      const gone = new Set();
      for ( const mine of old.values() ) for ( const x of mine.events ) if ( givesWay( known.get( x.e ), mine.id, x ) ) gone.add( x.e );
      for ( const p of this._pending.filter( ( y ) => gone.has( y.ev.e ) ) ) { this._pending.splice( this._pending.indexOf( p ), 1 ); if ( p.upd ) this._takeBack( p.upd ); }
      const kept = new Set( this._pending.map( ( p ) => p.ev.e ) );
      this._cache = new Map();
      for ( const x of readAll( got.items, this._zone ) ) this._cache.set( x.id, x );
      let ntThere = false;
      for ( const m of got.meta ) if ( isPlain( m ) && typeof m.id === 'string' ) { this._meta.set( m.id, m ); if ( m.id === 'new_today' ) ntThere = true; }
      // the database's count leaves out the answers still waiting, so they are counted again on
      // top of it; when it has no count, memory's own (which has them already) stays as it is
      if ( ntThere ) for ( const p of this._pending ) if ( p.upd ) this._meta.set( 'new_today', applyNewToday( this._meta.get( 'new_today' ), p.upd.day, p.upd.region ) );
      // memory is joined to what the database holds, never replaced by it: the kept events stay,
      // and events the database lost (its data cleared under an open page) are written back
      const back = [];
      for ( const mine0 of old.values() ) {
        const mine = gone.size ? Object.assign( {}, mine0, { events: mine0.events.filter( ( x ) => ! gone.has( x.e ) ) } ) : mine0;
        const r = mergeRecord( this._cache.get( mine.id ), mine, this._zone );
        if ( ! r.added ) continue;
        this._cache.set( r.record.id, r.record );
        // (the merge adds only what the database lacks; kept events are written by _drain, with their count)
        const written = mine.events.filter( ( x ) => ! kept.has( x.e ) );
        if ( written.length ) back.push( Object.assign( clone( mine ), { events: clone( written ) } ) );
      }
      for ( const r of this._cache.values() ) for ( const ev of r.events ) this._see( ev.hlc );
      // written back with the same check inside its own transaction (another tab may have put
      // one of these ids into another record since the read above)
      if ( back.length ) {
        try { this._letGo( ( await this._b.merge( back, this._zone, null, false, { count: [] } ) ).left ); } catch ( e ) { /* still in memory; tried again at the next flush() */ }
      }
    } catch ( e ) { /* the memory copy stays as it is */ }
  }
  // once a study day, before its first write: a copy of the whole items store (7.2). A copy that
  // fails costs nothing else.
  async _snap( t ) {
    const day = studyDay( t, this._zone );
    if ( this._snapDay === day ) return;
    try { await this._b.snapshot( day ); this._snapDay = day; } catch ( e ) { /* tried again at the next write */ }
  }
  snapshotDays() { return this._b.snapshotDays().catch( () => [] ); }

  // ---- the file

  // The progress file, made from memory at once (so it can be shared from the tap itself), with
  // the kept events included. { name, type, text }.
  exportFile() {
    const now = this._now();
    // an answer still waiting is now in a file: its write checks every record (see _drain)
    for ( const p of this._pending ) p.shown = true;
    const items = [ ...this._cache.values() ].map( clone ).sort( ( a, b ) => ( a.id < b.id ? - 1 : a.id > b.id ? 1 : 0 ) );
    // the last guard (D19): a file of hers never holds one event id twice, so it always loads
    const taken = new Set();
    for ( const r of items ) {
      const keep = r.events.filter( ( x ) => ! taken.has( x.e ) );
      for ( const x of keep ) taken.add( x.e );
      if ( keep.length !== r.events.length ) settle( Object.assign( r, { events: keep } ), this._zone );
    }
    const body = { format: FORMAT, v: FORMAT_V, exported: new Date( now ).toISOString(), dev: this.dev, items };
    const p = this._meta.get( 'persist' );
    if ( p ) body.persist = { asked: p.asked, answer: p.answer };
    return { name: fileName( now ), type: 'application/json', text: JSON.stringify( body ) };
  }

  // A loaded file: merged, never replacing. Resolves { ok, added, why }: ok false (and nothing
  // changed) for a file that is not a progress file of this app, or one holding an event id that
  // is stored here with other contents (why 'conflict'); added: the number of events new to this
  // store (0 for a file loaded twice: then nothing is written at all).
  loadText( text ) {
    const job = this._queue.then( async () => {
      const f = parseFile( text );
      if ( ! f.ok ) return { ok: false, added: 0, why: f.why };
      // memory first (it holds the answers still waiting); the database's own records are
      // checked again inside the write (another tab may have written)
      if ( clashes( f.file.items, this._cache.values() ) ) return { ok: false, added: 0, why: 'conflict' };
      // an answer still waiting here (a file saved while it was kept) is left to its own write,
      // which adds it with its new-items count; merged now, that write would find it there
      const waiting = new Set( this._pending.map( ( p ) => p.ev.e ) );
      const list = waiting.size ? f.file.items.map( ( rec ) => Object.assign( {}, rec, { events: rec.events.filter( ( x ) => ! waiting.has( x.e ) ) } ) ) : f.file.items;
      // in the fallback the file is checked against memory only; the database checks every event
      // of memory again on the way back (D12)
      try {
        const r = await this._retry( () => this._b.merge( list, this._zone, null, true ) );
        // _cacheSet joins memory's own copy in, so the kept events stay
        for ( const rec of r.records ) this._cacheSet( rec );
        if ( this._fallback && r.added > 0 ) this._held = true;
        // the clock takes in the file's stamps: a later answer here is stamped after them
        for ( const rec of f.file.items ) for ( const ev of rec.events ) this._see( ev.hlc );
        this._tell();
        return { ok: true, added: r.added, why: null };
      } catch ( e ) {
        return { ok: false, added: 0, why: e && e.conflict ? 'conflict' : 'write' };
      }
    } );
    this._queue = job.catch( () => {} );
    return job;
  }

  // ---- the keep request (7.2): asked once; the answer (or 'unsupported') is kept in meta and
  // travels in the file. storage: navigator.storage (or a stand-in). Resolves the answer.
  askPersist( storage ) {
    const job = this._queue.then( async () => {
      const had = this._meta.get( 'persist' );
      if ( had && had.answer ) return had.answer;
      let answer = 'unsupported';
      try {
        if ( storage && typeof storage.persist === 'function' ) answer = ( await storage.persist() ) ? 'granted' : 'denied';
      } catch ( e ) { answer = 'denied'; }
      const rec = { id: 'persist', asked: studyDay( this._now(), this._zone ), answer };
      this._meta.set( 'persist', rec );
      try { await this._retry( () => this._b.putMeta( rec ) ); } catch ( e ) { /* asked again next visit */ this._meta.delete( 'persist' ); }
      return answer;
    } );
    this._queue = job.catch( () => {} );
    return job;
  }

  // The database is let go, and the retries by itself stop for good (no timer, no listener).
  close() {
    this._closed = true;
    this._keepTrying();
    if ( this._b ) this._b.close();
  }

  // ---- trying again by itself (D21)

  // While something is kept unwritten (status().notSaved: a write that failed, or the fallback's
  // memory holding an event of this visit), the kept events are tried again every 30 s and when
  // the page is hidden (visibilitychange to hidden, pagehide), so that the line storage_none's
  // "keeps trying by itself" is true when she stops answering and leaves the page open. The
  // timer and the two listeners exist only while something is kept: they are set up when it
  // starts, and taken down as soon as nothing is kept, and at close(). One timer (a timeout set
  // again after each try, never an interval).
  _keepTrying() {
    const want = ! this._closed && this.status().notSaved;
    if ( want && this._timer === null ) {
      try { this._timer = this._setRetry( () => { this._timer = null; this._tryNow(); }, this._every ); } catch ( e ) { this._timer = null; }
    }
    if ( ! want && this._timer !== null ) {
      const id = this._timer;
      this._timer = null;
      try { this._clearRetry( id ); } catch ( e ) { /* gone */ }
    }
    if ( want !== !! this._hideOn ) this._listen( want );
  }
  // One try at a time: a try asked for while one runs (the timer, or the page hidden again) is
  // skipped. A try is a flush(): it waits its turn behind every other write, so it never writes
  // an event that another write is writing.
  _tryNow() {
    if ( this._closed || this._trying || ! this.status().notSaved ) { this._keepTrying(); return; }
    this._trying = true;
    const end = () => { this._trying = false; this._keepTrying(); };
    this.flush().then( end, end );
  }
  _listen( on ) {
    const doc = this._doc, win = this._win;
    if ( on ) {
      const f = ( ev ) => {
        let hidden = !! ev && ev.type === 'pagehide';
        if ( ! hidden ) { try { hidden = !! doc && doc.visibilityState === 'hidden'; } catch ( e ) { hidden = false; } }
        if ( hidden ) this._tryNow();
      };
      this._hideOn = f;
      try { if ( doc && doc.addEventListener ) doc.addEventListener( 'visibilitychange', f ); } catch ( e ) { /* no page */ }
      try { if ( win && win.addEventListener ) win.addEventListener( 'pagehide', f ); } catch ( e ) { /* no page */ }
      return;
    }
    const f = this._hideOn;
    this._hideOn = null;
    try { if ( doc && doc.removeEventListener ) doc.removeEventListener( 'visibilitychange', f ); } catch ( e ) { /* no page */ }
    try { if ( win && win.removeEventListener ) win.removeEventListener( 'pagehide', f ); } catch ( e ) { /* no page */ }
  }

  // ---- inside

  _stamp( t ) {
    if ( t > this._wall ) { this._wall = t; this._count = 0; } else this._count ++;
    // a state outside the bounds (a counter past 9 digits) starts again from the device's time
    if ( ! stampOf( this._wall + ':' + this._count + ':' + this.dev ) ) { this._wall = t; this._count = 0; }
    return this._wall + ':' + this._count + ':' + this.dev;
  }
  // the clock takes in a stamp read elsewhere, never one outside the bounds
  _see( h ) {
    const s = stampOf( h );
    if ( ! s ) return;
    const w = s.wall, n = s.n;
    if ( w > this._wall || ( w === this._wall && n > this._count ) ) { this._wall = w; this._count = n; }
  }
  _cacheAdd( ev ) {
    const r = applyAnswer( this._cache.get( itemKey( ev.part ) ), ev, this._zone );
    if ( r.added ) this._cache.set( r.record.id, r.record );
  }
  _cacheSet( rec ) {
    // the database's record, plus anything only memory has (kept events). An event id memory
    // already holds in another record is not taken in a second time (D19; the next flush reads
    // the database again by the rule of readAll). Its derived fields are set again from the
    // events it keeps, as readAll sets them.
    const mine = this._cache.get( rec.id );
    const elsewhere = new Set();
    for ( const [ id, x ] of this._cache ) if ( id !== rec.id ) for ( const e of x.events ) elsewhere.add( e.e );
    let r = settle( Object.assign( clone( rec ), { events: clone( rec.events.filter( ( e ) => ! elsewhere.has( e.e ) ) ) } ), this._zone );
    if ( mine ) r = mergeRecord( r, mine, this._zone ).record;
    this._cache.set( r.id, r );
  }
  _tell() {
    this._keepTrying();
    if ( this._onStatus ) { try { this._onStatus( this.status() ); } catch ( e ) { /* the page's problem */ } }
  }
}

