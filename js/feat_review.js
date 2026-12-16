// The daily review "Ôn tập" and the card's Questions tab (lean 1b plan, pass 3). A section
// feature: prepareFeature( section ) returns mount( app, host ). The questions file is asked for
// after the first frame; her progress store is the one the notes opened (app.notes.store), taken
// in the background, never awaited inside mount (notesReady waits for the features: a deadlock).
import { fill, getLang, nameOf, t } from './i18n.js';
import { $ } from './ui.js';
import { openStore } from './store.js';
import { loadRenames } from './content.js';
import { ASK_KINDS, makeReview } from './progress.js';
import { btn, dashBack, doneLine, el, questionView, startPage, storageLine, studyBlock } from './review_ui.js';
import { ReviewModel } from './review_model.js';
import { Sequence } from './questions.js';
import { schedule } from './review.js';
import { EXAM_COUNTS, SECONDS_PER_QUESTION, clock, examBlock, examHead, examResult, pickExam } from './exam.js';
import { DASH_KINDS, activity, addHistory, focusOf, makeStats, overview, packTest, progressTree, readHistory, weakItems, wrongItems } from './dash.js';
import { activityBars, answerReview, dashNav, topIn, historyList, itemList, kindChips, legend, progressTree as treeView, section, seg, tiles, tool } from './dash_ui.js';

// a quick quiz: this many questions, untimed
const QUICK_N = 10;
const HISTORY_KEY = ( section ) => section.id + '.tests';

// the asked landmark in one strong colour, clear on the light bone whatever its own palette colour
const ASKED_COLOUR = '#ff5a1f';
const SETTINGS_KEY = ( section ) => section.id + '.review';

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
    this.userAt = -1e9;       // her last tap or key outside the panel (performance.now())
    this.ready = this.start();
  }

  readSettings() {
    try {
      const d = JSON.parse( localStorage.getItem( SETTINGS_KEY( this.section ) ) || 'null' );
      return { mode: d && d.mode === 'detail' ? 'detail' : 'names', landmarks: d && d.landmarks === 'all' ? 'all' : 'core', typeName: !! ( d && d.typeName === true ),
        examCount: d && EXAM_COUNTS.includes( d.examCount ) ? d.examCount : EXAM_COUNTS[ 0 ],
        focus: d && typeof d.focus === 'string' ? d.focus : null,
        kinds: d && Array.isArray( d.kinds ) && d.kinds.some( ( k ) => DASH_KINDS.includes( k ) ) ? DASH_KINDS.filter( ( k ) => d.kinds.includes( k ) ) : DASH_KINDS.slice(),
        timed: ! ( d && d.timed === false ) };
    } catch ( e ) { return { mode: 'names', landmarks: 'core', typeName: false, examCount: EXAM_COUNTS[ 0 ], focus: null, kinds: DASH_KINDS.slice(), timed: true }; }
  }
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
    // the top bar button, with its dot when items are due (no number: no pressure)
    const b = this.button = btn( '', 'panel rv-button' );
    b.id = 'btn-review';
    b.hidden = true;
    b.setAttribute( 'aria-expanded', 'false' );
    b.setAttribute( 'aria-controls', 'review-panel' );
    b.setAttribute( 'aria-label', t( 'review_button' ) );
    this.word = el( 'span', 'rv-word', t( 'review_button' ) );
    this.word.dataset.t = 'review_button';
    this.dot = el( 'span', 'rv-dot' );
    this.dot.hidden = true;
    this.dot.setAttribute( 'aria-hidden', 'true' );
    // a stack of cards with a tick (the same 20 px line icons as the Display button)
    b.insertAdjacentHTML( 'afterbegin', '<svg class="ico" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="7" width="14" height="13" rx="2.5"/><path d="M7.5 4h10a2.5 2.5 0 0 1 2.5 2.5V16"/><path d="M8 13.5l2.2 2.2L14.5 11"/></g></svg>' );
    b.append( this.word, this.dot );
    // open: the button closes the panel; with the part's card in front it brings the panel back
    b.addEventListener( 'click', () => ( this.open ? ( this.cardIsFront ? this.reviewFront() : this.close() ) : this.openPanel() ) );
    this.app.topbar.addButton( b );
    // the panel, in the card's place
    const p = this.panel = el( 'section', 'panel rv-panel' );
    p.id = 'review-panel';
    p.hidden = true;
    p.setAttribute( 'aria-label', t( 'review_button' ) );
    const head = el( 'div', 'rv-head' );
    this.title = el( 'h2', 'rv-title', t( 'review_button' ) );
    const x = btn( '✕', 'rv-x', () => this.close() );
    x.setAttribute( 'aria-label', t( 'close' ) );
    head.append( this.title, x );
    this.body = el( 'div', 'rv-body' );
    p.append( head, this.body );
    $( 'card' ).after( p );
    // Escape closes the panel only (the page's own Escape would also close the card)
    // (with the part's card in front, Escape is the page's: it closes the card, and the panel comes back)
    document.addEventListener( 'keydown', ( e ) => { if ( e.key === 'Escape' && this.open && ! this.cardIsFront && ! e.defaultPrevented ) { e.preventDefault(); e.stopPropagation(); this.close(); } } );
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
    document.addEventListener( 'visibilitychange', () => { if ( document.visibilityState === 'visible' ) this.refreshDot(); } );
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
    const rp = this.partButton = btn( t( 'dash_card_review' ), 'card-review-part', () => this.reviewPart() );
    rp.id = 'card-review-part';
    rp.hidden = true;
    rp.insertAdjacentHTML( 'afterbegin', '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="7" width="14" height="13" rx="2.5"/><path d="M7.5 4h10a2.5 2.5 0 0 1 2.5 2.5V16"/><path d="M8 13.5l2.2 2.2L14.5 11"/></g></svg>' );
    // with the card in front of the open panel: one tap back to the review (or the running test, its clock in the pill)
    const bp = this.backPill = btn( '', 'card-review-part card-back-review', () => this.reviewFront() );
    bp.id = 'card-back-review';
    bp.hidden = true;
    bp.insertAdjacentHTML( 'afterbegin', '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 6l-6 6 6 6"/><path d="M4 12h16"/></g></svg>' );
    bp.append( el( 'span', null, '' ) );
    const title = document.querySelector( '#card .card-title' );
    if ( title ) {
      title.append( rp, bp );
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
  syncPartButton() {
    const b = this.partButton;
    if ( ! b ) return;
    this.syncBackPill();
    const want = !! this.cardFocus() && ! this.open;
    if ( b.hidden === ! want ) return;
    b.hidden = ! want;
    if ( want ) b.lastChild.textContent = t( 'dash_card_review' );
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
    if ( on ) this.app.setPartsOpen?.( false );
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
    if ( this.saved.focus !== f ) { this.saved.focus = f; this.writeSettings(); }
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
  // the short notice above the question (after the exam's clock line), gone after 5 s
  showLockNote() {
    let p = document.getElementById( 'exam-no-card' );
    if ( ! p ) {
      p = el( 'p', 'rv-over rv-no-card' );
      p.id = 'exam-no-card';
      p.setAttribute( 'role', 'status' );
      p.textContent = t( 'exam_no_card' );
      const head = this.body.querySelector( '.rv-exam-head' );
      if ( head ) head.after( p ); else this.body.prepend( p );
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
    this.stopExam();
    this.seq = null;
    this.result = null;
    this.areview = null;
    this.renderStart();
    this.body.scrollTop = 0;
    this.body.onscroll?.();
    this.refreshDot();
    this.store.flush().then( () => { if ( this.open && ! this.seq && ! this.result && ! this.areview && this.body.querySelector( '.rv-start' ) ) this.renderStart(); }, () => {} );
  }
  reviewPart() {
    const f = this.cardFocus();
    if ( ! f ) return;
    this.saved.focus = f;
    this.writeSettings();
    if ( ! this.open ) this.openPanel(); else this.renderStart();
    // the part's questions start at once (his word 2026-12-16: picking a part should let her review it)
    this.beginStudy( f );
  }

  // after the first frame: the questions, the content, the store
  async start() {
    try {
      if ( ! this.viewer.firstFrameAt ) await new Promise( ( resolve ) => this.viewer.on( 'firstframe', resolve ) );
      const [ content, questions, tree ] = await Promise.all( [ this.app.contentReady, this.fetchJson( this.section.questionsUrl ), this.fetchJson( this.section.treeUrl ) ] );
      if ( ! content || ! questions ) return false;
      this.questionsData = questions;
      this.treeData = tree;
      this.content = content;
      const notes = await this.app.notesReady;
      // her one progress store is the notes' (they share its device id); without the notes the
      // review opens its own, so her answers are still kept
      const store = notes && notes.store ? notes.store : await openStore( new URLSearchParams( location.search ).get( 'selftest' ) === '1' ? { backend: 'memory' } : {} );
      if ( store !== notes?.store ) store.setRenames?.( await loadRenames() );
      this.useStore( store );
      if ( notes && typeof notes.loadFile === 'function' ) {
        // after a file load the plan and the dot are worked out again (S6)
        const load = notes.loadFile.bind( notes );
        notes.loadFile = async ( file ) => { const out = await load( file ); this.afterLoad(); return out; };
      }
      this.button.hidden = false;
      this.host.layout?.( false, false );
      // a part selected before the questions were ready gets its Questions tab and count now
      if ( this.viewer.selected ) this.host.refreshCard?.();
      this.syncPartButton();
      this.refreshDot();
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
  useStore( store, { now } = {} ) {
    this.store = store;
    const r = makeReview( { tree: this.treeData, content: this.content, questions: this.questionsData, manifest: this.app.manifest,
      section: this.section, store, now, zone: null, mode: this.saved.mode, typeName: this.saved.typeName, askKinds: ASK_KINDS, landmarks: this.landmarks() } );
    this.engine = r.engine;
    this.runner = r.runner;
    this.dropped = r.dropped;
    this.count = r.count;
    this.seq = null;
    this.tabSeq = null;
    this.tabCard = null;
    return r;
  }

  // which landmarks are asked: 'core' (the first choice) or 'all'
  landmarks() { return this.saved.landmarks === 'all' ? 'all' : 'core'; }

  status() { return this.store ? this.store.status() : { notSaved: false }; }

  // the dot: items due today (new items alone light nothing). The store is flushed first (note 2).
  async refreshDot() {
    if ( ! this.runner ) return;
    const has = () => { try { return this.runner.hasWork(); } catch ( e ) { return false; } };
    this.dot.hidden = ! has();
    try { await this.store.flush(); } catch ( e ) { /* the store retries by itself */ }
    this.dot.hidden = ! has();
    // another tab's answers are read by the flush: the start page shows the plan as it is now
    // (only on the start page: the end page and the exam's result stay)
    if ( this.open && ! this.seq && ! this.result && this.body.querySelector( '.rv-start' ) ) this.renderStart();
    this.button.setAttribute( 'aria-label', ( this.dot.hidden ? t( 'review_button' ) : t( 'review_due' ) ) );
  }

  afterLoad() {
    this.refreshDot();
    if ( this.open && ! this.seq && ! this.result ) this.renderStart();
    this.syncStorageLine();
  }

  // ---- the panel ----
  openPanel() {
    if ( ! this.runner ) return;
    this.open = true;
    this.tappedPart = null;
    this.cardIsFront = false;
    document.body.classList.remove( 'rv-card-front' );
    this.model.save();
    this.panel.hidden = false;
    document.body.classList.add( 'reviewing' );
    this.button.setAttribute( 'aria-expanded', 'true' );
    this.app.closeMenus?.();
    this.seq = null;
    focusNext = true;
    this.renderStart();
    this.syncPartButton();
    this.host.layout?.( true, true );
    // kept events are written and another tab's answers read; the page never waits for it (note 6)
    this.store.flush().then( () => { if ( this.open && ! this.seq && ! this.result ) this.renderStart(); this.refreshDot(); }, () => {} );
  }

  close() {
    if ( ! this.open ) return;
    this.open = false;
    this.cardIsFront = false;
    document.body.classList.remove( 'rv-card-front' );
    this.stopExam();
    this.result = null;
    this.seq = null;
    this.panel.hidden = true;
    document.body.classList.remove( 'reviewing', 'rv-asking' );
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

  // The dashboard (his ask, 2026-12-15): one page with a jump bar. Today (tiles, the daily review,
  // weak spots), Practice (scope, filters, tools), Mock exam, Progress (regions, bones, landmarks,
  // the last 14 days, her last tests). Every control keeps its old id.
  renderStart() {
    this.result = null;
    this.areview = null;
    this.unmark();
    document.body.classList.remove( 'rv-asking' );
    let plan = null;
    try { plan = this.runner.plan(); } catch ( e ) { plan = null; }
    const keepScroll = this.body.querySelector( '.dash' ) ? this.body.scrollTop : 0;
    const zone = this.runner.zone, today = this.runner.today();
    const stats = this.stats = makeStats( this.engine, this.store, zone );
    let ov = null;
    try { ov = overview( stats, today, zone, this.store.all ? this.store.all() : [] ); } catch ( e ) { ov = null; }
    const nameOfItem = ( id ) => nameOf( this.engine.names( id ) ) || id;
    const parts = this.engine ? this.engine.studyParts() : [];
    const focus = parts.some( ( p ) => p.focus === this.saved.focus ) ? this.saved.focus : null;
    const only = focus ? new Set( this.engine.partItems( focus ) ) : null;
    const wrong = wrongItems( stats, only ), weak = weakItems( stats, only );
    const scopeName = focus ? this.focusLabel( focus ) : t( 'dash_scope_all' );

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
    daily.append( el( 'p', 'rv-today', total ? fill( t( due && fresh ? 'dash_daily_both' : due ? 'dash_daily_due' : 'dash_daily_new' ), { due, new: fresh } ) : t( 'dash_daily_none' ) ) );
    if ( plan && plan.paused ) daily.append( el( 'p', 'rv-note', t( 'review_only_today' ) ) );
    const start = btn( total ? fill( t( 'dash_start_n' ), { n: total } ) : fill( t( 'dash_start_more' ), { n: QUICK_N } ), 'rv-primary', () => ( total ? this.begin() : this.beginQuiz( 'quick' ) ) );
    start.id = 'review-start';
    start.disabled = ! plan || ( ! total && ! ( this.engine && this.engine.q.size ) );
    daily.append( start );
    if ( plan && ! total ) daily.append( el( 'p', 'rv-done', doneLine( plan ) ) );
    st.append( daily );
    if ( weak.length ) {
      const w = el( 'div', 'dash-card' );
      w.append( el( 'h3', 'dash-h', fill( t( 'dash_weak_title' ), { n: weak.length } ) ) );
      w.append( itemList( weak, { nameOf: nameOfItem, statOf: stats.statOf, onShow: ( id ) => this.showItem( id ), max: 3, id: 'dash-weak-list' } ) );
      st.append( w );
    }
    dash.append( st );

    // ---- practice: the scope, the filters, the tools
    const sp = section( 'dash-practice', 'dash_sec_practice' );
    sp.classList.add( 'rv-part' );
    const sel = document.createElement( 'select' );
    sel.id = 'part-pick';
    sel.className = 'rv-select';
    sel.setAttribute( 'aria-label', t( 'part_pick' ) );
    sel.append( new Option( t( 'dash_scope_all' ), '' ) );
    for ( const [ kind, label ] of [ [ 'region', 'part_regions' ], [ 'bone', 'part_bones' ] ] ) {
      const g = document.createElement( 'optgroup' );
      g.label = t( label );
      for ( const p of parts ) if ( p.kind === kind ) g.append( new Option( this.focusLabel( p.focus ), p.focus ) );
      if ( g.children.length ) sel.append( g );
    }
    sel.value = focus || '';
    sel.addEventListener( 'change', () => { this.saved.focus = sel.value || null; this.writeSettings(); this.renderStart(); } );
    sp.append( el( 'p', 'rv-label', t( 'dash_scope' ) ), sel );
    if ( focus ) {
      const c = this.partCounts( focus );
      const line = el( 'p', 'rv-today rv-part-counts', fill( t( 'part_counts' ), c ) );
      line.id = 'part-counts';
      sp.append( line );
    }
    const tools = el( 'div', 'dash-tools' );
    tools.append(
      tool( { id: 'part-study', icon: 'study', title: t( 'part_study' ), line: focus ? scopeName : t( 'dash_pick_first' ), disabled: ! focus, onRun: () => this.beginStudy( focus ) } ),
      tool( { id: 'dash-quick', icon: 'quick', title: t( 'dash_quick' ), line: fill( t( 'dash_quick_line' ), { n: QUICK_N, scope: scopeName } ), onRun: () => this.beginQuiz( 'quick' ) } ),
      tool( { id: 'dash-retry', icon: 'retry', title: t( 'dash_retry' ), line: wrong.length ? t( 'dash_retry_line' ) : t( 'dash_retry_none' ), count: wrong.length, disabled: ! wrong.length, onRun: () => this.beginQuiz( 'retry' ) } ),
      tool( { id: 'dash-weak', icon: 'weak', title: t( 'dash_weak' ), line: weak.length ? t( 'dash_weak_line' ) : t( 'dash_weak_none' ), count: weak.length, disabled: ! weak.length, onRun: () => this.beginQuiz( 'weak' ) } ),
      tool( { id: 'part-test', icon: 'test', title: t( 'part_test' ), line: focus ? fill( t( 'dash_test_line' ), { scope: scopeName } ) : t( 'dash_pick_first' ), disabled: ! focus, onRun: () => this.beginExam( this.saved.examCount, focus ) } ),
    );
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
    dash.append( se );

    // ---- progress: regions, bones, landmarks; the last 14 days; her last tests
    const pr = section( 'dash-progress', 'dash_sec_progress' );
    pr.append( legend() );
    pr.append( treeView( progressTree( this.engine, stats ), {
      labelOf: ( r ) => t( 'region_' + r.id ), nameOf: nameOfItem, statOf: stats.statOf,
      onStudy: ( f ) => this.beginStudy( f ), onShow: ( id ) => this.showItem( id ),
    } ) );
    pr.append( el( 'h3', 'dash-h', t( 'dash_activity' ) ), activityBars( activity( stats, today, zone ) ) );
    const hist = readHistory( HISTORY_KEY( this.section ) );
    pr.append( el( 'h3', 'dash-h', t( 'dash_history' ) ) );
    if ( hist.length ) pr.append( historyList( hist, { onOpen: ( i ) => this.openHistory( i ) } ) );
    else pr.append( el( 'p', 'rv-note', t( 'dash_history_none' ) ) );
    dash.append( pr );

    swap( this.body, nav, dash );
    this.body.onscroll = nav.spy;
    if ( keepScroll ) this.body.scrollTop = keepScroll;
    nav.spy();
    this.syncStorageLine();
  }
  focusLabel( f ) {
    const m = /^(region|bone):(.+)$/.exec( f || '' );
    if ( ! m ) return '';
    return m[ 1 ] === 'region' ? t( 'region_' + m[ 2 ] ) : nameOf( this.engine.names( m[ 2 ] ) ) || m[ 2 ];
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
    const focus = this.saved.focus && this.engine.partItems( this.saved.focus ).length ? this.saved.focus : null;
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
  showResult() {
    const r = this.result;
    document.body.classList.remove( 'rv-asking' );
    this.unmark();
    swap( this.body, examResult( {
      engine: this.engine, rows: r.rows, timeUp: r.timeUp, title: r.label, took: r.took, limit: r.limit, over: r.over,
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
    if ( ! this.exam || ! this.exam.over || document.getElementById( 'exam-over' ) ) return;
    const head = this.body.querySelector( '.rv-exam-head' );
    if ( ! head ) return;
    const p = el( 'p', 'rv-over' );
    p.id = 'exam-over';
    p.setAttribute( 'role', 'alert' );
    p.textContent = t( 'exam_over_note' );
    head.after( p );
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
    this.unmark();
    // her time is kept, also past the limit (his word, 2026-12-16)
    const now = Date.now(), took = Math.max( 0, now - x.started );
    // the time past the limit: from the moment the limit fell (ends), not from took - limit
    const over = x.ends != null && now > x.ends ? now - x.ends : 0;
    this.result = { rows, timeUp: timeUp || !! x.over, label: x.label, again: x.again, took, limit: x.limit, over };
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
      engine: this.engine, rows: a.rows, i: a.i, filter: a.filter, title: a.title,
      onGo: ( k ) => { if ( k == null ) return; a.i = k; this.drawReview(); },
      onFilter: ( f ) => { a.filter = f; const k = a.rows.findIndex( ( r ) => f === 'all' || ! r.ok ); a.i = Math.max( 0, k ); this.drawReview(); },
      onBack: () => { this.areview = null; ( a.back || ( () => this.renderStart() ) )(); },
      onDash: a.dash ? () => this.backToDash() : null,
    } );
    swap( this.body, node );
    this.body.scrollTop = 0;
    const row = a.rows[ node.shownIndex ];
    if ( row ) this.showOnModel( row.view ); else this.unmark();
    this.syncStorageLine();
  }
  // a test from her list: its rows drawn again from the questions (a question gone since is left out)
  openHistory( i ) {
    const x = readHistory( HISTORY_KEY( this.section ) )[ i ];
    if ( ! x ) return;
    const day = this.runner.today();
    const rows = [];
    for ( const r of x.rows ) {
      const q = r && this.engine.question( r.q );
      const view = q && this.engine.view( q, { typeName: this.saved.typeName, day } );
      if ( view ) rows.push( { view, verdict: null, resp: r.resp || null, ok: r.ok === true } );
    }
    if ( ! rows.length ) return;
    this.openReview( rows, x.label || t( 'dash_test_' + x.kind ), () => this.renderStart(), false );
  }
  // the model during answer review and from the dashboard's lists: the item shown, painted, framed
  showOnModel( view ) {
    this.unmark( true );
    const m = view && view.mark;
    const parts = ( ( m && m.parts ) || [] ).map( ( p ) => this.modelPart( p ) ).filter( Boolean );
    if ( ! parts.length ) { if ( this.stalePaint ) this.clearPaint(); this.stalePaint = false; return; }
    this.model.showParts( parts );
    const fresh = this.viewer.selected !== parts[ 0 ];
    if ( fresh ) this.host.selectPart( parts[ 0 ] );
    if ( m.type === 'landmark' ) {
      if ( this.paint( view, { fly: ! fresh } ) ) {
        this.alone( view );
        if ( fresh ) this.flyAfterSelect( view, () => this.shownView === view );
      }
    } else {
      this.viewer.setTints( new Map( parts.map( ( id ) => [ id, ASKED_COLOUR ] ) ) );
    }
    if ( this.stalePaint && ! this.painted ) this.clearPaint();
    this.stalePaint = false;
    this.shownView = view;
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

  showCurrent() {
    const seq = this.seq;
    const view = seq && seq.current();
    const exam = this.exam && seq && seq.src === 'exam' ? this.exam : null;
    if ( ! view ) { if ( exam ) this.finishExam( false ); else this.end(); return; }
    const node = questionView( view, {
      engine: this.engine,
      titleOf: ( v ) => this.content.cards.get( v.item )?.names || null,
      counter: ( view.index + 1 ) + ' / ' + view.total,
      exam: !! exam,
      answer: ( resp ) => {
        const v = this.answer( seq, resp );
        // the live score: each question counted once, at its first answer
        const live = this.live;
        if ( live && v.valid && ! live.seen.has( view.index ) ) {
          live.seen.add( view.index ); live.n ++; if ( v.ok ) live.right ++;
          const line = document.getElementById( 'rv-live' );
          if ( line ) line.textContent = fill( t( 'q_live' ), { right: live.right, n: live.n } );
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
    // the live score above the question (the daily review and the mock exam)
    if ( this.live ) {
      const line = el( 'p', 'rv-live', fill( t( 'q_live' ), { right: this.live.right, n: this.live.n } ) );
      line.id = 'rv-live';
      line.setAttribute( 'aria-live', 'polite' );
      node.prepend( line );
    }
    // between two questions the old paint is not rebuilt away first (a whole bone's regions, the
    // most costly step on an old iPad): the next question paints over it, or it is cleared after
    this.unmark( true );
    document.body.classList.add( 'rv-asking' );
    if ( exam ) { swap( this.body, examHead( { left: exam.ends == null ? null : exam.ends - Date.now(), label: exam.label, onFinish: () => this.finishExam( false ) } ), node ); this.tickExam(); this.showOverNotice(); }
    else swap( this.body, node );
    this.body.scrollTop = 0;
    this.mark( view );
    if ( this.stalePaint && ! this.painted ) this.clearPaint();
    this.stalePaint = false;
    this.waitTap( node );
    this.syncStorageLine();
  }

  end() {
    document.body.classList.remove( 'rv-asking' );
    const study = this.seq && this.seq.src === 'study' ? this.seq : null;
    this.seq = null;
    this.unmark();
    if ( study ) {
      // the end of one part: its score, then study it again or go back
      const box = el( 'div', 'rv-end' );
      box.append( el( 'p', 'rv-score', fill( t( 'q_live' ), { right: this.live ? this.live.right : 0, n: this.live ? this.live.n : 0 } ) ) );
      box.append( el( 'p', 'rv-done', t( 'part_done' ) ) );
      const row = el( 'div', 'rv-row' );
      const again = btn( t( 'part_again' ), 'rv-btn', () => this.beginStudy( study.focus ) );
      again.id = 'part-again';
      row.append( again );
      box.append( row, dashBack( () => this.backToDash() ) );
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
    box.append( dashBack( () => this.backToDash() ) );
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
    const entry = lm && view.mark && view.mark.type === 'landmark' && ( lm.byId.get( view.item ) || ( lm.byCard.get( view.item ) || [] )[ 0 ] );
    if ( ! entry || this.viewer.selected !== entry.part ) return false;
    lm.relationPaint = { part: entry.part, ids: [ entry.id ], selected: entry.id, colours: new Map( [ [ entry.id, ASKED_COLOUR ] ] ), review: true };
    lm.sync();
    if ( fly ) {
      const pose = lm.pins.focusPose( entry.id );
      if ( pose ) { this.viewer.focusId = null; this.viewer.flyTo( pose, matchMedia( '(prefers-reduced-motion: reduce)' ).matches ? 0 : 350 ); }
    }
    this.painted = true;
    return true;
  }
  hideNames( view ) {
    document.body.classList.toggle( 'rv-hide-names', !! view && ( view.kind === 'mcq' || view.kind === 'fill' || view.kind === 'name_it' || view.kind === 'point_it' || view.kind === 'true_false' || view.kind === 'choose_all' ) );
  }

  mark( view ) {
    const m = view && view.mark;
    if ( ! m ) return;
    // the mock exam gives no hint: the model shows the asked part only when the question is the
    // part itself (name it, tap it, "which is this?"); a fill or a question about a part would
    // show its answer
    if ( this.open && this.exam && this.seq && this.seq.src === 'exam' && ! ( view.kind === 'name_it' || view.kind === 'point_it' || view.template === 'identity' ) ) { this.model.deselect(); return; }
    const parts = ( m.parts || [] ).map( ( p ) => this.modelPart( p ) ).filter( Boolean );
    if ( ! parts.length ) return;
    // pass 4: a "tap it" question shows the part bare; a bone or group asked by name is tinted
    if ( view.kind === 'point_it' ) { this.model.bare( parts ); if ( m.type === 'landmark' ) this.alone( view ); return; }
    if ( view.kind === 'name_it' && m.type !== 'landmark' ) { this.model.tintParts( parts ); return; }
    this.model.showParts( parts );
    const fresh = this.viewer.selected !== parts[ 0 ];
    if ( fresh ) this.host.selectPart( parts[ 0 ] );
    if ( this.paint( view, { fly: ! fresh } ) ) {
      if ( view.kind === 'name_it' ) this.alone( view );
      // a bone just selected flies to its own framing first; the turn to the landmark comes after
      // it, or that flight would replace it
      if ( fresh ) this.flyAfterSelect( view );
      return;
    }
    this.unmark();
  }
  flyAfterSelect( view, still = null ) {
    const token = this.flyToken = ( this.flyToken || 0 ) + 1;
    const begun = performance.now();
    const step = () => {
      if ( token !== this.flyToken || ! this.painted ) return;
      const seq = this.open ? this.seq : this.tabSeq;
      if ( still ? ! still() : ( ! seq || seq.current() !== view ) ) return;
      const waited = performance.now() - begun;
      if ( ( this.viewer.tween || waited < 120 ) && waited < 2000 ) { requestAnimationFrame( step ); return; }
      this.paint( view, { fly: true } );
    };
    requestAnimationFrame( step );
  }
  // a "tap it" question waits for a tap on the model (the view gives its answer function)
  waitTap( node ) {
    // after the answer the claim stays (a tap does nothing) until the next question: a quick second
    // tap must not select a part and lose the answer shown
    this.pendingTap = typeof node.tapAnswer === 'function' ? ( tap ) => { if ( node.tapAnswer( tap ) ) this.pendingTap = null; } : null;
    this.claimTaps( !! this.pendingTap );
  }
  // a landmark another bone covers: its bone alone for this question
  alone( view ) {
    const lm = this.app.landmarks;
    const entry = lm && ( lm.byId.get( view.item ) || ( lm.byCard.get( view.item ) || [] )[ 0 ] );
    if ( entry ) this.model.aloneIfCovered( entry );
  }
  // after a "tap it" answer: the right place shown (in the panel; the tab's card stays as it is)
  showRight( view ) {
    if ( ! this.open ) { this.paint( view, { fly: false } ); return; }
    const m = view.mark;
    const parts = ( m.parts || [] ).map( ( p ) => this.modelPart( p ) ).filter( Boolean );
    if ( ! parts.length ) return;
    if ( m.type !== 'landmark' ) { this.viewer.setTints( new Map( parts.map( ( id ) => [ id, '#ff5a1f' ] ) ) ); return; }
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
    this.shownView = null;
    this.pendingTap = null;
    this.claimTaps( false );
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
    this.title.textContent = t( 'review_button' );
    this.word.textContent = t( 'review_button' );
    this.panel.setAttribute( 'aria-label', t( 'review_button' ) );
    this.panel.querySelector( '.rv-x' )?.setAttribute( 'aria-label', t( 'close' ) );
    this.button.setAttribute( 'aria-label', ( this.dot.hidden ? t( 'review_button' ) : t( 'review_due' ) ) );
    if ( this.partButton ) this.partButton.lastChild.textContent = t( 'dash_card_review' );
    if ( ! this.open ) return;
    if ( ! this.seq ) { if ( this.areview ) this.drawReview(); else if ( this.result ) this.showResult(); else if ( this.body.querySelector( '.rv-end' ) ) this.end(); else this.renderStart(); return; }
    if ( ! ( this.seq._cur && this.seq._cur.verdict ) ) this.showCurrent();
  }
}

