// Her notes on this device (STAGE3A-SPEC 4): typed notes, note pages and their strokes. Losing a
// note is the worst thing this file can do (N6), so:
//   - every write is ONE readwrite transaction that reads the record it changes inside the same
//     transaction and merges the change into it by the rules of 4.6; a newer record is never
//     overwritten by an older one, and a second tab's write is never lost;
//   - a write carries the change (a stroke, marks, a text with its base), never a record made
//     before the transaction: every try reads and merges again;
//   - a write that fails is tried once more at once on a reopened database; if that fails too, the
//     change is kept in memory (in order per record) and tried again at the next notes write,
//     every 30 s and when the page is hidden;
//   - a write that finds a stored record failing the checker first keeps its raw copy under
//     meta `notes_damaged:<id>:<stamp>`;
//   - nothing of hers is ever deleted: the only delete is the pruning of `pagesnaps` copies older
//     than the 7 newest days;
//   - store.js, review.js and questions.js are used, never changed; 1b's records are never
//     written (`note:` keys in `items` are ignored by every 1b path).
// The memory backend is the self-test's: then IndexedDB is never touched at all.
// Nothing here makes a network request (renames.json is fetched by the page and handed in).

import { stampOf, deviceHint, isStandalone, readFileText, parseFile, fileName } from './store.js';
import { compareHlc, studyDay } from './review.js';
import { packPage, unpackPage, unpackPoints, toB64, fromB64 } from './notes_pack.js';
import { parseRenames, mapId } from './content.js';
export { parseRenames, mapId };

export const DB_NAME = 'study';
export const NOTES_STORES = [ 'pages', 'blobs', 'pagesnaps' ];
// every store of the database and its key path (1b's three, then the notes stores)
const KEY_PATHS = { items: 'id', meta: 'id', snapshots: 'day', pages: 'id', blobs: 'id', pagesnaps: 'day' };
export const ALL_STORES = Object.keys( KEY_PATHS );
export const NOTES_V = 1;
export const OPEN_MS = 5000;
export const RETRY_MS = 2000;
export const WRITE_MS = 5000; // a write that has neither completed nor failed by then counts as failed (4.5)
export const KEEP_TRYING_MS = 30000;
export const DIAG_MS = 60000;
export const PAGESNAPS_KEPT = 7;
export const TEXT_MAX = 20000; // the box's maxlength (4.7); a stored text has no limit
export const PAGE_SOON = 5000;
export const PAGE_FULL = 6000;
export const SAMPLES_MAX = 20000;
export const BUILD_AT_OPEN_MAX = 30000; // Q41 (a)
export const LOAD_BATCH = 200;
export const CHANNEL = 'giaiphau-notes';
export const COUNTERS = [ 'lost_up', 'lost_down', 'cancel', 'tentative', 'palm', 'touch_at_pen', 'canvas_fail', 'retry', 'kept',
  'timeout', 'stuck', 'open_fail', 'upgrade_wait', 'space', 'file_clash', 'damaged', 'left_out', 'persist' ];
const BG_KINDS = [ 'view', 'plain', 'lined', 'grid', 'picture' ];
const SEC = /^[a-z0-9_]+$/;
const PAGE_ID = /^page:[0-9a-z][0-9a-z-]{0,99}$/;
const STAMP = /^(\d{1,15}):(\d{1,9}):(.+)$/;

const isPlain = ( v ) => !! v && typeof v === 'object' && ! Array.isArray( v ) && ! ( v instanceof Uint8Array );
const isInt = ( v ) => Number.isInteger( v );
// the notes module's stamp bound, below store.js's (2.5e14): a stamp at or above it is refused by
// the checker and not taken in by the clock, so the counter's carry always has room (R3)
export const WALL_MAX = 2.4e14;
const isStamp = ( h ) => { const s = stampOf( h ); return s !== null && s.wall < WALL_MAX; };
const cmp = ( a, b ) => compareHlc( a, b );
// a stamp or null against another: null is lower than any stamp
const cmpN = ( a, b ) => ( a === b ? 0 : a === null || a === undefined ? - 1 : b === null || b === undefined ? 1 : cmp( a, b ) );
const maxN = ( a, b ) => ( cmpN( a, b ) >= 0 ? a : b );

export function clone( v ) {
  if ( v instanceof Uint8Array ) return v.slice();
  if ( Array.isArray( v ) ) return v.map( clone );
  if ( v && typeof v === 'object' ) { const o = {}; for ( const k of Object.keys( v ) ) o[ k ] = clone( v[ k ] ); return o; }
  return v;
}
// a text that does not depend on the order of fields (Uint8Array as its bytes)
export function canon( v ) {
  const f = ( x ) => {
    if ( x instanceof Uint8Array ) return { u8: Array.from( x ) };
    if ( Array.isArray( x ) ) return x.map( f );
    if ( x && typeof x === 'object' ) { const o = {}; for ( const k of Object.keys( x ).sort() ) o[ k ] = f( x[ k ] ); return o; }
    return x;
  };
  return JSON.stringify( f( v ) );
}
const same = ( a, b ) => canon( a ) === canon( b );

// ---- stamps and hist (4.3)

export function writerOf( h ) { const m = typeof h === 'string' ? STAMP.exec( h ) : null; return m ? m[ 3 ] : null; }
export function deviceOf( h ) { const w = writerOf( h ); return w === null ? null : w.split( '.' )[ 0 ]; }
// s "is in" hist: hist[writer of s] exists and s is not above it
export function inHist( s, hist ) {
  const w = writerOf( s );
  return w !== null && isPlain( hist ) && typeof hist[ w ] === 'string' && cmp( s, hist[ w ] ) <= 0;
}
export function histAdd( hist, s ) {
  const h = Object.assign( {}, isPlain( hist ) ? hist : {} );
  const w = writerOf( s );
  if ( w !== null && ( typeof h[ w ] !== 'string' || cmp( s, h[ w ] ) > 0 ) ) h[ w ] = s;
  return h;
}
export function histUnion( a, b ) {
  let h = Object.assign( {}, isPlain( a ) ? a : {} );
  if ( isPlain( b ) ) for ( const k of Object.keys( b ) ) h = histAdd( h, b[ k ] );
  return h;
}

// ---- renames (4.6)

// parseRenames and mapId live in content.js (brief 06 B2: every reader of stored ids uses them)

// retired: a part id that, after renames, is in no tree. trees: arrays of the part ids of each
// section's tree, or null for a tree that could not be read (then nothing is retired); renamesOk
// false (renames.json could not be loaded): nothing is retired in this visit (4.6)
export function isRetired( partId, renames, trees, renamesOk ) {
  if ( ! renamesOk || ! Array.isArray( trees ) || trees.some( ( t ) => ! Array.isArray( t ) ) ) return false;
  const id = mapId( partId, renames );
  return ! trees.some( ( t ) => t.includes( id ) );
}

// ---- the checker (4.3a)

const okV = ( v ) => isInt( v ) && v >= 1;
const okName = ( n ) => isPlain( n ) && typeof n.vi === 'string' && typeof n.en === 'string';
const okSec = ( s ) => typeof s === 'string' && SEC.test( s );
export function pageIdOf( pageKey ) { return typeof pageKey === 'string' && PAGE_ID.test( pageKey ) ? pageKey.slice( 5 ) : null; }
export function strokeKey( pageKey, hlc ) { return 'stroke:' + pageIdOf( pageKey ) + ':' + hlc; }
// pass 6: a text box on a note page (tool 8, Chữ). A box record never changes: an edit or a move is
// a new box (prev: the stamp of the box it replaces) plus a del mark on the old one in the page's
// marks (the same marks as erased strokes); a delete is a del mark alone.
export function boxKey( pageKey, hlc ) { return 'box:' + pageIdOf( pageKey ) + ':' + hlc; }
export const BOX_DIM = 10000;
// brief 12 item 9: a picture on a note page is a box with pic: { id, ar } and no text: id names its
// JPEG (one 'pic' record in blobs, written once before the box and never changed; a move or a resize is a
// new box version with the same pic.id), ar its height over its width. An older version of the app
// takes such a box for an empty text box and shows nothing of it.
export const PIC_MAX_BYTES = 600000, PIC_MAX_PX = 2048, PIC_PER_PAGE = 3;
export function picKey( pageKey, hlc ) { return 'pic:' + pageIdOf( pageKey ) + ':' + hlc; }
export function okPicRef( p, pageKey ) {
  if ( ! isPlain( p ) || typeof p.id !== 'string' || pageIdOf( pageKey ) === null ) return false;
  const head = 'pic:' + pageIdOf( pageKey ) + ':';
  return p.id.indexOf( head ) === 0 && isStamp( p.id.slice( head.length ) ) && typeof p.ar === 'number' && isFinite( p.ar ) && p.ar >= 0.05 && p.ar <= 20;
}
export function checkPic( r ) {
  if ( ! isPlain( r ) || r.type !== 'pic' || ! okV( r.v ) || pageIdOf( r.page ) === null || ! isStamp( r.hlc ) || r.id !== picKey( r.page, r.hlc ) ) return false;
  if ( ! isInt( r.w ) || ! isInt( r.h ) || r.w < 1 || r.h < 1 || r.w > PIC_MAX_PX || r.h > PIC_MAX_PX ) return false;
  const j = r.jpeg;
  return j instanceof Uint8Array && j.length >= 4 && j.length <= PIC_MAX_BYTES && j[ 0 ] === 0xFF && j[ 1 ] === 0xD8;
}
// 2026-12-15 (his ask): a 3D picture keeps how it was drawn, so its view can be changed later on the
// page (js/pic_view.js): view: { v: 1, kind: 'part' | 'view', section, part, selected, hidden, apart,
// look, cam: { p, t, up, fov, aspect } } on its record (a picture made before has none: no change of
// view is offered). An older app keeps the field and does not read it.
const PIC_VIEW_MAX = 24000; // characters of its JSON
const arr3 = ( a ) => Array.isArray( a ) && a.length === 3 && a.every( ( x ) => typeof x === 'number' && isFinite( x ) );
export function okPicView( m ) {
  if ( ! isPlain( m ) || ( m.kind !== 'part' && m.kind !== 'view' ) || typeof m.section !== 'string' || ! isPlain( m.cam ) ) return false;
  const c = m.cam;
  if ( ! arr3( c.p ) || ! arr3( c.t ) || ! arr3( c.up ) || typeof c.fov !== 'number' || ! ( c.fov > 1 && c.fov < 170 ) ) return false;
  if ( m.hidden !== undefined && ! ( Array.isArray( m.hidden ) && m.hidden.every( ( x ) => typeof x === 'string' ) ) ) return false;
  try { return JSON.stringify( m ).length <= PIC_VIEW_MAX; } catch ( e ) { return false; }
}
// a picture in a save file: { id, page, hlc, w, h, b64, view? }
export function checkPicEntry( e ) {
  if ( ! isPlain( e ) || typeof e.b64 !== 'string' ) return null;
  const rec = { id: e.id, type: 'pic', v: 1, page: e.page, hlc: e.hlc, w: e.w, h: e.h, jpeg: fromB64( e.b64 ) };
  if ( okPicView( e.view ) ) rec.view = clone( e.view );
  return checkPic( rec ) ? rec : null;
}
// 2026-12-15 (his ask "create new pages from within the notes page"): the pages of a part in her
// order. A page made from inside a page goes right after it: its header's order is a number between
// the two pages' places (a page's place: its order, else the time it was made, in ms). Equal places:
// oldest first. A page not stored yet (no created) goes last unless it has an order.
export function pagePlace( h ) {
  if ( h && typeof h.order === 'number' && isFinite( h.order ) ) return h.order;
  const w = h && typeof h.created === 'string' ? Number( h.created.split( ':' )[ 0 ] ) : NaN;
  return isFinite( w ) ? w : Infinity;
}
// (the same as pageOrder, brief 48)
export function comparePages( a, b ) { return pageOrder( a, b ); }
const okAt = ( a ) => isPlain( a ) && isStamp( a.box ) && [ a.p, a.n ].every( ( v ) => Array.isArray( v ) && v.length === 3 && v.every( ( x ) => typeof x === 'number' && isFinite( x ) && Math.abs( x ) < 1e4 ) );
export function checkBox( b ) {
  if ( ! isPlain( b ) || b.type !== 'box' || ! okV( b.v ) || pageIdOf( b.page ) === null || ! isStamp( b.hlc ) ) return false;
  if ( b.id !== boxKey( b.page, b.hlc ) || ! ( b.prev === null || isStamp( b.prev ) ) ) return false;
  if ( b.pic !== undefined && ( ! okPicRef( b.pic, b.page ) || b.text !== '' ) ) return false;
  const num = ( x, lo ) => typeof x === 'number' && isFinite( x ) && x >= lo && x <= BOX_DIM;
  if ( ! num( b.x, 0 ) || ! num( b.y, 0 ) || ! num( b.w, 1 ) || typeof b.text !== 'string' ) return false;
  return isInt( b.colour ) && b.colour >= 0 && b.colour <= 255 && isInt( b.size ) && b.size >= 1 && b.size <= 255;
}
// the boxes shown on a page: every box unless its mark says del: true, oldest first. clash: two
// shown boxes replace the same box (two tabs or devices edited it at once: both texts are kept)
export function currentBoxes( boxes, marks ) {
  const cur = boxes.filter( ( b ) => ! ( marks && marks[ b.hlc ] && marks[ b.hlc ].del === true ) ).sort( ( a, b ) => cmp( a.hlc, b.hlc ) );
  const n = new Map();
  for ( const b of cur ) if ( b.prev ) n.set( b.prev, ( n.get( b.prev ) || 0 ) + 1 );
  return cur.map( ( b ) => Object.assign( clone( b ), { clash: !! b.prev && n.get( b.prev ) > 1 } ) );
}

export function checkNote( r ) {
  if ( ! isPlain( r ) || r.type !== 'note' || ! okV( r.v ) ) return false;
  if ( typeof r.part !== 'string' || ! r.part || r.id !== 'note:' + r.part ) return false;
  if ( ! okSec( r.sec ) || ! okName( r.name ) || typeof r.text !== 'string' || ! isStamp( r.hlc ) ) return false;
  if ( r.dk !== 'ipad' && r.dk !== 'laptop' ) return false;
  if ( ! isPlain( r.hist ) || ! Object.keys( r.hist ).every( ( k ) => isStamp( r.hist[ k ] ) ) ) return false;
  if ( ! Array.isArray( r.conflicts ) || ! r.conflicts.every( ( c ) => isPlain( c ) && isStamp( c.hlc ) && typeof c.text === 'string' &&
    [ false, 'keep', 'dismiss', 'old' ].includes( c.gone ) && ( c.gst === null || isStamp( c.gst ) ) ) ) return false;
  if ( ! Array.isArray( r.was ) || ! r.was.every( ( w ) => isPlain( w ) && isStamp( w.hlc ) && typeof w.text === 'string' ) ) return false;
  return true;
}
export function checkHeader( h ) {
  if ( ! isPlain( h ) || h.type !== 'page' || ! okV( h.v ) || pageIdOf( h.id ) === null ) return false;
  if ( typeof h.part !== 'string' || ! h.part || ! okSec( h.sec ) || ! okName( h.name ) ) return false;
  if ( ! isStamp( h.created ) || ! isStamp( h.last ) ) return false;
  if ( ! isPlain( h.bg ) || typeof h.bg.kind !== 'string' || ( h.v === 1 && ! BG_KINDS.includes( h.bg.kind ) ) ) return false;
  if ( h.bg.view !== undefined && h.bg.view !== null && isPlain( h.bg.view ) && h.bg.view.section !== undefined && ! okSec( h.bg.view.section ) ) return false;
  const dim = ( x ) => typeof x === 'number' && x >= 1 && x <= 10000;
  if ( ! isPlain( h.sheet ) || ! dim( h.sheet.w ) || ! dim( h.sheet.h ) ) return false;
  if ( typeof h.deleted !== 'boolean' || ! Array.isArray( h.tags ) || ! h.tags.every( ( t ) => typeof t === 'string' ) ) return false;
  if ( ! isPlain( h.st ) || ! Object.keys( h.st ).every( ( k ) => h.st[ k ] === null || isStamp( h.st[ k ] ) ) ) return false;
  if ( ! isPlain( h.marks ) || ! Object.keys( h.marks ).every( ( k ) => isStamp( k ) && isPlain( h.marks[ k ] ) &&
    typeof h.marks[ k ].del === 'boolean' && isStamp( h.marks[ k ].hlc ) ) ) return false;
  return true;
}
export function checkStroke( s ) {
  if ( ! isPlain( s ) || s.type !== 'stroke' || ! okV( s.v ) || pageIdOf( s.page ) === null || ! isStamp( s.hlc ) ) return false;
  if ( s.id !== strokeKey( s.page, s.hlc ) ) return false;
  if ( s.tool !== 0 && s.tool !== 1 ) return false;
  const byte = ( x ) => isInt( x ) && x >= 0 && x <= 255;
  if ( ! byte( s.colour ) || ! byte( s.width ) || ! isInt( s.smooth ) || s.smooth < 1 || typeof s.press !== 'boolean' ) return false;
  if ( ! isInt( s.n ) || s.n < 1 ) return false;
  return unpackPoints( s.pts, s.n ) !== null;
}
export function checkDiag( d ) {
  if ( ! isPlain( d ) || ! okV( d.v ) || typeof d.dev !== 'string' || ! d.dev || d.id !== 'diag:' + d.dev || ! isPlain( d.c ) ) return false;
  return Object.keys( d.c ).every( ( k ) => isInt( d.c[ k ] ) && d.c[ k ] >= 0 );
}
export function checkThumbEntry( t ) {
  if ( ! isPlain( t ) || pageIdOf( t.page ) === null || ! isStamp( t.made ) ) return false;
  const b = fromB64( t.b64 );
  return !! b && b.length >= 2 && b[ 0 ] === 0xFF && b[ 1 ] === 0xD8;
}

// The notes part of a file (4.8): { ok: true } or { ok: false, why: 'newer' | 'bad' }. Also
// returns the unpacked ink ({ page, strokes }) so a load does not unpack twice.
export function checkNotesPart( n ) {
  const bad = { ok: false, why: 'bad' };
  if ( ! isPlain( n ) ) return bad;
  if ( isInt( n.v ) && n.v > NOTES_V ) return { ok: false, why: 'newer' };
  if ( n.v !== NOTES_V ) return bad;
  for ( const k of [ 'texts', 'pages', 'ink', 'thumbs', 'diag' ] ) if ( ! Array.isArray( n[ k ] ) ) return bad;
  const ids = new Set();
  for ( const r of n.texts ) { if ( ! checkNote( r ) || ids.has( r.id ) ) return bad; ids.add( r.id ); }
  for ( const h of n.pages ) { if ( ! checkHeader( h ) || ids.has( h.id ) ) return bad; ids.add( h.id ); }
  const inkPages = new Set(), ink = [];
  for ( const e of n.ink ) {
    if ( ! isPlain( e ) || pageIdOf( e.page ) === null || inkPages.has( e.page ) ) return bad;
    inkPages.add( e.page );
    const bytes = fromB64( e.b64 );
    const strokes = bytes ? unpackPage( bytes, e.page ) : null;
    if ( ! strokes || ! strokes.every( checkStroke ) ) return bad;
    ink.push( { page: e.page, strokes } );
  }
  const thumbPages = new Set();
  for ( const t of n.thumbs ) { if ( ! checkThumbEntry( t ) || thumbPages.has( t.page ) ) return bad; thumbPages.add( t.page ); }
  for ( const d of n.diag ) if ( ! checkDiag( d ) ) return bad;
  // pass 6: boxes (absent in older files: none)
  const boxes = n.boxes === undefined ? [] : n.boxes;
  if ( ! Array.isArray( boxes ) ) return bad;
  const boxIds = new Set();
  for ( const b of boxes ) { if ( ! checkBox( b ) || boxIds.has( b.id ) ) return bad; boxIds.add( b.id ); }
  // brief 12 item 9: pictures (absent in older files: none)
  const picList = n.pics === undefined ? [] : n.pics;
  if ( ! Array.isArray( picList ) ) return bad;
  const pics = [], picIds = new Set();
  for ( const e of picList ) { const r = checkPicEntry( e ); if ( ! r || picIds.has( r.id ) ) return bad; picIds.add( r.id ); pics.push( r ); }
  return { ok: true, ink, boxes, pics };
}

// ---- merges (4.6), pure

// Local L and incoming R, both typed notes of one id (or of ids that map to one). Returns
// { record, changed, fresh } (fresh: a new note or a new version shown, or a new other version).
export function mergeNote( L, R ) {
  if ( ! R || ! checkNote( R ) ) return { record: L ? clone( L ) : null, changed: false, fresh: false };
  if ( ! L || ! checkNote( L ) ) return { record: clone( R ), changed: true, fresh: true };
  let showR;
  const addConf = [], addWas = [];
  if ( R.hlc === L.hlc ) {
    showR = false;
    if ( R.text !== L.text ) addWas.push( { hlc: R.hlc, dk: R.dk, text: R.text } );
  } else if ( inHist( R.hlc, L.hist ) ) showR = false;
  else if ( inHist( L.hlc, R.hist ) ) showR = true;
  else {
    showR = cmp( R.hlc, L.hlc ) > 0;
    const lose = showR ? L : R;
    if ( lose.text !== ( showR ? R : L ).text ) addConf.push( { hlc: lose.hlc, dk: lose.dk, text: lose.text, gone: false, gst: null } );
  }
  const S = showR ? R : L, O = showR ? L : R;
  const out = Object.assign( clone( O ), clone( S ) );
  out.text = S.text; out.hlc = S.hlc; out.dk = S.dk;
  const hi = cmp( R.hlc, L.hlc ) > 0 ? R : L;
  out.name = clone( hi.name ); out.sec = hi.sec;
  out.hist = histUnion( L.hist, R.hist );
  // conflicts: the union by hlc, for one hlc the entry with the higher gst
  const conf = new Map();
  // the shown side's own live entries (both sides' when they are the same version, rule 1)
  const ownLive = new Set( ( R.hlc === L.hlc ? [ ...S.conflicts, ...O.conflicts ] : S.conflicts ).filter( ( c ) => c.gone === false ).map( ( c ) => c.hlc ) );
  for ( const c of [ ...S.conflicts, ...O.conflicts, ...addConf ] ) {
    const had = conf.get( c.hlc );
    if ( ! had || cmpN( c.gst, had.gst ) > 0 ) conf.set( c.hlc, clone( c ) );
  }
  // was: the union by hlc and text (two edited files can each bring a text under one stamp)
  const was = new Map();
  for ( const w of [ ...L.was, ...R.was, ...addWas ] ) { const k = w.hlc + '|' + w.text; if ( ! was.has( k ) ) was.set( k, clone( w ) ); }
  out.was = [ ...was.values() ].sort( ( a, b ) => cmp( b.hlc, a.hlc ) || ( a.text < b.text ? - 1 : a.text > b.text ? 1 : 0 ) );
  // an earlier draft of the shown text: hidden as 'old', and only when its exact text can still be
  // reached in this record (inside the shown text, or a text of was): never a hidden text (lead,
  // pass 3; an extra block is acceptable)
  for ( const c of conf.values() ) {
    if ( c.gone === false && c.hlc !== S.hlc && inHist( c.hlc, S.hist ) && ! ownLive.has( c.hlc ) && textElsewhere( out, c ) ) { c.gone = 'old'; c.gst = S.hlc; }
  }
  out.conflicts = [ ...conf.values() ].sort( ( a, b ) => cmp( b.hlc, a.hlc ) );
  const changed = ! same( out, L );
  const visible = ( r ) => r.conflicts.filter( ( c ) => liveBlock( r, c ) ).map( ( c ) => c.hlc ).sort().join( ',' );
  const fresh = changed && ( out.hlc !== L.hlc || visible( out ) !== visible( L ) );
  return { record: out, changed, fresh };
}

// the largest stamp of a header's changeable fields (st stamps and marks)
function headerTop( h ) {
  let top = null;
  for ( const k of Object.keys( h.st || {} ) ) top = maxN( top, h.st[ k ] );
  for ( const k of Object.keys( h.marks || {} ) ) top = maxN( top, h.marks[ k ].hlc );
  return top;
}
// Page headers: per field by its st stamp, marks per stroke by hlc, last by max; created, part,
// sec, bg, sheet never change (the local copy stands: clash). Returns { record, changed, clash }.
export function mergeHeader( L, R ) {
  if ( ! R || ! checkHeader( R ) ) return { record: L ? clone( L ) : null, changed: false, clash: false };
  if ( ! L || ! checkHeader( L ) ) return { record: clone( R ), changed: true, clash: false };
  const out = Object.assign( clone( R ), clone( L ) );
  let clash = false;
  for ( const k of [ 'created', 'part', 'sec', 'bg', 'sheet' ] ) if ( ! same( L[ k ], R[ k ] ) ) clash = true;
  out.st = Object.assign( {}, clone( R.st ), clone( L.st ) );
  for ( const f of new Set( [ 'title', 'order', 'tags', 'deleted', ...Object.keys( L.st ), ...Object.keys( R.st ) ] ) ) {
    const a = L.st[ f ] === undefined ? null : L.st[ f ], b = R.st[ f ] === undefined ? null : R.st[ f ];
    if ( cmpN( b, a ) > 0 ) { out[ f ] = clone( R[ f ] ); out.st[ f ] = b; }
  }
  out.marks = clone( L.marks );
  for ( const k of Object.keys( R.marks ) ) if ( ! out.marks[ k ] || cmp( R.marks[ k ].hlc, out.marks[ k ].hlc ) > 0 ) out.marks[ k ] = clone( R.marks[ k ] );
  out.last = cmp( R.last, L.last ) > 0 ? R.last : L.last;
  out.name = cmpN( headerTop( R ), headerTop( L ) ) > 0 ? clone( R.name ) : clone( L.name );
  return { record: out, changed: ! same( out, L ), clash };
}
// shown as deleted: deleted true AND st.deleted above every other st stamp, every mark and last
// brief 48: a part's pages in page order (the order they were made, a page not stored yet last);
// every list and view of her pages uses it, never the date of a change
// 2026-12-15 (brief 46, merged): a page made from inside another has an order (pagePlace), which
// puts it right after that page; every other page's place is the time it was made
export const BOOKMARK = '@bookmark'; // the tag of a starred page (2026-12-16)
export function pageOrder( a, b ) {
  const x = pagePlace( a ), y = pagePlace( b );
  if ( x !== y ) return x < y ? - 1 : 1;
  const ca = a && a.created, cb = b && b.created;
  if ( ! ca !== ! cb ) return ca ? - 1 : 1;
  return ( ca ? cmp( ca, cb ) : 0 ) || ( a.id < b.id ? - 1 : a.id > b.id ? 1 : 0 );
}
export function shownDeleted( h ) {
  if ( ! isPlain( h ) || h.deleted !== true || ! h.st || ! isStamp( h.st.deleted ) ) return false;
  const d = h.st.deleted;
  for ( const k of Object.keys( h.st ) ) if ( k !== 'deleted' && h.st[ k ] !== null && cmp( d, h.st[ k ] ) <= 0 ) return false;
  for ( const k of Object.keys( h.marks || {} ) ) if ( cmp( d, h.marks[ k ].hlc ) <= 0 ) return false;
  return ! ( h.last && cmp( d, h.last ) <= 0 );
}
// the strokes shown on a page: every stroke unless its mark says del: true
export function shownStrokes( strokes, marks ) {
  return strokes.filter( ( s ) => ! ( marks && marks[ s.hlc ] && marks[ s.hlc ].del === true ) );
}

// a text that can be reached in the note: shown, a block, or in the deleted list (pass 5)
function reachable( r, t ) { return [ r.text, ...otherBlocks( r ).map( ( c ) => c.text ), ...deletedList( r ).map( ( x ) => x.text ) ].includes( t ); }
// the other-version blocks under the box (2.3): entries with gone false that are not the shown
// text, newest first
export function otherBlocks( rec ) {
  if ( ! checkNote( rec ) ) return [];
  return rec.conflicts.filter( ( c ) => liveBlock( rec, c ) ).sort( ( a, b ) => cmp( b.hlc, a.hlc ) ).map( clone );
}
// a block under the box: gone false, and not the shown text itself (rule 1 can keep another text
// under the shown stamp: that one is a block)
// (an entry marked 'old' whose text can no longer be reached elsewhere shows as a block again)
function liveBlock( rec, c ) { return ( c.gone === false || ( c.gone === 'old' && ! textElsewhere( rec, c ) ) ) && ! ( c.hlc === rec.hlc && c.text === rec.text ); }
// the blocks and earlier texts of the note the box showed, added to a record being written: per
// hlc the entry with the higher gst (as the merge), was by hlc and text
function carryView( rec, v ) {
  for ( const c of v.conflicts ) {
    if ( c.hlc === rec.hlc ) continue;
    const i = rec.conflicts.findIndex( ( x ) => x.hlc === c.hlc );
    if ( i < 0 ) rec.conflicts.push( clone( c ) ); else if ( cmpN( c.gst, rec.conflicts[ i ].gst ) > 0 ) rec.conflicts[ i ] = clone( c );
  }
  for ( const w of v.was ) if ( ! rec.was.some( ( x ) => x.hlc === w.hlc && x.text === w.text ) ) rec.was.push( clone( w ) );
  rec.conflicts.sort( ( a, b ) => cmp( b.hlc, a.hlc ) );
  rec.was.sort( ( a, b ) => cmp( b.hlc, a.hlc ) || ( a.text < b.text ? - 1 : a.text > b.text ? 1 : 0 ) );
}
// the entry's exact text is inside the shown text or is a text of was (listed in the deleted list)
function textElsewhere( rec, c ) { return rec.text.indexOf( c.text ) >= 0 || rec.was.some( ( w ) => w.text === c.text ); }
// the deleted list of a part (2.2, 2.3): dismissed other versions, and each earlier text of `was`
// while no conflicts entry holds the same version (so a text is never listed twice). An entry
// marked 'old' (an earlier draft, hidden) counts as absent, so an emptied text stays listed; a
// text of `was` under the shown stamp (rule 1) is listed unless it is the shown text.
export function deletedList( rec ) {
  if ( ! checkNote( rec ) ) return [];
  const out = rec.conflicts.filter( ( c ) => c.gone === 'dismiss' ).map( ( c ) => ( { kind: 'other', hlc: c.hlc, dk: c.dk, text: c.text } ) );
  const vk = ( h, t ) => h + '|' + t;
  const has = new Set( rec.conflicts.filter( ( c ) => c.gone !== 'old' || liveBlock( rec, c ) ).map( ( c ) => vk( c.hlc, c.text ) ) );
  for ( const w of rec.was ) if ( ! has.has( vk( w.hlc, w.text ) ) && ! ( w.hlc === rec.hlc && w.text === rec.text ) ) out.push( { kind: 'was', hlc: w.hlc, dk: w.dk, text: w.text } );
  return out.sort( ( a, b ) => cmp( b.hlc, a.hlc ) );
}

// how many characters of `before` a change to `after` removes (common start and end kept)
export function removedChars( before, after ) {
  let a = 0;
  const n = Math.min( before.length, after.length );
  while ( a < n && before[ a ] === after[ a ] ) a ++;
  let b = 0;
  while ( b < n - a && before[ before.length - 1 - b ] === after[ after.length - 1 - b ] ) b ++;
  return before.length - a - b;
}
// Q40: a write that empties the text, or removes more than half of it and more than 200 characters
export function keepsWas( before, after ) {
  if ( typeof before !== 'string' || before === '' ) return false;
  if ( after === '' ) return true;
  const r = removedChars( before, after );
  return r > before.length / 2 && r > 200;
}

// ---- backends: one transaction runner each, with the same small accessor

// accessor A: get(store, key, cb), range(store, prefix, cb), keys(store, cb), count(store, prefix, cb),
// put(store, value), del(store, key), done(value). Every callback runs inside the transaction.
export function memoryBackend() {
  const data = {};
  for ( const s of ALL_STORES ) data[ s ] = new Map();
  const b = {
    kind: 'memory', data, faults: { fail: 0, err: null },
    open() { return Promise.resolve( { made: false } ); },
    close() {},
    isOpen() { return true; },
    run( names, mode, fn ) {
      try {
        for ( const s of names ) if ( ! data[ s ] ) throw new Error( 'no store ' + s );
        if ( b.faults.fail > 0 ) { b.faults.fail --; const e = new Error( 'memory fault' ); e.name = b.faults.err || 'Error'; throw e; }
        const staged = new Map(); // 'store\nkey' -> value or DEL
        const DEL = {};
        let value;
        const cur = ( s ) => {
          const m = new Map( data[ s ] );
          for ( const [ k, v ] of staged ) { const i = k.indexOf( '\n' ); if ( k.slice( 0, i ) === s ) { const key = k.slice( i + 1 ); if ( v === DEL ) m.delete( key ); else m.set( key, v ); } }
          return m;
        };
        const sorted = ( m, prefix ) => [ ...m.keys() ].filter( ( k ) => prefix === null || ( k >= prefix && k <= prefix + '￿' ) ).sort();
        const A = {
          get( s, k, cb ) { const m = cur( s ); cb( m.has( k ) ? clone( m.get( k ) ) : undefined ); },
          range( s, prefix, cb ) { const m = cur( s ); cb( sorted( m, prefix ).map( ( k ) => clone( m.get( k ) ) ) ); },
          keys( s, cb ) { cb( sorted( cur( s ), null ) ); },
          count( s, prefix, cb ) { cb( sorted( cur( s ), prefix ).length ); },
          put( s, v ) { if ( mode !== 'readwrite' ) throw new Error( 'readonly' ); staged.set( s + '\n' + v[ KEY_PATHS[ s ] ], clone( v ) ); },
          del( s, k ) { if ( mode !== 'readwrite' ) throw new Error( 'readonly' ); staged.set( s + '\n' + k, DEL ); },
          done( v ) { value = v; },
        };
        fn( A );
        for ( const [ k, v ] of staged ) { const i = k.indexOf( '\n' ); const s = k.slice( 0, i ), key = k.slice( i + 1 ); if ( v === DEL ) data[ s ].delete( key ); else data[ s ].set( key, v ); }
        return Promise.resolve( value );
      } catch ( e ) { return Promise.reject( e ); }
    },
  };
  return b;
}

// IndexedDB, opened without a version; a missing store (normally the notes stores, on a database
// 1b made at version 1) is added by one version step that creates only what is missing.
export function idbBackend( factory, opts ) {
  const o = opts || {};
  const name = o.name || DB_NAME;
  const setT = o.setTimer, clearT = o.clearTimer;
  const KR = o.IDBKeyRange || globalThis.IDBKeyRange;
  const b = { kind: 'idb', db: null, name, lost: false };
  const openOnce = ( version, ms, upgrade ) => new Promise( ( resolve, reject ) => {
    let done = false, timer = null, req;
    const finish = ( fn, v ) => { if ( done ) return false; done = true; if ( timer !== null ) clearT( timer ); fn( v ); return true; };
    try { req = version ? factory.open( name, version ) : factory.open( name ); } catch ( e ) { reject( e ); return; }
    timer = setT( () => { const e = new Error( 'open timed out' ); e.name = 'TimeoutError'; e.upgrade = !! version; finish( reject, e ); }, ms );
    req.onupgradeneeded = () => { try { upgrade( req.result ); } catch ( e ) { try { req.transaction.abort(); } catch ( x ) { /* over */ } } };
    // an answer after the wait has ended is closed at once, so it never holds up another tab
    req.onsuccess = () => { const db = req.result; if ( ! finish( resolve, db ) ) { try { db.close(); } catch ( x ) { /* closed */ } } };
    req.onerror = () => finish( reject, req.error || new Error( 'open failed' ) );
    req.onblocked = () => { /* an old tab holds the database: the timer still runs */ };
  } );
  const watch = ( db ) => {
    db.onversionchange = () => { try { db.close(); } catch ( x ) { /* closed */ } if ( b.db === db ) { b.db = null; if ( b.onClosed ) b.onClosed(); } };
    // closed by the browser (its data cleared): the next open finds out what is left
    db.onclose = () => { if ( b.db === db ) { b.db = null; b.lost = true; } };
    return db;
  };
  b.isOpen = () => !! b.db;
  // resolves { made }: made true when notes stores had to be created (the database was new or
  // lost them: what memory holds is written back by the module)
  // b.fresh: an upgrade created notes stores, also one whose open was given up after its wait
  // (the stores exist then, empty): the next open that answers reports made (RT2 seed 6093)
  const taken = () => { const m = !! b.fresh; b.fresh = false; return m; };
  b.open = ( ms ) => {
    if ( b.db ) return Promise.resolve( { made: false } );
    return openOnce( 0, ms, ( db ) => { for ( const s of ALL_STORES ) if ( ! db.objectStoreNames.contains( s ) ) { db.createObjectStore( s, { keyPath: KEY_PATHS[ s ] } ); if ( NOTES_STORES.includes( s ) ) b.fresh = true; } } ).then( ( db ) => {
      if ( ALL_STORES.every( ( s ) => db.objectStoreNames.contains( s ) ) ) { b.db = watch( db ); return { made: taken() }; }
      const missing = ALL_STORES.filter( ( s ) => ! db.objectStoreNames.contains( s ) );
      const v = db.version + 1;
      db.close();
      return openOnce( v, ms, ( db2 ) => { for ( const s of missing ) if ( ! db2.objectStoreNames.contains( s ) ) { db2.createObjectStore( s, { keyPath: KEY_PATHS[ s ] } ); if ( NOTES_STORES.includes( s ) ) b.fresh = true; } } )
        .then( ( db2 ) => { b.db = watch( db2 ); return { made: taken() }; } );
    } );
  };
  b.close = () => { if ( b.db ) { try { b.db.close(); } catch ( x ) { /* closed */ } b.db = null; } };
  b.run = ( names, mode, fn ) => new Promise( ( resolve, reject ) => {
    let tx, value, err = null, settled = false;
    const fail = ( e ) => { if ( settled ) return; settled = true; reject( e ); };
    if ( ! b.db ) { const e = new Error( 'database closed' ); e.name = 'ClosedError'; fail( e ); return; }
    try { tx = mode === 'readwrite' ? b.db.transaction( names, mode, { durability: 'strict' } ) : b.db.transaction( names, mode ); } catch ( e ) { fail( e ); return; }
    const abort = ( e ) => { if ( ! err ) err = e; try { tx.abort(); } catch ( x ) { /* over */ } };
    tx.oncomplete = () => { if ( settled ) return; settled = true; resolve( value ); };
    tx.onabort = () => fail( err || tx.error || new Error( 'transaction aborted' ) );
    tx.onerror = ( ev ) => { if ( ! err ) err = ( ev && ev.target && ev.target.error ) || tx.error || null; };
    const step = ( f ) => function () { try { f.apply( this, arguments ); } catch ( e ) { abort( e ); } };
    const pre = ( p ) => KR.bound( p, p + '￿' );
    const A = {
      get( s, k, cb ) { const r = tx.objectStore( s ).get( k ); r.onsuccess = step( () => cb( r.result ) ); },
      range( s, prefix, cb ) { const r = prefix === null ? tx.objectStore( s ).getAll() : tx.objectStore( s ).getAll( pre( prefix ) ); r.onsuccess = step( () => cb( r.result || [] ) ); },
      keys( s, cb ) { const r = tx.objectStore( s ).getAllKeys(); r.onsuccess = step( () => cb( ( r.result || [] ).map( String ) ) ); },
      count( s, prefix, cb ) { const r = prefix === null ? tx.objectStore( s ).count() : tx.objectStore( s ).count( pre( prefix ) ); r.onsuccess = step( () => cb( r.result ) ); },
      put( s, v ) { tx.objectStore( s ).put( v ); },
      del( s, k ) { tx.objectStore( s ).delete( k ); },
      done( v ) { value = v; },
    };
    try { fn( A ); } catch ( e ) { abort( e ); }
  } );
  return b;
}

// ---- small edges

function randomId( n, random ) {
  let s = '';
  for ( let i = 0; i < n; i ++ ) s += Math.min( 35, Math.floor( random() * 36 ) ).toString( 36 );
  return s;
}
function defaultRandom() {
  try {
    const c = globalThis.crypto;
    if ( c && c.getRandomValues ) return () => { const a = new Uint32Array( 1 ); c.getRandomValues( a ); return a[ 0 ] / 4294967296; };
  } catch ( e ) { /* none */ }
  return Math.random;
}
const errName = ( e ) => String( e && e.name || e );
const NOTE_KINDS = [ 'text', 'keep', 'dismiss', 'restore' ];
// the journal's localStorage keys: this prefix, the database name, '|', the note id (the site's
// other pages share localStorage); an entry over JOURNAL_MAX characters is not written
export const JOURNAL_PREFIX = 'anatomy-app.notes-journal.v1|';
export const JOURNAL_MAX = 262144;
// pass 5: every open tab keeps a lease (its writer's last beat); an entry of a tab whose lease is
// live is never replayed by another tab
export const LEASE_PREFIX = 'anatomy-app.notes-lease.v1|';
export const LEASE_MS = 20000;
export const BEAT_MS = 5000;
// after the current task (the page's other listeners of the same event run first)
function later( fn ) {
  try { if ( typeof globalThis.MessageChannel === 'function' ) { const ch = new globalThis.MessageChannel(); ch.port1.onmessage = () => { ch.port1.close(); fn(); }; ch.port2.postMessage( 0 ); return; } } catch ( e ) { /* below */ }
  setTimeout( fn, 0 );
}
// the fields a page or the box gives, made into what the checker takes (K10): a name with both
// strings (one filled from the other, or from fb), a section, a background, a sheet
function normName( n, fb ) {
  const pick = ( k ) => ( isPlain( n ) && typeof n[ k ] === 'string' ? n[ k ] : isPlain( fb ) && typeof fb[ k ] === 'string' ? fb[ k ] : null );
  let vi = pick( 'vi' ), en = pick( 'en' );
  if ( vi === null ) vi = en === null ? '' : en;
  if ( en === null ) en = vi;
  return { vi, en };
}
function normSec( s, fb ) { return okSec( s ) ? s : okSec( fb ) ? fb : 'unknown'; }
function normBg( bg, sec ) {
  if ( ! isPlain( bg ) || typeof bg.kind !== 'string' || ! BG_KINDS.includes( bg.kind ) ) return { kind: 'plain' };
  const out = clone( bg );
  if ( isPlain( out.view ) && out.view.section !== undefined && ! okSec( out.view.section ) ) out.view.section = normSec( sec, null );
  return out;
}
function normSheet( sh ) {
  const dim = ( x ) => typeof x === 'number' && x >= 1 && x <= 10000;
  return isPlain( sh ) && dim( sh.w ) && dim( sh.h ) ? clone( sh ) : { w: 810, h: 1146 };
}
const isQuota = ( e ) => errName( e ) === 'QuotaExceededError';
const isClosedErr = ( e ) => [ 'ClosedError', 'InvalidStateError', 'TimeoutError', 'AbortError', 'UnknownError' ].includes( errName( e ) );
const pad = ( n ) => String( n ).padStart( 2, '0' );
// Q9: the 3a file name, time added
export function notesFileName( now ) {
  const d = new Date( now );
  return 'tien-do-' + d.getFullYear() + '-' + pad( d.getMonth() + 1 ) + '-' + pad( d.getDate() ) + '-' + pad( d.getHours() ) + pad( d.getMinutes() ) + '.json';
}

// ---- the module

// opts: the option names of store.js's openStore (backend, indexedDB, name, now, random, zone,
// setTimer, clearTimer, openMs, retryMs, retryEvery, document, window), plus store (the 1b store),
// renames (the table of renames.json, or null when it could not be loaded), writeMs, storage
// (navigator.storage), navigator, BroadcastChannel (the constructor, or null), channel,
// onCommit(kind, id) (the test hook of 4.5).
export async function openNotes( opts ) {
  const n = new Notes( opts || {} );
  await n._start();
  return n;
}

export class Notes {
  constructor( o ) {
    this._o = o;
    this._now = o.now || ( () => Date.now() );
    this._random = o.random || defaultRandom();
    this._zone = o.zone || null;
    this._setT = o.setTimer || ( ( fn, ms ) => setTimeout( fn, ms ) );
    this._clearT = o.clearTimer || ( ( id ) => clearTimeout( id ) );
    this._openMs = isInt( o.openMs ) ? o.openMs : OPEN_MS;
    this._retryMs = isInt( o.retryMs ) ? o.retryMs : RETRY_MS;
    this._writeMs = isInt( o.writeMs ) ? o.writeMs : WRITE_MS;
    this._every = isInt( o.retryEvery ) && o.retryEvery > 0 ? o.retryEvery : KEEP_TRYING_MS;
    this._store = o.store || null;
    this._renamesOk = o.renames !== null && o.renames !== undefined && isPlain( o.renames );
    this._renames = this._renamesOk ? o.renames : {};
    this._want = o.backend === 'memory' ? 'memory' : 'idb';
    this._b = null;
    this._idbB = null;
    this._fallback = false;
    this._held = false;
    this._unreadable = false;
    this._spaceLow = false;
    this._closed = false;
    this._wall = 0; this._count = 0;
    const dev = this._store && typeof this._store.dev === 'string' ? this._store.dev : ( typeof o.dev === 'string' ? o.dev : randomId( 8, this._random ) );
    this.dev = dev;
    this.writer = dev + '.' + randomId( 4, this._random );
    this._dk = deviceHint( o.navigator || globalThis.navigator ) === 'home_screen' ? 'ipad' : 'laptop';
    // what memory holds (read at the start of the visit and kept up to date; 4.9)
    this._notes = new Map(); // 'note:x' -> record
    this._headers = new Map(); // 'page:x' -> header
    this._fixed = new Map(); // 'page:x' -> the page's fixed fields, as the page in memory has them
    this._strokes = new Map(); // 'page:x' -> Map( stroke id -> stroke ), pages opened or written this visit
    this._boxes = new Map(); // 'page:x' -> Map( box id -> box ), as _strokes (pass 6)
    this._pics = new Map(); // picture id -> its record, the pictures written or read this visit (brief 12 item 9)
    this._device = null;
    this._diag = { id: 'diag:' + dev, v: 1, dev, since: null, c: {} };
    this._diagDirty = false;
    this._diagTimer = null;
    this._beatTimer = null;
    this._q = new Map(); // record key -> { list: [ change ], running }
    this._rebase = new Map(); // 'note:x' -> Map( base -> { hlc, hist } ): a write that started from a base this tab already wrote over
    this._timer = null;
    this._trying = false;
    this._hideOn = null;
    this._snapDay = null;
    this._persistAsked = false;
    this._fns = [];
    this._built = null;
    this._bc = null;
    this._doc = 'document' in o ? o.document : globalThis.document;
    this._win = 'window' in o ? o.window : globalThis;
    this._onCommit = typeof o.onCommit === 'function' ? o.onCommit : null;
    for ( const k of COUNTERS ) this._diag.c[ k ] = 0;
  }

  // ---- start

  async _start() {
    this._diag.since = new Date( this._now() ).toISOString().slice( 0, 10 );
    if ( this._want === 'idb' ) {
      const f = this._factory();
      if ( f ) {
        const b = idbBackend( f, { name: this._o.name, setTimer: this._setT, clearTimer: this._clearT } );
        this._idbB = b;
        b.onClosed = () => later( () => this._lostCheck() );
        try {
          await b.open( this._openMs );
          this._b = b;
          await this._afterOpen( b );
        } catch ( e ) {
          b.close();
          this._bump( e && e.upgrade ? 'upgrade_wait' : 'open_fail' );
          this._b = null;
        }
      }
      if ( ! this._b ) { this._fallback = true; this._unreadable = true; this._b = this._memory(); }
    } else this._b = memoryBackend();
    this._listenAlways();
    this._channel();
    this._beat();
    this._tell();
  }

  // ---- the journal (pass 4): one localStorage entry per note with a text write not yet stored

  _ls() {
    if ( this._lsv !== undefined ) return this._lsv;
    let ls = null;
    try { ls = 'localStorage' in this._o ? this._o.localStorage : globalThis.localStorage; } catch ( e ) { ls = null; }
    this._lsv = ls && typeof ls.setItem === 'function' && typeof ls.getItem === 'function' ? ls : null;
    return this._lsv;
  }
  // one entry per note and per tab (writer): two tabs typing the same note keep both entries
  _lKey( w ) { return LEASE_PREFIX + ( this._o.name || DB_NAME ) + '|' + w; }
  // a writer is alive while its lease is fresh (this tab always is)
  _live( w ) {
    if ( ! w || w === this.writer ) return !! w;
    const ls = this._ls();
    let v = NaN;
    try { v = Number( ls.getItem( this._lKey( w ) ) ); } catch ( x ) { return false; }
    const age = this._now() - v;
    return isFinite( v ) && age < LEASE_MS && age > - LEASE_MS;
  }
  // the lease is renewed and the journal looked at (a tab that died meanwhile is replayed here)
  _beat() {
    this._beatTimer = null;
    if ( this._closed ) return;
    const ls = this._ls();
    if ( ! ls || this._want === 'memory' ) return;
    try { ls.setItem( this._lKey( this.writer ), String( this._now() ) ); } catch ( x ) { /* full: the entries stay, replayed later */ }
    this._replay();
    try { this._beatTimer = this._setT( () => this._beat(), BEAT_MS ); } catch ( x ) { this._beatTimer = null; }
  }
  _leaseGone() { const ls = this._ls(); if ( ls ) { try { ls.removeItem( this._lKey( this.writer ) ); } catch ( x ) { /* gone */ } } }
  _jKey( id ) { return JOURNAL_PREFIX + ( this._o.name || DB_NAME ) + '|' + id + '|' + this.writer; }
  // the entry is written at once (synchronously); a failure (full, unavailable, too large) is
  // silent here and shown by status().journal 'off'. Returns the entry's seq (or null).
  _jPut( d ) {
    const ls = this._ls();
    if ( ! ls || this._want === 'memory' ) { if ( this._want !== 'memory' ) this._journalOff = true; return null; }
    this._jSeq = ( this._jSeq || 0 ) + 1;
    const seq = this.writer + '#' + this._jSeq;
    const e = d.jkind === 'box' ? { v: 1, kind: 'box', seq, id: d.id, fixed: d.fixed, box: d.box, marks: d.marks }
      : { v: 1, seq, id: d.id, part: d.part, text: d.text, base: d.base, baseHist: d.baseHist, name: d.name, sec: d.sec };
    let s;
    try { s = JSON.stringify( e ); } catch ( x ) { s = null; }
    if ( ! s || s.length > JOURNAL_MAX ) { this._journalOff = true; this._bump( 'left_out' ); return null; }
    try { ls.setItem( this._jKey( d.id ), s ); this._journalOff = false; return seq; } catch ( x ) {
      this._journalOff = true;
      if ( isQuota( x ) ) this._bump( 'space' );
      return null;
    }
  }
  // the change is stored: its entry goes, unless a newer write of the note wrote it since
  _jDone( c ) {
    const ls = this._ls();
    if ( ! ls || ! c.data || ! c.data.jseq ) return;
    try {
      const k = c.data.jkey || this._jKey( c.data.id );
      const e = JSON.parse( ls.getItem( k ) || 'null' );
      if ( e && e.seq === c.data.jseq ) ls.removeItem( k );
    } catch ( x ) { /* left: replayed (and merged) at the next open */ }
  }
  // at open: every entry of this database goes through the normal write (merged, never put over
  // newer text: 4.5 step 4 keeps both). An entry whose exact text is already shown, a block or in
  // the deleted list is only removed.
  _replay() {
    const ls = this._ls();
    if ( ! ls || this._want === 'memory' ) return;
    const pre = JOURNAL_PREFIX + ( this._o.name || DB_NAME ) + '|', lpre = this._lKey( '' );
    const keys = [], leases = [];
    try { for ( let i = 0; i < ls.length; i ++ ) { const k = ls.key( i ); if ( typeof k === 'string' && k.indexOf( pre ) === 0 ) keys.push( k ); else if ( typeof k === 'string' && k.indexOf( lpre ) === 0 ) leases.push( k ); } } catch ( x ) { return; }
    // a lease of a tab gone long ago is only litter
    for ( const k of leases ) if ( ! this._live( k.slice( lpre.length ) ) ) { try { ls.removeItem( k ); } catch ( x ) { /* gone */ } }
    for ( const k of keys ) {
      let e = null;
      try { e = JSON.parse( ls.getItem( k ) ); } catch ( x ) { e = null; }
      if ( isPlain( e ) && e.kind === 'box' ) { this._replayBox( ls, k, e ); continue; }
      const ok = isPlain( e ) && e.v === 1 && typeof e.text === 'string' && typeof e.part === 'string' && e.part && typeof e.id === 'string';
      const cur = ok ? this.noteFor( e.part ) : null;
      const there = ok && cur && [ cur.text, ...otherBlocks( cur ).map( ( c ) => c.text ), ...deletedList( cur ).map( ( x ) => x.text ) ].includes( e.text );
      if ( ! ok || there || ( ! cur && e.text === '' ) ) { try { ls.removeItem( k ); } catch ( x ) { /* gone */ } continue; }
      // a living tab's entry (its own write still on the way) or one another living tab replays:
      // left alone (pass 5); this tab claims the entry it replays
      const by = typeof e.seq === 'string' ? e.seq.split( '#' )[ 0 ] : '';
      if ( this._live( by ) || ( typeof e.by === 'string' && this._live( e.by ) ) ) continue;
      try { e.by = this.writer; ls.setItem( k, JSON.stringify( e ) ); } catch ( x ) { /* replayed anyway: the write is idempotent */ }
      this._bump( 'replayed' );
      // the entry keeps its own key (each tab's entry apart) and goes when this write is stored
      this.writeText( e.part, e.text, typeof e.base === 'string' ? e.base : null, isPlain( e.baseHist ) ? e.baseHist : {},
        { name: e.name, sec: e.sec, replay: { key: k, seq: typeof e.seq === 'string' && e.seq ? e.seq : 'old' } } );
    }
  }
  // pass 6: a box entry: the same change again (its box and marks keep their stamps, so a second
  // replay or a write that did land meanwhile changes nothing: never a second box)
  _replayBox( ls, k, e ) {
    const f = e.fixed;
    const marksOk = Array.isArray( e.marks ) && e.marks.every( ( m ) => isPlain( m ) && isStamp( m.stroke ) && isStamp( m.hlc ) && typeof m.del === 'boolean' );
    const ok = e.v === 1 && typeof e.id === 'string' && isPlain( f ) && pageIdOf( f.id ) !== null && typeof f.part === 'string' && isStamp( f.created ) &&
      ( e.box === null || ( checkBox( e.box ) && e.box.page === f.id ) ) && marksOk && ( e.box || e.marks.length );
    if ( ! ok ) { try { ls.removeItem( k ); } catch ( x ) { /* gone */ } return; }
    const by = typeof e.seq === 'string' ? e.seq.split( '#' )[ 0 ] : '';
    if ( this._live( by ) || ( typeof e.by === 'string' && this._live( e.by ) ) ) return;
    try { e.by = this.writer; ls.setItem( k, JSON.stringify( e ) ); } catch ( x ) { /* replayed anyway: idempotent */ }
    this._bump( 'replayed' );
    const fixed = { id: f.id, part: f.part, sec: normSec( f.sec, null ), name: normName( f.name, null ), created: f.created,
      tags: Array.isArray( f.tags ) ? f.tags.filter( ( t ) => typeof t === 'string' ) : [], bg: normBg( f.bg, f.sec ), sheet: normSheet( f.sheet ) };
    if ( e.box ) this._see( e.box.hlc );
    for ( const m of e.marks ) this._see( m.hlc );
    const data = { id: e.id, jkind: 'box', fixed, box: e.box, marks: e.marks, jkey: k, jseq: typeof e.seq === 'string' && e.seq ? e.seq : 'old', solo: true };
    this._boxMemory( data );
    this._enqueue( fixed.id, 'box', data );
  }
  // the memory of a fallback: it counts its writes, so the way back knows what landed meanwhile
  _memory() {
    const m = memoryBackend();
    const run = m.run;
    this._memGen = 0;
    m.run = ( names, mode, fn ) => { if ( mode === 'readwrite' ) this._memGen ++; return run( names, mode, fn ); };
    return m;
  }
  // a transaction (or an open's follow-up) that neither completes nor fails within ms counts as
  // failed (K6, K7: nothing waits for ever)
  _deadline( p, ms ) {
    return new Promise( ( resolve, reject ) => {
      let done = false;
      let t = null;
      try {
        t = this._setT( () => { if ( done ) return; done = true; const e = new Error( 'transaction timed out' ); e.name = 'TimeoutError'; reject( e ); }, ms );
      } catch ( e ) { t = null; }
      p.then( ( v ) => { if ( done ) return; done = true; if ( t !== null ) this._clearT( t ); resolve( v ); },
        ( e ) => { if ( done ) return; done = true; if ( t !== null ) this._clearT( t ); reject( e ); } );
    } );
  }
  _run( b, names, mode, fn, ms ) { return b.kind === 'idb' ? this._deadline( b.run( names, mode, fn ), ms || this._writeMs ) : b.run( names, mode, fn ); }
  _factory() {
    let f = null;
    try { f = 'indexedDB' in this._o ? this._o.indexedDB : globalThis.indexedDB; } catch ( e ) { f = null; }
    return f && typeof f.open === 'function' ? f : null;
  }
  // after a first open: the schema mark, then everything read once (list, device, counters)
  async _afterOpen( b ) {
    // the fallback is for a database that will not open or will not read (R13): the first read
    // decides; the schema mark is written only when absent, and a write that fails or hangs
    // there is retried with the next write, never a reason for memory
    await this._readAll( b );
    if ( ! this._schemaOk ) this._schemaMark( b );
  }
  _schemaMark( b ) {
    this._run( b, [ 'meta' ], 'readwrite', ( A ) => {
      A.get( 'meta', 'notes_schema', ( r ) => { if ( ! r ) A.put( 'meta', { id: 'notes_schema', v: 1 } ); } );
    } ).then( () => { this._schemaOk = true; }, () => {} );
  }
  // every typed note and page header (and the device record and the counters) into memory,
  // merged with what memory already holds (never replaced by it)
  async _readAll( b ) {
    const got = await this._run( b, [ 'items', 'pages', 'meta' ], 'readonly', ( A ) => {
      const out = { notes: [], pages: [], meta: [] };
      A.range( 'items', 'note:', ( r ) => { out.notes = r; } );
      A.range( 'pages', 'page:', ( r ) => { out.pages = r; } );
      A.get( 'meta', 'notes_device', ( r ) => { out.device = r; } );
      A.get( 'meta', 'diag:' + this.dev, ( r ) => { out.diag = r; } );
      A.get( 'meta', 'notes_schema', ( r ) => { out.schema = r; } );
      A.done( out );
    }, this._openMs );
    if ( got.schema ) this._schemaOk = true;
    for ( const r of got.notes ) {
      if ( ! checkNote( r ) ) { this._bump( 'damaged' ); continue; }
      this._seeNote( r );
      const m = mergeNote( this._notes.get( r.id ), r );
      this._notes.set( r.id, m.record );
    }
    for ( const h of got.pages ) {
      if ( ! checkHeader( h ) ) { this._bump( 'damaged' ); continue; }
      this._seeHeader( h );
      this._headers.set( h.id, mergeHeader( this._headers.get( h.id ), h ).record );
    }
    if ( isPlain( got.device ) ) this._device = Object.assign( {}, got.device, { pencil: !! ( got.device.pencil || ( this._device && this._device.pencil ) ) } );
    if ( checkDiag( got.diag ) ) for ( const k of Object.keys( got.diag.c ) ) this._diag.c[ k ] = Math.max( this._diag.c[ k ] || 0, got.diag.c[ k ] );
    if ( got.diag && typeof got.diag.since === 'string' ) this._diag.since = got.diag.since;
  }

  // ---- the clock (4.3)

  stamp() {
    // a clock beyond the bound is clamped to it (the module never stops)
    const t = Math.min( Math.floor( this._now() ), WALL_MAX - 1 );
    if ( t > this._wall ) { this._wall = t; this._count = 0; } else this._count ++;
    // the counter at its top: carried into the wall, so the stamp stays above every stamp seen
    if ( this._count > 999999999 ) { if ( this._wall < WALL_MAX - 1 ) { this._wall = this._wall + 1; this._count = 0; } else this._count = 999999999; }
    return this._wall + ':' + this._count + ':' + this.writer;
  }
  _see( h ) {
    const s = stampOf( h );
    if ( ! s || s.wall >= WALL_MAX ) return;
    if ( s.wall > this._wall || ( s.wall === this._wall && s.n > this._count ) ) { this._wall = s.wall; this._count = s.n; }
  }
  _seeNote( r ) {
    this._see( r.hlc );
    for ( const k of Object.keys( r.hist || {} ) ) this._see( r.hist[ k ] );
    for ( const c of r.conflicts || [] ) { this._see( c.hlc ); this._see( c.gst ); }
    for ( const w of r.was || [] ) this._see( w.hlc );
  }
  _seeHeader( h ) {
    this._see( h.created ); this._see( h.last );
    for ( const k of Object.keys( h.st || {} ) ) this._see( h.st[ k ] );
    for ( const k of Object.keys( h.marks || {} ) ) { this._see( k ); this._see( h.marks[ k ].hlc ); }
  }

  // ---- read-outs (from memory)

  status() {
    let kept = 0, shown = false, pending = 0;
    for ( const q of this._q.values() ) for ( const c of q.list ) { pending ++; if ( c.kept ) { kept ++; if ( c.fails >= 3 ) shown = true; } }
    const backDue = !! ( this._idbB && this._idbB.needBack && this._idbB.backFails > 0 );
    return { open: ! this._fallback && this._want === 'idb' && !! this._b && this._b.isOpen(), kept,
      notSaved: shown || ( this._fallback && this._held ) || backDue, spaceLow: this._spaceLow && kept > 0, unreadable: this._unreadable,
      fallback: this._fallback, pending, journal: this._journalOff ? 'off' : 'ok' };
  }
  // every typed note and page header (copies), for the marks, the counts and My notes
  list() {
    return { notes: [ ...this._notes.values() ].map( clone ), pages: [ ...this._headers.values() ].map( clone ), renamesOk: this._renamesOk };
  }
  // the typed note shown for a part: every record whose id maps to it, merged (4.6 renames)
  noteFor( partId ) {
    const id = mapId( partId, this._renames );
    let r = null;
    const recs = [ ...this._notes.values() ].filter( ( x ) => mapId( x.part, this._renames ) === id );
    // the record of the id itself first, so it is the local side
    recs.sort( ( a, b ) => ( a.part === id ? - 1 : b.part === id ? 1 : 0 ) );
    for ( const x of recs ) r = r ? mergeNote( r, x ).record : clone( x );
    return r;
  }
  pagesFor( partId ) {
    const id = mapId( partId, this._renames );
    return [ ...this._headers.values() ].filter( ( h ) => mapId( h.part, this._renames ) === id ).map( clone );
  }
  device() { return clone( this._device ); }
  counters() { return clone( this._diag ); }
  onChange( fn ) { if ( typeof fn === 'function' ) this._fns.push( fn ); return () => { this._fns = this._fns.filter( ( f ) => f !== fn ); }; }
  renamesLoaded() { return this._renamesOk; }

  // ---- counters (N11: inside her own file only)

  _bump( k, by ) {
    this._diag.c[ k ] = ( this._diag.c[ k ] || 0 ) + ( by || 1 );
    this._diagDirty = true;
    if ( this._diagTimer === null && ! this._closed ) {
      try { this._diagTimer = this._setT( () => { this._diagTimer = null; this.writeDiag(); }, DIAG_MS ); } catch ( e ) { this._diagTimer = null; }
    }
  }
  bump( k ) { if ( COUNTERS.includes( k ) ) this._bump( k ); }
  writeDiag() {
    if ( ! this._diagDirty ) return Promise.resolve( { stored: true } );
    this._diagDirty = false;
    const mine = clone( this._diag );
    return this._direct( 'diag', [ 'meta' ], ( A ) => {
      A.get( 'meta', mine.id, ( had ) => {
        const out = clone( mine );
        if ( checkDiag( had ) ) for ( const k of Object.keys( had.c ) ) out.c[ k ] = Math.max( out.c[ k ] || 0, had.c[ k ] );
        A.put( 'meta', out );
        A.done( { diag: out } );
      } );
    } ).then( () => ( { stored: true } ), () => { this._diagDirty = true; return { stored: false }; } );
  }

  // ---- the writes

  // page: { id, part, sec, name, created, tags, bg, sheet } (the page in memory); stroke: from
  // ink.js's onStroke, with pts packed already, or { hlc, tool, colour, width, smooth, press, n, pts }
  writeStroke( page, stroke ) {
    const fixed = this._fixPage( page, stroke.hlc );
    const s = { id: strokeKey( fixed.id, stroke.hlc ), type: 'stroke', v: 1, page: fixed.id, hlc: stroke.hlc, tool: stroke.tool === 1 ? 1 : 0,
      colour: stroke.colour, width: stroke.width, smooth: stroke.smooth, press: !! stroke.press, n: stroke.n, pts: stroke.pts };
    // memory holds it at once (a page closed and opened in the same visit, a save while it waits)
    this._memStroke( s );
    return this._enqueue( fixed.id, 'stroke', { fixed, stroke: s } );
  }
  writeMarks( page, marks ) {
    const fixed = this._fixPage( page );
    return this._enqueue( fixed.id, 'marks', { fixed, marks: clone( marks ) } );
  }
  // ---- pass 6: text boxes. page: as writeStroke's. fields: { x, y, w, text, colour, size }.
  // add/edit/move answer at once { box, marks, done }: box is the new record (its hlc names it
  // from now on), done resolves as writeText's ({ stored, status }). The change is in localStorage
  // before the call returns (the journal), and in memory (listBoxes shows it at once).
  addBox( page, fields ) { return this._boxWrite( page, null, fields || {} ); }
  // the box hlc is replaced by a new box (the fields given over the old box's)
  editBox( page, hlc, fields ) {
    const old = this._boxOf( page && page.id, hlc );
    return this._boxWrite( page, hlc, Object.assign( {}, old ? { x: old.x, y: old.y, w: old.w, text: old.text, colour: old.colour, size: old.size, pic: old.pic, note: old.note, at: old.at, h: old.h, fmt: old.fmt } : {}, fields || {} ) );
  }
  moveBox( page, hlc, x, y ) { return this.editBox( page, hlc, { x, y } ); }
  // a del mark on the box (restoreBox: the mark taken back); answers { marks, done }
  deleteBox( page, hlc ) { return this._boxMark( page, hlc, true ); }
  restoreBox( page, hlc ) { return this._boxMark( page, hlc, false ); }
  // the boxes shown on a page now (current versions only, oldest first, each with clash)
  async listBoxes( pageId ) { return ( await this.readPage( pageId ) ).boxes; }
  _boxOf( pageId, hlc ) { const m = this._boxes.get( pageId ); return m ? m.get( boxKey( pageId, hlc ) ) || null : null; }
  _boxWrite( page, prev, f ) {
    const hlc = this.stamp();
    const fixed = this._fixPage( page, hlc );
    const clamp = ( v, lo, d ) => ( typeof v === 'number' && isFinite( v ) ? Math.min( BOX_DIM, Math.max( lo, v ) ) : d );
    const int = ( v, lo, hi, d ) => ( isInt( v ) && v >= lo && v <= hi ? v : d );
    const box = { id: boxKey( fixed.id, hlc ), type: 'box', v: 1, page: fixed.id, hlc, prev: isStamp( prev ) ? prev : null,
      x: clamp( f.x, 0, 0 ), y: clamp( f.y, 0, 0 ), w: clamp( f.w, 1, 300 ), text: String( f.text === undefined || f.text === null ? '' : f.text ).normalize( 'NFC' ),
      colour: int( f.colour, 0, 255, 0 ), size: int( f.size, 1, 255, 16 ) };
    if ( okPicRef( f.pic, fixed.id ) ) { box.pic = { id: f.pic.id, ar: f.pic.ar }; box.text = ''; }
    // 2026-12-16: a sticky note is a text box drawn on coloured paper (note: 1 yellow ... 5, his ask:
    // "allow the user to change the sticky note color"); an older app shows it as a text box
    else if ( f.note === true ) box.note = 1;
    else if ( isInt( f.note ) && f.note >= 1 && f.note <= 5 ) box.note = f.note;
    // 2026-12-16 (his ask: notes that stay on the model in 3D): a note pinned to a spot of the page's
    // own part in a 3D picture; at.box: the first version of that picture's box, p: the spot and n: the
    // way the surface faces there (the picture's scene). An older app shows it as a text box. places: which
    // build of the model the spot is on (js/places.js; none: from before the wrist was set right)
    if ( ! box.pic && okAt( f.at ) ) box.at = { box: f.at.box, p: f.at.p.slice( 0, 3 ), n: f.at.n.slice( 0, 3 ), ...( isInt( f.at.places ) ? { places: f.at.places } : {} ) };
    // 2026-12-17 (his ask: notes resized up and down too): the least height of a text box or a sticky
    // note (its words may make it taller); an older app keeps it and shows the box as before
    if ( ! box.pic && typeof f.h === 'number' && isFinite( f.h ) && f.h >= 1 ) box.h = Math.round( Math.min( BOX_DIM, f.h ) );
    // 2026-12-17 (his ask: bold, italic, underline, strikethrough): the box's text style, bits 1 bold,
    // 2 italic, 4 underline, 8 struck through; an older app shows the words plain
    if ( ! box.pic && isInt( f.fmt ) && f.fmt >= 1 && f.fmt <= 15 ) box.fmt = f.fmt;
    const marks = box.prev ? [ { stroke: box.prev, del: true, hlc: this.stamp() } ] : [];
    return this._boxChange( fixed, box, marks );
  }
  _boxMark( page, hlc, del ) {
    if ( ! isStamp( hlc ) ) return { marks: [], done: Promise.resolve( { stored: false, status: this.status() } ) };
    const fixed = this._fixPage( page );
    return this._boxChange( fixed, null, [ { stroke: hlc, del, hlc: this.stamp() } ] );
  }
  _boxChange( fixed, box, marks ) {
    const data = { id: box ? box.id : 'boxmark:' + pageIdOf( fixed.id ) + ':' + marks[ 0 ].stroke, jkind: 'box', fixed: clone( fixed ), box, marks };
    data.jseq = this._jPut( data );
    this._boxMemory( data );
    const done = this._enqueue( fixed.id, 'box', data );
    return box ? { box: clone( box ), marks: clone( marks ), done } : { marks: clone( marks ), done };
  }
  _memBox( b ) {
    let m = this._boxes.get( b.page );
    if ( ! m ) { m = new Map(); this._boxes.set( b.page, m ); }
    if ( ! m.has( b.id ) ) m.set( b.id, clone( b ) );
  }
  _boxMemory( d ) {
    if ( d.box ) this._memBox( d.box );
    if ( ! this._boxes.has( d.fixed.id ) ) this._boxes.set( d.fixed.id, new Map() );
    this._memHeader( d.fixed, ( h ) => {
      for ( const m of d.marks ) if ( ! h.marks[ m.stroke ] || cmp( m.hlc, h.marks[ m.stroke ].hlc ) > 0 ) h.marks[ m.stroke ] = { del: !! m.del, hlc: m.hlc };
      if ( d.box && cmp( d.box.hlc, h.last ) > 0 ) h.last = d.box.hlc;
    } );
  }
  deletePage( id ) { return this._enqueue( id, 'deleted', { id, deleted: true, at: this.stamp(), fixed: this._fixed.get( id ) || null } ); }
  // 2026-12-16 (his ask: bookmarks): a page's tags changed (BOOKMARK among them stars the page); the
  // newest stamp wins on a merge, as a title or a delete does
  // 2026-12-17 (his ask: page colours and styles): a page's look { style, paper } (the newest wins on a
  // merge, as a title does; the page's bg, what it was made as, stays as it was)
  setLook( id, look ) {
    const L = look && typeof look === 'object' ? look : {};
    const value = { style: typeof L.style === 'string' ? L.style.slice( 0, 20 ) : null, paper: typeof L.paper === 'string' ? L.paper.slice( 0, 20 ) : null };
    return this._enqueue( id, 'head', { id, field: 'look', value, at: this.stamp(), fixed: this._fixed.get( id ) || null } );
  }
  setTags( id, tags ) {
    const value = ( Array.isArray( tags ) ? tags : [] ).filter( ( x ) => typeof x === 'string' );
    return this._enqueue( id, 'head', { id, field: 'tags', value, at: this.stamp(), fixed: this._fixed.get( id ) || null } );
  }
  // 2026-12-16 (his ask: more note tools): her own name for a page ('' takes it away)
  setTitle( id, title ) {
    const value = String( title == null ? '' : title ).normalize( 'NFC' ).replace( /\s+/g, ' ' ).trim().slice( 0, 80 );
    return this._enqueue( id, 'head', { id, field: 'title', value, at: this.stamp(), fixed: this._fixed.get( id ) || null } );
  }
  restorePage( id ) { return this._enqueue( id, 'deleted', { id, deleted: false, at: this.stamp(), fixed: this._fixed.get( id ) || null } ); }
  // base: the stamp the box shows (null for a note never written); baseHist its hist. name, sec:
  // the part's name and section now (for the record; 2.10)
  writeText( partId0, text, base, baseHist, info ) {
    const partId = typeof partId0 === 'string' && partId0 ? partId0 : ( this._bump( 'damaged' ), 'unknown' );
    const id = 'note:' + mapId( partId, this._renames );
    const i = info || {};
    const was = base ? this._findText( partId, base ) : null;
    // the note the box shows (merged over every id that maps here): the write starts from it
    // when the record of this id is absent (renames, 4.6 rule 5), and its blocks and earlier
    // texts are carried into what is written, so a block she could see is never dropped by a
    // write (RT2: a view merged from an old and a new id)
    const view = this.noteFor( partId );
    const data = { id, part: mapId( partId, this._renames ), text: String( text ).normalize( 'NFC' ), base: base || null,
      baseHist: clone( baseHist || {} ), baseText: was, name: i.name || null, sec: i.sec || null, tried: [], view,
      solo: !! i.replay };
    // the safety net (pass 4): the text is in localStorage before this returns, so a page that
    // dies before the transaction commits (reload, back, swipe-away) loses nothing
    // a replayed entry is not written again: its own key stays until its write is stored
    if ( i.replay ) { data.jkey = i.replay.key; data.jseq = i.replay.seq; } else data.jseq = this._jPut( data );
    return this._enqueue( id, 'text', data );
  }
  // pass 4: for pagehide / visibilitychange hidden. The page hands over the text its typing
  // timer still holds; the journal entry is written synchronously, then the normal write starts.
  // Same arguments and answer as writeText.
  stashPending( partId, text, base, baseHist, info ) { return this.writeText( partId, text, base, baseHist, info ); }
  keepOther( partId, hlc ) { const id = 'note:' + mapId( partId, this._renames ); return this._enqueue( id, 'keep', { id, hlc, info: this.noteFor( partId ) } ); }
  dismissOther( partId, hlc ) { const id = 'note:' + mapId( partId, this._renames ); return this._enqueue( id, 'dismiss', { id, hlc, info: this.noteFor( partId ) } ); }
  // text (optional): which text of the deleted list, when two share a stamp
  restoreText( partId, hlc, text ) { const id = 'note:' + mapId( partId, this._renames ); return this._enqueue( id, 'restore', { id, hlc, text: typeof text === 'string' ? text : null, info: this.noteFor( partId ) } ); }
  writeDevice( rec ) {
    const r = Object.assign( {}, clone( rec ), { id: 'notes_device', v: 1 } );
    this._device = Object.assign( {}, r, { pencil: !! ( r.pencil || ( this._device && this._device.pencil ) ) } );
    return this._enqueue( 'meta:notes_device', 'device', { rec: r } );
  }
  // a thumbnail (made: the largest stamp of the page when it was made); a failure is counted and ignored
  writeThumb( pageId, made, jpeg ) {
    const t = { id: 'thumb:' + pageIdOf( pageId ), type: 'thumb', v: 1, page: pageId, made, jpeg };
    return this._direct( 'thumb', [ 'blobs' ], ( A ) => this._opThumb( A, t ) ).then( () => ( { stored: true } ), ( e ) => { this._bump( isQuota( e ) ? 'space' : 'canvas_fail' ); return { stored: false }; } );
  }
  // the still of a view page: written once, after the first stroke is stored; a failure is
  // counted and the still is made again when the page next opens (readPage's hasStill)
  // brief 12 item 9: a picture's JPEG, before its box. p: { jpeg (Uint8Array), w, h } (pixels).
  // Resolves { stored: true, id } once it is in the database (then addBox with pic: { id, ar }), or
  // { stored: false, space } (nothing to add: the page says it was not saved). Never kept for a retry:
  // a picture that did not go in is taken again by her.
  async writePic( page, p ) {
    const hlc = this.stamp(), fixed = this._fixPage( page, hlc );
    const rec = { id: picKey( fixed.id, hlc ), type: 'pic', v: 1, page: fixed.id, hlc, w: p && p.w, h: p && p.h, jpeg: p && p.jpeg };
    if ( p && okPicView( p.view ) ) rec.view = clone( p.view );
    if ( ! checkPic( rec ) ) return { stored: false, space: false };
    try {
      await this._direct( 'pic', [ 'blobs' ], ( A ) => { A.put( 'blobs', rec ); A.done( {} ); } );
    } catch ( e ) {
      this._bump( isQuota( e ) ? 'space' : 'pic_fail' );
      return { stored: false, space: isQuota( e ) };
    }
    this._pics.set( rec.id, rec );
    this._stale();
    return { stored: true, id: rec.id };
  }
  writeStill( pageId, still ) {
    const s = Object.assign( { id: 'still:' + pageIdOf( pageId ), type: 'still', v: 1, page: pageId }, still );
    return this._direct( 'still', [ 'blobs' ], ( A ) => { A.put( 'blobs', s ); A.done( {} ); } )
      .then( () => ( { stored: true } ), ( e ) => { this._bump( isQuota( e ) ? 'space' : 'canvas_fail' ); return { stored: false }; } );
  }

  _fixPage( page, firstHlc ) {
    const id = page.id;
    const had = this._fixed.get( id );
    if ( had ) return had;
    const h = this._headers.get( id );
    // a page given without a part: its ink is kept under 'unknown', counted (R4)
    let part = page.part;
    if ( typeof part !== 'string' || ! part ) { part = 'unknown'; this._bump( 'damaged' ); }
    const f = { id, part, sec: normSec( page.sec, null ), name: normName( page.name, null ),
      created: [ page.created, h && h.created, firstHlc ].find( isStamp ) || this.stamp(),
      tags: Array.isArray( page.tags ) ? page.tags.filter( ( t ) => typeof t === 'string' ) : [], bg: normBg( page.bg, page.sec ), sheet: normSheet( page.sheet ) };
    // a page made from inside another goes right after it (comparePages)
    if ( typeof page.order === 'number' && isFinite( page.order ) ) f.order = page.order;
    if ( h ) for ( const k of [ 'part', 'sec', 'name', 'created', 'tags', 'bg', 'sheet' ] ) f[ k ] = clone( h[ k ] );
    this._fixed.set( id, f );
    return f;
  }
  _memStroke( s ) {
    let m = this._strokes.get( s.page );
    if ( ! m ) { m = new Map(); this._strokes.set( s.page, m ); }
    if ( ! m.has( s.id ) ) m.set( s.id, clone( s ) );
  }
  _findText( partId, hlc ) {
    const r = this.noteFor( partId );
    if ( ! r ) return null;
    if ( r.hlc === hlc ) return r.text;
    for ( const c of r.conflicts ) if ( c.hlc === hlc ) return c.text;
    for ( const w of r.was ) if ( w.hlc === hlc ) return w.text;
    return null;
  }

  // ---- the queue: order per record, the kept changes (4.5, 4.9)

  _enqueue( key, kind, data ) {
    let q = this._q.get( key );
    if ( ! q ) { q = { list: [], running: false }; this._q.set( key, q ); }
    // kept text writes of one note are joined into one: the newest text
    if ( kind === 'text' ) {
      const tail = q.list[ q.list.length - 1 ];
      // a replayed journal entry is never joined: two tabs' entries of one note are both kept
      if ( tail && tail.kind === 'text' && tail.kept && tail.data.base === data.base && ! tail.data.solo && ! data.solo ) {
        // a try of it may be running: ver tells the pump whether that try wrote this text
        tail.data.ver = ( tail.data.ver || 0 ) + 1;
        tail.data.text = data.text;
        tail.data.jseq = data.jseq; tail.data.jkey = data.jkey;
        if ( data.name ) tail.data.name = data.name;
        if ( data.sec ) tail.data.sec = data.sec;
        this._keptIntoMemory( tail );
        const p = new Promise( ( res ) => { tail.waiters.push( res ); this._settleKept( tail ); } );
        this._retryKept();
        return p;
      }
    }
    // the next notes write is a retry moment for everything kept
    this._retryKept();
    return new Promise( ( res ) => {
      const c = { key, kind, data, waiters: [ res ], kept: false, fails: 0, errs: [], stuck: false, busy: false, answered: false };
      q.list.push( c );
      if ( q.list.length > 1 && q.list[ 0 ].kept ) { c.kept = true; this._settleKept( c ); this._keptIntoMemory( c ); }
      this._tell();
      this._pump( key );
    } );
  }
  _settleKept( c ) { const w = c.waiters; c.waiters = []; for ( const f of w ) f( { stored: false, status: this.status() } ); }
  _pump( key ) {
    const q = this._q.get( key );
    if ( ! q ) return Promise.resolve();
    if ( q.running ) return q.p;
    q.running = true;
    q.p = this._pumpRun( key, q );
    return q.p;
  }
  async _pumpRun( key, q ) {
    try {
      while ( q.list.length ) {
        const c = q.list[ 0 ];
        // text writes of one note waiting behind it are joined into it: the newest text (4.9)
        while ( c.kind === 'text' && q.list.length > 1 && q.list[ 1 ].kind === 'text' && q.list[ 1 ].data.base === c.data.base && ! c.data.solo && ! q.list[ 1 ].data.solo ) {
          const x = q.list.splice( 1, 1 )[ 0 ];
          c.data.text = x.data.text;
          c.data.jseq = x.data.jseq; c.data.jkey = x.data.jkey;
          if ( x.data.name ) c.data.name = x.data.name;
          if ( x.data.sec ) c.data.sec = x.data.sec;
          for ( const t of x.data.tried ) if ( ! c.data.tried.includes( t ) ) c.data.tried.push( t );
          c.waiters.push( ...x.waiters );
          c.fails = Math.max( c.fails, x.fails );
        }
        c.busy = true;
        const r = await this._attempt( c );
        c.busy = false;
        // a newer text joined while this try ran: the change is not done until that text is stored
        if ( r !== null && c.kind === 'text' && r.ver !== ( c.data.ver || 0 ) ) continue;
        if ( r === null ) {
          // kept: this and every later change of the record wait in memory
          for ( const x of q.list ) { if ( ! x.kept ) { x.kept = true; this._bump( 'kept' ); this._keptIntoMemory( x ); } this._settleKept( x ); }
          break;
        }
        q.list.shift();
        const w = c.waiters; c.waiters = [];
        const stored = ! r.memory;
        if ( stored && ( c.kind === 'text' || c.kind === 'box' ) ) this._jDone( c );
        if ( stored && c.kind === 'box' && c.data.solo ) this._emit( { kind: 'page', id: c.key } );
        for ( const f of w ) f( Object.assign( { stored, status: this.status() }, r.answer || {} ) );
      }
    } finally {
      q.running = false;
      if ( ! q.list.length && this._q.get( key ) === q ) this._q.delete( key );
      this._tell();
    }
  }
  // one change: tried, and once more at once on a reopened database (a first try); a kept
  // change is tried once. null when it failed (kept), else { answer, memory }.
  async _attempt( c ) {
    if ( this._fallback ) {
      // the database will not open: memory holds it for the visit (4.9)
      try {
        const res = await this._b.run( this._names( c.kind ), 'readwrite', ( A ) => this._op( A, c ) );
        this._held = true;
        return { answer: this._absorb( c, res ), memory: true, ver: res && res.ver };
      } catch ( e ) { return this._failed( c, e ) ? null : null; }
    }
    const tries = c.kept ? 1 : 2;
    for ( let i = 0; i < tries; i ++ ) {
      try {
        const lastErr = c.errs.length ? c.errs[ c.errs.length - 1 ] : null;
        if ( i > 0 || ( c.kept && isClosedErr( { name: lastErr } ) ) ) this._b.close();
        if ( i > 0 || c.kept ) this._bump( 'retry' );
        await this._ensureOpen( i > 0 || c.kept ? this._retryMs : this._openMs );
        // the day's copy is started first and not awaited: IndexedDB runs overlapping readwrite
        // transactions in the order they were made, so it lands before this write, and this
        // write's transaction is made at once (a write started at pagehide must not wait)
        this._daySnap();
        const res = await this._timed( c, this._b.run( this._names( c.kind ), 'readwrite', ( A ) => this._op( A, c ) ) );
        const answer = this._absorb( c, res );
        if ( ! this._schemaOk && this._b.kind === 'idb' ) this._schemaMark( this._b );
        this._committed( c.kind === 'stroke' || c.kind === 'marks' || c.kind === 'deleted' || c.kind === 'box' || c.kind === 'head' ? 'page' : c.kind === 'device' ? 'device' : 'note', c.key );
        return { answer, memory: false, ver: res && res.ver };
      } catch ( e ) {
        this._failed( c, e );
      }
    }
    return null;
  }
  _failed( c, e ) {
    c.fails ++;
    const n = errName( e );
    if ( isQuota( e ) ) { this._spaceLow = true; this._bump( 'space' ); }
    // the same error again, not about space or a closed connection: stuck (counted once)
    if ( ! c.stuck && c.errs.length && c.errs[ c.errs.length - 1 ] === n && ! isQuota( e ) && ! isClosedErr( e ) ) { c.stuck = true; this._bump( 'stuck' ); }
    c.errs.push( n );
    return false;
  }
  // a write that has neither completed nor failed after writeMs counts as failed; if it completes
  // later it still counts as stored (the change is taken off the kept queue)
  _timed( c, p ) {
    return new Promise( ( resolve, reject ) => {
      let done = false;
      const t = this._setT( () => {
        if ( done ) return;
        done = true;
        this._bump( 'timeout' );
        p.then( ( res ) => this._late( c, res ), () => {} );
        const e = new Error( 'write timed out' ); e.name = 'TimeoutError';
        reject( e );
      }, this._writeMs );
      p.then( ( v ) => { if ( done ) return; done = true; this._clearT( t ); resolve( v ); }, ( e ) => { if ( done ) return; done = true; this._clearT( t ); reject( e ); } );
    } );
  }
  _late( c, res ) {
    this._absorb( c, res );
    const q = this._q.get( c.key );
    if ( ! q ) return;
    // a newer text joined the change after that try started: the change stays until it is stored
    if ( c.kind === 'text' && ( ! res || res.ver !== ( c.data.ver || 0 ) ) ) return;
    const i = q.list.indexOf( c );
    // stored after all: off the queue, unless a try of it runs now (that try changes nothing)
    if ( i === 0 && c.kept && ! c.busy && ! q.running ) {
      q.list.shift();
      this._settleKept( c );
      if ( c.kind === 'text' || c.kind === 'box' ) this._jDone( c );
      if ( ! q.list.length ) this._q.delete( c.key ); else this._pump( c.key );
      this._tell();
    }
  }
  _names( kind ) {
    if ( kind === 'stroke' || kind === 'marks' || kind === 'deleted' || kind === 'box' || kind === 'head' ) return [ 'pages', 'blobs', 'meta' ];
    if ( kind === 'device' ) return [ 'meta' ];
    return [ 'items', 'meta' ];
  }
  // a kept change is also held by memory at once, so a save carries it and a write-back after a
  // cleared database has it (4.8, 4.9)
  _keptIntoMemory( c ) {
    this._intoMemory( c );
    // a part built while the menu is open is built again: a file saved now carries the kept change
    this._stale();
  }
  _intoMemory( c ) {
    try {
      if ( c.kind === 'stroke' ) { this._memStroke( c.data.stroke ); this._memHeader( c.data.fixed, ( h ) => { if ( cmp( c.data.stroke.hlc, h.last ) > 0 ) h.last = c.data.stroke.hlc; } ); return; }
      if ( c.kind === 'box' ) { this._boxMemory( c.data ); return; }
      if ( c.kind === 'marks' ) { this._memHeader( c.data.fixed, ( h ) => { for ( const m of c.data.marks ) if ( ! h.marks[ m.stroke ] || cmp( m.hlc, h.marks[ m.stroke ].hlc ) > 0 ) h.marks[ m.stroke ] = { del: !! m.del, hlc: m.hlc }; } ); return; }
      if ( c.kind === 'head' ) { if ( this._headers.has( c.data.id ) || c.data.fixed ) this._memHeader( c.data.fixed || this._headers.get( c.data.id ), ( h ) => { if ( cmpN( c.data.at, h.st[ c.data.field ] === undefined ? null : h.st[ c.data.field ] ) > 0 ) { h[ c.data.field ] = clone( c.data.value ); h.st[ c.data.field ] = c.data.at; } } ); return; }
      if ( c.kind === 'deleted' ) { if ( this._headers.has( c.data.id ) || c.data.fixed ) this._memHeader( c.data.fixed || this._headers.get( c.data.id ), ( h ) => { if ( cmpN( c.data.at, h.st.deleted ) > 0 ) { h.deleted = c.data.deleted; h.st.deleted = c.data.at; } } ); return; }
      if ( c.kind === 'text' || c.kind === 'keep' || c.kind === 'dismiss' || c.kind === 'restore' ) {
        // the change applied to memory's copy as a write would apply it (its stamp joins c's tries)
        const mem = memoryBackend();
        const had = this._notes.get( c.key );
        if ( had ) mem.data.items.set( c.key, clone( had ) );
        // the memory backend applies the change at once: merged into memory's current record
        // (never set over it), so kept changes of one note compose in order (R2)
        this._inMem = true;
        try { mem.run( [ 'items', 'meta' ], 'readwrite', ( A ) => this._op( A, c ) ).catch( () => {} ); } finally { this._inMem = false; }
        const r = mem.data.items.get( c.key );
        if ( r && checkNote( r ) ) this._notes.set( c.key, mergeNote( this._notes.get( c.key ), r ).record );
      }
    } catch ( e ) { /* memory keeps what it had */ }
  }
  _memHeader( fixed, fn ) {
    if ( ! fixed ) return;
    const h = clone( this._headers.get( fixed.id ) || this._makeHeader( fixed ) );
    fn( h );
    this._headers.set( h.id, h );
  }
  _makeHeader( f ) {
    return { id: f.id, type: 'page', v: 1, part: f.part, sec: f.sec, name: clone( f.name ), created: f.created, tags: clone( f.tags || [] ),
      bg: clone( f.bg ), sheet: clone( f.sheet ), title: '', order: typeof f.order === 'number' ? f.order : null, deleted: false, last: f.created,
      st: { title: null, order: typeof f.order === 'number' ? f.created : null, tags: null, deleted: null }, marks: {} };
  }

  // ---- the operations, each inside one transaction (only its own requests)

  _damaged( A, id, raw ) {
    A.put( 'meta', { id: 'notes_damaged:' + id + ':' + this.stamp(), record: raw } );
    this._bump( 'damaged' );
  }
  // the header as stored, or made from the fixed fields (and memory's copy merged in) when it is
  // absent or damaged
  _headerOr( A, have, fixed ) {
    if ( have !== undefined && checkHeader( have ) ) return { h: clone( have ), made: false };
    if ( have !== undefined ) this._damaged( A, fixed.id, have );
    let h = this._makeHeader( fixed );
    const mem = this._headers.get( fixed.id );
    if ( mem ) h = mergeHeader( h, mem ).record;
    return { h, made: true };
  }
  _op( A, c ) {
    const d = c.data;
    switch ( c.kind ) {
      case 'stroke': return this._opStroke( A, d );
      case 'marks': return this._opMarks( A, d );
      case 'box': return this._opBox( A, d );
      case 'deleted': return this._opDeleted( A, d );
      case 'head': return this._opHead( A, d );
      case 'text': return this._opText( A, c );
      case 'keep': case 'dismiss': case 'restore': return this._opOther( A, c );
      case 'device': return this._opDevice( A, d );
      default: throw new Error( 'unknown change ' + c.kind );
    }
  }
  _opStroke( A, d ) {
    const s = d.stroke;
    A.get( 'blobs', s.id, ( have ) => {
      if ( have === undefined ) A.put( 'blobs', s );
      else if ( ! checkStroke( have ) ) { this._damaged( A, s.id, have ); A.put( 'blobs', s ); }
      // a valid stroke under this key stays: a stamp is unique, so it is this stroke's earlier try
      A.get( 'pages', d.fixed.id, ( hv ) => {
        const { h, made } = this._headerOr( A, hv, d.fixed );
        let ch = made;
        if ( cmp( s.hlc, h.last ) > 0 ) { h.last = s.hlc; ch = true; }
        if ( ch ) A.put( 'pages', h );
        A.done( { header: h, strokes: [ s ] } );
      } );
    } );
  }
  _opMarks( A, d ) {
    A.get( 'pages', d.fixed.id, ( hv ) => {
      const { h, made } = this._headerOr( A, hv, d.fixed );
      let ch = made;
      for ( const m of d.marks ) {
        if ( ! isStamp( m.hlc ) || ! isStamp( m.stroke ) ) continue;
        const had = h.marks[ m.stroke ];
        if ( ! had || cmp( m.hlc, had.hlc ) > 0 ) { h.marks[ m.stroke ] = { del: !! m.del, hlc: m.hlc }; ch = true; }
      }
      if ( ch ) A.put( 'pages', h );
      A.done( { header: h } );
    } );
  }
  // pass 6: the box (put once: a valid box under its key is this change's earlier try or replay)
  // and its marks, in one transaction
  _opBox( A, d ) {
    const head = () => A.get( 'pages', d.fixed.id, ( hv ) => {
      const { h, made } = this._headerOr( A, hv, d.fixed );
      let ch = made;
      for ( const m of d.marks ) {
        if ( ! isStamp( m.hlc ) || ! isStamp( m.stroke ) ) continue;
        const had = h.marks[ m.stroke ];
        if ( ! had || cmp( m.hlc, had.hlc ) > 0 ) { h.marks[ m.stroke ] = { del: !! m.del, hlc: m.hlc }; ch = true; }
      }
      if ( d.box && cmp( d.box.hlc, h.last ) > 0 ) { h.last = d.box.hlc; ch = true; }
      if ( ch ) A.put( 'pages', h );
      A.done( { header: h, boxes: d.box ? [ d.box ] : [] } );
    } );
    if ( ! d.box ) { head(); return; }
    A.get( 'blobs', d.box.id, ( have ) => {
      if ( have === undefined ) A.put( 'blobs', d.box );
      else if ( ! checkBox( have ) ) { this._damaged( A, d.box.id, have ); A.put( 'blobs', d.box ); }
      head();
    } );
  }
  _opDeleted( A, d ) {
    A.get( 'pages', d.id, ( hv ) => {
      const fixed = d.fixed || ( this._headers.has( d.id ) ? this._headers.get( d.id ) : null );
      if ( ( hv === undefined || ! checkHeader( hv ) ) && ! fixed ) { A.done( {} ); return; }
      const { h, made } = this._headerOr( A, hv, fixed || hv );
      let ch = made;
      if ( cmpN( d.at, h.st.deleted ) > 0 ) { h.deleted = d.deleted; h.st.deleted = d.at; ch = true; }
      if ( ch ) A.put( 'pages', h );
      A.done( { header: h } );
    } );
  }
  _opHead( A, d ) {
    A.get( 'pages', d.id, ( hv ) => {
      const fixed = d.fixed || ( this._headers.has( d.id ) ? this._headers.get( d.id ) : null );
      if ( ( hv === undefined || ! checkHeader( hv ) ) && ! fixed ) { A.done( {} ); return; }
      const { h, made } = this._headerOr( A, hv, fixed || hv );
      let ch = made;
      if ( cmpN( d.at, h.st[ d.field ] === undefined ? null : h.st[ d.field ] ) > 0 ) { h[ d.field ] = clone( d.value ); h.st[ d.field ] = d.at; ch = true; }
      if ( ch ) A.put( 'pages', h );
      A.done( { header: h } );
    } );
  }
  // the editor's write rule (4.5 steps 1 to 4)
  _opText( A, c ) {
    const d = c.data;
    A.get( 'items', d.id, ( S0 ) => {
      const ver = d.ver || 0;
      let S = S0;
      if ( S !== undefined && ! checkNote( S ) ) { this._damaged( A, d.id, S ); S = undefined; }
      if ( S ) this._seeNote( S );
      // this change's own earlier try that did land (a late complete), with the same text: done
      if ( S && d.tried.includes( S.hlc ) && S.text === d.text ) { A.done( { note: S, answer: { hlc: S.hlc, hist: clone( S.hist ) }, ver } ); return; }
      // a base this tab already wrote over (a write that waited behind another of the same note)
      let base = d.base, baseHist = d.baseHist, baseText = d.baseText;
      // (never for a replayed journal entry: its base is another tab's view, not this tab's typing)
      const rb = d.solo ? null : this._rebase.get( d.id );
      for ( let i = 0; rb && rb.has( base || '' ) && i < 1000; i ++ ) { const x = rb.get( base || '' ); base = x.hlc; baseHist = x.hist; baseText = x.text; }
      let seen = clone( baseHist );
      for ( const t of d.tried ) seen = histAdd( seen, t );
      const s = this.stamp();
      d.tried.push( s );
      // the record must pass the checker (4.3a): a name or section the page gave half-made is
      // filled from the stored record, else made plain
      const name = d.name ? normName( d.name, S && S.name ) : normName( S && S.name, null );
      const sec = normSec( d.sec, S && S.sec );
      const plain = ( before, prev, prevHlc, prevDk ) => {
        const rec = Object.assign( {}, clone( prev || {} ), { id: d.id, type: 'note', v: prev && isInt( prev.v ) ? prev.v : 1, part: d.part, sec, name: clone( name ),
          text: d.text, hlc: s, dk: this._dk, hist: histAdd( prev ? histUnion( prev.hist, seen ) : seen, s ),
          conflicts: clone( prev ? prev.conflicts : [] ), was: clone( prev ? prev.was : [] ) } );
        if ( keepsWas( before, d.text ) && prevHlc && ! rec.was.some( ( w ) => w.hlc === prevHlc && w.text === before ) ) rec.was.unshift( { hlc: prevHlc, dk: prevDk || this._dk, text: before } );
        return rec;
      };
      let rec;
      const own = S && ( S.hlc === base || d.tried.slice( 0, - 1 ).includes( S.hlc ) );
      // no record under this id (renames): the view the write started from is the stored note;
      // when the view has moved past the write's base (a replayed journal entry, pass 4 RT2 6060),
      // the write is merged into it like into a newer stored text, never put over it
      const view0 = ! S && d.view && checkNote( d.view ) ? Object.assign( clone( d.view ), { id: d.id, part: d.part } ) : null;
      if ( view0 && base && view0.hlc && view0.hlc !== base && ! d.tried.slice( 0, - 1 ).includes( view0.hlc ) ) { this._seeNote( view0 ); S = view0; }
      // a replayed entry whose exact text is already there (the living tab's own write, or an
      // earlier replay of it) is done: never added again as a block (pass 5)
      if ( d.solo && ( S || view0 ) && reachable( S || view0, d.text ) ) { A.done( S ? { note: S, answer: { hlc: S.hlc, hist: clone( S.hist ) }, ver } : {} ); return; }
      if ( ( ! S && ! base ) || own ) rec = plain( S ? S.text : '', S, S ? S.hlc : null, S ? S.dk : null );
      else if ( ! S ) {
        rec = plain( typeof baseText === 'string' ? baseText : '', view0, base, null );
      }
      else {
        // another tab or a loaded file wrote since: M merged into S (both kept)
        const M = { id: d.id, type: 'note', v: 1, part: d.part, sec, name: clone( name ), text: d.text, hlc: s, dk: this._dk, hist: seen, conflicts: [], was: [] };
        const m = mergeNote( S, M ).record;
        m.hist = histAdd( m.hist, s );
        // S has been seen by M (rule 3): its text is replaced by hers, and kept in was by Q40
        if ( m.hlc === s && inHist( S.hlc, seen ) && keepsWas( S.text, d.text ) && ! m.was.some( ( w ) => w.hlc === S.hlc && w.text === S.text ) ) m.was.unshift( { hlc: S.hlc, dk: S.dk, text: S.text } );
        rec = m;
      }
      if ( d.view && checkNote( d.view ) ) carryView( rec, d.view );
      // the text the box showed (her base) and that this write empties or mostly removes goes to
      // was (Q40), whichever record it came from (the view can show an old id's text)
      if ( base && typeof baseText === 'string' && base !== rec.hlc && keepsWas( baseText, d.text ) && ! rec.was.some( ( w ) => w.text === baseText ) && rec.text.indexOf( baseText ) < 0 ) {
        rec.was.unshift( { hlc: base, dk: this._dk, text: baseText } );
        rec.was.sort( ( x, y ) => cmp( y.hlc, x.hlc ) || ( x.text < y.text ? - 1 : x.text > y.text ? 1 : 0 ) );
      }
      // never a record the checker refuses: the write fails (the change is kept, her text in memory)
      if ( ! checkNote( rec ) ) { const e = new Error( 'note refused by the checker' ); e.name = 'DataError'; throw e; }
      A.put( 'items', rec );
      A.done( { note: rec, answer: { hlc: rec.hlc, hist: clone( rec.hist ) }, from: d.base, base, ver } );
    } );
  }
  _opOther( A, c ) {
    const d = c.data;
    A.get( 'items', d.id, ( S0 ) => {
      let S = S0;
      if ( S !== undefined && ! checkNote( S ) ) { this._damaged( A, d.id, S ); S = undefined; }
      // the shown note may come from a record of an old id (renames): its view is the start
      if ( ! S && d.info ) S = Object.assign( clone( d.info ), { id: d.id, part: d.id.slice( 5 ) } );
      if ( ! S ) { A.done( {} ); return; }
      // every stamp of the record (and of the note the box shows) seen first: a restore's or a
      // dismiss's gst is above every stamp in the record (R1)
      this._seeNote( S );
      if ( d.info && checkNote( d.info ) ) this._seeNote( d.info );
      const rec = clone( S );
      const e = rec.conflicts.find( ( x ) => x.hlc === d.hlc );
      if ( c.kind === 'keep' ) {
        // in memory only (pass 6, RT2 6151): a Keep applied to memory again after an older kept write
        // landed finds its block marked kept but its text displaced (not in the note, not in was: she
        // did not remove it): appended again, as the database will have it once the Keep is stored
        const again = this._inMem && e && e.gone === 'keep' && ! textElsewhere( rec, e );
        if ( ! e || ( e.gone === 'keep' && ! again ) ) { A.done( { note: S, answer: { hlc: S.hlc, hist: clone( S.hist ) } } ); return; }
        const s = this.stamp();
        rec.text = rec.text + '\n\n' + e.text;
        rec.hlc = s; rec.dk = this._dk; rec.hist = histAdd( rec.hist, s );
        e.gone = 'keep'; e.gst = s;
      } else if ( c.kind === 'dismiss' ) {
        if ( ! e || e.gone === 'dismiss' ) { A.done( { note: S, answer: { hlc: S.hlc, hist: clone( S.hist ) } } ); return; }
        e.gone = 'dismiss'; e.gst = this.stamp();
      } else {
        const other = e && typeof d.text === 'string' && e.text !== d.text && rec.was.some( ( x ) => x.hlc === d.hlc && x.text === d.text ) && textElsewhere( rec, e );
        if ( e && other ) { e.text = d.text; e.gone = false; e.gst = this.stamp(); } else if ( e ) { if ( e.gone === false ) { A.done( { note: S } ); return; } e.gone = false; e.gst = this.stamp(); } else {
          // the text given (two texts of was can share a stamp, rule 1), else the first of that stamp
          const w = rec.was.find( ( x ) => x.hlc === d.hlc && ( typeof d.text !== 'string' || x.text === d.text ) );
          if ( ! w ) { A.done( { note: S } ); return; }
          rec.conflicts.unshift( { hlc: w.hlc, dk: w.dk || this._dk, text: w.text, gone: false, gst: this.stamp() } );
        }
      }
      A.put( 'items', rec );
      A.done( { note: rec, answer: { hlc: rec.hlc, hist: clone( rec.hist ) } } );
    } );
  }
  _opDevice( A, d ) {
    A.get( 'meta', 'notes_device', ( had ) => {
      const rec = clone( d.rec );
      rec.pencil = !! ( rec.pencil || ( isPlain( had ) && had.pencil === true ) );
      A.put( 'meta', rec );
      A.done( { device: rec } );
    } );
  }
  _opThumb( A, t ) {
    A.get( 'blobs', t.id, ( had ) => {
      if ( had && isStamp( had.made ) && cmp( t.made, had.made ) < 0 ) { A.done( { thumb: false } ); return; }
      A.put( 'blobs', t );
      A.done( { thumb: true } );
    } );
  }

  // what a completed write holds goes into memory
  _absorb( c, res ) {
    if ( ! res ) return null;
    if ( res.header ) { this._seeHeader( res.header ); this._headers.set( res.header.id, mergeHeader( this._headers.get( res.header.id ), res.header ).record ); }
    if ( res.strokes ) for ( const s of res.strokes ) this._memStroke( s );
    if ( res.boxes ) for ( const b of res.boxes ) this._memBox( b );
    if ( res.device ) this._device = Object.assign( {}, this._device || {}, res.device, { pencil: !! ( res.device.pencil || ( this._device && this._device.pencil ) ) } );
    if ( res.note ) {
      this._seeNote( res.note );
      this._notes.set( res.note.id, mergeNote( this._notes.get( res.note.id ), res.note ).record );
      // later kept changes of this note are applied to memory again on top of it: a change
      // stored after them (a kept one drained late) must not take memory back to its text, even
      // when one writer's newer stamp seems to have seen them (RT2 seed 6088)
      const q = c ? this._q.get( res.note.id ) : null;
      if ( q ) { const i = q.list.indexOf( c ); for ( const x of q.list.slice( i + 1 ) ) if ( x.kept && NOTE_KINDS.includes( x.kind ) ) this._intoMemory( x ); }
      if ( c && c.kind === 'text' && 'from' in res ) {
        let m = this._rebase.get( res.note.id );
        if ( ! m ) { m = new Map(); this._rebase.set( res.note.id, m ); }
        const to = { hlc: res.note.hlc, hist: clone( res.note.hist ), text: res.note.text };
        if ( ( res.from || '' ) !== res.note.hlc ) m.set( res.from || '', to );
        if ( ( res.base || '' ) !== ( res.from || '' ) && res.base !== res.note.hlc ) m.set( res.base || '', to );
      }
      this._maybePersist();
    }
    if ( res.header && c && c.kind === 'stroke' ) this._maybePersist();
    this._stale();
    return res.answer || null;
  }

  // ---- opening again, the kept queue's retries, the way back from memory

  async _ensureOpen( ms ) {
    const b = this._b;
    if ( b.kind !== 'idb' ) return;
    if ( ! b.isOpen() ) {
      let r;
      try { r = await b.open( ms ); } catch ( e ) { if ( e && e.upgrade ) this._bump( 'upgrade_wait' ); throw e; }
      // the database lost its data: memory is written back, and tried again until it lands (K8)
      if ( r.made || b.lost ) { b.lost = false; b.needBack = true; }
    }
    if ( b.needBack ) await this._backOnce( b );
  }
  _backOnce( b ) {
    if ( ! this._wbP ) {
      this._wbP = this._writeBack( b ).then( () => { b.needBack = false; b.backFails = 0; }, ( e ) => { b.backFails = ( b.backFails || 0 ) + 1; throw e; } )
        .finally( () => { this._wbP = null; this._tell(); } );
    }
    return this._wbP;
  }
  // everything memory holds merged into the database (after a fallback, or a database that lost
  // its data under an open page): typed notes, headers, the strokes of pages of this visit
  // mem: the fallback's memory backend (it holds every record of the visit, a loaded file's
  // strokes of pages never opened too: K12). Every transaction has the write deadline (K7).
  async _writeBack( b, mem ) {
    await this._run( b, [ 'meta' ], 'readwrite', ( A ) => { A.get( 'meta', 'notes_schema', ( r ) => { if ( ! r ) A.put( 'meta', { id: 'notes_schema', v: 1 } ); } ); } );
    const md = mem && mem.data ? mem.data : null;
    const noteMap = new Map( this._notes );
    if ( md ) for ( const r of md.items.values() ) if ( checkNote( r ) ) noteMap.set( r.id, mergeNote( noteMap.get( r.id ), r ).record );
    const notes = [ ...noteMap.values() ];
    for ( let i = 0; i < notes.length; i += LOAD_BATCH ) await this._run( b, [ 'items', 'meta' ], 'readwrite', ( A ) => this._opMergeNotes( A, notes.slice( i, i + LOAD_BATCH ), { t: 0 } ) );
    const heads = new Map( this._headers );
    if ( md ) for ( const h of md.pages.values() ) if ( checkHeader( h ) ) heads.set( h.id, mergeHeader( heads.get( h.id ), h ).record );
    const ink = new Map();
    for ( const [ id, m ] of this._strokes ) ink.set( id, new Map( m ) );
    if ( md ) for ( const s of md.blobs.values() ) if ( checkStroke( s ) ) { let m = ink.get( s.page ); if ( ! m ) { m = new Map(); ink.set( s.page, m ); } if ( ! m.has( s.id ) ) m.set( s.id, s ); }
    const bx = new Map();
    for ( const [ id, m ] of this._boxes ) bx.set( id, new Map( m ) );
    if ( md ) for ( const x of md.blobs.values() ) if ( checkBox( x ) ) { let m = bx.get( x.page ); if ( ! m ) { m = new Map(); bx.set( x.page, m ); } if ( ! m.has( x.id ) ) m.set( x.id, x ); }
    for ( const id of new Set( [ ...heads.keys(), ...ink.keys(), ...bx.keys() ] ) ) {
      const m = ink.get( id ), mb = bx.get( id );
      await this._run( b, [ 'pages', 'blobs', 'meta' ], 'readwrite', ( A ) => this._opMergePage( A, heads.get( id ) || null, m ? [ ...m.values() ] : [], { p: 0, s: 0 }, mb ? [ ...mb.values() ] : [] ) );
    }
    if ( this._device ) await this._run( b, [ 'meta' ], 'readwrite', ( A ) => this._opDevice( A, { rec: this._device } ) );
  }
  // the retry moments (the next notes write, every 30 s, hidden, pagehide): everything kept
  _retryKept() {
    if ( this._closed ) return;
    if ( this._fallback ) { this._backFromMemory(); return; }
    if ( this._idbB && this._idbB.needBack && this._b === this._idbB && ! this._wbP ) this._ensureOpen( this._retryMs ).catch( () => {} );
    for ( const [ key, q ] of this._q ) if ( ! q.running && q.list.length && q.list[ 0 ].kept ) this._pump( key );
  }
  _backFromMemory() {
    if ( this._reopenP ) return this._reopenP;
    this._reopenP = this._backFromMemoryRun().finally( () => { this._reopenP = null; } );
    return this._reopenP;
  }
  async _backFromMemoryRun() {
    if ( this._reopening || this._want !== 'idb' ) return;
    const f = this._factory();
    if ( ! f ) return;
    this._reopening = true;
    const b = this._idbB || idbBackend( f, { name: this._o.name, setTimer: this._setT, clearTimer: this._clearT } );
    this._idbB = b;
    try {
      const r = await b.open( this._retryMs );
      void r;
      // what memory holds is written back, then the database read; a write made into memory
      // meanwhile (it counts) means one more round. The switch below is made in the same task as
      // the last check, so no write can fall between (K1).
      const mem = this._b;
      let settled = false;
      for ( let i = 0; i < 5 && ! settled; i ++ ) {
        const g = this._memGen;
        await this._writeBack( b, mem );
        await this._readAll( b );
        settled = g === this._memGen;
      }
      if ( ! settled ) { const e = new Error( 'memory keeps changing' ); e.name = 'TimeoutError'; throw e; }
      b.needBack = false;
      this._b = b;
      this._fallback = false;
      this._held = false;
      this._unreadable = false;
      this._stale();
      this._emit( { kind: 'all', id: null } );
      for ( const key of this._q.keys() ) this._pump( key );
    } catch ( e ) {
      b.close();
      if ( e && e.upgrade ) this._bump( 'upgrade_wait' );
    } finally {
      this._reopening = false;
      this._tell();
    }
  }
  // every kept change tried now; resolves the status when every try has ended
  async flushKept() {
    if ( this._fallback ) await this._backFromMemory();
    else {
      // a pending write-back, or a database closed under the page (deleted, versionchange) whose
      // reopen has not answered yet: opened again now (RT2 seeds 6093, 6107)
      if ( this._idbB && this._b === this._idbB && ( this._idbB.needBack || ! this._idbB.isOpen() ) ) {
        try { await this._ensureOpen( this._retryMs ); this._lostDue = false; } catch ( e ) { /* tried again later */ }
      }
      this._retryKept();
    }
    for ( let i = 0; i < 50; i ++ ) {
      const ps = [ ...this._q.values() ].filter( ( q ) => q.running ).map( ( q ) => q.p );
      if ( this._reopenP ) ps.push( this._reopenP );
      if ( ! ps.length ) break;
      await Promise.all( ps.map( ( p ) => p.catch( () => {} ) ) );
    }
    return this.status();
  }

  // the daily copy of every page header (Q26), before the first notes write of a study day; the
  // copies older than the 7 newest days are pruned (the only delete of this module)
  async _daySnap() {
    const day = studyDay( this._now(), this._zone );
    if ( this._snapDay === day || this._snapTry === day ) return;
    this._snapTry = day;
    try {
      await this._run( this._b, [ 'pages', 'pagesnaps' ], 'readwrite', ( A ) => {
        A.get( 'pagesnaps', day, ( had ) => {
          if ( had ) return;
          A.range( 'pages', 'page:', ( all ) => {
            A.put( 'pagesnaps', { day, pages: all } );
            A.keys( 'pagesnaps', ( keys ) => {
              const ks = keys.slice();
              if ( ! ks.includes( day ) ) ks.push( day );
              ks.sort();
              while ( ks.length > PAGESNAPS_KEPT ) A.del( 'pagesnaps', ks.shift() );
            } );
          } );
        } );
      } );
      this._snapDay = day;
    } catch ( e ) { /* tried again at the next write */ }
    this._snapTry = null;
  }

  // a write outside the queue (thumbnails, stills, counters): one try, no retry, never kept
  async _direct( kind, names, fn ) {
    if ( this._fallback ) return this._b.run( names, 'readwrite', fn );
    await this._ensureOpen( this._openMs );
    const res = await this._timed( { key: '-', kind }, this._b.run( names, 'readwrite', fn ) );
    this._committed( kind, null );
    return res;
  }

  _committed( kind, id ) {
    if ( this._onCommit ) { try { this._onCommit( kind, id ); } catch ( e ) { /* a test's problem */ } }
    if ( this._bc && id ) { try { this._bc.postMessage( { kind, id } ); } catch ( e ) { /* gone */ } }
  }

  // ---- reading a page

  // { header, strokes (stamp order, erased ones included), marks, count, hasStill, thumb }
  async readPage( id ) {
    let got = { header: undefined, strokes: [], still: false, thumb: null };
    let unavailable = false;
    try {
      if ( ! this._fallback ) await this._ensureOpen( this._openMs );
      const pid = pageIdOf( id );
      got = await this._run( this._b, [ 'pages', 'blobs' ], 'readonly', ( A ) => {
        const out = { header: undefined, strokes: [], boxes: [], still: false, thumb: null };
        A.get( 'pages', id, ( h ) => { out.header = h; } );
        A.range( 'blobs', 'stroke:' + pid + ':', ( r ) => { out.strokes = r; } );
        A.range( 'blobs', 'box:' + pid + ':', ( r ) => { out.boxes = r; } );
        A.get( 'blobs', 'still:' + pid, ( r ) => { out.still = !! r; } );
        A.get( 'blobs', 'thumb:' + pid, ( r ) => { out.thumb = r || null; } );
        A.done( out );
      } );
    } catch ( e ) { unavailable = true; /* memory's copy below, marked */ }
    let header = this._headers.get( id ) || null;
    if ( got.header !== undefined ) {
      if ( checkHeader( got.header ) ) { this._seeHeader( got.header ); header = mergeHeader( header, got.header ).record; this._headers.set( id, header ); } else this._bump( 'damaged' );
    }
    for ( const s of got.strokes ) { if ( checkStroke( s ) && s.page === id ) { this._see( s.hlc ); this._memStroke( s ); } else this._bump( 'damaged' ); }
    if ( ! this._strokes.has( id ) ) this._strokes.set( id, new Map() );
    const strokes = [ ...this._strokes.get( id ).values() ].sort( ( a, b ) => cmp( a.hlc, b.hlc ) ).map( clone );
    for ( const b of got.boxes || [] ) { if ( checkBox( b ) && b.page === id ) { this._see( b.hlc ); this._memBox( b ); } else this._bump( 'damaged' ); }
    if ( ! this._boxes.has( id ) ) this._boxes.set( id, new Map() );
    const allBoxes = [ ...this._boxes.get( id ).values() ].sort( ( a, b ) => cmp( a.hlc, b.hlc ) ).map( clone );
    const marks = clone( header ? header.marks : {} );
    // boxes: shown now (pass 6); allBoxes: every version kept (history, tests)
    return { header: clone( header ), strokes, marks, count: strokes.length, boxes: currentBoxes( allBoxes, marks ), allBoxes, hasStill: got.still, thumb: got.thumb, unavailable };
  }
  // a stored still or thumbnail record ('still:<page id>' or 'thumb:<page id>'), or null (absent,
  // another key, or the read failed or ran past its deadline); in the fallback, memory's copy
  async readBlob( key ) {
    if ( typeof key !== 'string' || ! /^(still|thumb|pic):/.test( key ) ) return null;
    try {
      if ( ! this._fallback ) await this._ensureOpen( this._openMs );
      const r = await this._run( this._b, [ 'blobs' ], 'readonly', ( A ) => A.get( 'blobs', key, ( x ) => A.done( x ) ), this._openMs );
      if ( key.indexOf( 'pic:' ) === 0 ) {
        if ( checkPic( r ) ) { this._pics.set( r.id, r ); return r; }
        if ( r !== undefined && r !== null ) this._bump( 'damaged' );
        return this._pics.get( key ) || null;
      }
      return isPlain( r ) ? r : null;
    } catch ( e ) { return key.indexOf( 'pic:' ) === 0 ? this._pics.get( key ) || null : null; }
  }
  // 2026-12-16 (his ask: search inside notes): the words of every text box and sticky note shown
  // now, by page id ({ 'page:x': 'words ...' }); memory's copy when the store cannot be read
  async boxWords() {
    try {
      if ( ! this._fallback ) await this._ensureOpen( this._openMs );
      const all = await this._run( this._b, [ 'blobs' ], 'readonly', ( A ) => A.range( 'blobs', 'box:', ( r ) => A.done( r ) ), this._openMs );
      for ( const b of all || [] ) if ( checkBox( b ) ) { this._see( b.hlc ); this._memBox( b ); }
    } catch ( e ) { /* memory's copy */ }
    const out = {};
    for ( const [ id, m ] of this._boxes ) {
      const h = this._headers.get( id );
      const words = currentBoxes( [ ...m.values() ], h ? h.marks : {} ).map( ( b ) => b.text || '' ).filter( ( x ) => x.trim() ).join( ' ' );
      if ( words ) out[ id ] = words;
    }
    return out;
  }
  // the pages that have stored strokes but no valid header (damaged or never arrived): My notes
  // lists them under the retired parts as page_label, on a plain background (2.10, 4.8, 4.9)
  async pagesWithoutHeader() {
    const ids = new Set();
    try {
      if ( ! this._fallback ) await this._ensureOpen( this._openMs );
      const keys = await this._run( this._b, [ 'blobs' ], 'readonly', ( A ) => A.keys( 'blobs', ( k ) => A.done( k ) ) );
      for ( const k of keys ) { const m = /^(?:stroke|box):([0-9a-z][0-9a-z-]*):/.exec( k ); if ( m ) ids.add( 'page:' + m[ 1 ] ); }
    } catch ( e ) { /* memory's copy below */ }
    for ( const id of this._strokes.keys() ) if ( this._strokes.get( id ).size ) ids.add( id );
    for ( const id of this._boxes.keys() ) if ( this._boxes.get( id ).size ) ids.add( id );
    return [ ...ids ].filter( ( id ) => ! this._headers.has( id ) ).sort();
  }
  // the number of stored strokes (Q41: counted over the stroke keys, no ink read)
  async strokeCount() {
    try {
      if ( ! this._fallback ) await this._ensureOpen( this._openMs );
      return await this._run( this._b, [ 'blobs' ], 'readonly', ( A ) => { A.count( 'blobs', 'stroke:', ( n ) => A.done( n ) ); } );
    } catch ( e ) { let n = 0; for ( const m of this._strokes.values() ) n += m.size; return n; }
  }

  // ---- the save file (4.8)

  // Builds the notes part (from the database merged with memory), checked record by record: a
  // record or pack that fails is left out and counted. Resolves the part as a list of strings.
  async buildNotesPart() {
    const gen = this._gen = ( this._gen || 0 ) + 1;
    try {
      const b = await this._buildInner();
      if ( gen === this._gen ) this._built = b;
      return b;
    } catch ( e ) {
      // a failure of the notes part never stops the progress (4.8)
      if ( gen === this._gen ) this._built = { failed: true, parts: null, left: 0 };
      return this._built;
    }
  }
  // Q41 (a): when the Display menu opens, the notes part is built at once below 30,000 stored
  // strokes; above, the first tap on the save row builds it. A notes write that lands while the
  // menu is open starts the build again.
  async menuOpened() {
    this._menu = true;
    const n = await this.strokeCount();
    this._menuBuild = n < BUILD_AT_OPEN_MAX;
    if ( this._menuBuild ) await this.buildNotesPart();
    return { count: n, built: this._menuBuild };
  }
  menuClosed() { this._menu = false; this._menuBuild = false; this._built = null; this._gen = ( this._gen || 0 ) + 1; }
  _stale() {
    this._built = null;
    this._gen = ( this._gen || 0 ) + 1;
    if ( this._menu && this._menuBuild ) this.buildNotesPart();
  }
  async _buildInner() {
    let got = { notes: [], pages: [], strokes: [], boxes: [], thumbs: [], pics: [], diag: [] };
    if ( ! this._fallback ) {
      // the database read, tried once more on a reopened connection; failing twice it throws, so
      // the save goes without the notes part (save_notes_left_out), never a part from memory
      // alone that could miss pages not opened in this visit (K13)
      const read = () => this._run( this._b, [ 'items', 'pages', 'blobs', 'meta' ], 'readonly', ( A ) => {
          const out = { notes: [], pages: [], strokes: [], boxes: [], thumbs: [], pics: [], diag: [] };
          A.range( 'items', 'note:', ( r ) => { out.notes = r; } );
          A.range( 'pages', 'page:', ( r ) => { out.pages = r; } );
          A.range( 'blobs', 'stroke:', ( r ) => { out.strokes = r; } );
          A.range( 'blobs', 'box:', ( r ) => { out.boxes = r; } );
          A.range( 'blobs', 'thumb:', ( r ) => { out.thumbs = r; } );
          A.range( 'blobs', 'pic:', ( r ) => { out.pics = r; } );
          A.range( 'meta', 'diag:', ( r ) => { out.diag = r; } );
          A.done( out );
        } );
      try {
        await this._ensureOpen( this._openMs );
        got = await read();
      } catch ( e ) {
        this._bump( 'retry' );
        this._b.close();
        await this._ensureOpen( this._retryMs );
        got = await read();
      }
    } else {
      // the fallback: memory alone (its backend holds everything of the visit)
      const d = this._b.data;
      got = { notes: [ ...d.items.values() ].filter( ( r ) => isPlain( r ) && String( r.id ).indexOf( 'note:' ) === 0 ), pages: [ ...d.pages.values() ],
        strokes: [ ...d.blobs.values() ].filter( ( r ) => isPlain( r ) && r.type === 'stroke' ), boxes: [ ...d.blobs.values() ].filter( ( r ) => isPlain( r ) && r.type === 'box' ), thumbs: [ ...d.blobs.values() ].filter( ( r ) => isPlain( r ) && r.type === 'thumb' ),
        pics: [ ...d.blobs.values() ].filter( ( r ) => isPlain( r ) && r.type === 'pic' ), diag: [] };
    }
    let left = 0;
    const notes = new Map();
    for ( const r of got.notes ) { if ( checkNote( r ) ) notes.set( r.id, r ); else this._bump( 'damaged' ); }
    for ( const r of this._notes.values() ) notes.set( r.id, mergeNote( notes.get( r.id ), r ).record );
    const pages = new Map();
    for ( const h of got.pages ) { if ( checkHeader( h ) ) pages.set( h.id, h ); else this._bump( 'damaged' ); }
    for ( const h of this._headers.values() ) pages.set( h.id, mergeHeader( pages.get( h.id ), h ).record );
    const ink = new Map();
    const addS = ( s ) => { let m = ink.get( s.page ); if ( ! m ) { m = new Map(); ink.set( s.page, m ); } if ( ! m.has( s.id ) ) m.set( s.id, s ); };
    for ( const s of got.strokes ) { if ( checkStroke( s ) ) addS( s ); else this._bump( 'damaged' ); }
    for ( const m of this._strokes.values() ) for ( const s of m.values() ) if ( checkStroke( s ) ) addS( s );
    const texts = [ ...notes.values() ].filter( ( r ) => checkNote( r ) || ( left ++, false ) ).sort( ( a, b ) => ( a.id < b.id ? - 1 : 1 ) );
    const heads = [ ...pages.values() ].filter( ( h ) => checkHeader( h ) || ( left ++, false ) ).sort( ( a, b ) => ( a.id < b.id ? - 1 : 1 ) );
    const inkParts = [];
    for ( const pid of [ ...ink.keys() ].sort() ) {
      let list = [ ...ink.get( pid ).values() ];
      let bytes = null;
      // the self-check: the pack must read back to the same strokes; a stroke that cannot be
      // packed is left out (counted), the rest of the page is kept
      try { bytes = packPage( list, cmp ); } catch ( e ) {
        const ok = list.filter( ( s ) => { try { packPage( [ s ], cmp ); return true; } catch ( x ) { left ++; return false; } } );
        list = ok;
        try { bytes = list.length ? packPage( list, cmp ) : null; } catch ( x ) { bytes = null; }
      }
      if ( ! bytes ) continue;
      const back = unpackPage( bytes, pid );
      if ( ! back || back.length !== list.length || ! back.every( checkStroke ) ) { left += list.length; continue; }
      inkParts.push( JSON.stringify( { page: pid, b64: toB64( bytes ) } ) );
    }
    const boxMap = new Map();
    for ( const b of got.boxes || [] ) { if ( checkBox( b ) ) boxMap.set( b.id, b ); else this._bump( 'damaged' ); }
    for ( const m of this._boxes.values() ) for ( const b of m.values() ) if ( checkBox( b ) && ! boxMap.has( b.id ) ) boxMap.set( b.id, b );
    const boxes = [ ...boxMap.values() ].sort( ( a, b ) => ( a.id < b.id ? - 1 : 1 ) );
    // the pictures: every one stored (a deleted picture's box can come back), read back through its check
    const picMap = new Map();
    for ( const r of got.pics || [] ) { if ( checkPic( r ) ) picMap.set( r.id, r ); else this._bump( 'damaged' ); }
    for ( const r of this._pics.values() ) if ( checkPic( r ) && ! picMap.has( r.id ) ) picMap.set( r.id, r );
    const pics = [];
    for ( const r of [ ...picMap.values() ].sort( ( a, b ) => ( a.id < b.id ? - 1 : 1 ) ) ) {
      const e = { id: r.id, page: r.page, hlc: r.hlc, w: r.w, h: r.h, b64: toB64( r.jpeg ) };
      if ( okPicView( r.view ) ) e.view = r.view;
      if ( checkPicEntry( e ) ) pics.push( e ); else left ++;
    }
    const thumbs = [];
    for ( const t of got.thumbs ) {
      const h = pages.get( t.page );
      if ( ! h || ! h.bg || h.bg.kind !== 'view' || ! ( t.jpeg instanceof Uint8Array ) ) continue;
      const e = { page: t.page, made: t.made, b64: toB64( t.jpeg ) };
      if ( checkThumbEntry( e ) ) thumbs.push( e ); else left ++;
    }
    const diags = new Map();
    for ( const d of got.diag ) if ( checkDiag( d ) ) diags.set( d.id, d );
    if ( left ) this._bump( 'left_out', left );
    const mine = clone( this._diag );
    const had = diags.get( mine.id );
    if ( had ) for ( const k of Object.keys( had.c ) ) mine.c[ k ] = Math.max( mine.c[ k ] || 0, had.c[ k ] );
    diags.set( mine.id, mine );
    const parts = [ '{"v":1,"dev":' + JSON.stringify( this.dev ) + ',"texts":' + JSON.stringify( texts ) + ',"pages":' + JSON.stringify( heads ) + ',"ink":[' ];
    inkParts.forEach( ( s, i ) => parts.push( ( i ? ',' : '' ) + s ) );
    parts.push( '],"boxes":' + JSON.stringify( boxes ) + ',"thumbs":' + JSON.stringify( thumbs ) + ( pics.length ? ',"pics":' + JSON.stringify( pics ) : '' ) + ',"diag":' + JSON.stringify( [ ...diags.values() ].sort( ( a, b ) => ( a.id < b.id ? - 1 : 1 ) ) ) + '}' );
    // in the fallback the part holds only what this visit's memory has: the save says so (R13)
    return { parts, left, partial: !! this._fallback };
  }
  // A test hook and the page's: let go of a built part (the menu closed)
  dropBuilt() { this._built = null; }
  builtReady() { return !! this._built; }

  // The save in the tap (4.8 step 3 and 4), nothing awaited before the share. env: { navigator,
  // document, window, File, Blob, URL, store }. Resolves { result, line, notes, file }:
  // result 'share' | 'cancelled' | 'download' | 'no_share' | 'failed' | 'preparing'.
  saveFile( env ) {
    const e = env || {};
    const g = globalThis;
    const nav = e.navigator || g.navigator, doc = e.document || g.document, win = e.window || g;
    const F = e.File || g.File, B = e.Blob || g.Blob, U = e.URL || g.URL;
    const store = e.store || this._store;
    if ( ! this._built ) {
      // nothing built yet (Q41 above the threshold): this tap starts the build
      this.buildNotesPart().catch( () => {} );
      return Promise.resolve( { result: 'preparing', line: 'save_preparing', notes: false } );
    }
    let exp, text, line = null, notes = true;
    try {
      exp = store.exportFile();
      if ( ! parseFile( exp.text ).ok ) throw new Error( 'export does not parse' );
    } catch ( x ) { return Promise.resolve( { result: 'failed', line: 'save_failed', notes: false } ); }
    let parts;
    try {
      if ( this._built.failed || ! this._built.parts ) throw new Error( 'no notes part' );
      const t = exp.text;
      if ( t.charAt( t.length - 1 ) !== '}' ) throw new Error( 'export shape' );
      parts = [ t.slice( 0, - 1 ) + ',"notes":' ].concat( this._built.parts, [ '}' ] );
      text = null;
    } catch ( x ) { parts = [ exp.text ]; line = 'save_notes_left_out'; notes = false; }
    // memory alone (the database would not open): what memory holds goes in, never as a full file
    if ( notes && this._built.partial ) { line = 'save_notes_left_out'; notes = false; }
    void text;
    const name = notesFileName( this._now() );
    let file = null;
    try { file = new F( parts, name, { type: 'application/json' } ); } catch ( x ) { file = null; }
    const standalone = isStandalone( win );
    const download = () => {
      if ( standalone ) return 'no_share';
      try {
        const url = U.createObjectURL( new B( parts, { type: 'application/json' } ) );
        const a = doc.createElement( 'a' );
        a.href = url; a.download = name; a.rel = 'noopener'; a.style.display = 'none';
        doc.body.appendChild( a );
        a.click();
        a.remove();
        setTimeout( () => { try { U.revokeObjectURL( url ); } catch ( z ) { /* gone */ } }, 60000 );
        return 'download';
      } catch ( z ) { return 'failed'; }
    };
    const fin = ( result ) => ( { result, line: result === 'no_share' ? 'save_no_share' : result === 'failed' ? 'save_failed' : line, notes, file, parts } );
    let can = false;
    try { can = !! ( file && nav && nav.share && nav.canShare && nav.canShare( { files: [ file ] } ) ); } catch ( x ) { can = false; }
    if ( ! can ) return Promise.resolve( fin( download() ) );
    let p;
    try { p = nav.share( { files: [ file ] } ); } catch ( x ) { return Promise.resolve( fin( download() ) ); }
    return Promise.resolve( p ).then( () => fin( 'share' ), ( x ) => fin( x && x.name === 'AbortError' ? 'cancelled' : download() ) );
  }

  // ---- the load (4.8)

  loadFile( file, store ) { return readFileText( file ).then( ( t ) => this.loadText( t, store ), () => ( { ok: false, lines: [ 'load_bad' ], why: 'read' } ) ); }
  // Resolves { ok, lines, why, n, t, p, s }
  async loadText( text, store0 ) {
    const store = store0 || this._store;
    let d;
    try { d = JSON.parse( String( text ) ); } catch ( e ) { return { ok: false, lines: [ 'load_bad' ], why: 'not json' }; }
    if ( ! isPlain( d ) ) return { ok: false, lines: [ 'load_bad' ], why: 'format' };
    let chk = null;
    if ( 'notes' in d ) {
      chk = checkNotesPart( d.notes );
      if ( ! chk.ok ) return { ok: false, lines: [ chk.why === 'newer' ? 'load_newer' : 'load_bad' ], why: chk.why };
    }
    const prog = Object.assign( {}, d );
    delete prog.notes;
    const ptext = JSON.stringify( prog );
    if ( ! parseFile( ptext ).ok ) return { ok: false, lines: [ 'load_bad' ], why: 'progress' };
    const pr = await store.loadText( ptext );
    if ( ! pr.ok ) return { ok: false, lines: [ 'load_bad' ], why: pr.why };
    const out = { ok: true, n: pr.added, t: 0, p: 0, s: 0, why: null, lines: [] };
    let partial = false;
    if ( chk ) {
      try { await this._mergeNotesPart( d.notes, chk.ink, out, chk.boxes, chk.pics ); } catch ( e ) { partial = true; out.why = errName( e ); }
    }
    const notesAdded = out.t + out.p + out.s;
    if ( partial ) out.lines = out.n >= 1 ? [ 'load_done', 'load_partial' ] : [ 'load_partial' ];
    else if ( out.n >= 1 ) out.lines = notesAdded >= 1 ? [ 'load_done', 'load_notes_added' ] : [ 'load_done' ];
    else out.lines = notesAdded >= 1 ? [ 'load_notes_added' ] : [ 'load_none' ];
    this._stale();
    this._emit( { kind: 'load', id: null } );
    return out;
  }
  async _mergeNotesPart( n, ink, out, boxes0, pics0 ) {
    const boxes = boxes0 || [], pics = pics0 || [];
    for ( const r of pics ) this._see( r.hlc );
    for ( const b of boxes ) this._see( b.hlc );
    for ( const r of n.texts ) this._seeNote( r );
    for ( const h of n.pages ) this._seeHeader( h );
    for ( const e of ink ) for ( const s of e.strokes ) this._see( s.hlc );
    for ( const t of n.thumbs ) this._see( t.made );
    const run = async ( names, fn ) => {
      if ( this._fallback ) return this._b.run( names, 'readwrite', fn );
      try { await this._ensureOpen( this._openMs ); return await this._timed( { key: '-', kind: 'load' }, this._b.run( names, 'readwrite', fn ) ); } catch ( e ) {
        this._b.close();
        await this._ensureOpen( this._retryMs );
        return this._timed( { key: '-', kind: 'load' }, this._b.run( names, 'readwrite', fn ) );
      }
    };
    for ( let i = 0; i < n.texts.length; i += LOAD_BATCH ) {
      const res = await run( [ 'items', 'meta' ], ( A ) => this._opMergeNotes( A, n.texts.slice( i, i + LOAD_BATCH ), out ) );
      for ( const r of res.notes ) this._notes.set( r.id, mergeNote( this._notes.get( r.id ), r ).record );
    }
    // the pictures before the boxes that show them (one at a time: each may be large)
    for ( const r of pics ) {
      await run( [ 'blobs' ], ( A ) => {
        A.get( 'blobs', r.id, ( have ) => {
          if ( have === undefined ) { A.put( 'blobs', r ); if ( out ) out.s ++; }
          else if ( ! checkPic( have ) ) { this._damaged( A, r.id, have ); A.put( 'blobs', r ); if ( out ) out.s ++; }
          else if ( ! same( have, r ) ) this._bump( 'file_clash' );
          A.done( {} );
        } );
      } );
      if ( ! this._pics.has( r.id ) ) this._pics.set( r.id, r );
    }
    const byPage = new Map();
    for ( const h of n.pages ) byPage.set( h.id, { header: h, strokes: [], boxes: [] } );
    for ( const e of ink ) { const x = byPage.get( e.page ) || { header: null, strokes: [], boxes: [] }; x.strokes = e.strokes; byPage.set( e.page, x ); }
    for ( const b of boxes ) { const x = byPage.get( b.page ) || { header: null, strokes: [], boxes: [] }; x.boxes.push( b ); byPage.set( b.page, x ); }
    for ( const [ id, x ] of byPage ) {
      const res = await run( [ 'pages', 'blobs', 'meta' ], ( A ) => this._opMergePage( A, x.header, x.strokes, out, x.boxes ) );
      if ( res.header ) this._headers.set( id, mergeHeader( this._headers.get( id ), res.header ).record );
      if ( this._strokes.has( id ) ) for ( const s of x.strokes ) this._memStroke( s );
      if ( this._boxes.has( id ) ) for ( const b of x.boxes ) this._memBox( b );
      if ( this._fallback ) this._held = true;
    }
    for ( const t of n.thumbs ) {
      const h = this._headers.get( t.page );
      if ( ! h || ! h.bg || h.bg.kind !== 'view' ) continue;
      const rec = { id: 'thumb:' + pageIdOf( t.page ), type: 'thumb', v: 1, page: t.page, made: t.made, jpeg: fromB64( t.b64 ) };
      try { await run( [ 'blobs' ], ( A ) => this._opThumb( A, rec ) ); } catch ( e ) { /* a thumbnail is rebuilt */ }
    }
    if ( n.diag.length ) {
      try {
        await run( [ 'meta' ], ( A ) => {
          for ( const dg of n.diag ) {
            A.get( 'meta', dg.id, ( had ) => {
              const rec = clone( dg );
              if ( checkDiag( had ) ) for ( const k of Object.keys( had.c ) ) rec.c[ k ] = Math.max( rec.c[ k ] || 0, had.c[ k ] );
              if ( dg.dev === this.dev ) for ( const k of Object.keys( rec.c ) ) this._diag.c[ k ] = Math.max( this._diag.c[ k ] || 0, rec.c[ k ] );
              if ( ! same( rec, had ) ) A.put( 'meta', rec );
            } );
          }
          A.done( {} );
        } );
      } catch ( e ) { /* counters only */ }
    }
  }
  _opMergeNotes( A, list, out ) {
    const res = { notes: [] };
    A.done( res );
    for ( const R of list ) {
      A.get( 'items', R.id, ( L0 ) => {
        let L = L0;
        if ( L !== undefined && ! checkNote( L ) ) { this._damaged( A, R.id, L ); L = undefined; }
        const m = mergeNote( L, R );
        if ( m.changed ) { A.put( 'items', m.record ); if ( m.fresh && out ) out.t ++; }
        if ( m.record ) res.notes.push( m.record );
      } );
    }
  }
  // one page whole: its strokes (put before the header), then the header
  _opMergePage( A, header, strokes, out, boxes0 ) {
    const res = { header: null };
    A.done( res );
    let top = null;
    const boxes = boxes0 || [];
    for ( const b of boxes ) {
      top = maxN( top, b.hlc );
      A.get( 'blobs', b.id, ( have ) => {
        if ( have === undefined ) { A.put( 'blobs', b ); if ( out ) out.s ++; } else if ( ! checkBox( have ) ) { this._damaged( A, b.id, have ); A.put( 'blobs', b ); if ( out ) out.s ++; } else if ( ! same( have, b ) ) { this._bump( 'file_clash' ); }
      } );
    }
    for ( const s of strokes ) {
      top = maxN( top, s.hlc );
      A.get( 'blobs', s.id, ( have ) => {
        if ( have === undefined ) { A.put( 'blobs', s ); if ( out ) out.s ++; } else if ( ! checkStroke( have ) ) { this._damaged( A, s.id, have ); A.put( 'blobs', s ); if ( out ) out.s ++; } else if ( ! same( have, s ) ) { this._bump( 'file_clash' ); }
      } );
    }
    const id = header ? header.id : ( strokes.length ? strokes[ 0 ].page : boxes.length ? boxes[ 0 ].page : null );
    if ( ! id ) return;
    A.get( 'pages', id, ( L0 ) => {
      let L = L0;
      if ( L !== undefined && ! checkHeader( L ) ) { this._damaged( A, id, L ); L = undefined; }
      let m;
      if ( header ) { m = mergeHeader( L, header ); if ( m.clash ) this._bump( 'file_clash' ); if ( ! L && out ) out.p ++; } else m = { record: L ? clone( L ) : null, changed: false };
      if ( m.record && top && cmp( top, m.record.last ) > 0 ) { m.record.last = top; m.changed = true; }
      if ( m.record && m.changed ) A.put( 'pages', m.record );
      res.header = m.record;
    } );
  }

  // ---- her keep request (Q27)

  _maybePersist() {
    if ( this._want === 'memory' || this._fallback ) return;
    if ( this._granted === false ) this._bump( 'persist' );
    if ( this._persistAsked ) return;
    this._persistAsked = true;
    const st = 'storage' in this._o ? this._o.storage : ( globalThis.navigator && globalThis.navigator.storage );
    let p1 = null;
    try { p1 = this._store ? this._store.meta( 'persist' ) : null; } catch ( e ) { p1 = null; }
    const granted = ( p1 && p1.answer === 'granted' );
    ( async () => {
      let mine = null;
      try { mine = await this._run( this._b, [ 'meta' ], 'readonly', ( A ) => A.get( 'meta', 'notes_persist', ( r ) => A.done( r ) ) ); } catch ( e ) { mine = null; }
      this._granted = granted || !! ( mine && mine.answer === 'granted' );
      if ( ! this._granted ) this._bump( 'persist' );
      if ( ( p1 && p1.answer ) || ( mine && mine.answer ) ) return;
      let answer = 'unsupported';
      try { if ( st && typeof st.persist === 'function' ) answer = ( await st.persist() ) ? 'granted' : 'denied'; } catch ( e ) { answer = 'denied'; }
      this._persistAnswer = answer;
      const rec = { id: 'notes_persist', asked: studyDay( this._now(), this._zone ), answer };
      try { await this._direct( 'persist', [ 'meta' ], ( A ) => { A.put( 'meta', rec ); A.done( {} ); } ); } catch ( e ) { this._persistAsked = false; }
    } )();
  }

  // ---- other tabs (4.9)

  _channel() {
    const BC = 'BroadcastChannel' in this._o ? this._o.BroadcastChannel : globalThis.BroadcastChannel;
    if ( typeof BC !== 'function' || this._want === 'memory' ) return;
    try {
      this._bc = new BC( this._o.channel || CHANNEL );
      this._bc.onmessage = ( ev ) => { const m = ev && ev.data; if ( isPlain( m ) ) this._reread( m ); };
    } catch ( e ) { this._bc = null; }
  }
  async _reread( m ) {
    try {
      if ( this._fallback ) return;
      await this._ensureOpen( this._openMs );
      if ( m.kind === 'note' && typeof m.id === 'string' ) {
        const r = await this._run( this._b, [ 'items' ], 'readonly', ( A ) => A.get( 'items', m.id, ( x ) => A.done( x ) ) );
        if ( checkNote( r ) ) { this._seeNote( r ); this._notes.set( r.id, mergeNote( this._notes.get( r.id ), r ).record ); }
      } else if ( m.kind === 'page' && typeof m.id === 'string' ) {
        if ( this._strokes.has( m.id ) ) await this.readPage( m.id ); else {
          const h = await this._run( this._b, [ 'pages' ], 'readonly', ( A ) => A.get( 'pages', m.id, ( x ) => A.done( x ) ) );
          if ( checkHeader( h ) ) { this._seeHeader( h ); this._headers.set( h.id, mergeHeader( this._headers.get( h.id ), h ).record ); }
        }
      } else if ( m.kind === 'device' ) {
        const r = await this._run( this._b, [ 'meta' ], 'readonly', ( A ) => A.get( 'meta', 'notes_device', ( x ) => A.done( x ) ) );
        if ( isPlain( r ) ) this._device = Object.assign( {}, r, { pencil: !! ( r.pencil || ( this._device && this._device.pencil ) ) } );
      } else await this._readAll( this._b );
      this._stale();
      this._emit( m );
    } catch ( e ) { /* read again at the next message or return to the page */ }
  }
  _emit( m ) { for ( const f of this._fns ) { try { f( m ); } catch ( e ) { /* the page's problem */ } } }

  // ---- page listeners: the counters and (without BroadcastChannel) the reading on return; the
  // kept queue's listeners exist only while something is kept (as store.js's D21)

  _listenAlways() {
    const doc = this._doc, win = this._win;
    this._always = ( ev ) => {
      let hidden = !! ev && ev.type === 'pagehide';
      if ( ! hidden ) { try { hidden = !! doc && doc.visibilityState === 'hidden'; } catch ( e ) { hidden = false; } }
      // the counters wait for the end of this task: a stroke ended by the same hide makes its
      // transaction first (they share meta; K20)
      if ( ev && ev.type === 'pagehide' ) this._leaseGone();
      if ( hidden ) { this._lostCheck(); later( () => this.writeDiag() ); return; }
      if ( ! this._bc && ev && ev.type === 'visibilitychange' ) this._reread( { kind: 'all', id: null } );
    };
    try { if ( doc && doc.addEventListener ) doc.addEventListener( 'visibilitychange', this._always ); } catch ( e ) { /* no page */ }
    try { if ( win && win.addEventListener ) win.addEventListener( 'pagehide', this._always ); } catch ( e ) { /* no page */ }
  }
  // R16: a database closed under the page (deleted, versionchange) is opened again at hide,
  // pagehide and right after the versionchange: a lost one gets memory written back
  _lostCheck() {
    const b = this._idbB;
    if ( this._closed || this._fallback || ! b || this._b !== b ) return;
    if ( b.isOpen() && ! b.needBack ) return;
    this._lostDue = true;
    this._ensureOpen( this._retryMs ).then( () => { this._lostDue = false; this._tell(); }, () => this._tell() );
  }
  // B3: every change of the status the page shows (notSaved, spaceLow, pending > 0, unreadable,
  // fallback), in either direction, reaches the onChange listeners as { kind: 'status', id: null,
  // status } (the page shows or clears its lines without asking)
  _tell() {
    if ( ! this._closed ) {
      const s = this.status();
      const k = [ s.notSaved, s.spaceLow, s.pending > 0, s.unreadable, s.fallback, s.journal ].join( ',' );
      if ( k !== this._lastStatus ) { this._lastStatus = k; this._emit( { kind: 'status', id: null, status: s } ); }
    }
    this._keepTrying();
  }
  _keepTrying() {
    const s = this.status();
    const want = ! this._closed && ( s.kept > 0 || ( this._fallback && this._held ) || !! ( this._idbB && this._idbB.needBack && this._idbB.backFails > 0 ) || !! this._lostDue );
    if ( want && this._timer === null ) {
      try { this._timer = this._setT( () => { this._timer = null; this._tryNow(); }, this._every ); } catch ( e ) { this._timer = null; }
    }
    if ( ! want && this._timer !== null ) { const id = this._timer; this._timer = null; try { this._clearT( id ); } catch ( e ) { /* gone */ } }
    if ( want !== !! this._hideOn ) this._listen( want );
  }
  _tryNow() {
    if ( this._closed || this._trying ) { this._keepTrying(); return; }
    this._trying = true;
    const end = () => { this._trying = false; this._keepTrying(); };
    this.flushKept().then( end, end );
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

  // the database let go, the timers and listeners gone
  close() {
    this._closed = true;
    this._keepTrying();
    if ( this._diagTimer !== null ) { try { this._clearT( this._diagTimer ); } catch ( e ) { /* gone */ } this._diagTimer = null; }
    if ( this._beatTimer !== null ) { try { this._clearT( this._beatTimer ); } catch ( e ) { /* gone */ } this._beatTimer = null; }
    this._leaseGone();
    try { if ( this._doc && this._doc.removeEventListener ) this._doc.removeEventListener( 'visibilitychange', this._always ); } catch ( e ) { /* no page */ }
    try { if ( this._win && this._win.removeEventListener ) this._win.removeEventListener( 'pagehide', this._always ); } catch ( e ) { /* no page */ }
    if ( this._bc ) { try { this._bc.close(); } catch ( e ) { /* gone */ } this._bc = null; }
    if ( this._b ) this._b.close();
  }
}

// re-exported for the page (one place to import from)
export { fileName };
