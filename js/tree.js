// The Parts panel's tree: ONE reader and ONE renderer for every section (content/<pack>/tree.json,
// version 2). Section > region > layer > group > part > landmark. Every row has the same form:
// [chevron slot][colour dot][number chip] name (the page language only) [count][eye].
// Three drawing rules take the empty levels out (never the file): (1) a region with one layer
// shows no layer heading; (2) a group that is the only row of its parent is not drawn (its rows
// move up, its card joins the parent's intro); (3) a region or group of exactly one part, with
// no card and no tip, is drawn as that part's row. A missing or wrong file gives one region per
// manifest class instead.
import { t, nameOf, fill, getLang } from './i18n.js';
import { orderedGroups, writeName } from './ui.js';
import { modelPartId, contentPartId, loaded as contentLoaded } from './content.js';
import { fold, record, plan, fitOf, score, wordsOf, leadPlan, FIT } from './search_match.js';
import { allNow } from './turns.js';

const SHOW_DRAFTS = false;   // the review status is never shown
const DIGITS = /^\d+$/;
const FIRST_ROWS = 60;       // so many rows of a search are shown at once (some two windows of an iPad held upright)
const AT_ONCE = 40;          // so many changed rows are written at once though they cannot be seen, the others later (_writeRows)
const LATE_MS = 4;           // and for so long in one turn
// the layers in their fixed order (their headings come from content/layers.json)
export const LAYER_ORDER = [ 'bone', 'tooth', 'joint', 'ligament', 'muscle', 'nerve', 'vessel', 'organ' ];

// Tone marks and case left out, for the search (the search's matching is js/search_match.js: no page there,
// so every list and a later design can use it)
export { fold };

// The other names of a part or landmark, in both languages (content/alt_names.json: "còn gọi" / "also
// called"), and its Latin name (content/latin_names.json), once those tables are in. A mirrored landmark
// (id@part) and a sided part (femur_r) take their card's, as the card does. The Latin name is found by its
// words and their first letters, not by letters inside a word (js/search_match.js record).
function otherNames( id ) {
  const base = String( id ).split( '@' )[ 0 ], bare = contentPartId( base );
  const alt = contentLoaded.altNames?.get( base ) || contentLoaded.altNames?.get( bare );
  return { alt: [ ...( alt?.vi || [] ), ...( alt?.en || [] ) ], latin: [ contentLoaded.latin?.get( base ) || contentLoaded.latin?.get( bare ) ] };
}

// The tree file checked against the manifest. Returns the tree in the page's own form, or null
// when anything is wrong: { section, nodes, groupCards, fallback: false } where a node is
//   { kind: 'region' | 'group', id, names, card, tip, num, find, children }
//   { kind: 'layer', id: '<region>:<layer>', layer, children }
//   { kind: 'part', id (the model's id), num, short, find }
// groupCards: model part id -> the card of the nearest group above it that has one.
// (That a card or a tip exists is checked by the content check tool, not here.)
// data: the list of ONE language (js/joined.js treeIn). A heading of one language ("langs") needs its name in that one.
// joined: the tree is the join of the member regions' trees (js/joined.js): a part two members share (the
// sacrum of the spine and of the pelvis) is listed again by the second one, and a group of it may come back with
// the same id; the repeat is left out (the part stays where it was listed first), not taken as a broken file.
export function checkTree( data, manifest, joined = false ) {
  try {
    if ( ! data || typeof data !== 'object' || data.version !== 2 ) return null;
    const section = data.section && typeof data.section.id === 'string' && data.section.id ? data.section.id : null;
    if ( ! section || ! Array.isArray( data.nodes ) || ! data.nodes.length ) return null;
    const known = new Set( manifest.parts.map( ( p ) => p.id ) );
    const seen = new Set(), ids = new Set(), groupCards = new Map();
    const str = ( x ) => typeof x === 'string' && x.trim().length > 0;
    const named = ( n ) => ( n.langs || [ 'vi', 'en' ] ).every( ( l ) => str( n.label?.[ l ] ) );
    const words = ( n ) => {
      if ( n.find === undefined ) return [];
      if ( ! Array.isArray( n.find ) || ! n.find.every( str ) ) throw new Error( 'find' );
      return n.find.slice();
    };
    // (2026-12-18: a part named without its side where the model has both sides as parts of their own, the
    // ligaments, the head and neck muscles, the nerves: both sides, right then left; before, only the right one
    // was taken, the left ones were left over and the whole tree fell back to one flat group per class)
    const sides = ( list ) => list.flatMap( ( c ) => {
      const n = typeof c === 'string' ? { part: c } : c;
      if ( ! n || typeof n !== 'object' || ! str( n.part ) || known.has( n.part ) ) return [ c ];
      const r = n.part + '_r', l = n.part + '_l';
      return known.has( r ) && known.has( l ) ? [ { ...n, part: r }, { ...n, part: l } ] : [ c ];
    } );
    const opt = ( x ) => { if ( x !== undefined && ! str( x ) ) throw new Error( 'text' ); return x || null; };
    const node = ( n, where, depth, card ) => {
      if ( typeof n === 'string' ) n = { part: n };
      if ( ! n || typeof n !== 'object' ) throw new Error( 'node' );
      if ( n.part !== undefined ) {
        const id = str( n.part ) ? modelPartId( n.part, known ) : null;
        if ( joined && id && seen.has( id ) && ( where === 'layer' || where === 'group' ) ) return null;
        if ( ! id || seen.has( id ) || ( where !== 'layer' && where !== 'group' ) ) throw new Error( 'part' );
        if ( n.short !== undefined && ! ( str( n.short?.vi ) && str( n.short?.en ) ) ) throw new Error( 'short' );
        seen.add( id );
        if ( card ) groupCards.set( id, card );
        return { kind: 'part', id, num: opt( n.num ), short: n.short ? { vi: n.short.vi, en: n.short.en } : null, find: words( n ) };
      }
      if ( ! Array.isArray( n.children ) || ! n.children.length ) throw new Error( 'empty' );
      if ( n.kind === 'layer' ) {
        if ( where !== 'region' || ! LAYER_ORDER.includes( n.layer ) ) throw new Error( 'layer' );
        return { kind: 'layer', layer: n.layer, children: sides( n.children ).map( ( c ) => node( c, 'layer', 0, card ) ).filter( Boolean ) };
      }
      if ( n.kind !== 'region' && n.kind !== 'group' ) throw new Error( 'kind' );
      if ( ( n.kind === 'region' ) !== ( where === 'top' ) ) throw new Error( 'place' );
      // (three deep at most: the arm's nerves, brachial plexus > its part below the clavicle > the branches. At two the arm
      // with its nerves had no headings at all, 2026-12-22)
      if ( n.kind === 'group' && depth >= 3 ) throw new Error( 'depth' );
      let nid = n.id;
      if ( joined && n.kind === 'group' && str( nid ) && ids.has( nid ) ) { let k = 2; while ( ids.has( nid + '-' + k ) ) k ++; nid = nid + '-' + k; }
      if ( ! str( nid ) || ! /^[\w-]+$/.test( nid ) || ids.has( nid ) || ! named( n ) ) throw new Error( 'id' );
      ids.add( nid );
      const out = { kind: n.kind, id: nid, names: { vi: n.label.vi || n.label.en, en: n.label.en || n.label.vi }, card: opt( n.card ), tip: opt( n.tip ), num: opt( n.num ), find: words( n ) };
      // more cards of the region or group that are about no single part (the teeth's numbering and occlusion
      // cards): one more link each in its intro
      if ( n.extra_cards !== undefined ) {
        if ( ! Array.isArray( n.extra_cards ) || ! n.extra_cards.every( str ) ) throw new Error( 'extra_cards' );
        out.extra = n.extra_cards.slice();
      }
      const below = n.kind === 'group' && out.card ? out.card : card;
      out.children = sides( n.children ).map( ( c ) => node( c, n.kind, n.kind === 'group' ? depth + 1 : 0, below ) ).filter( Boolean );
      // (joined: a group left with nothing but repeats is left out too)
      if ( joined && n.kind === 'group' && ! out.children.length ) return null;
      if ( n.kind === 'region' ) {
        // (2026-12-22: the members' files come in the order they are loaded, the arm's and the head's muscles before
        // their ligaments: a heading of both had its layers in the wrong order, and the whole list fell back to one
        // flat group per layer. A joined heading's layers are put in their fixed order)
        if ( joined ) out.children.sort( ( a, b ) => LAYER_ORDER.indexOf( a.layer ) - LAYER_ORDER.indexOf( b.layer ) );
        const layers = out.children.map( ( c ) => c.layer );
        if ( out.children.some( ( c ) => c.kind !== 'layer' ) || new Set( layers ).size !== layers.length
          || layers.some( ( l, i ) => i && LAYER_ORDER.indexOf( l ) < LAYER_ORDER.indexOf( layers[ i - 1 ] ) ) ) throw new Error( 'layers' );
        for ( const c of out.children ) c.id = out.id + ':' + c.layer;
      }
      return out;
    };
    const nodes = data.nodes.map( ( n ) => node( n, 'top', 0, null ) );
    // every part of the manifest exactly once
    if ( seen.size !== known.size ) return null;
    return { section, nodes, groupCards, fallback: false };
  } catch ( e ) { return null; }
}

// One region per manifest class (the classes' own names), one layer each, when the tree file is
// missing, wrong, or not here yet.
export function fallbackTree( manifest, section ) {
  const nodes = orderedGroups( manifest, section ).map( ( [ cls, parts ] ) => ( {
    kind: 'region', id: cls, names: manifest.classes[ cls ], card: null, tip: null, num: null, find: [],
    children: [ { kind: 'layer', id: cls + ':bone', layer: 'bone', children: parts.map( ( p ) => ( { kind: 'part', id: p.id, num: null, short: null, find: [] } ) ) } ],
  } ) );
  return { section: section?.id || manifest.section?.id || manifest.section, nodes, groupCards: new Map(), fallback: true };
}

const EYE = {
  on: '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.9"><path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></g></svg>',
  off: '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><path d="M4 20 20 4"/></g></svg>',
  half: '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.9"><path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></g><path d="M12 5.5v13C5.6 18.5 2 12 2 12s3.6-6.5 10-6.5z" fill="currentColor" opacity="0.55"/></svg>',
};

// a copy of it (its text is read once: "Only this" changes hundreds of them)
const eyes = {};
const eyeOf = ( state ) => {
  if ( ! eyes[ state ] ) ( eyes[ state ] = document.createElement( 'template' ) ).innerHTML = EYE[ state ];
  return eyes[ state ].content.cloneNode( true );
};

const el = ( tag, cls ) => { const e = document.createElement( tag ); if ( cls ) e.className = cls; return e; };
const other = () => ( getLang() === 'vi' ? 'en' : 'vi' );

export class PartsTree {
  // opts: { root, none, manifest, viewer: () => viewer, onPick( id ), onEye( ids, hidden ), onSave( openIds ), beforeTap(), beforeOpen() (a landmark's row),
  //   content: () => the section's content or null, depth: () => 'core' | 'all', layers: () => the layer list or null,
  //   onCard( cardId, names ), onGroupOpen( regionId, partIds ), progress: () => Map of part id -> 'new' | 'learning' | 'known', or null,
  //   progressComes: () => true while that map is still to come, notesCome: () => the same for groupNotes }
  constructor( opts ) {
    this.o = opts;
    this.root = opts.root;
    this.manifest = opts.manifest;
    this.byId = new Map( opts.manifest.parts.map( ( p ) => [ p.id, p ] ) );
    this.data = null; // the tree in use (checkTree / fallbackTree form)
    // rows opened by the user's own taps (remembered between visits): region and group ids, a part
    // id for its landmarks; a layer is open unless '-<region>:<layer>' is here
    this.userOpen = new Set();
    this.autoOpen = new Set(); // rows opened for a selection (not remembered)
    this.filter = ''; // the words of the search (tone marks, case and punctuation left out), joined by one space
    // the search in use (js/search_match.js), what the records were made of, and the search's number (run: _childMatches)
    this.found = { plan: null, sure: true, made: null, stamp: 0, follows: false, led: null, run: 0 };
    this.of = new Map(); // a box or row of the tree -> what stands for it in groups or rows (_walk)
    this.walk = null; // the rows a search still has to show, from the top down (_showFound); null: all are shown
    this.walked = 0; // how many it has shown
    this.last = null; // the lowest of them
    this.built = new Map(); // box (the tree itself, a group's rows) -> { head, units }: what it holds, in the order it was built in (_order)
    this.moved = false; // a search has put what leads first in some box
    this.off = new Set(); // the parts whose layer is turned off: the list leaves them out (_readOff)
    this.groups = new Map(); // row id -> { node, el, row, kids, chev, nm, sub, cnt, eye, parts: [ ids ], parent, names, hay (its record), intro, lv }
    this.rows = new Map(); // part id -> { el, name, eye, prog, parent, said (its own names), rec, num, find, short, part, node }
    this.late = new Set(); // rows that changed out of sight and are not written yet (_writeRows)
    this.lateT = 0;
    this.provider = null;
    this.branches = new Map(); // part id -> its landmark rows
    // the row last brought into sight ( part, child: the id of a landmark of it ) and where the list stood then: it stays in
    // sight (settle) while the list's window or its rows change, until the student touches the list
    this.shownAt = null;
    for ( const type of [ 'pointerdown', 'wheel', 'keydown' ] ) this.root.addEventListener( type, () => { this.shownAt = null; }, { capture: true, passive: true } );
    new ResizeObserver( () => { this.settle(); this._moreSoon(); } ).observe( this.root );
    // (the list, or in a low window the whole panel, is scrolled: the search's next rows)
    document.addEventListener( 'scroll', () => this._moreSoon(), { capture: true, passive: true } );
    document.fonts?.addEventListener?.( 'loadingdone', () => this.settle() );
  }

  // The rows a region or group shows, after drawing rules 1 and 2; `cards`: its own card and the
  // cards of the groups rule 2 took out; `hay`: their names, so the search still finds them.
  _rowsOf( node ) {
    let kids = node.children;
    const cards = node.card ? [ { id: node.card, names: node.names } ] : [];
    for ( const id of node.extra || [] ) cards.push( { id, names: null, extra: true } );
    const hidden = [];
    if ( node.kind === 'region' && kids.length === 1 ) kids = kids[ 0 ].children;
    while ( kids.length === 1 && kids[ 0 ].kind === 'group' ) {
      const g = kids[ 0 ];
      if ( g.card ) cards.push( { id: g.card, names: g.names } );
      hidden.push( g );
      kids = g.children;
    }
    return { kids, cards, hidden };
  }

  // Builds every row (all at once). `open`: the remembered open rows (unknown ids are left out
  // one by one).
  build( tree, open ) {
    this._ids = null; // (the pairs: worked out again)
    this.off = new Set(); // (new rows: refresh() below reads what is turned off)
    const keepOpen = open || [ ...this.userOpen ];
    this.data = tree;
    this.groups.clear();
    this.rows.clear();
    this.late.clear();
    this.branches.clear();
    this.of.clear();
    this.walk = this.last = null;
    this.root.textContent = '';
    const add = ( node, parentEl, parent, lv, region, extraHay ) => {
      if ( node.kind === 'part' ) {
        parentEl.append( this._partRow( node, parent, lv, extraHay ) );
        const r = this.rows.get( node.id );
        r.region = region;
        r.lv = lv;
        if ( this.provider ) this._providerRows( r );
        return [ node.id ];
      }
      const at = node.kind === 'region' ? node.id : region;
      const { kids, cards, hidden } = this._rowsOf( node );
      const said = [ node, ...hidden ].flatMap( ( n ) => ( n.names ? [ n.names.vi, n.names.en, ...n.find ] : [] ) );
      // rule 3: one part, no card, no tip: that part's row at this level
      if ( node.kind !== 'layer' && kids.length === 1 && kids[ 0 ].kind === 'part' && ! cards.length && ! node.tip ) {
        return add( kids[ 0 ], parentEl, parent, lv, at, said );
      }
      const g = this._groupRow( node, parent, lv, said );
      parentEl.append( g.el );
      if ( cards.length ) g.intro = this._intro( g, cards, lv );
      const ids = [];
      // a layer's rows are not indented further than its heading
      const next = node.kind === 'layer' ? lv : lv + 1;
      for ( const c of kids ) ids.push( ...add( c, g.kids, g, next, at ) );
      g.parts = ids;
      return ids;
    };
    for ( const n of tree.nodes ) add( n, this.root, null, 0, null );
    this._units();
    this.userOpen = new Set( keepOpen.filter( ( id ) => this.groups.has( id ) || this.branches.has( id )
      || ( id[ 0 ] === '-' && this.groups.get( id.slice( 1 ) )?.node.kind === 'layer' ) ) );
    this.autoOpen = new Set( [ ...this.autoOpen ].filter( ( id ) => this.groups.has( id ) ) );
    this.refresh();
    this._applyFilter();
  }

  // What every box holds, in the order it was built in: a search may list what leads first (_order). A unit
  // is the box of a region, group or layer, or a part's row with its landmark rows under it; what stands
  // before the first unit (a group's own cards) stays on top.
  _units() {
    this.built = new Map();
    this.moved = false;
    for ( const box of [ this.root, ...[ ...this.groups.values() ].map( ( g ) => g.kids ) ] ) {
      const head = [], units = [];
      for ( const e of box.children ) {
        if ( e.classList.contains( 'tg' ) || e.classList.contains( 'tr-part' ) ) units.push( [ e ] );
        else ( units.length ? units[ units.length - 1 ] : head ).push( e );
      }
      if ( units.length > 1 ) this.built.set( box, { head, units } );
    }
  }

  // a region, layer or group row, with the box its rows go in
  _groupRow( node, parent, lv, said ) {
    const box = el( 'div', 'tg' );
    box.dataset.gid = node.id;
    const row = el( 'div', 'tr tr-group tr-' + node.kind );
    row.style.setProperty( '--lv', lv );
    const chev = el( 'button', 'chev' );
    chev.type = 'button';
    chev.innerHTML = '<span class="chev-i" aria-hidden="true"></span>';
    row.append( chev );
    if ( node.num ) { const num = el( 'span', 'num' ); num.textContent = node.num; row.append( num ); }
    const names = el( 'span', 'names' ), nm = el( 'span', 'nm' ), sub = el( 'span', 'sub' );
    names.append( nm, sub );
    const cnt = el( 'span', 'cnt' );
    const eye = this._eye();
    // (2026-12-18) a group's own notes: a button on its row (the page says whether the group can
    // have notes: two parts or more, or pages already written)
    const gn = el( 'button', 'tr-gnotes' );
    gn.type = 'button';
    gn.hidden = true;
    gn.innerHTML = '<svg class="tr-gnotes-i" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M6 3h9l4 4v14H6z M14 3v5h5 M9 12h7 M9 16h7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg><span class="tr-gnotes-n"></span>';
    gn.addEventListener( 'click', ( e ) => { e.stopPropagation(); this.o.beforeTap?.(); this.o.onGroupNotes?.( node.id ); } );
    row.append( names, cnt, gn, eye );
    const kids = el( 'div', 'tg-kids' );
    kids.id = 'tg-kids-' + node.id.replace( ':', '-' );
    chev.setAttribute( 'aria-controls', kids.id );
    box.append( row, kids );
    const hay = record( said );
    const g = { node, el: box, row, kids, chev, nm, sub, cnt, eye, gn, parts: [], parent, names: node.names || null, hay, intro: null, lv };
    this.groups.set( node.id, g );
    this.of.set( box, g );
    const toggle = () => this.toggleGroup( node.id ); // (does nothing while a filter is active)
    chev.addEventListener( 'click', toggle );
    names.addEventListener( 'click', toggle );
    eye.addEventListener( 'click', () => {
      this.o.beforeTap?.();
      const v = this.o.viewer();
      const anyShown = g.parts.some( ( id ) => this._shown( v, id ) );
      // (all its parts, those of a layer that is off too: they come back as the group stands)
      this.o.onEye( g.parts.slice(), anyShown );
    } );
    return g;
  }

  // The intro of an open region or group: the first core sentence of its card, whole, then one
  // link per card. Never a memory tip: those are on the cards.
  _intro( g, cards, lv ) {
    const box = el( 'div', 'intro' );
    box.style.setProperty( '--lv', lv );
    const txt = el( 'p', 'txt' ), links = el( 'div', 'links' ), lead = el( 'span', 'k' );
    box.append( txt, links );
    links.append( lead );
    const buttons = cards.map( ( card ) => {
      const b = el( 'button', 'lk' );
      b.type = 'button';
      b.dataset.card = card.id;
      b.addEventListener( 'click', () => { this.o.beforeTap?.(); this.o.onCard?.( card.id, card.names || this.o.content?.()?.cards.get( card.id )?.names ); } );
      links.append( b );
      return { b, card };
    } );
    g.kids.append( box );
    return { box, txt, links, lead, buttons, cards };
  }

  _fillIntro( g, content ) {
    const { box, txt, links, lead, buttons, cards } = g.intro;
    const made = [ getLang(), content, content?.cards.size, this.filter ]; // (all it says comes from these)
    if ( g.intro.made?.every( ( x, i ) => x === made[ i ] ) ) return;
    g.intro.made = made;
    const there = ( card ) => !! content?.cards.has( card.id ), n = cards.filter( there ).length, many = n > 1;
    let text = '';
    // one card: "Card: name" as a line of text. Several (the teeth have eight): the word once, then a chip for each,
    // so that every one has its own 44 px to the finger
    links.classList.toggle( 'many', many );
    lead.hidden = ! many;
    lead.textContent = many ? t( 'card_links' ) : '';
    for ( const { b, card } of buttons ) {
      b.hidden = ! there( card );
      const own = card.names || content?.cards.get( card.id )?.names;
      let name = nameOf( own );
      if ( card.extra || many ) name = name.charAt( 0 ).toUpperCase() + name.slice( 1 );
      const whole = fill( t( 'card_link' ), { name } ), label = many ? name : whole;
      if ( b.textContent !== label ) b.textContent = label;
      if ( many ) b.setAttribute( 'aria-label', whole ); else b.removeAttribute( 'aria-label' );
    }
    for ( const card of cards ) {
      if ( text || card.extra ) break;
      const first = content?.sentences( content.cards.get( card.id ), 'core' )[ 0 ];
      if ( first ) text = nameOf( first );
    }
    if ( txt.textContent !== text ) txt.textContent = text;
    txt.hidden = ! text;
    box.hidden = ! n || !! this.filter;
  }

  _partRow( node, parent, lv, extraHay ) {
    const p = this.byId.get( node.id );
    const row = el( 'div', 'tr tr-part' );
    row.dataset.id = p.id;
    row.style.setProperty( '--lv', lv );
    const slot = el( 'span', 'slot' );
    const dot = el( 'span', 'dot' );
    dot.style.background = p.color;
    const name = el( 'button', 'part-name' );
    name.type = 'button';
    const num = node.num || ( p.fdi ? String( p.fdi ) : '' );
    name.innerHTML = ( num ? '<span class="num"></span>' : '' ) + '<span class="names"><span class="nm"></span><span class="sub"></span></span><span class="tree-name-draft" hidden></span><span class="note-mark" hidden></span><span class="tag"></span>';
    if ( num ) name.querySelector( '.num' ).textContent = num;
    const eye = this._eye();
    // (redesign) how far the review has got with this part: a ring (not yet), half a disc (learning),
    // a tick (known well); no mark for a part the review does not hold (o.progress, see refresh)
    const prog = el( 'i', 'prog' );
    prog.hidden = true;
    row.append( slot, dot, prog, name, eye );
    const short = node.short;
    const said = [ short?.vi, short?.en, p.vi, p.en, ...node.find, ...( extraHay || [] ) ];
    const r = { el: row, name, eye, slot, prog, parent, said, labels: {}, rec: null, recAt: 0, num, find: node.find, short, part: p, node };
    this.rows.set( p.id, r );
    this.of.set( row, r );
    name.addEventListener( 'click', ( e ) => { this.o.beforeTap?.(); this.o.onPick( p.id, e.isTrusted ); } );
    eye.addEventListener( 'click', () => {
      this.o.beforeTap?.();
      this.o.onEye( [ p.id ], this._shown( this.o.viewer(), p.id ) );
    } );
    return row;
  }

  // the part of the other side, when the model has one
  _pairOf( id ) {
    if ( ! this._ids ) this._ids = new Set( this.manifest.parts.map( ( q ) => q.id ) );
    const m = /_(r|l)$/.exec( id );
    return m ? this._ids.has( id.slice( 0, -1 ) + ( m[ 1 ] === 'r' ? 'l' : 'r' ) ) : false;
  }

  // where the list stands, for a page that goes on with a layer more (js/main.js carryView): the open groups, and the
  // first row in sight with its height in the list
  place() {
    const box = this.root, top = box.getBoundingClientRect().top, out = { open: [ ...this.userOpen ], row: null };
    if ( box.scrollTop < 1 ) return out;
    for ( const [ id, x ] of [ ...this.groups, ...this.rows ] ) {
      const e = x.row || x.el, r = e?.getBoundingClientRect?.();
      if ( r?.height && r.bottom > top + 1 && ( ! out.row || r.top - top < out.row.y ) ) out.row = { id, y: r.top - top };
    }
    return out;
  }
  toPlace( { row } ) {
    const x = row && ( this.groups.get( row.id ) || this.rows.get( row.id ) ), e = x && ( x.row || x.el ), box = this.root;
    if ( e?.getClientRects().length ) box.scrollTop += e.getBoundingClientRect().top - box.getBoundingClientRect().top - row.y;
  }

  // A feature may supply child rows of a part (its landmarks). The provider receives
  // { part, region } and returns child records { id, kind, names, visible(), aliases(), pick( event ), render( button ) }.
  setChildrenProvider( provider ) { allNow( this.childrenSteps( provider ) ); }
  // (in steps, js/turns.js. They are put under the rows that stand there: the whole body's list built anew took 46 ms)
  * childrenSteps( provider ) {
    this.provider = provider;
    if ( ! this.data ) return;
    const of = this.data;
    let n = 0;
    for ( const r of [ ...this.rows.values() ] ) {
      if ( ++ n % 20 === 0 ) yield;
      if ( this.data !== of || this.rows.get( r.part.id ) !== r ) return; // (built anew meanwhile, with them)
      if ( ! this.branches.has( r.part.id ) ) this._providerRows( r );
    }
    // (a search has put the rows into another order, or is on)
    if ( this.moved || this.filter ) { this.build( this.data ); return; }
    this._units();
    yield;
    for ( const branch of this.branches.values() ) { if ( ++ n % 20 === 0 ) yield; this._refreshBranch( branch ); }
    this._settleSoon();
  }

  _providerRows( { node, region, lv, el: row } ) {
    const rows = this.provider( { part: node.id, region } );
    if ( ! rows?.length ) return;
    const id = node.id;
    const toggle = el( 'button', 'chev landmark-tree-toggle' );
    const children = el( 'div', 'tree-children' );
    children.id = 'tree-children-' + id;
    toggle.type = 'button';
    toggle.innerHTML = '<span class="chev-i" aria-hidden="true"></span>';
    toggle.setAttribute( 'aria-controls', children.id );
    const branch = { id, rows, toggle, children, row, node, lv };
    toggle.addEventListener( 'click', () => {
      if ( this.filter ) return;
      if ( this.isOpen( id ) ) { this.userOpen.delete( id ); this.autoOpen.delete( id ); }
      else this.userOpen.add( id );
      this._refreshBranch( branch );
      this.o.onSave?.( [ ...this.userOpen ] );
    } );
    // the chevron takes the row's empty slot, so the names stay in one column
    row.querySelector( '.slot' ).replaceWith( toggle );
    row.after( children );
    this.branches.set( id, branch );
  }

  // ---- what a row is found by (made on the first search, and again when the card texts, the depth or
  // the name tables changed: this.found.stamp) ----
  _stampRecords() {
    const made = [ this.o.content?.(), this.o.depth?.(), contentLoaded.altNames, contentLoaded.latin ];
    if ( ! this.found.made || made.some( ( x, i ) => x !== this.found.made[ i ] ) ) { this.found.made = made; this.found.stamp ++; }
  }
  // Makes them ahead, a few in each frame: the field has just been tapped, its first letter is a second away
  warm() {
    this._stampRecords();
    const rows = [ ...this.rows.values() ], marks = [ ...this.branches.values() ].flatMap( ( b ) => b.rows ), stamp = this.found.stamp, run = this._warm = {};
    const step = () => {
      if ( this._warm !== run || this.found.stamp !== stamp ) return;
      for ( const t0 = performance.now(); rows.length + marks.length && performance.now() - t0 < 4; ) if ( rows.length ) this._recOf( rows.pop() ); else this._childRec( marks.pop() );
      if ( rows.length + marks.length ) requestAnimationFrame( step );
    };
    requestAnimationFrame( step );
  }
  // A part: its names (row and manifest, both languages), its search words (find), its card's names and
  // attachment names, its other names and its Latin name.
  _recOf( r ) {
    if ( r.rec && r.recAt === this.found.stamp ) return r.rec;
    const content = this.o.content?.();
    const card = content?.cardForPart( r.part.id, this.data.groupCards );
    const names = card?.names;
    const attachments = card?.type === 'bone' ? content.attachmentNames( card, this.o.depth?.() ) : [];
    const more = otherNames( r.part.id );
    r.rec = record( [ ...r.said, names?.vi, names?.en, ...( names?.vi_alt || [] ), ...attachments, ...more.alt ], more.latin );
    r.recAt = this.found.stamp;
    return r.rec;
  }

  // a landmark row: its names, its attachment names, its other names and its Latin name
  _childRec( child ) {
    if ( child.rec && child.recAt === this.found.stamp ) return child.rec;
    const names = child.names || {};
    const more = otherNames( child.id );
    child.rec = record( [ names.vi, names.en, ...( names.vi_alt || [] ), ...( child.aliases?.() || [] ), ...more.alt ], more.latin );
    child.recAt = this.found.stamp;
    return child.rec;
  }

  // every word of the search fits the landmark row (looked at once in a search: each is asked for up to four times)
  _childMatches( child ) {
    if ( ! this.found.plan ) { this.found.plan = plan( this.filter.split( ' ' ), this.o.short?.() || null, getLang() !== 'en' ); this.found.run ++; }
    const { plan: p, sure, run } = this.found;
    if ( child.run === run ) return child.hit;
    const rec = this._childRec( child );
    let hit = true;
    for ( let i = 0; hit && i < p.words.length; i ++ ) hit = fitOf( p, i, rec, sure ) > 0;
    child.run = run;
    return child.hit = hit;
  }

  // While searching, an item over several bones (child.whole: its card id) is listed once: under the
  // first bone in the tree that carries it, not under every bone (a curve of the spine lies on 12).
  _firstOfWhole( child, id ) {
    return ! child.whole || this.wholeHome?.get( child.whole ) === id;
  }

  _refreshBranch( branch ) {
    const { children, row, toggle, id, node, rows, lv } = branch;
    const words = this.filter ? this.filter.split( ' ' ) : [], there = ( child ) => child.visible?.() !== false;
    // (a closed branch only asks whether it has anything to open)
    const may = ! row.hidden && this.isOpen( id );
    const shown = ! may ? [] : words.length ? rows.filter( ( child ) => there( child ) && this._childMatches( child ) && this._firstOfWhole( child, id ) ) : rows.filter( there );
    const open = !! shown.length, any = open || rows.some( there );
    const state = getLang() + ( open ? '|open' : any ? '|closed' : '|none' );
    if ( branch.state !== state ) {
      branch.state = state;
      children.hidden = ! open;
      // no landmark to show: the chevron leaves, its slot stays (see the style sheet)
      toggle.hidden = ! any;
      toggle.setAttribute( 'aria-expanded', String( open ) );
      toggle.setAttribute( 'aria-label', fill( t( open ? 'landmarks_close' : 'landmarks_open' ), { name: nameOf( this.byId.get( node.id ) ) } ) );
    }
    if ( ! open ) return;
    const key = getLang() + '|' + shown.map( ( child ) => child.id ).join( '|' );
    if ( branch.rendered === key ) return;
    branch.rendered = key;
    children.textContent = '';
    for ( const child of shown ) {
      const button = el( 'button', 'tr tr-landmark' );
      button.type = 'button';
      button.dataset.childId = child.id;
      if ( child.kind ) button.dataset.kind = child.kind;
      button.style.setProperty( '--lv', lv + 1 );
      if ( child.render ) child.render( button );
      else {
        const names = el( 'span', 'names' ), nm = el( 'span', 'nm' );
        writeName( nm, nameOf( child.names ) );
        names.append( nm );
        button.append( names );
      }
      button.prepend( el( 'span', 'slot' ) );
      button.addEventListener( 'click', ( e ) => { this.o.beforeTap?.(); this.o.beforeOpen?.(); child.pick( e ); } );
      children.append( button );
    }
  }

  _eye() {
    const b = el( 'button', 'eye' );
    b.type = 'button';
    return b;
  }

  // shown on screen: not hidden, its layer on, and not missing from the model file
  _shown( v, id ) {
    const s = v?.parts.get( id );
    return ! this.off.has( id ) && ( ! s || ( ! s.hidden && ! s.missing ) );
  }

  // ---- layers that are turned off (person, 2026-12-22: "If a region is off the parts list should reflect that") ----
  // A layer turned off where it is leaves the list as one that was never loaded: no rows, no headings, not in
  // the counts. The search then lists its parts under "In other layers" (js/find_index.js). The rows are kept,
  // only not shown, so what the student had open is as it was when the layer comes back.
  // Reads which parts that is now; true when it changed.
  _readOff( v ) {
    const off = new Set();
    if ( v?.layerOff?.size ) for ( const id of this.rows.keys() ) if ( v.layersOffOf( id ).length ) off.add( id );
    const same = off.size === this.off.size && [ ...off ].every( ( id ) => this.off.has( id ) );
    this.off = off;
    return ! same;
  }

  // the parts of a region, group or layer that the list holds now
  _on( g ) { return this.off.size ? g.parts.filter( ( id ) => ! this.off.has( id ) ) : g.parts.slice(); }
  // how many they are, and how many of them are shown
  _tally( g, v ) {
    let total = 0, shown = 0;
    for ( const id of g.parts ) { if ( ! this.off.has( id ) ) total ++; if ( this._shown( v, id ) ) shown ++; }
    return { total, shown };
  }

  // What the list leaves out now, for the search's list of other layers (js/find_index.js): every such part, and
  // the landmarks that would stand under it (what the depth in use leaves out stays out, as in the list; one for a
  // landmark that both sides have, none for one that a part in the list has too). Each is found by the same names
  // as its row, and pick opens it as a tap on its row does. on: the part a landmark is on, since its row does not
  // stand under that part here; "" for one on several, whose card's id tells what they are (of: "femur" of "femur.head").
  offRows() {
    this._lateNow();
    const out = [], marks = new Map(), here = new Set();
    const cardOf = ( child ) => child.whole || String( child.id ).split( '@' )[ 0 ];
    for ( const [ id, branch ] of this.branches ) if ( ! this.off.has( id ) ) for ( const child of branch.rows ) here.add( cardOf( child ) );
    for ( const id of this.off ) {
      // (as its row says it, in the page language; a short name says too little away from its group: the whole one. Its
      // number goes first unless the name says it too: "C3 Đốt sống cổ III", but "Cervical vertebra C3")
      const r = this.rows.get( id ), base = contentPartId( id ), said = r.short ? nameOf( r.part ) : r.name.querySelector( '.nm' ).textContent;
      const name = r.num && ! said.split( /[^\p{L}\d]+/u ).includes( r.num ) ? r.num + ' ' + said : said;
      out.push( { id, part: id, card: base, landmark: false, vi: name, en: name, rec: { score: ( words, sure ) => this._rowScore( r, words, sure ) }, pick: () => this.o.onPick( id ) } );
      for ( const child of this.branches.get( id )?.rows || [] ) {
        const card = cardOf( child ), had = marks.get( card );
        if ( here.has( card ) || child.visible?.() === false ) continue;
        if ( had ) had.on = '';
        if ( had && child.id !== card ) continue;
        marks.set( card, { id: card, part: id, card, landmark: true, on: child.whole || had ? '' : name, of: child.whole ? null : card.replace( /\.?[^.]+$/, '' ), vi: child.names?.vi || '', en: child.names?.en || '', rec: this._childRec( child ), pick: () => child.pick() } );
      }
    }
    return [ ...out, ...marks.values() ];
  }

  // How well a row fits a text (js/search_match.js score), by the rules of the rows shown (_showFound): its own
  // names, where a word of digits goes by the number chip and the search words alone, or the name of a group it
  // stands in (which ranks below a name of its own).
  _rowScore( r, p, sure ) {
    const digits = ( w ) => ( ! DIGITS.test( w ) ? null : r.num === w || r.find.includes( w ) ? FIT.NAME : r.num.includes( w ) ? FIT.INSIDE : FIT.NONE );
    const own = score( p, this._recOf( r ), sure, digits );
    if ( own || p.words.some( ( w ) => DIGITS.test( w ) ) ) return own;
    for ( let g = r.parent; g; g = g.parent ) if ( g.node.kind !== 'layer' && score( p, g.hay, sure ) ) return ( sure ? FIT.INSIDE : FIT.INITIALS_RUN ) * 1000;
    return 0;
  }

  // something that the list leaves out fits the search surely
  _offFits() {
    for ( const id of this.off ) {
      if ( this._rowScore( this.rows.get( id ), this.found.plan, true ) ) return true;
      if ( this.branches.get( id )?.rows.some( ( child ) => child.visible?.() !== false && this._childMatches( child ) ) ) return true;
    }
    return false;
  }

  // A layer went or came back: the rows again (a search is made again). A list that was scrolled stays where it was:
  // at the first row of its window that is still there, or, when all of them went, with the nearest row above them on
  // top; and when they come back before the list was scrolled again, at the row that stood first then.
  _layersTurned() {
    const box = this.root, y = ( e ) => e.getBoundingClientRect().top - box.getBoundingClientRect().top;
    const there = ( e ) => e.getClientRects().length > 0;
    const was = box.scrollTop > 0 ? [ ...box.querySelectorAll( '.tr' ) ].filter( there ).map( ( e ) => [ e, y( e ) ] ) : [];
    const left = this.leftAt && Math.abs( this.leftAt.at - box.scrollTop ) < 1 ? this.leftAt : null;
    this.leftAt = null;
    // the one layer left of a region needs no heading, as in a region that has one layer (drawing rule 1)
    const count = new Map(); // region -> its layers that hold something now
    for ( const g of this.groups.values() ) if ( g.node.kind === 'layer' && this._on( g ).length ) count.set( g.parent, ( count.get( g.parent ) || 0 ) + 1 );
    for ( const g of this.groups.values() ) if ( g.node.kind === 'layer' ) { g.alone = count.get( g.parent ) === 1; g.row.hidden = g.alone; }
    if ( this.filter ) { this.setFilter( this.typed ); this._step( Infinity ); } else this._applyFilter();
    const first = was.findIndex( ( [ e, top ] ) => top > - e.offsetHeight / 2 );
    const seen = was.filter( ( [ , top ], i ) => i >= first && first >= 0 && top < box.clientHeight );
    let stay = seen.find( ( [ e ] ) => there( e ) );
    if ( ! stay && seen.length ) stay = was.slice( 0, first ).reverse().filter( ( [ e ] ) => there( e ) ).map( ( [ e ] ) => [ e, 0 ] )[ 0 ];
    const back = left && there( left.row ) && ! this.filter;
    if ( back ) stay = [ left.row, left.top ];
    if ( stay ) box.scrollTop += y( stay[ 0 ] ) - stay[ 1 ];
    // (the row that stood first is gone: where it stood, for when it comes back)
    if ( ! back && seen.length && ! there( seen[ 0 ][ 0 ] ) ) this.leftAt = { row: seen[ 0 ][ 0 ], top: seen[ 0 ][ 1 ], at: box.scrollTop };
  }

  isOpen( gid ) {
    if ( this.filter ) return true;
    if ( this.groups.get( gid )?.alone ) return true; // (its heading is not shown: _layersTurned)
    if ( this.groups.get( gid )?.node.kind === 'layer' ) return ! this.userOpen.has( '-' + gid ) || this.autoOpen.has( gid );
    return this.userOpen.has( gid ) || this.autoOpen.has( gid );
  }

  // the user's own tap on a chevron or a name: the only thing that changes what is remembered
  toggleGroup( gid ) {
    const group = this.groups.get( gid );
    if ( ! group || this.filter ) return;
    const opening = ! this.isOpen( gid );
    if ( group.node.kind === 'layer' ) {
      if ( opening ) this.userOpen.delete( '-' + gid );
      else { this.userOpen.add( '-' + gid ); this.autoOpen.delete( gid ); }
    } else if ( opening ) this.userOpen.add( gid );
    else { this.userOpen.delete( gid ); this.autoOpen.delete( gid ); }
    this._applyOpen();
    this.o.onSave?.( [ ...this.userOpen ] );
    if ( opening && group.node.kind === 'region' ) this.o.onGroupOpen?.( gid, this._on( group ) );
  }

  // the rows above a part, nearest first
  ancestors( id ) {
    const out = [];
    for ( let g = this.rows.get( id )?.parent; g; g = g.parent ) out.push( g.node.id );
    return out;
  }

  // a selection opens the rows above its row (not remembered); scroll: bring the row into view
  reveal( id, scroll ) {
    if ( ! id || ! this.rows.has( id ) ) return;
    const above = this.ancestors( id ), closed = !! this.filter || above.some( ( gid ) => ! this.isOpen( gid ) ); // (a search opens all by itself)
    for ( const gid of above ) this.autoOpen.add( gid );
    if ( closed ) this._applyOpen();
    if ( scroll ) this.scrollTo( id );
  }

  revealChild( partId, childId, scroll = true ) {
    const branch = this.rows.has( partId ) && this.branches.get( partId );
    if ( ! branch?.rows.some( ( row ) => row.id === childId ) ) return;
    this.autoOpen.add( branch.id );
    this.reveal( partId, false );
    this._refreshBranch( branch ); // (with the groups above it open already, the line above opens nothing)
    if ( scroll ) this._show( partId, childId );
    return this._rowOf( partId, childId );
  }

  _layerNames( layer ) {
    const hit = this.o.layers?.()?.find( ( l ) => l.id === layer );
    return hit ? { vi: hit.vi, en: hit.en } : { vi: layer, en: layer };
  }

  // A part's row name in one language: its short name where the row has one.
  // (2026-12-18: a part whose two sides are parts of their own and share one name, the ligaments, the head and
  // neck muscles: its side in brackets, as the bones write it, so the two rows can be told apart)
  labelIn( id, l = getLang() ) {
    const r = this.rows.get( id );
    if ( ! r ) return '';
    if ( r.labels[ l ] !== undefined ) return r.labels[ l ];
    const p = r.part, e = r.short || p;
    let label = ( e && ( e[ l ] || e.en ) ) || '';
    if ( ! r.short && ( p.side === 'R' || p.side === 'L' ) && this._pairOf( id ) && ! /\((phải|trái|right|left)\)|\b(phải|trái|right|left)$/i.test( label ) )
      label += l === 'vi' ? ( p.side === 'R' ? ' (phải)' : ' (trái)' ) : ( p.side === 'R' ? ' (right)' : ' (left)' );
    return r.labels[ l ] = label;
  }
  // The names of the groups above a part, the outermost first, in both languages (a layer's heading is not
  // part of the way): the Study page keeps them with the part last studied
  wayOf( id ) {
    const way = [];
    for ( let g = this.rows.get( id )?.parent; g; g = g.parent ) if ( g.node.kind !== 'layer' && g.names && ( g.names.vi || g.names.en ) ) way.unshift( { vi: g.names.vi || g.names.en, en: g.names.en || '' } );
    return way;
  }

  // Names, counts, eyes, the selected and hidden rows, the intro lines (current language and state).
  refresh() {
    const v = this.o.viewer(), turned = this._readOff( v ), now = this._now( v );
    const { shownAll, content, lang, second } = now, notesSoon = !! this.o.notesCome?.();
    this._writeRows( this.rows.values(), now, AT_ONCE );
    for ( const g of this.groups.values() ) {
      if ( g.node.kind === 'layer' ) g.names = this._layerNames( g.node.layer );
      const nm = nameOf( g.names ), open = this.isOpen( g.node.id );
      const { total, shown } = g.tally = this._tally( g, v );
      const notes = g.node.kind === 'layer' ? null : this.o.groupNotes?.( g.node.id );
      // (a group of one part, or of its two sides, has no notes of its own: js/notes_ui.js groupNotes)
      const wait = notes == null && notesSoon && g.node.kind !== 'layer' && new Set( g.parts.map( ( id ) => id.replace( /_[rl]$/, '' ) ) ).size > 1;
      // (as for the rows: written only when something it says has changed)
      const key = [ lang, open, shown === 0, shown < total, shown >= shownAll, notes, wait, nm ].join( '|' );
      // (a heading with nothing under it now, its layer off, is not in the list either: as for the rows)
      if ( g.key !== key && ( total || ! g.key ) ) {
        g.key = key;
        writeName( g.nm, nm );
        const subText = '';   // one language only
        if ( g.sub.textContent !== subText ) { g.sub.textContent = subText; g.sub.lang = second; }
        g.sub.hidden = ! subText || subText === nm;
        // (a heading whose parts are all hidden is struck through like their rows)
        g.row.classList.toggle( 'is-hidden', shown === 0 );
        this._setEye( g.eye, shown === 0 ? 'off' : shown < total ? 'half' : 'on', fill( t( shown ? 'eye_hide' : 'eye_show' ), { name: nm } ) );
        // hiding the group would leave no part on screen
        g.eye.disabled = shown > 0 && shown >= shownAll;
        g.gn.hidden = notes == null && ! wait;
        g.gn.toggleAttribute( 'data-wait', wait );
        if ( notes != null ) {
          const n = notes ? String( notes ) : '+';
          const nEl = g.gn.lastElementChild;
          if ( nEl.textContent !== n ) nEl.textContent = n;
          g.gn.classList.toggle( 'has', notes > 0 );
          const label = fill( t( notes ? 'group_notes_open_of' : 'group_notes_new_of' ), { name: nm, n: notes } );
          if ( g.gn.getAttribute( 'aria-label' ) !== label ) { g.gn.setAttribute( 'aria-label', label ); g.gn.title = label; }
        }
        g.chev.setAttribute( 'aria-label', fill( t( open ? 'group_close' : 'group_open' ), { name: nm } ) );
      }
      if ( g.intro ) this._fillIntro( g, content );
    }
    if ( turned ) this._layersTurned();
    this._counts( true );
    for ( const branch of this.branches.values() ) this._refreshBranch( branch );
    this._settleSoon();
  }

  // what the rows are written from (_writeRows)
  _now( v ) {
    let shownAll = 0;
    for ( const p of this.manifest.parts ) if ( this._shown( v, p.id ) ) shownAll ++;
    // progress: part id -> 'new' | 'learning' | 'known'. The marks, and the groups' note buttons (refresh), come a moment
    // after the page: until then each has its place, unseen, so that no row moves when they are in
    const progress = this.o.progress?.() || null;
    return { v, sel: v?.selected || null, shownAll, content: this.o.content?.(), lang: getLang(), second: other(), progress, soon: ! progress && this.o.progressComes?.() ? 'wait' : '' };
  }
  // Writes the rows whose words, marks or eye have changed. "Only this" and "Show all" change every row of the list, 900
  // in the whole body, which took 10 ms at the tap: past the first few (atOnce), a row that cannot be seen now (the list
  // is closed, or the group it stands in) waits for a turn after the picture (_lateSoon), unless something asks for it
  // before (_lateNow). until: the time when this turn ends.
  _writeRows( rows, { v, sel, shownAll, content, lang, second, progress, soon }, atOnce = Infinity, until = Infinity ) {
    const open = new Map(); // group -> it and all above it are open
    const inside = ( g ) => { if ( ! g ) return true; let o = open.get( g ); if ( o === undefined ) open.set( g, o = this.isOpen( g.node.id ) && inside( g.parent ) ); return o; };
    const listed = atOnce === Infinity || ! this.root.closest( '[hidden]' );
    let wrote = 0;
    for ( const r of rows ) {
      const id = r.part.id, shown = this._shown( v, id );
      const state = progress?.get( id ) || soon, label = this.labelIn( id, lang ), noted = !! this.o.hasNotes?.( id );
      // the Draft mark is for the authors only (?dev=1)
      const unsure = SHOW_DRAFTS && lang === 'vi' && !! content?.draftName( id, this.data.groupCards );
      // (a row is written only when something it says has changed: a pick changes two rows of 900, and writing them all
      // held the picture back by 15 ms at every tap. All that the lines below write must be in what is compared here.)
      const says = ( shown ? 1 : 0 ) | ( sel === id ? 2 : 0 ) | ( noted ? 4 : 0 ) | ( unsure ? 8 : 0 ) | ( shown && shownAll <= 1 ? 16 : 0 );
      // (nor is the row of a layer that is off, which the list does not hold: it says what it said until the layer is
      // back, and then mostly that is still right. Its name alone is kept up: the search says it, offRows)
      if ( ( r.says === says && r.state === state || r.lang && this.off.has( id ) ) && r.label === label && r.lang === lang ) { this.late.delete( r ); continue; }
      // (one that is or was picked, or the last one shown, is always written at once)
      if ( wrote >= atOnce && ! ( ( r.says ^ says ) & ~ 1 ) && ! ( listed && ! r.el.hidden && inside( r.parent ) ) ) { this.late.add( r ); continue; }
      wrote ++;
      this.late.delete( r );
      r.says = says; r.state = state; r.label = label; r.lang = lang;
      if ( ( r.prog.dataset.prog || '' ) !== state ) {
        r.prog.hidden = ! state;
        if ( state ) r.prog.dataset.prog = state; else delete r.prog.dataset.prog;
      }
      if ( state && state !== 'wait' ) {
        const said = t( state === 'known' ? 'dash_lg_known' : state === 'learning' ? 'dash_lg_learning' : 'dash_lg_fresh' );
        if ( r.prog.title !== said ) { r.prog.title = said; r.prog.setAttribute( 'aria-label', said ); r.prog.setAttribute( 'role', 'img' ); }
      }
      const nm = r.name.querySelector( '.nm' ), sub = r.name.querySelector( '.sub' );
      writeName( nm, label );
      const subText = '';   // one language only: no second name
      if ( sub.textContent !== subText ) { sub.textContent = subText; sub.lang = second; sub.hidden = ! subText || subText === label; }
      r.name.querySelector( '.tag' ).textContent = shown ? '' : t( 'hidden' );
      // stage 3a: the note mark of a part that has notes (the page gives hasNotes; absent: no mark)
      const mark = r.name.querySelector( '.note-mark' );
      if ( mark.hidden === noted ) { mark.hidden = ! noted; mark.textContent = noted ? t( 'has_notes' ) : ''; }
      else if ( noted && mark.textContent !== t( 'has_notes' ) ) mark.textContent = t( 'has_notes' );
      r.el.classList.toggle( 'is-hidden', ! shown );
      r.el.classList.toggle( 'on', sel === id );
      r.name.setAttribute( 'aria-pressed', sel === id ? 'true' : 'false' );
      const draft = r.name.querySelector( '.tree-name-draft' );
      draft.hidden = ! unsure;
      if ( ! draft.hidden ) draft.textContent = t( 'tag_draft' );
      const full = ( r.num ? r.num + ' ' : '' ) + label;
      this._setEye( r.eye, shown ? 'on' : 'off', fill( t( shown ? 'eye_hide' : 'eye_show' ), { name: full } ) );
      // the last part shown cannot be hidden
      r.eye.disabled = shown && shownAll <= 1;
      if ( until < Infinity && wrote % 16 === 0 && performance.now() > until ) break;
    }
    if ( this.late.size ) this._lateSoon();
  }
  // the rows still to be written, a few after each frame
  _lateSoon() {
    this.lateT ||= requestAnimationFrame( () => setTimeout( () => { this.lateT = 0; if ( this.late.size ) this._writeRows( [ ...this.late ], this._now( this.o.viewer() ), Infinity, performance.now() + LATE_MS ); }, 0 ) );
  }
  // all of them (what follows reads the rows), or only those that can be seen now (a group was opened)
  _lateNow( seen = false ) { if ( this.late.size ) this._writeRows( [ ...this.late ], this._now( this.o.viewer() ), seen ? 0 : Infinity ); }
  // a part's name as its row shows it
  nameAt( id ) {
    const r = this.rows.get( id );
    if ( r && this.late.has( r ) ) this._writeRows( [ r ], this._now( this.o.viewer() ) );
    return r?.name.querySelector( '.nm' ).textContent || '';
  }

  // The count of a region, layer or group: its parts ("7"), "6/7" while some are hidden; while
  // searching, the number of its parts the search shows. And the line
  // that stands for a list with every layer off (opts.allOff: its element).
  // (tallied: refresh has just counted them)
  _counts( tallied = false ) {
    const v = this.o.viewer();
    if ( this.o.allOff ) { const on = ! this.filter && this.off.size > 0 && this.off.size >= this.rows.size; this.o.allOff.hidden = ! on; this.root.classList.toggle( 'all-off', on ); }
    for ( const g of this.groups.values() ) {
      let text;
      if ( this.filter ) text = String( g.parts.filter( ( id ) => this.rows.get( id ).fits ).length );
      else {
        const { total, shown } = tallied ? g.tally : this._tally( g, v );
        text = shown >= total ? String( total ) : shown + '/' + total;
      }
      if ( g.cnt.textContent !== text ) g.cnt.textContent = text;
    }
  }

  _setEye( b, state, label ) {
    if ( b.dataset.state !== state ) { b.dataset.state = state; b.replaceChildren( eyeOf( state ) ); }
    if ( b.getAttribute( 'aria-label' ) !== label ) { b.setAttribute( 'aria-label', label ); b.title = label; }
  }

  _applyOpen() {
    for ( const g of this.groups.values() ) {
      const open = this.isOpen( g.node.id ), state = getLang() + ( open ? '|open|' : '|closed|' ) + nameOf( g.names );
      if ( g.state === state ) continue;
      g.state = state;
      g.kids.hidden = ! open;
      g.row.classList.toggle( 'open', open );
      g.chev.setAttribute( 'aria-expanded', String( open ) );
      g.chev.setAttribute( 'aria-label', fill( t( open ? 'group_close' : 'group_open' ), { name: nameOf( g.names ) } ) );
    }
    for ( const branch of this.branches.values() ) this._refreshBranch( branch );
    this._lateNow( true );
  }

  // The search: the words of the text (tone marks, case and punctuation left out). Every word must fit
  // (js/search_match.js: a name, a word or letters of one, the first letters of a name's words as in "acl",
  // a short form as in "tmj"). A part is found by its names (row and manifest, both languages), its search
  // words (find), its card's names and attachment names, its other names, its Latin name, and its
  // landmarks; a word of digits only by its number chip and its search words. A region or group is found
  // by its name and search words (its parts all shown then). Returns the number of parts shown.
  setFilter( text ) {
    this._lateNow();
    const f = wordsOf( text ).join( ' ' );
    const was = this.filter;
    this.filter = f;
    this.typed = text;
    // a new text: what it finds is shown from its first row (the list may have been scrolled before it was typed;
    // before the rows change, or the page has to lay them all out here first)
    if ( f && f !== was && this.root.scrollTop ) this.root.scrollTop = 0;
    const n = this._applyFilter( f !== was );
    // cleared: the remembered open rows again, and the selected part's rows opened
    if ( was && ! f ) {
      const sel = this.o.viewer()?.selected;
      const openedChildren = [ ...this.autoOpen ].filter( ( id ) => this.branches.has( id ) );
      this.autoOpen = new Set( [ ...( sel ? this.ancestors( sel ) : [] ), ...openedChildren ] );
      this._applyOpen();
      if ( sel ) this.scrollTo( sel );
    }
    // the search in the other regions and layers (region_picker.js OtherRegions) follows every new text;
    // it guesses only when nothing here fits the text surely, and its lists go first when the rows here only
    // share a typed short form's first letters (found.follows)
    this.o.onFilter?.( text, n, n > 0 && this.found.sure, this.found.follows );
    return n;
  }

  // (fresh: the text is another one than before)
  _applyFilter( fresh = false ) {
    const words = this.filter ? this.filter.split( ' ' ) : [];
    this.root.classList.toggle( 'filtering', words.length > 0 );
    if ( ! words.length ) {
      this.walk = this.last = null;
      this.walked = 0;
      for ( const [ id, r ] of this.rows ) r.el.hidden = this.off.has( id );
      for ( const g of this.groups.values() ) {
        g.el.hidden = ! this._on( g ).length; g.eye.hidden = false;
        if ( g.intro ) this._fillIntro( g, this.o.content?.() );
      }
      this.found.plan = null;
      this.found.sure = true;
      this.found.follows = false;
      this._order( null );
      this._applyOpen();
      this._counts();
      if ( this.o.none ) this.o.none.hidden = true;
      return this.rows.size - this.off.size;
    }
    this._stampRecords();
    // the text read once: which of its words are short forms (js/search_match.js)
    this.found.plan = plan( words, this.o.short?.() || null, getLang() !== 'en' );
    // what fits surely; only when nothing does, what fits by a guess
    let count = 0;
    for ( const sure of [ true, false ] ) {
      this.found.sure = sure;
      count = this._find( words );
      // (no guesses either while a layer that is off holds what fits: the search lists it under other layers)
      if ( count || ( sure && this.off.size && this._offFits() ) ) break;
    }
    this._showFound( fresh );
    this._counts();
    if ( this.o.none ) this.o.none.hidden = count > 0;
    return count;
  }

  // Which rows fit the search (fits, on a row and on the groups it stands in): worked out here, shown by _showFound.
  // Returns the number of parts.
  _find( words ) {
    this.found.run ++;
    const p = this.found.plan, sure = this.found.sure;
    // A typed short form that is also Vietnamese first letters ("mcl"): the rows the short form itself stands for
    // lead, the rows found by the first letters alone follow (js/search_match.js leadPlan; null: nothing follows)
    const first = sure ? leadPlan( p ) : null;
    const led = new Set(); // the rows that lead and every box they stand in
    let count = 0;
    const partMatch = ( r ) => {
      const rec = this._recOf( r );
      return words.every( ( w, i ) => DIGITS.test( w ) ? r.num.includes( w ) || r.find.includes( w ) : fitOf( p, i, rec, sure ) > 0 );
    };
    const groupMatch = ( g ) => words.every( ( w, i ) => ! DIGITS.test( w ) && fitOf( p, i, g.hay, sure ) > 0 );
    const matched = new Set();
    for ( const g of this.groups.values() ) { g.fits = false; if ( g.node.kind !== 'layer' && groupMatch( g ) ) matched.add( g ); }
    const underMatch = ( g ) => { for ( let x = g; x; x = x.parent ) if ( matched.has( x ) ) return true; return false; };
    const leads = ( rec, r ) => words.every( ( w, i ) => DIGITS.test( w ) ? !! r && ( r.num.includes( w ) || r.find.includes( w ) ) : fitOf( first, i, rec, true ) > 0 );
    const underLead = ( g ) => { for ( let x = g; x; x = x.parent ) if ( matched.has( x ) && leads( x.hay, null ) ) return true; return false; };
    // the first bone (tree order) of each matching item over several bones: the one row that lists it
    this.wholeHome = new Map();
    for ( const [ id ] of this.rows ) {
      if ( this.off.has( id ) ) continue;
      for ( const child of this.branches.get( id )?.rows || [] ) {
        if ( child.whole && ! this.wholeHome.has( child.whole ) && child.visible?.() !== false && this._childMatches( child ) ) this.wholeHome.set( child.whole, id );
      }
    }
    for ( const [ id, r ] of this.rows ) {
      r.fits = false;
      if ( this.off.has( id ) ) continue;
      const branch = this.branches.get( id );
      const childMatch = branch?.rows.some( ( child ) => child.visible?.() !== false && this._childMatches( child ) && this._firstOfWhole( child, id ) );
      if ( ! ( partMatch( r ) || ( r.parent && underMatch( r.parent ) ) || childMatch ) ) continue;
      r.fits = true;
      count ++;
      for ( let g = r.parent; g && ! g.fits; g = g.parent ) g.fits = true;
      if ( first && ( leads( this._recOf( r ), r ) || underLead( r.parent )
        || branch?.rows.some( ( child ) => child.visible?.() !== false && this._childMatches( child ) && this._firstOfWhole( child, id ) && leads( this._childRec( child ), null ) ) ) ) {
        led.add( r.el );
        for ( let g = r.parent; g; g = g.parent ) led.add( g.el );
      }
    }
    this.found.follows = !! first && count > 0 && ! led.size;
    this.found.led = led.size ? led : null;
    return count;
  }

  // The rows that fit are shown from the first one down: some two windows of them at once, and more as the student
  // comes near their end (_more). One letter finds four thousand rows in the whole body: built and laid out
  // together they held the page for 0.8 s at every letter (2026-12-23).
  _showFound( fresh ) {
    const least = fresh ? FIRST_ROWS : Math.max( FIRST_ROWS, this.walked );
    for ( const r of this.rows.values() ) if ( ! r.el.hidden ) r.el.hidden = true;
    for ( const b of this.branches.values() ) if ( ! b.children.hidden ) { b.children.hidden = true; b.state = null; }
    for ( const g of this.groups.values() ) {
      if ( ! g.el.hidden ) g.el.hidden = true;
      g.state = null; // (opened by _walk: written again by _applyOpen)
      if ( g.intro ) g.intro.made = null; // (_fillIntro shows it again)
    }
    this._order( this.found.led );
    this.walk = this._walk( this.root );
    this.walked = 0;
    this.last = null;
    this._step( least );
    this._moreSoon();
  }

  // shows a box's rows that fit, one at each step: a heading, or a part with its landmarks; says how many rows that was
  *_walk( box ) {
    for ( let e = box.firstElementChild; e; e = e.nextElementSibling ) {
      const x = this.of.get( e );
      if ( ! x?.fits ) continue;
      let n = 1;
      if ( x.kids ) {
        x.kids.hidden = false;
        x.eye.hidden = true;
        x.row.classList.add( 'open' );
        x.chev.setAttribute( 'aria-expanded', 'true' );
        if ( x.intro ) x.intro.box.hidden = true;
      }
      x.el.hidden = false;
      this.last = x.kids ? x.row : x.el;
      const branch = ! x.kids && this.branches.get( x.part.id );
      if ( branch ) {
        this._refreshBranch( branch );
        if ( ! branch.children.hidden ) { n += branch.children.childElementCount; this.last = branch.children; }
      }
      yield n;
      if ( x.kids ) yield* this._walk( x.kids );
    }
  }

  // shows so many more rows of a search; false when all of them are shown
  _step( rows ) {
    for ( const all = this.walked + rows; this.walk && this.walked < all; ) {
      const next = this.walk.next();
      if ( next.done ) this.walk = null; else this.walked += next.value;
    }
    return !! this.walk;
  }

  // the search's rows down to this part's
  _reach( id ) {
    const r = this.rows.get( id );
    while ( this.walk && r?.fits && r.el.hidden ) this._step( 1 );
  }

  // The next rows, a few in each frame, until they reach two windows below the page's own; a scroll asks again.
  // (While the list is not on the page they wait: its size, watched above, asks again when it is.)
  _moreSoon() { if ( this.walk ) this._moreAt ||= requestAnimationFrame( () => { this._moreAt = 0; this._more(); } ); }
  _more() {
    const at = this.walk && this.last?.getBoundingClientRect();
    if ( ! at?.width || at.bottom > 3 * innerHeight ) return;
    const t0 = performance.now();
    while ( this._step( 8 ) && performance.now() - t0 < 4 );
    this._moreSoon();
  }

  // Every box's rows in the order they were built in, or (led: a search where a typed short form is also read
  // as Vietnamese first letters; the rows that the short form itself stands for and the boxes they stand in)
  // in each box what leads first and the rest after it, each in the built order. So the first row of the list
  // is what the short form stands for ("mcl": Gối with the ligament, then Đùi with mấu chuyển lớn).
  _order( led ) {
    if ( ! led && ! this.moved ) return;
    this.moved = false;
    for ( const [ box, { head, units } ] of this.built ) {
      const up = led ? units.filter( ( u ) => led.has( u[ 0 ] ) ) : [];
      const want = up.length && up.length < units.length ? [ ...up, ...units.filter( ( u ) => ! led.has( u[ 0 ] ) ) ] : units;
      if ( want !== units ) this.moved = true;
      const all = [ ...head, ...want.flat() ], now = [ ...box.children ];
      // (a box that holds something else than what was built is left alone)
      if ( now.length === all.length && all.some( ( e, i ) => now[ i ] !== e ) ) this._arrange( box, now, all );
    }
  }

  // Puts a box's rows into another order. The heaviest run of them that stands right among itself already stays, the
  // others are moved past it: put in anew one and all, the whole body's list held the page for 30 ms at one letter.
  _arrange( box, now, all ) {
    const to = new Map( all.map( ( e, i ) => [ e, i ] ) ), at = now.map( ( e ) => to.get( e ) );
    const sum = [], from = []; // of the heaviest run that ends with this row: its weight (parts), the row before it
    let end = 0;
    now.forEach( ( e, i ) => {
      let b = -1;
      for ( let j = 0; j < i; j ++ ) if ( at[ j ] < at[ i ] && ( b < 0 || sum[ j ] > sum[ b ] ) ) b = j;
      from[ i ] = b;
      sum[ i ] = ( b < 0 ? 0 : sum[ b ] ) + ( this.of.get( e )?.parts?.length || 1 );
      if ( sum[ i ] > sum[ end ] ) end = i;
    } );
    const stays = new Set();
    for ( let i = end; i >= 0; i = from[ i ] ) stays.add( now[ i ] );
    for ( let i = all.length - 1; i >= 0; i -- ) if ( ! stays.has( all[ i ] ) ) box.insertBefore( all[ i ], all[ i + 1 ] || null );
  }

  // the row on screen (its rows above open, not filtered out)
  rowVisible( id ) {
    this._reach( id );
    const r = this.rows.get( id );
    return !! r && r.el.getClientRects().length > 0;
  }

  // Scrolls the tree (only the tree) so the row is in full view; a heading or an intro right
  // above the top edge is never left cut in half.
  scrollTo( id ) { this._show( id ); }
  _show( part, child = null ) {
    this._scrollRow( this._rowOf( part, child ) );
    this.shownAt = { part, child, top: this.root.scrollTop };
  }
  _rowOf( part, child ) {
    this._reach( part );
    return child ? [ ...( this.branches.get( part )?.children.children || [] ) ].find( ( e ) => e.dataset.childId === child ) : this.rows.get( part )?.el;
  }
  // the middle of a part's row stands inside the list's window now
  inView( id ) {
    const row = this.rows.get( id )?.el;
    if ( ! row?.getClientRects().length ) return false;
    const r = row.getBoundingClientRect(), box = this.root.getBoundingClientRect(), mid = ( r.top + r.bottom ) / 2;
    return mid > box.top && mid < box.bottom;
  }

  _scrollRow( row ) {
    const box = this.root;
    if ( ! row?.getClientRects().length || ! box.clientHeight ) return;
    const lr = box.getBoundingClientRect();
    const top = lr.top + box.clientTop + 4, bottom = lr.top + box.clientTop + box.clientHeight - 4;
    const rr = row.getBoundingClientRect();
    let d = 0;
    if ( rr.top < top ) d = rr.top - top;
    else if ( rr.bottom > bottom ) d = rr.bottom - bottom;
    // the blocks above the row that must not be cut by the top edge: headings and intros
    const blocks = [ ...box.querySelectorAll( '.tr-group, .intro' ) ].filter( ( e ) => e.getClientRects().length )
      .map( ( e ) => e.getBoundingClientRect() ).filter( ( b ) => b.bottom <= rr.top + 1 );
    const edge = lr.top + box.clientTop; // the tree's real top edge (the 4 px margin is for the row)
    for ( let pass = 0; pass < 3; pass ++ ) {
      const cut = blocks.find( ( b ) => b.top - d < edge - 0.5 && b.bottom - d > edge + 0.5 );
      if ( ! cut ) break;
      // show it whole if the row still fits under it, else move it out above the edge
      if ( rr.bottom - ( cut.top - top ) <= bottom ) d = cut.top - top;
      else d = cut.bottom - edge;
    }
    if ( d ) box.scrollTop += d;
  }

  // The list's window or the height of its rows changed (the legend came under it, the layers took another row, a name
  // takes two lines beside its new mark, the font): the row last brought into sight is brought there again.
  settle() {
    const at = this.shownAt, box = this.root;
    if ( ! at || Math.abs( at.top - box.scrollTop ) >= 1 ) return;
    const row = this._rowOf( at.part, at.child );
    if ( ! row?.getClientRects().length || ! box.clientHeight ) return;
    const r = row.getBoundingClientRect(), w = box.getBoundingClientRect();
    if ( r.top < w.top || r.bottom > w.bottom ) this._show( at.part, at.child );
  }
  _settleSoon() {
    if ( this.shownAt ) this._settling ||= requestAnimationFrame( () => { this._settling = 0; this.settle(); } );
  }
}
