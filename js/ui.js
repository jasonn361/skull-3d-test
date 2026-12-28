// DOM helpers: name card, speed panel, toasts (the parts tree is in tree.js).
import { t, nameOf, getLang, fill } from './i18n.js';
import { renderAka, renderLatin } from './content.js';

export const $ = ( id ) => document.getElementById( id );

// A name for a narrow place, as nodes. A word of `long` letters or more can be wider than its place, so it may be
// divided where it is built from two, after the last "o" with six letters on each side ("metacarpo-phalangeal"; it
// was cut anywhere). The hyphen is drawn by the style sheet (.soft): what the page says stays the name.
export function softName( name, long = 18 ) {
  const out = [];
  let from = 0;
  for ( const word of name.matchAll( /\p{L}+/gu ) ) {
    const first = word[ 0 ].length >= long && word[ 0 ].match( /^.{5,}o(?=.{6,}$)/ );
    if ( ! first ) continue;
    const at = word.index + first[ 0 ].length, soft = document.createElement( 'span' );
    soft.className = 'soft';
    out.push( name.slice( from, at ), soft );
    from = at;
  }
  return [ ...out, name.slice( from ) ];
}
export function writeName( box, name, long ) {
  if ( box.textContent !== name ) box.replaceChildren( ...softName( name, long ) );
}

// How far the part card is scrolled. Its body scrolls on a wide screen, the whole sheet on an upright one (css/app.css
// "the upright sheet, content first"): both are read and set, the one that does not scroll stays at 0. With nothing
// given the card goes to its top (another part, another tab, a landmark). A place it already has is not set again: that
// would stop a flick on an iPad.
const CARD_SCROLLS = [ 'card', 'card-body' ];
export const cardScroll = () => CARD_SCROLLS.map( ( id ) => $( id ).scrollTop );
export const scrollCard = ( to = [ 0, 0 ] ) => CARD_SCROLLS.map( $ ).forEach( ( box, i ) => { if ( box.scrollTop !== to[ i ] ) box.scrollTop = to[ i ]; } );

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
  // (redesign: one quiet line under the name. The group and the side read without their labels,
  // which a screen reader still gets: the third value marks such a row)
  const facts = [];
  facts.push( [ t( 'group' ), nameOf( manifest.classes[ part.class ] ), true ] );
  const sideLabel = side === 'L' ? t( 'side_left' ) : side === 'R' ? t( 'side_right' ) : t( 'side_mid' );
  // (a part with no side at all, such as a layer inside bone, has no side row)
  if ( side !== 'none' ) facts.push( [ t( 'side' ), sideLabel, true ] );
  if ( part.fdi ) {
    facts.push( [ t( 'fdi' ), String( part.fdi ) ] );
    const other = toothNumbers( part.fdi );
    if ( other ) facts.push( [ t( 'tooth_universal' ), String( other.universal ) ], [ t( 'tooth_palmer' ), other.palmer ] );
  }
  const dl = $( 'card-facts' );
  dl.textContent = '';
  for ( const [ k, v, quiet ] of facts ) {
    const dt = document.createElement( 'dt' ); dt.textContent = k;
    if ( quiet ) dt.className = 'quiet';
    const dd = document.createElement( 'dd' ); dd.textContent = v;
    // (a pair of its own: a tooth's sign never stands on the next line without its name)
    const pair = document.createElement( 'div' ); pair.append( dt, dd );
    dl.append( pair );
  }
  markFacts();
  // the memory tip is drawn by the section card (js/tips_view.js); #card-tip only keeps the bulb
  $( 'card-tip' ).hidden = true;
  card.hidden = false;
}

// The dot between the way to the part and its facts, which stand in one line: only where both are there (css/app.css .and-facts)
export function markFacts() { $( 'card-path' ).classList.toggle( 'and-facts', [ ...$( 'card-facts' ).children ].some( ( x ) => ! x.hidden ) ); }

// One of the card's buttons comes or goes. They stand two in a row: the last one alone takes the row. (A class: a style
// rule that counts the shown ones is asked again at every shown or hidden thing of the whole page.)
export function showAction( b, on ) {
  if ( b.hidden === ! on ) return;
  b.hidden = ! on;
  const all = [ ...b.parentElement.children ], shown = all.filter( ( x ) => ! x.hidden );
  for ( const x of all ) x.classList.toggle( 'alone', shown.length % 2 === 1 && x === shown[ shown.length - 1 ] );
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
// it comes or goes (.notice-on: the hint stands above it, the install card waits for it)
export function noticeUp( on ) { const n = $( 'notice' ); n.hidden = ! on; n.parentElement.classList.toggle( 'notice-on', on ); }
export function notice( text, ms = 3500, action = null ) {
  const n = $( 'notice' );
  noticeNow = typeof text === 'function' || typeof action?.label === 'function' ? { text, action } : null;
  text = noticeDraw( n, text, action );
  n.classList.toggle( 'has-action', !! action );
  noticeUp( !! text );
  n.classList.remove( 'fade' );
  clearTimeout( toastTimer );
  if ( ms && text ) toastTimer = setTimeout( () => { n.classList.add( 'fade' ); setTimeout( () => noticeUp( false ), 320 ); }, ms );
}
// The language changed: a notice that is up is written again (its time on screen is not changed)
export function refreshNotice() {
  const n = $( 'notice' );
  if ( ! noticeNow || n.hidden ) return;
  noticeDraw( n, noticeNow.text, noticeNow.action );
}

// (redesign) A menu or popup that is taken off the page leaves with a short fade (css/app.css .pop-out) instead
// of vanishing. From this call on it is no part of the page's logic: its ids are gone, it takes no touch, no
// focus and no reader, and it stands where it stood (its box is pinned, in case a rule by id placed it). Off
// for prefers-reduced-motion, in the self-test and while the page is hidden: then it is removed at once.
const still = () => { try { return document.hidden || matchMedia( '(prefers-reduced-motion: reduce)' ).matches || new URLSearchParams( location.search ).get( 'selftest' ) === '1'; } catch ( e ) { return true; } };
export function leave( el ) {
  if ( ! el || ! el.isConnected ) return;
  if ( still() || ! el.offsetWidth ) { el.remove(); return; }
  const st = el.style;
  Object.assign( st, { left: el.offsetLeft + 'px', top: el.offsetTop + 'px', width: el.offsetWidth + 'px', height: el.offsetHeight + 'px', right: 'auto', bottom: 'auto', margin: '0', maxWidth: 'none', maxHeight: 'none', boxSizing: 'border-box' } );
  el.removeAttribute( 'id' );
  for ( const n of el.querySelectorAll( '[id]' ) ) n.removeAttribute( 'id' );
  el.setAttribute( 'aria-hidden', 'true' );
  el.inert = true;
  el.classList.add( 'pop-out' );
  let gone = false;
  const done = () => { if ( ! gone ) { gone = true; el.remove(); } };
  el.addEventListener( 'animationend', ( e ) => { if ( e.target === el ) done(); } );
  setTimeout( done, 240 );
}

// The buttons of a feature that comes some seconds after the page (js/main.js wireSoon) stand there before it does. A tap
// on one is a wish: it shows on the button (aria-busy: css/app.css) and is granted when the feature is there. One at a
// time. A tap on anything else lets go of it; turning the model, which is no tap, does not.
let wished = null;
const elsewhere = ( e ) => { if ( ! wished.contains( e.target ) ) wish( null ); };
export function wish( b ) {
  if ( b === wished ) return;
  wished?.removeAttribute( 'aria-busy' );
  if ( ! wished ) document.addEventListener( 'click', elsewhere, true );
  else if ( ! b ) document.removeEventListener( 'click', elsewhere, true );
  wished = b;
  b?.setAttribute( 'aria-busy', 'true' );
}
// was this the button tapped? (asked once, when what it opens is there)
export function granted( b ) {
  if ( ! b || b !== wished ) return false;
  wish( null );
  return true;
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
