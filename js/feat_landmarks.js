// The landmark feature uses the existing card, parts tree and Display menu.
import { fill, getLang, nameOf, t } from './i18n.js';
import { $, notice } from './ui.js';
import { LandmarkPins } from './pins.js';

const ORIGIN = {
  'circulating-vi': 'origin_vi_students',
  'circulating-en': 'origin_international',
  'textbook-simile': 'origin_textbook',
  'name-meaning': 'origin_name',
  'our-own': 'origin_app',
};

function element( tag, className, text ) {
  const node = document.createElement( tag );
  if ( className ) node.className = className;
  if ( text ) node.textContent = text;
  return node;
}

function action( text, className, run ) {
  const button = element( 'button', className, text );
  button.type = 'button';
  button.addEventListener( 'click', run );
  return button;
}

function badge( key ) {
  return element( 'span', 'section-card-badge', t( key ) );
}

function appendName( node, names, lang = getLang() ) {
  node.append( names[ lang ] || names.en );
  if ( lang === 'vi' && names.vi_draft ) node.append( ' ', badge( 'tag_draft' ) );
}

function kindIcon( kind ) {
  const icon = element( 'span', 'landmark-icon' );
  icon.dataset.kind = kind;
  icon.setAttribute( 'aria-hidden', 'true' );
  return icon;
}

// Read this geometry in parallel with the model. Mount only after the base app
// has loaded, so a failed optional request leaves the regular bones usable.
export async function prepareFeature( section ) {
  const response = await fetch( section.landmarksUrl, { cache: 'no-cache' } );
  if ( ! response.ok ) throw new Error( 'Landmarks HTTP ' + response.status );
  const data = await response.json();
  if ( data.version !== 1 || ! Array.isArray( data.landmarks ) ) throw new Error( 'Invalid landmark data' );
  return async ( app, host ) => {
    const content = await app.contentReady;
    if ( ! content ) return null;
    const feature = new LandmarkFeature( app, host, data, content );
    if ( ! feature.byId.size ) return null;
    app.landmarks = feature;
    feature.mount();
    return feature;
  };
}

class LandmarkFeature {
  constructor( app, host, data, content ) {
    this.app = app;
    this.host = host;
    this.viewer = app.viewer;
    this.card = app.sectionCard;
    this.content = content;
    this.byId = new Map();
    this.byPart = new Map();
    for ( const model of data.landmarks ) {
      const card = content.cards.get( model.id );
      if ( card?.type !== 'landmark' || ! this.viewer.parts.has( model.part ) || this.byId.has( model.id ) ) continue;
      const entry = { ...model, card };
      this.byId.set( model.id, entry );
      if ( ! this.byPart.has( model.part ) ) this.byPart.set( model.part, [] );
      this.byPart.get( model.part ).push( entry );
    }
    this.active = null;
    this.addressed = null;
    this.noticed = false;
    this.provider = ( row ) => this.treeRows( row );
    this.pins = new LandmarkPins( this.viewer, [ ...this.byId.values() ], {
      depthOf: ( id ) => this.byId.get( id )?.card.depth || 'core',
    } );
  }

  mount() {
    const { params, savedSettings } = this.host;
    const css = element( 'link' );
    css.rel = 'stylesheet';
    // the page's ?v= stamp (this module was loaded through the import map with it)
    css.href = new URL( 'css/landmarks.css' + new URL( import.meta.url ).search, document.baseURI ).href;
    css.addEventListener( 'load', () => this.host.layout( false, false ), { once: true } );
    document.head.append( css );

    const row = element( 'div', 'menu-row' );
    this.toggle = action( '', 'menu-toggle', () => this.setGlobal( ! this.app.state.landmarks ) );
    this.toggle.id = 'show-landmarks';
    const label = element( 'span', null, t( 'show_landmarks' ) );
    label.dataset.t = 'show_landmarks';
    const sw = element( 'span', 'switch' );
    sw.setAttribute( 'aria-hidden', 'true' );
    this.toggle.append( label, sw );
    row.append( this.toggle );
    this.app.menu.addRow( row, $( 'ghost-row' ) );

    this.app.state.landmarks = params.get( 'lm' ) === '1'
      || ( params.get( 'lm' ) !== '0' && savedSettings.landmarks === true );
    this.lastDepth = this.depth;
    this.card.onAttachmentSite = ( id ) => this.select( id );
    this.card.addTab( 'landmarks', 'tab_landmarks', ( panel, context ) => this.render( panel, context ) );
    this.panel = this.card.tabs.get( 'landmarks' ).panel;
    this.app.tree.ui.setChildrenProvider( this.provider );
    this.viewer.on( 'select', ( part ) => {
      if ( this.byId.get( this.active )?.part !== part ) this.clearSelection();
      this.sync();
    } );

    const target = params.get( 'select' );
    if ( ! this.select( target, { source: 'url', ms: 0 } ) && params.get( 'tab' ) === 'landmarks' ) {
      this.card.showTab( 'landmarks' );
    }
    this.sync();
  }

  get depth() { return this.app.state.depth === 'all' ? 'all' : 'core'; }

  setDepth( value ) {
    if ( ! [ 'core', 'all' ].includes( value ) || this.depth === value ) return;
    this.host.setSetting( 'depth', value );
    this.sync();
    this.host.refreshCard();
  }

  setGlobal( value ) {
    this.host.setSetting( 'landmarks', !! value );
    this.sync();
  }

  entitled( entry ) {
    return this.depth === 'all' || entry.card.depth === 'core' || this.addressed === entry.id;
  }

  sync() {
    if ( ! this.panel ) return;
    if ( this.lastDepth !== this.depth ) {
      this.lastDepth = this.depth;
      this.addressed = null;
      const entry = this.byId.get( this.active );
      if ( entry && ! this.entitled( entry ) ) {
        this.active = null;
        this.card.refresh();
      }
      this.refreshTree();
      this.markTreeSelection();
    }
    const global = this.app.state.landmarks === true;
    if ( this.toggle.getAttribute( 'aria-pressed' ) !== String( global ) ) {
      this.toggle.setAttribute( 'aria-pressed', String( global ) );
    }
    const box = this.card.card;
    const visible = ! this.panel.hidden && ! box.hidden && box.style.visibility !== 'hidden' &&
      ! box.classList.contains( 'folded' ) && ! box.classList.contains( 'peek' );
    this.pins.setDisplay( {
      global, depth: this.depth, part: visible ? this.viewer.selected : null,
      selected: this.active,
    } );
  }

  pickAt( x, y, partHit ) { return this.pins.pickAt( x, y, partHit ); }

  // Resolve the hit inside the saved tap camera, but change selection and layout
  // only after the viewer restores its current camera.
  tapAction( x, y, partHit ) {
    const id = this.pickAt( x, y, partHit );
    return id ? () => this.select( id, { source: 'pin' } ) : null;
  }

  select( id, { source = 'list', ms = 350 } = {} ) {
    const entry = this.byId.get( id );
    if ( ! entry || ( source !== 'url' && ! this.entitled( entry ) ) ) return false;
    const bone = this.viewer.parts.get( entry.part );
    if ( ! bone?.mesh || bone.missing ) return false;
    if ( bone.hidden ) this.viewer.setPartsHidden( [ entry.part ], false );
    if ( source === 'tree' ) this.host.startFraming?.();

    // Check the current transforms before a newly selected bone starts to
    // spread. Previous spreads and rail placements remain in this test.
    const probing = source !== 'pin' && this.pins.focusPose( id );
    const covered = probing && this.pins.covered( id, probing );
    if ( covered ) this.viewer.isolate( entry.part );

    const previousAddress = this.addressed;
    this.addressed = ( source === 'url' && entry.card.depth !== 'core' ) || previousAddress === id ? id : null;
    this.active = id;
    const needsRefresh = this.viewer.selected === entry.part && this.card.active === 'landmarks';
    this.host.selectPart( entry.part, { transient: source === 'url' } );
    this.card.showTab( 'landmarks' );
    if ( needsRefresh ) this.host.refreshCard();
    this.host.revealCard();
    this.card.body.scrollTop = 0;
    if ( previousAddress !== this.addressed ) this.refreshTree();
    this.app.tree.ui.revealChild( entry.part, id, ! $( 'parts-drawer' ).hidden );
    this.markTreeSelection();

    if ( probing ) {
      const pose = this.pins.focusPose( id );
      if ( pose ) {
        this.viewer.focusId = null;
        const reduced = matchMedia( '(prefers-reduced-motion: reduce)' ).matches;
        this.viewer.flyTo( pose, reduced ? 0 : ms );
      }
    }
    if ( covered && ! this.noticed ) {
      this.noticed = true;
      notice( fill( t( 'landmark_alone' ), { name: nameOf( bone.def ) } ), 12000 );
    }
    this.sync();
    return true;
  }

  clearSelection() {
    if ( ! this.active ) return false;
    this.active = null;
    if ( this.addressed ) {
      this.addressed = null;
      this.refreshTree();
    }
    this.markTreeSelection();
    return true;
  }

  closeLandmark() {
    if ( this.card.active !== 'landmarks' || this.card.group || this.card.card.hidden ) return false;
    return this.beforePartPick();
  }

  beforePartPick() {
    const id = this.active;
    const focus = this.panel.contains( document.activeElement );
    if ( ! this.clearSelection() ) return false;
    this.host.refreshCard();
    this.sync();
    const row = [ ...this.panel.querySelectorAll( '.landmark-list .landmark-row' ) ]
      .find( ( button ) => button.dataset.landmarkId === id );
    if ( focus ) ( row || this.card.tabs.get( 'landmarks' ).tab ).focus( { preventScroll: true } );
    return true;
  }

  refreshTree() { this.app.tree.ui.setFilter( $( 'parts-search' ).value ); }

  markTreeSelection() {
    for ( const button of $( 'parts-tree' ).querySelectorAll( '.landmark-tree-row' ) ) {
      const current = String( button.dataset.landmarkId === this.active );
      if ( button.getAttribute( 'aria-current' ) !== current ) button.setAttribute( 'aria-current', current );
    }
  }

  treeRows( { part, region, home } ) {
    return this.sorted( this.byPart.get( part ) || [] )
      .filter( ( entry ) => home || entry.card.regions.includes( region ) )
      .map( ( entry ) => ( {
        id: entry.id, kind: entry.kind, names: entry.card.names,
        visible: () => this.entitled( entry ),
        aliases: () => this.content.attachmentNames( entry.card, this.depth ),
        pick: () => this.select( entry.id, { source: 'tree' } ),
        render: ( button ) => {
          this.fillRow( button, entry, 'landmark-tree-row' );
          button.setAttribute( 'aria-current', String( this.active === entry.id ) );
        },
      } ) );
  }

  sorted( entries ) {
    return entries.slice().sort( ( a, b ) => Number( a.card.depth !== 'core' ) - Number( b.card.depth !== 'core' ) );
  }

  cardRows( part, card ) {
    if ( ! part ) return [];
    const own = this.byPart.get( part.id ) || [];
    if ( card?.type !== 'group' ) return this.sorted( own );
    // The teaching example for a group has the three named regions of a
    // long bone. Add the picked member's own landmarks without duplicates.
    const example = [ ...this.byPart ].find( ( [ key, entries ] ) => this.card.groups?.get( key ) === card.id &&
      [ 'base', 'body', 'head' ].every( ( end ) => entries.some( ( entry ) => entry.id.endsWith( '.' + end ) ) ) );
    return this.sorted( [ ...new Set( [ ...( example?.[ 1 ] || [] ), ...own ] ) ] );
  }

  fillRow( button, entry, className ) {
    button.classList.add( className );
    button.dataset.landmarkId = entry.id;
    button.dataset.kind = entry.kind;
    button.dataset.depth = entry.card.depth;
    const name = element( 'span' );
    appendName( name, entry.card.names );
    button.replaceChildren( kindIcon( entry.kind ), name );
  }

  render( panel, { part, card } ) {
    const selected = this.byId.get( this.active );
    panel.replaceChildren( this.depthControl() );
    if ( selected && selected.part === part?.id && this.entitled( selected ) ) {
      panel.append( this.landmarkCard( selected ) );
      return;
    }
    const rows = this.cardRows( part, card ).filter( ( entry ) => this.entitled( entry ) );
    const list = element( 'div', 'landmark-list' );
    for ( const entry of rows ) {
      const button = action( '', 'landmark-row', () => this.select( entry.id ) );
      this.fillRow( button, entry, 'landmark-row' );
      list.append( button );
    }
    if ( ! rows.length ) list.append( element( 'p', 'muted', t( 'nothing_found' ) ) );
    panel.append( list );
  }

  depthControl() {
    const control = element( 'div', 'seg landmark-depth' );
    control.id = 'landmark-depth';
    control.setAttribute( 'role', 'group' );
    control.setAttribute( 'aria-label', t( 'depth_label' ) );
    for ( const value of [ 'core', 'all' ] ) {
      const button = action( t( 'depth_' + value ), null, () => {
        if ( this.depth === value ) return;
        this.setDepth( value );
        this.panel.querySelector( `#landmark-depth [data-depth="${ value }"]` )?.focus( { preventScroll: true } );
      } );
      button.dataset.depth = value;
      button.setAttribute( 'aria-pressed', String( value === this.depth ) );
      control.append( button );
    }
    return control;
  }

  landmarkCard( entry ) {
    const card = element( 'article', 'landmark-card' );
    card.dataset.landmarkId = entry.id;
    card.append( action( t( 'back_to_landmarks' ), 'landmark-action landmark-back', () => this.closeLandmark() ) );
    const title = element( 'h3', 'landmark-title' );
    const name = element( 'span' );
    appendName( name, entry.card.names );
    title.append( kindIcon( entry.kind ), name );
    const other = getLang() === 'vi' ? 'en' : 'vi';
    const alt = element( 'p', 'muted landmark-alt' );
    alt.lang = other;
    appendName( alt, entry.card.names, other );
    const metadata = this.metadata( entry );
    card.append( title, alt, metadata );
    for ( const sentence of this.content.sentences( entry.card, this.depth ) ) {
      card.append( element( 'p', 'landmark-description', nameOf( sentence ) ) );
    }
    const facts = this.content.factLines( entry.card, this.depth );
    if ( facts.length ) card.append( this.factList( facts ) );
    const sites = this.content.containedAttachments( entry.card, this.depth );
    if ( sites.length ) card.append( this.attachmentGroups( sites ) );
    this.addTips( card, entry, metadata );
    card.append( action( t( 'show_on_model' ), 'landmark-action landmark-show', () => this.select( entry.id, { source: 'show' } ) ) );
    if ( this.card.tabs.has( 'questions' ) ) {
      card.append( action( t( 'questions_on_this' ), 'landmark-action landmark-questions', () => this.card.showTab( 'questions' ) ) );
    }
    return card;
  }

  factList( facts ) {
    const list = element( 'ul', 'landmark-facts' );
    for ( const fact of facts ) {
      const line = element( 'li', null, nameOf( fact.text ) );
      line.dataset.factId = fact.id;
      line.dataset.factStatus = fact.status;
      if ( fact.kind === 'attachment' ) line.dataset.attachmentRelation = fact.relation;
      line.append( ' ', badge( 'badge_' + fact.status ) );
      list.append( line );
    }
    return list;
  }

  attachmentGroups( sites ) {
    const groups = element( 'section' );
    groups.id = 'landmark-attachments';
    groups.append( element( 'h4', null, t( 'muscle_attachments' ) ) );
    for ( const { card, facts } of sites ) {
      const site = element( 'section', 'landmark-attachment-site' );
      site.dataset.attachmentSite = card.id;
      const label = element( 'h5' );
      appendName( label, card.names );
      site.append( label, this.factList( facts ) );
      groups.append( site );
    }
    return groups;
  }

  metadata( entry ) {
    const list = element( 'dl', 'landmark-meta' );
    const bone = this.viewer.parts.get( entry.part )?.def;
    const regions = this.app.tree.ui.groups;
    const regionNames = entry.card.regions.map( ( id ) => nameOf( regions.get( id )?.names ) || t( 'region_' + id ) );
    list.append( element( 'dt', null, t( 'kind_' + entry.kind ) ), element( 'dd', null, nameOf( bone ) ) );
    if ( regionNames.length ) list.append( element( 'dt', null, t( 'group' ) ), element( 'dd', null, regionNames.join( ' · ' ) ) );
    return list;
  }

  addTips( card, entry, after ) {
    const lang = getLang();
    const { noRule, tips } = this.content.tipLines( entry.card, this.app.state.crude !== false, lang );
    if ( ! noRule && ! tips.length ) return;
    const localOrigin = lang === 'vi' ? 'circulating-vi' : 'circulating-en';
    const cleanTips = tips.filter( ( tip ) => tip.rating === 'clean' );
    const primary = cleanTips.find( ( tip ) => tip.origin?.type === localOrigin )
      || cleanTips.find( ( tip ) => tip.kind === 'analogy' ) || cleanTips[ 0 ];
    const lead = primary && element( 'div', 'landmark-tips landmark-leading-tip' );
    const list = element( 'div', 'landmark-tips' );
    ( lead || list ).append( element( 'h4', null, t( 'tip' ) ) );
    const crude = action( t( 'crude_switch' ), 'section-crude-toggle', () => {
      this.host.setSetting( 'crude', this.app.state.crude === false );
      this.host.refreshCard();
      $( 'landmark-crude' )?.focus( { preventScroll: true } );
    } );
    crude.id = 'landmark-crude';
    crude.setAttribute( 'aria-pressed', String( this.app.state.crude !== false ) );
    list.append( crude );
    if ( noRule ) ( lead || list ).append( element( 'p', 'muted', t( 'no_rule_line' ) ) );
    const byTip = new Map();
    for ( const tip of tips ) {
      const block = element( 'article', 'tip landmark-tip' );
      block.tabIndex = -1;
      block.lang = lang;
      block.dataset.tipId = tip.id;
      block.dataset.tipRating = tip.rating;
      block.append( element( 'p', null, tip.text[ lang ] ) );
      if ( tip.rating !== 'clean' ) block.append( badge( 'tag_' + tip.rating ) );
      if ( ! tip.checked.vi_reader ) block.append( badge( 'tag_draft' ) );
      for ( const line of [ tip.why, tip.caveat ] ) if ( line?.[ lang ] ) block.append( element( 'p', null, line[ lang ] ) );
      if ( ORIGIN[ tip.origin?.type ] ) block.append( element( 'p', 'muted', t( ORIGIN[ tip.origin.type ] ) ) );
      if ( tip.twin ) block.append( action( t( 'clean_twin' ), 'landmark-action', () => {
        const clean = byTip.get( tip.twin );
        clean?.scrollIntoView( { block: 'nearest' } );
        clean?.focus( { preventScroll: true } );
      } ) );
      byTip.set( tip.id, block );
      ( tip === primary ? lead : list ).append( block );
    }
    if ( lead ) after.after( lead );
    card.append( list );
  }
}
