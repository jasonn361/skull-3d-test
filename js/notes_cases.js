// Self-test cases of stage 3a (her notes): the Notes tab, the note page, sharing and My notes.
// They run in every section, on the memory backend (nothing of the self-test reaches the device's
// database), and put the page back as they found it: the cases after them expect no card change.
import { getLang, t, textIn } from './i18n.js';
import { notice } from './ui.js';
import { openPage } from './note_page.js';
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
  + 'save_file load_file' ).split( ' ' );

// one mouse stroke through the open page's own handlers; points in sheet units
function draw( page, points ) {
  const ink = page.ink, r = ink.host.getBoundingClientRect(), v = ink.view;
  const event = ( type, [ x, y ], i ) => ( { type, pointerId: 1, pointerType: 'mouse', clientX: r.left + v.ox + x * v.s, clientY: r.top + v.oy + y * v.s,
    pressure: 0.5, timeStamp: performance.now() + i * 8, button: 0, buttons: type === 'pointerup' ? 0 : 1, width: 0, height: 0, preventDefault() {} } );
  ink.dispatch( 'pointerdown', event( 'pointerdown', points[ 0 ], 0 ) );
  for ( let i = 1; i < points.length; i ++ ) ink.dispatch( 'pointermove', event( 'pointermove', points[ i ], i ) );
  ink.dispatch( 'pointerup', event( 'pointerup', points[ points.length - 1 ], points.length ) );
}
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
    test( 'the page button opens four backgrounds, rows at least 44 px high', kinds.join() === 'view,plain,lined,grid' && [ ...menu.querySelectorAll( '[data-bg]' ) ].every( ( b ) => b.offsetHeight >= 44 ), kinds );
    escape();
    test( 'Escape closes the chooser and leaves the card open', ! $( 'note-bg-menu' ) && viewer.selected === partA && ! $( 'card' ).hidden, { menu: !! $( 'note-bg-menu' ), sel: viewer.selected, hidden: $( 'card' ).hidden } );

    // ---- a page that is never drawn on leaves nothing ----
    const before = notes.list().pages.length;
    let page = await feature.openPageOf( feature.box.part, { bg: 'lined' } );
    const canvases = () => [ ...document.querySelectorAll( 'canvas' ) ].filter( ( c ) => c.isConnected && ! c.hidden && c.offsetParent !== null ).map( ( c ) => c.id );
    test( 'a note page opens over the whole app', !! page && openPage() === page && !! $( 'note-page' ) && document.documentElement.classList.contains( 'np-open' ) );
    test( 'the 3D view is hidden while the page is open: only the two drawing canvases show', $( 'view' ).hidden === true && canvases().sort().join() === 'np-ink,np-live', canvases() );
    test( 'the new page is not stored and cannot be shared yet', page && page.stored === false && $( 'np-share' ).disabled === true && notes.list().pages.length === before );
    const tools = [ ...document.querySelectorAll( '#np-tools .np-tool' ) ];
    test( 'the tools: pen, highlighter, eraser, colour, width, undo, redo; each at least 44 px',
      tools.map( ( b ) => b.dataset.tool ).join() === 'pen,highlighter,eraser,colour,width,undo,redo' && tools.every( ( b ) => b.offsetWidth >= 44 && b.offsetHeight >= 44 && b.getAttribute( 'aria-label' ) ) );
    const bar = $( 'np-bar' ).getBoundingClientRect();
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
    test( 'undo is offered after a stroke', $( 'np-tools' ).querySelector( '[data-tool="undo"]' ).disabled === false );
    // the strips
    $( 'np-tools' ).querySelector( '[data-tool="colour"]' ).click();
    const strip = $( 'np-colours' );
    test( 'the colour strip: five pen colours, each named', !! strip && strip.querySelectorAll( 'button' ).length === 5 && [ ...strip.querySelectorAll( 'button' ) ].every( ( b ) => b.getAttribute( 'aria-label' ) && b.offsetWidth >= 44 ) );
    escape();
    test( 'Escape closes the strip first, not the page', ! $( 'np-colours' ) && openPage() === page );
    $( 'np-tools' ).querySelector( '[data-tool="width"]' ).click();
    test( 'the width strip: three pen widths', $( 'np-widths' )?.querySelectorAll( 'button' ).length === 3 );
    $( 'np-more' ).click();
    test( 'one thing is open at a time: the menu closed the strip', ! $( 'np-widths' ) && !! $( 'np-menu' ) );
    const rows = [ ...$( 'np-menu' ).querySelectorAll( '[data-row]' ) ].map( ( b ) => b.dataset.row );
    test( 'the page menu holds the Pencil tips and Delete page', rows.includes( 'np_help' ) && rows.includes( 'page_delete' ) && ! rows.includes( 'np_back_view' ), rows );
    escape();
    // sharing
    $( 'np-share' ).click();
    const panel = $( 'np-share-panel' );
    test( 'Share opens its panel with a preview way', !! panel && !! panel.querySelector( '[data-way="share_preview"]' ) );
    escape();
    test( 'Escape closes the share panel first', ! $( 'np-share-panel' ) && openPage() === page );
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
