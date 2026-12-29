// Her notes on the page (stage 3a, STAGE3A-SPEC 2): the card's Notes tab (the typed note, the
// other versions, the pages and the deleted list), the note mark of the parts list, My notes, the
// two file rows of the Display menu and the failure lines. The store is js/notes_store.js; the
// drawing screen is js/note_page.js. Mounted by main.js after the first frame, as a feature.
import { openStore, stampOf } from './store.js';
import { loadRenames, nowId } from './content.js';
import { openNotes, mapId, isRetired, shownDeleted, pageOrder, otherBlocks, deletedList, TEXT_MAX, BOOKMARK } from './notes_store.js';
import { compareHlc } from './review.js';
import { SECTIONS, REGISTRY, sectionFromRegion, sectionWithLayer, homeOf, holds, secAlias } from './sections.js';
import { fold } from './tree.js';
import { hasLangs, treeIn, otherHeadings } from './joined.js';
import { addSectionText, fill, getLang, nameCap, nameOf, t } from './i18n.js';
import { notice, leave } from './ui.js';
const HOLD_MS = 500, HOLD_PX = 10; // a hold on a page's thumbnail (2026-12-16)
import { canTakeStill, bytesUrl } from './still.js';
import { openNotePage, openPage, livePages, makeThumb, readBlob, labelEntries, el, button, icon } from './note_page.js';
import { openLabelChooser } from './label_group.js';

const $ = ( id ) => document.getElementById( id );
const BOX_MIN = 66; // the note box with no text: two lines
const TYPE_MS = 1000; // a change is never more than this away from a write (2.2)
const NOTICE_MS = 12000;
const two = ( n ) => String( n ).padStart( 2, '0' );
const wallOf = ( hlc ) => { const s = stampOf( hlc ); return s ? s.wall : 0; };

// brief 38: one order of all her notes. Region by region in the registry's order (trees: the
// sections' parts trees, NotesFeature.trees()), part by part in the tree's order (a part whose tree
// could not be read stays under its own region, after the tree's parts), each part's pages oldest
// first. My notes lists the parts in this order and a note page's bands ("Trang tiếp", "Trang
// trước") follow it. list: notes.list(). also: the header of a page not stored yet (the page open
// now), put after its part's pages. Returns { byPart, sections: [ { tree, groups: [ { names, parts } ] } ],
// rest (parts no longer in the app), flat: [ { id, part, sec, labelKey, name, i, n } ] (the pages) }.
// 2026-12-16 (his ask: "where would this page go?"): a label diagram of more than one part (the
// skull, the hand, a pick of parts) is filed by what it covers, not by the part chosen when it was
// made: under "Hình điền chú thích" at the end of its region (the part keeps it in its Notes tab)
export const DIAGRAMS = '@diagrams:';
export const GROUP = 'grp:';
export const isGroup = ( id ) => typeof id === 'string' && id.startsWith( GROUP );
// How many parts a group has, a part and its other side counted once. (Its list of ids holds each part of the tree with
// both sides added, also where the tree has them itself, "muscle.trapezius_r_l": until 2026-12-28 the seven superficial
// muscles of the back counted as 21)
const partCount = ( ids ) => new Set( ids.map( ( id ) => id.replace( /(_[rl])+$/, '' ) ) ).size;
const DIAGRAM_NAMES = { vi: 'Hình điền chú thích', en: 'Label diagrams' };
export function wideDiagram( h ) {
  const g = h && h.bg && h.bg.label && h.bg.label.group;
  return !! ( g && Array.isArray( g.parts ) && g.parts.length > 1 );
}
// (2026-12-18) the regions whose parts have notes: every ready region on its own and, right after a region,
// the regions of its other layers (the leg's muscles: "member" regions with layer_of), which have their own
// tree and notes but no entry of their own in the region list
export function noteRegions() {
  const out = [];
  for ( const s of SECTIONS.filter( ( x ) => ! x.members || x.base ) ) {
    // (the skull brings the ear bones with it: here each has its own notes list)
    out.push( s.base ? sectionFromRegion( REGISTRY.regions.find( ( r ) => r.id === s.id ), REGISTRY.regions, true ) : s );
    for ( const r of REGISTRY.regions || [] ) {
      if ( r.status !== 'member' || ! Array.isArray( r.layer_of ) || r.layer_of[ 0 ] !== s.id || r.members ) continue;
      let m = null;
      try { m = sectionFromRegion( r ); } catch ( e ) { m = null; }
      if ( ! m ) continue;
      if ( r.label && typeof r.label === 'object' ) addSectionText( m.labelKey, r.label );
      out.push( m );
    }
  }
  return out;
}
// the region list's entry that opens a region's notes: the region itself; a layer's own region (the head's nerves, the
// arm's ligaments) with the region it belongs to, added to what is in view (current: the section's id) when it can be;
// else the smallest view holding it
export function entryFor( sec, current = null ) {
  return SECTIONS.find( ( s ) => s.id === sec ) || sectionWithLayer( sec, current )
    || SECTIONS.filter( ( s ) => ! s.mix && ( s.members || [] ).some( ( m ) => m.id === sec ) ).sort( ( a, b ) => a.members.length - b.members.length )[ 0 ] || null;
}
export function notesOrder( trees, list, renames, also = null ) {
  const byPart = new Map();
  const of = ( id ) => { if ( ! byPart.has( id ) ) byPart.set( id, { id, note: null, pages: [], name: null, sec: null } ); return byPart.get( id ); };
  for ( const r of list.notes ) if ( r.text.trim() ) { const p = of( mapId( r.part, renames ) ); p.note = r; p.name = r.name; p.sec = r.sec; }
  for ( const h of list.pages ) {
    if ( shownDeleted( h ) ) continue;
    if ( wideDiagram( h ) && h.sec ) { const hs = secAlias( h.sec ); const p = of( DIAGRAMS + hs ); p.pages.push( h ); p.name = DIAGRAM_NAMES; p.sec = hs; p.diagrams = true; continue; }
    const p = of( mapId( h.part, renames ) ); p.pages.push( h ); if ( ! p.name ) { p.name = h.name; p.sec = h.sec; }
  }
  if ( also && ! list.pages.some( ( h ) => h.id === also.id ) ) {
    const p = of( mapId( also.part, renames ) );
    p.pages.push( also );
    if ( ! p.name ) { p.name = also.name; p.sec = also.sec; }
  }
  // (2026-12-28) a group's notes stand under the name the group has today, also when it was called something else when
  // they were made (the textbook's groups: "Các cơ quanh ổ mắt" is "Các cơ mắt"). What is stored stays as it was; `was`
  // is the name they were made under, and the search still finds them by it
  for ( const tree of trees ) for ( const [ id, names ] of tree.sets || [] ) {
    const p = byPart.get( id );
    if ( p && ( p.name?.vi !== names.vi || p.name?.en !== names.en ) ) { p.was = p.was || p.name; p.name = names; }
  }
  // her order of a part's pages (2026-12-15: a page made from inside another sits right after it)
  for ( const p of byPart.values() ) p.pages.sort( pageOrder );
  const idLists = trees.map( ( tr ) => ( tr.ok ? tr.groups.flatMap( ( g ) => g.parts ) : null ) );
  const gone = new Set( [ ...byPart.values() ].filter( ( p ) => ! p.diagrams && isRetired( p.id, renames || {}, idLists, list.renamesOk ) ).map( ( p ) => p.id ) );
  const placed = new Set(), sections = [];
  // a part two regions show (the pelvis view's hip bone, sacrum and coccyx) is filed under the region its
  // notes were made in when that region shows it, else under the first region that does
  const holders = new Map();
  for ( const tree of trees ) if ( tree.ok ) for ( const g of tree.groups ) for ( const id of g.parts ) {
    if ( ! holders.has( id ) ) holders.set( id, new Set() );
    holders.get( id ).add( tree.id );
  }
  const filedHere = ( id, tree ) => { const sec = byPart.get( id ).sec; return sec === tree.id || ! holders.get( id )?.has( sec ); };
  for ( const tree of trees ) {
    const groups = [];
    for ( const g of tree.groups ) {
      const mine = g.parts.filter( ( id ) => byPart.has( id ) && ! gone.has( id ) && ! placed.has( id ) && filedHere( id, tree ) );
      if ( ! mine.length ) continue;
      for ( const id of mine ) placed.add( id );
      groups.push( { names: g.names, parts: mine.map( ( id ) => byPart.get( id ) ) } );
    }
    const loose = [];
    for ( const p of byPart.values() ) if ( ! p.diagrams && ! placed.has( p.id ) && ! gone.has( p.id ) && p.sec === tree.id ) { placed.add( p.id ); loose.push( p ); }
    if ( loose.length ) groups.push( { names: null, parts: loose } );
    // (2026-12-18, simpler group notes) a region's group notes come first, in a list of their own
    const sets = [];
    for ( const g of groups ) { sets.push( ...g.parts.filter( ( p ) => isGroup( p.id ) ) ); g.parts = g.parts.filter( ( p ) => ! isGroup( p.id ) ); }
    for ( let i = groups.length - 1; i >= 0; i -- ) if ( ! groups[ i ].parts.length ) groups.splice( i, 1 );
    if ( sets.length ) groups.unshift( { names: null, sets: true, parts: sets } );
    const dg = byPart.get( DIAGRAMS + tree.id );
    if ( dg ) { placed.add( dg.id ); groups.push( { names: DIAGRAM_NAMES, parts: [ dg ] } ); }
    sections.push( { tree, groups } );
  }
  const rest = [ ...byPart.values() ].filter( ( p ) => ! placed.has( p.id ) );
  const flat = [];
  for ( const { tree, groups } of sections ) for ( const g of groups ) for ( const p of g.parts ) {
    p.pages.forEach( ( h, i ) => flat.push( { id: h.id, part: p.diagrams ? mapId( h.part, renames ) : p.id, sec: tree.id, labelKey: tree.labelKey, name: p.diagrams ? ( h.bg.label.group.names || p.name ) : p.name, diag: !! p.diagrams, i: i + 1, n: p.pages.length } ) );
  }
  return { byPart, sections, rest, flat };
}

export async function mountNotes( app, host, options = {} ) {
  if ( ! app.sectionCard ) return null;
  const feature = new NotesFeature( app, host, options );
  await feature.mount();
  return feature;
}

class NotesFeature {
  constructor( app, host, options ) {
    this.app = app; this.host = host; this.options = options;
    this.card = app.sectionCard;
    this.viewer = app.viewer;
    this.notes = null;
    this.box = null; // the note box's state for the part shown
    this.thumbs = new Map(); // page id -> { url } (this visit)
    this.thumbWait = []; // pages whose thumbnail is to be made when the list is idle
    this.noted = null; // the part ids that have notes (the note mark), worked out when asked
    this.deletedOpen = false;
    this.menu = null; // the open background chooser
    this.my = null; // the open My notes panel
    this.clock = { now: () => Date.now(), set: ( fn, ms ) => setTimeout( fn, ms ), clear: ( id ) => clearTimeout( id ) };
  }

  async mount() {
    const { app, host } = this, memory = !! this.options.selftest;
    // renames.json is the page's to fetch (the store makes no request); null: could not load
    const renames = await loadRenames();
    this.renames = renames;
    // her progress store first (its device id is the notes' too), then the notes; the self-test
    // never touches the database
    this.store = await openStore( memory ? { backend: 'memory' } : {} );
    this.store.setRenames?.( renames );
    this.notes = await openNotes( { store: this.store, backend: memory ? 'memory' : undefined, renames } );
    this.ctx = { app, host, notes: this.notes };
    this.build();
    this.card.addTab( 'notes', 'tab_notes', ( panel, context ) => this.render( panel, context ) );
    this.panel = this.card.tabs.get( 'notes' ).panel;
    this.panel.classList.add( 'notes-panel' );
    // the tab went out of sight (another tab, a group card): what she typed is stored at once
    new MutationObserver( () => { if ( this.panel.hidden ) this.flushText(); } ).observe( this.panel, { attributes: true, attributeFilter: [ 'hidden' ] } );
    this.viewer.on( 'select', () => { this.flushText(); this.closeBgMenu(); } );
    const hide = () => { if ( document.visibilityState === 'hidden' ) this.flushText(); };
    document.addEventListener( 'visibilitychange', hide );
    window.addEventListener( 'pagehide', () => this.flushText() );
    window.addEventListener( 'resize', () => this.closeBgMenu() );
    this.notes.onChange( ( m ) => this.storeChanged( m ) );
    this.mountDrawer();
    this.mountMenu();
    this.card.onGroupCard = ( id, panel ) => { this.groupCardNotes( id, panel ).catch( () => {} ); };
    app.notes = this;
    host.refreshTree?.();
    if ( host.params.get( 'tab' ) === 'notes' ) this.card.showTab( 'notes' );
    host.refreshCard();
    if ( host.params.get( 'panel' ) === 'mynotes' ) this.openMyNotes();
    // brief 38: a band of the other region sent her here to a page
    const want = host.params.get( 'notes' );
    if ( want && /^page:[\w.-]+$/.test( want ) ) this.addressOpen = this.openFromAddress( want, host.params.get( 'pic' ) ).catch( () => null );
    return this;
  }

  // ---- what the page asks ----
  // a group of the Parts list: its page count (0: none yet), or null where it has no notes button
  // (not a group of this region's notes, or a group of one part with no pages)
  groupNotes( nodeId ) {
    if ( ! this.treeData ) { if ( ! this.setsAsked ) { this.setsAsked = true; this.trees().then( () => this.host.refreshTree?.() ).catch( () => {} ); } return null; }
    const g = this.sets.get( GROUP + nodeId );
    if ( ! g || ! holds( this.app.section, g.sec ) ) return null;
    const n = livePages( this.notes, g.id ).length;
    return g.single && ! n ? null : n;
  }
  openGroupNotes( nodeId ) {
    const info = this.groupInfo( GROUP + nodeId );
    if ( ! info ) return;
    const pages = livePages( this.notes, info.id );
    this.openPageOf( info, pages.length ? { pageId: pages[ 0 ].id } : { bg: 'lined' } );
  }
  // a part has notes: a typed note that is not empty, or a page that is not deleted (2.9)
  hasNotes( id ) {
    if ( ! this.noted ) {
      const set = new Set(), list = this.notes.list();
      for ( const r of list.notes ) if ( r.text.trim() ) set.add( mapId( r.part, this.renames ) );
      for ( const h of list.pages ) if ( ! shownDeleted( h ) ) set.add( mapId( h.part, this.renames ) );
      this.noted = set;
    }
    return this.noted.has( id );
  }
  // Before the page leaves by itself (the section switch, a My notes row of the other section):
  // false when nothing of hers is held only in memory. Else every kept write is tried once more
  // at once; go() runs only if that empties the queue, and the line shows otherwise.
  holdsUnsaved( go ) {
    const dirty = !! ( this.box && this.box.dirty );
    const held = () => { const st = this.notes.status(); return st.pending > 0 || st.notSaved; };
    if ( ! dirty && ! held() ) return false;
    Promise.resolve( this.flushText() ).then( () => this.notes.flushKept() ).catch( () => {} ).then( () => {
      if ( ! held() ) go();
      else { notice( () => t( 'notes_not_saved' ), NOTICE_MS ); this.refresh(); }
    } );
    return true;
  }
  // a preset group as a page's "part": { id: 'grp:<node>', name, sec, parts } (null: not a group of the app now)
  groupInfo( id ) {
    const g = this.sets && this.sets.get( id );
    if ( ! g ) return null;
    // the model's ids: a tree names a paired part once, the model has it with its side
    const parts = g.parts.filter( ( p ) => this.viewer.parts.has( p ) );
    return { id: g.id, name: g.names, sec: g.sec, parts: parts.length ? parts : g.parts };
  }
  // the card of a group: its notes (the pages, a new page)
  async groupCardNotes( cardId, panel ) {
    await this.trees();
    panel.querySelector( '#group-notes' )?.remove();
    const g = [ ...this.sets.values() ].find( ( x ) => x.card === cardId && holds( this.app.section, x.sec ) );
    if ( ! g || ! panel.isConnected ) return;
    const pages = livePages( this.notes, g.id );
    if ( g.single && ! pages.length ) return;
    const box = el( 'div', 'group-notes' );
    box.id = 'group-notes';
    box.append( el( 'h3', 'group-notes-title', t( 'group_notes' ) ) );
    const row = el( 'div', 'group-notes-row' );
    if ( pages.length ) {
      const open = button( 'group-notes-open' );
      open.id = 'group-notes-open';
      open.append( icon( 'notes', 20 ), el( 'span', null, fill( t( 'group_notes_open' ), { n: pages.length } ) ) );
      open.addEventListener( 'click', () => { const info = this.groupInfo( g.id ); if ( info ) this.openPageOf( info, { pageId: pages[ 0 ].id } ); } );
      row.append( open );
    }
    if ( g.single ) { box.append( row ); panel.append( box ); return; }
    const add = button( 'group-notes-new' );
    add.id = 'group-notes-new';
    add.append( icon( 'plus', 20 ), el( 'span', null, t( 'group_notes_new' ) ) );
    add.addEventListener( 'click', () => { const info = this.groupInfo( g.id ); if ( info ) this.openPageOf( info, { bg: 'lined' } ); } );
    row.append( add );
    box.append( row, el( 'p', 'group-notes-hint', t( 'group_notes_hint' ) ) );
    panel.append( box );
  }
  partInfo( part ) {
    // (brief 64: in a region made of other regions a note belongs to the part's own region, as if made there)
    return { id: part.id, name: { vi: part.vi || part.en || part.id, en: part.en || part.vi || part.id }, sec: homeOf( this.app.section, part.id, this.app.manifest ) };
  }

  // ---- the Notes tab ----
  build() {
    const body = this.body = el( 'div' );
    body.id = 'notes-body';
    this.fail = el( 'div', 'notes-fail' );
    this.fail.setAttribute( 'role', 'status' );
    this.fail.hidden = true;
    const ta = this.ta = el( 'textarea' );
    ta.id = 'note-text';
    ta.rows = 2;
    ta.maxLength = TEXT_MAX;
    ta.setAttribute( 'autocapitalize', 'sentences' );
    ta.addEventListener( 'input', () => this.typed() );
    ta.addEventListener( 'blur', () => this.flushText() );
    ta.addEventListener( 'focus', () => {
      // upright: the sheet goes tall and the box to the top of the body, clear of the keyboard
      if ( matchMedia( this.app.WIDE ).matches ) return;
      this.host.sheetTo?.( 'tall' );
      const cardBody = $( 'card-body' );
      cardBody.scrollTop = Math.max( 0, this.ta.offsetTop - cardBody.offsetTop - 4 );
    } );
    this.state = el( 'p' );
    this.state.id = 'note-state';
    this.state.setAttribute( 'role', 'status' );
    this.others = el( 'div', 'note-others' );
    this.pages = el( 'div' );
    this.pages.id = 'note-pages';
    this.pageLine = el( 'div', 'note-page-line' );
    this.pageCount = el( 'span', 'note-page-count' );
    const add = this.addBtn = button( 'note-add' );
    add.id = 'note-page-add';
    add.setAttribute( 'aria-haspopup', 'true' );
    add.setAttribute( 'aria-expanded', 'false' );
    add.addEventListener( 'click', () => { if ( this.menu ) this.closeBgMenu( true ); else this.openBgMenu(); } );
    this.pageLine.append( this.pageCount, add );
    this.grid = el( 'div', 'note-thumbs' );
    this.pages.append( this.pageLine, this.grid );
    this.deleted = el( 'div' );
    this.deleted.id = 'notes-deleted';
    // 2026-12-17 (his ask: group notes were hidden): the part's groups, each with its own notes, right
    // under the part's pages
    this.groupLine = el( 'div', 'note-groups' );
    this.groupLine.id = 'note-groups';
    this.groupLine.hidden = true;
    body.append( this.fail, this.pages, this.groupLine, ta, this.state, this.others, this.deleted );
    if ( typeof IntersectionObserver === 'function' ) {
      this.seen = new IntersectionObserver( ( entries ) => {
        for ( const e of entries ) if ( e.isIntersecting ) { this.seen.unobserve( e.target ); this.loadThumb( e.target ); }
      }, { rootMargin: '120px' } );
    }
  }

  // called by the card each time it draws the tab (a selection, the language, a refresh)
  render( panel, { part } ) {
    if ( ! part ) return;
    if ( this.body.parentNode !== panel ) panel.replaceChildren( this.body );
    if ( ! this.box || this.box.part.id !== part.id ) {
      this.flushText();
      this.closeBgMenu();
      this.deletedOpen = false;
      this.box = { part: this.partInfo( part ), base: null, hist: {}, dirty: false, inflight: 0, timer: null, lastKey: 0, stored: false };
      this.loadBox();
    }
    this.refresh();
  }

  // the stored text, its stamp (the box's base) and its hist into the box
  loadBox() {
    const b = this.box, rec = this.notes.noteFor( b.part.id );
    b.base = rec ? rec.hlc : null;
    b.hist = rec ? rec.hist : {};
    const text = rec ? rec.text : '';
    if ( this.ta.value !== text ) this.ta.value = text;
    b.stored = false;
    this.fitBox();
    this.syncSaved();
  }
  fitBox() {
    const ta = this.ta, cardBody = $( 'card-body' );
    const max = Math.max( BOX_MIN, Math.round( ( cardBody ? cardBody.clientHeight : 400 ) / 2 ) );
    ta.style.height = 'auto';
    const h = Math.max( BOX_MIN, Math.min( max, ta.scrollHeight + 2 ) );
    ta.style.height = h + 'px';
    if ( h !== this.boxH ) { const first = this.boxH === undefined; this.boxH = h; if ( ! first ) this.layoutSoon(); }
  }
  // the sheet's heights follow a body that changed height (the 46 % rule), once per frame at most
  layoutSoon() {
    if ( this.layoutDue ) return;
    this.layoutDue = true;
    requestAnimationFrame( () => { this.layoutDue = false; if ( ! openPage() ) this.host.layout( false, false ); } );
  }

  typed() {
    const b = this.box;
    if ( ! b ) return;
    b.dirty = true;
    b.lastKey = this.clock.now();
    if ( b.timer === null ) b.timer = this.clock.set( () => { b.timer = null; this.writeText( b ); }, TYPE_MS );
    this.fitBox();
    this.syncSaved();
    this.state.classList.toggle( 'full', this.ta.value.length >= TEXT_MAX );
    if ( this.ta.value.length >= TEXT_MAX ) { this.state.textContent = t( 'note_full' ); this.state.hidden = false; }
  }
  // one write of the box's text; resolves when it is stored or kept
  writeText( b ) {
    if ( b.timer !== null ) { this.clock.clear( b.timer ); b.timer = null; }
    if ( ! b.dirty ) return b.pending || Promise.resolve();
    b.dirty = false;
    b.inflight ++;
    const text = this.box === b ? this.ta.value : b.text;
    b.pending = this.notes.writeText( b.part.id, text, b.base, b.hist, { name: b.part.name, sec: b.part.sec } ).then( ( r ) => {
      b.inflight --;
      if ( r && r.hlc ) { b.base = r.hlc; b.hist = r.hist || {}; }
      b.stored = !! ( r && r.stored );
      this.noted = null;
      if ( this.box === b ) { this.syncSaved(); this.refreshRest(); }
      this.host.refreshTree?.();
    }, () => { b.inflight --; } );
    return b.pending;
  }
  // at once: the box lost focus, the tab or the part changed, a page or My notes opens, the page hides
  flushText() {
    const b = this.box;
    if ( ! b ) return Promise.resolve();
    if ( this.box === b ) b.text = this.ta.value;
    return b.dirty ? this.writeText( b ) : ( b.pending || Promise.resolve() );
  }
  // "Saved on this device": only when everything is stored and her last key is a second old
  syncSaved() {
    const b = this.box, st = this.state;
    if ( ! b ) return;
    // a full box keeps its line, drawn again here so it follows the language
    if ( this.ta.value.length >= TEXT_MAX ) { st.classList.add( 'full' ); st.textContent = t( 'note_full' ); st.hidden = false; return; }
    st.classList.remove( 'full' );
    this.clock.clear( this.savedTimer );
    const quiet = this.clock.now() - b.lastKey;
    const ok = ! b.dirty && b.inflight === 0 && b.stored && ! this.notes.status().notSaved;
    if ( ok && quiet < TYPE_MS ) this.savedTimer = this.clock.set( () => this.syncSaved(), TYPE_MS - quiet + 10 );
    const show = ok && quiet >= TYPE_MS;
    st.textContent = show ? t( 'note_saved' ) : '';
    st.classList.toggle( 'on', show );
  }

  storeChanged( m ) {
    // the store's status changed (notSaved, spaceLow, pending, unreadable, fallback; either way):
    // the failure lines follow by themselves (2.13)
    if ( m && m.kind === 'status' ) { if ( this.box ) this.syncFail(); return; }
    this.noted = null;
    this.host.refreshTree?.();
    const b = this.box;
    // a box with no change of hers takes the stored text at once; one with a change keeps it
    if ( b && ! b.dirty && b.inflight === 0 && ( ! m || m.kind !== 'page' ) ) {
      const rec = this.notes.noteFor( b.part.id );
      if ( ( rec ? rec.hlc : null ) !== b.base ) this.loadBox();
    }
    if ( m && m.kind === 'page' && m.id ) this.dropThumb( m.id );
    if ( m && ( m.kind === 'load' || m.kind === 'all' ) ) for ( const id of [ ...this.thumbs.keys() ] ) this.dropThumb( id );
    this.refresh();
    if ( this.my ) this.fillMyNotes();
  }

  shown() { return !! this.box && ! this.panel.hidden && this.body.isConnected; }
  refresh() {
    if ( ! this.box ) return;
    const b = this.box, name = nameOf( b.part.name );
    this.ta.placeholder = t( 'note_placeholder' );
    this.ta.setAttribute( 'aria-label', fill( t( 'note_label' ), { name } ) );
    this.syncSaved();
    this.refreshRest();
  }
  refreshRest() {
    if ( ! this.box ) return;
    this.syncFail();
    this.fillOthers();
    this.fillPages();
    this.fillDeleted();
    this.layoutSoon();
  }

  // the failure lines (2.13): never a dialog, nothing asked
  syncFail() {
    const st = this.notes.status(), rows = [];
    if ( st.unreadable ) rows.push( t( 'notes_unreadable' ) );
    if ( st.notSaved ) { rows.push( t( 'notes_not_saved' ) ); if ( st.spaceLow ) rows.push( t( 'notes_space_low' ) ); }
    const key = rows.join( '\n' );
    if ( key === this.failKey ) return;
    this.failKey = key;
    this.fail.replaceChildren( ...rows.map( ( text ) => el( 'p', null, text ) ) );
    this.fail.hidden = ! rows.length;
  }

  timeOf( hlc ) {
    const d = new Date( wallOf( hlc ) ), now = new Date( this.clock.now() );
    const hm = two( d.getHours() ) + ':' + two( d.getMinutes() ), dm = two( d.getDate() ) + '/' + two( d.getMonth() + 1 );
    return d.toDateString() === now.toDateString() ? hm : fill( t( 'note_other_time' ), { hm, dm } );
  }
  dateOf( hlc ) {
    const d = new Date( wallOf( hlc ) );
    return two( d.getDate() ) + '/' + two( d.getMonth() + 1 ) + '/' + d.getFullYear();
  }

  // the other versions of the note, newest first (2.3)
  fillOthers() {
    const b = this.box, rec = this.notes.noteFor( b.part.id ), blocks = rec ? otherBlocks( rec ) : [];
    const key = getLang() + '|' + blocks.map( ( c ) => c.hlc ).join( ',' );
    if ( key === this.othersKey && this.othersPart === b.part.id ) return;
    this.othersKey = key; this.othersPart = b.part.id;
    this.others.replaceChildren( ...blocks.map( ( c ) => {
      const box = el( 'div', 'note-other' );
      box.dataset.hlc = c.hlc;
      const head = el( 'p', 'note-other-head', fill( t( 'note_other_from' ), { device: t( c.dk === 'ipad' ? 'device_ipad' : 'device_laptop' ), time: this.timeOf( c.hlc ) } ) );
      const text = el( 'p', 'note-other-text', c.text );
      const row = el( 'div', 'note-other-actions' );
      const keep = button( 'note-keep' ), drop = button( 'note-dismiss' );
      keep.textContent = t( 'note_keep' );
      drop.textContent = t( 'note_dismiss' );
      // Keep adds the other text to the end of her note; what she typed is stored first
      keep.addEventListener( 'click', () => { keep.disabled = drop.disabled = true; this.flushText().then( () => this.notes.keepOther( b.part.id, c.hlc ) ).then( () => this.afterOther( b ) ); } );
      drop.addEventListener( 'click', () => { keep.disabled = drop.disabled = true; this.flushText().then( () => this.notes.dismissOther( b.part.id, c.hlc ) ).then( () => this.afterOther( b ) ); } );
      row.append( keep, drop );
      box.append( head, text, row );
      return box;
    } ) );
  }
  afterOther( b ) {
    this.noted = null;
    if ( this.box !== b ) return;
    if ( ! b.dirty && b.inflight === 0 ) this.loadBox();
    this.othersKey = null;
    this.refreshRest();
    this.host.refreshTree?.();
  }

  // the count line, "+ Trang" and the thumbnails, oldest first (2.4)
  async fillGroups() {
    const b = this.box;
    if ( ! b ) return;
    await this.trees();
    if ( this.box !== b ) return;
    const id = b.part.id, sec = this.app.section;
    const base = id.replace( /_[rl]$/, '' );
    const groups = [ ...( this.sets ? this.sets.values() : [] ) ].filter( ( g ) => holds( sec, g.sec ) && ( g.parts.includes( id ) || g.parts.includes( base ) ) && ( ! g.single || livePages( this.notes, g.id ).length ) )
      .sort( ( x, y ) => y.parts.length - x.parts.length );
    const key = getLang() + '|' + id + '|' + groups.map( ( g ) => g.id + ':' + livePages( this.notes, g.id ).length ).join( ',' );
    if ( key === this.groupKey ) return;
    this.groupKey = key;
    this.groupLine.replaceChildren();
    this.groupLine.hidden = ! groups.length;
    if ( ! groups.length ) return;
    // (2026-12-18, simpler group notes) every group the part is in, biggest first, as one row of chips:
    // a count where the group has pages, a dashed chip where it has none yet (tap = its first page)
    this.groupLine.append( el( 'p', 'note-groups-title', t( 'group_in' ) ) );
    const chips = el( 'div', 'note-group-chips' );
    groups.forEach( ( g, i ) => {
      const n = livePages( this.notes, g.id ).length;
      if ( i ) chips.append( el( 'span', 'note-group-sep', '›' ) );
      const btn = button( 'note-group-btn' + ( n ? '' : ' empty' ) );
      btn.dataset.group = g.id;
      btn.setAttribute( 'aria-label', nameOf( g.names ) + ', ' + ( n ? fill( t( 'notes_page_count' ), { n } ) : t( 'group_notes_new' ) ) );
      btn.append( el( 'span', 'note-group-name', nameCap( g.label ) ) );   // (the row says the whole way: the list's own words do)
      if ( n ) btn.append( el( 'span', 'note-group-n', String( n ) ) );
      btn.addEventListener( 'click', () => {
        const info = this.groupInfo( g.id );
        if ( ! info ) return;
        const pages = livePages( this.notes, g.id );
        this.openPageOf( info, pages.length ? { pageId: pages[ 0 ].id } : { bg: 'lined' } );
      } );
      chips.append( btn );
    } );
    this.groupLine.append( chips, el( 'p', 'note-groups-hint', t( 'group_in_hint' ) ) );
  }
  fillPages() {
    this.fillGroups();
    const b = this.box, list = livePages( this.notes, b.part.id );
    this.pageCount.textContent = list.length ? fill( t( 'notes_page_count' ), { n: list.length } ) : '';
    this.addBtn.textContent = t( 'page_add_draw' );
    // brief 12 F: with one of this part's landmarks chosen, its pages are marked (a page made while
    // it was chosen, or a label page that asks for it)
    const lm = this.app.landmarks && this.app.landmarks.active && this.viewer.selected === b.part.id ? String( this.app.landmarks.active ) : '';
    const hasLm = ( h ) => !! lm && ( ( h.tags || [] ).some( ( x ) => nowId( x ) === lm ) || !! ( h.bg && h.bg.label && Array.isArray( h.bg.label.pins ) && h.bg.label.pins.some( ( q ) => q && nowId( q.id ) === lm ) ) );
    const key = getLang() + '|' + b.part.id + '|' + lm + '|' + list.map( ( h ) => h.id ).join( ',' );
    if ( key !== this.gridKey ) {
      this.gridKey = key;
      this.grid.replaceChildren( ...list.map( ( h, i ) => {
        const btn = this.thumbButton( h, i + 1, () => this.openPageOf( b.part, { pageId: h.id } ) );
        if ( hasLm( h ) ) { btn.classList.add( 'has-lm' ); btn.setAttribute( 'aria-label', fill( t( 'page_label' ), { n: i + 1 } ) + ', ' + t( 'notes_lm_page' ) ); }
        return btn;
      } ) );
      this.grid.hidden = ! list.length;
      const n = list.filter( hasLm ).length;
      if ( n ) this.pageCount.textContent += ' · ' + fill( t( 'notes_lm_pages' ), { n } );
    } else if ( lm ) {
      const n = list.filter( hasLm ).length;
      if ( n ) this.pageCount.textContent += ' · ' + fill( t( 'notes_lm_pages' ), { n } );
    }
  }
  thumbButton( h, n, open ) {
    const btn = button( 'note-thumb', n ? fill( t( 'page_label' ), { n } ) : null );
    btn.dataset.page = h.id;
    btn.dataset.kind = ( h.bg && h.bg.kind ) || 'plain';
    const pic = el( 'span', 'note-thumb-pic' );
    btn.append( pic );
    if ( n ) btn.append( el( 'span', 'note-thumb-n', String( n ) ) );
    btn.addEventListener( 'click', ( e ) => {
      // a hold opened the page's menu: the click that ends it opens nothing
      if ( btn.dataset.held ) { delete btn.dataset.held; e.preventDefault(); return; }
      open( e );
    } );
    this.holdable( btn, n );
    const have = this.thumbs.get( h.id );
    if ( have ) this.showThumb( btn, have.url );
    else if ( this.seen ) this.seen.observe( btn ); else this.loadThumb( btn );
    return btn;
  }
  // 2026-12-16 (his ask): a hold on a page's thumbnail (about half a second, the finger still), or a
  // right click, opens a small menu with "Delete page"; deleting asks first and then goes the usual
  // way (the deleted list, the notice with Undo): never gone for good. A tap still opens the page; a
  // move (the list scrolled) is no hold.
  holdable( btn, n ) {
    btn.classList.add( 'has-hold' );
    let timer = 0, x0 = 0, y0 = 0;
    const stop = () => { clearTimeout( timer ); timer = 0; };
    btn.addEventListener( 'pointerdown', ( e ) => {
      if ( e.button !== 0 ) return;
      stop();
      x0 = e.clientX; y0 = e.clientY;
      timer = setTimeout( () => { timer = 0; btn.dataset.held = '1'; this.openHoldMenu( btn, n ); }, HOLD_MS );
    } );
    btn.addEventListener( 'pointermove', ( e ) => { if ( timer && Math.hypot( e.clientX - x0, e.clientY - y0 ) > HOLD_PX ) stop(); } );
    for ( const ev of [ 'pointerup', 'pointercancel', 'pointerleave' ] ) btn.addEventListener( ev, stop );
    btn.addEventListener( 'contextmenu', ( e ) => {
      e.preventDefault();
      stop();
      if ( ! this.hold || this.hold.btn !== btn ) this.openHoldMenu( btn, n );
    } );
  }
  openHoldMenu( btn, n ) {
    this.closeHoldMenu();
    const id = btn.dataset.page;
    if ( ! id || ! btn.isConnected || openPage() ) return;
    const menu = el( 'div', 'note-hold' );
    menu.id = 'note-hold-menu';
    menu.setAttribute( 'role', 'menu' );
    menu.setAttribute( 'aria-label', fill( t( 'page_hold_menu' ), { n: n || '' } ).trim() );
    const del = button( 'note-hold-row danger' );
    del.setAttribute( 'role', 'menuitem' );
    del.dataset.act = 'delete';
    del.append( icon( 'trash', 20 ), el( 'span', null, t( 'page_delete' ) ) );
    del.addEventListener( 'click', () => this.askDelete( id ) );
    menu.append( del );
    document.body.append( menu );
    // under the thumbnail, else over it; always inside the window (placed again when it grows)
    const place = () => {
      const r = btn.getBoundingClientRect(), mw = menu.offsetWidth, mh = menu.offsetHeight;
      const left = Math.max( 8, Math.min( innerWidth - mw - 8, r.left + r.width / 2 - mw / 2 ) );
      const top = r.bottom + 6 + mh <= innerHeight - 8 ? r.bottom + 6 : Math.max( 8, Math.min( innerHeight - 8 - mh, r.top - 6 - mh ) );
      menu.style.left = Math.round( left ) + 'px';
      menu.style.top = Math.round( top ) + 'px';
    };
    place();
    const outside = ( e ) => { if ( ! menu.contains( e.target ) && e.target !== btn ) this.closeHoldMenu(); };
    const key = ( e ) => { if ( e.key === 'Escape' ) { e.preventDefault(); e.stopPropagation(); this.closeHoldMenu( true ); } };
    // (a frame later: the pointer that opened it is not its outside tap)
    const arm = requestAnimationFrame( () => document.addEventListener( 'pointerdown', outside, true ) );
    document.addEventListener( 'keydown', key, true );
    this.hold = { btn, menu, id, place, off: () => { cancelAnimationFrame( arm ); document.removeEventListener( 'pointerdown', outside, true ); document.removeEventListener( 'keydown', key, true ); } };
    del.focus( { preventScroll: true } );
  }
  closeHoldMenu( focusBack ) {
    const h = this.hold;
    if ( ! h ) return;
    this.hold = null;
    h.off();
    leave( h.menu ); // (redesign) with a short fade (js/ui.js)
    // (the click that ends a hold is skipped once; a menu closed another way leaves no skip behind)
    setTimeout( () => { if ( h.btn ) delete h.btn.dataset.held; }, 400 );
    if ( focusBack && h.btn.isConnected ) h.btn.focus( { preventScroll: true } );
  }
  // the confirm: the same small box asks first
  askDelete( id ) {
    const h = this.hold;
    if ( ! h || h.id !== id ) return;
    const m = h.menu;
    m.setAttribute( 'role', 'alertdialog' );
    m.classList.add( 'ask' );
    const q = el( 'p', 'note-hold-ask', t( 'page_delete_ask' ) );
    q.id = 'note-hold-q';
    m.setAttribute( 'aria-labelledby', q.id );
    const yes = button( 'note-hold-row danger' );
    yes.dataset.act = 'confirm';
    yes.append( icon( 'trash', 20 ), el( 'span', null, t( 'page_delete' ) ) );
    const no = button( 'note-hold-row' );
    no.dataset.act = 'keep';
    no.append( el( 'span', null, t( 'page_delete_no' ) ) );
    no.addEventListener( 'click', () => this.closeHoldMenu( true ) );
    yes.addEventListener( 'click', () => { this.closeHoldMenu(); this.deleteFromList( id ); } );
    m.replaceChildren( q, yes, no );
    h.place();
    no.focus( { preventScroll: true } );
  }
  async deleteFromList( id ) {
    const changed = () => { this.noted = null; this.gridKey = null; this.host.refreshTree?.(); this.refresh(); if ( this.my ) this.fillMyNotes(); };
    try { await this.notes.deletePage( id ); } catch ( e ) { /* the lists show what the store holds */ }
    changed();
    notice( () => t( 'page_deleted' ), 12000, { label: () => t( 'undo' ), fn: () => {
      notice( '', 1 );
      Promise.resolve( this.notes.restorePage( id ) ).catch( () => {} ).then( () => {
        changed();
        const to = [ ...document.querySelectorAll( '.note-thumb' ) ].find( ( x ) => x.dataset.page === id && x.tagName === 'BUTTON' );
        if ( to && to.getClientRects().length ) to.focus( { preventScroll: true } );
      } );
    } } );
  }
  showThumb( btn, url ) {
    const pic = btn.querySelector( '.note-thumb-pic' );
    let img = pic.querySelector( 'img' );
    if ( ! img ) { img = el( 'img' ); img.alt = ''; img.draggable = false; pic.append( img ); }
    if ( img.getAttribute( 'src' ) !== url ) img.src = url;
  }
  async loadThumb( btn ) {
    const id = btn.dataset.page;
    let have = this.thumbs.get( id );
    if ( ! have ) {
      const rec = await readBlob( this.notes, 'thumb:' + id.slice( 5 ) );
      if ( rec && rec.jpeg instanceof Uint8Array ) { have = this.thumbs.get( id ) || { url: bytesUrl( rec.jpeg ) }; this.thumbs.set( id, have ); }
    }
    if ( have ) { this.showThumb( btn, have.url ); return; }
    // none on this device: a blank, lined or grid page gets one from its ink when the list is idle
    if ( btn.dataset.kind !== 'view' && ! this.thumbWait.includes( id ) ) { this.thumbWait.push( id ); this.makeThumbsSoon(); }
  }
  makeThumbsSoon() {
    if ( this.thumbBusy ) return;
    this.thumbBusy = true;
    const idle = window.requestIdleCallback || ( ( fn ) => setTimeout( fn, 200 ) );
    idle( async () => {
      const id = this.thumbWait.shift();
      try {
        const bytes = id && ! openPage() ? await makeThumb( this.notes, id ) : null;
        if ( bytes ) { this.setThumb( id, bytes ); }
      } catch ( e ) { /* the grey square stays */ }
      this.thumbBusy = false;
      if ( this.thumbWait.length && ! openPage() ) this.makeThumbsSoon();
    } );
  }
  setThumb( id, bytes ) {
    this.dropThumb( id );
    const have = { url: bytesUrl( bytes ) };
    this.thumbs.set( id, have );
    for ( const btn of document.querySelectorAll( '.note-thumb' ) ) if ( btn.dataset.page === id ) this.showThumb( btn, have.url );
  }
  dropThumb( id ) {
    const have = this.thumbs.get( id );
    if ( ! have ) return;
    this.thumbs.delete( id );
    for ( const btn of document.querySelectorAll( '.note-thumb' ) ) if ( btn.dataset.page === id ) { const img = btn.querySelector( 'img' ); if ( img ) img.remove(); if ( this.seen ) this.seen.observe( btn ); }
    URL.revokeObjectURL( have.url );
  }

  // the folded row at the foot: her deleted pages and set-aside texts, each with Restore (2.4)
  fillDeleted() {
    const b = this.box, rec = this.notes.noteFor( b.part.id );
    const pages = this.notes.pagesFor( b.part.id ).filter( ( h ) => shownDeleted( h ) ).sort( pageOrder ); // brief 48: page order, not the date deleted
    const texts = rec ? deletedList( rec ) : [];
    const n = pages.length + texts.length;
    const key = getLang() + '|' + b.part.id + '|' + this.deletedOpen + '|' + pages.map( ( h ) => h.id ).join( ',' ) + '|' + texts.map( ( x ) => x.kind + x.hlc ).join( ',' );
    if ( key === this.deletedKey ) return;
    this.deletedKey = key;
    this.deleted.replaceChildren();
    this.deleted.hidden = ! n;
    if ( ! n ) return;
    const head = button( 'notes-deleted-head' );
    head.setAttribute( 'aria-expanded', String( this.deletedOpen ) );
    head.append( el( 'span', 'notes-chev' ), el( 'span', null, fill( t( 'notes_deleted' ), { n } ) ) );
    head.addEventListener( 'click', () => { this.deletedOpen = ! this.deletedOpen; this.fillDeleted(); this.layoutSoon(); } );
    this.deleted.append( head );
    if ( ! this.deletedOpen ) return;
    const list = el( 'ul', 'notes-deleted-list' );
    const item = ( lead, label, sub, restore ) => {
      const li = el( 'li', 'notes-deleted-item' );
      const words = el( 'div', 'notes-deleted-words' );
      words.append( el( 'p', 'notes-deleted-label', label ) );
      if ( sub ) words.append( el( 'p', 'notes-deleted-sub', sub ) );
      const back = button( 'notes-restore' );
      back.textContent = t( 'restore' );
      back.addEventListener( 'click', () => { back.disabled = true; restore(); } );
      if ( lead ) li.append( lead );
      li.append( words, back );
      list.append( li );
    };
    for ( const h of pages ) {
      const lead = el( 'span', 'note-thumb small' );
      lead.dataset.page = h.id;
      lead.dataset.kind = ( h.bg && h.bg.kind ) || 'plain';
      lead.append( el( 'span', 'note-thumb-pic' ) );
      this.loadThumb( lead );
      item( lead, fill( t( 'notes_deleted_page' ), { date: this.dateOf( h.st.deleted ) } ), null, () => this.notes.restorePage( h.id ).then( () => this.afterOther( b ) ) );
    }
    for ( const x of texts ) {
      const first = x.text.trim().split( '\n' )[ 0 ];
      item( null, t( x.kind === 'other' ? 'notes_deleted_other' : 'notes_deleted_text' ), first.length > 80 ? first.slice( 0, 80 ) + '…' : first,
        () => this.flushText().then( () => this.notes.restoreText( b.part.id, x.hlc ) ).then( () => this.afterOther( b ) ) );
    }
    this.deleted.append( list );
  }

  // ---- the background chooser of "+ Trang" (2.4) ----
  openBgMenu() {
    const b = this.box;
    if ( ! b ) return;
    this.flushText();
    const menu = el( 'div', 'panel' );
    menu.id = 'note-bg-menu';
    menu.setAttribute( 'role', 'menu' );
    menu.setAttribute( 'aria-label', fill( t( 'bg_title' ), { name: nameOf( b.part.name ) } ) );
    menu.append( el( 'p', 'note-bg-title', fill( t( 'bg_title' ), { name: nameOf( b.part.name ) } ) ) );
    const grid = el( 'div', 'note-bg-grid' );
    const can = canTakeStill( this.app );
    // each kind of page as a small picture of what she will get
    for ( const [ kind, key, ico, sub ] of [ [ 'view', 'bg_view', 'view', 'bg_view_sub' ], [ 'label', 'bg_label', 'label', 'bg_label_sub' ], [ 'plain', 'bg_plain', null, null ], [ 'lined', 'bg_lined', null, null ], [ 'grid', 'bg_grid', null, null ], [ 'dots', 'bg_dots', null, null ], [ 'cornell', 'bg_cornell', null, null ] ] ) {
      const row = button( 'note-bg-row' );
      row.setAttribute( 'role', 'menuitem' );
      row.dataset.bg = kind;
      const pic = el( 'span', 'note-bg-pic' );
      pic.dataset.pic = kind;
      if ( ico ) pic.append( icon( ico, 30 ) );
      const words = el( 'span', 'note-bg-words' );
      words.append( el( 'span', null, t( key ) ) );
      // a part with no landmarks of its own can still be labelled with its group (label_group.js)
      const off = ( kind === 'view' || kind === 'label' ) && ! can ? 'bg_view_off' : null;
      if ( off ) { row.disabled = true; words.append( el( 'span', 'note-bg-off', t( off ) ) ); }
      else if ( sub ) words.append( el( 'span', 'note-bg-sub', t( sub ) ) );
      row.append( pic, words );
      // "label the diagram": first the chooser of what to label (this part, its group, a whole region,
      // several parts) and with what (part names, core or all landmarks): label_group.js
      if ( kind === 'label' ) row.addEventListener( 'click', () => openLabelChooser( this.app, b.part, menu, {
        start: ( group ) => { this.closeBgMenu(); this.openPageOf( b.part, { bg: 'label', group } ); },
        back: () => { this.closeBgMenu(); this.openBgMenu(); } } ) );
      else row.addEventListener( 'click', () => { this.closeBgMenu(); this.openPageOf( b.part, { bg: kind } ); } );
      grid.append( row );
    }
    menu.append( grid );
    // a row inside the Notes tab, under the page line (audit idea 4: it no longer opens over the
    // card's title and tabs, nor sticks out of the card on a laptop)
    menu.classList.add( 'inline' );
    this.pageLine.after( menu );
    // upright, the sheet is a third of the height (2026-12-16): the chooser needs it tall to be seen
    // (the sheet cannot be tall while the parts list is open: the list closes first, as it would
    // be covered by the note page she is about to open anyway)
    if ( ! matchMedia( this.app.WIDE ).matches ) {
      if ( ! $( 'parts-drawer' )?.hidden ) this.app.setPartsOpen?.( false );
      this.host.sheetTo?.( 'tall' );
    }
    menu.scrollIntoView?.( { block: 'nearest' } );
    requestAnimationFrame( () => { if ( this.menu && this.menu.el === menu ) menu.scrollIntoView?.( { block: 'nearest' } ); } );
    this.addBtn.setAttribute( 'aria-expanded', 'true' );
    this.addBtn.setAttribute( 'aria-controls', menu.id );
    // the keyboard (a menu): focus on the first row that can be chosen; arrows, Home and End move
    // round the rows; Escape closes it back to the button; Tab closes it and goes on from the button
    const rows = () => [ ...menu.querySelectorAll( '.note-bg-row' ) ].filter( ( x ) => ! x.disabled );
    const out = ( e ) => { if ( ! menu.contains( e.target ) && ! this.addBtn.contains( e.target ) ) this.closeBgMenu(); };
    const key = ( e ) => {
      if ( e.key === 'Escape' ) { e.preventDefault(); e.stopImmediatePropagation(); this.closeBgMenu( true ); return; }
      const list = rows(), i = list.indexOf( document.activeElement ), inMenu = menu.contains( document.activeElement );
      if ( e.key === 'Tab' ) { if ( inMenu ) this.closeBgMenu( true ); return; } // the browser then moves on from the button
      if ( ! list.length || ! ( inMenu || document.activeElement === this.addBtn ) ) return;
      let to = - 1;
      if ( e.key === 'ArrowDown' || e.key === 'ArrowRight' ) to = i < 0 ? 0 : ( i + 1 ) % list.length;
      else if ( e.key === 'ArrowUp' || e.key === 'ArrowLeft' ) to = i < 0 ? list.length - 1 : ( i - 1 + list.length ) % list.length;
      else if ( e.key === 'Home' ) to = 0;
      else if ( e.key === 'End' ) to = list.length - 1;
      if ( to < 0 ) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      list[ to ].focus( { preventScroll: true } );
    };
    for ( const r of menu.querySelectorAll( '.note-bg-row' ) ) r.tabIndex = - 1; // one Tab stop: the arrows move inside
    document.addEventListener( 'pointerdown', out, true );
    window.addEventListener( 'keydown', key, true );
    this.menu = { el: menu, off: () => { document.removeEventListener( 'pointerdown', out, true ); window.removeEventListener( 'keydown', key, true ); } };
    const first = rows()[ 0 ];
    if ( first ) first.focus( { preventScroll: true } );
  }
  closeBgMenu( focusBack ) {
    const m = this.menu;
    if ( ! m ) return;
    this.menu = null;
    m.off();
    m.el.remove();
    this.addBtn.setAttribute( 'aria-expanded', 'false' );
    if ( focusBack ) this.addBtn.focus( { preventScroll: true } );
  }

  // ---- opening a note page (a thumbnail, or a row of the chooser) ----
  async openPageOf( part, o ) {
    if ( openPage() || this.opening ) return null;
    this.opening = true;
    try {
      await this.flushText();
      const lm = this.app.landmarks && this.app.landmarks.active;
      const page = await openNotePage( this.ctx, {
        part, pageId: o.pageId || null, bg: o.bg || null, retired: !! o.retired, away: !! o.away, enter: o.enter || null,
        order: typeof o.order === 'number' && isFinite( o.order ) ? o.order : null,
        // brief 48: a page turned to in the book: where it lies on the screen, and the page she left as a picture
        startView: o.startView || null, carry: o.carry || null,
        // brief 38: the bands over and under the sheet
        neighbours: ( cur ) => this.neighbours( cur ),
        goTo: ( tg, dir, extra ) => this.goTo( tg, dir, extra ),
        contents: () => this.contents(),
        // 2026-12-18: a page of a region not loaded here: that region opens (its cover over the page) at this page
        follow: ( id ) => { const entry = entryFor( part.sec, this.app.section.id ); if ( entry && this.app.switchSection && entry !== this.app.section ) this.app.switchSection( entry, null, { tab: 'notes', notes: id } ); },
        labelSheet: o.labelSheet || 0, group: o.group || null,
        labelNext: ( i, group ) => this.openPageOf( part, { bg: 'label', labelSheet: i, group: group || null } ),
        tags: ! o.pageId && lm && this.viewer.selected === part.id ? [ String( lm ) ] : [],
        needThumb: !! o.pageId && ! this.thumbs.has( o.pageId ),
        text: () => { const rec = this.notes.noteFor( part.id ); return this.box && this.box.part.id === part.id ? this.ta.value : rec ? rec.text : ''; },
        // (the parts list and My notes lie under an open page: they are filled when it closes, not at every change)
        onChange: () => { this.noted = null; this.refresh(); if ( openPage() ) return; this.host.refreshTree?.(); if ( this.my ) this.fillMyNotes(); },
        // from inside a page: the page before or after, or the chooser for a new one
        goPage: ( id ) => this.openPageOf( part, { pageId: id, retired: !! o.retired, away: !! o.away } ),
        newPage: () => { if ( this.box && this.box.part.id === part.id && this.addBtn.isConnected && ! this.menu ) this.openBgMenu(); },
        // 2026-12-15: a page of the kind she chose inside the page, right after it, opened at once
        newPageOf: ( x ) => this.openPageOf( part, { bg: x.bg, order: x.order, enter: x.enter, retired: !! o.retired, away: !! o.away } ),
        onClose: ( r ) => {
          if ( r.thumb ) this.setThumb( r.pageId, r.thumb );
          this.noted = null;
          this.gridKey = null;
          // brief 48: a turn of the book: the next page opens at once (no layout, no focus between); the
          // lists under the page (parts tree, Notes tab, My notes) are hidden and are filled again when
          // the notes close (2026-12-17: not on every turn, which held up the glide)
          if ( r.handoff ) return;
          this.host.refreshTree?.();
          // a page of another region left: that region opens at the page's part (the Notes tab)
          if ( o.away ) {
            const entry = entryFor( part.sec, this.app.section.id );
            if ( entry && this.app.switchSection ) { this.app.switchSection( entry, part.id, { tab: 'notes' } ); return; }
          }
          if ( this.pendingShow ) { const id = this.pendingShow; this.pendingShow = null; if ( id === part.id ) this.showPart( id ); }
          this.host.layout( false, false );
          this.refresh();
          if ( this.my ) this.fillMyNotes();
          const back = [ ...document.querySelectorAll( '.note-thumb' ) ].find( ( x ) => x.dataset.page === r.pageId && x.tagName === 'BUTTON' ) || this.addBtn;
          if ( back.isConnected ) back.focus( { preventScroll: true } );
        },
      } );
      if ( ! page && o.bg === 'view' ) notice( () => t( 'bg_view_off' ), 4000 );
      if ( ! page && o.bg === 'label' ) notice( () => t( 'label_none' ), 7000 );
      return page;
    } finally { this.opening = false; }
  }

  // 2026-12-17 (his ask): the table of contents of the note page: the one order (as My notes and the book)
  async contents() {
    const trees = await this.trees();
    let words = {};
    try { words = typeof this.notes.boxWords === 'function' ? await this.notes.boxWords() : {}; } catch ( e ) { words = {}; }
    const { sections } = notesOrder( trees, this.notes.list(), this.renames );
    // 2026-12-18 (his ask: a contents that makes sense with many regions and layers): each region says
    // its body area (the region list's groups), the region it is a layer of, and its layer
    if ( ! this.layerNames ) {
      try { const r = await fetch( REGISTRY.layers || 'content/layers.json' ); this.layerNames = r.ok ? ( await r.json() ).layers || [] : []; } catch ( e ) { this.layerNames = []; }
    }
    const reg = ( id ) => ( REGISTRY.regions || [] ).find( ( r ) => r.id === id ) || null;
    const labelOf = ( id ) => { const s = noteRegions().find( ( x ) => x.id === id ); return s ? t( s.labelKey ) : id; };
    return sections.map( ( { tree, groups } ) => {
      const r = reg( tree.id ), parent = ( r && Array.isArray( r.layer_of ) && r.layer_of[ 0 ] ) || tree.id;
      const layer = ( r && r.layers && r.layers[ 0 ] ) || 'bone', ln = this.layerNames.find( ( x ) => x.id === layer );
      const pr = reg( parent );
      return {
      id: tree.id, label: t( tree.labelKey ), parent, parentLabel: labelOf( parent ), area: ( pr && pr.group ) || '',
      areaLabel: pr && pr.group && t( 'picker_group_' + pr.group ) !== 'picker_group_' + pr.group ? t( 'picker_group_' + pr.group ) : '',
      layer, layerLabel: ln ? nameOf( ln ) : layer,
      groups: groups.map( ( g ) => ( { name: g.sets ? t( 'my_notes_sets' ) : g.names ? nameOf( g.names ) : null, sets: !! g.sets, parts: g.parts.map( ( p ) => {
        const mp = ! p.diagrams && holds( this.app.section, tree.id ) ? this.app.manifest.parts.find( ( x ) => x.id === p.id ) : null;
        const name = mp ? nameOf( { vi: mp.vi || mp.en, en: mp.en || mp.vi } ) : nameOf( p.name || { vi: p.id, en: p.id } );
        return { id: p.id, name, pages: p.pages.map( ( h, i ) => ( { id: h.id, i: i + 1, title: h.title || '', star: ( h.tags || [] ).includes( BOOKMARK ),
          part: h.part, sec: h.sec || tree.id, name: h.name, words: words[ h.id ] || '',
          kind: ( h.bg && h.bg.kind ) || 'plain', thumb: this.thumbs.get( h.id )?.url || null } ) ) };
      } ) } ) ),
    }; } );
  }
  // ---- brief 38: from one note page to the next, across parts and regions ----
  // the page before and the next page of the open page in the one order (notesOrder):
  // { prev, next } with each { page, part, sec, kind: 'page' | 'part' | 'region', i, n, name, labelKey }
  // or null (the first or the last page); null when the page is not in the order (a retired part)
  async neighbours( cur ) {
    if ( cur.retired ) return null;
    const trees = await this.trees();
    const here = homeOf( this.app.section, cur.part, this.app.manifest );
    const also = cur.stored ? null : { id: cur.id, part: cur.part, sec: cur.sec || here, name: cur.name, created: null, order: typeof cur.order === 'number' ? cur.order : null };
    const { flat } = notesOrder( trees, this.notes.list(), this.renames, also );
    const i = flat.findIndex( ( e ) => e.id === cur.id );
    if ( i < 0 ) return null;
    const me = flat[ i ];
    const target = ( e ) => {
      if ( ! e ) return null;
      // the names of a part of this region as its card has them; else as the page keeps them
      const mp = holds( this.app.section, e.sec ) && ! e.diag ? this.app.manifest.parts.find( ( x ) => x.id === e.part ) : null;
      const name = mp ? { vi: mp.vi || mp.en || mp.id, en: mp.en || mp.vi || mp.id } : e.name || { vi: e.part, en: e.part };
      return { page: e.id, part: e.part, sec: e.sec, labelKey: e.labelKey, i: e.i, n: e.n, name,
        kind: e.sec !== me.sec ? 'region' : e.part !== me.part ? 'part' : 'page' };
    };
    return { prev: target( flat[ i - 1 ] ), next: target( flat[ i + 1 ] ), here: { labelKey: me.labelKey } };
  }
  // open a band's page (the page it came from is closed): its part is chosen as a tap on its card
  // would (the 3D view behind shows that part); another region is opened the usual way, and
  // the page opens there once its notes are read (the address's notes=)
  // brief 48 (extra.book): a turn of the book, the page opens where it lies (extra.startView)
  async goTo( tg, dir, extra ) {
    // 2026-12-16 (his ask: "seamlessly scroll" from one region's notes into the next): a turn of the
    // book opens the page of another region in place; the 3D view stays as it is until she leaves the page
    if ( ! holds( this.app.section, tg.sec ) && extra && extra.book ) {
      return this.openPageOf( { id: tg.part, name: tg.name, sec: tg.sec }, { pageId: tg.page, startView: extra.startView, carry: extra.carry, away: true } );
    }
    if ( ! holds( this.app.section, tg.sec ) ) {
      const entry = entryFor( tg.sec, this.app.section.id );
      if ( entry && this.app.switchSection ) this.app.switchSection( entry, tg.part, { tab: 'notes', notes: tg.page } );
      return null;
    }
    if ( isGroup( tg.part ) ) {
      await this.trees();
      const info = this.groupInfo( tg.part );
      if ( ! info ) return null;
      return this.openPageOf( info, extra && extra.book ? { pageId: tg.page, startView: extra.startView, carry: extra.carry } : { pageId: tg.page, enter: dir } );
    }
    const mp = this.app.manifest.parts.find( ( x ) => x.id === tg.part );
    if ( ! mp ) return null;
    // (his report: scrolling lagged at each new part) a turn of the book does not stop for the 3D view and
    // the card behind the notes: they follow once the scroll is at rest
    if ( extra && extra.book ) { this.showLater( tg.part ); return this.openPageOf( this.partInfo( mp ), { pageId: tg.page, startView: extra.startView, carry: extra.carry } ); }
    this.showPart( tg.part );
    return this.openPageOf( this.partInfo( mp ), { pageId: tg.page, enter: dir } );
  }
  // (his report: scrolling lagged at each new part) a turn of the book does not stop for the 3D view and
  // the card behind the notes: picking the part there takes a moment (its spread), so it waits until
  // the notes close (2026-12-17; the 3D window in the notes is its own view, it needs no pick)
  showLater( id ) {
    clearTimeout( this.showT ); this.showT = 0;
    this.pendingShow = id;
  }
  showPart( id ) {
    clearTimeout( this.showT ); this.showT = 0; this.pendingShow = null;
    this.closeMyNotes();
    if ( this.viewer.selected !== id && this.viewer.parts.has( id ) ) this.app.pickFromList( id );
    this.card.showTab( 'notes' );
    this.host.revealCard?.();
    this.host.refreshCard();
  }
  // the address names a page (notes=<page id>, from a band of the other region): it opens once,
  // and the address forgets it (a reload does not open it again)
  async openFromAddress( id, pic = null ) {
    try {
      const url = new URL( location.href );
      if ( url.searchParams.has( 'notes' ) || url.searchParams.has( 'pic' ) ) { url.searchParams.delete( 'notes' ); url.searchParams.delete( 'pic' ); history.replaceState( history.state, '', url.href ); }
    } catch ( e ) { /* the address stays */ }
    const h = this.notes.list().pages.find( ( x ) => x.id === id && ! shownDeleted( x ) );
    if ( ! h ) return null;
    if ( isGroup( h.part ) ) {
      await this.trees();
      const info = this.groupInfo( mapId( h.part, this.renames ) );
      return info ? this.openPageOf( info, { pageId: id } ) : null;
    }
    const pid = mapId( h.part, this.renames ), mp = this.app.manifest.parts.find( ( x ) => x.id === pid );
    if ( ! mp ) return null;
    // 2026-12-18 (his report: My notes showed the 3D view and the part first, then the page): the page
    // opens at once (the page's cover stays until it is open); the part is picked behind it when it closes
    this.closeMyNotes();
    this.showLater( pid );
    const page = await this.openPageOf( this.partInfo( mp ), { pageId: id, enter: pic ? null : 'next' } );
    if ( ! page ) this.showPart( pid );
    // (2026-12-17) a picture of this region turned from a page of another one: its turning opens
    if ( page && pic && typeof page.editPicAt === 'function' ) page.editPicAt( pic );
    return page;
  }

  // ---- My notes (2.10): the button under the search field, the panel in the card's place ----
  mountDrawer() {
    const b = button( 'my-notes-btn' );
    b.id = 'my-notes-btn';
    b.setAttribute( 'aria-expanded', 'false' );
    b.append( icon( 'notes', 20 ), this.myWord = el( 'span', null, t( 'my_notes' ) ), this.myCount = el( 'span', 'my-notes-n' ) );
    b.addEventListener( 'click', () => { if ( this.my ) this.closeMyNotes( true ); else this.openMyNotes(); } );
    document.querySelector( '#parts-drawer .drawer-head' ).append( b );
    this.myBtn = b;
    // brief 12 C: My notes in one tap (2 taps to a note, was 4). Redesign: "Ghi chú" in the side
    // rail, after the model's button (it stood beside the section's name); the list's own button
    // above is kept for the code and not shown.
    const model = document.getElementById( 'rail-model' );
    if ( model ) {
      const q = button( 'rail-btn my-notes-quick', t( 'my_notes' ) );
      q.id = 'my-notes-quick';
      q.setAttribute( 'aria-expanded', 'false' );
      q.append( icon( 'notes', 22 ), this.quickWord = el( 'span', 'rail-word', t( 'nav_notes' ) ) );
      q.addEventListener( 'click', () => { if ( this.my ) this.closeMyNotes( true ); else { this.openMyNotes( q ); } } );
      model.after( q );
      this.myQuick = q;
    }
    new MutationObserver( () => this.relabel() ).observe( document.documentElement, { attributes: true, attributeFilter: [ 'lang' ] } );
  }
  relabel() {
    this.myWord.textContent = t( 'my_notes' );
    if ( this.myQuick ) { this.myQuick.setAttribute( 'aria-label', t( 'my_notes' ) ); this.myQuick.title = t( 'my_notes' ); this.quickWord.textContent = t( 'nav_notes' ); }
    this.failKey = null; if ( this.fail ) this.syncFail();
    if ( this.saveWord ) { this.syncSaveRow(); this.loadWord.textContent = t( 'load_file' ); }
    // (the groups of the lists that differ by language, before anything asks for them)
    if ( this.treeFiles?.some( hasLangs ) ) { this.treeData = this.listTrees(); this.host.refreshTree?.(); }
    if ( this.my ) this.fillMyNotes();
  }
  // the part ids of each section's tree, top group by top group: { id, names, groups: [ { names, parts } ] }
  async trees() {
    if ( this.treeData ) return this.treeData;
    return this.treeJob || ( this.treeJob = this.readTrees().finally( () => { this.treeJob = null; } ) );
  }
  async readTrees() {
    // The files are asked for together: one after the other, My notes stood empty for that long on a slow line.
    this.treeFiles = await Promise.all( noteRegions().map( async ( section ) => {
      try { const r = section.treeUrl ? await fetch( section.treeUrl, { cache: 'no-cache' } ) : null; return r && r.ok ? await r.json() : null; } catch ( e ) { return null; }
    } ) );
    return this.treeData = this.listTrees();
  }
  // (the same from the files that are here, in the page's language)
  listTrees() {
    // (a region made of other regions has no notes of its own: its members' are theirs)
    const regions = noteRegions(), files = this.treeFiles.map( ( f ) => ( f ? treeIn( f, getLang() ) : f ) );
    const out = [];
    this.sets = new Map();
    for ( const [ i, section ] of regions.entries() ) {
      const data = files[ i ];
      // (a layer's region has no name in the region list: its tree's name heads its notes)
      if ( data && data.label && typeof data.label === 'object' && t( section.labelKey ) === section.labelKey ) addSectionText( section.labelKey, data.label );
      const groups = [], names = new Map();   // names: of its groups with notes of their own, by 'grp:<node id>'
      let here = true;   // (false: a group of the other language's list)
      // a tree names a paired part once ("femur"); the model's ids carry the side ("femur_r")
      const add = ( id, into ) => into.push( id, id + '_r', id + '_l' );
      // 2026-12-17 (his ask): a preset group (a region or a group of the tree: the carpals, the ribs,
      // the neurocranium...) has notes of its own, filed just before its parts ('grp:<node id>')
      const walk = ( node, into ) => {
        if ( typeof node === 'string' ) { add( node, into ); return; }
        if ( ! node || typeof node !== 'object' ) return;
        if ( typeof node.part === 'string' ) { add( node.part, into ); return; }
        if ( node.kind === 'part' && typeof node.id === 'string' ) { add( node.id, into ); return; }
        const set = ( node.kind === 'group' || node.kind === 'region' ) && typeof node.id === 'string' ? GROUP + node.id : null;
        const at = into.length;
        if ( set ) into.push( set );
        for ( const c of node.children || node.nodes || [] ) walk( c, into );
        if ( set ) {
          const own = into.slice( at + 1 ).filter( ( id ) => ! id.startsWith( GROUP ) ), label = node.label || node.names;
          // (2026-12-28) one group that two files hold between them, marked "join" in the later one (the neck's middle
          // layer: the muscles above the hyoid bone in the head's file, those below it in the neck's; a joint's ligaments
          // and its joint surfaces): its notes show the parts of both. Until then only those of the later file
          const was = this.sets.get( set );
          if ( ! here && was && ! ( node.join && was.other ) ) return;   // (in this language's list too, or walked already with the group above it)
          const had = node.join ? was : null, parts = had ? [ ...new Set( [ ...had.parts, ...own ] ) ] : own;
          // (2026-12-18, his rule) group notes only for a real group, two parts or more (a part and its
          // other side are one part); a group of one part keeps the notes it already has (shown, opened,
          // never offered new)
          const single = ! here || partCount( parts ) < 2;
          // names: as it is called where it stands alone ("Các cơ lưng lớp nông: lớp thứ ba"), `full` in the file where the
          // list's own label ("Lớp thứ ba") does not say of what; label: the list's
          const said = label && typeof label === 'object' ? label : { vi: node.id, en: node.id };
          if ( own.length > 1 ) { this.sets.set( set, { id: set, names: node.full || said, label: said, parts, sec: section.id, card: node.card || null, single, other: ! here } ); names.set( set, node.full || said ); }
          else into.splice( at, 1 );
        }
      };
      if ( data && Array.isArray( data.nodes ) ) {
        for ( const node of data.nodes ) {
          const parts = [];
          walk( node, parts );
          const label = node && ( node.label || node.names );
          groups.push( { names: label && typeof label === 'object' ? label : null, key: node && node.id, parts } );
        }
      }
      // (2026-12-28) a group that only the other language's list has keeps its notes: they are listed before its first part
      // and open under its name, no new ones are offered (like a group of one part)
      here = false;
      for ( const node of data ? otherHeadings( this.treeFiles[ i ], getLang() ) : [] ) {
        const parts = [];
        walk( node, parts );
        const first = parts.find( ( id ) => ! id.startsWith( GROUP ) ), top = groups.find( ( g ) => g.parts.includes( first ) );
        if ( top && this.sets.has( GROUP + node.id ) ) top.parts.splice( top.parts.indexOf( first ), 0, GROUP + node.id );
      }
      out.push( { id: section.id, labelKey: section.labelKey, ok: !! data, groups, sets: names } );
    }
    return out;
  }
  openMyNotes( from ) {
    if ( this.my ) return;
    this.flushText();
    this.closeBgMenu();
    const panel = el( 'section', 'panel' );
    panel.id = 'my-notes';
    panel.setAttribute( 'aria-labelledby', 'my-notes-title' );
    const head = el( 'div', 'card-head' );
    const title = el( 'h2', null, t( 'my_notes' ) );
    title.id = 'my-notes-title';
    const x = button( 'icon', t( 'close' ) );
    x.append( el( 'span', null, '✕' ) );
    x.firstChild.setAttribute( 'aria-hidden', 'true' );
    x.addEventListener( 'click', () => this.closeMyNotes( true ) );
    head.append( title, x );
    // brief 12 C: a search over her typed notes and the part names (no tone marks needed, like the
    // parts search)
    const find = el( 'input', 'my-notes-find' );
    find.type = 'search';
    find.id = 'my-notes-find';
    find.placeholder = t( 'my_notes_find' );
    find.setAttribute( 'aria-label', t( 'my_notes_find' ) );
    find.autocomplete = 'off'; find.spellcheck = false; find.setAttribute( 'autocorrect', 'off' ); find.setAttribute( 'autocapitalize', 'off' );
    find.addEventListener( 'input', () => this.applyFind() );
    const body = el( 'div', 'my-notes-body' );
    panel.append( head, find, body );
    $( 'app' ).append( panel );
    // (redesign) it stands in the card's place: the card is hidden meanwhile, and the stage ends at it. A model that stood
    // whole on the screen stands whole in what is left of it too, and goes back when My notes closes (if it was not moved)
    const v = this.viewer, was = v.isWhole() ? { pose: v.poseNow(), insets: { ...v.insets } } : null;
    document.body.classList.add( 'my-notes-open' );
    this.host.layout?.();
    this.myView = was && v.areaMoved( was.insets ) && v.frameWhole() ? was : null;
    const key = ( e ) => {
      if ( e.key !== 'Escape' || openPage() ) return;
      e.preventDefault(); e.stopImmediatePropagation();
      this.closeMyNotes( true );
    };
    window.addEventListener( 'keydown', key, true );
    this.my = { el: panel, body, title, find, from: from || this.myBtn, open: new Set(), off: () => window.removeEventListener( 'keydown', key, true ) };
    this.myBtn.setAttribute( 'aria-expanded', 'true' );
    if ( this.myQuick ) this.myQuick.setAttribute( 'aria-expanded', 'true' );
    if ( ! this.treeData ) body.append( el( 'p', 'my-notes-wait', t( 'my_notes_wait' ) ) );
    this.fillMyNotes();
    // upright, the parts list lies over the sheet's place: it closes, as it does for a card
    if ( this.app.WIDE && ! matchMedia( this.app.WIDE ).matches ) this.app.setDrawerOpen?.( false );
    panel.tabIndex = - 1;
    panel.focus( { preventScroll: true } );
  }
  closeMyNotes( focusBack ) {
    const m = this.my;
    if ( ! m ) return;
    this.my = null;
    m.off();
    m.el.remove();
    document.body.classList.remove( 'my-notes-open' );
    const v = this.viewer, was = this.myView, goBack = was && v.framed === 'whole';
    this.myView = null;
    this.host.layout?.( true, ! goBack );
    if ( goBack ) { v.framed = false; v.flyTo( { ...was.pose, back: true } ); } // (a view the student had, however far away)
    this.myBtn.setAttribute( 'aria-expanded', 'false' );
    if ( this.myQuick ) this.myQuick.setAttribute( 'aria-expanded', 'false' );
    const back = m.from && m.from.offsetParent ? m.from : this.myBtn;
    if ( focusBack && back.offsetParent ) back.focus( { preventScroll: true } );
  }
  async fillMyNotes() {
    const m = this.my;
    if ( ! m ) return;
    const gen = m.gen = ( m.gen || 0 ) + 1;
    const trees = await this.trees();
    let orphans = [];
    try { orphans = await this.notes.pagesWithoutHeader(); } catch ( e ) { orphans = []; }
    // 2026-12-16 (his ask): the search also finds page titles and the words of text boxes and sticky notes
    try { this.boxWords = typeof this.notes.boxWords === 'function' ? await this.notes.boxWords() : {}; } catch ( e ) { this.boxWords = {}; }
    if ( this.my !== m || gen !== m.gen ) return;
    m.title.textContent = t( 'my_notes' );
    m.find.placeholder = t( 'my_notes_find' );
    m.find.setAttribute( 'aria-label', t( 'my_notes_find' ) );
    const list = this.notes.list(), st = this.notes.status();
    // the one order (brief 38): the note page's next and previous bands follow the same
    const { byPart, sections, rest } = notesOrder( trees, list, this.renames );
    const out = [];
    const fail = [];
    if ( st.unreadable ) fail.push( t( 'notes_unreadable' ) );
    if ( st.notSaved ) fail.push( t( 'notes_not_saved' ) );
    if ( fail.length ) { const f = el( 'div', 'notes-fail' ); f.append( ...fail.map( ( s ) => el( 'p', null, s ) ) ); out.push( f ); }
    // 2026-12-16 (his ask: bookmarks): her starred pages first, each one tap from opening
    const marked = list.pages.filter( ( h ) => ! shownDeleted( h ) && ( h.tags || [] ).includes( BOOKMARK ) ).sort( pageOrder );
    if ( marked.length ) {
      const sec = el( 'section', 'my-notes-sec my-notes-marked' );
      const grid = el( 'div', 'note-thumbs' );
      for ( const h of marked ) {
        const b = this.thumbButton( h, 0, () => this.openMarked( h ) );
        const named = this.sets?.get( mapId( h.part, this.renames ) )?.names || h.name, label = h.title ? h.title : nameCap( named );
        b.setAttribute( 'aria-label', h.title ? h.title + ' · ' + nameOf( named ) : label );
        b.append( el( 'span', 'note-thumb-name', label ) );
        grid.append( b );
      }
      sec.append( el( 'h3', 'my-notes-section', '★ ' + t( 'my_notes_marked' ) ), grid );
      out.push( sec );
    }
    for ( const { tree: tr, groups } of sections ) {
      const here = holds( this.app.section, tr.id );
      const rows = [];
      groups.forEach( ( g, i ) => {
        // (2026-12-18) the region's group notes first under their own heading, then the parts' notes
        if ( g.sets ) rows.push( el( 'h4', 'my-notes-kind', t( 'my_notes_sets' ) ) );
        else if ( i === 1 && groups[ 0 ].sets ) rows.push( el( 'h4', 'my-notes-kind', t( 'my_notes_parts' ) ) );
        // (a part with notes whose tree could not be read stays under its own section, with no heading)
        if ( g.names ) rows.push( el( 'h4', 'my-notes-group', nameCap( g.names ) ) );
        for ( const p of g.parts ) rows.push( this.myRow( p, tr, here ) );
      } );
      if ( ! rows.length ) continue;
      const sec = el( 'section', 'my-notes-sec' );
      sec.append( el( 'h3', 'my-notes-section', t( tr.labelKey ) ), ...rows );
      out.push( sec );
    }
    if ( rest.length || orphans.length ) {
      const sec = el( 'section', 'my-notes-sec' );
      sec.append( el( 'h3', 'my-notes-section', t( 'notes_retired' ) ) );
      for ( const p of rest ) sec.append( this.retiredRow( p ) );
      if ( orphans.length ) {
        const grid = el( 'div', 'note-thumbs' );
        orphans.forEach( ( id, i ) => {
          const part = { id: 'unknown', name: { vi: fill( t( 'page_label' ), { n: i + 1 } ), en: fill( t( 'page_label' ), { n: i + 1 } ) }, sec: this.app.section.id };
          grid.append( this.thumbButton( { id, bg: { kind: 'plain' } }, i + 1, () => this.openPageOf( part, { pageId: id, retired: true } ) ) );
        } );
        sec.append( grid );
      }
      out.push( sec );
    }
    if ( ! byPart.size && ! orphans.length && ! st.unreadable ) out.push( el( 'p', 'my-notes-empty', t( 'my_notes_empty' ) ) );
    m.find.hidden = ! byPart.size;
    m.body.replaceChildren( ...out );
    this.applyFind();
  }
  // the rows whose part name (both languages) or typed note holds what she typed; a group heading
  // or a section with no row left goes too
  applyFind() {
    const m = this.my;
    if ( ! m ) return;
    const q = fold( m.find.value || '' ).trim();
    let any = 0;
    for ( const r of m.body.querySelectorAll( '.my-notes-row' ) ) {
      const hit = ! q || ( r.dataset.find || '' ).includes( q );
      const box = r.parentElement && r.parentElement.classList.contains( 'my-notes-retired' ) ? r.parentElement : r;
      box.hidden = ! hit;
      if ( hit ) any ++;
    }
    for ( const g of m.body.querySelectorAll( '.my-notes-sec > .note-thumbs' ) ) g.hidden = !! q;
    for ( const sec of m.body.querySelectorAll( '.my-notes-sec' ) ) {
      let head = null, seen = false;
      for ( const c of sec.children ) {
        if ( c.classList.contains( 'my-notes-kind' ) ) { c.hidden = !! q; continue; }
        if ( c.classList.contains( 'my-notes-group' ) ) { if ( head ) head.hidden = ! seen; head = c; seen = false; }
        else if ( ! c.classList.contains( 'my-notes-section' ) && ! c.hidden ) seen = true;
      }
      if ( head ) head.hidden = ! seen;
      sec.hidden = ! [ ...sec.children ].some( ( c ) => ! c.hidden && ! c.classList.contains( 'my-notes-section' ) && ! c.classList.contains( 'my-notes-group' ) && ! c.classList.contains( 'my-notes-kind' ) );
    }
    let none = m.body.querySelector( '.my-notes-none' );
    if ( q && ! any ) { if ( ! none ) { none = el( 'p', 'my-notes-empty my-notes-none' ); m.body.append( none ); } none.textContent = t( 'my_notes_no_match' ); }
    else if ( none ) none.remove();
  }
  // the first page's small picture on a part's row (made lazily, as the tab's: the iPad has little memory)
  rowThumb( h ) {
    const th = el( 'span', 'note-thumb small my-notes-thumb' );
    th.dataset.page = h.id;
    th.dataset.kind = ( h.bg && h.bg.kind ) || 'plain';
    th.setAttribute( 'aria-hidden', 'true' );
    th.append( el( 'span', 'note-thumb-pic' ) );
    const have = this.thumbs.get( h.id );
    if ( have ) this.showThumb( th, have.url );
    else if ( this.seen ) this.seen.observe( th ); else this.loadThumb( th );
    return th;
  }
  myRow( p, tree, here ) {
    const part = here ? this.app.manifest.parts.find( ( x ) => x.id === p.id ) : null;
    let names = part ? { vi: part.vi, en: part.en } : p.name;
    // the label diagrams of a region: named by what they cover ("Xương đầu mặt · Cả bàn tay")
    if ( p.diagrams ) {
      const of = ( l ) => [ ...new Set( p.pages.map( ( h ) => h.bg.label.group.names && ( h.bg.label.group.names[ l ] || h.bg.label.group.names.vi ) ).filter( Boolean ) ) ].join( ' · ' );
      names = { vi: of( 'vi' ) || p.name.vi, en: of( 'en' ) || p.name.en };
    }
    const row = button( 'my-notes-row' );
    row.dataset.part = p.id;
    row.dataset.section = tree.id;
    const words = this.boxWords || {};
    row.dataset.find = fold( [ names && names.vi, names && names.en, p.was && p.was.vi, p.was && p.was.en, p.note && p.note.text, ...p.pages.map( ( h ) => h.title ), ...p.pages.map( ( h ) => words[ h.id ] ) ].filter( Boolean ).join( ' ' ) );
    const top = el( 'span', 'my-notes-top' );
    top.append( el( 'span', 'my-notes-name', nameCap( names ) ) );
    const set = isGroup( p.id ) && this.sets?.get( p.id );
    if ( set ) {
      const n = partCount( set.parts );
      const muscle = ( REGISTRY.regions?.find( ( r ) => r.id === set.sec )?.layers || [] )[ 0 ] === 'muscle';
      top.append( el( 'span', 'my-notes-badge', fill( t( muscle ? 'my_notes_set_layer' : 'my_notes_set' ), { n } ) ) );
    }
    if ( p.pages.length ) top.append( el( 'span', 'my-notes-pages', fill( t( 'my_notes_pages' ), { n: p.pages.length } ) ) );
    const main = el( 'span', 'my-notes-main' );
    main.append( top );
    const first = p.note ? p.note.text.trim().split( '\n' )[ 0 ] : '';
    if ( first ) main.append( el( 'span', 'my-notes-line', first.length > 60 ? first.slice( 0, 60 ) + '…' : first ) );
    if ( p.pages.length ) { row.classList.add( 'has-thumb' ); row.append( this.rowThumb( p.pages[ 0 ] ), main ); }
    else row.append( main );
    // 2026-12-17 (his ask): a part with pages opens its first page at once (a typed note alone: its card)
    row.addEventListener( 'click', () => { if ( p.pages.length ) this.openMarked( { ...p.pages[ 0 ], sec: p.pages[ 0 ].sec || tree.id } ); else this.goToPart( p.id, tree.id ); } );
    if ( isGroup( p.id ) ) row.classList.add( 'my-notes-group-row' );
    if ( p.diagrams ) row.classList.add( 'my-notes-diagrams' );
    return row;
  }
  retiredRow( p ) {
    const m = this.my, box = el( 'div', 'my-notes-retired' ), open = m.open.has( p.id );
    const row = button( 'my-notes-row' );
    row.dataset.part = p.id;
    row.dataset.find = fold( [ p.name && p.name.vi, p.name && p.name.en, p.note && p.note.text ].filter( Boolean ).join( ' ' ) );
    row.setAttribute( 'aria-expanded', String( open ) );
    const top = el( 'span', 'my-notes-top' );
    top.append( el( 'span', 'my-notes-name', nameCap( p.name ) ) );
    if ( p.pages.length ) top.append( el( 'span', 'my-notes-pages', fill( t( 'my_notes_pages' ), { n: p.pages.length } ) ) );
    row.append( top );
    row.addEventListener( 'click', () => { if ( open ) m.open.delete( p.id ); else m.open.add( p.id ); this.fillMyNotes(); } );
    box.append( row );
    if ( open ) {
      if ( p.note ) box.append( el( 'p', 'my-notes-text', p.note.text ) );
      if ( p.pages.length ) {
        const grid = el( 'div', 'note-thumbs' );
        const part = { id: p.id, name: p.name, sec: p.sec };
        p.pages.forEach( ( h, i ) => grid.append( this.thumbButton( h, i + 1, () => this.openPageOf( part, { pageId: h.id, retired: true } ) ) ) );
        box.append( grid );
      }
    }
    return box;
  }
  // a starred page from My notes: here, its part's card and the page itself; in another region, that
  // region opens on the part's notes (the page is one tap away there)
  openMarked( h ) {
    const sec = h.sec || this.app.section.id;
    if ( isGroup( h.part ) && holds( this.app.section, sec ) ) {
      this.closeMyNotes();
      this.trees().then( () => { const info = this.groupInfo( h.part ); if ( info ) this.openPageOf( info, { pageId: h.id } ); } );
      return;
    }
    if ( ! holds( this.app.section, sec ) || ! this.viewer.parts.has( h.part ) ) { this.goToPart( h.part, sec, h.id ); return; }
    // 2026-12-18 (his report): the page opens straight away; the 3D view and the card do not show the
    // part first (it is picked behind the page when the page closes, as after a turn of the book)
    this.closeMyNotes();
    const mp = this.app.manifest.parts.find( ( x ) => x.id === h.part );
    const info = mp ? this.partInfo( mp ) : { id: h.part, name: h.name, sec };
    this.showLater( h.part );
    this.openPageOf( info, { pageId: h.id } ).then( ( page ) => { if ( ! page && ! openPage() ) this.showPart( h.part ); } ).catch( () => {} );
  }
  goToPart( id, sectionId, pageId ) {
    if ( holds( this.app.section, sectionId ) ) {
      this.closeMyNotes();
      if ( this.viewer.parts.has( id ) ) {
        this.app.pickFromList( id );
        this.card.showTab( 'notes' );
        this.host.revealCard();
        this.host.refreshCard();
      }
      return;
    }
    // a page of the other section (2026-12-18, his report): that region loads under its cover and the
    // cover lifts on the open page (no part picked first: it is picked when the page closes)
    const entry = entryFor( sectionId, this.app.section.id );
    if ( pageId && entry && this.app.switchSection ) { this.closeMyNotes(); this.app.switchSection( entry, null, { tab: 'notes', notes: pageId } ); return; }
    // the other section: the page loads it, the part and its Notes tab; never while a note of
    // hers is held only in memory
    const go = () => {
      const url = new URL( location.href );
      url.search = new URLSearchParams( { section: entry?.id || sectionId, select: id, tab: 'notes', lang: getLang(), ...( pageId ? { notes: pageId } : {} ) } ).toString();
      url.hash = '';
      location.assign( url.href );
    };
    if ( ! this.holdsUnsaved( go ) ) go();
  }

  // ---- the Display menu: her progress and notes to a file, and back (2.11, 4.8) ----
  mountMenu() {
    const menu = $( 'display-menu' ), before = $( 'menu-credits' );
    const save = this.saveRow = button( 'menu-link' );
    save.id = 'menu-save';
    save.append( icon( 'save', 18 ), this.saveWord = el( 'span', null, t( 'save_file' ) ) );
    const load = this.loadRow = button( 'menu-link' );
    load.id = 'menu-load';
    load.append( icon( 'open', 18 ), this.loadWord = el( 'span', null, t( 'load_file' ) ) );
    const file = this.fileInput = el( 'input' );
    file.type = 'file';
    file.accept = '.json,application/json';
    file.hidden = true;
    file.id = 'menu-load-file';
    const group = el( 'div', 'menu-files' );
    group.append( save, load, file );
    menu.insertBefore( group, before );
    save.addEventListener( 'click', () => this.saveTap() );
    load.addEventListener( 'click', () => { file.value = ''; file.click(); } );
    file.addEventListener( 'change', () => { const f = file.files && file.files[ 0 ]; if ( f ) this.loadFile( f ); } );
    // the notes part of the file is built while the menu is open (below 30,000 strokes at once)
    new MutationObserver( () => {
      const open = ! menu.hidden;
      if ( open === this.menuOpen ) return;
      this.menuOpen = open;
      this.saveState = 'idle';
      this.syncSaveRow();
      if ( open ) this.flushText().then( () => { if ( this.menuOpen ) return this.notes.menuOpened(); } ).catch( () => {} );
      else this.notes.menuClosed();
    } ).observe( menu, { attributes: true, attributeFilter: [ 'hidden' ] } );
    this.saveState = 'idle';
  }
  syncSaveRow() {
    const s = this.saveState;
    this.saveWord.textContent = t( s === 'preparing' ? 'save_preparing' : s === 'ready' ? 'save_ready' : 'save_file' );
    this.saveRow.disabled = s === 'preparing';
  }
  saveTap() {
    // nothing is awaited before the share: the share sheet needs the tap
    const r = this.notes.saveFile( { store: this.store } );
    r.then( ( out ) => {
      if ( out.result === 'preparing' ) {
        this.saveState = 'preparing';
        this.syncSaveRow();
        const wait = () => {
          if ( ! this.menuOpen || this.saveState !== 'preparing' ) return;
          if ( this.notes.builtReady() ) { this.saveState = 'ready'; this.syncSaveRow(); } else setTimeout( wait, 150 );
        };
        wait();
        return;
      }
      this.saveState = 'idle';
      this.syncSaveRow();
      if ( out.line ) notice( () => t( out.line ), NOTICE_MS );
    } );
    return r;
  }
  async loadFile( file ) {
    await this.flushText();
    let out;
    try { out = await this.notes.loadFile( file, this.store ); } catch ( e ) { out = { ok: false, lines: [ 'load_bad' ] }; }
    const text = () => ( out.lines || [] ).map( ( key ) => fill( t( key ), { n: out.n, t: out.t, p: out.p, s: out.s } ) ).join( ' ' );
    notice( text, NOTICE_MS, { label: () => '✕', aria: () => t( 'close' ), cls: 'notice-x', fn: () => notice( '', 1 ) } );
    this.app.menu?.close?.();
    return out;
  }
}
