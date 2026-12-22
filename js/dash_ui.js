// The review dashboard's screens (his ask, 2026-12-15): tiles, the practice tools and filters,
// the progress tree, the activity bars, her last tests, and "answer review" (one question at a
// time with her answer and the right one, the model beside it). Drawn by feat_review.js; the
// numbers come from dash.js. One language at a time.
import { fill, getLang, nameCap, nameOf, t, whyLine } from './i18n.js';
import { btn, dashBack, el } from './review_ui.js';
import { DASH_KINDS, underLayers } from './dash.js';
import { answerLine, askedLine, saidLine } from './exam.js';

const pct = ( x ) => ( x == null ? '–' : Math.round( x * 100 ) + '%' );
const textOf = ( v ) => ( v && typeof v === 'object' ? ( v[ getLang() ] || v.en || '' ) : '' );

// the jump bar at the top of the dashboard: each tab scrolls to its section (every control stays
// in one page, so nothing is ever two taps away)
export function dashNav( sections, body ) {
  const nav = el( 'nav', 'dash-nav' );
  nav.setAttribute( 'aria-label', t( 'dash_nav' ) );
  for ( const [ id, key ] of sections ) {
    const b = btn( t( key ), 'dash-nav-btn', () => {
      const target = body.querySelector( '#' + id );
      if ( target ) body.scrollTo( { top: topIn( target, body ) - nav.offsetHeight - 4, behavior: matchMedia( '(prefers-reduced-motion: reduce)' ).matches ? 'auto' : 'smooth' } );
    } );
    b.dataset.to = id;
    nav.append( b );
  }
  // the tab of the section in view is marked
  const spy = () => {
    let cur = sections[ 0 ][ 0 ];
    for ( const [ id ] of sections ) { const s = body.querySelector( '#' + id ); if ( s && topIn( s, body ) - nav.offsetHeight - 24 <= body.scrollTop ) cur = id; }
    if ( body.scrollTop + body.clientHeight >= body.scrollHeight - 4 ) cur = sections[ sections.length - 1 ][ 0 ];
    for ( const b of nav.children ) b.setAttribute( 'aria-current', String( b.dataset.to === cur ) );
  };
  nav.spy = spy;
  return nav;
}

// where an element starts inside a scrolled box, in the box's scroll units
export function topIn( node, box ) { return node.getBoundingClientRect().top - box.getBoundingClientRect().top + box.scrollTop; }

export function section( id, titleKey ) {
  const s = el( 'section', 'dash-sec' );
  s.id = id;
  if ( titleKey ) s.append( el( 'h3', 'dash-h', t( titleKey ) ) );
  return s;
}

// the four tiles: days in a row, today, the last 7 days, known well
export function tiles( ov ) {
  const box = el( 'div', 'dash-tiles' );
  box.id = 'dash-tiles';
  const tile = ( cls, big, small, extra ) => {
    const d = el( 'div', 'dash-tile ' + cls );
    d.append( el( 'p', 'dash-big', big ), el( 'p', 'dash-small', small ) );
    if ( extra ) d.append( extra );
    box.append( d );
  };
  tile( 'streak' + ( ov.streak ? ' on' : '' ), String( ov.streak ), t( ov.streak === 1 ? 'dash_streak_1' : 'dash_streak' ) );
  tile( 'today', String( ov.today ), ov.today ? fill( t( 'dash_today_right' ), { pct: pct( ov.todayRight / ov.today ) } ) : t( 'dash_today_none' ) );
  tile( 'week', pct( ov.weekAcc ), ov.week ? fill( t( 'dash_week' ), { n: ov.week } ) : t( 'dash_week_none' ) );
  tile( 'known', ov.known + '/' + ov.items, t( 'dash_known' ), stack( { known: ov.known, learning: ov.learning, fresh: ov.fresh, items: ov.items } ) );
  return box;
}

// a bar of three parts: known well, learning, not yet studied
export function stack( sum ) {
  const bar = el( 'div', 'dash-stack' );
  bar.setAttribute( 'role', 'img' );
  bar.setAttribute( 'aria-label', fill( t( 'dash_stack_say' ), { known: sum.known, learning: sum.learning, fresh: sum.fresh } ) );
  const all = Math.max( 1, sum.items );
  for ( const k of [ 'known', 'learning', 'fresh' ] ) {
    const s = el( 'span', 'st-' + k );
    s.style.width = ( 100 * sum[ k ] / all ) + '%';
    bar.append( s );
  }
  return bar;
}

export function legend() {
  const p = el( 'p', 'dash-legend' );
  for ( const k of [ 'known', 'learning', 'fresh' ] ) {
    const i = el( 'span', 'lg' );
    i.append( el( 'i', 'st-' + k ), t( 'dash_lg_' + k ) );
    p.append( i );
  }
  return p;
}

// a list of items (weak spots): name, right share, "Xem" shows it on the model
export function itemList( ids, { nameOf: name, statOf, onShow, max = 5, id } ) {
  const ul = el( 'ul', 'dash-items' );
  if ( id ) ul.id = id;
  for ( const k of ids.slice( 0, max ) ) {
    const s = statOf( k );
    const li = el( 'li' );
    const b = btn( '', 'dash-item', () => onShow( k ) );
    b.append( el( 'span', 'dash-dot ' + ( s.lastOk === false ? 'bad' : 'mid' ) ), el( 'span', 'dash-name', name( k ) ),
      el( 'span', 'dash-acc', s.n ? fill( t( 'dash_item_acc' ), { right: s.right, n: s.n } ) : '' ) );
    b.setAttribute( 'aria-label', name( k ) + ', ' + t( 'dash_show_model' ) );
    li.append( b );
    ul.append( li );
  }
  return ul;
}

// a chip row: the kinds of question asked by the quizzes and the tests
export function kindChips( kinds, onKinds ) {
  const box = el( 'div', 'dash-chips' );
  box.setAttribute( 'role', 'group' );
  box.setAttribute( 'aria-label', t( 'dash_kinds' ) );
  for ( const k of DASH_KINDS ) {
    const on = kinds.includes( k );
    const b = btn( t( 'kind_' + k ), 'dash-chip', () => {
      const next = on ? kinds.filter( ( x ) => x !== k ) : kinds.concat( k );
      if ( next.length ) onKinds( DASH_KINDS.filter( ( x ) => next.includes( x ) ) );
    } );
    b.dataset.kind = k;
    b.setAttribute( 'aria-pressed', String( on ) );
    box.append( b );
  }
  return box;
}

// a segmented switch
export function seg( label, items, value, onPick, data ) {
  const wrap = el( 'div', 'dash-field' );
  if ( label ) wrap.append( el( 'p', 'rv-label', label ) );
  const s = el( 'div', 'rv-seg' );
  s.setAttribute( 'role', 'group' );
  if ( label ) s.setAttribute( 'aria-label', label );
  for ( const [ v, key ] of items ) {
    const b = btn( t( key ), 'rv-seg-btn', () => onPick( v ) );
    b.dataset[ data ] = String( v );
    b.setAttribute( 'aria-pressed', String( v === value ) );
    s.append( b );
  }
  wrap.append( s );
  return wrap;
}

// one tool: a big button with a title, a line under it and a count
export function tool( { id, icon, title, line, count, onRun, disabled } ) {
  const b = btn( '', 'dash-tool', onRun );
  b.id = id;
  b.disabled = !! disabled;
  b.insertAdjacentHTML( 'afterbegin', '<svg class="dash-ico" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + ( ICONS[ icon ] || '' ) + '</g></svg>' );
  const words = el( 'span', 'dash-tool-words' );
  words.append( el( 'span', 'dash-tool-title', title ) );
  if ( line ) words.append( el( 'span', 'dash-tool-line', line ) );
  b.append( words );
  if ( count != null ) b.append( el( 'span', 'dash-count', String( count ) ) );
  return b;
}
const ICONS = {
  study: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z"/><path d="M4 20.5V5.5"/><path d="M9 8h7M9 11.5h5"/>',
  quick: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
  retry: '<path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 4v5h5"/>',
  weak: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
  test: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 8h6M9 12h6M9 16h3"/>',
};

// the progress tree: a region, its parts (under the names of their layers when it holds two or
// more: bones, muscles...), each part's landmarks (opened on demand: a few hundred rows would cost
// an old iPad its frame)
export function progressTree( tree, { labelOf, nameOf: name, layerOf, statOf, onStudy, onShow } ) {
  const box = el( 'div', 'dash-tree' );
  box.id = 'dash-tree';
  const row = ( label, sum, focus, cls ) => {
    const head = el( 'div', 'dash-row ' + cls );
    const words = el( 'span', 'dash-row-words' );
    words.append( el( 'span', 'dash-row-name', label ),
      el( 'span', 'dash-row-line', fill( t( 'dash_row_line' ), { known: sum.known, items: sum.items, acc: pct( sum.acc ) } ) ) );
    head.append( words, stack( sum ) );
    return head;
  };
  for ( const r of tree ) {
    const d = el( 'details', 'dash-region' );
    const s = el( 'summary' );
    s.append( row( labelOf( r ), r.sum, r.focus, 'region' ) );
    d.append( s );
    d.addEventListener( 'toggle', () => {
      if ( ! d.open || d.dataset.filled ) return;
      d.dataset.filled = '1';
      const go = btn( t( 'dash_study_region' ), 'rv-btn dash-row-go', () => onStudy( r.focus ) );
      d.append( go );
      for ( const b of underLayers( r.bones, layerOf ) ) {
        if ( b.head ) d.append( el( 'h4', 'rv-layer', b.head ) );
        const bd = el( 'details', 'dash-bone' );
        const bs = el( 'summary' );
        bs.append( row( name( b.id ), b.sum, b.focus, 'bone' ) );
        bd.append( bs );
        bd.addEventListener( 'toggle', () => {
          if ( ! bd.open || bd.dataset.filled ) return;
          bd.dataset.filled = '1';
          const acts = el( 'div', 'rv-row' );
          acts.append( btn( t( 'dash_study_part' ), 'rv-btn', () => onStudy( b.focus ) ), btn( t( 'dash_show_model' ), 'rv-btn', () => onShow( b.id ) ) );
          bd.append( acts );
          const ul = el( 'ul', 'dash-lms' );
          for ( const id of b.landmarks ) {
            const st = statOf( id );
            const li = el( 'li' );
            const lb = btn( '', 'dash-item', () => onShow( id ) );
            lb.append( el( 'span', 'dash-dot ' + dotOf( st ) ), el( 'span', 'dash-name', name( id ) ),
              el( 'span', 'dash-acc', st.n ? fill( t( 'dash_item_acc' ), { right: st.right, n: st.n } ) : t( 'dash_lg_fresh' ) ) );
            lb.setAttribute( 'aria-label', name( id ) + ', ' + t( 'dash_state_' + st.state ) + ( st.weak ? ', ' + t( 'dash_weak_word' ) : '' ) );
            li.append( lb );
            ul.append( li );
          }
          if ( b.landmarks.length ) bd.append( ul );
        } );
        d.append( bd );
      }
    } );
    box.append( d );
  }
  return box;
}
function dotOf( s ) { return s.weak ? 'bad' : s.state === 'known' ? 'good' : s.state === 'learning' ? 'mid' : 'none'; }

// the last 14 days: one bar a day (its height the answers, its dark part the right ones)
export function activityBars( days ) {
  const box = el( 'div', 'dash-act' );
  box.id = 'dash-activity';
  const max = Math.max( 1, ...days.map( ( d ) => d.n ) );
  const total = days.reduce( ( a, d ) => a + d.n, 0 );
  box.setAttribute( 'role', 'img' );
  box.setAttribute( 'aria-label', fill( t( 'dash_act_say' ), { n: total, days: days.filter( ( d ) => d.n ).length } ) );
  const bars = el( 'div', 'dash-bars' );
  for ( const d of days ) {
    const col = el( 'div', 'dash-bar' );
    col.title = d.day.slice( 8 ) + '/' + d.day.slice( 5, 7 ) + ': ' + d.n;
    const all = el( 'span', 'all' );
    all.style.height = ( 100 * d.n / max ) + '%';
    const ok = el( 'span', 'ok' );
    ok.style.height = d.n ? ( 100 * d.right / d.n ) + '%' : '0';
    all.append( ok );
    col.append( all );
    bars.append( col );
  }
  box.append( bars );
  const axis = el( 'div', 'dash-axis' );
  axis.append( el( 'span', null, fill( t( 'dash_days_ago' ), { n: days.length - 1 } ) ), el( 'span', null, t( 'dash_today_word' ) ) );
  box.append( axis );
  return box;
}

// her last tests: date, what it was, the score; a tap opens its answer review
export function historyList( list, { onOpen } ) {
  const ul = el( 'ul', 'dash-hist' );
  ul.id = 'dash-history';
  list.forEach( ( x, i ) => {
    const right = x.rows.filter( ( r ) => r.ok ).length;
    const li = el( 'li' );
    const b = btn( '', 'dash-item', () => onOpen( i ) );
    const d = new Date( x.at );
    const when = d.getDate() + '/' + ( d.getMonth() + 1 ) + ' ' + String( d.getHours() ).padStart( 2, '0' ) + ':' + String( d.getMinutes() ).padStart( 2, '0' );
    const mins = typeof x.took === 'number' ? Math.round( x.took / 60000 ) : null;
    const over = typeof x.over === 'number' && x.over > 0;
    b.append( el( 'span', 'dash-name', ( x.label || t( 'dash_test_' + x.kind ) ) ), el( 'span', 'dash-when' + ( over ? ' over' : '' ), when + ( mins != null ? ' · ' + fill( t( over ? 'dash_mins_over' : 'dash_mins' ), { n: Math.max( 1, mins ) } ) : '' ) ),
      el( 'span', 'dash-acc dash-score', right + '/' + x.rows.length ) );
    li.append( b );
    ul.append( li );
  } );
  return ul;
}

// ---- answer review: one question again, as she saw it, with her answer and the right one ----
// rows: [ { view, verdict|null, resp|null, ok } ]; i: the shown one; filter 'all' | 'wrong'
export function answerReview( { engine, rows, i, filter, onGo, onFilter, onBack, onDash = null, title } ) {
  const box = el( 'div', 'rv-areview' );
  box.id = 'answer-review';
  const head = el( 'div', 'rv-exam-head' );
  head.append( el( 'p', 'rv-clock', title || t( 'dash_review_answers' ) ) );
  const back = btn( t( 'dash_back_result' ), 'rv-btn', onBack );
  back.id = 'areview-back';
  head.append( back );
  box.append( head );
  const wrongN = rows.filter( ( r ) => ! r.ok ).length;
  box.append( seg( null, [ [ 'all', 'dash_f_all' ], [ 'wrong', 'dash_f_wrong' ] ], filter, onFilter, 'filter' ) );
  box.lastChild.querySelector( '[data-filter="wrong"]' ).textContent = fill( t( 'dash_f_wrong_n' ), { n: wrongN } );
  const shown = rows.map( ( r, k ) => k ).filter( ( k ) => filter === 'all' || ! rows[ k ].ok );
  // after answer review the dashboard is one tap away too (brief 63)
  if ( ! shown.length ) { box.append( el( 'p', 'rv-done', t( 'dash_none_wrong' ) ) ); if ( onDash ) box.append( dashBack( onDash, 'areview-dash' ) ); return box; }
  const at = Math.max( 0, shown.indexOf( i ) );
  const k = shown[ at ];
  const r = rows[ k ];
  box.append( el( 'p', 'rv-count', fill( t( 'dash_q_of' ), { i: k + 1, n: rows.length } ) ) );
  const v = r.view;
  const state = r.ok ? 'ok' : r.verdict || r.resp ? 'no' : 'skip';
  const verdict = el( 'p', 'rv-verdict ' + ( state === 'ok' ? 'ok' : 'no' ), t( state === 'ok' ? 'q_right' : state === 'no' ? 'q_wrong' : 'exam_unanswered' ) );
  box.append( verdict );
  box.append( el( 'p', 'rv-prompt', askedLine( engine, v ) ) );
  // the options as they stood, each marked: right, her wrong pick, a right one she missed
  const right = rightKeys( engine, v );
  const resp = r.resp || {};
  const mine = new Set( Array.isArray( resp.picks ) ? resp.picks : typeof resp.pick === 'string' ? [ resp.pick ] : [] );
  if ( v.options && v.options.length ) {
    const list = el( 'div', 'rv-options' );
    for ( const o of v.options ) {
      const b = el( 'div', 'rv-option' );
      b.textContent = nameCap( o.names ) || o.key;
      const isRight = right.includes( o.key ), isMine = mine.has( o.key );
      if ( isRight && ( isMine || v.kind !== 'choose_all' ) ) b.classList.add( 'right' );
      else if ( isMine ) b.classList.add( 'wrong' );
      else if ( isRight ) b.classList.add( 'missed' );
      if ( isMine ) b.classList.add( 'mine' );
      b.setAttribute( 'aria-label', b.textContent + ( isRight ? ', ' + t( 'q_opt_right' ) : '' ) + ( isMine ? ', ' + t( 'dash_your_pick' ) : '' ) );
      list.append( b );
    }
    box.append( list );
  }
  const said = saidLine( engine, v, r.verdict || ( r.resp ? { touched: r.resp.touched || null } : null ), r.resp && r.resp.tap ? { tap: true } : r.resp );
  if ( said ) box.append( el( 'p', 'rv-miss-said', said ) );
  const a = el( 'p', 'rv-answer' );
  a.append( el( 'b', null, t( 'exam_answer_was' ) + ' ' ), answerLine( engine, v, r.verdict ) );
  box.append( a );
  // the fact behind a multiple choice answer, when there is one
  if ( v.kind === 'mcq' && v.options ) {
    const o = v.options.find( ( x ) => right.includes( x.key ) );
    const why = o && ( textOf( o.whyText ) || ( () => { const w = engine.why( engine.question( v.qid ), o.key ); const f = w && w.fact && engine.facts.get( w.fact ); return f && engine.shown( f ) ? textOf( f.text ) : ''; } )() );
    if ( why ) box.append( el( 'p', 'rv-fact', whyLine( nameOf( o.names ), why ) ) );
  }
  if ( v.kind === 'point_it' || v.kind === 'name_it' || v.template === 'identity' ) box.append( el( 'p', 'rv-note', t( 'dash_on_model' ) ) );
  const nav = el( 'div', 'rv-row' );
  const prev = btn( t( 'dash_prev' ), 'rv-btn', () => onGo( shown[ at - 1 ] ) );
  prev.id = 'areview-prev';
  prev.disabled = at === 0;
  const next = btn( t( 'dash_next' ), 'rv-btn rv-primary-alt', () => onGo( shown[ at + 1 ] ) );
  next.id = 'areview-next';
  next.disabled = at >= shown.length - 1;
  nav.append( prev, next );
  box.append( nav );
  if ( onDash ) box.append( dashBack( onDash, 'areview-dash' ) );
  box.shownIndex = k;
  return box;
}

// the right option keys of a question
export function rightKeys( engine, view ) {
  const q = engine.question( view.qid );
  if ( ! q ) return [];
  if ( q.kind === 'choose_all' ) return q.right.slice();
  if ( q.kind === 'true_false' ) return [];
  try { return [ engine.answerOf( q ) ].filter( Boolean ); } catch ( e ) { return []; }
}
