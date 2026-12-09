// The note page (stage 3a, STAGE3A-SPEC 2.5): the drawing screen over the whole window. It hosts
// ink.js, hands every stroke and mark to the notes store at once, and hides the 3D view while it
// is open. One page is open at a time.
import { Ink, PALETTE, TAPE, K as INK } from './ink.js';
import { packPoints, unpackPoints } from './notes_pack.js';
import { PAGE_SOON, PAGE_FULL, shownDeleted } from './notes_store.js';
import { compareHlc } from './review.js';
import { t, fill, nameOf } from './i18n.js';
import { notice } from './ui.js';
import { takeStill, currentView, showView, canTakeStill, modelVersion, dataUrlBytes, bytesUrl } from './still.js';
import { openShare, makePicture, shareFileName, shareWays } from './notes_share.js';

export const BLANK_SHEET = { w: 810, h: 1146 }; // a blank, lined or grid page (an A-paper shape)
export const ONE_ROW_MIN = 760; // from this window width the header and the tools share one row (the iPad upright: 810)
const PEN_KEYS = { colours: [ 'colour_black', 'colour_blue', 'colour_red', 'colour_green', 'colour_white', 'colour_orange', 'colour_purple', 'colour_pen_pink' ], widths: [ 'width_fine', 'width_medium', 'width_bold' ] };
const BASE_TOOLS = [ 'pen', 'highlighter', 'eraser' ], TOOLS = [ 'pen', 'highlighter', 'eraser', 'select', 'tape' ];
const SHAPE_KEYS = { leader: 'add_leader', line: 'shape_line', arrow: 'shape_arrow', ellipse: 'shape_ellipse', box: 'shape_box' };
const WHITE = 4, QUICK = 4;
const HL_KEYS = { colours: [ 'colour_yellow', 'colour_hl_green', 'colour_pink' ], widths: [ 'width_hl_narrow', 'width_hl_wide' ] };

const $ = ( id ) => document.getElementById( id );
export function el( tag, cls, text ) {
  const e = document.createElement( tag );
  if ( cls ) e.className = cls;
  if ( text !== undefined && text !== null ) e.textContent = text;
  return e;
}
export function button( cls, label ) {
  const b = el( 'button', cls );
  b.type = 'button';
  if ( label ) { b.setAttribute( 'aria-label', label ); b.title = label; }
  return b;
}
// the page's small pictures: 24 x 24, drawn with the text colour, as the app's other icons
const ICONS = {
  back: '<path d="M14.5 5.5 8 12l6.5 6.5"/>',
  more: '<g fill="currentColor" stroke="none"><circle cx="5.5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="18.5" cy="12" r="1.7"/></g>',
  share: '<path d="M12 15V4"/><path d="M8 7.5l4-4 4 4"/><path d="M6.5 11.5v7A1.5 1.5 0 0 0 8 20h8a1.5 1.5 0 0 0 1.5-1.5v-7"/>',
  pen: '<path d="M4.5 19.5l1-4.2L16.2 4.6a1.9 1.9 0 0 1 2.7 0l.5.5a1.9 1.9 0 0 1 0 2.7L8.7 18.5z"/><path d="M14.3 6.5l3.2 3.2"/>',
  highlighter: '<path d="M9.2 13.6 15.6 5a1.4 1.4 0 0 1 1.9-.3l1.7 1.2a1.4 1.4 0 0 1 .3 1.9l-6.3 8.7z"/><path d="M9.2 13.6l-1.5 3.3 2.6 1.9 2.9-2.3"/><path d="M4 20.5h6.5"/>',
  eraser: '<path d="M9 19.5 4.3 14.8a1.6 1.6 0 0 1 0-2.2l8.3-8.3a1.6 1.6 0 0 1 2.2 0l4.9 4.9a1.6 1.6 0 0 1 0 2.2l-8.1 8.1z"/><path d="M8.6 8.4l7 7"/><path d="M9 19.5h10.5"/>',
  undo: '<path d="M8.5 6 4 10.5 8.5 15"/><path d="M4 10.5h10.2a4.8 4.8 0 0 1 0 9.6H11"/>',
  redo: '<path d="M15.5 6 20 10.5 15.5 15"/><path d="M20 10.5H9.8a4.8 4.8 0 0 0 0 9.6H13"/>',
  finger: '<path d="M9.5 12.5V5.6a1.6 1.6 0 0 1 3.2 0v5"/><path d="M12.7 10.3a1.5 1.5 0 0 1 3 0v1.2"/><path d="M15.7 11.2a1.5 1.5 0 0 1 3 0v3.6a6.2 6.2 0 0 1-6.2 6.2h-.6a5.4 5.4 0 0 1-4.4-2.3l-2.6-3.6a1.5 1.5 0 0 1 2.4-1.8l2.2 2.4"/>',
  close: '<path d="M6 6l12 12M18 6 6 18"/>',
  view: '<path d="M12 3.5 20 8v8l-8 4.5L4 16V8z"/><path d="M4 8l8 4.5L20 8M12 12.5v8"/>',
  plain: '<rect x="5.5" y="3.5" width="13" height="17" rx="1.6"/>',
  lined: '<rect x="5.5" y="3.5" width="13" height="17" rx="1.6"/><path d="M8.5 9h7M8.5 12.5h7M8.5 16h7"/>',
  grid: '<rect x="5.5" y="3.5" width="13" height="17" rx="1.6"/><path d="M5.5 9.2h13M5.5 14.8h13M10 3.5v17M14.2 3.5v17"/>',
  help: '<circle cx="12" cy="12" r="8.5"/><path d="M9.7 9.6a2.4 2.4 0 1 1 3.5 2.1c-.8.5-1.2 1-1.2 1.9"/><circle cx="12" cy="16.6" r="0.6" fill="currentColor"/>',
  restore: '<path d="M4.5 12a7.5 7.5 0 1 0 2.2-5.3"/><path d="M4.2 4.2v4.3h4.3"/>',
  trash: '<path d="M5 7h14M10 7V4.5h4V7M7 7l.8 12a1.5 1.5 0 0 0 1.5 1.4h5.4a1.5 1.5 0 0 0 1.5-1.4L17 7"/>',
  copy: '<rect x="8.5" y="8.5" width="11" height="11" rx="2"/><path d="M15.5 8.5V6a1.5 1.5 0 0 0-1.5-1.5H6A1.5 1.5 0 0 0 4.5 6v8A1.5 1.5 0 0 0 6 15.5h2.5"/>',
  download: '<path d="M12 4v11"/><path d="M8 11.5l4 4 4-4"/><path d="M5 19.5h14"/>',
  eye: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/>',
  save: '<path d="M12 4v10"/><path d="M8 10.5l4 4 4-4"/><path d="M5 15.5V18a1.5 1.5 0 0 0 1.5 1.5h11A1.5 1.5 0 0 0 19 18v-2.5"/>',
  open: '<path d="M4 18.5V7a1.5 1.5 0 0 1 1.5-1.5h3.6l2 2.2h7.4A1.5 1.5 0 0 1 20 9.2v1.3"/><path d="M4 18.5l2.2-6.6a1.5 1.5 0 0 1 1.4-1h12.2a1 1 0 0 1 1 1.3l-1.9 6.3z"/>',
  notes: '<path d="M6 4.5h9l3.5 3.5V19a1.5 1.5 0 0 1-1.5 1.5H6A1.5 1.5 0 0 1 4.5 19V6A1.5 1.5 0 0 1 6 4.5z"/><path d="M8.5 10h7M8.5 13.5h7M8.5 17h4"/>',
  plus: '<path d="M12 5.5v13M5.5 12h13"/>',
  select: '<path d="M12 5c4.4 0 8 2.5 8 5.6s-3.6 5.6-8 5.6-8-2.5-8-5.6S7.6 5 12 5z" stroke-dasharray="2.6 2.7"/><path d="M8.6 15.9c-.7 1.6.2 3.2 2 3.7"/>',
  tape: '<rect x="3.5" y="8" width="17" height="8" rx="1.5"/><path d="M8 16l3.6-8M12.6 16l3.6-8"/>',
  add: '<circle cx="12" cy="12" r="8.5"/><path d="M12 8v8M8 12h8"/>',
  line: '<path d="M5 19 19 5"/>',
  arrow: '<path d="M5 19 19 5"/><path d="M11.5 5H19v7.5"/>',
  ellipse: '<circle cx="12" cy="12" r="7.5"/>',
  box: '<rect x="4.5" y="6" width="15" height="12" rx="1"/>',
  leader: '<circle cx="6" cy="18" r="2.2" fill="currentColor"/><path d="M7.5 16.5 19 5"/>',
  next: '<path d="M9.5 5.5 16 12l-6.5 6.5"/>',
  label: '<rect x="4" y="4.5" width="7" height="15" rx="1.5"/><path d="M14 8h6M14 12h6M14 16h6"/>',
};
export function icon( name, size = 22 ) {
  const s = el( 'span', 'n-ico' );
  s.setAttribute( 'aria-hidden', 'true' );
  s.innerHTML = '<svg viewBox="0 0 24 24" width="' + size + '" height="' + size + '"><g fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">' + ICONS[ name ] + '</g></svg>';
  return s;
}

// a record of the blobs store by its key (a still, a thumbnail); null when it is not there
export async function readBlob( notes, key ) {
  try {
    if ( typeof notes.readBlob === 'function' ) return ( await notes.readBlob( key ) ) || null;
    return ( await notes._b.run( [ 'blobs' ], 'readonly', ( A ) => A.get( 'blobs', key, ( r ) => A.done( r || null ) ) ) ) || null;
  } catch ( e ) { return null; }
}

// the pages of a part that are not deleted, oldest first
export function livePages( notes, partId ) {
  return notes.pagesFor( partId ).filter( ( h ) => ! shownDeleted( h ) ).sort( ( a, b ) => compareHlc( a.created, b.created ) );
}
// a stored stroke as ink.js takes it, and back
export function toInk( s ) {
  return { hlc: s.hlc, tool: s.tool === 1 ? ( s.colour === TAPE ? 'tape' : 'highlighter' ) : 'pen', colour: s.colour, width: s.width, smooth: s.smooth, press: !! s.press, points: unpackPoints( s.pts, s.n ) || [] };
}
function toStore( s ) {
  // a tape goes into the store as a highlighter stroke with the colour byte TAPE (ink.js): the store's
  // checker, the file pack and an older page all take it as an ordinary stroke
  return { hlc: s.hlc, tool: s.tool === 'highlighter' || s.tool === 'tape' ? 1 : 0, colour: s.tool === 'tape' ? TAPE : s.colour, width: s.width, smooth: s.smooth, press: !! s.press, n: s.points.length, pts: packPoints( s.points ) };
}
const marksList = ( marks ) => Object.keys( marks || {} ).map( ( k ) => ( { stroke: k, del: !! marks[ k ].del, hlc: marks[ k ].hlc } ) );

// ---- the "label the diagram" page: the part's picture on paper, numbered pins at its landmarks,
// numbered empty lines. Stored as a view page (bg.kind 'view', so the store, the file and an older
// page take it) with bg.label = { layout, crop, pic, pins: [ { id, x, y } ], rows: [ { x, y, w } ] }
// in sheet units; its picture is the page's still.
const LABEL_MAX = 10;
export function labelRows( sheet, n, below, top ) {
  const rows = [];
  if ( ! below ) {
    const x = 400, w = sheet.w - 40 - x, step = Math.max( 60, Math.min( 104, ( sheet.h - 290 ) / n ) );
    for ( let i = 0; i < n; i ++ ) rows.push( { x, y: Math.round( 160 + i * step ), w } );
  } else {
    const per = Math.ceil( n / 2 ), w = ( sheet.w - 80 - 30 ) / 2, step = Math.max( 54, Math.min( 96, ( sheet.h - top - 150 ) / per ) );
    for ( let i = 0; i < n; i ++ ) rows.push( { x: 40 + ( i < per ? 0 : w + 30 ), y: Math.round( top + 44 + ( i % per ) * step ), w } );
  }
  return rows;
}
// the landmarks of a part that a label page can ask for (the ones her depth setting shows)
export function labelEntries( app, partId ) {
  const lm = app.landmarks;
  if ( ! lm || typeof lm.cardRows !== 'function' ) return [];
  try { return lm.cardRows( { id: partId } ).filter( ( e ) => lm.entitled( e ) ); } catch ( e ) { return []; }
}
function planLabel( app, part, sheet ) {
  const lm = app.landmarks, v = app.viewer, entries = labelEntries( app, part.id );
  const P = v.parts.get( part.id ), mesh = P && P.mesh;
  if ( ! entries.length || ! mesh || ! canTakeStill( app ) ) return null;
  const w = v.width, h = v.height, cam = v.camera.clone();
  cam.aspect = w / h; cam.clearViewOffset(); cam.updateProjectionMatrix(); cam.updateMatrixWorld( true );
  const proj = ( p ) => { const c = p.clone().project( cam ); return Number.isFinite( c.z ) && Math.abs( c.z ) <= 1 ? { u: ( c.x + 1 ) / 2, v: ( 1 - c.y ) / 2 } : null; };
  // the part's box in the view, with a margin: the picture's crop. It follows the part, not her zoom:
  // far away it is a small piece of the view, close up it may reach past the view's edges (the
  // picture is drawn for the crop alone, paintLabel)
  const g = mesh.geometry;
  if ( ! g.boundingBox ) g.computeBoundingBox();
  mesh.updateWorldMatrix( true, false );
  const bb = g.boundingBox, tmp = cam.position.clone();
  let u0 = Infinity, v0 = Infinity, u1 = - Infinity, v1 = - Infinity, cut = false;
  for ( const x of [ bb.min.x, bb.max.x ] ) for ( const y of [ bb.min.y, bb.max.y ] ) for ( const z of [ bb.min.z, bb.max.z ] ) {
    const q = proj( tmp.set( x, y, z ).applyMatrix4( mesh.matrixWorld ) );
    if ( ! q ) { cut = true; continue; }
    u0 = Math.min( u0, q.u ); u1 = Math.max( u1, q.u ); v0 = Math.min( v0, q.v ); v1 = Math.max( v1, q.v );
  }
  if ( ! ( u1 > u0 && v1 > v0 ) ) return null;
  const mu = ( u1 - u0 ) * 0.08, mv = ( v1 - v0 ) * 0.06;
  u0 -= mu; u1 += mu; v0 -= mv; v1 += mv;
  // a corner behind the eye (she is inside the part): keep to the view itself; and never a crop of no size or a huge one
  const lo = cut ? 0 : - 2, hi = cut ? 1 : 3;
  u0 = Math.max( lo, u0 ); u1 = Math.min( hi, u1 ); v0 = Math.max( lo, v0 ); v1 = Math.min( hi, v1 );
  if ( u1 - u0 < 0.0005 || v1 - v0 < 0.0005 ) return null;
  // the landmarks that show from here (inside the crop, not behind a bone)
  const eye = cam.getWorldPosition( cam.position.clone() ), meshes = typeof v.pickables === 'function' ? v.pickables() : [];
  let seen = [];
  for ( const e of entries ) {
    const p = lm.pins && lm.pins.worldPoint( e.id ), q = p && proj( p );
    if ( ! q || q.u < u0 || q.u > u1 || q.v < v0 || q.v > v1 ) continue;
    let hidden = false;
    try { hidden = !! lm.pins._blocked( eye.clone(), p, meshes ); } catch ( err ) { hidden = false; }
    if ( ! hidden ) seen.push( { id: e.id, u: q.u, v: q.v } );
  }
  seen = seen.slice( 0, LABEL_MAX );
  if ( ! seen.length ) return null;
  const cw = ( u1 - u0 ) * w, ch = ( v1 - v0 ) * h, below = cw / ch > 0.9;
  const box = below ? { x: 40, y: 118, w: sheet.w - 80, h: 430 } : { x: 40, y: 118, w: 320, h: sheet.h - 118 - 60 };
  const k = Math.min( box.w / cw, box.h / ch ), pw = cw * k, ph = ch * k;
  const pic = { x: Math.round( box.x + ( box.w - pw ) / 2 ), y: box.y, w: Math.round( pw ), h: Math.round( ph ) };
  const pins = seen.map( ( s ) => ( { id: s.id, x: Math.round( pic.x + ( s.u - u0 ) * w * k ), y: Math.round( pic.y + ( s.v - v0 ) * h * k ) } ) ).sort( ( a, b ) => a.y - b.y || a.x - b.x );
  const r5 = ( x ) => Math.round( x * 1e7 ) / 1e7;
  return { layout: below ? 'below' : 'side', crop: [ r5( u0 ), r5( v0 ), r5( u1 ), r5( v1 ) ], pic, pins, rows: labelRows( sheet, pins.length, below, pic.y + pic.h ) };
}
const dot = ( c, x, y, n, r ) => {
  c.beginPath(); c.arc( x, y, r, 0, Math.PI * 2 ); c.fillStyle = '#1d1d1f'; c.fill(); c.lineWidth = 1.5; c.strokeStyle = '#ffffff'; c.stroke();
  c.fillStyle = '#ffffff'; c.font = '700 ' + Math.round( r * 1.25 ) + 'px system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
  c.fillText( String( n ), x, y + 0.5 );
};
// the picture of a label page (no words: the page prints them in her language): { url, w, h } or null
// The part is drawn for the picture box alone, at the box's size times the screen's ratio (the sheet's
// long side at most LABEL_LONG px), so it is as sharp zoomed far out as close up.
const LABEL_LONG = 2048;
function paintLabel( app, label, sheet, size ) {
  const k = Math.min( Math.max( 1.6, app.viewer.highRatio || 1 ), LABEL_LONG / Math.max( sheet.w, sheet.h ) );
  return takeStill( app, size, ( view ) => {
    const c = document.createElement( 'canvas' );
    let url = null;
    try {
      c.width = Math.round( sheet.w * k ); c.height = Math.round( sheet.h * k );
      const x = c.getContext( '2d' ), p = label.pic, [ u0, v0, u1, v1 ] = label.crop;
      x.setTransform( k, 0, 0, k, 0, 0 );
      x.fillStyle = INK.PAPER; x.fillRect( 0, 0, sheet.w, sheet.h );
      const g = x.createLinearGradient( 0, p.y, 0, p.y + p.h );
      g.addColorStop( 0, '#eef1f6' ); g.addColorStop( 1, '#dde3ec' );
      x.fillStyle = g;
      x.beginPath();
      if ( x.roundRect ) x.roundRect( p.x, p.y, p.w, p.h, 12 ); else x.rect( p.x, p.y, p.w, p.h );
      x.fill();
      x.save(); x.clip();
      x.drawImage( view, 0, 0, view.width, view.height, p.x, p.y, p.w, p.h );
      x.restore();
      x.strokeStyle = INK.RULE; x.lineWidth = 1;
      label.rows.forEach( ( r, i ) => {
        x.beginPath(); x.moveTo( r.x + 30, r.y + 16.5 ); x.lineTo( r.x + r.w, r.y + 16.5 ); x.stroke();
        dot( x, r.x + 11, r.y, i + 1, 10 );
      } );
      label.pins.forEach( ( q, i ) => dot( x, q.x, q.y, i + 1, 10 ) );
      url = c.toDataURL( 'image/jpeg', 0.85 );
    } finally { c.width = 1; c.height = 1; }
    return url && url.indexOf( 'data:image/jpeg' ) === 0 ? { url, w: sheet.w, h: sheet.h } : null;
  }, { crop: label.crop, w: label.pic.w, h: label.pic.h, ratio: k } );
}
const okLabel = ( l ) => !! l && typeof l === 'object' && Array.isArray( l.pins ) && Array.isArray( l.rows ) && Array.isArray( l.crop ) && l.crop.length === 4 && !! l.pic && l.rows.length >= l.pins.length;

let current = null; // the open note page
const undoLists = new Map(); // page id -> the undo list of this visit (3.8: the host's)
export function openPage() { return current; }

// ctx: { app, host, notes }. o: { part: { id, name: { vi, en }, sec }, pageId | bg, tags, retired,
// text: () => the typed note, onClose( result ) }. Resolves the page, or null when it could not open.
export async function openNotePage( ctx, o ) {
  if ( current ) return null;
  const page = new NotePage( ctx, o );
  current = page;
  try {
    if ( ! ( await page.start() ) ) { current = null; return null; }
  } catch ( e ) {
    current = null;
    page.teardown();
    throw e;
  }
  return page;
}

class NotePage {
  constructor( ctx, o ) {
    this.app = ctx.app; this.host = ctx.host; this.notes = ctx.notes;
    this.o = o;
    this.part = o.part;
    this.isNew = ! o.pageId;
    this.stored = ! this.isNew;
    this.changed = false;
    this.closed = false;
    this.popup = null; // the open strip, menu or panel: { el, close }
    this.share = null;
    this.still = null; // a new view page's still, until it is stored
    this.label = null; // a label page's plan (bg.label)
    this.answers = false;
    this.shape = null; // the shape the next stroke will be
    this.selBar = null;
    this.rev = 0; // goes up with every change of the page (the prepared share picture is of one rev)
    this.off = [];
    this.opener = document.activeElement !== document.body ? document.activeElement : null;
  }

  async start() {
    const { app, notes, o } = this;
    let strokes = [], marks = [], count = 0, background = { kind: 'blank' };
    this.modelChanged = false;
    if ( this.isNew ) {
      const kind = o.bg;
      let sheet = { ...BLANK_SHEET }, bg = { kind };
      if ( kind === 'label' ) {
        const label = planLabel( app, this.part, sheet );
        const view = label && currentView( app );
        const still = label && paintLabel( app, label, sheet, null );
        if ( ! still ) return false;
        this.still = still;
        bg = { kind: 'view', view, model: modelVersion( app ), label };
        background = { kind: 'img', url: still.url };
      } else if ( kind === 'view' ) {
        const still = takeStill( app );
        if ( ! still ) return false;
        this.still = still;
        sheet = { w: still.w, h: still.h };
        bg = { kind, view: currentView( app ), model: modelVersion( app ) };
        background = { kind: 'img', url: still.url };
      } else background = { kind: kind === 'plain' ? 'blank' : kind };
      const id = 'page:' + notes.dev + '-' + Math.floor( Date.now() ) + '-' + Math.random().toString( 36 ).slice( 2, 8 ).padEnd( 6, '0' );
      this.page = { id, part: this.part.id, sec: this.part.sec, name: { vi: this.part.name.vi, en: this.part.name.en }, tags: ( o.tags || [] ).slice(), bg, sheet };
    } else {
      const r = await notes.readPage( o.pageId );
      const h = r.header;
      // a page whose header is missing or damaged: its ink on a plain sheet (4.9)
      this.page = h ? { id: h.id, part: h.part, sec: h.sec, name: h.name, created: h.created, tags: h.tags, bg: h.bg, sheet: h.sheet }
        : { id: o.pageId, part: this.part.id, sec: this.part.sec, name: this.part.name, tags: [], bg: { kind: 'plain' }, sheet: { ...BLANK_SHEET } };
      this.headless = ! h;
      strokes = r.strokes.map( toInk ).filter( ( s ) => s.points.length );
      marks = marksList( r.marks );
      count = r.count;
      background = await this.backgroundOf( r );
    }
    this.count = count;
    this.label = okLabel( this.page.bg && this.page.bg.label ) ? this.page.bg.label : null;
    this.build();
    // the 3D view stops drawing (after the still): hidden, the governor quiet, the guard told
    this.host.closeMenus?.();
    $( 'view' ).hidden = true;
    this.host.setNotePage?.( true );
    document.documentElement.classList.add( 'np-open' );
    const dev = notes.device() || {};
    this.dev = { pencil: !! dev.pencil, finger: dev.pencil ? !! dev.finger : true, tool: BASE_TOOLS.includes( dev.tool ) ? dev.tool : 'pen',
      pen: { colour: dev.pen?.colour ?? 0, width: dev.pen?.width ?? 1 }, hl: { colour: dev.hl?.colour ?? 0, width: dev.hl?.width ?? 0 } };
    if ( this.dev.pen.colour >= PALETTE.pen.colours.length ) this.dev.pen.colour = 0;
    // black ink cannot be read on a dark still, nor white on paper: the pen starts with the one
    // that shows (for this visit; her own choice of any other colour is kept as it is)
    const darkSheet = this.darkSheet = this.page.bg?.kind === 'view' && ! this.label && ( this.page.bg.view?.look?.theme || this.app.state?.theme ) !== 'light';
    // the four quick colours: the last four she used (black and white swap as the pen's colour does)
    const seen = new Set();
    this.recent = ( Array.isArray( dev.recent ) ? dev.recent : [] ).concat( [ 0, 1, 2, 3, 5, 6, 7 ] )
      .map( ( c ) => ( darkSheet && c === 0 ? WHITE : ! darkSheet && c === WHITE ? 0 : c ) )
      .filter( ( c ) => Number.isInteger( c ) && c >= 0 && c < PALETTE.pen.colours.length && ! seen.has( c ) && seen.add( c ) ).slice( 0, QUICK );
    if ( darkSheet && this.dev.pen.colour === 0 ) this.dev.pen.colour = WHITE;
    else if ( ! darkSheet && this.dev.pen.colour === WHITE ) this.dev.pen.colour = 0;
    if ( this.dev.pen.width >= PALETTE.pen.widths.length ) this.dev.pen.width = 1;
    if ( this.dev.hl.colour >= PALETTE.highlighter.colours.length ) this.dev.hl.colour = 0;
    if ( this.dev.hl.width >= PALETTE.highlighter.widths.length ) this.dev.hl.width = 0;
    let list = undoLists.get( this.page.id );
    if ( ! list ) { list = { done: [], redo: [] }; undoLists.set( this.page.id, list ); }
    this.ink = new Ink( this.area, {
      sheet: this.page.sheet, strokes, marks, count, stamp: () => notes.stamp(), page: this.root, background,
      pencilSeen: this.dev.pencil, finger: this.dev.pencil ? false : true, undoList: list,
      onStroke: ( s ) => this.onStroke( s ), onMarks: ( m ) => this.onMarks( m ), onCount: ( n ) => { this.count = n; this.syncLines(); },
      onPencilSeen: () => this.onPencilSeen(), onFinger: ( on ) => { this.dev.finger = !! on; this.syncTools(); },
      onHistory: () => this.syncTools(), onFull: () => this.syncLines( true ),
      onTapes: () => this.syncPill(), onSelection: ( info ) => this.syncSel( info ), onShape: ( kind ) => { this.shape = kind; this.syncPill(); },
      onDown: () => { if ( this.selBar ) this.selBar.hidden = true; },
      decor: ( c ) => this.paintWords( c ),
    } );
    if ( this.label ) this.ink.overlay( this.words() );
    this.ink.setTool( { tool: 'highlighter', colour: this.dev.hl.colour, width: this.dev.hl.width }, true );
    this.ink.setTool( { tool: 'pen', colour: this.dev.pen.colour, width: this.dev.pen.width }, true );
    this.ink.setTool( { tool: this.dev.tool }, true );
    this.dev.finger = this.ink.finger;
    this.syncHead();
    this.syncTools();
    this.syncLines();
    this.syncPill();
    this.listen();
    this.modal( true );
    this.root.focus( { preventScroll: true } );
    return true;
  }

  // a modal dialog: everything behind it is inert (no focus, no taps, out of the reading order);
  // the toasts stay live (the Pencil line shows over the page)
  modal( on ) {
    for ( const x of this.inerted || [] ) x.inert = false;
    this.inerted = [];
    if ( ! on ) { this.root?.removeAttribute( 'aria-modal' ); return; }
    this.root.setAttribute( 'aria-modal', 'true' );
    const app = $( 'app' ), keep = ( x ) => x === this.root || x === app || x.id === 'notice' || x.id === 'hint' || x.tagName === 'SCRIPT';
    for ( const host of [ app, document.body ] ) {
      for ( const x of host.children ) if ( ! keep( x ) && ! x.inert ) { x.inert = true; this.inerted.push( x ); }
    }
  }
  // Tab and Shift+Tab go round the page's own controls (the open strip or panel included)
  trapTab( e ) {
    if ( e.key !== 'Tab' || e.defaultPrevented ) return;
    const list = [ ...this.root.querySelectorAll( 'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])' ) ]
      .filter( ( x ) => ! x.disabled && ! x.closest( '[inert], [hidden]' ) && x.getClientRects().length > 0 );
    const a = document.activeElement, i = list.indexOf( a );
    if ( ! list.length ) { e.preventDefault(); this.root.focus( { preventScroll: true } ); return; }
    if ( e.shiftKey ? i <= 0 : ( i < 0 || i === list.length - 1 ) ) {
      e.preventDefault();
      ( e.shiftKey ? list[ list.length - 1 ] : list[ 0 ] ).focus( { preventScroll: true } );
    }
  }

  // the background of a stored page: its still; else the view drawn again (same model, section
  // loaded); else its thumbnail scaled up; a ruled or plain sheet for the rest
  async backgroundOf( r ) {
    const { app, notes } = this, bg = this.page.bg || {};
    if ( bg.kind === 'lined' || bg.kind === 'grid' ) return { kind: bg.kind };
    if ( bg.kind !== 'view' ) return { kind: 'blank' };
    const here = bg.view && bg.view.section === app.section.id;
    this.modelChanged = !! here && bg.model !== modelVersion( app );
    if ( r.hasStill ) {
      const rec = await readBlob( notes, 'still:' + this.page.id.slice( 5 ) );
      if ( rec && rec.jpeg instanceof Uint8Array ) return { kind: 'img', url: bytesUrl( rec.jpeg ), revoke: true };
    }
    if ( here && ! this.modelChanged && ! this.o.retired && canTakeStill( app ) ) {
      const v = app.viewer, was = currentView( app ), spread = v.spreadOnSelect;
      let still = null;
      v.spreadOnSelect = false;
      try {
        showView( app, { ...bg.view, look: { ...bg.view.look, mode: null, outlines: null } } );
        still = this.label ? paintLabel( app, this.label, this.page.sheet, bg.view.w && bg.view.h ? { w: bg.view.w, h: bg.view.h } : null )
          : takeStill( app, { w: this.page.sheet.w, h: this.page.sheet.h } );
      } finally {
        showView( app, { ...was, look: null } );
        v.spreadOnSelect = spread;
      }
      if ( still ) {
        notes.writeStill( this.page.id, { w: still.w, h: still.h, model: bg.model, jpeg: dataUrlBytes( still.url ) } );
        return { kind: 'img', url: still.url };
      }
    }
    if ( r.thumb && r.thumb.jpeg instanceof Uint8Array ) return { kind: 'img', url: bytesUrl( r.thumb.jpeg ), revoke: true };
    return { kind: 'blank' };
  }

  // ---- the screen ----
  build() {
    const name = nameOf( this.part.name );
    const root = this.root = el( 'section' );
    root.id = 'note-page';
    root.tabIndex = - 1;
    root.setAttribute( 'role', 'dialog' );
    root.setAttribute( 'aria-label', fill( t( 'np_title' ), { name } ) );
    const bar = this.bar = el( 'div' );
    bar.id = 'np-bar';
    // the page header: back and name, the page's place (a button: the page before, the page after)
    const head = el( 'div' );
    head.id = 'np-head';
    const back = this.backBtn = button( 'np-back', fill( t( 'np_back' ), { name } ) );
    back.append( icon( 'back', 22 ), el( 'span', 'np-name', name ) );
    back.addEventListener( 'click', () => this.close() );
    const place = this.place = button( 'np-place', t( 'np_pages' ) );
    place.id = 'np-place';
    place.setAttribute( 'aria-haspopup', 'true' );
    place.setAttribute( 'aria-expanded', 'false' );
    place.addEventListener( 'click', () => this.togglePages() );
    head.append( back, place );
    // the tool bar: one row
    const tools = this.tools = el( 'div' );
    tools.id = 'np-tools';
    tools.setAttribute( 'role', 'toolbar' );
    const tool = ( host, id, key, ico, fn ) => {
      const b = button( 'np-tool', t( key ) );
      b.dataset.tool = id;
      if ( ico ) b.append( icon( ico ) );
      b.addEventListener( 'click', fn );
      host.append( b );
      return b;
    };
    this.b = {};
    for ( const id of BASE_TOOLS ) this.b[ id ] = tool( tools, id, 'tool_' + id, id, () => this.setTool( id ) );
    // a second tap on the tool in use opens its strip
    for ( const id of BASE_TOOLS ) { this.b[ id ].setAttribute( 'aria-haspopup', 'true' ); this.b[ id ].setAttribute( 'aria-expanded', 'false' ); }
    tools.append( el( 'span', 'np-sep' ) );
    this.b.select = tool( tools, 'select', 'tool_select', 'select', () => this.setTool( 'select' ) );
    this.b.tape = tool( tools, 'tape', 'tool_tape', 'tape', () => this.setTool( 'tape' ) );
    tools.append( el( 'span', 'np-sep' ) );
    this.b.add = tool( tools, 'add', 'tool_add', 'add', () => this.toggleAdd() );
    this.b.add.setAttribute( 'aria-haspopup', 'true' );
    this.b.add.setAttribute( 'aria-expanded', 'false' );
    tools.append( el( 'span', 'np-sep' ) );
    this.dots = el( 'div' );
    this.dots.id = 'np-dots';
    this.dots.setAttribute( 'role', 'group' );
    this.dots.setAttribute( 'aria-label', t( 'tool_colour' ) );
    tools.append( this.dots );
    const side = el( 'div' );
    side.id = 'np-side';
    this.b.undo = tool( side, 'undo', 'tool_undo', 'undo', () => { this.closePopup(); this.ink.undo(); this.syncTools(); } );
    this.b.redo = tool( side, 'redo', 'tool_redo', 'redo', () => { this.closePopup(); this.ink.redo(); this.syncTools(); } );
    const share = this.shareBtn = button( 'np-share', t( 'share' ) );
    share.id = 'np-share';
    share.append( icon( 'share', 20 ), el( 'span', 'np-share-word', t( 'share' ) ) );
    share.addEventListener( 'pointerdown', () => this.prepareShare() );
    share.addEventListener( 'click', () => this.shareTap() );
    const more = this.moreBtn = button( 'np-icon', t( 'np_menu' ) );
    more.id = 'np-more';
    more.setAttribute( 'aria-haspopup', 'true' );
    more.setAttribute( 'aria-expanded', 'false' );
    more.append( icon( 'more' ) );
    more.addEventListener( 'click', () => this.toggleMenu() );
    side.append( share, more );
    bar.append( head, tools, side );
    // the quiet lines lie over the drawing area and never change its size
    this.lines = el( 'div' );
    this.lines.id = 'np-lines';
    this.lines.setAttribute( 'role', 'status' );
    // the pill at the foot: the tapes' count, a label page's answers, the shape about to be drawn
    this.pill = el( 'div' );
    this.pill.id = 'np-pill';
    this.pill.hidden = true;
    const wrap = this.wrap = el( 'div' );
    wrap.id = 'np-wrap';
    this.area = el( 'div' );
    this.area.id = 'np-area';
    wrap.append( this.area, this.lines, this.pill );
    root.append( bar, wrap );
    $( 'app' ).append( root );
  }

  syncHead() {
    const list = livePages( this.notes, this.part.id ), i = list.findIndex( ( h ) => h.id === this.page.id );
    this.index = i >= 0 ? i + 1 : list.length + 1;
    // stored but not yet listed (its first write is on its way): it will be the last page
    this.place.textContent = ! this.stored ? t( 'np_new' ) : fill( t( 'np_place' ), i >= 0 ? { i: i + 1, n: list.length } : { i: list.length + 1, n: list.length + 1 } );
    this.shareBtn.disabled = ! this.stored;
  }

  syncTools() {
    const ink = this.ink, tool = ink.tool;
    for ( const id of TOOLS ) this.b[ id ].setAttribute( 'aria-pressed', String( tool === id ) );
    this.b.undo.disabled = ! ink.canUndo();
    this.b.redo.disabled = ! ink.canRedo();
    // the four quick colours
    const key = this.recent.join() + '|' + ( tool === 'pen' ? this.dev.pen.colour : - 1 );
    if ( key !== this.dotsKey ) {
      this.dotsKey = key;
      this.dots.replaceChildren( ...this.recent.map( ( c ) => this.colourDot( c, tool === 'pen' && this.dev.pen.colour === c, () => this.quickColour( c ) ) ) );
    }
  }
  colourDot( c, on, fn ) {
    const b = button( 'np-quick', t( PEN_KEYS.colours[ c ] ) );
    b.dataset.colour = String( c );
    b.setAttribute( 'aria-pressed', String( !! on ) );
    const d = el( 'span', 'np-dot' );
    d.style.background = PALETTE.pen.colours[ c ];
    b.append( d );
    b.addEventListener( 'click', fn );
    return b;
  }
  // a colour she used moves into the quick four (in the place of the last one) if it is not there
  useColour( c ) {
    this.dev.pen.colour = c;
    if ( ! this.recent.includes( c ) ) this.recent[ this.recent.length - 1 ] = c;
  }
  quickColour( c ) {
    this.closePopup();
    this.cancelShape();
    if ( this.ink.tool !== 'pen' ) { this.dev.tool = 'pen'; this.ink.setTool( { tool: 'pen' } ); }
    this.useColour( c );
    this.ink.setTool( { colour: c } );
    this.saveDevice();
    this.syncTools();
  }

  // ---- the pill, a label page's words, the selection's small bar ----
  syncPill() {
    if ( ! this.pill || this.closed ) return;
    const parts = [], seg = ( ...kids ) => { const s = el( 'div', 'np-pill-seg' ); s.append( ...kids ); parts.push( s ); };
    const act = ( id, key, fn ) => { const b = button( 'np-pill-btn' ); b.id = id; b.textContent = t( key ); b.addEventListener( 'click', fn ); return b; };
    if ( this.shape ) seg( el( 'span', null, fill( t( 'shape_hint' ), { name: t( SHAPE_KEYS[ this.shape ] ) } ) ), act( 'np-shape-cancel', 'shape_cancel', () => this.cancelShape() ) );
    if ( this.label ) seg( el( 'span', null, fill( t( 'label_sub' ), { n: this.label.pins.length } ) ), act( 'np-answers', this.answers ? 'label_hide' : 'label_show', () => this.setAnswers( ! this.answers ) ) );
    const ts = this.ink ? this.ink.tapeStats() : { n: 0, open: 0 };
    if ( ts.n ) {
      const count = el( 'span', null, fill( t( 'tape_pill' ), { open: ts.open, n: ts.n } ) );
      count.id = 'np-tape-count';
      const cover = act( 'np-cover', 'tape_cover_all', () => { this.ink.coverAll(); this.syncPill(); } );
      cover.disabled = ! ts.open;
      seg( count, cover );
    }
    this.pill.replaceChildren( ...parts );
    this.pill.hidden = ! parts.length;
  }
  cancelShape() {
    if ( ! this.shape ) return;
    this.ink.setShape( null );
    this.shape = null;
    this.syncPill();
  }
  startShape( kind ) {
    this.closePopup();
    if ( this.ink.tool !== 'pen' && this.ink.tool !== 'highlighter' ) { this.dev.tool = 'pen'; this.ink.setTool( { tool: 'pen' } ); }
    this.ink.setShape( kind );
    this.shape = kind;
    this.syncTools();
    this.syncPill();
  }
  // the names of a label page's landmarks, in the page's language now
  answerNames() {
    const lm = this.app.landmarks;
    return this.label.pins.map( ( p ) => { const e = lm && lm.byId && lm.byId.get( p.id ); return e && e.card && e.card.names ? nameOf( e.card.names ) : ''; } );
  }
  words() {
    const L = this.label, box = this.wordsEl = el( 'div', 'np-label' );
    box.append( el( 'p', 'np-label-title', fill( t( 'label_title' ), { name: nameOf( this.part.name ) } ) ) );
    const names = this.answerNames();
    L.rows.slice( 0, L.pins.length ).forEach( ( r, i ) => {
      const a = el( 'span', 'np-label-answer', names[ i ] );
      a.style.left = ( r.x + 30 ) + 'px'; a.style.top = ( r.y + 19 ) + 'px'; a.style.width = ( r.w - 30 ) + 'px';
      box.append( a );
    } );
    return box;
  }
  setAnswers( on ) {
    this.answers = !! on;
    if ( this.wordsEl ) this.wordsEl.classList.toggle( 'answers', this.answers );
    this.syncPill();
  }
  // the same words into a picture of the page (the thumbnail, Share); the answers only while shown
  paintWords( c ) {
    const L = this.label;
    if ( ! L ) return;
    const font = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", "Noto Sans", Arial, sans-serif';
    c.textBaseline = 'alphabetic'; c.textAlign = 'left';
    c.fillStyle = '#1d1d1f'; c.font = '650 22px ' + font;
    c.fillText( fill( t( 'label_title' ), { name: nameOf( this.part.name ) } ), 40, 78 );
    if ( ! this.answers || this.closed ) return;
    c.fillStyle = '#5b6b82'; c.font = '400 13px ' + font;
    const names = this.answerNames();
    L.rows.slice( 0, L.pins.length ).forEach( ( r, i ) => c.fillText( names[ i ], r.x + 30, r.y + 33 ) );
  }
  syncSel( info ) {
    if ( this.closed ) return;
    if ( ! info ) { if ( this.selBar ) { this.selBar.remove(); this.selBar = null; } return; }
    let bar = this.selBar;
    if ( ! bar ) {
      bar = this.selBar = el( 'div', 'np-pop' );
      bar.id = 'np-sel';
      bar.setAttribute( 'role', 'toolbar' );
      bar.setAttribute( 'aria-label', t( 'tool_select' ) );
      const dots = el( 'div', 'np-sel-dots' );
      dots.append( ...this.recent.map( ( c ) => this.colourDot( c, false, () => { this.ink.recolourSelection( c ); this.syncTools(); } ) ) );
      const word = ( id, key, ico, fn, cls ) => { const b = button( 'np-sel-btn' + ( cls ? ' ' + cls : '' ) ); b.id = id; b.append( icon( ico, 18 ), el( 'span', null, t( key ) ) ); b.addEventListener( 'click', fn ); return b; };
      bar.append( dots, el( 'span', 'np-sep' ), word( 'np-dup', 'sel_duplicate', 'copy', () => { this.ink.duplicateSelection(); this.syncTools(); } ),
        word( 'np-del', 'sel_delete', 'trash', () => { this.ink.deleteSelection(); this.syncTools(); }, 'danger' ) );
      this.wrap.append( bar );
    }
    bar.hidden = false;
    for ( const b of bar.querySelectorAll( '.np-quick' ) ) b.disabled = ! info.pens;
    // above the selection, under it when there is no room; kept inside the drawing area
    const w = this.wrap.getBoundingClientRect(), bw = bar.offsetWidth, bh = bar.offsetHeight, r = info.rect;
    const left = Math.max( 8, Math.min( ( r.l + r.r ) / 2 - w.left - bw / 2, w.width - bw - 8 ) );
    let top = r.t - w.top - bh - 16;
    if ( top < 8 ) top = r.b - w.top + 16;
    top = Math.max( 8, Math.min( top, w.height - bh - 8 ) );
    bar.style.left = Math.round( left ) + 'px';
    bar.style.top = Math.round( top ) + 'px';
  }

  // the quiet lines under the header (2.5, 2.13, 4.7)
  syncLines( full ) {
    const st = this.notes.status(), rows = [];
    if ( st.notSaved ) { rows.push( [ 'warn', t( 'notes_not_saved' ) ] ); if ( st.spaceLow ) rows.push( [ 'warn', t( 'notes_space_low' ) ] ); }
    if ( this.modelChanged ) rows.push( [ 'quiet', t( 'np_model_updated' ) ] );
    if ( this.count >= PAGE_FULL || full ) rows.push( [ 'warn', t( 'page_full' ) ] );
    else if ( this.count >= PAGE_SOON ) rows.push( [ 'quiet', t( 'page_full_soon' ) ] );
    const key = JSON.stringify( rows );
    if ( key === this.linesKey ) return;
    this.linesKey = key;
    this.lines.replaceChildren( ...rows.map( ( [ kind, text ] ) => el( 'p', 'np-linerow ' + kind, text ) ) );
  }

  listen() {
    const on = ( target, type, fn, opt ) => { target.addEventListener( type, fn, opt ); this.off.push( () => target.removeEventListener( type, fn, opt ) ); };
    // Escape closes one thing per press: the share panel, the menu or a strip, the tips, the page.
    // Taken before the page's own handler, which would close the card under the note page.
    on( window, 'keydown', ( e ) => {
      if ( e.key !== 'Escape' ) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      if ( this.popup ) this.closePopup( true ); else this.close();
    }, true );
    // a tap outside an open strip, menu or panel closes it
    on( document, 'pointerdown', ( e ) => {
      const p = this.popup;
      if ( p && ! p.el.contains( e.target ) && ! ( p.anchor && p.anchor.contains( e.target ) ) ) this.closePopup();
    }, true );
    on( window, 'keydown', ( e ) => this.trapTab( e ), true );
    on( window, 'resize', () => this.closePopup() );
    // the selection's bar steps aside while she draws or moves, and comes back where the selection is
    const again = () => requestAnimationFrame( () => { if ( ! this.closed ) this.syncSel( this.ink.selectionInfo() ); } );
    on( this.area, 'pointerup', again );
    on( this.area, 'pointercancel', again );
    this.off.push( this.notes.onChange( ( m ) => this.onStoreChange( m ) ) );
  }

  // ---- drawing: every stroke and mark goes to the store at once ----
  onStroke( s ) {
    const first = ! this.stored;
    const rec = toStore( s );
    this.changed = true;
    this.rev ++;
    this.lastStamp = s.hlc;
    const p = this.notes.writeStroke( this.page, rec );
    if ( first ) {
      this.stored = true;
      this.page.created = s.hlc;
      this.syncHead();
      this.o.onChange?.();
      // the still of a view page: its own write, after the first stroke is stored
      if ( this.still ) {
        const still = this.still;
        p.then( () => this.notes.writeStill( this.page.id, { w: still.w, h: still.h, model: this.page.bg.model, jpeg: dataUrlBytes( still.url ) } ) );
      }
    }
    // the new page is in livePages() only once its header is written: the place (i / n) again then
    p.then( () => { if ( ! this.closed ) { if ( first ) this.syncHead(); this.syncLines(); } else if ( first ) this.o.onChange?.(); } );
  }
  onMarks( ms ) {
    if ( ! this.stored ) return;
    this.changed = true;
    this.rev ++;
    this.notes.writeMarks( this.page, ms ).then( () => { if ( ! this.closed ) this.syncLines(); } );
  }
  onPencilSeen() {
    const first = ! this.dev.pencil;
    this.dev.pencil = true;
    this.dev.finger = false;
    this.saveDevice();
    this.syncTools();
    if ( first ) notice( t( 'pencil_found_short' ), 4000 );
  }
  onStoreChange( m ) {
    if ( this.closed ) return;
    this.syncLines();
    if ( ! m || ( m.kind === 'page' && m.id !== this.page.id ) || m.kind === 'note' || m.kind === 'device' || m.kind === 'status' ) return;
    if ( ! this.stored ) return;
    // another tab or a loaded file changed this page: its strokes and marks are read again
    this.notes.readPage( this.page.id ).then( ( r ) => {
      if ( this.closed ) return;
      this.rev ++;
      this.ink.setStrokes( r.strokes.map( toInk ).filter( ( s ) => s.points.length ), marksList( r.marks ) );
      this.count = r.count;
      this.syncLines();
    } );
  }
  saveDevice() {
    const d = this.dev;
    this.notes.writeDevice( { pencil: d.pencil, finger: d.finger, tool: BASE_TOOLS.includes( d.tool ) ? d.tool : 'pen', pen: { ...d.pen }, hl: { ...d.hl }, recent: this.recent.slice() } );
  }

  setTool( id ) {
    // a second tap on the tool in use: its strip (widths and colours; the eraser's Clear page)
    if ( this.ink.tool === id && BASE_TOOLS.includes( id ) ) { this.toggleStrip( id ); return; }
    this.closePopup();
    this.cancelShape();
    this.dev.tool = id;
    this.ink.setTool( { tool: id } );
    this.saveDevice();
    this.syncTools();
  }
  setFinger( on, keepOpen ) {
    if ( ! keepOpen ) this.closePopup();
    this.dev.finger = !! on;
    this.ink.setFinger( !! on );
    this.saveDevice();
    this.syncTools();
  }

  // ---- strips, the page menu, the Pencil tips, Share: one is open at a time ----
  closePopup( focusBack ) {
    const p = this.popup;
    if ( ! p ) return false;
    this.popup = null;
    p.close?.();
    p.el.remove();
    if ( p.anchor ) { p.anchor.setAttribute( 'aria-expanded', 'false' ); if ( focusBack ) p.anchor.focus( { preventScroll: true } ); }
    return true;
  }
  // a panel placed just under its button, kept inside the window
  popupAt( anchor, box, kind, close ) {
    this.closePopup();
    this.ink.flush();
    box.classList.add( 'np-pop' );
    this.root.append( box );
    const a = anchor.getBoundingClientRect(), r = this.root.getBoundingClientRect(), w = box.offsetWidth;
    let left = a.left - r.left + a.width / 2 - w / 2;
    if ( kind === 'right' ) left = a.right - r.left - w;
    if ( kind === 'left' ) left = a.left - r.left;
    left = Math.max( 8, Math.min( left, r.width - w - 8 ) );
    box.style.left = Math.round( left ) + 'px';
    box.style.top = Math.round( this.bar.getBoundingClientRect().bottom - r.top + 6 ) + 'px';
    anchor.setAttribute( 'aria-expanded', 'true' );
    notice( '', 1 ); // a passing line would lie over the strip or panel
    this.popup = { el: box, anchor, close };
    return box;
  }
  toggleStrip( id ) {
    const anchor = this.b[ id ];
    if ( this.popup && this.popup.anchor === anchor ) { this.closePopup(); return; }
    const strip = el( 'div', 'np-strip' );
    strip.id = 'np-strip';
    strip.dataset.tool = id;
    strip.setAttribute( 'role', 'group' );
    strip.setAttribute( 'aria-label', t( 'tool_' + id ) );
    if ( id === 'eraser' ) {
      const b = button( 'np-row danger' );
      b.id = 'np-clear';
      b.append( icon( 'trash', 20 ), el( 'span', null, t( 'clear_page' ) ) );
      b.disabled = ! this.ink.recs.some( ( r ) => ! r.erased );
      b.addEventListener( 'click', () => { this.closePopup( true ); this.ink.clearAll(); this.syncTools(); } );
      strip.append( b );
      this.popupAt( anchor, strip, 'centre' );
      return;
    }
    const hl = id === 'highlighter', tab = hl ? PALETTE.highlighter : PALETTE.pen, keys = hl ? HL_KEYS : PEN_KEYS, sel = hl ? this.dev.hl : this.dev.pen;
    const group = ( what, gid ) => {
      const g = el( 'div', 'np-strip-group' );
      g.id = gid;
      g.setAttribute( 'role', 'group' );
      g.setAttribute( 'aria-label', t( what === 'colour' ? 'tool_colour' : 'tool_width' ) );
      const values = what === 'colour' ? tab.colours : tab.widths;
      values.forEach( ( value, i ) => {
        const b = button( 'np-choice', t( ( what === 'colour' ? keys.colours : keys.widths )[ i ] ) );
        b.setAttribute( 'aria-pressed', String( sel[ what ] === i ) );
        if ( what === 'colour' ) {
          const d = el( 'span', 'np-dot' );
          d.style.background = value;
          if ( hl ) d.style.opacity = '0.75';
          b.append( d );
        } else {
          const line = el( 'span', 'np-line' );
          line.style.height = Math.max( 2, Math.min( 20, hl ? value * 0.62 : value * 1.6 ) ) + 'px';
          b.append( line );
        }
        // the strip stays open: a width and a colour in one visit
        b.addEventListener( 'click', () => {
          sel[ what ] = i;
          if ( what === 'colour' && ! hl ) this.useColour( i );
          this.ink.setTool( what === 'colour' ? { colour: i } : { width: i } );
          this.saveDevice();
          [ ...g.children ].forEach( ( x, j ) => x.setAttribute( 'aria-pressed', String( j === i ) ) );
          this.syncTools();
        } );
        g.append( b );
      } );
      return g;
    };
    strip.append( group( 'width', 'np-widths' ), el( 'span', 'np-sep' ), group( 'colour', 'np-colours' ) );
    this.popupAt( anchor, strip, 'centre' );
  }
  menuRow( menu, key, ico, fn, cls ) {
    const b = button( 'np-row' + ( cls ? ' ' + cls : '' ) );
    b.setAttribute( 'role', 'menuitem' );
    b.dataset.row = key;
    b.append( icon( ico, 20 ), el( 'span', null, t( key ) ) );
    b.addEventListener( 'click', fn );
    menu.append( b );
    return b;
  }
  toggleMenu() {
    if ( this.popup && this.popup.anchor === this.moreBtn ) { this.closePopup(); return; }
    const menu = el( 'div', 'np-menu' );
    menu.id = 'np-menu';
    menu.setAttribute( 'role', 'menu' );
    const row = ( key, ico, fn, cls ) => this.menuRow( menu, key, ico, fn, cls );
    // the switch shows its word; only on a device with touch
    if ( ( navigator.maxTouchPoints || 0 ) > 0 ) {
      const f = row( 'finger_switch', 'finger', () => { const on = ! this.dev.finger; this.setFinger( on, true ); f.setAttribute( 'aria-pressed', String( on ) ); f.setAttribute( 'aria-checked', String( on ) ); }, 'np-finger' );
      f.id = 'np-finger';
      f.setAttribute( 'role', 'menuitemcheckbox' );
      f.setAttribute( 'aria-pressed', String( !! this.dev.finger ) );
      f.setAttribute( 'aria-checked', String( !! this.dev.finger ) );
      const sw = el( 'span', 'switch' );
      sw.setAttribute( 'aria-hidden', 'true' );
      f.append( sw );
    }
    row( 'np_help', 'help', () => this.openHelp() );
    const bg = this.page.bg || {};
    if ( bg.kind === 'view' && bg.view && bg.view.section === this.app.section.id && ! this.o.retired ) {
      row( 'np_back_view', 'view', () => { const view = bg.view; this.close().then( () => { showView( this.app, view ); this.host.layout?.(); } ); } );
    }
    if ( this.ink.hasErased() ) row( 'np_restore_erased', 'restore', () => { this.closePopup(); this.ink.restoreErased(); this.syncTools(); } );
    if ( this.stored ) row( 'share_more', 'share', () => this.openSharePanel( this.moreBtn ) );
    if ( this.stored && ! this.headless ) row( 'page_delete', 'trash', () => this.deletePage(), 'danger' );
    this.popupAt( this.moreBtn, menu, 'right' );
  }
  // "Thêm": a label line, the shapes, a new page
  toggleAdd() {
    const anchor = this.b.add;
    if ( this.popup && this.popup.anchor === anchor ) { this.closePopup(); return; }
    const menu = el( 'div', 'np-menu' );
    menu.id = 'np-add-menu';
    menu.setAttribute( 'role', 'menu' );
    this.menuRow( menu, 'add_leader', 'leader', () => this.startShape( 'leader' ) ).dataset.shape = 'leader';
    const shapes = el( 'div', 'np-shapes' );
    shapes.setAttribute( 'role', 'group' );
    shapes.setAttribute( 'aria-label', t( 'add_shapes' ) );
    shapes.append( el( 'span', 'np-shapes-word', t( 'add_shapes' ) ) );
    for ( const kind of [ 'line', 'arrow', 'ellipse', 'box' ] ) {
      const b = button( 'np-choice', t( SHAPE_KEYS[ kind ] ) );
      b.dataset.shape = kind;
      b.setAttribute( 'role', 'menuitem' );
      b.append( icon( kind, 22 ) );
      b.addEventListener( 'click', () => this.startShape( kind ) );
      shapes.append( b );
    }
    menu.append( shapes );
    this.menuRow( menu, 'np_new', 'plus', () => this.newPage() );
    this.popupAt( anchor, menu, 'centre' );
  }
  // the page's place: the page before, the page after, a new page
  togglePages() {
    const anchor = this.place;
    if ( this.popup && this.popup.anchor === anchor ) { this.closePopup(); return; }
    const list = livePages( this.notes, this.part.id ), at = list.findIndex( ( h ) => h.id === this.page.id ), i = at >= 0 ? at : list.length;
    const box = el( 'div', 'np-strip' );
    box.id = 'np-pages';
    box.setAttribute( 'role', 'group' );
    box.setAttribute( 'aria-label', t( 'np_pages' ) );
    const go = ( id, key, ico, first, to ) => {
      const b = button( 'np-row np-page-go' );
      b.id = id;
      const word = el( 'span', null, t( key ) );
      b.append( ...( first ? [ icon( ico, 20 ), word ] : [ word, icon( ico, 20 ) ] ) );
      b.disabled = ! to;
      b.addEventListener( 'click', () => this.goPage( to.id ) );
      return b;
    };
    const add = button( 'np-row np-page-go' );
    add.id = 'np-page-new';
    add.append( icon( 'plus', 20 ), el( 'span', null, t( 'np_new' ) ) );
    add.addEventListener( 'click', () => this.newPage() );
    box.append( go( 'np-page-prev', 'page_prev', 'back', true, list[ i - 1 ] ), go( 'np-page-next', 'page_next', 'next', false, list[ i + 1 ] ), el( 'span', 'np-sep' ), add );
    this.popupAt( anchor, box, 'left' );
  }
  goPage( id ) { const o = this.o; return this.close().then( () => o.goPage?.( id ) ); }
  newPage() { const o = this.o; return this.close().then( () => o.newPage?.() ); }
  openHelp() {
    const box = el( 'div', 'np-panel' );
    box.id = 'np-help';
    box.setAttribute( 'role', 'dialog' );
    box.setAttribute( 'aria-label', t( 'np_help' ) );
    const close = button( 'np-close' );
    close.textContent = t( 'close' );
    close.addEventListener( 'click', () => this.closePopup( true ) );
    box.append( el( 'h2', 'np-panel-title', t( 'np_help' ) ), el( 'p', 'np-help-text', t( 'help_pencil' ) ), close );
    this.popupAt( this.moreBtn, box, 'right' );
    close.focus( { preventScroll: true } );
  }
  // Share: one tap hands the page's picture to the system's share sheet when the device has one
  // and the picture is ready in time; else (and from the menu) the panel with every way opens.
  shareEnv() { const env = this.o.env || {}; return { nav: env.navigator || navigator, env }; }
  prepareShare() {
    if ( ! this.stored || this.closed ) return null;
    const have = this.sharePic;
    if ( have && have.rev === this.rev ) return have.done;
    this.ink.flush();
    const rev = this.rev, pic = this.sharePic = { rev, file: null, done: null };
    pic.done = makePicture( this.ink, nameOf( this.part.name ), '' ).then( ( made ) => {
      if ( made && made.blob ) { try { pic.file = new File( [ made.blob ], shareFileName( this.index || 1 ), { type: 'image/png' } ); } catch ( e ) { pic.file = null; } }
      return pic;
    }, () => pic );
    return pic.done;
  }
  shareTap() {
    if ( this.popup && this.popup.anchor === this.shareBtn ) { this.closePopup(); return; }
    if ( ! this.stored ) return;
    this.closePopup();
    const { nav, env } = this.shareEnv();
    if ( typeof nav.share !== 'function' || typeof nav.canShare !== 'function' ) { this.openSharePanel(); return; }
    const send = ( pic ) => {
      if ( this.closed ) return;
      if ( ! pic || pic.rev !== this.rev || ! pic.file || ! shareWays( pic.file, env ).share ) { this.openSharePanel(); return; }
      let p;
      try { p = nav.share( { files: [ pic.file ] } ); } catch ( e ) { p = Promise.reject( e ); }
      // the sheet could not open from this tap (the picture took too long): the panel, as before
      Promise.resolve( p ).catch( ( e ) => { if ( ! this.closed && ! ( e && e.name === 'AbortError' ) ) this.openSharePanel(); } );
    };
    const have = this.sharePic;
    if ( have && have.rev === this.rev && have.file ) { send( have ); return; } // inside the tap, nothing awaited
    const done = this.prepareShare();
    Promise.race( [ done, new Promise( ( r ) => setTimeout( () => r( null ), 2500 ) ) ] ).then( send );
  }
  openSharePanel( anchor ) {
    if ( ! this.stored || this.closed ) return;
    this.closePopup();
    this.ink.flush();
    const share = openShare( { ink: this.ink, part: this.part, index: this.index, text: this.o.text ? this.o.text() : '', onClose: () => this.closePopup( true ), env: this.o.env } );
    this.popupAt( anchor || this.shareBtn, share.el, 'right', () => share.release() );
    this.share = share;
  }

  deletePage() {
    const id = this.page.id, notes = this.notes, o = this.o;
    // the store tells the page nothing about the page's own writes: the lists are drawn again
    // when each write is done
    const done = Promise.resolve( notes.deletePage( id ) ).catch( () => {} );
    // the focus: on the notice's Undo; when the notice goes, back to the page's thumbnail (after an
    // undo) or to "+ Page", never to the body
    const home = () => {
      const a = document.activeElement, n = $( 'notice' );
      if ( a && a !== document.body && ! n.contains( a ) && a.isConnected && a.id !== 'note-page-add' ) return;
      const to = [ ...document.querySelectorAll( '.note-thumb' ) ].find( ( x ) => x.dataset.page === id && x.tagName === 'BUTTON' ) || $( 'note-page-add' );
      if ( to && to.getClientRects().length ) to.focus( { preventScroll: true } );
    };
    this.close().then( () => done ).then( () => {
      o.onChange?.();
      notice( t( 'page_deleted' ), 12000, { label: t( 'undo' ), fn: () => {
        notice( '', 1 );
        Promise.resolve( notes.restorePage( id ) ).catch( () => {} ).then( () => { o.onChange?.(); home(); } );
      } } );
      const n = $( 'notice' ), undo = n.querySelector( 'button' );
      if ( ! undo ) return;
      undo.focus( { preventScroll: true } );
      const watch = new MutationObserver( () => {
        if ( ! n.hidden && undo.isConnected ) return;
        watch.disconnect();
        // focus inside the notice that went: it lands on the body; move it on
        if ( document.activeElement === document.body || document.activeElement === undo || ! document.activeElement ) home();
      } );
      watch.observe( n, { attributes: true, attributeFilter: [ 'hidden' ], childList: true } );
    } );
  }

  // ---- leaving: the open stroke is stored, the thumbnail made, the canvases let go, the 3D view back ----
  async close() {
    if ( this.closed ) return;
    this.closed = true;
    this.closePopup();
    if ( this.selBar ) { this.selBar.remove(); this.selBar = null; }
    this.sharePic = null;
    const ink = this.ink;
    let thumb = null;
    try {
      ink.flush();
      if ( this.stored && ( this.changed || this.o.needThumb ) ) {
        const url = ink.snapshot( 480, 'image/jpeg', 0.8 );
        if ( url && url.indexOf( 'data:image/jpeg' ) === 0 ) {
          thumb = dataUrlBytes( url );
          this.notes.writeThumb( this.page.id, this.notes.stamp(), thumb );
        }
      }
    } catch ( e ) { thumb = null; }
    try { ink.release(); } catch ( e ) { /* the canvases are let go below with the page */ }
    this.saveDevice();
    this.teardown();
    this.o.onClose?.( { pageId: this.page.id, stored: this.stored, thumb } );
  }
  teardown() {
    for ( const f of this.off ) { try { f(); } catch ( e ) { /* gone */ } }
    this.off = [];
    this.modal( false );
    const hadFocus = !! this.root && this.root.contains( document.activeElement );
    if ( this.root ) this.root.remove();
    document.documentElement.classList.remove( 'np-open' );
    $( 'view' ).hidden = false;
    this.host.setNotePage?.( false );
    if ( current === this ) current = null;
    this.closed = true;
    this.app.viewer.resize();
    this.app.viewer.requestRender();
    // focus back to what opened the page (onClose may then name a better place: the page's thumbnail)
    const op = this.opener;
    if ( ( hadFocus || document.activeElement === document.body ) && op && op.isConnected && op.getClientRects().length && ! op.closest( '[inert]' ) ) op.focus( { preventScroll: true } );
  }
}

// One thumbnail of a stored page that has none (a blank, lined or grid page), made from its ink
// without opening it. Only while no note page is open (the two canvases are shared).
export async function makeThumb( notes, pageId ) {
  if ( current ) return null;
  const r = await notes.readPage( pageId );
  if ( current || ! r.header || r.header.bg.kind === 'view' ) return null;
  const host = el( 'div' );
  const kind = r.header.bg.kind;
  let ink = null, url = null;
  try {
    ink = new Ink( host, { sheet: r.header.sheet, strokes: r.strokes.map( toInk ).filter( ( s ) => s.points.length ), marks: marksList( r.marks ),
      count: r.count, stamp: () => notes.stamp(), background: { kind: kind === 'lined' || kind === 'grid' ? kind : 'blank' }, pencilSeen: true, finger: false } );
    url = ink.snapshot( 480, 'image/jpeg', 0.8 );
  } catch ( e ) { url = null; } finally { try { if ( ink ) { ink.o.onFinger = null; ink.release(); } } catch ( e ) { /* gone */ } }
  if ( ! url || url.indexOf( 'data:image/jpeg' ) !== 0 ) return null;
  const bytes = dataUrlBytes( url );
  notes.writeThumb( pageId, notes.stamp(), bytes );
  return bytes;
}
