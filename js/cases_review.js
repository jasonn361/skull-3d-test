// Self-test cases of the daily review "Ôn tập" and the Questions tab (lean 1b plan, pass 3).
// The cases use their own stores (memory, or a throw-away IndexedDB database), so the notes'
// cases that run after them find her progress store as it was.
import { fold } from './questions.js';
import { openStore } from './store.js';
import { filterQuestions, shortDate } from './progress.js';
import { addDays } from './review.js';
import { t } from './i18n.js';

const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );
async function until( ready, limit = 8000 ) {
  const end = performance.now() + limit;
  while ( ! ready() && performance.now() < end ) await wait( 30 );
  return !! ready();
}
const DAY = 86400000;
// a fake clock: 10:00 in her zone (UTC+7) on a fixed day
function clock() {
  const c = { t: Date.UTC( 2026, 11, 14, 3, 0, 0 ) };
  c.now = () => c.t;
  return c;
}
const vis = ( e ) => !! e && e.getClientRects().length > 0 && getComputedStyle( e ).visibility !== 'hidden';
const click = ( e ) => { e.click(); };

export async function runCases( app, { check, stage, out } ) {
  const res = out.review = {};
  // ---- the skull: the file rows of the Display menu, and no review ----
  if ( ! app.section.questionsUrl ) {
    stage( 'review: not on a section without questions' );
    await until( () => app.notes, 20000 );
    check( 'review: no review button and no Questions tab on this section', ! document.getElementById( 'btn-review' ) && ! document.getElementById( 'card-tab-questions' ) );
    check( 'review: the Display menu has the two file rows', !! document.getElementById( 'menu-save' ) && !! document.getElementById( 'menu-load' ) );
    return;
  }
  stage( 'review: the engine on the real files' );
  const f = app.review;
  check( 'review: the feature is mounted', !! f );
  if ( ! f ) return;
  check( 'review: ready after the first frame', await f.ready === true );
  if ( ! f.engine ) return;
  const original = f.store;
  check( 'review: the store is the notes\' store (one store per page)', !! app.notes && app.notes.store === original );
  check( 'review: the engine reports no problem on the filtered real questions', f.engine.problems.length === 0, JSON.stringify( f.engine.problems.slice( 0, 5 ) ) );
  res.count = f.count;
  res.dropped = f.dropped;
  check( 'review: hundreds of questions remain to ask', f.count > 300, f.count );
  const skip = new Set( app.section.review.skip_kinds );
  let attach = 0;
  for ( const q of f.engine.q.values() ) if ( skip.has( q.kind + '.' + q.template ) ) attach ++;
  check( 'review: no skipped kind (the attachment questions) is held by the engine', attach === 0, attach );
  const skipIds = app.section.review.skip_ids || [];
  check( 'review: every question on the skip list is in the file and none is asked', f.dropped.id === skipIds.length && skipIds.every( ( id ) => ! f.engine.q.has( id ) ), [ f.dropped.id, skipIds.length ] );
  // the filter is what keeps them out: without it the same file holds them
  const raw = f.questionsData.questions.filter( ( q ) => skip.has( q.kind + '.' + q.template ) ).length;
  const off = filterQuestions( f.questionsData, { skipKinds: [], facts: f.content.facts } );
  check( 'review: the file holds attachment questions, so the filter matters', raw > 50 && off.data.questions.some( ( q ) => skip.has( q.kind + '.' + q.template ) ), raw );
  let hidden = 0;
  for ( const q of f.engine.q.values() ) {
    for ( const id of [ q.fact, ...( q.kind === 'reveal' && q.template === 'identity' ? [] : q.facts || [] ), ...Object.values( q.why || {} ) ] ) {
      if ( id && f.content.facts.get( id )?.status !== 'cross_checked' ) hidden ++;
    }
  }
  check( 'review: every fact a question shows is cross-checked', hidden === 0, hidden );
  // Core landmarks first: a landmark outside the Core set is asked only with "Full detail"
  const outside = ( q ) => { const c = f.content.cards.get( q.item ); return !! c && c.type === 'landmark' && c.depth !== 'core'; };
  const core = filterQuestions( f.questionsData, { skipKinds: app.section.review.skip_kinds, skipIds: app.section.review.skip_ids, facts: f.content.facts, landmarks: 'core', cards: f.content.cards } );
  const full = filterQuestions( f.questionsData, { skipKinds: app.section.review.skip_kinds, skipIds: app.section.review.skip_ids, facts: f.content.facts, landmarks: 'all', cards: f.content.cards } );
  check( 'review: Core asks no landmark outside the Core set; Full detail asks them too',
    f.landmarks() === 'core' && f.count === core.data.questions.length && ! [ ...f.engine.q.values() ].some( outside ) &&
    full.data.questions.length > core.data.questions.length && full.data.questions.some( outside ), [ f.landmarks(), core.data.questions.length, full.data.questions.length ] );
  check( 'review: only reveal, multiple choice and fill are asked (name it and tap it come with pass 4)',
    [ ...f.engine.q.values() ].every( ( q ) => [ 'reveal', 'mcq', 'fill' ].includes( q.kind ) ) );
  check( 'review: a hyphen between words counts as a space', fold( 'gai chậu trước-trên' ) === fold( 'gai chậu trước trên' ) && fold( 'gai chau truoc–tren' ) === 'gai chau truoc tren' );

  // ---- a full day, by the panel, on a fresh store and a fake clock ----
  stage( 'review: a full day by the panel' );
  const c = clock();
  const mem = await openStore( { backend: 'memory', now: c.now } );
  f.useStore( mem, { now: c.now } );
  try {
    const p0 = f.runner.plan();
    check( 'review: day 1: ten new items, nothing due', p0.fresh.length === 10 && p0.due.length === 0 && p0.remaining === 0, JSON.stringify( { fresh: p0.fresh.length, due: p0.due.length } ) );
    await f.refreshDot();
    check( 'review: day 1: no dot for new items alone', f.dot.hidden === true );
    f.button.click();
    await until( () => vis( document.getElementById( 'review-start' ) ) );
    const panel = document.getElementById( 'review-panel' );
    check( 'review: the button opens the panel in the card\'s place', vis( panel ) && f.button.getAttribute( 'aria-expanded' ) === 'true' );
    check( 'review: the start line says what is due and what is new', panel.querySelector( '.rv-today' )?.textContent.includes( '10' ) );
    check( 'review: the mode switch shows names only by default', panel.querySelector( '.rv-seg-btn[data-mode="names"]' )?.getAttribute( 'aria-pressed' ) === 'true' );
    click( document.getElementById( 'review-start' ) );
    let answered = 0, kinds = new Set();
    for ( let i = 0; i < 20 && f.seq; i ++ ) {
      const q = panel.querySelector( '.rv-q' );
      if ( ! q ) break;
      kinds.add( q.dataset.kind );
      const show = q.querySelector( '.rv-show:not([hidden])' );
      if ( show && q.dataset.kind === 'reveal' ) show.click();
      const b = q.querySelector( '[data-mark="remembered"]' ) || q.querySelector( '.rv-option' );
      if ( b ) { b.click(); answered ++; }
      const next = q.querySelector( '.rv-next' );
      if ( ! next || next.hidden ) break;
      next.click();
      await wait( 20 );
    }
    res.day1 = { answered, kinds: [ ...kinds ] };
    check( 'review: day 1: the ten new items are shown first (reveal)', answered === 10 && kinds.size === 1 && kinds.has( 'reveal' ), JSON.stringify( res.day1 ) );
    const done = panel.querySelector( '.rv-done' );
    const tomorrow = shortDate( addDays( f.runner.today(), 1 ) );
    check( 'review: the end line gives the next review day as day/month', !! done && done.textContent.endsWith( ': ' + tomorrow ) && /^\d{1,2}\/\d{1,2}$/.test( tomorrow ), done && done.textContent );
    await Promise.all( [ mem.flush() ] );
    check( 'review: ten items are stored', mem.all().length === 10, mem.all().length );
    // day 2: the ten are due, the dot shows; the review asks them in another kind
    c.t += DAY;
    await f.refreshDot();
    check( 'review: day 2: the dot shows (items are due)', f.dot.hidden === false );
    const p1 = f.runner.plan();
    check( 'review: day 2: ten due and ten more new', p1.due.length === 10 && p1.fresh.length === 10, JSON.stringify( { due: p1.due.length, fresh: p1.fresh.length } ) );
    f.renderStart();
    click( document.getElementById( 'review-start' ) );
    let n2 = 0;
    const kinds2 = new Set();
    for ( let i = 0; i < 40 && f.seq; i ++ ) {
      const q = panel.querySelector( '.rv-q' );
      if ( ! q ) break;
      kinds2.add( q.dataset.kind );
      if ( q.dataset.kind === 'fill' ) {
        q.querySelector( '.rv-show' ).click();
      } else {
        const show = q.querySelector( '.rv-show:not([hidden])' );
        if ( show ) show.click();
        const b = q.querySelector( '[data-mark="remembered"]' ) || q.querySelector( '.rv-option' );
        if ( b ) b.click();
      }
      n2 ++;
      const next = q.querySelector( '.rv-next' );
      if ( next.hidden ) break;
      next.click();
      await wait( 20 );
    }
    res.day2 = { n2, kinds: [ ...kinds2 ] };
    check( 'review: day 2: twenty questions, and the due items come in a kind other than reveal', n2 === 20 && kinds2.size > 1, JSON.stringify( res.day2 ) );
    await f.refreshDot();
    check( 'review: day 2 done: the dot goes', f.dot.hidden === true );
    check( 'review: a question\'s landmark names are hidden while the panel is open', getComputedStyle( document.getElementById( 'landmark-labels' ) || document.body ).display === 'none' || ! document.getElementById( 'landmark-labels' ) );
    // the cap: after a missed month the plan never asks more than 40, and new items pause
    c.t += 30 * DAY;
    for ( let d = 0; d < 6; d ++ ) {
      const s = f.runner.review();
      while ( s.current() ) { const v = s.current(); s.answer( v.kind === 'fill' ? { show: true } : v.kind === 'mcq' ? { pick: v.options[ 0 ].key } : { mark: 'remembered' } ); s.next(); }
      c.t += DAY;
    }
    await mem.flush();
    c.t += 40 * DAY;
    const p2 = f.runner.plan();
    res.cap = { dueNow: p2.dueNow, due: p2.due.length, remaining: p2.remaining, paused: p2.paused, list: p2.list.length };
    check( 'review: after a missed month: at most 40 to review and new items pause', p2.dueNow > 40 && p2.remaining === 40 && p2.paused === true && p2.list.length === 40, JSON.stringify( res.cap ) );

    // ---- save to a file, a clear store, load: the same plan ----
    stage( 'review: a file round trip' );
    const exp = mem.exportFile();
    const fresh = await openStore( { backend: 'memory', now: c.now } );
    const loaded = await fresh.loadText( exp.text );
    check( 'review: the progress file loads into an empty store', loaded.ok === true && loaded.added > 0, JSON.stringify( loaded ) );
    const pa = f.runner.plan();
    f.useStore( fresh, { now: c.now } );
    const pb = f.runner.plan();
    check( 'review: the same plan after save, clear and load', JSON.stringify( [ pa.due, pa.fresh, pa.remaining, pa.nextReview ] ) === JSON.stringify( [ pb.due, pb.fresh, pb.remaining, pb.nextReview ] ) );
    // the notes' loader names a damaged or hand-edited file load_bad and changes nothing
    if ( app.notes && app.notes.notes && typeof app.notes.notes.loadText === 'function' ) {
      const empty = await openStore( { backend: 'memory', now: c.now } );
      const bad1 = await app.notes.notes.loadText( exp.text.slice( 0, exp.text.length >> 1 ), empty );
      const edited = JSON.parse( exp.text );
      const rec = edited.items && edited.items[ 0 ];
      if ( rec && rec.events && rec.events[ 0 ] ) rec.events[ 0 ].ok = 'yes';
      const bad2 = await app.notes.notes.loadText( JSON.stringify( edited ), empty );
      check( 'review: a damaged file is refused with load_bad', ( bad1.lines || [] ).includes( 'load_bad' ) && bad1.ok === false, JSON.stringify( bad1 ) );
      check( 'review: a hand-edited file is refused with load_bad', ( bad2.lines || [] ).includes( 'load_bad' ) && bad2.ok === false, JSON.stringify( bad2 ) );
      check( 'review: nothing was added by the refused files', empty.all().length === 0 );
    }
    f.close();
  } finally {
    f.useStore( original );
  }

  // ---- the database refused at open: storage_none, the page works, and it writes when it is back ----
  stage( 'review: the database refused at open' );
  const dbName = 'study-selftest-' + Date.now();
  const gate = { broken: true };
  const factory = { open: ( ...a ) => { if ( gate.broken ) throw new Error( 'refused for the test' ); return indexedDB.open( dbName, ...a.slice( 1 ) ); }, deleteDatabase: ( n ) => indexedDB.deleteDatabase( n ) };
  const c2 = clock();
  const weak = await openStore( { indexedDB: factory, name: dbName, now: c2.now, openMs: 300, retryMs: 300 } );
  f.useStore( weak, { now: c2.now } );
  try {
    check( 'review: the store fell back to memory', weak.status().fallback === true, JSON.stringify( weak.status() ) );
    f.button.click();
    await until( () => vis( document.getElementById( 'review-start' ) ) );
    click( document.getElementById( 'review-start' ) );
    const panel = document.getElementById( 'review-panel' );
    panel.querySelector( '[data-mark="remembered"]' )?.click();
    await until( () => weak.status().notSaved );
    f.syncStorageLine();
    check( 'review: storage_none shows while her answer is not on the device', vis( document.getElementById( 'review-storage-none' ) ) && document.getElementById( 'review-storage-none' ).textContent === t( 'storage_none' ) );
    check( 'review: the page still works (the next question is offered)', !! panel.querySelector( '.rv-next:not([hidden])' ) );
    gate.broken = false;
    await weak.flush();
    f.syncStorageLine();
    check( 'review: when the database is back the answer is written and the line goes', weak.status().notSaved === false && ! document.getElementById( 'review-storage-none' ), JSON.stringify( weak.status() ) );
    // the review never closes her store (close() is final: nothing could be saved after it)
    let closed = 0;
    const realClose = weak.close.bind( weak );
    weak.close = () => { closed ++; return realClose(); };
    f.close();
    f.button.click();
    f.close();
    check( 'review: opening and closing the panel never closes the store', closed === 0 );
    weak.close = realClose;
  } finally {
    f.close();
    f.useStore( original );
    try { weak.close(); } catch ( e ) { /* closed */ }
    try { indexedDB.deleteDatabase( dbName ); } catch ( e ) { /* gone */ }
  }

  // ---- answers survive a reload: a real database, closed and opened again ----
  stage( 'review: answers survive a reload' );
  const name2 = 'study-selftest-r-' + Date.now();
  const c3 = clock();
  const s1 = await openStore( { name: name2, now: c3.now } );
  f.useStore( s1, { now: c3.now } );
  try {
    const seq = f.runner.review();
    for ( let i = 0; i < 3 && seq.current(); i ++ ) { const w = seq.answer( { mark: 'remembered' } ).write; if ( w ) await w; seq.next(); }
    const before = JSON.stringify( f.runner.plan().due ) + s1.all().length;
    s1.close();
    const s2 = await openStore( { name: name2, now: c3.now } );
    f.useStore( s2, { now: c3.now } );
    const after = JSON.stringify( f.runner.plan().due ) + s2.all().length;
    check( 'review: three answers survive closing and opening the database', s2.all().length === 3 && before === after, before + ' / ' + after );
    s2.close();
  } finally {
    f.useStore( original );
    try { indexedDB.deleteDatabase( name2 ); } catch ( e ) { /* gone */ }
  }

  // ---- the Questions tab and the Display menu ----
  stage( 'review: the Questions tab' );
  const part = [ ...app.viewer.parts.keys() ].find( ( id ) => /^femur/.test( id ) );
  app.pickFromList( part );
  await until( () => document.getElementById( 'card-tab-questions' ) && vis( document.getElementById( 'card-tab-questions' ) ) );
  app.sectionCard.showTab( 'questions' );
  const tabPanel = document.getElementById( 'card-panel-questions' );
  await until( () => tabPanel.querySelector( '.rv-q' ) );
  check( 'review: the femur\'s Questions tab shows its first question with a count', !! tabPanel.querySelector( '.rv-q' ) && /^1 \/ \d+$/.test( tabPanel.querySelector( '.rv-count' )?.textContent || '' ) );
  app.sectionCard.showTab( 'overview' );
  check( 'review: leaving the tab gives the landmark names back', ! document.body.classList.contains( 'rv-hide-names' ) );
  const menu = document.getElementById( 'display-menu' );
  app.menu.open?.();
  await wait( 50 );
  const fits = ! vis( menu ) || menu.scrollHeight <= menu.clientHeight + 1 || [ 'auto', 'scroll' ].includes( getComputedStyle( menu ).overflowY );
  check( 'review: the Display menu fits or scrolls', fits, menu.scrollHeight + ' / ' + menu.clientHeight );
  app.menu.close?.();
  check( 'review: the progress store was left as it was', f.store === original && app.notes.store === original );
}
