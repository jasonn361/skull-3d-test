// The note page (stage 3a, STAGE3A-SPEC 2.5): the drawing screen over the whole window. It hosts
// ink.js, hands every stroke and mark to the notes store at once, and hides the 3D view while it
// is open. One page is open at a time.
import { Ink, PALETTE } from './ink.js';
import { packPoints, unpackPoints } from './notes_pack.js';
import { PAGE_SOON, PAGE_FULL, shownDeleted } from './notes_store.js';
import { compareHlc } from './review.js';
import { t, fill, nameOf } from './i18n.js';
import { notice } from './ui.js';
import { takeStill, currentView, showView, canTakeStill, modelVersion, dataUrlBytes, bytesUrl } from './still.js';
import { openShare } from './notes_share.js';

export const BLANK_SHEET = { w: 810, h: 1146 }; // a blank, lined or grid page (an A-paper shape)
export const ONE_ROW_MIN = 960; // from this window width the header and the tools share one row
const PEN_KEYS = { colours: [ 'colour_black', 'colour_blue', 'colour_red', 'colour_green', 'colour_white' ], widths: [ 'width_fine', 'width_medium', 'width_bold' ] };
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
  return { hlc: s.hlc, tool: s.tool === 1 ? 'highlighter' : 'pen', colour: s.colour, width: s.width, smooth: s.smooth, press: !! s.press, points: unpackPoints( s.pts, s.n ) || [] };
}
function toStore( s ) {
  return { hlc: s.hlc, tool: s.tool === 'highlighter' ? 1 : 0, colour: s.colour, width: s.width, smooth: s.smooth, press: !! s.press, n: s.points.length, pts: packPoints( s.points ) };
}
const marksList = ( marks ) => Object.keys( marks || {} ).map( ( k ) => ( { stroke: k, del: !! marks[ k ].del, hlc: marks[ k ].hlc } ) );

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
      if ( kind === 'view' ) {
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
    this.build();
    // the 3D view stops drawing (after the still): hidden, the governor quiet, the guard told
    this.host.closeMenus?.();
    $( 'view' ).hidden = true;
    this.host.setNotePage?.( true );
    document.documentElement.classList.add( 'np-open' );
    const dev = notes.device() || {};
    this.dev = { pencil: !! dev.pencil, finger: dev.pencil ? !! dev.finger : true, tool: [ 'pen', 'highlighter', 'eraser' ].includes( dev.tool ) ? dev.tool : 'pen',
      pen: { colour: dev.pen?.colour ?? 0, width: dev.pen?.width ?? 1 }, hl: { colour: dev.hl?.colour ?? 0, width: dev.hl?.width ?? 0 } };
    if ( this.dev.pen.colour >= PALETTE.pen.colours.length ) this.dev.pen.colour = 0;
    // black ink cannot be read on a dark still, nor white on paper: the pen starts with the one
    // that shows (for this visit; her own choice of any other colour is kept as it is)
    const darkSheet = this.page.bg?.kind === 'view' && ( this.page.bg.view?.look?.theme || this.app.state?.theme ) !== 'light';
    const WHITE = PEN_KEYS.colours.indexOf( 'colour_white' );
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
    } );
    this.ink.setTool( { tool: 'highlighter', colour: this.dev.hl.colour, width: this.dev.hl.width }, true );
    this.ink.setTool( { tool: 'pen', colour: this.dev.pen.colour, width: this.dev.pen.width }, true );
    this.ink.setTool( { tool: this.dev.tool }, true );
    this.dev.finger = this.ink.finger;
    this.syncHead();
    this.syncTools();
    this.syncLines();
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
        still = takeStill( app, { w: this.page.sheet.w, h: this.page.sheet.h } );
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
    // the page header: back and name, the page's place; at the right, options and Share
    const head = el( 'div' );
    head.id = 'np-head';
    const back = this.backBtn = button( 'np-back', fill( t( 'np_back' ), { name } ) );
    back.append( icon( 'back', 22 ), el( 'span', 'np-name', name ) );
    back.addEventListener( 'click', () => this.close() );
    this.place = el( 'span', 'np-place' );
    head.append( back, this.place );
    const side = el( 'div' );
    side.id = 'np-side';
    const more = this.moreBtn = button( 'np-icon', t( 'np_menu' ) );
    more.id = 'np-more';
    more.setAttribute( 'aria-haspopup', 'true' );
    more.setAttribute( 'aria-expanded', 'false' );
    more.append( icon( 'more' ) );
    more.addEventListener( 'click', () => this.toggleMenu() );
    const share = this.shareBtn = button( 'np-share' );
    share.id = 'np-share';
    share.append( icon( 'share', 20 ), el( 'span', null, t( 'share' ) ) );
    share.addEventListener( 'click', () => this.toggleShare() );
    side.append( more, share );
    // the tool bar
    const tools = this.tools = el( 'div' );
    tools.id = 'np-tools';
    tools.setAttribute( 'role', 'toolbar' );
    const tool = ( id, key, ico, fn ) => {
      const b = button( 'np-tool', t( key ) );
      b.dataset.tool = id;
      if ( ico ) b.append( icon( ico ) );
      b.addEventListener( 'click', fn );
      tools.append( b );
      return b;
    };
    this.b = {};
    for ( const id of [ 'pen', 'highlighter', 'eraser' ] ) this.b[ id ] = tool( id, 'tool_' + id, id, () => this.setTool( id ) );
    tools.append( el( 'span', 'np-sep' ) );
    this.b.colour = tool( 'colour', 'tool_colour', null, () => this.toggleStrip( 'colour' ) );
    this.b.colour.append( el( 'span', 'np-swatch' ) );
    this.b.width = tool( 'width', 'tool_width', null, () => this.toggleStrip( 'width' ) );
    this.b.width.append( el( 'span', 'np-line' ) );
    for ( const k of [ 'colour', 'width' ] ) { this.b[ k ].setAttribute( 'aria-haspopup', 'true' ); this.b[ k ].setAttribute( 'aria-expanded', 'false' ); }
    tools.append( el( 'span', 'np-sep' ) );
    this.b.undo = tool( 'undo', 'tool_undo', 'undo', () => { this.closePopup(); this.ink.undo(); this.syncTools(); } );
    this.b.redo = tool( 'redo', 'tool_redo', 'redo', () => { this.closePopup(); this.ink.redo(); this.syncTools(); } );
    // the switch shows its word (no hover on the iPad); only on a device with touch
    if ( ( navigator.maxTouchPoints || 0 ) > 0 ) {
      tools.append( el( 'span', 'np-sep' ) );
      const f = this.b.finger = button( 'np-finger' );
      f.id = 'np-finger';
      f.title = t( 'finger_switch' );
      f.append( icon( 'finger' ), el( 'span', 'np-finger-word', t( 'finger_switch' ) ) );
      f.addEventListener( 'click', () => this.setFinger( ! this.dev.finger ) );
      tools.append( f );
    }
    bar.append( head, tools, side );
    // the quiet lines lie over the drawing area and never change its size
    this.lines = el( 'div' );
    this.lines.id = 'np-lines';
    this.lines.setAttribute( 'role', 'status' );
    const wrap = el( 'div' );
    wrap.id = 'np-wrap';
    this.area = el( 'div' );
    this.area.id = 'np-area';
    wrap.append( this.area, this.lines );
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
    const ink = this.ink, tool = ink.tool, eraser = tool === 'eraser';
    for ( const id of [ 'pen', 'highlighter', 'eraser' ] ) this.b[ id ].setAttribute( 'aria-pressed', String( tool === id ) );
    const hl = tool === 'highlighter', tab = hl ? PALETTE.highlighter : PALETTE.pen, sel = hl ? this.dev.hl : this.dev.pen;
    const sw = this.b.colour.querySelector( '.np-swatch' );
    sw.style.background = tab.colours[ sel.colour ];
    sw.style.opacity = hl ? '0.75' : '1';
    const line = this.b.width.querySelector( '.np-line' );
    line.style.height = Math.max( 2, Math.min( 20, hl ? tab.widths[ sel.width ] * 0.62 : tab.widths[ sel.width ] * 1.6 ) ) + 'px';
    this.b.colour.disabled = this.b.width.disabled = eraser;
    this.b.undo.disabled = ! ink.canUndo();
    this.b.redo.disabled = ! ink.canRedo();
    if ( this.b.finger ) this.b.finger.setAttribute( 'aria-pressed', String( !! this.dev.finger ) );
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
    this.off.push( this.notes.onChange( ( m ) => this.onStoreChange( m ) ) );
  }

  // ---- drawing: every stroke and mark goes to the store at once ----
  onStroke( s ) {
    const first = ! this.stored;
    const rec = toStore( s );
    this.changed = true;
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
    p.then( () => { if ( ! this.closed ) { if ( first ) this.syncHead(); this.syncLines(); } } );
  }
  onMarks( ms ) {
    if ( ! this.stored ) return;
    this.changed = true;
    this.notes.writeMarks( this.page, ms ).then( () => { if ( ! this.closed ) this.syncLines(); } );
  }
  onPencilSeen() {
    const first = ! this.dev.pencil;
    this.dev.pencil = true;
    this.dev.finger = false;
    this.saveDevice();
    this.syncTools();
    if ( first ) notice( t( 'pencil_found' ), 12000 );
  }
  onStoreChange( m ) {
    if ( this.closed ) return;
    this.syncLines();
    if ( ! m || ( m.kind === 'page' && m.id !== this.page.id ) || m.kind === 'note' || m.kind === 'device' || m.kind === 'status' ) return;
    if ( ! this.stored ) return;
    // another tab or a loaded file changed this page: its strokes and marks are read again
    this.notes.readPage( this.page.id ).then( ( r ) => {
      if ( this.closed ) return;
      this.ink.setStrokes( r.strokes.map( toInk ).filter( ( s ) => s.points.length ), marksList( r.marks ) );
      this.count = r.count;
      this.syncLines();
    } );
  }
  saveDevice() {
    const d = this.dev;
    this.notes.writeDevice( { pencil: d.pencil, finger: d.finger, tool: d.tool, pen: { ...d.pen }, hl: { ...d.hl } } );
  }

  setTool( id ) {
    this.closePopup();
    this.dev.tool = id;
    this.ink.setTool( { tool: id } );
    this.saveDevice();
    this.syncTools();
  }
  setFinger( on ) {
    this.closePopup();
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
    left = Math.max( 8, Math.min( left, r.width - w - 8 ) );
    box.style.left = Math.round( left ) + 'px';
    box.style.top = Math.round( this.bar.getBoundingClientRect().bottom - r.top + 6 ) + 'px';
    anchor.setAttribute( 'aria-expanded', 'true' );
    notice( '', 1 ); // a passing line would lie over the strip or panel
    this.popup = { el: box, anchor, close };
    return box;
  }
  toggleStrip( what ) {
    const anchor = this.b[ what ];
    if ( this.popup && this.popup.anchor === anchor ) { this.closePopup(); return; }
    const hl = this.ink.tool === 'highlighter', tab = hl ? PALETTE.highlighter : PALETTE.pen, keys = hl ? HL_KEYS : PEN_KEYS, sel = hl ? this.dev.hl : this.dev.pen;
    const strip = el( 'div', 'np-strip' );
    strip.id = what === 'colour' ? 'np-colours' : 'np-widths';
    strip.setAttribute( 'role', 'group' );
    strip.setAttribute( 'aria-label', t( what === 'colour' ? 'tool_colour' : 'tool_width' ) );
    const values = what === 'colour' ? tab.colours : tab.widths;
    values.forEach( ( value, i ) => {
      const b = button( 'np-choice', t( ( what === 'colour' ? keys.colours : keys.widths )[ i ] ) );
      b.setAttribute( 'aria-pressed', String( sel[ what ] === i ) );
      if ( what === 'colour' ) {
        const dot = el( 'span', 'np-dot' );
        dot.style.background = value;
        if ( hl ) dot.style.opacity = '0.75';
        b.append( dot );
      } else {
        const line = el( 'span', 'np-line' );
        line.style.height = Math.max( 2, Math.min( 20, hl ? value * 0.62 : value * 1.6 ) ) + 'px';
        b.append( line );
      }
      b.addEventListener( 'click', () => {
        sel[ what ] = i;
        this.ink.setTool( what === 'colour' ? { colour: i } : { width: i } );
        this.saveDevice();
        this.closePopup( true );
        this.syncTools();
      } );
      strip.append( b );
    } );
    this.popupAt( anchor, strip, 'centre' );
  }
  toggleMenu() {
    if ( this.popup && this.popup.anchor === this.moreBtn ) { this.closePopup(); return; }
    const menu = el( 'div', 'np-menu' );
    menu.id = 'np-menu';
    menu.setAttribute( 'role', 'menu' );
    const row = ( key, ico, fn, cls ) => {
      const b = button( 'np-row' + ( cls ? ' ' + cls : '' ) );
      b.setAttribute( 'role', 'menuitem' );
      b.dataset.row = key;
      b.append( icon( ico, 20 ), el( 'span', null, t( key ) ) );
      b.addEventListener( 'click', fn );
      menu.append( b );
    };
    const bg = this.page.bg || {};
    if ( bg.kind === 'view' && bg.view && bg.view.section === this.app.section.id && ! this.o.retired ) {
      row( 'np_back_view', 'view', () => { const view = bg.view; this.close().then( () => { showView( this.app, view ); this.host.layout?.(); } ); } );
    }
    row( 'np_help', 'help', () => this.openHelp() );
    if ( this.ink.hasErased() ) row( 'np_restore_erased', 'restore', () => { this.closePopup(); this.ink.restoreErased(); this.syncTools(); } );
    if ( this.stored && ! this.headless ) row( 'page_delete', 'trash', () => this.deletePage(), 'danger' );
    this.popupAt( this.moreBtn, menu, 'right' );
  }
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
  toggleShare() {
    if ( this.popup && this.popup.anchor === this.shareBtn ) { this.closePopup(); return; }
    if ( ! this.stored ) return;
    this.closePopup();
    this.ink.flush();
    const share = openShare( { ink: this.ink, part: this.part, index: this.index, text: this.o.text ? this.o.text() : '', onClose: () => this.closePopup( true ), env: this.o.env } );
    this.popupAt( this.shareBtn, share.el, 'right', () => share.release() );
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
