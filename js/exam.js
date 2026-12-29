// The timed mock exam "Thi thử" (ROADMAP A2, approved 2026-12-14). It runs inside the review panel
// on the same engine and the same progress store as the daily review:
// - a set number of questions (20, 40 or 60) mixing the kinds that test her (multiple choice,
//   true/false, choose all that fit, fill in, name it, tap it; a landmark's name is picked, never
//   typed; never a "Remembered / Not yet" reveal, his word 2026-12-15), one question per item, with
//   a set time (45 s a question: 15, 30 or 45 minutes);
// - no hint before an answer; right or wrong and the right answer at once after it, with a live
//   score (his word, 2026-12-15; review_ui.js questionView, ctx.exam);
// - each answer is stored like a review answer (src 'exam'), so a miss comes back in the daily
//   review; a question skipped or left when the time ends stores nothing;
// - at the end: the score, and the list of misses and unanswered questions with their answers.
// The scope is the open section (only the lower limb has questions so far).
import { fill, getLang, nameOf, t } from './i18n.js';
import { btn, dashBack, el, sureTap } from './review_ui.js';
import { MAIN_PARTS } from './main_parts.js';
import { fold } from './questions.js';

export const EXAM_COUNTS = [ 20, 40, 60 ];
export const SECONDS_PER_QUESTION = 45;
const KINDS = [ 'mcq', 'true_false', 'choose_all', 'fill', 'name_it', 'point_it' ];

function shuffle( a, random ) {
  for ( let i = a.length - 1; i > 0; i -- ) {
    const j = Math.floor( random() * ( i + 1 ) );
    [ a[ i ], a[ j ] ] = [ a[ j ], a[ i ] ];
  }
  return a;
}

// The exam's questions: n of them, the kinds as even as the pool allows, never two on one item,
// in a shuffled order. engine: the review's engine (its questions are the asked ones only).
// Returns Sequence steps [ { id, q } ].
export function pickExam( engine, n, random = Math.random, only = null, kinds = null ) {
  // kinds: the kinds she chose in the dashboard's filter (null: every kind)
  const use = kinds && kinds.length ? KINDS.filter( ( k ) => kinds.includes( k ) ) : KINDS;
  // only: a Set of item ids (a test on one part). A part has few items: a second question on an
  // item, of another kind, is taken once every item has one, never one made from a question
  // already taken (a true/false from a taken multiple choice would give its answer away)
  const byKind = new Map( use.map( ( k ) => [ k, [] ] ) );
  // (a sentence with a blank asked with choices takes the turn of a fill, so the mix stays what it was: the few left to
  // type would each come up again and again. With fills filtered out it is the multiple choice question it is)
  const turn = ( q ) => ( q.was && byKind.has( q.was ) ? q.was : q.kind );
  for ( const q of engine.q.values() ) if ( byKind.has( turn( q ) ) && ( ! only || only.has( q.item ) ) ) byKind.get( turn( q ) ).push( q );
  for ( const list of byKind.values() ) shuffle( list, random );
  const per = new Map(), kindsOf = new Map(), taken = new Set(), out = [];
  // two questions on one item with the very same choices are one question asked twice
  const choices = ( q ) => ( q.kind === 'mcq' ? q.options : q.kind === 'name_it' ? engine.nameOptions( q ) : [] ).slice().sort().join( ' ' );
  const twin = ( q ) => [ ...taken ].some( ( id ) => { const o = engine.question( id ); return o && o.item === q.item && o.template === q.template && choices( o ) && choices( o ) === choices( q ); } );
  const related = ( q ) => taken.has( q.base ) || twin( q ) || [ ...taken ].some( ( id ) => { const o = engine.question( id ); return o && o.base === q.id; } ) ||
    [ ...taken ].some( ( id ) => { const o = engine.question( id ); return o && o.base && o.base === q.base; } );
  for ( const limit of only ? [ 1, 2 ] : [ 1 ] ) {
    // round robin over the kinds: one of each in turn, so the mix stays even
    let progress = true;
    while ( out.length < n && progress ) {
      progress = false;
      for ( const k of shuffle( use.slice(), random ) ) {
        if ( out.length >= n ) break;
        const list = byKind.get( k );
        for ( let i = list.length - 1; i >= 0; i -- ) {
          const q = list[ i ];
          const c = per.get( q.item ) || 0;
          if ( c >= limit ) continue;
          if ( c && ( ( kindsOf.get( q.item ) || new Set() ).has( q.kind ) || related( q ) ) ) continue;
          list.splice( i, 1 );
          per.set( q.item, c + 1 );
          if ( ! kindsOf.has( q.item ) ) kindsOf.set( q.item, new Set() );
          kindsOf.get( q.item ).add( q.kind );
          taken.add( q.id );
          out.push( { id: q.item, q } );
          progress = true;
          break;
        }
      }
    }
  }
  // two questions on one item are never next to each other
  shuffle( out, random );
  for ( let i = 1; i < out.length; i ++ ) if ( out[ i ].id === out[ i - 1 ].id ) { const j = out.findIndex( ( x, k ) => k > i && x.id !== out[ i ].id && ( k + 1 >= out.length || out[ k + 1 ].id !== out[ i ].id ) && out[ k - 1 ].id !== out[ i ].id ); if ( j > 0 ) [ out[ i ], out[ j ] ] = [ out[ j ], out[ i ] ]; }
  return out;
}

export function clock( ms ) {
  const s = Math.max( 0, Math.ceil( ms / 1000 ) );
  return Math.floor( s / 60 ) + ':' + String( s % 60 ).padStart( 2, '0' );
}

// The start page's exam block: the count, the time it gives, Start
export function examBlock( { count, onCount, onStart, disabled } ) {
  const box = el( 'div', 'rv-exam' );
  box.append( el( 'h3', 'rv-exam-title', t( 'exam_title' ) ) );
  box.append( el( 'p', 'rv-note', fill( t( 'exam_intro' ), { min: Math.round( count * SECONDS_PER_QUESTION / 60 ) } ) ) );
  const seg = el( 'div', 'rv-seg' );
  seg.setAttribute( 'role', 'group' );
  seg.setAttribute( 'aria-label', t( 'exam_count' ) );
  for ( const c of EXAM_COUNTS ) {
    const b = btn( fill( t( 'exam_n' ), { n: c } ), 'rv-seg-btn', () => onCount( c ) );
    b.dataset.count = String( c );
    b.setAttribute( 'aria-pressed', String( c === count ) );
    seg.append( b );
  }
  box.append( seg );
  const go = btn( t( 'exam_start' ), 'rv-btn rv-exam-start', onStart );
  go.id = 'exam-start';
  go.disabled = !! disabled;
  box.append( go );
  return box;
}

// What a test adds to the top line of its questions: the time left (null: an untimed one) and "Hand in" (a
// second tap within 4 s hands in)
export function examHead( { left, onFinish } ) {
  const time = left == null ? null : el( 'p', 'rv-clock', fill( t( 'exam_left' ), { time: clock( left ) } ) );
  if ( time ) { time.id = 'exam-clock'; time.setAttribute( 'role', 'timer' ); }
  const end = btn( t( 'exam_finish' ), 'rv-btn rv-exam-finish' );
  end.id = 'exam-finish';
  end.addEventListener( 'click', () => { if ( sureTap( end, end, 'exam_finish', 'exam_finish_sure' ) ) onFinish(); } );
  return [ time, end ].filter( Boolean );
}

// The bone of a main part whose name does not say it ("shaft", "acromial end"), in brackets: the list shows no model
function ofBone( engine, item ) {
  if ( ! MAIN_PARTS.has( item ) ) return '';
  const own = fold( nameOf( engine.names( item ) ) ), bone = nameOf( engine.names( item.slice( 0, item.lastIndexOf( '.' ) ) ) );
  return ! bone || fold( bone ).split( ' ' ).some( ( w ) => w.length > 2 && ! [ 'xuong', 'bone', 'dot', 'the' ].includes( w ) && own.split( ' ' ).includes( w ) ) ? '' : ' (' + bone + ')';
}
// What a question asked, in one line, for the list at the end
export function askedLine( engine, view ) {
  const textOf = ( v ) => ( v && typeof v === 'object' ? ( v[ getLang() ] || v.en || '' ) : '' );
  if ( view.text ) return textOf( view.text ).replace( /____/g, '…' ).replace( /…\.$/, '…' ); // (a blank at the end: "…", not "….")
  if ( view.kind === 'point_it' ) return textOf( view.promptText ) || fill( t( 'q_point_it' ), { name: nameOf( view.names ) } );
  if ( view.kind === 'true_false' ) return ( textOf( view.promptText ) || ( view.prompt ? t( view.prompt ) : '' ) ) + ' ' + fill( t( 'q_tf_claim' ), { name: nameOf( view.claimNames ) || view.claim } );
  if ( view.kind === 'choose_all' ) return fill( t( view.prompt ), { name: nameOf( view.names ) } );
  if ( view.kind === 'name_it' ) return ( textOf( view.promptText ) || t( view.prompt || 'q_name_it' ) ) + ofBone( engine, view.item );
  if ( view.kind === 'reveal' && view.template === 'identity' ) return nameOf( view.names ) || nameOf( engine.names( view.item ) );
  return textOf( view.promptText ) || ( view.prompt ? t( view.prompt ) : '' );
}
// Its answer, in words
export function answerLine( engine, view, verdict ) {
  if ( view.kind === 'reveal' ) {
    const f = view.fact && engine.facts.get( view.fact );
    const text = f && engine.shown( f ) ? f.text : ( engine.identity.get( view.item ) && engine.facts.get( engine.identity.get( view.item ).id )?.text );
    return text ? ( text[ getLang() ] || text.en || '' ) : nameOf( engine.names( view.item ) );
  }
  if ( view.kind === 'true_false' ) {
    const q = engine.question( view.qid );
    const base = q && engine.question( q.base );
    const name = base ? ( nameOf( engine.answerName( base.id, engine.answerOf( base ) ) ) || engine.answerOf( base ) ) : '';
    return q && q.answer ? t( 'q_true' ) : t( 'q_false' ) + ( name ? ' (' + name + ')' : '' );
  }
  if ( view.kind === 'choose_all' ) {
    const q = engine.question( view.qid );
    return q ? q.right.map( ( k ) => nameOf( engine.names( k ) ) || k ).join( ', ' ) : '';
  }
  // (a question left unanswered, or read back from the list of tests, has no verdict: its answer comes from the question
  // itself. The item it asks about stood here: "The acromion joins …" gave "acromion", 212 of 12,373 questions)
  const q = engine.question( view.qid );
  const right = verdict && verdict.right && verdict.right.length ? verdict.right : q ? engine.rightOf( q ) : [ view.item ];
  return right.map( ( k ) => ( view.template === 'number' && view.kind === 'fill' ? k : nameOf( engine.answerName( view.qid, k ) ) || k ) ).join( ', ' );
}

// What she answered, in words (F60): null when she gave none
export function saidLine( engine, view, verdict, resp ) {
  if ( ! verdict || ! resp || typeof resp !== 'object' ) return null;
  const nm = ( k ) => nameOf( engine.names( k ) ) || k;
  let what = null;
  if ( resp.show === true ) return t( 'exam_you_asked' );
  if ( typeof resp.pick === 'boolean' ) what = t( resp.pick ? 'q_true' : 'q_false' );
  else if ( typeof resp.pick === 'string' ) what = view.template === 'number' && view.kind === 'fill' ? resp.pick : nameOf( engine.answerName( view.qid, resp.pick ) ) || resp.pick;
  else if ( typeof resp.typed === 'string' ) what = resp.typed.trim();
  else if ( Array.isArray( resp.picks ) ) what = resp.picks.map( nm ).join( ', ' );
  else if ( resp.tap ) what = verdict.touched ? nm( verdict.touched ) : null;
  return what ? t( 'exam_you_said' ) + ' ' + what : null;
}

// The end: the score, and every miss and unanswered question with its answer.
// rows: [ { view, verdict or null } ] in the order asked; timeUp: the time ended it. (Its name stands in the top line.)
export function examResult( { engine, rows, timeUp, onAgain, onBack, onDash = null, onReview = null, onRetry = null, took = null, limit = null, over: overMs = 0 } ) {
  const box = el( 'div', 'rv-exam-end' );
  box.id = 'exam-result';
  const n = rows.length, right = rows.filter( ( r ) => r.verdict && r.verdict.ok ).length;
  const lateN = rows.filter( ( r ) => r.late ).length;
  if ( timeUp ) box.append( el( 'p', 'rv-note', lateN ? fill( t( 'exam_time_up_late' ), { n: lateN } ) : t( 'exam_time_up' ) ) );
  const score = el( 'p', 'rv-score', fill( t( 'exam_score' ), { right, n } ) );
  score.id = 'exam-score';
  box.append( score );
  // the time she took, and how far past the limit (his word, 2026-12-16)
  if ( took != null ) {
    const over = overMs || 0;
    const tl = el( 'p', 'rv-took' + ( over ? ' over' : '' ), over ? fill( t( 'exam_took_over' ), { time: clock( took ), over: clock( over ) } ) : limit != null ? fill( t( 'exam_took_of' ), { time: clock( took ), limit: clock( limit ) } ) : fill( t( 'exam_took' ), { time: clock( took ) } ) );
    tl.id = 'exam-took';
    box.append( tl );
  }
  if ( lateN ) {
    const inTime = rows.filter( ( r ) => ! r.late && r.verdict && r.verdict.ok ).length;
    const s2 = el( 'p', 'rv-note rv-in-time', fill( t( 'exam_in_time' ), { right: inTime, n } ) );
    s2.id = 'exam-in-time';
    box.append( s2 );
  }
  // answer review: every question again, one at a time, with the model beside it; then the misses
  // asked again (dashboard, 2026-12-15)
  const tools = el( 'div', 'rv-row rv-result-tools' );
  if ( onReview && n ) { const b = btn( t( 'dash_review_answers' ), 'rv-btn rv-primary-alt', onReview ); b.id = 'exam-review'; tools.append( b ); }
  const wrongN = rows.filter( ( r ) => ! r.verdict || ! r.verdict.ok ).length;
  if ( onRetry && wrongN ) { const b = btn( fill( t( 'dash_retry_these' ), { n: wrongN } ), 'rv-btn', onRetry ); b.id = 'exam-retry'; tools.append( b ); }
  if ( tools.children.length ) box.append( tools );
  // the way back to the dashboard, at once under the score (his ask, 2026-12-16, brief 63)
  box.append( dashBack( onDash || onBack, 'dash-back' ) );
  const missed = rows.filter( ( r ) => ! r.verdict || ! r.verdict.ok );
  if ( missed.length ) {
    box.append( el( 'h3', 'rv-exam-title', t( 'exam_misses' ) ) );
    const ul = el( 'ul', 'rv-misses' );
    for ( const r of missed ) {
      const li = el( 'li', r.verdict ? 'miss' : 'skipped' );
      li.append( el( 'p', 'rv-miss-q', askedLine( engine, r.view ) ) );
      if ( r.late ) li.append( el( 'p', 'rv-late', t( 'exam_late' ) ) );
      const a = el( 'p', 'rv-miss-a' );
      a.append( el( 'b', null, ( r.verdict ? '' : t( 'exam_unanswered' ) + ' · ' ) + t( 'exam_answer_was' ) + ' ' ), answerLine( engine, r.view, r.verdict ) );
      li.append( a );
      const said = saidLine( engine, r.view, r.verdict, r.resp );
      if ( said ) li.append( el( 'p', 'rv-miss-said', said ) );
      ul.append( li );
    }
    box.append( ul );
    if ( missed.some( ( r ) => r.verdict ) ) box.append( el( 'p', 'rv-note', t( 'exam_review_note' ) ) );
  }
  const row = el( 'div', 'rv-row' );
  const again = btn( t( 'exam_again' ), 'rv-btn', onAgain );
  again.id = 'exam-again';
  row.append( again, dashBack( onDash || onBack, 'dash-back-end' ) );
  box.append( row );
  return box;
}
