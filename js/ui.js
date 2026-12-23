// DOM helpers: name card, speed panel, toasts (the parts tree is in tree.js).
import { t, nameOf, getLang, fill } from './i18n.js';
import { renderAka, renderLatin } from './content.js';

export const $ = ( id ) => document.getElementById( id );

// How far the part card is scrolled. Its body scrolls on a wide screen, the whole sheet on an upright one (css/app.css
// "the upright sheet, content first"): both are read and set, the one that does not scroll stays at 0. With nothing
// given the card goes to its top (another part, another tab, a landmark). A place it already has is not set again: that
// would stop a flick on an iPad.
const CARD_SCROLLS = [ 'card', 'card-body' ];
export const cardScroll = () => CARD_SCROLLS.map( ( id ) => $( id ).scrollTop );
export const scrollCard = ( to = [ 0, 0 ] ) => CARD_SCROLLS.map( $ ).forEach( ( box, i ) => { if ( box.scrollTop !== to[ i ] ) box.scrollTop = to[ i ]; } );
// The card at its top, but on the upright sheet, which shows a few lines, with this element of it right under the
// rows that stay on top.
export function leadCard( first ) {
  scrollCard();
  const sheet = $( 'card' ), tabs = $( 'card-tabs' );
  if ( first && tabs && getComputedStyle( sheet ).overflowY === 'auto' ) sheet.scrollTop = first.getBoundingClientRect().top - tabs.getBoundingClientRect().bottom;
}

// Teeth in arch order as seen from the front: right side back-to-front, then left front-to-back.
function toothRank( fdi ) {
  const q = Math.floor( fdi / 10 ), n = fdi % 10;
  return ( q === 1 || q === 4 ) ? 10 - n : 10 + n;
}

// The same tooth in the other numbering systems (permanent teeth; FDI quadrant 1-4, tooth 1-8 from
// the midline). Universal: 1 = upper right third molar, on round the upper arch to 16 (upper left
// third molar), 17 = lower left third molar, round to 32 (lower right third molar). Palmer (first
// called Zsigmondy): 1-8 from the midline, the quadrant shown by an angle on the midline side:
// upper right 6┘, upper left └6, lower right 6┐, lower left ┌6.
// Sources: en.wikipedia.org/wiki/Dental_notation; Mustansiriyah University dental anatomy lecture 3.
export function toothNumbers( fdi ) {
  const q = Math.floor( fdi / 10 ), n = fdi % 10;
  if ( q < 1 || q > 4 || n < 1 || n > 8 ) return null;
  const universal = [ 9 - n, 8 + n, 25 - n, 24 + n ][ q - 1 ];
  const palmer = [ n + '┘', '└' + n, '┌' + n, n + '┐' ][ q - 1 ];
  return { universal, palmer };
}

export function orderedGroups( manifest, { classOrder = [], boneOrder = [] } = {} ) {
  const groups = new Map( classOrder.map( ( c ) => [ c, [] ] ) );
  for ( const p of manifest.parts ) {
    if ( ! groups.has( p.class ) ) groups.set( p.class, [] );
    groups.get( p.class ).push( p );
  }
  for ( const list of groups.values() ) {
    list.sort( ( a, b ) => {
      if ( a.fdi && b.fdi ) return toothRank( a.fdi ) - toothRank( b.fdi );
      const ia = boneOrder.indexOf( a.id ), ib = boneOrder.indexOf( b.id );
      return ( ia < 0 ? 99 : ia ) - ( ib < 0 ? 99 : ib );
    } );
  }
  return [ ...groups ].filter( ( [ , l ] ) => l.length );
}

// how many parts are shown (not hidden), of how many; every part before the model is there. The parts of a layer
// that is turned off are in neither number: the parts list leaves them out (js/tree.js)
export function partCounts( manifest, viewer ) {
  let n = 0, total = 0;
  for ( const p of manifest.parts ) {
    if ( viewer?.layerOff?.size && viewer.layersOffOf( p.id ).length ) continue;
    total ++;
    if ( ! viewer?.parts.get( p.id )?.hidden ) n ++;
  }
  return { n, total };
}
export const shownParts = ( manifest, viewer ) => partCounts( manifest, viewer ).n;

// The line under the name card's buttons: how to see several parts together, or (when some are
// hidden) how many are shown and where to add more. Uses the real labels of the buttons.
// True when the line changed its form (no line, the hint, the count): only that can change its
// height, so only then must the free area be measured again (a count from 3 to 4 cannot).
let keepForm = null;
const HINT_KEY = 'skull.keepHintVisits';
let hintSeen = 0, hintVisits = 0;
export function renderKeepHint( manifest, viewer ) {
  const el = $( 'keep-hint' );
  const { n, total } = partCounts( manifest, viewer );
  const form = ! el ? 'none' : n >= total ? 'hint' : 'count';
  const changed = form !== keepForm;
  keepForm = form;
  if ( ! el ) return changed;
  const text = n >= total ? fill( t( 'keep_hint' ), { isolate: t( 'isolate' ), parts: t( 'parts' ) } )
    : fill( t( 'keep_count' ), { n, total, parts: t( 'parts' ) } );
  if ( el.textContent !== text ) el.textContent = text;
  // the how-to line is shown on the first few visits only (a count of the parts shown always is)
  if ( changed && form === 'hint' ) hintSeen += 1;
  if ( changed && form === 'hint' && hintSeen === 1 ) {
    try { hintVisits = ( parseInt( localStorage.getItem( HINT_KEY ), 10 ) || 0 ) + 1; localStorage.setItem( HINT_KEY, String( hintVisits ) ); } catch ( e ) { hintVisits = 1; }
  }
  el.classList.toggle( 'learnt', form === 'hint' && hintVisits > 3 );
  return changed;
}

export function renderCard( manifest, part, side = part?.side ) {
  const card = $( 'card' );
  if ( ! part ) { card.hidden = true; return; }
  const other = getLang() === 'vi' ? 'en' : 'vi';
  $( 'card-name' ).textContent = nameOf( part );
  // one language only: the line under the name holds the page language's own other names ("còn gọi: …" / "also called: …")
  renderAka( $( 'card-alt' ), part.id, t( 'aka' ) );
  renderLatin( $( 'card-latin' ), part.id );
  const facts = [];
  facts.push( [ t( 'group' ), nameOf( manifest.classes[ part.class ] ) ] );
  const sideLabel = side === 'L' ? t( 'side_left' ) : side === 'R' ? t( 'side_right' ) : t( 'side_mid' );
  // (a part with no side at all, such as a layer inside bone, has no side row)
  if ( side !== 'none' ) facts.push( [ t( 'side' ), sideLabel ] );
  if ( part.fdi ) {
    facts.push( [ t( 'fdi' ), String( part.fdi ) ] );
    const other = toothNumbers( part.fdi );
    if ( other ) facts.push( [ t( 'tooth_universal' ), String( other.universal ) ], [ t( 'tooth_palmer' ), other.palmer ] );
  }
  const dl = $( 'card-facts' );
  dl.textContent = '';
  for ( const [ k, v ] of facts ) {
    const dt = document.createElement( 'dt' ); dt.textContent = k;
    const dd = document.createElement( 'dd' ); dd.textContent = v;
    dl.append( dt, dd );
  }
  // the memory tip is drawn by the section card (js/tips_view.js); #card-tip only keeps the bulb
  $( 'card-tip' ).hidden = true;
  card.hidden = false;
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
// A toast; ms = 0 keeps it up. `action` ({ label, fn }) adds a button to it. `text` may also be a
// list of [ text, lang ]: one line each, in that order (a notice in both languages).
// A notice. `text` is a string, a list of [ line, lang ] pairs, or a function returning either (so
// the notice can be written again in the new language: refreshNotice, called on a language switch).
// `action.label` may be a function too.
let noticeNow = null; // { text, action } while a notice is up
function noticeDraw( n, text, action ) {
  n.textContent = '';
  if ( typeof text === 'function' ) text = text();
  if ( Array.isArray( text ) ) {
    for ( const [ s, l ] of text ) {
      const line = document.createElement( 'span' );
      line.className = 'line';
      line.lang = l;
      line.textContent = s;
      n.append( line );
    }
    text = text.map( ( x ) => x[ 0 ] ).join( '' );
  } else {
    const s = document.createElement( 'span' );
    s.textContent = text;
    n.append( s );
  }
  if ( action ) {
    const b = document.createElement( 'button' );
    b.type = 'button';
    b.textContent = typeof action.label === 'function' ? action.label() : action.label;
    if ( action.aria ) b.setAttribute( 'aria-label', typeof action.aria === 'function' ? action.aria() : action.aria );
    if ( action.cls ) b.classList.add( action.cls );
    b.addEventListener( 'click', action.fn );
    n.append( b );
  }
  return text;
}
export function notice( text, ms = 3500, action = null ) {
  const n = $( 'notice' );
  noticeNow = typeof text === 'function' || typeof action?.label === 'function' ? { text, action } : null;
  text = noticeDraw( n, text, action );
  n.classList.toggle( 'has-action', !! action );
  n.hidden = ! text;
  n.classList.remove( 'fade' );
  clearTimeout( toastTimer );
  if ( ms && text ) toastTimer = setTimeout( () => { n.classList.add( 'fade' ); setTimeout( () => { n.hidden = true; }, 320 ); }, ms );
}
// The language changed: a notice that is up is written again (its time on screen is not changed)
export function refreshNotice() {
  const n = $( 'notice' );
  if ( ! noticeNow || n.hidden ) return;
  noticeDraw( n, noticeNow.text, noticeNow.action );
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
