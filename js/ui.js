// DOM helpers: parts list, name card, speed panel, toasts.
import { t, nameOf, getLang, fill } from './i18n.js';
import { tipsData, tipFor, classTipFor, classTipKey } from './tips.js';

export const $ = ( id ) => document.getElementById( id );

const CLASS_ORDER = [ 'cranial', 'facial', 'hyoid', 'teeth_upper', 'teeth_lower' ];
const BONE_ORDER = [
  'frontal_bone', 'parietal_bone_r', 'parietal_bone_l', 'occipital_bone', 'temporal_bone_r', 'temporal_bone_l',
  'sphenoid_bone', 'ethmoid_bone',
  'nasal_bone_r', 'nasal_bone_l', 'lacrimal_bone_r', 'lacrimal_bone_l', 'zygomatic_bone_r', 'zygomatic_bone_l',
  'maxilla_r', 'maxilla_l', 'palatine_bone_r', 'palatine_bone_l', 'inferior_nasal_concha_r', 'inferior_nasal_concha_l',
  'vomer', 'mandible', 'hyoid_bone',
];
// Teeth in arch order as seen from the front: right side back-to-front, then left front-to-back.
function toothRank( fdi ) {
  const q = Math.floor( fdi / 10 ), n = fdi % 10;
  return ( q === 1 || q === 4 ) ? 10 - n : 10 + n;
}

export function orderedGroups( manifest ) {
  const groups = new Map( CLASS_ORDER.map( ( c ) => [ c, [] ] ) );
  for ( const p of manifest.parts ) {
    if ( ! groups.has( p.class ) ) groups.set( p.class, [] );
    groups.get( p.class ).push( p );
  }
  for ( const list of groups.values() ) {
    list.sort( ( a, b ) => {
      if ( a.fdi && b.fdi ) return toothRank( a.fdi ) - toothRank( b.fdi );
      const ia = BONE_ORDER.indexOf( a.id ), ib = BONE_ORDER.indexOf( b.id );
      return ( ia < 0 ? 99 : ia ) - ( ib < 0 ? 99 : ib );
    } );
  }
  return [ ...groups ].filter( ( [ , l ] ) => l.length );
}

// A class tip under a group heading of the parts list: hook, then a More / Less button
// that opens the longer text below it. Filled by refreshPartsList (current language).
function classTipBlock( cls, onToggle ) {
  const box = document.createElement( 'div' );
  box.className = 'tip tip-list';
  box.dataset.tipCls = classTipKey( cls );
  box.hidden = true;
  const hook = document.createElement( 'p' );
  hook.className = 'tip-hook';
  hook.append( $( 'card-tip' ).querySelector( '.bulb' ).cloneNode( true ), document.createElement( 'span' ) );
  const more = document.createElement( 'p' );
  more.className = 'tip-more';
  more.id = 'tip-more-' + cls;
  more.hidden = true;
  const btn = document.createElement( 'button' );
  btn.type = 'button';
  btn.className = 'tip-toggle';
  btn.setAttribute( 'aria-expanded', 'false' );
  btn.setAttribute( 'aria-controls', more.id );
  const bt = document.createElement( 'span' );
  bt.className = 'tip-toggle-text';
  const chev = document.createElement( 'span' );
  chev.className = 'chev';
  chev.setAttribute( 'aria-hidden', 'true' );
  btn.append( bt, chev );
  btn.addEventListener( 'click', () => {
    more.hidden = ! more.hidden;
    fillToggle( btn, ! more.hidden );
    onToggle?.();
  } );
  box.append( hook, btn, more );
  return box;
}

function fillToggle( btn, open ) {
  const d = tipsData();
  btn.setAttribute( 'aria-expanded', String( open ) );
  btn.querySelector( '.tip-toggle-text' ).textContent = d ? nameOf( open ? d.less_label : d.more_label ) : '';
}

export function buildPartsList( manifest, onPick ) {
  const list = $( 'parts-list' );
  list.textContent = '';
  const tipShown = new Set();
  for ( const [ cls, parts ] of orderedGroups( manifest ) ) {
    const h = document.createElement( 'div' );
    h.className = 'group-title';
    h.dataset.cls = cls;
    list.append( h );
    // class tip once per tip: the teeth tip (FDI numbers of both jaws) under the first tooth group only
    const key = classTipKey( cls );
    if ( [ 'cranial', 'facial', 'teeth' ].includes( key ) && ! tipShown.has( key ) ) {
      tipShown.add( key );
      list.append( classTipBlock( cls ) );
    }
    for ( const p of parts ) {
      const b = document.createElement( 'button' );
      b.type = 'button';
      b.className = 'part-btn';
      b.dataset.id = p.id;
      b.innerHTML = '<span class="dot"></span><span class="nm"></span><span class="tag"></span>';
      b.querySelector( '.dot' ).style.background = p.color;
      b.addEventListener( 'click', () => onPick( p.id ) );
      list.append( b );
    }
  }
  $( 'parts-count' ).textContent = '(' + manifest.parts.length + ')';
}

// how many parts are shown (not hidden); every part before the model is there
export function shownParts( manifest, viewer ) {
  let n = 0;
  for ( const p of manifest.parts ) if ( ! viewer?.parts.get( p.id )?.hidden ) n ++;
  return n;
}

// The line under the name card's buttons: how to see several parts together, or (when some are
// hidden) how many are shown and where to add more. Uses the real labels of the buttons.
// True when the line changed its form (no line, the hint, the count): only that can change its
// height, so only then must the free area be measured again (a count from 3 to 4 cannot).
let keepForm = null;
export function renderKeepHint( manifest, viewer ) {
  const el = $( 'keep-hint' );
  const total = manifest.parts.length, n = shownParts( manifest, viewer );
  const form = ! el ? 'none' : n >= total ? 'hint' : 'count';
  const changed = form !== keepForm;
  keepForm = form;
  if ( ! el ) return changed;
  const text = n >= total ? fill( t( 'keep_hint' ), { isolate: t( 'isolate' ), parts: t( 'parts' ) } )
    : fill( t( 'keep_count' ), { n, total, parts: t( 'parts' ) } );
  if ( el.textContent !== text ) el.textContent = text;
  return changed;
}

export function refreshPartsList( manifest, viewer ) {
  const byId = new Map( manifest.parts.map( ( p ) => [ p.id, p ] ) );
  // the count beside "Parts": (51) with everything shown, (3/51) when not
  const total = manifest.parts.length, shown = shownParts( manifest, viewer );
  $( 'parts-count' ).textContent = shown >= total ? '(' + total + ')' : '(' + shown + '/' + total + ')';
  document.querySelectorAll( '#parts-list .group-title' ).forEach( ( h ) => { h.textContent = nameOf( manifest.classes[ h.dataset.cls ] ) || h.dataset.cls; } );
  document.querySelectorAll( '#parts-list .tip-list' ).forEach( ( box ) => {
    const tip = classTipFor( box.dataset.tipCls );
    box.hidden = ! tip;
    if ( ! tip ) return;
    box.querySelector( '.tip-hook span' ).textContent = nameOf( tip.hook );
    const more = box.querySelector( '.tip-more' );
    more.textContent = nameOf( tip.more );
    fillToggle( box.querySelector( '.tip-toggle' ), ! more.hidden );
  } );
  document.querySelectorAll( '#parts-list .part-btn' ).forEach( ( b ) => {
    const p = byId.get( b.dataset.id );
    const st = viewer?.parts.get( p.id );
    b.querySelector( '.nm' ).textContent = nameOf( p );
    const hidden = !! st?.hidden;
    b.querySelector( '.tag' ).textContent = hidden ? t( 'hidden' ) : ( p.fdi ? String( p.fdi ) : '' );
    b.classList.toggle( 'is-hidden', hidden );
    b.classList.toggle( 'on', viewer?.selected === p.id );
    b.setAttribute( 'aria-pressed', viewer?.selected === p.id ? 'true' : 'false' );
  } );
}

export function scrollPartIntoView( id ) {
  const list = $( 'parts-list' );
  const b = list.querySelector( `.part-btn[data-id="${ id }"]` );
  if ( ! b || list.hidden ) return;
  // scroll the list only (scrollIntoView may also scroll the fixed page when the list is clipped)
  const lr = list.getBoundingClientRect(), br = b.getBoundingClientRect();
  const top = lr.top + list.clientTop + 4, bottom = lr.top + list.clientTop + list.clientHeight - 4;
  // a group heading and class tip right above the row come along, so they are never cut in half
  const above = [];
  for ( let e = b.previousElementSibling; e && /\b(group-title|tip-list)\b/.test( e.className ); e = e.previousElementSibling ) {
    if ( ! e.hidden ) above.push( e.getBoundingClientRect() );
  }
  const blockTop = above.length ? above[ above.length - 1 ].top : br.top;
  let d = 0;
  if ( br.bottom - blockTop <= bottom - top ) {
    // the row and what is above it fit: show them in full
    if ( blockTop < top ) d = blockTop - top;
    else if ( br.bottom > bottom ) d = br.bottom - bottom;
  } else if ( br.top < top || br.bottom > bottom || above.some( ( r ) => r.top < top && r.bottom > top ) ) {
    // they do not fit: the row goes to the top, nothing above it shows cut off
    d = br.top - top;
  }
  if ( d ) list.scrollTop += d;
}

export function renderCard( manifest, part, open = false ) {
  const card = $( 'card' );
  if ( ! part ) { card.hidden = true; return; }
  const other = getLang() === 'vi' ? 'en' : 'vi';
  $( 'card-name' ).textContent = nameOf( part );
  $( 'card-alt' ).textContent = part[ other ] || '';
  $( 'card-alt' ).lang = other;
  const facts = [];
  facts.push( [ t( 'group' ), nameOf( manifest.classes[ part.class ] ) ] );
  const side = part.side === 'L' ? t( 'side_left' ) : part.side === 'R' ? t( 'side_right' ) : t( 'side_mid' );
  facts.push( [ t( 'side' ), side ] );
  if ( part.fdi ) facts.push( [ t( 'fdi' ), String( part.fdi ) ] );
  const dl = $( 'card-facts' );
  dl.textContent = '';
  for ( const [ k, v ] of facts ) {
    const dt = document.createElement( 'dt' ); dt.textContent = k;
    const dd = document.createElement( 'dd' ); dd.textContent = v;
    dl.append( dt, dd );
  }
  renderCardTip( part, open );
  card.hidden = false;
}

// The memory tip on the name card, in the current language; `open` shows the longer text.
export function renderCardTip( part, open ) {
  const tip = tipFor( part );
  const box = $( 'card-tip' );
  box.hidden = ! tip;
  if ( ! tip ) return;
  const d = tipsData();
  $( 'card-tip-label' ).textContent = nameOf( d.label );
  $( 'card-tip-hook' ).textContent = nameOf( tip.hook );
  $( 'card-tip-text' ).textContent = nameOf( tip.more );
  $( 'card-tip-text' ).hidden = ! open;
  fillToggle( $( 'card-tip-toggle' ), open );
}

export function renderFacts( el, rows ) {
  el.textContent = '';
  for ( const [ k, v ] of rows ) {
    const dt = document.createElement( 'dt' ); dt.textContent = k;
    const dd = document.createElement( 'dd' ); dd.textContent = v;
    el.append( dt, dd );
  }
}

export function renderResults( results ) {
  const el = $( 'speed-results' );
  if ( ! results.length ) { el.textContent = ''; return; }
  const f = ( x, d = 1 ) => ( Number.isFinite( x ) ? x.toFixed( d ) : '-' );
  let html = '<table><thead><tr><th>Run</th><th>fps</th><th>med ms</th><th>p95 ms</th><th>worst</th><th>render ms</th></tr></thead><tbody>';
  results.forEach( ( r, i ) => {
    for ( const ph of r.phases ) {
      const label = `${ i + 1 }. ${ r.level }${ r.outlines ? '' : ' no-outl.' }${ r.stress > 1 ? ' x' + r.stress : '' } ${ ph.name } @${ ph.ratio }${ ph.timerMode ? ' timer (not valid)' : '' }`;
      html += `<tr${ ph.timerMode ? ' class="invalid"' : '' }><td>${ label }</td><td>${ f( ph.fps ) }</td><td>${ f( ph.median ) }</td><td>${ f( ph.p95 ) }</td><td>${ f( ph.worst ) }</td><td>${ f( ph.renderMs, 2 ) }</td></tr>`;
    }
  } );
  el.innerHTML = html + '</tbody></table>';
}

let toastTimer = 0;
// A toast; ms = 0 keeps it up. `action` ({ label, fn }) adds a button to it.
export function notice( text, ms = 3500, action = null ) {
  const n = $( 'notice' );
  n.textContent = '';
  const s = document.createElement( 'span' );
  s.textContent = text;
  n.append( s );
  if ( action ) {
    const b = document.createElement( 'button' );
    b.type = 'button';
    b.textContent = action.label;
    b.addEventListener( 'click', action.fn );
    n.append( b );
  }
  n.classList.toggle( 'has-action', !! action );
  n.hidden = ! text;
  n.classList.remove( 'fade' );
  clearTimeout( toastTimer );
  if ( ms && text ) toastTimer = setTimeout( () => { n.classList.add( 'fade' ); setTimeout( () => { n.hidden = true; }, 320 ); }, ms );
}

export function setPressed( groupId, attr, value ) {
  document.querySelectorAll( `#${ groupId } button` ).forEach( ( b ) => b.setAttribute( 'aria-pressed', String( b.dataset[ attr ] === String( value ) ) ) );
}

export function setProgress( frac ) {
  const p = $( 'progress' );
  if ( frac === null ) { p.hidden = true; $( 'progress-fill' ).style.width = '0%'; return; }
  p.hidden = false;
  const pct = Math.round( Math.max( 0, Math.min( 1, frac ) ) * 100 );
  $( 'progress-fill' ).style.width = pct + '%';
  p.setAttribute( 'aria-valuenow', String( pct ) );
}
