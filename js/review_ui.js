// The daily review's screens (lean 1b plan, pass 3): the start page, the three question views
// (reveal, multiple choice, fill in the blank), the end line, and the card's Questions tab.
// One language at a time; no score, no badges, no draft marks.
import { fill, getLang, nameOf, t } from './i18n.js';
import { MODES } from './review.js';
import { shortDate } from './progress.js';

export function el( tag, className, text ) {
  const node = document.createElement( tag );
  if ( className ) node.className = className;
  if ( text != null && text !== '' ) node.textContent = text;
  return node;
}
export function btn( text, className, run ) {
  const b = el( 'button', className, text );
  b.type = 'button';
  if ( run ) b.addEventListener( 'click', run );
  return b;
}
const textOf = ( v ) => ( v && typeof v === 'object' ? ( v[ getLang() ] || v.en || '' ) : '' );

// the shown sentence of a fact (only cross-checked facts reach a question: progress.js)
function factText( engine, id ) {
  const f = id && engine.facts.get( id );
  return f && engine.shown( f ) ? textOf( f.text ) : '';
}

// The start page: what is due, Start, the mode switch. plan: Runner.plan().
export function startPage( { plan, mode, onMode, onStart, notSaved, landmarks, onLandmarks } ) {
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

// One question. ctx: { engine, answer( resp ) -> verdict, onNext(), last, counter }
export function questionView( view, ctx ) {
  const { engine } = ctx;
  const box = el( 'div', 'rv-q' );
  box.dataset.kind = view.kind;
  box.dataset.qid = view.qid;
  if ( ctx.counter ) box.append( el( 'p', 'rv-count', ctx.counter ) );
  const after = el( 'div', 'rv-after' );
  const next = btn( t( 'review_next' ), 'rv-primary rv-next', () => ctx.onNext() );
  next.hidden = true;
  const verdictLine = ( ok ) => {
    const p = el( 'p', 'rv-verdict ' + ( ok ? 'ok' : 'no' ), t( ok ? 'q_right' : 'q_wrong' ) );
    p.setAttribute( 'role', 'status' );
    return p;
  };
  const finish = () => { next.hidden = false; next.focus( { preventScroll: true } ); };

  if ( view.kind === 'reveal' ) {
    const identity = view.template === 'identity';
    if ( identity ) box.append( el( 'h3', 'rv-name', nameOf( ( ctx.titleOf && ctx.titleOf( view ) ) || view.names ) ) );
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
      finish();
    };
    const yes = btn( t( 'q_remembered' ), 'rv-btn', () => mark( 'remembered' ) );
    yes.dataset.mark = 'remembered';
    const no = btn( t( 'q_not_yet' ), 'rv-btn', () => mark( 'not_yet' ) );
    no.dataset.mark = 'not_yet';
    marks.append( yes, no );
    if ( identity ) {
      box.append( back, marks );
    } else {
      // the answer is hidden until she asks for it
      back.hidden = true;
      marks.hidden = true;
      const show = btn( t( 'q_show_answer' ), 'rv-btn rv-show', () => { show.hidden = true; back.hidden = false; marks.hidden = false; } );
      box.append( show, back, marks );
    }
  } else if ( view.kind === 'mcq' ) {
    box.append( el( 'p', 'rv-prompt', textOf( view.promptText ) || ( view.prompt ? t( view.prompt ) : '' ) ) );
    const list = el( 'div', 'rv-options' );
    for ( const o of view.options ) {
      const b = btn( nameOf( o.names ) || o.key, 'rv-option', () => {
        const v = ctx.answer( { pick: o.key } );
        if ( ! v.valid ) return;
        for ( const x of list.children ) {
          x.disabled = true;
          if ( v.right.includes( x.dataset.key ) ) x.classList.add( 'right' );
          else if ( x.dataset.key === o.key ) x.classList.add( 'wrong' );
        }
        after.append( verdictLine( v.ok ) );
        const right = ( v.why || [] ).find( ( w ) => v.right.includes( w.key ) );
        const rightText = right && ( textOf( right.whyText ) || factText( engine, right.fact ) );
        if ( rightText ) after.append( el( 'p', 'rv-fact', rightText ) );
        const others = ( v.why || [] ).filter( ( w ) => ! v.right.includes( w.key ) )
          .map( ( w ) => [ w, textOf( w.whyText ) || factText( engine, w.fact ) ] ).filter( ( x ) => x[ 1 ] );
        if ( others.length ) {
          after.append( el( 'p', 'rv-why-head', t( 'q_why_not' ) ) );
          const ul = el( 'ul', 'rv-why' );
          for ( const [ w, text ] of others ) {
            const li = el( 'li' );
            const opt = view.options.find( ( x ) => x.key === w.key );
            li.append( el( 'b', null, nameOf( opt && opt.names ) || w.key ), ': ' + text );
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
  } else if ( view.kind === 'fill' ) {
    const text = textOf( view.text );
    const p = el( 'p', 'rv-prompt rv-fill' );
    const parts = text.split( '____' );
    parts.forEach( ( s, i ) => { p.append( s ); if ( i < parts.length - 1 ) p.append( el( 'span', 'rv-blank', '   ' ) ); } );
    box.append( p );
    const form = el( 'form', 'rv-form' );
    const input = el( 'input', 'rv-input' );
    input.type = 'text';
    input.autocomplete = 'off';
    input.setAttribute( 'autocapitalize', 'off' );
    input.spellcheck = false;
    input.setAttribute( 'aria-label', t( 'q_type_answer' ) );
    const check = btn( t( 'q_check' ), 'rv-btn rv-check' );
    check.type = 'submit';
    const show = btn( t( 'q_show_answer' ), 'rv-btn rv-show' );
    form.append( input, check );
    const settle = ( v ) => {
      input.disabled = check.disabled = show.disabled = true;
      after.append( verdictLine( v.ok ) );
      const names = ( v.right || [] ).map( ( k ) => ( view.template === 'number' ? k : nameOf( engine.names( k ) ) || k ) ).filter( Boolean );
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
    box.append( form, show );
  }
  box.append( after, next );
  return box;
}
