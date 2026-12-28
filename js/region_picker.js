// The region picker, the layer buttons and the search in other regions (brief 06 B4, SCALE-DESIGN
// 1.3; approved by the owner on 2026-12-15 from the mock pictures).
// - The picker opens from the title button (and the "Region" line of the Parts panel): a small body
//   figure beside a list grouped Head / Trunk / Limbs. Every row and every shape comes from
//   content/registry.json (the block in index.html): a region that is ready can be chosen; a region
//   that is coming is shown faint and only says so. The current region is drawn in the selection blue.
// - The layer buttons (Bones, Teeth ...) show only when the region has two layers or more.
// - A search also lists what the page has not loaded: the parts of the other ready regions and of the layers
//   that are not in the view (js/find_index.js).
import { t, fill, nameOf, getLang } from './i18n.js';
import { wordsOf } from './search_match.js';

const el = ( tag, cls, text ) => {
  const e = document.createElement( tag );
  if ( cls ) e.className = cls;
  if ( text != null ) e.textContent = text;
  return e;
};

// The body figure: one shape per map name (a region names its own in the registry, field "map").
// A new region needs a new line here only when no shape stands for it yet. viewBox 0 0 160 352.
export const FIGURE = {
  head: [ 'M80 6 C92 6 97 16 96 28 C95 38 90 48 80 49 C70 48 65 38 64 28 C63 16 68 6 80 6 Z' ],
  pelvis: [ 'M61 123 Q80 118 99 123 Q103 131 101 139 Q91 145 80 142 Q69 145 59 139 Q57 131 61 123 Z' ],
  ribcage: [ 'M60 66 Q80 60 100 66 Q103 84 100 104 Q92 118 80 120 Q68 118 60 104 Q57 84 60 66 Z' ],
  // (lead integration of the spine, 2026-12-15: a narrow filled column, so a tap on it lands; it was a 2.5-wide line)
  spine: [ 'M76 50 Q80 48 84 50 L84 148 Q80 150 76 148 Z' ],
  arms: [
    'M57 63 Q48 64 46 76 Q44 98 42 118 Q40 138 37 156 Q33 166 35 176 Q38 182 42 178 Q44 172 44 164 Q46 160 47 156 Q50 138 52 120 Q55 100 56 84 Z',
    'M103 63 Q112 64 114 76 Q116 98 118 118 Q120 138 123 156 Q127 166 125 176 Q122 182 118 178 Q116 172 116 164 Q114 160 113 156 Q110 138 108 120 Q105 100 104 84 Z',
  ],
  legs: [ 'M60 128 Q80 122 100 128 Q103 140 102 156 Q101 200 96 240 Q99 262 96 290 Q94 310 94 326 Q101 336 104 341 Q104 345 98 345 L86 345 Q84 336 85 326 Q84 300 85 272 Q84 252 84 240 Q83 210 81 186 L80 180 L79 186 Q77 210 76 240 Q76 252 75 272 Q76 300 75 326 Q76 336 74 345 L62 345 Q56 345 56 341 Q59 336 66 326 Q66 310 64 290 Q61 262 64 240 Q59 200 58 156 Q57 140 60 128 Z' ],
};
// the outline of the body that stands for no region, and the order the shapes are drawn in
const BODY = 'M73 44 L87 44 L88 56 Q96 60 104 63 Q108 66 106 76 L102 80 Q100 105 98 130 Q99 140 101 150 L59 150 Q61 140 62 130 Q60 105 58 80 L54 76 Q52 66 56 63 Q64 60 72 56 Z';
// the pelvis lies over the top of the legs (the hip): a tap there is the pelvis, anywhere lower on the legs the lower limb
const DRAW_ORDER = [ 'legs', 'pelvis', 'ribcage', 'arms', 'spine', 'head' ];
const LINES = new Set( [] ); // drawn as a line, not filled (none since the spine is a ready region with its own column)

// A part's layer: its own field (a later manifest), else the material (teeth), else bone.
export function layerOf( part ) {
  return part?.layer || ( part?.material === 'tooth' ? 'tooth' : 'bone' );
}

// A layer's button carries the layer's own colour (its mark, css/app.css .layer-mark: a dot, a tick on it while the
// layer is on). The tick is dark on a light colour and white on a dark one.
function markLayer( button, colour ) {
  const style = button.style;
  if ( ! /^#[0-9a-f]{6}$/i.test( colour || '' ) ) { style.removeProperty( '--layer-c' ); style.removeProperty( '--layer-tick' ); return; }
  if ( style.getPropertyValue( '--layer-c' ) === colour ) return;
  const bright = [ 0.2126, 0.7152, 0.0722 ].reduce( ( sum, share, i ) => sum + share * ( parseInt( colour.slice( 1 + 2 * i, 3 + 2 * i ), 16 ) / 255 ) ** 2.2, 0 );
  style.setProperty( '--layer-c', colour );
  style.setProperty( '--layer-tick', bright > 0.3 ? '#15181d' : '#fff' );
}

// What a layer's button says (short, js/main.js layerShort); where that is not the layer's full name, the full one is
// read out. after: a word that follows it on the button.
function nameLayer( button, name, short, after = '' ) {
  if ( name && short !== name ) button.setAttribute( 'aria-label', name + ( after && ', ' + after ) ); else button.removeAttribute( 'aria-label' );
}

// The region and layer picker (person, 2026-12-17; mockups approved the same day): the student ticks one or
// more regions (rows or figure shapes) and, apart from them, the layers to show; "Show" opens that choice
// (js/mix.js names it: a registry entry when one is exactly that choice, else a joined view made in the page).
// The entries made of other regions (the trunk view, the leg + pelvis, the leg + muscles) are no rows of
// their own any more: they are what ticking their regions and layers opens, and their old addresses still work.
// A region shown only on its own (the inside of bone) unticks the rest, and the rest untick it.
const MIX = () => ( typeof window !== 'undefined' && window.SkullMix ) || null;
const NAMED = 5; // so many layers of a region are named in its row
export class RegionPicker {
  // panel: the picker's element (#section-list); registry: the boot's block; current: the region id;
  // layerName(id): a layer's name or ''; onPick(id): a choice to open (a region id or a mix id); onClose()
  // extra: colour( id ), short( id ): a layer's colour and its name on a button; and what a picker drawn another way needs
  // (the Study page's cards, js/home.js), set before the first build
  constructor( { panel, registry, current, layerName, onPick, onClose, layersOff, extra } ) {
    this.panel = panel;
    this.extra = extra || {};
    this.layersOff = layersOff;
    this.registry = registry || { regions: [] };
    this.current = current;
    this.layerName = layerName || ( () => '' );
    this.onPick = onPick;
    this.onClose = onClose;
    this.saidTimer = 0;
    this.reset();
    this.build();
  }

  // the ticks back to the current section's choice (the picker opens with them)
  reset() {
    const sel = MIX()?.selectionOf( this.registry, this.current ) || { regions: [ this.current ], layers: [ 'bone' ] };
    this.ticked = new Set( sel.regions );
    const off = this.layersOff?.() || [];
    const has = new Set( sel.layers );
    this.layersOn = new Set( [ ...has ].filter( ( l ) => ! off.includes( l ) ) );
    if ( ! this.layersOn.size ) this.layersOn.add( 'bone' );
  }

  // the class of a region's row, and the hint's own words (the Study page draws cards and has no figure)
  get rowClass() { return 'picker-row'; }
  hintText() { return t( 'picker_hint' ); }

  // the picker's rows: the regions that are not made of other regions (nor a choice made in the page)
  get regions() { return ( this.registry.regions || [] ).filter( ( r ) => r && typeof r.id === 'string' && r.label && ! ( r.members && r.members.length ) && ! r.mix && r.status !== 'member' && ! r.cut_of ); }  // (a cut view opens from its part's card, not from here)
  ready( r ) { return r.status === 'ready'; }
  byId( id ) { return ( this.registry.regions || [] ).find( ( r ) => r.id === id ) || null; }
  alone( r ) { return !! MIX()?.alone( r ); }

  // the groups in the registry's order (head, trunk, limbs, as the textbooks group them), each with its
  // regions head to toe in the registry's order; a region in no known group goes last
  groups() {
    const ids = [ ...( this.registry.groups || [] ) ];
    for ( const r of this.regions ) if ( ! ids.includes( r.group || '' ) ) ids.push( r.group || '' );
    return ids.map( ( id ) => ( { id, regions: this.regions.filter( ( r ) => ( r.group || '' ) === id ) } ) ).filter( ( g ) => g.regions.length );
  }

  build() {
    const p = this.panel;
    p.textContent = '';
    p.classList.add( 'picker' );
    const head = el( 'div', 'picker-head' );
    const title = el( 'h2', 'picker-title', t( 'picker_title' ) );
    title.id = 'picker-title';
    const x = el( 'button', 'icon picker-x' );
    x.type = 'button';
    x.setAttribute( 'aria-label', t( 'close' ) );
    x.title = t( 'close' );
    x.innerHTML = '<span aria-hidden="true">&#x2715;</span>';
    x.addEventListener( 'click', () => this.onClose?.() );
    head.append( title, x );
    const body = el( 'div', 'picker-body' );
    const fig = el( 'div', 'picker-fig' );
    fig.append( this.figure() );
    this.hint = el( 'p', 'picker-hint', this.hintText() );
    this.hint.setAttribute( 'aria-live', 'polite' );
    fig.append( this.hint );
    // the model is a male body (the owner's ask, 2026-12-15): said once, under the hint
    fig.append( el( 'p', 'picker-male', t( 'picker_male' ) ) );
    const list = el( 'div', 'picker-list' );
    for ( const g of this.groups() ) {
      if ( g.id ) list.append( el( 'div', 'picker-group', t( 'picker_group_' + g.id ) ) );
      for ( const r of g.regions ) list.append( this.row( r ) );
    }
    body.append( fig, list );
    // the layers, apart from the regions
    const lay = el( 'div', 'picker-layers' );
    lay.append( el( 'div', 'picker-layers-head', t( 'picker_layers' ) ) );
    this.layerBox = el( 'div', 'picker-layer-chips' );
    this.layerBox.setAttribute( 'role', 'group' );
    this.layerBox.setAttribute( 'aria-label', t( 'picker_layers' ) );
    this.layerNote = el( 'p', 'picker-layer-note' );
    lay.append( this.layerBox, this.layerNote );
    const foot = el( 'div', 'picker-foot' );
    this.sum = el( 'span', 'picker-sum' );
    this.go = el( 'button', 'picker-go', t( 'picker_show' ) );
    this.go.type = 'button';
    this.go.addEventListener( 'click', () => this.show() );
    foot.append( this.sum, this.go );
    p.append( head, body, lay, foot );
    p.setAttribute( 'aria-labelledby', 'picker-title' );
    this.sync();
  }

  figure() {
    // the SVG from markup (the parser gives it its namespace); shapes are added the same way
    const box = document.createElement( 'div' );
    box.innerHTML = '<svg viewBox="0 0 160 352" class="picker-svg" aria-hidden="true"></svg>';
    const svg = box.firstChild;
    const group = ( cls, paths ) => {
      svg.insertAdjacentHTML( 'beforeend', '<g class="' + cls + '">' + paths.map( ( d ) => '<path d="' + d + '"/>' ).join( '' ) + '</g>' );
      return svg.lastChild;
    };
    group( 'rg base', [ BODY ] );
    const byMap = new Map();
    for ( const r of this.regions ) if ( FIGURE[ r.map ] && ! byMap.has( r.map ) ) byMap.set( r.map, r );
    const order = [ ...DRAW_ORDER, ...[ ...byMap.keys() ].filter( ( m ) => ! DRAW_ORDER.includes( m ) ) ];
    for ( const map of order ) {
      const r = byMap.get( map );
      if ( ! r ) continue;
      const cls = 'rg ' + ( this.ready( r ) ? 'ready' : 'soon' ) + ( LINES.has( map ) ? ' line' : '' );
      const g = group( cls, FIGURE[ map ] );
      g.dataset.region = r.id;
      g.addEventListener( 'click', () => this.choose( r ) );
    }
    return svg;
  }

  row( r ) {
    const ready = this.ready( r );
    const b = el( 'button', 'picker-row' + ( ready ? '' : ' soon' ) );
    b.type = 'button';
    b.dataset.region = r.id;
    if ( ready ) b.setAttribute( 'role', 'checkbox' );
    const box = el( 'span', 'picker-box' );
    box.setAttribute( 'aria-hidden', 'true' );
    b.append( box, el( 'span', 'picker-name', nameOf( r.label ) ) );
    // (a region with more layers than two lines of names hold: the dots of the Study page's cards, in every row)
    if ( ready && this.regions.some( ( x ) => this.ready( x ) && this.layerIds( x ).length > NAMED ) ) b.append( this.layerDots( r, 'picker-dots' ) );
    else {
      const tags = el( 'span', 'picker-tags' );
      if ( ready ) for ( const id of this.layerIds( r ) ) { const n = this.shortName( id ); if ( n ) tags.append( el( 'span', 'picker-tag', n ) ); }
      else tags.append( el( 'span', 'picker-tag soon', t( 'picker_soon' ) ) );
      b.append( tags );
    }
    if ( ! ready ) b.setAttribute( 'aria-disabled', 'true' );
    b.addEventListener( 'click', () => this.choose( r ) );
    return b;
  }

  // a ready region is ticked or unticked; a coming one only says so
  choose( r ) {
    if ( ! this.ready( r ) ) { this.say( fill( t( 'picker_soon_said' ), { name: nameOf( r.label ) } ), r.id ); return; }
    this.unsay();
    if ( this.ticked.has( r.id ) ) this.ticked.delete( r.id );
    else {
      // (the inside of bone is seen on its own)
      if ( this.alone( r ) ) this.ticked.clear();
      else for ( const id of [ ...this.ticked ] ) if ( this.alone( this.byId( id ) ) ) this.ticked.delete( id );
      this.ticked.add( r.id );
    }
    this.sync();
  }

  // the layers the ticked regions have, and those some region has
  layerState() {
    const M = MIX(), have = new Set( [ 'bone' ] ), anywhere = new Map();
    for ( const r of this.regions ) if ( this.ready( r ) ) for ( const l of M?.layersOf( this.registry, r.id ) || [ 'bone' ] ) { if ( ! anywhere.has( l ) ) anywhere.set( l, [] ); anywhere.get( l ).push( r ); }
    for ( const id of this.ticked ) for ( const l of M?.layersOf( this.registry, id ) || [ 'bone' ] ) have.add( l );
    return { have, anywhere };
  }

  toggleLayer( id ) {
    if ( this.layersOn.has( id ) ) this.layersOn.delete( id ); else this.layersOn.add( id );
    this.sync();
  }

  // the choice now: its section id (null when nothing can be shown)
  choice() {
    const layers = [ ...this.layersOn ];
    return MIX()?.resolve( this.registry, [ ...this.ticked ], layers ) || ( this.ticked.size === 1 ? [ ...this.ticked ][ 0 ] : null );
  }

  shortName( id ) { return this.extra.short?.( id ) || this.layerName( id ); }

  // the layers a region has (those whose names are known; the bones always)
  layerIds( r ) { return ( MIX()?.layersOf( this.registry, r.id ) || r.layers || [ 'bone' ] ).filter( ( id ) => id === 'bone' || this.layerName( id ) ); }

  // the same in one line: a dot in each layer's colour, and how many there are
  layerDots( r, cls ) {
    const ids = this.layerIds( r ), line = el( 'span', cls ), dots = el( 'span', 'layer-dots' );
    dots.setAttribute( 'aria-hidden', 'true' );
    for ( const id of ids ) { const d = el( 'span' ); d.style.setProperty( '--layer-c', this.extra.colour?.( id ) || 'currentColor' ); dots.append( d ); }
    line.append( dots, el( 'span', null, fill( t( ids.length === 1 ? 'home_layers_1' : 'home_layers_n' ), { n: ids.length } ) ) );
    line.title = ids.map( ( id ) => this.layerName( id ) ).filter( Boolean ).join( ', ' );
    return line;
  }

  // rows, shapes, layer chips and the Show button as the ticks are
  sync() {
    const p = this.panel;
    for ( const b of p.querySelectorAll( '.' + this.rowClass + '[data-region]' ) ) {
      const on = this.ticked.has( b.dataset.region );
      b.classList.toggle( 'cur', on );
      if ( b.getAttribute( 'role' ) === 'checkbox' ) b.setAttribute( 'aria-checked', String( on ) );
      if ( b.dataset.region === this.current ) b.setAttribute( 'aria-current', 'true' ); else b.removeAttribute( 'aria-current' );
    }
    for ( const g of p.querySelectorAll( '.picker-svg g[data-region]' ) ) g.classList.toggle( 'cur', this.ticked.has( g.dataset.region ) );
    const { have, anywhere } = this.layerState();
    const ids = ( MIX()?.LAYERS || [ 'bone' ] ).filter( ( l ) => this.layerName( l ) || l === 'bone' );
    this.layerBox.textContent = '';
    const notes = [];
    for ( const id of ids ) {
      const c = el( 'button', 'picker-layer' );
      c.type = 'button';
      c.dataset.layer = id;
      const name = this.layerName( id ) || id, short = this.shortName( id ) || id;
      if ( ! anywhere.has( id ) ) {
        c.classList.add( 'soon' );
        c.setAttribute( 'aria-disabled', 'true' );
        const soon = t( 'picker_soon' ).toLowerCase();
        c.append( el( 'span', 'layer-mark' ), el( 'span', 'picker-layer-name', short ), el( 'span', 'picker-layer-soon', soon ) );
        nameLayer( c, name, short, soon );
        c.addEventListener( 'click', () => this.say( fill( t( 'picker_soon_said' ), { name } ) ) );
      } else {
        const on = this.layersOn.has( id ), usable = have.has( id );
        c.classList.toggle( 'on', on && usable );
        c.classList.toggle( 'off', ! usable );
        c.setAttribute( 'aria-pressed', String( on && usable ) );
        c.append( el( 'span', 'layer-mark' ), el( 'span', 'picker-layer-name', short ) );
        nameLayer( c, name, short );
        c.addEventListener( 'click', () => this.toggleLayer( id ) );
        if ( ! usable || ( on && this.ticked.size && [ ...this.ticked ].some( ( r ) => ! ( MIX()?.layersOf( this.registry, r ) || [] ).includes( id ) ) ) )
          notes.push( fill( t( 'picker_layer_only' ), { layer: name, regions: anywhere.get( id ).map( ( r ) => nameOf( r.label ).toLowerCase() ).join( ', ' ) } ) );
      }
      markLayer( c, this.extra.colour?.( id ) );
      this.layerBox.append( c );
    }
    this.layerNote.textContent = notes.join( ' ' );
    this.layerNote.hidden = ! notes.length;
    const id = this.choice(), n = this.ticked.size;
    const layersShown = [ ...this.layersOn ].filter( ( l ) => have.has( l ) ).length || 1;
    this.sum.textContent = n ? fill( t( 'picker_sum' ), { r: n, l: layersShown } ) : t( 'picker_none' );
    this.go.disabled = ! id;
    this.go.dataset.target = id || '';
  }

  // open the choice (the current one only closes the picker)
  show() {
    const id = this.choice();
    if ( ! id ) return;
    this.onPick?.( id, [ ...this.layersOn ] );
  }

  say( text, region = null ) {
    this.said = region || true;
    this.hint.textContent = text;
    this.hint.classList.add( 'said' );
    this.panel.querySelectorAll( '.' + this.rowClass + '.said' ).forEach( ( x ) => x.classList.remove( 'said' ) );
    if ( region ) this.panel.querySelector( `.${ this.rowClass }[data-region="${ region }"]` )?.classList.add( 'said' );
    clearTimeout( this.saidTimer );
    this.saidTimer = setTimeout( () => this.unsay(), 2200 );
  }

  unsay() {
    clearTimeout( this.saidTimer );
    this.said = null;
    if ( ! this.hint ) return;
    this.hint.textContent = this.hintText();
    this.hint.classList.remove( 'said' );
    this.panel.querySelectorAll( '.' + this.rowClass + '.said' ).forEach( ( x ) => x.classList.remove( 'said' ) );
  }

  // the words again (the language changed, the layer names arrived); the ticks stay
  refresh() { clearTimeout( this.saidTimer ); this.said = null; this.build(); }
}

// The layer toggles in the view (person, 2026-12-17): every layer the regions shown have. A layer that is
// loaded is turned on or off where it is (only these toggles hide a layer); one that is not (the leg's
// muscles while only its bones are open) opens the same regions with it.
export class LayerBar {
  // box: #layer-bar; layers(): the layer ids to offer; loaded(id); isOff(id); setOff(id, off); add(id); layerName(id);
  // short(id): its name on the button; colour(id): the colour of the layer's dot; onSync(): after every change of the
  // buttons; covers: more switches after the layers, [ { id, shown(), name(), isOn(), toggle(), colour() } ] (these four optional)
  constructor( opts ) { Object.assign( this, opts ); this.build(); }
  build() {
    const box = this.box, ids = this.layers();
    box.textContent = '';
    const covers = this.covers || [], cover = covers.some( ( c ) => c.shown() );
    box.hidden = ids.length < 2 && ! cover;
    if ( box.hidden ) { this.onSync?.(); return; }
    if ( ids.length >= 2 ) box.append( el( 'span', 'layer-bar-k', t( 'picker_layers' ) ) );
    for ( const id of ids ) {
      const c = el( 'button', 'layer-bar-chip' );
      c.type = 'button';
      c.dataset.layer = id;
      c.append( el( 'span', 'layer-mark' ), el( 'span', 'name' ) );
      c.addEventListener( 'click', () => {
        if ( ! this.loaded( id ) ) { this.add( id ); return; }
        this.setOff( id, ! this.isOff( id ) );
        this.sync();
      } );
      if ( ids.length >= 2 ) box.append( c );
    }
    // more switches, in the same style: what lies over the parts of a layer and can be taken off them (the sacs round
    // the lungs and the heart)
    for ( const cover of covers ) {
      const c = el( 'button', 'layer-bar-cover' );
      c.type = 'button';
      c.dataset.cover = cover.id;
      c.append( el( 'span', 'layer-mark' ), el( 'span', 'name' ) );
      c.addEventListener( 'click', () => { cover.toggle(); this.sync(); } );
      box.append( c );
    }
    this.sync();
  }
  sync() {
    for ( const cover of this.covers || [] ) {
      const c = this.box.querySelector( `.layer-bar-cover[data-cover="${ cover.id }"]` );
      if ( ! c ) continue;
      const shown = cover.shown(), on = cover.isOn();
      c.hidden = ! shown;
      if ( ! shown ) continue;
      c.classList.toggle( 'on', on );
      c.setAttribute( 'aria-pressed', String( on ) );
      c.querySelector( '.name' ).textContent = cover.name();
      markLayer( c, cover.colour?.() );
      this.box.hidden = false;
    }
    for ( const c of this.box.querySelectorAll( '.layer-bar-chip' ) ) {
      const id = c.dataset.layer, on = this.loaded( id ) && ! this.isOff( id );
      c.classList.toggle( 'on', on );
      c.setAttribute( 'aria-pressed', String( on ) );
      this.mark( c );
      const n = this.layerName( id ), short = this.short?.( id ) || n;
      if ( n ) { c.querySelector( '.name' ).textContent = short; nameLayer( c, n, short ); }
      markLayer( c, this.colour?.( id ) );
    }
    this.onSync?.();
  }
  // layers whose files are on their way (js/next_view.js): their buttons fill up. ids: null, nothing is on its way
  come( ids, share = 0 ) {
    this.way = ids?.length ? { ids, share } : null;
    for ( const c of this.box.querySelectorAll( '.layer-bar-chip' ) ) this.mark( c );
  }
  mark( c ) {
    const on = !! this.way?.ids.includes( c.dataset.layer );
    if ( ! on && ! c.classList.contains( 'coming' ) ) return;
    c.classList.toggle( 'coming', on );
    if ( on ) { c.style.setProperty( '--come', Math.round( this.way.share * 100 ) + '%' ); c.setAttribute( 'aria-busy', 'true' ); }
    else { c.style.removeProperty( '--come' ); c.removeAttribute( 'aria-busy' ); }
  }
}

// The layer buttons of the Parts panel: one per layer of the region, only when it has two or more.
// A button is on (every part of the layer shown), off (all hidden) or "some" (aria-pressed mixed).
export class LayerChips {
  // box: #layer-chips; layers: the region's layer ids; parts(id): the model ids of a layer;
  // isHidden(id): whether a part is hidden; setHidden(ids, hidden); layerName(id)
  constructor( { box, layers, parts, isHidden, setHidden, layerName } ) {
    Object.assign( this, { box, layers: layers || [], parts, isHidden, setHidden, layerName } );
    this.build();
  }

  get shown() { return this.layers.filter( ( id ) => this.parts( id ).length ).length >= 2; }

  build() {
    const box = this.box;
    box.textContent = '';
    box.hidden = ! this.shown;
    if ( box.hidden ) return;
    for ( const id of this.layers ) {
      if ( ! this.parts( id ).length ) continue;
      const c = el( 'button', 'layer-chip' );
      c.type = 'button';
      c.dataset.layer = id;
      c.append( el( 'span', 'layer-dot' ), el( 'span', 'layer-name', this.layerName( id ) || id ) );
      c.addEventListener( 'click', () => this.toggle( id ) );
      box.append( c );
    }
    this.sync();
  }

  stateOf( id ) {
    const ids = this.parts( id );
    const hidden = ids.filter( ( p ) => this.isHidden( p ) ).length;
    return hidden === 0 ? 'on' : hidden === ids.length ? 'off' : 'some';
  }

  // on: hide the whole layer; off or some: show all of it
  toggle( id ) {
    this.setHidden( this.parts( id ), this.stateOf( id ) === 'on' );
    this.sync();
  }

  sync() {
    for ( const c of this.box.querySelectorAll( '.layer-chip' ) ) {
      const s = this.stateOf( c.dataset.layer );
      c.classList.toggle( 'on', s === 'on' );
      c.classList.toggle( 'some', s === 'some' );
      c.setAttribute( 'aria-pressed', s === 'on' ? 'true' : s === 'some' ? 'mixed' : 'false' );
      const name = c.querySelector( '.layer-name' );
      const n = this.layerName( c.dataset.layer );
      if ( n && name.textContent !== n ) name.textContent = n;
    }
  }
}

// The search in what the page has not loaded (person, 2026-12-22): the parts and landmarks of the other regions
// and the parts of the layers that are not in the view. js/find_index.js makes that list and js/search_match.js
// does the matching ("acl", "tmj", names without tone marks); here is only their look: two short lists under
// the tree, "In other layers" (the view's own regions) and "In other regions", each row a name in the page
// language with where it is.
export class OtherRegions {
  // box: #parts-other; none: #parts-none; drawer: #parts-drawer; index: the FindIndex; view: { packs, regions }
  // (what the page has loaded and the regions it shows); regions: the registry's regions; layerName( id ): a
  // layer's name in the page language; needLayers(): a promise, kept when those names are in; onGo( hit ):
  // open the view that shows the hit, with it selected; notShown(): what is loaded but turned off, { rows }
  // (js/find_index.js find): it is not in the parts list, so it is listed here
  constructor( { box, none, drawer, index, view, regions, layerName, needLayers, onGo, notShown, limit = 8 } ) {
    Object.assign( this, { box, none, drawer, index, view, regions, layerName, needLayers, onGo, notShown, limit } );
    this.token = 0;
    this.text = '';
    this.sure = false;
    this.follows = false;
    this.found = { near: [], far: [] };
    this.hits = [];
    this.first = null; // a second box, before the tree (#parts-first, made when first needed): see show()
    this.scrolled = false; // the panel itself was scrolled: a low window, where it is the one scroller (css/app.css)
    drawer?.addEventListener( 'scroll', () => { this.scrolled = true; }, { passive: true } );
  }

  // the tree's filter changed: text as typed; sure: the tree itself shows what fits the text surely (then
  // nothing is guessed here); follows: the tree shows only rows that share a typed short form's first letters
  // ("mcl": mấu chuyển lớn), so the hits here that the short form itself stands for go before the tree
  async update( text, sure = this.sure, follows = this.follows ) {
    const token = ++ this.token;
    this.text = text;
    this.sure = !! sure;
    this.follows = !! follows;
    // (one character says too little to look everywhere, but the parts list itself takes it, "6" for the first molars:
    // so what is in the page and only turned off is found by it too)
    const size = wordsOf( text ).join( '' ).length, here = this.notShown?.();
    if ( ! size || ( size < 2 && ! here ) ) { this.show( { near: [], far: [] } ); return; }
    if ( ! this.index.entries ) await this.index.load();
    if ( token !== this.token ) return;
    const found = this.index.find( text, { ...this.view, ...this.notShown?.() }, { limit: this.limit, sureOnly: this.sure, vi: getLang() !== 'en', hereOnly: size < 2 } );
    // a hit in a layer says which: the layers' names are asked for first
    if ( [ ...found.near, ...found.far ].some( ( h ) => h.layer !== 'bone' || h.here ) ) await this.needLayers?.();
    if ( token !== this.token ) return;
    this.show( found );
  }

  show( found ) {
    this.found = found;
    this.hits = [ ...found.near, ...found.far ];
    this.drawer?.classList.toggle( 'has-other', !! this.hits.length );
    if ( this.scrolled ) { this.scrolled = false; this.drawer.scrollTop = 0; } // (set only then: it lays the whole new list out at once)
    // The lists stand under the tree. But what a typed short form itself stands for goes before the tree when
    // the tree's own rows only share its first letters ("mcl" on the Vietnamese page with the ligaments off:
    // the ligament, then the tree's mấu chuyển lớn, then mào củ lớn of another region). The panel is read in
    // that order too, so those hits get a box of their own before the tree.
    const tree = this.drawer?.querySelector( '#parts-tree' );
    const up = tree && this.follows ? this.hits.filter( ( h ) => h.lead ) : [];
    if ( up.length && ! this.first ) {
      this.first = el( 'div' );
      this.first.id = 'parts-first';
      tree.before( this.first );
    }
    if ( this.first ) this.fill( this.first, up );
    this.fill( this.box, this.hits.filter( ( h ) => ! up.includes( h ) ) );
    if ( this.hits.length && this.none ) this.none.hidden = true;
  }

  // a box with its hits under their headings: other layers of the view's regions, then other regions
  fill( box, hits ) {
    box.textContent = '';
    box.hidden = ! hits.length;
    for ( const [ key, list ] of [ [ 'picker_other_layers', hits.filter( ( h ) => h.near ) ], [ 'picker_other', hits.filter( ( h ) => ! h.near ) ] ] ) {
      if ( ! list.length ) continue;
      const head = el( 'div', 'other-head', t( key ) );
      head.setAttribute( 'role', 'heading' );
      head.setAttribute( 'aria-level', '3' );
      box.append( head );
      for ( const hit of list ) {
        const region = this.regions.find( ( r ) => r.id === hit.region );
        const b = el( 'button', 'other-hit' );
        b.type = 'button';
        b.dataset.id = hit.id;
        b.dataset.region = hit.pack;
        if ( hit.layer !== 'bone' ) b.dataset.layer = hit.layer;
        const n = ( getLang() === 'en' ? hit.en : hit.vi ) || hit.en || hit.vi;
        // where: the region, and the layer when the thing is not of the bones' model ("Chi dưới · dây chằng":
        // one label, so the layer goes on in lower case); in a view of one region a hit of that region says
        // its layer alone (the region is the one on the page). What is loaded but turned off says its layer always,
        // the bones too: it is what is off
        const layer = hit.layer !== 'bone' || hit.here ? this.layerName?.( hit.layer ) || '' : '';
        const here = layer && ( ! hit.region || ( hit.near && this.view.regions.length === 1 ) );
        // (a landmark of what is turned off: the part it is on, "T9 Đốt sống ngực IX", which several share a name on)
        const where = hit.on ? hit.on.charAt( 0 ).toUpperCase() + hit.on.slice( 1 ) : here ? layer : [ nameOf( region?.label ), layer.charAt( 0 ).toLowerCase() + layer.slice( 1 ) ].filter( Boolean ).join( ' · ' );
        b.append( el( 'span', 'other-name', n.charAt( 0 ).toUpperCase() + n.slice( 1 ) ), el( 'span', 'other-where', where ) );
        const c = el( 'span', 'other-go', '›' );
        c.setAttribute( 'aria-hidden', 'true' );
        b.append( c );
        b.addEventListener( 'click', () => this.onGo?.( hit ) );
        box.append( b );
      }
    }
  }
}
