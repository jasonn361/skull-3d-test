// The note page (stage 3a, STAGE3A-SPEC 2.5): the drawing screen over the whole window. It hosts
// ink.js, hands every stroke and mark to the notes store at once, and hides the 3D view while it
// is open. One page is open at a time.
import { sectionById } from './sections.js';
import * as THREE from 'three';
import { Ink, PALETTE, TAPE, PAPERS, K as INK } from './ink.js';
import { packPoints, unpackPoints } from './notes_pack.js';
import { freePlace } from './page_room.js';
import { PAGE_SOON, PAGE_FULL, PIC_PER_PAGE, PIC_MAX_BYTES, shownDeleted, pageOrder, pagePlace, okPicView, BOOKMARK } from './notes_store.js';
import { compareHlc } from './review.js';
import { fold } from './tree.js';
import { fill, getLang, nameCap, nameOf, t } from './i18n.js';
import { notice, leave } from './ui.js';
import { shared } from './cel-material.js';
import { takeStill, currentView, showView, canTakeStill, modelVersion, dataUrlBytes, bytesUrl, freeViewer, showAlone, noPale } from './still.js';
import { openShare, makePicture, shareFileName, shareWays, wrapText } from './notes_share.js';
import { Book, forgetLeaf } from './notes_book.js';
import { contentPartId, latinOf, nowId } from './content.js';
import { planGroup, paintGroup, isGroupPin, goToGroupPin, withRest } from './label_group.js';
import { PLACES, isOld, spotNow, spotThen, viewNow, sameModel, asThen } from './places.js';
import { valueAt } from './regions.js';

export const BLANK_SHEET = { w: 810, h: 1146 }; // a blank, lined or grid page (an A-paper shape)
export const ONE_ROW_MIN = 760; // from this window width the header and the tools share one row (the iPad upright: 810)
const PEN_KEYS = { colours: [ 'colour_black', 'colour_blue', 'colour_red', 'colour_green', 'colour_white', 'colour_orange', 'colour_purple', 'colour_pen_pink' ], widths: [ 'width_fine', 'width_medium', 'width_bold' ] };
const BASE_TOOLS = [ 'pen', 'highlighter', 'eraser' ], TOOLS = [ 'pen', 'highlighter', 'eraser', 'select', 'tape', 'text' ], STRIP_TOOLS = [ 'pen', 'highlighter', 'eraser', 'text' ];
const SHAPE_KEYS = { leader: 'add_leader', line: 'shape_line', arrow: 'shape_arrow', ellipse: 'shape_ellipse', box: 'shape_box' };
const WHITE = 4, QUICK = 4;
const HL_KEYS = { colours: [ 'colour_yellow', 'colour_hl_green', 'colour_pink' ], widths: [ 'width_hl_narrow', 'width_hl_wide' ] };
// ---- text boxes (the Chữ tool): three sizes in sheet px (16 at least: Safari zooms into a smaller field),
// the pen's colours. A box is stored by the notes store (addBox, editBox, moveBox, deleteBox, restoreBox).
export const TEXT_SIZES = [ 18, 22, 28 ];
const TEXT_KEYS = [ 'text_small', 'text_medium', 'text_large' ];
const TEXT_SMALL = 14, TEXT_READ = 17; // text under 14 px on the screen: the view comes closer, to 17 px
const PIC_MIN_W = 80; // a picture is never made narrower (sheet px)
// a sticky note's papers (note: 1 to 5): yellow, pink, blue, green, orange
const CHECK_OFF = '☐ '; // a checklist item (ticked: '☑ ')
const STICKY = [ null, '#fff1a1', '#ffd3e1', '#cfe8ff', '#d4f5c9', '#ffdcb0' ];
// 2026-12-16 (his ask: notes that stay on the model in 3D): a spot of a 3D picture's scene on the
// picture, x and y from 0 to 1 across its frame (null: behind the camera); back: the surface there
// faces away (the far side: the pin fades). cam: { p, t, up, fov (degrees), aspect (w / h) }
function camSpot( cam, p, n ) {
  const sub = ( a, b ) => [ a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] ], dot = ( a, b ) => a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ];
  const cross = ( a, b ) => [ a[ 1 ] * b[ 2 ] - a[ 2 ] * b[ 1 ], a[ 2 ] * b[ 0 ] - a[ 0 ] * b[ 2 ], a[ 0 ] * b[ 1 ] - a[ 1 ] * b[ 0 ] ];
  const unit = ( a ) => { const l = Math.hypot( a[ 0 ], a[ 1 ], a[ 2 ] ) || 1; return [ a[ 0 ] / l, a[ 1 ] / l, a[ 2 ] / l ]; };
  if ( ! cam || ! Array.isArray( cam.p ) || ! Array.isArray( cam.t ) || ! Array.isArray( cam.up ) ) return null;
  const f = unit( sub( cam.t, cam.p ) ), r = unit( cross( f, cam.up ) ), u = cross( r, f ), d = sub( p, cam.p ), z = dot( d, f );
  if ( z <= 1e-6 ) return null;
  const k = Math.tan( ( cam.fov || 30 ) * Math.PI / 360 ), asp = cam.aspect || 1;
  return { x: 0.5 + dot( d, r ) / ( z * k * asp ) / 2, y: 0.5 - dot( d, u ) / ( z * k ) / 2, back: dot( n, sub( cam.p, p ) ) < 0 };
}
// the camera's line of sight, and how far a point lies along it
function camAxis( cam ) {
  if ( ! cam || ! Array.isArray( cam.p ) || ! Array.isArray( cam.t ) ) return null;
  const f = [ cam.t[ 0 ] - cam.p[ 0 ], cam.t[ 1 ] - cam.p[ 1 ], cam.t[ 2 ] - cam.p[ 2 ] ], l = Math.hypot( ...f ) || 1;
  return [ f[ 0 ] / l, f[ 1 ] / l, f[ 2 ] / l ];
}
function camDepth( cam, p ) {
  const f = camAxis( cam );
  return f ? ( p[ 0 ] - cam.p[ 0 ] ) * f[ 0 ] + ( p[ 1 ] - cam.p[ 1 ] ) * f[ 1 ] + ( p[ 2 ] - cam.p[ 2 ] ) * f[ 2 ] : 0;
}
const PINS_KEY = 'skull.notes.pins3d', SPLIT_KEY = 'skull.notes.split', MINI_KEY = 'skull.notes.mini', MINI_SIZE_KEY = 'skull.notes.miniSize', MINI_POS_KEY = 'skull.notes.miniPos', MINI_MIN = 184; // (its row of buttons fits from here on)
// 2026-12-17 (his ask): the notes' 3D window is off until she turns it on (the 3D button of the bar: a tap
// turns it on or off, a hold picks Mini, Split or Full); then it stays as she left it, page after page
const VIEW_KEY = 'skull.notes.view3d', VIEW_LAST = 'skull.notes.view3dLast', VIEW_BACK = 'skull.notes.view3dBack';
const okView = ( v ) => v === 'mini' || v === 'split' || v === 'full';
const viewGet = ( k, d ) => { try { const v = localStorage.getItem( k ); return okView( v ) || v === 'off' ? v : d; } catch ( e ) { return d; } };
const viewWant = () => viewGet( VIEW_KEY, 'off' );
const viewSet = ( v ) => { try { localStorage.setItem( VIEW_KEY, v ); if ( okView( v ) && v !== 'full' ) localStorage.setItem( VIEW_LAST, v ); } catch ( e ) { /* this visit only */ } };
const keyOn = ( k, d ) => { try { const x = localStorage.getItem( k ); return x === null ? d : x === '1'; } catch ( e ) { return d; } };
const keySet = ( k, on ) => { try { localStorage.setItem( k, on ? '1' : '0' ); } catch ( e ) { /* this visit only */ } };
const pinsShown = () => { try { return localStorage.getItem( PINS_KEY ) !== '0'; } catch ( e ) { return true; } };
const STICKY_KEYS = [ null, 'sticky_yellow', 'sticky_pink', 'sticky_blue', 'sticky_green', 'sticky_orange' ];
const STICKY_H = 140;   // a new sticky note's height: room to write in by hand
const BOX_PAD = { x: 6, y: 4 }, BOX_GRIP_MIN = 60, BOX_MIN_W = 180, BOX_MARGIN = 24, BOX_MAX_TEXT = 4000, BOX_BASE = 5;
const BOX_FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", "Noto Sans", Arial, sans-serif';
// 2026-12-17 (his ask: page colours and styles): a page's look { kind, paper }: its own choice (header
// field look: { style, paper }, changed at any time; older builds keep the page as it was made) or,
// without one, what the page was made as (lined, grid, else blank); a 3D page keeps its picture
export const PAGE_STYLES = [ 'blank', 'lined', 'grid', 'dots', 'cornell' ];
export const PAGE_PAPERS = [ 'white', 'cream', 'gray', 'blue', 'green' ];
export function lookOf( h ) {
  const bg = ( h && h.bg ) || {}, L = h && h.look && typeof h.look === 'object' ? h.look : {};
  const made = bg.kind === 'lined' || bg.kind === 'grid' ? bg.kind : 'blank';
  const kind = bg.kind === 'view' || bg.kind === 'label' || bg.label ? made : PAGE_STYLES.includes( L.style ) ? L.style : made;
  return { kind, paper: PAGE_PAPERS.includes( L.paper ) ? L.paper : 'white' };
}
const ruledLook = ( L ) => L.kind !== 'blank';
const LOOK_KEY = 'skull.notes.look';
// the look chosen for new pages ({ style, paper }; white paper and the page's own style when none)
function lookDefault() {
  try { const d = JSON.parse( localStorage.getItem( LOOK_KEY ) || 'null' ); if ( d && typeof d === 'object' ) return { style: PAGE_STYLES.includes( d.style ) ? d.style : null, paper: PAGE_PAPERS.includes( d.paper ) ? d.paper : 'white' }; } catch ( e ) { /* none */ }
  return { style: null, paper: 'white' };
}
const ruledBg = ( bg, look ) => ruledLook( lookOf( { bg, look } ) );
// the height of a line: on ruled paper the rule's own step, so typed lines sit on the rules
export const boxLine = ( size, ruled ) => ( ruled && size <= 28 ? INK.RULE_STEP : Math.round( size * 1.4 ) );
let measure = null;
// where the first baseline lies under the top of a line of this size (as the browser lays the line out)
function boxBase( size, lh ) {
  let a = size * 0.93, d = size * 0.25;
  try {
    if ( ! measure ) measure = document.createElement( 'canvas' ).getContext( '2d' );
    measure.font = '400 ' + size + 'px ' + BOX_FONT;
    const m = measure.measureText( 'Hg' );
    if ( m.fontBoundingBoxAscent > 0 ) { a = m.fontBoundingBoxAscent; d = m.fontBoundingBoxDescent; }
  } catch ( e ) { /* the usual shape of a font */ }
  return ( lh - ( a + d ) ) / 2 + a;
}
// two versions of one box (two devices changed it at once) lie at one place: the later one is shown under the earlier
function placeBoxes( list, heightOf ) {
  const foot = new Map(), at = new Map();
  for ( const b of list ) {
    let y = b.y;
    if ( b.clash && b.prev ) { if ( foot.has( b.prev ) ) y = Math.max( y, foot.get( b.prev ) + 12 ); foot.set( b.prev, y + heightOf( b ) ); }
    at.set( b, y );
  }
  return at;
}
const sortBoxes = ( list ) => list.slice().sort( ( a, b ) => compareHlc( a.hlc, b.hlc ) );
// a box with words, or a sticky or pinned note kept for the ink written on it (2026-12-17)
export const boxShown = ( b ) => !! ( b.text && b.text.trim() ) || ( ! b.pic && !! ( b.note || b.at ) );
function markClashes( list ) {
  const n = new Map();
  for ( const b of list ) if ( b.prev ) n.set( b.prev, ( n.get( b.prev ) || 0 ) + 1 );
  for ( const b of list ) b.clash = !! b.prev && n.get( b.prev ) > 1;
}
// how tall a stored box can be at most: a picture's height; a text's when every letter is as wide as it is high
const boxMost = ( b ) => ( b.pic ? b.w * b.pic.ar : Math.max( b.h || 0, 3 * b.size, 2 * BOX_PAD.y + Math.max( INK.RULE_STEP, b.size * 1.4 ) * b.text.split( '\n' ).reduce( ( n, s ) => n + 1 + Math.floor( s.length * b.size / Math.max( 20, b.w - 2 * BOX_PAD.x ) ), 0 ) ) );
// the boxes into a picture of the page (the thumbnail, Share): under the ink, as on the page
// 2026-12-17 (his ask): a box's text style (fmt bits: 1 bold, 2 italic, 4 underline, 8 struck through)
export const boxFont = ( b ) => ( ( b.fmt & 2 ) ? 'italic ' : '' ) + ( ( b.fmt & 1 ) ? '700 ' : '400 ' ) + b.size + 'px ' + BOX_FONT;
export function paintBoxes( c, boxes, ruled, pics ) {
  // the pictures first (brief 12 item 9): under the typed text, as on the page; one not read yet: its place
  for ( const b of sortBoxes( boxes.filter( ( b ) => b.hlc && b.pic ) ) ) {
    const img = pics && pics.get( b.pic.id ), h = b.w * b.pic.ar;
    c.save();
    try {
      if ( img && img.complete && img.naturalWidth ) c.drawImage( img, b.x, b.y, b.w, h );
      else { c.fillStyle = '#e3e8ef'; c.fillRect( b.x, b.y, b.w, h ); }
    } catch ( e ) { /* the page without this picture */ }
    c.restore();
  }
  const list = sortBoxes( boxes.filter( ( b ) => b.hlc && ! b.pic && boxShown( b ) ) );
  if ( ! list.length ) return;
  markClashes( list );
  c.save();
  c.textAlign = 'left'; c.textBaseline = 'alphabetic';
  const lines = new Map();
  for ( const b of list ) { c.font = boxFont( b ); lines.set( b, b.text.trim() ? wrapText( c, b.text, Math.max( 20, b.w - 2 * BOX_PAD.x ) ) : [] ); }
  const at = placeBoxes( list, ( b ) => Math.max( lines.get( b ).length * boxLine( b.size, ruled ) + 2 * BOX_PAD.y, b.h || 0 ) );
  for ( const b of list ) {
    const lh = boxLine( b.size, ruled ), base = boxBase( b.size, lh );
    if ( b.note ) {   // a sticky note: its yellow paper under the words
      const h = Math.max( lines.get( b ).length * lh + 2 * BOX_PAD.y, 3 * b.size, b.h || 0 );
      c.fillStyle = 'rgba(0,0,0,0.12)'; c.fillRect( b.x + 2, at.get( b ) + 3, b.w, h );
      c.fillStyle = STICKY[ b.note ] || STICKY[ 1 ]; c.fillRect( b.x, at.get( b ), b.w, h );
    }
    c.font = boxFont( b );
    c.fillStyle = PALETTE.pen.colours[ b.colour ] || PALETTE.pen.colours[ 0 ];
    lines.get( b ).forEach( ( line, i ) => {
      const x0 = b.x + BOX_PAD.x, y0 = at.get( b ) + BOX_PAD.y + i * lh + base;
      c.fillText( line, x0, y0 );
      // underlined, struck through: a line under the words or through their middle
      if ( b.fmt & 12 ) {
        const w = c.measureText( line ).width, t = Math.max( 1, b.size / 14 );
        if ( b.fmt & 4 ) c.fillRect( x0, y0 + Math.max( 1.5, b.size * 0.12 ), w, t );
        if ( b.fmt & 8 ) c.fillRect( x0, y0 - b.size * 0.3, w, t );
      }
    } );
  }
  c.restore();
}

const $ = ( id ) => document.getElementById( id );
// brief 38: the bands over and under the sheet (the page before, the next page): the room they lie
// in (area px) and how far past it she pulls to go there
export const GO_ROOM = 84, GO_PULL = 110;
export const THUMB_LONG = 480; // px on the long side of a page's thumbnail
// the words of a band: { kind: "Trang tiếp", where: "Trang 2 · Xương trán", text } for a target
// { kind: 'page' | 'part' | 'region', i, name: { vi, en }, labelKey }
export function goLabel( dir, tg ) {
  const page = fill( t( 'page_label' ), { n: tg.i } ), part = nameOf( tg.name );
  const kind = t( 'np_go_' + ( dir === 'prev' ? 'prev' : 'next' ) + '_' + tg.kind );
  const where = tg.kind === 'page' ? page + ' · ' + part : tg.kind === 'part' ? part + ' · ' + page : t( tg.labelKey ) + ' · ' + part + ' · ' + page;
  return { kind, where, text: kind + ': ' + where };
}
const reduceMotion = () => !! window.matchMedia?.( '(prefers-reduced-motion: reduce)' ).matches;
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
  grip: '<g fill="currentColor" stroke="none"><circle cx="9" cy="6" r="1.6"/><circle cx="15" cy="6" r="1.6"/><circle cx="9" cy="12" r="1.6"/><circle cx="15" cy="12" r="1.6"/><circle cx="9" cy="18" r="1.6"/><circle cx="15" cy="18" r="1.6"/></g>',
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
  dots: '<rect x="5.5" y="3.5" width="13" height="17" rx="1.6"/><g fill="currentColor" stroke="none"><circle cx="9" cy="8" r="0.9"/><circle cx="12" cy="8" r="0.9"/><circle cx="15" cy="8" r="0.9"/><circle cx="9" cy="12" r="0.9"/><circle cx="12" cy="12" r="0.9"/><circle cx="15" cy="12" r="0.9"/><circle cx="9" cy="16" r="0.9"/><circle cx="12" cy="16" r="0.9"/><circle cx="15" cy="16" r="0.9"/></g>',
  cornell: '<rect x="5.5" y="3.5" width="13" height="17" rx="1.6"/><path d="M9.5 3.5v12.5M5.5 16h13M11.5 8h5M11.5 11h5"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  bullets: '<path d="M10 7h9M10 12h9M10 17h9"/><g fill="currentColor" stroke="none"><circle cx="5.5" cy="7" r="1.4"/><circle cx="5.5" cy="12" r="1.4"/><circle cx="5.5" cy="17" r="1.4"/></g>',
  numbers: '<path d="M10.5 7h8.5M10.5 12h8.5M10.5 17h8.5"/><path d="M4.5 5.5l1.4-.8V9M4.3 10.8c.4-.6 2.3-.7 2.2.5-.1.9-2.3 1.9-2.3 2.7h2.5M4.4 15.5h2.2l-1.2 1.3c1 0 1.5.5 1.3 1.2-.2.8-1.8.9-2.4.3" stroke-width="1.2"/>',
  palette: '<path d="M12 3.5a8.5 8.5 0 1 0 0 17c1.2 0 1.8-.8 1.8-1.7 0-1.2-1-1.6-1-2.6 0-.9.7-1.5 1.6-1.5h2.2a3.9 3.9 0 0 0 3.9-3.9C20.5 6.8 16.7 3.5 12 3.5z"/><g fill="currentColor" stroke="none"><circle cx="8" cy="11" r="1.2"/><circle cx="10.5" cy="7.5" r="1.2"/><circle cx="14.8" cy="7.8" r="1.2"/></g>',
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
  text: '<path d="M5.5 7.5V5h13v2.5"/><path d="M12 5v14"/><path d="M9.2 19h5.6"/>',
  add: '<circle cx="12" cy="12" r="8.5"/><path d="M12 8v8M8 12h8"/>',
  line: '<path d="M5 19 19 5"/>',
  arrow: '<path d="M5 19 19 5"/><path d="M11.5 5H19v7.5"/>',
  ellipse: '<circle cx="12" cy="12" r="7.5"/>',
  box: '<rect x="4.5" y="6" width="15" height="12" rx="1"/>',
  checklist: '<rect x="4" y="5" width="5" height="5" rx="1"/><path d="M5 15.5l1.5 1.5 2.5-3"/><path d="M12 7.5h8M12 16h8"/>',
  star: '<path d="M12 3.8l2.5 5.2 5.7.7-4.2 3.9 1.1 5.6L12 16.4l-5.1 2.8 1.1-5.6-4.2-3.9 5.7-.7z"/>',
  split: '<rect x="3.5" y="5" width="17" height="14" rx="2"/><path d="M12 5v14"/>',
  expand: '<path d="M14 4.5h5.5V10M10 19.5H4.5V14M19.5 4.5 13.5 10.5M4.5 19.5l6-6"/>',
  minus: '<path d="M6 12h12"/>',
  cube: '<path d="M12 3.5 19.5 7.5v9L12 20.5 4.5 16.5v-9z"/><path d="M4.5 7.5 12 11.5l7.5-4M12 11.5v9"/>',
  toc: '<path d="M9 6.5h11M9 12h11M9 17.5h11"/><circle cx="4.8" cy="6.5" r="1.2" fill="currentColor"/><circle cx="4.8" cy="12" r="1.2" fill="currentColor"/><circle cx="4.8" cy="17.5" r="1.2" fill="currentColor"/>',
  pin: '<path d="M12 21s-6.5-6.2-6.5-11A6.5 6.5 0 0 1 18.5 10c0 4.8-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.4"/>',
  sticky: '<path d="M5.5 4.5h13v9.5l-4.5 4.5h-8.5z"/><path d="M18.5 14h-4.5v4.5"/><path d="M8.5 8.5h7M8.5 11.5h4.5"/>',
  leader: '<circle cx="6" cy="18" r="2.2" fill="currentColor"/><path d="M7.5 16.5 19 5"/>',
  next: '<path d="M9.5 5.5 16 12l-6.5 6.5"/>',
  label: '<rect x="4" y="4.5" width="7" height="15" rx="1.5"/><path d="M14 8h6M14 12h6M14 16h6"/>',
  image: '<rect x="3.5" y="5" width="17" height="14" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M4 17.5l5-4.5 3.5 3 3-2.5 4.5 4"/>',
  camera: '<path d="M4 8.5h3l1.6-2.5h6.8L17 8.5h3v10.5H4z"/><circle cx="12" cy="13.5" r="3.4"/>',
  view: '<rect x="3" y="4.5" width="18" height="15" rx="2"/><path d="M12 8l4 2.2v4.6L12 17l-4-2.2v-4.6zM12 12.4l4-2.2M12 12.4L8 10.2M12 12.4V17"/>',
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

// the pages of a part that are not deleted, in her order (oldest first; a page made from inside
// another right after it: pageOrder)
export function livePages( notes, partId ) {
  return notes.pagesFor( partId ).filter( ( h ) => ! shownDeleted( h ) ).sort( pageOrder );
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
const LABEL_FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", "Noto Sans", Arial, sans-serif';
let measureCtx = null;
// the drawn width of text in a CSS font (to set the Latin name after an answer)
function textWidth( text, font ) {
  try { measureCtx = measureCtx || document.createElement( 'canvas' ).getContext( '2d' ); measureCtx.font = font; return measureCtx.measureText( String( text || '' ) ).width; }
  catch ( e ) { return String( text || '' ).length * 7; }
}
// Where an answer's Latin name stands: after the answer on its line, else on a line of its own under it. It is never
// cut (bug sweep 2026-12-26: "Linea supracondylaris me…", and a long answer had no Latin name at all).
// font: the family the words are drawn in (the page's own on the screen, the system's in a picture of the page)
function latinSpot( r, name, latin, font ) {
  const after = textWidth( name, '400 13px ' + font ) + 10, room = r.w - 30;
  const fits = after + textWidth( latin, 'italic 400 11.5px ' + font ) + 2 <= room;
  return fits ? { x: r.x + 30 + after, y: r.y + 20, w: room - after } : { x: r.x + 30, y: r.y + 34, w: room };
}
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
// A joint or a space painted on a bone lies over the bone's own places: the hip joint on the head of the femur. Of the two
// the page asks for the bone's own place, as the textbook's figure of the bone does (coordinator, 2026-12-28). It goes when
// at least half of it lies on places of which it covers half or more; a suture within a larger part stays.
const OF_NO_BONE = /^(joint|space)\./;
function overOwnPlaces( regions, entry, own ) {
  const faces = regions?.facesOf( entry.id );
  if ( ! faces?.size ) return false;
  const held = new Set();
  for ( const place of own ) {
    const its = regions.facesOf( place.id );
    if ( ! its?.size ) continue;
    let all = 0, shared = 0;
    for ( const [ face, area ] of its ) { all += area; if ( faces.has( face ) ) shared += area; }
    if ( shared >= all / 2 ) for ( const face of its.keys() ) if ( faces.has( face ) ) held.add( face );
  }
  let all = 0, over = 0;
  for ( const [ face, area ] of faces ) { all += area; if ( held.has( face ) ) over += area; }
  return over >= all / 2;
}
// the landmarks of a part that a label page can ask for (the ones her depth setting shows)
export function labelEntries( app, partId ) {
  const lm = app.landmarks;
  if ( ! lm || typeof lm.cardRows !== 'function' ) return [];
  try {
    const list = lm.cardRows( { id: partId } ).filter( ( e ) => lm.entitled( e ) );
    const own = list.filter( ( e ) => e.id.startsWith( contentPartId( partId ) + '.' ) );
    return list.filter( ( e ) => ! OF_NO_BONE.test( e.id ) || ! overOwnPlaces( lm.regions, e, own ) );
  } catch ( e ) { return []; }
}
// ---- where a label line ends. A line must end on its landmark as the picture shows it: on the
// coloured patch of a region (its middle as seen from here, not the stored pin, which can sit on the
// patch's far edge or round the side of the bone), or on what shows of a drawn line. A landmark that
// shows too little from here (seen edge on, behind the bone, or under another patch) is not asked for.
const LABEL_LIFT = 0.0015;    // m: a sample is lifted this far off the bone for the cover test (as a pin)
const LABEL_FACING = 0.3;     // a piece of a region that faces the eye less than this is seen edge on: not counted
const LABEL_AREA = 150;       // sheet units squared: an area landmark that shows less than this is not asked for
const LABEL_ZONE = 450;       // the same for a zone (a pale wash, so it must show more to be seen)
const LABEL_LENGTH = 24;      // sheet units: the same for a drawn line
const LABEL_BAND = 0.001;     // m: a landmark drawn as a band is a line to point at from this half width on
const LABEL_SAMPLES = 360;    // the most pieces of one region looked at
function labelSamples( app, id, c ) {
  // c.meshOf (a group's label page, label_group.js): each landmark on its own part's mesh
  const lm = app.landmarks, regions = lm.regions, curves = lm.curves, mesh = ( c.meshOf && c.meshOf( id ) ) || c.mesh;
  const level = app.viewer.level || 'full', own = app.viewer.level ? app.viewer.levelOf( mesh.userData.partId ) : level;
  const inCrop = ( q ) => q && q.u >= c.crop.u0 && q.u <= c.crop.u1 && q.v >= c.crop.v0 && q.v <= c.crop.v1;
  const blocked = ( p ) => { try { return !! lm.pins._blocked( c.eye, p, c.meshes ); } catch ( e ) { return false; } };
  const px = ( q ) => [ q.u * c.w, q.v * c.h ];
  mesh.updateWorldMatrix( true, false );
  const line = curves && curves.byId && curves.byId.get( id ), rec = regions && regions.byId && regions.byId.get( id );
  const cut = rec && typeof regions._cut === 'function' ? regions._cut( rec, level, mesh.geometry ) : null;
  // a drawn line: points along it (of the temporal and nuchal lines lifted off the bone already; of a band along an edge
  // or a groove lifted here; a tooth's ridges are finer than LABEL_BAND, no line can point at them)
  const band = cut && cut.line && cut.line.w >= LABEL_BAND && cut.line.ways[ 0 ].length > 1;
  const ways = line && line.curve ? line.curve[ own ] || line.curve.full || []
    : band ? cut.line.ways.map( ( way ) => way.map( ( q ) => q.at.clone().addScaledVector( q.n, LABEL_LIFT ).toArray() ) ) : null;
  if ( ways ) {
    let best = null;
    for ( const way of ways ) {
      let run = [], len = 0;
      const end = () => { if ( run.length && ( ! best || len > best.len ) ) best = { run, len }; run = []; len = 0; };
      for ( let i = 0; i < way.length; i ++ ) {
        for ( let f = 0; f < ( i < way.length - 1 ? 4 : 1 ); f ++ ) {
          const a = way[ i ], b = way[ Math.min( i + 1, way.length - 1 ) ], t = f / 4;
          const p = new THREE.Vector3( a[ 0 ] + ( b[ 0 ] - a[ 0 ] ) * t, a[ 1 ] + ( b[ 1 ] - a[ 1 ] ) * t, a[ 2 ] + ( b[ 2 ] - a[ 2 ] ) * t ).applyMatrix4( mesh.matrixWorld );
          const q = c.proj( p );
          if ( ! inCrop( q ) || blocked( p ) ) { end(); continue; }
          if ( run.length ) { const [ x0, y0 ] = px( run[ run.length - 1 ] ), [ x1, y1 ] = px( q ); len += Math.hypot( x1 - x0, y1 - y0 ); }
          q.at = len; run.push( q );
        }
      }
      end();
    }
    if ( ! best ) return null;
    const mid = best.run.reduce( ( m, q ) => Math.abs( q.at - best.len / 2 ) < Math.abs( m.at - best.len / 2 ) ? q : m );
    return { kind: 'line', u: mid.u, v: mid.v, len: best.len };
  }
  // a region: the pieces (triangles) of its patch that face the eye, lie in the picture and are not behind a bone
  if ( ! rec ) return null;
  const list = regions.byPart && regions.byPart.get( rec.part ) || [];
  const out = { kind: 'region', point: ( lm.byId && lm.byId.get( id ) && lm.byId.get( id ).kind ) === 'point', zone: !! rec.zone, order: list.indexOf( rec ), cut, samples: [] };
  const nm = new THREE.Matrix3().getNormalMatrix( mesh.matrixWorld );
  const look = ( p, n ) => { const d = c.eye.clone().sub( p ), l = d.length() || 1; return n.dot( d ) / l; };
  if ( cut && cut.tris.length ) {
    const pos = mesh.geometry.getAttribute( 'position' ), nor = mesh.geometry.getAttribute( 'normal' );
    const n = cut.tris.length, step = Math.max( 1, Math.ceil( n / ( c.maxSamples || LABEL_SAMPLES ) ) );
    const gOf = ( i ) => valueAt( cut, i, 1 / 3, 1 / 3, 1 / 3 );
    let idx = [];
    for ( let i = 0; i < n; i += step ) if ( gOf( i ) < 0 ) idx.push( i );
    // a small patch (a point) may have no piece wholly inside it: its most inside piece stands for it
    if ( ! idx.length ) { let m = 0; for ( let i = 1; i < n; i ++ ) if ( gOf( i ) < gOf( m ) ) m = i; idx = [ m ]; }
    const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), N = new THREE.Vector3(), V = new THREE.Vector3();
    for ( const i of idx ) {
      const ia = cut.corners[ i * 3 ], ib = cut.corners[ i * 3 + 1 ], ic = cut.corners[ i * 3 + 2 ];
      A.fromBufferAttribute( pos, ia ).applyMatrix4( mesh.matrixWorld );
      B.fromBufferAttribute( pos, ib ).applyMatrix4( mesh.matrixWorld );
      C.fromBufferAttribute( pos, ic ).applyMatrix4( mesh.matrixWorld );
      N.copy( B ).sub( A ).cross( V.copy( C ).sub( A ) );
      if ( N.lengthSq() < 1e-20 ) continue;
      N.normalize();
      if ( nor ) {   // the face's side: the way its corners' normals point
        V.fromBufferAttribute( nor, ia ).add( C.clone().fromBufferAttribute( nor, ib ) ).add( C.clone().fromBufferAttribute( nor, ic ) ).applyMatrix3( nm );
        if ( V.dot( N ) < 0 ) N.negate();
      }
      const P = A.clone().add( B ).add( C ).divideScalar( 3 );
      if ( look( P, N ) < LABEL_FACING ) continue;
      const q = c.proj( P );
      if ( ! inCrop( q ) || blocked( P.clone().addScaledVector( N, LABEL_LIFT ) ) ) continue;
      const qa = c.proj( A ), qb = c.proj( B ), qc = c.proj( C );
      const area = qa && qb && qc ? Math.abs( ( qb.u - qa.u ) * c.w * ( qc.v - qa.v ) * c.h - ( qc.u - qa.u ) * c.w * ( qb.v - qa.v ) * c.h ) / 2 : 0;
      out.samples.push( { u: q.u, v: q.v, area: area * step, face: cut.tris[ i ] } );
    }
  }
  // no piece of it shows: its name spots, then its pin, for a point (a tiny patch)
  if ( ! out.samples.length && ( out.point || ( cut && cut.ribbon ) ) ) {   // (or a drawn landmark: a ribbon, no pieces of the bone)
    for ( const s of rec.spots || [] ) {
      const P = s.at.clone().applyMatrix4( mesh.matrixWorld ), N = s.normal.clone().applyMatrix3( nm ).normalize();
      if ( look( P, N ) < LABEL_FACING ) continue;
      const q = c.proj( P );
      if ( inCrop( q ) && ! blocked( P.clone().addScaledVector( N, LABEL_LIFT ) ) ) { out.samples.push( { u: q.u, v: q.v, area: 0 } ); break; }
    }
  }
  return out.samples.length ? out : null;
}
// the landmarks of a label page (at most LABEL_MAX, in the card's order) and where each one's line ends
function labelPick( app, entries, c ) {
  const pool = [];
  for ( const e of entries ) {
    let s = null;
    try { s = labelSamples( app, e.id, c ); } catch ( err ) { s = null; }
    if ( s ) { s.id = e.id; s.left = s.samples; pool.push( s ); }
  }
  const shows = ( s ) => s.kind === 'line' ? s.len * c.k >= LABEL_LENGTH
    : s.left.length > 0 && ( s.point || s.left.reduce( ( a, x ) => a + x.area, 0 ) * c.k * c.k >= ( s.zone ? LABEL_ZONE : LABEL_AREA ) );
  // Patches that share a place on the bone: a plain patch drawn over a zone (a wash under the others)
  // shows clearly there and hides that piece of the zone. Any other pair (two zones, two plain patches)
  // mixes or hides one another, so a landmark that would share more than a fifth of what shows of it,
  // or of one already taken, is not taken (the teeth: the crown and the thirds are not asked together).
  const insideOf = ( s ) => {
    if ( s.inside ) return s.inside;
    const set = new Set(), cut = s.cut;
    if ( cut ) for ( let i = 0; i < cut.tris.length; i ++ ) if ( valueAt( cut, i, 1 / 3, 1 / 3, 1 / 3 ) < 0 ) set.add( cut.tris[ i ] );
    return ( s.inside = set );
  };
  const over = ( a, b ) => b.zone && ! a.zone && a.order > b.order;   // a is drawn clearly over b
  const area = ( list ) => list.reduce( ( t, x ) => t + x.area, 0 ) + 1e-9;
  const take = [];
  for ( const s of pool ) {
    if ( take.length >= ( c.max || LABEL_MAX ) ) break;
    if ( ! shows( s ) ) continue;
    if ( s.kind === 'line' ) { take.push( s ); continue; }
    let ok = true, left = s.left;
    const lose = new Map();
    for ( const a of take ) {
      if ( a.kind !== 'region' ) continue;
      const aIn = insideOf( a ), sIn = insideOf( s );
      const sHit = left.filter( ( x ) => aIn.has( x.face ) ), aHit = a.left.filter( ( x ) => sIn.has( x.face ) );
      if ( ! sHit.length && ! aHit.length ) continue;
      if ( over( s, a ) ) { lose.set( a, aHit ); continue; }
      if ( over( a, s ) ) { left = left.filter( ( x ) => ! aIn.has( x.face ) ); continue; }
      if ( area( sHit ) > 0.2 * area( left ) || area( aHit ) > 0.2 * area( a.left ) ) { ok = false; break; }
      left = left.filter( ( x ) => ! aIn.has( x.face ) );
      lose.set( a, aHit );
    }
    if ( ! ok || ! shows( { ...s, left } ) ) continue;
    let fine = true;
    for ( const [ a, hit ] of lose ) if ( ! shows( { ...a, left: a.left.filter( ( x ) => ! hit.includes( x ) ) } ) ) { fine = false; break; }
    if ( ! fine ) continue;
    for ( const [ a, hit ] of lose ) a.left = a.left.filter( ( x ) => ! hit.includes( x ) );
    s.left = left;
    take.push( s );
  }
  // a region's line ends on the piece nearest the middle of what shows of it
  return take.map( ( s ) => {
    if ( s.kind === 'line' ) return { id: s.id, u: s.u, v: s.v };
    if ( ! s.left.length ) return { id: s.id, u: s.samples[ 0 ].u, v: s.samples[ 0 ].v };
    let W = 0, mu = 0, mv = 0;
    for ( const x of s.left ) { const a = x.area + 1e-9; W += a; mu += x.u * a; mv += x.v * a; }
    mu /= W; mv /= W;
    const d = ( x ) => Math.hypot( ( x.u - mu ) * c.w, ( x.v - mv ) * c.h );
    const at = s.left.reduce( ( m, x ) => d( x ) < d( m ) ? x : m );
    return { id: s.id, u: at.u, v: at.v };
  } );
}
function planLabel( app, part, sheet ) {
  freeViewer( app ); // the corner model gives the 3D view back first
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
  const cw = ( u1 - u0 ) * w, ch = ( v1 - v0 ) * h;
  // a gutter of TAG_GUTTER on each side of the picture for the numbered tags (labelTags). Two layouts:
  // the picture on top with the lines below it, or the picture at the left with the lines beside it.
  // The one that shows the part larger is used (a tall narrow bone goes beside, the rest on top).
  const boxBelow = { x: 40 + TAG_GUTTER, y: 118, w: sheet.w - 80 - 2 * TAG_GUTTER, h: 430 }, boxSide = { x: 40 + TAG_GUTTER, y: 118, w: 320 - 2 * TAG_GUTTER, h: sheet.h - 118 - 60 };
  const fit = ( b ) => Math.min( b.w / cw, b.h / ch ), below = fit( boxBelow ) >= fit( boxSide ), box = below ? boxBelow : boxSide;
  const k = fit( box ), pw = cw * k, ph = ch * k;
  // the landmarks that show from here, each with the point of it its line ends on (labelPick)
  const eye = cam.getWorldPosition( cam.position.clone() ), meshes = typeof v.pickables === 'function' ? v.pickables() : [];
  const seen = labelPick( app, entries, { proj, eye, meshes, mesh, w, h, k, crop: { u0, v0, u1, v1 } } );
  if ( ! seen.length ) return null;
  const pic = { x: Math.round( box.x + ( box.w - pw ) / 2 ), y: box.y, w: Math.round( pw ), h: Math.round( ph ) };
  let pins = seen.map( ( s ) => ( { id: s.id, x: Math.round( pic.x + ( s.u - u0 ) * w * k ), y: Math.round( pic.y + ( s.v - v0 ) * h * k ) } ) ).sort( ( a, b ) => a.y - b.y || a.x - b.x );
  // numbered the way the tags read: the left column top to bottom, then the right column
  // (twice: landmarks on the very same spot settle into their tags' order on the second go)
  for ( let go = 0; go < 2; go ++ ) {
    const tags = labelTags( { pic, pins } ), rank = ( i ) => ( tags[ i ].side === 'left' ? 0 : 1e6 ) + tags[ i ].y;
    pins = pins.map( ( q, i ) => [ q, rank( i ) ] ).sort( ( a, b ) => a[ 1 ] - b[ 1 ] ).map( ( a ) => a[ 0 ] );
  }
  const r5 = ( x ) => Math.round( x * 1e7 ) / 1e7;
  return { layout: below ? 'below' : 'side', crop: [ r5( u0 ), r5( v0 ), r5( u1 ), r5( v1 ) ], pic, pins, rows: labelRows( sheet, pins.length, below, pic.y + pic.h ) };
}
// ---- the tags of a label page: each landmark gets its own colour (its patch on the bone, its leader
// line, its numbered tag and its numbered line all wear it) and a numbered tag in a column beside the
// picture, joined to the landmark by a leader line, so no number sits on the bone or on another number
export const LABEL_COLOURS = [ '#d1343a', '#2266c4', '#1d8a4a', '#d9780f', '#7d4cc2', '#8a5a2b', '#c23f8f', '#0f8a9a', '#6b7a12', '#3a4596',
  '#e0a000', '#ad1457', '#455a64', '#0288d1', '#7cb342', '#f06050' ]; // 16: a page of figures asks at most 16
export const labelColour = ( i ) => LABEL_COLOURS[ i % LABEL_COLOURS.length ];
// the same colours for the words on the paper (the answers), each darkened as far as it takes to read there: 4.5 to 1
// on every paper (amber on white paper was 2.2 to 1)
const LABEL_INKS = [ '#cb3238', '#2266c4', '#1a7c43', '#a35a0b', '#7d4cc2', '#8a5a2b', '#b83c88', '#0d7886', '#667411', '#3a4596',
  '#8d6500', '#ad1457', '#455a64', '#0272b0', '#52762c', '#b6493d' ];
const labelInk = ( i ) => LABEL_INKS[ i % LABEL_INKS.length ];
export const TAG_R = 11; // a tag's radius (sheet units)
const TAG_HIT = TAG_R + 3; // its button's
const TAG_GAP = 2 * TAG_R + 5, TAG_GUTTER = 32;
// label: { pic, pins } -> per pin, in pin order: { x, y, side: 'left' | 'right' } (sheet units).
// A pin goes to the column on its own side of the picture; a column with more tags than fit gives its
// pins nearest the middle to the other one. In a column the tags keep their pins' order from top to
// bottom, as near their pins' heights as the spacing allows, so the leader lines do not cross.
export function labelTags( label ) {
  if ( Array.isArray( label.figs ) && label.figs.length ) {
    const out = new Array( label.pins.length );
    label.figs.forEach( ( fig, fi ) => {
      const idx = label.pins.map( ( q, i ) => i ).filter( ( i ) => ( label.pins[ i ].f | 0 ) === fi );
      const sub = labelTags( { pic: fig.pic, pins: idx.map( ( i ) => label.pins[ i ] ) } );
      idx.forEach( ( i, j ) => { out[ i ] = sub[ j ]; } );
    } );
    return out;
  }
  const p = label.pic, pins = label.pins, mid = p.x + p.w / 2;
  const top = p.y + TAG_R, bottom = Math.max( top, p.y + p.h - TAG_R ), fit = Math.floor( ( bottom - top ) / TAG_GAP ) + 1;
  const left = [], right = [];
  pins.forEach( ( q, i ) => ( q.x < mid ? left : right ).push( i ) );
  const byX = ( a, b ) => pins[ a ].x - pins[ b ].x || a - b;
  while ( left.length > fit && right.length < left.length - 1 ) { left.sort( byX ); right.push( left.pop() ); }
  while ( right.length > fit && left.length < right.length - 1 ) { right.sort( byX ); left.push( right.shift() ); }
  const out = new Array( pins.length );
  for ( const [ col, side ] of [ [ left, 'left' ], [ right, 'right' ] ] ) {
    if ( ! col.length ) continue;
    col.sort( ( a, b ) => pins[ a ].y - pins[ b ].y || pins[ a ].x - pins[ b ].x || a - b );
    const gap = col.length > 1 ? Math.min( TAG_GAP, ( bottom - top ) / ( col.length - 1 ) ) : TAG_GAP;
    const ys = col.map( ( i ) => Math.min( bottom, Math.max( top, pins[ i ].y ) ) );
    for ( let j = 1; j < ys.length; j ++ ) ys[ j ] = Math.max( ys[ j ], ys[ j - 1 ] + gap );
    if ( ys[ ys.length - 1 ] > bottom ) ys[ ys.length - 1 ] = bottom;
    for ( let j = ys.length - 2; j >= 0; j -- ) ys[ j ] = Math.min( ys[ j ], ys[ j + 1 ] - gap );
    const x = side === 'left' ? p.x - TAG_GUTTER / 2 - 2 : p.x + p.w + TAG_GUTTER / 2 + 2;
    col.forEach( ( i, j ) => { out[ i ] = { x: Math.round( x ), y: Math.round( Math.max( top - TAG_R, ys[ j ] ) * 10 ) / 10, side }; } );
  }
  // no leader line crosses another: while two cross, their landmarks swap tags. Each swap makes the two
  // lines shorter together, so it ends. The landmarks are walked in a fixed order (top to bottom), so
  // the same landmarks get the same tags whatever order they are given in.
  const turn = ( a, b, c ) => Math.sign( ( b.x - a.x ) * ( c.y - a.y ) - ( b.y - a.y ) * ( c.x - a.x ) );
  const far = ( a, b ) => Math.hypot( a.x - b.x, a.y - b.y );
  const walk = pins.map( ( q, i ) => i ).sort( ( a, b ) => pins[ a ].y - pins[ b ].y || pins[ a ].x - pins[ b ].x || a - b );
  for ( let pass = 0, moved = true; moved && pass < 40; pass ++ ) {
    moved = false;
    for ( let m = 0; m < walk.length; m ++ ) for ( let n = m + 1; n < walk.length; n ++ ) {
      const i = walk[ m ], j = walk[ n ], a = pins[ i ], b = pins[ j ], s = out[ i ], u = out[ j ];
      if ( turn( a, s, b ) * turn( a, s, u ) < 0 && turn( b, u, a ) * turn( b, u, s ) < 0 && far( a, u ) + far( b, s ) < far( a, s ) + far( b, u ) - 1e-6 ) { out[ i ] = u; out[ j ] = s; moved = true; }
    }
  }
  return out;
}
// true when two of a label's leader lines cross (the checks use it)
export function labelCrossings( label, tags = labelTags( label ) ) {
  const turn = ( a, b, c ) => Math.sign( ( b.x - a.x ) * ( c.y - a.y ) - ( b.y - a.y ) * ( c.x - a.x ) ), P = label.pins;
  let n = 0;
  for ( let i = 0; i < P.length; i ++ ) for ( let j = i + 1; j < P.length; j ++ ) if ( turn( P[ i ], tags[ i ], P[ j ] ) * turn( P[ i ], tags[ i ], tags[ j ] ) < 0 && turn( P[ j ], tags[ j ], P[ i ] ) * turn( P[ j ], tags[ j ], tags[ i ] ) < 0 ) n ++;
  return n;
}
// (white digits do not read on the two light colours of LABEL_COLOURS)
const DARK_DIGIT = new Set( [ '#e0a000', '#7cb342' ] );
const dot = ( c, x, y, n, r, colour = '#1d1d1f' ) => {
  c.beginPath(); c.arc( x, y, r, 0, Math.PI * 2 ); c.fillStyle = colour; c.fill(); c.lineWidth = 1.5; c.strokeStyle = '#ffffff'; c.stroke();
  c.fillStyle = DARK_DIGIT.has( colour ) ? '#1d1d1f' : '#ffffff'; c.font = '700 ' + Math.round( r * 1.25 ) + 'px system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
  c.fillText( String( n ), x, y + 0.5 );
};
// the picture of a label page (no words: the page prints them in her language): { url, w, h } or null
// The part is drawn for the picture box alone, at the box's size times the screen's ratio (the sheet's
// long side at most LABEL_LONG px), so it is as sharp zoomed far out as close up.
const LABEL_LONG = 2048;
function paintLabel( app, label, sheet, size ) {
  freeViewer( app ); // the corner model gives the 3D view back first
  const k = Math.min( Math.max( 1.6, app.viewer.highRatio || 1 ), LABEL_LONG / Math.max( sheet.w, sheet.h ) );
  // the bone's patches for these landmarks only, each in its label colour, while the picture is drawn
  const regions = app.landmarks && app.landmarks.regions, rec0 = regions && regions.byId && regions.byId.get( label.pins[ 0 ]?.id );
  const was = regions && rec0 && typeof regions.setDisplay === 'function' ? regions.display : null;
  if ( was ) {
    try {
      regions.setDisplay( { part: rec0.part, ids: label.pins.map( ( q ) => q.id ), selected: null, lang: was.lang, names: false,
        colours: new Map( label.pins.map( ( q, i ) => [ q.id, labelColour( i ) ] ) ) } );
    } catch ( e ) { /* the picture without the patches */ }
  }
  try {
    return paintLabelNow( app, label, sheet, size, k );
  } finally {
    if ( was ) { try { regions.setDisplay( was ); } catch ( e ) { /* the next sync puts it right */ } }
  }
}
function paintLabelNow( app, label, sheet, size, k ) {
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
      paintLabelMarks( x, label );
      url = c.toDataURL( 'image/jpeg', 0.85 );
    } finally { c.width = 1; c.height = 1; }
    return url && url.indexOf( 'data:image/jpeg' ) === 0 ? { url, w: sheet.w, h: sheet.h } : null;
  }, { crop: label.crop, w: label.pic.w, h: label.pic.h, ratio: k } );
}
// the numbered lines, the leader lines, the landmarks' points and the numbered tags of a label page
function paintLabelMarks( x, label ) {
  label.rows.forEach( ( r, i ) => {
    x.strokeStyle = INK.RULE; x.lineWidth = 1; // (each time: a numbered dot leaves its own white)
    x.beginPath(); x.moveTo( r.x + 30, r.y + 16.5 ); x.lineTo( r.x + r.w, r.y + 16.5 ); x.stroke();
    if ( i < label.pins.length ) dot( x, r.x + 11, r.y, i + 1, 10, labelColour( i ) );
  } );
  // leader lines (a white edge under each, so they show on the bone and on each other), the
  // landmark's point, then the numbered tags on top
  const tags = labelTags( label );
  x.lineCap = 'round';
  label.pins.forEach( ( q, i ) => {
    const g2 = tags[ i ], dx = q.x - g2.x, dy = q.y - g2.y, d = Math.hypot( dx, dy ) || 1;
    const sx = g2.x + dx / d * TAG_R, sy = g2.y + dy / d * TAG_R;
    for ( const [ wd, col ] of [ [ 4, 'rgba(255,255,255,0.9)' ], [ 1.8, labelColour( i ) ] ] ) {
      x.beginPath(); x.moveTo( sx, sy ); x.lineTo( q.x, q.y ); x.lineWidth = wd; x.strokeStyle = col; x.stroke();
    }
  } );
  label.pins.forEach( ( q, i ) => {
    x.beginPath(); x.arc( q.x, q.y, 4, 0, Math.PI * 2 ); x.fillStyle = labelColour( i ); x.fill(); x.lineWidth = 1.5; x.strokeStyle = '#ffffff'; x.stroke();
  } );
  label.pins.forEach( ( q, i ) => dot( x, tags[ i ].x, tags[ i ].y, i + 1, TAG_R, labelColour( i ) ) );
}
// ---- the label page's own figures (2026-12-14). The picture is not the 3D view as she left it: the
// part is drawn on its own, off screen, from angles chosen so that every landmark asked for shows
// clearly in one of them. Core: as many angles as the core landmarks need. All: the core landmarks'
// figures first, then figures of the other landmarks (never mixed on one page, so no figure is
// crowded). A page holds up to SHEET_FIGS figures and FIG_MAX landmarks in each; a part with more
// gets more pages (the pill's "next" button opens the next one). Landmarks that share a spot are never
// asked in the same figure (labelPick's clash rule): each goes to the angle that shows it best.
const FIG_MAX = 8;            // landmarks in one figure
const SHEET_FIGS = 4;         // figures on one page
const SHEET_PINS = 16;        // landmarks on one page
const FIG_VIEW = 1000;        // the square view (CSS px) a figure is planned and drawn in
const FIG_CLEAR = 0.45;
const FIG_MERGE = 0.3;        // two small figures may share an angle that shows each of their landmarks this well       // a view shows a landmark clearly when it shows at least this share of its best view
const FIG_NOMINAL = 330;      // sheet units: a figure's long side, for the "shows enough" tests while planning
const FIG_SCORE_SAMPLES = 120; // pieces of a region looked at while the angles are compared
const DEG = Math.PI / 180;
// the angles tried, in the section's frame: theta from the front towards +X (the model's left), phi from above
const FIG_ANGLES = ( () => {
  const out = [];
  for ( const t of [ 0, 180, - 90, 90, 45, - 45, 135, - 135 ] ) out.push( { theta: t * DEG, phi: 90 * DEG, bonus: t % 90 === 0 ? 1.6 : 1 } );
  out.push( { theta: 180 * DEG, phi: 0.02, bonus: 1 }, { theta: 0, phi: Math.PI - 0.02, bonus: 1 } );
  for ( const t of [ 0, 180, - 90, 90 ] ) out.push( { theta: t * DEG, phi: 45 * DEG, bonus: 1 }, { theta: t * DEG, phi: 135 * DEG, bonus: 1 } );
  return out;
} )();
// bonus: the plain views (front, back, sides) win a near tie: a textbook's angles; above and below are
// used only where they show a landmark much better (the inset keeps her bearings there)
// one view of the part alone: its camera, its projection, the part's box in it (the crop)
function figView( app, mesh, angle ) {
  const v = app.viewer, frame = v.section.frame;
  const g = mesh.geometry;
  if ( ! g.boundingSphere ) g.computeBoundingSphere();
  mesh.updateWorldMatrix( true, false );
  const sph = g.boundingSphere.clone().applyMatrix4( mesh.matrixWorld ), r = Math.max( sph.radius, 1e-4 );
  const dir = new THREE.Vector3().setFromSpherical( new THREE.Spherical( 1, angle.phi, angle.theta ) ).applyQuaternion( v.frameQi );
  const fov = v.camera.fov || 40, dist = r / Math.sin( fov / 2 * DEG ) * 1.02;
  const cam = new THREE.PerspectiveCamera( fov, 1, Math.max( 1e-4, dist - r * 1.6 ), dist + r * 1.6 );
  cam.up.copy( frame );
  cam.position.copy( sph.center ).addScaledVector( dir, dist );
  cam.lookAt( sph.center );
  cam.updateProjectionMatrix(); cam.updateMatrixWorld( true );
  const proj = ( p ) => { const c = p.clone().project( cam ); return Number.isFinite( c.z ) && Math.abs( c.z ) <= 1 ? { u: ( c.x + 1 ) / 2, v: ( 1 - c.y ) / 2 } : null; };
  // the crop: the part's own outline as seen from here (its points, not its box), with a margin
  const pos = g.getAttribute( 'position' ), step = Math.max( 1, Math.floor( pos.count / 4000 ) ), P = new THREE.Vector3();
  let u0 = Infinity, v0 = Infinity, u1 = - Infinity, v1 = - Infinity;
  for ( let i = 0; i < pos.count; i += step ) {
    const q = proj( P.fromBufferAttribute( pos, i ).applyMatrix4( mesh.matrixWorld ) );
    if ( ! q ) continue;
    u0 = Math.min( u0, q.u ); u1 = Math.max( u1, q.u ); v0 = Math.min( v0, q.v ); v1 = Math.max( v1, q.v );
  }
  if ( ! ( u1 > u0 && v1 > v0 ) ) return null;
  const mu = ( u1 - u0 ) * 0.05, mv = ( v1 - v0 ) * 0.05;
  u0 = Math.max( 0, u0 - mu ); u1 = Math.min( 1, u1 + mu ); v0 = Math.max( 0, v0 - mv ); v1 = Math.min( 1, v1 + mv );
  const cw = ( u1 - u0 ) * FIG_VIEW, ch = ( v1 - v0 ) * FIG_VIEW;
  const c = { proj, eye: cam.position.clone(), meshes: [ mesh ], mesh, w: FIG_VIEW, h: FIG_VIEW, k: FIG_NOMINAL / Math.max( cw, ch ), crop: { u0, v0, u1, v1 } };
  return { angle, cam, c, cw, ch };
}
// how clearly a view shows a landmark: what shows of it, as a share of the part's picture
function figScore( s, view ) {
  if ( ! s ) return 0;
  if ( s.kind === 'line' ) return s.len * view.c.k >= LABEL_LENGTH ? s.len / Math.hypot( view.cw, view.ch ) : 0;
  const a = s.samples.reduce( ( t, x ) => t + x.area, 0 );
  if ( ! s.point && a * view.c.k * view.c.k < ( s.zone ? LABEL_ZONE : LABEL_AREA ) ) return 0;
  return Math.max( a, s.point ? 1 : 0 ) / ( view.cw * view.ch );
}
// the figures of one tier (entries in the card's order): [ { view, pins: [ { id, u, v } ] } ], and the
// landmarks no angle shows
function figPlan( app, mesh, entries, views ) {
  const sc = new Map(), best = new Map();
  for ( const e of entries ) {
    const row = views.map( ( view ) => { let s = null; try { s = labelSamples( app, e.id, { ...view.c, maxSamples: FIG_SCORE_SAMPLES } ); } catch ( err ) { s = null; } return figScore( s, view ) * view.angle.bonus; } );
    sc.set( e.id, row );
    best.set( e.id, Math.max( 0, ...row ) );
  }
  const order = new Map( entries.map( ( e, i ) => [ e.id, i ] ) );
  let pool = entries.filter( ( e ) => best.get( e.id ) > 0 );
  const missing = entries.filter( ( e ) => ! ( best.get( e.id ) > 0 ) ).map( ( e ) => e.id );
  const banned = new Map(); // id -> the views where it clashed with a landmark taken there
  const figs = [];
  for ( let pass = 0; pass < 2 && pool.length; pass ++ ) {
    const clear = pass === 0 ? FIG_CLEAR : 1e-9; // a landmark no clear view could take: any view that shows it
    for ( let guard = 0; pool.length && guard < 40; guard ++ ) {
      let pick = - 1, pickList = null, pickValue = 0;
      views.forEach( ( view, vi ) => {
        const list = pool.filter( ( e ) => ! banned.get( e.id )?.has( vi ) && sc.get( e.id )[ vi ] >= clear * best.get( e.id ) && sc.get( e.id )[ vi ] > 0 );
        if ( ! list.length ) return;
        const value = Math.min( list.length, FIG_MAX ) + list.reduce( ( t, e ) => t + sc.get( e.id )[ vi ] / best.get( e.id ), 0 ) / ( FIG_MAX + 1 ) / FIG_MAX;
        if ( value > pickValue ) { pick = vi; pickList = list; pickValue = value; }
      } );
      if ( pick < 0 ) break;
      const view = views[ pick ];
      // the ones this view shows best first, then in the card's order
      const ask = pickList.slice().sort( ( a, b ) => sc.get( b.id )[ pick ] / best.get( b.id ) - sc.get( a.id )[ pick ] / best.get( a.id ) ).slice( 0, FIG_MAX * 2 )
        .sort( ( a, b ) => order.get( a.id ) - order.get( b.id ) );
      let pins = [];
      try { pins = labelPick( app, ask, { ...view.c, max: FIG_MAX } ); } catch ( err ) { pins = []; }
      const got = new Set( pins.map( ( q ) => q.id ) );
      // a landmark that clashed here (it shares a spot with one taken) waits for the next figure, from
      // this angle or another; one that no figure from here could take is not tried here again
      if ( ! pins.length ) { for ( const e of ask ) { if ( ! banned.has( e.id ) ) banned.set( e.id, new Set() ); banned.get( e.id ).add( pick ); } continue; }
      figs.push( { view, pins } );
      pool = pool.filter( ( e ) => ! got.has( e.id ) );
    }
  }
  for ( const e of pool ) missing.push( e.id );
  // a figure with few landmarks joins another one: both drawn from one angle (either's or another)
  // that shows all of them well enough, when none of them clashes there (fewer pictures, each clear)
  const byId = new Map( entries.map( ( e ) => [ e.id, e ] ) );
  for ( let merged = true; merged; ) {
    merged = false;
    const small = figs.slice().sort( ( a, b ) => a.pins.length - b.pins.length );
    outer: for ( const a of small ) {
      if ( a.pins.length > FIG_MAX / 2 ) break;
      for ( const b of figs.slice().sort( ( x, y ) => x.pins.length - y.pins.length ) ) {
        if ( a === b || a.pins.length + b.pins.length > FIG_MAX ) continue;
        const ids = [ ...b.pins, ...a.pins ].map( ( q ) => q.id );
        // the angles that show every one of them, the best (the weakest one shown best) first
        const ok = views.map( ( view, vi ) => [ vi, Math.min( ...ids.map( ( id ) => sc.get( id )[ vi ] / best.get( id ) ) ) ] )
          .filter( ( [ , m ] ) => m >= FIG_MERGE ).sort( ( x, y ) => y[ 1 ] - x[ 1 ] ).slice( 0, 3 );
        for ( const [ vi ] of ok ) {
          const ask = ids.map( ( id ) => byId.get( id ) ).sort( ( x, y ) => order.get( x.id ) - order.get( y.id ) );
          let pins = [];
          try { pins = labelPick( app, ask, { ...views[ vi ].c, max: FIG_MAX } ); } catch ( err ) { pins = []; }
          if ( pins.length !== ask.length ) continue;
          b.view = views[ vi ]; b.pins = pins;
          figs.splice( figs.indexOf( a ), 1 );
          merged = true;
          break outer;
        }
      }
    }
  }
  figs.sort( ( a, b ) => b.pins.length - a.pins.length );
  return { figs, missing };
}
// the words of a figure's angle (the caption): front, back, her right or left (on a paired part: lateral
// or medial), above, below, and the angles between
function figAngleName( angle, partId ) {
  const side = /_r$/.test( partId ) ? 'r' : /_l$/.test( partId ) ? 'l' : null;
  if ( angle.phi < 0.1 ) return { key: 'fig_above' };
  if ( angle.phi > Math.PI - 0.1 ) return { key: 'fig_below' };
  const t = Math.round( angle.theta / DEG );
  // theta -90 is the camera on the model's own right
  const lr = ( deg ) => deg < 0 ? ( side === 'r' ? 'lat' : side === 'l' ? 'med' : 'right' ) : ( side === 'l' ? 'lat' : side === 'r' ? 'med' : 'left' );
  const h = t === 0 ? 'front' : Math.abs( t ) === 180 ? 'back' : Math.abs( t ) === 90 ? lr( t ) : ( Math.abs( t ) < 90 ? 'front_' : 'back_' ) + lr( t );
  const tilt = angle.phi < 80 * DEG ? '_up' : angle.phi > 100 * DEG ? '_down' : '';
  return { key: 'fig_' + h + tilt };
}
// all the pages of a part's label: [ { tier, figs } ] (at most SHEET_FIGS figures each, tiers never mixed)
function figSheets( app, part ) {
  freeViewer( app ); // the corner model gives the 3D view back first
  app.viewer.cover( [ part.id ] );
  const v = app.viewer, P = v.parts.get( part.id ), mesh = P && P.mesh;
  const entries = labelEntries( app, part.id );
  if ( ! entries.length || ! mesh || ! canTakeStill( app ) ) return [];
  const views = FIG_ANGLES.map( ( a ) => figView( app, mesh, a ) ).filter( Boolean );
  const lm = app.landmarks, all = lm && lm.depth === 'all';
  const core = entries.filter( ( e ) => e.card && e.card.depth === 'core' ), more = entries.filter( ( e ) => ! core.includes( e ) );
  const tiers = all ? [ [ 'core', core ], [ 'more', more ] ] : [ [ 'core', entries ] ];
  const sheets = [];
  for ( const [ tier, list ] of tiers ) {
    if ( ! list.length ) continue;
    const plan = figPlan( app, mesh, list, views );
    if ( plan.missing.length ) console.info( '[fig] ' + part.id + ' ' + tier + ': not shown by any angle: ' + plan.missing.join( ', ' ) );
    if ( app.figDebug ) console.info( '[fig] ' + tier + ' ' + plan.figs.map( ( f ) => figAngleName( f.view.angle, part.id ).key + ': ' + f.pins.map( ( q ) => q.id ).join( ' ' ) ).join( ' | ' ) );
    // the pages: as few as the limits allow, the figures shared out so no page is nearly empty
    const total = plan.figs.reduce( ( t, f ) => t + f.pins.length, 0 );
    let count = Math.max( Math.ceil( total / SHEET_PINS ), Math.ceil( plan.figs.length / SHEET_FIGS ) ), pages;
    for ( ; ; count ++ ) {
      pages = Array.from( { length: count }, () => ( { tier, figs: [], n: 0 } ) );
      let fits = true;
      for ( const f of plan.figs ) {   // biggest first, each to the emptiest page it fits on
        const to = pages.filter( ( pg ) => pg.figs.length < SHEET_FIGS && pg.n + f.pins.length <= SHEET_PINS ).sort( ( a, b ) => a.n - b.n || a.figs.length - b.figs.length )[ 0 ];
        if ( ! to ) { fits = false; break; }
        to.figs.push( f ); to.n += f.pins.length;
      }
      if ( fits ) break;
    }
    sheets.push( ...pages.filter( ( pg ) => pg.figs.length ) );
  }
  return sheets;
}
// one page laid out: the figures on top (side by side or one above the other, whichever shows them
// larger), the numbered lines below in two columns
const FIG_TOP = 112, FIG_CAP = 26, ROW_STEP = 58, ROW_STEP_TIGHT = 52;
// the bearings inset sits OUTSIDE its figure, right of the right tag column (owner 2026-12-16: an inset
// in a corner covered what she was labelling): each figure's box keeps INSET_ROOM on its right for it
const INSET_S = 88, INSET_ROOM = INSET_S + 8;
function figLayout( app, part, sheetPlan, index, count, sheet ) {
  const figs = sheetPlan.figs, n = figs.reduce( ( t, f ) => t + f.pins.length, 0 ), per = Math.ceil( n / 2 );
  const step = per > 4 ? ROW_STEP_TIGHT : ROW_STEP;
  const rowsTop = sheet.h - 46 - per * step, y1 = rowsTop - 18, G = TAG_GUTTER, W = sheet.w - 80;
  // the figures in rows (in their order, 1 to 4 a row); in a row they share one height, so each is
  // as wide as its shape asks. Of every way to make the rows, the one whose smallest figure is the
  // largest; the block is centred in the room above the lines.
  const asp = figs.map( ( f ) => f.view.cw / f.view.ch ), H = y1 - FIG_TOP, comps = [];
  const split = ( left, acc ) => { if ( ! left ) { comps.push( acc ); return; } for ( let m = 1; m <= Math.min( 4, left ); m ++ ) split( left - m, [ ...acc, m ] ); };
  split( figs.length, [] );
  let bs = null, bestSize = - 1;
  for ( const comp of comps ) {
    let i = 0;
    const rows = comp.map( ( m ) => { const idx = []; for ( let j = 0; j < m; j ++ ) idx.push( i ++ ); return { idx, h: ( W - ( 2 * G + INSET_ROOM ) * m - 24 * ( m - 1 ) ) / idx.reduce( ( t, j ) => t + asp[ j ], 0 ) }; } );
    // a row as tall as its width allows, up to a common cap: the largest cap that fits the room
    const words = rows.length * FIG_CAP + ( rows.length - 1 ) * 14, room = H - words;
    let lo = 0, hi = room;
    for ( let it = 0; it < 30; it ++ ) { const cap = ( lo + hi ) / 2; if ( rows.reduce( ( t, r ) => t + Math.min( r.h, cap ), 0 ) <= room ) lo = cap; else hi = cap; }
    for ( const r of rows ) r.h = Math.min( r.h, lo );
    const f = 1, used = words + rows.reduce( ( t, r ) => t + r.h, 0 );
    let y = FIG_TOP + Math.max( 0, ( H - used ) / 2 ), size = Infinity;
    const out = [];
    for ( const r of rows ) {
      const h = r.h * f, widths = r.idx.map( ( j ) => h * asp[ j ] + 2 * G + INSET_ROOM );
      let x = 40 + ( W - widths.reduce( ( t, w ) => t + w, 0 ) - 24 * ( r.idx.length - 1 ) ) / 2;
      y += FIG_CAP;
      r.idx.forEach( ( j, k ) => { out[ j ] = { x: x + G, y, w: widths[ k ] - 2 * G - INSET_ROOM, h }; x += widths[ k ] + 24; size = Math.min( size, h * Math.max( asp[ j ], 1 ) ); } );
      y += h + 14;
    }
    if ( size > bestSize ) { bestSize = size; bs = out; }
  }
  const fitOf = ( b, f ) => Math.min( b.w / f.view.cw, b.h / f.view.ch );
  const r5 = ( x ) => Math.round( x * 1e7 ) / 1e7, r4 = ( a ) => a.map( ( x ) => Math.round( x * 1e6 ) / 1e6 );
  const out = { v: 2, tier: sheetPlan.tier, sheet: index, of: count, layout: 'figs', figs: [], pins: [] };
  figs.forEach( ( f, fi ) => {
    const b = bs[ fi ], k = fitOf( b, f ), pw = f.view.cw * k, ph = f.view.ch * k, cr = f.view.c.crop;
    const pic = { x: Math.round( b.x + ( b.w - pw ) / 2 ), y: Math.round( b.y + ( b.h - ph ) / 2 ), w: Math.round( pw ), h: Math.round( ph ) };
    let pins = f.pins.map( ( s ) => ( { id: s.id, x: Math.round( pic.x + ( s.u - cr.u0 ) * FIG_VIEW * k ), y: Math.round( pic.y + ( s.v - cr.v0 ) * FIG_VIEW * k ), f: fi } ) ).sort( ( a, b2 ) => a.y - b2.y || a.x - b2.x );
    for ( let go = 0; go < 2; go ++ ) {
      const tags = labelTags( { pic, pins } ), rank = ( i ) => ( tags[ i ].side === 'left' ? 0 : 1e6 ) + tags[ i ].y;
      pins = pins.map( ( q, i ) => [ q, rank( i ) ] ).sort( ( a, b2 ) => a[ 1 ] - b2[ 1 ] ).map( ( a ) => a[ 0 ] );
    }
    const cam = f.view.cam;
    // the inset's place: beside the picture, right of its tag column, level with its top
    const s = Math.round( Math.max( 56, Math.min( INSET_S, pic.h ) ) );
    const inset = { x: pic.x + pic.w + G + 4, y: pic.y, s };
    out.figs.push( { pic, inset, crop: [ r5( cr.u0 ), r5( cr.v0 ), r5( cr.u1 ), r5( cr.v1 ) ], angle: { theta: r5( f.view.angle.theta ), phi: r5( f.view.angle.phi ) },
      name: figAngleName( f.view.angle, part.id ).key,
      cam: { p: r4( cam.position.toArray() ), q: r4( cam.quaternion.toArray() ), fov: cam.fov, near: cam.near, far: cam.far } } );
    out.pins.push( ...pins );
  } );
  // the lines: two columns under the figures, numbered as the pins are
  const w = ( W - 30 ) / 2;
  out.rows = out.pins.map( ( q, i ) => ( { x: 40 + ( i < per ? 0 : w + 30 ), y: Math.round( rowsTop + ( i % per ) * step ), w } ) );
  // the older fields, for a reader that knows only one picture
  out.pic = out.figs[ 0 ].pic; out.crop = out.figs[ 0 ].crop;
  return out;
}
function planFigures( app, part, sheet, index = 0 ) {
  freeViewer( app ); // the corner model gives the 3D view back first
  const t0 = performance.now();
  const sheets = figSheets( app, part );
  if ( ! sheets.length ) return null;
  const i = Math.max( 0, Math.min( sheets.length - 1, index | 0 ) );
  const label = figLayout( app, part, sheets[ i ], i, sheets.length, sheet );
  console.info( '[fig] ' + part.id + ': ' + sheets.length + ' page(s), ' + sheets.map( ( s ) => s.tier + ' ' + s.figs.map( ( f ) => f.pins.length ).join( '+' ) ).join( ', ' ) + ' (' + Math.round( performance.now() - t0 ) + ' ms)' );
  return label;
}
// the part alone, drawn from a figure's camera; everything is put back after
function withFigure( app, partId, fig, fn ) {
  freeViewer( app ); // the corner model gives the 3D view back first
  const v = app.viewer, cam = v.camera, pale = noPale( v );
  const was = { p: cam.position.clone(), q: cam.quaternion.clone(), up: cam.up.clone(), fov: cam.fov, near: cam.near, far: cam.far, viewName: v._viewName, ghost: v.ghostOn, iso: shared.uIso.value, vis: [] };
  try {
    for ( const [ id, p ] of v.parts ) {
      if ( ! p.mesh ) continue;
      was.vis.push( [ p, p.mesh.visible, p.hullMesh ? p.hullMesh.visible : null ] );
    }
    // the others hidden; the part's own selection outline off (the ink outline draws its edge)
    showAlone( v, new Set( [ partId ] ) );
    // the selected part's blue outline and x-ray overlay: not in a figure
    for ( const m of v.marks ) { was.vis.push( [ null, m, m.visible ] ); m.visible = false; }
    v._viewName = null; v.ghostOn = false; shared.uIso.value = 1;
    cam.position.fromArray( fig.cam.p ); cam.quaternion.fromArray( fig.cam.q );
    cam.fov = fig.cam.fov; cam.near = fig.cam.near; cam.far = fig.cam.far;
    cam.updateProjectionMatrix(); cam.updateMatrixWorld( true );
    return fn();
  } finally {
    for ( const [ p, m, h ] of was.vis ) { if ( ! p ) { m.visible = h; continue; } p.mesh.visible = m; if ( p.hullMesh && h !== null ) p.hullMesh.visible = h; }
    v._viewName = was.viewName; v.ghostOn = was.ghost; shared.uIso.value = was.iso;
    cam.position.copy( was.p ); cam.quaternion.copy( was.q ); cam.up.copy( was.up );
    cam.fov = was.fov; cam.near = was.near; cam.far = was.far;
    cam.updateProjectionMatrix(); cam.updateMatrixWorld( true );
    pale();
    v.requestRender();
  }
}
// ---- the bearings inset of a figure: the whole model, small, from the same angle, so an angle from above
// or below (or between) can be read at once. The part keeps its own colours inside a thin blue outline and
// the rest of the model is grey (owner, 2026-12-17: the part filled with blue hid its shape)
const INSET_TINT = '#2f6fde';
const INSET_REST = '#b9bec6';
// the rest of the model grey: a tint map for every part but `ids`
function insetGrey( v, ids ) {
  const keep = new Set( ids ), grey = new Map();
  for ( const id of v.parts.keys() ) if ( ! keep.has( id ) ) grey.set( id, INSET_REST );
  return grey;
}
// the thin blue outline round `ids` in an inset already drawn at box { x, y, w, h } of x (the camera as for
// the inset): the parts drawn alone, their shape grown by a pixel or two, less the shape itself
function insetOutline( app, x, ids, box, crop, k ) {
  const v = app.viewer, keep = new Set( ids ), hid = [];
  for ( const [ id, p ] of v.parts ) if ( p.mesh && p.mesh.visible && ! keep.has( id ) ) { hid.push( p.mesh ); p.mesh.visible = false; }
  const W = Math.max( 1, Math.round( box.w * k ) ), H = Math.max( 1, Math.round( box.h * k ) );
  const m = document.createElement( 'canvas' ), ring = document.createElement( 'canvas' );
  m.width = ring.width = W; m.height = ring.height = H;
  try {
    return takeStill( app, { w: FIG_VIEW, h: FIG_VIEW }, ( view ) => {
      const mx = m.getContext( '2d' ), rx = ring.getContext( '2d' );
      mx.drawImage( view, 0, 0, view.width, view.height, 0, 0, W, H );
      mx.globalCompositeOperation = 'source-in'; mx.fillStyle = INSET_TINT; mx.fillRect( 0, 0, W, H );
      const d = 1.5 * k;
      for ( let a = 0; a < 16; a ++ ) rx.drawImage( m, Math.cos( a * Math.PI / 8 ) * d, Math.sin( a * Math.PI / 8 ) * d );
      rx.globalCompositeOperation = 'destination-out'; rx.drawImage( m, 0, 0 );
      x.drawImage( ring, 0, 0, W, H, box.x, box.y, box.w, box.h );
      return true;
    }, { crop, w: box.w, h: box.h, ratio: k } );
  } finally {
    for ( const mesh of hid ) mesh.visible = true;
    m.width = m.height = ring.width = ring.height = 1;
  }
}
function withWhole( app, partId, fig, fn ) {
  freeViewer( app ); // the corner model gives the 3D view back first
  app.viewer.cover();
  const v = app.viewer, cam = v.camera;
  let sph = null;
  for ( const p of v.parts.values() ) {
    if ( ! p.mesh || p.missing ) continue;
    const g = p.mesh.geometry;
    if ( ! g.boundingSphere ) g.computeBoundingSphere();
    p.mesh.updateWorldMatrix( true, false );
    const b = g.boundingSphere.clone().applyMatrix4( p.mesh.matrixWorld );
    if ( sph ) sph.union( b ); else sph = b;
  }
  if ( ! sph ) return null;
  const r = Math.max( sph.radius, 1e-4 ), fov = fig.cam.fov || 40, dist = r / Math.sin( fov / 2 * DEG ) * 1.02;
  // a figure from level (front, back, the sides and between): the whole model from that same angle. One
  // from above or below (or tilted): the whole model from the side, with an arrow for where the figure
  // looks from, since the model seen end on (a leg from above is a foot) says little
  const level = Math.abs( fig.angle.phi - Math.PI / 2 ) < 10 * DEG;
  const eyeDir = new THREE.Vector3().setFromSpherical( new THREE.Spherical( 1, fig.angle.phi, fig.angle.theta ) ).applyQuaternion( v.frameQi );
  const side = Math.abs( fig.angle.phi - Math.PI / 2 ) > 80 * DEG ? 0 : fig.angle.theta + Math.PI / 2;
  const dir = level ? eyeDir : new THREE.Vector3().setFromSpherical( new THREE.Spherical( 1, Math.PI / 2, side ) ).applyQuaternion( v.frameQi );
  const look = new THREE.PerspectiveCamera( fov, 1, Math.max( 1e-4, dist - r * 1.6 ), dist + r * 1.6 );
  look.up.copy( v.section.frame );
  look.position.copy( sph.center ).addScaledVector( dir, dist );
  look.lookAt( sph.center );
  look.updateProjectionMatrix(); look.updateMatrixWorld( true );
  // the crop: the whole model's box as seen from here
  let u0 = 1, v0 = 1, u1 = 0, v1 = 0;
  const P = new THREE.Vector3();
  for ( const p of v.parts.values() ) {
    if ( ! p.mesh || p.missing ) continue;
    const bb = p.mesh.geometry.boundingBox || ( p.mesh.geometry.computeBoundingBox(), p.mesh.geometry.boundingBox );
    for ( const a of [ bb.min.x, bb.max.x ] ) for ( const b of [ bb.min.y, bb.max.y ] ) for ( const c of [ bb.min.z, bb.max.z ] ) {
      P.set( a, b, c ).applyMatrix4( p.mesh.matrixWorld ).project( look );
      const u = ( P.x + 1 ) / 2, w = ( 1 - P.y ) / 2;
      u0 = Math.min( u0, u ); u1 = Math.max( u1, u ); v0 = Math.min( v0, w ); v1 = Math.max( v1, w );
    }
  }
  // the arrow: from beside the part, on the figure's eye's side, to the part
  let arrow = null;
  if ( ! level ) {
    const P0 = v.parts.get( partId )?.mesh;
    if ( P0 ) {
      const g = P0.geometry; if ( ! g.boundingSphere ) g.computeBoundingSphere();
      const ps = g.boundingSphere.clone().applyMatrix4( P0.matrixWorld );
      const from = ps.center.clone().addScaledVector( eyeDir, ps.radius + r * 0.35 ).project( look ), to = ps.center.clone().addScaledVector( eyeDir, ps.radius * 0.9 ).project( look );
      arrow = [ ( from.x + 1 ) / 2, ( 1 - from.y ) / 2, ( to.x + 1 ) / 2, ( 1 - to.y ) / 2 ];
      u0 = Math.min( u0, arrow[ 0 ] ); u1 = Math.max( u1, arrow[ 0 ] ); v0 = Math.min( v0, arrow[ 1 ] ); v1 = Math.max( v1, arrow[ 1 ] );
    }
  }
  const crop = [ Math.max( 0, u0 - 0.03 ), Math.max( 0, v0 - 0.03 ), Math.min( 1, u1 + 0.03 ), Math.min( 1, v1 + 0.03 ) ];
  if ( ! ( crop[ 2 ] > crop[ 0 ] && crop[ 3 ] > crop[ 1 ] ) ) return null;
  const was = { p: cam.position.clone(), q: cam.quaternion.clone(), fov: cam.fov, near: cam.near, far: cam.far, viewName: v._viewName, ghost: v.ghostOn, iso: shared.uIso.value, tints: v._tints, through: v._through, tinted: v.tinted, vis: [] };
  try {
    for ( const [ id, p ] of v.parts ) {
      if ( ! p.mesh ) continue;
      was.vis.push( [ p, p.mesh.visible, p.hullMesh ? p.hullMesh.visible : null ] );
      p.mesh.visible = ! p.missing;
      if ( p.hullMesh ) p.hullMesh.visible = false;
    }
    // the tints first: they redraw the selection's see-through blue layer and outline, which the inset leaves out
    v.setTints( insetGrey( v, [ partId ] ) );
    for ( const m of v.marks ) { was.vis.push( [ null, m, m.visible ] ); m.visible = false; }
    v._viewName = null; v.ghostOn = false; shared.uIso.value = 0;
    cam.position.copy( look.position ); cam.quaternion.copy( look.quaternion );
    cam.fov = look.fov; cam.near = look.near; cam.far = look.far;
    cam.updateProjectionMatrix(); cam.updateMatrixWorld( true );
    return fn( crop, arrow );
  } finally {
    for ( const [ p, m, h ] of was.vis ) { if ( ! p ) { m.visible = h; continue; } p.mesh.visible = m; if ( p.hullMesh && h !== null ) p.hullMesh.visible = h; }
    v._tints = was.tints; v._through = was.through; v.tinted = was.tinted; v.applyColours();
    v._viewName = was.viewName; v.ghostOn = was.ghost; shared.uIso.value = was.iso;
    cam.position.copy( was.p ); cam.quaternion.copy( was.q );
    cam.fov = was.fov; cam.near = was.near; cam.far = was.far;
    cam.updateProjectionMatrix(); cam.updateMatrixWorld( true );
    v.requestRender();
  }
}
// where the inset goes: the corner of the figure's picture with the least of the part drawn in it and
// no landmark's point (read from the picture just drawn)
function insetSpot( x, k, fig, pins ) {
  // a page laid out since 2026-12-16 keeps a place for it outside the picture
  if ( fig.inset && fig.inset.s > 0 ) return { x: fig.inset.x, y: fig.inset.y, s: fig.inset.s, cost: 0, right: false, bottom: false };
  const p = fig.pic, s = Math.round( Math.max( 80, Math.min( 150, Math.min( p.w, p.h ) * 0.42 ) ) ), m = 6;
  const spots = [ [ p.x + m, p.y + p.h - s - m, 0, 1 ], [ p.x + m, p.y + m, 0, 0 ], [ p.x + p.w - s - m, p.y + p.h - s - m, 1, 1 ], [ p.x + p.w - s - m, p.y + m, 1, 0 ] ];
  let best = null;
  for ( const [ sx, sy, right, bottom ] of spots ) {
    let used = 0;
    try {
      const d = x.getImageData( Math.round( sx * k ), Math.round( sy * k ), Math.max( 1, Math.round( s * k ) ), Math.max( 1, Math.round( s * k ) ) ).data;
      for ( let i = 0; i < d.length; i += 16 ) { const r = d[ i ], g = d[ i + 1 ], b = d[ i + 2 ]; if ( ! ( b - r >= 2 && r + g + b > 615 ) ) used ++; }
      used /= d.length / 16;
    } catch ( e ) { used = 0; }
    const hit = pins.filter( ( q ) => q.x > sx - 8 && q.x < sx + s + 8 && q.y > sy - 8 && q.y < sy + s + 8 ).length;
    const cost = used + hit;
    if ( ! best || cost < best.cost ) best = { x: sx, y: sy, s, cost, right: !! right, bottom: !! bottom };
  }
  return best;
}
// the picture of a page of figures: { url, w, h } or null
function paintFigures( app, label, sheet, partId ) {
  const k = Math.min( Math.max( 1.6, app.viewer.highRatio || 1 ), LABEL_LONG / Math.max( sheet.w, sheet.h ) );
  const regions = app.landmarks && app.landmarks.regions, rec0 = regions && regions.byId && regions.byId.get( label.pins[ 0 ]?.id );
  const was = regions && typeof regions.setDisplay === 'function' ? regions.display : null;
  const c = document.createElement( 'canvas' );
  let url = null;
  try {
    c.width = Math.round( sheet.w * k ); c.height = Math.round( sheet.h * k );
    // read back by insetSpot (getImageData), so ask for a readable canvas (no Canvas2D readback warning)
    const x = c.getContext( '2d', { willReadFrequently: true } );
    x.setTransform( k, 0, 0, k, 0, 0 );
    x.fillStyle = INK.PAPER; x.fillRect( 0, 0, sheet.w, sheet.h );
    for ( let fi = 0; fi < label.figs.length; fi ++ ) {
      const fig = label.figs[ fi ], p = fig.pic;
      // this figure's patches only, each in its landmark's colour
      if ( was ) {
        const mine = label.pins.map( ( q, i ) => [ q, i ] ).filter( ( [ q ] ) => q.f === fi );
        const rec = regions.byId.get( mine[ 0 ]?.[ 0 ].id ) || rec0;
        try {
          regions.setDisplay( { part: rec ? rec.part : partId, ids: mine.map( ( [ q ] ) => q.id ), selected: null, lang: was.lang, names: false,
            colours: new Map( mine.map( ( [ q, i ] ) => [ q.id, labelColour( i ) ] ) ) } );
        } catch ( e ) { /* the figure without the patches */ }
      }
      const g = x.createLinearGradient( 0, p.y, 0, p.y + p.h );
      g.addColorStop( 0, '#eef1f6' ); g.addColorStop( 1, '#dde3ec' );
      x.fillStyle = g;
      x.beginPath();
      if ( x.roundRect ) x.roundRect( p.x, p.y, p.w, p.h, 12 ); else x.rect( p.x, p.y, p.w, p.h );
      x.fill();
      const ok = withFigure( app, partId, fig, () => takeStill( app, { w: FIG_VIEW, h: FIG_VIEW }, ( view ) => {
        x.save(); x.clip();
        x.drawImage( view, 0, 0, view.width, view.height, p.x, p.y, p.w, p.h );
        x.restore();
        return true;
      }, { crop: fig.crop, w: p.w, h: p.h, ratio: k } ) );
      if ( ! ok ) return null;
      // the bearings inset: the whole model from this angle, the part in colour, in the emptiest corner
      const spot = fig.angle && insetSpot( x, k, fig, label.pins.filter( ( q ) => q.f === fi ) );
      if ( spot ) {
        if ( was ) { try { regions.setDisplay( { part: rec0 ? rec0.part : partId, ids: [], selected: null, lang: was.lang, names: false, colours: new Map() } ); } catch ( e ) { /* no patches */ } }
        // every part at home (label_group.js withRest): a spread model in the inset shows teeth out of their sockets
        withRest( app, [ ...app.viewer.parts.keys() ], () => withWhole( app, partId, fig, ( crop, arrow ) => {
          const a = ( crop[ 2 ] - crop[ 0 ] ) / ( crop[ 3 ] - crop[ 1 ] ), w = Math.round( a >= 1 ? spot.s : Math.max( 28, spot.s * a ) ), h = Math.round( a >= 1 ? Math.max( 28, spot.s / a ) : spot.s );
          const ix = spot.x + ( spot.right ? spot.s - w : 0 ), iy = spot.y + ( spot.bottom ? spot.s - h : 0 );
          x.save();
          x.beginPath();
          if ( x.roundRect ) x.roundRect( ix - 3, iy - 3, w + 6, h + 6, 7 ); else x.rect( ix - 3, iy - 3, w + 6, h + 6 );
          x.fillStyle = 'rgba(255,255,255,0.94)'; x.fill();
          x.lineWidth = 1; x.strokeStyle = '#b9c2cf'; x.stroke();
          x.clip();
          const r = takeStill( app, { w: FIG_VIEW, h: FIG_VIEW }, ( view ) => { x.drawImage( view, 0, 0, view.width, view.height, ix, iy, w, h ); return true; }, { crop, w, h, ratio: k } );
          if ( r ) insetOutline( app, x, [ partId ], { x: ix, y: iy, w, h }, crop, k );
          if ( arrow ) {
            const at = ( u, vv ) => [ ix + ( u - crop[ 0 ] ) / ( crop[ 2 ] - crop[ 0 ] ) * w, iy + ( vv - crop[ 1 ] ) / ( crop[ 3 ] - crop[ 1 ] ) * h ];
            const [ ax, ay ] = at( arrow[ 0 ], arrow[ 1 ] ), [ bx, by ] = at( arrow[ 2 ], arrow[ 3 ] ), an = Math.atan2( by - ay, bx - ax ), hl = 7;
            x.lineCap = 'round'; x.lineJoin = 'round';
            for ( const [ lw, col ] of [ [ 5, '#ffffff' ], [ 2.4, '#d1343a' ] ] ) {
              x.beginPath(); x.moveTo( ax, ay ); x.lineTo( bx, by );
              x.moveTo( bx - hl * Math.cos( an - 0.5 ), by - hl * Math.sin( an - 0.5 ) ); x.lineTo( bx, by ); x.lineTo( bx - hl * Math.cos( an + 0.5 ), by - hl * Math.sin( an + 0.5 ) );
              x.lineWidth = lw; x.strokeStyle = col; x.stroke();
            }
            x.beginPath(); x.arc( ax, ay, 4.5, 0, Math.PI * 2 ); x.fillStyle = '#d1343a'; x.fill(); x.lineWidth = 1.5; x.strokeStyle = '#fff'; x.stroke();
          }
          x.restore();
          return r;
        } ) );
      }
    }
    paintLabelMarks( x, label );
    url = c.toDataURL( 'image/jpeg', 0.85 );
  } finally {
    c.width = 1; c.height = 1;
    if ( was ) { try { regions.setDisplay( was ); } catch ( e ) { /* the next sync puts it right */ } }
  }
  return url && url.indexOf( 'data:image/jpeg' ) === 0 ? { url, w: sheet.w, h: sheet.h } : null;
}
const okFigs = ( l ) => ( l.v !== 2 && l.v !== 3 ) || ( Array.isArray( l.figs ) && l.figs.length > 0 && l.figs.every( ( f ) => f && f.pic && f.cam && Array.isArray( f.cam.p ) && Array.isArray( f.cam.q ) && Array.isArray( f.crop ) && f.crop.length === 4 ) );
// a stored label page's plan with its landmarks as they are called now: one made before two cards of the same place
// became one still paints the place, names it and shows it on the model. The page itself stays as it was stored.
const nowLabel = ( l ) => ( l.pins.some( ( q ) => q && nowId( q.id ) !== q.id ) ? { ...l, pins: l.pins.map( ( q ) => ( q ? { ...q, id: nowId( q.id ) } : q ) ) } : l );
const okLabel = ( l ) => !! l && typeof l === 'object' && Array.isArray( l.pins ) && Array.isArray( l.rows ) && Array.isArray( l.crop ) && l.crop.length === 4 && !! l.pic && l.rows.length >= l.pins.length && okFigs( l );

// what label_group.js (a label page of several parts, 2026-12-15) uses of the label page's own code
export const labelKit = { figView, figPlan, figScore, figLayout, figAngleName, labelPick, labelSamples, labelEntries, paintLabelMarks, insetSpot,
  FIG_ANGLES, FIG_VIEW, FIG_CLEAR, FIG_MAX, SHEET_FIGS, SHEET_PINS, LABEL_LONG, LABEL_AREA, INSET_TINT, insetGrey, insetOutline };

let current = null; // the open note page
// 2026-12-17 (his ask): the corner model handed from a page to the next in the book: { el, session, part, px, lease }
let miniCarry = null;
// the split or full 3D handed on the same way: { el, session, part, kind, lease }
let fullCarry = null;
const undoLists = new Map(); // page id -> the undo list of this visit (3.8: the host's)
// 2026-12-22: what was drawn on the split / full 3D and lies on no picture yet, by page: while its picture is being
// made, or because the page takes none (no free room, three pictures already). Such a stroke stays on that page's
// 3D, also after a reload, until a picture takes it: on this page once there is room, or on the new page the writer
// goes on to. { part, section: the 3D it was drawn on, hl, colour, width, pts: [ [ x, y, t ] ], W, H: that 3D's size then
// (CSS px), cam: its camera, a: the spot of the model under the stroke's middle (cx, cy) }; off: undone; step: it has its
// own undo step
const KEPT_KEY = 'skull.notes.kept3d', KEPT_MAX = 300000; // characters: the notes' own journal needs the room more
const kept3d = new Map();
const keptRead = () => { try { return JSON.parse( localStorage.getItem( KEPT_KEY ) ) || {}; } catch ( e ) { return {}; } };
const okKept = ( k ) => !! k && !! k.part && Array.isArray( k.pts ) && k.pts.length > 0 && k.pts.every( ( q ) => Array.isArray( q ) && q.length === 3 && q.every( isFinite ) ) && k.W > 0 && k.H > 0 && !! k.cam && Array.isArray( k.cam.p );
function keptOf( id ) {
  if ( ! kept3d.has( id ) ) { const l = keptRead()[ id ]; kept3d.set( id, Array.isArray( l ) ? l.filter( okKept ) : [] ); }
  return kept3d.get( id );
}
function keepKept( id ) {
  try {
    const all = keptRead(), list = keptOf( id ).filter( ( k ) => ! k.off );
    if ( list.length ) all[ id ] = list.map( ( { step, off, ...k } ) => ( { ...k, pts: k.pts.map( ( q ) => q.map( ( v ) => Math.round( v * 100 ) / 100 ) ) } ) ); else delete all[ id ];
    const text = JSON.stringify( all );
    if ( text === '{}' ) localStorage.removeItem( KEPT_KEY ); else if ( text.length < KEPT_MAX ) localStorage.setItem( KEPT_KEY, text );
  } catch ( e ) { /* this visit only */ }
}
// those of a page that belong on this 3D (as its pictures do: fullFits). One kept by an older build stays on its
// spot of the model (js/places.js)
function keptOn( id, f, app ) {
  const list = keptOf( id ).filter( ( k ) => ! k.off && k.part === f.meta.part && k.section === app.section.id );
  for ( const k of list ) if ( isOld( k ) ) {
    if ( k.a ) k.a = { ...spotNow( { p: k.a.p, n: k.a.n, on: k.a.on, places: k.places }, f.meta.soloParts || [ k.part ], app ), on: k.a.on };
    k.cam = viewNow( { ...f.meta, cam: k.cam, places: k.places }, app ).cam;
    k.places = PLACES;
  }
  return list;
}
export function openPage() { return current; }
// the pointers of the bar's tools on the split / full 3D (2026-12-17): the pen and the highlighter draw
// (a pencil, a mouse, or a finger while "draw with finger" is on); the text tool's tap pins a note.
// Every other pointer goes on to the 3D (turn, zoom, move). The page is looked up at each event: the
// same 3D window is carried on to the next page.
function fullTools( layer, canvas, inkEl ) {
  const page = () => { const p = current; return p && p.full && p.full.el === layer && p.full.session ? p : null; };
  let L = null, tap = null;
  const at = ( e ) => { const r = inkEl.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top, t: e.timeStamp - ( L ? L.t0 : e.timeStamp ) }; };
  layer.addEventListener( 'pointerdown', ( e ) => {
    const pg = page();
    if ( ! pg || e.target !== canvas || L ) return;
    const tool = pg.ink.tool, sess = pg.full.session;
    if ( tool === 'text' && ! sess.pinning ) { tap = { id: e.pointerId, x: e.clientX, y: e.clientY }; return; }
    if ( ( tool !== 'pen' && tool !== 'highlighter' ) || sess.pinning ) return;
    if ( e.pointerType === 'touch' && ! pg.ink.finger ) return;
    e.stopPropagation(); e.preventDefault();
    try { layer.setPointerCapture( e.pointerId ); } catch ( x ) { /* none */ }
    L = { id: e.pointerId, hl: tool === 'highlighter', t0: e.timeStamp, pts: [] };
    L.pts.push( at( e ) );
    pg.full.live = L;
    pg.fullInk( pg.full );
  }, true );
  layer.addEventListener( 'pointermove', ( e ) => {
    if ( tap && tap.id === e.pointerId && Math.hypot( e.clientX - tap.x, e.clientY - tap.y ) > 8 ) tap = null;
    if ( ! L || e.pointerId !== L.id ) return;
    e.stopPropagation();
    const list = e.getCoalescedEvents ? e.getCoalescedEvents() : [];
    for ( const x of ( list.length ? list : [ e ] ) ) L.pts.push( at( x ) );
    const pg = page();
    if ( pg ) pg.fullInk( pg.full );
  }, true );
  const end = ( e ) => {
    if ( tap && tap.id === e.pointerId ) {
      const t0 = tap; tap = null;
      const pg = page();
      if ( pg && e.type === 'pointerup' ) pg.onFullPin( pg.full.session.pinAt( t0.x, t0.y ) );
    }
    if ( ! L || e.pointerId !== L.id ) return;
    e.stopPropagation();
    const done = L; L = null;
    const pg = page();
    if ( ! pg ) return;
    pg.full.live = null;
    if ( e.type === 'pointerup' ) pg.fullStroke( pg.full, done ); else pg.fullInk( pg.full );
  };
  layer.addEventListener( 'pointerup', end, true );
  layer.addEventListener( 'pointercancel', end, true );
}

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
    this.picImgs = new Map(); // brief 12 item 9: picture id -> its image (read once a visit; the page's pictures)
    this.picReads = new Map(); // picture id -> the promise of its blob URL
    this.picSel = null; // the picture chosen with the text tool
    this.picViews = new Map(); // 2026-12-15: picture id -> how it was drawn (its view can be changed), or null
    this.viewEdit = null; // the picture whose view is being changed: { box, meta, session, layer, bar }
    this.lmView = null; // a label page's landmark shown in place (showLandmark): { i, id, box, session, anchor }
    this.lmAsk = false;
    this.boxes = new Map(); // the text boxes shown: stamp -> { hlc, prev, x, y, w, text, colour, size, clash, el }
    this.boxAll = new Map(); // every version seen this visit (undo brings one back)
    this.edit = null; // the box being typed in: { box, start, ta, timer, waiting }
    this.keepT = 0;
    this.rev = 0; // goes up with every change of the page (the prepared share picture is of one rev)
    this.off = [];
    this.opener = document.activeElement !== document.body ? document.activeElement : null;
  }

  async start() {
    const { app, notes, o } = this;
    let strokes = [], marks = [], count = 0, background = { kind: 'blank' }, boxes = null;
    this.modelChanged = false;
    if ( this.isNew ) {
      // 2026-12-17: dotted and Cornell pages are made as grid and lined pages (what an older build
      // shows) with their own look; every new page gets the paper chosen for new pages
      const style = o.bg === 'dots' || o.bg === 'cornell' ? o.bg : null;
      const kind = o.bg === 'dots' ? 'grid' : o.bg === 'cornell' ? 'lined' : o.bg;
      let sheet = { ...BLANK_SHEET }, bg = { kind };
      const paper = lookDefault().paper;
      this.newLook = style || paper !== 'white' ? { style: style || ( kind === 'plain' ? 'blank' : kind ), paper } : null;
      if ( kind === 'label' ) {
        // the patches of these shapes must be in before the picture is drawn (they are read once per level)
        try { await app.landmarks?.regions?.readFor?.( o.group?.parts || [ this.part.id ] ); } catch ( e ) { /* drawn without them */ }
        // a label page of several parts (the label chooser's group): label_group.js plans and draws it
        const plan = async ( i ) => {
          const label = o.group ? await planGroup( app, o.group, sheet, i ) : planFigures( app, this.part, sheet, i );
          const view = label && currentView( app );
          const still = label && ( label.v === 3 ? paintGroup( app, label, sheet ) : paintFigures( app, label, sheet, this.part.id ) );
          return still ? { label, view, still } : null;
        };
        const first = await plan( o.labelSheet || 0 );
        if ( ! first ) return false;
        const { label, view, still } = first;
        this.still = still;
        bg = { kind: 'view', view, model: modelVersion( app ), label };
        // 2026-12-16 (his ask): every page of figures is made at once, so the book scrolls on through
        // them (no "Next figures" button); they are stored right after this page (see keepNew)
        this.moreSheets = [];
        if ( label.v >= 2 && ! ( o.labelSheet > 0 ) ) {
          for ( let i = 1; i < ( label.of | 0 ) && i < 12; i ++ ) {
            let more = null;
            try { more = await plan( i ); } catch ( e ) { more = null; }
            if ( more ) this.moreSheets.push( more );
          }
        }
        background = { kind: 'img', url: still.url };
      } else if ( kind === 'view' && ! o.flatView ) {
        // 2026-12-16 (his ask: "This view" and the 3D picture are one): a 3D page is a plain page
        // whose top holds a 3D picture of the view, page-wide, that turns on the page ("Đổi góc
        // nhìn" on the picture) and can be drawn over; no trip back to the 3D view
        if ( ! canTakeStill( app ) ) return false;
        bg = { kind: 'plain' };
        background = { kind: 'blank' };
        this.firstPic = 'view';
      } else if ( kind === 'view' ) {
        const still = takeStill( app );
        if ( ! still ) return false;
        this.still = still;
        sheet = { w: still.w, h: still.h };
        bg = { kind, view: currentView( app ), model: modelVersion( app ) };
        background = { kind: 'img', url: still.url };
      } else background = this.newLook ? lookOf( { bg, look: this.newLook } ) : { kind: kind === 'plain' ? 'blank' : kind };
      const id = 'page:' + notes.dev + '-' + Math.floor( Date.now() ) + '-' + Math.random().toString( 36 ).slice( 2, 8 ).padEnd( 6, '0' );
      this.page = { id, part: this.part.id, sec: this.part.sec, name: { vi: this.part.name.vi, en: this.part.name.en }, tags: ( o.tags || [] ).slice(), bg, sheet, look: this.newLook && kind !== 'view' && kind !== 'label' ? this.newLook : null };
      // made from inside another page: right after it (notes_store comparePages)
      if ( typeof o.order === 'number' && isFinite( o.order ) ) this.page.order = o.order;
    } else {
      const r = await notes.readPage( o.pageId );
      const h = r.header;
      // a page whose header is missing or damaged: its ink on a plain sheet (4.9)
      this.page = h ? { id: h.id, part: h.part, sec: h.sec, name: h.name, created: h.created, tags: h.tags, bg: h.bg, sheet: h.sheet, title: h.title || '', look: h.look || null }
        : { id: o.pageId, part: this.part.id, sec: this.part.sec, name: this.part.name, tags: [], bg: { kind: 'plain' }, sheet: { ...BLANK_SHEET } };
      this.headless = ! h;
      strokes = r.strokes.map( toInk ).filter( ( s ) => s.points.length );
      marks = marksList( r.marks );
      count = r.count;
      boxes = r;
      this.label = okLabel( this.page.bg && this.page.bg.label ) ? nowLabel( this.page.bg.label ) : null;
      background = await this.backgroundOf( r );
    }
    this.count = count;
    this.label = okLabel( this.page.bg && this.page.bg.label ) ? nowLabel( this.page.bg.label ) : null;
    this.build();
    // the 3D view stops drawing (after the still): hidden, the governor quiet, the guard told
    this.host.closeMenus?.();
    // the 3D view's size as she saw it (hidden, the viewer goes down to nothing): a picture of the part keeps its shape
    this.viewSize = { w: this.app.viewer.width, h: this.app.viewer.height };
    if ( ! this.app.viewer.lent ) $( 'view' ).hidden = true; // (else it shows in a 3D window handed on by the page before)
    this.host.setNotePage?.( true );
    document.documentElement.classList.add( 'np-open' );
    const dev = notes.device() || {};
    // 2026-12-16 (his ask): "Draw with finger" is ONE setting for every page, kept as she left it
    // (page turns, other pages, new pages, a reload); before a pen was seen it starts on
    this.dev = { pencil: !! dev.pencil, finger: typeof dev.finger === 'boolean' ? dev.finger : ! dev.pencil, tool: BASE_TOOLS.includes( dev.tool ) ? dev.tool : 'pen',
      pen: { colour: dev.pen?.colour ?? 0, width: dev.pen?.width ?? 1 }, hl: { colour: dev.hl?.colour ?? 0, width: dev.hl?.width ?? 0 },
      text: { size: Number.isInteger( dev.text?.size ) && dev.text.size >= 0 && dev.text.size < TEXT_SIZES.length ? dev.text.size : 1 } };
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
      pencilSeen: this.dev.pencil, finger: this.dev.finger, undoList: list,
      onStroke: ( s ) => this.onStroke( s ), onMarks: ( m ) => this.onMarks( m ), onCount: ( n ) => { this.count = n; this.syncLines(); },
      onPencilSeen: () => this.onPencilSeen(), onFinger: ( on ) => this.onFingerOff( on ),
      onHistory: ( h ) => this.onHistory( h ), onFull: () => this.syncLines( true ),
      onTapes: () => this.syncPill(), onSelection: ( info ) => this.syncSel( info ), onShape: ( kind ) => { this.shape = kind; this.syncPill(); },
      // (2026-12-17, his ask: one finger scrolls while a box is being typed in) a finger (finger drawing off)
      // leaves the typing open: a tap of it ends the typing, a drag moves the page
      onDown: ( e ) => {
        if ( this.selBar ) this.selBar.hidden = true;
        if ( this.edit && e && e.pointerType === 'touch' && ! this.dev.finger ) { this.textDown = false; this.fingerEdit = true; return; }
        this.fingerEdit = false;
        this.textDown = !! this.edit; if ( this.edit ) this.endEdit();
      },
      decor: ( c ) => { this.paintWords( c ); paintBoxes( c, [ ...this.boxes.values() ], this.ruled, this.picImgs ); },
      ruleHoles: () => picHoles( this.boxes.values() ),
      // the text boxes: the editor's own events, the box under a point, the boxes in a lasso, a drag, a change, undo
      ownsEvent: ( e ) => !! ( this.viewEdit || this.lmView || ( this.edit && this.edit.ta.contains( e.target ) ) || ( this.picSel && this.picSel.layer.contains( e.target ) )
        || this.tagOwns( e )
        // the bands are buttons for the mouse and the Pencil; fingers on them still move the sheet
        || ( e.pointerType !== 'touch' && e.target && e.target.closest && e.target.closest( '.np-go-band, .nb-leaf' ) ) ),
      onPull: ( p, end, cancel ) => this.onPull( p, end, cancel ), onView: ( v ) => this.placeGo( v ), canPull: () => this.canPull(),
      onSettle: () => this.onSettle(), onGlide: () => this.book?.settle( true ), onQuiet: () => this.book?.makeOwn(), onUncover: ( pic ) => this.book?.letGo( pic ), onFingerTap: ( x, y ) => this.onFingerTap( x, y ), tapFor: ( x, y, near ) => this.tagTap( x, y, near ),
      boxAt: ( x, y ) => ( this.textDown ? null : this.boxAt( x, y ) ),
      canDrag: ( h ) => { const b = h && this.boxes.get( h.id ); return ! b || ! b.pic || ( this.picSel && this.picSel.box === b ); }, boxesIn: ( inside ) => this.boxesIn( inside ),
      onTextTap: ( tap ) => this.onTextTap( tap ), onBoxDrag: ( list, dx, dy, out ) => this.onBoxDrag( list, dx, dy, out ),
      boxOut: () => this.boxOut(),
      grabAt: ( x, y ) => { const sel = this.picSel && this.picSel.box; if ( ! sel || this.viewEdit || this.full ) return null; const h = this.boxAt( x, y ); return h && h.id === sel.hlc ? h : null; }, onBoxOut: ( h, dx, dy, dir, carry ) => this.onBoxOut( h, dx, dy, dir, carry ),
      onBoxOp: ( op, list, a, b ) => this.onBoxOp( op, list, a, b ), onBoxAct: ( act, undo ) => this.onBoxAct( act, undo ),
    } );
    if ( this.label ) this.ink.overlay( this.words() );
    this.startGo();
    // audit idea 2: on a wide, short screen (a laptop, an iPad turned sideways) the upright label
    // page fitted to the height was a narrow strip with tiny number badges: it opens fitted to the
    // width instead (at most 900 px), from its top, and scrolls (wheel, two fingers, a drag of the
    // hand tool); pinching out still shows it whole
    if ( this.label ) {
      const v = this.ink.getView(), sw = this.page.sheet.w;
      const want = Math.min( this.area.clientWidth - 32, 900 ) / sw;
      if ( this.area.clientWidth >= 900 && want > v.fit * 1.15 ) this.ink.openAt( { scale: Math.min( want, v.max ), ox: ( this.area.clientWidth - sw * want ) / 2, oy: 0 } );
    }
    // brief 48: a page turned to in the book opens where it was on the screen
    // (2026-12-23: and it is there at once: the picture it was seen as beside the last page lies over it until its ink is drawn)
    if ( this.o.startView ) {
      const { glide, seen } = this.o.startView;
      this.ink.openAt( this.o.startView );
      if ( seen ) this.ink.cover( seen.el, seen.w );
      if ( glide ) this.ink.glideFrom( glide );
    }
    this.ruled = ruledBg( this.page.bg, this.page.look );
    this.boxLayer = el( 'div', 'np-boxes' + ( darkSheet ? ' dark' : '' ) );
    this.ink.overlay( this.boxLayer );
    // the boxes' controls (a picture's frame and buttons, a box's grips and trash, the pins' switch) over the ink
    this.topLayer = el( 'div', 'np-boxes np-boxes-top' + ( darkSheet ? ' dark' : '' ) );
    if ( this.ink.overlayTop ) this.ink.overlayTop( this.topLayer );
    if ( ! this.topLayer.parentNode ) this.topLayer = this.boxLayer;
    if ( boxes ) this.loadBoxes( boxes );
    if ( this.label && ! this.offModel ) this.makeTagHits();
    this.ink.setTool( { tool: 'highlighter', colour: this.dev.hl.colour, width: this.dev.hl.width }, true );
    this.ink.setTool( { tool: 'pen', colour: this.dev.pen.colour, width: this.dev.pen.width }, true );
    this.ink.setTool( { tool: this.dev.tool }, true );
    this.dev.finger = this.ink.finger;
    this.syncHead();
    if ( this.titleIn ) this.titleIn.value = this.page.title || '';
    this.syncTools();
    this.syncLines();
    this.syncPill();
    this.listen();
    this.modal( true );
    this.root.focus( { preventScroll: true } );
    if ( this.isNew ) this.keepNew();
    if ( this.firstPic ) {
      const k = this.firstPic, was = this.dev.tool;
      this.firstPic = null;
      this.addPicture( k, null, true ).then( ( ok ) => { if ( ok && ! this.closed ) { this.unchoosePic(); if ( was !== 'text' ) this.setTool( was ); } this.startModel(); } );
    } else this.startModel();
    return true;
  }
  // 2026-12-16 (his ask): a new page is stored as soon as it opens, so leaving it untouched (back to
  // the 3D view, the book, the menu) keeps it; a label page's other pages of figures are stored
  // right after it (same place in the order, later stamps)
  keepNew() {
    const notes = this.notes, hlc = notes.stamp();
    this.page.created = hlc;
    this.changed = true; // its thumbnail is made at the close
    this.nowStored( hlc, notes.writeMarks( this.page, [] ) );
    for ( const m of this.moreSheets || [] ) {
      const id = 'page:' + notes.dev + '-' + Math.floor( Date.now() ) + '-' + Math.random().toString( 36 ).slice( 2, 8 ).padEnd( 6, '0' );
      const page = { id, part: this.page.part, sec: this.page.sec, name: { ...this.page.name }, tags: [], created: notes.stamp(),
        bg: { kind: 'view', view: m.view, model: this.page.bg.model, label: m.label }, sheet: { ...this.page.sheet } };
      if ( typeof this.page.order === 'number' ) page.order = this.page.order;
      notes.writeMarks( page, [] ).then( () => notes.writeStill( id, { w: m.still.w, h: m.still.h, model: page.bg.model, jpeg: dataUrlBytes( m.still.url ) } ) )
        .then( () => {
          // (one page more: the bar's "1/2" as well, unless it names the page beside this one just now: showHead)
          if ( ! this.closed ) { if ( ! this.root.classList.contains( 'np-other' ) ) this.syncHead(); this.refreshGo(); }
          this.o.onChange?.();
        } ).catch( () => {} );
    }
    this.moreSheets = null;
  }

  // a modal dialog: everything behind it is inert (no focus, no taps, out of the reading order);
  // the toasts stay live (the Pencil line shows over the page)
  modal( on ) {
    for ( const x of this.inerted || [] ) x.inert = false;
    this.inerted = [];
    if ( ! on ) { this.root?.removeAttribute( 'aria-modal' ); return; }
    this.root.setAttribute( 'aria-modal', 'true' );
    // (redesign) the side rail stays in use beside the page: its four places leave the page by the page's own
    // close (main.js wireRail), and the look's switch works here too. The Display menu and the language are for
    // the 3D view's side, as before the rail (the page covered them): they are not offered while a page is open.
    const app = $( 'app' ), keep = ( x ) => x === this.root || x === app || x.id === 'notice' || x.id === 'hint' || x.id === 'rail' || x.tagName === 'SCRIPT';
    for ( const host of [ app, document.body ] ) {
      for ( const x of host.children ) if ( ! keep( x ) && ! x.inert ) { x.inert = true; this.inerted.push( x ); }
    }
    for ( const id of [ 'btn-display', 'btn-lang' ] ) { const x = $( id ); if ( x && ! x.inert ) { x.inert = true; this.inerted.push( x ); } }
  }
  // Tab and Shift+Tab go round the page's own controls (the open strip or panel included)
  trapTab( e ) {
    if ( e.key !== 'Tab' || e.defaultPrevented || this.split ) return; // split: Tab goes on into the 3D view's side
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
    if ( bg.kind !== 'view' ) return lookOf( this.page );
    const here = bg.view && bg.view.section === app.section.id;
    this.modelChanged = !! here && ! sameModel( bg, modelVersion( app ), bg.label ? bg.label.group?.parts || [ this.page.part ] : [ ...app.viewer.parts.keys() ], app );
    if ( r.hasStill ) {
      const rec = await readBlob( notes, 'still:' + this.page.id.slice( 5 ) );
      if ( rec && rec.jpeg instanceof Uint8Array ) return { kind: 'img', url: bytesUrl( rec.jpeg ), revoke: true };
    }
    if ( here && ! this.modelChanged && ! this.offModel && canTakeStill( app ) && this.label && this.label.v >= 2 ) {
      const still = asThen( bg.view, app, () => ( this.label.v === 3 ? paintGroup( app, this.label, this.page.sheet ) : paintFigures( app, this.label, this.page.sheet, this.page.part ) ) );
      if ( still ) {
        notes.writeStill( this.page.id, { w: still.w, h: still.h, model: bg.model, jpeg: dataUrlBytes( still.url ) } );
        return { kind: 'img', url: still.url };
      }
    } else if ( here && ! this.modelChanged && ! this.offModel && canTakeStill( app ) ) {
      const v = app.viewer, was = currentView( app ), spread = v.spreadOnSelect, { focusId, framed, placed } = v;
      let still = null;
      v.spreadOnSelect = false;
      try {
        showView( app, { ...bg.view, look: { ...bg.view.look, mode: null, outlines: null } } );
        still = asThen( bg.view, app, () => ( this.label ? paintLabel( app, this.label, this.page.sheet, bg.view.w && bg.view.h ? { w: bg.view.w, h: bg.view.h } : null )
          : takeStill( app, { w: this.page.sheet.w, h: this.page.sheet.h } ) ) );
      } finally {
        showView( app, { ...was, look: null } );
        Object.assign( v, { spreadOnSelect: spread, focusId, framed, placed } );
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
  // the name in the head: a label diagram of several parts is named by what it covers (2026-12-16)
  headNames() { const g = this.label && this.label.group; return g && Array.isArray( g.parts ) && g.parts.length > 1 && g.names ? g.names : this.part.name; }
  build() {
    const name = nameOf( this.headNames() );
    const root = this.root = el( 'section' );
    root.id = 'note-page';
    // brief 38: come in from the side she went (the next page from below, the page before from above)
    if ( ( this.o.enter === 'next' || this.o.enter === 'prev' ) && ! reduceMotion() ) {
      root.classList.add( 'np-enter-' + this.o.enter );
      setTimeout( () => root.classList.remove( 'np-enter-' + this.o.enter ), 400 );
    }
    // (2026-12-17, the flash at a page turn) the new page's buttons show their state at once: no fade
    // of the pressed tool or the greyed undo from the plain look in the first frames
    root.classList.add( 'np-instant' );
    requestAnimationFrame( () => requestAnimationFrame( () => root.classList.remove( 'np-instant' ) ) );
    root.tabIndex = - 1;
    root.setAttribute( 'role', 'dialog' );
    root.setAttribute( 'aria-label', fill( t( 'np_title' ), { name } ) );
    const bar = this.bar = el( 'div' );
    bar.id = 'np-bar';
    // the page header: back and name, the page's place (a button: the page before, the page after)
    const head = el( 'div' );
    head.id = 'np-head';
    const back = this.backBtn = button( 'np-back', fill( t( 'np_back' ), { name } ) );
    back.append( icon( 'back', 22 ) );
    // 2026-12-17 (his ask): the part's name and the page's title are not in the bar (its buttons never
    // move as the name changes): they are on a label at the foot of the page
    const pageHead = this.pageHead = el( 'div' );
    pageHead.id = 'np-pagehead';
    pageHead.append( el( 'span', 'np-name' + ( name.length > 48 ? ' long' : '' ), name ) ); // (long: four lines upright, css/notes.css)
    back.addEventListener( 'click', () => this.close() );
    const place = this.place = button( 'np-place', t( 'np_pages' ) );
    place.id = 'np-place';
    place.setAttribute( 'aria-haspopup', 'true' );
    place.setAttribute( 'aria-expanded', 'false' );
    place.addEventListener( 'click', () => this.togglePages() );
    // 2026-12-15 (his ask "allow her to create new pages from within the notes page"): always in
    // the bar; it makes a page right after this one
    const nb = this.newBtn = button( 'np-newpage', t( 'np_new_after' ) );
    nb.id = 'np-new';
    nb.setAttribute( 'aria-haspopup', 'true' );
    nb.setAttribute( 'aria-expanded', 'false' );
    nb.append( icon( 'plus', 20 ), el( 'span', 'np-newpage-word', t( 'np_new' ) ) );
    nb.addEventListener( 'click', () => this.newPage() );
    // 2026-12-16 (his ask: bookmarks): a star marks the page; starred pages lead My notes
    const star = this.starBtn = button( 'np-icon np-star', t( 'np_bookmark' ) );
    star.id = 'np-star';
    star.append( icon( 'star', 22 ) );
    star.addEventListener( 'click', () => this.toggleBookmark() );
    // 2026-12-16 (his ask: more note tools): her own title for the page, in the bar
    const ti = this.titleIn = el( 'input', 'np-title' );
    ti.type = 'text'; ti.id = 'np-title'; ti.maxLength = 80; ti.spellcheck = false;
    ti.placeholder = t( 'np_title_ph' );
    ti.setAttribute( 'aria-label', t( 'np_title_label' ) );
    ti.setAttribute( 'enterkeyhint', 'done' );
    ti.addEventListener( 'keydown', ( e ) => { e.stopPropagation(); if ( e.key === 'Enter' || e.key === 'Escape' ) { e.preventDefault(); if ( e.key === 'Escape' ) ti.value = this.page.title || ''; ti.blur(); } } );
    ti.addEventListener( 'change', () => this.saveTitle() );
    ti.addEventListener( 'blur', () => this.saveTitle() );
    // 2026-12-17 (his ask: a table of contents): every notes page by region, part and page, one tap away
    const toc = this.tocBtn = button( 'np-icon np-toc', t( 'np_toc' ) );
    toc.id = 'np-toc';
    toc.setAttribute( 'aria-haspopup', 'true' );
    toc.setAttribute( 'aria-expanded', 'false' );
    toc.append( icon( 'toc', 22 ) );
    toc.addEventListener( 'click', () => this.toggleToc() );
    toc.hidden = typeof this.o.contents !== 'function';
    pageHead.append( ti );
    head.append( back, toc, place, star, nb );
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
    this.b.text = tool( tools, 'text', 'tool_text', 'text', () => this.setTool( 'text' ) );
    this.b.text.setAttribute( 'aria-haspopup', 'true' );
    this.b.text.setAttribute( 'aria-expanded', 'false' );
    tools.append( el( 'span', 'np-sep' ) );
    this.b.add = tool( tools, 'add', 'tool_add', 'add', () => this.toggleAdd() );
    this.b.add.setAttribute( 'aria-haspopup', 'true' );
    this.b.add.setAttribute( 'aria-expanded', 'false' );
    // 2026-12-16 (his ask: "don't hide critical options inside the 3 dots menu"): "Draw with finger"
    // is a button of the bar (on a device with touch), pressed while a finger draws
    if ( ( navigator.maxTouchPoints || 0 ) > 0 ) {
      const f = this.b.finger = tool( tools, 'finger', 'finger_switch', 'finger', () => this.setFinger( ! this.dev.finger ) );
      f.id = 'np-finger';
      f.classList.add( 'np-finger-btn' );
    }
    // 2026-12-17 (his ask): the part's 3D: a tap turns it on (as she last had it) or off; a hold (or a
    // right click) opens the list: Mini, Split, Full
    const sp = this.b.split = tool( tools, 'view3d', 'np_view3d', 'cube', () => { if ( this.held3d ) { this.held3d = false; return; } this.setMode( viewWant() === 'off' ? viewGet( VIEW_LAST, 'mini' ) : 'off' ); } );
    sp.id = 'np-3d';
    sp.title = t( 'np_view3d_tip' );
    sp.setAttribute( 'aria-pressed', 'false' );
    sp.setAttribute( 'aria-haspopup', 'menu' );
    sp.classList.add( 'has-hold' ); // 2026-12-17 (his ask): a button that can be held shows it
    let holdT = 0;
    const unhold = () => clearTimeout( holdT );
    sp.addEventListener( 'pointerdown', () => { this.held3d = false; unhold(); holdT = setTimeout( () => { this.held3d = true; this.viewMenu(); }, 450 ); } );
    for ( const n of [ 'pointerup', 'pointercancel', 'pointerleave' ] ) sp.addEventListener( n, unhold );
    sp.addEventListener( 'contextmenu', ( e ) => { e.preventDefault(); unhold(); this.held3d = true; this.viewMenu(); } );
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
    // 2026-12-17 (his ask: the name at the foot covered the page): the part's name and the page's title
    // sit in the top row's middle, between the page buttons and Undo / Share (the buttons never move:
    // the name takes the room that is left and is cut short with "…")
    bar.append( head, this.pageHead, tools, side );
    // 2026-12-17 (his ask): what changes text (its size, a sticky note's paper, delete) is a second row
    // of the bar, shown while the text tool is on or a box is typed in (over the page: the page stays put)
    const tr = this.textRow = el( 'div' );
    tr.id = 'np-text-row';
    tr.hidden = true;
    tr.setAttribute( 'role', 'toolbar' );
    tr.setAttribute( 'aria-label', t( 'tool_text' ) );
    this.keepFocus( tr );
    bar.append( tr );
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
    // a new page not stored yet: where it will be (right after the page it was made from)
    const at = i >= 0 ? i : list.filter( ( h ) => pageOrder( h, { id: this.page.id, order: this.page.order, created: null } ) < 0 ).length;
    if ( i < 0 ) this.index = at + 1;
    this.place.textContent = ! this.stored ? t( 'np_new' ) : fill( t( 'np_place' ), i >= 0 ? { i: i + 1, n: list.length } : { i: at + 1, n: list.length + 1 } );
    this.shareBtn.disabled = ! this.stored;
    this.syncStar();
  }

  // 2026-12-22: Undo and Redo (the bar's or the keyboard's) show on the split / full 3D at once. Its ink layer was
  // drawn again only with the model's next frame, so a stroke taken back stayed on the 3D until the model was turned.
  // (Only then: a new stroke on the page leaves the count of steps to redo as it is, and costs nothing here.)
  onHistory( h ) {
    this.syncTools();
    const redo = h ? h.redo : 0;
    if ( this.full && redo !== ( this.redoWas || 0 ) ) this.fullInk( this.full );
    this.redoWas = redo;
  }
  syncTools() {
    const ink = this.ink, tool = ink.tool;
    for ( const id of TOOLS ) this.b[ id ].setAttribute( 'aria-pressed', String( tool === id ) );
    if ( this.b.finger ) this.b.finger.setAttribute( 'aria-pressed', String( !! this.dev.finger ) );
    this.root.classList.toggle( 'np-text-on', tool === 'text' );
    this.textBar();
    this.b.undo.disabled = ! ink.canUndo();
    this.b.redo.disabled = ! ink.canRedo();
    // the four quick colours (the pen's; the text tool writes in the pen's colour)
    const inked = tool === 'pen' || tool === 'text';
    const key = this.recent.join() + '|' + ( inked ? this.dev.pen.colour : - 1 );
    if ( key !== this.dotsKey ) {
      this.dotsKey = key;
      this.dots.replaceChildren( ...this.recent.map( ( c ) => this.colourDot( c, inked && this.dev.pen.colour === c, () => this.quickColour( c ) ) ) );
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
    if ( this.ink.tool === 'text' ) { this.setTextColour( c ); return; }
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
    if ( this.label ) {
      // 2026-12-16 (his ask): no "Next figures" button: the pages of figures follow in the book
      const L = this.label;
      seg( el( 'span', null, fill( t( L.tier === 'names' ? 'label_sub_names' : 'label_sub' ), { n: L.pins.length } ) ), act( 'np-answers', this.answers ? 'label_hide' : 'label_show', () => this.setAnswers( ! this.answers ) ) );
    }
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
    const own = this.label.names || {}; // a group page's part and series names (label_group.js)
    return this.label.pins.map( ( p ) => { if ( own[ p.id ] ) return nameOf( own[ p.id ] ); const e = lm && lm.byId && lm.byId.get( p.id ); return e && e.card && e.card.names ? nameOf( e.card.names ) : ''; } );
  }
  words() {
    const L = this.label, box = this.wordsEl = el( 'div', 'np-label' );
    box.append( el( 'p', 'np-label-title', fill( t( 'label_title' ), { name: nameOf( L.group ? L.group.names : this.part.name ) } ) ) );
    for ( const w of this.figureWords() ) {
      const p = el( 'p', w.cls, w.text );
      p.style.left = w.x + 'px'; p.style.top = w.y + 'px';
      if ( w.w ) p.style.width = w.w + 'px';
      box.append( p );
    }
    const names = this.answerNames();
    L.rows.slice( 0, L.pins.length ).forEach( ( r, i ) => {
      const a = el( 'span', 'np-label-answer', names[ i ] );
      a.style.color = labelInk( i );
      a.style.left = ( r.x + 30 ) + 'px'; a.style.top = ( r.y + 19 ) + 'px'; a.style.width = ( r.w - 30 ) + 'px';
      box.append( a );
      // the official Latin name after the answer, or under it where the line has no room for both
      const la = latinOf( this.label.pins[ i ]?.id );
      if ( la ) {
        const l = el( 'span', 'np-label-latin', la ), at = latinSpot( r, names[ i ], la, getComputedStyle( document.body ).fontFamily );
        l.lang = 'la';
        l.style.left = at.x + 'px'; l.style.top = at.y + 'px'; l.style.width = at.w + 'px';
        box.append( l );
      }
    } );
    return box;
  }
  // a page of figures: the line under the title (which landmarks, which page) and each figure's caption
  figureWords() {
    const L = this.label;
    if ( ! L || ( L.v !== 2 && L.v !== 3 ) ) return [];
    const out = [ { cls: 'np-label-sub', x: 40, y: 88, text: fill( t( L.tier === 'more' ? 'label_more' : L.tier === 'names' ? 'label_names' : 'label_core' ), { i: ( L.sheet | 0 ) + 1, n: L.of | 0 } ) } ];
    // a narrow figure (a long bone seen from the side) widens its caption into the free room beside it,
    // up to CAPTION_W and never past the figures beside it in its row or the page's margin (bug sweep
    // 2026-12-19: "C · Nhìn từ ph…" was cut off over a thin femur)
    const SW = this.page && this.page.sheet ? this.page.sheet.w : Infinity, CAPTION_W = 260;
    L.figs.forEach( ( f, i ) => {
      const own = f.pic.w + 2 * TAG_GUTTER, cx = f.pic.x + f.pic.w / 2;
      let lo = 8, hi = SW - 8;
      for ( const g of L.figs ) {
        if ( g === f || g.pic.y > f.pic.y + 30 || g.pic.y + g.pic.h < f.pic.y - 30 ) continue; // another row
        if ( g.pic.x + g.pic.w <= f.pic.x ) lo = Math.max( lo, g.pic.x + g.pic.w + 6 );
        else if ( g.pic.x >= f.pic.x + f.pic.w ) hi = Math.min( hi, g.pic.x - 6 );
      }
      const half = Math.max( own / 2, Math.min( CAPTION_W / 2, cx - lo, hi - cx ) );
      out.push( { cls: 'np-label-fig', x: cx - half, y: f.pic.y - 22, w: 2 * half,
        text: String.fromCharCode( 65 + i ) + ' · ' + ( f.part ? nameOf( f.part ) + ' · ' : '' ) + t( f.name || 'fig_front' ) } );
    } );
    return out;
  }
  setAnswers( on ) {
    this.answers = !! on;
    if ( this.wordsEl ) this.wordsEl.classList.toggle( 'answers', this.answers );
    this.ink?.changed();
    this.syncLmName();
    this.syncPill();
  }
  // the same words into a picture of the page (the thumbnail, Share); the answers only while shown
  paintWords( c ) {
    const L = this.label;
    if ( ! L ) return;
    const font = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", "Noto Sans", Arial, sans-serif';
    c.textBaseline = 'alphabetic'; c.textAlign = 'left';
    c.fillStyle = '#1d1d1f'; c.font = '650 22px ' + font;
    c.fillText( fill( t( 'label_title' ), { name: nameOf( L.group ? L.group.names : this.part.name ) } ), 40, 78 );
    for ( const w of this.figureWords() ) {
      c.fillStyle = w.cls === 'np-label-sub' ? '#5b6b82' : '#1d1d1f';
      c.font = ( w.cls === 'np-label-sub' ? '500 14px ' : '600 14px ' ) + font;
      c.textAlign = w.w ? 'center' : 'left';
      c.fillText( w.text, w.w ? w.x + w.w / 2 : w.x, w.y + 15 );
    }
    c.textAlign = 'left';
    if ( ! this.answers || this.closed ) return;
    c.fillStyle = '#5b6b82'; c.font = '400 13px ' + font;
    const names = this.answerNames();
    L.rows.slice( 0, L.pins.length ).forEach( ( r, i ) => {
      c.fillStyle = labelInk( i ); c.font = '400 13px ' + font; c.fillText( names[ i ], r.x + 30, r.y + 33 );
      const la = latinOf( L.pins[ i ]?.id );
      if ( la ) {
        const at = latinSpot( r, names[ i ], la, font );
        c.fillStyle = '#5b6b82'; c.font = 'italic 400 11.5px ' + font;
        c.fillText( la, at.x, at.y + 13 );
      }
    } );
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

  // ---- brief 12 F (proposal item 12): a tap on a numbered tag of a label page offers its landmark
  // on the 3D model. The tags are drawn into the page; a button lies over each one, no larger than the
  // tag, so that a stroke may begin right beside it (the ink never takes one that starts on it:
  // ownsEvent). A finger needs more room: tagTap. The offer names the number only, never the
  // landmark: the page asks for the names.
  makeTagHits() {
    const lm = this.app.landmarks, label = this.label;
    if ( ! lm || ! lm.byId || ! Array.isArray( label.pins ) || ! label.pins.length ) return;
    let tags;
    try { tags = labelTags( label ); } catch ( e ) { return; }
    const layer = this.tagLayer = el( 'div', 'np-tag-hits' );
    this.tagHits = [];
    label.pins.forEach( ( q, i ) => {
      const g = tags[ i ];
      if ( ! g || ! ( lm.byId.get( q.id ) || isGroupPin( q.id ) ) ) return;
      const b = button( 'np-tag-hit' );
      b.dataset.pin = q.id;
      b.dataset.n = String( i + 1 );
      b.setAttribute( 'aria-label', fill( t( 'label_tag_go' ), { n: i + 1 } ) );
      Object.assign( b.style, { left: ( g.x - TAG_HIT ) + 'px', top: ( g.y - TAG_HIT ) + 'px', width: 2 * TAG_HIT + 'px', height: 2 * TAG_HIT + 'px' } );
      // a touch: the ink prevents its click, so the tap is read from the pointer itself (a touch that is the
      // ink's: the ink tells a tap from a line or a scroll, tapFor)
      let down = null;
      b.addEventListener( 'pointerdown', ( e ) => { down = { id: e.pointerId, x: e.clientX, y: e.clientY, inks: ! this.tagOwns( e ) }; } );
      b.addEventListener( 'pointerup', ( e ) => {
        const d = down; down = null;
        if ( ! d || d.id !== e.pointerId || Math.hypot( e.clientX - d.x, e.clientY - d.y ) > 12 ) return;
        this.tagTapT = performance.now();
        if ( d.inks ) return;
        e.preventDefault();
        this.offerTag( i, b );
      } );
      b.addEventListener( 'click', () => { if ( performance.now() - ( this.tagTapT || 0 ) > 500 ) this.offerTag( i, b ); } );
      layer.append( b );
      this.tagHits.push( { i, b, x: g.x, y: g.y } );
    } );
    this.ink.overlay( layer );
  }
  // a touch on a tag's button is the button's: the mouse's, the Pencil's, and that of a finger that draws. A finger
  // that scrolls may begin there, and a finger that draws right beside it (Chrome hands a button the touches close
  // to it as well, so the place decides).
  tagOwns( e ) {
    if ( ! this.tagLayer || ! this.tagLayer.contains( e.target ) ) return false;
    if ( e.pointerType !== 'touch' ) return true;
    const r = e.target.getBoundingClientRect();
    return this.ink.finger && Math.hypot( e.clientX - ( r.left + r.right ) / 2, e.clientY - ( r.top + r.bottom ) / 2 ) <= r.width / 2;
  }
  // what a finger's tap does when it is a tag's: on it, or (near) up to 22 screen px from its middle, the nearest one
  tagTap( x, y, near ) {
    if ( ! this.tagHits || this.closed || this.viewEdit || this.lmView || this.full ) return null;
    let hit = null, most = near ? Math.max( TAG_HIT, 22 / this.ink.getView().scale ) : TAG_HIT;
    for ( const h of this.tagHits ) { const d = Math.hypot( x - h.x, y - h.y ); if ( d <= most ) { most = d; hit = h; } }
    // (a tap beside a tag that has just closed a menu or a strip has done its work)
    // (Safari hands the click after a tap beside a button to that button: it must not close what the tap opened, tagTapT)
    return hit && ( () => { this.tagTapT = performance.now(); if ( ! ( near && this.shut ) ) this.offerTag( hit.i, hit.b ); } );
  }
  offerTag( i, anchor ) {
    if ( this.closed ) return;
    if ( this.popup && this.popup.anchor === anchor ) { this.closePopup(); return; }
    const id = this.label.pins[ i ].id, menu = el( 'div', 'np-menu' );
    menu.id = 'np-tag-menu';
    menu.append( el( 'p', 'np-menu-head', fill( t( isGroupPin( id ) ? 'label_tag_part' : 'label_tag_n' ), { n: i + 1 } ) ) );
    // a name pin of a group page (no landmark to show in place) goes to its part on the model
    const row = this.menuRow( menu, 'label_tag_go_short', 'view', () => isGroupPin( id ) ? this.goToLandmark( id ) : this.showLandmark( i, anchor ) );
    row.dataset.pin = id;
    this.popupAt( anchor, menu, 'beside' );
    row.focus( { preventScroll: true } );
  }
  // 2026-12-15 (his ask): "show on the 3D model" stays on the page. A small 3D view opens right beside
  // the number: the landmark's bone alone, the landmark's region painted in its label colour, from the
  // angle that shows it best; one finger turns it, two zoom. It names nothing (no label on the model,
  // no name in its words or its aria-label) until the page's answers are shown. The app's one 3D view
  // draws it (pic_view.js, loaded at the first tap, as a picture's change of view). Close (or Escape,
  // or a tap outside it) leaves the page as it was.
  async showLandmark( i, anchor ) {
    this.closePopup();
    this.endLmView();
    if ( this.closed || ! this.label || this.viewEdit || this.lmAsk ) return false;
    const app = this.app, pin = this.label.pins[ i ], id = pin && pin.id, lm = app.landmarks;
    const entry = id && lm && lm.byId && lm.byId.get( id ), part = entry && entry.part;
    const P = part && app.viewer && app.viewer.parts && app.viewer.parts.get( part );
    if ( ! P || ! P.mesh || ! canTakeStill( app ) || ! app.viewer.frameQi ) { notice( t( 'np_view_off' ), 3500 ); return false; }
    // the angle that shows the landmark best (as a label figure is planned)
    let pick = null, best = 0;
    for ( const angle of FIG_ANGLES ) {
      const view = figView( app, P.mesh, angle );
      if ( ! view ) continue;
      let sc = 0;
      try { sc = figScore( labelSamples( app, id, { ...view.c, maxSamples: FIG_SCORE_SAMPLES } ), view ) * angle.bonus; } catch ( e ) { sc = 0; }
      if ( sc > best ) { best = sc; pick = view; }
    }
    if ( ! pick ) pick = figView( app, P.mesh, FIG_ANGLES[ 0 ] );
    if ( ! pick ) { notice( t( 'np_view_off' ), 3500 ); return false; }
    // the panel's shape: the bone's, kept between 0.7 and 1.4; the bone fits it with a margin
    const { u0, v0, u1, v1 } = pick.c.crop, ca = ( u1 - u0 ) / ( v1 - v0 ), pa = Math.max( 0.7, Math.min( 1.4, ca ) );
    const g = P.mesh.geometry;
    if ( ! g.boundingSphere ) g.computeBoundingSphere();
    const centre = g.boundingSphere.center.clone().applyMatrix4( P.mesh.matrixWorld );
    const cam = cropCamera( pick.cam, pick.cam.position.distanceTo( centre ), { w: FIG_VIEW, h: FIG_VIEW }, [ u0, v0, u1, v1 ] );
    cam.fov = Math.round( 2 * Math.atan( Math.tan( cam.fov * DEG / 2 ) * Math.max( 1, ca / pa ) * 1.06 ) / DEG * 1e3 ) / 1e3;
    cam.aspect = pa;
    const meta = { v: 1, kind: 'part', section: app.section.id, part, keep: true, solo: part, lm: { id, colour: labelColour( i ) }, cam };
    const rr = this.root.getBoundingClientRect();
    const L = Math.round( Math.max( 200, Math.min( 300, Math.min( rr.width, rr.height ) * 0.42 ) ) );
    const cw = pa >= 1 ? L : Math.round( L * pa ), ch = pa >= 1 ? Math.round( L / pa ) : L;
    this.lmAsk = true;
    let mod = null;
    try { mod = await import( './pic_view.js' ); } catch ( e ) { mod = null; } finally { this.lmAsk = false; }
    if ( this.closed || this.viewEdit || this.lmView ) return false;
    if ( ! mod ) { notice( t( 'np_view_off' ), 3500 ); return false; }
    const box = el( 'div', 'np-pop np-lm-view' );
    box.id = 'np-lm-view';
    box.setAttribute( 'role', 'dialog' );
    box.setAttribute( 'aria-label', fill( t( 'label_tag_n' ), { n: i + 1 } ) );
    const head = el( 'div', 'np-lm-head' ), close = button( 'np-lm-close' );
    close.id = 'np-lm-close';
    close.setAttribute( 'aria-label', t( 'close' ) );
    close.append( icon( 'close', 20 ) );
    head.append( el( 'p', 'np-lm-title', fill( t( 'label_tag_n' ), { n: i + 1 } ) ), close );
    const canvas = el( 'canvas', 'np-lm-canvas' );
    canvas.setAttribute( 'role', 'img' );
    canvas.setAttribute( 'aria-label', fill( t( 'np_lm_label' ), { n: i + 1 } ) );
    canvas.style.width = cw + 'px'; canvas.style.height = ch + 'px';
    box.append( head, canvas, el( 'p', 'np-lm-hint', t( 'np_view_hint' ) ) );
    this.root.append( box );
    let session = null;
    try { session = mod.openViewEdit( app, meta, canvas, pa, { w: cw, h: ch }, Math.max( cw, ch ) ); } catch ( e ) { session = null; }
    if ( ! session ) { box.remove(); notice( t( 'np_view_off' ), 3500 ); return false; }
    const at = besideSpot( anchor.getBoundingClientRect(), this.root.getBoundingClientRect(), box.offsetWidth, box.offsetHeight );
    box.style.left = at.x + 'px'; box.style.top = at.y + 'px';
    // a tap outside the panel closes it (the ink takes no touch while it is open: ownsEvent)
    const outside = ( e ) => { if ( this.lmView && e.target && ! box.contains( e.target ) ) this.endLmView(); };
    document.addEventListener( 'pointerdown', outside, true );
    close.addEventListener( 'click', () => this.endLmView( true ) );
    this.lmView = { i, id, box, session, anchor, outside, nameEl: null };
    anchor.setAttribute( 'aria-expanded', 'true' );
    this.syncLmName();
    close.focus( { preventScroll: true } );
    return true;
  }
  // the landmark's name under its 3D view: only while the page's answers are shown
  syncLmName() {
    const V = this.lmView;
    if ( ! V ) return;
    if ( this.answers && ! V.nameEl ) {
      V.nameEl = el( 'p', 'np-lm-name', this.answerNames()[ V.i ] || '' );
      V.nameEl.style.setProperty( '--c', labelColour( V.i ) );
      V.box.append( V.nameEl );
    } else if ( ! this.answers && V.nameEl ) { V.nameEl.remove(); V.nameEl = null; }
  }
  endLmView( focusBack ) {
    const V = this.lmView;
    if ( ! V ) return false;
    this.lmView = null;
    document.removeEventListener( 'pointerdown', V.outside, true );
    try { V.session.close(); } catch ( e ) { /* the viewer puts itself right at its next frame */ }
    V.box.remove();
    this.laterMini();
    if ( V.anchor ) {
      V.anchor.setAttribute( 'aria-expanded', 'false' );
      if ( focusBack && V.anchor.isConnected ) V.anchor.focus( { preventScroll: true } );
    }
    return true;
  }
  // the page closes (stored as any close stores it), then the landmark is chosen on the model:
  // its bone selected, the camera on it, its card open on Landmarks
  goToLandmark( id ) {
    this.closePopup();
    const app = this.app;
    this.close().then( () => {
      try { if ( isGroupPin( id ) ) goToGroupPin( app, id, this.label ); else app.landmarks && app.landmarks.select( id, { source: 'list' } ); } catch ( e ) { /* the page is closed; the model stays */ }
      this.host.layout?.();
    } );
  }

  // ---- text boxes (the Chữ tool) ----
  // With the tool on, a finger or mouse tap on the page opens a new box there and a tap on a box
  // opens that box (the Pencil opens only a box that is there, so it never calls the keyboard by
  // accident); a drag on a box moves it. She types in a plain text field (the system keyboard, every
  // accent); the text goes to the store a second after her last key, when the field loses the focus,
  // and at once when the page is hidden. A tap outside the field ends the typing.
  shownBoxes() { return sortBoxes( [ ...this.boxes.values() ] ); }
  loadBoxes( r ) {
    for ( const b of r.allBoxes || [] ) this.boxAll.set( b.hlc, b );
    const editing = this.edit && this.edit.box;
    for ( const b of this.boxes.values() ) if ( b.el && b !== editing ) b.el.remove();
    this.boxes = new Map();
    for ( const b of r.boxes || [] ) {
      if ( editing && editing.hlc === b.hlc ) { this.boxes.set( b.hlc, editing ); continue; }
      this.boxes.set( b.hlc, { hlc: b.hlc, prev: b.prev, x: b.x, y: b.y, w: b.w, text: b.text, colour: b.colour, size: b.size, pic: b.pic, note: b.note, at: b.at, h: b.h, fmt: b.fmt, clash: false, el: null } );
    }
    if ( editing && editing.hlc && ! this.boxes.has( editing.hlc ) ) this.boxes.set( editing.hlc, editing );
    this.drawBoxes();
  }
  styleBox( e, b ) {
    const lh = boxLine( b.size, this.ruled );
    e.style.left = ( b.lx ?? b.x ) + 'px'; e.style.fontSize = b.size + 'px'; e.style.lineHeight = lh + 'px';
    e.style.color = PALETTE.pen.colours[ b.colour ] || PALETTE.pen.colours[ 0 ];
    const f = b.fmt | 0;
    e.style.fontWeight = f & 1 ? '700' : ''; e.style.fontStyle = f & 2 ? 'italic' : '';
    e.style.textDecoration = [ f & 4 ? 'underline' : '', f & 8 ? 'line-through' : '' ].filter( Boolean ).join( ' ' );
    e.classList.toggle( 'np-sticky', !! b.note );
    e.classList.toggle( 'np-pin', !! b.at );
    if ( b.note ) { e.style.width = b.w + 'px'; e.style.backgroundColor = STICKY[ b.note ] || STICKY[ 1 ]; }
    // a box made taller by hand (2026-12-17): its least height (the field being typed in: growEdit's)
    if ( e.tagName !== 'TEXTAREA' ) e.style.minHeight = b.h ? b.h + 'px' : '';
    // a box sized by hand is that wide however few its words (room to write in by hand)
    if ( ! b.note && e.tagName !== 'TEXTAREA' ) e.style.width = b.h ? b.w + 'px' : '';
  }
  // the page's boxes as elements on the sheet (under the ink, so a highlighter and a tape lie over them)
  drawBoxes() {
    if ( ! this.boxLayer ) return;
    const list = this.shownBoxes(), editing = this.edit && this.edit.box;
    markClashes( list );
    for ( const b of list ) {
      if ( b.pic ) { this.drawPic( b ); continue; }
      if ( ! b.el ) {
        b.el = el( 'div', 'np-box' );
        b.el.append( el( 'span', 'np-box-text' ) );
        this.boxLayer.insertBefore( b.el, this.edit ? this.edit.ta : null );
      }
      b.el.dataset.box = b.hlc;
      b.el.firstChild.textContent = b.text;
      this.styleBox( b.el, b );
      b.el.style.maxWidth = b.w + 'px';
      b.el.style.transform = '';
      b.el.hidden = b === editing || ! boxShown( b );
      let mark = b.el.querySelector( '.np-box-mark' );
      if ( b.clash && ! mark ) { mark = el( 'span', 'np-box-mark', t( 'text_clash' ) ); mark.title = t( 'text_clash_hint' ); b.el.append( mark ); }
      else if ( ! b.clash && mark ) mark.remove();
      b.el.classList.toggle( 'clash', !! b.clash );
    }
    const at = placeBoxes( list, ( b ) => ( b === editing ? this.edit.ta.offsetHeight : b.el.offsetHeight ) );
    for ( const b of list ) { b.top = at.get( b ); b.el.style.top = b.top + 'px'; if ( b === editing ) this.edit.ta.style.top = b.top + 'px'; if ( b.note ) b.hh = b === editing ? this.edit.ta.offsetHeight : b.el.offsetHeight; }
    this.stackBoxes( list );
    this.placePins();
    if ( this.picSel ) { if ( this.boxes.get( this.picSel.box.hlc ) === this.picSel.box ) this.placePicSel(); else this.unchoosePic(); }
    // the rules under the pictures: drawn again where a picture came, went, moved or changed its size
    const holes = picHoles( list ).map( String ), were = this.holesWere || [];
    if ( holes.join( ';' ) !== were.join( ';' ) ) {
      this.holesWere = holes;
      const other = ( a, b ) => a.filter( ( h ) => ! b.includes( h ) ).map( ( h ) => h.split( ',' ).map( Number ) );
      if ( this.ruled && this.ink && this.ink.cx ) this.ink.redrawBoxes( [ ...other( were, holes ), ...other( holes, were ) ] );
    }
    this.ink?.changed();
  }
  // 2026-12-17 (his ask: "when you're tapping on an overlapping image, always select the top"): the
  // boxes lie on the page in the order a tap finds them (boxAt: the last changed on top), so the one
  // seen on top is the one a tap takes, and a lower one's uncovered edge still takes it. The layer's
  // other things (the chosen frame, pins' dots, the typing box) stay over them. Not while typing (a
  // move would lose the keyboard).
  stackBoxes( list ) {
    if ( this.edit || ! this.boxLayer ) return;
    const els = list.map( ( b ) => b.el ).filter( ( e ) => e && e.parentNode === this.boxLayer );
    let ok = true;
    for ( let i = 1; i < els.length && ok; i ++ ) if ( els[ i - 1 ].compareDocumentPosition( els[ i ] ) & Node.DOCUMENT_POSITION_PRECEDING ) ok = false;
    if ( ok ) return;
    const mine = new Set( els ), others = [ ...this.boxLayer.children ].filter( ( c ) => ! mine.has( c ) );
    for ( const e of els ) this.boxLayer.append( e );
    for ( const o of others ) this.boxLayer.append( o );
  }
  // ---- 2026-12-16 (his ask): notes pinned to the model on a 3D picture. A pin is a text box with
  // at: { box, p, n }; its dot sits on the spot of the part as the picture shows it now and its words
  // beside the dot, so when the picture is turned (Đổi góc nhìn) the pins go round with the model; on
  // the far side they fade. "Ẩn ghi chú 3D" hides them all (kept for every page).
  // a page of a part this 3D view does not hold (a retired part, or another region's page turned to in
  // the book): nothing that needs the part's model (labels re-made, pictures, the model beside)
  get offModel() { return !! ( this.o.retired || this.o.away ); }
  // ---- 2026-12-16 (his ask): the model beside the notes. Notes only: a small live model of the
  // page's part in the corner (a drag turns it, a tap opens the 3D view at the part, ◧ splits the
  // screen). Split (a wide screen held sideways): the whole 3D view on the left, live, with the part's
  // card; the page on the right. The choice is kept for every page.
  // 2026-12-17 (his ask): a page of a preset group (js/notes_ui.js 'grp:') is the group's: its parts
  // are the model of its notes (locked to them, shown together, the others greyed in split)
  get partIds() {
    const v = this.app.viewer, list = Array.isArray( this.part.parts ) && this.part.parts.length ? this.part.parts : [ this.part.id ];
    const have = list.filter( ( id ) => v && v.parts && v.parts.has( id ) );
    return have.length ? have : list;
  }
  // split: the parts of the notes in their colours, every other part grey (off: as before)
  focusSplit( off = false ) {
    const v = this.app.viewer;
    if ( ! v || typeof v.setFocus !== 'function' ) return;
    v.setFocus( ! off && this.split && ! this.closed && ! this.offModel ? this.partIds : null );
  }
  // split: the part's light 3D beside the page (side by side when wide, one over the other upright)
  canSplit() { return Math.min( window.innerWidth, window.innerHeight ) >= 600; }
  splitTall() { return window.innerHeight >= window.innerWidth * 1.05; }
  startModel() {
    if ( this.closed ) return;
    // 2026-12-17 (his ask): the model in notes is the page's part alone; another part is not chosen
    // (main.js selectPart) until the notes close
    if ( ! this.offModel ) { this.app.partLock = this.lockIds = this.partIds; this.app.partLockName = this.part.name; }
    // 2026-12-18 (his report: the 3D view in the notes "just completely disappears"): the page's part is
    // shown whatever the layer buttons say (a muscle's page with Muscles off turns Muscles on)
    if ( ! this.offModel ) this.layersFor();
    // ...and a page of a region this 3D view has not loaded (the book turned into it) brings that region
    // in under its cover, at this page, once the scroll is at rest (the 3D window wanted on)
    if ( this.o.away && ! this.o.retired && viewWant() !== 'off' && typeof this.o.follow === 'function' ) this.followSoon();
    let shape = window.innerWidth + 'x' + window.innerHeight;
    const sync = () => {
      const now = window.innerWidth + 'x' + window.innerHeight;
      // turned or resized: the split or full view is laid out again
      if ( this.full && now !== shape ) { const k = this.full.kind; this.closeFull( true ); shape = now; this.openFull( k ); return; }
      shape = now;
      this.applyView();
    };
    window.addEventListener( 'resize', sync );
    this.off.push( () => window.removeEventListener( 'resize', sync ) );
    sync();
  }
  layersFor() {
    const v = this.app.viewer;
    if ( ! v || ! v.layerOff || ! v.layerOff.size || typeof v.setLayerOff !== 'function' ) return;
    const want = new Set();
    for ( const id of this.partIds ) {
      const d = v.parts.get( id )?.def;
      if ( ! d ) continue;
      const l = d.layer === 'cartilage' ? 'bone' : d.layer || ( d.material === 'tooth' ? 'tooth' : 'bone' );
      want.add( l );
      if ( l === 'tooth' ) want.add( 'bone' );
    }
    for ( const l of want ) if ( v.layerOff.has( l ) ) v.setLayerOff( l, false );
  }
  followSoon( ms = 900 ) {
    clearTimeout( this.followT );
    this.followT = setTimeout( () => {
      if ( this.closed ) return;
      // still moving (a finger down, a glide, a turn on its way): wait for rest
      if ( this.going || this.edit || this.popup || ( this.ink && ( this.ink.glide || this.ink.ptr?.size || this.ink.st ) ) ) { this.followSoon( 500 ); return; }
      this.o.follow( this.page.id );
    }, ms );
    this.off.push( () => clearTimeout( this.followT ) );
  }
  // the 3D window as she wants it (kept for every page)
  applyView() {
    if ( this.closed ) return;
    let v = this.offModel ? 'off' : viewWant();
    if ( v === 'split' && ! this.canSplit() ) v = 'mini';
    if ( v === 'mini' ) { if ( this.full ) this.closeFull( true ); clearTimeout( this.miniT ); if ( miniCarry ) this.openMini(); else this.laterMini( 0 ); } // (the page before's model is taken in the same frame: no blink)
    else if ( v === 'split' || v === 'full' ) { clearTimeout( this.miniT ); this.closeMini(); if ( ! this.full || this.full.kind !== v ) { if ( this.full ) this.closeFull( true ); this.openFull( v ); } }
    else { clearTimeout( this.miniT ); this.closeMini(); if ( this.full ) this.closeFull( true ); }
    this.syncModes();
  }
  setSplit( on ) { this.setMode( on ? 'split' : 'off' ); }
  viewMenu() {
    if ( this.closed ) return;
    const anchor = this.b.split;
    if ( this.popup && this.popup.anchor === anchor ) { this.closePopup(); return; }
    const menu = el( 'div', 'np-menu' );
    menu.id = 'np-view-menu';
    menu.setAttribute( 'role', 'menu' );
    menu.setAttribute( 'aria-label', t( 'np_view3d' ) );
    const now = viewWant();
    for ( const [ m, ico ] of [ [ 'mini', 'cube' ], [ 'split', 'split' ], [ 'full', 'expand' ] ] ) {
      if ( m === 'split' && ! this.canSplit() ) continue;
      const r = this.menuRow( menu, 'np_mode_' + m, ico, () => { this.closePopup(); this.setMode( m ); } );
      r.dataset.mode = m;
      r.setAttribute( 'aria-checked', String( now === m ) );
      r.setAttribute( 'role', 'menuitemradio' );
    }
    if ( now !== 'off' ) this.menuRow( menu, 'np_view3d_off', 'close', () => { this.closePopup(); this.setMode( 'off' ); } ).dataset.mode = 'off';
    this.popupAt( anchor, menu, 'left' );
  }
  // ---- 2026-12-17 (his ask): one switch on the model window: the corner model (Thu nhỏ), split
  // (Chia đôi) and a light full-screen 3D of the part inside the notes (Toàn màn hình), where she
  // turns it and snaps the angle onto the page; the main 3D view is not opened from the notes
  // 2026-12-17 (his ask): landmarks on or off, Core or All, in the notes' 3D (the full view and a 3D
  // picture being turned), the same setting as the app's (Display: Show landmarks; Core / All)
  lmMode() { const s = this.app.state || {}; return s.landmarks === true ? ( s.depth === 'all' ? 'all' : 'core' ) : 'off'; }
  lmOf( part ) { const L = this.app.landmarks; return ( L && L.byPart && L.byPart.get( part ) ) || []; }
  paintLm( part ) {
    const L = this.app.landmarks, mode = this.lmMode();
    if ( ! L || ! L.regions ) return;
    const ids = mode === 'off' ? [] : this.lmOf( part ).filter( ( e ) => mode === 'all' || e.card.depth === 'core' ).map( ( e ) => e.id );
    try { L.regions.setDisplay( { part: ids.length ? part : null, ids, selected: null, lang: getLang(), names: false } ); } catch ( e ) { /* drawn as it is */ }
  }
  // the landmarks named in the notes' 3D views (2026-12-17): those painted (Core or All), none when off
  lmNames( part ) {
    const mode = this.lmMode();
    if ( mode === 'off' || ! part ) return null;
    return this.lmOf( part ).filter( ( e ) => mode === 'all' || e.card.depth === 'core' ).map( ( e ) => e.id );
  }
  // the app's own painting again (the selected part, as its setting says)
  unpaintLm() { try { this.app.landmarks?.sync(); } catch ( e ) { /* the next sync puts it right */ } }
  lmSwitch( part, redraw ) {
    const L = this.app.landmarks;
    if ( ! L || ! this.lmOf( part ).length ) return null;
    const box = el( 'div', 'np-modes np-lm' );
    box.setAttribute( 'role', 'group' );
    box.setAttribute( 'aria-label', t( 'np_lm' ) );
    const sync = () => { for ( const b of box.children ) b.setAttribute( 'aria-pressed', String( b.dataset.lm === this.lmMode() ) ); };
    for ( const m of [ 'off', 'core', 'all' ] ) {
      const b = button( 'np-mode', t( 'np_lm_' + m ) );
      b.dataset.lm = m;
      b.id = 'np-lm-' + m;
      b.append( el( 'span', 'np-mode-word', t( 'np_lm_' + m ) ) );
      b.addEventListener( 'click', () => {
        try { if ( m === 'off' ) L.setGlobal( false ); else { L.setGlobal( true ); L.setDepth( m ); } } catch ( e ) { /* as it was */ }
        this.paintLm( part );
        sync();
        redraw();
      } );
      box.append( b );
    }
    sync();
    return box;
  }
  modeNow() { return this.offModel ? 'off' : viewWant(); }
  // the full screen 3D lies over the sheet: the page cannot be seen
  covered() { return !! this.full && this.full.kind === 'full'; }
  // 2026-12-22: what would put something on the page that cannot be seen (Add: a photo, a sticky note, a checklist,
  // a shape) is dimmed while the 3D is in full screen; so is the eraser's "Clear page" (toggleStrip). The tools that
  // work on the 3D (pen, highlighter, text) and everything else on the bar answer as in split.
  syncCovered() {
    const on = this.covered(), add = this.b && this.b.add;
    if ( ! add ) return;
    add.disabled = on;
    if ( on && this.popup && this.popup.anchor === add ) this.closePopup();
  }
  modeSwitch( small ) {
    const box = el( 'div', 'np-modes' + ( small ? ' small' : '' ) );
    box.setAttribute( 'role', 'group' );
    box.setAttribute( 'aria-label', t( 'np_mode' ) );
    for ( const [ m, ico ] of [ [ 'mini', 'cube' ], [ 'split', 'split' ], [ 'full', 'expand' ] ] ) {
      const b = button( 'np-mode', t( 'np_mode_' + m ) );
      b.dataset.mode = m;
      b.append( icon( ico, 18 ) );
      if ( ! small ) b.append( el( 'span', 'np-mode-word', t( 'np_mode_' + m ) ) );
      b.addEventListener( 'click', () => this.setMode( m ) );
      box.append( b );
    }
    this.syncModes( box );
    return box;
  }
  syncModes( only ) {
    const now = this.modeNow(), can = this.canSplit();
    const all = only ? [ only ] : document.querySelectorAll( '.np-modes:not(.np-lm)' ); // (the landmark levels beside it mark their own choice)
    for ( const g of all ) for ( const b of g.querySelectorAll( '.np-mode' ) ) {
      b.setAttribute( 'aria-pressed', String( b.dataset.mode === now ) );
      if ( b.dataset.mode === 'split' ) b.hidden = ! can;
    }
    if ( only ) return;
    if ( this.b && this.b.split ) this.b.split.setAttribute( 'aria-pressed', String( now !== 'off' ) );
  }
  setMode( m ) {
    if ( this.closed ) return;
    if ( m === 'split' && ! this.canSplit() ) m = 'mini';
    const was = viewWant();
    if ( m === 'full' && was !== 'full' ) { try { localStorage.setItem( VIEW_BACK, was ); } catch ( e ) { /* off then */ } }
    viewSet( m );
    this.applyView();
  }
  laterMini( ms = 1200 ) {
    clearTimeout( this.miniT );
    this.miniT = setTimeout( () => { if ( viewWant() === 'mini' ) this.openMini(); else this.applyView(); }, ms );
  }
  closeMini() {
    const m = this.mini;
    if ( ! m ) return;
    this.mini = null;
    if ( this.app.viewLease === m.lease ) this.app.viewLease = null;
    if ( m.session ) { try { m.session.close(); } catch ( e ) { /* given back */ } }
    m.el.remove();
  }
  // the corner model's size (CSS px of its square), kept for every page; a drag on its grip changes it
  miniSize() {
    let n = 184;
    try { n = +localStorage.getItem( MINI_SIZE_KEY ) || 184; } catch ( e ) { n = 184; }
    return Math.round( Math.max( MINI_MIN, Math.min( this.miniMost(), n ) ) );
  }
  miniMost() {
    const r = this.area ? this.area.getBoundingClientRect() : { width: window.innerWidth, height: window.innerHeight };
    return Math.max( MINI_MIN, Math.min( 480, Math.floor( Math.min( r.width - 96, r.height - 80 ) * 0.6 ) ) );
  }
  async openMini() {
    if ( this.closed || this.full || this.mini || this.viewEdit || this.lmView || this.miniOpening || this.offModel ) return;
    if ( viewWant() !== 'mini' ) { if ( miniCarry ) { const c = miniCarry; miniCarry = null; if ( this.app.viewLease === c.lease ) this.app.viewLease = null; c.lease(); } return; }
    // the model of the page before: the same part goes on as it is (no new model, the same angle);
    // another part's stays on top as a still until the new one is drawn, then fades away
    let old = null;
    const c = miniCarry;
    if ( c ) {
      miniCarry = null;
      if ( this.app.viewLease === c.lease ) this.app.viewLease = null;
      if ( c.part === this.part.id && c.px === this.miniSize() && c.session && ! c.session.closed ) { this.adoptMini( c ); return; }
      try { c.session.close( true ); } catch ( e ) { /* given back */ }
      old = c.el;
      old.classList.add( 'np-mini-old' );
      old.id = '';
      this.root.append( old );
    }
    const fadeOld = () => { if ( ! old ) return; const o = old; old = null; o.classList.add( 'gone' ); setTimeout( () => o.remove(), 260 ); };
    if ( ! canTakeStill( this.app ) ) { fadeOld(); return; }
    this.miniOpening = true;
    let mod = null;
    try { mod = await import( './pic_view.js' ); } catch ( e ) { mod = null; }
    this.miniOpening = false;
    if ( ! mod || this.closed || this.full || this.mini || this.viewEdit || this.lmView || viewWant() !== 'mini' ) { fadeOld(); return; }
    const meta = mod.partMeta( this.app, this.partIds );
    if ( ! meta ) { fadeOld(); return; }
    const px = this.miniSize();
    const box = el( 'div', 'np-mini' );
    box.id = 'np-mini';
    box.style.width = px + 'px';
    const canvas = el( 'canvas', 'np-mini-canvas' );
    canvas.style.width = canvas.style.height = px + 'px';
    canvas.setAttribute( 'role', 'img' );
    canvas.setAttribute( 'aria-label', t( 'np_mini_label' ) );
    canvas.title = t( 'np_mini_hint' );
    // the grip at its top left corner (the corner away from the screen's edge)
    box.append( canvas );
    for ( const n of [ 'pointerdown', 'pointermove', 'pointerup', 'touchstart', 'touchmove', 'wheel' ] ) box.addEventListener( n, ( e ) => e.stopPropagation() );
    this.miniChrome( box, canvas );
    if ( old ) this.root.insertBefore( box, old ); else this.root.append( box );
    let session = null;
    // (the tap opens full on the page open then: the model may have been handed on to the next page)
    try { session = mod.openViewEdit( this.app, meta, canvas, 1, { w: px, h: px }, Math.max( 320, px ), { bg: 'app', onTap: () => ( openPage() || this ).setMode( 'full' ) } ); } catch ( e ) { session = null; }
    if ( ! session ) { box.remove(); fadeOld(); return; }
    this.holdMini( { el: box, session, lease: null, px } );
    if ( old ) { const t0 = performance.now(), wait = () => { if ( ! old ) return; if ( session.frames > 0 || performance.now() - t0 > 600 ) fadeOld(); else requestAnimationFrame( wait ); }; requestAnimationFrame( wait ); }
  }
  // the row (mode switch, hide) and the grip, made for this page (a model handed on gets new ones)
  miniChrome( box, canvas ) {
    for ( const x of box.querySelectorAll( '.np-mini-row, .np-mini-grip, .np-mini-move' ) ) x.remove();
    const grip = el( 'div', 'np-mini-grip' );
    grip.id = 'np-mini-grip';
    grip.setAttribute( 'role', 'slider' );
    grip.setAttribute( 'aria-label', t( 'np_mini_size' ) );
    grip.title = t( 'np_mini_size' );
    grip.tabIndex = 0;
    const row = el( 'div', 'np-mini-row' );
    const hide = button( 'np-mini-btn', t( 'np_mini_hide' ) );
    hide.id = 'np-mini-hide';
    hide.append( icon( 'minus', 18 ) );
    hide.addEventListener( 'click', () => this.setMode( 'off' ) );
    // 2026-12-17 (his ask): a camera on the model window: the angle it shows goes on the page
    const cam = button( 'np-mini-btn np-mini-snap', t( 'np_full_snap' ) );
    cam.id = 'np-mini-snap';
    cam.append( icon( 'camera', 18 ) );
    cam.addEventListener( 'click', () => this.snapMini() );
    if ( ! this.canAddPic() ) cam.hidden = true;
    // 2026-12-17 (his ask): the model window is dragged anywhere by its handle, and stays where it was put
    const mv = el( 'div', 'np-mini-move' );
    mv.id = 'np-mini-move';
    mv.setAttribute( 'role', 'button' );
    mv.setAttribute( 'aria-label', t( 'np_mini_move' ) );
    mv.title = t( 'np_mini_move' );
    mv.tabIndex = 0;
    row.append( this.modeSwitch( true ), cam, hide );
    box.append( row, grip, mv );
    this.gripMini( grip, box, canvas );
    this.moveMini( mv, box );
    this.placeMini( box );
  }
  // where the model window was put: its right and bottom gaps to the page's own (kept for every page)
  miniPos() {
    try { const p = JSON.parse( localStorage.getItem( MINI_POS_KEY ) || 'null' ); if ( p && isFinite( p.r ) && isFinite( p.b ) ) return p; } catch ( e ) { /* none */ }
    return null;
  }
  placeMini( box, p = this.miniPos() ) {
    if ( ! box ) return;
    if ( ! p ) { box.style.right = ''; box.style.bottom = ''; return; }
    const R = this.root.getBoundingClientRect(), w = box.offsetWidth || this.miniSize(), h = box.offsetHeight || this.miniSize() + 44;
    const r = Math.max( 4, Math.min( R.width - w - 4, p.r ) ), b = Math.max( 4, Math.min( R.height - h - 4, p.b ) );
    box.style.right = r + 'px'; box.style.bottom = b + 'px';
  }
  moveMini( mv, box ) {
    let d = null;
    mv.addEventListener( 'pointerdown', ( ev ) => {
      ev.stopPropagation(); ev.preventDefault();
      const R = this.root.getBoundingClientRect(), q = box.getBoundingClientRect();
      d = { id: ev.pointerId, x: ev.clientX, y: ev.clientY, r0: R.right - q.right, b0: R.bottom - q.bottom };
      try { mv.setPointerCapture( ev.pointerId ); } catch ( e ) { /* the box's own moves */ }
      box.classList.add( 'moving' );
    } );
    const at = ( ev ) => ( { r: d.r0 - ( ev.clientX - d.x ), b: d.b0 - ( ev.clientY - d.y ) } );
    mv.addEventListener( 'pointermove', ( ev ) => { if ( d && ev.pointerId === d.id ) { ev.stopPropagation(); this.placeMini( box, at( ev ) ); } } );
    const end = ( ev ) => {
      if ( ! d || ev.pointerId !== d.id ) return;
      this.placeMini( box, at( ev ) );
      d = null;
      box.classList.remove( 'moving' );
      const r = parseFloat( box.style.right ), b = parseFloat( box.style.bottom );
      try { localStorage.setItem( MINI_POS_KEY, JSON.stringify( { r: Math.round( r ), b: Math.round( b ) } ) ); } catch ( e ) { /* this time only */ }
    };
    mv.addEventListener( 'pointerup', end );
    mv.addEventListener( 'pointercancel', end );
    mv.addEventListener( 'keydown', ( ev ) => {
      const dx = ev.key === 'ArrowLeft' ? 24 : ev.key === 'ArrowRight' ? -24 : 0, dy = ev.key === 'ArrowUp' ? 24 : ev.key === 'ArrowDown' ? -24 : 0;
      if ( ! dx && ! dy ) return;
      ev.preventDefault();
      const R = this.root.getBoundingClientRect(), q = box.getBoundingClientRect();
      this.placeMini( box, { r: R.right - q.right + dx, b: R.bottom - q.bottom + dy } );
      try { localStorage.setItem( MINI_POS_KEY, JSON.stringify( { r: Math.round( parseFloat( box.style.right ) ), b: Math.round( parseFloat( box.style.bottom ) ) } ) ); } catch ( e ) { /* this time only */ }
    } );
  }
  holdMini( m ) {
    this.mini = m;
    m.lease = () => { if ( this.mini === m ) { this.mini = null; try { m.session.close(); } catch ( e ) { /* given back */ } m.el.remove(); this.laterMini(); } };
    this.app.viewLease = m.lease;
  }
  adoptMini( c ) {
    const box = c.el, canvas = box.querySelector( '.np-mini-canvas' ); // (the 3D view's own canvas lies in it too)
    box.id = 'np-mini';
    this.root.append( box );
    this.miniChrome( box, canvas );
    this.holdMini( { el: box, session: c.session, lease: null, px: c.px } );
  }
  // the page goes and the book's next page comes: the corner model waits for it (no new model, no blink)
  passMini() {
    const m = this.mini;
    if ( ! m ) return false;
    this.mini = null;
    const c = { el: m.el, session: m.session, part: this.part.id, px: m.px, lease: null };
    c.lease = () => { if ( miniCarry === c ) miniCarry = null; try { c.session.close(); } catch ( e ) { /* given back */ } c.el.remove(); };
    if ( miniCarry && miniCarry !== c ) miniCarry.lease();
    miniCarry = c;
    this.app.viewLease = c.lease;
    // not taken within a moment (the next page has no model): let go
    setTimeout( () => { if ( miniCarry === c ) { if ( this.app.viewLease === c.lease ) this.app.viewLease = null; c.lease(); } }, 4000 );
    return true;
  }
  // a drag on the grip: the square grows up and to the left (its bottom right corner stays); kept at the drop
  gripMini( grip, box, canvas ) {
    let d = null;
    const size = ( ev ) => Math.round( Math.max( MINI_MIN, Math.min( d.most, d.s0 + Math.max( d.x - ev.clientX, d.y - ev.clientY ) ) ) );
    const show = ( n ) => { box.style.width = n + 'px'; canvas.style.width = canvas.style.height = n + 'px'; this.mini?.session?.follow(); };
    grip.addEventListener( 'pointerdown', ( ev ) => {
      ev.stopPropagation(); ev.preventDefault();
      d = { id: ev.pointerId, x: ev.clientX, y: ev.clientY, s0: canvas.getBoundingClientRect().width, most: this.miniMost() };
      try { grip.setPointerCapture( ev.pointerId ); } catch ( e ) { /* the box's own moves */ }
      box.classList.add( 'sizing' );
    } );
    grip.addEventListener( 'pointermove', ( ev ) => { if ( d && ev.pointerId === d.id ) { ev.stopPropagation(); show( size( ev ) ); } } );
    const end = ( ev ) => {
      if ( ! d || ev.pointerId !== d.id ) return;
      const n = size( ev );
      d = null;
      box.classList.remove( 'sizing' );
      try { localStorage.setItem( MINI_SIZE_KEY, String( n ) ); } catch ( e ) { /* this time only */ }
      // drawn again at its new size
      this.closeMini();
      this.openMini();
    };
    grip.addEventListener( 'pointerup', end );
    grip.addEventListener( 'pointercancel', end );
    grip.addEventListener( 'keydown', ( ev ) => {
      const k = ev.key === 'ArrowUp' || ev.key === 'ArrowLeft' ? 24 : ev.key === 'ArrowDown' || ev.key === 'ArrowRight' ? -24 : 0;
      if ( ! k ) return;
      ev.preventDefault();
      const n = Math.max( MINI_MIN, Math.min( this.miniMost(), this.miniSize() + k ) );
      try { localStorage.setItem( MINI_SIZE_KEY, String( n ) ); } catch ( e ) { /* this time only */ }
      this.closeMini();
      this.openMini().then( () => this.root?.querySelector( '#np-mini-grip' )?.focus( { preventScroll: true } ) );
    } );
  }
  // full: the part alone over the page (the bar stays on top and waits); one finger turns it, two zoom
  // and move; "Chụp vào trang" puts the angle she has on the page as a 3D picture (turned again there
  // with Đổi góc nhìn), drawn on with the tool she had. Closing goes back to the corner or the split.
  async openFull( kind = 'full' ) {
    if ( this.closed || this.full || this.viewEdit || this.lmView || this.fullOpening || this.offModel ) return false;
    if ( ! canTakeStill( this.app ) ) { notice( t( 'np_view_off' ), 4000 ); return false; }
    if ( kind === 'full' ) { this.closePopup(); if ( this.edit ) this.endEdit(); this.cancelShape(); this.unchoosePic(); }
    const key = this.partIds.join( ',' );
    // the page before had it open on the same part: it goes on as it is (no new model, the same angle)
    let old = null;
    const c = fullCarry;
    if ( c ) {
      fullCarry = null;
      if ( this.app.viewLease === c.lease ) this.app.viewLease = null;
      if ( c.kind === kind && c.part === key && c.session && ! c.session.closed ) return this.adoptFull( c );
      try { c.session.close( true ); } catch ( e ) { /* given back */ }
      old = c.el; // another part's: shown as it was until the new one is drawn
    }
    const fadeOld = () => { if ( ! old ) return; const o = old; old = null; o.classList.add( 'gone' ); setTimeout( () => o.remove(), 260 ); };
    if ( old ) { old.id = ''; old.classList.add( 'np-full-old' ); for ( const x of old.querySelectorAll( '.np-full-head' ) ) x.remove(); this.root.append( old ); }
    this.fullOpening = true;
    let mod = null;
    try { mod = await import( './pic_view.js' ); } catch ( e ) { mod = null; }
    this.fullOpening = false;
    if ( ! mod || this.closed || this.full || this.viewEdit || viewWant() !== kind ) { fadeOld(); return false; }
    const meta = mod.partMeta( this.app, this.partIds );
    if ( ! meta ) { fadeOld(); notice( t( 'np_view_off' ), 4000 ); return false; }
    const f = this.full = { el: null, session: null, lease: null, meta, off: [], kind, part: key };
    clearTimeout( this.miniT );
    this.closeMini();
    this.ink.flush();
    const layer = f.el = el( 'div', 'np-full' + ( kind === 'split' ? ' split' : '' ) );
    layer.id = 'np-full';
    const canvas = el( 'canvas', 'np-full-canvas' );
    canvas.tabIndex = 0;
    canvas.setAttribute( 'role', 'img' );
    canvas.setAttribute( 'aria-label', t( 'np_full_label' ) );
    layer.append( canvas );
    for ( const n of [ 'pointerdown', 'pointermove', 'pointerup', 'touchstart', 'touchmove', 'wheel' ] ) layer.addEventListener( n, ( e ) => e.stopPropagation() );
    if ( old ) this.root.insertBefore( layer, old ); else this.root.append( layer );
    this.placeFull( f );
    // the model is framed under the head (its buttons never cover the part)
    this.holdFull( f, true );
    const hh = layer.querySelector( '.np-full-head' );
    const top = hh ? hh.offsetTop + hh.offsetHeight + 6 : 0;
    canvas.style.top = top + 'px';
    canvas.style.height = 'calc(100% - ' + top + 'px)';
    const r = canvas.getBoundingClientRect(), w = Math.max( 120, r.width ), h = Math.max( 120, r.height );
    let session = null;
    // 2026-12-17 (his ask: the bar's tools did nothing on the split / full 3D): the pen and highlighter
    // draw on it and the text tool pins a note; what is drawn goes on the page's 3D picture of the part
    // (made at once when the page has none) and turns with the model here
    const ink = el( 'canvas', 'np-full-ink' );
    ink.style.top = canvas.style.top; ink.style.height = canvas.style.height;
    layer.append( ink );
    f.ink = ink;
    fullTools( layer, canvas, ink );
    const opts = { bg: 'app', maxPx: 2732, pinPart: this.partIds, names: () => this.lmNames( this.part.id ),
      onPin: ( hit ) => { const pg = openPage(); if ( pg && pg.full && pg.full.session === session ) pg.onFullPin( hit ); },
      onFrame: ( cam ) => { const pg = openPage(); if ( pg && pg.full && pg.full.session === session ) pg.fullInk( pg.full, cam ); } };
    try { session = mod.openViewEdit( this.app, meta, canvas, w / h, { w, h }, Math.min( 900, Math.round( Math.max( w, h ) ) ), opts ); } catch ( e ) { session = null; }
    if ( this.full !== f ) { if ( session ) session.close(); fadeOld(); return false; }
    if ( ! session ) { this.closeFull( true ); fadeOld(); viewSet( 'off' ); this.syncModes(); notice( t( 'np_view_off' ), 4000 ); return false; }
    f.session = session;
    if ( old ) { const t0 = performance.now(), wait = () => { if ( ! old ) return; if ( session.frames > 0 || performance.now() - t0 > 600 ) fadeOld(); else requestAnimationFrame( wait ); }; requestAnimationFrame( wait ); }
    this.holdFull( f );
    if ( kind === 'full' ) { try { canvas.focus( { preventScroll: true } ); } catch ( e ) { /* no focus */ } }
    return true;
  }
  // where the 3D goes: over the page (full), or beside it (split: left half when wide, the top when upright)
  placeFull( f ) {
    const layer = f.el, barH = this.bar ? this.bar.offsetHeight : 0;
    layer.style.top = barH + 'px';
    this.wrap.style.marginLeft = ''; this.wrap.style.marginTop = '';
    this.root.classList.toggle( 'np-full-on', f.kind === 'full' );
    this.root.classList.toggle( 'np-split3', f.kind === 'split' );
    // 2026-12-22: the bar answers in full screen too (the tools, finger drawing, the menus, the 3D button). It had
    // been switched off there since the first full 3D (2026-12-17), when its tools did nothing on the 3D; since
    // 08.108 they draw and pin there, with no way to change tool, turn finger drawing off or leave by the 3D button
    this.syncCovered();
    if ( f.kind === 'split' ) {
      const tall = this.splitTall(), R = this.root.getBoundingClientRect();
      this.root.classList.toggle( 'np-split3-v', tall );
      if ( tall ) {
        const h = Math.round( ( R.height - barH ) * 0.5 );
        Object.assign( layer.style, { left: '0', right: '0', bottom: 'auto', height: h + 'px', width: '' } );
        this.wrap.style.marginTop = h + 'px';
      } else {
        // (redesign) half each; beside the rail an iPad's half is a little too narrow for a page and its scroll line
        // (22 to 26 px from the edge), which then lay on the paper: the 3D gives way by what is missing. The same
        // for every page of the book (an A-paper shape), so the 3D keeps its size as pages turn
        const paper = BLANK_SHEET.w * ( R.height - barH ) / BLANK_SHEET.h, lacks = paper + 2 * 29 - R.width / 2;
        const w = Math.round( R.width / 2 - ( lacks > 0 && lacks <= 48 ? lacks : 0 ) );
        Object.assign( layer.style, { left: '0', right: 'auto', bottom: '0', width: w + 'px', height: '' } );
        this.wrap.style.marginLeft = w + 'px';
      }
      try { this.ink.resize(); } catch ( e ) { /* sized at its next frame */ }
    } else this.root.classList.remove( 'np-split3-v' );
    this.sync3dUp();
  }
  // the page's own buttons are under the 3D's (css/notes.css: where the app's messages stand meanwhile)
  sync3dUp() { const c = this.root?.classList; document.documentElement.classList.toggle( 'np-3d-up', !! c && ( c.contains( 'np-full-on' ) || c.contains( 'np-split3-v' ) ) ); }
  // the head (mode switch, name, landmarks, Pin, Snapshot, Close) and the leases, for this page
  holdFull( f, headOnly ) {
    const layer = f.el;
    for ( const x of layer.querySelectorAll( '.np-full-head' ) ) x.remove();
    const head = el( 'div', 'np-full-head' );
    const words = el( 'div', 'np-full-words' );
    words.append( el( 'span', 'np-full-title', nameCap( this.part.name ) ), el( 'span', 'np-full-hint', t( 'np_view_hint' ) ) );
    const snap = button( 'np-full-snap' );
    snap.id = 'np-full-snap';
    snap.append( icon( 'camera', 20 ), el( 'span', 'np-full-snap-word', t( 'np_full_snap' ) ) );
    snap.title = t( 'np_full_snap' );
    snap.setAttribute( 'aria-label', t( 'np_full_snap' ) );
    snap.addEventListener( 'click', () => this.snapFull() );
    // 2026-12-17 (his ask: the floating 3D notes were hard to find): "Ghim ghi chú" in plain sight; a
    // tap on the part then snaps the angle onto the page and a note pinned at that spot is typed
    const pin = button( 'np-full-pin' );
    pin.id = 'np-full-pin';
    pin.setAttribute( 'aria-pressed', String( !! f.session?.pinning ) );
    pin.append( icon( 'pin', 20 ), el( 'span', 'np-full-pin-word', t( 'np_pin' ) ) );
    pin.title = t( 'np_pin' );
    pin.setAttribute( 'aria-label', t( 'np_pin' ) );
    const hint = () => { words.lastChild.textContent = f.session?.pinning ? t( 'np_pin_hint' ).replace( '{part}', nameOf( this.part.name ) ) : t( 'np_view_hint' ); };
    pin.addEventListener( 'click', () => {
      if ( ! f.session ) return;
      f.session.pinning = ! f.session.pinning;
      pin.setAttribute( 'aria-pressed', String( f.session.pinning ) );
      hint();
    } );
    hint();
    const shut = button( 'np-full-close', t( 'np_full_close' ) );
    shut.id = 'np-full-close';
    shut.append( icon( 'close', 20 ) );
    shut.addEventListener( 'click', () => this.setMode( 'off' ) );
    const lm = this.lmSwitch( this.part.id, () => f.session?.redraw() );
    head.append( this.modeSwitch( f.kind === 'split' ), words, ...( lm ? [ lm ] : [] ), pin, snap, shut );
    this.paintLm( this.part.id );
    layer.append( head );
    if ( headOnly ) return;
    f.lease = () => { if ( this.full === f ) { this.closeFull( true ); } };
    this.app.viewLease = f.lease;
    f.off.forEach( ( x ) => { try { x(); } catch ( e ) { /* gone */ } } );
    f.off = [];
    // (a view taken over from the page before shows the same model as it was: its picture is kept, no
    // redraw at a page turn, which held up the scroll)
    if ( ! f.adopted ) f.session.redraw();
    else { f.inkKey = null; this.fullInk( f ); } // (this page's own strokes on it)
    f.adopted = false;
    this.syncModes();
    if ( this.keptHere( f ).length ) this.landKept( f );
  }
  keptHere( f = this.full ) { return f ? keptOn( this.page.id, f, this.app ) : []; }
  adoptFull( c ) {
    const f = this.full = { el: c.el, session: c.session, lease: null, meta: c.meta, off: [], kind: c.kind, part: c.part, ink: c.el.querySelector( '.np-full-ink' ), adopted: true };
    c.el.id = 'np-full';
    this.root.append( c.el );
    this.placeFull( f );
    this.holdFull( f );
    return true;
  }
  // the page goes and the book's next page comes: the split 3D waits for it (no new model, no blink)
  passFull() {
    const f = this.full;
    if ( ! f || f.kind !== 'split' || ! f.session ) return false;
    this.full = null;
    for ( const x of f.off ) { try { x(); } catch ( e ) { /* gone */ } }
    const c = { el: f.el, session: f.session, meta: f.meta, part: f.part, kind: f.kind, lease: null };
    c.lease = () => { if ( fullCarry === c ) fullCarry = null; try { c.session.close(); } catch ( e ) { /* given back */ } c.el.remove(); };
    if ( fullCarry && fullCarry !== c ) fullCarry.lease();
    fullCarry = c;
    this.app.viewLease = c.lease;
    setTimeout( () => { if ( fullCarry === c ) { if ( this.app.viewLease === c.lease ) this.app.viewLease = null; c.lease(); } }, 4000 );
    return true;
  }
  onFullPin( hit ) {
    const f = this.full;
    if ( ! f ) return;
    if ( ! hit ) { notice( t( 'np_pin_miss' ).replace( '{part}', nameOf( this.part.name ) ), 3000 ); return; }
    // 2026-12-17 (his ask: each further pin made a duplicate picture; agreed on the call): what is pinned
    // or drawn in the split / full 3D goes on the one 3D picture of this part already on the page;
    // only a page without one gets a new picture (never a new page)
    const keep = this.pinPicFor( f );
    if ( keep ) {
      // full covers the page: it gives way so the note can be typed there (split stays)
      if ( f.kind === 'full' ) this.setMode( viewGet( VIEW_BACK, 'off' ) );
      this.pinOn( keep, hit );
      return;
    }
    this.snapFull().then( ( pic ) => { if ( pic && pic !== true ) { f.pinPic = pic.hlc; this.pinOn( pic, hit ); } } );
  }
  fullFits( f, b ) {
    const m = b && b.pic && b.el && this.boxes.get( b.hlc ) === b && this.picView( b );
    return !! m && !! m.cam && m.part === ( f.meta && f.meta.part ) && m.section === this.app.section.id;
  }
  pinPicFor( f ) {
    const mine = f.pinPic && this.boxes.get( f.pinPic );
    if ( this.fullFits( f, mine ) ) return mine;
    let best = null;
    for ( const b of this.boxes.values() ) if ( this.fullFits( f, b ) && ( ! best || this.pinsOf( b ).length > this.pinsOf( best ).length ) ) best = b;
    return best;
  }
  // the strokes on the page's 3D pictures of the part, each held at the spot of the model under its middle
  fullRiders( f ) {
    const out = [], sess = f.session;
    if ( ! sess || ! sess.anchorFor ) return out;
    for ( const b of this.boxes.values() ) {
      if ( ! this.fullFits( f, b ) ) continue;
      const meta = this.picView( b ), top = b.top ?? b.y, H = b.w * b.pic.ar, pc = { ...meta.cam, aspect: 1 / b.pic.ar };
      // (an older picture: where that camera sees the same of the part now, js/places.js)
      const now = isOld( meta ) ? { ...viewNow( meta, this.app ).cam, aspect: pc.aspect } : pc;
      for ( const rec of this.ink.insideRecs( [ b.x, top, b.x + b.w, top + H ], this.inkOf( b ) ) ) {
        const cx = ( rec.x0 + rec.x1 ) / 2, cy = ( rec.y0 + rec.y1 ) / 2;
        const x = ( cx - b.x ) / b.w, y = ( cy - top ) / H;
        let a = null;
        try { a = now !== pc && sess.anchorThen( pc, x, y, meta ) || sess.anchorFor( now, x, y ); } catch ( e ) { a = null; }
        const z0 = a ? a.z ?? camDepth( now, a.p ) : 0;
        if ( ! a || z0 <= 0 ) continue;
        out.push( { rec, cx, cy, a, P: H / ( 2 * z0 * Math.tan( ( pc.fov || 30 ) * Math.PI / 360 ) ) } );
      }
    }
    // and what was drawn here that lies on no picture yet, as large as it was drawn
    for ( const k of this.keptHere( f ) ) {
      const z0 = k.a ? camDepth( k.cam, k.a.p ) : 0;
      if ( z0 > 0 ) out.push( { rec: this.ink.looseRec( k.pts.map( ( [ x, y, t ] ) => ( { x, y, t } ) ), k ), cx: k.cx, cy: k.cy, a: k.a, P: k.H / ( 2 * z0 * Math.tan( ( k.cam.fov || 30 ) * Math.PI / 360 ) ) } );
    }
    return out;
  }
  // the full / split 3D's own ink layer: the picture's strokes where the model is now, and the stroke being drawn
  fullInk( f, cam ) {
    const c = f && f.ink, sess = f && f.session;
    if ( ! c || ! sess || this.closed ) return;
    const W = c.clientWidth, H = c.clientHeight;
    if ( ! W || ! H ) return;
    const S = Math.min( 2, window.devicePixelRatio || 1 );
    if ( c.width !== Math.round( W * S ) || c.height !== Math.round( H * S ) ) { c.width = Math.round( W * S ); c.height = Math.round( H * S ); }
    const h = this.ink.historyState(), key = this.rev + ':' + h.undo + ':' + h.redo + ':' + this.ink.recs.length;
    if ( f.inkKey !== key ) { f.inkKey = key; f.riders = this.fullRiders( f ); }
    cam = cam || sess.cam;
    const x = c.getContext( '2d' );
    x.setTransform( 1, 0, 0, 1, 0, 0 );
    x.clearRect( 0, 0, c.width, c.height );
    const tan = Math.tan( ( cam.fov || 30 ) * Math.PI / 360 );
    for ( const R of f.riders || [] ) {
      const sp = camSpot( cam, R.a.p, R.a.n ), z1 = camDepth( cam, R.a.p );
      if ( ! sp || z1 <= 0 ) continue;
      const k = Math.max( 0.05, Math.min( 40, ( H / ( 2 * z1 * tan ) ) / R.P ) );
      x.setTransform( k * S, 0, 0, k * S, ( sp.x * W - R.cx * k ) * S, ( sp.y * H - R.cy * k ) * S );
      this.ink.paintRec( x, R.rec, R.a.on && sp.back ? 0.28 : 1 );
    }
    const L = f.live;
    if ( L && L.pts.length ) {
      const look = this.ink.penLook( L.hl ), k = L.k || 1;
      x.setTransform( S, 0, 0, S, 0, 0 );
      x.globalAlpha = look.alpha;
      x.strokeStyle = look.col; x.lineWidth = Math.max( 1, look.W * k ); x.lineCap = 'round'; x.lineJoin = 'round';
      x.beginPath();
      L.pts.forEach( ( q, i ) => ( i ? x.lineTo( q.x, q.y ) : x.moveTo( q.x, q.y ) ) );
      if ( L.pts.length === 1 ) x.lineTo( L.pts[ 0 ].x + 0.01, L.pts[ 0 ].y );
      x.stroke();
      x.globalAlpha = 1;
    }
  }
  // a stroke drawn on the full / split 3D (canvas CSS px): onto the page's 3D picture of the part
  fullStroke( f, L ) {
    const sess = f.session, c = f.ink;
    if ( ! sess || ! c || ! L.pts.length ) return;
    const W = c.clientWidth, H = c.clientHeight, pen = this.ink.penNow( L.hl );
    let x0 = 1e9, y0 = 1e9, x1 = - 1e9, y1 = - 1e9;
    for ( const q of L.pts ) { x0 = Math.min( x0, q.x ); y0 = Math.min( y0, q.y ); x1 = Math.max( x1, q.x ); y1 = Math.max( y1, q.y ); }
    const cx = ( x0 + x1 ) / 2, cy = ( y0 + y1 ) / 2;
    let a = null;
    try { a = sess.anchorAt( cx / W, cy / H ); } catch ( e ) { a = null; }
    // kept on the 3D until it lies on the picture, so that none is lost: the next one drawn while the first one's
    // picture is still being made, or any on a page that takes no picture
    keptOf( this.page.id ).push( { part: f.meta.part, section: this.app.section.id, hl: L.hl ? 1 : 0, colour: pen.colour, width: pen.width, pts: L.pts.map( ( q ) => [ q.x, q.y, q.t ] ), W, H, cam: sess.cam, a, cx, cy, places: PLACES } );
    f.inkKey = null;
    return this.landKept( f );
  }
  // the strokes kept on the 3D go onto the page's 3D picture of the part (pic, when it is known). A page without one
  // gets it now, as the first of them was drawn. When the page takes none they stay on the 3D, each with an undo step
  async landKept( f, pic = null ) {
    const id = this.page.id, list = keptOf( id ), waiting = () => keptOn( id, f, this.app );
    const show = () => { if ( this.full ) { this.full.inkKey = null; this.fullInk( this.full ); } };
    if ( this.landing || ! waiting().length ) { show(); return; }
    this.landing = true;
    try {
      // (a picture of the part whose view is not read yet is not one more to make)
      for ( const b of [ ...this.boxes.values() ] ) if ( b.pic && ! this.picViews.has( b.pic.id ) ) await this.picUrl( b.pic.id );
      if ( ! pic && ! this.closed ) pic = this.pinPicFor( f );
      const first = waiting()[ 0 ];   // (none: undone meanwhile)
      if ( ! pic && ! this.closed && first ) {
        show();
        const tool = this.ink.tool, made = await this.snapFull( true, first.cam );
        // the new picture lands chosen (which takes the text tool): the pen in use stays
        if ( ! this.closed && this.ink.tool !== tool ) { this.closePopup && this.closePopup(); this.dev.tool = tool; this.ink.setTool( { tool } ); this.saveDevice(); this.syncTools(); }
        if ( made && made !== true ) { pic = made; f.pinPic = pic.hlc; }
      }
    } finally { this.landing = false; }
    if ( this.closed ) { keepKept( id ); return; }
    const mine = waiting(), rest = mine.filter( ( k ) => ! pic || ! this.putStroke( pic, k ) );
    list.splice( 0, list.length, ...list.filter( ( k ) => ! mine.includes( k ) || rest.includes( k ) ) );
    if ( pic ) { this.keptSteps( list ); if ( ! rest.length && $( 'notice' ).querySelector( '.np-to-new' ) ) notice( '', 1 ); }   // (there is room again)
    if ( pic && rest.length ) this.syncLines( true );   // (the page holds no more strokes)
    for ( const k of rest ) if ( ! k.step ) { k.step = true; this.ink.boxAction( { on: [], off: [], kept: k } ); }
    if ( rest.length || keptRead()[ id ] ) keepKept( id );
    this.syncTools();
    show();
  }
  // the undo steps of the strokes that are kept no more go (list: those still kept)
  keptSteps( list, id = this.page.id ) {
    const h = undoLists.get( id );
    if ( h ) for ( const x of [ 'done', 'redo' ] ) h[ x ] = h[ x ].filter( ( a ) => ! a.box || ! a.box.kept || list.includes( a.box.kept ) );
  }
  // one stroke of the 3D put on its picture: at the spot of the model it was drawn on, as large as it was there
  putStroke( pic, L ) {
    const meta = this.picView( pic );
    if ( ! meta ) return null;
    const { W, H, cam, a, cx, cy } = L, top = pic.top ?? pic.y, Hh = pic.w * pic.pic.ar, pc = { ...meta.cam, aspect: 1 / pic.pic.ar };
    let sx = cx / W, sy = cy / H, k = H / Hh;
    const at = a && this.spotOn( meta, { ...a, places: PLACES } );
    const z1 = a ? camDepth( cam, a.p ) : 0, z0 = a ? camDepth( pc, at.p ) : 0, sp = a && camSpot( pc, at.p, at.n );
    if ( sp && z0 > 0 && z1 > 0 ) {
      sx = sp.x; sy = sp.y;
      const Pf = H / ( 2 * z1 * Math.tan( ( cam.fov || 30 ) * Math.PI / 360 ) ), P = Hh / ( 2 * z0 * Math.tan( ( pc.fov || 30 ) * Math.PI / 360 ) );
      k = Math.max( 0.05, Math.min( 40, Pf / P ) );
    }
    const px = pic.x + sx * pic.w, py = top + sy * Hh;
    return this.ink.addStroke( L.pts.map( ( [ x, y, t ] ) => ( { x: px + ( x - cx ) / k, y: py + ( y - cy ) / k, t } ) ), L.hl, L );
  }
  // what was drawn on the 3D (f) of the page before and found no room there: this new page takes it
  takeKept( from, f ) {
    const list = keptOn( from, f, this.app );
    if ( ! list.length || this.closed || from === this.page.id ) return;
    keptOf( this.page.id ).push( ...list.map( ( { step, ...k } ) => k ) );
    keepKept( this.page.id );
    const left = keptOf( from ).filter( ( k ) => ! list.includes( k ) );
    kept3d.set( from, left );
    keepKept( from );
    this.keptSteps( left, from );
    if ( this.full && this.full.session ) this.landKept( this.full );   // (else as soon as its 3D is up: holdFull)
  }
  // stay: only the 3D goes (the page is laid out again, or another mode follows)
  closeFull( stay = false ) {
    const f = this.full;
    if ( ! f ) return;
    this.full = null;
    if ( this.app.viewLease === f.lease ) this.app.viewLease = null;
    if ( f.session ) { try { f.session.close(); } catch ( e ) { /* given back */ } }
    for ( const x of f.off ) { try { x(); } catch ( e ) { /* gone */ } }
    if ( f.el ) f.el.remove();
    this.unpaintLm();
    if ( this.root ) this.root.classList.remove( 'np-full-on', 'np-split3', 'np-split3-v' );
    this.sync3dUp();
    if ( this.wrap ) { this.wrap.style.marginLeft = ''; this.wrap.style.marginTop = ''; }
    // (the bar is left as it is: the 3D no longer switches it off, and a picture being turned in place, which
    // takes the 3D from here, has switched it off for itself. On 9.26.2 this line switched it on again under it)
    this.syncCovered();
    if ( f.kind === 'split' && ! this.closed ) { try { this.ink.resize(); } catch ( e ) { /* sized at its next frame */ } }
    if ( stay || this.closed ) return;
    this.syncModes();
    this.root?.focus( { preventScroll: true } );
  }
  async snapMini() {
    const m = this.mini;
    if ( ! m || ! m.session || m.snapping || this.closed ) return false;
    if ( this.picCount() >= PIC_PER_PAGE ) { this.tellNoPlace( 'np_pic_max' ); return false; }
    m.snapping = true;
    let shot = null;
    try {
      const c = m.session.still( PIC_LONG, PIC_RATIO );
      if ( c ) { shot = canvasJpeg( c ); c.width = 1; c.height = 1; }
      if ( shot ) { const mod = await import( './pic_view.js' ); shot.view = { ...mod.partMeta( this.app, this.partIds ), cam: m.session.cam }; }
    } catch ( e ) { shot = null; }
    m.snapping = false;
    if ( ! shot ) { notice( t( 'np_pic_failed' ), 4000 ); return false; }
    return this.addPicture( 'part', shot );
  }
  // cam: seen as this camera of an earlier moment sees it (else as the 3D stands now)
  async snapFull( stay = false, cam = null ) {
    const f = this.full;
    if ( ! f || ! f.session || f.snapping ) return false;
    // (no room for it on the page: the 3D stays as it is)
    const why = this.noPlace( f.ink.clientHeight / f.ink.clientWidth );
    if ( why ) { this.tellNoPlace( why ); return false; }
    f.snapping = true;
    let shot = null;
    try {
      const now = f.session.cam;
      if ( cam && JSON.stringify( { ...cam, aspect: 0 } ) === JSON.stringify( { ...now, aspect: 0 } ) ) cam = null;
      const c = f.session.still( PIC_LONG, PIC_RATIO, cam );
      if ( c ) { shot = canvasJpeg( c ); c.width = 1; c.height = 1; }
      if ( shot ) shot.view = { ...f.meta, cam: { ...( cam || now ), aspect: now.aspect } };
    } catch ( e ) { shot = null; }
    f.snapping = false;
    if ( ! shot ) { notice( t( 'np_pic_failed' ), 4000 ); return false; }
    // full covers the page: it gives way to what she had before, so she sees the picture land; split stays
    if ( f.kind === 'full' && ! stay ) this.setMode( viewGet( VIEW_BACK, 'off' ) );
    // the picture lands chosen (moved by a drag, its handle and Delete), as any new picture does
    const ok = await this.addPicture( 'part', shot );
    const pic = ok && this.picSel ? this.picSel.box : null;
    if ( pic ) this.landKept( f, pic );   // (what waited on the 3D for a picture; nothing while landKept itself asked)
    return pic || ok;
  }
  rootOf( h ) {
    const all = this.boxAll;
    let x = all.get( h ), n = 0;
    while ( x && x.prev && all.has( x.prev ) && n ++ < 10000 ) x = all.get( x.prev );
    return x ? x.hlc : h;
  }
  picOfPin( b ) {
    if ( ! b.at ) return null;
    for ( const x of this.boxes.values() ) if ( x.pic && this.rootOf( x.hlc ) === b.at.box ) return x;
    return null;
  }
  pinsOf( pic ) { const r = this.rootOf( pic.hlc ); return [ ...this.boxes.values() ].filter( ( b ) => b.at && b.at.box === r ); }
  // a spot of the model as a 3D picture shows it (meta: how that was drawn): an older one has the parts where they
  // stood then (js/places.js)
  spotOn( meta, at ) { return isOld( meta ) ? spotThen( at, meta, this.partIds, this.app ) : spotNow( at, this.partIds, this.app ); }
  // cam: the live camera while the picture is being turned (else the one it was drawn with)
  placePins( pic, cam ) {
    const shown = pinsShown();
    if ( this.root ) this.root.classList.toggle( 'np-pins-off', ! shown );
    const editing = this.edit && this.edit.box;
    for ( const b of this.boxes.values() ) {
      if ( ! b.at || ( pic && b.at.box !== this.rootOf( pic.hlc ) ) ) continue;
      const p = pic || this.picOfPin( b ), meta = p && this.picView( p ), c = cam || ( meta && meta.cam );
      const e = b === editing ? this.edit.ta : b.el;
      if ( ! b.dot ) { b.dot = el( 'span', 'np-pin-dot' ); b.dot.setAttribute( 'aria-hidden', 'true' ); this.boxLayer.append( b.dot ); }
      const at = p && c && ( cam ? spotNow( b.at, this.partIds, this.app ) : this.spotOn( meta, b.at ) ), sp = at && camSpot( c, at.p, at.n );
      const ph = p ? p.w * p.pic.ar : 0, top = p ? ( p.top ?? p.y ) : 0;
      const inside = sp && sp.x >= 0 && sp.x <= 1 && sp.y >= 0 && sp.y <= 1;
      if ( ! inside ) { b.dot.hidden = true; if ( b.el ) b.el.classList.add( 'np-pin-lost' ); b.lx = undefined; continue; }
      const x = p.x + sp.x * p.w, y = top + sp.y * ph, w = e ? e.offsetWidth : b.w, h = e ? e.offsetHeight : 28;
      // 2026-12-17 (his ask: the pinned note belongs inside the 3D picture): the label stays whole inside
      // the picture's frame, beside its dot (the other side when there is no room), never on the page
      const x0 = p.x + 4, x1 = p.x + p.w - 4, y0 = top + 4, y1 = top + ph - 4;
      const left = x + 14 + w > x1 ? x - 14 - w : x + 14;
      b.lx = Math.round( Math.max( x0, Math.min( x1 - w, left ) ) ); b.top = Math.round( Math.max( y0, Math.min( y1 - h, y - h / 2 ) ) );
      for ( const q of [ b.el, b === editing ? this.edit.ta : null ] ) if ( q ) { q.style.maxWidth = Math.max( 60, p.w - 8 ) + 'px'; q.style.left = b.lx + 'px'; q.style.top = b.top + 'px'; q.classList.toggle( 'np-pin-back', sp.back ); q.classList.remove( 'np-pin-lost' ); }
      b.dot.hidden = false;
      b.dot.style.left = x + 'px'; b.dot.style.top = y + 'px';
      b.dot.classList.toggle( 'np-pin-back', sp.back );
    }
    for ( const x of this.boxLayer ? this.boxLayer.querySelectorAll( '.np-pin-dot' ) : [] ) if ( ! [ ...this.boxes.values() ].some( ( b ) => b.dot === x ) ) x.remove();
    this.syncPinSwitch();
  }
  // the switch on a 3D picture with pins: shows or hides the pins of every page
  syncPinSwitch() {
    if ( ! this.boxLayer ) return;
    const pics = [ ...this.boxes.values() ].filter( ( b ) => b.pic && b.el && this.pinsOf( b ).length );
    for ( const sw of this.topLayer.querySelectorAll( '.np-pin-switch' ) ) if ( ! pics.some( ( b ) => b.pinSw === sw ) ) sw.remove();
    const on = pinsShown();
    for ( const b of pics ) {
      let sw = b.pinSw;
      if ( ! sw || ! sw.isConnected ) {
        sw = b.pinSw = button( 'np-pin-switch' );
        sw.append( icon( 'pin', 18 ), el( 'span', 'np-pin-switch-word' ) );
        let down = null;
        sw.addEventListener( 'pointerdown', ( ev ) => { ev.stopPropagation(); down = { id: ev.pointerId, x: ev.clientX, y: ev.clientY }; } );
        sw.addEventListener( 'pointerup', ( ev ) => {
          const d = down; down = null;
          if ( ! d || d.id !== ev.pointerId || Math.hypot( ev.clientX - d.x, ev.clientY - d.y ) > 12 ) return;
          ev.preventDefault(); this.pinTapT = performance.now(); this.togglePins();
        } );
        sw.addEventListener( 'click', () => { if ( performance.now() - ( this.pinTapT || 0 ) > 500 ) this.togglePins(); } );
        this.topLayer.append( sw );
      }
      const n = this.pinsOf( b ).length;
      sw.setAttribute( 'aria-pressed', String( on ) );
      sw.lastChild.textContent = t( on ? 'np_pins_hide' : 'np_pins_show' ) + ' (' + n + ')';
      sw.style.left = ( b.x + 8 ) + 'px'; sw.style.top = ( ( b.top ?? b.y ) + 8 ) + 'px';
    }
  }
  togglePins() {
    const on = ! pinsShown();
    try { localStorage.setItem( PINS_KEY, on ? '1' : '0' ); } catch ( e ) { /* this visit only */ }
    this.placePins();
  }
  // a tap on the own part while pinning: the picture keeps the view it has now, and a note opens there
  async pinNote( hit ) {
    const ed = this.viewEdit;
    if ( ! ed ) return;
    if ( ! hit ) { notice( t( 'np_pin_miss' ).replace( '{part}', nameOf( this.part.name ) ), 3000 ); return; }
    const pic = ed.box;
    await this.endViewEdit( true, true );
    this.pinOn( pic, hit );
  }
  // a note pinned at hit ({ p, n } on the part) of the 3D picture pic: its words beside the spot, typed at once
  pinOn( pic, hit ) {
    if ( this.closed || ! pic || ! pic.hlc || this.boxes.get( pic.hlc ) !== pic ) return;
    const meta = this.picView( pic ), at = { box: this.rootOf( pic.hlc ), p: hit.p, n: hit.n, places: PLACES }, on = meta && this.spotOn( meta, at ), sp = on && camSpot( meta.cam, on.p, on.n );
    const size = TEXT_SIZES[ this.dev.text.size ] || TEXT_SIZES[ 1 ], top = pic.top ?? pic.y;
    const x = Math.round( pic.x + ( sp ? sp.x : 0.5 ) * pic.w + 14 ), y = Math.round( top + ( sp ? sp.y : 0.5 ) * pic.w * pic.pic.ar );
    const box = { hlc: null, prev: null, x: Math.min( x, this.page.sheet.w - 60 ), y, w: Math.max( 80, Math.min( 200, Math.round( pic.w * 0.6 ) ) ), text: '', colour: this.dev.pen.colour, size,
      at, clash: false, el: null };
    const r = this.boxStored( this.notes.addBox( this.page, { x: box.x, y: box.y, w: box.w, text: '', colour: box.colour, size, at: box.at } ) );
    this.adopt( box, r.box );
    this.openEdit( box );
    this.placePins();
  }
  boxRect( b ) {
    const e = this.edit && this.edit.box === b ? this.edit.ta : b.el, top = b.top ?? b.y, x = b.lx ?? b.x;
    return [ x, top, x + ( e ? e.offsetWidth : b.w ), top + ( e ? e.offsetHeight : boxLine( b.size, this.ruled ) + 2 * BOX_PAD.y ) ];
  }
  boxAt( x, y ) {
    const list = this.shownBoxes();
    for ( let i = list.length - 1; i >= 0; i -- ) {
      const b = list[ i ], r = this.boxRect( b ), m = 4;
      if ( b.el && ! b.el.hidden && x >= r[ 0 ] - m && x <= r[ 2 ] + m && y >= r[ 1 ] - m && y <= r[ 3 ] + m ) return { id: b.hlc, b: r, own: this.inkOf( b ) };
    }
    return null;
  }
  // 2026-12-22 (a picture moved or deleted took the writing along that was there before it): which strokes belong
  // to a box: those written on it. What was on the page before the box, or lay wholly beside the place the box had
  // when it was written, stays where it is when the box is moved, sized, turned or deleted. The stored stamps tell
  // which came first (a stroke and a version of a box are never changed). Where they cannot (a version is missing,
  // two devices changed the box at once, a pinned note goes where its model goes) the stroke goes along, as before.
  // Answers the test for a stroke that lies inside the box as it is now.
  inkOf( b ) {
    const now = b.hlc, clash = b.clash;
    let line = null, whole = false;
    return ( rec ) => {
      if ( ! now ) return false;   // a box not stored yet: all that is on the page was there before it
      if ( ! line ) { line = []; for ( let v = this.boxAll.get( now ); v && line.length < 10000; v = this.boxAll.get( v.prev ) ) { line.push( v ); whole = ! v.prev; } }
      const v = clash ? line[ 0 ] : line.find( ( x ) => compareHlc( x.hlc, rec.hlc ) < 0 );   // the box as it was then
      if ( ! v ) return ! whole;
      return v === line[ 0 ] || !! v.at || ( rec.x1 > v.x && rec.x0 < v.x + v.w && rec.y1 > v.y && rec.y0 < v.y + boxMost( v ) );
    };
  }
  boxesIn( inside ) {
    const out = [];
    for ( const b of this.shownBoxes() ) {
      if ( ! b.el || b.el.hidden ) continue;
      const r = this.boxRect( b );
      if ( inside( ( r[ 0 ] + r[ 2 ] ) / 2, ( r[ 1 ] + r[ 3 ] ) / 2 ) ) out.push( { id: b.hlc, b: r } );
    }
    return out;
  }
  // a change of the page that the store has taken: the page is stored from its first box on
  boxStored( r ) {
    const first = ! this.stored;
    this.changed = true;
    this.rev ++;
    if ( r.box ) { this.boxAll.set( r.box.hlc, r.box ); if ( first ) this.nowStored( r.box.hlc, r.done ); }
    r.done.then( () => { if ( ! this.closed ) this.syncLines(); } );
    return r;
  }
  // the box takes the new version the store made of it
  adopt( b, rec ) {
    if ( b.hlc ) this.boxes.delete( b.hlc );
    Object.assign( b, { hlc: rec.hlc, prev: rec.prev, x: rec.x, y: rec.y, w: rec.w, text: rec.text, colour: rec.colour, size: rec.size, pic: rec.pic, note: rec.note, at: rec.at, h: rec.h, fmt: rec.fmt } );
    this.boxes.set( b.hlc, b );
    return b;
  }
  // 2026-12-17 (his report: "I can no longer change the angle of the 3D images, delete or move them"):
  // with the pen (the Pencil draws, a finger scrolls) a finger tap on a picture chooses it too: its
  // handle, Delete and Đổi góc nhìn, without going to the text tool first
  onFingerTap( x, y ) {
    if ( this.edit ) { this.endEdit(); return; }   // a finger tap beside the box being typed in ends the typing
    if ( this.closed || this.viewEdit || this.full ) return;
    if ( this.leafTap( x, y ) || this.ink.tool === 'text' ) return;
    const h = this.boxAt( x, y ), b = h && this.boxes.get( h.id );
    if ( b && b.pic ) this.choosePic( this.picSel && this.picSel.box === b ? null : b );
    else if ( ! this.picSel ) this.tagTap( x, y, true )?.();
    else this.unchoosePic();
  }
  // (his report: after scrolling away and back a 3D picture could not be chosen: the page in view was
  // still the book's picture of it) a tap on the page before or after: that page opens where it lies,
  // and a picture under the tap is chosen there
  leafTap( x, y ) {
    const sh = this.page.sheet;
    if ( ! this.book || ( y >= 0 && y <= sh.h ) ) return false;
    const dir = y < 0 ? 'prev' : 'next', L = this.book.leaf[ dir ];
    if ( ! L || ! L.ready ) return false;
    const v = this.ink.getView(), ax = v.ox + x * v.scale, ay = v.oy + y * v.scale;
    this.book.turn( dir ).then( ( ok ) => setTimeout( () => {
      const pg = openPage();
      if ( ! ok || ! pg || pg.closed || pg === this ) return;
      const w = pg.ink.getView(), h = pg.boxAt( ( ax - w.ox ) / w.scale, ( ay - w.oy ) / w.scale ), b = h && pg.boxes.get( h.id );
      if ( b && b.pic ) pg.choosePic( b );
    }, 250 ) );
    return true;
  }
  onTextTap( tap ) {
    if ( this.closed || this.textDown ) { this.textDown = false; return; } // this tap ended the typing in a box
    if ( this.edit && ! tap.hit ) { this.endEdit(); return; }   // a finger tap beside the box being typed in
    // a finger tap on a picture not chosen (the finger moves the page there): it is chosen
    if ( ! tap.hit ) { const h = this.boxAt( tap.x, tap.y ); if ( h && this.boxes.get( h.id )?.pic ) tap = { ...tap, hit: h }; }
    if ( this.leafTap( tap.x, tap.y ) ) return;
    const b = tap.hit && this.boxes.get( tap.hit.id );
    if ( b && b.pic ) { this.choosePic( this.picSel && this.picSel.box === b ? null : b ); return; }
    if ( this.picSel ) { this.unchoosePic(); return; }
    if ( b ) { this.openEdit( b ); return; }
    if ( tap.type === 'pen' ) return; // the Pencil never opens the keyboard on an empty place
    const sheet = this.page.sheet, size = TEXT_SIZES[ this.dev.text.size ] || TEXT_SIZES[ 1 ], lh = boxLine( size, this.ruled );
    const x = Math.round( Math.max( 8, Math.min( tap.x - BOX_PAD.x, sheet.w - BOX_MARGIN - BOX_MIN_W ) ) );
    let y = tap.y - BOX_PAD.y - lh / 2;
    if ( this.ruled && lh === INK.RULE_STEP ) {
      // on ruled paper the line she tapped in: the text sits on its rule
      const rule = INK.RULE_TOP + Math.max( 0, Math.ceil( ( tap.y - INK.RULE_TOP ) / INK.RULE_STEP ) ) * INK.RULE_STEP;
      y = rule - BOX_BASE - boxBase( size, lh ) - BOX_PAD.y;
    }
    y = Math.round( Math.max( 0, Math.min( y, sheet.h - lh - 2 * BOX_PAD.y ) ) * 4 ) / 4;
    const box = { hlc: null, prev: null, x, y, w: Math.max( BOX_MIN_W, Math.round( sheet.w - BOX_MARGIN - x ) ), text: '', colour: this.dev.pen.colour, size, clash: false, el: null };
    // a page that is stored takes the box at once; a new page is stored by her first letter (a page
    // she never wrote on leaves nothing behind)
    if ( this.stored ) this.makeBox( box );
    this.openEdit( box );
  }
  // a sticky note: a yellow text box (black words), 220 wide, in the middle of what she sees; typed in at once
  addSticky() {
    this.closePopup();
    const sheet = this.page.sheet, v = this.ink.getView(), size = TEXT_SIZES[ this.dev.text.size ] || TEXT_SIZES[ 1 ];
    const w = Math.min( 220, sheet.w - 16 );
    const cx = ( this.area.clientWidth / 2 - v.ox ) / v.scale, cy = ( this.area.clientHeight / 3 - v.oy ) / v.scale;
    const x = Math.round( Math.max( 8, Math.min( cx - w / 2, sheet.w - w - 8 ) ) );
    const at = this.freeSpot( x, Math.round( Math.max( 8, Math.min( cy, sheet.h - STICKY_H - 8 ) ) ), w, STICKY_H );
    const box = { hlc: null, prev: null, ...at, w, text: '', colour: 0, size, note: 1, h: STICKY_H, clash: false, el: null };
    this.makeBox( box );
    this.openEdit( box );
    // it is new: undo takes it away (not back to an empty note)
    if ( this.edit && this.edit.box === box ) this.edit.start = null;
  }
  // a new box's top: the first place from y down that no box of the page covers (a new sticky
  // note or checklist is not put over one already there)
  freeY( x, y, w, h ) {
    const rs = this.shownBoxes().filter( ( b ) => b.el && ! b.el.hidden ).map( ( b ) => this.boxRect( b ) );
    const max = this.page.sheet.h - h - 8;
    for ( let k = 0; k < 40 && y < max; k ++ ) {
      const hit = rs.find( ( r ) => x < r[ 2 ] + 8 && x + w > r[ 0 ] - 8 && y < r[ 3 ] + 8 && y + h > r[ 1 ] - 8 );
      if ( ! hit ) return y;
      y = Math.round( hit[ 3 ] + 12 );
    }
    return Math.min( y, Math.max( 8, max ) );
  }
  // 2026-12-22 (a new note landed on top of what was written there): that place as long as nothing lies there,
  // else the free place nearest to it (room: with this much height below its top, for a list to grow, where the
  // page has that), brought to where new notes come up on the screen (clear of the keyboard). A page with no free
  // place takes the note there all the same.
  freeSpot( x, y, w, h, room = h ) {
    const want = { x, y: this.freeY( x, y, w, h + 16 ), w, h }, on = ( at ) => !! at && at.x === want.x && at.y === want.y;
    const find = ( h, boxes ) => freePlace( { sheet: this.page.sheet, want: { ...want, h }, ...this.lying( boxes ), least: 1 } );
    const over = ( r ) => r[ 0 ] < x + w && r[ 2 ] > x && r[ 1 ] < want.y + h && r[ 3 ] > want.y;
    if ( ! this.shownBoxes().some( ( b ) => b.el && ! b.el.hidden && over( this.boxRect( b ) ) ) && on( find( h, false ) ) ) return { x, y: want.y };
    const at = find( room, true ) || find( h, true ) || want, v = this.ink.getView(), W = this.area.clientWidth, l = v.ox + at.x * v.scale;
    if ( ! on( at ) ) { this.ink.setView( { scale: v.scale, ox: l < 0 || l + w * v.scale > W ? W / 2 - ( at.x + w / 2 ) * v.scale : v.ox, oy: this.area.clientHeight / 3 - at.y * v.scale } ); this.ink.settleView(); }
    return { x: at.x, y: at.y };
  }
  saveTitle() {
    if ( ! this.titleIn || ! this.stored || this.headless || this.closed ) return;
    const v = this.titleIn.value.replace( /\s+/g, ' ' ).trim().slice( 0, 80 );
    this.titleIn.value = v;
    if ( v === ( this.page.title || '' ) ) return;
    this.page.title = v;
    this.notes.setTitle( this.page.id, v ).then( () => this.o.onChange?.() );
  }
  // 2026-12-16 (his ask: more note tools): a checklist: a text box whose lines start with a tick
  // box ("☐ "); Enter starts the next item (Enter on an empty item ends the list); a tap on a tick
  // box while typing ticks it ("☑ ") or unticks it
  addChecklist() {
    this.closePopup();
    const sheet = this.page.sheet, v = this.ink.getView(), size = TEXT_SIZES[ this.dev.text.size ] || TEXT_SIZES[ 1 ];
    const w = Math.min( 320, sheet.w - 16 );
    const cx = ( this.area.clientWidth / 2 - v.ox ) / v.scale, cy = ( this.area.clientHeight / 3 - v.oy ) / v.scale;
    const x = Math.round( Math.max( 8, Math.min( cx - w / 2, sheet.w - w - 8 ) ) );
    const at = this.freeSpot( x, Math.round( Math.max( 8, Math.min( cy, sheet.h - 80 ) ) ), w, 3 * size, 5 * boxLine( size, this.ruled ) + 2 * BOX_PAD.y );
    const box = { hlc: null, prev: null, ...at, w, text: '', colour: this.darkSheet ? WHITE : 0, size, clash: false, el: null };
    this.makeBox( box );
    this.openEdit( box );
    const e = this.edit;
    if ( e && e.box === box ) { e.ta.value = CHECK_OFF; e.ta.setSelectionRange( 2, 2 ); e.ta.dispatchEvent( new Event( 'input' ) ); }
  }
  checkKeys( e, ev ) {
    const ta = e.ta, v = ta.value, i = ta.selectionStart, j = ta.selectionEnd;
    const ls = v.lastIndexOf( '\n', i - 1 ) + 1;
    const line = v.slice( ls, ( v.indexOf( '\n', i ) + 1 || v.length + 1 ) - 1 );
    if ( ev.type === 'keydown' ) {
      // a checklist, a bulleted or a numbered list (2026-12-17) goes on at Enter
      const m = /^([☐☑] |• |(\d+)\. )/.exec( line );
      if ( ev.key !== 'Enter' || ev.shiftKey || ! m || i !== j ) return;
      ev.preventDefault();
      const next = m[ 2 ] ? ( +m[ 2 ] + 1 ) + '. ' : m[ 1 ][ 0 ] === '•' ? '• ' : CHECK_OFF;
      if ( line.trim().length <= m[ 1 ].trim().length ) { ta.value = v.slice( 0, ls ) + v.slice( ls + line.length ); ta.setSelectionRange( ls, ls ); }   // an empty item ends the list
      else { ta.value = v.slice( 0, i ) + '\n' + next + v.slice( i ); ta.setSelectionRange( i + 1 + next.length, i + 1 + next.length ); }
      ta.dispatchEvent( new Event( 'input' ) );
      return;
    }
    // a tap: on the tick box of a line (the caret just before or after it)
    if ( i !== j || i - ls > 1 || ! /^[☐☑]/.test( line ) ) return;
    const on = line[ 0 ] === '☐';
    ta.value = v.slice( 0, ls ) + ( on ? '☑' : '☐' ) + v.slice( ls + 1 );
    ta.setSelectionRange( ls + 2, ls + 2 );
    ta.dispatchEvent( new Event( 'input' ) );
  }
  get bookmarked() { return ( this.page.tags || [] ).includes( BOOKMARK ); }
  syncStar() {
    if ( ! this.starBtn ) return;
    const on = this.bookmarked;
    this.starBtn.setAttribute( 'aria-pressed', String( on ) );
    this.starBtn.title = t( on ? 'np_bookmarked' : 'np_bookmark' );
    this.starBtn.disabled = ! this.stored || !! this.headless || !! this.o.retired;
    if ( this.titleIn ) this.titleIn.disabled = ! this.stored || !! this.headless || !! this.o.retired;
  }
  toggleBookmark() {
    if ( ! this.stored || this.headless ) return;
    const tags = ( this.page.tags || [] ).filter( ( x ) => x !== BOOKMARK );
    if ( ! this.bookmarked ) tags.push( BOOKMARK );
    this.page.tags = tags;
    this.syncStar();
    this.notes.setTags( this.page.id, tags ).then( () => this.o.onChange?.() );
    notice( () => t( this.bookmarked ? 'np_bookmarked' : 'np_unbookmarked' ), 2500 );
  }
  makeBox( b ) {
    const r = this.boxStored( this.notes.addBox( this.page, { x: b.x, y: b.y, w: b.w, text: '', colour: b.colour, size: b.size, note: b.note ? 1 : undefined, h: b.h, fmt: b.fmt } ) );
    this.adopt( b, r.box );
  }
  openEdit( b ) {
    if ( this.edit ) this.endEdit();
    this.unchoosePic();
    this.closePopup();
    this.cancelShape();
    const ta = el( 'textarea', 'np-box np-box-edit' );
    ta.rows = 1; ta.maxLength = BOX_MAX_TEXT; ta.value = b.text;
    ta.setAttribute( 'aria-label', t( 'text_box' ) );
    ta.placeholder = t( 'text_placeholder' );
    ta.spellcheck = false; ta.setAttribute( 'autocapitalize', 'sentences' ); ta.setAttribute( 'autocorrect', 'off' ); ta.setAttribute( 'enterkeyhint', 'enter' );
    const edit = this.edit = { box: b, start: b.hlc && this.keepsBox( b ) ? b.hlc : null, ta, timer: null, waiting: false };
    this.styleBox( ta, b );
    ta.style.top = ( b.top ?? b.y ) + 'px'; ta.style.width = b.w + 'px';
    this.boxLayer.append( ta );
    edit.grip = this.makeGrip( edit );
    if ( b.el ) b.el.hidden = true;
    ta.addEventListener( 'input', () => {
      if ( this.edit !== edit ) return;
      if ( ! b.hlc && ta.value ) this.makeBox( b );
      edit.waiting = true;
      clearTimeout( edit.timer );
      edit.timer = setTimeout( () => this.saveEdit(), 1000 );
      this.growEdit();
    } );
    ta.addEventListener( 'keydown', ( ev ) => { if ( this.edit === edit ) this.checkKeys( edit, ev ); } );
    ta.addEventListener( 'click', ( ev ) => { if ( this.edit === edit ) this.checkKeys( edit, ev ); } );
    ta.addEventListener( 'blur', () => {
      if ( this.edit !== edit ) return;
      this.saveEdit();
      setTimeout( () => {
        if ( this.edit !== edit ) return;
        if ( performance.now() < this.keepT ) { ta.focus( { preventScroll: true } ); return; } // a size or a colour was tapped
        if ( document.activeElement !== ta && document.hasFocus() ) this.endEdit();
      }, 0 );
    } );
    this.textBar();
    this.growEdit();
    this.viewCloser();
    try { ta.focus(); ta.setSelectionRange( ta.value.length, ta.value.length ); } catch ( e ) { /* the field shows; a tap in it takes the focus */ }
    this.syncTools();
  }
  // a box worth keeping: words in it, or a sticky or pinned note with ink written on it
  keepsBox( b ) {
    if ( b.text && b.text.trim() ) return true;
    if ( b.note && ! b.pic ) return true;   // a sticky note stays until deleted (she may write on it by hand)
    if ( b.pic || ! b.at || ! this.ink || ! this.ink.inkIn ) return false;
    return this.ink.inkIn( this.boxRect( b ) ) > 0;
  }
  growEdit() {
    const e = this.edit;
    if ( ! e ) return;
    e.ta.style.height = 'auto';
    const least = e.dragH != null ? e.dragH : e.box.h || 0;
    e.ta.style.height = Math.max( least, e.ta.scrollHeight + 2 ) + 'px';
    if ( e.box.clash ) this.drawBoxes();
    this.placeGrip();
    this.placeTextBar();
  }
  // brief 12 A: the handles of the box being typed in. 2026-12-17 (his ask: "vertically and diagonally
  // as well"): the right edge sets its width, the bottom edge its height (the least: more words still make
  // it taller), the corner both. Stored once, at the drop (one editBox, as a move stores once); the field
  // keeps the focus and the keyboard. Ink written inside the box is stretched with it.
  makeGrip( edit ) {
    const wrap = el( 'div', 'np-box-grips' );
    wrap.setAttribute( 'aria-hidden', 'true' );
    edit.grips = {};
    for ( const side of [ 'e', 's', 'se' ] ) {
      const g = el( 'div', 'np-box-grip np-grip-' + side );
      g.dataset.side = side;
      g.append( el( 'span', 'np-box-grip-bar' ) );
      this.keepFocus( g );
      edit.grips[ side ] = g;
      wrap.append( g );
      let drag = null;
      const stop = ( ev ) => { ev.stopPropagation(); if ( ev.cancelable ) ev.preventDefault(); };
      g.addEventListener( 'pointerdown', ( ev ) => {
        if ( this.edit !== edit || ev.button > 0 ) return;
        stop( ev );
        this.keepT = performance.now() + 60000;
        const b = edit.box, w0 = edit.ta.offsetWidth || b.w, h0 = edit.ta.offsetHeight || ( b.h || 0 );
        drag = { id: ev.pointerId, x: ev.clientX, y: ev.clientY, w0, h0, w: b.w, h: b.h || 0, s: this.ink.getView().scale || 1, own: this.inkOf( b ),
          from: [ b.lx ?? b.x, b.top ?? b.y, ( b.lx ?? b.x ) + w0, ( b.top ?? b.y ) + h0 ] };
        try { g.setPointerCapture( ev.pointerId ); } catch ( err ) { /* the moves still come while over the handle */ }
        g.classList.add( 'on' );
      } );
      g.addEventListener( 'pointermove', ( ev ) => {
        if ( ! drag || ev.pointerId !== drag.id ) return;
        stop( ev );
        const b = edit.box, top = b.top ?? b.y;
        if ( side !== 's' ) {
          const most = Math.max( BOX_GRIP_MIN, Math.floor( this.page.sheet.w - ( b.lx ?? b.x ) ) );
          drag.w = Math.round( Math.max( BOX_GRIP_MIN, Math.min( most, drag.w0 + ( ev.clientX - drag.x ) / drag.s ) ) );
          edit.ta.style.width = drag.w + 'px';
        }
        if ( side !== 'e' ) {
          const most = Math.max( BOX_GRIP_MIN / 2, Math.floor( this.page.sheet.h - top ) );
          drag.h = Math.round( Math.max( 2 * BOX_PAD.y + b.size, Math.min( most, drag.h0 + ( ev.clientY - drag.y ) / drag.s ) ) );
          edit.dragH = drag.h;
        }
        this.growEdit();
      } );
      const end = ( ev ) => {
        if ( ! drag || ev.pointerId !== drag.id ) return;
        stop( ev );
        const d = drag;
        drag = null;
        edit.dragH = null;
        g.classList.remove( 'on' );
        this.keepT = performance.now() + 600;
        if ( this.edit !== edit ) return;
        const b = edit.box, f = {};
        if ( side !== 's' && d.w !== b.w ) f.w = d.w;
        if ( side !== 'e' && d.h !== ( b.h || 0 ) ) f.h = d.h;
        if ( f.w || f.h ) this.changeEdit( f );
        edit.ta.style.width = edit.box.w + 'px';
        this.growEdit();
        // the ink inside the box: stretched to its new size
        const to = [ d.from[ 0 ], d.from[ 1 ], d.from[ 0 ] + edit.ta.offsetWidth, d.from[ 1 ] + edit.ta.offsetHeight ];
        if ( ( f.w || f.h ) && this.ink.reshape ) this.ink.reshape( d.from, to, null, d.own );
        try { edit.ta.focus( { preventScroll: true } ); } catch ( err ) { /* stays */ }
      };
      g.addEventListener( 'pointerup', end );
      g.addEventListener( 'pointercancel', end );
    }
    // 2026-12-17 (his ask): a trash can on the box itself, as a picture has (no reach up to the bar)
    const del = button( 'np-pic-del np-box-del', t( 'sel_delete' ) );
    del.id = 'np-box-del';
    del.append( icon( 'trash', 18 ) );
    this.keepFocus( del );
    let dn = null;
    del.addEventListener( 'pointerdown', ( ev ) => { ev.stopPropagation(); if ( ev.cancelable ) ev.preventDefault(); dn = ev.pointerId; this.keepT = performance.now() + 2000; } );
    del.addEventListener( 'pointerup', ( ev ) => { ev.stopPropagation(); if ( dn !== ev.pointerId ) return; dn = null; if ( this.edit === edit ) this.deleteEdit(); } );
    del.addEventListener( 'click', ( ev ) => { ev.stopPropagation(); if ( ev.detail === 0 && this.edit === edit ) this.deleteEdit(); } );
    wrap.append( del );
    edit.del = del;
    this.topLayer.append( wrap );
    return wrap;
  }
  placeGrip() {
    const e = this.edit;
    if ( ! e || ! e.grip || ! e.grips ) return;
    // at least 44 screen px to touch, however small the page is shown
    const s = this.ink.getView().scale || 1, gw = Math.max( 22, 44 / s ), b = e.box;
    const x = b.lx ?? b.x, r = [ x, b.top ?? b.y, x + e.ta.offsetWidth, ( b.top ?? b.y ) + e.ta.offsetHeight ];
    const w = r[ 2 ] - r[ 0 ], h = r[ 3 ] - r[ 1 ];
    const eh = Math.max( gw, h - gw ), sw = Math.max( gw, w - gw );
    const put = ( g, l, tp, ww, hh ) => Object.assign( g.style, { left: l + 'px', top: tp + 'px', width: ww + 'px', height: hh + 'px' } );
    put( e.grips.e, r[ 2 ] - gw / 2, ( r[ 1 ] + r[ 3 ] ) / 2 - eh / 2 - ( h > 2 * gw ? gw / 4 : 0 ), gw, eh );
    put( e.grips.s, ( r[ 0 ] + r[ 2 ] ) / 2 - sw / 2 - ( w > 2 * gw ? gw / 4 : 0 ), r[ 3 ] - gw / 2, sw, gw );
    put( e.grips.se, r[ 2 ] - gw / 2, r[ 3 ] - gw / 2, gw, gw );
    if ( e.del ) put( e.del, r[ 2 ] - gw / 2, r[ 1 ] - gw - 4 / s, gw, gw );
  }
  // the text she has typed goes to the store (a new version of the box)
  saveEdit() {
    const e = this.edit;
    if ( ! e ) return;
    clearTimeout( e.timer );
    e.timer = null;
    e.waiting = false;
    const b = e.box, text = e.ta.value;
    if ( ! b.hlc ) { if ( ! text ) return; this.makeBox( b ); }
    if ( text.normalize( 'NFC' ) === b.text ) return;
    this.adopt( b, this.boxStored( this.notes.editBox( this.page, b.hlc, { text } ) ).box );
  }
  // a size or a colour for the box being typed in
  changeEdit( fields ) {
    const e = this.edit;
    if ( ! e ) return;
    const b = e.box;
    // on ruled paper a new size keeps the text on its rule
    if ( fields.size && this.ruled ) fields = { ...fields, y: Math.max( 0, Math.round( ( b.y + boxBase( b.size, boxLine( b.size, true ) ) - boxBase( fields.size, boxLine( fields.size, true ) ) ) * 4 ) / 4 ) };
    if ( b.hlc ) { clearTimeout( e.timer ); e.timer = null; e.waiting = false; this.adopt( b, this.boxStored( this.notes.editBox( this.page, b.hlc, { text: e.ta.value, ...fields } ) ).box ); }
    else Object.assign( b, fields );
    this.styleBox( e.ta, b );
    b.top = b.y;
    e.ta.style.top = b.y + 'px';
    this.growEdit();
    if ( b.clash ) this.drawBoxes();
    this.viewCloser();
  }
  endEdit() {
    const e = this.edit;
    if ( ! e ) return;
    this.saveEdit();
    const b = e.box, had = document.activeElement === e.ta, keep = this.keepsBox( b );
    this.edit = null;
    e.ta.remove();
    if ( e.grip ) e.grip.remove();
    if ( b.hlc && ! keep ) {
      // nothing in it: the box goes (one that had text before: a step that undo takes back)
      this.boxStored( this.notes.deleteBox( this.page, b.hlc ) );
      this.boxes.delete( b.hlc );
      if ( b.el ) b.el.remove();
      if ( e.start ) this.ink.boxAction( { on: [], off: [ e.start ] } );
    } else if ( b.hlc && b.hlc !== e.start ) this.ink.boxAction( { on: [ b.hlc ], off: e.start ? [ e.start ] : [] } );
    this.drawBoxes();
    this.viewBack( e );
    if ( had && ! this.closed ) this.root.focus( { preventScroll: true } );
    // Safari moves the window up for the keyboard: back to its place
    try { if ( window.scrollY || window.scrollX ) window.scrollTo( 0, 0 ); } catch ( err ) { /* stays */ }
    if ( ! this.closed ) this.syncTools();
  }
  // a page shown small (the laptop, the iPad on its side): the view comes closer while she types,
  // about the box, and goes back when she is done (unless she moved it herself meanwhile)
  viewCloser() {
    const e = this.edit;
    if ( ! e || e.view ) return;
    const v = this.ink.getView(), size = e.box.size;
    if ( size * v.scale >= TEXT_SMALL ) return;
    const k = Math.min( v.max, TEXT_READ / size ) / v.scale;
    if ( k < 1.05 ) return;
    const r = e.ta.getBoundingClientRect(), h = this.area.getBoundingClientRect();
    this.ink.zoomAt( k, r.left - h.left + 12, r.top - h.top + r.height / 2 );
    this.ink.settleView();
    const z = this.ink.getView();
    e.view = { back: v, at: [ z.scale, z.ox, z.oy ] };
    requestAnimationFrame( () => requestAnimationFrame( () => this.placeTextBar() ) );
  }
  viewBack( e ) {
    if ( ! e.view || this.closed ) return;
    const z = this.ink.getView(), a = e.view.at;
    if ( Math.abs( z.scale - a[ 0 ] ) < 1e-6 && Math.abs( z.ox - a[ 1 ] ) < 0.5 && Math.abs( z.oy - a[ 2 ] ) < 0.5 ) this.ink.setView( e.view.back );
  }
  deleteEdit() {
    const e = this.edit;
    if ( ! e ) return;
    this.saveEdit();
    this.edit = null;
    const b = e.box;
    e.ta.remove();
    if ( e.grip ) e.grip.remove();
    if ( b.el ) b.el.remove();
    if ( b.hlc ) {
      this.boxStored( this.notes.deleteBox( this.page, b.hlc ) );
      this.boxes.delete( b.hlc );
      const off = b.text.trim() ? b.hlc : e.start;
      if ( off ) {
        const act = { on: [], off: [ off ] };
        this.ink.boxAction( act );
        notice( () => t( 'text_deleted' ), 6000, { label: () => t( 'undo' ), fn: () => {
          notice( '', 1 );
          const done = this.ink.hist.done;
          if ( ! this.closed && done.length && done[ done.length - 1 ].box === act ) { this.ink.undo(); this.syncTools(); }
        } } );
      }
    }
    this.drawBoxes();
    this.viewBack( e );
    this.root.focus( { preventScroll: true } );
    try { if ( window.scrollY || window.scrollX ) window.scrollTo( 0, 0 ); } catch ( err ) { /* stays */ }
    this.syncTools();
  }
  // the three sizes (in the tool's strip, and in the small bar over the box being typed in)
  sizeGroup( id ) {
    const g = el( 'div', 'np-strip-group np-sizes' );
    g.id = id;
    g.setAttribute( 'role', 'group' );
    g.setAttribute( 'aria-label', t( 'text_size' ) );
    TEXT_SIZES.forEach( ( px, i ) => {
      const b = button( 'np-choice', t( TEXT_KEYS[ i ] ) );
      b.dataset.size = String( i );
      const a = el( 'span', 'np-size-a', 'A' );
      a.style.fontSize = [ 14, 18, 23 ][ i ] + 'px';
      b.append( a );
      b.addEventListener( 'click', () => this.setTextSize( i ) );
      g.append( b );
    } );
    this.syncSizes( g );
    return g;
  }
  syncSizes( host ) {
    const i = this.edit ? TEXT_SIZES.indexOf( this.edit.box.size ) : this.dev.text.size;
    for ( const b of ( host || this.root ).querySelectorAll( '[data-size]' ) ) b.setAttribute( 'aria-pressed', String( Number( b.dataset.size ) === i ) );
  }
  setTextSize( i ) {
    this.dev.text.size = i;
    this.saveDevice();
    if ( this.edit && this.edit.box.size !== TEXT_SIZES[ i ] ) this.changeEdit( { size: TEXT_SIZES[ i ] } );
    this.syncSizes();
  }
  setTextColour( c ) {
    this.useColour( c );
    this.ink.setTool( { colour: c } );
    this.saveDevice();
    if ( this.edit && this.edit.box.colour !== c ) this.changeEdit( { colour: c } );
    this.syncTools();
  }
  // 2026-12-17 (his ask: "allow the text to be italicized, bold, stricken out, and all of that"): the
  // box's style (bold, italic, underline, struck through: the whole box) and its lines as a list
  formatGroup() {
    const g = el( 'div', 'np-fmt' );
    g.id = 'np-fmt';
    g.setAttribute( 'role', 'group' );
    g.setAttribute( 'aria-label', t( 'fmt_label' ) );
    const e = this.edit, f = e ? e.box.fmt | 0 : 0;
    for ( const [ bit, key, txt, css ] of [ [ 1, 'fmt_bold', 'B', 'font-weight:800' ], [ 2, 'fmt_italic', 'I', 'font-style:italic;font-family:Georgia,serif' ], [ 4, 'fmt_underline', 'U', 'text-decoration:underline' ], [ 8, 'fmt_strike', 'S', 'text-decoration:line-through' ] ] ) {
      const b = button( 'np-fmt-btn', t( key ) );
      b.dataset.fmt = String( bit );
      b.setAttribute( 'aria-pressed', String( !! ( f & bit ) ) );
      const s = el( 'span', 'np-fmt-letter', txt );
      s.style.cssText = css;
      b.append( s );
      b.addEventListener( 'click', () => {
        const ed = this.edit;
        if ( ! ed ) return;
        const nf = ( ed.box.fmt | 0 ) ^ bit;
        this.changeEdit( { fmt: nf || undefined } );
        ed.box.fmt = nf || undefined;
        b.setAttribute( 'aria-pressed', String( !! ( nf & bit ) ) );
      } );
      g.append( b );
    }
    for ( const [ kind, key, ico ] of [ [ 'bullet', 'fmt_bullets', 'bullets' ], [ 'number', 'fmt_numbers', 'numbers' ] ] ) {
      const b = button( 'np-fmt-btn', t( key ) );
      b.dataset.list = kind;
      b.append( icon( ico, 20 ) );
      b.addEventListener( 'click', () => this.listLines( kind ) );
      g.append( b );
    }
    return g;
  }
  // the lines the caret or the selection is on become list items (or stop being them)
  listLines( kind ) {
    const e = this.edit;
    if ( ! e ) return;
    const ta = e.ta, v = ta.value, i = ta.selectionStart, j = ta.selectionEnd;
    const a = v.lastIndexOf( '\n', i - 1 ) + 1, z0 = v.indexOf( '\n', j ), z = z0 < 0 ? v.length : z0;
    const lines = v.slice( a, z ).split( '\n' );
    const re = kind === 'bullet' ? /^• / : /^\d+\. /;
    const off = lines.every( ( l ) => re.test( l ) );
    const strip = ( l ) => l.replace( /^(• |\d+\. |[☐☑] )/, '' );
    const out = lines.map( ( l, k ) => off ? strip( l ) : ( kind === 'bullet' ? '• ' : ( k + 1 ) + '. ' ) + strip( l ) ).join( '\n' );
    ta.value = v.slice( 0, a ) + out + v.slice( z );
    ta.setSelectionRange( a + out.length, a + out.length );
    ta.focus( { preventScroll: true } );
    ta.dispatchEvent( new Event( 'input' ) );
  }
  // the text's colours (the pen's), in the text row: 2026-12-17 (his ask) the row is the text's only
  // toolbar; a second tap on the text tool no longer opens a floating strip as well
  textColours() {
    const g = el( 'div', 'np-strip-group' );
    g.id = 'np-text-colours';
    g.setAttribute( 'role', 'group' );
    g.setAttribute( 'aria-label', t( 'tool_colour' ) );
    const now = this.edit ? PALETTE.pen.colours.indexOf( this.edit.box.colour ) : this.dev.pen.colour;
    PALETTE.pen.colours.forEach( ( value, i ) => {
      const b = button( 'np-choice', t( PEN_KEYS.colours[ i ] ) );
      b.setAttribute( 'aria-pressed', String( now === i ) );
      const d = el( 'span', 'np-dot' );
      d.style.background = value;
      b.append( d );
      b.addEventListener( 'click', () => {
        for ( const [ j, x ] of [ ...g.children ].entries() ) x.setAttribute( 'aria-pressed', String( j === i ) );
        this.setTextColour( i );
      } );
      g.append( b );
    } );
    return g;
  }
  textBar() {
    const row = this.textRow;
    if ( ! row ) return;
    const e = this.edit, on = !! e || ( this.ink && this.ink.tool === 'text' && ! this.label );
    const key = on ? ( e ? 'e:' + ( e.box.note ? 'n' : '' ) : 't' ) : '';
    row.hidden = ! on;
    this.root.classList.toggle( 'np-text-row-on', on );
    if ( key === this.textKey && e === this.textEdit ) { if ( on ) this.syncSizes( row ); return; }
    this.textKey = key; this.textEdit = e;
    row.replaceChildren();
    if ( ! on ) return;
    row.append( el( 'span', 'np-text-row-name', t( 'tool_text' ) ), this.sizeGroup( 'np-text-sizes' ), el( 'span', 'np-sep' ), this.textColours() );
    // a sticky note: its paper's colour (five)
    if ( e && e.box.note ) {
      const g = el( 'div', 'np-papers' );
      g.id = 'np-papers';
      g.setAttribute( 'role', 'group' );
      g.setAttribute( 'aria-label', t( 'sticky_colour' ) );
      for ( let k = 1; k < STICKY.length; k ++ ) {
        const b = button( 'np-paper', t( STICKY_KEYS[ k ] ) );
        b.dataset.note = String( k );
        b.style.background = STICKY[ k ];
        b.setAttribute( 'aria-pressed', String( e.box.note === k ) );
        b.addEventListener( 'click', () => {
          const ed = this.edit;
          if ( ! ed || ! ed.box.note || ed.box.note === k ) return;
          this.changeEdit( { note: k } );
          for ( const x of g.children ) x.setAttribute( 'aria-pressed', String( x.dataset.note === String( k ) ) );
        } );
        g.append( b );
      }
      row.append( el( 'span', 'np-sep' ), g );
    }
    if ( e && ! e.box.at ) row.append( el( 'span', 'np-sep' ), this.formatGroup() );
    if ( e ) {
      const del = button( 'np-sel-btn danger' );
      del.id = 'np-text-del';
      del.append( icon( 'trash', 18 ), el( 'span', null, t( 'sel_delete' ) ) );
      del.addEventListener( 'click', () => this.deleteEdit() );
      row.append( el( 'span', 'np-sep' ), del );
    }
  }
  // a tap on these keeps the typing open (the field keeps the focus and the keyboard)
  keepFocus( box ) {
    box.addEventListener( 'mousedown', ( e ) => { if ( this.edit ) e.preventDefault(); } );
    box.addEventListener( 'pointerdown', () => { if ( this.edit ) this.keepT = performance.now() + 600; } );
  }
  placeTextBar() { /* the text row is part of the bar (2026-12-17) */ }
  // ink.js asks: the boxes follow a drag (the lasso's or the text tool's) ...
  onBoxDrag( list, dx, dy, out ) {
    // over the page before or after: that page (or the end of the part: a new page) shows it will take it
    const bk = this.book;
    if ( bk ) {
      for ( const d of [ 'prev', 'next' ] ) {
        const on = out === d;
        bk.leaf[ d ]?.el.classList.toggle( 'nb-drop', on );
        bk.band[ d ]?.classList.toggle( 'nb-drop', on );
      }
      if ( out === 'next' && ! this.sameNext() && ! bk.dropHint ) bk.dropHint = notice( () => t( 'np_drop_new' ), 2500 ) || true;
      if ( ! out ) bk.dropHint = null;
    }
    // over another page the box is drawn above the pages (a copy, at the same place on the screen)
    const one = list.length === 1 ? this.boxes.get( list[ 0 ].id ) : null;
    if ( out && one && one.el ) {
      if ( ! this.ghost || this.ghost.box !== one ) {
        this.ghost?.el.remove();
        const g = one.el.cloneNode( true );
        g.classList.add( 'np-ghost' );
        g.classList.remove( 'chosen' );
        this.area.append( g );
        this.ghost = { box: one, el: g };
      }
      const v = this.ink.getView(), g = this.ghost.el;
      g.style.left = '0px'; g.style.top = '0px';
      g.style.transformOrigin = '0 0';
      g.style.transform = 'translate(' + ( v.ox + ( one.x + dx ) * v.scale ) + 'px,' + ( v.oy + ( one.y + dy ) * v.scale ) + 'px) scale(' + v.scale + ')';
      one.el.style.visibility = 'hidden';
      if ( this.picSel && this.picSel.box === one ) this.picSel.layer.style.visibility = 'hidden';
    } else if ( this.ghost ) {
      this.ghost.box.el && ( this.ghost.box.el.style.visibility = '' );
      if ( this.picSel ) this.picSel.layer.style.visibility = '';
      this.ghost.el.remove();
      this.ghost = null;
    }
    for ( const h of list ) {
      const b = this.boxes.get( h.id );
      if ( b && b.el ) b.el.style.transform = dx || dy ? 'translate(' + dx + 'px,' + dy + 'px)' : '';
      if ( b && this.picSel && this.picSel.box === b ) this.picSel.layer.style.transform = dx || dy ? 'translate(' + dx + 'px,' + dy + 'px)' : '';
    }
  }
  // 2026-12-17 (his ask): a picture, a sticky note or a text box can be carried to another page of the
  // same part (or group): the page before or after it in the book; past the part's last page, a new
  // blank page of the part is made for it. Never into another part or region.
  sameDir( d ) { const tg = this.book && this.book.on && this.book.go && this.book.go[ d ]; return !! ( tg && tg.kind === 'page' && tg.part === this.part.id ); }
  sameNext() { return this.sameDir( 'next' ); }
  boxOut() {
    if ( ! this.book || ! this.book.on || ! this.stored || this.label || this.o.retired ) return null;
    return { prev: this.sameDir( 'prev' ), next: true };
  }
  async onBoxOut( h, dx, dy, dir, carry ) {
    const b = this.boxes.get( h.id ), bk = this.book;
    const back = () => { this.onBoxDrag( [ h ], 0, 0, null ); if ( carry ) carry.done( false ); };
    if ( ! b || ! bk || this.closed || this.going ) { back(); return; }
    const v = this.ink.getView(), H = this.page.sheet.h;
    const L = this.sameDir( dir ) ? bk.leaf[ dir ] : null;
    if ( dir === 'prev' && ! L ) { back(); return; }
    let target = null, sheet = null;
    if ( L ) {
      target = this.notes.list().pages.find( ( p ) => p.id === L.tg.page && ! p.deleted ) || null;
      sheet = L.sheet || target?.sheet || null;
    }
    const bh = b.pic ? b.w * b.pic.ar : ( b.hh || 3 * b.size );
    let y;
    if ( L && sheet ) {
      // where it lies on that page, as she sees it there
      const k = v.scale / ( L.s || v.scale );
      const top = dir === 'next' ? H + L.join / v.scale : - ( L.join + L.h ) / v.scale;
      y = ( b.y + dy - top ) * k;
      y = Math.max( 0, Math.min( sheet.h - bh, y ) );
    } else y = 24;
    if ( ! target && dir === 'next' ) {
      // the part's last page: a new blank page right after this one (ruled as this one is)
      const notes = this.notes, kind = this.page.bg && ( this.page.bg.kind === 'lined' || this.page.bg.kind === 'grid' ) ? this.page.bg.kind : 'plain';
      const id = 'page:' + notes.dev + '-' + Math.floor( Date.now() ) + '-' + Math.random().toString( 36 ).slice( 2, 8 ).padEnd( 6, '0' );
      target = { id, part: this.page.part, sec: this.page.sec, name: { ...this.page.name }, tags: [], created: notes.stamp(), bg: { kind }, sheet: { ...BLANK_SHEET } };
      const order = this.nextOrder();
      if ( typeof order === 'number' ) target.order = order;
      sheet = target.sheet;
      try { await notes.writeMarks( target, [] ); } catch ( e ) { back(); notice( () => t( 'np_drop_failed' ), 3500 ); return; }
    }
    if ( ! target || this.closed ) { back(); return; }
    const x = Math.max( 0, Math.min( ( sheet ? sheet.w : this.page.sheet.w ) - b.w, b.x + dx ) );
    const fields = { x, y: Math.round( y * 4 ) / 4, w: b.w, text: b.text, colour: b.colour, size: b.size };
    if ( b.note ) fields.note = b.note;
    if ( b.at ) fields.at = b.at;
    if ( b.h ) fields.h = b.h;
    if ( b.fmt ) fields.fmt = b.fmt;
    // the box stays where she let go while it is written on the other page (its picture first)
    if ( b.pic ) {
      let rec = null, r = null;
      try { rec = await this.notes.readBlob( b.pic.id ); } catch ( e ) { rec = null; }
      if ( rec && rec.jpeg instanceof Uint8Array ) { try { r = await this.notes.writePic( target, { jpeg: rec.jpeg, w: rec.w, h: rec.h, view: rec.view } ); } catch ( e ) { r = null; } }
      if ( ! r || ! r.stored ) { back(); notice( () => t( r && r.space ? 'notes_space_low' : 'np_drop_failed' ), 3500 ); return; }
      fields.pic = { id: r.id, ar: b.pic.ar };
    }
    const added = this.notes.addBox( target, fields );
    if ( ! added || ! added.box ) { back(); notice( () => t( 'np_drop_failed' ), 3500 ); return; }
    // the ink written on it goes along (where it lay on the box)
    if ( carry ) {
      const ox = fields.x - b.x, oy = fields.y - ( b.top ?? b.y );
      for ( const st of carry.strokes ) {
        const s = { ...st, hlc: this.notes.stamp(), points: st.points.map( ( p ) => ( { x: Math.round( ( p.x + ox ) * 4 ) / 4, y: Math.round( ( p.y + oy ) * 4 ) / 4, p: p.p, t: p.t } ) ) };
        try { this.notes.writeStroke( target, toStore( s ) ); } catch ( e ) { /* the box goes without that stroke */ }
      }
    }
    // then it leaves this page (no undo step here: it lives on the other page now)
    if ( this.picSel && this.picSel.box === b ) this.unchoosePic();
    this.boxStored( this.notes.deleteBox( this.page, b.hlc ) );
    this.boxes.delete( b.hlc );
    if ( b.el ) b.el.remove();
    if ( carry ) carry.done( true );
    this.onBoxDrag( [], 0, 0, null );
    this.drawBoxes();
    this.ink.fullRedraw?.();
    forgetLeaf( target.id );
    this.o.onChange?.();
    notice( () => t( 'np_drop_done' ), 2200 );
    // the page that took it opens (as a turn of the book): she sees it there and goes on
    if ( ! L ) {
      bk.refresh();
      for ( let i = 0; i < 40 && ! this.closed; i++ ) {
        await new Promise( ( r ) => setTimeout( r, 50 ) );
        const N = bk.leaf.next;
        if ( N && N.ready && N.tg.page === target.id ) break;
      }
    }
    if ( ! this.closed && bk.leaf[ dir ] && bk.leaf[ dir ].tg.page === target.id ) {
      const ok = await bk.turn( dir ), np = ok && openPage();
      // a new page: its top (where the box went) comes into view
      if ( np && ! L && np.ink ) { const v = np.ink.getView(); np.ink.setView( { scale: v.scale, ox: v.ox, oy: 0 } ); }
    }
    else if ( ! this.closed ) { if ( bk.leaf[ dir ] ) bk.dropLeaf( dir ); bk.refresh(); }
  }
  // ... and are changed with the chosen strokes. Answers { boxes: the boxes now chosen, act: the undo step } or null.
  onBoxOp( op, list, a, b ) {
    if ( this.edit ) this.endEdit();
    const mine = ( op === 'clear' ? this.shownBoxes() : ( list || [] ).map( ( h ) => this.boxes.get( h.id ) ) ).filter( Boolean );
    if ( ! mine.length ) return null;
    const notes = this.notes, page = this.page, on = [], off = [], now = [];
    if ( op === 'move' || op === 'drag' ) {
      for ( const x of mine ) {
        let ny = x.y + b;
        const lh = boxLine( x.size, this.ruled );
        if ( op === 'drag' && this.ruled && lh === INK.RULE_STEP && ! x.pic ) {
          // moved alone on ruled paper: its lines sit on the rules again
          const base = ny + BOX_PAD.y + boxBase( x.size, lh ) + BOX_BASE;
          ny += INK.RULE_TOP + Math.max( 0, Math.round( ( base - INK.RULE_TOP ) / INK.RULE_STEP ) ) * INK.RULE_STEP - base;
        }
        off.push( x.hlc );
        this.adopt( x, this.boxStored( notes.moveBox( page, x.hlc, Math.max( 0, x.x + a ), Math.max( 0, Math.round( ny * 4 ) / 4 ) ) ).box );
        on.push( x.hlc ); now.push( x );
      }
    } else if ( op === 'recolour' ) {
      for ( const x of mine ) {
        if ( x.colour !== a && ! x.pic ) { off.push( x.hlc ); this.adopt( x, this.boxStored( notes.editBox( page, x.hlc, { colour: a } ) ).box ); on.push( x.hlc ); }
        now.push( x );
      }
      if ( ! on.length ) return null;
    } else if ( op === 'duplicate' ) {
      for ( const x of mine ) {
        const r = this.boxStored( notes.addBox( page, { x: Math.max( 0, x.x + a ), y: Math.max( 0, x.y + b ), w: x.w, text: x.text, colour: x.colour, size: x.size, pic: x.pic, note: x.note, h: x.h, fmt: x.fmt } ) );
        const copy = this.adopt( { hlc: null, clash: false, el: null }, r.box );
        on.push( copy.hlc ); now.push( copy );
      }
    } else if ( op === 'delete' || op === 'clear' ) {
      for ( const x of mine ) { this.boxStored( notes.deleteBox( page, x.hlc ) ); this.boxes.delete( x.hlc ); if ( x.el ) x.el.remove(); off.push( x.hlc ); }
    } else return null;
    this.drawBoxes();
    return { boxes: now.map( ( x ) => ( { id: x.hlc, b: this.boxRect( x ) } ) ), act: { on, off } };
  }
  // ---- pictures (brief 12 item 9) ----
  // "Hình phần này" (Thêm) puts the page's part on the page, as the 3D view shows it now. A picture is a
  // box with pic: { id, ar }: the text tool and the lasso move it, a tap with the text tool chooses it
  // (a handle at its corner makes it larger or smaller, a button deletes it), undo takes each step back,
  // "restore erased" brings a deleted one back. At most PIC_PER_PAGE on a page.
  picCount() { let n = 0; for ( const b of this.boxes.values() ) if ( b.pic ) n ++; return n; }
  canAddPic() {
    const v = this.app.viewer;
    return ! this.offModel && ! this.label && ! this.headless && !! v && !! v.parts && this.partIds.some( ( id ) => v.parts.has( id ) ) && canTakeStill( this.app );
  }
  // 2026-12-15 (his ask "In notes allow users to take pictures"): besides the part, the whole 3D view as
  // she has it posed (kind 'view'), and a photo from the camera or the photo library (addPhoto)
  canAddView() {
    return ! this.offModel && ! this.label && ! this.headless && canTakeStill( this.app );
  }
  canAddPhoto() {
    return ! this.o.retired && ! this.label && ! this.headless;
  }
  async addPicture( kind = 'part', given = null, wide = false ) {
    this.closePopup();
    if ( this.edit ) this.endEdit();
    this.cancelShape();
    if ( this.picCount() >= PIC_PER_PAGE ) { this.tellNoPlace( 'np_pic_max' ); return false; }
    let shot = given;
    if ( ! shot ) {
      try { shot = kind === 'view' ? viewPicture( this.app, this.viewSize ) : partPicture( this.app, this.page.part, this.viewSize ); } catch ( e ) { shot = null; }
      // 2026-12-15: how it was drawn, so its view can be changed on the page later (pic_view.js)
      if ( shot ) { try { shot.view = picMeta( this.app, kind === 'view' ? 'view' : 'part', this.page.part, shot ); } catch ( e ) { shot.view = null; } }
    }
    if ( ! shot ) { notice( () => t( 'np_pic_failed' ), 3500 ); return false; }
    if ( this.picBusy ) return false;
    // (a photo just taken is made as small as the room asks: it may be nowhere else)
    const ar = Math.round( shot.h / shot.w * 1e4 ) / 1e4, least = kind === 'photo' ? PIC_MIN_W / 2 : 0, place = wide ? null : this.picPlace( ar, least );
    if ( ! wide && ! place ) { this.tellNoPlace( 'np_pic_no_room' ); return false; }
    this.picBusy = true;
    let r;
    try { r = await this.notes.writePic( this.page, shot ); } finally { this.picBusy = false; }
    if ( this.closed ) return false;
    if ( ! r || ! r.stored ) { notice( () => t( r && r.space ? 'notes_space_low' : 'np_pic_failed' ), 4000 ); this.syncLines(); return false; }
    // a 3D page's own picture: page-wide at the top (two thirds of the page at most); any other: where the page is
    // free (looked at again: more may have been written while it was stored)
    const sheet = this.page.sheet, W = wide ? Math.round( Math.min( sheet.w - 48, sheet.h * 0.66 / ar ) ) : 0;
    const { x, y, w, moved } = wide ? { x: Math.round( ( sheet.w - W ) / 2 ), y: 24, w: W } : this.picPlace( ar, least ) || place;
    this.picViews.set( r.id, okPicView( shot.view ) ? shot.view : null );
    const res = this.boxStored( this.notes.addBox( this.page, { x, y, w, text: '', colour: 0, size: 16, pic: { id: r.id, ar } } ) );
    if ( ! res.box || ! res.box.pic ) return false;
    const b = this.adopt( { hlc: null, clash: false, el: null }, res.box );
    this.drawBoxes();
    this.ink.boxAction( { on: [ b.hlc ], off: [] } );
    // the text tool, so a drag moves it at once; the picture is chosen (its handle and Delete)
    // 2026-12-18 (sweep: after a snapshot the pen stayed switched to text): the tool she had comes back once
    // the picture is let go (kept only for this page, not saved as her tool)
    if ( this.ink.tool !== 'text' ) { this.toolBack = this.ink.tool; this.ink.setTool( { tool: 'text' } ); }
    this.choosePic( b );
    this.syncTools();
    if ( moved ) this.showPic( b );
    return true;
  }
  // 2026-12-22 (a new picture landed on top of what was written there): where a new picture goes, by its shape
  // (ar: height over width). Its usual place is the middle of what shows; when something lies there, the free
  // place nearest to it, smaller where room is tight (js/page_room.js). Nothing on the page moves for it.
  // least: the narrowest it may get (half its usual width when not given). Answers { x, y, w, moved }, or null.
  picPlace( ar, least = 0 ) {
    const sheet = this.page.sheet, v = this.ink.getView(), s = v.scale || 1, mid = ( a, b, most ) => Math.max( 0, Math.min( most, a - b / 2 ) );
    // about half the page's width, never more than 60 % of its height (a long bone stands narrow)
    const w = Math.round( Math.max( PIC_MIN_W, Math.min( 360, sheet.w * 0.5, sheet.h * 0.6 / ar ) ) ), h = w * ar;
    const want = { x: Math.round( mid( ( this.area.clientWidth / 2 - ( v.ox || 0 ) ) / s, w, sheet.w - w ) ), y: Math.round( mid( ( this.area.clientHeight / 2 - ( v.oy || 0 ) ) / s, h, sheet.h - h ) * 4 ) / 4, w, h };
    // around it: its trash over the corner and "Đổi góc nhìn" under it (placePicSel)
    const at = freePlace( { sheet, want, ...this.lying(), least: ( least || Math.max( PIC_MIN_W, w / 2 ) ) / w, around: { t: 24 / s, r: 24 / s, b: 54 / s, l: 0 } } );
    return at && { ...at, moved: at.x !== want.x || at.y !== want.y || at.w !== want.w };
  }
  // what lies on the page, for freePlace: the strokes, and what fills its whole box (boxes false: no boxes)
  lying( boxes = true ) {
    const ink = this.ink.recs.filter( ( r ) => ! r.erased ), solid = ink.filter( ( r ) => r.tape ).map( ( r ) => [ r.x0, r.y0, r.x1, r.y1 ] );
    if ( boxes ) for ( const b of this.boxes.values() ) if ( b.el && ( ! b.el.hidden || ( this.edit && this.edit.box === b ) ) ) solid.push( this.boxRect( b ) );
    if ( this.label ) solid.push( ...this.printed() );
    return { ink: ink.filter( ( r ) => ! r.tape ), solid };
  }
  // what a label page has printed on it: the title, the figures with their tags, names and small bearings, the lines
  printed() {
    const L = this.label, W = this.page.sheet.w, out = [ [ 40, 50, W - 40, 110 ] ];
    for ( const f of L.figs || [ L ] ) {
      out.push( [ f.pic.x - TAG_GUTTER, f.pic.y - FIG_CAP, f.pic.x + f.pic.w + TAG_GUTTER, f.pic.y + f.pic.h ] );
      if ( f.inset ) out.push( [ f.inset.x, f.inset.y, f.inset.x + f.inset.s, f.inset.y + f.inset.s ] );
    }
    for ( const r of L.rows ) out.push( [ r.x, r.y, r.x + r.w, r.y + 50 ] );
    return out;
  }
  // why the page takes no new picture of this shape (one of the page's words), or null
  noPlace( ar, least ) { return this.picCount() >= PIC_PER_PAGE ? 'np_pic_max' : this.picPlace( ar, least ) ? null : 'np_pic_no_room'; }
  // ... told, with the way on: a new page, by the bar's own button and its choice of paper
  tellNoPlace( key ) {
    const drawn = this.keptHere().length > 0;
    notice( () => { const why = fill( t( key ), { n: PIC_PER_PAGE } ); return drawn ? why.replace( /\.?$/, '. ' ) + t( 'np_drawn_kept' ) : why; }, 9000, { label: () => t( 'np_new' ), cls: 'np-to-new', fn: () => { notice( '', 1 ); if ( ! this.closed ) this.newPage(); } } );
  }
  // a new picture that went elsewhere than the middle of what shows: the page slides until all of it shows
  showPic( b ) {
    const v = this.ink.getView(), s = v.scale || 1, m = 16;
    const off = ( at, long, room ) => ( at < m || long > room - 2 * m ? m - at : Math.min( 0, room - m - long - at ) );
    const dx = off( v.ox + b.x * s, b.w * s, this.area.clientWidth ), dy = off( v.oy + ( b.top ?? b.y ) * s, b.w * b.pic.ar * s, this.area.clientHeight );
    if ( ! dx && ! dy ) return;
    const t0 = performance.now(), ms = reduceMotion() ? 0 : 320;
    let done = 0, last = null;
    const step = () => {
      const now = this.closed ? null : this.ink.getView();
      // (the page was moved by hand meanwhile: it stays where it was put)
      if ( ! now || ( last && ( now.scale !== last.scale || now.ox !== last.ox || now.oy !== last.oy ) ) ) return;
      const k = ms ? Math.min( 1, ( performance.now() - t0 ) / ms ) : 1, e = 1 - ( 1 - k ) ** 3;
      this.ink.panBy( dx * ( e - done ), dy * ( e - done ) );
      done = e; last = this.ink.getView();
      if ( k < 1 ) requestAnimationFrame( step ); else this.ink.settleView();
    };
    step();
  }
  // a photo: the system's own chooser (on the iPad: Take Photo, Photo Library or Choose File)
  addPhoto() {
    this.closePopup();
    // (asked before a photo is taken: one of any shape fits where one of 4 to 3 does, made smaller)
    const why = this.noPlace( 0.75 );
    if ( why ) { this.tellNoPlace( why ); return false; }
    const input = document.createElement( 'input' );
    input.type = 'file';
    input.accept = 'image/*';
    input.id = 'np-photo-input';
    input.style.cssText = 'position:fixed;left:-9999px;top:0;width:1px;height:1px;opacity:0';
    input.addEventListener( 'change', async () => {
      const f = input.files && input.files[ 0 ];
      input.remove();
      if ( ! f || this.closed ) return;
      let shot = null;
      try { shot = await photoPicture( f ); } catch ( e ) { shot = null; }
      if ( this.closed ) return;
      if ( ! shot ) { notice( () => t( 'np_photo_failed' ), 4000 ); return; }
      await this.addPicture( 'photo', shot );
    } );
    document.body.append( input );
    input.click();
    return true;
  }
  drawPic( b ) {
    if ( ! b.el ) {
      b.el = el( 'div', 'np-box np-pic' );
      const img = el( 'img', 'np-pic-img' );
      img.alt = t( 'np_pic_alt' );
      img.draggable = false;
      b.el.append( img );
      // pictures stay under the text; a newer picture lies on top of the older ones
      const pics = this.boxLayer.querySelectorAll( ':scope > .np-pic' ), last = pics[ pics.length - 1 ];
      this.boxLayer.insertBefore( b.el, last ? last.nextSibling : this.boxLayer.firstChild );
    }
    b.el.dataset.box = b.hlc;
    b.el.hidden = false;
    b.el.style.left = b.x + 'px';
    b.el.style.width = b.w + 'px';
    b.el.style.height = Math.round( b.w * b.pic.ar ) + 'px';
    b.el.style.transform = '';
    const img = b.el.firstChild, id = b.pic.id;
    if ( img.dataset.pic === id ) return;
    img.dataset.pic = id;
    const kept = this.keptUrl( id );
    if ( kept ) { img.src = kept; b.el.classList.remove( 'missing' ); return; }
    this.picUrl( id ).then( ( url ) => {
      if ( img.dataset.pic !== id ) return;
      if ( url ) { img.src = url; b.el.classList.remove( 'missing' ); } else { b.el.classList.add( 'missing' ); b.el.title = t( 'np_pic_missing' ); }
    } );
  }
  // a kept picture: its URL at once (it shows in the same frame, decoded)
  keptUrl( id ) {
    const k = PIC_KEEP.get( id );
    if ( ! k || this.closed ) return null;
    this.picImgs.set( id, k.img );
    if ( ! this.picViews.has( id ) ) this.picViews.set( id, k.view );
    if ( ! this.picReads.has( id ) ) this.picReads.set( id, Promise.resolve( k.url ) );
    return k.url;
  }
  picUrl( id ) {
    let p = this.picReads.get( id );
    if ( ! p && this.keptUrl( id ) ) p = this.picReads.get( id );
    if ( ! p ) {
      p = this.notes.readBlob( id ).then( ( r ) => {
        if ( ! r || ! ( r.jpeg instanceof Uint8Array ) ) return null;
        this.picViews.set( id, okPicView( r.view ) ? r.view : null );
        if ( this.closed ) return null;   // (the page was closed while it was read)
        if ( this.keptUrl( id ) ) return PIC_KEEP.get( id ).url;
        const url = bytesUrl( r.jpeg ), img = new Image();
        img.src = url;
        img.dataset.url = url;
        img.addEventListener( 'load', () => { if ( ! this.closed ) this.ink?.changed(); }, { once: true } );
        this.picImgs.set( id, img );
        keepPic( id, img, url, this.picViews.get( id ) );
        return url;
      }, () => null );
      this.picReads.set( id, p );
    }
    return p;
  }
  choosePic( b ) {
    this.unchoosePic();
    if ( ! b || ! b.el || this.closed ) return;
    const layer = el( 'div', 'np-pic-sel' ), frame = el( 'div', 'np-pic-frame' ), grip = el( 'div', 'np-pic-grip' ), del = button( 'np-pic-del' );
    grip.setAttribute( 'role', 'slider' );
    grip.setAttribute( 'aria-label', t( 'np_pic_size' ) );
    grip.tabIndex = 0;
    del.setAttribute( 'aria-label', t( 'np_pic_delete' ) );
    del.title = t( 'np_pic_delete' );
    del.append( icon( 'trash', 20 ) );
    // 2026-12-15 (his ask): a 3D picture's view changed in place; shown once its JPEG's record says
    // how it was drawn (a picture made before that, or a photo: none)
    const view = button( 'np-pic-view', t( 'np_view_edit' ) );
    view.append( icon( 'view', 20 ), el( 'span', 'np-pic-view-word', t( 'np_view_edit' ) ) );
    view.hidden = true;
    layer.append( frame, grip, del, view );
    this.topLayer.append( layer );
    const sel = this.picSel = { box: b, layer, frame, grip, del, view };
    this.picUrl( b.pic.id ).then( () => {
      if ( this.picSel !== sel || ! this.picView( b ) ) return;
      view.hidden = false;
      this.placePicSel();
      preloadViewCode();
    } );
    let vdown = null;
    view.addEventListener( 'pointerdown', ( ev ) => { ev.stopPropagation(); vdown = { id: ev.pointerId, x: ev.clientX, y: ev.clientY }; } );
    view.addEventListener( 'pointerup', ( ev ) => {
      const d = vdown; vdown = null;
      if ( ! d || d.id !== ev.pointerId || Math.hypot( ev.clientX - d.x, ev.clientY - d.y ) > 12 ) return;
      ev.preventDefault();
      this.picTapT = performance.now();
      this.editView( b );
    } );
    view.addEventListener( 'click', () => { if ( performance.now() - ( this.picTapT || 0 ) > 500 ) this.editView( b ); } );
    b.el.classList.add( 'chosen' );
    // a drag on the handle: the picture's width (its shape kept), stored once at the drop
    let drag = null;
    const stop = ( ev ) => { ev.stopPropagation(); if ( ev.cancelable ) ev.preventDefault(); };
    const widthAt = ( ev ) => {
      const most = Math.max( PIC_MIN_W, Math.floor( Math.min( this.page.sheet.w - b.x, ( this.page.sheet.h - b.y ) / b.pic.ar ) ) );
      return Math.round( Math.max( PIC_MIN_W, Math.min( most, drag.w0 + ( ev.clientX - drag.x ) / drag.s ) ) );
    };
    grip.addEventListener( 'pointerdown', ( ev ) => {
      if ( this.picSel !== sel || ev.button > 0 ) return;
      stop( ev );
      drag = { id: ev.pointerId, x: ev.clientX, w0: b.w, w: b.w, s: this.ink.getView().scale || 1 };
      try { grip.setPointerCapture( ev.pointerId ); } catch ( err ) { /* the moves still come while over it */ }
      grip.classList.add( 'on' );
    } );
    grip.addEventListener( 'pointermove', ( ev ) => {
      if ( ! drag || ev.pointerId !== drag.id ) return;
      stop( ev );
      drag.w = widthAt( ev );
      b.el.style.width = drag.w + 'px'; b.el.style.height = Math.round( drag.w * b.pic.ar ) + 'px';
      this.placePicSel( drag.w );
    } );
    const end = ( ev ) => {
      if ( ! drag || ev.pointerId !== drag.id ) return;
      stop( ev );
      const w = drag.w;
      drag = null;
      grip.classList.remove( 'on' );
      this.resizePic( b, w );
    };
    grip.addEventListener( 'pointerup', end );
    grip.addEventListener( 'pointercancel', end );
    grip.addEventListener( 'keydown', ( ev ) => {
      const step = ev.key === 'ArrowRight' || ev.key === 'ArrowUp' ? 20 : ev.key === 'ArrowLeft' || ev.key === 'ArrowDown' ? - 20 : 0;
      if ( ! step ) return;
      ev.preventDefault();
      const most = Math.max( PIC_MIN_W, Math.floor( Math.min( this.page.sheet.w - b.x, ( this.page.sheet.h - b.y ) / b.pic.ar ) ) );
      this.resizePic( b, Math.max( PIC_MIN_W, Math.min( most, b.w + step ) ) );
    } );
    // Delete: a touch's click is held back by the ink, so the tap is read from the pointer itself
    let down = null;
    del.addEventListener( 'pointerdown', ( ev ) => { ev.stopPropagation(); down = { id: ev.pointerId, x: ev.clientX, y: ev.clientY }; } );
    del.addEventListener( 'pointerup', ( ev ) => {
      const d = down; down = null;
      if ( ! d || d.id !== ev.pointerId || Math.hypot( ev.clientX - d.x, ev.clientY - d.y ) > 12 ) return;
      ev.preventDefault();
      this.picTapT = performance.now();
      this.deletePic( b );
    } );
    del.addEventListener( 'click', () => { if ( performance.now() - ( this.picTapT || 0 ) > 500 ) this.deletePic( b ); } );
    this.placePicSel();
  }
  placePicSel( w0 ) {
    const sel = this.picSel;
    if ( ! sel ) return;
    sel.layer.style.transform = '';
    const b = sel.box, s = this.ink.getView().scale || 1, w = w0 || b.w, h = Math.round( w * b.pic.ar ), top = b.top ?? b.y, hit = Math.max( 24, 48 / s ); // 48 screen px (44 or more after rounding)
    Object.assign( sel.frame.style, { left: b.x + 'px', top: top + 'px', width: w + 'px', height: h + 'px' } );
    Object.assign( sel.grip.style, { left: ( b.x + w - hit / 2 ) + 'px', top: ( top + h - hit / 2 ) + 'px', width: hit + 'px', height: hit + 'px' } );
    Object.assign( sel.del.style, { left: ( b.x + w - hit / 2 ) + 'px', top: ( top - hit / 2 ) + 'px', width: hit + 'px', height: hit + 'px' } );
    if ( sel.view && ! sel.view.hidden ) {
      // under the picture when there is room on the sheet, else inside its foot (44 px or more on the screen)
      const vh = Math.max( 24, 46 / s ), gap = 8 / s, below = top + h + gap + vh <= this.page.sheet.h;
      Object.assign( sel.view.style, { left: ( b.x + ( below ? 0 : gap ) ) + 'px', top: ( below ? top + h + gap : top + h - vh - gap ) + 'px', height: vh + 'px',
        fontSize: ( 15 / s ) + 'px', padding: '0 ' + ( 14 / s ) + 'px 0 ' + ( 10 / s ) + 'px', borderRadius: ( vh / 2 ) + 'px', gap: ( 6 / s ) + 'px' } );
    }
    sel.grip.setAttribute( 'aria-valuenow', String( w ) );
  }
  unchoosePic() {
    const sel = this.picSel;
    if ( ! sel ) return;
    this.picSel = null;
    sel.layer.remove();
    if ( sel.box.el ) sel.box.el.classList.remove( 'chosen' );
    const back = this.toolBack;
    this.toolBack = null;
    if ( back && ! this.closed && this.ink && this.ink.tool === 'text' && ! this.edit ) { this.dev.tool = back; this.ink.setTool( { tool: back } ); this.syncTools(); }
  }
  resizePic( b, w ) {
    if ( this.closed ) return;
    if ( w === b.w || ! b.hlc ) { this.drawBoxes(); return; }
    const old = b.hlc, own = this.inkOf( b ), top = b.top ?? b.y, from = [ b.x, top, b.x + b.w, top + b.w * b.pic.ar ];
    this.adopt( b, this.boxStored( this.notes.editBox( this.page, b.hlc, { w } ) ).box );
    // 2026-12-17: the ink written on the picture is stretched with it (in the same undo step)
    const act = { on: [ b.hlc ], off: [ old ] };
    if ( this.ink.reshape ) this.ink.reshape( from, [ b.x, top, b.x + w, top + w * b.pic.ar ], act, own ); else this.ink.boxAction( act );
    this.drawBoxes();
    if ( this.picSel && this.picSel.box === b ) this.placePicSel();
  }
  deletePic( b ) {
    if ( this.closed || ! b.hlc ) return;
    const old = b.hlc, own = this.inkOf( b );
    // 2026-12-17 (his ask): the notes pinned on a 3D picture belong to it and go with it (one undo step)
    const pins = this.pinsOf( b ), ptop = b.top ?? b.y, rect = [ b.x, ptop, b.x + b.w, ptop + b.w * b.pic.ar ];
    if ( this.edit && pins.includes( this.edit.box ) ) this.endEdit();
    this.unchoosePic();
    this.boxStored( this.notes.deleteBox( this.page, old ) );
    this.boxes.delete( old );
    if ( b.el ) b.el.remove();
    if ( b.pinSw ) b.pinSw.remove();
    const gone = [ old ];
    for ( const q of pins ) {
      if ( ! q.hlc || this.boxes.get( q.hlc ) !== q ) continue;
      this.boxStored( this.notes.deleteBox( this.page, q.hlc ) );
      this.boxes.delete( q.hlc );
      if ( q.el ) q.el.remove();
      if ( q.dot ) q.dot.remove();
      gone.push( q.hlc );
    }
    // what was drawn on it goes with it too (not what was there before it)
    if ( this.ink.eraseIn ) this.ink.eraseIn( rect, { on: [], off: gone }, own ); else this.ink.boxAction( { on: [], off: gone } );
    this.drawBoxes();
    this.syncTools();
  }

  // ---- 2026-12-15 (his ask): the view of a 3D picture changed in place. A tap on "Đổi góc nhìn"
  // loads js/pic_view.js (nothing of it runs before) and the 3D view opens inside the picture's frame,
  // set as the picture was drawn; one finger turns, two fingers zoom and move. "Xong" stores a new
  // still (a new picture record with the new view; the box keeps its place and size; undo takes it
  // back), "Hủy" leaves the picture as it was. While it is open the frame cannot be moved or sized,
  // nothing is drawn, the page does not scroll or pull, and the bar waits.
  picView( b ) { return ( b && b.pic && this.picViews.get( b.pic.id ) ) || null; }
  // the picture with this box id: brought into view and its turning opened (once its view is read)
  async editPicAt( hlc ) {
    const b = this.boxes && this.boxes.get( hlc );
    if ( this.closed || ! b || ! b.pic ) return false;
    try { await this.picUrl( b.pic.id ); } catch ( e ) { /* read below */ }
    if ( this.closed || this.boxes.get( hlc ) !== b ) return false;
    const v = this.ink.getView(), ah = this.area.clientHeight, top = b.top ?? b.y;
    const h = b.w * b.pic.ar * v.scale;
    this.ink.setView( { scale: v.scale, ox: v.ox, oy: Math.round( ( ah - h ) / 2 - top * v.scale ) } );
    await new Promise( ( r ) => requestAnimationFrame( () => r() ) );
    return this.editView( b );
  }
  async editView( b ) {
    if ( this.viewEdit || this.closed || ! b || ! b.hlc || ! b.el || this.boxes.get( b.hlc ) !== b ) return false;
    const meta = this.picView( b );
    if ( ! meta ) { notice( t( 'np_view_old' ), 4000 ); return false; }
    // 2026-12-17 (his ask): a picture of another region is turned in place too: that region opens behind
    // a cover with this page and this picture's turning open (the address carries them: notes, pic)
    if ( meta.section !== this.app.section.id ) {
      const entry = sectionById( meta.section );
      if ( ! entry || ! this.app.switchSection || ! this.stored ) { notice( t( 'np_view_other' ), 5000 ); return false; }
      const page = this.page.id, pic = b.hlc;
      this.handoff = false;
      await this.close();
      this.app.switchSection( entry, null, { notes: page, pic } );
      return true;
    }
    if ( ! canTakeStill( this.app ) ) { notice( t( 'np_view_off' ), 4000 ); return false; }
    this.closePopup();
    this.endLmView();
    if ( this.edit ) this.endEdit();
    this.cancelShape();
    this.ink.flush();
    // (one from before the wrist was set right: its view goes with the bone, js/places.js; was: the camera it was taken with)
    const ed = this.viewEdit = { box: b, meta: viewNow( meta, this.app ), was: isOld( meta ) ? { ...meta.cam, aspect: 1 / b.pic.ar } : null, then: meta, session: null, layer: null, bar: null, off: [] };
    this.closeMini();
    if ( this.split ) $( 'view' ).style.visibility = 'hidden';
    this.unchoosePic();
    this.root.classList.add( 'np-view-on' );
    this.bar.inert = true;
    if ( this.goBand ) { this.goBand.prev.inert = true; this.goBand.next.inert = true; }
    let mod = null;
    try { mod = await import( './pic_view.js' ); } catch ( e ) { mod = null; }
    if ( this.closed || this.viewEdit !== ed ) return false;
    if ( ! mod ) { this.endViewEdit( false, true ); notice( t( 'np_view_off' ), 4000 ); return false; }
    // the frame on the screen, clear of the bar over the page
    const top = b.top ?? b.y, ar = b.pic.ar;
    const bar = ed.bar = el( 'div' );
    bar.id = 'np-view-bar';
    bar.setAttribute( 'role', 'toolbar' );
    bar.setAttribute( 'aria-label', t( 'np_view_edit' ) );
    const words = el( 'div', 'np-view-words' );
    words.append( el( 'span', 'np-view-title', t( 'np_view_edit' ) ), el( 'span', 'np-view-hint', t( 'np_view_hint' ) ) );
    const cancel = button( 'np-view-cancel' );
    cancel.id = 'np-view-cancel';
    cancel.append( el( 'span', null, t( 'np_view_cancel' ) ) );
    const done = button( 'np-view-done' );
    done.id = 'np-view-done';
    done.append( el( 'span', null, t( 'np_view_done' ) ) );
    cancel.addEventListener( 'click', () => this.endViewEdit( false ) );
    done.addEventListener( 'click', () => this.endViewEdit( true ) );
    // 2026-12-16 (his ask): a note pinned on the model; only the page's own part takes one
    const pin = button( 'np-view-pin' );
    pin.id = 'np-view-pin';
    pin.setAttribute( 'aria-pressed', 'false' );
    pin.append( icon( 'pin', 20 ), el( 'span', null, t( 'np_pin' ) ) );
    pin.addEventListener( 'click', () => {
      if ( ! ed.session ) return;
      ed.session.pinning = ! ed.session.pinning;
      pin.setAttribute( 'aria-pressed', String( ed.session.pinning ) );
      words.lastChild.textContent = ed.session.pinning ? t( 'np_pin_hint' ).replace( '{part}', nameOf( this.part.name ) ) : t( 'np_view_hint' );
    } );
    const lmPart = meta.solo && meta.solo === this.part.id ? meta.solo : null;
    const lm = lmPart ? this.lmSwitch( lmPart, () => ed.session?.redraw() ) : null;
    if ( lm ) { lm.classList.add( 'small' ); this.paintLm( lmPart ); }
    bar.append( icon( 'view', 22 ), words, ...( lm ? [ lm ] : [] ), pin, cancel, done );
    this.wrap.append( bar );
    const v0 = this.ink.getView(), s0 = v0.scale || 1, barH = bar.offsetHeight + 12, ah = this.area.clientHeight;
    const sy = v0.oy + top * s0, sh = b.w * ar * s0;
    if ( sy < barH || sy + sh > ah - 8 ) {
      const want = sh + barH + 8 <= ah ? barH + ( ah - barH - sh ) / 2 : barH;
      this.ink.setView( { scale: s0, ox: v0.ox, oy: want - top * s0 } );
    }
    const s = this.ink.getView().scale || 1;
    const layer = ed.layer = el( 'div', 'np-view-edit' );
    Object.assign( layer.style, { left: b.x + 'px', top: top + 'px', width: b.w + 'px', height: Math.round( b.w * ar ) + 'px' } );
    const canvas = el( 'canvas', 'np-view-canvas' );
    canvas.tabIndex = 0;
    canvas.setAttribute( 'role', 'img' );
    canvas.setAttribute( 'aria-label', t( 'np_view_label' ) );
    layer.append( canvas );
    this.boxLayer.append( layer );
    let session = null;
    const long = meta.kind === 'view' ? Math.round( VIEW_LONG / 1.5 ) : PIC_LONG;
    const opts = { pinPart: this.partIds, names: lmPart ? () => this.lmNames( lmPart ) : null, onPin: ( hit ) => this.pinNote( hit ), onFrame: ( cam ) => { if ( this.viewEdit === ed ) { this.placePins( b, cam ); this.drawRiders( ed, cam ); } } };
    try { session = mod.openViewEdit( this.app, ed.meta, canvas, 1 / ar, { w: b.w * s, h: b.w * ar * s }, long, opts ); } catch ( e ) { session = null; }
    if ( this.closed || this.viewEdit !== ed ) { if ( session ) session.close(); return false; }
    if ( ! session ) { this.endViewEdit( false, true ); notice( t( 'np_view_off' ), 4000 ); return false; }
    ed.session = session;
    this.liftRiders( ed, layer, s );
    // Escape cancels, Enter keeps; undo and redo wait (the bar's own keys)
    const key = ( e ) => {
      if ( this.viewEdit !== ed ) return;
      const k = ( e.key || '' ).toLowerCase();
      if ( e.key === 'Escape' ) { e.preventDefault(); e.stopImmediatePropagation(); this.endViewEdit( false ); }
      else if ( e.key === 'Enter' && ! ( e.target && e.target.tagName === 'BUTTON' ) ) { e.preventDefault(); e.stopImmediatePropagation(); this.endViewEdit( true ); }
      else if ( ( e.ctrlKey || e.metaKey ) && ( k === 'z' || k === 'y' ) ) { e.preventDefault(); e.stopImmediatePropagation(); }
    };
    window.addEventListener( 'keydown', key, true );
    ed.off.push( () => window.removeEventListener( 'keydown', key, true ) );
    try { canvas.focus( { preventScroll: true } ); } catch ( e ) { /* no focus */ }
    return true;
  }
  // 2026-12-17 (his ask: what she drew on the 3D picture moves, turns and zooms with the model): while the
  // picture is turned, the strokes on it are lifted off the page and drawn over the live frame, each at
  // the spot of the model under its middle (a stroke off the model: on the plane through the middle of
  // the view), larger or smaller as that spot comes nearer or goes away, faint while the spot faces away.
  // Done puts them where they are now (with the new picture, one undo step); Cancel as they were.
  liftRiders( ed, layer, s ) {
    const b = ed.box, top = b.top ?? b.y, H = b.w * b.pic.ar, sess = ed.session;
    if ( ! this.ink.lift || ! sess || ! sess.anchorAt ) return;
    const recs = this.ink.lift( [ b.x, top, b.x + b.w, top + H ], this.inkOf( b ) );
    if ( ! recs.length ) return;
    const cam = sess.cam, f = camAxis( cam );
    ed.riders = recs.map( ( rec ) => {
      const cx = ( rec.x0 + rec.x1 ) / 2, cy = ( rec.y0 + rec.y1 ) / 2;
      let a = null;
      try { a = ed.was && sess.anchorThen( ed.was, ( cx - b.x ) / b.w, ( cy - top ) / H, ed.then ) || sess.anchorAt( ( cx - b.x ) / b.w, ( cy - top ) / H ); } catch ( e ) { a = null; }
      const z0 = a && f ? a.z ?? camDepth( cam, a.p ) : 0;
      return { rec, cx, cy, a, z0, now: null };
    } );
    ed.riderRecs = recs;
    const c = el( 'canvas', 'np-view-ink' );
    const S = s * Math.min( 2, window.devicePixelRatio || 1 );
    c.width = Math.max( 1, Math.round( b.w * S ) ); c.height = Math.max( 1, Math.round( H * S ) );
    layer.append( c );
    ed.inkCanvas = c; ed.inkS = S;
    this.drawRiders( ed, cam );
  }
  drawRiders( ed, cam ) {
    const c = ed.inkCanvas;
    if ( ! c || ! ed.riders ) return;
    const b = ed.box, top = b.top ?? b.y, H = b.w * b.pic.ar, S = ed.inkS, x = c.getContext( '2d' );
    x.setTransform( 1, 0, 0, 1, 0, 0 );
    x.clearRect( 0, 0, c.width, c.height );
    for ( const R of ed.riders ) {
      let nx = R.cx, ny = R.cy, k = 1, back = false;
      const sp = R.a && camSpot( cam, R.a.p, R.a.n ), z1 = R.a ? camDepth( cam, R.a.p ) : 0;
      if ( sp && R.z0 > 0 && z1 > 0 ) {
        nx = b.x + sp.x * b.w; ny = top + sp.y * H;
        k = Math.max( 0.2, Math.min( 5, R.z0 / z1 ) );
        back = R.a.on && sp.back;
      }
      R.now = { nx, ny, k };
      x.setTransform( k * S, 0, 0, k * S, ( nx - R.cx * k - b.x ) * S, ( ny - R.cy * k - top ) * S );
      this.ink.paintRec( x, R.rec, back ? 0.28 : 1 );
    }
  }
  // act: the picture's own step (Done) or null (Cancel: as they were)
  landRiders( ed, act ) {
    const recs = ed.riderRecs;
    ed.riderRecs = null;
    if ( ! recs ) { if ( act ) this.ink.boxAction( act ); return; }
    if ( ! act ) { this.ink.drop( recs ); return; }
    const sheet = this.page.sheet;
    const fns = ed.riders.map( ( R ) => {
      const n = R.now;
      if ( ! n ) return ( p ) => p;
      const ox = Math.max( - R.cx, Math.min( sheet.w - R.cx, n.nx - R.cx ) ), oy = Math.max( - R.cy, Math.min( sheet.h - R.cy, n.ny - R.cy ) );
      return ( p ) => ( { x: R.cx + ox + ( p.x - R.cx ) * n.k, y: R.cy + oy + ( p.y - R.cy ) * n.k } );
    } );
    this.ink.land( recs, fns, act );
  }
  // save: a new still and view for the picture; quiet: no picture chosen after (the page is leaving)
  async endViewEdit( save, quiet = false ) {
    const ed = this.viewEdit;
    if ( ! ed || ed.ending ) return false;
    ed.ending = true;
    const b = ed.box;
    let shot = null;
    if ( save && ed.session ) {
      try {
        const long = ed.meta.kind === 'view' ? Math.round( VIEW_LONG / 1.5 ) : PIC_LONG;
        const c = ed.session.still( long, PIC_RATIO );
        if ( c ) { shot = canvasJpeg( c ); c.width = 1; c.height = 1; }
        if ( shot ) shot.view = { ...ed.meta, cam: ed.session.cam };
      } catch ( e ) { shot = null; }
    }
    if ( ed.session ) ed.session.close( save && !! shot );
    for ( const f of ed.off ) { try { f(); } catch ( e ) { /* gone */ } }
    if ( ed.bar ) { if ( ed.bar.querySelector( '.np-lm' ) ) this.unpaintLm(); ed.bar.remove(); }
    let ok = false;
    if ( save && shot && ! this.closed ) {
      if ( ed.layer ) ed.layer.classList.add( 'saving' );
      let r = null;
      try { r = await this.notes.writePic( this.page, shot ); } catch ( e ) { r = null; }
      if ( ! this.closed && r && r.stored && b.hlc && this.boxes.get( b.hlc ) === b ) {
        const old = b.hlc;
        this.picViews.set( r.id, okPicView( shot.view ) ? shot.view : null );
        this.adopt( b, this.boxStored( this.notes.editBox( this.page, b.hlc, { pic: { id: r.id, ar: b.pic.ar } } ) ).box );
        this.landRiders( ed, { on: [ b.hlc ], off: [ old ] } );
        ok = true;
      } else if ( ! this.closed ) notice( t( r && r.space ? 'notes_space_low' : 'np_pic_failed' ), 4000 );
    } else if ( save && ! this.closed ) notice( t( 'np_pic_failed' ), 4000 );
    // the new still is in place before the live frame goes (no flash of the old one)
    if ( ok && b.el ) {
      const img = b.el.querySelector( 'img' );
      this.drawBoxes();
      if ( img ) await Promise.race( [ new Promise( ( res ) => { if ( img.complete && img.dataset.pic === b.pic.id && img.naturalWidth ) res(); else { img.addEventListener( 'load', res, { once: true } ); img.addEventListener( 'error', res, { once: true } ); } } ), new Promise( ( res ) => setTimeout( res, 800 ) ) ] );
    }
    if ( ! ok ) this.landRiders( ed, null );
    if ( ed.layer ) ed.layer.remove();
    if ( this.viewEdit === ed ) this.viewEdit = null;
    $( 'view' ).style.visibility = '';
    this.laterMini();
    if ( this.root ) this.root.classList.remove( 'np-view-on' );
    if ( this.bar ) this.bar.inert = false;
    if ( this.goBand ) { this.goBand.prev.inert = false; this.goBand.next.inert = false; }
    if ( this.closed ) return ok;
    this.drawBoxes();
    this.syncTools();
    if ( ! quiet && this.boxes.get( b.hlc ) === b ) this.choosePic( b );
    return ok;
  }

  // brief 12 B: the boxes she deleted on this page, offered by "restore erased" with the strokes.
  // A box is one chain of versions (each edit a new version whose prev is the one before). A chain
  // with a version shown is not erased (an older version of an edited box never comes back as
  // erased, nor one an undo put back); of an erased chain only its last version comes back, and only
  // when it has text (an emptied box went as empty).
  erasedBoxes() {
    const all = this.boxAll, root = ( h ) => { let x = all.get( h ), n = 0; while ( x && x.prev && all.has( x.prev ) && n ++ < 10000 ) x = all.get( x.prev ); return x ? x.hlc : h; };
    const shown = new Set( [ ...this.boxes.keys() ].map( root ) );
    const later = new Set( [ ...all.values() ].map( ( x ) => x.prev ).filter( Boolean ) );
    if ( this.edit && this.edit.box.hlc ) shown.add( root( this.edit.box.hlc ) );
    const out = [];
    for ( const x of all.values() ) if ( ! this.boxes.has( x.hlc ) && ! later.has( x.hlc ) && ( x.pic || ( typeof x.text === 'string' && x.text.trim() ) ) && ! shown.has( root( x.hlc ) ) ) out.push( x.hlc );
    return out;
  }
  // erased strokes and deleted boxes back in one step (one undo takes them all away again)
  restoreErased() {
    if ( this.edit ) this.endEdit();
    const on = this.erasedBoxes(), act = on.length ? { on, off: [] } : null;
    if ( act ) this.onBoxAct( act, false );
    return this.ink.restoreErased( act );
  }
  // undo (and redo) of a step with boxes: act.on were shown by the step, act.off hidden by it
  onBoxAct( act, undo ) {
    if ( this.edit ) this.endEdit();
    if ( act.kept ) { act.kept.off = undo; keepKept( this.page.id ); if ( this.full ) this.full.inkKey = null; return; }   // a stroke kept on the 3D
    const hide = undo ? act.on : act.off, show = undo ? act.off : act.on;
    for ( const h of hide ) {
      const x = this.boxes.get( h );
      this.boxStored( this.notes.deleteBox( this.page, h ) );
      if ( x ) { this.boxes.delete( h ); if ( x.el ) x.el.remove(); }
    }
    for ( const h of show ) {
      const r = this.boxAll.get( h );
      if ( ! r ) continue;
      this.boxStored( this.notes.restoreBox( this.page, h ) );
      if ( ! this.boxes.has( h ) ) this.boxes.set( h, { hlc: r.hlc, prev: r.prev, x: r.x, y: r.y, w: r.w, text: r.text, colour: r.colour, size: r.size, pic: r.pic, note: r.note, at: r.at, h: r.h, fmt: r.fmt, clash: false, el: null } );
    }
    this.drawBoxes();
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
    // Escape closes one thing per press: the share panel, the menu or a strip, the tips, the full screen 3D
    // (back to the mode before it; 2026-12-22: its own handler in holdFull came after this one and never
    // ran, so Escape closed the whole page), the page.
    // Taken before the page's own handler, which would close the card under the note page.
    on( window, 'keydown', ( e ) => {
      if ( e.key !== 'Escape' ) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      // a picture's view being changed: Escape is its Cancel (the page stays)
      if ( this.viewEdit ) { this.endViewEdit( false ); return; }
      // a landmark shown in place: Escape closes it (the page stays)
      if ( this.lmView ) { this.endLmView( true ); return; }
      if ( this.popup ) this.closePopup( ! this.edit ); else if ( this.edit ) this.endEdit();
      else if ( this.covered() ) this.setMode( viewGet( VIEW_BACK, 'off' ) ); else this.close();
    }, true );
    // a tap outside the box being typed in ends the typing (a tap on the page itself: the ink's own
    // pointerdown does it); the sizes, the colours and the tool's own button keep it open
    on( document, 'pointerdown', ( e ) => {
      if ( ! this.edit || ! e.target || ! e.target.closest ) return;
      if ( e.target.closest( '#np-text-row, .np-box-grips, #np-dots, #np-strip[data-tool="text"], .np-tool[data-tool="text"]' ) ) { this.keepT = performance.now() + 600; return; }
      if ( ! this.area.contains( e.target ) ) this.endEdit();
    }, true );
    // the focus did not reach the field inside the tap (an older Safari): the click that follows gives it
    on( this.area, 'click', () => { const e = this.edit; if ( e && document.activeElement !== e.ta ) { try { e.ta.focus(); } catch ( err ) { /* stays */ } } } );
    // the page goes to the back or away: the text still waiting is stored before that, in this same turn
    on( document, 'visibilitychange', () => { if ( document.hidden ) this.saveEdit(); } );
    on( window, 'pagehide', () => this.saveEdit() );
    for ( const x of [ this.dots, this.b.text ] ) on( x, 'mousedown', ( e ) => { if ( this.edit ) e.preventDefault(); } );
    // a tap outside an open strip, menu or panel closes it
    on( document, 'pointerdown', ( e ) => {
      const p = this.popup;
      this.shut = !! p && ! p.el.contains( e.target ) && ! ( p.anchor && p.anchor.contains( e.target ) );
      if ( this.shut ) this.closePopup();
    }, true );
    on( window, 'keydown', ( e ) => this.trapTab( e ), true );
    on( window, 'resize', () => this.closePopup() );
    // 2026-12-17 (his ask: the bar stays on top, also with the keyboard up): Safari moves the window
    // for the keyboard; the bar follows the part of the window she sees
    const vv = window.visualViewport;
    if ( vv ) {
      const keep = () => {
        if ( this.closed || ! this.bar ) return;
        const top = Math.max( 0, ( vv.pageTop || 0 ) - ( this.root.getBoundingClientRect().top + window.scrollY ) );
        this.bar.style.transform = top > 0.5 ? 'translateY(' + Math.round( top ) + 'px)' : '';
      };
      on( vv, 'scroll', keep );
      on( vv, 'resize', keep );
      on( window, 'scroll', keep );
    }
    // the selection's bar steps aside while she draws or moves, and comes back where the selection is
    const again = () => requestAnimationFrame( () => { if ( ! this.closed ) { this.syncSel( this.ink.selectionInfo() ); this.placeTextBar(); } } );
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
    if ( first ) this.nowStored( s.hlc, p );
    p.then( () => { if ( ! this.closed ) this.syncLines(); } );
  }
  // the page's first stroke or text box stores the page; p: that write
  nowStored( hlc, p ) {
    this.stored = true;
    this.page.created = hlc;
    if ( this.page.look ) { const look = this.page.look; p.then( () => this.notes.setLook( this.page.id, look ) ); }
    this.syncHead();
    this.o.onChange?.();
    // the still of a view page: its own write, after the first stroke is stored
    if ( this.still ) {
      const still = this.still;
      p.then( () => this.notes.writeStill( this.page.id, { w: still.w, h: still.h, model: this.page.bg.model, jpeg: dataUrlBytes( still.url ) } ) );
    }
    // the new page is in livePages() only once its header is written: the place (i / n) again then
    p.then( () => { if ( ! this.closed ) { this.syncHead(); this.refreshGo(); } else this.o.onChange?.(); } );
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
    if ( first ) notice( () => t( 'pencil_found_short' ), 4000 );
  }
  // 2026-12-16 (his ask): a pen on the page turns "Draw with finger" off (kept for every page); she
  // can turn it on again, and then the pen leaves it on for the rest of this page
  onFingerOff( on ) {
    this.dev.finger = !! on;
    this.saveDevice();
    this.syncTools();
    const f = this.root && this.root.querySelector( '#np-finger' );
    if ( f ) { f.setAttribute( 'aria-pressed', String( !! on ) ); f.setAttribute( 'aria-checked', String( !! on ) ); }
    if ( ! on ) notice( () => t( 'finger_off_pen' ), 4000 );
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
      this.loadBoxes( r );
      this.count = r.count;
      this.syncLines();
    } );
  }
  saveDevice() {
    const d = this.dev;
    this.notes.writeDevice( { pencil: d.pencil, finger: d.finger, tool: BASE_TOOLS.includes( d.tool ) ? d.tool : 'pen', pen: { ...d.pen }, hl: { ...d.hl }, text: { ...d.text }, recent: this.recent.slice() } );
  }

  setTool( id ) {
    // a second tap on the tool in use: its strip (widths and colours; the eraser's Clear page)
    if ( this.ink.tool === id && STRIP_TOOLS.includes( id ) ) { if ( id !== 'text' ) this.toggleStrip( id ); return; }
    if ( this.edit ) this.endEdit();
    this.unchoosePic();
    this.closePopup();
    this.cancelShape();
    this.toolBack = null;
    this.dev.tool = id;
    this.ink.setTool( { tool: id } );
    this.saveDevice();
    this.syncTools();
  }
  setFinger( on, keepOpen ) {
    if ( ! keepOpen ) this.closePopup();
    this.dev.finger = !! on;
    this.ink.setFinger( !! on, true );
    this.saveDevice();
    this.syncTools();
  }

  // ---- strips, the page menu, the Pencil tips, Share: one is open at a time ----
  closePopup( focusBack ) {
    const p = this.popup;
    if ( ! p ) return false;
    this.popup = null;
    p.close?.();
    leave( p.el ); // (redesign) with a short fade (js/ui.js)
    if ( p.anchor ) { p.anchor.setAttribute( 'aria-expanded', 'false' ); if ( focusBack ) p.anchor.focus( { preventScroll: true } ); }
    return true;
  }
  // a panel placed just under its button, kept inside the window
  popupAt( anchor, box, kind, close ) {
    this.closePopup();
    if ( this.edit && anchor !== this.b.text ) this.endEdit();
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
    // 2026-12-15 (his ask): a label's number offers its landmark right beside the number
    if ( kind === 'beside' ) {
      const q = besideSpot( a, r, box.offsetWidth, box.offsetHeight );
      box.style.left = q.x + 'px'; box.style.top = q.y + 'px';
    } else {
      // a low window (a phone on its side): a menu longer than the room under the bar scrolls
      const room = Math.round( r.height - parseFloat( box.style.top ) - 8 );
      if ( box.offsetHeight > room ) { box.style.maxHeight = room + 'px'; box.style.overflowY = 'auto'; }
    }
    // the point it grows out of when it opens (css/app.css pop-in): its top edge, under the button's middle
    if ( kind !== 'beside' ) box.style.setProperty( '--pop-o', Math.round( Math.max( 0, Math.min( w, a.left + a.width / 2 - r.left - parseFloat( box.style.left ) ) ) ) + 'px 0' );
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
      b.disabled = this.covered() || ( ! this.ink.recs.some( ( r ) => ! r.erased ) && ! this.boxes.size );
      b.addEventListener( 'click', () => { this.closePopup( true ); this.ink.clearAll(); this.syncTools(); } );
      strip.append( b );
      this.popupAt( anchor, strip, 'centre' );
      return;
    }
    const hl = id === 'highlighter', text = id === 'text', tab = hl ? PALETTE.highlighter : PALETTE.pen, keys = hl ? HL_KEYS : PEN_KEYS, sel = hl ? this.dev.hl : this.dev.pen;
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
          [ ...g.children ].forEach( ( x, j ) => x.setAttribute( 'aria-pressed', String( j === i ) ) );
          if ( text ) { this.setTextColour( i ); return; }
          sel[ what ] = i;
          if ( what === 'colour' && ! hl ) this.useColour( i );
          this.ink.setTool( what === 'colour' ? { colour: i } : { width: i } );
          this.saveDevice();
          this.syncTools();
        } );
        g.append( b );
      } );
      return g;
    };
    // the text tool: its three sizes, and the pen's colours (it writes in the pen's colour)
    strip.append( text ? this.sizeGroup( 'np-sizes' ) : group( 'width', 'np-widths' ), el( 'span', 'np-sep' ), group( 'colour', 'np-colours' ) );
    if ( text ) this.keepFocus( strip );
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
    // 2026-12-16 (his ask): the menu holds the extras only; "Draw with finger" is on the bar and a
    // new page is the bar's "New page" (and Add's)
    row( 'np_help', 'help', () => this.openHelp() );
    const bg = this.page.bg || {};
    if ( bg.kind !== 'view' && ! this.label ) row( 'np_look', 'palette', () => this.openLook() ).id = 'np-look-row';
    if ( bg.kind === 'view' && bg.view && bg.view.section === this.app.section.id && ! this.offModel ) {
      row( 'np_back_view', 'view', () => { const view = bg.view; this.close().then( () => { showView( this.app, viewNow( view, this.app ) ); this.host.layout?.(); } ); } );
    }
    const gone = this.erasedBoxes();
    if ( this.ink.hasErased() || gone.length ) row( gone.length ? 'np_restore_erased_text' : 'np_restore_erased', 'restore', () => { this.closePopup(); this.restoreErased(); this.syncTools(); } );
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
    // 2026-12-17 (his ask): no 3D entry here: the 3D button of the bar opens the part's 3D, and its camera
    // puts the angle on the page
    if ( this.canAddPhoto() ) {
      const full = this.picCount() >= PIC_PER_PAGE;
      const fr = this.menuRow( menu, full ? 'np_pic_full' : 'add_photo', 'camera', () => { if ( ! full ) this.addPhoto(); } );
      fr.id = 'np-add-photo';
      if ( full ) fr.setAttribute( 'aria-disabled', 'true' );
    }
    // 2026-12-16 (his ask: more note tools): a sticky note in the middle of what she sees
    if ( ! this.o.retired ) this.menuRow( menu, 'add_sticky', 'sticky', () => this.addSticky() ).id = 'np-add-sticky';
    if ( ! this.o.retired ) this.menuRow( menu, 'add_checklist', 'checklist', () => this.addChecklist() ).id = 'np-add-checklist';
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
    // (his ask: New page is on the bar only)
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
  // ---- the table of contents (2026-12-17; rebuilt 2026-12-18, his ask: "organize it in a way that makes
  // sense" with many regions, layers and parts): body area > region > layer (tabs when a region has two
  // or more) > the textbook's groups > part > its pages as small pictures. Only the way to the open
  // page is unfolded; the rest is folded with its page count. On top: where she is (a tap brings it
  // into view) and All / Starred / This part. A search gives one flat list, each page with its path.
  async toggleToc() {
    const anchor = this.tocBtn;
    if ( ! anchor || this.closed ) return;
    if ( this.popup && this.popup.anchor === anchor ) { this.closePopup(); return; }
    const box = el( 'div', 'np-toc-panel' );
    box.id = 'np-toc-panel';
    box.setAttribute( 'role', 'dialog' );
    box.setAttribute( 'aria-label', t( 'np_toc' ) );
    const title = el( 'div', 'np-toc-head' ), count = el( 'span', 'np-toc-count' );
    title.append( el( 'h2', 'np-toc-title', t( 'np_toc' ) ), count );
    const find = el( 'input', 'np-toc-find' );
    find.type = 'search'; find.id = 'np-toc-find'; find.placeholder = t( 'np_toc_find' );
    find.setAttribute( 'aria-label', t( 'np_toc_find' ) );
    find.autocomplete = 'off'; find.spellcheck = false; find.setAttribute( 'autocorrect', 'off' ); find.setAttribute( 'autocapitalize', 'off' );
    find.addEventListener( 'keydown', ( e ) => { e.stopPropagation(); if ( e.key === 'Escape' ) { e.preventDefault(); this.closePopup( true ); } } );
    const chips = el( 'div', 'np-toc-chips' );
    chips.setAttribute( 'role', 'group' );
    const here = button( 'np-toc-here' );
    here.hidden = true;
    const body = el( 'div', 'np-toc-body' );
    box.append( title, find, chips, here, body );
    this.popupAt( anchor, box, 'left' );
    let data = null;
    try { data = await this.o.contents(); } catch ( e ) { data = null; }
    if ( ! this.popup || this.popup.el !== box ) return;
    data = data || [];
    // every page once, with its path
    const all = [];
    let cur = null;
    for ( const sec of data ) for ( const g of sec.groups ) for ( const part of g.parts ) for ( const h of part.pages ) {
      const e = { h, sec, g, part, path: [ sec.parentLabel, ...( data.some( ( s ) => s.parent === sec.parent && s.layer !== sec.layer ) ? [ sec.layerLabel ] : [] ), part.name ] };
      e.find = fold( [ sec.parentLabel, sec.layerLabel, g.name, part.name, h.title, h.words ].filter( Boolean ).join( ' ' ) );
      all.push( e );
      if ( h.id === this.page.id ) cur = e;
    }
    count.textContent = fill( t( 'my_notes_pages' ), { n: all.length } );
    if ( ! all.length ) { find.hidden = chips.hidden = true; body.append( el( 'p', 'np-toc-empty', t( 'np_toc_empty' ) ) ); return; }
    const pageName = ( h ) => h.title || fill( t( 'page_label' ), { n: h.i } );
    // a page as a small picture (its kept picture, else its paper), its number, a star, its title
    const card = ( e ) => {
      const b = button( 'np-toc-card' );
      b.dataset.page = e.h.id;
      b.setAttribute( 'aria-label', e.path.join( ' › ' ) + ' · ' + pageName( e.h ) );
      const pic = el( 'span', 'np-toc-pic' );
      pic.dataset.kind = e.h.kind || 'plain';
      if ( e.h.thumb ) pic.style.backgroundImage = 'url("' + e.h.thumb + '")';
      pic.append( el( 'span', 'np-toc-n', String( e.h.i ) ) );
      if ( e.h.star ) pic.append( el( 'span', 'np-toc-star', '★' ) );
      b.append( pic, el( 'span', 'np-toc-cap', pageName( e.h ) ) );
      if ( e.h.id === this.page.id ) { b.classList.add( 'here' ); b.setAttribute( 'aria-current', 'page' ); }
      b.addEventListener( 'click', () => this.tocGo( e.h ) );
      return b;
    };
    // a page as a row of a flat list (search, starred, this part): picture, title, path, matching words
    const row = ( e, q ) => {
      const b = card( e );
      b.className = 'np-toc-row' + ( e.h.id === this.page.id ? ' here' : '' );
      b.querySelector( '.np-toc-cap' )?.remove();
      const words = el( 'span', 'np-toc-row-words' );
      const mark = ( host, text ) => {
        const f = fold( text ), i = q ? f.indexOf( q ) : -1;
        if ( i < 0 || f.length !== text.length ) { host.append( text ); return; }
        host.append( text.slice( 0, i ), el( 'mark', null, text.slice( i, i + q.length ) ), text.slice( i + q.length ) );
      };
      const ti = el( 'span', 'np-toc-row-title' ); mark( ti, pageName( e.h ) );
      const path = el( 'span', 'np-toc-row-path' ); mark( path, e.path.join( ' › ' ) + ' · ' + fill( t( 'page_label' ), { n: e.h.i } ) );
      words.append( ti, path );
      // the words of the page that matched (a text box, a sticky note)
      if ( q && e.h.words && fold( e.h.words ).includes( q ) && ! fold( pageName( e.h ) + ' ' + e.path.join( ' ' ) ).includes( q ) ) {
        const w = e.h.words, f = fold( w ), i = f.indexOf( q ), a = Math.max( 0, i - 24 ), z = Math.min( w.length, i + q.length + 32 );
        const snip = el( 'span', 'np-toc-row-snip' );
        mark( snip, ( a ? '…' : '' ) + w.slice( a, z ).replace( /\s+/g, ' ' ) + ( z < w.length ? '…' : '' ) );
        words.append( snip );
      }
      b.append( words );
      return b;
    };
    // the folded tree
    const open = new Set();
    if ( cur ) { open.add( 'r:' + cur.sec.parent ); open.add( 'l:' + cur.sec.parent + ':' + cur.sec.layer ); open.add( 'g:' + cur.sec.id + ':' + data.indexOf( cur.sec ) + ':' + cur.sec.groups.indexOf( cur.g ) ); open.add( 'p:' + cur.sec.id + ':' + cur.part.id ); }
    const regions = [];
    const nPages = ( sec ) => sec.groups.reduce( ( a, g ) => a + g.parts.reduce( ( b, p ) => b + p.pages.length, 0 ), 0 );
    for ( const sec of data ) {
      // (only what has pages: a part with a typed note alone is not a page)
      for ( const g of sec.groups ) g.parts = g.parts.filter( ( p ) => p.pages.length );
      sec.groups = sec.groups.filter( ( g ) => g.parts.length );
      if ( ! nPages( sec ) ) continue;
      let r = regions.find( ( x ) => x.id === sec.parent );
      if ( ! r ) regions.push( r = { id: sec.parent, label: sec.parentLabel, area: sec.area, areaLabel: sec.areaLabel, layers: [] } );
      r.layers.push( sec );
    }
    if ( regions.length === 1 ) open.add( 'r:' + regions[ 0 ].id );
    const fold1 = ( key, cls, label, n, extra ) => {
      const b = button( 'np-toc-fold ' + cls );
      b.setAttribute( 'aria-expanded', String( open.has( key ) ) );
      b.append( el( 'span', 'np-toc-caret' ), el( 'span', 'np-toc-fold-name', label ) );
      if ( extra ) b.append( extra );
      b.append( el( 'span', 'np-toc-badge', String( n ) ) );
      b.addEventListener( 'click', () => { if ( open.has( key ) ) open.delete( key ); else open.add( key ); const top = body.scrollTop; drawTree(); body.scrollTop = top; } );
      return b;
    };
    const drawTree = () => {
      const out = [];
      let area = null;
      for ( const r of regions ) {
        if ( r.areaLabel && r.areaLabel !== area ) { area = r.areaLabel; out.push( el( 'h3', 'np-toc-area', area ) ); }
        const rk = 'r:' + r.id;
        out.push( fold1( rk, 'np-toc-region', r.label, r.layers.reduce( ( a, s ) => a + nPages( s ), 0 ) ) );
        if ( ! open.has( rk ) ) continue;
        // the region's layers: tabs when it has two or more
        let sec = r.layers[ 0 ];
        if ( r.layers.length > 1 ) {
          sec = r.layers.find( ( s ) => open.has( 'l:' + r.id + ':' + s.layer ) ) || r.layers[ 0 ];
          const tabs = el( 'div', 'np-toc-layers' );
          tabs.setAttribute( 'role', 'tablist' );
          for ( const s of r.layers ) {
            const b = button( 'np-toc-chip' + ( s === sec ? ' on' : '' ), null );
            b.setAttribute( 'role', 'tab' ); b.setAttribute( 'aria-selected', String( s === sec ) );
            b.textContent = s.layerLabel + ' · ' + nPages( s );
            b.addEventListener( 'click', () => { for ( const x of r.layers ) open.delete( 'l:' + r.id + ':' + x.layer ); open.add( 'l:' + r.id + ':' + s.layer ); const top = body.scrollTop; drawTree(); body.scrollTop = top; } );
            tabs.append( b );
          }
          out.push( tabs );
        }
        const si = data.indexOf( sec );
        sec.groups.forEach( ( g, gi ) => {
          const parts = el( 'div', 'np-toc-parts' );
          for ( const part of g.parts ) {
            const pk = 'p:' + sec.id + ':' + part.id;
            const pr = fold1( pk, 'np-toc-part', part.name, part.pages.length );
            parts.append( pr );
            if ( open.has( pk ) ) {
              const grid = el( 'div', 'np-toc-cards' );
              for ( const h of part.pages ) grid.append( card( all.find( ( e ) => e.h === h ) ) );
              parts.append( grid );
            }
          }
          // (a part with notes outside the tree's groups has no heading)
          if ( ! g.name ) { out.push( parts ); return; }
          const gk = 'g:' + sec.id + ':' + si + ':' + gi;
          out.push( fold1( gk, 'np-toc-group' + ( g.sets ? ' np-toc-sets' : '' ), g.name, g.parts.reduce( ( a, p ) => a + p.pages.length, 0 ) ) );
          if ( open.has( gk ) ) out.push( parts );
        } );
      }
      body.replaceChildren( ...out );
    };
    // All / Starred / This part
    let view = 'all';
    const views = [ [ 'all', t( 'np_toc_all' ) ], [ 'star', '★ ' + t( 'np_toc_starred' ) ], [ 'part', t( 'np_toc_part' ) ] ];
    const flat = ( list, q, none ) => { body.replaceChildren( ...( list.length ? list.map( ( e ) => row( e, q ) ) : [ el( 'p', 'np-toc-empty', none ) ] ) ); };
    const draw = () => {
      const q = fold( find.value || '' ).trim();
      for ( const b of chips.children ) { const on = b.dataset.view === view; b.classList.toggle( 'on', on ); b.setAttribute( 'aria-pressed', String( on ) ); }
      let list = all;
      if ( view === 'star' ) list = all.filter( ( e ) => e.h.star );
      if ( view === 'part' ) list = cur ? all.filter( ( e ) => e.sec === cur.sec && e.part === cur.part ) : [];
      if ( q ) { flat( list.filter( ( e ) => e.find.includes( q ) ), q, t( 'np_toc_none' ) ); return; }
      if ( view === 'star' ) { flat( list, '', t( 'np_toc_no_star' ) ); return; }
      if ( view === 'part' ) { flat( list, '', t( 'np_toc_none' ) ); return; }
      drawTree();
    };
    for ( const [ id, label ] of views ) {
      const b = button( 'np-toc-chip', null );
      b.dataset.view = id; b.textContent = label;
      b.addEventListener( 'click', () => { view = id; draw(); } );
      chips.append( b );
    }
    if ( cur ) {
      here.hidden = false;
      here.append( el( 'span', 'np-toc-here-k', t( 'np_toc_here' ) ), el( 'span', 'np-toc-here-path', cur.path.join( ' › ' ) ),
        el( 'span', 'np-toc-here-page', fill( t( 'page_label' ), { n: cur.h.i } ) + ( cur.h.title ? ' · ' + cur.h.title : '' ) ) );
      here.addEventListener( 'click', () => { find.value = ''; view = 'all'; draw(); const c = body.querySelector( '.np-toc-card.here' ); if ( c ) body.scrollTop = Math.max( 0, c.offsetTop - body.clientHeight / 3 ); } );
    }
    find.addEventListener( 'input', draw );
    draw();
    const c = body.querySelector( '.np-toc-card.here' );
    if ( c ) body.scrollTop = Math.max( 0, c.offsetTop - body.clientHeight / 3 );
  }
  async tocGo( h ) {
    this.closePopup();
    if ( this.closed || this.going || h.id === this.page.id ) return;
    const o = this.o;
    this.going = true;
    await this.close();
    await o.goTo?.( { page: h.id, part: h.part, sec: h.sec, name: h.name, kind: 'page' }, 'next' );
  }

  // ---- brief 48: her note pages as one book (js/notes_book.js): the page before over the sheet's top,
  // the next page under its foot, in the one order of My notes (region, part, page); a page mostly in
  // view when she lets go becomes the open page; another region is a stop (one more pull, or a tap)
  startGo() {
    if ( typeof this.o.neighbours !== 'function' ) return;
    const still = () => { if ( this.area.scrollTop || this.area.scrollLeft ) { this.area.scrollTop = 0; this.area.scrollLeft = 0; } };
    this.area.addEventListener( 'scroll', still );
    this.book = new Book( this );
  }
  refreshGo() { this.book?.refresh(); }
  placeGo( v ) { this.goView = v; if ( this.book && this.wrap ) this.book.place( v ); }
  get go() { return this.book ? this.book.go : null; }
  canPull() {
    return ! this.closed && ! this.going && ! this.popup && ! this.edit && ! this.picSel && ! this.viewEdit && ! this.lmView && !! this.go;
  }
  onPull( p, end, cancel ) { this.book?.pull( p, end, cancel ); }
  onSettle() { this.book?.settle(); }
  // the head names the page mostly in view (null: this page)
  showHead( name, place ) {
    const n = this.pageHead && this.pageHead.querySelector( '.np-name' );
    if ( ! n || this.closed ) return;
    if ( name == null ) { n.textContent = nameCap( this.headNames() ); this.syncHead(); this.root.classList.remove( 'np-other' ); return; }
    n.textContent = name;
    this.place.textContent = place;
    this.root.classList.add( 'np-other' );
  }
  // a turn of the book found no page to open: the shell as a close leaves it
  endHandoff() {
    freeViewer( this.app ); // (a 3D window that waited for the next page)
    document.documentElement.classList.remove( 'np-open', 'np-3d-up' );
    $( 'view' ).hidden = false;
    this.host.setNotePage?.( false );
    this.app.viewer.resize();
    this.app.viewer.requestRender();
  }
  // 2026-12-15: "+ Trang mới" from inside the page (the bar, the menus, the band after the last page):
  // the kinds of page, as in the Notes tab; the one chosen is made right after this page and opens
  newPage() {
    const anchor = this.newBtn;
    if ( this.closed || this.going || this.viewEdit ) return null;
    if ( this.popup && this.popup.anchor === anchor ) { this.closePopup(); return null; }
    const menu = el( 'div', 'np-menu' );
    menu.id = 'np-new-menu';
    menu.setAttribute( 'role', 'menu' );
    menu.setAttribute( 'aria-label', t( 'np_new_after' ) );
    menu.append( el( 'p', 'np-new-title', t( 'np_new_after' ) ) );
    const can = ! this.offModel && canTakeStill( this.app ), marks = can ? labelEntries( this.app, this.part.id ).length : 0;
    for ( const [ kind, key, ico ] of [ [ 'view', 'bg_view', 'view' ], [ 'label', 'bg_label', 'label' ], [ 'plain', 'bg_plain', 'plain' ], [ 'lined', 'bg_lined', 'lined' ], [ 'grid', 'bg_grid', 'grid' ], [ 'dots', 'bg_dots', 'dots' ], [ 'cornell', 'bg_cornell', 'cornell' ] ] ) {
      const off = ( kind === 'view' || kind === 'label' ) && ! can || ( kind === 'label' && ! marks );
      const r = this.menuRow( menu, key, ico, () => { if ( ! off ) this.makePage( kind ); } );
      r.dataset.bg = kind;
      if ( off ) r.setAttribute( 'aria-disabled', 'true' );
    }
    this.popupAt( anchor, menu, 'left' );
    return menu;
  }
  // the place of a page made now right after this one: between this page's place and the next
  // page's; null (the end, as a page made later goes) when this is the last page or not stored yet
  nextOrder() {
    const list = livePages( this.notes, this.part.id ), i = list.findIndex( ( h ) => h.id === this.page.id );
    if ( i < 0 || ! list[ i + 1 ] ) return null;
    const a = pagePlace( list[ i ] ), b = pagePlace( list[ i + 1 ] ), m = ( a + b ) / 2;
    return isFinite( m ) && m > a && m < b ? m : null;
  }
  // 2026-12-16 (his ask): she stays in the note pages: this page hands over to the new one as a turn
  // of the book does (it stays on the screen until the new page is over it), never the 3D view between
  async makePage( kind ) {
    if ( this.closed || this.going ) return null;
    const o = this.o, order = this.nextOrder(), old = this.root, full = this.full;
    this.going = true;
    this.handoff = true;
    let opened = null;
    try {
      await this.close();
      // a picture of the 3D view is taken at the view's own size: the view is laid out again under
      // this page (still covered by it) before the new page takes it
      if ( kind === 'view' || kind === 'label' ) { freeViewer( this.app ); $( 'view' ).hidden = false; this.app.viewer.resize(); }
      opened = o.newPageOf ? await o.newPageOf( { bg: kind, order, enter: 'next' } ) : null;
      if ( opened && full ) opened.takeKept( this.page.id, full );   // what was drawn on the 3D and this page had no room for
    } finally {
      if ( old ) old.remove();
      if ( ! openPage() ) { this.endHandoff(); this.o.onClose?.( { pageId: this.page.id, stored: this.stored, thumb: null, handoff: false } ); }
    }
    return opened;
  }
  // a label page of figures: the part's next page of figures (a new label page)
  nextFigures() { const o = this.o, next = ( this.label.sheet | 0 ) + 1, group = this.label.group || null; return this.close().then( () => o.labelNext?.( next, group ) ); }
  // 2026-12-17 (his ask: "options to change notes page color and its style like dotted line, graph
  // paper, blank sheet"): this page's style and paper, and the same for every new page
  openLook() {
    const box = el( 'div', 'np-panel np-look' );
    box.id = 'np-look';
    box.setAttribute( 'role', 'dialog' );
    box.setAttribute( 'aria-label', t( 'np_look' ) );
    box.append( el( 'h2', 'np-panel-title', t( 'np_look' ) ) );
    const now = () => lookOf( this.page );
    const styles = el( 'div', 'np-look-styles' );
    styles.setAttribute( 'role', 'group' );
    styles.setAttribute( 'aria-label', t( 'np_look_style' ) );
    const papers = el( 'div', 'np-look-papers' );
    papers.setAttribute( 'role', 'group' );
    papers.setAttribute( 'aria-label', t( 'np_look_paper' ) );
    const sync = () => {
      const L = now();
      for ( const b of styles.children ) b.setAttribute( 'aria-pressed', String( b.dataset.style === L.kind ) );
      for ( const b of papers.children ) b.setAttribute( 'aria-pressed', String( b.dataset.paper === L.paper ) );
      const d = lookDefault();
      keep.setAttribute( 'aria-pressed', String( d.paper === L.paper ) );
    };
    for ( const [ st, key ] of [ [ 'blank', 'look_blank' ], [ 'lined', 'look_lined' ], [ 'grid', 'look_grid' ], [ 'dots', 'look_dots' ], [ 'cornell', 'look_cornell' ] ] ) {
      const b = button( 'np-look-style' );
      b.dataset.style = st;
      b.append( icon( st === 'blank' ? 'plain' : st, 26 ), el( 'span', null, t( key ) ) );
      b.addEventListener( 'click', () => { this.setLook( { style: st, paper: now().paper } ); sync(); } );
      styles.append( b );
    }
    for ( const pp of PAGE_PAPERS ) {
      const b = button( 'np-look-paper', t( 'paper_' + pp ) );
      b.dataset.paper = pp;
      b.style.background = PAPERS[ pp ];
      b.addEventListener( 'click', () => { this.setLook( { style: now().kind, paper: pp } ); sync(); } );
      papers.append( b );
    }
    const keep = button( 'np-look-keep' );
    keep.id = 'np-look-keep';
    keep.append( icon( 'check', 18 ), el( 'span', null, t( 'np_look_default' ) ) );
    keep.addEventListener( 'click', () => { const L = now(); try { localStorage.setItem( LOOK_KEY, JSON.stringify( { paper: L.paper } ) ); } catch ( e ) { /* this time only */ } sync(); } );
    box.append( el( 'p', 'np-look-head', t( 'np_look_style' ) ), styles, el( 'p', 'np-look-head', t( 'np_look_paper' ) ), papers, keep );
    sync();
    this.popupAt( this.moreBtn, box, 'right' );
  }
  setLook( look ) {
    if ( this.closed ) return;
    this.page.look = { style: look.style, paper: look.paper };
    if ( this.stored ) this.notes.setLook( this.page.id, this.page.look );
    const L = lookOf( this.page );
    this.ruled = ruledLook( L );
    this.ink.setBackground( L );
    this.drawBoxes();
    this.rev ++;
    this.changed = true;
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
      notice( () => t( 'page_deleted' ), 12000, { label: () => t( 'undo' ), fn: () => {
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
    if ( this.edit ) this.endEdit();
    this.closed = true;
    this.closePopup();
    if ( this.selBar ) { this.selBar.remove(); this.selBar = null; }
    this.sharePic = null;
    const ink = this.ink;
    let thumb = null;
    try {
      ink.flush();
      if ( this.stored && ( this.changed || this.o.needThumb ) ) {
        // (2026-12-23: made while the page rested, if nothing has changed since)
        thumb = this.book?.thumbNow() || null;
        if ( ! thumb ) { const url = ink.snapshot( THUMB_LONG, 'image/jpeg', 0.8 ); if ( url && url.indexOf( 'data:image/jpeg' ) === 0 ) thumb = dataUrlBytes( url ); }
        if ( thumb ) this.notes.writeThumb( this.page.id, this.notes.stamp(), thumb );
      }
    } catch ( e ) { thumb = null; }
    try { ink.release(); } catch ( e ) { /* the canvases are let go below with the page */ }
    this.saveDevice();
    this.teardown();
    this.o.onClose?.( { pageId: this.page.id, stored: this.stored, thumb, handoff: !! this.handoff } );
  }
  teardown() {
    if ( ! ( this.handoff && this.passMini() ) ) this.closeMini();
    if ( ! ( this.handoff && this.passFull() ) ) this.closeFull( true );
    if ( this.lockIds && this.app.partLock === this.lockIds ) { this.app.partLock = null; this.app.partLockName = null; }
    this.focusSplit( true );
    clearTimeout( this.miniT );
    if ( this.split ) { this.split = false; document.documentElement.classList.remove( 'np-split' ); if ( this.root && ! this.handoff ) $( 'app' ).append( this.root ); }
    if ( this.viewEdit ) this.endViewEdit( false, true );
    this.endLmView();
    this.unchoosePic();
    // (the src goes first: an image still loading is stopped, not left to fetch a revoked blob)
    dropImages( this.picImgs );
    this.picImgs.clear();
    for ( const f of this.off ) { try { f(); } catch ( e ) { /* gone */ } }
    this.off = [];
    this.modal( false );
    this.book?.release();
    const hadFocus = !! this.root && this.root.contains( document.activeElement );
    if ( current === this ) current = null;
    this.closed = true;
    // brief 48: a turn of the book: the next page opens over this one (js/notes_book.js removes it)
    if ( this.handoff ) return;
    if ( this.root ) this.root.remove();
    document.documentElement.classList.remove( 'np-open', 'np-3d-up' );
    $( 'view' ).hidden = false;
    this.host.setNotePage?.( false );
    this.app.viewer.resize();
    this.app.viewer.requestRender();
    // focus back to what opened the page (onClose may then name a better place: the page's thumbnail)
    const op = this.opener;
    if ( ( hadFocus || document.activeElement === document.body ) && op && op.isConnected && op.getClientRects().length && ! op.closest( '[inert]' ) ) op.focus( { preventScroll: true } );
  }
}

// brief 12 item 9, changed 2026-12-15 (his ask: the part's picture and the 3D view's picture must
// differ): the part ALONE (every other part hidden, no selection outline) at a fixed textbook angle from
// the data, never her camera: the plain view (front, side or back) that shows the part largest, the
// front winning near ties; when a landmark of this part is open, the angle that shows that landmark's
// region best, the region painted on the bone (no name). On a light ground, cut to the part's outline:
// { jpeg (bytes), w, h } in pixels, with how it was drawn (crop, from, cam, dist, lm), or null.
// The 3D view's picture (viewPicture) stays exactly her view as posed.
const PIC_LONG = 480, PIC_RATIO = 1.5;
const PIC_FRONT_WINS = 1.25;  // a side or back view must show the part this much larger to beat the front
export function partPicture( app, partId, size = null ) {
  freeViewer( app ); // the corner model gives the 3D view back first
  const v = app.viewer, P = v && v.parts && v.parts.get( partId ), mesh = P && P.mesh;
  if ( ! mesh || ! canTakeStill( app ) || ! v.section || ! v.frameQi ) return null;
  // the open landmark, when it is on this part
  const lm = app.landmarks, regions = lm && lm.regions;
  const act = lm && lm.active && lm.byId && lm.byId.get( lm.active ) && lm.byId.get( lm.active ).part === partId ? lm.active : null;
  const plain = FIG_ANGLES.slice( 0, 4 ); // front, back, the two sides
  let pick = null, best = 0;
  if ( act ) {
    for ( const angle of FIG_ANGLES ) {
      const view = figView( app, mesh, angle );
      if ( ! view ) continue;
      let sc = 0;
      try { sc = figScore( labelSamples( app, act, { ...view.c, maxSamples: FIG_SCORE_SAMPLES } ), view ) * angle.bonus; } catch ( e ) { sc = 0; }
      if ( sc > best ) { best = sc; pick = view; }
    }
  }
  if ( ! pick ) {
    best = 0;
    for ( const angle of plain ) {
      const view = figView( app, mesh, angle );
      if ( ! view ) continue;
      const sc = view.cw * view.ch * ( angle.theta === 0 ? PIC_FRONT_WINS : 1 );
      if ( sc > best ) { best = sc; pick = view; }
    }
  }
  if ( ! pick ) return null;
  const { u0, v0, u1, v1 } = pick.c.crop, cw = ( u1 - u0 ) * FIG_VIEW, ch = ( v1 - v0 ) * FIG_VIEW;
  if ( cw < 1 || ch < 1 || ch / cw < 0.06 || ch / cw > 16 ) return null;
  const k = PIC_LONG / Math.max( cw, ch ), pw = Math.max( 24, Math.round( cw * k ) ), ph = Math.max( 24, Math.round( ch * k ) );
  const cam = pick.cam;
  const fig = { cam: { p: cam.position.toArray(), q: cam.quaternion.toArray(), fov: cam.fov, near: cam.near, far: cam.far } };
  const colour = labelColour( 0 );
  // the landmark's region alone in its label colour, or no patches at all, while the picture is drawn
  const was = regions && typeof regions.setDisplay === 'function' ? regions.display : null;
  if ( was ) {
    try {
      regions.setDisplay( act ? { part: partId, ids: [ act ], selected: null, lang: was.lang, names: false, colours: new Map( [ [ act, colour ] ] ) }
        : { part: null, ids: [], selected: null, lang: was.lang, names: false, colours: new Map() } );
    } catch ( e ) { /* drawn with the patches as they are */ }
  }
  let url = null;
  try {
    url = withFigure( app, partId, fig, () => takeStill( app, { w: FIG_VIEW, h: FIG_VIEW }, ( view, dw, dh, ratio ) => {
      const c = document.createElement( 'canvas' );
      try {
        c.width = Math.round( dw * ratio ); c.height = Math.round( dh * ratio );
        const x = c.getContext( '2d' );
        paintAppBg( x, c.width, c.height );
        x.drawImage( view, 0, 0, view.width, view.height, 0, 0, c.width, c.height );
        return c.toDataURL( 'image/jpeg', 0.85 );
      } finally { c.width = 1; c.height = 1; }
    }, { crop: [ u0, v0, u1, v1 ], w: pw, h: ph, ratio: PIC_RATIO } ) );
  } finally {
    if ( was ) { try { regions.setDisplay( was ); } catch ( e ) { /* the next sync puts it right */ } }
  }
  if ( ! url || url.indexOf( 'data:image/jpeg' ) !== 0 ) return null;
  const jpeg = dataUrlBytes( url );
  const g = mesh.geometry;
  if ( ! g.boundingSphere ) g.computeBoundingSphere();
  const centre = g.boundingSphere.center.clone().applyMatrix4( mesh.matrixWorld );
  const r = Math.min( PIC_RATIO, 2048 / Math.max( pw, ph ) );
  return { jpeg, w: Math.round( pw * r ), h: Math.round( ph * r ), crop: [ u0, v0, u1, v1 ], from: { w: FIG_VIEW, h: FIG_VIEW },
    cam: cam.clone(), dist: cam.position.distanceTo( centre ), lm: act ? { id: act, colour } : null };
}
// 2026-12-15: how a 3D picture was drawn (stored with its JPEG; pic_view.js draws it again from this):
// the scene (section, part, selected, hidden, spread, look) and a camera whose whole picture at the
// picture's shape is the still (cropCamera). A part picture also has solo (the part drawn alone) and,
// when it shows a landmark, lm ({ id, colour }: its region painted, no name).
export function picMeta( app, kind, partId, shot ) {
  if ( ! shot || ! shot.from || ! app.viewer ) return null;
  const cv = currentView( app ), v = app.viewer;
  const out = { v: 1, kind, section: app.section.id, part: partId, selected: cv.selected || null, hidden: cv.hidden || [], ...( cv.only ? { only: cv.only } : {} ),
    apart: cv.apart, look: { mode: cv.look.mode, theme: cv.look.theme, outlines: !! cv.look.outlines }, places: PLACES,
    cam: shot.cam ? cropCamera( shot.cam, shot.dist, shot.from, shot.crop ) : cropCamera( v.camera, v.camera.position.distanceTo( v.controls.target ), shot.from, shot.crop ) };
  if ( kind === 'part' && shot.cam ) {
    out.solo = partId;
    if ( shot.lm ) out.lm = { id: shot.lm.id, colour: shot.lm.colour };
  }
  return out;
}
// a panel right beside a small thing on the page (a label's number), its middle level with it: to its
// right, else to its left, else under (or over) it; kept inside the box r (client rects)
export function besideSpot( a, r, w, h, gap = 10 ) {
  let x, y = ( a.top + a.bottom ) / 2 - r.top - h / 2;
  if ( a.right - r.left + gap + w <= r.width - 8 ) x = a.right - r.left + gap;
  else if ( a.left - r.left - gap - w >= 8 ) x = a.left - r.left - gap - w;
  else {
    x = ( a.left + a.right ) / 2 - r.left - w / 2;
    y = a.bottom - r.top + gap;
    if ( y + h > r.height - 8 ) y = a.top - r.top - gap - h;
  }
  x = Math.max( 8, Math.min( x, r.width - w - 8 ) );
  y = Math.max( 8, Math.min( y, r.height - h - 8 ) );
  return { x: Math.round( x ), y: Math.round( y ) };
}
// The camera of a picture: a camera (no view offset, at the size the picture was cut from) turned to
// the middle of the piece cut out, its field of view narrowed to the piece's height. Its whole picture
// at the piece's shape is the still (the same to a fraction of a pixel near the middle). dist: how far
// its turning point (target) is.
export function cropCamera( camera, dist, size, crop ) {
  const cam = camera.clone();
  cam.aspect = size.w / size.h; cam.clearViewOffset(); cam.updateProjectionMatrix(); cam.updateMatrixWorld( true );
  const [ u0, v0, u1, v1 ] = crop || [ 0, 0, 1, 1 ];
  const p = cam.position.clone();
  dist = dist > 1e-6 ? dist : 0.3;
  const q = new THREE.Vector3( ( u0 + u1 ) - 1, 1 - ( v0 + v1 ), 0.5 ).unproject( cam );
  const nt = p.clone().addScaledVector( q.sub( p ).normalize(), dist );
  const fov = 2 * Math.atan( Math.tan( cam.fov * DEG / 2 ) * ( v1 - v0 ) ) / DEG;
  const up = new THREE.Vector3( 0, 1, 0 ).applyQuaternion( cam.quaternion ).normalize();
  const r5 = ( a ) => a.toArray().map( ( x ) => Math.round( x * 1e5 ) / 1e5 );
  return { p: r5( p ), t: r5( nt ), up: r5( up ), fov: Math.round( fov * 1e3 ) / 1e3, aspect: Math.round( ( u1 - u0 ) * size.w / ( ( v1 - v0 ) * size.h ) * 1e4 ) / 1e4 };
}
// the code of the change of view, fetched (not run) once a picture offers it, so it is at hand later
// without a connection; the import map gives its versioned address
let viewCodeAsked = false;
function preloadViewCode() {
  if ( viewCodeAsked ) return;
  viewCodeAsked = true;
  try {
    const map = JSON.parse( document.querySelector( 'script[type="importmap"]' )?.textContent || '{}' );
    const href = ( map.imports && map.imports[ './js/pic_view.js' ] ) || './js/pic_view.js';
    const l = document.createElement( 'link' );
    l.rel = 'modulepreload';
    l.href = href;
    document.head.append( l );
  } catch ( e ) { /* fetched at the tap */ }
}
// a JPEG of at most PIC_MAX_BYTES from a canvas: lower quality first, then smaller
// 2026-12-17 (his ask: the 3D view is dark but its pictures came out white): a picture of the 3D has
// the 3D view's own background (the app's colours as they are now, and its soft light in the middle)
export function paintAppBg( c2, w, h ) {
  const cs = getComputedStyle( document.documentElement );
  const a = cs.getPropertyValue( '--bg1' ).trim() || '#1d222b', b = cs.getPropertyValue( '--bg2' ).trim() || '#11151b';
  const g = c2.createLinearGradient( 0, 0, 0, h );
  g.addColorStop( 0, a ); g.addColorStop( 1, b );
  c2.fillStyle = g; c2.fillRect( 0, 0, w, h );
  const s = c2.createRadialGradient( w / 2, h * 0.45, 0, w / 2, h * 0.45, Math.max( w, h ) * 0.6 );
  s.addColorStop( 0, 'rgba(120,136,160,0.30)' ); s.addColorStop( 0.7, 'rgba(120,136,160,0)' );
  c2.fillStyle = s; c2.fillRect( 0, 0, w, h );
}
function canvasJpeg( c ) {
  let src = c;
  for ( let round = 0; round < 6; round ++ ) {
    for ( const q of [ 0.85, 0.75, 0.65 ] ) {
      const url = src.toDataURL( 'image/jpeg', q );
      if ( url.indexOf( 'data:image/jpeg' ) !== 0 ) return null;
      const jpeg = dataUrlBytes( url );
      if ( jpeg.length <= PIC_MAX_BYTES ) return { jpeg, w: src.width, h: src.height };
    }
    const n = document.createElement( 'canvas' );
    n.width = Math.max( 24, Math.round( src.width * 0.8 ) ); n.height = Math.max( 24, Math.round( src.height * 0.8 ) );
    n.getContext( '2d' ).drawImage( src, 0, 0, n.width, n.height );
    if ( src !== c ) { src.width = 1; src.height = 1; }
    src = n;
  }
  return null;
}
// 2026-12-15: the whole 3D view as she has it now (her angle, hidden parts, spread), on a light ground
const VIEW_LONG = 1280;
export function viewPicture( app, size = null ) {
  freeViewer( app ); // the corner model gives the 3D view back first
  const v = app.viewer;
  const w = size ? size.w : v && v.width, h = size ? size.h : v && v.height;
  if ( ! v || ! canTakeStill( app ) || ! ( w > 8 && h > 8 ) ) return null;
  // cut to what is on screen (every shown part's box, with a margin), so the bones fill the picture
  const cam = v.camera.clone();
  cam.aspect = w / h; cam.clearViewOffset(); cam.updateProjectionMatrix(); cam.updateMatrixWorld( true );
  const q = new THREE.Vector3();
  let u0 = Infinity, v0 = Infinity, u1 = - Infinity, v1 = - Infinity;
  for ( const P of ( v.parts ? v.parts.values() : [] ) ) {
    const mesh = P && P.mesh;
    if ( ! mesh || ! mesh.visible ) continue; // (the pale ones round "Only this" are on screen too)
    let o = mesh, shown = true;
    while ( o ) { if ( o.visible === false ) { shown = false; break; } o = o.parent; }
    if ( ! shown ) continue;
    const g = mesh.geometry;
    if ( ! g ) continue;
    if ( ! g.boundingBox ) g.computeBoundingBox();
    mesh.updateWorldMatrix( true, false );
    const bb = g.boundingBox;
    for ( const x of [ bb.min.x, bb.max.x ] ) for ( const y of [ bb.min.y, bb.max.y ] ) for ( const z of [ bb.min.z, bb.max.z ] ) {
      const c = q.set( x, y, z ).applyMatrix4( mesh.matrixWorld ).project( cam );
      if ( ! ( Number.isFinite( c.z ) && Math.abs( c.z ) <= 1 ) ) continue;
      const u = ( c.x + 1 ) / 2, vv = ( 1 - c.y ) / 2;
      u0 = Math.min( u0, u ); u1 = Math.max( u1, u ); v0 = Math.min( v0, vv ); v1 = Math.max( v1, vv );
    }
  }
  let crop = null;
  if ( u1 > u0 && v1 > v0 ) {
    const mu = ( u1 - u0 ) * 0.06, mv = ( v1 - v0 ) * 0.06;
    u0 = Math.max( 0, u0 - mu ); u1 = Math.min( 1, u1 + mu ); v0 = Math.max( 0, v0 - mv ); v1 = Math.min( 1, v1 + mv );
    const cw = ( u1 - u0 ) * w, ch = ( v1 - v0 ) * h;
    if ( cw > 24 && ch > 24 && ch / cw > 0.06 && ch / cw < 16 && ( u1 - u0 ) * ( v1 - v0 ) < 0.9 ) {
      const kk = VIEW_LONG / 1.5 / Math.max( cw, ch );
      crop = { crop: [ u0, v0, u1, v1 ], w: Math.max( 24, Math.round( cw * kk ) ), h: Math.max( 24, Math.round( ch * kk ) ), ratio: 1.5 };
    }
  }
  let out = null;
  takeStill( app, { w, h }, ( view ) => {
    const k = Math.min( 1, VIEW_LONG / Math.max( view.width, view.height ) );
    const c = document.createElement( 'canvas' );
    try {
      c.width = Math.max( 24, Math.round( view.width * k ) ); c.height = Math.max( 24, Math.round( view.height * k ) );
      const x = c.getContext( '2d' );
      paintAppBg( x, c.width, c.height );
      x.drawImage( view, 0, 0, view.width, view.height, 0, 0, c.width, c.height );
      out = canvasJpeg( c );
      return 'data:image/jpeg;base64,';
    } finally { c.width = 1; c.height = 1; }
  }, crop, true );
  if ( out ) { out.crop = crop ? crop.crop : [ 0, 0, 1, 1 ]; out.from = { w, h }; }
  return out;
}
// 2026-12-15: a photo from the camera or the library, made a JPEG no longer than PHOTO_LONG on its long side
const PHOTO_LONG = 1600;
export async function photoPicture( file ) {
  if ( ! file || ! /^image\//.test( file.type || 'image/' ) ) return null;
  const url = URL.createObjectURL( file );
  const img = new Image();
  try {
    img.src = url;
    if ( img.decode ) await img.decode(); else await new Promise( ( ok, no ) => { img.onload = ok; img.onerror = no; } );
    const iw = img.naturalWidth, ih = img.naturalHeight;
    if ( ! ( iw > 8 && ih > 8 ) || ih / iw > 16 || iw / ih > 16 ) return null;
    const k = Math.min( 1, PHOTO_LONG / Math.max( iw, ih ) );
    const c = document.createElement( 'canvas' );
    c.width = Math.max( 24, Math.round( iw * k ) ); c.height = Math.max( 24, Math.round( ih * k ) );
    const x = c.getContext( '2d' );
    x.fillStyle = '#ffffff'; x.fillRect( 0, 0, c.width, c.height ); // a see-through picture on white
    x.drawImage( img, 0, 0, c.width, c.height );
    const r = canvasJpeg( c );
    c.width = 1; c.height = 1;
    return r;
  } finally { URL.revokeObjectURL( url ); }
}
// the pictures of a page's boxes, read and decoded (for a picture of the page): id -> image
export async function picImages( notes, boxes ) {
  const out = new Map();
  for ( const b of boxes || [] ) {
    if ( ! b.pic || out.has( b.pic.id ) ) continue;
    const r = await notes.readBlob( b.pic.id );
    if ( ! r || ! r.jpeg ) continue;
    const url = bytesUrl( r.jpeg ), img = new Image();
    img.src = url;
    try { if ( img.decode ) await img.decode(); else await new Promise( ( ok, no ) => { img.onload = ok; img.onerror = no; } ); out.set( b.pic.id, img ); } catch ( e ) { /* left out */ }
    img.dataset.url = url;
  }
  return out;
}
// the places of a page's pictures (sheet px), where the rules are not drawn
export function picHoles( boxes ) {
  const out = [];
  for ( const b of boxes ) {
    if ( b && b.hlc && b.pic ) { const y = b.top ?? b.y; out.push( [ b.x, y, b.x + b.w, y + b.w * b.pic.ar ] ); }
    // a sticky note's paper hides the rules under it
    else if ( b && b.hlc && b.note && boxShown( b ) ) { const y = b.top ?? b.y; out.push( [ b.x, y, b.x + b.w, y + Math.max( b.hh || 3 * b.size, b.h || 0 ) ] ); }
  }
  return out;
}
const dropImages = ( m ) => { for ( const [ id, img ] of m ) { if ( PIC_KEEP.get( id )?.img === img ) continue; const u = img.dataset.url || img.src; img.removeAttribute( 'src' ); try { URL.revokeObjectURL( u ); } catch ( e ) { /* gone */ } } };
// 2026-12-17 (his ask: pictures must not blink in or go blank as she scrolls through her pages): the
// pictures of the last pages seen stay read and decoded, shared by the open page and the pages drawn
// next to it (a picture's id names its bytes for good: a new view is a new picture)
const PIC_KEEP = new Map(); // picture id -> { img, url, view }
const KEEP_PICS = 40;
function keepPic( id, img, url, view ) {
  PIC_KEEP.delete( id );
  PIC_KEEP.set( id, { img, url, view } );
  for ( const [ k, v ] of PIC_KEEP ) {
    if ( PIC_KEEP.size <= KEEP_PICS ) break;
    if ( current && current.picImgs.get( k ) === v.img ) continue; // on the open page
    PIC_KEEP.delete( k );
    v.img.removeAttribute( 'src' );
    try { URL.revokeObjectURL( v.url ); } catch ( e ) { /* gone */ }
  }
}
// a page's pictures, decoded, from what is kept (read once)
export async function keptPics( notes, boxes ) {
  const out = new Map();
  for ( const b of boxes || [] ) {
    if ( ! b.pic || out.has( b.pic.id ) ) continue;
    const id = b.pic.id, k = PIC_KEEP.get( id );
    if ( k ) { out.set( id, k.img ); continue; }
    let r = null;
    try { r = await notes.readBlob( id ); } catch ( e ) { r = null; }
    if ( ! r || ! ( r.jpeg instanceof Uint8Array ) ) continue;
    if ( PIC_KEEP.has( id ) ) { out.set( id, PIC_KEEP.get( id ).img ); continue; }
    const url = bytesUrl( r.jpeg ), img = new Image();
    img.src = url;
    img.dataset.url = url;
    try { await img.decode(); } catch ( e ) { URL.revokeObjectURL( url ); continue; }
    keepPic( id, img, url, okPicView( r.view ) ? r.view : null );
    out.set( id, img );
  }
  return out;
}

// One thumbnail of a stored page that has none (a blank, lined or grid page), made from its ink
// without opening it. Only while no note page is open (the two canvases are shared).
export async function makeThumb( notes, pageId ) {
  if ( current ) return null;
  const r = await notes.readPage( pageId );
  if ( current || ! r.header || r.header.bg.kind === 'view' ) return null;
  const pics = await picImages( notes, r.boxes || [] );
  if ( current ) { dropImages( pics ); return null; }
  const host = el( 'div' );
  const look = lookOf( r.header );
  let ink = null, url = null;
  try {
    ink = new Ink( host, { sheet: r.header.sheet, strokes: r.strokes.map( toInk ).filter( ( s ) => s.points.length ), marks: marksList( r.marks ),
      count: r.count, stamp: () => notes.stamp(), background: look, pencilSeen: true, finger: false,
      decor: ( c ) => paintBoxes( c, r.boxes || [], ruledLook( look ), pics ), ruleHoles: () => picHoles( r.boxes || [] ) } );
    url = ink.snapshot( 480, 'image/jpeg', 0.8 );
  } catch ( e ) { url = null; } finally { try { if ( ink ) { ink.o.onFinger = null; ink.release(); } } catch ( e ) { /* gone */ } dropImages( pics ); }
  if ( ! url || url.indexOf( 'data:image/jpeg' ) !== 0 ) return null;
  const bytes = dataUrlBytes( url );
  notes.writeThumb( pageId, notes.stamp(), bytes );
  return bytes;
}
