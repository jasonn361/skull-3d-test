// The parts drawer's tree (content/skull_tree.json): groups that open and close, a part row per
// part with its colour dot, name and eye, the class memory tips inside their groups, and the
// search. A missing or wrong tree file gives one flat group per manifest class instead.
import { t, nameOf, fill, getLang } from './i18n.js';
import { classTipFor, classTipKey } from './tips.js';
import { orderedGroups, classTipBlock, fillToggle } from './ui.js';
import { modelPartId } from './content.js';

const SHOW_DRAFTS = new URLSearchParams( location.search ).get( 'dev' ) === '1';

// class tips shown in the tree (once each), as in the old parts list
const TIP_KEYS = [ 'cranial', 'facial', 'teeth' ];
const DIGITS = /^\d+$/;

// Tone marks and case left out, for the search: NFD, the combining marks removed, and the
// d with stroke (which has no decomposition) mapped to d by hand.
export function fold( s ) {
  return String( s || '' ).normalize( 'NFD' ).replace( /[\u0300-\u036f]/g, '' ).replace( /[\u0111\u0110]/g, 'd' ).toLowerCase();
}

// The tree file checked against the manifest. Returns the tree in the page's own form, or null
// when anything is wrong: { section, groups: [ node ] } where a node is
// { kind: 'group', id, cls, names, children } or { kind: 'part', id, short }.
export function checkTree( data, manifest ) {
  try {
    if ( ! data || typeof data !== 'object' || data.version !== 1 ) return null;
    const section = data.section && typeof data.section.id === 'string' && data.section.id ? data.section.id : null;
    if ( ! section ) return null;
    if ( Array.isArray( data.regions ) ) return checkRegions( data, manifest, section );
    if ( ! Array.isArray( data.nodes ) || ! data.nodes.length ) return null;
    const known = new Set( manifest.parts.map( ( p ) => p.id ) );
    const seen = new Set(), ids = new Set();
    const str = ( x ) => typeof x === 'string' && x.trim().length > 0;
    const named = ( n ) => ( n.class !== undefined ? ( str( n.class ) && !! manifest.classes[ n.class ] ) : ( str( n.vi ) && str( n.en ) ) );
    const node = ( n, depth ) => {
      if ( ! n || typeof n !== 'object' || ! str( n.id ) || ids.has( n.id ) || ! named( n ) || depth > 3 ) return null;
      ids.add( n.id );
      const hasParts = Array.isArray( n.parts ), hasKids = Array.isArray( n.children );
      if ( hasParts === hasKids ) return null;
      const g = { kind: 'group', id: n.id, cls: n.class || null, names: n.class ? null : { vi: n.vi, en: n.en }, children: [] };
      if ( hasParts ) {
        if ( ! n.parts.length ) return null;
        for ( const p of n.parts ) {
          const id = typeof p === 'string' ? p : p && p.id;
          if ( ! str( id ) || ! known.has( id ) || seen.has( id ) ) return null;
          if ( typeof p !== 'string' && ! ( str( p.vi ) && str( p.en ) ) ) return null;
          seen.add( id );
          g.children.push( { kind: 'part', id, short: typeof p === 'string' ? null : { vi: p.vi, en: p.en } } );
        }
      } else {
        if ( ! n.children.length ) return null;
        for ( const c of n.children ) {
          const k = node( c, depth + 1 );
          if ( ! k ) return null;
          g.children.push( k );
        }
      }
      return g;
    };
    const groups = [];
    for ( const n of data.nodes ) {
      const g = node( n, 0 );
      if ( ! g ) return null;
      groups.push( g );
    }
    // every part of the manifest exactly once
    if ( seen.size !== known.size ) return null;
    return { section, groups, fallback: false };
  } catch ( e ) { return null; }
}

function checkRegions( data, manifest, section ) {
  const known = new Set( manifest.parts.map( ( part ) => part.id ) );
  const validId = ( id ) => typeof id === 'string' && /^[\w-]+$/.test( id );
  const named = ( item ) => typeof item?.vi === 'string' && !! item.vi.trim() && typeof item.en === 'string' && !! item.en.trim();
  const paths = new Set(), homes = new Map(), links = [], groupCards = new Map(), cardRows = [];
  for ( const [ id, entry ] of Object.entries( data.groups_of_parts || {} ) ) {
    if ( ! validId( id ) || ! named( entry.label ) || ! Array.isArray( entry.parts ) ) return null;
    const members = new Set();
    for ( const part of entry.parts ) {
      const modelId = modelPartId( part, known );
      if ( ! modelId || groupCards.has( modelId ) ) return null;
      members.add( modelId );
      groupCards.set( modelId, id );
    }
    for ( const region of entry.card_row_in || [] ) cardRows.push( { id, region, names: entry.label, members } );
  }
  function group( id, cls, names, children ) {
    if ( ! validId( cls ) || ! named( names ) || paths.has( id ) || ! children.length ) throw new Error( 'Invalid group' );
    paths.add( id );
    return { kind: 'group', id, cls: null, names, children };
  }
  const groups = data.regions.map( ( region ) => {
    const regions = region.groups.map( ( subgroup ) => {
      const path = region.id + '/' + subgroup.id;
      const children = subgroup.items.map( ( item ) => {
        const id = modelPartId( item.part, known );
        const rowPath = path + '/' + item.part;
        if ( ! id || typeof item.home !== 'boolean' || paths.has( rowPath ) ) throw new Error( 'Invalid part row' );
        paths.add( rowPath );
        if ( item.home ) {
          if ( homes.has( id ) ) throw new Error( 'Repeated home row' );
          homes.set( id, region.label );
          return { kind: 'part', id, path: rowPath, short: null };
        }
        const link = { kind: 'link', id, path: rowPath, short: null };
        links.push( link );
        return link;
      } );
      for ( const card of cardRows.filter( ( entry ) =>
        entry.region === region.id && children.some( ( child ) => entry.members.has( child.id ) ) ) ) {
        children.push( { kind: 'card', id: card.id, path: path + '/~' + card.id, names: card.names } );
      }
      return group( path, subgroup.id, subgroup.label, children );
    } );
    const node = group( region.id, region.id, region.label, regions );
    node.region = true;
    return node;
  } );
  if ( ! groups.length || homes.size !== known.size ) return null;
  for ( const link of links ) link.home = homes.get( link.id );
  return { section, groups, groupCards, regional: true, fallback: false };
}

// One flat group per manifest class (the classes' own names), when the tree file is missing,
// wrong, or not here yet.
export function fallbackTree( manifest, section ) {
  const groups = orderedGroups( manifest, section ).map( ( [ cls, parts ] ) => ( {
    kind: 'group', id: cls, cls, names: null, children: parts.map( ( p ) => ( { kind: 'part', id: p.id, short: null } ) ),
  } ) );
  return { section: section?.id || manifest.section?.id || manifest.section, groups, fallback: true };
}

const EYE = {
  on: '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.9"><path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></g></svg>',
  off: '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><path d="M4 20 20 4"/></g></svg>',
  half: '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.9"><path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></g><path d="M12 5.5v13C5.6 18.5 2 12 2 12s3.6-6.5 10-6.5z" fill="currentColor" opacity="0.55"/></svg>',
};

export class PartsTree {
  // opts: { root, none, manifest, viewer: () => viewer, onPick( id ), onEye( ids, hidden ), onSave( openIds ), beforeTap() }
  constructor( opts ) {
    this.o = opts;
    this.root = opts.root;
    this.manifest = opts.manifest;
    this.byId = new Map( opts.manifest.parts.map( ( p ) => [ p.id, p ] ) );
    this.data = null; // the tree in use (checkTree / fallbackTree form)
    this.userOpen = new Set(); // groups opened by the user's own taps (remembered between visits)
    this.autoOpen = new Set(); // groups opened for a selection (not remembered)
    this.filter = ''; // the folded words of the search, joined by one space
    this.groups = new Map(); // group id -> { node, el, row, kids, parts: [ ids ], parent, hay, tip }
    this.rows = new Map(); // part id -> { el, name, eye, parent, hay, num }
    this.links = [];
    this.cardRows = [];
    this.provider = null;
    this.branches = new Map();
  }

  // Builds every row (51 parts: all at once). `open`: the remembered open groups (unknown ids are
  // left out one by one).
  build( tree, open ) {
    const keepOpen = open || [ ...this.userOpen ];
    this.data = tree;
    this.groups.clear();
    this.rows.clear();
    this.links = [];
    this.cardRows = [];
    this.branches.clear();
    this.root.textContent = '';
    const tipShown = new Set();
    const add = ( node, parentEl, parent, lv ) => {
      if ( node.kind === 'part' || node.kind === 'link' ) {
        const row = this._partRow( node, parent, lv );
        parentEl.append( row );
        if ( this.provider ) this._providerRows( node, parent, lv, row, parentEl );
        return node.kind === 'part' ? [ node.id ] : [];
      }
      if ( node.kind === 'card' ) {
        parentEl.append( this._cardRow( node, lv ) );
        return [];
      }
      // a group of a single part is shown as a part row at the group's level
      if ( ! tree.regional && node.children.length === 1 && node.children[ 0 ].kind === 'part' ) return add( node.children[ 0 ], parentEl, parent, lv );
      const g = this._groupRow( node, parent, lv );
      parentEl.append( g.el );
      if ( node.region ) {
        g.note = document.createElement( 'p' );
        g.note.className = 'tree-region-note muted';
        g.note.hidden = true;
        g.kids.append( g.note );
      }
      // the class tip, once, as the first row of its group (top level only)
      if ( ! tree.regional && lv === 0 ) {
        const key = this._tipKey( node );
        if ( key && TIP_KEYS.includes( key ) && ! tipShown.has( key ) ) {
          tipShown.add( key );
          const wrap = document.createElement( 'div' );
          wrap.className = 'tr-tip';
          wrap.style.setProperty( '--lv', lv + 1 );
          const box = classTipBlock( key, () => this.o.onTip?.() );
          box.id = 'tree-tip-' + key;
          wrap.append( box );
          g.kids.append( wrap );
          g.tip = wrap;
        }
      }
      const ids = [];
      for ( const c of node.children ) ids.push( ...add( c, g.kids, g, lv + 1 ) );
      g.parts = ids;
      return ids;
    };
    for ( const n of tree.groups ) add( n, this.root, null, 0 );
    this.userOpen = new Set( keepOpen.filter( ( id ) => this.groups.has( id ) || this.branches.has( id ) ) );
    this.autoOpen = new Set( [ ...this.autoOpen ].filter( ( id ) => this.groups.has( id ) ) );
    this.refresh();
    this._applyFilter();
  }

  _tipKey( node ) {
    if ( node.cls ) return classTipKey( node.cls );
    const keys = new Set();
    const walk = ( n ) => { if ( n.kind === 'part' ) keys.add( classTipKey( this.byId.get( n.id ).class ) ); else n.children.forEach( walk ); };
    walk( node );
    return keys.size === 1 ? [ ...keys ][ 0 ] : null;
  }

  _groupRow( node, parent, lv ) {
    const el = document.createElement( 'div' );
    el.className = 'tg';
    el.dataset.gid = node.id;
    const row = document.createElement( 'div' );
    row.className = 'tr tr-group';
    row.style.setProperty( '--lv', lv );
    const chev = document.createElement( 'button' );
    chev.type = 'button';
    chev.className = 'chev';
    chev.innerHTML = '<span class="chev-i" aria-hidden="true"></span>';
    const nm = document.createElement( 'span' );
    nm.className = 'nm';
    const cnt = document.createElement( 'span' );
    cnt.className = 'cnt';
    const eye = this._eye();
    row.append( chev, nm, cnt, eye );
    const kids = document.createElement( 'div' );
    kids.className = 'tg-kids';
    kids.id = 'tg-kids-' + node.id;
    chev.setAttribute( 'aria-controls', kids.id );
    el.append( row, kids );
    const names = node.cls ? this.manifest.classes[ node.cls ] : node.names;
    // the bracketed tooth range of a group's name is left out of the search
    const hay = fold( [ names.vi, names.en ].join( ' | ' ).replace( /\s*\([^)]*\)/g, '' ) );
    const g = { node, el, row, kids, chev, nm, cnt, eye, parts: [], parent, names, hay, tip: null, lv };
    this.groups.set( node.id, g );
    const toggle = () => this.toggleGroup( node.id ); // (does nothing while a filter is active)
    chev.addEventListener( 'click', toggle );
    nm.addEventListener( 'click', toggle );
    eye.addEventListener( 'click', () => {
      this.o.beforeTap?.();
      const v = this.o.viewer();
      const anyShown = g.parts.some( ( id ) => this._shown( v, id ) );
      this.o.onEye( g.parts.slice(), anyShown );
    } );
    return g;
  }

  _partRow( node, parent, lv ) {
    const p = this.byId.get( node.id );
    const el = document.createElement( 'div' );
    const link = node.kind === 'link';
    el.className = link ? 'tr tr-link' : 'tr tr-part';
    if ( link ) el.dataset.link = p.id;
    else el.dataset.id = p.id;
    if ( node.path ) el.dataset.path = node.path;
    el.style.setProperty( '--lv', lv );
    const dot = document.createElement( 'span' );
    dot.className = 'dot';
    dot.style.background = p.color;
    const name = document.createElement( 'button' );
    name.type = 'button';
    name.className = 'part-name';
    name.innerHTML = '<span class="num"></span><span class="nm"></span><span class="tag"></span>';
    if ( p.fdi ) name.querySelector( '.num' ).textContent = String( p.fdi );
    else name.querySelector( '.num' ).remove();
    const eye = link ? null : this._eye();
    if ( this.data.regional ) {
      const draft = document.createElement( 'span' );
      draft.className = 'tree-name-draft';
      draft.hidden = true;
      name.querySelector( '.nm' ).after( draft );
    }
    let home;
    if ( link ) {
      home = document.createElement( 'span' );
      home.className = 'tree-home muted';
      name.append( home );
      el.append( name );
    } else el.append( dot, name, eye );
    const short = node.short;
    const hay = fold( [ short?.vi, short?.en, p.vi, p.en ].filter( Boolean ).join( ' | ' ) );
    const ray = this.data.regional && /_([1-5])(?:_[rl])?$/.exec( p.id );
    const r = { el, name, eye, parent, hay, num: p.fdi ? String( p.fdi ) : ray?.[ 1 ] || '', short, part: p, home, node };
    if ( link ) this.links.push( r );
    else this.rows.set( p.id, r );
    name.addEventListener( 'click', () => { this.o.beforeTap?.(); this.o.onPick( p.id ); } );
    eye?.addEventListener( 'click', () => {
      this.o.beforeTap?.();
      this.o.onEye( [ p.id ], this._shown( this.o.viewer(), p.id ) );
    } );
    return el;
  }

  _cardRow( node, lv ) {
    const row = document.createElement( 'button' );
    row.className = 'tr tree-card-row';
    row.type = 'button';
    row.dataset.groupCard = node.id;
    row.dataset.path = node.path;
    row.style.setProperty( '--lv', lv );
    row.addEventListener( 'click', () => { this.o.beforeTap?.(); this.o.onCard?.( node.id ); } );
    this.cardRows.push( { row, node } );
    return row;
  }

  // A feature may supply child rows without changing the section's home-part index.
  // The provider receives { part, region, home } and returns child records with optional presentation hooks.
  setChildrenProvider( provider ) {
    this.provider = provider;
    if ( this.data ) this.build( this.data );
  }

  _providerRows( node, parent, lv, row, parentEl ) {
    const rows = this.provider( {
      part: node.id, region: parent?.node.id.split( '/' )[ 0 ], home: node.kind === 'part',
    } );
    if ( ! rows?.length ) return;
    const id = node.path || node.id;
    const toggle = document.createElement( 'button' );
    const children = document.createElement( 'div' );
    children.id = 'tree-children-' + id;
    toggle.type = 'button';
    toggle.className = 'chev landmark-tree-toggle';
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
    row.prepend( toggle );
    parentEl.append( children );
    this.branches.set( id, branch );
  }

  _childMatches( row, words ) {
    const names = row.names;
    const hay = fold( [ names.vi, names.en, ...( names.vi_alt || [] ), ...( row.aliases?.() || [] ) ].join( ' | ' ) );
    return words.every( ( word ) => hay.includes( word ) );
  }

  _refreshBranch( branch ) {
    const { children, row, toggle, id, node, rows, lv } = branch;
    const words = this.filter ? this.filter.split( ' ' ) : [];
    const available = rows.filter( ( child ) => child.visible?.() !== false );
    const shown = words.length ? available.filter( ( child ) => this._childMatches( child, words ) ) : available;
    const open = ! row.hidden && !! shown.length && this.isOpen( id );
    children.hidden = ! open;
    toggle.hidden = ! available.length;
    toggle.setAttribute( 'aria-expanded', String( open ) );
    const name = nameOf( this.byId.get( node.id ) );
    toggle.setAttribute( 'aria-label', fill( t( open ? 'landmarks_close' : 'landmarks_open' ), { name } ) );
    if ( ! open ) return;
    const key = getLang() + '|' + shown.map( ( child ) => child.id ).join( '|' );
    if ( branch.rendered === key ) return;
    branch.rendered = key;
    children.textContent = '';
    for ( const child of shown ) {
      const button = document.createElement( 'button' );
      button.type = 'button';
      button.className = 'tr tree-card-row';
      button.dataset.childId = child.id;
      if ( child.kind ) button.dataset.kind = child.kind;
      button.style.setProperty( '--lv', lv + 1 );
      button.textContent = nameOf( child.names );
      child.render?.( button );
      button.addEventListener( 'click', () => { this.o.beforeTap?.(); child.pick(); } );
      children.append( button );
    }
  }

  _eye() {
    const b = document.createElement( 'button' );
    b.type = 'button';
    b.className = 'eye';
    return b;
  }

  // shown on screen: not hidden, and not missing from the model file
  _shown( v, id ) {
    const s = v?.parts.get( id );
    return ! s || ( ! s.hidden && ! s.missing );
  }

  isOpen( gid ) { return !! this.filter || this.userOpen.has( gid ) || this.autoOpen.has( gid ); }

  // the user's own tap on a chevron or a group's name: the only thing that changes what is remembered
  toggleGroup( gid ) {
    if ( ! this.groups.has( gid ) || this.filter ) return;
    const opening = ! this.isOpen( gid );
    if ( opening ) this.userOpen.add( gid );
    else { this.userOpen.delete( gid ); this.autoOpen.delete( gid ); }
    this._applyOpen();
    this.o.onSave?.( [ ...this.userOpen ] );
    const group = this.groups.get( gid );
    if ( opening && group.node.region ) this.o.onGroupOpen?.( gid, group.parts.slice() );
  }

  // the groups above a part, nearest first
  ancestors( id ) {
    const out = [];
    for ( let g = this.rows.get( id )?.parent; g; g = g.parent ) out.push( g.node.id );
    return out;
  }

  // a selection opens the groups above its row (not remembered); scroll: bring the row into view
  reveal( id, scroll ) {
    if ( ! id || ! this.rows.has( id ) ) return;
    for ( const gid of this.ancestors( id ) ) this.autoOpen.add( gid );
    this._applyOpen();
    if ( scroll ) this.scrollTo( id );
  }

  revealChild( partId, childId, scroll = true ) {
    const part = this.rows.get( partId );
    const branch = part && this.branches.get( part.node.path || partId );
    if ( ! branch?.rows.some( ( row ) => row.id === childId ) ) return;
    this.autoOpen.add( branch.id );
    this.reveal( partId, false );
    const row = Array.from( branch.children.children ).find( ( el ) => el.dataset.childId === childId );
    if ( scroll ) this._scrollRow( row );
    return row;
  }

  // Names, counts, eyes, the selected and hidden rows, the tips (current language and state).
  refresh() {
    const v = this.o.viewer();
    const sel = v?.selected || null;
    let shownAll = 0;
    for ( const p of this.manifest.parts ) if ( this._shown( v, p.id ) ) shownAll ++;
    const content = this.o.content?.();
    for ( const r of this.data?.regional ? [ ...this.rows.values(), ...this.links ] : this.rows.values() ) {
      const id = r.part.id;
      const p = r.part, shown = this._shown( v, id );
      const label = r.short ? nameOf( r.short ) : nameOf( p );
      const nm = r.name.querySelector( '.nm' );
      if ( nm.textContent !== label ) nm.textContent = label;
      r.name.querySelector( '.tag' ).textContent = shown ? '' : t( 'hidden' );
      r.el.classList.toggle( 'is-hidden', ! shown );
      r.el.classList.toggle( 'on', sel === id );
      r.name.setAttribute( 'aria-pressed', sel === id ? 'true' : 'false' );
      const draft = r.name.querySelector( '.tree-name-draft' );
      if ( draft ) {
        // the Draft mark is for the authors only (?dev=1)
        draft.hidden = ! SHOW_DRAFTS || getLang() !== 'vi' || ! content?.draftName( id, this.data.groupCards );
        if ( ! draft.hidden ) draft.textContent = t( 'tag_draft' );
      }
      if ( r.home ) {
        r.home.textContent = fill( t( 'home_region' ), { region: nameOf( r.node.home ) } );
        continue;
      }
      const full = ( p.fdi ? p.fdi + ' ' : '' ) + label;
      this._setEye( r.eye, shown ? 'on' : 'off', fill( t( shown ? 'eye_hide' : 'eye_show' ), { name: full } ) );
      // the last part shown cannot be hidden
      r.eye.disabled = shown && shownAll <= 1;
    }
    for ( const g of this.groups.values() ) {
      const nm = nameOf( g.names );
      if ( g.nmText !== nm ) { g.nmText = nm; this._groupName( g.nm, nm ); }
      const total = g.parts.length, shown = g.parts.filter( ( id ) => this._shown( v, id ) ).length;
      g.cnt.textContent = shown >= total ? String( total ) : shown + '/' + total;
      this._setEye( g.eye, shown === 0 ? 'off' : shown < total ? 'half' : 'on', fill( t( shown ? 'eye_hide' : 'eye_show' ), { name: nm } ) );
      // hiding the group would leave no part on screen
      g.eye.disabled = shown > 0 && shown >= shownAll;
      g.chev.setAttribute( 'aria-label', fill( t( this.isOpen( g.node.id ) ? 'group_close' : 'group_open' ), { name: nm } ) );
      if ( g.tip ) this._fillTip( g.tip );
      if ( g.note ) {
        const card = content?.cards.get( 'region.' + g.node.id );
        const text = content?.sentences( card, 'core' ).map( nameOf ).join( ' ' ) || '';
        g.note.textContent = text;
        g.note.hidden = ! text || !! this.filter;
      }
    }
    for ( const { row, node } of this.cardRows ) {
      row.textContent = nameOf( node.names );
      row.disabled = ! content?.cards.has( node.id );
    }
    for ( const branch of this.branches.values() ) this._refreshBranch( branch );
  }

  // A group's name; its bracketed tooth range, "(21–27)", is kept on one line.
  _groupName( el, nm ) {
    const m = /^(.*?)(\([^()]*\))\s*$/.exec( nm );
    el.textContent = m ? m[ 1 ] : nm;
    if ( ! m ) return;
    const range = document.createElement( 'span' );
    range.className = 'nowrap';
    range.textContent = m[ 2 ];
    el.append( range );
  }

  _setEye( b, state, label ) {
    if ( b.dataset.state !== state ) { b.dataset.state = state; b.innerHTML = EYE[ state ]; }
    if ( b.getAttribute( 'aria-label' ) !== label ) { b.setAttribute( 'aria-label', label ); b.title = label; }
  }

  _fillTip( wrap ) {
    const box = wrap.firstElementChild;
    const tip = classTipFor( box.dataset.tipCls );
    wrap.classList.toggle( 'no-tip', ! tip );
    box.hidden = ! tip;
    if ( ! tip ) return;
    box.querySelector( '.tip-hook span' ).textContent = nameOf( tip.hook );
    const more = box.querySelector( '.tip-more' );
    more.textContent = nameOf( tip.more );
    fillToggle( box.querySelector( '.tip-toggle' ), ! more.hidden );
  }

  _applyOpen() {
    for ( const g of this.groups.values() ) {
      const open = this.isOpen( g.node.id );
      g.kids.hidden = ! open;
      g.chev.setAttribute( 'aria-expanded', String( open ) );
      g.chev.setAttribute( 'aria-label', fill( t( open ? 'group_close' : 'group_open' ), { name: nameOf( g.names ) } ) );
    }
    for ( const branch of this.branches.values() ) this._refreshBranch( branch );
  }

  // The search: the text trimmed, its runs of spaces made one, folded. A part matches when every
  // word is in one of its names (row and manifest, both languages), a word of digits only in its
  // tooth number; a group by its name (its parts all shown then). Returns the number of parts shown.
  setFilter( text ) {
    const f = fold( String( text || '' ).trim().replace( /\s+/g, ' ' ) );
    const was = this.filter;
    this.filter = f;
    const n = this._applyFilter();
    // cleared: the remembered open groups again, and the selected part's groups opened
    if ( was && ! f ) {
      const sel = this.o.viewer()?.selected;
      const openedChildren = [ ...this.autoOpen ].filter( ( id ) => this.branches.has( id ) );
      this.autoOpen = new Set( [ ...( sel ? this.ancestors( sel ) : [] ), ...openedChildren ] );
      this._applyOpen();
      if ( sel ) this.scrollTo( sel );
    }
    return n;
  }

  _applyFilter() {
    const words = this.filter ? this.filter.split( ' ' ) : [];
    this.root.classList.toggle( 'filtering', words.length > 0 );
    let count = 0;
    if ( ! words.length ) {
      for ( const r of this.rows.values() ) r.el.hidden = false;
      for ( const r of this.links ) r.el.hidden = false;
      for ( const { row } of this.cardRows ) row.hidden = false;
      for ( const g of this.groups.values() ) {
        g.el.hidden = false; g.eye.hidden = false;
        if ( g.tip ) g.tip.hidden = false;
        if ( g.note ) g.note.hidden = ! g.note.textContent;
      }
      this._applyOpen();
      if ( this.o.none ) this.o.none.hidden = true;
      return this.rows.size;
    }
    const content = this.o.content?.();
    const partMatch = ( r ) => {
      const card = content?.cardForPart( r.part.id, this.data.groupCards );
      const names = card?.names;
      const attachments = card?.type === 'bone' ? content.attachmentNames( card, this.o.depth?.() ) : [];
      const aliases = names ? fold( [ names.vi, names.en, ...( names.vi_alt || [] ), ...attachments ].join( ' | ' ) ) : '';
      return words.every( ( w ) => DIGITS.test( w ) ? r.num.includes( w ) : r.hay.includes( w ) || aliases.includes( w ) );
    };
    const groupMatch = ( g ) => words.every( ( w ) => ! DIGITS.test( w ) && g.hay.includes( w ) );
    const vis = new Set();
    const matched = new Set();
    for ( const g of this.groups.values() ) if ( groupMatch( g ) ) matched.add( g );
    const underMatch = ( g ) => { for ( let x = g; x; x = x.parent ) if ( matched.has( x ) ) return true; return false; };
    for ( const [ id, r ] of this.rows ) {
      const branch = this.branches.get( r.node.path || id );
      const childMatch = branch?.rows.some( ( child ) => child.visible?.() !== false && this._childMatches( child, words ) );
      const show = partMatch( r ) || ( r.parent && underMatch( r.parent ) ) || childMatch;
      r.el.hidden = ! show;
      if ( show ) { count ++; for ( let g = r.parent; g; g = g.parent ) vis.add( g ); }
    }
    for ( const r of this.links ) r.el.hidden = true;
    for ( const { row } of this.cardRows ) row.hidden = true;
    for ( const g of this.groups.values() ) {
      g.el.hidden = ! vis.has( g );
      g.kids.hidden = false;
      g.eye.hidden = true;
      g.chev.setAttribute( 'aria-expanded', 'true' );
      if ( g.tip ) g.tip.hidden = true;
      if ( g.note ) g.note.hidden = true;
    }
    for ( const branch of this.branches.values() ) this._refreshBranch( branch );
    if ( this.o.none ) this.o.none.hidden = count > 0;
    return count;
  }

  // the row on screen (its groups open, not filtered out)
  rowVisible( id ) {
    const r = this.rows.get( id );
    return !! r && r.el.getClientRects().length > 0;
  }

  // Scrolls the tree (only the tree) so the row is in full view; a group heading or a tip right
  // above the top edge is never left cut in half.
  scrollTo( id ) {
    this._scrollRow( this.rows.get( id )?.el );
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
    // the blocks above the row that must not be cut by the top edge: group headings and tips
    const blocks = [ ...box.querySelectorAll( '.tr-group, .tr-tip, .tree-region-note' ) ].filter( ( e ) => e.getClientRects().length )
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
}
