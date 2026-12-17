// Self-test cases of the daily review "Ôn tập" and the Questions tab (lean 1b plan, pass 3).
// The cases use their own stores (memory, or a throw-away IndexedDB database), so the notes'
// cases that run after them find her progress store as it was.
import { fold } from './questions.js';
import { openStore } from './store.js';
import { filterQuestions, shortDate } from './progress.js';
import { addDays } from './review.js';
import { fill, t, textIn } from './i18n.js';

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
// an answer to any asked kind, through the question's own box (the first option, a typed 'x', a
// miss tap); true when one was given
const MISS = { part: 'none', landmark: null, dist: null, anchor: null, area: null };
function answerBox( q ) {
  const k = q.dataset.kind;
  if ( k === 'point_it' ) { q.tapAnswer( MISS ); return true; }
  if ( k === 'choose_all' ) { q.querySelector( '.rv-multi .rv-option' ).click(); q.querySelector( '.rv-check' ).click(); return true; }
  const b = q.querySelector( '.rv-option' );
  if ( b ) { b.click(); return true; }
  const form = q.querySelector( '.rv-form' );
  if ( form ) { form.querySelector( '.rv-input' ).value = 'x'; form.requestSubmit(); return true; }
  return false;
}
// the same through the engine: a response for a view of any asked kind
function respFor( v ) {
  if ( v.kind === 'fill' ) return { show: true };
  if ( v.kind === 'point_it' ) return { tap: MISS };
  if ( v.kind === 'true_false' ) return { pick: true };
  if ( v.kind === 'choose_all' ) return { picks: [ v.options[ 0 ].key ] };
  if ( v.options ) return { pick: v.options[ 0 ].key };
  return { typed: 'x' };
}

// brief 41: the ids each region's review cases use (the arm runs the leg's cases on its own bones)
const RV_IDS = {
  lower_limb: {
    bone: 'femur', lm: 'femur.greater_trochanter', lmWords: 'the greater trochanter', sel: 'tibia', hide: 'calcaneus',
    targets: [ [ 'femur', 'femur.head' ], [ 'calcaneus', 'calcaneus.tuberosity' ], [ 'tibia', 'tibia.tibial_tuberosity' ] ],
    covered: 'femur.head', coveredWords: 'the femoral head (covered by the hip bone)', tapWords: 'one on the heel, one covered',
    named: 'patella', namedVi: 'bánh chè', namedWords: 'the patella asked by name is seen, not hidden behind the femur and tibia',
  },
  upper_limb: {
    bone: 'humerus', lm: 'humerus.greater_tubercle', lmWords: 'the greater tubercle', sel: 'radius', hide: 'scaphoid',
    targets: [ [ 'ulna', 'ulna.radial_notch' ], [ 'scaphoid', 'scaphoid.tubercle' ], [ 'radius', 'radius.styloid_process' ] ],
    covered: 'ulna.radial_notch', coveredWords: 'the radial notch (covered by the head of the radius)', tapWords: 'one on the wrist, one covered',
    named: 'clavicle', namedVi: 'xương đòn', namedWords: 'the clavicle asked by name is seen, not hidden behind other bones',
  },
  // the spine (lead integration 2026-12-15). Its bones have no name question yet (their Vietnamese names are drafts:
  // make_questions F4 holds a typed bone name), so the bone-by-name case is skipped there and says so.
  vertebral_column: {
    // (a vertebra has no question of its own, only its landmarks: the sacrum is the bone a part round can pick)
    // Asked kinds: no fill (none made: the Vietnamese names are drafts, make_questions F4) and no "choose all" (the
    // vertebrae share their landmark names, so no name says which bone it is on: questions.js derive)
    kinds: [ 'mcq', 'name_it', 'point_it', 'true_false' ],
    bone: 'sacrum', lm: 'sacrum.promontory', lmWords: 'the promontory', sel: 'vertebra_l5', hide: 'coccyx',
    targets: [ [ 'atlas', 'atlas.facet_for_dens' ], [ 'sacrum', 'sacrum.apex' ], [ 'vertebra_l3', 'vertebra_l3.transverse_process' ] ],
    covered: 'atlas.facet_for_dens', coveredWords: 'the facet for the dens (covered by the dens of the axis)', tapWords: 'one on the sacrum, one covered',
    named: null,
  },
  // the ribcage (brief 62): no bone name question yet (its Vietnamese names are drafts), so as on the spine
  thorax: {
    bone: 'rib_1', lm: 'rib_1.scalene_tubercle', lmWords: 'the scalene tubercle', sel: 'sternum_body', hide: 'xiphoid_process',
    targets: [ [ 'rib_6', 'rib_6.tubercle' ], [ 'rib_1', 'rib_1.scalene_tubercle' ], [ 'manubrium', 'manubrium.jugular_notch' ] ],
    covered: 'rib_6.head', coveredWords: 'the head of the sixth rib (covered by the cage in front)', tapWords: 'one on the first rib, one covered',
    named: null,
    // its file: 208 questions, 85 asked at Core; no landmark name question and one "choose all" (make_questions
    // finds too few same-rib distractors and refuses typed answers while the Vietnamese names are drafts)
    minCount: 80, lmNamed: false, allsMin: 1,
    kinds: [ 'name_it', 'point_it', 'choose_all' ],
  },
  // the pelvis view (2026-12-17): the hip bone's, the sacrum's and the coccyx's questions from their homes, and the
  // pelvis-wide items' own (tap it, which one is highlighted); no bone name question (its options were leg bones)
  pelvis: {
    bone: 'hip_bone', lm: 'hip_bone.ischial_spine', lmWords: 'the ischial spine', sel: 'sacrum', hide: 'coccyx',
    targets: [ [ 'hip_bone', 'hip_bone.ischial_tuberosity' ], [ 'sacrum', 'sacrum.apex' ], [ 'hip_bone', 'hip_bone.anterior_superior_iliac_spine' ] ],
    covered: 'sacrum.auricular_surface', coveredWords: 'the auricular surface of the sacrum (covered by the hip bones)', tapWords: 'two on the hip bone, one on the sacrum',
    named: null,
    kinds: [ 'mcq', 'name_it', 'point_it', 'true_false', 'fill' ],
  },
  // the trunk view (brief 64): the spine's and the ribcage's questions together (the union of both files)
  // (the targets are landmarks no bone of either member covers: with the column in place the tubercle of a rib lies
  // against its vertebra's transverse process, so the review rightly asks it on its rib alone; the spine's landmark
  // has the name question the ribcage's do not have yet; the ribcage alone makes "choose all": one)
  trunk_view: {
    bone: 'sacrum', lm: 'sacrum.promontory', lmWords: 'the promontory', sel: 'sternum_body', hide: 'xiphoid_process',
    targets: [ [ 'sacrum', 'sacrum.apex' ], [ 'atlas', 'atlas.facet_for_dens' ], [ 'rib_1', 'rib_1.scalene_tubercle' ] ],
    covered: 'atlas.facet_for_dens', coveredWords: 'the facet for the dens (covered by the dens of the axis)', tapWords: 'one on the sacrum, one covered, one on a rib',
    named: null, allsMin: 1,
    kinds: [ 'mcq', 'name_it', 'point_it', 'true_false', 'choose_all' ],
  },
};
// a model part of a content bone: the bone itself (a midline part such as a vertebra) or its side twin (femur_r)
const ofBone = ( id, bone ) => id === bone || id.startsWith( bone + '_' );
let RV = RV_IDS.lower_limb;

export async function runCases( app, { check, stage, out } ) {
  RV = RV_IDS[ app.section.id ] || RV_IDS.lower_limb;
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
  // (brief 41: the arm has fewer questions than the leg today, 273 at Core)
  // (brief 62: the ribcage's file is smaller, RV.minCount)
  check( 'review: hundreds of questions remain to ask', f.count > ( RV.minCount ?? ( app.section.id === 'lower_limb' ? 300 : 200 ) ), f.count );
  const skip = new Set( app.section.review.skip_kinds );
  let attach = 0;
  for ( const q of f.engine.q.values() ) if ( skip.has( q.kind + '.' + q.template ) ) attach ++;
  check( 'review: no skipped kind (the attachment questions) is held by the engine', attach === 0, attach );
  const skipIds = app.section.review.skip_ids || [];
  check( 'review: every question on the skip list is in the file and none is asked', f.dropped.id === skipIds.length && skipIds.every( ( id ) => ! f.engine.q.has( id ) ), [ f.dropped.id, skipIds.length ] );
  // the filter is what keeps them out: without it the same file holds them
  const raw = f.questionsData.questions.filter( ( q ) => skip.has( q.kind + '.' + q.template ) ).length;
  const off = filterQuestions( f.questionsData, { skipKinds: [], facts: f.content.facts } );
  if ( app.section.id === 'lower_limb' ) check( 'review: the file holds attachment questions, so the filter matters', raw > 50 && off.data.questions.some( ( q ) => skip.has( q.kind + '.' + q.template ) ), raw );
  // (brief 41: the arm's file was made with no attachment question at all, PLAN 5.5)
  else check( 'review: the file holds no attachment question (none were made for this region)', raw === 0 && ! off.data.questions.some( ( q ) => skip.has( q.kind + '.' + q.template ) ), raw );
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
  const asked = new Set( [ ...f.engine.q.values() ].map( ( q ) => q.kind ) );
  // no "Remembered / Not yet" reveal (his word, 2026-12-15): six kinds that test her, true/false
  // and "choose all" made from the file's questions
  const KINDS = RV.kinds || [ 'mcq', 'fill', 'name_it', 'point_it', 'true_false', 'choose_all' ];
  check( 'review: the ' + ( KINDS.length === 6 ? 'six' : 'region\'s ' + KINDS.length ) + ' kinds are asked and no reveal',
    KINDS.every( ( k ) => asked.has( k ) ) && asked.size === KINDS.length, [ ...asked ] );
  const tfs = [ ...f.engine.q.values() ].filter( ( q ) => q.kind === 'true_false' );
  check( 'review: each true/false is its multiple choice question with one of its options, true only for its answer',
    ( RV.kinds && ! RV.kinds.includes( 'true_false' ) ? tfs.length === 0 : tfs.length > 100 ) && tfs.every( ( q ) => { const b = f.engine.question( q.base ); return !! b && b.options.includes( q.claim ) && q.answer === ( q.claim === f.engine.answerOf( b ) ); } ), tfs.length );
  const alls = [ ...f.engine.q.values() ].filter( ( q ) => q.kind === 'choose_all' );
  const onBone = ( k, bone ) => f.engine.item( k )?.part === bone;
  check( 'review: each "choose all" offers landmarks of its bone as right and of other bones as wrong',
    ( RV.kinds && ! RV.kinds.includes( 'choose_all' ) ? alls.length === 0 : alls.length >= ( RV.allsMin ?? ( app.section.id === 'lower_limb' ? 3 : 2 ) ) ) && alls.every( ( q ) => q.right.length >= 2 && q.options.every( ( k ) => q.right.includes( k ) === onBone( k, q.item ) ) ), alls.length );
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
    check( 'review: opening the panel moves keyboard focus into it', panel.contains( document.activeElement ), document.activeElement && ( document.activeElement.id || document.activeElement.className ) );
    check( 'review: the start line says what is due and what is new', panel.querySelector( '.rv-today' )?.textContent.includes( '10' ) );
    check( 'review: the mode switch shows names only by default', panel.querySelector( '.rv-seg-btn[data-mode="names"]' )?.getAttribute( 'aria-pressed' ) === 'true' );
    click( document.getElementById( 'review-start' ) );
    let answered = 0, kinds = new Set();
    for ( let i = 0; i < 20 && f.seq; i ++ ) {
      const q = panel.querySelector( '.rv-q' );
      if ( ! q ) break;
      kinds.add( q.dataset.kind );
      if ( answerBox( q ) ) answered ++;
      const next = q.querySelector( '.rv-next' );
      if ( ! next || next.hidden ) break;
      next.click();
      await wait( 20 );
    }
    res.day1 = { answered, kinds: [ ...kinds ] };
    check( 'review: day 1: the ten new items are asked, never with a reveal', answered === 10 && ! kinds.has( 'reveal' ), JSON.stringify( res.day1 ) );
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
    let dunno = null, focusLost = 0;
    for ( let i = 0; i < 40 && f.seq; i ++ ) {
      const q = panel.querySelector( '.rv-q' );
      if ( ! q ) break;
      kinds2.add( q.dataset.kind );
      if ( q.dataset.kind === 'fill' ) q.querySelector( '.rv-show' ).click();
      else if ( q.dataset.kind === 'point_it' && ! dunno ) {
        // "I don't know, show me" (F55): counted wrong, the place shown, Next offered
        const b = q.querySelector( '.rv-dunno' );
        dunno = { button: !! b };
        if ( b ) {
          b.click();
          await wait( 100 );
          const vd = q.querySelector( '.rv-verdict' );
          dunno.verdict = vd && vd.className; dunno.text = vd && vd.textContent; dunno.gone = ! q.querySelector( '.rv-dunno' );
          dunno.wrong = f.seq && f.seq._cur && f.seq._cur.verdict ? f.seq._cur.verdict.ok === false : null;
        }
      }
      else answerBox( q );
      n2 ++;
      const next = q.querySelector( '.rv-next' );
      if ( next.hidden ) break;
      // a keyboard user presses Next: focus stays in the panel, on the next question (F56)
      next.focus();
      next.click();
      await wait( 20 );
      if ( f.seq && ! panel.contains( document.activeElement ) ) focusLost ++;
    }
    res.day2 = { n2, kinds: [ ...kinds2 ], dunno, focusLost };
    check( 'review: "I don\'t know, show me" on a tap-it question counts as wrong and shows the answer',
      !! dunno && dunno.button && /\bno\b/.test( dunno.verdict || '' ) && dunno.text === t( 'q_wrong' ) && dunno.gone && dunno.wrong === true, JSON.stringify( dunno ) );
    check( 'review: keyboard focus stays in the panel from one question to the next', focusLost === 0, focusLost );
    check( 'review: day 2: twenty questions in more than one kind', n2 === 20 && kinds2.size > 1, JSON.stringify( res.day2 ) );
    await f.refreshDot();
    check( 'review: day 2 done: the dot goes', f.dot.hidden === true );
    check( 'review: a question\'s landmark names are hidden while the panel is open', getComputedStyle( document.getElementById( 'landmark-labels' ) || document.body ).display === 'none' || ! document.getElementById( 'landmark-labels' ) );
    // the cap: after a missed month the plan never asks more than 40, and new items pause
    c.t += 30 * DAY;
    for ( let d = 0; d < 6; d ++ ) {
      const s = f.runner.review();
      while ( s.current() ) { const v = s.current(); s.answer( respFor( v ) ); s.next(); }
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
    answerBox( panel.querySelector( '.rv-q' ) );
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
    for ( let i = 0; i < 3 && seq.current(); i ++ ) { const w = seq.answer( respFor( seq.current() ) ).write; if ( w ) await w; seq.next(); }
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
  const part = [ ...app.viewer.parts.keys() ].find( ( id ) => ofBone( id, RV.bone ) );
  app.pickFromList( part );
  await until( () => document.getElementById( 'card-tab-questions' ) && vis( document.getElementById( 'card-tab-questions' ) ) );
  app.sectionCard.showTab( 'questions' );
  const tabPanel = document.getElementById( 'card-panel-questions' );
  await until( () => tabPanel.querySelector( '.rv-q' ) );
  check( 'review: the ' + RV.bone + '\'s Questions tab shows its first question with a count', !! tabPanel.querySelector( '.rv-q' ) && /^1 \/ \d+$/.test( tabPanel.querySelector( '.rv-count' )?.textContent || '' ) );
  app.sectionCard.showTab( 'overview' );
  await wait( 0 );
  check( 'review: leaving the tab gives the landmark names back', ! document.body.classList.contains( 'rv-hide-names' ) );
  const menu = document.getElementById( 'display-menu' );
  app.menu.open?.();
  await wait( 50 );
  const fits = ! vis( menu ) || menu.scrollHeight <= menu.clientHeight + 1 || [ 'auto', 'scroll' ].includes( getComputedStyle( menu ).overflowY );
  check( 'review: the Display menu fits or scrolls', fits, menu.scrollHeight + ' / ' + menu.clientHeight );
  app.menu.close?.();
  check( 'review: the progress store was left as it was', f.store === original && app.notes.store === original );
  await namedHighlight( app, f, { check, stage, out: res } );
  await pass4( app, f, original, { check, stage, out: res } );
  check( 'review: the progress store was left as it was after pass 4', f.store === original && app.notes.store === original );
  await passExam( app, f, original, { check, stage, out: res } );
  check( 'review: the progress store was left as it was after the mock exam', f.store === original && app.notes.store === original );
  await passDashBack( app, f, original, { check, stage, out: res } );
  check( 'review: the progress store was left as it was after the dashboard return cases', f.store === original && app.notes.store === original );
  // a landmark open on its card before the panel is open again after it
  stage( 'review: an open landmark comes back' );
  // (brief 62: a side part's landmark: the card's content id opens the right side's entry)
  const lmId = app.landmarks.byId.has( RV.lm ) ? RV.lm : ( app.landmarks.byCard.get( RV.lm ) || [] )[ 0 ]?.id;
  const mem2 = await openStore( { backend: 'memory', now: clock().now } );
  f.useStore( mem2 );
  try {
    if ( app.landmarks.select( lmId, { source: 'list' } ) ) {
      await settled( app.viewer );
      f.openPanel();
      f.begin();
      await wait( 300 );
      answerBox( document.querySelector( '#review-panel .rv-q' ) );
      f.close();
      await wait( 100 );
      check( 'review: closing the panel opens the landmark she had open', app.landmarks.active === lmId && app.viewer.selected === app.landmarks.byId.get( lmId ).part, app.landmarks.active );
    } else check( 'review: ' + RV.lmWords + ' can be opened', false );
  } finally {
    if ( f.open ) f.close();
    f.useStore( original );
  }
}

// ---- the mock exam (exam.js): every kind mixed, no answer shown, answers stored as 'exam',
// a score and the misses at the end, the time limit ----
async function passExam( app, f, original, { check, stage, out } ) {
  stage( 'review: the mock exam' );
  const res = out.exam = {};
  const c = clock();
  const P = '#review-panel ';
  const mem = await openStore( { backend: 'memory', now: c.now } );
  f.useStore( mem, { now: c.now } );
  try {
    if ( ! f.open ) f.openPanel();
    f.renderStart();
    const startBtn = document.getElementById( 'exam-start' );
    check( 'exam: the start page offers the mock exam (20, 40 or 60 questions)', !! startBtn && ! startBtn.disabled && document.querySelectorAll( P + '.rv-exam [data-count]' ).length === 3 );
    click( startBtn );
    await wait( 50 );
    const kinds = {};
    for ( const st of f.seq.steps ) kinds[ st.q.kind ] = ( kinds[ st.q.kind ] || 0 ) + 1;
    const items = new Set( f.seq.steps.map( ( st ) => st.id ) );
    res.kinds = kinds;
    check( 'exam: 20 questions, all ' + ( RV.kinds ? RV.kinds.length : 'six' ) + ' kinds and no reveal, never two on one item', f.seq.total === 20 && Object.keys( kinds ).length === ( RV.kinds ? RV.kinds.length : 6 ) && ! kinds.reveal && items.size === 20, JSON.stringify( kinds ) );
    check( 'exam: the time left shows (15 minutes for 20)', /1[45]:\d\d/.test( document.getElementById( 'exam-clock' )?.textContent || '' ), document.getElementById( 'exam-clock' )?.textContent );
    let leaks = [], answered = 0, skipped = 0;
    for ( let i = 0; i < 25 && f.seq; i ++ ) {
      const q = document.querySelector( P + '.rv-q' );
      if ( ! q ) break;
      const k = q.dataset.kind;
      if ( q.querySelector( '.rv-verdict, .rv-answer, .rv-why, .rv-fact, .right, .wrong' ) ) leaks.push( k + ' shows an answer before it is answered' );
      if ( i % 5 === 4 ) { click( q.querySelector( '.rv-skip' ) ); skipped ++; await wait( 20 ); continue; }
      if ( k === 'reveal' ) {
        leaks.push( 'a reveal is asked' );
        break;
      } else if ( k === 'true_false' ) {
        click( q.querySelector( '.rv-tf .rv-option' ) );
      } else if ( k === 'choose_all' ) {
        click( q.querySelector( '.rv-multi .rv-option' ) ); click( q.querySelector( '.rv-check' ) );
      } else if ( k === 'mcq' || k === 'name_it' ) {
        const o = q.querySelector( '.rv-option' );
        if ( o ) click( o ); else { q.querySelector( '.rv-input' ).value = 'x'; q.querySelector( '.rv-form' ).requestSubmit(); }
      } else if ( k === 'fill' ) {
        if ( q.querySelector( '.rv-show' ) ) leaks.push( 'fill has Show answer' );
        q.querySelector( '.rv-input' ).value = 'abc'; q.querySelector( '.rv-form' ).requestSubmit();
      } else if ( k === 'point_it' ) {
        q.tapAnswer( { part: 'none', landmark: null, dist: null, anchor: null, area: null } );
      }
      if ( k !== 'name_it' && k !== 'point_it' && f.engine.question( q.dataset.qid )?.template !== 'identity' && ( app.landmarks.relationPaint?.review || app.viewer.selected ) ) leaks.push( k + ' marks its part on the model' );
      answered ++;
      await wait( 20 );
      // right or wrong at once after the answer (his word, 2026-12-15), and the live score counts it
      if ( ! q.querySelector( '.rv-verdict' ) ) leaks.push( k + ' shows no right or wrong after the answer' );
      const liveWant = fill( t( 'q_live' ), { right: f.live.right, n: answered } );
      if ( document.getElementById( 'rv-live' )?.textContent !== liveWant || f.live.n !== answered ) leaks.push( k + ' live score ' + document.getElementById( 'rv-live' )?.textContent + ' / ' + liveWant );
      const n = q.querySelector( '.rv-next' );
      if ( n.hidden ) { leaks.push( k + ' stuck' ); break; }
      click( n );
      await wait( 20 );
    }
    res.leaks = leaks;
    check( 'exam: no answer or hint before an answer; right or wrong at once after it, with the live score', ! leaks.length, JSON.stringify( leaks ) );
    const result = document.getElementById( 'exam-result' );
    const score = document.getElementById( 'exam-score' )?.textContent || '';
    const rows = result ? result.querySelectorAll( '.rv-misses li' ).length : 0;
    const right = Number( ( score.match( /\d+/ ) || [ - 1 ] )[ 0 ] );
    res.end = { score, rows, answered, skipped };
    check( 'exam: at the end a score and the list of misses and unanswered questions', !! result && rows === 20 - right && result.querySelectorAll( '.rv-misses li.skipped' ).length === skipped, JSON.stringify( res.end ) );
    const srcs = {};
    for ( const r of mem.all() ) for ( const e of r.events || [] ) srcs[ e.src ] = ( srcs[ e.src ] || 0 ) + 1;
    check( 'exam: each answer is stored with src exam, a skipped question stores nothing', srcs.exam === answered && Object.keys( srcs ).length === 1, JSON.stringify( srcs ) );
    // the result stays up when the store is flushed or the dot refreshed
    await f.refreshDot();
    check( 'exam: the result stays on the panel after the dot refreshes', !! document.getElementById( 'exam-result' ) );
    // the daily review's end page stays too (it was replaced by the start page after the flush)
    f.end();
    await f.refreshDot();
    check( 'review: the end page stays after the dot refreshes', !! f.body.querySelector( '.rv-end' ) );
    f.renderStart();
    const backStart = document.getElementById( 'exam-start' );
    click( backStart );
    await wait( 30 );
    f.finishExam( false );
    await wait( 30 );
    // the time limit (his word, 2026-12-16): past the time the exam goes on, says the time is up and
    // counts the time over; handed in, it lists every question as unanswered and says the time ran out
    click( document.getElementById( 'exam-again' ) );
    await wait( 30 );
    f.exam.ends = Date.now() - 1;
    f.tickExam();
    await wait( 30 );
    check( 'exam: past the time it goes on, with a time-up notice and the time over counted', !! f.exam && !! document.getElementById( 'exam-over' ) && document.getElementById( 'exam-clock' )?.classList.contains( 'over' ), document.getElementById( 'exam-clock' )?.textContent );
    f.finishExam( false );
    await wait( 30 );
    const up = document.getElementById( 'exam-result' );
    check( 'exam: handed in after the time, every question listed as unanswered and the time-up line shown', !! up && up.querySelectorAll( '.rv-misses li.skipped' ).length === 20 && ! f.exam && up.textContent.includes( t( 'exam_time_up' ) ), up && up.textContent.slice( 0, 60 ) );
    // closing the panel mid-exam stops its clock
    click( document.getElementById( 'exam-again' ) );
    await wait( 30 );
    f.close();
    check( 'exam: closing the panel stops the exam', ! f.exam && ! f.seq );
    // ---- "Study one part" (his word, 2026-12-15): a region or one bone, studied or tested alone ----
    stage( 'review: study one part' );
    f.openPanel();
    await wait( 30 );
    const pick = document.getElementById( 'part-pick' );
    check( 'part: the start page offers regions and bones to pick, none picked at first', !! pick && pick.querySelectorAll( 'optgroup' ).length === 2 && pick.value === '' && document.getElementById( 'part-study' )?.disabled === true && document.getElementById( 'part-test' )?.disabled === true, pick && pick.options.length );
    pick.value = 'bone:' + RV.bone;
    pick.dispatchEvent( new Event( 'change' ) );
    await wait( 20 );
    const fem = new Set( f.engine.partItems( 'bone:' + RV.bone ) );
    const counts = document.getElementById( 'part-counts' )?.textContent || '';
    check( 'part: picking the ' + RV.bone + ' shows its counts and keeps the choice', counts.startsWith( String( fem.size ) ) && f.saved.focus === 'bone:' + RV.bone && document.getElementById( 'part-pick' ).value === 'bone:' + RV.bone, counts );
    click( document.getElementById( 'part-study' ) );
    await wait( 30 );
    let outside = 0, asked = 0;
    for ( let i = 0; i < 25 && f.seq; i ++ ) {
      const q = document.querySelector( P + '.rv-q' );
      if ( ! q ) break;
      if ( ! fem.has( f.seq.current().item ) ) outside ++;
      answerBox( q );
      asked ++;
      await wait( 20 );
      const n = q.querySelector( '.rv-next' );
      if ( ! n || n.hidden ) break;
      click( n );
      await wait( 20 );
    }
    res.part = { asked, outside };
    check( 'part: a study round asks only the ' + RV.bone + ', then shows its score and "study again"', asked > 0 && ! outside && ! f.seq && !! document.getElementById( 'part-again' ) && !! f.body.querySelector( '.rv-end .rv-score' ), JSON.stringify( res.part ) );
    const srcs2 = new Set();
    for ( const r of mem.all() ) for ( const e of r.events || [] ) srcs2.add( e.src );
    check( 'part: its answers are stored with src study', srcs2.has( 'study' ), [ ...srcs2 ].join() );
    f.renderStart();
    click( document.getElementById( 'part-test' ) );
    await wait( 30 );
    check( 'part: the test on one part asks only its items, timed like the mock exam', !! f.exam && f.seq.src === 'exam' && f.seq.total > 0 && f.seq.steps.every( ( x ) => fem.has( x.id ) ) && !! document.getElementById( 'exam-clock' ), f.seq && f.seq.total );
    f.finishExam( false );
    await wait( 30 );
    click( document.getElementById( 'exam-again' ) );
    await wait( 30 );
    check( 'part: "take another" tests the same part again', !! f.exam && f.seq.steps.every( ( x ) => fem.has( x.id ) ) );
    f.close();
    f.saved.focus = null;
    f.writeSettings();
  } finally {
    if ( f.open ) f.close();
    f.useStore( original );
  }
}

// ---- pass 4: name it and tap it on the model, and the view put back ----
// the framing has ended (no flight, no glide)
async function settled( v ) { await until( () => ! v.tween, 4000 ); await wait( 400 ); }
// a client point whose tap the engine judges right for the target (or, wrong: a tap on another
// bone or far from it); null if none shows
function tapPoint( f, target, want ) {
  const v = f.viewer;
  const r = v.canvas.getBoundingClientRect();
  let best = null;
  for ( let y = r.top + 4; y < r.bottom; y += 6 ) {
    for ( let x = r.left + 4; x < r.right; x += 6 ) {
      const el = document.elementFromPoint( x, y );
      if ( el !== v.canvas ) continue;
      const tap = f.model.tapAt( x, y, target );
      if ( ! tap ) continue;
      const v2 = f.engine.judge( f.engine.q.get( 'point_it.identity:' + target ) || [ ...f.engine.q.values() ].find( ( q ) => q.kind === 'point_it' && q.item === target ), { tap } );
      if ( want === v2.ok ) {
        const score = want ? ( tap.area ? 0 : tap.dist ) : - ( tap.dist || 0 );
        if ( ! best || score < best.score ) best = { x, y, tap, score };
      }
    }
  }
  return best;
}
async function askItem( f, bone, item, kind ) {
  const seq = f.runner.tab( bone );
  let i = 0;
  while ( seq.current() && ! ( seq.current().kind === kind && seq.current().item === item ) && i < 400 ) { seq.next(); i ++; }
  if ( ! seq.current() ) return null;
  f.seq = seq;
  f.showCurrent();
  await settled( f.viewer );
  return seq.current();
}
// ---- a "name it" question says it asks about the HIGHLIGHTED area, and the highlight shows ----
// every name-it prompt key (and the identity prompts that reuse them) names the highlight in both
// languages; every landmark asked by name has its region painted on the model and the camera
// frames it. A landmark with no region would be asked with nothing to look at: none must exist.
async function namedHighlight( app, f, { check, stage, out } ) {
  stage( 'review: name it says highlighted, and the highlight shows' );
  const keys = [ 'q_name_it', 'q_name_it_bone', 'q_name_it_group' ];
  const bad = [];
  for ( const k of keys ) {
    if ( ! /tô sáng/i.test( textIn( k, 'vi' ) ) ) bad.push( k + ' vi' );
    if ( ! /highlighted/i.test( textIn( k, 'en' ) ) ) bad.push( k + ' en' );
  }
  const used = new Set();
  for ( const q of f.engine.q.values() ) { const v = f.engine.view( q, {} ); if ( v && v.prompt && /^q_name_it/.test( v.prompt ) ) used.add( v.prompt ); }
  for ( const k of used ) if ( ! keys.includes( k ) ) bad.push( 'unchecked prompt ' + k );
  check( 'name it: every name-it prompt (landmark, bone, group) says highlighted, in Vietnamese and English', ! bad.length && used.size > 0, JSON.stringify( { bad, used: [ ...used ] } ) );
  const lm = app.landmarks;
  if ( ! lm ) return;
  const v = f.viewer;
  const asked = [ ...f.engine.q.values() ].filter( ( q ) => q.kind === 'name_it' && f.engine.items.get( q.item )?.type === 'landmark' );
  const noEntry = [], noRegion = [], offscreen = [], notHighlighted = [];
  let n = 0;
  for ( const q of asked ) {
    const entry = lm.byId.get( q.item ) || ( lm.byCard.get( q.item ) || [] )[ 0 ];
    if ( ! entry ) { noEntry.push( q.item ); continue; }
    const seq = f.runner.tab( f.engine.items.get( q.item ).part );
    let i = 0;
    while ( seq.current() && ! ( seq.current().kind === 'name_it' && seq.current().item === q.item ) && i < 600 ) { seq.next(); i ++; }
    if ( ! seq.current() ) { notHighlighted.push( q.item + ' (not in tab)' ); continue; }
    // as the card's Questions tab shows it: the bone selected, its sequence held, the tab drawn
    if ( v.selected !== entry.part ) { app.pickFromList( entry.part ); await until( () => v.selected === entry.part && ! v.tween, 3000 ); }
    f.tabCard = f.engine.items.get( q.item ).part; f.tabSeq = seq; f.seq = seq;
    f.drawTab( f.tabPanel );
    await until( () => ! v.tween, 3000 );
    await until( () => lm.relationPaint && lm.relationPaint.review && lm.relationPaint.ids.includes( entry.id ) && ! v.tween, 3000 );
    await wait( 60 );
    n ++;
    const rp = lm.relationPaint;
    const cut = lm.regions.overlay && lm.regions.overlay.part === entry.part && lm.regions.overlay.cuts.get( entry.id );
    if ( ! ( rp && rp.review && rp.ids.includes( entry.id ) ) ) { notHighlighted.push( q.item ); if ( ! out.dbg ) out.dbg = { sel: v.selected, part: entry.part, painted: f.painted, rp: rp ? { part: rp.part, ids: rp.ids, review: !! rp.review } : null, open: f.open, tab: !! f.tabSeq, tabpanel: !! f.tabPanel }; }
    else if ( ! cut ) noRegion.push( q.item );
    else {
      const a = lm.regions.worldAnchor( entry.id );
      if ( a ) {
        const p = a.clone().project( v.camera );
        if ( ! ( Math.abs( p.x ) <= 1 && Math.abs( p.y ) <= 1 && p.z < 1 ) ) offscreen.push( q.item );
      }
    }
  }
  out.nameHighlight = { asked: asked.length, shownChecked: n, noEntry, noRegion, notHighlighted, offscreen };
  check( 'name it: every landmark asked by name has its region painted on the model, framed on screen',
    ( asked.length > 0 || RV.lmNamed === false ) && ! noEntry.length && ! noRegion.length && ! notHighlighted.length && ! offscreen.length, JSON.stringify( out.nameHighlight ).slice( 0, 700 ) );
}
async function pass4( app, f, original, { check, stage, out } ) {
  const v = app.viewer;
  const c = clock();
  const res = out.pass4 = {};
  stage( 'review pass 4: tap it on three landmarks (' + RV.tapWords + ')' );
  // the view before: a part selected and spread, another hidden (with the panel closed, as she
  // would leave it)
  if ( f.open ) { f.close(); await settled( v ); }
  const sel = [ ...v.parts.keys() ].find( ( id ) => ofBone( id, RV.sel ) );
  const hide = [ ...v.parts.keys() ].find( ( id ) => ofBone( id, RV.hide ) );
  app.pickFromList( sel );
  await settled( v );
  v.setPartsHidden( [ hide ], true );
  await settled( v );
  // the spread on, whatever "spread on select" is set to, so its putting back is checked
  if ( ! v.apart.on && v.setApart( true, 0 ) ) await settled( v );
  check( 'review pass 4: the view before: the ' + RV.sel + ' selected and spread', v.apart.on === true, v.apart.on );
  const before = { sel: v.selected, apart: v.apart.on, sos: v.spreadOnSelect, pos: v.camera.position.clone(), target: v.controls.target.clone() };
  const targets = RV.targets;
  try {
    for ( const [ bone, item ] of targets ) {
      for ( const want of [ false, true ] ) {
        const mem = await openStore( { backend: 'memory', now: c.now } );
        f.useStore( mem, { now: c.now } );
        if ( ! f.open ) f.openPanel();
        const view = await askItem( f, bone, item, 'point_it' );
        if ( ! view ) { check( 'review pass 4: ' + item + ' has a tap question', false ); continue; }
        const q = document.querySelector( '#review-panel .rv-q' );
        const alone = !! f.model.alone;
        if ( item === RV.covered ) check( 'review pass 4: ' + RV.coveredWords + ' is asked on its bone alone', alone && v.shownCount() === 1, v.shownCount() );
        else check( 'review pass 4: ' + item + ': not covered, so the other bones stay', ! alone );
        check( 'review pass 4: ' + item + ': the part shown, nothing selected or painted, a tap waits',
          !! v.parts.get( f.modelPart( bone ) )?.mesh?.visible && ! v.selected && ! app.landmarks.relationPaint && typeof app.landmarks.tapClaim === 'function' && v.apart.on === false,
          JSON.stringify( { sel: v.selected, paint: !! app.landmarks.relationPaint, apart: v.apart.on } ) );
        // she turns the model to look for it: here, straight to the side it faces
        const pose = app.landmarks.pins.focusPose( item );
        if ( pose ) { v.flyTo( pose, 0 ); await settled( v ); }
        const pt = tapPoint( f, item, want );
        if ( ! pt ) { check( 'review pass 4: ' + item + ': a ' + ( want ? 'right' : 'wrong' ) + ' place is on screen', false ); continue; }
        // the socket's way: a tap answers the question and selects nothing
        const fn = app.landmarks.tapAction( pt.x, pt.y, v.pick( pt.x, pt.y ) );
        if ( typeof fn === 'function' ) fn();
        const verdict = q.querySelector( '.rv-verdict' );
        check( 'review pass 4: ' + item + ': a ' + ( want ? 'right' : 'wrong' ) + ' tap is judged ' + ( want ? 'right' : 'wrong' ),
          !! verdict && verdict.classList.contains( want ? 'ok' : 'no' ) && ( want || !! q.querySelector( '.rv-fact' ) ) && ! f.pendingTap && typeof app.landmarks.tapClaim === 'function',
          JSON.stringify( { tap: pt.tap, verdict: verdict?.className } ) );
        res[ item + ( want ? ':right' : ':wrong' ) ] = { tap: pt.tap, alone };
      }
    }
    // name it: no answer on the page or in the parts list
    stage( 'review pass 4: name it shows no answer' );
    const mem = await openStore( { backend: 'memory', now: c.now } );
    f.useStore( mem, { now: c.now } );
    const lv = RV.lmNamed === false ? null : await askItem( f, RV.bone, RV.lm, 'name_it' );
    const name = ( it ) => [ f.engine.names( it )?.vi, f.engine.names( it )?.en ].filter( Boolean );
    if ( lv ) {
      const labels = document.getElementById( 'landmark-labels' );
      const card = document.getElementById( 'card' );
      check( 'review pass 4: a landmark asked by name: painted, no name label, no card',
        app.landmarks.relationPaint?.ids?.[ 0 ] === RV.lm && ( ! labels || getComputedStyle( labels ).display === 'none' ) && ! vis( card ) );
    } else if ( RV.lmNamed === false ) check( 'review pass 4: this region has no landmark name question yet (make_questions: too few distractors on a rib, drafts not typed): the landmark-by-name case is skipped', true );
    else check( 'review pass 4: ' + RV.lmWords + ' has a name question', false );
    const bv = RV.named ? await askItem( f, RV.named, RV.named, 'name_it' ) : null;
    if ( ! RV.named ) check( 'review pass 4: this region has no bone name question yet (its Vietnamese bone names are drafts): the bone-by-name case is skipped', true );
    else if ( bv ) {
      const tree = document.getElementById( 'parts-drawer' );
      const selRow = tree && tree.querySelector( '[aria-selected="true"], .selected, .sel' );
      const leak = name( RV.named ).some( ( n ) => ( selRow?.textContent || '' ).toLowerCase().includes( n.toLowerCase() ) ) || document.title.toLowerCase().includes( RV.namedVi );
      check( 'review pass 4: a bone asked by name: tinted, nothing selected, its name nowhere but in the options',
        ! v.selected && v.tinted.some( ( id ) => ofBone( id, RV.named ) ) && ! leak, JSON.stringify( { sel: v.selected, tinted: v.tinted } ) );
      const seen = f.model.seenShare( f.modelPart( RV.named ), v.controls.target, v.camera.position );
      check( 'review pass 4: ' + RV.namedWords, seen >= 0.5, seen );
    } else check( 'review pass 4: the ' + RV.named + ' has a name question', false );
    // the view put back when the panel closes
    stage( 'review pass 4: the view put back' );
    const hv = await askItem( f, RV.hide, RV.hide, 'point_it' );
    check( 'review pass 4: a part she had hidden is shown when asked', !! hv && ! v.parts.get( hide ).hidden );
    f.close();
    await settled( v );
    await until( () => v.apart.on === before.apart && ! v.apartPending, 6000 );
    await settled( v );
    check( 'review pass 4: after closing: the hidden part hidden again, the selection and the spread back',
      v.parts.get( hide ).hidden && v.selected === before.sel && v.apart.on === before.apart && ! v.tinted.length && ! app.landmarks.tapClaim && v.spreadOnSelect === before.sos,
      JSON.stringify( { hidden: v.parts.get( hide ).hidden, sel: v.selected, apart: v.apart.on, before: before.apart, sos: [ v.spreadOnSelect, before.sos ], pending: v.apartPending, can: v.canApart(), stress: v.stressCount, trees: v.treesReady, tinted: v.tinted } ) );
    check( 'review pass 4: after closing: the camera back where it was',
      v.controls.target.distanceTo( before.target ) < 0.01 && v.camera.position.distanceTo( before.pos ) < 0.02,
      [ v.controls.target.distanceTo( before.target ), v.camera.position.distanceTo( before.pos ) ] );
    // the card's Questions tab: a "tap it" landmark is not painted, the names are hidden, a tap waits
    stage( 'review pass 4: tap it in the Questions tab' );
    app.pickFromList( f.modelPart( RV.bone ) );
    await until( () => document.getElementById( 'card-tab-questions' ) && vis( document.getElementById( 'card-tab-questions' ) ) );
    app.sectionCard.showTab( 'questions' );
    await until( () => f.tabPanel && f.tabPanel.querySelector( '.rv-q' ) );
    const ts = f.runner.tab( RV.bone );
    let k = 0;
    while ( ts.current() && ! ( ts.current().kind === 'point_it' && ts.current().item === RV.lm ) && k < 400 ) { ts.next(); k ++; }
    if ( ts.current() ) {
      f.tabSeq = ts;
      f.drawTab( f.tabPanel );
      await wait( 100 );
      const paint = app.landmarks.relationPaint;
      check( 'review pass 4: tap it in the Questions tab: nothing painted, names hidden, a tap waits',
        ! ( paint && paint.review ) && document.body.classList.contains( 'rv-hide-names' ) && typeof app.landmarks.tapClaim === 'function',
        JSON.stringify( { paint: paint && paint.ids, hide: document.body.classList.contains( 'rv-hide-names' ), claim: typeof app.landmarks.tapClaim } ) );
      app.sectionCard.showTab( 'overview' );
      await wait( 100 );
      check( 'review pass 4: leaving the tab releases the tap and gives the names back', ! app.landmarks.tapClaim && ! document.body.classList.contains( 'rv-hide-names' ) );
      // closing the card (nothing selected) with a tap question waiting releases it too
      app.sectionCard.showTab( 'questions' );
      f.tabSeq = ts;
      f.drawTab( f.tabPanel );
      await wait( 100 );
      const held = typeof app.landmarks.tapClaim === 'function';
      v.select( null );
      await wait( 100 );
      check( 'review pass 4: closing the card with a tap question waiting releases the tap and gives the names back', held && ! app.landmarks.tapClaim && ! document.body.classList.contains( 'rv-hide-names' ) );
    } else check( 'review pass 4: the ' + RV.bone + ' tab has a tap question on ' + RV.lmWords, false );
  } finally {
    if ( f.open ) f.close();
    v.setPartsHidden( [ hide ], false );
    f.useStore( original );
  }
}

// ---- brief 63 (his asks 2026-12-16): "Back to dashboard" on every finished screen, and the card and
// the panel never fight: the one used last is in front ----
const todayN = () => Number( document.querySelector( '#review-panel .dash-tile.today .dash-big' )?.textContent || -1 );
const onDash = ( f ) => !! f.body.querySelector( '.dash #dash-today' ) && ! f.seq && ! f.result && ! f.areview && f.body.scrollTop === 0 && ! document.body.classList.contains( 'rv-asking' );
// answer every question of the running sequence through its boxes; the number answered
async function answerAll( f, max = 70 ) {
  let n = 0;
  for ( let i = 0; i < max && f.seq; i ++ ) {
    const q = document.querySelector( '#review-panel .rv-q' );
    if ( ! q ) break;
    if ( answerBox( q ) ) n ++;
    await wait( 15 );
    const next = q.querySelector( '.rv-next' );
    if ( ! next || next.hidden ) break;
    next.click();
    await wait( 15 );
  }
  return n;
}
// her own pick: a pointer down outside the panel (as a tap on the model or the parts list), then the list's pick
async function herPick( app, id ) {
  document.body.dispatchEvent( new PointerEvent( 'pointerdown', { bubbles: true } ) );
  app.pickFromList( id );
  await wait( 60 );
}
const inFront = ( f ) => ( { card: vis( document.getElementById( 'card' ) ) && getComputedStyle( document.getElementById( 'card' ) ).visibility !== 'hidden', panel: vis( f.panel ) } );

async function passDashBack( app, f, original, { check, stage, out } ) {
  stage( 'review: back to the dashboard from every finished screen (brief 63)' );
  const res = out.dashBack = {};
  const c = clock();
  const mem = await openStore( { backend: 'memory', now: c.now } );
  f.useStore( mem, { now: c.now } );
  const wide = matchMedia( '(min-width: 900px) and (min-aspect-ratio: 1/1)' ).matches;
  try {
    if ( ! f.open ) f.openPanel();
    f.renderStart();
    await wait( 30 );
    const dashH = f.panel.getBoundingClientRect().height;
    // the daily review, finished
    click( document.getElementById( 'review-start' ) );
    await wait( 30 );
    const askH = f.panel.getBoundingClientRect().height;
    const n1 = await answerAll( f );
    const b1 = document.getElementById( 'dash-back' );
    check( 'dash back: the finished daily review shows "Back to dashboard"', !! b1 && vis( b1 ) && !! f.body.querySelector( '.rv-end' ) && b1.textContent.trim() === t( 'dash_back_dash' ), n1 );
    click( b1 );
    await wait( 60 );
    res.daily = { n1, today: todayN() };
    check( 'dash back: it lands on the dashboard (Today, at the top) with today\'s answers counted', onDash( f ) && todayN() === n1, JSON.stringify( res.daily ) );
    if ( ! wide ) {
      const backH = f.panel.getBoundingClientRect().height;
      res.heights = { dashH, askH, backH };
      check( 'dash back: upright, the sheet is back to its dashboard height (taller than during questions)', backH > askH + 20 && Math.abs( backH - dashH ) < 2, JSON.stringify( res.heights ) );
    }
    let before = todayN();
    // the quick quiz, finished; answer review from its result, then back
    click( document.getElementById( 'dash-quick' ) );
    await wait( 30 );
    const n2 = await answerAll( f );
    check( 'dash back: the quick quiz result shows "Back to dashboard" beside Review answers and Retry', !! document.getElementById( 'exam-result' ) && vis( document.getElementById( 'dash-back' ) ) && !! document.getElementById( 'dash-back-end' ) && !! document.getElementById( 'exam-review' ) );
    click( document.getElementById( 'exam-review' ) );
    await wait( 60 );
    check( 'dash back: answer review offers "Back to dashboard" too', !! document.getElementById( 'answer-review' ) && vis( document.getElementById( 'areview-dash' ) ) && !! document.getElementById( 'areview-back' ) );
    click( document.getElementById( 'areview-dash' ) );
    await wait( 60 );
    res.quick = { n2, before, today: todayN() };
    check( 'dash back: from answer review it lands on the dashboard with the quiz counted', onDash( f ) && todayN() === before + n2, JSON.stringify( res.quick ) );
    // retry wrong answers (from the dashboard's tool), finished
    before = todayN();
    const retry = document.getElementById( 'dash-retry' );
    if ( retry && ! retry.disabled ) {
      click( retry );
      await wait( 30 );
      const n3 = await answerAll( f );
      check( 'dash back: the "Retry wrong answers" result shows it', vis( document.getElementById( 'dash-back' ) ) && f.exam === null );
      click( document.getElementById( 'dash-back' ) );
      await wait( 60 );
      res.retry = { n3, before, today: todayN() };
      check( 'dash back: back from the retry, counted', onDash( f ) && todayN() === before + n3, JSON.stringify( res.retry ) );
    } else check( 'dash back: the retry tool has wrong answers to retry', false, 'disabled' );
    // weak spots: the quiz of the weak items (the tool when it has some, else the same quiz by hand)
    before = todayN();
    const weakB = document.getElementById( 'dash-weak' );
    if ( weakB && ! weakB.disabled ) click( weakB ); else f.beginQuiz( 'weak', f.engine.order.slice( 0, 5 ) );
    await wait( 30 );
    const n4 = await answerAll( f );
    check( 'dash back: the "Weak spots" result shows it', vis( document.getElementById( 'dash-back' ) ) );
    click( document.getElementById( 'dash-back-end' ) );
    await wait( 60 );
    res.weak = { n4, before, today: todayN(), tool: !! ( weakB && ! weakB.disabled ) };
    check( 'dash back: back from weak spots (the lower button), counted', onDash( f ) && todayN() === before + n4, JSON.stringify( res.weak ) );
    // test this part, handed in half way
    f.saved.focus = 'bone:' + RV.bone;
    f.renderStart();
    before = todayN();
    click( document.getElementById( 'part-test' ) );
    await wait( 30 );
    let n5 = 0;
    for ( let i = 0; i < 3 && f.seq; i ++ ) { const q = document.querySelector( '#review-panel .rv-q' ); if ( q && answerBox( q ) ) n5 ++; await wait( 15 ); q?.querySelector( '.rv-next' )?.click(); await wait( 15 ); }
    f.finishExam( false );
    await wait( 30 );
    check( 'dash back: the "Test this part" result shows it', vis( document.getElementById( 'dash-back' ) ) );
    click( document.getElementById( 'dash-back' ) );
    await wait( 60 );
    res.part = { n5, before, today: todayN() };
    check( 'dash back: back from the part test, its clock stopped, counted', onDash( f ) && ! f.exam && todayN() === before + n5, JSON.stringify( res.part ) );
    // a study round of the part, finished
    click( document.getElementById( 'part-study' ) );
    await wait( 30 );
    await answerAll( f );
    check( 'dash back: the end of "Study this part" shows it', vis( document.getElementById( 'dash-back' ) ) && !! document.getElementById( 'part-again' ) );
    click( document.getElementById( 'dash-back' ) );
    await wait( 60 );
    check( 'dash back: back from a study round', onDash( f ) );
    f.saved.focus = null;
    f.renderStart();
    // the mock exam, handed in; then answer review, then back
    before = todayN();
    click( document.getElementById( 'exam-start' ) );
    await wait( 30 );
    let n6 = 0;
    for ( let i = 0; i < 4 && f.seq; i ++ ) { const q = document.querySelector( '#review-panel .rv-q' ); if ( q && answerBox( q ) ) n6 ++; await wait( 15 ); q?.querySelector( '.rv-next' )?.click(); await wait( 15 ); }
    f.finishExam( false );
    await wait( 30 );
    check( 'dash back: the mock exam result shows it with Review answers and Retry the missed', vis( document.getElementById( 'dash-back' ) ) && !! document.getElementById( 'exam-review' ) && !! document.getElementById( 'exam-retry' ) );
    click( document.getElementById( 'exam-review' ) );
    await wait( 60 );
    click( document.getElementById( 'areview-back' ) );
    await wait( 60 );
    check( 'dash back: "Back" from answer review still returns to the result', !! document.getElementById( 'exam-result' ) );
    // scrolled down the result, the dashboard still opens at the top
    f.body.scrollTop = 9999;
    click( document.getElementById( 'dash-back' ) );
    await wait( 60 );
    res.exam = { n6, before, today: todayN(), hist: f.body.querySelectorAll( '#dash-progress .dash-hist li, #dash-progress li' ).length };
    check( 'dash back: back from the mock exam, at the top, counted', onDash( f ) && todayN() === before + n6, JSON.stringify( res.exam ) );
    // a test opened from her list keeps its one Back (to the dashboard)
    f.openHistory( 0 );
    await wait( 60 );
    check( 'dash back: a test opened from her list has Back only (it already goes to the dashboard)', !! document.getElementById( 'answer-review' ) && ! document.getElementById( 'areview-dash' ) );
    click( document.getElementById( 'areview-back' ) );
    await wait( 60 );
    check( 'dash back: and Back lands on the dashboard', !! f.body.querySelector( '.dash' ) );

    // ---- the card and the panel: the one used last is in front ----
    stage( 'review: the card and the panel take turns in front (brief 63)' );
    const parts = [ ...app.viewer.parts.keys() ];
    const pA = parts.find( ( id ) => ofBone( id, RV.sel ) ), pB = parts.find( ( id ) => ofBone( id, RV.bone ) );
    f.userAt = -1e9;
    f.renderStart();
    const dashScroll = ( f.body.scrollTop = 120, f.body.scrollTop );
    await herPick( app, pA );
    await until( () => document.body.classList.contains( 'rv-card-front' ), 2000 );
    const s1 = inFront( f );
    const cr = document.getElementById( 'card' ).getBoundingClientRect(), ar = document.getElementById( 'app' ).getBoundingClientRect();
    await wait( 400 );
    const ins = app.viewer.insets;
    const insetOk = wide ? Math.abs( ins.right - ( ar.right - cr.left ) ) < 40 : Math.abs( ins.bottom - ( ar.bottom - cr.top + 6 ) ) < 40;
    res.front1 = { s1, ins: { right: Math.round( ins.right ), bottom: Math.round( ins.bottom ) }, card: { left: Math.round( cr.left ), top: Math.round( cr.top ) } };
    check( 'front: a part she picks with the panel open shows its card in front, the panel kept behind', s1.card && ! s1.panel && f.open && app.viewer.selected === pA && vis( document.getElementById( 'card-back-review' ) ), JSON.stringify( res.front1 ) );
    check( 'front: the model\'s free area follows the card in front', insetOk, JSON.stringify( res.front1 ) );
    click( document.getElementById( 'card-back-review' ) );
    await wait( 60 );
    const s2 = inFront( f );
    check( 'front: one tap on the card\'s pill brings the review back as it was (same page, same place)', s2.panel && ! s2.card && !! f.body.querySelector( '.dash' ) && f.body.scrollTop === dashScroll && f.button.getAttribute( 'aria-expanded' ) === 'true', JSON.stringify( { s2, top: f.body.scrollTop, dashScroll } ) );
    // the Review button does the same (it no longer closes the panel while the card is in front)
    await herPick( app, pB );
    await until( () => document.body.classList.contains( 'rv-card-front' ), 2000 );
    click( f.button );
    await wait( 60 );
    check( 'front: with the card in front the Review button brings the panel back (it does not close it)', f.open && inFront( f ).panel && ! inFront( f ).card );
    // the card closed while in front: the panel comes back
    await herPick( app, pA );
    await until( () => document.body.classList.contains( 'rv-card-front' ), 2000 );
    app.viewer.select( null );
    await wait( 60 );
    check( 'front: closing the card in front brings the panel back', f.open && inFront( f ).panel && ! document.body.classList.contains( 'rv-card-front' ) );
    // the part the review itself shows (already selected) picked by her: its card comes in front too
    f.showItem( RV.bone );
    await wait( 60 );
    const shownSel = app.viewer.selected;
    const ownFront = document.body.classList.contains( 'rv-card-front' );
    await herPick( app, shownSel );
    await until( () => document.body.classList.contains( 'rv-card-front' ), 2000 );
    check( 'front: picking the part the review already shows brings its card in front (and the review\'s own showing did not)', !! shownSel && ! ownFront && inFront( f ).card && ! inFront( f ).panel, JSON.stringify( { shownSel, ownFront } ) );
    click( document.getElementById( 'card-back-review' ) );
    await wait( 60 );
    // the review's own selections (a question's part) never bring the card in front
    f.userAt = -1e9;
    click( document.getElementById( 'review-start' ) );
    await wait( 30 );
    await answerAll( f, 6 );
    check( 'front: the review\'s own selections keep the panel in front', ! document.body.classList.contains( 'rv-card-front' ) && inFront( f ).panel );
    // during a timed mock exam: the card in front, the clock still running and shown on its pill;
    // back, the same question waits
    f.backToDash();
    click( document.getElementById( 'exam-start' ) );
    await until( () => f.exam && f.seq && f.seq.current(), 3000 );
    const qBefore = f.seq.current().index;
    const exBefore = { exam: !! f.exam, src: f.seq && f.seq.src, sel: app.viewer.selected, front: document.body.classList.contains( 'rv-card-front' ) };
    await herPick( app, pB );
    await until( () => document.body.classList.contains( 'rv-card-front' ), 2000 );
    const pill = document.getElementById( 'card-back-review' );
    res.examPill = { pill: pill && pill.textContent, exBefore, exam: !! f.exam, src: f.seq && f.seq.src, sel: app.viewer.selected };
    check( 'front: during a timed test the card comes in front, the clock runs on and shows on the card\'s pill', inFront( f ).card && !! f.exam && f.exam.timer && /\d+:\d\d/.test( pill?.textContent || '' ), JSON.stringify( res.examPill ) );
    click( f.button );
    await wait( 60 );
    check( 'front: back to the test, the same question waits, unanswered', inFront( f ).panel && !! f.exam && f.seq.current().index === qBefore && !! document.querySelector( '#review-panel .rv-q' ) && ! document.querySelector( '#review-panel .rv-verdict' ) );
    f.finishExam( false );
    await wait( 30 );
    f.close();
    await wait( 60 );
    // the other way: a card open, then Review: the panel in front
    await herPick( app, pA );
    await until( () => vis( document.getElementById( 'card' ) ), 2000 );
    click( f.button );
    await wait( 60 );
    check( 'front: opening Review while a card is open brings the panel in front', f.open && inFront( f ).panel && ! inFront( f ).card && ! document.body.classList.contains( 'rv-card-front' ) );
  } finally {
    if ( f.open ) f.close();
    f.saved.focus = null;
    f.writeSettings();
    f.useStore( original );
  }
}
