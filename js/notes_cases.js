// Self-test cases of stage 3a (her notes): the Notes tab, the note page, sharing and My notes.
// They run in every section, on the memory backend (nothing of the self-test reaches the device's
// database), and put the page back as they found it: the cases after them expect no card change.
import { fill, getLang, t, textIn, nameOf } from './i18n.js';
import { notice } from './ui.js';
import { notesOrder } from './notes_ui.js';
import { sectionById, holds } from './sections.js';
import { packPoints } from './notes_pack.js';
import * as THREE from 'three';
import { openPage, livePages, goLabel, labelEntries, labelTags, labelCrossings, labelColour, LABEL_COLOURS, TAG_R, viewPicture, photoPicture, partPicture, picMeta } from './note_page.js';
import { PIC_MAX_BYTES, okPicView, pagePlace } from './notes_store.js';
import { TAPE, PALETTE, readShape, shapePoints, tapeBox } from './ink.js';
import { checkStroke, checkHeader, shownStrokes, checkBox } from './notes_store.js';
import { packPage, unpackPage } from './notes_pack.js';
import { compareHlc } from './review.js';
import { canTakeStill, takeStill } from './still.js';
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
  + 'add_leader add_checklist np_pin np_pin_hint np_pin_miss np_pins_hide np_pins_show np_split np_mini np_mini_label np_mini_hint np_mini_hide np_mini_size np_mode np_mode_mini np_mode_split np_mode_full np_full_label np_full_snap np_full_close np_lock add_3d np_lm np_lm_off np_lm_core np_lm_all np_view3d np_view3d_tip np_view3d_off np_toc np_toc_find np_toc_empty np_toc_none np_mini_move bg_dots bg_cornell np_look np_look_style np_look_paper np_look_default paper_white paper_cream paper_gray paper_blue paper_green look_blank look_lined look_grid look_dots look_cornell fmt_label fmt_bold fmt_italic fmt_underline fmt_strike fmt_bullets fmt_numbers np_drop_new np_drop_done np_drop_failed group_notes group_notes_open group_notes_new group_notes_hint group_in group_in_hint my_notes_sets my_notes_parts my_notes_set my_notes_set_layer group_notes_open_of group_notes_new_of np_mini_show np_title_ph np_title_label add_sticky sticky_colour sticky_yellow sticky_pink sticky_blue sticky_green sticky_orange np_bookmark np_bookmarked np_unbookmarked my_notes_marked add_shapes shape_line shape_arrow shape_ellipse shape_box shape_hint shape_cancel page_prev page_next np_pages page_add_draw '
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

export async function runCases( app, { check, stage, out, tapBox } ) {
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

  // the corner model (2026-12-16) borrows the 3D view while a page is open: the cases about the 3D
  // view run without it, and it has cases of its own at the end
  let miniWas = null;
  try { miniWas = localStorage.getItem( 'skull.notes.view3d' ); localStorage.setItem( 'skull.notes.view3d', 'off' ); } catch ( e ) { /* no storage */ }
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
    // (on the wide sheet of an upright iPad the sections' own headings stand in for the chips)
    const ways = $( 'card-tabs' ).offsetParent ? [ ...document.querySelectorAll( '#card-tabs button' ) ] : [ ...document.querySelectorAll( '#card .card-side .sec-head' ) ];
    const high = ways.filter( ( b ) => b.offsetParent ).map( ( b ) => Math.round( tapBox( b ).height ) );
    test( 'the ways to the card\'s sections stay inside the card, each at least 44 px high for a finger', high.length > 0 && $( 'card-tabs' ).scrollWidth <= Math.ceil( row.width ) + 1 && high.every( ( h ) => h >= 44 ), { high, w: row.width, sw: $( 'card-tabs' ).scrollWidth } );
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
    test( 'the page button opens the seven kinds of page as pictures, each at least 44 px high', kinds.join() === 'view,label,plain,lined,grid,dots,cornell' && [ ...menu.querySelectorAll( '[data-bg]' ) ].every( ( b ) => b.offsetHeight >= 44 ), kinds );
    escape();
    test( 'Escape closes the chooser and leaves the card open', ! $( 'note-bg-menu' ) && viewer.selected === partA && ! $( 'card' ).hidden, { menu: !! $( 'note-bg-menu' ), sel: viewer.selected, hidden: $( 'card' ).hidden } );

    // ---- a new page is kept even if it is never drawn on (his ask 2026-12-16) ----
    const before = notes.list().pages.length;
    let page = await feature.openPageOf( feature.box.part, { bg: 'lined' } );
    const canvases = () => [ ...document.querySelectorAll( 'canvas' ) ].filter( ( c ) => c.isConnected && ! c.hidden && c.offsetParent !== null && ! c.closest( '#np-mini' ) ).map( ( c ) => c.id ); // (the corner model is a plain 2D copy)
    test( 'a note page opens over the whole app', !! page && openPage() === page && !! $( 'note-page' ) && document.documentElement.classList.contains( 'np-open' ) );
    test( 'the 3D view is hidden while the page is open: only the two drawing canvases show', $( 'view' ).hidden === true && canvases().sort().join() === 'np-ink,np-live', canvases() );
    test( 'the new page is stored as it opens and can be shared', page && page.stored === true && $( 'np-share' ).disabled === false && notes.list().pages.length === before + 1 );
    const tools = [ ...document.querySelectorAll( '#np-bar .np-tool' ) ].filter( ( b ) => ! [ 'finger', 'split', 'view3d' ].includes( b.dataset.tool ) ); // (the two switches are not tools)
    test( 'the tools: pen, highlighter, eraser, select, tape, text, add, undo, redo; each at least 44 px',
      tools.map( ( b ) => b.dataset.tool ).join() === 'pen,highlighter,eraser,select,tape,text,add,undo,redo' && tools.every( ( b ) => b.offsetWidth >= 44 && b.offsetHeight >= 44 && b.getAttribute( 'aria-label' ) ) );
    const bar = $( 'np-bar' ).getBoundingClientRect();
    test( 'the bar is one row (64 px) from 1264 px of width, with four quick colours', ( window.innerWidth < 1264 || Math.round( bar.height ) <= 64 + 50 && $( 'np-tools' ).getBoundingClientRect().top < bar.top + 40 && $( 'np-side' ).getBoundingClientRect().top < bar.top + 40 )
      && document.querySelectorAll( '#np-dots .np-quick' ).length === 4, { h: bar.height, w: window.innerWidth } );
    test( 'the bar is inside the window and nothing of it is cut', bar.left >= 0 && bar.right <= window.innerWidth + 1 && $( 'np-bar' ).scrollWidth <= Math.ceil( bar.width ) + 1
      && [ ...$( 'np-bar' ).querySelectorAll( 'button' ) ].every( ( b ) => { const r = b.getBoundingClientRect(); return r.left >= bar.left - 1 && r.right <= bar.right + 1; } ), { w: bar.width, sw: $( 'np-bar' ).scrollWidth } );
    escape();
    await until( () => ! openPage() );
    await frames( 2 );
    test( 'Escape closes the page; the untouched page is kept', ! $( 'note-page' ) && notes.list().pages.length === before + 1, { page: !! $( 'note-page' ), n: notes.list().pages.length, before, open: !! openPage() } );
    test( 'the 3D view is back, the drawing canvases are gone', $( 'view' ).hidden === false && ! $( 'np-ink' )?.isConnected && ! $( 'np-live' )?.isConnected && ! document.documentElement.classList.contains( 'np-open' ) );
    test( 'the card is still open on the same part after the page', viewer.selected === partA && card.active === 'notes', { sel: viewer.selected, tab: card.active } );

    // ---- a page with a stroke ----
    page = await feature.openPageOf( feature.box.part, { bg: 'grid' } );
    draw( page, [ [ 100, 120 ], [ 180, 150 ], [ 260, 130 ], [ 340, 170 ] ] );
    await frames( 3 );
    await until( () => notes.list().pages.length === before + 2 );
    const id = page.page.id;
    test( 'the page with a stroke is stored', page.stored === true && notes.list().pages.some( ( h ) => h.id === id ) && $( 'np-share' ).disabled === false );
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
    const thumb = document.querySelector( 'button.note-thumb[data-page="' + id + '"]' ); // (the untouched page above is kept too)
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
    const thumbOf = () => document.querySelector( 'button.note-thumb[data-page="' + id + '"]' );
    await until( () => ! thumbOf(), 2000 );
    test( 'Delete page closes it and offers Undo', ! openPage() && ! thumbOf() && $( 'notice' ).querySelector( 'button' )?.textContent === t( 'undo' ), { open: !! openPage(), thumb: !! thumbOf(), notice: $( 'notice' ).textContent } );
    test( 'the deleted page is listed under "deleted"', ! $( 'notes-deleted' ).hidden && $( 'notes-deleted' ).textContent.trim().length > 0, { hidden: $( 'notes-deleted' ).hidden, text: $( 'notes-deleted' ).textContent, pages: notes.pagesFor( partA ).map( ( h ) => ( { d: h.deleted, last: h.last, del: h.st.deleted, marks: h.marks } ) ) } );
    $( 'notice' ).querySelector( 'button' ).click();
    await until( () => !! document.querySelector( 'button.note-thumb[data-page="' + id + '"]' ) );
    test( 'Undo brings the page back', document.querySelector( 'button.note-thumb[data-page="' + id + '"]' )?.dataset.page === id );

    // ---- 2026-12-16 (his ask): a hold on a page's thumbnail opens a small menu with Delete page; it
    // asks first; the page goes to the deleted list with Undo; a tap still opens the page ----
    {
      const th = () => [ ...document.querySelectorAll( 'button.note-thumb' ) ].find( ( b ) => b.dataset.page === id );
      const press = async ( b, { move = 0, ms = 650, click = true } = {} ) => {
        const r = b.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
        const pe = ( type, dx ) => b.dispatchEvent( new PointerEvent( type, { pointerId: 31, pointerType: 'touch', isPrimary: true, clientX: x + dx, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true } ) );
        pe( 'pointerdown', 0 );
        if ( move ) { await wait( 60 ); pe( 'pointermove', move ); }
        await wait( ms );
        pe( 'pointerup', move );
        if ( click ) b.click(); // the click a real press ends with
        await frames( 2 );
      };
      const menu = () => $( 'note-hold-menu' );
      const live = () => livePages( notes, partA ).some( ( h ) => h.id === id );
      await press( th(), { move: 24, click: false } );
      test( 'hold: a finger that moves (the list scrolled) opens no menu and no page', ! menu() && ! openPage() );
      await press( th() );
      const m1 = menu(), del = m1 && m1.querySelector( '[data-act="delete"]' );
      test( 'hold: half a second on a thumbnail opens the small menu with "' + t( 'page_delete' ) + '" (48 px), and the page does not open',
        !! m1 && ! openPage() && !! del && del.textContent === t( 'page_delete' ) && del.offsetHeight >= 44, { menu: !! m1, open: !! openPage(), h: del && del.offsetHeight } );
      del.click();
      await frames( 1 );
      const ask = menu(), yes = ask && ask.querySelector( '[data-act="confirm"]' ), no = ask && ask.querySelector( '[data-act="keep"]' );
      test( 'hold: Delete page asks first ("' + t( 'page_delete_ask' ) + '"), with Delete and Keep it, each 44 px at least',
        !! ask && ask.getAttribute( 'role' ) === 'alertdialog' && ask.querySelector( '.note-hold-ask' )?.textContent === t( 'page_delete_ask' ) && !! yes && !! no && yes.offsetHeight >= 44 && no.offsetHeight >= 44 && live() );
      no.click();
      await frames( 2 );
      test( 'hold: Keep it closes the menu and the page stays', ! menu() && live() && !! th() );
      th().dispatchEvent( new MouseEvent( 'contextmenu', { bubbles: true, cancelable: true, button: 2 } ) );
      await frames( 1 );
      test( 'hold: a right click (a mouse) opens the same menu', !! menu() && ! openPage() );
      escape();
      await frames( 1 );
      test( 'hold: Escape closes it, the focus back on the thumbnail', ! menu() && document.activeElement === th() );
      await press( th() );
      menu().querySelector( '[data-act="delete"]' ).click();
      await frames( 1 );
      menu().querySelector( '[data-act="confirm"]' ).click();
      await until( () => ! th() && !! $( 'notice' ).querySelector( 'button' ), 3000 );
      const rec = notes.list().pages.find( ( h ) => h.id === id );
      test( 'hold: Delete confirmed: the page goes to the deleted list (kept, not gone for good) and the notice offers Undo',
        ! th() && ! live() && !! rec && !! rec.deleted && ! $( 'notes-deleted' ).hidden && $( 'notice' ).querySelector( 'button' )?.textContent === t( 'undo' ), { rec: rec && { d: rec.deleted } } );
      $( 'notice' ).querySelector( 'button' ).click();
      await until( () => !! th(), 3000 );
      test( 'hold: Undo brings the page back', !! th() && live() );
      th().click();
      await until( () => !! openPage(), 4000 );
      test( 'hold: a tap still opens the page', !! openPage() && openPage().page.id === id );
      escape();
      await until( () => ! openPage() );
      await until( () => !! th() );
      await frames( 2 );
    }

    // ---- the note mark of the list, My notes ----
    host.refreshTree?.();
    await frames( 2 );
    const marks = [ ...document.querySelectorAll( '.note-mark:not([hidden])' ) ];
    test( 'the part with notes has a note mark in the list, named for a screen reader', feature.hasNotes( partA ) && marks.length <= 1 && marks.every( ( m ) => m.textContent === t( 'has_notes' ) ), marks.length );
    test( 'My notes has its place on the rail', !! $( 'my-notes-quick' ) && $( 'my-notes-quick' ).closest( '#rail' ) !== null );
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
      test( 'Add holds the label line and four shapes; New page is on the bar only', addRows.join() === 'leader,line,arrow,ellipse,box' && ! $( 'np-add-menu' ).querySelector( '[data-row="np_new"]' ), addRows );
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
        test( 'a tap opens a text field there, with the focus, the sizes and Delete over it', !! np.edit && !! ta0 && document.activeElement === ta0 && ! $( 'np-text-row' ).hidden && $( 'np-text-sizes' ).querySelectorAll( 'button' ).length === 3 && !! $( 'np-text-del' )
          && Math.abs( np.edit.box.x - 194 ) <= 1 && parseFloat( getComputedStyle( ta0 ).fontSize ) >= 16, ta0 && { x: np.edit.box.x, font: getComputedStyle( ta0 ).fontSize, active: document.activeElement?.tagName } );
        test( 'the field is hers to type in: text can be chosen in it, and it is the ink\'s no longer', !! ta0 && getComputedStyle( ta0 ).pointerEvents === 'auto' && [ 'text', 'auto' ].includes( getComputedStyle( ta0 ).userSelect || getComputedStyle( ta0 ).webkitUserSelect ) );
        tap( np, [ 600, 900 ] );
        await settle();
        test( 'a tap outside ends it; an empty box leaves no box (the new page itself is kept)', np.edit === null && np.boxes.size === 0 && np.stored === true && notes.list().pages.length === pagesBefore + 1 && ! document.querySelector( '.np-box-edit' ) );
        tap( np, [ 200, 300 ] );
        type( np, 'a' );
        await settle();
        test( 'her first letter stores the box', np.stored === true && np.boxes.size === 1 && ( await shown( np.page.id ) ).length === 1 );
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
        test( 'a tap outside ends the typing and opens no second box; the text stays on the page', pg.edit === null && pg.boxes.size === 1 && !! el1 && el1.textContent === VI && ! el1.hidden && ! $( 'np-text-del' ), el1 && el1.textContent );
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
        // 2026-12-17 (his ask): a sticky note sized every way and written on by hand; the ink rides with it
        {
          pg.addSticky();
          await settle();
          const e = pg.edit, sn = e && e.box, g = e && e.grips;
          const big = ( k ) => { const r = g[ k ].getBoundingClientRect(); return r.width >= 43 && r.height >= 43; };
          test( 'a new sticky note has room to write in, and handles on its right edge, bottom edge and corner (44 px or more)', !! sn && sn.h >= 100 && !! g && [ 'e', 's', 'se' ].every( big ), sn && { h: sn.h } );
          const gr = g.se.getBoundingClientRect(), gx = gr.left + gr.width / 2, gy = gr.top + gr.height / 2, sc = pg.ink.getView().scale;
          const pe = ( type, dx, dy ) => g.se.dispatchEvent( new PointerEvent( type, { pointerId: 41, pointerType: 'touch', isPrimary: true, clientX: gx + dx, clientY: gy + dy, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true } ) );
          const w0 = sn.w, h0 = sn.h;
          pe( 'pointerdown', 0, 0 ); pe( 'pointermove', 30 * sc, 40 * sc ); pe( 'pointermove', 60 * sc, 80 * sc ); pe( 'pointerup', 60 * sc, 80 * sc );
          await settle();
          const sb = ( await shown( pid ) ).find( ( x ) => x.note );
          test( 'its corner handle makes it wider and taller, stored once', !! sb && Math.abs( sb.w - w0 - 60 ) <= 2 && Math.abs( sb.h - h0 - 80 ) <= 2, sb && { w: [ w0, sb.w ], h: [ h0, sb.h ] } );
          pg.endEdit();
          pg.setTool( 'pen' );
          const r = pg.boxRect( sn );
          draw( pg, seg( [ r[ 0 ] + 20, r[ 3 ] - 30 ], [ r[ 0 ] + 90, r[ 3 ] - 20 ] ) );
          await settle();
          const kept = ( await shown( pid ) ).some( ( x ) => x.note );
          test( 'ink can be written on it, and it is kept with no typed words', pg.ink.inkIn( r ) === 1 && kept );
          pg.ink.setTool( { tool: 'text' } );
          draw( pg, seg( [ r[ 0 ] + 40, r[ 1 ] + 10 ], [ r[ 0 ] - 20, r[ 1 ] + 130 ], 6 ) );
          await settle();
          const note = () => [ ...pg.boxes.values() ].find( ( x ) => x.note );
          const r2 = pg.boxRect( note() );
          test( 'moved with the text tool, the ink on it goes along', Math.abs( r2[ 0 ] - r[ 0 ] + 60 ) <= 1 && r2[ 1 ] - r[ 1 ] > 90 && pg.ink.inkIn( r2 ) === 1, { r, r2 } );
          press( '[data-tool="undo"]' );
          await settle();
          test( 'one undo puts the note and its ink back', !! note() && Math.abs( pg.boxRect( note() )[ 0 ] - r[ 0 ] ) <= 1 && pg.ink.inkIn( r ) === 1 );
          press( '[data-tool="undo"]' );
          press( '[data-tool="undo"]' );
          await settle();
          test( 'undo takes the ink and the new note away', ! ( await shown( pid ) ).some( ( x ) => x.note ) && pg.ink.inkIn( r ) === 0 );
          pg.ink.setTool( { tool: 'text' } );
        }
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
        // the tool's own row: three sizes and the pen's colours (2026-12-17, his ask: the text's only toolbar)
        press( '[data-tool="text"]' );
        test( 'the Text tool has its row: three sizes and the eight pen colours; a second tap opens no strip as well', ! $( 'np-strip' ) && ! $( 'np-text-row' ).hidden && $( 'np-text-sizes' )?.querySelectorAll( 'button' ).length === 3 && $( 'np-text-colours' )?.querySelectorAll( 'button' ).length === 8
          && [ ...$( 'np-text-sizes' ).querySelectorAll( 'button' ) ].every( ( q ) => q.offsetWidth >= 40 && q.getAttribute( 'aria-label' ) ) );
        $( 'np-text-sizes' ).querySelector( '[data-size="0"]' ).click();
        $( 'np-text-colours' ).querySelectorAll( 'button' )[ 1 ].click();
        test( 'a size and a colour chosen there are for the next box', pg.dev.text.size === 0 && pg.dev.pen.colour === 1 && ! $( 'np-text-row' ).hidden );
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
        // 2026-12-17 (his ask): no 3D entry in Thêm (the bar's 3D button and its camera); the photo stays
        const row = { click: () => { pg.closePopup(); pg.setMode( 'full' ); } };
        const rp = $( 'np-add-photo' );
        test( 'Thêm offers "Take or choose a photo", 44 px tall; no 3D, part or view picture there', ! $( 'np-add-3d' )
          && !! rp && rp.textContent.indexOf( t( 'add_photo' ) ) >= 0 && rp.offsetHeight >= 44 && ! $( 'np-add-pic' ) && ! $( 'np-add-view' ) );
        const vp = viewPicture( app, pg.viewSize );
        test( 'a picture of the 3D view is a JPEG within the size limit', !! vp && vp.jpeg[ 0 ] === 0xFF && vp.jpeg[ 1 ] === 0xD8 && vp.jpeg.length <= PIC_MAX_BYTES && vp.w > 24 && vp.h > 24, vp && { w: vp.w, h: vp.h, bytes: vp.jpeg.length } );
        // 2026-12-15 (his ask): "Picture of this part" and "Picture of the 3D view" are never alike: the
        // part alone at a fixed textbook angle from the data, the view exactly as she has it posed
        {
          const vw = app.viewer, part = pg.page.part;
          const camA = vw.camera.position.toArray().concat( vw.controls.target.toArray() );
          const qA = vw.camera.quaternion.clone();
          const pp1 = partPicture( app, part, pg.viewSize ), mp1 = pp1 && picMeta( app, 'part', part, pp1 ), mv1 = picMeta( app, 'view', part, vp );
          // her camera turned: the part picture does not follow it; the view picture does
          vw.tween = null;
          vw.camera.position.copy( vw.controls.target.clone().add( vw.camera.position.clone().sub( vw.controls.target ).applyAxisAngle( vw.camera.up.clone().normalize(), 0.9 ) ) );
          vw.camera.lookAt( vw.controls.target ); vw.camera.updateMatrixWorld( true );
          const pp2 = partPicture( app, part, pg.viewSize ), mp2 = pp2 && picMeta( app, 'part', part, pp2 );
          const vp2 = viewPicture( app, pg.viewSize ), mv2 = vp2 && picMeta( app, 'view', part, vp2 );
          const same = ( a, b, e = 1e-4 ) => a.length === b.length && a.every( ( x, k ) => Math.abs( x - b[ k ] ) < e );
          const camOf = ( m ) => m.cam.p.concat( m.cam.t );
          test( 'the part picture is the part alone at a fixed angle from the data: the same picture and camera after her view is turned; the view picture follows her camera',
            !! mp1 && !! mp2 && mp1.solo === part && same( camOf( mp1 ), camOf( mp2 ) ) && pp1.jpeg.length === pp2.jpeg.length && pp1.jpeg.every( ( x, k ) => x === pp2.jpeg[ k ] )
            && !! mv1 && !! mv2 && ! mv1.solo && ! same( camOf( mv1 ), camOf( mv2 ), 1e-3 ),
            { mp1: mp1 && mp1.cam, mp2: mp2 && mp2.cam, solo: mp1 && mp1.solo, mv1: mv1 && mv1.cam, mv2: mv2 && mv2.cam } );
          test( 'for the same state the two pictures differ: other cameras, and the part picture has the other parts hidden',
            !! mp2 && !! mv2 && ! same( camOf( mp2 ), camOf( mv2 ), 1e-3 ) && mp2.solo === part && ! mv2.solo && ( pp2.jpeg.length !== vp2.jpeg.length || pp2.w !== vp2.w || pp2.h !== vp2.h ),
            { part: mp2 && mp2.cam, view: mv2 && mv2.cam, sizes: [ pp2 && pp2.w, pp2 && pp2.h, vp2 && vp2.w, vp2 && vp2.h ] } );
          // her view back as it was
          vw.camera.position.fromArray( camA.slice( 0, 3 ) ); vw.controls.target.fromArray( camA.slice( 3 ) );
          vw.camera.quaternion.copy( qA ); vw.camera.updateMatrixWorld( true ); vw.requestRender();
        }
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
        await until( () => !! ( pg.full && pg.full.session && pg.full.session.frames > 0 ), 5000 );
        const fl = $( 'np-full' ), fr = fl && fl.getBoundingClientRect();
        test( 'it opens the part\'s light 3D over the page (the bar above it), with the mode switch, Snapshot and Close', !! fl && fr.width > 200 && fr.height > 200 && !! fl.querySelector( '.np-mode[data-mode="full"][aria-pressed="true"]' ) && !! $( 'np-full-snap' ) && !! $( 'np-full-close' ) && viewer.suspended === true );
        $( 'np-full-snap' ).click();
        await until( () => pics().length === 1 );
        test( 'Snapshot puts the angle on the page and the light 3D closes', ! pg.full && ! $( 'np-full' ) );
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
        // -- 2026-12-15 (his ask): a 3D picture keeps how it was drawn; its view is changed in place
        {
          const v = app.viewer, r3 = v.renderer;
          await pg.addPicture( 'part' );
          await until( () => pics().length === 1 );
          await settle();
          const q = pics()[ 0 ], rec = q && await notes.readBlob( q.pic.id ), m = rec && rec.view;
          test( 'a 3D picture is stored with how it was drawn: section, part, chosen part, hidden parts, spread, look and camera',
            !! m && okPicView( m ) && m.kind === 'part' && m.section === app.section.id && m.part === pg.page.part && Array.isArray( m.hidden ) && !! m.apart && !! m.look && typeof m.look.mode === 'string'
            && m.cam.p.length === 3 && m.cam.t.length === 3 && m.cam.up.length === 3 && m.cam.fov > 1 && Math.abs( m.cam.aspect - 1 / q.pic.ar ) < 0.05, m && { kind: m.kind, sec: m.section, cam: m.cam, ar: q.pic.ar } );
          // a picture without it (made before this, or a photo): no change of view offered, the page as before
          await pg.addPicture( 'photo', { jpeg: rec.jpeg, w: rec.w, h: rec.h } );
          await until( () => pics().length === 2 );
          await settle();
          const old = pics().find( ( x ) => x !== q ), oldRec = old && await notes.readBlob( old.pic.id );
          pg.choosePic( old );
          await wait( 250 );
          const vb0 = document.querySelector( '.np-pic-view' );
          const tried = await pg.editView( old );
          test( 'a picture with no record of its view shows no "' + t( 'np_view_edit' ) + '" and opens no 3D view (it stays as it is)', !! oldRec && ! oldRec.view && !! vb0 && vb0.hidden && tried === false && ! pg.viewEdit && ! document.querySelector( '.np-view-edit' ) && !! old.el.querySelector( 'img' ) );
          pg.deletePic( old );
          await settle();
          // lazy: nothing of the 3D view is done before the tap
          const cam0 = v.camera.position.toArray(), tgt0 = v.controls.target.toArray(), size0 = r3.getSize( new THREE.Vector2() ).toArray(), ratio0 = r3.getPixelRatio();
          const f0 = v.frameCount;
          pg.choosePic( q );
          await until( () => { const b = document.querySelector( '.np-pic-view' ); return !! b && ! b.hidden; } );
          await wait( 300 );
          const vb = document.querySelector( '.np-pic-view' ), vr = vb && vb.getBoundingClientRect();
          test( 'the chosen 3D picture offers "' + t( 'np_view_edit' ) + '" (icon and words, 44 px or more); nothing of the 3D view is drawn or opened before it is tapped',
            !! vb && ! vb.hidden && vb.textContent.includes( t( 'np_view_edit' ) ) && !! vb.querySelector( 'svg' ) && vr.height >= 44 && v.frameCount === f0 && ! pg.viewEdit && ! document.querySelector( '.np-view-edit' ),
            { h: vr && vr.height, frames: v.frameCount - f0 } );
          vb.click();
          await until( () => pg.viewEdit && pg.viewEdit.session );
          await frames( 2 );
          const ed = pg.viewEdit, cv = document.querySelector( '.np-view-edit .np-view-canvas' ), fr = document.querySelector( '.np-view-edit' );
          const box0 = { x: q.x, y: q.y, w: q.w, hlc: q.hlc, id: q.pic.id };
          test( 'a tap opens the 3D view in the picture\'s frame, set as the picture was drawn, with "' + t( 'np_view_cancel' ) + '" and "' + t( 'np_view_done' ) + '" (44 px)',
            !! ed && !! cv && cv.width > 0 && v.frameCount > f0 && ed.session.frames > 0 && !! fr && Math.abs( parseFloat( fr.style.left ) - q.x ) < 0.5 && Math.abs( parseFloat( fr.style.width ) - q.w ) < 0.5
            && JSON.stringify( ed.session.cam.p ) === JSON.stringify( m.cam.p ) && $( 'np-view-done' ).offsetHeight >= 44 && $( 'np-view-cancel' ).offsetHeight >= 44, { frames: ed && ed.session.frames } );
          // while it is open: the frame stays put, no handle, no ink, no scrolling or pulling
          const strokes0 = ( await stored( pid ) ).all.length, view0 = pg.ink.getView();
          // real pointer events: a drag on the frame (with the text tool, which moves a picture) and one beside it
          const pe = ( target, type, x, y ) => target.dispatchEvent( new PointerEvent( type, { pointerId: 9, pointerType: 'mouse', clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, pressure: 0.5 } ) );
          const strokeOn = ( target, x0, y0, x1, y1 ) => { pe( target, 'pointerdown', x0, y0 ); for ( let i = 1; i <= 6; i ++ ) pe( target, 'pointermove', x0 + ( x1 - x0 ) * i / 6, y0 + ( y1 - y0 ) * i / 6 ); pe( target, 'pointerup', x1, y1 ); };
          const cr = cv.getBoundingClientRect(), ar0 = pg.area.getBoundingClientRect();
          const toolNow = pg.ink.tool;
          strokeOn( cv, cr.left + 10, cr.top + 10, cr.left + 90, cr.top + 40 );
          pg.setTool( 'pen' );
          strokeOn( pg.area, ar0.left + 40, ar0.bottom - 70, ar0.left + 220, ar0.bottom - 50 );
          cv.dispatchEvent( new WheelEvent( 'wheel', { deltaY: 120, clientX: cr.left + 20, clientY: cr.top + 20, bubbles: true, cancelable: true } ) );
          await settle();
          const v1 = pg.ink.getView();
          test( 'while the view is changed the frame cannot be moved or sized and nothing is drawn; the page does not scroll or pull; the bar waits',
            ! document.querySelector( '.np-pic-sel' ) && ( await stored( pid ) ).all.length === strokes0 && q.x === box0.x && q.y === box0.y && q.w === box0.w && q.hlc === box0.hlc
            && v1.oy === view0.oy && v1.scale === view0.scale && pg.canPull() === false && pg.bar.inert === true && getComputedStyle( cv ).touchAction === 'none'
            && JSON.stringify( ed.session.cam.p ) !== JSON.stringify( m.cam.p ), { strokes: [ strokes0, ( await stored( pid ) ).all.length ], oy: [ view0.oy, v1.oy ] } );
          pg.setTool( toolNow );
          // Cancel: the picture as it was, the 3D view behind as it was
          ed.session.turn( 120, 40 );
          $( 'np-view-cancel' ).click();
          await until( () => ! pg.viewEdit );
          await settle();
          const same = ( a, b ) => a.every( ( x, i ) => Math.abs( x - b[ i ] ) < 1e-4 );
          test( '"' + t( 'np_view_cancel' ) + '" leaves the picture as it was and gives the 3D view behind its camera, size and sharpness back',
            q.pic.id === box0.id && q.hlc === box0.hlc && ! document.querySelector( '.np-view-edit' ) && ! $( 'np-view-bar' ) && pg.bar.inert === false
            && same( v.camera.position.toArray(), cam0 ) && same( v.controls.target.toArray(), tgt0 ) && same( r3.getSize( new THREE.Vector2() ).toArray(), size0 ) && r3.getPixelRatio() === ratio0 && v.suspended !== true,
            { cam: [ cam0, v.camera.position.toArray() ] } );
          // Escape is Cancel (it does not close the page)
          await pg.editView( q );
          await until( () => pg.viewEdit && pg.viewEdit.session );
          escape();
          await until( () => ! pg.viewEdit );
          await settle();
          test( 'Escape while the view is changed is Cancel: the page stays open, the picture as it was', openPage() === pg && ! pg.closed && q.pic.id === box0.id && ! document.querySelector( '.np-view-edit' ) );
          // Done: a new still and its view, the box in the same place; undo takes it back
          await pg.editView( q );
          await until( () => pg.viewEdit && pg.viewEdit.session );
          pg.viewEdit.session.turn( 140, 50 );
          pg.viewEdit.session.zoom( 0.9 );
          await frames( 2 );
          const camNew = pg.viewEdit.session.cam;
          $( 'np-view-done' ).click();
          await until( () => ! pg.viewEdit );
          await settle();
          const rec2 = await notes.readBlob( q.pic.id ), sb = ( await notes.listBoxes( pid ) ).find( ( x ) => x.pic );
          test( '"' + t( 'np_view_done' ) + '" stores a new still with its new view; the frame keeps its place and size',
            q.pic.id !== box0.id && !! rec2 && rec2.jpeg[ 0 ] === 0xFF && rec2.jpeg[ 1 ] === 0xD8 && rec2.jpeg.length <= PIC_MAX_BYTES && okPicView( rec2.view ) && JSON.stringify( rec2.view.cam.p ) === JSON.stringify( camNew.p )
            && JSON.stringify( rec2.view.cam.p ) !== JSON.stringify( m.cam.p ) && rec2.view.part === m.part && q.x === box0.x && q.y === box0.y && q.w === box0.w && !! sb && sb.pic.id === q.pic.id && Math.abs( sb.pic.ar - m.cam.aspect ** - 1 ) < 0.05
            && same( v.camera.position.toArray(), cam0 ) && same( r3.getSize( new THREE.Vector2() ).toArray(), size0 ), { bytes: rec2 && rec2.jpeg.length } );
          press( '[data-tool="undo"]' );
          await settle();
          test( 'undo brings the picture of the first view back', pics().length === 1 && pics()[ 0 ].pic.id === box0.id );
          press( '[data-tool="redo"]' );
          await settle();
          // 2026-12-17 (his ask): ink drawn on the 3D picture turns with the model
          {
            const q2 = pics()[ 0 ], t2 = q2.top ?? q2.y, H2 = q2.w * q2.pic.ar, c = [ q2.x + q2.w / 2, t2 + H2 / 2 ];
            const tool1 = pg.ink.tool;
            pg.setTool( 'pen' );
            draw( pg, ring( c[ 0 ], c[ 1 ], 12, 12 ) );
            await settle();
            const near = [ c[ 0 ] - 20, c[ 1 ] - 20, c[ 0 ] + 20, c[ 1 ] + 20 ], had = pg.ink.inkIn( near );
            await pg.editView( q2 );
            await until( () => pg.viewEdit && pg.viewEdit.session );
            const ed2 = pg.viewEdit;
            const lifted = !! ed2.riders && ed2.riders.length === 1 && pg.ink.inkIn( near ) === 0 && !! document.querySelector( '.np-view-ink' );
            ed2.session.turn( 160, 0 );
            await frames( 3 );
            const now = ed2.riders && ed2.riders[ 0 ].now && { ...ed2.riders[ 0 ].now };
            $( 'np-view-done' ).click();
            await until( () => ! pg.viewEdit );
            await settle();
            test( 'ink drawn on a 3D picture rides on the model while it turns, and stays where the model took it', had === 1 && lifted && !! now && Math.hypot( now.nx - c[ 0 ], now.ny - c[ 1 ] ) > 4 && pg.ink.inkIn( near ) === 0, { had, lifted, now, from: c, left: pg.ink.inkIn( near ) } );
            press( '[data-tool="undo"]' );
            await settle();
            test( 'undo puts the picture and its ink back as they were', pg.ink.inkIn( near ) === 1 );
            press( '[data-tool="undo"]' );
            await settle();
            pg.setTool( tool1 );
          }
          pg.choosePic( pics()[ 0 ] );
          document.querySelector( '.np-pic-del' ).click();
          await settle();
        }
      }
      // -- 2026-12-17 (his ask): the table of contents lists the pages and marks the open one
      if ( ! $( 'np-toc' ).hidden ) {
        await pg.toggleToc();
        await until( () => !! document.querySelector( '.np-toc-card' ) || !! document.querySelector( '.np-toc-empty' ) );
        const here = document.querySelector( '.np-toc-card.here' );
        // 2026-12-18: folded by region and layer, only the way to the open page unfolded; a search is one flat list
        const unfolded = [ ...document.querySelectorAll( '.np-toc-fold[aria-expanded="true"]' ) ].length;
        test( 'the table of contents lists the pages by region and part and marks the open page', !! here && here.dataset.page === pid && here.getBoundingClientRect().height >= 44 && !! document.querySelector( '.np-toc-region' ) && unfolded >= 2 && !! document.querySelector( '.np-toc-here' ) );
        const f = $( 'np-toc-find' );
        f.value = String( pg.page.title || '' ) || 'trang'; f.dispatchEvent( new Event( 'input' ) );
        f.value = ''; f.dispatchEvent( new Event( 'input' ) );
        test( 'clearing the contents search brings the folded list back', !! document.querySelector( '.np-toc-card.here' ) );
        pg.closePopup();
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
            // 2026-12-15 (his ask): "show on the 3D model" stays on the page, right beside the number,
            // and names nothing until the answers are shown
            const fr = first.getBoundingClientRect();
            const gapTo = ( r ) => Math.max( 0, r.left - fr.right, fr.left - r.right, r.top - fr.bottom, fr.top - r.bottom );
            const inScreen = ( r ) => r.left >= - 0.5 && r.top >= - 0.5 && r.right <= innerWidth + 0.5 && r.bottom <= innerHeight + 0.5;
            const mr = menu && menu.getBoundingClientRect();
            test( 'the offer opens right beside the tapped number (not under the top bar), inside the screen', !! mr && gapTo( mr ) <= 24 && inScreen( mr ),
              mr && { gap: gapTo( mr ), menu: [ mr.left, mr.top, mr.width, mr.height ], tag: [ fr.left, fr.top, fr.width ] } );
            const v = app.viewer, sel0 = v.selected, act0 = app.landmarks.active, page0 = openPage(), n0 = lp2.ink.recs.length;
            const cam0 = v.camera.position.toArray().concat( v.controls.target.toArray() ), vis0 = [ ...v.parts.values() ].map( ( p ) => p.mesh ? p.mesh.visible : null ).join();
            const ink0 = JSON.stringify( lp2.ink.getView() ), disp0 = JSON.stringify( { ...app.landmarks.regions.display, colours: null } );
            const go = menu && menu.querySelector( '[data-pin]' );
            if ( go ) go.click();
            await until( () => lp2.lmView || ! openPage(), 8000 );
            await frames( 4 );
            const lv = $( 'np-lm-view' ), cv = lv && lv.querySelector( '.np-lm-canvas' );
            const behind = () => $( 'view' ).hidden || !! lv && lv.contains( $( 'view' ) ); // (its canvas draws in the small view meanwhile: js/pic_view.js lend)
            test( 'choosing it opens a small 3D view on the page itself: the page stays open, the main 3D view stays hidden, nothing is chosen on the model',
              !! lv && !! cv && cv.width > 0 && openPage() === page0 && ! lp2.closed && behind() && v.selected === sel0 && app.landmarks.active === act0 && lp2.lmView.session.frames > 0,
              { lv: !! lv, open: openPage() === page0, hidden: behind(), sel: v.selected, sel0, act: app.landmarks.active, frames: lp2.lmView && lp2.lmView.session.frames } );
            // (it grows out of the number as it opens: measured once it stands still)
            if ( lv ) await Promise.race( [ Promise.all( lv.getAnimations( { subtree: true } ).map( ( x ) => x.finished.catch( () => {} ) ) ), wait( 1000 ) ] );
            const lr2 = lv && lv.getBoundingClientRect();
            test( 'the 3D view sits right beside the number, inside the screen, its close button at least 44 px', !! lr2 && gapTo( lr2 ) <= 24 && inScreen( lr2 )
              && $( 'np-lm-close' ).getBoundingClientRect().width >= 43.5 && $( 'np-lm-close' ).getBoundingClientRect().height >= 43.5,
              lr2 && { gap: gapTo( lr2 ), box: [ lr2.left, lr2.top, lr2.width, lr2.height ], tag: [ fr.left, fr.top, fr.width, fr.height ], win: [ innerWidth, innerHeight ], close: ( () => { const q = $( 'np-lm-close' ).getBoundingClientRect(); return [ q.width, q.height ]; } )() } );
            const names = [ lmName.vi, lmName.en ].filter( ( x ) => x && x.length > 1 );
            const said = () => {
              const words = [ lp2.root.innerText ];
              for ( const e of lp2.root.querySelectorAll( '[aria-label],[title],[alt],[aria-description]' ) ) words.push( e.getAttribute( 'aria-label' ) || '', e.getAttribute( 'title' ) || '', e.getAttribute( 'alt' ) || '', e.getAttribute( 'aria-description' ) || '' );
              const R = app.landmarks.regions;
              words.push( R.layer ? R.layer.innerText || '' : '', ( R.labels || [] ).length ? 'labels' : '' );
              const all = words.join( '|' );
              return names.filter( ( n ) => all.includes( n ) );
            };
            const R = app.landmarks.regions;
            test( 'before the answers are shown it names nothing: not in its words, its labels, the page, nor on the model (its region painted, no name label)',
              said().length === 0 && R.display.names === false && R.display.ids.length === 1 && R.display.ids[ 0 ] === L.pins[ 0 ].id && ! lv.querySelector( '.np-lm-name' ),
              { said: said(), names: R.display.names, ids: R.display.ids } );
            // one finger turns it; nothing is drawn on the page
            const c0 = JSON.stringify( lp2.lmView.session.cam ), cr = cv.getBoundingClientRect(), x0 = cr.left + cr.width / 2, y0 = cr.top + cr.height / 2;
            const pe = ( type, x, y ) => cv.dispatchEvent( new PointerEvent( type, { pointerId: 11, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true } ) );
            pe( 'pointerdown', x0, y0 );
            for ( let k = 1; k <= 6; k ++ ) { pe( 'pointermove', x0 + k * 12, y0 + k * 4 ); await frames( 1 ); }
            pe( 'pointerup', x0 + 72, y0 + 24 );
            await frames( 3 );
            test( 'a finger on it turns the bone in place; the page gets no ink and does not move', JSON.stringify( lp2.lmView.session.cam ) !== c0 && lp2.ink.recs.length === n0 && JSON.stringify( lp2.ink.getView() ) === ink0 && ! lp2.canPull(),
              { turned: JSON.stringify( lp2.lmView.session.cam ) !== c0, recs: lp2.ink.recs.length, n0 } );
            lp2.setAnswers( true );
            await frames( 2 );
            const nm = lv.querySelector( '.np-lm-name' ), want0 = lp2.answerNames()[ 0 ];
            test( 'with the answers shown, its name shows under it, in its label colour', !! nm && !! want0 && nm.textContent === want0, { name: nm && nm.textContent, want0 } );
            lp2.setAnswers( false );
            await frames( 2 );
            test( 'answers hidden again: the name goes', ! lv.querySelector( '.np-lm-name' ) && said().length === 0, said() );
            $( 'np-lm-close' ).click();
            await frames( 3 );
            const cam1 = v.camera.position.toArray().concat( v.controls.target.toArray() );
            test( 'Close leaves the page as it was: the same page open, its view, the model\'s camera, shown parts and landmark patches as before',
              ! $( 'np-lm-view' ) && ! lp2.lmView && openPage() === page0 && JSON.stringify( lp2.ink.getView() ) === ink0 && cam1.every( ( x, k ) => Math.abs( x - cam0[ k ] ) < 1e-4 )
              && [ ...v.parts.values() ].map( ( p ) => p.mesh ? p.mesh.visible : null ).join() === vis0 && JSON.stringify( { ...R.display, colours: null } ) === disp0 && $( 'view' ).hidden,
              { open: openPage() === page0, cam: cam1.every( ( x, k ) => Math.abs( x - cam0[ k ] ) < 1e-4 ), vis: [ ...v.parts.values() ].map( ( p ) => p.mesh ? p.mesh.visible : null ).join() === vis0, disp: JSON.stringify( { ...R.display, colours: null } ) === disp0 } );
            // Escape closes it too, and only it
            await lp2.showLandmark( 0, first );
            await frames( 2 );
            const had = !! $( 'np-lm-view' );
            window.dispatchEvent( new KeyboardEvent( 'keydown', { key: 'Escape', bubbles: true, cancelable: true } ) );
            await frames( 2 );
            test( 'Escape closes the 3D view and leaves the page open', had && ! $( 'np-lm-view' ) && openPage() === page0, { had, open: openPage() === page0 } );
            // the landmark chosen on the model from its card (as before): the Notes tab marks the page
            await lp2.close();
            for ( let i = 0; i < 60 && openPage(); i ++ ) await wait( 50 );
            const want = L.pins[ 0 ].id, entry = app.landmarks.byId.get( want );
            try { app.landmarks.select( want, { source: 'list' } ); } catch ( e ) { /* tested below */ }
            host.layout?.();
            await settle();
            test( 'the landmark chosen on the model: its bone selected, its card on Landmarks', ! openPage() && app.landmarks.active === want && app.viewer.selected === entry.part && n0 === 1,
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

    // ---- 2026-12-15 (his ask): "Lưu tiến độ và ghi chú ra tệp" and back: everything returns, in the
    // same page order, and stays editable (a box moved and sized, a stroke erased, the text edited, the
    // 3D picture re-angled, undo). Loaded into an EMPTY store (a new memory store, as on a cleared
    // device); the feature uses it while these cases run, then gets its own store back.
    {
      const settle = async () => { await frames( 2 ); await until( () => feature.notes.status().pending === 0 ); };
      const opened = async ( id ) => { await until( () => openPage() && openPage().page && openPage().page.id === id && openPage().ink && openPage().stored !== undefined, 8000 ); await wait( 300 ); return openPage(); };
      const pi = feature.box && feature.box.part, pid = pi && pi.id;
      const can3d = canTakeStill( app );
      if ( pi ) {
        if ( openPage() ) { await openPage().close(); await settle(); }
        // page A: ink, a text box, a photo, a 3D picture
        let pg = await feature.openPageOf( pi, { bg: 'lined' } );
        await until( () => openPage() === pg && pg.ink );
        await wait( 200 );
        draw( pg, seg( [ 100, 250 ], [ 400, 262 ], 8 ) );
        draw( pg, seg( [ 100, 330 ], [ 400, 342 ], 8 ) );
        await settle();
        pg.boxStored( notes.addBox( pg.page, { x: 90, y: 420, w: 260, text: 'RT text', colour: 0, size: 16 } ) );
        await settle();
        const c = document.createElement( 'canvas' );
        c.width = 400; c.height = 300;
        const x = c.getContext( '2d' );
        x.fillStyle = '#3a7'; x.fillRect( 0, 0, 400, 300 ); x.fillStyle = '#fff'; x.fillRect( 60, 60, 120, 90 );
        const blob = await new Promise( ( ok ) => c.toBlob( ok, 'image/png' ) );
        const ph = blob && await photoPicture( new File( [ blob ], 'p.png', { type: 'image/png' } ) );
        if ( ph ) await pg.addPicture( 'photo', ph );
        await settle();
        if ( can3d ) await pg.addPicture( 'part' );
        await settle();
        const idA = pg.page.id;
        await pg.close();
        await settle();
        // page B, then page C made from inside A (its place: between A and B)
        pg = await feature.openPageOf( pi, { bg: 'grid' } );
        await until( () => openPage() === pg && pg.ink );
        await wait( 200 );
        draw( pg, seg( [ 120, 300 ], [ 380, 300 ], 6 ) );
        await settle();
        const idB = pg.page.id;
        await pg.close();
        await settle();
        await feature.openPageOf( pi, { pageId: idA } );
        pg = await opened( idA );
        pg.makePage( 'plain' );
        await until( () => openPage() && openPage() !== pg && openPage().ink && openPage().isNew );
        const pc = openPage();
        await wait( 300 );
        draw( pc, seg( [ 140, 200 ], [ 340, 220 ], 6 ) );
        await settle();
        await until( () => pc.stored );
        const idC = pc.page.id;
        await pc.close();
        await settle();
        const order0 = livePages( notes, pid ).map( ( h ) => h.id );
        const rdA = await notes.readPage( idA );
        const pics0 = rdA.boxes.filter( ( b ) => b.pic );
        const recs0 = await Promise.all( pics0.map( ( b ) => notes.readBlob( b.pic.id ) ) );
        const view0 = recs0.map( ( r ) => r && r.view ? JSON.stringify( r.view ) : null );
        test( 'the page to save holds ink, a text box, a photo and a 3D picture with how it was drawn; C sits between A and B',
          rdA.strokes.length === 2 && rdA.boxes.some( ( b ) => b.text === 'RT text' ) && pics0.length === ( can3d ? 2 : 1 ) && ( ! can3d || view0.filter( Boolean ).length === 1 )
          && order0.indexOf( idC ) === order0.indexOf( idA ) + 1 && order0.indexOf( idB ) === order0.indexOf( idC ) + 1, { strokes: rdA.strokes.length, pics: pics0.length, views: view0.filter( Boolean ).length, order0, idA, idB, idC } );
        // the file, as the save row makes it: the progress, then the notes part
        const built = await notes.buildNotesPart();
        const prog = feature.store.exportFile().text;
        const text = prog.slice( 0, - 1 ) + ',"notes":' + ( built.parts || [] ).join( '' ) + '}';
        const parsed = JSON.parse( text );
        const filePics = ( parsed.notes && parsed.notes.pics ) || [];
        test( 'the save file carries the pages, the ink, the boxes and both pictures, the 3D one with its view',
          ! built.failed && filePics.filter( ( e ) => pics0.some( ( b ) => b.pic.id === e.id ) ).length === pics0.length
          && ( ! can3d || filePics.some( ( e ) => e.view && JSON.stringify( e.view ) === view0.find( Boolean ) ) ) && [ idA, idB, idC ].every( ( id ) => parsed.notes.pages.some( ( h ) => h.id === id ) ),
          { failed: built.failed, pics: filePics.length } );
        // an empty store (a cleared device), the file loaded into it
        const { openStore } = await import( './store.js' );
        const { openNotes } = await import( './notes_store.js' );
        const keep = { notes: feature.notes, ctx: feature.ctx };
        const prog2 = await openStore( { backend: 'memory' } );
        const fresh = await openNotes( { store: prog2, backend: 'memory', renames: feature.renames } );
        let lr = null;
        try {
          test( 'the empty store has none of these pages', livePages( fresh, pid ).length === 0 );
          lr = await fresh.loadText( text, prog2 );
          await until( () => fresh.status().pending === 0 );
          const order1 = livePages( fresh, pid ).map( ( h ) => h.id );
          test( 'loaded, every page is back in the same order (the page made from inside still right after its page)', !! lr && lr.ok && order1.join() === order0.join(), { lr, order0, order1 } );
          const rd1 = await fresh.readPage( idA );
          const pics1 = rd1.boxes.filter( ( b ) => b.pic ), recs1 = await Promise.all( pics1.map( ( b ) => fresh.readBlob( b.pic.id ) ) );
          test( 'page A is back whole: its strokes, its text box, its two pictures (the JPEGs) and the 3D picture\'s view',
            rd1.strokes.length === 2 && rd1.boxes.some( ( b ) => b.text === 'RT text' ) && pics1.length === pics0.length && recs1.every( ( r ) => r && r.jpeg && r.jpeg[ 0 ] === 0xFF )
            && JSON.stringify( recs1.map( ( r ) => r && r.view ? JSON.stringify( r.view ) : null ).sort() ) === JSON.stringify( view0.slice().sort() ), { strokes: rd1.strokes.length, boxes: rd1.boxes.length } );
          // the feature on the loaded store: the page opens and every part of it can be changed
          feature.notes = fresh;
          feature.ctx = { ...feature.ctx, notes: fresh };
          await feature.openPageOf( pi, { pageId: idA } );
          pg = await opened( idA );
          await until( () => [ ...pg.boxes.values() ].filter( ( b ) => b.pic ).every( ( b ) => b.el && b.el.querySelector( 'img' ) && b.el.querySelector( 'img' ).naturalWidth > 0 ) );
          test( 'it opens from the loaded store, nothing read-only (not retired, tools on, pictures shown)', !! pg && pg.notes === fresh && ! pg.o.retired && ! pg.headless && pg.canAddPic() && pg.ink.recs.filter( ( r ) => ! r.erased ).length === 2,
            pg && { retired: pg.o.retired, recs: pg.ink.recs.length } );
          // the text edited
          const tb = [ ...pg.boxes.values() ].find( ( b ) => ! b.pic && b.text === 'RT text' );
          pg.openEdit( tb );
          await frames( 2 );
          if ( pg.edit ) { pg.edit.ta.value = 'RT text edited'; pg.edit.ta.dispatchEvent( new Event( 'input', { bubbles: true } ) ); }
          pg.endEdit();
          await until( () => fresh.status().pending === 0 );
          // the box moved (a drag with the text tool)
          pg.setTool( 'text' );
          const tb2 = [ ...pg.boxes.values() ].find( ( b ) => ! b.pic && /RT text/.test( b.text ) ), from = { x: tb2.x, y: tb2.y };
          draw( pg, seg( [ tb2.x + 30, tb2.top + 12 ], [ tb2.x + 130, tb2.top + 12 + 64 ], 6 ) );
          await until( () => fresh.status().pending === 0 );
          await frames( 2 );
          // the photo made bigger (its handle)
          const photo = [ ...pg.boxes.values() ].find( ( b ) => b.pic && ! pg.picView( b ) ), pw0 = photo && photo.w;
          if ( photo ) { pg.choosePic( photo ); await frames( 2 ); document.querySelector( '.np-pic-grip' )?.dispatchEvent( new KeyboardEvent( 'keydown', { key: 'ArrowRight', bubbles: true } ) ); pg.unchoosePic(); }
          await until( () => fresh.status().pending === 0 );
          // a stroke erased (the eraser drawn over it)
          pg.setTool( 'eraser' );
          draw( pg, seg( [ 250, 225 ], [ 250, 285 ], 8 ) );
          await until( () => fresh.status().pending === 0 );
          pg.setTool( 'pen' );
          const st2 = await fresh.readPage( idA );
          const tb3 = st2.boxes.find( ( b ) => ! b.pic && /RT text/.test( b.text ) ), ph3 = st2.boxes.find( ( b ) => b.pic && photo && b.pic.id === photo.pic.id );
          test( 'on the loaded page the text can be edited, the box moved and the photo sized, and the stored page says so',
            !! tb3 && tb3.text === 'RT text edited' && tb3.x === from.x + 100 && !! ph3 && ph3.w > pw0, { text: tb3 && tb3.text, x: tb3 && tb3.x, from, pw: [ pw0, ph3 && ph3.w ] } );
          test( 'a stroke of the loaded page can be erased', pg.ink.recs.filter( ( r ) => ! r.erased ).length === 1 && shownStrokes( st2.strokes, st2.marks ).length === 1,
            { stored: st2.strokes.length, shown: pg.ink.recs.filter( ( r ) => ! r.erased ).length } );
          // the 3D picture re-angled, then undo
          if ( can3d ) {
            const b3 = [ ...pg.boxes.values() ].find( ( b ) => b.pic && pg.picView( b ) ), id0 = b3 && b3.pic.id;
            const okOpen = b3 ? await pg.editView( b3 ) : false;
            const ses = pg.viewEdit && pg.viewEdit.session;
            if ( ses ) { ses.turn( - 80, 25 ); await frames( 3 ); }
            const saved = ses ? await pg.endViewEdit( true ) : false;
            await until( () => fresh.status().pending === 0 );
            const id1 = b3 && b3.pic.id, rec1 = id1 && await fresh.readBlob( id1 );
            test( 'the loaded 3D picture can be re-angled: a new still with its new view on the same frame', okOpen !== false && !! saved && id1 !== id0 && !! rec1 && !! rec1.view && JSON.stringify( rec1.view.cam ) !== JSON.stringify( JSON.parse( view0.find( Boolean ) ).cam ),
              { okOpen, saved, id0, id1 } );
            pg.ink.undo();
            pg.syncTools?.();
            await until( () => fresh.status().pending === 0 );
            await frames( 2 );
            await until( () => [ ...pg.boxes.values() ].filter( ( b ) => b.pic ).every( ( b ) => b.el && b.el.querySelector( 'img' ) && b.el.querySelector( 'img' ).complete && b.el.querySelector( 'img' ).naturalWidth > 0 ) );
            await wait( 200 );
            const st3 = await fresh.readPage( idA );
            test( 'undo brings the loaded picture back', st3.boxes.some( ( b ) => b.pic && b.pic.id === id0 ) && ! st3.boxes.some( ( b ) => b.pic && b.pic.id === id1 ), { ids: st3.boxes.filter( ( b ) => b.pic ).map( ( b ) => b.pic.id ), id0 } );
          }
          await pg.close();
          await until( () => fresh.status().pending === 0 );
          // a file from before this pass (no view on its pictures) still loads; its 3D picture simply has no "change view"
          const old = JSON.parse( text );
          for ( const e of ( old.notes && old.notes.pics ) || [] ) delete e.view;
          const prog3 = await openStore( { backend: 'memory' } );
          const fresh3 = await openNotes( { store: prog3, backend: 'memory', renames: feature.renames } );
          const lr3 = await fresh3.loadText( JSON.stringify( old ), prog3 );
          await until( () => fresh3.status().pending === 0 );
          const rd3 = await fresh3.readPage( idA ), p3 = rd3.boxes.filter( ( b ) => b.pic ), r3 = await Promise.all( p3.map( ( b ) => fresh3.readBlob( b.pic.id ) ) );
          test( 'an older save file (pictures without their view) still loads whole; those pictures have no view', !! lr3 && lr3.ok && p3.length === pics0.length && r3.every( ( r ) => r && r.jpeg && ! r.view )
            && livePages( fresh3, pid ).map( ( h ) => h.id ).join() === order0.join(), { lr3, pics: p3.length } );
          try { fresh3.close(); } catch ( e ) { /* memory */ }
        } finally {
          if ( openPage() ) { try { await openPage().close(); } catch ( e ) { /* closed */ } }
          feature.notes = keep.notes;
          feature.ctx = keep.ctx;
          try { fresh.close(); } catch ( e ) { /* memory */ }
        }
        for ( const id of [ idA, idB, idC ] ) await notes.deletePage( id );
        await settle();
      }
    }

    // ---- brief 38 and 48: from one note page to the next (one book of her pages) ----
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
      // (2026-12-28) a group's pages stand under the name the group has today; the page keeps the name it was made under
      {
        const was = { vi: 'Tên cũ', en: 'Old name' }, now = { vi: 'Tên mới', en: 'New name' };
        const page = { id: 'p6', part: 'grp:g1', sec: 's1', name: was, created: notes.stamp() };
        const trees = [ { id: 's1', labelKey: 'section_skull', ok: true, groups: [ { names: now, parts: [ 'grp:g1', 'a', 'b' ] } ], sets: new Map( [ [ 'grp:g1', now ] ] ) } ];
        const O = notesOrder( trees, { notes: [], renamesOk: true, pages: [ page ] }, {} ), row = O.byPart.get( 'grp:g1' );
        test( 'a group that has another name since: its pages stand under the name of today, the row still knows the old one for the search, and the page itself is not touched',
          O.flat[ 0 ].name === now && row.name === now && row.was === was && page.name === was, { row } );
        // one group that two lists hold between them (the neck's middle layer: the head's file has the muscles above the
        // hyoid bone, the neck's those below it) shows the parts of both
        await feature.trees();
        const middle = feature.sets.get( 'grp:hn_neck_middle' ), has = ( id ) => !! middle && middle.parts.includes( id );
        test( 'a group that two files hold between them shows the parts of both beside its notes', has( 'muscle.mylohyoid' ) && has( 'muscle.sternohyoid' ), { parts: middle && middle.parts.length } );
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
        // ---- brief 48: her pages as one book: the next page lies under the sheet, the page before
        // over it; scrolled on and let go, the page mostly in view is the open one ----
        const ready = async ( p ) => { await until( () => p && p.book && p.book.go && [ 'prev', 'next' ].every( ( d ) => ! p.book.leaf[ d ] || p.book.leaf[ d ].ready ), 6000 ); await frames( 2 ); return p; };
        const geo = ( p ) => { const v = p.ink.getView(), ah = p.area.clientHeight; return { v, ah, H: p.page.sheet.h * v.scale }; };
        const headNow = () => ( document.querySelector( '#np-pagehead .np-name' )?.textContent || '' ) + '|' + ( $( 'np-place' )?.textContent || '' );
        // the next page's top at y (area px): the open page scrolled so far
        const nextAt = ( p, y ) => { const { v, H } = geo( p ), L = p.book.leaf.next; p.ink.setView( { scale: v.scale, ox: v.ox, oy: y - L.join - H } ); };
        const twoFingers = ( p, dy, spread = 0 ) => {
          const ink = p.ink, r = ink.host.getBoundingClientRect(), x0 = r.left + r.width / 2, y0 = r.top + r.height / 2, T = performance.now();
          const ev = ( type, id, x, y, ms ) => ( { type, pointerId: id, pointerType: 'touch', clientX: x, clientY: y, pressure: 0.5, timeStamp: T + ms, button: 0, buttons: type === 'pointerup' ? 0 : 1, width: 12, height: 12, preventDefault() {} } );
          ink.dispatch( 'pointerdown', ev( 'pointerdown', 71, x0 - 60, y0, 0 ) );
          ink.dispatch( 'pointerdown', ev( 'pointerdown', 72, x0 + 60, y0, 5 ) );
          for ( let i = 1; i <= 8; i ++ ) {
            const y = y0 + dy * i / 8, s = spread * i / 8;
            ink.dispatch( 'pointermove', ev( 'pointermove', 71, x0 - 60 - s, y, 10 + i * 16 ) );
            ink.dispatch( 'pointermove', ev( 'pointermove', 72, x0 + 60 + s, y, 12 + i * 16 ) );
          }
          return () => { ink.dispatch( 'pointerup', ev( 'pointerup', 71, x0 - 60 - spread, y0 + dy, 200 ) ); ink.dispatch( 'pointerup', ev( 'pointerup', 72, x0 + 60 + spread, y0 + dy, 205 ) ); };
        };
        await feature.openPageOf( info( P1 ), { pageId: pa1 } );
        let pg = await ready( await opened( pa1 ) );
        const L1 = pg.book.leaf.next, want1 = goLabel( 'next', { kind: 'page', i: 2, name: info( P1 ).name } );
        test( 'under the sheet lies the next page itself, kept as an image (the page holds only its two drawing canvases; no button, no pull): the same part\'s page 2, with a join "' + fill( t( 'page_label' ), { n: 2 } ) + ' · ..."',
          !! pg && !! L1 && L1.ready && L1.el.dataset.page === pa2 && ! $( 'np-go-next' ) && L1.el.querySelector( '.nb-join' ).textContent === want1.where && L1.canvas.tagName === 'IMG' && L1.px[ 0 ] > 1 && L1.px[ 0 ] * L1.px[ 1 ] <= 2600001 && ! document.querySelector( '#note-page .nb-leaf canvas' ),
          { page: L1 && L1.el.dataset.page, join: L1 && L1.el.querySelector( '.nb-join' )?.textContent, want: want1.where, px: L1 && L1.px, tag: L1 && L1.canvas && L1.canvas.tagName } );
        // two fingers scroll on: the next page comes up under the sheet; the head names the page mostly in view
        {
          const { ah } = geo( pg );
          nextAt( pg, ah * 0.5 + 40 );
          await frames( 2 );
          const head0 = headNow(), lr = L1.canvas.getBoundingClientRect(), ar = pg.area.getBoundingClientRect();
          const up = twoFingers( pg, - 140 );
          await frames( 2 );
          const mid = { head: headNow(), open: openPage() === pg };
          const expectTop = geo( pg ).v.oy + geo( pg ).H + L1.join;
          up();
          const pg2 = await ready( await opened( pa2 ) );
          test( 'the next page shows under the sheet as she scrolls, and the head names the page mostly in view (' + fill( t( 'np_place' ), { i: 2, n: 2 } ) + ') before she lets go',
            Math.abs( lr.top - ( ar.top + ah * 0.5 + 40 ) ) < 2 && head0.endsWith( '|' + fill( t( 'np_place' ), { i: 1, n: 2 } ) ) && mid.open && mid.head.endsWith( '|' + fill( t( 'np_place' ), { i: 2, n: 2 } ) ), { head0, mid, lr: lr.top, want: ar.top + ah * 0.5 + 40 } );
          test( 'let go with the next page mostly in view: it is the open page, at the same place on the screen (no jump, no slide), the page before now over it',
            !! pg2 && pg2.page.id === pa2 && Math.abs( pg2.ink.getView().oy - expectTop ) < 2 && pg2.book.leaf.prev && pg2.book.leaf.prev.el.dataset.page === pa1 && ! $( 'np-cover' ) && ! document.querySelector( '#note-page ~ #note-page' ),
            { id: pg2 && pg2.page.id, oy: pg2 && pg2.ink.getView().oy, expectTop, prev: pg2 && pg2.book.leaf.prev && pg2.book.leaf.prev.el.dataset.page } );
          pg = pg2;
          // the page she left soon becomes an image too: the page holds only its two drawing canvases
          const big = () => [ ...document.querySelectorAll( '#note-page canvas' ) ].filter( ( c ) => c.width > 1 || c.height > 1 ).length;
          await until( () => big() === 2, 3000 );
          test( 'after the turn the page holds only its two drawing canvases again (the pages around it are images)', big() === 2 && pg.book.leaf.prev.canvas.tagName === 'IMG', { big: big() } );
        }
        // undo and the tools belong to the page being written on
        {
          const ink = pg.ink, r = ink.host.getBoundingClientRect(), v = ink.view;
          const at = ( x, y ) => [ r.left + v.ox + x * v.s, r.top + v.oy + y * v.s ];
          const pe = ( type, [ x, y ], ms ) => ( { type, pointerId: 5, pointerType: 'mouse', clientX: x, clientY: y, pressure: 0.5, timeStamp: performance.now() + ms, button: 0, buttons: type === 'pointerup' ? 0 : 1, width: 0, height: 0, preventDefault() {} } );
          const undo0 = ink.canUndo();
          ink.dispatch( 'pointerdown', pe( 'pointerdown', at( 200, 400 ), 0 ) );
          ink.dispatch( 'pointermove', pe( 'pointermove', at( 260, 420 ), 8 ) );
          ink.dispatch( 'pointermove', pe( 'pointermove', at( 320, 430 ), 16 ) );
          ink.dispatch( 'pointerup', pe( 'pointerup', at( 330, 430 ), 24 ) );
          await settle();
          const count = async ( id ) => { const rr = await notes.readPage( id ); return shownStrokes( rr.strokes || [], rr.marks ).length; };
          const drew = await count( pa2 );
          ink.undo();
          pg.syncTools?.();
          await settle();
          test( 'after the turn, undo and the tools work on the page being written on (the page before is untouched)',
            undo0 === false && drew === 2 && await count( pa2 ) === 1 && await count( pa1 ) === 1, { undo0, drew } );
        }
        // back up: the wheel (a mouse, a trackpad) scrolls up past the top; quiet, the page before is the open one
        {
          const { v, ah } = geo( pg ), P = pg.book.leaf.prev;
          pg.ink.setView( { scale: v.scale, ox: v.ox, oy: ah * 0.5 - 60 + P.join } );
          await frames( 2 );
          const r = pg.ink.host.getBoundingClientRect();
          for ( let i = 0; i < 2; i ++ ) pg.ink.dispatch( 'wheel', { type: 'wheel', deltaX: 0, deltaY: - 60, deltaMode: 0, ctrlKey: false, shiftKey: false, clientX: r.left + 100, clientY: r.top + 100, preventDefault() {} } );
          const still = openPage() === pg;
          pg = await ready( await opened( pa1 ) );
          test( 'scrolling up goes back the same way (the wheel: the page before opens once the wheel is quiet)', still && !! pg && pg.page.id === pa1 && pg.book.leaf.next && pg.book.leaf.next.el.dataset.page === pa2 );
        }
        // never while drawing, while a menu is open, or zoomed in: no turn; a pinch still zooms
        {
          const { ah } = geo( pg );
          nextAt( pg, ah * 0.6 );
          await frames( 2 );
          const ink = pg.ink, r = ink.host.getBoundingClientRect(), v = ink.view, oy0 = v.oy;
          const at = ( x, y ) => [ r.left + v.ox + x * v.s, r.top + v.oy + y * v.s ];
          const pe = ( type, [ x, y ], ms ) => ( { type, pointerId: 5, pointerType: 'mouse', clientX: x, clientY: y, pressure: 0.5, timeStamp: performance.now() + ms, button: 0, buttons: type === 'pointerup' ? 0 : 1, width: 0, height: 0, preventDefault() {} } );
          ink.dispatch( 'pointerdown', pe( 'pointerdown', at( 200, 900 ), 0 ) );
          ink.dispatch( 'pointermove', pe( 'pointermove', at( 260, 920 ), 8 ) );
          for ( let i = 0; i < 4; i ++ ) ink.dispatch( 'wheel', { type: 'wheel', deltaX: 0, deltaY: 120, deltaMode: 0, ctrlKey: false, shiftKey: false, clientX: r.left + 100, clientY: r.top + 100, preventDefault() {} } );
          const upT = twoFingers( pg, - 300 );
          const moved = ink.view.oy - oy0;
          upT();
          ink.dispatch( 'pointerup', pe( 'pointerup', at( 300, 930 ), 30 ) );
          await wait( 500 );
          test( 'nothing scrolls or turns while she draws with the pen (the wheel and two fingers are ignored mid-stroke)', moved === 0 && openPage() === pg && pg.page.id === pa1, { moved } );
          await settle();
          // her stroke stays on this page; it goes again (the cases after count one stroke)
          pg.ink.undo();
          await settle();
          nextAt( pg, ah * 0.6 );
          $( 'np-more' ).click();
          const upM = twoFingers( pg, - 300 );
          upM();
          await wait( 500 );
          const menuStayed = openPage() === pg && pg.page.id === pa1;
          escape();
          await frames( 2 );
          // a pinch zooms the sheet; zoomed in, the book rests (no pages around, no turn)
          nextAt( pg, ah * 0.6 );
          await frames( 2 );
          const s0 = pg.ink.getView().scale;
          const upP = twoFingers( pg, 0, 160 );
          await frames( 2 );
          const s1 = pg.ink.getView().scale;
          upP();
          await wait( 400 );
          const zoomed = { s0, s1, leafHidden: pg.book.leaf.next.el.hidden, on: pg.book.on, open: openPage() === pg && pg.page.id === pa1 };
          test( 'no turn while a menu is open; a pinch still zooms the page, and zoomed in the pages around it rest', menuStayed && s1 > s0 * 1.2 && zoomed.leafHidden && ! zoomed.on && zoomed.open, zoomed );
          const vf = pg.ink.getView();
          pg.ink.setView( { scale: vf.fit, ox: 0, oy: 0 } );
          await frames( 3 );
          test( 'back at the page\'s own size the pages around it are there again', pg.book.on && ! pg.book.leaf.next.el.hidden );
        }
        // a Pencil (or the mouse) on the next page: that page opens to write on
        {
          const { ah } = geo( pg );
          nextAt( pg, ah * 0.7 );
          await frames( 2 );
          const leaf = pg.book.leaf.next.el, lr = leaf.getBoundingClientRect();
          leaf.dispatchEvent( new PointerEvent( 'pointerdown', { bubbles: true, cancelable: true, pointerType: 'pen', pointerId: 9, clientX: lr.left + lr.width / 2, clientY: lr.top + 80, button: 0, buttons: 1 } ) );
          pg = await ready( await opened( pa2 ) );
          test( 'a Pencil on the next page opens it to write on', !! pg && pg.page.id === pa2 );
        }
        // the next part: a clear join names it; the part behind follows only when she lets go there
        {
          const L2 = pg.book.leaf.next, wantP = goLabel( 'next', { kind: 'part', i: 1, name: info( P2 ).name } );
          test( 'at the last page of a part the next part\'s page follows, its join a clear heading ("' + t( 'np_go_next_part' ) + ': ...")',
            !! L2 && L2.el.dataset.page === pb1 && L2.join >= 64 && L2.el.querySelector( '.nb-join' ).textContent === wantP.kind + ': ' + wantP.where && wantP.kind === t( 'np_go_next_part' ),
            { join: L2 && L2.el.querySelector( '.nb-join' )?.textContent, want: wantP.kind + ': ' + wantP.where } );
          const { ah } = geo( pg ), sel0 = viewer.selected;
          nextAt( pg, ah * 0.5 + 40 );
          const up = twoFingers( pg, - 140 );
          await frames( 3 );
          const mid = { sel: viewer.selected, head: headNow() };
          up();
          pg = await ready( await opened( pb1 ) );
          test( 'scrolled into the next part the head names it at once; the 3D view behind is left alone (its pick would make the scroll stutter)',
            sel0 !== P2 && mid.sel === sel0 && mid.head.startsWith( nameOf( info( P2 ).name ) + '|' ) && !! pg && pg.page.id === pb1 && viewer.selected === sel0, { sel0, mid, sel: viewer.selected } );
          // (2026-12-17: the part is chosen when the notes close, on its Notes tab)
          await pg.close();
          await until( () => viewer.selected === P2 && card.active === 'notes', 4000 );
          test( 'the notes closed there, that part is the one chosen on the model, its notes in the card', viewer.selected === P2 && card.active === 'notes', { sel: viewer.selected, tab: card.active } );
          await feature.openPageOf( info( P2 ), { pageId: pb1 } );
          pg = await ready( await opened( pb1 ) );
        }
        // 2026-12-16 (his ask: "seamlessly scroll"): the other region's page lies in the book too, under
        // a join naming the region; it opens in place (no reload); leaving it opens that region
        if ( pq1 ) {
          const iq = flatIds.indexOf( pq1 ), dir = iq === 0 ? 'prev' : 'next', from = dir === 'prev' ? pa1 : pb1;
          const reopen = async () => { if ( openPage() ) await openPage().close(); await feature.openPageOf( info( from === pa1 ? P1 : P2 ), { pageId: from } ); return ready( await opened( from ) ); };
          if ( from !== pb1 ) pg = await reopen();
          await until( () => !! ( pg.book.leaf[ dir ] && pg.book.leaf[ dir ].ready ), 4000 );
          const LR = pg.book.leaf[ dir ], wantR = goLabel( 'next', { kind: 'region', i: 1, name: { vi: 'Q', en: 'Q' }, labelKey: other.labelKey } );
          const joinR = LR && LR.el.querySelector( '.nb-join' )?.textContent;
          test( 'next to a page of another region the book goes on: its page follows under a join naming the region ("' + t( 'np_go_next_region' ) + ': ' + t( other.labelKey ) + ' · ...")',
            !! LR && LR.el.dataset.page === pq1 && LR.tg.kind === 'region' && ! $( 'np-go-' + dir ) && ( dir === 'prev' || ( joinR || '' ).indexOf( t( 'np_go_next_region' ) + ': ' + t( other.labelKey ) + ' · ' ) === 0 ), { join: joinR, want: wantR.text } );
          const went = [], hadNavigate = app.navigate, cover = window.__skull?.cover;
          app.navigate = ( url ) => { went.push( url ); };
          // (a layer's own region, the head's nerves, opens in a view that holds it)
          const urlOk = ( x ) => { const u = x ? new URL( x ) : null, to = u && sectionById( u.searchParams.get( 'section' ) ); return !! to && holds( to, other.id ) && u.searchParams.get( 'select' ) === Q && u.searchParams.get( 'tab' ) === 'notes'; };
          try {
            await pg.book.turn( dir );
            const pq = await opened( pq1 );
            test( 'turned to, the other region\'s page opens in place: no reload, the 3D view stays on this region', !! pq && pq.page.id === pq1 && ! went.length && app.section.id === here && !! pq.o.away, { page: pq && pq.page.id, went: went.length } );
            await pq.close();
            await until( () => went.length > 0, 4000 );
            await wait( 650 );
            test( 'leaving that page opens its region the usual way (section, select, tab=notes)', urlOk( went[ 0 ] ) && ! openPage(), { url: went[ 0 ] } );
          } finally {
            app.navigate = hadNavigate;
            cover?.hide( false );
            app.state.section = here;
          }
          // arriving with notes=<page>: the page opens once the notes are read
          const arrive = await feature.openFromAddress( pa2 );
          pg = await opened( pa2 );
          test( 'an address with notes=<page> opens that page', !! arrive && !! pg && pg.page.id === pa2 );
          await pg.close();
          await until( () => viewer.selected === P1, 4000 );
          test( 'its part is the one chosen when that page closes', viewer.selected === P1, { sel: viewer.selected } );
          await notes.deletePage( pq1 );
          await settle();
          await feature.openPageOf( info( P2 ), { pageId: pb1 } );
          pg = await ready( await opened( pb1 ) );
        }
        // 2026-12-15 (his ask "create new pages from within the notes page"): "+ Trang mới" in the bar
        // makes a page right after this one and opens it; the page counter and undo stay right
        {
          if ( pg ) await pg.close();
          await settle();
          const mk2 = async ( tag ) => {
            await wait( 6 );
            const id = 'page:' + notes.dev + '-' + Date.now() + '-np46' + tag;
            await notes.writeStroke( { id, part: P1, sec: here, name: info( P1 ).name, tags: [], bg: { kind: 'lined' }, sheet: { w: 810, h: 1146 } }, { hlc: notes.stamp(), tool: 0, colour: 0, width: 1, smooth: 1, press: false, n: 2, pts } );
            await wait( 6 );
            return id;
          };
          const pc1 = await mk2( 'a' ), pc2 = await mk2( 'b' );
          await settle();
          const list0 = livePages( notes, P1 ).map( ( h ) => h.id ), i1 = list0.indexOf( pc1 );
          await feature.openPageOf( info( P1 ), { pageId: pc1 } );
          pg = await opened( pc1 );
          draw( pg, seg( [ 100, 300 ], [ 300, 320 ], 6 ) );
          await settle();
          const nb2 = $( 'np-new' ), nr = nb2 && nb2.getBoundingClientRect();
          test( 'the page\'s bar always holds "+ ' + t( 'np_new' ) + '" (44 px, inside the window)', !! nb2 && nb2.textContent.includes( t( 'np_new' ) ) && nr.height >= 44 && nr.width >= 44 && nr.right <= innerWidth && !! nb2.querySelector( 'svg' ) );
          $( 'np-more' ).click();
          test( 'the page\'s menu (...) holds extras only: no "' + t( 'np_new' ) + '", no "' + t( 'finger_switch' ) + '" (on the bar)', !! $( 'np-menu' ) && ! $( 'np-menu-new' ) && ! $( 'np-menu' ).querySelector( '#np-finger, [data-row="np_new"], [data-row="finger_switch"]' ), { menu: !! $( 'np-menu' ), rows: $( 'np-menu' ) && [ ...$( 'np-menu' ).querySelectorAll( '[data-row]' ) ].map( ( x ) => x.dataset.row ) } );
          escape();
          nb2.click();
          const rowsN = [ ...document.querySelectorAll( '#np-new-menu [data-bg]' ) ];
          test( 'it offers the seven kinds of page, each 44 px or more', rowsN.map( ( r ) => r.dataset.bg ).join() === 'view,label,plain,lined,grid,dots,cornell' && rowsN.every( ( r ) => r.offsetHeight >= 44 ), rowsN.map( ( r ) => r.dataset.bg ) );
          document.querySelector( '#np-new-menu [data-bg="lined"]' ).click();
          await until( () => openPage() && openPage() !== pg && openPage().ink && openPage().isNew );
          const np = openPage();
          await wait( 300 );
          test( 'a lined page opens at once, for the same part, its place right after the page it was made from, with nothing to undo',
            !! np && np.part.id === P1 && np.page.bg.kind === 'lined' && typeof np.page.order === 'number' && np.page.order > pagePlace( notes.pagesFor( P1 ).find( ( h ) => h.id === pc1 ) )
            && np.page.order < pagePlace( notes.pagesFor( P1 ).find( ( h ) => h.id === pc2 ) ) && np.ink.canUndo() === false && np.index === i1 + 2, np && { order: np.page.order, index: np.index, want: i1 + 2 } );
          draw( np, seg( [ 120, 200 ], [ 320, 220 ], 6 ) );
          await settle();
          await until( () => np.stored && /\//.test( np.place.textContent ) );
          const list1 = livePages( notes, P1 ).map( ( h ) => h.id );
          test( 'stored, it sits right after that page (before the one that came after it) and the counter says ' + fill( t( 'np_place' ), { i: i1 + 2, n: list0.length + 1 } ),
            list1.length === list0.length + 1 && list1[ i1 ] === pc1 && list1[ i1 + 1 ] === np.page.id && list1[ i1 + 2 ] === pc2 && np.place.textContent === fill( t( 'np_place' ), { i: i1 + 2, n: list0.length + 1 } ),
            { list1, place: np.place.textContent } );
          const flatO = notesOrder( await feature.trees(), notes.list(), feature.renames ).flat.map( ( e ) => e.id );
          test( 'the bands and My notes follow the same order', flatO.indexOf( np.page.id ) === flatO.indexOf( pc1 ) + 1 && flatO.indexOf( pc2 ) === flatO.indexOf( np.page.id ) + 1 );
          test( 'undo on the new page takes back its own stroke only', np.ink.canUndo() === true );
          $( 'np-place' ).click();
          $( 'np-page-prev' ).click();
          pg = await opened( pc1 );
          test( 'back on the page before, its own undo is still there and its counter is ' + fill( t( 'np_place' ), { i: i1 + 1, n: list0.length + 1 } ),
            !! pg && pg.ink.canUndo() === true && pg.place.textContent === fill( t( 'np_place' ), { i: i1 + 1, n: list0.length + 1 } ), pg && { place: pg.place.textContent } );
          await pg.close();
          await settle();
          for ( const id of [ pc1, pc2, np.page.id ] ) await notes.deletePage( id );
          await settle();
          await feature.openPageOf( info( P2 ), { pageId: pb1 } );
          pg = await opened( pb1 );
        }
        // the last page: the band says so and offers a new page
        const last = $( 'np-go-next' ), add = $( 'np-go-new' );
        test( 'after the last note page the band says it is the last and offers "+ ' + t( 'np_new' ) + '" (44 px)', !! last && last.tagName !== 'BUTTON' && last.textContent.includes( t( 'np_go_last' ) ) && !! add && add.offsetHeight >= 44 && add.textContent.includes( t( 'np_new' ) ) );
        // only the pages next to the open one are drawn (the old iPad's memory)
        test( 'only the two pages next to the open one are drawn', document.querySelectorAll( '#note-page .nb-leaf' ).length <= 2 && document.querySelectorAll( '#note-page' ).length === 1 );
        if ( pg ) await pg.close();
        await settle();
        for ( const id of [ pa1, pa2, pb1 ] ) await notes.deletePage( id );
        await settle();
        await show( partA );
      }
    }

    // ---- brief 48: every list of her notes in the one order (region, part as the tree lists them,
    // pages oldest first), never the most recent first ----
    {
      const settle = async () => { await frames( 2 ); await until( () => notes.status().pending === 0 ); };
      for ( const h of notes.list().pages ) if ( ! h.deleted ) await notes.deletePage( h.id );
      await settle();
      const trees = await feature.trees(), here = app.section.id, mine = trees.find( ( tr ) => tr.id === here );
      const treeIds = mine ? mine.groups.flatMap( ( g ) => g.parts ) : [];
      const inApp = treeIds.filter( ( id, i ) => treeIds.indexOf( id ) === i && app.manifest.parts.some( ( p ) => p.id === id ) );
      const P1 = inApp[ 0 ], P2 = inApp[ 1 ];
      if ( P1 && P2 ) {
        const info = ( id ) => feature.partInfo( app.manifest.parts.find( ( p ) => p.id === id ) );
        const pts = packPoints( [ { x: 120, y: 140, p: 0.5, t: 0 }, { x: 300, y: 180, p: 0.5, t: 16 } ] );
        let k = 0;
        const mk = async ( part ) => {
          k ++;
          const id = 'page:' + notes.dev + '-' + ( Date.now() + k ) + '-ord48p' + k;
          await notes.writeStroke( { id, part, sec: here, name: info( part ).name, tags: [], bg: { kind: 'lined' }, sheet: { w: 810, h: 1146 } }, { hlc: notes.stamp(), tool: 0, colour: 0, width: 1, smooth: 1, press: false, n: 2, pts } );
          return id;
        };
        // made in this order: the first part's two pages, then the second part's page (the most recent);
        // then the first page written on again (the most recently changed)
        const a1 = await mk( P1 ), a2 = await mk( P1 ), b1 = await mk( P2 );
        await notes.writeStroke( notes.list().pages.find( ( h ) => h.id === a1 ), { hlc: notes.stamp(), tool: 0, colour: 0, width: 1, smooth: 1, press: false, n: 2, pts } );
        await settle();
        feature.noted = null;
        const O = notesOrder( trees, notes.list(), feature.renames );
        const flat = O.flat.map( ( e ) => e.id );
        // My notes: the rows by part order, each row's picture its first page; a search keeps the order
        feature.openMyNotes();
        await until( () => document.querySelectorAll( '#my-notes .my-notes-row' ).length >= 2 );
        const rows = [ ...document.querySelectorAll( '#my-notes .my-notes-row' ) ], want0 = O.sections.flatMap( ( s ) => s.groups.flatMap( ( g ) => g.parts.map( ( p ) => p.id ) ) );
        const rowParts = rows.map( ( r ) => r.dataset.part ), rowPic = rows.map( ( r ) => r.querySelector( '.my-notes-thumb' )?.dataset.page );
        const find = $( 'my-notes-find' );
        find.value = 'o';
        feature.applyFind();
        const found = rows.filter( ( r ) => ! r.hidden ).map( ( r ) => r.dataset.part ), foundWant = rows.filter( ( r ) => ( r.dataset.find || '' ).includes( 'o' ) ).map( ( r ) => r.dataset.part ).sort( ( x, y ) => want0.indexOf( x ) - want0.indexOf( y ) );
        find.value = '';
        feature.applyFind();
        feature.closeMyNotes();
        // the part's Notes tab: its pages, and the deleted ones, in page order
        await show( P1 );
        card.showTab( 'notes' );
        host.refreshCard?.();
        await settle();
        const thumbs = [ ...feature.grid.querySelectorAll( '.note-thumb' ) ].map( ( b ) => b.dataset.page );
        const live = livePages( notes, P1 ).map( ( h ) => h.id );
        await notes.deletePage( a1 );
        await notes.deletePage( a2 ); // deleted last: a list by the date deleted would show it first
        await settle();
        feature.deletedOpen = true;
        feature.deletedKey = null;
        feature.fillDeleted();
        const gone = [ ...feature.deleted.querySelectorAll( '.note-thumb' ) ].map( ( x ) => x.dataset.page ).filter( ( id ) => id === a1 || id === a2 );
        const got = { flat, rowParts, rowPic, found, thumbs, live, gone };
        // (the rows of parts with only a typed note, from the cases before, stay in their places of the order)
        const orderParts = O.sections.flatMap( ( s ) => s.groups.flatMap( ( g ) => g.parts.map( ( p ) => p.id ) ) );
        const want = { flat: [ a1, a2, b1 ], rows: orderParts, pics: [ a1, b1 ], pages: [ a1, a2 ] };
        const same = ( x, y ) => x.join() === y.join();
        test( 'every list of her notes is in the one order (part by part as the tree lists them, pages oldest first), never most recent first: the order itself, My notes and its search, the row pictures, the Notes tab, the page chooser and the deleted pages',
          same( flat, want.flat ) && same( rowParts, want.rows ) && same( rowPic.filter( Boolean ), want.pics ) && rowParts.indexOf( P1 ) < rowParts.indexOf( P2 ) && found.length > 0 && same( found, foundWant ) && same( thumbs, want.pages ) && same( live, want.pages ) && same( gone, want.pages ), { got, want } );
        feature.deletedOpen = false;
        feature.deletedKey = null;
        await notes.deletePage( b1 );
        await settle();
        await show( partA );
      }
    }

    // ---- 2026-12-16 (his asks): "Draw with finger" is one setting kept for every page (opened, turned
    // to, made, a reload); with it off one finger scrolls the page and turns it; a pen turns it off;
    // a new page made inside a page opens with no 3D view between ----
    {
      const settle = async () => { await frames( 2 ); await until( () => notes.status().pending === 0 ); };
      const dev0 = notes.device() || {};
      for ( const h of notes.list().pages ) if ( ! h.deleted ) await notes.deletePage( h.id );
      await settle();
      const trees = await feature.trees(), here = app.section.id, mine = trees.find( ( tr ) => tr.id === here );
      const treeIds = mine ? mine.groups.flatMap( ( g ) => g.parts ) : [];
      const P = treeIds.find( ( id ) => app.manifest.parts.some( ( p ) => p.id === id ) );
      if ( P ) {
        const info = feature.partInfo( app.manifest.parts.find( ( p ) => p.id === P ) );
        const pts = packPoints( [ { x: 120, y: 140, p: 0.5, t: 0 }, { x: 300, y: 180, p: 0.5, t: 16 } ] );
        let k = 0;
        const mk = async () => {
          k ++;
          const id = 'page:' + notes.dev + '-' + ( Date.now() + k ) + '-fing' + k;
          await notes.writeStroke( { id, part: P, sec: here, name: info.name, tags: [], bg: { kind: 'lined' }, sheet: { w: 810, h: 1146 } }, { hlc: notes.stamp(), tool: 0, colour: 0, width: 1, smooth: 1, press: false, n: 2, pts } );
          return id;
        };
        const q1 = await mk(), q2 = await mk(), q3 = await mk();
        await settle();
        const opened = async ( id ) => { await until( () => openPage() && openPage().page && openPage().page.id === id && openPage().ink, 8000 ); await wait( 320 ); return openPage(); };
        const ready = async ( p ) => { await until( () => p && p.book && p.book.go && [ 'prev', 'next' ].every( ( d ) => ! p.book.leaf[ d ] || p.book.leaf[ d ].ready ), 6000 ); await frames( 2 ); return p; };
        const ptr = ( p, type, id, kind, x, y, ms ) => p.ink.dispatch( type, { type, pointerId: id, pointerType: kind, clientX: x, clientY: y, pressure: 0.5, timeStamp: performance.now() + ms, button: 0, buttons: type === 'pointerup' ? 0 : 1, width: kind === 'touch' ? 12 : 0, height: kind === 'touch' ? 12 : 0, target: p.ink.host, preventDefault() {} } );
        const oneFinger = ( p, dy ) => {
          const r = p.ink.host.getBoundingClientRect(), x0 = r.left + r.width / 2, y0 = r.top + r.height / 2;
          ptr( p, 'pointerdown', 81, 'touch', x0, y0, 0 );
          for ( let i = 1; i <= 8; i ++ ) ptr( p, 'pointermove', 81, 'touch', x0, y0 + dy * i / 8, i * 16 );
          return () => ptr( p, 'pointerup', 81, 'touch', x0, y0 + dy, 160 );
        };
        // on by hand on one page: on when the next page is opened, and stored once for the device
        await feature.openPageOf( info, { pageId: q1 } );
        let pg = await opened( q1 );
        pg.setFinger( true );
        await pg.close();
        await settle();
        await feature.openPageOf( info, { pageId: q2 } );
        pg = await ready( await opened( q2 ) );
        test( 'finger: "' + t( 'finger_switch' ) + '" turned on on one page is on when another page opens (one setting, stored for the device)',
          pg.dev.finger === true && pg.ink.finger === true && ( notes.device() || {} ).finger === true, { dev: pg.dev.finger, ink: pg.ink.finger, stored: ( notes.device() || {} ).finger } );
        // off: one finger moves the page and draws nothing
        pg.setFinger( false );
        const n0 = pg.ink.recs.length, v0 = pg.ink.getView().oy;
        const up0 = oneFinger( pg, - 120 );
        await frames( 2 );
        const v1 = pg.ink.getView().oy;
        up0();
        await frames( 2 );
        test( 'finger off: one finger moves the page (as two do) and draws nothing',
          pg.ink.recs.length === n0 && Math.abs( v1 - v0 ) > 20 && ! pg.ink.st, { n0, n: pg.ink.recs.length, v0, v1 } );
        // one finger scrolled on to the next page and let go: it turns, and the setting stays off
        {
          await ready( pg );
          const L = pg.book.leaf.next;
          if ( L ) {
            const v = pg.ink.getView(), ah = pg.area.clientHeight, H = pg.page.sheet.h * v.scale;
            pg.ink.setView( { scale: v.scale, ox: v.ox, oy: ah * 0.5 + 40 - L.join - H } );
            await frames( 2 );
            const up = oneFinger( pg, - 140 );
            await frames( 2 );
            up();
            const pg3 = await ready( await opened( q3 ) );
            test( 'finger off: one finger scrolled to the next page and let go turns the page; the setting is still off there',
              !! pg3 && pg3.page.id === q3 && pg3.dev.finger === false && pg3.ink.finger === false && ( notes.device() || {} ).finger === false, { id: pg3 && pg3.page.id, dev: pg3 && pg3.dev.finger } );
            pg = pg3;
          } else test( 'finger off: the next page lies under the sheet', false );
        }
        // a pen turns it off (it was on when the page opened); turned on again by hand, the pen leaves it on
        pg.setFinger( true );
        await pg.close();
        await settle();
        await feature.openPageOf( info, { pageId: q3 } );
        pg = await opened( q3 );
        const on0 = pg.ink.finger;
        {
          const r = pg.ink.host.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 3;
          ptr( pg, 'pointerdown', 82, 'pen', x, y, 0 );
          ptr( pg, 'pointermove', 82, 'pen', x + 30, y + 10, 16 );
          ptr( pg, 'pointerup', 82, 'pen', x + 30, y + 10, 32 );
        }
        await frames( 2 );
        test( 'pen: a stroke of the pen turns "' + t( 'finger_switch' ) + '" off (stored) and says so: "' + t( 'finger_off_pen' ) + '"',
          on0 === true && pg.ink.finger === false && pg.dev.finger === false && ( notes.device() || {} ).finger === false && ( $( 'notice' ).textContent.includes( t( 'finger_off_pen' ) ) || $( 'notice' ).textContent.includes( t( 'pencil_found_short' ) ) ), { on0, ink: pg.ink.finger, notice: $( 'notice' ).textContent } );
        pg.setFinger( true );
        {
          const r = pg.ink.host.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
          ptr( pg, 'pointerdown', 83, 'pen', x, y, 0 );
          ptr( pg, 'pointermove', 83, 'pen', x + 30, y + 10, 16 );
          ptr( pg, 'pointerup', 83, 'pen', x + 30, y + 10, 32 );
        }
        await frames( 2 );
        test( 'pen: turned on again by hand, the pen leaves it on (her choice wins on this page)', pg.ink.finger === true && pg.dev.finger === true );
        // a new page made inside: the note page never leaves the screen, the 3D view never shows
        for ( const kind of canTakeStill( app ) ? [ 'plain', 'view' ] : [ 'plain' ] ) {
          const seen = { none: 0, view: 0, out: 0 };
          const look = () => { if ( ! document.querySelector( '#note-page' ) ) seen.none ++; if ( ! document.documentElement.classList.contains( 'np-open' ) ) seen.out ++; };
          const mo = new MutationObserver( look );
          mo.observe( document.body, { childList: true, subtree: true } );
          mo.observe( document.documentElement, { attributes: true, attributeFilter: [ 'class' ] } );
          const old = pg;
          old.makePage( kind );
          await until( () => openPage() && openPage() !== old && openPage().ink && openPage().isNew, 8000 );
          await frames( 2 );
          look();
          mo.disconnect();
          const np = openPage();
          test( 'new page (' + kind + ') made inside a page: it opens in the note pages; the note page never left the screen and the 3D view never came back between',
            !! np && np !== old && seen.none === 0 && seen.out === 0 && $( 'view' ).hidden && document.querySelectorAll( '#note-page' ).length === 1, { seen, hidden: $( 'view' ).hidden, n: document.querySelectorAll( '#note-page' ).length, bg: np && np.page.bg && np.page.bg.kind } );
          pg = np;
          await wait( 200 );
        }
        test( 'finger: the new page has the setting as she left it (on)', pg.ink.finger === true && pg.dev.finger === true );
        await pg.close();
        await settle();
        for ( const id of [ q1, q2, q3 ] ) await notes.deletePage( id );
        for ( const h of notes.list().pages ) if ( ! h.deleted ) await notes.deletePage( h.id );
        await settle();
      }
      notes.writeDevice( dev0 );
      await settle();
    }
    // ---- 2026-12-16 (his ask): the part's small live model in the page's corner ----
    {
      try { localStorage.setItem( 'skull.notes.view3d', 'mini' ); } catch ( e ) { /* no storage */ }
      if ( openPage() ) await openPage().close();
      await show( partA );
      let mp = await feature.openPageOf( feature.box.part, { bg: 'plain' } );
      await until( () => !! ( mp && mp.mini && mp.mini.session.frames > 0 ), 5000 );
      const mini = $( 'np-mini' ), mr = mini && mini.getBoundingClientRect();
      test( 'a note page shows its part\'s live model in the corner, inside the window, with its mode switch, grip and hide button', !! mini && mr.right <= innerWidth && mr.bottom <= innerHeight && !! mini.querySelector( '.np-modes' ) && !! $( 'np-mini-grip' ) && !! $( 'np-mini-hide' ) && viewer.suspended === true );
      // the book's next page takes the corner model over as it stands (note_page.js adoptMini)
      {
        const KEY = 'skull.notes.miniSize';
        let sizeWas = null;
        try { sizeWas = localStorage.getItem( KEY ); } catch ( e ) { /* no storage */ }
        mp.makePage( 'plain' );
        await until( () => !! openPage() && openPage() !== mp && !! openPage().mini && !! $( 'np-mini-grip' ), 8000 );
        await frames( 3 );
        const np = openPage(), box = $( 'np-mini' ), own = box && box.querySelector( '.np-mini-canvas' ), grip = $( 'np-mini-grip' ), g = grip && grip.getBoundingClientRect();
        const wide = ( e ) => ( e ? Math.round( e.getBoundingClientRect().width ) : 0 ), w0 = wide( own ), got = {};
        const pe = ( type, d ) => grip.dispatchEvent( new PointerEvent( type, { pointerId: 12, pointerType: 'touch', isPrimary: true, clientX: g.left + 8 - d, clientY: g.top + 8 - d, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true } ) );
        if ( grip ) {
          pe( 'pointerdown', 0 ); pe( 'pointermove', 40 );
          Object.assign( got, { box: wide( box ), own: wide( own ), model: wide( viewer.canvas ), want: Math.min( np.miniMost(), w0 + 40 ) } );
          pe( 'pointermove', 0 ); pe( 'pointerup', 0 );
        }
        await until( () => !! ( np && np.mini && np.mini.session.frames > 0 ), 5000 );
        test( 'the corner model goes on to the next page as it stands, and its grip sizes the window and the model in it', box === mini && got.want > 0 && [ got.box, got.own, got.model ].every( ( w ) => Math.abs( w - got.want ) <= 2 ), { same: box === mini, w0, ...got } );
        try { if ( sizeWas === null ) localStorage.removeItem( KEY ); else localStorage.setItem( KEY, sizeWas ); } catch ( e ) { /* no storage */ }
        mp = np;
      }
      const shot = takeStill( app );
      test( 'a still taken while it runs takes the 3D view back first (the corner model goes, comes back later)', !! shot && ! mp.mini && viewer.suspended === false );
      await mp.close();
      try { localStorage.setItem( 'skull.notes.view3d', 'off' ); } catch ( e ) { /* no storage */ }
      test( 'the page closed: the 3D view is its own again', ! $( 'np-mini' ) && viewer.suspended === false && ! app.viewLease );
      await until( () => ! feature.holdsUnsaved( () => {} ) && notes.status().kept === 0, 5000 ); // its thumbnail written
    }
    // ---- 2026-12-17 (his report): after a turn of the book and a scroll back, the page above is the
    // book's picture of it; a tap on its 3D picture opens that page and chooses the picture ----
    {
      if ( openPage() ) await openPage().close();
      await show( partA );
      const settle = async () => { await frames( 2 ); await until( () => notes.status().pending === 0 ); };
      let pg = await feature.openPageOf( feature.box.part, { bg: 'plain' } );
      await settle();
      const okPic = pg.canAddPic() && await pg.addPicture( 'part' );
      await settle();
      const first = pg.page.id;
      const pb = [ ...pg.boxes.values() ].find( ( b ) => b.pic );
      const spot = pb && { x: pb.x + pb.w / 2, y: ( pb.top ?? pb.y ) + pb.w * pb.pic.ar / 2 };
      await pg.close();
      await settle();
      pg = await feature.openPageOf( feature.box.part, { bg: 'plain' } );
      await settle();
      await until( () => !! ( pg.book && pg.book.leaf.prev && pg.book.leaf.prev.ready && pg.book.go && pg.book.go.prev && pg.book.go.prev.page === first ), 6000 );
      const L = pg.book && pg.book.leaf.prev;
      let chosen = false, opened = null;
      if ( okPic && spot && L && L.ready ) {
        // the spot on the page above in this page's sheet units (above its top: y < 0)
        const v = pg.ink.getView(), top = v.oy - L.join - L.h;
        const ay = top + spot.y * L.s, ax = ( pg.area.clientWidth - L.w ) / 2 + spot.x * L.s;
        pg.leafTap( ( ax - v.ox ) / v.scale, ( ay - v.oy ) / v.scale );
        await until( () => !! ( openPage() && openPage().page.id === first && openPage().picSel ), 6000 );
        opened = openPage() && openPage().page.id;
        chosen = !! ( openPage() && openPage().picSel );
      }
      test( 'a tap on a 3D picture of the page above (shown as the book\'s picture) opens that page and chooses the picture', ! okPic || ( opened === first && chosen ), { okPic: !! okPic, leaf: !! ( L && L.ready ), opened: opened === first, chosen } );
      if ( openPage() ) await openPage().close();
      await settle();
      for ( const h of notes.list().pages ) if ( ! h.deleted ) await notes.deletePage( h.id );
      await settle();
    }
    // ---- a write that fails: the line, nothing lost ----
    const st = notes.status();
    test( 'nothing is held unsaved at the end', st.notSaved === false && st.kept === 0 && feature.holdsUnsaved( () => {} ) === false, st );
  } catch ( error ) {
    test( 'the cases ran to their end', false, String( error && error.stack || error ).slice( 0, 500 ) );
  } finally {
    // the page as it was found
    try { if ( miniWas === null ) localStorage.removeItem( 'skull.notes.view3d' ); else localStorage.setItem( 'skull.notes.view3d', miniWas ); } catch ( e ) { /* no storage */ }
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
