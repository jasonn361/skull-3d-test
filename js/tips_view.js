// One memory-tip box for a section's cards (a bone or group Overview, a landmark card), drawn
// like the skull's: a gold "Mẹo nhớ" box with the best tip for the page language, its why behind
// "Xem thêm", and the other tips behind "Thêm mẹo (N)" in a compact list.
import { fill, getLang, t } from './i18n.js';

// Draft marks and the per-fact check badge are for the authors only (?dev=1).
export const showDrafts = false;   // the review status is for the authors; the page never shows it

const ORIGIN = {
  'circulating-vi': 'origin_vi_students',
  'circulating-en': 'origin_international',
  'textbook-simile': 'origin_textbook',
  'name-meaning': 'origin_name',
  'adapted-vi': 'origin_app',   // made for this app in the page's own language (tools/tips)
};
const CIRCULATING = new Set( [ 'circulating-vi', 'circulating-en' ] );

// the open state of a card's list and why-line survives a redraw (a language or crude switch)
const open = { list: null, more: null };

function element( tag, className, text ) {
  const node = document.createElement( tag );
  if ( className ) node.className = className;
  if ( text ) node.textContent = text;
  return node;
}

function button( text, className, run ) {
  const node = element( 'button', className, text );
  node.type = 'button';
  if ( run ) node.addEventListener( 'click', run );
  return node;
}

function badge( key ) {
  return element( 'span', 'section-card-badge', t( key ) );
}

// a badge after a fact line: only "sources differ" for the student; every status with ?dev=1
export function factBadge( status ) {
  return showDrafts || status === 'disputed' ? badge( 'badge_' + status ) : null;
}

// the Draft mark after a name (?dev=1 only)
export function draftBadge() {
  return showDrafts ? badge( 'tag_draft' ) : null;
}

function bulb() {
  const icon = document.getElementById( 'card-tip' )?.querySelector( '.bulb' );
  return icon ? icon.cloneNode( true ) : element( 'span' );
}

function chevron() {
  const chev = element( 'span', 'chev' );
  chev.setAttribute( 'aria-hidden', 'true' );
  return chev;
}

// A tip about the card's own part: it refers to the part itself, or to a fact whose `about` is
// the part (not only to a landmark, joint or ligament elsewhere).
export function aboutPart( tip, partId, facts ) {
  if ( ! partId ) return false;
  return ( tip.refers_to || [] ).some( ( ref ) => ref === partId || facts?.get( ref )?.about === partId );
}

function pick( clean, lang ) {
  const native = clean.filter( ( tip ) => tip.langs?.length === 1 && tip.langs[ 0 ] === lang );
  return native.find( ( tip ) => tip.kind === 'rule' ) || native[ 0 ]
    || clean.find( ( tip ) => tip.kind === 'rule' ) || clean.find( ( tip ) => tip.kind === 'name' )
    || clean[ 0 ] || null;
}

// The tip for the box: among the clean tips about the part itself (all clean tips when none is),
// one written for this language alone, then a rule, then a name tip.
export function bestTip( tips, lang = getLang(), partId = null, facts = null ) {
  const clean = tips.filter( ( tip ) => tip.rating === 'clean' );
  const own = clean.filter( ( tip ) => aboutPart( tip, partId, facts ) );
  const pool = own.length ? own : clean;
  // a tip made in Vietnamese for this app comes first on the Vietnamese page
  const adapted = lang === 'vi' ? pool.filter( ( tip ) => tip.origin?.type === 'adapted-vi' ) : [];
  return pick( adapted.length ? adapted : pool, lang );
}

// Text folded for comparing: Unicode NFC, lower case, quotes and punctuation as spaces.
const fold = ( text ) => ( text || '' ).normalize( 'NFC' ).toLocaleLowerCase()
  .replace( /[^\p{L}\p{N}]+/gu, ' ' ).trim();
// the pieces of a tip text long enough to count as a repeat (split at / : ; and quotes)
const pieces = ( text ) => ( text || '' ).split( /[\/:;“”"«»()]+/ ).map( fold ).filter( ( piece ) => piece.length >= 20 && piece.split( ' ' ).length >= 4 );

// True when one text repeats the other: the whole of one, or a piece of either, inside the other.
export function repeats( a, b ) {
  const x = fold( a ), y = fold( b );
  if ( ! x || ! y ) return false;
  if ( x.includes( y ) || y.includes( x ) ) return true;
  return pieces( a ).some( ( piece ) => y.includes( piece ) ) || pieces( b ).some( ( piece ) => x.includes( piece ) );
}

// where a tip comes from: a small grey line, with a source link for a mnemonic that circulates (a page in the page's own
// language; the English page never links a Vietnamese one)
function originLine( tip, sources ) {
  const key = ORIGIN[ tip.origin?.type ];
  if ( ! key ) return null;
  const line = element( 'p', 'tipbox-origin', t( key ) );
  if ( CIRCULATING.has( tip.origin.type ) ) {
    const lang = getLang(), pages = ( tip.origin.sources || [] ).map( ( row ) => sources?.get( row.ref ) ).filter( ( row ) => row?.url );
    const source = pages.find( ( row ) => row.lang === lang ) || pages.find( ( row ) => lang === 'vi' || row.lang !== 'vi' );
    if ( source ) {
      const link = element( 'a', 'tipbox-source', t( 'tip_source' ) );
      link.href = source.url;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      if ( source.title ) link.title = source.title;
      line.append( ' · ', link );
    }
  }
  return line;
}

function detailLines( tip, lang ) {
  return [ tip.why, tip.caveat ].map( ( row ) => row?.[ lang ]?.trim() ).filter( Boolean );
}

// options: key (the card id), partId and facts (Map id -> fact, to rank tips about the part), tips (from content.tipLines, page language), all (every tip the
// card has in this language with crude on: says whether the crude switch is worth showing),
// crude (on or off), onCrude, crudeId (the switch's id), sources (Map ref -> {url, title}),
// className (extra classes), onLayout (after a part opens or closes)
export function tipBox( { key, partId = key, facts, tips, all = tips, crude, onCrude, crudeId, sources, className, onLayout } ) {
  const lang = getLang();
  const best = bestTip( tips, lang, partId, facts );
  if ( ! best ) return null;
  const box = element( 'section', 'tip tipbox' + ( className ? ' ' + className : '' ) );
  box.lang = lang;
  box.dataset.tipBox = key;
  const label = element( 'p', 'tip-label' );
  label.append( bulb(), element( 'span', null, t( 'tip' ) ) );
  box.append( label );

  const main = element( 'div', 'tipbox-main' );
  main.dataset.tipId = best.id;
  main.dataset.tipRating = best.rating;
  main.tabIndex = -1;
  main.append( element( 'p', 'tip-hook', best.text[ lang ] ) );
  const origin = originLine( best, sources );
  if ( origin ) main.append( origin );
  box.append( main );
  const more = detailLines( best, lang );
  if ( more.length ) {
    const text = element( 'div', 'tip-more' );
    text.id = 'tipbox-more-' + key.replace( /\W/g, '_' );
    for ( const row of more ) text.append( element( 'p', null, row ) );
    const shown = open.more === key;
    text.hidden = ! shown;
    const toggle = button( '', 'tip-toggle tipbox-more-toggle' );
    const words = element( 'span', 'tip-toggle-text' );
    toggle.append( words, chevron() );
    toggle.setAttribute( 'aria-controls', text.id );
    const set = ( value ) => {
      text.hidden = ! value;
      toggle.setAttribute( 'aria-expanded', String( value ) );
      words.textContent = t( value ? 'tip_less' : 'tip_more' );
    };
    set( shown );
    toggle.addEventListener( 'click', () => {
      set( text.hidden );
      open.more = text.hidden ? null : key;
      onLayout?.();
    } );
    main.append( toggle, text );
  }

  // a tip whose main text repeats the box tip's is not listed again
  const rest = tips.filter( ( tip ) => tip !== best && ! repeats( tip.text[ lang ], best.text[ lang ] ) );
  const crudeExists = all.some( ( tip ) => tip.rating !== 'clean' );
  if ( ! rest.length && ! crudeExists ) return box;
  const list = element( 'div', 'tipbox-list' );
  list.id = 'tipbox-list-' + key.replace( /\W/g, '_' );
  const restButton = button( '', 'tip-toggle tipbox-rest' );
  const restWords = element( 'span', 'tip-toggle-text' );
  restButton.append( restWords, chevron() );
  restButton.setAttribute( 'aria-controls', list.id );
  const setList = ( value ) => {
    list.hidden = ! value;
    restButton.setAttribute( 'aria-expanded', String( value ) );
    restWords.textContent = value ? t( 'tips_fewer' )
      : rest.length ? fill( t( 'tips_more' ), { n: rest.length } ) : t( 'tips_more_plain' );
  };
  setList( open.list === key );
  restButton.addEventListener( 'click', () => {
    setList( list.hidden );
    open.list = list.hidden ? null : key;
    onLayout?.();
  } );

  if ( crudeExists ) {
    const sw = button( t( 'crude_switch' ), 'section-crude-toggle', onCrude );
    if ( crudeId ) sw.id = crudeId;
    sw.setAttribute( 'aria-pressed', String( crude !== false ) );
    list.append( sw );
  }
  const byId = new Map( tips.map( ( tip ) => [ tip.id, tip ] ) );
  for ( const tip of rest ) {
    const item = element( 'article', 'tipbox-item' );
    item.dataset.tipId = tip.id;
    item.dataset.tipRating = tip.rating;
    item.tabIndex = -1;
    const text = element( 'p', 'tipbox-text', tip.text[ lang ] );
    if ( tip.rating !== 'clean' ) text.prepend( badge( 'tag_' + tip.rating ), ' ' );
    item.append( text );
    for ( const row of detailLines( tip, lang ) ) item.append( element( 'p', 'tipbox-why', row ) );
    const from = originLine( tip, sources );
    if ( from ) item.append( from );
    const twin = tip.twin && byId.get( tip.twin );
    if ( twin ) {
      // the clean twin opens right under the crude tip
      const clean = element( 'p', 'tipbox-clean', twin.text[ lang ] );
      clean.dataset.cleanOf = tip.id;
      clean.dataset.twinId = twin.id;
      clean.hidden = true;
      const show = button( t( 'clean_twin' ), 'tipbox-twin' );
      show.setAttribute( 'aria-expanded', 'false' );
      show.addEventListener( 'click', () => {
        clean.hidden = ! clean.hidden;
        show.setAttribute( 'aria-expanded', String( ! clean.hidden ) );
        show.textContent = t( clean.hidden ? 'clean_twin' : 'clean_twin_hide' );
        onLayout?.();
      } );
      item.append( show, clean );
    }
    list.append( item );
  }
  box.append( restButton, list );
  return box;
}
