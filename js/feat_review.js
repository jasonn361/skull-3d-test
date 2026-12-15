// The daily review "Ôn tập" and the card's Questions tab (lean 1b plan, pass 3). A section
// feature: prepareFeature( section ) returns mount( app, host ). The questions file is asked for
// after the first frame; her progress store is the one the notes opened (app.notes.store), taken
// in the background, never awaited inside mount (notesReady waits for the features: a deadlock).
import { fill, getLang, nameOf, t } from './i18n.js';
import { $ } from './ui.js';
import { openStore } from './store.js';
import { loadRenames } from './content.js';
import { ASK_KINDS, makeReview } from './progress.js';
import { btn, doneLine, el, questionView, startPage, storageLine, studyBlock } from './review_ui.js';
import { ReviewModel } from './review_model.js';
import { Sequence } from './questions.js';
import { schedule } from './review.js';
import { EXAM_COUNTS, SECONDS_PER_QUESTION, clock, examBlock, examHead, examResult, pickExam } from './exam.js';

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
    this.host = host;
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
    this.model = new ReviewModel( app, host );   // the model during the review (pass 4)
    this.pendingTap = null;   // the open "tap it" question's answer function
    this.exam = null;         // the running mock exam: { ends, rows, timer }
    this.ready = this.start();
  }

  readSettings() {
    try {
      const d = JSON.parse( localStorage.getItem( SETTINGS_KEY( this.section ) ) || 'null' );
      return { mode: d && d.mode === 'detail' ? 'detail' : 'names', landmarks: d && d.landmarks === 'all' ? 'all' : 'core', typeName: !! ( d && d.typeName === true ),
        examCount: d && EXAM_COUNTS.includes( d.examCount ) ? d.examCount : EXAM_COUNTS[ 0 ],
        focus: d && typeof d.focus === 'string' ? d.focus : null };
    } catch ( e ) { return { mode: 'names', landmarks: 'core', typeName: false, examCount: EXAM_COUNTS[ 0 ], focus: null }; }
  }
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
    b.addEventListener( 'click', () => ( this.open ? this.close() : this.openPanel() ) );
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
    document.addEventListener( 'keydown', ( e ) => { if ( e.key === 'Escape' && this.open && ! e.defaultPrevented ) { e.preventDefault(); e.stopPropagation(); this.close(); } } );
    // the card's Questions tab
    // (no count after its label: with five tabs the row must fit the 337 px card at 1080x810)
    this.card.addTab( 'questions', 'tab_questions', ( panel, context ) => this.renderTab( panel, context ) );
    document.addEventListener( 'visibilitychange', () => { if ( document.visibilityState === 'visible' ) this.refreshDot(); } );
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
      this.refreshDot();
      return true;
    } catch ( e ) {
      console.warn( 'review not loaded:', e.message );
      return false;
    }
  }
  async fetchJson( url ) {
    if ( ! url ) return null;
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
    this.model.save();
    this.panel.hidden = false;
    document.body.classList.add( 'reviewing' );
    this.button.setAttribute( 'aria-expanded', 'true' );
    this.app.closeMenus?.();
    this.seq = null;
    focusNext = true;
    this.renderStart();
    // kept events are written and another tab's answers read; the page never waits for it (note 6)
    this.store.flush().then( () => { if ( this.open && ! this.seq && ! this.result ) this.renderStart(); this.refreshDot(); }, () => {} );
  }

  close() {
    if ( ! this.open ) return;
    this.open = false;
    this.stopExam();
    this.result = null;
    this.seq = null;
    this.panel.hidden = true;
    document.body.classList.remove( 'reviewing' );
    this.button.setAttribute( 'aria-expanded', 'false' );
    this.unmark();
    // hidden parts, the spread, the camera and the selection as they were
    this.model.restore();
    clearTimeout( this.storageTimer );
    this.refreshDot();
    this.button.focus( { preventScroll: true } );
  }

  renderStart() {
    this.result = null;
    this.unmark();
    let plan = null;
    try { plan = this.runner.plan(); } catch ( e ) { plan = null; }
    swap( this.body, startPage( {
      plan, mode: this.runner.mode, notSaved: this.status().notSaved,
      onMode: ( m ) => { this.runner.setMode( m ); this.saved.mode = m; this.writeSettings(); this.renderStart(); },
      typeName: this.saved.typeName,
      onTypeName: ( on ) => { this.saved.typeName = !! on; this.runner.setTypeName( !! on ); this.writeSettings(); this.renderStart(); },
      landmarks: this.landmarks(),
      onLandmarks: ( d ) => { if ( d === this.landmarks() ) return; this.saved.landmarks = d; this.writeSettings(); this.useStore( this.store ); this.renderStart(); },
      onStart: () => this.begin(),
    } ) );
    // one part on its own (a region or a bone), below the daily review
    const parts = this.engine ? this.engine.studyParts() : [];
    if ( parts.length ) {
      const focus = parts.some( ( p ) => p.focus === this.saved.focus ) ? this.saved.focus : null;
      this.body.append( studyBlock( {
        parts, focus, counts: focus ? this.partCounts( focus ) : null,
        labelOf: ( p ) => ( p.kind === 'region' ? t( 'region_' + p.id ) : nameOf( this.engine.names( p.id ) ) || p.id ),
        onFocus: ( f ) => { this.saved.focus = f; this.writeSettings(); this.renderStart(); },
        onStudy: () => this.beginStudy( focus ),
        onTest: () => this.beginExam( this.saved.examCount, focus ),
      } ) );
    }
    // the mock exam of the whole course, below
    this.body.append( examBlock( {
      count: this.saved.examCount,
      onCount: ( c ) => { this.saved.examCount = c; this.writeSettings(); this.renderStart(); },
      onStart: () => this.beginExam(),
      disabled: ! this.engine || ! this.engine.q.size,
    } ) );
    this.syncStorageLine();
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

  // ---- the mock exam (exam.js) ----
  // focus: a test on one part only (null: the whole course)
  beginExam( n = this.saved.examCount, focus = null ) {
    const steps = pickExam( this.engine, n, Math.random, focus ? new Set( this.engine.partItems( focus ) ) : null );
    if ( ! steps.length ) return;
    this.stopExam();
    this.examFocus = focus;
    this.seq = new Sequence( this.runner, 'exam', steps, {} );
    this.live = { right: 0, n: 0, seen: new Set() };
    this.exam = { ends: Date.now() + steps.length * SECONDS_PER_QUESTION * 1000, rows: [], timer: 0 };
    this.exam.timer = setInterval( () => this.tickExam(), 1000 );
    this.showCurrent();
  }
  showResult() {
    const r = this.result;
    swap( this.body, examResult( {
      engine: this.engine, rows: r.rows, timeUp: r.timeUp,
      onAgain: () => { this.result = null; this.beginExam( this.saved.examCount, this.examFocus || null ); },
      onBack: () => this.renderStart(),
    } ) );
  }
  tickExam() {
    const x = this.exam;
    if ( ! x ) return;
    const left = x.ends - Date.now();
    const c = document.getElementById( 'exam-clock' );
    if ( c ) c.textContent = fill( t( 'exam_left' ), { time: clock( left ) } );
    if ( left <= 0 ) this.finishExam( true );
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
    this.result = { rows, timeUp };
    this.showResult();
    this.body.scrollTop = 0;
    this.syncStorageLine();
    this.refreshDot();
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
        if ( exam && v.valid && ! exam.rows.some( ( r ) => r.index === view.index ) ) exam.rows.push( { index: view.index, view, verdict: v, resp } );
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
    if ( exam ) swap( this.body, examHead( { left: exam.ends - Date.now(), onFinish: () => this.finishExam( false ) } ), node );
    else swap( this.body, node );
    this.body.scrollTop = 0;
    this.mark( view );
    if ( this.stalePaint && ! this.painted ) this.clearPaint();
    this.stalePaint = false;
    this.waitTap( node );
    this.syncStorageLine();
  }

  end() {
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
      row.append( again, btn( t( 'exam_back' ), 'rv-btn', () => this.renderStart() ) );
      box.append( row );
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
  flyAfterSelect( view ) {
    const token = this.flyToken = ( this.flyToken || 0 ) + 1;
    const begun = performance.now();
    const step = () => {
      if ( token !== this.flyToken || ! this.painted ) return;
      const seq = this.open ? this.seq : this.tabSeq;
      if ( ! seq || seq.current() !== view ) return;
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
    const lm = this.app.landmarks;
    if ( ! lm ) return;
    lm.tapClaim = on ? ( x, y ) => {
      const fn = this.pendingTap;
      if ( ! fn ) return () => {};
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
    if ( ! this.open ) return;
    if ( ! this.seq ) { if ( this.result ) this.showResult(); else if ( this.body.querySelector( '.rv-end' ) ) this.end(); else this.renderStart(); return; }
    if ( ! ( this.seq._cur && this.seq._cur.verdict ) ) this.showCurrent();
  }
}

