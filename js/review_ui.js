// The daily review's screens (lean 1b plan, pass 3): the start page, the three question views
// (reveal, multiple choice, fill in the blank), the end line, and the card's Questions tab.
// One language at a time; no score, no badges, no draft marks.
import { capFirst, fill, getLang, nameCap, nameOf, t, whyLine } from './i18n.js';
import { MODES } from './review.js';
import { shortDate } from './progress.js';
import { latinOf } from './content.js';

export function el( tag, className, text ) {
  const node = document.createElement( tag );
  if ( className ) node.className = className;
  if ( text != null && text !== '' ) node.textContent = text;
  return node;
}
// after an answer each option says what it was, for a screen reader (its colour alone says
// nothing to one): right answer, her wrong pick, a right one she missed, or (exam) her pick
function sayStates( list ) {
  for ( const x of list.children ) {
    const st = [ 'right', 'wrong', 'missed', 'chosen' ].find( ( c ) => x.classList.contains( c ) );
    if ( st ) x.setAttribute( 'aria-label', x.textContent + ', ' + t( 'q_opt_' + st ) );
  }
}

export function btn( text, className, run ) {
  const b = el( 'button', className, text );
  b.type = 'button';
  if ( run ) b.addEventListener( 'click', run );
  return b;
}
const textOf = ( v ) => ( v && typeof v === 'object' ? ( v[ getLang() ] || v.en || '' ) : '' );

// "Back to the dashboard" on every finished screen (his ask, 2026-12-16, brief 63): a wide button
// with a small grid icon, so it reads as the way home from a result
export function dashBack( run, id = 'dash-back' ) {
  const b = btn( t( 'dash_back_dash' ), 'rv-btn rv-dash-back', run );
  b.id = id;
  b.insertAdjacentHTML( 'afterbegin', '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/></g></svg>' );
  return b;
}

// a sentence with a blank ("____"), the blank drawn as a line
function blankLine( text ) {
  const p = el( 'p', 'rv-prompt rv-fill' );
  text.split( '____' ).forEach( ( part, i ) => { if ( i ) p.append( el( 'span', 'rv-blank', '   ' ) ); p.append( part ); } );
  return p;
}

// the shown sentence of a fact (only cross-checked facts reach a question: progress.js)
function factText( engine, id ) {
  const f = id && engine.facts.get( id );
  return f && engine.shown( f ) ? textOf( f.text ) : '';
}

// The start page: what is due, Start, the mode switch. plan: Runner.plan().
// a typed answer: an input and "Kiểm tra" (no tone marks needed); answer( text ) -> verdict
function typedForm( box, after, answer, settle, exam = false ) {
  const form = el( 'form', 'rv-form' );
  const input = el( 'input', 'rv-input' );
  input.type = 'text';
  input.autocomplete = 'off';
  input.setAttribute( 'autocapitalize', 'off' );
  input.spellcheck = false;
  input.setAttribute( 'aria-label', t( 'q_type_answer' ) );
  input.placeholder = t( 'q_type_answer' );
  const check = btn( t( exam ? 'exam_answer' : 'q_check' ), 'rv-btn rv-check' );
  check.type = 'submit';
  form.append( input, check );
  form.addEventListener( 'submit', ( e ) => {
    e.preventDefault();
    if ( input.disabled ) return;
    const v = answer( input.value );
    if ( ! v.valid ) return;
    input.disabled = check.disabled = true;
    settle( v );
  } );
  box.append( form );
  return input;
}

export function startPage( { plan, mode, onMode, onStart, notSaved, landmarks, onLandmarks, typeName, onTypeName } ) {
  const box = el( 'div', 'rv-start' );
  const due = plan ? plan.remaining : 0, fresh = plan ? plan.fresh.length : 0;
  box.append( el( 'p', 'rv-today', fill( t( 'review_today' ), { due, new: fresh } ) ) );
  if ( plan && plan.paused ) box.append( el( 'p', 'rv-note', t( 'review_only_today' ) ) );
  const seg = el( 'div', 'rv-seg' );
  seg.setAttribute( 'role', 'group' );
  for ( const m of MODES ) {
    const b = btn( t( m === 'names' ? 'mode_names' : 'mode_detail' ), 'rv-seg-btn', () => onMode( m ) );
    b.dataset.mode = m;
    b.setAttribute( 'aria-pressed', String( m === mode ) );
    seg.append( b );
  }
  box.append( seg );
  // "Gõ tên": a name question is answered by typing the name instead of picking one of four
  if ( onTypeName ) {
    const tn = btn( t( 'q_type_name' ), 'rv-toggle', () => onTypeName( ! typeName ) );
    tn.id = 'review-type-name';
    tn.setAttribute( 'aria-pressed', String( !! typeName ) );
    box.append( tn );
  }
  // which landmarks are asked: the Core set, or every landmark (the card's own switch words)
  if ( onLandmarks ) {
    box.append( el( 'p', 'rv-label', t( 'review_landmarks' ) ) );
    const lm = el( 'div', 'rv-seg' );
    lm.setAttribute( 'role', 'group' );
    lm.setAttribute( 'aria-label', t( 'review_landmarks' ) );
    for ( const d of [ 'core', 'all' ] ) {
      const b = btn( t( d === 'core' ? 'depth_core' : 'depth_all' ), 'rv-seg-btn', () => onLandmarks( d ) );
      b.dataset.landmarks = d;
      b.setAttribute( 'aria-pressed', String( d === landmarks ) );
      lm.append( b );
    }
    box.append( lm );
  }
  const start = btn( t( 'review_start' ), 'rv-primary', onStart );
  start.id = 'review-start';
  start.disabled = ! plan || ! plan.list.length;
  box.append( start );
  if ( plan && ! plan.list.length ) box.append( el( 'p', 'rv-done', doneLine( plan ) ) );
  if ( notSaved ) box.append( storageLine() );
  return box;
}

// "Study one part" (his word, 2026-12-15: a comprehensive review and one she picks): a region or
// one bone, studied on its own or tested on its own. parts: engine.studyParts(); labelOf( part ).
export function studyBlock( { parts, focus, labelOf, counts, onFocus, onStudy, onTest } ) {
  const box = el( 'div', 'rv-part' );
  box.append( el( 'h3', 'rv-exam-title', t( 'part_title' ) ) );
  const teeth = parts.some( ( p ) => /^(tooth_\d|teeth)/.test( p.id ) );
  box.append( el( 'p', 'rv-note', t( teeth ? 'part_intro_teeth' : 'part_intro' ) ) );
  const sel = document.createElement( 'select' );
  sel.id = 'part-pick';
  sel.className = 'rv-select';
  sel.setAttribute( 'aria-label', t( 'part_pick' ) );
  sel.append( new Option( t( 'part_choose' ), '' ) );
  // teeth in their own list, never under Bones (person, 2026-12-17)
  const toothPart = ( p ) => /^(tooth_\d|teeth)/.test( p.id );
  for ( const [ kind, label, own ] of [ [ 'region', 'part_regions', () => true ], [ 'bone', 'part_bones', ( p ) => ! toothPart( p ) ], [ 'bone', 'part_teeth', toothPart ] ] ) {
    const g = document.createElement( 'optgroup' );
    g.label = t( label );
    for ( const p of parts ) if ( p.kind === kind && own( p ) ) g.append( new Option( labelOf( p ), p.focus ) );
    if ( g.children.length ) sel.append( g );
  }
  sel.value = focus || '';
  sel.addEventListener( 'change', () => onFocus( sel.value || null ) );
  box.append( sel );
  if ( focus && counts ) {
    const line = el( 'p', 'rv-today rv-part-counts', fill( t( 'part_counts' ), counts ) );
    line.id = 'part-counts';
    box.append( line );
  }
  const row = el( 'div', 'rv-row rv-part-row' );
  const study = btn( t( 'part_study' ), 'rv-btn rv-primary-alt', onStudy );
  study.id = 'part-study';
  study.disabled = ! focus;
  const test = btn( t( 'part_test' ), 'rv-btn', onTest );
  test.id = 'part-test';
  test.disabled = ! focus;
  row.append( study, test );
  box.append( row );
  return box;
}

export function doneLine( plan ) {
  const day = plan && plan.nextReview;
  const text = t( 'review_done' );
  // null names nothing: the sentence ends before the date (engine note 9)
  return day ? fill( text, { date: shortDate( day ) } ) : text.replace( /\s*[^.]*\{date\}.*$/, '' );
}

export function storageLine() {
  const p = el( 'p', 'rv-warn', t( 'storage_none' ) );
  p.id = 'review-storage-none';
  p.setAttribute( 'role', 'status' );
  return p;
}

// A button that asks once: its first tap changes its words, a second one within 4 s is the yes (true). One
// question at a time: another button that was asking gets its own words back.
let asking = null;
function calm() {
  if ( ! asking ) return;
  const { button, label, word, timer } = asking;
  asking = null;
  clearTimeout( timer );
  delete button.dataset.sure;
  label.textContent = t( word );
}
export function sureTap( button, label, word, sure ) {
  const yes = asking?.button === button;
  calm();
  if ( yes ) return true;
  button.dataset.sure = '1';
  label.textContent = t( sure );
  asking = { button, label, word, timer: setTimeout( calm, 4000 ) };
  return false;
}

// One question. ctx: { engine, answer( resp ) -> verdict, onNext(), last, counter, exam, lock }
// lock: the line at the question's foot that says what the model still does (none: no line)
// exam (the mock exam): no hint and no answer until the end. A reveal is marked without its answer,
// a fill has no "Show answer", a pick is only marked as chosen, a tap paints nothing; each answer
// gets "Answer recorded" instead of right or wrong; "Skip" leaves a question unanswered.
export function questionView( view, ctx ) {
  const { engine } = ctx;
  const box = el( 'div', 'rv-q' );
  // a double tap must not answer the question that just took the place of the last one (the
  // second tap lands on whatever is now under the finger): a real tap in its first 400 ms is
  // ignored, and so is one on Next in the 400 ms after it appears
  const born = performance.now();
  let nextAt = 0;
  box.addEventListener( 'click', ( e ) => {
    if ( ! e.isTrusted || ! e.target.closest( 'button' ) ) return;
    const now = performance.now(), onNext = !! e.target.closest( '.rv-next' );
    if ( now - born < 400 || ( onNext && now - nextAt < 400 ) ) { e.stopImmediatePropagation(); e.preventDefault(); }
  }, true );
  box.dataset.kind = view.kind;
  box.dataset.qid = view.qid;
  if ( ctx.counter ) box.append( el( 'p', 'rv-count', ctx.counter ) );
  const after = el( 'div', 'rv-after' );
  const next = btn( t( 'review_next' ), 'rv-primary rv-next', () => ctx.onNext() );
  next.hidden = true;
  const exam = !! ctx.exam;
  // the mock exam shows right or wrong and the answer at once (his word, 2026-12-15) unless
  // ctx.feedback is false: then only "Answer recorded" until the end
  const hide = exam && ctx.feedback === false;
  const verdictLine = ( ok ) => {
    if ( hide ) {
      const r = el( 'p', 'rv-recorded' );
      r.setAttribute( 'role', 'status' );
      setTimeout( () => { r.textContent = t( 'exam_recorded' ); }, 60 );
      return r;
    }
    // made empty, its words added a moment later: a status that has its words when it appears is
    // often not read out by a screen reader (F58)
    const p = el( 'p', 'rv-verdict ' + ( ok ? 'ok' : 'no' ) );
    p.setAttribute( 'role', 'status' );
    p.dataset.say = t( ok ? 'q_right' : 'q_wrong' );
    setTimeout( () => { p.textContent = p.dataset.say; }, 60 );
    return p;
  };
  const skip = exam ? btn( t( 'exam_skip' ), 'rv-btn rv-skip', () => ctx.onNext() ) : null;
  let judge = null; // "choose all": its Check stands in the question's foot, always in view (six options pushed it out of it)
  // once answered (and the answer is shown), the item's Latin name follows as its own labelled line,
  // to learn with the name (person: Vietnamese 2026-12-17, English 2026-12-18)
  const latinLine = () => {
    const name = ! hide && latinOf( view.item );
    if ( ! name || after.querySelector( '.rv-latin' ) ) return;
    const p = el( 'p', 'rv-latin latin-line', t( 'latin_name' ) + ': ' );
    const i = el( 'i', null, name );
    i.lang = 'la';
    p.append( i );
    // (beside the answer: before the reasons against the other options)
    const why = after.querySelector( '.rv-why-head' );
    if ( why ) why.before( p ); else after.append( p );
  };
  // (the foot stays in view; the answer above it may start below the last option on a short screen. It is brought up with
  // its reasons when the options stay in view for that (the question, just read, may go), else as far as the right answer
  // and its Latin name: the options stay, the reasons go on below)
  const finish = () => {
    latinLine();
    nextAt = performance.now();
    next.hidden = false;
    box.classList.add( 'answered' );
    for ( const b of [ skip, judge ] ) if ( b ) b.hidden = true;
    foot.classList.add( 'has-acts' );
    next.focus( { preventScroll: true } );
    next.scrollIntoView( { block: 'nearest' } );
    const page = box.parentElement, options = box.querySelector( '.rv-options' );
    const under = after.getBoundingClientRect().bottom - foot.getBoundingClientRect().top;
    if ( options && page && under <= options.getBoundingClientRect().top - page.getBoundingClientRect().top - 4 ) page.scrollTop += Math.max( 0, under );
    else ( after.querySelector( '.rv-latin' ) || after.children[ 1 ] || after ).scrollIntoView( { block: 'nearest' } );
    if ( page ) clearEdge( page );
  };
  // (no line of the question is cut in half by the edge it went under: the rest of that line goes too. At the end of
  // what scrolls, the room for it is added under the answer)
  const clearEdge = ( page ) => {
    const edge = page.getBoundingClientRect().top, words = [ ...box.children ].find( ( x ) => x.tagName === 'P' && x.getBoundingClientRect().top < edge && x.getBoundingClientRect().bottom > edge );
    if ( ! words ) return;
    const line = parseFloat( getComputedStyle( words ).lineHeight ), over = ( edge - words.getBoundingClientRect().top ) % line;
    if ( over <= 3 || line - over <= 3 ) return; // (the bare room over or under the letters)
    const to = page.scrollTop + line - over;
    page.scrollTop = to;
    const lacks = to - page.scrollTop;
    if ( lacks >= 1 ) { after.style.paddingBottom = parseFloat( getComputedStyle( after ).paddingBottom ) + lacks + 'px'; page.scrollTop = to; }
  };
  // in the exam a pick shows only which one she chose
  const marked = ( list, v, key ) => {
    for ( const x of list.children ) {
      x.disabled = true;
      if ( hide ) { if ( x.dataset.key === key ) x.classList.add( 'chosen' ); continue; }
      if ( v.right.includes( x.dataset.key ) ) x.classList.add( 'right' );
      else if ( x.dataset.key === key ) x.classList.add( 'wrong' );
    }
    sayStates( list );
  };

  if ( view.kind === 'reveal' ) {
    const identity = view.template === 'identity';
    if ( identity ) box.append( el( 'h3', 'rv-name', nameCap( ( ctx.titleOf && ctx.titleOf( view ) ) || view.names ) ) );
    else box.append( el( 'p', 'rv-prompt', textOf( view.promptText ) || ( view.prompt ? t( view.prompt ) : '' ) ) );
    const back = el( 'div', 'rv-back' );
    const line = identity ? factText( engine, engine.identity.get( view.item )?.id ) : factText( engine, view.fact );
    if ( line ) back.append( el( 'p', 'rv-fact', line ) );
    const marks = el( 'div', 'rv-row' );
    const mark = ( m ) => {
      const v = ctx.answer( { mark: m } );
      if ( ! v.valid ) return;
      for ( const b of marks.children ) b.disabled = true;
      marks.querySelector( '[data-mark="' + m + '"]' ).classList.add( 'chosen' );
      if ( hide ) after.append( verdictLine( v.ok ) );
      finish();
    };
    const yes = btn( t( 'q_remembered' ), 'rv-btn', () => mark( 'remembered' ) );
    yes.dataset.mark = 'remembered';
    const no = btn( t( 'q_not_yet' ), 'rv-btn', () => mark( 'not_yet' ) );
    no.dataset.mark = 'not_yet';
    marks.append( yes, no );
    if ( exam ) {
      box.append( marks );
    } else if ( identity ) {
      box.append( back, marks );
    } else {
      // the answer is hidden until she asks for it
      back.hidden = true;
      marks.hidden = true;
      const show = btn( t( 'q_show_answer' ), 'rv-btn rv-show', () => { show.hidden = true; back.hidden = false; marks.hidden = false; } );
      box.append( show, back, marks );
    }
  } else if ( view.kind === 'mcq' ) {
    // (a sentence with a blank, when it is a landmark's name that is missing: picked, never typed)
    box.append( view.text ? blankLine( textOf( view.text ) ) : el( 'p', 'rv-prompt', textOf( view.promptText ) || ( view.prompt ? t( view.prompt ) : '' ) ) );
    const list = el( 'div', 'rv-options' );
    for ( const o of view.options ) {
      const b = btn( nameCap( o.names ) || o.key, 'rv-option', () => {
        const v = ctx.answer( { pick: o.key } );
        if ( ! v.valid ) return;
        marked( list, v, o.key );
        after.append( verdictLine( v.ok ) );
        if ( hide ) { finish(); return; }
        const right = ( v.why || [] ).find( ( w ) => v.right.includes( w.key ) );
        const rightOpt = right && view.options.find( ( x ) => x.key === right.key );
        const rightText = right && whyLine( nameOf( rightOpt && rightOpt.names ), textOf( right.whyText ) || factText( engine, right.fact ) );
        if ( rightText ) after.append( el( 'p', 'rv-fact', rightText ) );
        // a "which is this?" question's why lines only say where each other name is: left out,
        // they read as if the shown one were wrong
        const others = view.template === 'identity' ? [] : ( v.why || [] ).filter( ( w ) => ! v.right.includes( w.key ) )
          .map( ( w ) => [ w, textOf( w.whyText ) || factText( engine, w.fact ) ] ).filter( ( x ) => x[ 1 ] );
        if ( others.length ) {
          after.append( el( 'p', 'rv-why-head', t( 'q_why_not' ) ) );
          const ul = el( 'ul', 'rv-why' );
          for ( const [ w, text ] of others ) {
            const li = el( 'li' );
            const opt = view.options.find( ( x ) => x.key === w.key );
            // a fragment ("là răng nanh ...") follows the name; a sentence comes after a colon
            const frag = whyLine( 'x', text ) !== capFirst( text );
            const nm = nameCap( opt && opt.names ) || w.key;
            // (a fact that starts with the same name says it once: "Clavicle: Clavicle: the medial end …")
            const twice = text.slice( 0, nm.length + 1 ).toLowerCase() === nm.toLowerCase() + ':';
            li.append( el( 'b', null, nm ), ( frag ? ' ' : ': ' ) + ( twice ? text.slice( nm.length + 1 ).trim() : text ) );
            ul.append( li );
          }
          after.append( ul );
        }
        finish();
      } );
      b.dataset.key = o.key;
      list.append( b );
    }
    box.append( list );
  } else if ( view.kind === 'name_it' ) {
    // the item is shown on the model; she picks its name from four, or types it (the question's own
    // prompt, when the file gives one, in place of the fixed one: as for every other kind)
    box.append( el( 'p', 'rv-prompt', textOf( view.promptText ) || ( view.prompt ? t( view.prompt ) : '' ) ) );
    const settle = ( v, list ) => {
      after.append( verdictLine( v.ok ) );
      if ( hide ) { finish(); return; }
      const names = ( v.right || [] ).map( ( k ) => nameOf( engine.answerName( view.qid, k ) ) || k ).filter( Boolean );
      if ( names.length ) after.append( el( 'p', 'rv-answer', names.join( ', ' ) ) );
      finish();
    };
    if ( view.typed || ! view.options ) {
      typedForm( box, after, ( text ) => ctx.answer( { typed: text } ), settle, exam );
    } else {
      const list = el( 'div', 'rv-options' );
      for ( const o of view.options ) {
        const b = btn( nameCap( o.names ) || o.key, 'rv-option', () => {
          const v = ctx.answer( { pick: o.key } );
          if ( ! v.valid ) return;
          marked( list, v, o.key );
          settle( v );
        } );
        b.dataset.key = o.key;
        list.append( b );
      }
      box.append( list );
    }
  } else if ( view.kind === 'point_it' ) {
    // the name is shown; she taps the model (the feature hands the tap to box.tapAnswer)
    // the question's own prompt names the bone too ("Tap: base (proximal phalanx I)")
    box.append( el( 'p', 'rv-prompt', textOf( view.promptText ) || fill( t( 'q_point_it' ), { name: nameOf( view.names ) } ) ) );
    const hint = el( 'p', 'rv-note rv-tap-hint' );
    hint.insertAdjacentHTML( 'afterbegin', '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 11.5V5.4a1.6 1.6 0 0 1 3.2 0v5.1l4.6 1a2.4 2.4 0 0 1 1.9 2.7l-.6 3.5a3.6 3.6 0 0 1-3.5 3h-2.7a3.6 3.6 0 0 1-2.9-1.5l-3-4.1a1.5 1.5 0 0 1 2.3-1.9z"/><path d="M6.6 7.6a4.2 4.2 0 0 1 8-2.6"/></g></svg>' );
    hint.append( el( 'span', null, t( 'q_tap_hint' ) ) );
    box.append( hint );
    // she may not know where it is: the place is shown and it counts as not known (F55)
    let gaveUp = false;
    const dunno = btn( t( 'q_tap_dunno' ), 'rv-btn rv-dunno', () => {
      if ( gaveUp ) return;
      const v = ctx.answer( { show: true } );
      if ( ! v.valid ) return;
      gaveUp = true;
      hint.remove(); dunno.remove();
      after.append( verdictLine( false ) );
      if ( hide ) { finish(); return; }
      ctx.onRight && ctx.onRight();
      finish();
    } );
    box.append( dunno );
    box.tapAnswer = ( tap ) => {
      if ( gaveUp ) return true;
      const v = ctx.answer( { tap } );
      if ( ! v.valid ) return false;
      hint.remove(); dunno.remove();
      after.append( verdictLine( v.ok ) );
      if ( hide ) { finish(); return true; }
      if ( ! v.ok && v.touched && nameOf( engine.names( v.touched ) ) ) after.append( el( 'p', 'rv-fact', fill( t( 'q_touched' ), { name: nameOf( engine.names( v.touched ) ) } ) ) );
      ctx.onRight && ctx.onRight();
      finish();
      return true;
    };
  } else if ( view.kind === 'true_false' ) {
    // a multiple choice question with one proposed answer: true or false
    box.append( el( 'p', 'rv-prompt', textOf( view.promptText ) || ( view.prompt ? t( view.prompt ) : '' ) ) );
    box.append( el( 'p', 'rv-claim', fill( t( 'q_tf_claim' ), { name: nameOf( view.claimNames ) || view.claim } ) ) );
    box.append( el( 'p', 'rv-note', t( 'q_tf_ask' ) ) );
    const list = el( 'div', 'rv-row rv-tf' );
    for ( const val of [ true, false ] ) {
      const b = btn( t( val ? 'q_true' : 'q_false' ), 'rv-btn rv-option', () => {
        const v = ctx.answer( { pick: val } );
        if ( ! v.valid ) return;
        for ( const x of list.children ) {
          x.disabled = true;
          const mine = x.dataset.key === String( val );
          if ( hide ) { if ( mine ) x.classList.add( 'chosen' ); continue; }
          if ( x.dataset.key === String( v.claimTrue ) ) x.classList.add( 'right' );
          else if ( mine ) x.classList.add( 'wrong' );
        }
        sayStates( list );
        after.append( verdictLine( v.ok ) );
        if ( hide ) { finish(); return; }
        const rightName = ( v.right || [] ).map( ( k ) => nameOf( engine.answerName( view.qid, k ) ) || k ).join( ', ' );
        after.append( el( 'p', 'rv-answer', v.claimTrue ? t( 'q_tf_was_true' ) : fill( t( 'q_tf_was_false' ), { name: rightName } ) ) );
        finish();
      } );
      b.dataset.key = String( val );
      list.append( b );
    }
    box.append( list );
  } else if ( view.kind === 'choose_all' ) {
    // every right option is to be chosen; Check judges the set
    box.append( el( 'p', 'rv-prompt', fill( t( view.prompt ), { name: nameOf( view.names ) } ) ) );
    box.append( el( 'p', 'rv-note', t( 'q_choose_hint' ) ) );
    const list = el( 'div', 'rv-options rv-multi' );
    const check = judge = btn( t( exam ? 'exam_answer' : 'q_check' ), 'rv-btn rv-check' );
    check.disabled = true;
    const picked = () => [ ...list.children ].filter( ( x ) => x.getAttribute( 'aria-pressed' ) === 'true' ).map( ( x ) => x.dataset.key );
    for ( const o of view.options ) {
      const b = btn( nameCap( o.names ) || o.key, 'rv-option', () => {
        if ( b.disabled ) return;
        b.setAttribute( 'aria-pressed', String( b.getAttribute( 'aria-pressed' ) !== 'true' ) );
        check.disabled = ! picked().length;
      } );
      b.dataset.key = o.key;
      b.setAttribute( 'aria-pressed', 'false' );
      list.append( b );
    }
    check.addEventListener( 'click', () => {
      const v = ctx.answer( { picks: picked() } );
      if ( ! v.valid ) return;
      check.disabled = true;
      for ( const x of list.children ) {
        x.disabled = true;
        if ( hide ) continue;
        const on = x.getAttribute( 'aria-pressed' ) === 'true', right = v.right.includes( x.dataset.key );
        if ( right && on ) x.classList.add( 'right' );
        else if ( on ) x.classList.add( 'wrong' );
        else if ( right ) x.classList.add( 'missed' );
      }
      if ( ! hide ) sayStates( list );
      after.append( verdictLine( v.ok ) );
      if ( hide ) { finish(); return; }
      if ( ! v.ok ) after.append( el( 'p', 'rv-answer', capFirst( v.right.map( ( k ) => nameOf( engine.answerName( view.qid, k ) ) || k ).join( ', ' ) ) ) );
      finish();
    } );
    box.append( list );
  } else if ( view.kind === 'fill' ) {
    box.append( blankLine( textOf( view.text ) ) );
    const form = el( 'form', 'rv-form' );
    const input = el( 'input', 'rv-input' );
    input.type = 'text';
    input.autocomplete = 'off';
    input.setAttribute( 'autocapitalize', 'off' );
    input.spellcheck = false;
    input.setAttribute( 'aria-label', t( 'q_type_answer' ) );
  input.placeholder = t( 'q_type_answer' );
    const check = btn( t( exam ? 'exam_answer' : 'q_check' ), 'rv-btn rv-check' );
    check.type = 'submit';
    const show = btn( t( 'q_show_answer' ), 'rv-btn rv-show' );
    form.append( input, check );
    const settle = ( v ) => {
      input.disabled = check.disabled = show.disabled = true;
      after.append( verdictLine( v.ok ) );
      if ( hide ) { finish(); return; }
      const names = ( v.right || [] ).map( ( k ) => ( view.template === 'number' ? k : nameOf( engine.answerName( view.qid, k ) ) || k ) ).filter( Boolean );
      if ( names.length ) after.append( el( 'p', 'rv-answer', names.join( ', ' ) ) );
      finish();
    };
    form.addEventListener( 'submit', ( e ) => {
      e.preventDefault();
      if ( input.disabled ) return;
      const v = ctx.answer( { typed: input.value } );
      if ( v.valid ) settle( v );
    } );
    show.addEventListener( 'click', () => { const v = ctx.answer( { show: true } ); if ( v.valid ) settle( v ); } );
    box.append( form );
    if ( ! exam ) box.append( show );
  }
  // the foot of the question: what the model still does, then Skip (a test), and Next once it is answered
  // (has-acts: a button stands in it. Said here, not asked for with :has() in the styles: see tests/style_rules.mjs)
  const foot = el( 'div', 'rv-foot' + ( skip || judge ? ' has-acts' : '' ) );
  if ( ctx.lock ) {
    const p = el( 'p', 'rv-lock' );
    p.insertAdjacentHTML( 'afterbegin', '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></g></svg>' );
    p.append( el( 'span', null, ctx.lock ) );
    foot.append( p );
  }
  const acts = el( 'div', 'rv-acts' );
  acts.append( ...[ skip, judge, next ].filter( Boolean ) );
  foot.append( acts );
  box.append( after, foot );
  return box;
}
