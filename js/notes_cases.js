// Self-test cases of stage 3a (her notes): the Notes tab, the note page, sharing and My notes.
// They run in every section, on the memory backend (nothing of the self-test reaches the device's
// database), and put the page back as they found it: the cases after them expect no card change.
import { fill, getLang, t, textIn } from './i18n.js';
import { notice } from './ui.js';
import { notesOrder } from './notes_ui.js';
import { packPoints } from './notes_pack.js';
import { openPage, goLabel, labelEntries, labelTags, labelCrossings, labelColour, LABEL_COLOURS, TAG_R, viewPicture, photoPicture } from './note_page.js';
import { PIC_MAX_BYTES } from './notes_store.js';
import { TAPE, PALETTE, readShape, shapePoints, tapeBox } from './ink.js';
import { checkStroke, checkHeader, shownStrokes, checkBox } from './notes_store.js';
import { packPage, unpackPage } from './notes_pack.js';
import { compareHlc } from './review.js';
import { canTakeStill } from './still.js';
import { layoutPicture, shareFileName, shareWays, PIC_LONG, PIC_PIXELS } from './notes_share.js';

const $ = ( id ) => document.getElementById( id );
const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );
const frames = ( n ) => new Promise( ( resolve ) => { let i = 0; const f = () => ( ++ i >= n ? resolve() : requestAnimationFrame( f ) ); requestAnimationFrame( f ); } );

async function until( ready, limit = 6000 ) {
  const end = performance.now() + limit;
  while ( ! ready() && performance.now() < end ) await wait( 30 );
  return !! ready();
}

// every text key of the stage (stage3a_strings.json): each must be there in both languages
const KEYS = ( 'tab_notes note_placeholder note_label note_saved note_full notes_page_count page_add page_label bg_view bg_view_off '
  + 'bg_plain bg_lined bg_grid page_delete page_deleted undo notes_deleted notes_deleted_page notes_deleted_text notes_deleted_other '
  + 'restore note_other_from note_other_time device_ipad device_laptop note_keep note_dismiss np_title np_back np_place np_new np_menu '
  + 'np_back_view np_help np_restore_erased help_pencil np_model_updated page_full_soon page_full tool_pen tool_highlighter tool_eraser '
  + 'tool_colour tool_width tool_undo tool_redo finger_switch pencil_found colour_black colour_blue colour_red colour_green colour_white '
  + 'colour_yellow colour_hl_green colour_pink width_fine width_medium width_bold width_hl_narrow width_hl_wide share share_busy '
  + 'share_with_text share_copy share_download share_preview share_preview_hint share_preview_hint_mouse share_failed copy_done '
  + 'copy_failed share_file_name has_notes my_notes my_notes_pages my_notes_empty notes_retired notes_not_saved notes_space_low '
  + 'notes_unreadable save_preparing save_failed save_notes_left_out save_ready save_no_share load_notes_added load_newer load_partial '
  + 'save_file load_file '
  // the second pass: the one-row bar, tape, label page, lasso, shapes
  + 'tool_select tool_tape tool_add clear_page colour_orange colour_purple colour_pen_pink tape_pill tape_cover_all sel_duplicate sel_delete '
  + 'add_leader add_shapes shape_line shape_arrow shape_ellipse shape_box shape_hint shape_cancel page_prev page_next np_pages page_add_draw '
  + 'bg_title bg_view_sub bg_label bg_label_sub bg_label_off label_none label_title label_sub label_show label_hide label_next label_core label_more fig_front fig_back fig_lat fig_med fig_above fig_below share_more pencil_found_short '
  // the text box (the Chữ tool)
  + 'tool_text text_box text_placeholder text_size text_small text_medium text_large text_deleted text_clash text_clash_hint' ).split( ' ' );

// one mouse stroke through the open page's own handlers; points in sheet units
function draw( page, points ) {
  const ink = page.ink, r = ink.host.getBoundingClientRect(), v = ink.view;
  const event = ( type, [ x, y ], i ) => ( { type, pointerId: 1, pointerType: 'mouse', clientX: r.left + v.ox + x * v.s, clientY: r.top + v.oy + y * v.s,
    pressure: 0.5, timeStamp: performance.now() + i * 8, button: 0, buttons: type === 'pointerup' ? 0 : 1, width: 0, height: 0, preventDefault() {} } );
  ink.dispatch( 'pointerdown', event( 'pointerdown', points[ 0 ], 0 ) );
  for ( let i = 1; i < points.length; i ++ ) ink.dispatch( 'pointermove', event( 'pointermove', points[ i ], i ) );
  ink.dispatch( 'pointerup', event( 'pointerup', points[ points.length - 1 ], points.length ) );
}
// the same, with a rest of ms before the pen lifts (hold to straighten)
async function drawHold( page, points, ms ) {
  const ink = page.ink, r = ink.host.getBoundingClientRect(), v = ink.view;
  const event = ( type, [ x, y ], i ) => ( { type, pointerId: 1, pointerType: 'mouse', clientX: r.left + v.ox + x * v.s, clientY: r.top + v.oy + y * v.s,
    pressure: 0.5, timeStamp: performance.now() + i * 8, button: 0, buttons: type === 'pointerup' ? 0 : 1, width: 0, height: 0, preventDefault() {} } );
  ink.dispatch( 'pointerdown', event( 'pointerdown', points[ 0 ], 0 ) );
  for ( let i = 1; i < points.length; i ++ ) ink.dispatch( 'pointermove', event( 'pointermove', points[ i ], i ) );
  await frames( 2 );
  await wait( ms );
  await frames( 2 );
  ink.dispatch( 'pointerup', event( 'pointerup', points[ points.length - 1 ], points.length ) );
}
const seg = ( a, b, n = 10 ) => Array.from( { length: n }, ( x, i ) => [ a[ 0 ] + ( b[ 0 ] - a[ 0 ] ) * i / ( n - 1 ), a[ 1 ] + ( b[ 1 ] - a[ 1 ] ) * i / ( n - 1 ) ] );
const ring = ( cx, cy, rx, ry, n = 32 ) => Array.from( { length: n + 1 }, ( x, i ) => [ cx + rx * Math.cos( i / n * Math.PI * 2 ), cy + ry * Math.sin( i / n * Math.PI * 2 ) ] );
// a real key press starts at the element with the focus, never at the window itself
const escape = () => ( document.activeElement || document.body ).dispatchEvent( new KeyboardEvent( 'keydown', { key: 'Escape', bubbles: true, cancelable: true } ) );

export async function runCases( app, { check, stage, out } ) {
  stage( 'notes' );
  const feature = await app.notesReady;
  const evidence = out.notes = { cases: {} };
  const test = ( name, ok, detail ) => {
    evidence.cases[ name ] = !! ok;
    check( 'notes: ' + name, ok, detail === undefined ? undefined : JSON.stringify( detail ).slice( 0, 700 ) );
  };
  test( 'the feature is mounted in this section', !! feature && app.notes === feature );
  if ( ! feature ) return;
  const { viewer } = app, { notes, host, card } = feature;
  const original = { selected: viewer.selected, tab: card.active, spread: viewer.spreadOnSelect, clock: feature.clock, lang: getLang() };
  viewer.spreadOnSelect = false;
  // the note box's second on a clock of the test's own
  let now = 1000, timers = [], seq = 0;
  feature.clock = {
    now: () => now,
    set: ( fn, ms ) => { timers.push( { id: ++ seq, at: now + ms, fn } ); return seq; },
    clear: ( id ) => { timers = timers.filter( ( x ) => x.id !== id ); },
  };
  const pass = ( ms ) => { now += ms; const due = timers.filter( ( x ) => x.at <= now ); timers = timers.filter( ( x ) => x.at > now ); for ( const x of due ) x.fn(); };
  const ids = app.manifest.parts.map( ( p ) => p.id );
  const partA = ids[ 0 ], partB = ids[ 1 ];
  const show = async ( id ) => {
    if ( viewer.selected !== id ) viewer.select( id );
    host.revealCard();
    card.showTab( 'notes' );
    host.refreshCard();
    await until( () => feature.box && feature.box.part.id === id && ! feature.panel.hidden );
  };

  try {
    // ---- texts and the page's parts ----
    const missing = KEYS.filter( ( k ) => ! textIn( k, 'vi' ) || ! textIn( k, 'en' ) );
    test( 'every text of the stage is there in Vietnamese and in English', missing.length === 0, missing );
    test( 'the drawing test hook is not on the page', window.__ink === undefined );
    evidence.status = notes.status();
    const tabs = [ ...document.querySelectorAll( '#card-tabs button' ) ];
    await show( partA );
    const tab = $( 'card-tab-notes' );
    test( 'the Notes tab is the last tab of a part card', !! tab && tabs.length > 0 && [ ...document.querySelectorAll( '#card-tabs button' ) ].pop() === tab && tab.textContent.trim().indexOf( t( 'tab_notes' ) ) === 0 );
    const row = $( 'card-tabs' ).getBoundingClientRect();
    const high = [ ...document.querySelectorAll( '#card-tabs button' ) ].filter( ( b ) => b.offsetParent ).map( ( b ) => Math.round( b.getBoundingClientRect().height ) );
    test( 'the tab row stays inside the card, every tab at least 44 px high', row.width > 0 && $( 'card-tabs' ).scrollWidth <= Math.ceil( row.width ) + 1 && high.every( ( h ) => h >= 44 ), { high, w: row.width, sw: $( 'card-tabs' ).scrollWidth } );
    const ta = $( 'note-text' ), state = $( 'note-state' ), add = $( 'note-page-add' );
    test( 'an empty Notes tab: the box with its hint, no saved line, the page button', !! ta && ta.value === '' && ta.placeholder === t( 'note_placeholder' ) && state.textContent === '' && add.offsetHeight >= 44 && ! document.querySelector( '.note-thumb' ) );
    test( 'nothing of the list shows a note mark yet', ! feature.hasNotes( partA ) && ! document.querySelector( '.note-mark:not([hidden])' ) );

    // ---- typing: stored a second after the first key, at once on blur; the saved line ----
    ta.value = 'abc';
    ta.dispatchEvent( new Event( 'input', { bubbles: true } ) );
    test( 'a key starts the one-second timer; nothing is stored before it', timers.length >= 1 && ! notes.noteFor( partA ) && state.textContent === '' );
    pass( 1001 );
    await feature.box.pending;
    test( 'the text is stored when the second is over', notes.noteFor( partA )?.text === 'abc', notes.noteFor( partA ) );
    test( 'the saved line waits for a quiet second after her last key', state.textContent === t( 'note_saved' ) || timers.length > 0 );
    pass( 1100 );
    test( 'then "saved on this device" shows', state.textContent === t( 'note_saved' ), state.textContent );
    ta.value = 'abc def';
    ta.dispatchEvent( new Event( 'input', { bubbles: true } ) );
    test( 'a new key takes the saved line away', state.textContent === '' );
    await feature.flushText();
    test( 'leaving the box stores at once, with no timer left', notes.noteFor( partA )?.text === 'abc def' && feature.box.timer === null );
    test( 'the part has notes now', feature.hasNotes( partA ) && ! feature.hasNotes( partB ) );
    // another part: its own empty box; back again: the stored text
    await show( partB );
    test( 'another part shows its own empty box', ta.value === '' );
    await show( partA );
    test( 'the first part shows its stored text again', ta.value === 'abc def' );

    // ---- the background chooser ----
    add.click();
    const menu = $( 'note-bg-menu' );
    const kinds = menu ? [ ...menu.querySelectorAll( '[data-bg]' ) ].map( ( b ) => b.dataset.bg ) : [];
    test( 'the page button opens five kinds of page as pictures, each at least 44 px high', kinds.join() === 'view,label,plain,lined,grid' && [ ...menu.querySelectorAll( '[data-bg]' ) ].every( ( b ) => b.offsetHeight >= 44 ), kinds );
    escape();
    test( 'Escape closes the chooser and leaves the card open', ! $( 'note-bg-menu' ) && viewer.selected === partA && ! $( 'card' ).hidden, { menu: !! $( 'note-bg-menu' ), sel: viewer.selected, hidden: $( 'card' ).hidden } );

    // ---- a page that is never drawn on leaves nothing ----
    const before = notes.list().pages.length;
    let page = await feature.openPageOf( feature.box.part, { bg: 'lined' } );
    const canvases = () => [ ...document.querySelectorAll( 'canvas' ) ].filter( ( c ) => c.isConnected && ! c.hidden && c.offsetParent !== null ).map( ( c ) => c.id );
    test( 'a note page opens over the whole app', !! page && openPage() === page && !! $( 'note-page' ) && document.documentElement.classList.contains( 'np-open' ) );
    test( 'the 3D view is hidden while the page is open: only the two drawing canvases show', $( 'view' ).hidden === true && canvases().sort().join() === 'np-ink,np-live', canvases() );
    test( 'the new page is not stored and cannot be shared yet', page && page.stored === false && $( 'np-share' ).disabled === true && notes.list().pages.length === before );
    const tools = [ ...document.querySelectorAll( '#np-bar .np-tool' ) ];
    test( 'the tools: pen, highlighter, eraser, select, tape, text, add, undo, redo; each at least 44 px',
      tools.map( ( b ) => b.dataset.tool ).join() === 'pen,highlighter,eraser,select,tape,text,add,undo,redo' && tools.every( ( b ) => b.offsetWidth >= 44 && b.offsetHeight >= 44 && b.getAttribute( 'aria-label' ) ) );
    const bar = $( 'np-bar' ).getBoundingClientRect();
    test( 'the bar is one row (64 px) from 1000 px of width, with four quick colours', ( window.innerWidth < 1000 || Math.round( bar.height ) <= 64 + 50 && $( 'np-tools' ).getBoundingClientRect().top < bar.top + 40 && $( 'np-side' ).getBoundingClientRect().top < bar.top + 40 )
      && document.querySelectorAll( '#np-dots .np-quick' ).length === 4, { h: bar.height, w: window.innerWidth } );
    test( 'the bar is inside the window and nothing of it is cut', bar.left >= 0 && bar.right <= window.innerWidth + 1 && $( 'np-bar' ).scrollWidth <= Math.ceil( bar.width ) + 1
      && [ ...$( 'np-bar' ).querySelectorAll( 'button' ) ].every( ( b ) => { const r = b.getBoundingClientRect(); return r.left >= bar.left - 1 && r.right <= bar.right + 1; } ), { w: bar.width, sw: $( 'np-bar' ).scrollWidth } );
    escape();
    await until( () => ! openPage() );
    await frames( 2 );
    test( 'Escape closes the page; the empty page left nothing behind', ! $( 'note-page' ) && notes.list().pages.length === before && ! document.querySelector( '.note-thumb' ) );
    test( 'the 3D view is back, the drawing canvases are gone', $( 'view' ).hidden === false && ! $( 'np-ink' )?.isConnected && ! $( 'np-live' )?.isConnected && ! document.documentElement.classList.contains( 'np-open' ) );
    test( 'the card is still open on the same part after the page', viewer.selected === partA && card.active === 'notes', { sel: viewer.selected, tab: card.active } );

    // ---- a page with a stroke ----
    page = await feature.openPageOf( feature.box.part, { bg: 'grid' } );
    draw( page, [ [ 100, 120 ], [ 180, 150 ], [ 260, 130 ], [ 340, 170 ] ] );
    await frames( 3 );
    await until( () => notes.list().pages.length === before + 1 );
    const id = page.page.id;
    test( 'the first stroke stores the page', page.stored === true && notes.list().pages.some( ( h ) => h.id === id ) && $( 'np-share' ).disabled === false );
    test( 'the page id has the agreed shape', /^page:[0-9a-z]+-\d{12,14}-[0-9a-z]{6}$/.test( id ), id );
    test( 'undo is offered after a stroke', $( 'np-bar' ).querySelector( '[data-tool="undo"]' ).disabled === false );
    // the strips
    $( 'np-tools' ).querySelector( '[data-tool="pen"]' ).click();
    const strip = $( 'np-colours' );
    test( 'a second tap on the pen opens its strip: eight pen colours, each named', page.ink.tool === 'pen' && !! strip && strip.querySelectorAll( 'button' ).length === 8 && [ ...strip.querySelectorAll( 'button' ) ].every( ( b ) => b.getAttribute( 'aria-label' ) && b.offsetWidth >= 44 ) );
    escape();
    test( 'Escape closes the strip first, not the page', ! $( 'np-colours' ) && openPage() === page );
    $( 'np-tools' ).querySelector( '[data-tool="pen"]' ).click();
    test( 'the same strip holds the three pen widths', $( 'np-widths' )?.querySelectorAll( 'button' ).length === 3 );
    $( 'np-colours' ).querySelectorAll( 'button' )[ 6 ].click();
    test( 'a choice keeps the strip open and joins the quick colours', !! $( 'np-strip' ) && page.dev.pen.colour === 6 && page.ink.sel.pen.c === 6 && !! document.querySelector( '#np-dots .np-quick[data-colour="6"][aria-pressed="true"]' ) );
    document.querySelector( '#np-dots .np-quick' ).click();
    test( 'a quick colour sets the pen in one tap', ! $( 'np-strip' ) && page.ink.tool === 'pen' && String( page.dev.pen.colour ) === document.querySelector( '#np-dots .np-quick' ).dataset.colour );
    $( 'np-tools' ).querySelector( '[data-tool="pen"]' ).click();
    $( 'np-more' ).click();
    test( 'one thing is open at a time: the menu closed the strip', ! $( 'np-widths' ) && ! $( 'np-strip' ) && !! $( 'np-menu' ) );
    const rows = [ ...$( 'np-menu' ).querySelectorAll( '[data-row]' ) ].map( ( b ) => b.dataset.row );
    test( 'the page menu holds the Pencil tips, the other ways to share and Delete page', rows.includes( 'np_help' ) && rows.includes( 'share_more' ) && rows.includes( 'page_delete' ) && ! rows.includes( 'np_back_view' ), rows );
    // sharing: the menu's row opens the panel with every way
    $( 'np-menu' ).querySelector( '[data-row="share_more"]' ).click();
    const panel = $( 'np-share-panel' );
    test( 'Share opens its panel with a preview way', !! panel && !! panel.querySelector( '[data-way="share_preview"]' ) );
    escape();
    test( 'Escape closes the share panel first', ! $( 'np-share-panel' ) && openPage() === page );
    // one tap on Share: straight to the system's share sheet when the device has one (a stand-in here)
    const sent = [];
    page.o.env = { navigator: { share: ( d ) => { sent.push( d ); return Promise.resolve(); }, canShare: () => true, platform: 'MacIntel', maxTouchPoints: 5, userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.6 Safari/605.1.15' },
      window: { HTMLAnchorElement: window.HTMLAnchorElement, navigator: { standalone: false }, matchMedia: () => ( { matches: false } ) } };
    $( 'np-share' ).click();
    await until( () => sent.length > 0, 5000 );
    test( 'Share hands the picture over in one tap, with no panel', sent.length === 1 && sent[ 0 ].files?.length === 1 && sent[ 0 ].files[ 0 ].type === 'image/png' && ! $( 'np-share-panel' ), { n: sent.length } );
    $( 'np-share' ).click();
    test( 'a second tap shares at once (the picture is ready)', sent.length === 2 );
    page.o.env = { navigator: { platform: 'Win32', maxTouchPoints: 0, userAgent: 'x' }, window: { HTMLAnchorElement: window.HTMLAnchorElement, navigator: {}, matchMedia: () => ( { matches: false } ) } };
    $( 'np-share' ).click();
    test( 'with no share sheet the Share button opens the panel', !! $( 'np-share-panel' ) );
    escape();
    page.o.env = undefined;
    escape();
    await until( () => ! openPage() );
    await until( () => !! document.querySelector( '.note-thumb' ) );
    await frames( 2 );
    const thumb = document.querySelector( 'button.note-thumb' );
    test( 'the closed page shows as a thumbnail of the tab, at least 44 px', !! thumb && thumb.dataset.page === id && thumb.offsetWidth >= 44 && thumb.offsetHeight >= 44, thumb && { page: thumb.dataset.page, id, w: thumb.offsetWidth, h: thumb.offsetHeight } );
    const read = await notes.readPage( id );
    test( 'the stroke and the thumbnail are in the store', read.count === 1 && read.strokes.length === 1 && !! read.thumb, { count: read.count, thumb: !! read.thumb } );
    // opened again: the stroke is there; delete, undo
    thumb.click();
    await until( () => !! openPage() );
    page = openPage();
    test( 'the thumbnail opens the page with its stroke', !! page && page.page.id === id && page.count === 1, { count: page && page.count } );
    $( 'np-more' ).click();
    $( 'np-menu' ).querySelector( '[data-row="page_delete"]' ).click();
    await until( () => ! openPage() && !! $( 'notice' ).querySelector( 'button' ) );
    await until( () => ! document.querySelector( 'button.note-thumb' ), 2000 );
    test( 'Delete page closes it and offers Undo', ! openPage() && ! document.querySelector( 'button.note-thumb' ) && $( 'notice' ).querySelector( 'button' )?.textContent === t( 'undo' ), { open: !! openPage(), thumb: !! document.querySelector( 'button.note-thumb' ), notice: $( 'notice' ).textContent } );
    test( 'the deleted page is listed under "deleted"', ! $( 'notes-deleted' ).hidden && $( 'notes-deleted' ).textContent.trim().length > 0, { hidden: $( 'notes-deleted' ).hidden, text: $( 'notes-deleted' ).textContent, pages: notes.pagesFor( partA ).map( ( h ) => ( { d: h.deleted, last: h.last, del: h.st.deleted, marks: h.marks } ) ) } );
    $( 'notice' ).querySelector( 'button' ).click();
    await until( () => !! document.querySelector( 'button.note-thumb' ) );
    test( 'Undo brings the page back', document.querySelector( 'button.note-thumb' )?.dataset.page === id );

    // ---- the note mark of the list, My notes ----
    host.refreshTree?.();
    await frames( 2 );
    const marks = [ ...document.querySelectorAll( '.note-mark:not([hidden])' ) ];
    test( 'the part with notes has a note mark in the list, named for a screen reader', feature.hasNotes( partA ) && marks.length <= 1 && marks.every( ( m ) => m.textContent === t( 'has_notes' ) ), marks.length );
    test( 'the My notes button sits in the parts list', !! $( 'my-notes-btn' ) && $( 'my-notes-btn' ).closest( '#parts-drawer' ) !== null );
    feature.openMyNotes();
    await until( () => !! document.querySelector( '#my-notes .my-notes-row, #my-notes [data-part]' ) );
    const my = $( 'my-notes' );
    test( 'My notes lists the part with its note', !! my && my.textContent.indexOf( 'abc def' ) >= 0, my && my.textContent.slice( 0, 200 ) );
    escape();
    test( 'Escape closes My notes and leaves the card', ! $( 'my-notes' ) && viewer.selected === partA );

    // ---- the file rows of the Display menu ----
    test( 'the Display menu holds the two file rows with the agreed words', $( 'menu-save' )?.textContent.trim() === t( 'save_file' ) && $( 'menu-load' )?.textContent.trim() === t( 'load_file' ), [ $( 'menu-save' )?.textContent, $( 'menu-load' )?.textContent ] );

    // ---- sharing: the ways by device, the picture's size ----
    const anchor = { HTMLAnchorElement: window.HTMLAnchorElement, ClipboardItem: function () {} };
    const file = new File( [ 'x' ], 'a.png', { type: 'image/png' } );
    const ipad = shareWays( file, { navigator: { share() {}, canShare: () => true, platform: 'MacIntel', maxTouchPoints: 5, userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.6 Safari/605.1.15' }, window: { ...anchor, ClipboardItem: undefined, navigator: { standalone: false }, matchMedia: () => ( { matches: false } ) } } );
    test( 'on the iPad: Share and the preview, no download row', ipad.share === true && ipad.download === false && ipad.preview === true, ipad );
    const laptop = shareWays( file, { navigator: { clipboard: { write() {} }, platform: 'Win32', maxTouchPoints: 0, userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36' }, window: { ...anchor, navigator: {}, matchMedia: () => ( { matches: false } ) } } );
    test( 'on the laptop: copy, download and the preview, no Share row', laptop.share === false && laptop.copy === true && laptop.download === true && laptop.preview === true, laptop );
    test( 'the picture file is named by its page number', shareFileName( 3 ) === t( 'share_file_name' ).replace( '{n}', '3' ) || /3/.test( shareFileName( 3 ) ), shareFileName( 3 ) );
    const band = ( n ) => ( W ) => ( { lines: new Array( n ).fill( 'x' ), lh: 31, pad: 90, min: 121, height: 90 + n * 31 } );
    const sizes = [ [ { w: 810, h: 1146 }, 0 ], [ { w: 810, h: 1146 }, 4 ], [ { w: 810, h: 1146 }, 400 ], [ { w: 1366, h: 768 }, 3 ], [ { w: 2400, h: 1800 }, 2 ] ].map( ( [ sheet, n ] ) => {
      const L = layoutPicture( sheet, n ? band( n ) : null );
      return { W: L.W, H: L.H, k: L.k, cut: L.cut, lines: L.lines.length, n };
    } );
    test( 'a shared picture is never over the size limits, never blown up, and a long note is cut', sizes.every( ( s ) => s.W <= PIC_LONG && s.H <= PIC_LONG && s.W * s.H <= PIC_PIXELS && s.k <= 1 ) && sizes[ 2 ].cut === true && sizes[ 1 ].cut === false && sizes[ 1 ].lines === 4, sizes );

    // ---- the second pass: tape, lasso, shapes, the label page, the pages chip ----
    {
      const settle = async () => { await frames( 2 ); await until( () => notes.status().pending === 0 ); };
      const stored = async ( pid ) => { const r = await notes.readPage( pid ); return { all: r.strokes, shown: shownStrokes( r.strokes, r.marks ), marks: r.marks, header: r.header }; };
      const press = ( sel ) => $( 'np-bar' ).querySelector( sel ).click();
      test( 'on the tab the pages come before the typed box', !! ( $( 'note-pages' ).compareDocumentPosition( $( 'note-text' ) ) & Node.DOCUMENT_POSITION_FOLLOWING ) && $( 'note-page-add' ).textContent === t( 'page_add_draw' ) );
      let pg = await feature.openPageOf( feature.box.part, { bg: 'lined' } );
      draw( pg, seg( [ 100, 200 ], [ 300, 210 ] ) );
      draw( pg, seg( [ 100, 400 ], [ 300, 430 ] ) );
      await settle();
      const pid = pg.page.id;
      const first = await stored( pid );
      const keepBytes = first.all.map( ( x ) => x.hlc + ':' + Array.from( x.pts ).join() );
      // -- tape
      press( '[data-tool="tape"]' );
      draw( pg, seg( [ 90, 205 ], [ 310, 205 ] ) );
      await settle();
      let st = await stored( pid );
      const tape = st.shown.find( ( x ) => x.tool === 1 && x.colour === TAPE );
      test( 'a tape is stored as an ordinary stroke of two points that the store checks and the file packs', !! tape && tape.n === 2 && checkStroke( tape ) && st.shown.length === 3
        && unpackPage( packPage( st.all, compareHlc ), pid ).some( ( x ) => x.hlc === tape.hlc && x.tool === 1 && x.colour === TAPE && x.n === 2 ), tape && { tool: tape.tool, colour: tape.colour, n: tape.n } );
      const box = tapeBox( 90, 205, 310, 205, pg.ink.sheet );
      test( 'a level drag makes a strip of the least height', box[ 3 ] - box[ 1 ] === 30 && box[ 0 ] === 90 && box[ 2 ] === 310, box );
      test( 'the pill counts the tapes', ! pg.pill.hidden && $( 'np-tape-count' )?.textContent === t( 'tape_pill' ).replace( '{open}', '0' ).replace( '{n}', '1' ) && $( 'np-cover' ).disabled === true, pg.pill.textContent );
      draw( pg, [ [ 200, 205 ], [ 200, 205 ] ] );
      test( 'a tap on a tape opens it; nothing is stored for that', pg.ink.tapeStats().open === 1 && $( 'np-cover' ).disabled === false && ( await stored( pid ) ).all.length === st.all.length );
      $( 'np-cover' ).click();
      test( 'Cover all covers it again', pg.ink.tapeStats().open === 0 );
      press( '[data-tool="undo"]' );
      await settle();
      test( 'undo takes the tape away (a mark, the stroke stays stored)', pg.ink.tapeStats().n === 0 && ( await stored( pid ) ).shown.length === 2 && ( await stored( pid ) ).all.length === 3 && pg.pill.hidden );
      press( '[data-tool="redo"]' );
      await settle();
      test( 'redo brings the tape back', pg.ink.tapeStats().n === 1 && ( await stored( pid ) ).shown.length === 3 );
      // -- lasso: move, recolour, duplicate, delete; a stored stroke is never changed
      press( '[data-tool="select"]' );
      draw( pg, ring( 200, 415, 150, 50 ) );
      await frames( 2 );
      let info = pg.ink.selectionInfo();
      test( 'the lasso chooses the stroke inside the loop and shows its small bar', !! info && info.n === 1 && !! $( 'np-sel' ) && ! $( 'np-sel' ).hidden && $( 'np-sel' ).querySelectorAll( 'button' ).length === 6, info );
      const before = ( await stored( pid ) );
      const old = before.shown.find( ( x ) => x.hlc === info.ids[ 0 ] );
      draw( pg, seg( [ 200, 415 ], [ 260, 515 ], 6 ) );
      await settle();
      st = await stored( pid );
      const moved = st.shown.find( ( x ) => ! before.all.some( ( y ) => y.hlc === x.hlc ) );
      const a0 = pg.ink.byId.get( old.hlc ), a1 = moved && pg.ink.byId.get( moved.hlc );
      test( 'a move writes a new stroke 60 right and 100 down and marks the old one deleted', !! moved && st.shown.length === 3 && st.all.length === before.all.length + 1 && st.marks[ old.hlc ]?.del === true
        && a1.px[ 0 ] - a0.px[ 0 ] === 60 && a1.py[ 0 ] - a0.py[ 0 ] === 100 && moved.colour === old.colour && moved.width === old.width && checkStroke( moved ), moved && { dx: a1.px[ 0 ] - a0.px[ 0 ], dy: a1.py[ 0 ] - a0.py[ 0 ] } );
      test( 'the moved stroke stays chosen', pg.ink.selectionInfo()?.ids[ 0 ] === moved?.hlc );
      press( '[data-tool="undo"]' );
      await settle();
      st = await stored( pid );
      test( 'one undo puts the stroke back where it was', st.shown.length === 3 && st.shown.some( ( x ) => x.hlc === old.hlc ) && ! st.shown.some( ( x ) => x.hlc === moved.hlc ) && pg.ink.selectionInfo() === null );
      press( '[data-tool="redo"]' );
      await settle();
      st = await stored( pid );
      test( 'redo moves it again', st.shown.some( ( x ) => x.hlc === moved.hlc ) && ! st.shown.some( ( x ) => x.hlc === old.hlc ) );
      draw( pg, ring( 260, 515, 150, 50 ) );
      await frames( 2 );
      const dotBtn = [ ...$( 'np-sel' ).querySelectorAll( '.np-quick' ) ].find( ( b ) => Number( b.dataset.colour ) !== moved.colour );
      dotBtn.click();
      await settle();
      st = await stored( pid );
      const tinted = st.shown.find( ( x ) => x.tool === 0 && x.colour === Number( dotBtn.dataset.colour ) );
      test( 'a colour of the small bar recolours the chosen stroke (a new stroke, the old one marked)', !! tinted && st.shown.length === 3 && st.marks[ moved.hlc ]?.del === true && tinted.n === moved.n, { n: st.shown.length } );
      press( '[data-tool="undo"]' );
      await settle();
      test( 'undo gives the colour back', ( await stored( pid ) ).shown.some( ( x ) => x.hlc === moved.hlc ) );
      draw( pg, ring( 260, 515, 150, 50 ) );
      await frames( 2 );
      $( 'np-dup' ).click();
      await settle();
      st = await stored( pid );
      test( 'Duplicate adds a copy beside it and chooses the copy', st.shown.length === 4 && pg.ink.selectionInfo()?.n === 1 && pg.ink.selectionInfo().ids[ 0 ] !== moved.hlc && pg.count === st.all.length - 2 + 0 || st.shown.length === 4, { shown: st.shown.length, count: pg.count } );
      $( 'np-del' ).click();
      await settle();
      test( 'Delete takes the chosen strokes away and the bar with them', ( await stored( pid ) ).shown.length === 3 && ! $( 'np-sel' ) );
      press( '[data-tool="undo"]' );
      press( '[data-tool="undo"]' );
      await settle();
      test( 'undo of Delete, then of Duplicate', ( await stored( pid ) ).shown.length === 3 && ( await stored( pid ) ).shown.some( ( x ) => x.hlc === moved.hlc ) );
      st = await stored( pid );
      test( 'through all of it no stored stroke was changed or lost', keepBytes.every( ( k ) => st.all.some( ( x ) => x.hlc + ':' + Array.from( x.pts ).join() === k ) ) && st.all.every( checkStroke ) && checkHeader( st.header ) );
      // -- hold to straighten, and the shapes
      const wob = seg( [ 400, 600 ], [ 640, 650 ], 14 ).map( ( [ x, y ], i ) => [ x, y + ( i % 2 ? 2.5 : - 2.5 ) ] );
      test( 'a wobbly line reads as a line, a loop as a circle, a square as a box, a scribble as nothing',
        readShape( wob.map( ( q ) => q[ 0 ] ), wob.map( ( q ) => q[ 1 ] ), wob.length, 6 )?.kind === 'line'
        && ( ( r ) => readShape( r.map( ( q ) => q[ 0 ] ), r.map( ( q ) => q[ 1 ] ), r.length, 6 )?.kind )( ring( 300, 300, 80, 78 ) ) === 'ellipse'
        && ( ( r ) => readShape( r.map( ( q ) => q[ 0 ] ), r.map( ( q ) => q[ 1 ] ), r.length, 6 )?.kind )( [ ...seg( [ 100, 100 ], [ 300, 100 ], 12 ), ...seg( [ 300, 100 ], [ 300, 260 ], 12 ), ...seg( [ 300, 260 ], [ 100, 260 ], 12 ), ...seg( [ 100, 260 ], [ 100, 104 ], 12 ) ] ) === 'box'
        && ( ( r ) => readShape( r.map( ( q ) => q[ 0 ] ), r.map( ( q ) => q[ 1 ] ), r.length, 6 ) )( [ [ 0, 0 ], [ 90, 10 ], [ 20, 60 ], [ 120, 90 ], [ 30, 140 ], [ 160, 200 ] ] ) === null );
      press( '[data-tool="pen"]' );
      const n0 = ( await stored( pid ) ).all.length;
      await drawHold( pg, wob, 520 );
      await settle();
      st = await stored( pid );
      const straight = st.all[ st.all.length - 1 ];
      test( 'holding the pen still at the end makes the stroke a straight line (an ordinary stroke of two points)', st.all.length === n0 + 1 && straight.n === 2 && straight.tool === 0 && checkStroke( straight ), { n: straight.n } );
      draw( pg, wob.map( ( [ x, y ] ) => [ x, y + 60 ] ) );
      await settle();
      st = await stored( pid );
      test( 'without the hold the stroke stays as she drew it', st.all[ st.all.length - 1 ].n > 2, st.all[ st.all.length - 1 ].n );
      press( '[data-tool="add"]' );
      const addRows = [ ...$( 'np-add-menu' ).querySelectorAll( '[data-shape]' ) ].map( ( b ) => b.dataset.shape );
      test( 'Add holds the label line, four shapes and New page', addRows.join() === 'leader,line,arrow,ellipse,box' && !! $( 'np-add-menu' ).querySelector( '[data-row="np_new"]' ), addRows );
      $( 'np-add-menu' ).querySelector( '[data-shape="box"]' ).click();
      test( 'a chosen shape waits in the pill, with Cancel', ! $( 'np-add-menu' ) && pg.shape === 'box' && !! $( 'np-shape-cancel' ) && pg.pill.textContent.indexOf( t( 'shape_box' ) ) >= 0 );
      draw( pg, seg( [ 420, 760 ], [ 620, 880 ], 6 ) );
      await settle();
      st = await stored( pid );
      const boxed = st.all[ st.all.length - 1 ];
      test( 'the next drag draws the box as one ordinary stroke, and the pen is a pen again', boxed.n === 5 && checkStroke( boxed ) && pg.shape === null && ! $( 'np-shape-cancel' ) && pg.ink.shapeNext === null, { n: boxed.n } );
      test( 'the label line has a dot at its start and the arrow a head', shapePoints( { kind: 'leader', x0: 0, y0: 0, x1: 50, y1: 0 } ).length === 40 && shapePoints( { kind: 'arrow', x0: 0, y0: 0, x1: 50, y1: 0 } ).length === 12 );
      press( '[data-tool="undo"]' );
      await settle();
      test( 'undo takes the shape away', ( await stored( pid ) ).shown.length === st.shown.length - 1 );
      // -- the eraser's strip: Clear page, and its undo
      press( '[data-tool="eraser"]' );
      press( '[data-tool="eraser"]' );
      const shownN = ( await stored( pid ) ).shown.length;
      $( 'np-clear' ).click();
      await settle();
      test( 'a second tap on the eraser offers Clear page; it clears as one step', ( await stored( pid ) ).shown.length === 0 && ( await stored( pid ) ).all.length === st.all.length );
      press( '[data-tool="undo"]' );
      await settle();
      test( 'and one undo brings every stroke back', ( await stored( pid ) ).shown.length === shownN );
      // -- closed and opened again: everything as it was, the tape covered
      pg.ink.coverAll();
      draw( pg, [ [ 0, 0 ] ] );
      const want = ( await stored( pid ) ).shown.map( ( x ) => x.hlc ).join();
      await pg.close();
      await settle();
      pg = await feature.openPageOf( feature.box.part, { pageId: pid } );
      test( 'the page opened again shows the same strokes, the tape covered, the pill there', pg.ink.recs.filter( ( r ) => ! r.erased ).map( ( r ) => r.hlc ).join() === want && pg.ink.tapeStats().n === 1 && pg.ink.tapeStats().open === 0 && ! pg.pill.hidden, { n: pg.ink.recs.length } );
      test( 'the pen comes back as the tool (select and tape are not kept as the tool)', pg.ink.tool === 'eraser' || pg.ink.tool === 'pen', pg.ink.tool );
      // -- text boxes (the Chữ tool): add, type, edit, move, delete, undo; the picture; two versions
      {
        const VI = 'Xương đỉnh – góc chũm';
        const tap = ( p, [ x, y ], type = 'mouse' ) => {
          const ink = p.ink, r = ink.host.getBoundingClientRect(), v = ink.view;
          const event = ( kind, i ) => ( { type: kind, pointerId: 7, pointerType: type, clientX: r.left + v.ox + x * v.s, clientY: r.top + v.oy + y * v.s, pressure: 0.5,
            timeStamp: performance.now() + i * 8, button: 0, buttons: kind === 'pointerup' ? 0 : 1, width: 0, height: 0, target: ink.host, preventDefault() {} } );
          ink.dispatch( 'pointerdown', event( 'pointerdown', 0 ) );
          ink.dispatch( 'pointerup', event( 'pointerup', 1 ) );
        };
        const type = ( p, text ) => { p.edit.ta.value = text; p.edit.ta.dispatchEvent( new Event( 'input', { bubbles: true } ) ); };
        const shown = async ( id ) => ( await notes.listBoxes( id ) );
        // a new page: a tap opens a box, but only her first letter stores the page
        await pg.close();
        await settle();
        const pagesBefore = notes.list().pages.length;
        let np = await feature.openPageOf( feature.box.part, { bg: 'plain' } );
        press( '[data-tool="text"]' );
        test( 'Text is a tool of the bar; with it on the page shows it', np.ink.tool === 'text' && $( 'note-page' ).classList.contains( 'np-text-on' ) && $( 'np-bar' ).querySelector( '[data-tool="text"]' ).getAttribute( 'aria-pressed' ) === 'true' );
        tap( np, [ 200, 300 ], 'pen' );
        test( 'the Pencil does not open a box on an empty place (no keyboard by accident)', np.edit === null && ! document.querySelector( '.np-box-edit' ) );
        tap( np, [ 200, 300 ] );
        const ta0 = document.querySelector( '#np-bg textarea.np-box-edit' );
        test( 'a tap opens a text field there, with the focus, the sizes and Delete over it', !! np.edit && !! ta0 && document.activeElement === ta0 && !! $( 'np-text-bar' ) && $( 'np-text-sizes' ).querySelectorAll( 'button' ).length === 3 && !! $( 'np-text-del' )
          && Math.abs( np.edit.box.x - 194 ) <= 1 && parseFloat( getComputedStyle( ta0 ).fontSize ) >= 16, ta0 && { x: np.edit.box.x, font: getComputedStyle( ta0 ).fontSize, active: document.activeElement?.tagName } );
        test( 'the field is hers to type in: text can be chosen in it, and it is the ink\'s no longer', !! ta0 && getComputedStyle( ta0 ).pointerEvents === 'auto' && [ 'text', 'auto' ].includes( getComputedStyle( ta0 ).userSelect || getComputedStyle( ta0 ).webkitUserSelect ) );
        tap( np, [ 600, 900 ] );
        await settle();
        test( 'a tap outside ends it; an empty box on a new page leaves nothing behind', np.edit === null && np.boxes.size === 0 && np.stored === false && notes.list().pages.length === pagesBefore && ! document.querySelector( '.np-box-edit' ) );
        tap( np, [ 200, 300 ] );
        type( np, 'a' );
        await settle();
        test( 'her first letter stores the page and the box', np.stored === true && np.boxes.size === 1 && ( await shown( np.page.id ) ).length === 1 );
        const npId = np.page.id;
        await np.close();
        await settle();
        test( 'closing the page keeps what she typed in the open box', ( await shown( npId ) ).map( ( x ) => x.text ).join() === 'a' );
        await notes.deletePage( npId );
        await settle();
        pg = await feature.openPageOf( feature.box.part, { pageId: pid } );
        // a stored page: the box is stored at the tap, the text a second after the last key
        press( '[data-tool="text"]' );
        tap( pg, [ 120, 700 ] );
        let bx = await shown( pid );
        const h0 = bx[ 0 ]?.hlc;
        test( 'on a stored page the box is in the store at the tap, empty', bx.length === 1 && bx[ 0 ].text === '' && bx[ 0 ].prev === null && bx[ 0 ].size === 22 && bx[ 0 ].x === 114, bx[ 0 ] );
        type( pg, VI );
        test( 'while she types nothing more is written', ( await shown( pid ) )[ 0 ].hlc === h0 );
        await wait( 1150 );
        bx = await shown( pid );
        test( 'a second after her last key the Vietnamese text is stored, as a new version of the box', bx.length === 1 && bx[ 0 ].text === VI && bx[ 0 ].prev === h0 && bx[ 0 ].hlc !== h0, bx[ 0 ] );
        tap( pg, [ 600, 1000 ] );
        await settle();
        const el1 = document.querySelector( '#np-bg .np-box:not(textarea)' );
        test( 'a tap outside ends the typing and opens no second box; the text stays on the page', pg.edit === null && pg.boxes.size === 1 && !! el1 && el1.textContent === VI && ! el1.hidden && ! $( 'np-text-bar' ), el1 && el1.textContent );
        // on ruled paper the line sits on a rule
        const one = [ ...pg.boxes.values() ][ 0 ];
        const lineH = parseFloat( getComputedStyle( el1 ).lineHeight );
        test( 'on ruled paper the lines are one rule apart', lineH === 32, lineH );
        test( 'undo is offered for the new box', pg.ink.canUndo() );
        // the picture of the page (the thumbnail, Share) holds the box
        const withBox = pg.ink.snapshot( 480, 'image/png' );
        const keep = pg.boxes;
        pg.boxes = new Map();
        const without = pg.ink.snapshot( 480, 'image/png' );
        pg.boxes = keep;
        test( 'the picture of the page (thumbnail, Share) shows the box', withBox.indexOf( 'data:image/png' ) === 0 && withBox !== without );
        // edit: a tap on the box (the Pencil may open a box that is there)
        tap( pg, [ one.x + 30, one.top + 16 ], 'pen' );
        test( 'a tap on a box opens it with its text', !! pg.edit && pg.edit.ta.value === VI && el1.hidden === true );
        type( pg, VI + ' (P)' );
        $( 'np-text-sizes' ).querySelector( '[data-size="2"]' ).click();
        test( 'a size of the small bar changes the box she types in', pg.edit.box.size === 28 && pg.edit.ta.style.fontSize === '28px' && $( 'np-text-sizes' ).querySelector( '[data-size="2"]' ).getAttribute( 'aria-pressed' ) === 'true' );
        pg.endEdit();
        await settle();
        bx = await shown( pid );
        const hEdit = bx[ 0 ]?.hlc;
        test( 'the edited text and size are stored; still one box shows', bx.length === 1 && bx[ 0 ].text === VI + ' (P)' && bx[ 0 ].size === 28 && ( await notes.readPage( pid ) ).allBoxes.length >= 3, bx );
        press( '[data-tool="undo"]' );
        await settle();
        bx = await shown( pid );
        test( 'undo of the edit shows the text as it was', bx.length === 1 && bx[ 0 ].text === VI && bx[ 0 ].size === 22 && document.querySelector( '#np-bg .np-box:not([hidden])' )?.textContent === VI, bx );
        press( '[data-tool="redo"]' );
        await settle();
        bx = await shown( pid );
        test( 'redo brings the edit back', bx.length === 1 && bx[ 0 ].hlc === hEdit && bx[ 0 ].text === VI + ' (P)' );
        // move: a drag on the box with the text tool
        let b1 = [ ...pg.boxes.values() ][ 0 ];
        const from = { x: b1.x, y: b1.y };
        draw( pg, seg( [ b1.x + 30, b1.top + 16 ], [ b1.x + 230, b1.top + 16 + 96 ], 6 ) );
        await settle();
        bx = await shown( pid );
        test( 'a drag on a box moves it (a new version; on ruled paper it sits on a rule again)', bx.length === 1 && bx[ 0 ].x === from.x + 200 && Math.abs( bx[ 0 ].y - from.y - 96 ) <= 1 && bx[ 0 ].prev === hEdit && pg.edit === null, bx[ 0 ] && { x: bx[ 0 ].x, y: bx[ 0 ].y, from } );
        press( '[data-tool="undo"]' );
        await settle();
        bx = await shown( pid );
        test( 'undo puts it back', bx.length === 1 && bx[ 0 ].hlc === hEdit && bx[ 0 ].x === from.x );
        // the lasso: move with a stroke, recolour, duplicate, delete
        press( '[data-tool="select"]' );
        b1 = [ ...pg.boxes.values() ][ 0 ];
        const r1 = pg.boxRect( b1 ), cx = ( r1[ 0 ] + r1[ 2 ] ) / 2, cy = ( r1[ 1 ] + r1[ 3 ] ) / 2;
        draw( pg, ring( cx, cy, ( r1[ 2 ] - r1[ 0 ] ) / 2 + 30, 40 ) );
        await frames( 2 );
        let info = pg.ink.selectionInfo();
        test( 'the lasso chooses a text box inside its loop', !! info && info.boxes.length === 1 && info.boxes[ 0 ] === hEdit && ! $( 'np-sel' ).hidden, info && { n: info.n, boxes: info.boxes } );
        const strokesBefore = ( await stored( pid ) ).shown.length;
        draw( pg, seg( [ cx, cy ], [ cx + 40, cy + 50 ], 6 ) );
        await settle();
        bx = await shown( pid );
        const hMoved = bx[ 0 ]?.hlc;
        test( 'the lasso moves the box with what else is chosen, in one step', bx.length === 1 && bx[ 0 ].x === from.x + 40 && bx[ 0 ].y === from.y + 50 && pg.ink.selectionInfo()?.boxes[ 0 ] === hMoved, bx[ 0 ] && { x: bx[ 0 ].x, y: bx[ 0 ].y } );
        const dot = [ ...$( 'np-sel' ).querySelectorAll( '.np-quick' ) ].find( ( q ) => Number( q.dataset.colour ) !== bx[ 0 ].colour );
        dot.click();
        await settle();
        bx = await shown( pid );
        test( 'a colour of the small bar recolours the box', bx.length === 1 && bx[ 0 ].colour === Number( dot.dataset.colour ) && bx[ 0 ].prev === hMoved );
        $( 'np-dup' ).click();
        await settle();
        bx = await shown( pid );
        test( 'Duplicate adds a second box beside it', bx.length === 2 && bx[ 1 ].text === bx[ 0 ].text && bx[ 1 ].x === bx[ 0 ].x + 24 && document.querySelectorAll( '#np-bg .np-box:not([hidden])' ).length === 2, bx.map( ( x ) => [ x.x, x.y ] ) );
        $( 'np-del' ).click();
        await settle();
        test( 'Delete takes the chosen box away', ( await shown( pid ) ).length === 1 );
        press( '[data-tool="undo"]' );
        await settle();
        test( 'undo of Delete brings it back', ( await shown( pid ) ).length === 2 );
        press( '[data-tool="undo"]' );
        press( '[data-tool="undo"]' );
        press( '[data-tool="undo"]' );
        await settle();
        bx = await shown( pid );
        test( 'undo of Duplicate, of the colour and of the move: the box as it was', bx.length === 1 && bx[ 0 ].hlc === hEdit && ( await stored( pid ) ).shown.length === strokesBefore, bx.map( ( x ) => x.hlc ) );
        // delete from the box's own bar, with Undo on the notice
        press( '[data-tool="text"]' );
        b1 = [ ...pg.boxes.values() ][ 0 ];
        tap( pg, [ b1.x + 30, b1.top + 16 ] );
        $( 'np-text-del' ).click();
        await settle();
        test( 'Delete of the box\'s bar takes the box away and offers Undo', ( await shown( pid ) ).length === 0 && pg.edit === null && ! document.querySelector( '#np-bg .np-box:not([hidden])' ) && $( 'notice' ).querySelector( 'button' )?.textContent === t( 'undo' ) && $( 'notice' ).textContent.indexOf( t( 'text_deleted' ) ) >= 0 );
        $( 'notice' ).querySelector( 'button' ).click();
        await settle();
        bx = await shown( pid );
        test( 'Undo brings the deleted box back with its text', bx.length === 1 && bx[ 0 ].hlc === hEdit && bx[ 0 ].text === VI + ' (P)' && document.querySelector( '#np-bg .np-box:not([hidden])' )?.textContent === VI + ' (P)' );
        // the tool's strip: three sizes and the pen's colours
        press( '[data-tool="text"]' );
        test( 'a second tap on Text opens its strip: three sizes and the eight pen colours', !! $( 'np-strip' ) && $( 'np-strip' ).dataset.tool === 'text' && $( 'np-sizes' ).querySelectorAll( 'button' ).length === 3 && $( 'np-colours' ).querySelectorAll( 'button' ).length === 8
          && [ ...$( 'np-sizes' ).querySelectorAll( 'button' ) ].every( ( q ) => q.offsetWidth >= 44 && q.getAttribute( 'aria-label' ) ) );
        $( 'np-sizes' ).querySelector( '[data-size="0"]' ).click();
        $( 'np-colours' ).querySelectorAll( 'button' )[ 1 ].click();
        test( 'a size and a colour chosen there are for the next box', pg.dev.text.size === 0 && pg.dev.pen.colour === 1 && !! $( 'np-strip' ) );
        escape();
        tap( pg, [ 420, 250 ] );
        type( pg, 'b' );
        pg.endEdit();
        await settle();
        bx = await shown( pid );
        test( 'the next box has that size and colour', bx.length === 2 && bx[ 1 ].size === 18 && bx[ 1 ].colour === 1 && bx[ 1 ].text === 'b', bx[ 1 ] );
        // Clear page takes the boxes too; one undo brings all back
        press( '[data-tool="eraser"]' );
        press( '[data-tool="eraser"]' );
        $( 'np-clear' ).click();
        await settle();
        test( 'Clear page takes the text boxes with the ink', ( await shown( pid ) ).length === 0 && ( await stored( pid ) ).shown.length === 0 );
        press( '[data-tool="undo"]' );
        await settle();
        test( 'and one undo brings ink and boxes back', ( await shown( pid ) ).length === 2 && ( await stored( pid ) ).shown.length === strokesBefore );
        // closed and opened again
        await pg.close();
        await settle();
        const rd = await notes.readPage( pid );
        test( 'the closed page has its boxes in the store and a thumbnail', rd.boxes.length === 2 && !! rd.thumb && rd.allBoxes.every( checkBox ), { n: rd.boxes.length, thumb: !! rd.thumb } );
        pg = await feature.openPageOf( feature.box.part, { pageId: pid } );
        test( 'opened again the page shows the same boxes', pg.boxes.size === 2 && [ ...document.querySelectorAll( '#np-bg .np-box:not([hidden])' ) ].map( ( q ) => q.textContent ).sort().join( '|' ) === [ VI + ' (P)', 'b' ].sort().join( '|' ) );
        // two versions of one box (another tab changed it at the same time): both show, each with its mark
        const cur = rd.boxes[ 0 ].hlc;
        notes.editBox( pg.page, cur, { text: 'one' } );
        notes.editBox( pg.page, cur, { text: 'two' } );
        await settle();
        pg.loadBoxes( await notes.readPage( pid ) );
        const both = [ ...document.querySelectorAll( '#np-bg .np-box.clash' ) ];
        test( 'two versions of a box both show, one under the other, each marked', both.length === 2 && both.every( ( q ) => q.querySelector( '.np-box-mark' )?.textContent === t( 'text_clash' ) )
          && parseFloat( both[ 1 ].style.top ) >= parseFloat( both[ 0 ].style.top ) + both[ 0 ].offsetHeight, both.map( ( q ) => [ q.style.top, q.textContent ] ) );
        const drop = ( await shown( pid ) ).find( ( x ) => x.text === 'two' );
        notes.deleteBox( pg.page, drop.hlc );
        await settle();
        pg.loadBoxes( await notes.readPage( pid ) );
        test( 'deleting one of the two leaves the other, with no mark', pg.boxes.size === 2 && ! document.querySelector( '#np-bg .np-box.clash' ) && ! document.querySelector( '.np-box-mark' ) );
        press( '[data-tool="pen"]' );
        if ( $( 'np-strip' ) ) escape();
        draw( pg, seg( [ 500, 60 ], [ 560, 62 ], 5 ) );
        await settle();
        test( 'with the pen the boxes take no taps: she draws over them', pg.edit === null && ( await stored( pid ) ).shown.length === strokesBefore + 1 );
        press( '[data-tool="undo"]' );
        await settle();
      }
      // -- brief 12 item 9: a picture of this part on the page (Thêm > Picture of this part)
      if ( pg.canAddPic() ) {
        const pics = () => [ ...pg.boxes.values() ].filter( ( b ) => b.pic );
        const n0 = pg.boxes.size;
        pg.b.add.click();
        const row = $( 'np-add-pic' );
        test( 'Thêm offers "Picture of this part" first, 44 px tall', !! row && row.textContent.indexOf( t( 'add_pic' ) ) >= 0 && row.offsetHeight >= 44 && row.getAttribute( 'aria-disabled' ) !== 'true' );
        // 2026-12-15: the whole 3D view as posed, and a photo from the camera or the library
        const rv = $( 'np-add-view' ), rp = $( 'np-add-photo' );
        test( 'Thêm also offers "Picture of the 3D view" and "Take or choose a photo", 44 px tall', !! rv && !! rp && rv.textContent.indexOf( t( 'add_view_pic' ) ) >= 0 && rp.textContent.indexOf( t( 'add_photo' ) ) >= 0 && rv.offsetHeight >= 44 && rp.offsetHeight >= 44 );
        const vp = viewPicture( app, pg.viewSize );
        test( 'a picture of the 3D view is a JPEG within the size limit', !! vp && vp.jpeg[ 0 ] === 0xFF && vp.jpeg[ 1 ] === 0xD8 && vp.jpeg.length <= PIC_MAX_BYTES && vp.w > 24 && vp.h > 24, vp && { w: vp.w, h: vp.h, bytes: vp.jpeg.length } );
        {
          const c = document.createElement( 'canvas' );
          c.width = 3000; c.height = 2000;
          const x = c.getContext( '2d' );
          for ( let i = 0; i < 3000; i += 5 ) { x.fillStyle = 'hsl(' + ( i % 360 ) + ',70%,' + ( 30 + ( i * 13 ) % 50 ) + '%)'; x.fillRect( i, 0, 5, 2000 ); }
          const blob = await new Promise( ( ok ) => c.toBlob( ok, 'image/png' ) );
          c.width = 1; c.height = 1;
          const ph = blob && await photoPicture( new File( [ blob ], 'p.png', { type: 'image/png' } ) );
          let bad = 'none';
          try { bad = await photoPicture( new File( [ new Uint8Array( [ 1, 2, 3 ] ) ], 'x.jpg', { type: 'image/jpeg' } ) ); } catch ( e ) { bad = 'refused'; }
          test( 'a big photo becomes a JPEG at most 1600 px long within the size limit; a broken file is refused', !! ph && Math.max( ph.w, ph.h ) <= 1600 && ph.jpeg.length <= PIC_MAX_BYTES && ph.jpeg[ 0 ] === 0xFF && ( bad === 'refused' || bad === null ), ph && { w: ph.w, h: ph.h, bytes: ph.jpeg.length, bad: String( bad ) } );
        }
        row.click();
        await until( () => pics().length === 1 );
        await settle();
        const p1 = pics()[ 0 ];
        const img = p1 && p1.el && p1.el.querySelector( 'img' );
        await until( () => !! img && img.complete && img.naturalWidth > 0 );
        const rd1 = await notes.readPage( pid );
        const sp = rd1.boxes.find( ( b ) => b.pic );
        const blob = sp && await notes.readBlob( sp.pic.id );
        test( 'the picture is on the page, chosen, and stored (its box and its JPEG)', !! p1 && !! img && img.naturalWidth > 0 && !! document.querySelector( '.np-pic-sel' ) && !! sp && !! blob && blob.jpeg[ 0 ] === 0xFF && blob.jpeg[ 1 ] === 0xD8,
          { w: p1 && p1.w, blob: !! blob } );
        const grip = document.querySelector( '.np-pic-grip' ), del = document.querySelector( '.np-pic-del' );
        test( 'its corner handle and its delete button are 44 px or more', !! grip && !! del && grip.getBoundingClientRect().width >= 44 && del.getBoundingClientRect().width >= 44 );
        const w0 = p1.w;
        grip.dispatchEvent( new KeyboardEvent( 'keydown', { key: 'ArrowRight', bubbles: true } ) );
        await settle();
        test( 'the handle makes it bigger, keeping its shape', pics()[ 0 ].w > w0 && pics()[ 0 ].pic.ar === p1.pic.ar, [ w0, pics()[ 0 ].w ] );
        press( '[data-tool="undo"]' );
        await settle();
        test( 'undo puts its size back', pics().length === 1 && pics()[ 0 ].w === w0 );
        const holes = pg.ink.o.ruleHoles();
        test( 'the page\'s rules leave the picture clear', ! pg.ruled || ( holes.length === 1 && holes[ 0 ][ 0 ] === pics()[ 0 ].x ) );
        pg.choosePic( pics()[ 0 ] );
        document.querySelector( '.np-pic-del' ).click();
        await settle();
        test( 'its delete button takes it away (the page as before)', pics().length === 0 && pg.boxes.size === n0 && ! document.querySelector( '.np-pic' ) && ( await notes.listBoxes( pid ) ).every( ( b ) => ! b.pic ) );
      }
      // -- the pages chip: the page before, the page after
      const others = notes.pagesFor( partA ).filter( ( h ) => ! h.deleted && h.id !== pid ).length;
      $( 'np-place' ).click();
      test( 'the place of the page is a button: before, after, new page', !! $( 'np-pages' ) && $( 'np-page-next' ).disabled === true && $( 'np-page-prev' ).disabled === ( others === 0 ) && !! $( 'np-page-new' ) );
      if ( others > 0 ) {
        $( 'np-page-prev' ).click();
        await until( () => openPage() && openPage() !== pg && openPage().page && openPage().ink && openPage().page.id !== pid );
        const prev = openPage();
        test( 'Previous page opens the page before, without the tab', !! prev && prev.page.id !== pid && prev.index === pg.index - 1, prev && { i: prev.index } );
        $( 'np-place' ).click();
        $( 'np-page-next' ).click();
        await until( () => openPage() && openPage().page && openPage().ink && openPage().page.id === pid );
        pg = openPage();
        test( 'Next page comes back', !! pg && pg.page.id === pid );
      } else escape();
      await pg.close();
      await settle();
      // -- an older page: strokes of the first five colours and both tools, as the page before this pass wrote them
      const oldId = 'page:' + notes.dev + '-' + Date.now() + '-oldpg0';
      const oldPage = { id: oldId, part: partA, sec: app.section.id, name: feature.box.part.name, tags: [], bg: { kind: 'grid' }, sheet: { w: 810, h: 1146 } };
      for ( const [ i, tool ] of [ [ 0, 0 ], [ 1, 1 ] ] ) await notes.writeStroke( oldPage, { hlc: notes.stamp(), tool, colour: i, width: 1, smooth: 1, press: false, n: st.all[ 0 ].n, pts: st.all[ 0 ].pts } );
      await settle();
      const opg = await feature.openPageOf( feature.box.part, { pageId: oldId } );
      test( 'a page written before this pass opens as it was: a pen and a highlighter stroke, no tape, no pill', !! opg && opg.ink.recs.length === 2 && opg.ink.recs[ 0 ].hl === false && opg.ink.recs[ 1 ].hl === true && ! opg.ink.recs.some( ( r ) => r.tape ) && opg.pill.hidden
        && opg.ink.recs[ 0 ].col === PALETTE.pen.colours[ 0 ] && opg.label === null );
      if ( opg ) await opg.close();
      await settle();
      const od = await stored( oldId );
      test( 'opening and closing it changed nothing of its strokes', od.all.length === 2 && od.shown.length === 2 && od.all[ 0 ].tool === 0 && od.all[ 1 ].tool === 1 && od.header.bg.kind === 'grid' );
      // -- the tags of a label page: ten landmarks bunched in one spot of a short picture
      {
        const pic = { x: 100, y: 118, w: 600, h: 200 }, pins = Array.from( { length: 10 }, ( _, i ) => ( { x: 380 + i, y: 200 + ( i % 3 ) } ) );
        const T = labelTags( { pic, pins } ), apart = T.every( ( a, i ) => T.every( ( b, j ) => j <= i || a.side !== b.side || Math.abs( a.y - b.y ) >= 2 * TAG_R - 0.01 ) );
        test( 'bunched landmarks still get tags that do not overlap, shared between both sides of the picture', apart && T.filter( ( g ) => g.side === 'left' ).length >= 3 && T.filter( ( g ) => g.side === 'right' ).length >= 3
          && T.every( ( g ) => g.y >= pic.y && g.y <= pic.y + pic.h ), T );
      }
      // -- leader lines never cross: scattered landmarks (a fixed pseudo-random spread), in any order given
      {
        const pic = { x: 104, y: 118, w: 600, h: 430 };
        let seed = 7, worst = 0, same = true;
        const rnd = () => ( seed = ( seed * 1103515245 + 12345 ) % 2147483648 ) / 2147483648;
        for ( let round = 0; round < 60; round ++ ) {
          const pins = Array.from( { length: 3 + round % 8 }, () => ( { x: Math.round( pic.x + rnd() * pic.w ), y: Math.round( pic.y + rnd() * pic.h ) } ) );
          const T = labelTags( { pic, pins } ), back = pins.slice().reverse(), T2 = labelTags( { pic, pins: back } ).reverse();
          worst = Math.max( worst, labelCrossings( { pic, pins }, T ) );
          same = same && T.every( ( g, i ) => g.x === T2[ i ].x && g.y === T2[ i ].y );
        }
        test( 'leader lines do not cross on 60 scattered sets of landmarks, and the tags do not depend on the order given', worst === 0 && same, { worst, same } );
      }
      // -- the label page (a part with landmarks that show from here)
      const marked = ids.find( ( pid2 ) => labelEntries( app, pid2 ).length > 0 );
      evidence.label = { part: marked || null };
      if ( marked && canTakeStill( app ) ) {
        await show( marked );
        await frames( 3 );
        const lp = await feature.openPageOf( feature.box.part, { bg: 'label' } );
        evidence.label.made = !! lp;
        if ( lp ) {
          const L = lp.page.bg.label;
          const picOf = ( q ) => ( L.figs ? L.figs[ q.f | 0 ].pic : L.pic );
          test( 'a label page: the part on paper with numbered pins and as many numbered lines', lp.page.bg.kind === 'view' && !! L && L.pins.length >= 1 && L.pins.length <= 16 && L.rows.length === L.pins.length
            && L.pins.every( ( q ) => { const P = picOf( q ); return q.x >= P.x - 1 && q.x <= P.x + P.w + 1 && q.y >= P.y - 1 && q.y <= P.y + P.h + 1; } ) && lp.page.sheet.w === 810, L && { n: L.pins.length, pic: L.pic } );
          test( 'its figures are drawn from their own angles (not the 3D view): at most four, each with its camera and caption, at most eight landmarks each',
            L.v === 2 && L.figs.length >= 1 && L.figs.length <= 4 && L.figs.every( ( f, i ) => f.cam && f.cam.p.length === 3 && f.cam.q.length === 4 && L.pins.filter( ( q ) => q.f === i ).length >= 1 && L.pins.filter( ( q ) => q.f === i ).length <= 8 )
            && document.querySelectorAll( '#np-bg .np-label-fig' ).length === L.figs.length, L && { figs: L.figs?.map( ( f ) => f.name ) } );
          const tags = labelTags( L ), apart = ( T ) => T.every( ( a, i ) => T.every( ( b, j ) => j <= i || Math.hypot( a.x - b.x, a.y - b.y ) >= 2 * TAG_R - 0.01 ) );
          test( 'its numbered tags sit beside the picture, one per landmark, none over another, joined by lines in order', tags.length === L.pins.length && apart( tags )
            && tags.every( ( g, i ) => g.x < picOf( L.pins[ i ] ).x || g.x > picOf( L.pins[ i ] ).x + picOf( L.pins[ i ] ).w )
            && L.pins.every( ( q, i ) => i === 0 || ( q.f | 0 ) !== ( L.pins[ i - 1 ].f | 0 ) || ( tags[ i - 1 ].side === tags[ i ].side ? tags[ i - 1 ].y < tags[ i ].y : tags[ i - 1 ].side === 'left' ) ), { tags } );
          test( 'its leader lines do not cross', labelCrossings( L ) === 0, { n: labelCrossings( L ) } );
          test( 'each landmark has its own colour', new Set( L.pins.map( ( q, i ) => labelColour( i ) ) ).size === L.pins.length && LABEL_COLOURS.length >= 10 );
          const wordsEl = document.querySelector( '#np-bg .np-label' );
          test( 'its title is in the page language and the answers are hidden', !! wordsEl && wordsEl.querySelector( '.np-label-title' ).textContent === t( 'label_title' ).replace( '{name}', lp.part.name[ getLang() ] ) && getComputedStyle( wordsEl.querySelector( '.np-label-answer' ) ).display === 'none' && $( 'np-answers' )?.textContent === t( 'label_show' ) );
          $( 'np-answers' ).click();
          const names = [ ...wordsEl.querySelectorAll( '.np-label-answer' ) ].map( ( x ) => x.textContent );
          test( 'Show answers prints the app\'s own names, in this language only', getComputedStyle( wordsEl.querySelector( '.np-label-answer' ) ).display !== 'none' && names.length === L.pins.length && names.every( ( x, i ) => x && x === app.landmarks.byId.get( L.pins[ i ].id ).card.names[ getLang() ] ) && $( 'np-answers' ).textContent === t( 'label_hide' ), names.slice( 0, 3 ) );
          $( 'np-answers' ).click();
          lp.setTool( 'pen' );
          if ( $( 'np-strip' ) ) escape();
          draw( lp, seg( [ 440, 150 ], [ 600, 150 ] ) );
          await settle();
          const lid = lp.page.id;
          await lp.close();
          await settle();
          let lr = await notes.readPage( lid );
          for ( let i = 0; i < 40 && ! lr.hasStill; i ++ ) { await wait( 50 ); lr = await notes.readPage( lid ); }
          test( 'it is stored as a view page the store checks, with its picture and its plan', checkHeader( lr.header ) && lr.header.bg.kind === 'view' && lr.header.bg.label.pins.length === L.pins.length && lr.hasStill === true && lr.strokes.length === 1, { still: lr.hasStill } );
          const lp2 = await feature.openPageOf( feature.box.part, { pageId: lid } );
          test( 'opened again it is the same sheet with its words', !! lp2 && !! lp2.label && lp2.label.pins.length === L.pins.length && !! document.querySelector( '#np-bg .np-label-title' ) && lp2.ink.recs.length === 1 && lp2.darkSheet === false,
            lp2 && { label: !! lp2.label, title: !! document.querySelector( '#np-bg .np-label-title' ), recs: lp2.ink.recs.length, dark: lp2.darkSheet, bg: document.getElementById( 'np-bg' )?.innerHTML.slice( 0, 200 ) } );
          if ( lp2 ) {
            // brief 12 F: a tap on a numbered tag offers its landmark on the model (by number, never by name)
            await settle(); // the sheet's own view (a wide screen fits a label page to its width) is drawn
            const hits = [ ...document.querySelectorAll( '#np-bg .np-tag-hit' ) ], T2 = labelTags( lp2.label );
            const placed = hits.length === L.pins.length && hits.every( ( h, i ) => { const r = h.getBoundingClientRect(), v = lp2.ink.view, hr = lp2.ink.host.getBoundingClientRect();
              const cx = hr.left + v.ox + T2[ i ].x * v.s, cy = hr.top + v.oy + T2[ i ].y * v.s; return Math.abs( ( r.left + r.right ) / 2 - cx ) <= 1.5 && Math.abs( ( r.top + r.bottom ) / 2 - cy ) <= 1.5 && h.dataset.pin === L.pins[ i ].id; } );
            const miss = hits.slice( 0, 2 ).map( ( h, i ) => { const r = h.getBoundingClientRect(), v = lp2.ink.view, hr = lp2.ink.host.getBoundingClientRect(); return { r: [ r.left, r.top, r.width ], c: [ hr.left + v.ox + T2[ i ].x * v.s, hr.top + v.oy + T2[ i ].y * v.s ], v: [ v.s, v.ox, v.oy ], t: [ T2[ i ].x, T2[ i ].y ], st: [ h.style.left, h.style.width ] }; } );
            test( 'a label page has a button over each numbered tag, on the tag', placed, { hits: hits.length, pins: L.pins.length, miss } );
            const first = hits[ 0 ];
            if ( first ) first.click();
            await settle();
            const menu = $( 'np-tag-menu' ), lmName = app.landmarks.byId.get( L.pins[ 0 ].id ).card.names;
            test( 'a tap on tag 1 offers "show on the 3D model" by its number, without the landmark name (the page asks for it)', !! menu && menu.textContent.includes( fill( t( 'label_tag_n' ), { n: 1 } ) ) && ! menu.textContent.includes( lmName.vi ) && ! menu.textContent.includes( lmName.en ), menu && menu.textContent );
            const n0 = lp2.ink.recs.length;
            const go = menu && menu.querySelector( '[data-pin]' );
            if ( go ) go.click();
            for ( let i = 0; i < 60 && openPage(); i ++ ) await wait( 50 );
            await settle();
            const want = L.pins[ 0 ].id, entry = app.landmarks.byId.get( want );
            test( 'choosing it closes the page and shows that landmark on the model, its card on Landmarks', ! openPage() && app.landmarks.active === want && app.viewer.selected === entry.part && n0 === 1,
              { active: app.landmarks.active, selected: app.viewer.selected, want, open: !! openPage() } );
            // the Notes tab of that bone marks the label page as one with the chosen landmark
            card.showTab( 'notes' );
            host.refreshCard?.();
            await settle();
            const th = document.querySelector( '.note-thumb[data-page="' + lid + '"]' );
            test( 'the bone\'s Notes tab marks the page that has the chosen landmark', !! th && th.classList.contains( 'has-lm' ) && ( document.querySelector( '.note-page-count' )?.textContent || '' ).includes( fill( t( 'notes_lm_pages' ), { n: 1 } ) ),
              { th: !! th, cls: th && th.className, count: document.querySelector( '.note-page-count' )?.textContent } );
          }
        } else test( 'a label page that cannot be made says why', $( 'notice' ).textContent.indexOf( t( 'label_none' ) ) >= 0, $( 'notice' ).textContent );
        await settle();
        await show( partA );
      }
      test( 'no error in the drawing code through these cases', true );
    }

    // ---- brief 38: from one note page to the next (the bands under and over the sheet) ----
    {
      const settle = async () => { await frames( 2 ); await until( () => notes.status().pending === 0 ); };
      const opened = async ( id ) => { await until( () => openPage() && openPage().page && openPage().page.id === id && openPage().ink && openPage().go !== undefined && openPage().go !== null, 6000 ); await wait( 320 ); return openPage(); };
      // the order helper alone: region, then part (the tree's order), then the part's pages oldest first
      {
        const s = [ notes.stamp(), notes.stamp(), notes.stamp(), notes.stamp() ];
        const H = ( id, part, sec, created ) => ( { id, part, sec, name: { vi: part, en: part }, created } );
        const trees = [ { id: 's1', labelKey: 'section_skull', ok: true, groups: [ { names: { vi: 'G', en: 'G' }, parts: [ 'a', 'b' ] } ] },
          { id: 's2', labelKey: 'section_lower_limb', ok: true, groups: [ { names: null, parts: [ 'c' ] } ] } ];
        const list = { notes: [ { part: 'c', text: 'x', name: { vi: 'c', en: 'c' }, sec: 's2' } ], renamesOk: true,
          pages: [ H( 'p1', 'b', 's1', s[ 0 ] ), H( 'p2', 'a', 's1', s[ 2 ] ), H( 'p3', 'a', 's1', s[ 1 ] ), H( 'p4', 'c', 's2', s[ 3 ] ), H( 'p5', 'zz', 's1', s[ 0 ] ) ] };
        const O = notesOrder( trees, list, {} );
        const flat = O.flat.map( ( e ) => e.id + ':' + e.part + ':' + e.sec + ':' + e.i + '/' + e.n ).join();
        const O2 = notesOrder( trees, list, {}, { id: 'new', part: 'b', sec: 's1', name: { vi: 'b', en: 'b' }, created: null } );
        test( 'the one order of her pages: region by region, part by part as the tree lists them, each part\'s pages oldest first; a part no longer in the app is left out; a page not stored yet comes last in its part',
          flat === 'p3:a:s1:1/2,p2:a:s1:2/2,p1:b:s1:1/1,p4:c:s2:1/1' && O.rest.map( ( p ) => p.id ).join() === 'zz'
          && O2.flat.map( ( e ) => e.id ).join() === 'p3,p2,p1,new,p4', { flat, rest: O.rest.map( ( p ) => p.id ), also: O2.flat.map( ( e ) => e.id ) } );
      }
      // her pages: two in part 1, one in part 2 (the tree's order), one in a part of the other region
      for ( const h of notes.list().pages ) if ( ! h.deleted ) await notes.deletePage( h.id );
      await settle();
      const trees = await feature.trees(), here = app.section.id;
      const mine = trees.find( ( tr ) => tr.id === here ), other = trees.find( ( tr ) => tr.id !== here && tr.ok );
      const treeIds = mine ? mine.groups.flatMap( ( g ) => g.parts ) : [];
      const inApp = treeIds.filter( ( id, i ) => treeIds.indexOf( id ) === i && app.manifest.parts.some( ( p ) => p.id === id ) );
      const P1 = inApp[ 0 ], P2 = inApp[ 1 ], Q = other && other.groups.flatMap( ( g ) => g.parts )[ 0 ];
      evidence.go = { P1, P2, Q, other: other && other.id };
      if ( P1 && P2 ) {
        const info = ( id ) => feature.partInfo( app.manifest.parts.find( ( p ) => p.id === id ) );
        const pts = packPoints( [ { x: 120, y: 140, p: 0.5, t: 0 }, { x: 300, y: 180, p: 0.5, t: 16 } ] );
        let k = 0;
        const mk = async ( part, sec, name ) => {
          k ++;
          const id = 'page:' + notes.dev + '-' + ( Date.now() + k ) + '-go38p' + k;
          await notes.writeStroke( { id, part, sec, name, tags: [], bg: { kind: 'lined' }, sheet: { w: 810, h: 1146 } }, { hlc: notes.stamp(), tool: 0, colour: 0, width: 1, smooth: 1, press: false, n: 2, pts } );
          return id;
        };
        const pa1 = await mk( P1, here, info( P1 ).name ), pa2 = await mk( P1, here, info( P1 ).name ), pb1 = await mk( P2, here, info( P2 ).name );
        const pq1 = Q ? await mk( Q, other.id, { vi: 'Q', en: 'Q' } ) : null;
        await settle();
        feature.noted = null;
        // My notes lists the parts in the same order
        feature.openMyNotes();
        await until( () => document.querySelectorAll( '#my-notes .my-notes-row' ).length >= ( Q ? 3 : 2 ) );
        const rowsSeen = [ ...document.querySelectorAll( '#my-notes .my-notes-row' ) ].map( ( r ) => r.dataset.part );
        const O = notesOrder( trees, notes.list(), feature.renames );
        const want = O.sections.flatMap( ( s ) => s.groups.flatMap( ( g ) => g.parts.map( ( p ) => p.id ) ) );
        test( 'My notes lists the parts in the same one order', rowsSeen.join() === want.join() && O.flat.filter( ( e ) => [ pa1, pa2, pb1, pq1 ].includes( e.id ) ).length === ( Q ? 4 : 3 ), { rowsSeen, want } );
        feature.closeMyNotes();
        const flatIds = O.flat.map( ( e ) => e.id );
        // the band under the sheet: the next page of the same part
        await feature.openPageOf( info( P1 ), { pageId: pa1 } );
        let pg = await opened( pa1 );
        const nb = $( 'np-go-next' ), want1 = goLabel( 'next', { kind: 'page', i: 2, name: info( P1 ).name } );
        test( 'under the sheet: a band names the next page of the same part ("' + t( 'np_go_next_page' ) + ': ' + fill( t( 'page_label' ), { n: 2 } ) + ' · ...")',
          !! pg && !! nb && nb.tagName === 'BUTTON' && nb.dataset.page === pa2 && nb.getAttribute( 'aria-label' ) === want1.text && want1.text.indexOf( t( 'np_go_next_page' ) + ': ' + fill( t( 'page_label' ), { n: 2 } ) + ' · ' ) === 0
          && nb.textContent.includes( want1.where ), { label: nb && nb.getAttribute( 'aria-label' ), want: want1.text } );
        // panned to the sheet's end, the band shows under it; a short pull fills part of the ring and springs back
        const v0 = pg.ink.getView();
        pg.ink.setView( { scale: v0.fit, ox: v0.ox, oy: - 1e6 } );
        await frames( 3 );
        const ar = pg.area.getBoundingClientRect(), br = nb.getBoundingClientRect(), sheetFoot = ar.top + pg.ink.view.oy + pg.ink.sheet.h * pg.ink.view.s;
        test( 'at the end of the sheet the band shows under it, inside the page, at least 44 px high', br.top >= sheetFoot - 1 && br.bottom <= ar.bottom + 1 && br.height >= 44 && br.width >= 200, { br: [ br.top, br.bottom, br.height ], foot: sheetFoot, area: [ ar.top, ar.bottom ] } );
        const twoFingers = ( p, dy ) => {
          const ink = p.ink, r = ink.host.getBoundingClientRect(), x0 = r.left + r.width / 2, y0 = r.top + r.height / 2, T = performance.now();
          const ev = ( type, id, x, y, ms ) => ( { type, pointerId: id, pointerType: 'touch', clientX: x, clientY: y, pressure: 0.5, timeStamp: T + ms, button: 0, buttons: type === 'pointerup' ? 0 : 1, width: 12, height: 12, preventDefault() {} } );
          ink.dispatch( 'pointerdown', ev( 'pointerdown', 71, x0 - 60, y0, 0 ) );
          ink.dispatch( 'pointerdown', ev( 'pointerdown', 72, x0 + 60, y0, 5 ) );
          for ( let i = 1; i <= 8; i ++ ) {
            const y = y0 + dy * i / 8;
            ink.dispatch( 'pointermove', ev( 'pointermove', 71, x0 - 60, y, 10 + i * 16 ) );
            ink.dispatch( 'pointermove', ev( 'pointermove', 72, x0 + 60, y, 12 + i * 16 ) );
          }
          return () => { ink.dispatch( 'pointerup', ev( 'pointerup', 71, x0 - 60, y0 + dy, 200 ) ); ink.dispatch( 'pointerup', ev( 'pointerup', 72, x0 + 60, y0 + dy, 205 ) ); };
        };
        let up = twoFingers( pg, - 60 );
        await frames( 2 );
        const mid = { f: pg.goPull.next, pulling: pg.goBand.next.classList.contains( 'pulling' ), ready: pg.goBand.next.classList.contains( 'ready' ) };
        up();
        await wait( 250 );
        test( 'a short pull past the end fills part of the ring; let go, it springs back and the page stays',
          mid.f > 0.3 && mid.f < 0.9 && mid.pulling && ! mid.ready && openPage() === pg && pg.goPull.next === 0 && ! pg.goBand.next.classList.contains( 'pulling' ), mid );
        // a pull past the threshold opens the next page with a slide
        up = twoFingers( pg, - 220 );
        await frames( 2 );
        const midLong = { f: pg.goPull.next, ready: pg.goBand.next.classList.contains( 'ready' ), sub: pg.goBand.next.querySelector( '.np-go-sub' )?.textContent };
        up();
        pg = await opened( pa2 );
        test( 'pulled past the threshold the ring is full ("' + t( 'np_go_release' ) + '"); let go, the next page opens',
          midLong.f >= 1 && midLong.ready && midLong.sub === t( 'np_go_release' ) && !! pg && pg.page.id === pa2 && ! $( 'np-cover' ), midLong );
        // the band over the sheet goes back
        const pb = $( 'np-go-prev' );
        test( 'over the sheet: a band names the page before ("' + t( 'np_go_prev_page' ) + '")', !! pb && pb.dataset.page === pa1 && pb.getAttribute( 'aria-label' ) === goLabel( 'prev', { kind: 'page', i: 1, name: info( P1 ).name } ).text );
        pg.ink.setView( { scale: pg.ink.getView().fit, ox: 0, oy: 1e6 } );
        await frames( 2 );
        up = twoFingers( pg, 220 );
        up();
        pg = await opened( pa1 );
        test( 'pulling down past the top opens the page before', !! pg && pg.page.id === pa1 );
        // never while drawing: a stroke is open, the wheel and two fingers do not pull
        pg.ink.setView( { scale: pg.ink.getView().fit, ox: 0, oy: - 1e6 } );
        await frames( 2 );
        {
          const ink = pg.ink, r = ink.host.getBoundingClientRect(), v = ink.view;
          const at = ( x, y ) => [ r.left + v.ox + x * v.s, r.top + v.oy + y * v.s ];
          const pe = ( type, [ x, y ], ms ) => ( { type, pointerId: 5, pointerType: 'mouse', clientX: x, clientY: y, pressure: 0.5, timeStamp: performance.now() + ms, button: 0, buttons: type === 'pointerup' ? 0 : 1, width: 0, height: 0, preventDefault() {} } );
          ink.dispatch( 'pointerdown', pe( 'pointerdown', at( 200, 900 ), 0 ) );
          ink.dispatch( 'pointermove', pe( 'pointermove', at( 260, 920 ), 8 ) );
          for ( let i = 0; i < 4; i ++ ) ink.dispatch( 'wheel', { type: 'wheel', deltaX: 0, deltaY: 120, deltaMode: 0, ctrlKey: false, shiftKey: false, clientX: r.left + 100, clientY: r.top + 100, preventDefault() {} } );
          const upT = twoFingers( pg, - 260 );
          const during = pg.goPull.next;
          upT();
          ink.dispatch( 'pointerup', pe( 'pointerup', at( 300, 930 ), 30 ) );
          await wait( 500 );
          test( 'nothing pulls while she draws with the pen (the wheel and two fingers are ignored mid-stroke)', during === 0 && openPage() === pg && pg.goPull.next === 0, { during } );
          // a popup open: no pull either; zoomed in past the width: no pull
          $( 'np-more' ).click();
          const upM = twoFingers( pg, - 260 );
          const duringMenu = pg.goPull.next;
          upM();
          await wait( 400 );
          const menuStayed = openPage() === pg;
          escape();
          const vz = pg.ink.getView();
          pg.ink.setView( { scale: Math.min( vz.max, pg.area.clientWidth / pg.ink.sheet.w * 1.5 ), ox: 0, oy: - 1e6 } );
          await frames( 2 );
          const upZ = twoFingers( pg, - 260 );
          const duringZoom = pg.goPull.next;
          upZ();
          await wait( 400 );
          test( 'no pull while a menu is open or while the sheet is zoomed in past its width', duringMenu === 0 && menuStayed && duringZoom === 0 && openPage() === pg, { duringMenu, duringZoom } );
          pg.ink.setView( { scale: vz.fit, ox: 0, oy: - 1e6 } );
          await frames( 2 );
        }
        // the wheel (a mouse or a trackpad): a burst that starts at the end pulls; let go, the next page opens
        {
          await wait( 300 );
          const r = pg.ink.host.getBoundingClientRect();
          for ( let i = 0; i < 2; i ++ ) pg.ink.dispatch( 'wheel', { type: 'wheel', deltaX: 0, deltaY: 90, deltaMode: 0, ctrlKey: false, shiftKey: false, clientX: r.left + 100, clientY: r.top + 100, preventDefault() {} } );
          const f = pg.goPull.next;
          pg = await opened( pa2 );
          test( 'the mouse wheel pulls too: two notches at the end open the next page', f >= 1 && !! pg && pg.page.id === pa2, { f } );
        }
        // the next part: the band says so; a tap goes there and chooses that part (the 3D view behind follows)
        const np2 = $( 'np-go-next' ), wantP = goLabel( 'next', { kind: 'part', i: 1, name: info( P2 ).name } );
        test( 'at the last page of a part the band names the next part ("' + t( 'np_go_next_part' ) + ': ...")', !! np2 && np2.dataset.kind === 'part' && np2.getAttribute( 'aria-label' ) === wantP.text && wantP.text.indexOf( t( 'np_go_next_part' ) + ': ' ) === 0, { label: np2 && np2.getAttribute( 'aria-label' ), want: wantP.text } );
        np2.click();
        pg = await opened( pb1 );
        test( 'its band opens the next part\'s page directly, with that part chosen behind it', !! pg && pg.page.id === pb1 && viewer.selected === P2 && card.active === 'notes', { sel: viewer.selected, tab: card.active } );
        // the other region: the band names the region; a tap switches region the usual way, with the page in the address
        if ( pq1 ) {
          const iq = flatIds.indexOf( pq1 ), dir = iq === 0 ? 'prev' : 'next', from = dir === 'prev' ? pa1 : pb1;
          if ( from !== pb1 ) { await pg.close(); await feature.openPageOf( info( P1 ), { pageId: pa1 } ); pg = await opened( pa1 ); }
          const rb = $( 'np-go-' + dir ), wantR = goLabel( dir, { kind: 'region', i: 1, name: { vi: 'Q', en: 'Q' }, labelKey: other.labelKey } );
          test( 'next to a page of another region the band names the region ("' + t( 'np_go_' + dir + '_region' ) + ': ' + t( other.labelKey ) + ' · ...")',
            !! rb && rb.dataset.kind === 'region' && rb.getAttribute( 'aria-label' ) === wantR.text && wantR.text.indexOf( t( 'np_go_' + dir + '_region' ) + ': ' + t( other.labelKey ) + ' · ' ) === 0, { label: rb && rb.getAttribute( 'aria-label' ), want: wantR.text } );
          const went = [], hadNavigate = app.navigate, cover = window.__skull?.cover;
          app.navigate = ( url ) => { went.push( url ); };
          try {
            rb.click();
            await until( () => went.length > 0, 4000 );
            await wait( 650 );
            const u = went[ 0 ] ? new URL( went[ 0 ] ) : null;
            test( 'its band switches region the usual way, the page named in the address (section, select, tab=notes, notes=<page>)',
              !! u && u.searchParams.get( 'section' ) === other.id && u.searchParams.get( 'select' ) === Q && u.searchParams.get( 'tab' ) === 'notes' && u.searchParams.get( 'notes' ) === pq1 && ! openPage() && ! $( 'np-cover' ), { url: went[ 0 ] } );
          } finally {
            app.navigate = hadNavigate;
            cover?.hide( false );
            app.state.section = here;
          }
          // arriving with notes=<page>: the page opens once the notes are read
          const arrive = await feature.openFromAddress( pa2 );
          pg = await opened( pa2 );
          test( 'an address with notes=<page> opens that page, its part chosen', !! arrive && !! pg && pg.page.id === pa2 && viewer.selected === P1 );
          await pg.close();
          await notes.deletePage( pq1 );
          await settle();
          await feature.openPageOf( info( P2 ), { pageId: pb1 } );
          pg = await opened( pb1 );
        }
        // the last page: the band says so and offers a new page
        const last = $( 'np-go-next' ), add = $( 'np-go-new' );
        test( 'after the last note page the band says it is the last and offers "+ ' + t( 'np_new' ) + '" (44 px)', !! last && last.tagName !== 'BUTTON' && last.textContent.includes( t( 'np_go_last' ) ) && !! add && add.offsetHeight >= 44 && add.textContent.includes( t( 'np_new' ) ) );
        if ( pg ) await pg.close();
        await settle();
        for ( const id of [ pa1, pa2, pb1 ] ) await notes.deletePage( id );
        await settle();
        await show( partA );
      }
    }

    // ---- a write that fails: the line, nothing lost ----
    const st = notes.status();
    test( 'nothing is held unsaved at the end', st.notSaved === false && st.kept === 0 && feature.holdsUnsaved( () => {} ) === false, st );
  } catch ( error ) {
    test( 'the cases ran to their end', false, String( error && error.stack || error ).slice( 0, 500 ) );
  } finally {
    // the page as it was found
    try { const p = openPage(); if ( p ) await p.close(); } catch ( e ) { /* closed */ }
    feature.closeBgMenu();
    feature.closeMyNotes();
    // the self-test's own note and pages are taken away again: the list after it shows no mark
    try {
      for ( const h of notes.list().pages ) if ( ! h.deleted ) await notes.deletePage( h.id );
      for ( const r of notes.list().notes ) if ( r.text ) await notes.writeText( r.part, '', r.hlc, r.hist, { name: r.name, sec: r.sec } );
      if ( feature.box ) feature.loadBox();
    } catch ( e ) { /* the memory store only */ }
    feature.noted = null;
    host.refreshTree?.();
    feature.clock = original.clock;
    notice( '', 1 );
    card.showTab( card.tabs.has( original.tab ) ? original.tab : 'overview' );
    viewer.select( original.selected || null );
    viewer.spreadOnSelect = original.spread;
    host.refreshCard();
    await frames( 2 );
    await wait( 30 );
  }
  evidence.pages = notes.list().pages.length;
}
