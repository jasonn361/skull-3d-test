// The daily review "Ôn tập" and the card's Questions tab (lean 1b plan, pass 3). A section
// feature: prepareFeature( section ) returns mount( app, host ). The questions file is asked for
// after the first frame; her progress store is the one the notes opened (app.notes.store), taken
// in the background, never awaited inside mount (notesReady waits for the features: a deadlock).
import { fill, getLang, nameOf, t } from './i18n.js';
import { REGISTRY, SECTIONS } from './sections.js';
import { $, granted, showAction } from './ui.js';
import { openStore } from './store.js';
import { loadRenames, nowId } from './content.js';
import { hasLangs, joinSoon, listIn, readFiles, treeIn } from './joined.js';
import { ASK_KINDS, reviewSteps } from './progress.js';
import { btn, dashBack, doneLine, el, questionView, startPage, storageLine, studyBlock, sureTap } from './review_ui.js';
import { ReviewModel } from './review_model.js';
import { FRESH, afterPaint, allNow, byHand, inTurns } from './turns.js';
import { Sequence } from './questions.js';
import { schedule } from './review.js';
import { EXAM_COUNTS, SECONDS_PER_QUESTION, clock, examBlock, examHead, examResult, pickExam } from './exam.js';
import { DASH_KINDS, activity, addHistory, focusOf, makeStats, overview, packTest, progressTree, readHistory, sumStats, underLayers, weakItems, wrongItems } from './dash.js';
import { activityBars, answerReview, dashNav, topIn, historyList, itemList, kindChips, legend, progressTree as treeView, section, seg, tiles, tool } from './dash_ui.js';

// a quick quiz: this many questions, untimed
const QUICK_N = 10;
const HISTORY_KEY = ( section ) => section.id + '.tests';

// the asked landmark in one strong colour, clear on the light bone whatever its own palette colour
const ASKED_COLOUR = '#ff5a1f';
const SETTINGS_KEY = ( section ) => section.id + '.review';
// Practice > All regions (his word 2026-12-17): a test that walks every region, a few questions in
// each (the page of each region is opened in turn); kept for this tab only
const TOUR_KEY = 'skull.review.tour';
const NEXT_KEY = 'skull.review.next';
const TOUR_PER = 4;
// the places she may tap: three soft blues in turn, so two places side by side are told apart
const CANDIDATE_COLOURS = [ '#7fb0e0', '#4f86c6', '#b3d0ee' ];
// a name as the first word of a list row: its first letter capital (Vietnamese part names are lower case)
const cap = ( s ) => ( s ? s.charAt( 0 ).toLocaleUpperCase( getLang() ) + s.slice( 1 ) : '' );
const readSession = ( key ) => { try { return JSON.parse( sessionStorage.getItem( key ) || 'null' ); } catch ( e ) { return null; } };
const writeSession = ( key, v ) => { try { if ( v == null ) sessionStorage.removeItem( key ); else sessionStorage.setItem( key, JSON.stringify( v ) ); } catch ( e ) { /* private mode */ } };
// the regions of the region picker that stand on their own (a combined view, such as the trunk, is
// its members); review: the region has questions
export function practiceRegions( registry = REGISTRY ) {
  return ( registry.regions || [] ).filter( ( r ) => r && r.status === 'ready' && ! ( Array.isArray( r.members ) && r.members.length ) )
    .map( ( r ) => ( { id: r.id, label: r.label, review: ( r.features || [] ).includes( 'review' ) && ( r.read || [] ).includes( 'questions' ) } ) );
}
// the group names of a region (its tree.json), fetched once
const groupCache = new Map();
function groupNamesOf( id ) {
  if ( ! groupCache.has( id ) ) {
    groupCache.set( id, fetch( `content/${ id }/tree.json`, { cache: 'no-cache' } ).then( ( r ) => ( r.ok ? r.json() : null ) ).then( ( tr ) => {
      const list = tr && ( Array.isArray( tr.nodes ) ? treeIn( tr, getLang() ).nodes : Array.isArray( tr.regions ) ? tr.regions : [] );
      return ( list || [] ).filter( ( n ) => n && n.label ).map( ( n ) => n.label );
    } ).catch( () => [] ) );
  }
  return groupCache.get( id );
}

export async function prepareFeature( section ) {
  if ( ! section.questionsUrl ) return null;
  return async ( app, host ) => {
    const feature = new ReviewFeature( app, host, section );
    feature.mount();
    app.review = feature;
    return feature;
  };
}

// Replaces a container's content and keeps keyboard focus inside it (F56, F57). Focus that was in
// the old content (now gone) goes to the same control drawn again (same id or same text), else to
// the new content's score or question (made focusable, read first by a screen reader), else to its
// first button. Focus that was elsewhere stays there (a tap on the model is never pulled away),
// unless focusNext is set (the panel just opened).
let focusNext = false;
function swap( root, ...nodes ) {
  const was = document.activeElement;
  const had = focusNext || ( was && was !== document.body && root.contains( was ) );
  const wasId = was && was.id, wasText = was && was.tagName === 'BUTTON' ? was.textContent : null;
  focusNext = false;
  root.replaceChildren( ...nodes );
  if ( ! had || ( document.activeElement && root.contains( document.activeElement ) ) ) return;
  let to = wasId ? root.querySelector( '#' + CSS.escape( wasId ) ) : null;
  if ( ! to && wasText ) to = [ ...root.querySelectorAll( 'button' ) ].find( ( b ) => b.textContent === wasText && ! b.hidden && ! b.disabled ) || null;
  if ( ! to ) to = root.querySelector( '.rv-score, .rv-prompt, h2, h3, .rv-note' );
  if ( to && ! to.matches( 'button, input, select, textarea, a[href], [tabindex]' ) ) to.tabIndex = -1;
  if ( ! to ) to = root.querySelector( 'button:not([hidden]):not([disabled])' );
  if ( to ) to.focus( { preventScroll: true } );
}

class ReviewFeature {
  constructor( app, host, section ) {
    this.app = app;
    // the review's own selections (a question's part, the view put back) go through this host, so
    // they are told apart from a part she picks herself (brief 63: that one brings its card in front)
    this.owning = 0;
    this.host = Object.assign( Object.create( host ), { selectPart: ( ...a ) => this.own( () => host.selectPart( ...a ) ) } );
    this.section = section;
    this.viewer = app.viewer;
    this.card = app.sectionCard;
    this.store = null;
    this.engine = null;
    this.runner = null;
    this.seq = null;          // the running Sequence of the panel
    this.tabSeq = null;       // the Questions tab's Sequence, and its card
    this.tabCard = null;
    this.open = false;
    this.persistAsked = false;
    this.saved = this.readSettings();
    this.model = new ReviewModel( app, this.host );   // the model during the review (pass 4)
    this.pendingTap = null;   // the open "tap it" question's answer function
    this.exam = null;         // the running mock exam: { ends, rows, timer }
    this.cardIsFront = false; // the part's card in front of the open panel (brief 63)
    this.from = null;         // where the round was started: 'home' (the Study page), 'card', or null (the dashboard)
    this.top = null;          // the top line of a round that fills the screen (drawTop)
    this.centre = null;       // the part "Tách ra" spreads around during a question
    this.userAt = -1e9;       // her last tap or key outside the panel (performance.now())
    this.waiting = true;
    this.ready = this.start().finally( () => { this.waiting = false; this.syncPartButton(); } );
  }

  readSettings() {
    try {
      const d = JSON.parse( localStorage.getItem( SETTINGS_KEY( this.section ) ) || 'null' );
      return { mode: d && d.mode === 'detail' ? 'detail' : 'names', landmarks: d && d.landmarks === 'all' ? 'all' : 'core', typeName: !! ( d && d.typeName === true ),
        examCount: d && EXAM_COUNTS.includes( d.examCount ) ? d.examCount : EXAM_COUNTS[ 0 ],
        focus: d && typeof d.focus === 'string' ? d.focus : null,
        scope: d && [ 'all', 'section', 'custom' ].includes( d.scope ) ? d.scope : d && typeof d.focus === 'string' ? 'custom' : 'section',
        kinds: d && Array.isArray( d.kinds ) && d.kinds.some( ( k ) => DASH_KINDS.includes( k ) ) ? DASH_KINDS.filter( ( k ) => d.kinds.includes( k ) ) : DASH_KINDS.slice(),
        timed: ! ( d && d.timed === false ) };
    } catch ( e ) { return { mode: 'names', landmarks: 'core', typeName: false, examCount: EXAM_COUNTS[ 0 ], focus: null, scope: 'section', kinds: DASH_KINDS.slice(), timed: true }; }
  }
  // Practice's scope (his word 2026-12-17): 'all' (every region, one after another), 'section' (the
  // open region), 'custom' (the groups and bones she picks: saved.focus, one part or 'set:' a list)
  customList() {
    const f = this.saved.focus || '';
    return f.startsWith( 'set:' ) ? f.slice( 4 ).split( ',' ).filter( Boolean ) : f ? [ f ] : [];
  }
  setCustom( list ) {
    const l = [ ...new Set( list ) ];
    this.saved.focus = l.length > 1 ? 'set:' + l.join( ',' ) : l[ 0 ] || null;
    this.saved.scope = 'custom';
    this.writeSettings();
  }
  // the part the tools work on: the custom pick (null: the whole region)
  scopeFocus() {
    const f = this.saved.scope === 'custom' ? this.saved.focus : null;
    return f && this.engine && this.engine.partItems( f ).length ? f : null;
  }
  // the parts list in the page's language (a list may differ by language, js/joined.js treeIn)
  get treeData() {
    const l = this.lists, lang = getLang();
    if ( l && l.lang !== lang ) { l.lang = lang; if ( l.files.some( hasLangs ) ) l.tree = listIn( l.files, lang ); }
    return l ? l.tree : null;
  }
  sectionName() { return cap( nameOf( this.section.label ) ) || t( this.section.labelKey ); }
  // a group of the region (tree.json's own name; never its id)
  regionLabel( id ) {
    const tr = this.treeData;
    const list = tr && ( Array.isArray( tr.nodes ) ? tr.nodes : Array.isArray( tr.regions ) ? tr.regions : [] );
    const n = ( list || [] ).find( ( x ) => x && x.id === id && x.label );
    return n ? cap( nameOf( n.label ) ) : t( 'region_' + id ) !== 'region_' + id ? cap( t( 'region_' + id ) ) : this.sectionName();
  }
  // the name of a layer (Bones, Muscles...), as over the rows of the parts list
  layerLabel( id ) { return cap( nameOf( ( this.layerNames || [] ).find( ( l ) => l && l.id === id ) ) || '' ); }
  own( run ) { this.owning ++; try { return run(); } finally { this.owning --; } }
  writeSettings() {
    try { localStorage.setItem( SETTINGS_KEY( this.section ), JSON.stringify( this.saved ) ); } catch ( e ) { /* private mode: the switch still works this visit */ }
  }

  mount() {
    // the card closed (nothing selected) while a Questions tab question waited: its tap claim and
    // hidden names go with it, or her next tap on a bone would be taken as its answer (the card
    // never hides its tab panel when it closes)
    this.viewer.on( 'select', ( part ) => { if ( ! part && ! this.open ) this.unmark(); } );
    const css = el( 'link' );
    css.rel = 'stylesheet';
    css.href = new URL( 'css/review.css' + new URL( import.meta.url ).search, document.baseURI ).href;
    document.head.append( css );
    // the rail's button (redesign: it stood in the top bar), with its dot when items are due (no number: no pressure)
    const b = this.button = btn( '', 'rail-btn rv-button' );
    b.id = 'btn-review';
    b.hidden = true;
    b.setAttribute( 'aria-expanded', 'false' );
    b.setAttribute( 'aria-controls', 'review-panel' );
    b.setAttribute( 'aria-label', t( 'review_button' ) );
    this.word = el( 'span', 'rail-word rv-word', t( 'review_button' ) );
    this.word.dataset.t = 'review_button';
    this.dot = el( 'span', 'rv-dot' );
    this.dot.hidden = true;
    this.dot.setAttribute( 'aria-hidden', 'true' );
    // a stack of cards with a tick (the rail's 22 px line icons)
    b.insertAdjacentHTML( 'afterbegin', '<svg class="ico" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="7" width="14" height="13" rx="2.5"/><path d="M7.5 4h10.5a2.5 2.5 0 0 1 2.5 2.5V16"/><path d="m8 13.5 2.2 2.2L14.2 11.5"/></g></svg>' );
    b.append( this.word, this.dot );
    // open: the button closes the panel; with the part's card in front it brings the panel back
    b.addEventListener( 'click', () => ( this.open ? ( this.cardIsFront ? this.reviewFront() : this.close() ) : this.openPanel() ) );
    this.app.topbar.addButton( b );
    // the panel, in the card's place
    const p = this.panel = el( 'section', 'panel rv-panel' );
    p.id = 'review-panel';
    p.hidden = true;
    p.setAttribute( 'aria-label', t( 'review_button' ) );
    this.head = el( 'div', 'rv-head' );
    // (redesign) the frame the model stands in while a round fills the screen (main.js updateInsets reads its box)
    const frame = el( 'div', 'rv-stage' );
    frame.id = 'review-stage';
    frame.setAttribute( 'aria-hidden', 'true' );
    this.body = el( 'div', 'rv-body' );
    p.append( this.head, frame, this.body );
    this.drawTop( null );
    $( 'card' ).after( p );
    // the frame's own "Tách ra / Ghép lại", beside the views: a question has no card with that button
    const ab = this.apartButton = btn( '', 'rv-apart', () => this.toggleApart() );
    ab.id = 'review-apart';
    const ico = $( 'btn-apart' )?.querySelector( 'svg' );
    if ( ico ) ab.append( ico.cloneNode( true ) );
    ab.append( el( 'span', null, t( 'apart' ) ) );
    document.querySelector( '#views .reset' )?.before( ab );
    this.followKeyboard();
    this.viewer.on( 'apart', () => this.syncApart() );
    this.viewer.on( 'visibility', () => this.syncApart() );
    // Escape closes the panel only (the page's own Escape would also close the card)
    // (with the part's card in front, Escape is the page's: it closes the card, and the panel comes back)
    document.addEventListener( 'keydown', ( e ) => { if ( e.key === 'Escape' && this.open && ! this.cardIsFront && ! e.defaultPrevented ) { e.preventDefault(); e.stopPropagation(); if ( this.top ) this.top.leave.click(); else this.close(); } } );
    // the card's Questions tab
    // (no count after its label: with five tabs the row must fit the 337 px card at 1080x810)
    // The card and the panel share one place (his words 2026-12-16: "selecting another part doesnt
    // show its info box"): the one used last is in front. A part she picks (a tap on the model, a row
    // of the parts list) while the panel is open brings its card in front; the panel keeps its page
    // and comes back with the Review button, the card's "back" pill, or when the card closes.
    const userInput = ( e ) => { if ( ! this.panel.contains( e.target ) && ! this.button.contains( e.target ) ) this.userAt = performance.now(); };
    document.addEventListener( 'pointerdown', userInput, true );
    document.addEventListener( 'keydown', userInput, true );
    this.viewer.on( 'select', ( part ) => this.picked( part ) );
    // (no Questions tab on the part card since 2026-12-16, his word: questions are asked only in the
    // Review panel, where the model is locked; renderTab/drawTab are kept unused for now)
    // (put away in the middle of a round: the page may not come back, and the Study page keeps the numbers)
    document.addEventListener( 'visibilitychange', () => { if ( document.visibilityState === 'visible' ) this.refreshDot(); else if ( this.seq && this.runner ) this.tellProgress( true ); } );
    // the model keeps the free 2/3 beside (or above) the panel: its size and place set the insets
    if ( typeof ResizeObserver === 'function' ) {
      let last = '';
      new ResizeObserver( () => {
        if ( ! this.open ) return;
        const r = this.panel.getBoundingClientRect(), key = Math.round( r.width ) + 'x' + Math.round( r.height ) + '@' + Math.round( r.top );
        if ( key !== last ) { last = key; this.host.layout?.( true, true ); }
      } ).observe( this.panel );
    }
    // "Ôn phần này" on the part's card: the review opens on that part (coordinator's suggestion,
    // in the dashboard ask of 2026-12-15)
    // (redesign: one of the card's buttons, after "See inside"; it stood under the name)
    // (it stands in the page's own markup, there from the first moment: the questions come some seconds after the card)
    const rp = this.partButton = document.getElementById( 'card-review-part' );
    rp?.addEventListener( 'click', () => this.reviewPart() );
    // with the card in front of the open panel: one tap back to the review (or the running test, its clock in the pill)
    const bp = this.backPill = btn( '', 'card-review-part card-back-review', () => this.reviewFront() );
    bp.id = 'card-back-review';
    bp.hidden = true;
    bp.insertAdjacentHTML( 'afterbegin', '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 6l-6 6 6 6"/><path d="M4 12h16"/></g></svg>' );
    bp.append( el( 'span', null, '' ) );
    const title = document.querySelector( '#card .card-title' ), actions = document.querySelector( '#card .card-actions' );
    if ( title && actions ) {
      title.append( bp );
      const name = document.getElementById( 'card-name' );
      if ( name ) new MutationObserver( () => this.syncPartButton() ).observe( name, { childList: true, characterData: true, subtree: true } );
      this.viewer.on( 'select', () => this.syncPartButton() );
    }
  }

  // the study part of the open card (a bone, its group, or a landmark's bone), or null
  cardFocus() {
    if ( ! this.engine ) return null;
    const id = this.card.group || this.cardId( this.card.context );
    return focusOf( this.engine, id );
  }
  // called by the page after every draw of the card, before it lays the page out: the button comes and goes with the card
  afterCard() { this.syncPartButton( false ); }
  syncPartButton( layout = true ) {
    const b = this.partButton;
    if ( ! b ) return;
    this.syncBackPill();
    if ( this.waiting ) return; // (the questions are on their way: a tap is kept, js/main.js wireSoon)
    delete b.dataset.wait;
    const want = !! this.cardFocus() && ! this.open, tapped = granted( b );
    if ( want && b.lastChild.textContent !== t( 'dash_card_review' ) ) b.lastChild.textContent = t( 'dash_card_review' );
    if ( b.hidden !== ! want ) {
      showAction( b, want );
      // (the card's buttons take one row or two on the sheet: measured again with one more or one fewer)
      if ( layout ) this.host.layout?.( false, false );
    }
    if ( tapped && want ) this.reviewPart();
  }

  // (redesign) How far each part of the model has got in the review, for the marks of the parts
  // list: 'known' (every item of the part is known well), 'learning' (some item was answered),
  // 'new'. Only the parts the review holds; null before the answers are read.
  partStates() {
    if ( ! this.engine || ! this.store || ! this.runner ) return null;
    const stats = makeStats( this.engine, this.store, this.runner.zone );
    // a part's items: its own card's and its landmarks' (whatever the kind of part: a bone, a muscle, a nerve)
    const byCard = new Map();
    for ( const [ id, it ] of this.engine.items ) {
      const key = it.type === 'landmark' && it.part ? it.part : id;
      if ( ! byCard.has( key ) ) byCard.set( key, [] );
      byCard.get( key ).push( id );
    }
    const seen = new Map(), out = new Map();
    for ( const p of this.app.manifest.parts ) {
      const card = this.cardId( { part: p.id } );
      if ( ! seen.has( card ) ) {
        let ids = byCard.get( card );
        // a part asked only with its group (one metatarsal): the group's items
        if ( ! ids ) { const focus = focusOf( this.engine, card ); ids = focus ? this.engine.partItems( focus ) : []; }
        const sum = sumStats( ids, stats.statOf );
        seen.set( card, ! sum.items ? null : sum.known === sum.items ? 'known' : sum.known + sum.learning > 0 ? 'learning' : 'new' );
      }
      const state = seen.get( card );
      if ( state ) out.set( p.id, state );
    }
    return out;
  }
  // (redesign) What the Study page shows (js/home.js): today's plan, the overview's numbers, and how far each
  // region in view has got. A region's items are those of its parts' cards (a layer's region counts with the
  // region it lies on, the registry's layer_of); null before the answers are read.
  homeData() {
    if ( ! this.engine || ! this.store || ! this.runner ) return null;
    let plan = null;
    try { plan = this.runner.plan(); } catch ( e ) { plan = null; }
    const zone = this.runner.zone, today = this.runner.today();
    const stats = makeStats( this.engine, this.store, zone );
    let ov = null;
    try { ov = overview( stats, today, zone, this.store.all ? this.store.all() : [] ); } catch ( e ) { ov = null; }
    const byCard = new Map();
    for ( const [ id, it ] of this.engine.items ) {
      const key = it.type === 'landmark' && it.part ? it.part : id;
      if ( ! byCard.has( key ) ) byCard.set( key, [] );
      byCard.get( key ).push( id );
    }
    const itemsOf = ( card ) => {
      if ( byCard.has( card ) ) return byCard.get( card );
      const focus = focusOf( this.engine, card );
      return focus ? this.engine.partItems( focus ) : [];
    };
    const baseOf = ( id ) => { const r = ( REGISTRY.regions || [] ).find( ( x ) => x.id === id ); return r && Array.isArray( r.layer_of ) && r.layer_of.length ? r.layer_of : [ id ]; };
    const manifest = this.app.manifest || {};
    const members = ( manifest.members || [] ).filter( ( m ) => ! m.aux );
    const lots = members.length ? members.map( ( m ) => ( { ids: baseOf( m.id ), parts: m.parts } ) )
      : [ { ids: baseOf( this.section.id ), parts: ( manifest.parts || [] ).map( ( p ) => p.id ) } ];
    const sets = new Map();
    for ( const lot of lots ) for ( const id of lot.ids ) {
      if ( ! sets.has( id ) ) sets.set( id, new Set() );
      const set = sets.get( id );
      for ( const part of lot.parts ) for ( const k of itemsOf( this.cardId( { part } ) ) ) set.add( k );
    }
    const regions = {};
    for ( const [ id, set ] of sets ) { const sum = sumStats( [ ...set ], stats.statOf ); regions[ id ] = { known: sum.known, learning: sum.learning, items: sum.items }; }
    const total = plan ? plan.list.length : 0;
    return {
      plan: plan ? { due: plan.remaining, fresh: plan.fresh.length, total, paused: !! plan.paused, done: total ? '' : doneLine( plan ) } : null,
      ov, regions, quick: QUICK_N, canAsk: !! ( this.engine.q && this.engine.q.size ),
    };
  }
  // the Study page's button: the panel open on today's review (a short practice once it is done)
  startDaily() {
    if ( ! this.runner ) return false;
    let plan = null;
    try { plan = this.runner.plan(); } catch ( e ) { plan = null; }
    const daily = !! plan && plan.list.length > 0;
    if ( ! this.open ) this.openPanel( daily );
    this.from = 'home';
    if ( daily ) this.begin();
    else if ( this.engine && this.engine.q && this.engine.q.size ) this.beginQuiz( 'quick' );
    return true;
  }
  syncBackPill() {
    const p = this.backPill;
    if ( ! p ) return;
    const want = this.open && this.cardIsFront;
    p.hidden = ! want;
    if ( ! want ) return;
    const x = this.exam;
    const text = x ? ( x.ends == null ? fill( t( 'dash_back_quiz' ), { name: x.label } ) : fill( t( 'dash_back_test' ), { time: x.ends - Date.now() > 0 ? clock( x.ends - Date.now() ) : '-' + clock( Date.now() - x.ends ) } ) ) : t( 'dash_back_review' );
    if ( p.lastChild.textContent !== text ) p.lastChild.textContent = text;
    p.classList.toggle( 'over', !! ( x && x.ends != null && Date.now() > x.ends ) );
  }
  // a part she picked herself while the panel is open: its card in front; the card closed (or no
  // part left): the panel back in front. The review's own selections never move anything.
  picked( part ) {
    if ( ! this.open || this.owning ) return;
    if ( part ) { if ( performance.now() - this.userAt < 2500 ) this.pickTarget(); }
    else if ( this.cardIsFront ) this.reviewFront();
  }
  // main.js asks this before any part she picks (a tap on the model, a row of the parts list), also
  // when that part is the one already selected (the review's own): its card comes in front after it
  beforePartPick() {
    if ( ! this.open ) return;
    this.userAt = performance.now();
    queueMicrotask( () => { if ( this.open && this.viewer.selected ) this.pickTarget(); } );
  }
  // a mock exam or a quiz is running (not its result page): no part card may open, so an answer
  // cannot be looked up (his word 2026-12-16, "block them")
  examRunning() { return !! ( this.open && this.exam && this.seq && this.seq.src === 'exam' ); }
  // while questions run (the daily review, a part's review, a quiz, the mock exam), the model is
  // part of the question (his word 2026-12-16): she may turn, move, zoom and spread it, but no part
  // or landmark can be selected, and the parts list is put away. A "tap it" question still takes
  // its tap as the answer. The result page and the answer review are not locked.
  locked() { return !! ( this.open && this.seq && ! this.areview && ! this.result ); }
  // main.js asks this before a pick from the parts list or a region's card: true = refused
  blockPartPick() {
    if ( ! this.locked() ) return false;
    this.showLockNote();
    return true;
  }
  syncLock() {
    const on = this.locked();
    if ( on === document.body.classList.contains( 'rv-locked' ) ) return;
    document.body.classList.toggle( 'rv-locked', on );
    // (the parts list is put away for a question; after it, it stands where the layout has it: beside the rail when wide)
    if ( on ) this.app.setPartsOpen?.( false ); else this.app.restoreParts?.();
  }
  // a part she taps (or picks from the list) with the panel open opens no card (his word 2026-12-16):
  // it becomes the target of the part tests (Practice: study this part, test this part, the
  // quizzes' scope); its card opens when she closes the panel
  pickTarget() {
    if ( ! this.open || this.locked() ) return;
    const id = this.viewer.selected;
    // the part's own item, else its card's, else its group's (L5 is asked with the lumbar vertebrae)
    const f = id && this.engine ? focusOf( this.engine, this.cardId( { part: id } ) ) || focusOf( this.engine, this.content?.cardForPart( id, this.card.groups )?.id ) || focusOf( this.engine, this.card.groups?.get?.( id ) ) : null;
    if ( ! f ) return;
    this.tappedPart = id;
    if ( this.saved.focus !== f || this.saved.scope !== 'custom' ) this.setCustom( [ f ] );
    if ( this.seq || this.result || this.areview || ! this.body.querySelector( '.dash' ) ) return;
    this.renderStart();
    const pick = document.getElementById( 'part-pick' );
    pick?.closest( 'section' )?.scrollIntoView( { block: 'start', behavior: 'auto' } );
    const line = document.getElementById( 'part-counts' );
    if ( line ) { line.classList.add( 'rv-flash' ); setTimeout( () => line.classList.remove( 'rv-flash' ), 900 ); }
  }
  cardFront() {
    if ( ! this.open ) return;
    if ( this.examRunning() ) { this.cardBlocked(); return; }
    if ( ! this.cardIsFront ) {
      this.cardIsFront = true;
      document.body.classList.add( 'rv-card-front' );
      // her taps on the model are hers while the card is in front (a waiting "tap it" keeps its
      // answer function and gets its claim back with the panel); the names show as on any card
      this.claimTaps( false );
      document.body.classList.remove( 'rv-hide-names' );
      this.button.setAttribute( 'aria-expanded', 'false' );
      this.host.layout?.( true, true );
    }
    this.syncPartButton();
  }
  // a part she picked during a test: the card stays shut, the question's model comes back as it
  // was (her pick may have changed the selection), and a short notice says why (it goes after 5 s)
  cardBlocked() {
    const view = this.seq ? this.seq.current() : null;
    if ( view ) {
      const tap = this.pendingTap;
      this.mark( view );
      this.pendingTap = tap;
      this.claimTaps( !! tap );
    }
    this.showLockNote();
  }
  // the notice that no part can be picked. (redesign) A question says it at its foot: a refused tap lights
  // that line up; once the question is answered the line is gone, and the notice stands above it for 5 s
  showLockNote() {
    const own = this.body.querySelector( '.rv-lock' );
    if ( own && own.getClientRects().length ) {
      own.classList.remove( 'rv-flash' );
      void own.offsetWidth; // (the animation starts again on a second tap)
      own.classList.add( 'rv-flash' );
      own.id = 'exam-no-card';
      own.scrollIntoView( { block: 'nearest' } );
      return;
    }
    let p = document.getElementById( 'exam-no-card' );
    if ( ! p || p === own ) {
      if ( p ) p.removeAttribute( 'id' );
      p = el( 'p', 'rv-over rv-no-card' );
      p.id = 'exam-no-card';
      p.setAttribute( 'role', 'status' );
      p.textContent = t( 'exam_no_card' );
      this.body.prepend( p );
    }
    clearTimeout( this.noCardTimer );
    this.noCardTimer = setTimeout( () => document.getElementById( 'exam-no-card' )?.remove(), 5000 );
  }
  reviewFront() {
    if ( ! this.open || ! this.cardIsFront ) return;
    this.cardIsFront = false;
    document.body.classList.remove( 'rv-card-front' );
    this.button.setAttribute( 'aria-expanded', 'true' );
    this.syncPartButton();
    // the page as she left it: a question's part shown again on the model, its tap claim back;
    // answer review shows its item again
    const view = this.seq ? this.seq.current() : null;
    if ( view ) {
      const tap = this.pendingTap;
      this.mark( view );
      this.pendingTap = tap;
      this.claimTaps( !! tap );
    } else if ( this.areview ) this.drawReview();
    this.host.layout?.( true, true );
    const to = this.body.querySelector( 'button:not([hidden]):not([disabled])' );
    if ( to && ! this.body.contains( document.activeElement ) ) to.focus( { preventScroll: true } );
  }
  // every finished screen's "Back to the dashboard" (brief 63): the dashboard's Today section at the
  // top, its trackers worked out again with the answers just given (and again once the store is flushed)
  backToDash() {
    this.from = null;
    this.stopExam();
    this.seq = null;
    this.result = null;
    this.areview = null;
    this.renderStart();
    this.model.standWhole();
    this.body.scrollTop = 0;
    this.body.onscroll?.();
    this.refreshDot();
    this.store.flush().then( () => { if ( this.open && ! this.seq && ! this.result && ! this.areview && this.body.querySelector( '.rv-start' ) ) this.startAgain(); }, () => {} );
  }
  reviewPart() {
    const f = this.cardFocus();
    if ( ! f ) return;
    this.setCustom( [ f ] );
    if ( ! this.open ) this.openPanel( this.engine.partItems( f ).length > 0 ); else this.renderStart();
    this.from = 'card';
    // the part's questions start at once (his word 2026-12-16: picking a part should let her review it)
    this.beginStudy( f );
  }

  // after the first frame: the questions, the content, the store
  async start() {
    try {
      if ( ! this.viewer.firstFrameAt ) await new Promise( ( resolve ) => this.viewer.on( 'firstframe', resolve ) );
      const [ content, questions, lists, layers ] = await Promise.all( [ this.app.contentReady, this.fetchJson( this.section.questionsUrl ), readFiles( this.section.treeUrl ).catch( () => [] ),
        this.fetchJson( REGISTRY.layers || 'content/layers.json' ).catch( () => null ) ] );
      if ( ! content || ! questions ) return false;
      this.layerNames = Array.isArray( layers?.layers ) ? layers.layers : [];
      this.questionsData = questions;
      const lang = getLang();
      this.lists = { files: lists, lang, tree: await joinSoon( lists.map( ( f ) => treeIn( f, lang ) ) ) };
      this.content = content;
      const notes = await this.app.notesReady;
      // her one progress store is the notes' (they share its device id); without the notes the
      // review opens its own, so her answers are still kept
      const store = notes && notes.store ? notes.store : await openStore( new URLSearchParams( location.search ).get( 'selftest' ) === '1' ? { backend: 'memory' } : {} );
      if ( store !== notes?.store ) store.setRenames?.( await loadRenames() );
      await inTurns( this._useSteps( store ), () => true, 6 ); // (the page is in her hands already)
      if ( notes && typeof notes.loadFile === 'function' ) {
        // after a file load the plan and the dot are worked out again (S6)
        const load = notes.loadFile.bind( notes );
        notes.loadFile = async ( file ) => { const out = await load( file ); this.afterLoad(); return out; };
      }
      this.button.hidden = false;
      this.host.layout?.( false, false );
      // a part selected before the questions were ready gets its Questions tab and count now
      this.waiting = false;
      if ( this.viewer.selected ) this.host.refreshCard?.();
      this.syncPartButton();
      this.refreshDot();
      setTimeout( () => this.resume(), 0 );
      return true;
    } catch ( e ) {
      console.warn( 'review not loaded:', e.message );
      return false;
    }
  }
  async fetchJson( url ) {
    if ( ! url ) return null;
    if ( Array.isArray( url ) ) return ( await import( './joined.js' ) ).readJson( url ).catch( () => null ); // brief 64: a region with members
    const r = await fetch( url, { cache: 'no-cache' } );
    return r.ok ? r.json() : null;
  }

  // (also for the self-test: a fresh memory store, then back)
  useStore( store, { now } = {} ) { return allNow( this._useSteps( store, now ) ); }
  * _useSteps( store, now ) {
    const lang = getLang();
    const r = yield * reviewSteps( { tree: this.treeData, content: this.content, questions: this.questionsData, manifest: this.app.manifest,
      section: this.section, store, now, zone: null, mode: this.saved.mode, typeName: this.saved.typeName, askKinds: ASK_KINDS, landmarks: this.landmarks() } );
    this.store = store;
    this.engine = r.engine;
    this.runner = r.runner;
    this.engines = ( this.engines || 0 ) + 1;
    this.askedIn = lang;
    this.clock = now;
    this.dropped = r.dropped;
    this.count = r.count;
    this.seq = null;
    this.tabSeq = null;
    this.tabCard = null;
    return r;
  }

  // The questions of the page's language: a question or a fact may be there for one language only (2026-12-28: a muscle
  // that arises elsewhere in English textbooks than in Vietnamese ones). What is on the screen keeps its own: a round,
  // a result and its answers; the dashboard after it asks in the new language. now: at once, else in the page's spare turns
  askInLanguage( now = false ) {
    const kept = () => this.askedIn === getLang() || !! ( this.seq || this.result || this.areview );
    if ( ! this.engine || kept() ) return;
    if ( now ) { this.useStore( this.store, { now: this.clock } ); return; }
    inTurns( this._useSteps( this.store, this.clock ), () => ! kept(), 6 ).then( ( done ) => { if ( done ) this.refreshDot(); }, () => {} );
  }

  // which landmarks are asked: 'core' (the first choice) or 'all'
  landmarks() { return this.saved.landmarks === 'all' ? 'all' : 'core'; }

  status() { return this.store ? this.store.status() : { notSaved: false }; }

  // the dot: items due today (new items alone light nothing). The store is flushed first (note 2).
  // (A round fills the screen: neither the dot nor the parts list is to be seen, so they follow when it ends. After every
  // answer they held the page for 20 to 30 ms)
  async refreshDot() {
    if ( ! this.runner ) return;
    const has = () => { try { return this.runner.hasWork(); } catch ( e ) { return false; } };
    const away = () => !! this.seq && document.body.classList.contains( 'rv-focus' ), before = this.startKey();
    if ( ! away() ) this.dot.hidden = ! has();
    try { await this.store.flush(); } catch ( e ) { /* the store retries by itself */ }
    if ( away() ) return;
    if ( ! before || before !== this.startKey() ) this.dot.hidden = ! has();
    await this.tellProgress();
    // another tab's answers are read by the flush: the start page shows the plan as it is now
    // (only on the start page: the end page and the exam's result stay)
    if ( this.open && ! this.seq && ! this.result && this.body.querySelector( '.rv-start' ) ) this.startAgain();
    this.button.setAttribute( 'aria-label', ( this.dot.hidden ? t( 'review_button' ) : t( 'review_due' ) ) );
  }
  // (redesign) the marks of the parts list and the numbers of the Study page follow the answers
  async tellProgress( now = false ) {
    const says = this.startKey();
    if ( says && says === this.told ) return;
    this.told = says;
    try { await this.host.progressChanged?.( now ); } catch ( e ) { /* the list as it is */ }
  }
  // What the dashboard is drawn from: the questions, the day and the answers ('' where a store cannot say).
  startKey() { return this.store?.mark ? this.engines + '|' + this.runner.today() + '|' + this.store.mark() : ''; }
  // The dashboard once more after the answers were read again: only when they are others than those it shows (it was
  // drawn three times at every opening, 40 ms each).
  startAgain() {
    const says = this.startKey();
    if ( says && says === this.drawnOf ) this.syncStorageLine(); else this.renderStart();
  }

  afterLoad() {
    this.refreshDot();
    if ( this.open && ! this.top ) this.renderStart();
    this.syncStorageLine();
  }

  // ---- the panel ----
  // round: questions begin at once (practice from a part's card, the Study page's daily review): the first of them is what
  // is drawn, not the dashboard under it for nobody to see
  openPanel( round = false ) {
    if ( ! this.runner ) return;
    this.askInLanguage( true );
    this.open = true;
    this.tappedPart = null;
    this.cardIsFront = false;
    document.body.classList.remove( 'rv-card-front' );
    this.model.save();
    this.panel.hidden = false;
    document.body.classList.add( 'reviewing' );
    this.button.setAttribute( 'aria-expanded', 'true' );
    this.host.closeMenus?.();
    this.app.notes?.closeMyNotes?.( false ); // (the two stand in the same place)
    this.seq = null;
    this.from = null;
    focusNext = true;
    if ( round ) { this.stats = null; this.unmark(); this.syncPartButton( false ); } // (its page asks for the layout: setRound)
    else {
      this.renderStart( byHand() );
      this.syncPartButton();
      this.host.layout?.( true, true );
      this.model.standWhole();
    }
    // kept events are written and another tab's answers read; the page never waits for it (note 6)
    // (only while the dashboard is what shows: a round's last page stays)
    this.store.flush().then( () => { if ( this.open && ! this.top ) this.startAgain(); this.refreshDot(); }, () => {} );
  }

  // Reset was tapped (js/main.js resetView; all: not in the middle of a round)
  viewReset( all ) { if ( all ) this.tappedPart = null; this.model.forget( all ); }

  close() {
    if ( ! this.open ) return;
    this.open = false;
    this.cardIsFront = false;
    document.body.classList.remove( 'rv-card-front' );
    this.stopExam();
    this.result = null;
    this.seq = null;
    this.panel.hidden = true;
    document.body.classList.remove( 'reviewing', 'rv-asking', 'rv-focus' );
    this.drawTop( null );
    this.from = null;
    this.areview = null;
    this.shownView = null;
    this.button.setAttribute( 'aria-expanded', 'false' );
    this.unmark();
    // hidden parts, the spread, the camera and the selection as they were; a part she tapped while
    // the panel was open is selected after it, so its card opens now
    this.model.restore();
    const tapped = this.tappedPart;
    this.tappedPart = null;
    if ( tapped && this.viewer.parts.has( tapped ) && this.viewer.selected !== tapped ) this.host.selectPart( tapped );
    this.host.layout?.( true, false );
    this.syncPartButton();
    clearTimeout( this.storageTimer );
    this.refreshDot();
    this.button.focus( { preventScroll: true } );
  }

  // ---- (redesign) the panel's two shapes ----
  // The dashboard stands in the card's place. A round (a question and its answer, the result, the answers gone
  // through again) fills the screen: the model in a frame, the question beside it (under it when upright), and
  // the rail, the parts list and the layers are put away. round: null for the dashboard, else what the top
  // line says: { title, at, of, exam, count, back } (at of of: how far; back: a way back in place of "Exit").
  // page: 'ask' ('ask-many': six answers to tick), 'result', 'answers' or 'end' (upright, the frame's height depends
  // on it: css/review.css)
  setRound( round, page = '' ) {
    const on = !! round, was = document.body.classList.contains( 'rv-focus' ), old = this.panel.dataset.page || '';
    this.drawTop( round );
    if ( on === was && page === old ) return;
    if ( on && ! was ) this.host.closeMenus?.();
    this.panel.dataset.page = page;
    if ( on && this.viewer.framed === 'whole' ) this.viewer.framed = false; // (the round frames what it asks about)
    document.body.classList.toggle( 'rv-focus', on );
    this.host.layout?.( true, true );
  }
  drawTop( round ) {
    if ( ! round ) {
      if ( ! this.top && this.head.childElementCount ) return;
      this.top = null;
      this.title = el( 'h2', 'rv-title', t( 'review_button' ) );
      const x = btn( '✕', 'rv-x', () => this.close() );
      x.setAttribute( 'aria-label', t( 'close' ) );
      this.head.replaceChildren( this.title, x );
      return;
    }
    const lang = getLang(), exam = round.exam || null;
    let c = this.top;
    // the line is made once for a round, then only its numbers change (the bar glides, the focus stays)
    if ( ! c || c.exam !== exam || c.lang !== lang || c.back !== ( round.back || null ) || c.of !== !! round.of ) {
      c = this.top = { exam, lang, back: round.back || null, of: !! round.of };
      c.leave = btn( '', 'rv-x rv-exit', () => ( c.back ? c.back() : this.leaveRound() ) );
      c.leave.id = round.back ? 'areview-back' : 'review-exit';
      c.leave.insertAdjacentHTML( 'afterbegin', '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="' + ( round.back ? 'M14.5 5.5 8 12l6.5 6.5' : 'M6 6l12 12M18 6 6 18' ) + '" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>' );
      c.leave.append( el( 'span', null, t( round.back ? 'dash_back_result' : 'review_exit' ) ) );
      c.title = this.title = el( 'h2', 'rv-title' );
      const parts = [ c.leave, c.title ];
      if ( round.of ) {
        c.bar = el( 'div', 'rv-bar' );
        c.bar.setAttribute( 'aria-hidden', 'true' ); // (the count beside it says the same)
        c.bar.append( el( 'i' ) );
        c.count = el( 'p', 'rv-count' );
        parts.push( c.bar, c.count );
        // the live score (the daily review, a part, a test): not while answers are gone through again
        if ( ! round.back ) {
          c.live = el( 'p', 'rv-live' );
          c.live.id = 'rv-live';
          c.live.setAttribute( 'aria-live', 'polite' );
          parts.push( c.live );
        }
      }
      // a test: its clock when it has one, and "Hand in"
      if ( exam && round.of ) {
        parts.push( ...examHead( { left: exam.ends == null ? null : exam.ends - Date.now(), onFinish: () => this.finishExam( false ) } ) );
      }
      this.head.replaceChildren( ...parts );
    }
    if ( c.title.textContent !== round.title ) c.title.textContent = round.title;
    c.title.classList.toggle( 'long', round.title.length > 28 );
    if ( c.bar ) c.bar.firstChild.style.transform = 'translateX(' + ( Math.min( 1, round.at / round.of ) * 100 - 100 ).toFixed( 2 ) + '%)';
    if ( c.count ) c.count.textContent = round.count;
    this.syncLive();
  }
  syncLive() {
    if ( this.top?.live && this.live ) this.top.live.textContent = fill( t( 'q_live' ), { right: this.live.right, n: this.live.n } );
  }
  // "Thoát / Exit": back to where the round was started: the Study page, the part's card, or the dashboard. Every
  // answer given is kept; only a test's result would be lost, so there the first tap asks and the second leaves.
  leaveRound() {
    const b = this.top?.leave;
    if ( this.exam && this.seq && this.exam.rows.length && b && ! sureTap( b, b.lastChild, 'review_exit', 'review_exit_sure' ) ) return;
    const from = this.from;
    if ( ! from ) { this.backToDash(); return; }
    this.close();
    if ( from === 'home' ) this.app.showHome?.();
  }
  // a typed answer: the on-screen keyboard lies over the screen's lower part, so the round ends above it for that
  // time (the frame gets lower, the asked part stays in view); the parts list follows it the same way (main.js)
  followKeyboard() {
    const vv = window.visualViewport;
    if ( ! vv ) return;
    let was = 0;
    const follow = () => {
      const f = document.activeElement;
      const typing = document.body.classList.contains( 'rv-focus' ) && f instanceof HTMLInputElement && this.panel.contains( f );
      const cover = typing ? Math.max( 0, Math.round( window.innerHeight - vv.offsetTop - vv.height ) ) : 0;
      if ( cover === was ) return;
      was = cover;
      this.panel.style.setProperty( '--kb', cover + 'px' );
      this.host.layout?.( true, true );
    };
    vv.addEventListener( 'resize', follow );
    this.panel.addEventListener( 'focusin', follow );
    this.panel.addEventListener( 'focusout', () => setTimeout( follow, 0 ) ); // (during it the field still counts as focused)
  }
  // "Tách ra / Ghép lại" of a question's frame: the asked part stays, the others move away from it. Not offered when
  // nothing stands around the part, when a test's question shows no part, or when it would give the answer away.
  syncApart() {
    const b = this.apartButton;
    if ( ! b ) return;
    const v = this.viewer, on = v.apart.on || v.apartPending;
    const show = ! this.section.noSpread && ( on || ( !! this.centre && ! v.parts.get( this.centre )?.hidden && v.shownCount() >= 2 ) );
    b.classList.toggle( 'off', ! show );
    b.setAttribute( 'aria-pressed', String( on ) );
    const word = t( on ? 'together' : 'apart' );
    if ( b.lastChild.textContent !== word ) b.lastChild.textContent = word;
  }
  toggleApart() {
    const v = this.viewer;
    if ( v.apart.on ) v.setApart( false );
    else if ( v.apartPending ) v.cancelApartSoon();
    else if ( v.selected && v.selected === this.centre ) v.setApartSoon();
    else if ( this.centre ) v.setApartAround( this.centre );
    this.syncApart();
  }
  // the last page of a round: no question left on the model, so its frame shows the whole region again (the last
  // question's close-up stayed: a piece of a bone's shaft beside the score)
  wholeRegion() {
    this.model.deselect();
    this.viewer.view( 'home' );
  }
  // the way back to where the round was started, as a button of its last page
  homeward() {
    const word = { home: 'review_to_home', card: 'review_to_card' }[ this.from ];
    if ( ! word ) return null;
    const b = btn( t( word ), 'rv-primary', () => this.leaveRound() );
    b.id = 'review-home';
    return b;
  }
  // a new question starts with every part in its place
  setCentre( id ) {
    const v = this.viewer;
    if ( v.apartPending ) v.cancelApartSoon();
    if ( v.apart.on ) v.setApart( false, 0 );
    this.centre = id || null;
    this.syncApart();
  }

  // The dashboard (his ask, 2026-12-15): one page with a jump bar. Today (tiles, the daily review,
  // weak spots), Practice (scope, filters, tools), Mock exam, Progress (regions, bones, landmarks,
  // the last 14 days, her last tests). Every control keeps its old id.
  // soon: what stands at its top is on the screen first, the mock exam and the progress under it come after that picture
  renderStart( soon = false ) {
    this.result = null;
    this.areview = null;
    this.askInLanguage( true );
    this.drawnOf = this.startKey();
    this.unmark();
    document.body.classList.remove( 'rv-asking' );
    this.setRound( null );
    let plan = null;
    try { plan = this.runner.plan(); } catch ( e ) { plan = null; }
    const keepScroll = this.body.querySelector( '.dash' ) ? this.body.scrollTop : 0;
    const zone = this.runner.zone, today = this.runner.today();
    const stats = this.stats = makeStats( this.engine, this.store, zone );
    let ov = null;
    try { ov = overview( stats, today, zone, this.store.all ? this.store.all() : [] ); } catch ( e ) { ov = null; }
    const nameOfItem = ( id ) => nameOf( this.engine.names( id ) ) || id;
    const focus = this.scopeFocus();
    const only = focus ? new Set( this.engine.partItems( focus ) ) : null;
    const wrong = wrongItems( stats, only ), weak = weakItems( stats, only );
    const scopeName = focus ? this.focusLabel( focus ) : this.sectionName();

    const dash = el( 'div', 'dash' );
    const nav = dashNav( [ [ 'dash-today', 'dash_sec_today' ], [ 'dash-practice', 'dash_sec_practice' ], [ 'dash-exam', 'dash_sec_exam' ], [ 'dash-progress', 'dash_sec_progress' ] ], this.body );

    // ---- today: the tiles, the daily review, the weak spots
    const st = section( 'dash-today' );
    st.classList.add( 'rv-start' );
    if ( ov ) st.append( tiles( ov ) );
    const daily = el( 'div', 'dash-card dash-daily' );
    // one framed block that starts a review: what it holds in plain words, and one big button
    // (his words, 2026-12-16: "0 to review, 10 new" meant nothing, and the switches around Start
    // read as the way to start). The switches live in the Practice section's folded filters.
    daily.append( el( 'h3', 'dash-h', t( 'dash_daily' ) ) );
    const due = plan ? plan.remaining : 0, fresh = plan ? plan.fresh.length : 0;
    const total = plan ? plan.list.length : 0;
    // (a finished day: one line says so and names the next review's date; the button under it offers more)
    const finished = !! plan && ! total;
    daily.append( el( 'p', 'rv-today' + ( finished ? ' rv-done' : '' ), total ? fill( t( due && fresh ? 'dash_daily_both' : due ? 'dash_daily_due' : 'dash_daily_new' ), { due, new: fresh } ) : finished ? doneLine( plan ) : t( 'dash_daily_none' ) ) );
    if ( plan && plan.paused ) daily.append( el( 'p', 'rv-note', t( 'review_only_today' ) ) );
    const start = btn( total ? fill( t( 'dash_start_n' ), { n: total } ) : fill( t( 'dash_start_more' ), { n: QUICK_N } ), 'rv-primary', () => ( total ? this.begin() : this.beginQuiz( 'quick' ) ) );
    start.id = 'review-start';
    start.disabled = ! plan || ( ! total && ! ( this.engine && this.engine.q.size ) );
    daily.append( start );
    st.append( daily );
    if ( weak.length ) {
      const w = el( 'div', 'dash-card' );
      w.append( el( 'h3', 'dash-h', fill( t( 'dash_weak_title' ), { n: weak.length } ) ) );
      w.append( itemList( weak, { nameOf: nameOfItem, statOf: stats.statOf, onShow: ( id ) => this.showItem( id ), max: 3, id: 'dash-weak-list' } ) );
      st.append( w );
    }
    dash.append( st );

    // ---- practice: the scope (all regions, this region, her own pick), the tools, the filters
    const sp = section( 'dash-practice', 'dash_sec_practice' );
    sp.classList.add( 'rv-part' );
    const scope = this.saved.scope;
    sp.append( seg( t( 'dash_scope' ), [ [ 'all', 'dash_scope_every' ], [ 'section', 'dash_scope_here' ], [ 'custom', 'dash_scope_custom' ] ], scope, ( v ) => { this.saved.scope = v; this.writeSettings(); this.renderStart(); }, 'scope' ) );
    const tools = el( 'div', 'dash-tools' );
    if ( scope === 'all' ) {
      sp.append( el( 'p', 'rv-note dash-scope-note', t( 'dash_scope_every_note' ) ), this.regionList() );
      const k = practiceRegions().filter( ( r ) => r.review ).length;
      tools.append( tool( { id: 'tour-start', icon: 'test', title: t( 'dash_tour' ), line: fill( t( 'dash_tour_line' ), { n: k * TOUR_PER, k } ), disabled: ! k, onRun: () => this.startTour() } ) );
    } else {
      const custom = scope === 'custom';
      // the words for what the Custom list holds: bones; bones and teeth; or parts (a cartilage of the
      // larynx or of a rib is listed with the bones and is not one; teeth are never called bones)
      const listed = [ ...new Set( this.engine.studyParts().filter( ( x ) => x.kind === 'bone' ).map( ( x ) => this.engine.kind( x.id ) ) ) ];
      const words = listed.every( ( k ) => k === 'bone' ) ? '' : listed.every( ( k ) => k === 'bone' || k === 'tooth' ) ? '_teeth' : '_parts';
      if ( custom ) sp.append( el( 'p', 'rv-note dash-scope-note', t( 'dash_scope_custom_note' + words ) ), this.customPicker() );
      else sp.append( el( 'p', 'rv-note dash-scope-note', fill( t( 'dash_scope_here_note' ), { name: this.sectionName() } ) ) );
      if ( focus ) {
        const line = el( 'p', 'rv-today rv-part-counts', fill( t( 'part_counts' ), this.partCounts( focus ) ) );
        line.id = 'part-counts';
        sp.append( line );
      }
      const none = custom && ! focus;
      const pickFirst = t( 'dash_pick_first' + words );
      if ( custom ) tools.append( tool( { id: 'part-study', icon: 'study', title: t( 'part_study' ), line: focus ? scopeName : pickFirst, disabled: ! focus, onRun: () => this.beginStudy( focus ) } ) );
      tools.append(
        tool( { id: 'dash-quick', icon: 'quick', title: t( 'dash_quick' ), line: none ? pickFirst : fill( t( 'dash_quick_line' ), { n: QUICK_N, scope: scopeName } ), disabled: none, onRun: () => this.beginQuiz( 'quick' ) } ),
        tool( { id: 'dash-retry', icon: 'retry', title: t( 'dash_retry' ), line: none ? pickFirst : wrong.length ? t( 'dash_retry_line' ) : t( 'dash_retry_none' ), count: none ? null : wrong.length, disabled: none || ! wrong.length, onRun: () => this.beginQuiz( 'retry' ) } ),
        tool( { id: 'dash-weak', icon: 'weak', title: t( 'dash_weak' ), line: none ? pickFirst : weak.length ? t( 'dash_weak_line' ) : t( 'dash_weak_none' ), count: none ? null : weak.length, disabled: none || ! weak.length, onRun: () => this.beginQuiz( 'weak' ) } ),
      );
      if ( custom ) tools.append( tool( { id: 'part-test', icon: 'test', title: t( 'part_test' ), line: focus ? fill( t( 'dash_test_line' ), { scope: scopeName } ) : pickFirst, disabled: ! focus, onRun: () => this.beginExam( this.saved.examCount, focus ) } ) );
    }
    sp.append( tools );
    // the filters: what is asked
    const filters = el( 'details', 'dash-filters' );
    filters.id = 'dash-filters';
    if ( this.filtersOpen ) filters.open = true;
    filters.addEventListener( 'toggle', () => { this.filtersOpen = filters.open; } );
    const sum = el( 'summary', 'dash-h' );
    sum.append( t( 'dash_filters' ), el( 'span', 'dash-sum-line', this.filterLine() ) );
    filters.append( sum );
    filters.append( seg( t( 'dash_depth' ), [ [ 'names', 'mode_names' ], [ 'detail', 'mode_detail' ] ], this.runner.mode, ( m ) => { this.runner.setMode( m ); this.saved.mode = m; this.writeSettings(); this.renderStart(); }, 'mode' ) );
    filters.append( seg( t( 'review_landmarks' ), [ [ 'core', 'depth_core' ], [ 'all', 'depth_all' ] ], this.landmarks(), ( d ) => { if ( d === this.landmarks() ) return; this.saved.landmarks = d; this.writeSettings(); this.useStore( this.store ); this.renderStart(); }, 'landmarks' ) );
    const tn = btn( t( 'dash_type_toggle' ), 'rv-toggle', () => { this.saved.typeName = ! this.saved.typeName; this.runner.setTypeName( this.saved.typeName ); this.writeSettings(); this.renderStart(); } );
    tn.id = 'review-type-name';
    tn.setAttribute( 'aria-pressed', String( !! this.saved.typeName ) );
    filters.append( tn );
    filters.append( el( 'p', 'rv-label', t( 'dash_kinds' ) ), kindChips( this.saved.kinds, ( k ) => { this.saved.kinds = k; this.writeSettings(); this.renderStart(); } ) );
    filters.append( el( 'p', 'rv-note dash-fnote', t( 'dash_filters_note' ) ) );
    sp.append( filters );
    dash.append( sp );

    const below = () => {
      // ---- the mock exam (the whole course), timed or not
      const se = section( 'dash-exam' );
      const exam = examBlock( {
        count: this.saved.examCount,
        onCount: ( c ) => { this.saved.examCount = c; this.writeSettings(); this.renderStart(); },
        onStart: () => this.beginExam(),
        disabled: ! this.engine || ! this.engine.q.size,
      } );
      exam.querySelector( '.rv-exam-start' ).before( seg( null, [ [ true, 'dash_timed' ], [ false, 'dash_untimed' ] ], this.saved.timed, ( v ) => { this.saved.timed = v; this.writeSettings(); this.renderStart(); }, 'timed' ) );
      se.append( exam );

      // ---- progress: regions, bones, landmarks; the last 14 days; her last tests
      const pr = section( 'dash-progress', 'dash_sec_progress' );
      pr.append( legend() );
      pr.append( treeView( progressTree( this.engine, stats ), {
        labelOf: ( r ) => this.regionLabel( r.id ), nameOf: ( id ) => cap( nameOfItem( id ) ), layerOf: ( l ) => this.layerLabel( l ), statOf: stats.statOf,
        onStudy: ( f ) => this.beginStudy( f ), onShow: ( id ) => this.showItem( id ),
      } ) );
      pr.append( el( 'h3', 'dash-h', t( 'dash_activity' ) ), activityBars( activity( stats, today, zone ) ) );
      const hist = readHistory( HISTORY_KEY( this.section ) );
      pr.append( el( 'h3', 'dash-h', t( 'dash_history' ) ) );
      if ( hist.length ) pr.append( historyList( hist, { onOpen: ( i ) => this.openHistory( i ) } ) );
      else pr.append( el( 'p', 'rv-note', t( 'dash_history_none' ) ) );
      dash.append( se, pr );
    };

    const late = soon && ! keepScroll;
    if ( ! late ) below();
    swap( this.body, nav, dash );
    this.body.onscroll = nav.spy;
    if ( keepScroll ) this.body.scrollTop = keepScroll;
    if ( late ) nav.firstElementChild.setAttribute( 'aria-current', 'true' ); else nav.spy();
    this.syncStorageLine();
    if ( late ) afterPaint( () => { if ( dash.isConnected ) { below(); nav.spy(); } } );
  }
  focusLabel( f ) {
    const s = String( f || '' );
    if ( s.startsWith( 'set:' ) ) {
      const list = s.slice( 4 ).split( ',' ).filter( Boolean );
      return list.length === 1 ? this.focusLabel( list[ 0 ] ) : fill( t( 'dash_custom_n' ), { n: list.length } );
    }
    const m = /^(region|bone):(.+)$/.exec( s );
    if ( ! m ) return '';
    return m[ 1 ] === 'region' ? this.regionLabel( m[ 2 ] ) : cap( nameOf( this.engine.names( m[ 2 ] ) ) );
  }
  // The name over a round's questions: a test's label, the region or group studied, else the daily review. A part whose
  // own name is asked for in the round ("Which muscle is highlighted?") is not named there: what the round is stands in
  // its place ("Study this part"), and the name comes back at the round's end.
  askTitle( exam, focus ) {
    const label = exam ? exam.label : focus ? this.focusLabel( focus ) : t( 'dash_daily' );
    const asked = focus && this.engine.partItems( focus ).some( ( id ) => cap( nameOf( this.engine.names( id ) ) ) === label );
    return asked ? t( exam ? 'part_test' : 'part_study' ) : label;
  }
  // Custom: every group of the region with its bones, each one a box to tick (a group ticked holds its bones)
  customPicker() {
    const picked = new Set( this.customList() );
    const box = el( 'div', 'rv-pick' );
    box.id = 'part-pick';
    box.dataset.value = this.saved.focus || '';
    Object.defineProperty( box, 'value', { get: () => this.saved.focus || '' } ); // (as the old list's value: the self-test reads it)
    box.setAttribute( 'role', 'group' );
    box.setAttribute( 'aria-label', t( 'part_pick' ) );
    this.openGroups = this.openGroups || new Set();
    const tree = progressTree( this.engine, this.stats || makeStats( this.engine, this.store, this.runner.zone ) );
    const toggle = ( f, on, members = [] ) => {
      let list = this.customList().filter( ( x ) => x !== f );
      if ( on ) { const drop = new Set( members ); list = list.filter( ( x ) => ! drop.has( x ) ); list.push( f ); }
      this.setCustom( list );
      this.renderStart();
    };
    const row = ( f, name, on, cls, onChange, locked = false ) => {
      const lab = el( 'label', cls );
      const cb = document.createElement( 'input' );
      cb.type = 'checkbox';
      cb.checked = on;
      cb.disabled = locked;
      cb.dataset.focus = f;
      cb.addEventListener( 'change', () => onChange( cb.checked ) );
      lab.append( cb, el( 'span', 'rv-pick-name', name ) );
      return lab;
    };
    for ( const r of tree ) {
      const bones = r.bones.filter( ( b ) => this.focusLabel( b.focus ) );
      const g = el( 'div', 'rv-pick-group' );
      g.dataset.region = r.id;
      const whole = picked.has( r.focus );
      const head = el( 'div', 'rv-pick-head' );
      head.append( row( r.focus, this.regionLabel( r.id ), whole, 'rv-pick-row', ( on ) => toggle( r.focus, on, bones.map( ( b ) => b.focus ) ) ) );
      const some = bones.filter( ( b ) => picked.has( b.focus ) ).length;
      const open = this.openGroups.has( r.id ) || ( some > 0 && ! whole );
      if ( bones.length ) {
        const more = btn( fill( t( some && ! whole ? 'dash_pick_some' : 'dash_pick_bones' ), { n: bones.length, k: some } ), 'rv-pick-more', () => { if ( open ) this.openGroups.delete( r.id ); else this.openGroups.add( r.id ); this.renderStart(); } );
        more.setAttribute( 'aria-expanded', String( open ) );
        head.append( more );
      }
      g.append( head );
      if ( open && bones.length ) {
        const items = el( 'div', 'rv-pick-items' );
        for ( const b of underLayers( bones, ( l ) => this.layerLabel( l ) ) ) {
          if ( b.head ) items.append( el( 'h4', 'rv-layer', b.head ) );
          items.append( row( b.focus, this.focusLabel( b.focus ), whole || picked.has( b.focus ), 'rv-pick-row', ( on ) => toggle( b.focus, on ), whole ) );
        }
        g.append( items );
      }
      box.append( g );
    }
    if ( picked.size ) {
      const clear = btn( t( 'dash_custom_clear' ), 'rv-btn rv-pick-clear', () => { this.setCustom( [] ); this.renderStart(); } );
      clear.id = 'part-pick-clear';
      box.append( clear );
    }
    return box;
  }
  // All regions: every region of the region picker with its groups; a region with questions opens
  // on its own Practice ("This region")
  regionList() {
    const ul = el( 'ul', 'rv-regions' );
    ul.id = 'scope-regions';
    const here = new Set( [ this.section.id, ...( this.section.members || [] ).map( ( m ) => m.id ) ] );
    for ( const r of practiceRegions() ) {
      const li = el( 'li', 'rv-region' + ( r.review ? '' : ' off' ) );
      li.dataset.region = r.id;
      const name = el( 'span', 'rv-region-name', cap( nameOf( r.label ) ) );
      if ( here.has( r.id ) ) name.append( el( 'span', 'rv-region-here', t( 'dash_region_here' ) ) );
      const groups = el( 'span', 'rv-region-groups', '' );
      groupNamesOf( r.id ).then( ( labels ) => {
        const names = labels.map( ( l ) => cap( nameOf( l ) ) );
        // one group named as the region itself (the pelvis) says nothing more
        groups.textContent = names.length === 1 && names[ 0 ] === cap( nameOf( r.label ) ) ? '' : names.join( ' · ' );
        groups.hidden = ! groups.textContent;
      } );
      const words = el( 'span', 'rv-region-words' );
      words.append( name, groups );
      if ( ! r.review ) words.append( el( 'span', 'rv-region-none', t( 'dash_no_questions' ) ) );
      if ( r.review ) {
        const b = btn( '', 'rv-region-go', () => this.goPractice( r.id ) );
        b.append( words, el( 'span', 'rv-region-cta', t( 'dash_region_go' ) ) );
        li.append( b );
      } else li.append( words );
      ul.append( li );
    }
    return ul;
  }
  // a region's own Practice: here at once, else its page is opened with the review open on it
  goPractice( id ) {
    if ( id === this.section.id || ( this.section.members || [] ).some( ( m ) => m.id === id ) ) {
      this.saved.scope = 'section';
      this.writeSettings();
      this.renderStart();
      document.getElementById( 'dash-practice' )?.scrollIntoView( { block: 'start' } );
      return;
    }
    this.goRegion( id, {} );
  }
  goRegion( id, extra ) {
    const entry = SECTIONS.find( ( e ) => e.id === id );
    if ( ! entry || ! this.app.switchSection ) return;
    writeSession( NEXT_KEY, { section: id, ...extra } );
    this.app.switchSection( entry );
  }
  // a page opened from another region's review: the review open on its Practice, or the tour's next step
  resume() {
    const next = readSession( NEXT_KEY );
    if ( ! next || next.section !== this.section.id || ! this.runner ) return;
    writeSession( NEXT_KEY, null );
    if ( next.tour ) {
      const tour = readSession( TOUR_KEY );
      if ( ! tour || tour.ids[ tour.at ] !== this.section.id ) return;
      if ( ! this.open ) this.openPanel();
      this.tourStep( tour );
      return;
    }
    this.saved.scope = 'section';
    this.writeSettings();
    if ( ! this.open ) this.openPanel();
    document.getElementById( 'dash-practice' )?.scrollIntoView( { block: 'start' } );
  }
  startTour() {
    const ids = practiceRegions().filter( ( r ) => r.review ).map( ( r ) => r.id );
    const at = ids.indexOf( this.section.id );
    if ( at > 0 ) ids.unshift( ids.splice( at, 1 )[ 0 ] );
    if ( ! ids.length ) return;
    const tour = { v: 1, ids, at: 0, per: TOUR_PER, done: [] };
    writeSession( TOUR_KEY, tour );
    if ( ids[ 0 ] === this.section.id ) this.tourStep( tour );
    else this.goRegion( ids[ 0 ], { tour: true } );
  }
  tourStep( tour ) {
    this.beginExam( tour.per, null, { kind: 'tour', timed: false, label: fill( t( 'dash_tour_label' ), { name: this.sectionName(), i: tour.at + 1, k: tour.ids.length } ) } );
  }
  regionName( id ) {
    const r = ( REGISTRY.regions || [] ).find( ( x ) => x.id === id );
    return r ? cap( nameOf( r.label ) ) : '';
  }
  // the tour's block on a result page: the next region, or every region's score at the end
  tourBlock( tour ) {
    const box = el( 'div', 'dash-card rv-tour' );
    box.id = 'tour-step';
    if ( tour.at < tour.ids.length ) {
      box.append( el( 'p', 'rv-today', fill( t( 'dash_tour_step' ), { i: tour.at, k: tour.ids.length } ) ) );
      const id = tour.ids[ tour.at ];
      const b = btn( fill( t( 'dash_tour_next' ), { name: this.regionName( id ) } ), 'rv-primary', () => this.goRegion( id, { tour: true } ) );
      b.id = 'tour-next';
      box.append( b );
      return box;
    }
    box.append( el( 'h3', 'dash-h', t( 'dash_tour_done' ) ) );
    const ul = el( 'ul', 'rv-tour-list' );
    let right = 0, n = 0;
    for ( const d of tour.done ) {
      right += d.right; n += d.n;
      ul.append( el( 'li', null, this.regionName( d.id ) + ': ' + fill( t( 'exam_score' ), { right: d.right, n: d.n } ) ) );
    }
    box.append( ul, el( 'p', 'rv-today', fill( t( 'dash_tour_total' ), { right, n } ) ) );
    return box;
  }
  // the filters in one line (shown while they are folded)
  filterLine() {
    const k = this.saved.kinds.length === DASH_KINDS.length ? t( 'dash_kinds_all' ) : this.saved.kinds.map( ( x ) => t( 'kind_' + x ) ).join( ', ' );
    return t( this.runner.mode === 'detail' ? 'mode_detail' : 'mode_names' ) + ' · ' + t( this.landmarks() === 'all' ? 'depth_all' : 'depth_core' ) + ' · ' + k;
  }
  // a quiz from the tools: quick (10 of the scope), retry (the scope's items last answered wrong),
  // weak (the scope's weak spots); untimed, one question an item where it can
  beginQuiz( kind, items = null ) {
    const stats = this.stats || makeStats( this.engine, this.store, this.runner.zone );
    const focus = this.scopeFocus();
    const only = focus ? new Set( this.engine.partItems( focus ) ) : null;
    let ids = items;
    if ( ! ids && kind === 'retry' ) ids = wrongItems( stats, only );
    if ( ! ids && kind === 'weak' ) ids = weakItems( stats, only ).slice( 0, 20 );
    const set = ids ? new Set( ids ) : only;
    const n = ids ? Math.min( 20, ids.length ) : QUICK_N;
    this.beginExam( n, null, { only: set, kind, timed: false, label: t( 'dash_test_' + kind ) } );
  }

  // the line under the picked part: its items, how many are due, how many never studied
  partCounts( focus ) {
    const ids = this.engine.partItems( focus );
    let due = 0, fresh = 0;
    try {
      const today = this.runner.today(), evOf = this.store.eventsOf();
      for ( const id of ids ) { const s = schedule( evOf( id ), this.runner.zone ); if ( ! s.s ) fresh ++; else if ( s.due <= today ) due ++; }
    } catch ( e ) { /* counts are a help only */ }
    return { n: ids.length, due, fresh };
  }
  // "Study this part": one round of the part's items (Runner.study), scored like the daily review
  beginStudy( focus ) {
    if ( ! focus || ! this.engine.partItems( focus ).length ) return;
    this.result = null;
    this.live = { right: 0, n: 0, seen: new Set() };
    this.seq = this.runner.study( focus );
    this.showCurrent();
  }

  // ---- the mock exam and the quizzes (exam.js) ----
  // focus: a test on one part only (null: the whole course). o: { only: a Set of items, kind
  // ('exam', 'part', 'quick', 'retry', 'weak'), timed, label }
  beginExam( n = this.saved.examCount, focus = null, o = {} ) {
    const only = o.only || ( focus ? new Set( this.engine.partItems( focus ) ) : null );
    const steps = pickExam( this.engine, n, Math.random, only, this.saved.kinds );
    if ( ! steps.length ) return;
    this.stopExam();
    this.examFocus = focus;
    this.seq = new Sequence( this.runner, 'exam', steps, {} );
    this.live = { right: 0, n: 0, seen: new Set() };
    const timed = o.timed !== undefined ? !! o.timed : this.saved.timed !== false;
    const kind = o.kind || ( focus ? 'part' : 'exam' );
    const label = o.label || ( focus ? this.focusLabel( focus ) : t( 'exam_title' ) );
    this.exam = { started: Date.now(), limit: timed ? steps.length * SECONDS_PER_QUESTION * 1000 : null, ends: timed ? Date.now() + steps.length * SECONDS_PER_QUESTION * 1000 : null, rows: [], timer: 0, kind, label, only, n, focus, again: [ n, focus, o ] };
    if ( timed ) this.exam.timer = setInterval( () => this.tickExam(), 1000 );
    this.showCurrent();
  }
  showResult( soon = byHand() ) {
    const r = this.result, model = this.wholeSteps();
    document.body.classList.remove( 'rv-asking' );
    this.unclaim();
    if ( ! soon ) model.next();
    this.setRound( { title: r.label }, 'result' );
    this.onModel( soon, model );
    swap( this.body, examResult( {
      engine: this.engine, rows: r.rows, timeUp: r.timeUp, took: r.took, limit: r.limit, over: r.over,
      onAgain: () => { this.result = null; const [ n, f, o ] = r.again || [ this.saved.examCount, this.examFocus || null, {} ]; this.beginExam( n, f, o ); },
      onBack: () => this.backToDash(),
      onDash: () => this.backToDash(),
      onReview: () => this.openReview( r.rows.map( ( x ) => ( { view: x.view, verdict: x.verdict, resp: x.resp || null, ok: !! ( x.verdict && x.verdict.ok ) } ) ), r.label, () => this.showResult() ),
      onRetry: () => {
        const ids = [ ...new Set( r.rows.filter( ( x ) => ! x.verdict || ! x.verdict.ok ).map( ( x ) => x.view.item ) ) ];
        this.result = null;
        this.beginQuiz( 'retry', ids );
      },
    } ) );
    if ( r.tour ) {
      const at = document.getElementById( 'exam-took' ) || document.getElementById( 'exam-score' );
      at?.after( this.tourBlock( r.tour ) );
    }
  }
  tickExam() {
    const x = this.exam;
    if ( ! x || x.ends == null ) return;
    const left = x.ends - Date.now();
    const c = document.getElementById( 'exam-clock' );
    // past the time she may go on (his word, 2026-12-16): the clock counts the time over, a notice
    // says the time is up, and the answers given after it are marked in the result
    if ( c ) c.textContent = left > 0 ? fill( t( 'exam_left' ), { time: clock( left ) } ) : fill( t( 'exam_over' ), { time: clock( - left ) } );
    if ( c ) c.classList.toggle( 'over', left <= 0 );
    if ( left <= 0 && ! x.over ) { x.over = true; this.showOverNotice(); }
    if ( this.cardIsFront ) this.syncBackPill();
  }
  // the "time is up" notice above the question (once; it stays while she goes on)
  showOverNotice() {
    if ( ! this.exam || ! this.exam.over || ! this.seq || document.getElementById( 'exam-over' ) ) return;
    const p = el( 'p', 'rv-over' );
    p.id = 'exam-over';
    p.setAttribute( 'role', 'alert' );
    p.textContent = t( 'exam_over_note' );
    this.body.prepend( p );
  }
  stopExam() {
    if ( this.exam ) clearInterval( this.exam.timer );
    this.exam = null;
  }
  // the end: every question asked so far, answered or not, then the ones never reached
  finishExam( timeUp ) {
    const x = this.exam, seq = this.seq;
    if ( ! x || ! seq ) return;
    const rows = x.rows.slice();
    const seen = new Set( rows.map( ( r ) => r.index ) );
    const cur = seq.current();
    if ( cur && ! seen.has( cur.index ) ) { rows.push( { index: cur.index, view: cur, verdict: null } ); seen.add( cur.index ); }
    for ( let i = 0; i < seq.steps.length; i ++ ) {
      if ( seen.has( i ) ) continue;
      const st = seq.steps[ i ];
      rows.push( { index: i, view: this.engine.view( st.q, { typeName: this.runner.typeName, day: this.runner.today() } ), verdict: null } );
    }
    rows.sort( ( a, b ) => a.index - b.index );
    this.stopExam();
    this.seq = null;
    // her time is kept, also past the limit (his word, 2026-12-16)
    const now = Date.now(), took = Math.max( 0, now - x.started );
    // the time past the limit: from the moment the limit fell (ends), not from took - limit
    const over = x.ends != null && now > x.ends ? now - x.ends : 0;
    this.result = { rows, timeUp: timeUp || !! x.over, label: x.label, again: x.again, took, limit: x.limit, over };
    if ( x.kind === 'tour' ) {
      const tour = readSession( TOUR_KEY );
      if ( tour && tour.ids[ tour.at ] === this.section.id ) {
        tour.done.push( { id: this.section.id, right: rows.filter( ( r ) => r.verdict && r.verdict.ok ).length, n: rows.length } );
        tour.at ++;
        writeSession( TOUR_KEY, tour.at < tour.ids.length ? tour : null );
        this.result.tour = tour;
      }
    }
    // kept for answer review later (her last tests, on the dashboard)
    try { addHistory( HISTORY_KEY( this.section ), packTest( { kind: x.kind, label: x.label, rows, timeUp: this.result.timeUp, took, limit: x.limit, over } ) ); } catch ( e ) { /* a help only */ }
    this.showResult();
    this.body.scrollTop = 0;
    this.syncStorageLine();
    this.refreshDot();
  }

  // ---- answer review: one question at a time, her answer and the right one, the model beside ----
  // dash: also offer "Back to the dashboard" (a review opened from a result; one opened from her list
  // of tests goes back to the dashboard with its own Back already)
  openReview( rows, title, back, dash = true ) {
    this.areview = { rows, i: 0, filter: rows.some( ( r ) => ! r.ok ) ? 'wrong' : 'all', title, back, dash };
    const first = rows.findIndex( ( r ) => this.areview.filter === 'all' || ! r.ok );
    this.areview.i = Math.max( 0, first );
    this.drawReview();
  }
  drawReview() {
    const a = this.areview;
    if ( ! a ) return;
    document.body.classList.add( 'rv-asking' );
    const node = answerReview( {
      engine: this.engine, rows: a.rows, i: a.i, filter: a.filter,
      onGo: ( k ) => { if ( k == null ) return; a.i = k; this.drawReview(); },
      onFilter: ( f ) => { a.filter = f; const k = a.rows.findIndex( ( r ) => f === 'all' || ! r.ok ); a.i = Math.max( 0, k ); this.drawReview(); },
      onDash: a.dash ? () => this.backToDash() : null,
    } );
    a.leave ||= () => { this.areview = null; ( a.back || ( () => this.renderStart() ) )(); };
    const at = node.shownIndex;
    this.setRound( { title: a.title || t( 'dash_review_answers' ), back: a.leave, ...( at == null ? {} : { at: at + 1, of: a.rows.length, count: fill( t( 'dash_q_of' ), { i: at + 1, n: a.rows.length } ) } ) }, 'answers' );
    swap( this.body, node );
    this.body.scrollTop = 0;
    this.showOnModel( a.rows[ at ]?.view, true );
    this.syncStorageLine();
  }
  // a test from her list: its rows drawn again from the questions (a question gone since is left out; what a
  // question asked about, or she answered, under an id of before is shown as what it is now)
  openHistory( i ) {
    const x = readHistory( HISTORY_KEY( this.section ) )[ i ];
    if ( ! x ) return;
    const now = ( r ) => ( r ? { ...r, ...( r.pick !== undefined && { pick: nowId( r.pick ) } ), ...( Array.isArray( r.picks ) && { picks: r.picks.map( nowId ) } ), ...( r.touched && { touched: nowId( r.touched ) } ) } : null );
    const day = this.runner.today();
    const rows = [];
    for ( const r of x.rows ) {
      const q = r && this.engine.question( nowId( r.q ) );
      const view = q && this.engine.view( q, { typeName: this.saved.typeName, day } );
      if ( view ) rows.push( { view, verdict: null, resp: now( r.resp ), ok: r.ok === true } );
    }
    if ( ! rows.length ) return;
    this.openReview( rows, x.label || t( 'dash_test_' + x.kind ), () => this.renderStart(), false );
  }
  // the model during answer review (a round: it has a part that the others may spread from) and from the dashboard's lists:
  // the item shown, painted, framed. No view: nothing is asked about
  showOnModel( view, round = false, soon = byHand() ) {
    const again = !! view && this.shownView === view; // drawn again (another language): the view stays as she has it
    this.unclaim();
    this.onModel( soon, this.showSteps( view, again, round ) );
  }
  * showSteps( view, again, round ) {
    this.unshow( true );
    const m = view && view.mark;
    const parts = ( ( m && m.parts ) || [] ).map( ( p ) => this.modelPart( p ) ).filter( Boolean );
    if ( parts.length ) {
      yield FRESH;
      this.model.showParts( parts );
      const fresh = this.viewer.selected !== parts[ 0 ];
      if ( fresh ) { yield FRESH; this.host.selectPart( parts[ 0 ] ); }
      yield FRESH;
      if ( m.type !== 'landmark' ) {
        this.model.paintAsked( parts, ASKED_COLOUR );
        if ( fresh || ! again ) yield* this.model.frameSteps( parts, { closer: true } );
      } else if ( this.paint( view, { fly: false } ) ) {
        yield* this.aloneSteps( view );
        yield FRESH;
        this.turnTo( view, fresh, () => this.shownView === view );
      }
      this.shownView = view;
    }
    this.paintedOver();
    if ( round ) this.setCentre( view ? this.viewer.selected : null );
  }
  // an item of the dashboard's lists on the model (in the panel's free 2/3)
  showItem( id ) {
    const it = this.engine.items.get( id );
    if ( ! it ) return;
    const group = this.engine.groups && this.engine.groups[ id ];
    const type = it.type === 'metatarsal' ? 'bone' : it.type;
    const parts = it.type === 'group' && group && Array.isArray( group.parts ) ? group.parts.slice() : [ it.type === 'landmark' ? it.part : id ];
    this.showOnModel( { item: id, mark: { type, id, part: it.part || id, parts } } );
  }

  begin() {
    this.result = null;
    this.live = { right: 0, n: 0, seen: new Set() };
    this.seq = this.runner.review();
    this.showCurrent();
  }

  // soon: the question is on the screen first; what it shows on the model is worked out after that, a little at a time (a
  // tap on "Next" held the page for up to 170 ms, half of it the search for a side from which the place can be seen)
  showCurrent( soon = byHand() ) {
    const seq = this.seq;
    const view = seq && seq.current();
    const exam = this.exam && seq && seq.src === 'exam' ? this.exam : null;
    if ( ! view ) { if ( exam ) this.finishExam( false ); else this.end( soon ); return; }
    const node = questionView( view, {
      engine: this.engine,
      titleOf: ( v ) => this.content.cards.get( v.item )?.names || null,
      lock: view.kind === 'point_it' ? '' : t( 'exam_no_card' ),
      exam: !! exam,
      answer: ( resp ) => {
        const v = this.answer( seq, resp );
        // the live score: each question counted once, at its first answer
        const live = this.live;
        if ( live && v.valid && ! live.seen.has( view.index ) ) {
          live.seen.add( view.index ); live.n ++; if ( v.ok ) live.right ++;
          this.syncLive();
        }
        if ( exam && v.valid && ! exam.rows.some( ( r ) => r.index === view.index ) ) exam.rows.push( { index: view.index, view, verdict: v, resp, late: !! exam.over } );
        return v;
      },
      onNext: () => {
        if ( exam && ! exam.rows.some( ( r ) => r.index === view.index ) ) exam.rows.push( { index: view.index, view, verdict: null } );
        seq.next(); this.showCurrent();
      },
      onRight: () => this.showRight( view ),
    } );
    const model = this.askSteps( view );
    this.unclaim();
    if ( ! soon ) model.next();
    document.body.classList.add( 'rv-asking' );
    this.setRound( { title: this.askTitle( exam, exam ? exam.focus : seq.src === 'study' ? seq.focus : null ), exam,
      at: view.index + 1, of: view.total, count: fill( t( 'dash_q_of' ), { i: view.index + 1, n: view.total } ) }, view.kind === 'choose_all' ? 'ask-many' : 'ask' );
    swap( this.body, node );
    if ( exam ) { this.tickExam(); this.showOverNotice(); }
    this.body.scrollTop = 0;
    this.onModel( soon, model, () => this.seq === seq && seq.current() === view );
    this.waitTap( node );
    this.syncStorageLine();
  }
  // From one question to the next on the model. (Between the two the old paint is not rebuilt away first, a whole bone's
  // regions, the most costly step on an old iPad: the next question paints over it, or it is cleared after)
  * askSteps( view ) {
    this.unshow( true );
    this.setCentre( null );
    yield FRESH;
    yield* this.markSteps( view );
    yield FRESH;
    this.syncApart();
    this.paintedOver();
  }
  paintedOver() {
    if ( this.stalePaint && ! this.painted ) this.clearPaint();
    this.stalePaint = false;
  }
  // What a page of the panel shows on the model: at once, or (soon) after the page itself is on the screen, a little at a
  // time. Until all is there the model's own picture stands still. She has left the page before that (unclaim), or `still`
  // says so: the rest is called off; the next page takes from the model whatever is on it.
  onModel( soon, steps, still = () => true ) {
    this.marking = null;
    if ( ! soon ) { allNow( steps ); return; }
    const mine = this.marking = {}, waits = () => this.marking === mine && this.open && still();
    afterPaint( () => {
      if ( ! waits() ) return;
      const end = this.viewer.holdPicture();
      this.viewer.inSteps( steps, waits ).then( ( done ) => { if ( done && this.marking === mine ) this.marking = null; } ).finally( end );
    } );
  }
  // The last page of a round: no question left on the model
  * wholeSteps() {
    this.unshow();
    this.setCentre( null );
    yield FRESH;
    this.wholeRegion();
  }

  end( soon = byHand() ) {
    document.body.classList.remove( 'rv-asking' );
    const study = this.seq && this.seq.src === 'study' ? this.seq : null, model = this.wholeSteps();
    this.seq = null;
    this.unclaim();
    if ( ! soon ) model.next();
    this.setRound( { title: study ? this.focusLabel( study.focus ) : t( 'dash_daily' ) }, 'end' );
    this.onModel( soon, model );
    if ( study ) {
      // the end of one part: its score, then study it again or go back
      const box = el( 'div', 'rv-end' );
      box.append( el( 'p', 'rv-score', fill( t( 'q_live' ), { right: this.live ? this.live.right : 0, n: this.live ? this.live.n : 0 } ) ) );
      box.append( el( 'p', 'rv-done', t( 'part_done' ) ) );
      const row = el( 'div', 'rv-row' );
      const again = btn( t( 'part_again' ), 'rv-btn', () => this.beginStudy( study.focus ) );
      again.id = 'part-again';
      row.append( again );
      box.append( ...[ this.homeward(), row, dashBack( () => this.backToDash() ) ].filter( Boolean ) );
      swap( this.body, box );
      this.syncStorageLine();
      this.refreshDot();
      return;
    }
    let plan = null;
    try { plan = this.runner.plan(); } catch ( e ) { plan = null; }
    const box = el( 'div', 'rv-end' );
    // the day's score first, then when she is next due
    if ( this.live && this.live.n ) box.append( el( 'p', 'rv-score', fill( t( 'q_live' ), { right: this.live.right, n: this.live.n } ) ) );
    box.append( el( 'p', 'rv-done', doneLine( plan ) ) );
    box.append( ...[ this.homeward(), dashBack( () => this.backToDash() ) ].filter( Boolean ) );
    swap( this.body, box );
    this.syncStorageLine();
    this.refreshDot();
  }

  // a real answer is written; persistence is asked for once, after her first answer
  answer( seq, resp ) {
    const v = seq.answer( resp );
    if ( v.valid && v.write ) {
      if ( ! this.persistAsked ) {
        this.persistAsked = true;
        // a browser may hold persist() open on a prompt; the store waits for it inside its write
        // queue, so the review gives it 1.5 s and then answers "no" for it
        const storage = navigator.storage;
        const timed = storage && typeof storage.persist === 'function' ? {
          persist: () => Promise.race( [ storage.persist(), new Promise( ( r ) => setTimeout( () => r( false ), 1500 ) ) ] ),
        } : storage;
        try { this.store.askPersist( timed ); } catch ( e ) { /* not offered by this browser */ }
      }
      v.write.then( () => { this.syncStorageLine(); this.refreshDot(); }, () => this.syncStorageLine() );
    }
    return v;
  }

  // storage_none while her progress is not saved on the device (also after a load), until the
  // store's own retry writes it
  syncStorageLine() {
    const tab = this.tabPanel && ! this.tabPanel.hidden && this.tabPanel.isConnected ? this.tabPanel : null;
    const host = this.open ? this.body : tab;
    const old = document.getElementById( 'review-storage-none' );
    if ( old && host && ! host.contains( old ) ) old.remove();
    const want = !! host && this.status().notSaved;
    const now = document.getElementById( 'review-storage-none' );
    if ( want && ! now ) host.append( storageLine() );
    if ( ! want && now ) now.remove();
    clearTimeout( this.storageTimer );
    if ( want ) this.storageTimer = setTimeout( () => this.syncStorageLine(), 3000 );
  }

  // ---- the asked item on the model: its bone selected, a landmark painted without its name ----
  // a landmark item is painted alone on its bone; while a question's answer is a name, no name
  // label shows on the model (body.rv-hide-names)
  paint( view, { fly } ) {
    const lm = this.app.landmarks;
    const entry = lm && view.mark && view.mark.type === 'landmark' && this.lmEntry( view.item );
    if ( ! entry || this.viewer.selected !== entry.part ) return false;
    lm.relationPaint = { part: entry.part, ids: [ entry.id ], selected: entry.id, colours: new Map( [ [ entry.id, ASKED_COLOUR ] ] ), review: true };
    lm.sync();
    // (after a "tap it" answer the whole bone stays in view, her tap and the right place)
    if ( fly ) this.model.showLandmark( entry, { ms: matchMedia( '(prefers-reduced-motion: reduce)' ).matches ? 0 : 350, whole: view.kind === 'point_it' } );
    this.painted = true;
    return true;
  }
  // a "tap it" landmark (his word 2026-12-17: show what can be picked): every landmark of the bone
  // that the review asks at this depth, in soft blues and without names, so the places
  // she may tap are seen and the asked one is not told apart
  paintCandidates( view ) {
    const lm = this.app.landmarks;
    const entry = lm && this.lmEntry( view.item );
    if ( ! entry ) return false;
    const core = this.landmarks() === 'core';
    const ids = ( lm.byPart.get( entry.part ) || [] ).filter( ( e ) => e.id === entry.id || ! core || e.card?.depth === 'core' ).map( ( e ) => e.id );
    if ( ids.length < 2 ) return false;
    lm.relationPaint = { part: entry.part, ids, selected: null, colours: new Map( ids.map( ( id, i ) => [ id, CANDIDATE_COLOURS[ i % CANDIDATE_COLOURS.length ] ] ) ), review: true, free: true, names: false, lines: true };
    lm.sync();
    this.painted = true;
    return true;
  }
  hideNames( view ) {
    document.body.classList.toggle( 'rv-hide-names', !! view && ( view.kind === 'mcq' || view.kind === 'fill' || view.kind === 'name_it' || view.kind === 'point_it' || view.kind === 'true_false' || view.kind === 'choose_all' ) );
  }

  mark( view ) { const late = this.marking; this.marking = null; allNow( late ? this.askSteps( view ) : this.markSteps( view ) ); }
  * markSteps( view ) {
    const m = view && view.mark;
    if ( ! m ) return;
    const again = this.marked === view.item; // two questions about one thing in a row
    this.marked = view.item;
    // the mock exam gives no hint: the model shows the asked part only when the question is about
    // what is marked (name it, tap it, "the highlighted tooth"); a fill or a question about a part
    // would show its answer
    if ( this.open && this.exam && this.seq && this.seq.src === 'exam' && ! view.onModel ) { this.wholeRegion(); return; }
    const parts = ( m.parts || [] ).map( ( p ) => this.modelPart( p ) ).filter( Boolean );
    if ( ! parts.length ) return;
    // a landmark on several parts: the part of the entry it is asked on
    if ( m.type === 'landmark' ) { const e = this.lmEntry( view.item ); if ( e ) parts[ 0 ] = e.part; }
    // (a "tap it" question on a whole part offers no spread: the part that stays in its place would be the answer)
    this.centre = view.kind === 'point_it' && m.type !== 'landmark' ? null : parts[ 0 ];
    // pass 4: a "tap it" question shows the part bare; a highlighted part, or a group, is tinted
    if ( view.kind === 'point_it' ) {
      yield* this.model.bareSteps( parts, m.type !== 'landmark' );
      if ( m.type !== 'landmark' ) return;
      yield* this.aloneSteps( view );
      yield FRESH;
      this.paintCandidates( view );
      return;
    }
    if ( m.type !== 'landmark' ) {
      if ( view.onModel || parts.length > 1 ) yield* this.model.tintSteps( parts );
      else yield* this.markPart( parts[ 0 ], again );
      return;
    }
    this.model.showParts( parts );
    const fresh = this.viewer.selected !== parts[ 0 ];
    if ( fresh ) { yield FRESH; this.host.selectPart( parts[ 0 ] ); }
    yield FRESH;
    if ( this.paint( view, { fly: false } ) ) {
      // any question on a landmark another bone covers (a lower molar's cusp under the upper
      // teeth, 2026-12-17) shows its bone alone, or the painted spot is not seen
      yield* this.aloneSteps( view );
      yield FRESH;
      this.turnTo( view, fresh );
      return;
    }
    this.unshow();
  }
  // A question that names its part (which bone a muscle arises from): the part is selected, drawn even while its layer
  // is off, and framed from the side where it shows, as a highlighted one is (2026-12-22: the view stayed where the
  // question before had left it, a muscle's ends out of sight or the muscle on the far side). Asked again about the
  // same part, the view stays as she has it.
  * markPart( part, again ) {
    const kept = again && this.viewer.selected === part;
    this.model.clearTints();
    this.model.showParts( [ part ] );
    if ( kept ) return;
    if ( this.viewer.selected !== part ) { yield FRESH; this.host.selectPart( part ); }
    yield FRESH;
    yield* this.model.frameSteps( [ part ], { closer: true } );
  }
  // a bone just selected flies to its own framing first; the turn to the landmark comes after it, or that flight
  // would replace it
  turnTo( view, fresh, still = null ) {
    if ( fresh || ! this.app.landmarks.regions.loaded.has( this.viewer.level ) ) this.flyAfterSelect( view, still );
    else this.paint( view, { fly: true } );
  }
  // the turn to the landmark: after the flight of a bone just selected, and once this detail level's paint is read (what
  // covers the place, and which side shows it, are told by the paint)
  flyAfterSelect( view, still = null ) {
    const token = this.flyToken = ( this.flyToken || 0 ) + 1;
    const begun = performance.now(), regions = this.app.landmarks.regions;
    const mine = () => {
      if ( token !== this.flyToken || ! this.painted ) return false;
      const seq = this.open ? this.seq : this.tabSeq;
      return still ? still() : !! seq && seq.current() === view;
    };
    const turn = () => this.viewer.inSteps( this.turnSteps( view ), mine );
    const step = () => {
      if ( ! mine() ) return;
      const waited = performance.now() - begun, level = this.viewer.level;
      if ( ( this.viewer.tween || waited < 120 || ! regions.loaded.has( level ) ) && waited < 2000 ) { requestAnimationFrame( step ); return; }
      turn();
      if ( ! regions.loaded.has( level ) ) regions.loadLevel( level ).then( () => { if ( mine() ) turn(); }, () => {} );   // (a slow network)
    };
    requestAnimationFrame( step );
  }
  * turnSteps( view ) {
    yield* this.aloneSteps( view );
    yield FRESH;
    this.paint( view, { fly: true } );
  }
  // a "tap it" question waits for a tap on the model (the view gives its answer function)
  waitTap( node ) {
    // after the answer the claim stays (a tap does nothing) until the next question: a quick second
    // tap must not select a part and lose the answer shown
    this.pendingTap = typeof node.tapAnswer === 'function' ? ( tap ) => { if ( node.tapAnswer( tap ) ) this.pendingTap = null; } : null;
    this.claimTaps( !! this.pendingTap );
  }
  // a landmark others cover: its bone alone for this question
  * aloneSteps( view ) {
    const lm = this.app.landmarks;
    const entry = lm && ! this.model.alone && this.lmEntry( view.item );
    if ( entry ) yield* this.model.aloneSteps( entry, view.kind !== 'point_it' );
  }
  // after a "tap it" answer: the right place shown (in the panel; the tab's card stays as it is)
  showRight( view ) {
    if ( ! this.open ) { this.paint( view, { fly: false } ); return; }
    const m = view.mark;
    const parts = ( m.parts || [] ).map( ( p ) => this.modelPart( p ) ).filter( Boolean );
    if ( ! parts.length ) return;
    this.centre = parts[ 0 ];
    this.syncApart();
    if ( m.type !== 'landmark' ) { this.model.paintAsked( parts, ASKED_COLOUR ); return; }
    this.host.selectPart( parts[ 0 ] );
    // turned to face it: a right place on the far side was not seen
    this.paint( view, { fly: true } );
  }
  // the tap socket of feat_landmarks.js: on while a "tap it" question waits for its tap
  claimTaps( on ) {
    this.syncLock();
    const lm = this.app.landmarks;
    if ( ! lm ) return;
    // while locked the claim stays: a tap that answers nothing selects nothing either
    lm.tapClaim = on || this.locked() ? ( x, y ) => {
      const fn = this.pendingTap;
      if ( ! fn ) { if ( this.locked() ) this.showLockNote(); return this.locked() || on ? () => {} : null; }
      const target = this.currentView()?.item;
      const tap = this.model.tapAt( x, y, target );
      // the answer is given after the viewer puts its camera back (main.js tap())
      return () => { if ( tap ) fn( tap ); };
    } : null;
  }
  currentView() {
    const seq = this.open ? this.seq : this.tabSeq;
    return seq ? seq.current() : null;
  }
  // keep: another question follows at once (showCurrent clears the paint itself if it paints none)
  unmark( keep = false ) {
    this.unclaim();
    this.unshow( keep );
  }
  unclaim() {
    this.marking = null;
    this.shownView = null;
    this.pendingTap = null;
    this.claimTaps( false );
  }
  unshow( keep = false ) {
    this.model.endQuestion();
    this.model.clearTints();
    document.body.classList.remove( 'rv-hide-names' );
    if ( ! this.painted && ! this.stalePaint ) return;
    this.painted = false;
    if ( keep ) { this.stalePaint = true; return; }
    this.stalePaint = false;
    this.clearPaint();
  }
  clearPaint() {
    const lm = this.app.landmarks;
    if ( lm && lm.relationPaint && lm.relationPaint.review ) { lm.relationPaint = null; lm.sync(); }
  }
  // the asked landmark's entry on its own bone: a card that lies on several parts (a skull suture on
  // both parietals, a tooth's crown on every tooth, the left hip's copy) is asked on its card's part
  // (its right side first), the part the question selects; else the selected part's, else the first
  lmEntry( item ) {
    const lm = this.app.landmarks;
    if ( ! lm ) return null;
    if ( lm.byId.has( item ) ) return lm.byId.get( item );
    const all = lm.byCard.get( item ) || [];
    const home = all[ 0 ]?.card?.part ? this.modelPart( all[ 0 ].card.part ) : null;
    return ( home && lm.entryFor( item, home ) ) || ( this.viewer.selected && lm.entryFor( item, this.viewer.selected ) ) || all[ 0 ] || null;
  }
  modelPart( id ) {
    const parts = this.viewer.parts;
    if ( parts.has( id ) ) return id;
    return [ id + '_r', id + '_l' ].find( ( k ) => parts.has( k ) ) || null;
  }

  // ---- the card's Questions tab: every question of the card's items, in kind order ----
  cardId( context ) {
    const p = context && context.part;
    const id = typeof p === 'string' ? p : p && p.id;
    return typeof id === 'string' ? id.replace( /_[rl]$/, '' ) : null;
  }
  renderTab( panel, context ) {
    panel.classList.add( 'rv-tab' );
    this.tabPanel = panel;
    if ( ! this.tabWatch ) {
      this.tabWatch = new MutationObserver( () => { if ( panel.hidden && ! this.open ) this.unmark(); } );
      this.tabWatch.observe( panel, { attributes: true, attributeFilter: [ 'hidden' ] } );
    }
    if ( ! this.open ) this.unmark();
    const id = this.cardId( context );
    if ( ! this.engine || ! id ) { swap( panel ); return; }
    if ( this.tabCard !== id || ! this.tabSeq ) { this.tabCard = id; this.tabSeq = this.runner.tab( id ); }
    this.drawTab( panel );
  }
  drawTab( panel ) {
    const seq = this.tabSeq;
    const view = seq.current();
    if ( ! view ) {
      if ( ! this.open ) this.unmark();
      const box = el( 'div', 'rv-tab-end' );
      box.append( el( 'p', 'rv-note', t( seq.total ? 'q_tab_done' : 'q_none' ) ) );
      if ( seq.total ) box.append( btn( t( 'q_again' ), 'rv-btn', () => { this.tabSeq = this.runner.tab( this.tabCard ); this.drawTab( panel ); } ) );
      swap( panel, box );
      return;
    }
    if ( ! this.open ) {
      this.unmark();
      // a "tap it" landmark is not painted before the tap: the paint would be its answer
      if ( view.kind !== 'point_it' ) this.paint( view, { fly: false } );
      this.hideNames( view );
    }
    // an answered question is kept as it is on a card redraw (a language switch, a refresh): drawn
    // again it would take a second answer the engine ignores
    const kept = this.tabNode;
    if ( kept && kept.seq === seq && kept.view === view && seq._cur && seq._cur.verdict ) {
      swap( panel, kept.node );
      this.syncStorageLine();
      return;
    }
    const node = questionView( view, {
      engine: this.engine,
      titleOf: ( v ) => this.content.cards.get( v.item )?.names || null,
      counter: ( view.index + 1 ) + ' / ' + view.total,
      answer: ( resp ) => { const v = this.answer( seq, resp ); this.syncStorageLine(); return v; },
      onNext: () => { seq.next(); this.drawTab( panel ); },
      onRight: () => this.showRight( view ),
    } );
    this.tabNode = { seq, view, node };
    swap( panel, node );
    this.waitTap( node );
    this.syncStorageLine();
  }

  // a language switch: the panel's title and its page in the new language (an answered question
  // stays as it is)
  sync() {
    const lang = getLang();
    if ( this.lang === lang ) return;
    const first = this.lang === undefined;
    this.lang = lang;
    if ( first || ! this.panel ) return;
    if ( ! this.top ) { // (a round's top line is drawn again with its page, below)
      this.title.textContent = t( 'review_button' );
      this.head.querySelector( '.rv-x' )?.setAttribute( 'aria-label', t( 'close' ) );
    }
    this.syncApart();
    this.word.textContent = t( 'review_button' );
    this.panel.setAttribute( 'aria-label', t( 'review_button' ) );
    this.button.setAttribute( 'aria-label', ( this.dot.hidden ? t( 'review_button' ) : t( 'review_due' ) ) );
    if ( this.partButton ) this.partButton.lastChild.textContent = t( 'dash_card_review' );
    if ( ! this.open ) { this.askInLanguage(); return; }
    if ( ! this.seq ) { if ( this.areview ) this.drawReview(); else if ( this.result ) this.showResult(); else if ( this.body.querySelector( '.rv-end' ) ) this.end(); else this.renderStart(); return; }
    if ( ! ( this.seq._cur && this.seq._cur.verdict ) ) this.showCurrent();
  }
}

