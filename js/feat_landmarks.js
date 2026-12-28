// The landmark feature uses the existing card, parts tree and Display menu.
import { fill, getLang, nameCap, nameOf, t } from './i18n.js';
import { $, cardScroll, notice, scrollCard, softName } from './ui.js';
import { LandmarkPins } from './pins.js';
import { allNow, FRESH } from './turns.js';
import { LandmarkRegions } from './regions.js';
import { LandmarkCurves } from './curves.js';
import { installTwins } from './twins.js';
import { ReviewModel } from './review_model.js';
import { draftBadge, factBadge, tipBox } from './tips_view.js';
import { readJson, besideAll, joinJson, joinSoon } from './joined.js';
import { renderAka, renderLatin } from './content.js';
import { layerOf } from './region_picker.js';
// a tooth, a group of teeth or a tooth's landmark (never called a bone, person 2026-12-17)
const isTooth = ( id ) => /^(tooth_\d|teeth_|tooth\.|teeth\.)/.test( String( id || '' ) );
// a note's own words for the part it is about: a tooth, a bone, or a part (an organ, a muscle, a nerve is no bone)
export const wordsFor = ( key, def ) => key + ( isTooth( def?.id ) ? '_tooth' : def && ( layerOf( def ) !== 'bone' || /^cartilage\./.test( def.id ) ) ? '_part' : '' );

// the families of a tooth's landmarks, in the order of the list (record.group); a tooth shows one family at a time
// (brief 14: the surface anatomy families come after the surfaces; an entry may have no region yet, its card is still listed)
const FAMILIES = [ 'zones', 'surfaces', 'cusps', 'ridges', 'fossae', 'grooves', 'spaces', 'crown_thirds', 'root_thirds', 'points' ];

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

// the Draft mark only with ?dev=1
function appendName( node, names, lang = getLang() ) {
  node.append( ...softName( names[ lang ] || names.en ) );
  const draft = lang === 'vi' && names.vi_draft && draftBadge();
  if ( draft ) node.append( ' ', draft );
}

// the mark before a landmark's name: its kind's shape in the colour of its region on the bone
function kindIcon( kind, colour, extra ) {
  const icon = element( 'span', 'landmark-icon' );
  icon.dataset.kind = kind;
  if ( colour ) { icon.style.color = colour; icon.dataset.swatch = extra ? 'extra' : 'core'; }
  icon.setAttribute( 'aria-hidden', 'true' );
  return icon;
}

// Read this geometry in parallel with the model. Mount only after the base app
// has loaded, so a failed optional request leaves the regular bones usable.
// (brief 64: a list of files, a region made of other regions: their areas together)
async function readRegions( url ) {
  let regions;
  if ( Array.isArray( url ) ) regions = await readJson( url );
  else {
    const response = await fetch( url, { cache: 'no-cache' } );
    if ( ! response.ok ) throw new Error( 'Landmark regions HTTP ' + response.status );
    regions = await response.json();
  }
  if ( regions.version !== 1 || ! regions.marks ) throw new Error( 'Invalid landmark regions' );
  return regions;
}

// options.level: the level the page starts with (a section with one regions file per level
// loads that one first, and the others only when the page changes level)
export async function prepareFeature( section, options = {} ) {
  const joined = Array.isArray( section.landmarksUrl );
  const own = await Promise.all( ( joined ? section.landmarksUrl : [ section.landmarksUrl ] ).map( ( u ) => readJson( u ) ) ).catch( ( e ) => { throw new Error( 'Landmarks: ' + e.message ); } );
  const data = joined ? await joinSoon( own ) : own[ 0 ];
  // a joined view: how many pieces of each card every member's own file has (regionOf): [ { id, cards: Map } ]
  if ( joined ) data.homes = own.map( ( d, i ) => ( { id: section.members[ i ].id, cards: ( d?.landmarks || [] ).reduce( ( m, r ) => m.set( r.card || r.id, ( m.get( r.card || r.id ) || 0 ) + 1 ), new Map() ) } ) );
  if ( data.version !== 1 || ! Array.isArray( data.landmarks ) ) throw new Error( 'Invalid landmark data' );
  // the shaded regions, beside the landmark file: one file for the three levels (the lower limb),
  // or one file per level (regions_files, the skull: only the level in use is downloaded)
  const beside = ( name ) => besideAll( section.landmarksUrl, name );
  // a joined view: each member's own landmark file (undefined: could not be read), read once
  let members = null;
  const memberFiles = () => members ||= Promise.all( ( Array.isArray( section.landmarksUrl ) ? section.landmarksUrl : [] ).map( ( u ) => fetch( u ).then( ( r ) => r.ok ? r.json() : undefined ).catch( () => undefined ) ) );
  const files = data.regions_files;
  if ( files && typeof files === 'object' && Array.isArray( section.landmarksUrl ) ) {
    // (2026-12-18) a joined view where one member keeps one file per level (the skull) and the others one file
    // for all levels (its muscles): each member's own file
    const level = files[ options.level ] ? options.level : files.medium ? 'medium' : Object.keys( files )[ 0 ];
    const own = async ( u, name ) => { const r = await fetch( u.replace( /[^/]+$/, name ), { cache: 'no-cache' } ); return r.ok ? r.json() : null; };
    // (2026-12-18) which members keep one file per level: asked of each member's own landmark file, so the others'
    // missing per-level files are never requested (four failed downloads in the whole-body view)
    const perLevel = ( await memberFiles() ).map( ( d ) => d === undefined || !! d?.regions_files );
    const each = async ( lv ) => joinSoon( await Promise.all( section.landmarksUrl.map( async ( u, i ) => ( perLevel[ i ] && await own( u, files[ lv ] ) ) || own( u, 'landmark_regions.json' ) ) ) );
    data.regions = await each( level );
    if ( ! data.regions ) throw new Error( 'Landmark regions: none' );
    data.regions.loaded = [ level ];
    data.regions.load = async ( other ) => files[ other ] ? ( await each( other ) )?.marks || null : null;
  } else if ( files && typeof files === 'object' ) {
    const level = files[ options.level ] ? options.level : files.medium ? 'medium' : Object.keys( files )[ 0 ];
    data.regions = await readRegions( beside( files[ level ] ) );
    data.regions.loaded = [ level ];
    data.regions.load = async ( other ) => files[ other ] ? ( await readRegions( beside( files[ other ] ) ) ).marks : null;
  } else data.regions = await readRegions( beside( 'landmark_regions.json' ) );
  // brief 56: the patches of the typical areas (a landmark whose place varies), beside the landmark file
  data.regions.patches = null;
  if ( data.landmarks.some( ( model ) => model.typical_area === true ) ) {
    try {
      const url = beside( 'typical_area_patches.json' );
      const response = Array.isArray( url ) ? null : await fetch( url, { cache: 'no-cache' } );
      // (a region with members: each member's file that exists; the pelvis has no typical areas, the leg has)
      const patches = Array.isArray( url )
        ? await ( async () => { const own = await memberFiles(); return joinJson( await Promise.all( url.map( ( u, i ) => ( own[ i ] === undefined || own[ i ]?.landmarks?.some( ( m ) => m.typical_area === true ) ) ? readJson( u ).catch( () => null ) : null ) ) ); } )()
        : response.ok ? await response.json() : null;
      if ( patches?.version === 1 && patches.marks ) data.regions.patches = patches;
    } catch { data.regions.patches = null; }   // without them a typical area keeps its plain region
  }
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

// an item over several bones stands clear when this share of what can be seen of it from there is not covered
const CLEAR = 0.75;

class LandmarkFeature {
  constructor( app, host, data, content ) {
    this.app = app;
    this.host = host;
    this.viewer = app.viewer;
    this.card = app.sectionCard;
    this.content = content;
    this.byId = new Map();
    this.byPart = new Map();
    // one card may lie on several model parts (a skull suture on each bone it joins, a point on
    // the left and the right bone): each part has its own entry (its own id), model.card names
    // the card; without it the entry's id is the card's id (the lower limb)
    this.byCard = new Map();
    for ( const model of data.landmarks ) {
      const card = content.cards.get( model.card || model.id );
      if ( card?.type !== 'landmark' || ! this.viewer.parts.has( model.part ) || this.byId.has( model.id ) ) continue;
      const entry = { ...model, card };
      this.byId.set( model.id, entry );
      if ( ! this.byPart.has( model.part ) ) this.byPart.set( model.part, [] );
      this.byPart.get( model.part ).push( entry );
      if ( ! this.byCard.has( card.id ) ) this.byCard.set( card.id, [] );
      this.byCard.get( card.id ).push( entry );
    }
    this.homes = data.homes || [];
    this.alone = null;          // what was hidden when a covered landmark's bone was shown alone (setAlone)
    this.active = null;
    this.family = null;   // the family of a tooth's landmarks that is shown while no landmark is open (null: the main parts)
    this.addressed = null;
    this.relationPaint = null;
    this.solo = false;          // "Show on model" pressed on a landmark: only it is coloured on the bone
    this.noticed = false;
    this.provider = ( row ) => this.treeRows( row );
    this.pins = new LandmarkPins( this.viewer, [ ...this.byId.values() ] );
    this.regions = new LandmarkRegions( this.viewer, data.regions,
      [ ...this.byId.values() ].map( ( entry ) => ( { id: entry.id, part: entry.part, kind: entry.kind, depth: entry.card.depth, typical: entry.typical_area === true, line: !! entry.curve } ) ),
      { nameOf: ( id ) => { const names = this.byId.get( id ).card.names; return names[ getLang() ] || names.en; },
        noteOf: ( id ) => this.noteOf( this.byId.get( id ) ) } );
    this.pins.regions = this.regions;   // (the way a landmark is looked at depends on what shows of its paint)
    // drawn lines (a smooth tube through the way points of the record, js/curves.js): painted beside the regions
    this.curves = new LandmarkCurves( this.viewer, [ ...this.byId.values() ], ( id ) => this.regions.colourOf( id ) );
    if ( this.curves.size ) {
      const setDisplay = this.regions.setDisplay.bind( this.regions );
      this.regions.setDisplay = ( display ) => { setDisplay( display ); this.curves.setDisplay( display ); };
    }
    // one item across several bones (card.whole: the pelvis's brim, inlet, joints): its pieces on the other bones too
    this.twins = installTwins( this );
    this.flash = false;
  }

  mount() {
    const { params, savedSettings } = this.host;
    const css = element( 'link' );
    css.rel = 'stylesheet';
    // the page's ?v= stamp (this module was loaded through the import map with it)
    css.href = new URL( 'css/landmarks.css' + new URL( import.meta.url ).search, document.baseURI ).href;
    css.addEventListener( 'load', () => { this.host.layout( false, false ); this.app.tree.ui.settle(); }, { once: true } );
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

    // on unless it was turned off (the regions are how a bone's landmarks are read)
    this.app.state.landmarks = params.get( 'lm' ) === '1'
      || ( params.get( 'lm' ) !== '0' && savedSettings.landmarks !== false );
    this.lastDepth = this.depth;
    this.card.onAttachmentSite = ( id ) => this.select( id );
    this.card.addTab( 'landmarks', 'tab_landmarks', ( panel, context ) => this.render( panel, context ) );
    this.panel = this.card.tabs.get( 'landmarks' ).panel;
    this.app.tree.ui.setChildrenProvider( this.provider );
    this.viewer.on( 'select', ( part ) => {
      if ( this.byId.get( this.active )?.part !== part ) this.clearSelection();
      this.family = null;
      this.sync();
    } );

    this.viewer.on( 'motion', () => this.sync() );
    // (a layer turned on while an item over several bones is open: see-through as well where it covers the item from here)
    this.viewer.on( 'layers', () => {
      const v = this.viewer, to = v.tween?.b || { radius: v.camera.position.distanceTo( v.controls.target ), target: v.controls.target };
      if ( this.through && this.through === this.active ) this.uncover( this.byId.get( this.active ), { ...v._direction(), radius: to.radius, target: to.target.clone() }, v._aside );
    } );

    // select= names an entry, or a card (a part found from another region: index.json holds card ids; side=l: its
    // entry on the bone of the left side, where the model has one)
    const asked = params.get( 'select' ), cards = this.byCard.get( asked ) || [];
    const left = params.get( 'side' ) === 'l' ? cards.find( ( entry ) => entry.part.endsWith( '_l' ) ) : null;
    const target = left?.id || ( this.byId.has( asked ) ? asked : cards[ 0 ]?.id || asked );
    if ( ! this.select( target, { source: 'url', ms: 0 } ) && params.get( 'tab' ) === 'landmarks' ) {
      this.card.showTab( 'landmarks' );
    }
    this.sync();
  }

  get depth() { return this.app.state.depth === 'all' ? 'all' : 'core'; }

  // the entry of a card on one part (null when the card does not lie on it)
  entryFor( cardId, part ) {
    return ( this.byCard.get( cardId ) || [] ).find( ( entry ) => entry.part === part ) || null;
  }

  // the region id of a place on a part: the place itself when it is an entry, else the entry of
  // its card on that part
  regionFor( id, part ) {
    if ( this.regions.byId.has( id ) ) return id;
    const entry = this.entryFor( id, part );
    return entry && this.regions.byId.has( entry.id ) ? entry.id : null;
  }

  // soon: her finger on the switch: the card's rows come first, then the colours on the model, then the parts list, each in
  // a turn of its own after the picture
  setDepth( value, soon = false ) {
    if ( ! [ 'core', 'all' ].includes( value ) || this.depth === value ) return;
    this.flash = value === 'all';   // the rows this adds flash once
    this.host.setSetting( 'depth', value );
    if ( soon ) this.viewer._afterDrawn( () => this.sync( true ) ); else this.sync();
    this.later = soon; // (the card's own layout asks for the colours as well)
    try { this.host.refreshCard( soon ); } finally { this.later = false; }
  }

  setGlobal( value ) {
    this.host.setSetting( 'landmarks', !! value );
    this.sync();
  }

  entitled( entry ) {
    return this.depth === 'all' || entry.card.depth === 'core' || this.addressed === entry.id;
  }

  sync( soon = false ) {
    if ( ! this.panel || this.later ) return;
    if ( this.lastDepth !== this.depth ) {
      this.lastDepth = this.depth;
      this.addressed = null;
      const entry = this.byId.get( this.active );
      if ( entry && ! this.entitled( entry ) ) {
        this.active = null;
        this.card.refresh();
      }
      const list = () => { this.refreshTree(); this.markTreeSelection(); };
      if ( soon ) this.viewer._afterDrawn( list ); else list();
    }
    const global = this.app.state.landmarks === true;
    for ( const toggle of [ this.toggle, $( 'landmark-onmodel' ) ] ) {
      if ( toggle && toggle.getAttribute( 'aria-pressed' ) !== String( global ) ) toggle.setAttribute( 'aria-pressed', String( global ) );
    }
    // The selected bone wears the regions of every landmark the depth allows while "Show on model"
    // is on (the Landmarks tab's switch, the same setting as Display: Show landmarks); off, none,
    // whatever tab is open. A landmark's own "Show on model" button leaves only it coloured.
    const part = this.viewer.selected;
    // while the Relations tab is shown it says what is painted: the attachment sites by kind,
    // or the one place of its open row (app.relations sets relationPaint and calls sync)
    const paint = this.relationPaint;
    // (coordinator, 2026-12-22) the painted landmarks hid the red of the muscle that plays: they step back while it is red
    // (js/motion_ui.js tells) and are back after. The switch stays as it is; a landmark that is open, the Landmarks tab and
    // the places the Relations tab paints keep their colours
    const quiet = !! this.viewer.motionShown && ! this.active && ! paint && this.card.active !== 'landmarks';
    this.regions.setQuiet( quiet );
    this.curves.setQuiet( quiet );
    // (free: the review's "tap it" candidates, painted on a bone that is not selected, without names)
    if ( paint && ( paint.part === part || paint.free ) ) {
      this.regions.setDisplay( { part: paint.part, ids: paint.ids, selected: paint.selected, lang: getLang(), colours: paint.colours, names: paint.names !== false } );
      return;
    }
    const own = part && this.byPart.get( part ) || [];
    const solo = this.solo && own.some( ( entry ) => entry.id === this.active );
    let ids = solo ? [ this.active ] : global ? own.filter( ( entry ) => this.entitled( entry ) ).map( ( entry ) => entry.id ) : [];
    // a tooth shows ONE family of its landmarks (records with a group): the open landmark's, else the one chosen in the list, else the main parts
    const family = this.toothFamily( part );
    if ( family ) ids = ids.filter( ( id ) => this.byId.get( id ).group === family );
    this.regions.setDisplay( { part: ids.length ? part : null, ids, selected: this.active, lang: getLang() } );
  }

  toothFamily( part ) {
    if ( ! ( this.byPart.get( part ) || [] ).some( ( entry ) => entry.group ) ) return null;
    const open = this.byId.get( this.active );
    return open && open.part === part && open.group ? open.group : this.family || FAMILIES[ 0 ];
  }

  // a heading of the list was tapped: show that family and no single landmark
  showFamily( group ) {
    this.clearSelection();
    this.family = group;
    this.sync();
    this.host.refreshCard();
  }

  // the landmark under a client point: a name first, then the region painted there
  pickAt( x, y, partHit ) {
    const label = this.regions.labelAt( x, y );
    if ( label ) return label;
    const line = this.curves.size ? this.curves.hit( x, y ) : null;
    if ( line ) return line;
    return partHit && partHit === this.regions.overlay?.part ? this.regions.regionAt( x, y ) : null;
  }

  // Resolve the hit inside the saved tap camera, but change selection and layout
  // only after the viewer restores its current camera.
  tapAction( x, y, partHit ) {
    // the one socket for the review (pass 4): while a "tap it" question waits, a tap on the
    // model is its answer, never a selection
    if ( this.tapClaim ) return this.tapClaim( x, y, partHit );
    const id = this.pickAt( x, y, partHit );
    return id ? () => this.select( id, { source: 'pin' } ) : null;
  }

  // a tap beside the bone may still be on a name
  tapEmpty( x, y ) {
    if ( this.tapClaim ) return null;
    const id = this.regions.labelAt( x, y );
    return id ? () => this.select( id, { source: 'pin' } ) : null;
  }

  // soon: a row under her finger, of the part that is picked: its colour and its card come first; whether a neighbour covers
  // it and from where it shows is worked out after that picture, a little at a time (lookSoon)
  select( id, { source = 'list', ms = 350, soon = false } = {} ) {
    const entry = this.byId.get( id );
    if ( ! entry || ( source !== 'url' && ! this.entitled( entry ) ) ) return false;
    const bone = this.viewer.parts.get( entry.part );
    if ( ! bone?.mesh || bone.missing ) return false;
    soon = soon && this.viewer.selected === entry.part;
    if ( source !== 'pin' ) this.release();
    if ( entry.card.whole === true && source !== 'pin' ) this.gather( entry );
    if ( bone.hidden && bone.def.sac ) this.viewer.bringBack( entry.part ); // (a sac that is away: it goes again with the pick)
    else if ( bone.hidden ) this.viewer.setPartsHidden( [ entry.part ], false );
    if ( source === 'tree' ) this.host.startFraming?.();

    // Check the current transforms before a newly selected bone starts to
    // spread. Previous spreads and rail placements remain in this test.
    // a pelvis-wide item (card.whole: the inlet, the outlet, a joint between two bones) is shown on the whole
    // model: nothing spreads, no bone is left alone, and the view frames every bone from the item's side
    const whole = entry.card.whole === true;
    // (asked: the side that shows it, also when it is small or lies on edge from its own side)
    const probing = source !== 'pin' && ( soon || this.pins.focusPose( id, { asked: ! whole } ) );
    const room = probing && ! soon ? this.roomFor( entry, probing ) : null;
    if ( room ) this.makeRoom( entry, room );
    if ( probing ) this.viewer.placed = null;

    // where the tab's list stands, for the way back to it (opened from another landmark of it: as it was)
    if ( this.viewer.selected !== entry.part || this.card.active !== 'landmarks' ) this.listAt = null;
    else if ( ! this.active ) this.listAt = cardScroll();
    const previousAddress = this.addressed;
    this.addressed = ( source === 'url' && entry.card.depth !== 'core' ) || previousAddress === id ? id : null;
    // (another landmark than the one that was shown alone: its own "Show on model" is not pressed yet)
    if ( source !== 'show' && this.active !== id ) this.solo = false;
    this.active = id;
    const needsRefresh = this.viewer.selected === entry.part && this.card.active === 'landmarks';
    const spread = this.viewer.spreadOnSelect;
    if ( whole ) this.viewer.spreadOnSelect = false;
    try { this.host.selectPart( entry.part, { transient: source === 'url' } ); } finally { this.viewer.spreadOnSelect = spread; }
    // (and the view stays on the whole pelvis: the selected bone does not become the pivot)
    if ( whole ) this.viewer._pivotHold = entry.part;
    this.card.showTab( 'landmarks' );
    if ( needsRefresh ) this.host.refreshCard( soon );
    this.host.revealCard();
    // (the Landmarks section, with the chosen landmark's card at its top, comes into view)
    this.card.scrollToTab( 'landmarks' );
    if ( previousAddress !== this.addressed ) this.refreshTree();
    this.app.tree.ui.revealChild( entry.part, id, ! $( 'parts-drawer' ).hidden );
    this.markTreeSelection();

    if ( soon ) this.viewer.lookSoon( this.lookSteps( entry, ms ) );
    else if ( probing ) this.look( id, ms );
    if ( room?.left ) this.sayAlone( bone, room.left );
    this.sync();
    return true;
  }
  * lookSteps( entry, ms ) {
    const whole = entry.card.whole === true, pose = yield* this.pins.focusSteps( entry.id, { asked: ! whole } );
    yield;
    if ( ! pose || this.active !== entry.id ) return;
    const room = this.roomFor( entry, pose );
    if ( room ) {
      yield FRESH;
      this.viewer.keepLooking( () => this.makeRoom( entry, room ) );
      if ( room.left ) this.sayAlone( this.viewer.parts.get( entry.part ), room.left );
    }
    yield FRESH;
    yield* this.lookAt( entry.id, ms );
  }
  // What steps aside for a landmark seen from this pose. left: what stays when neighbours cover it, its part alone (an
  // organ's landmark keeps the rest of its organ round it: the whole heart, without what lies over it); through: what goes
  // see-through for it (throughFor). null: nothing has to
  roomFor( entry, pose ) {
    const def = this.viewer.parts.get( entry.part ).def, whole = entry.card.whole === true;
    const left = def.material === 'organ' ? this.organOf( entry, pose ) : ! whole && this.coveredAt( entry, pose ) ? { ids: [ entry.part ], names: def } : null;
    const through = whole ? [] : this.throughFor( entry, pose );
    return left || through.length ? { left, through } : null;
  }
  makeRoom( entry, { left, through } ) {
    if ( left ) this.setAlone( entry.part, left.ids.concat( through ) );
    if ( through.length ) this.viewer.setAside( new Set( through ) );
  }
  sayAlone( bone, left ) {
    if ( this.noticed ) return;
    this.noticed = true;
    notice( () => left.ids.length > 1 ? fill( t( 'landmark_organ' ), { name: nameOf( left.names ).toLocaleLowerCase( getLang() ) } )
      : fill( t( wordsFor( 'landmark_alone', bone.def ) ), { name: nameOf( bone.def ) } ), 12000 );
  }

  // The parts drawn of a part's own layer, itself too. A body system's layer holds two sorts, the organs and the vessels
  // that run over them (the heart and its coronary arteries): own, those of the part's sort, and other, the rest.
  sortsOf( part ) {
    const v = this.viewer, kind = v._spreadKind( part ), organ = ( p ) => p.def.material === 'organ', own = [], other = [];
    for ( const [ id, p ] of v.parts ) if ( p.mesh && ! p.hidden && v._spreadKind( id ) === kind ) ( organ( p ) === organ( v.parts.get( part ) ) ? own : other ).push( id );
    return { own, other };
  }

  // Of the other sort in its layer (see sortsOf), what goes see-through for a landmark, as a layer beside the picked one
  // does: all of it, where it lies over more than a fifth of the paint (the vessels in the heart's grooves; the wall over
  // an artery's branches in the septum).
  throughFor( entry, pose ) {
    const { other } = this.sortsOf( entry.part );
    if ( ! other.length ) return other;
    const x = this.pins.shown( entry.id, pose, other.map( ( id ) => this.viewer.parts.get( id ).mesh ) );
    return ( x && x.all !== null ? x.all < 0.8 * x.own || ! x.own : this.pins.covered( entry.id, pose ) ) ? other : [];
  }

  // What stays when other organs lie over a landmark, seen from this pose: all of them, or the largest of the part's
  // groups in the list (the heart; one lung) that leaves four fifths of its paint in sight, or else three fifths, or the
  // part alone (the face a lobe turns to the next one). { ids, names }; null: all of them. What is no organ does not
  // count (throughFor, uncover).
  organOf( entry, pose ) {
    const v = this.viewer, drawn = this.sortsOf( entry.part ).own;
    const inSight = ( ids ) => { const x = this.pins.shown( entry.id, pose, ids.map( ( id ) => v.parts.get( id ).mesh ) ); return x && x.all !== null ? ( x.own ? x.all / x.own : 1 ) : null; };
    const all = { ids: drawn, seen: inSight( drawn ) };
    if ( all.seen === null ) return this.pins.covered( entry.id, pose ) ? { ids: [ entry.part ], names: v.parts.get( entry.part ).def } : null;
    if ( all.seen >= 0.8 ) return null;
    const groups = [ ...this.app.tree.ui.groups.values() ].filter( ( g ) => g.names && g.parts.includes( entry.part ) )
      .map( ( g ) => ( { names: g.names, ids: g.parts.filter( ( id ) => drawn.includes( id ) ) } ) )
      .filter( ( g ) => g.ids.length > 1 && g.ids.length < drawn.length ).sort( ( a, b ) => b.ids.length - a.ids.length );
    for ( const g of groups ) if ( ( g.seen = inSight( g.ids ) ) >= 0.8 ) return g;
    if ( all.seen >= 0.6 ) return null;
    return groups.find( ( g ) => g.seen >= 0.6 ) || { ids: [ entry.part ], names: v.parts.get( entry.part ).def };
  }

  // The camera goes to a landmark: to a single one as the review does (its bone framed, from the side that shows it; come
  // closer to when it is too small to make out from there; clear of the bars), to an item over several bones as wholePose
  // says, with what covers it see-through. It stays there (viewer.placed) until she moves it.
  // whole: false for the piece of such an item on this one bone (a row of the Relations tab: the bone stays as it is)
  look( ...a ) { return allNow( this.lookAt( ...a ) ); }
  * lookAt( id, ms = 350, whole = this.byId.get( id )?.card.whole === true ) {
    const entry = this.byId.get( id ), viewer = this.viewer, pose = whole && this.wholePose( id );
    if ( ! entry || whole && ! pose ) return false;
    if ( matchMedia( '(prefers-reduced-motion: reduce)' ).matches ) ms = 0;
    if ( whole ) { yield; yield* this.uncoverSteps( entry, pose ); }
    viewer.focusId = null;
    viewer.framed = false;
    if ( whole ) viewer.flyTo( pose, ms );
    else ( this.seer ||= new ReviewModel( this.app, this.host ) ).showLandmark( entry, { ms, both: true, way: viewer.wayLeft( entry.part ) } );
    const placed = viewer.placed = { part: entry.part, whole, at: this.restOf( entry ), again: ( ms2 ) => this.lookAgain( id, placed, ms2 ),
      follow: ( ms2, bars = false ) => ( whole ? false : this.lookAgain( id, placed, ms2, bars ) ) }, level = viewer.level;
    // (the paint of this level of detail is not read yet, and how much of the place shows is measured on it: once more then)
    if ( this.regions.load && ! this.regions.loaded.has( level ) ) this.regions.loadLevel( level ).then( () => { if ( viewer.placed === placed && viewer.level === level ) this.look( id, ms, whole ); }, () => {} );
    return true;
  }

  // where a landmark's point stands once its bone has come to rest (it stood apart for the part picked before and goes back
  // to its place, or a tooth comes out of its socket), world space
  restOf( entry ) { return this.pins.worldPoint( entry.id )?.clone().add( this.viewer.wayLeft( entry.part ) ) || null; }

  // The free area has changed (the card grew, the iPad turned) or the spread has moved the bone: from the side it is seen
  // from, an item over several bones is framed again; a single landmark's camera goes along with its bone, and moves it out
  // from under the bars (bars: false: not that). True when the camera moves; null: the landmark is not open any more.
  lookAgain( id, placed, ms, bars = true ) {
    const viewer = this.viewer, entry = this.byId.get( id ), side = viewer._direction();
    if ( viewer.placed !== placed || this.active !== id && this.relationPaint?.selected !== id ) return null;
    let pose;
    if ( placed.whole ) pose = this.wholePose( id, side );
    else {
      const to = viewer.tween?.b || { radius: viewer.camera.position.distanceTo( viewer.controls.target ), target: viewer.controls.target };
      const at = this.restOf( entry ), way = viewer.wayLeft( entry.part ), went = !! at && !! placed.at && at.distanceTo( placed.at ) > 0.001;
      pose = { ...side, radius: to.radius, target: to.target.clone() };
      if ( went ) { pose.target.add( at ).sub( placed.at ); placed.at = at; }
      // (measured where the bone is drawn now)
      pose.target.sub( way );
      const ball = bars && this.pins.shown( id, pose, null, true )?.ball, moved = !! ball && this.seer.clearOfBars( pose, ball );
      if ( ! went && ! moved ) return false;
      pose.target.add( way );
      viewer._pivotHold = entry.part;
    }
    if ( pose ) viewer.flyTo( { ...pose, placed }, ms );
    return !! pose;
  }

  // Neighbours cover a landmark: its point, or (where no spread is about to clear it) nearly all of its paint (a tooth's
  // root in the jaw: its point stands just clear of the bone). Neighbours are the parts of its own layer, and of its own
  // sort (sortsOf): the other layers fade as soon as its part is selected.
  coveredAt( entry, pose ) {
    const viewer = this.viewer, apart = viewer.apart;
    const beside = this.sortsOf( entry.part ).own.map( ( id ) => viewer.parts.get( id ).mesh ).filter( ( m ) => m.visible && m !== viewer.parts.get( entry.part ).mesh );
    if ( this.pins.covered( entry.id, pose, beside ) ) return true;
    // (selecting the part spreads the others around it; one that is selected with no spread standing or coming stays so)
    const coming = viewer.spreadOnSelect && ! ( apart.on && apart.id === entry.part ) && ( viewer.selected !== entry.part || apart.on || viewer.apartPending );
    if ( coming ) return false;
    const x = this.pins.shown( entry.id, pose, beside );
    return !! x && x.all !== null && x.all < x.own / 4;
  }

  // A landmark that a neighbour covers gets its bone alone, as "Only this" does. What that hid comes back with release().
  // (ids: the parts that stay with it, a landmark's organ)
  setAlone( part, ids ) {
    const viewer = this.viewer, was = viewer.shownNow();
    viewer.isolate( part, ids );
    this.alone = { was, by: viewer.isolated, shown: viewer.shownNow().ids, ids };
  }

  // Everything comes back that stepped aside for the open landmark: the bones hidden while its own was shown alone (not
  // when she has shown, hidden or kept parts herself since) and the parts that went see-through. True: bones came back.
  release() {
    const viewer = this.viewer, alone = this.alone;
    viewer.setAside( null );
    this.alone = this.through = null;
    if ( ! alone || ! viewer.keeping || viewer.isolated !== alone.by ) return false;
    const now = viewer.shownNow().ids;
    if ( now.length !== alone.shown.length || now.some( ( id, i ) => id !== alone.shown[ i ] ) ) return false;
    viewer.showAgain( alone.was );
    return true;
  }

  // The review opens with a landmark open: all that stepped aside comes back for its questions. When it closes, and the
  // landmark is open again, it steps aside again (the camera is the review's to put back, and placed with it).
  stand() {
    const { solo, through } = this, { placed, _aside: aside } = this.viewer, ids = this.alone?.ids;
    return { solo, through, placed, at: placed?.at?.clone(), aside, ids, alone: this.release() };
  }
  standAgain( { solo, through, aside, ids, alone } ) {
    if ( alone ) this.setAlone( this.byId.get( this.active ).part, ids );
    this.viewer.setAside( aside );
    this.through = through;
    this.solo = solo;
    this.host.refreshCard();
    this.sync();
  }

  // An item over several bones is shown on them as they lie in the body: a bone of it that is hidden is shown, and a
  // spread is put back together (it pulled the item's pieces apart, and the camera then went after the selected bone).
  gather( entry ) {
    const viewer = this.viewer;
    viewer.setPartsHidden( ( this.byCard.get( entry.card.id ) || [] ).map( ( e ) => e.part ), false );
    viewer.cancelApartSoon();
    if ( viewer.apart.on ) viewer.setApart( false, 0 );
  }

  // In a view of several regions: the one an item over several bones belongs to, as its own landmark file has it (of two
  // that have it, the one with more of its pieces, then the smaller one: the sacroiliac joint is the pelvis's).
  // { id, parts: Set }, or null
  regionOf( cardId ) {
    const members = this.viewer.manifest?.members || [];
    const has = this.homes.filter( ( h ) => h.cards.has( cardId ) ).map( ( h ) => ( { id: h.id, n: h.cards.get( cardId ), parts: members.find( ( m ) => m.id === h.id )?.parts || [] } ) ).filter( ( h ) => h.parts.length );
    const best = has.sort( ( a, b ) => b.n - a.n || a.parts.length - b.parts.length )[ 0 ];
    return best ? { id: best.id, parts: new Set( [ ...best.parts, ...( this.byCard.get( cardId ) || [] ).map( ( e ) => e.part ) ] ) } : null;
  }

  // What covers a good part of an item over several bones goes see-through while it is open: the other layers (nothing spreads
  // for such an item, so they do not step back by themselves; the vessels on an organ of the same layer count with them), and
  // the bones of the other regions (the arm and the ribs lie over the thoracic spine). Nothing is hidden: only the toggles do
  // that. also: ids that are see-through already
  uncover( ...a ) { allNow( this.uncoverSteps( ...a ) ); }
  * uncoverSteps( entry, pose, also = null ) {
    const viewer = this.viewer, kin = new Set( this.sortsOf( entry.part ).own ), region = this.regionOf( entry.card.id );
    const shown = [ ...viewer.parts ].filter( ( [ , p ] ) => p.mesh?.visible ).map( ( [ id ] ) => id );
    const layers = shown.filter( ( id ) => ! kin.has( id ) );
    const beside = region ? shown.filter( ( id ) => kin.has( id ) && ! region.parts.has( id ) ) : [];
    const ids = ( this.byCard.get( entry.card.id ) || [] ).map( ( e ) => e.id );
    const cover = ( parts ) => { const x = this.pins.shareShown( ids, pose, parts.map( ( id ) => viewer.parts.get( id ).mesh ) ); return x !== null && x < CLEAR; };
    const away = [];
    for ( const parts of [ layers, beside ] ) { if ( cover( parts ) ) away.push( parts ); yield; }
    if ( ! away.length && layers.length && beside.length && cover( layers.concat( beside ) ) ) away.push( layers, beside );
    this.through = entry.id;
    viewer.setAside( new Set( [ ...also || [], ...away.flat() ] ) );
  }

  // the view of a pelvis-wide item: from the side its spot faces, every shown bone in the frame (of its own region, where
  // the view has several). side: from there instead
  wholePose( id, side = null ) {
    const found = this.pins.focusPose( id );
    const viewer = this.viewer;
    if ( ! found ) return null;
    // (the card can name the side it is seen from best: the inlet from above, the outlet from below)
    // (given for the right side: a left record sees it mirrored)
    const entry = this.byId.get( id ), view = entry?.card.view;
    const left = /_l$/.test( entry?.part || '' ) && view?.[ 0 ] !== 0 && Math.abs( view?.[ 0 ] ) < 3;
    const pose = side ? { ...found, ...side } : Array.isArray( view ) && view.length === 2 ? { ...found, theta: left ? - view[ 0 ] : view[ 0 ], phi: view[ 1 ] } : found;
    // (a joint or a space, card.frame "own": only the bones it lies on are framed, not the whole region)
    // (a joint or a space, card.frame "own": only its bones near its pieces are framed, not the whole region
    // nor the whole of a long bone: the elbow, not the arm)
    const own = entry?.card.frame === 'own' ? ( this.byCard.get( entry.card.id ) || [] ).filter( ( e ) => viewer.parts.get( e.part )?.mesh && ! viewer.parts.get( e.part ).hidden ) : null;
    const near = ( e ) => {
      const pts = viewer._partPoints( e.part ), out = [];
      if ( ! pts || ! e.p ) return pts;
      for ( let i = 0; i < pts.length; i += 3 ) {
        const dx = pts[ i ] - e.p[ 0 ], dy = pts[ i + 1 ] - e.p[ 1 ], dz = pts[ i + 2 ] - e.p[ 2 ];
        if ( dx * dx + dy * dy + dz * dz < 0.0025 ) out.push( pts[ i ], pts[ i + 1 ], pts[ i + 2 ] );
      }
      // (all of its paint too: the sacrum has a sacroiliac surface on each side)
      for ( const q of this.regions.paintOf( e.id )?.points || [] ) out.push( q.at.x, q.at.y, q.at.z );
      return out.length ? new Float32Array( out ) : null;
    };
    const region = own?.length ? null : this.regionOf( entry.card.id );
    const chunks = own?.length ? own.map( near ).filter( Boolean )
      : [ ...viewer.parts.keys() ].filter( ( p ) => ! viewer.parts.get( p ).hidden && ( ! region || region.parts.has( p ) ) ).map( ( p ) => viewer._partPoints( p ) ).filter( Boolean );
    const points = new Float32Array( chunks.reduce( ( n, c ) => n + c.length, 0 ) );
    let at = 0;
    for ( const c of chunks ) { points.set( c, at ); at += c.length; }
    const fit = chunks.length && viewer.fitOutline( pose.theta, pose.phi, viewer.section.homeFill, points );
    if ( ! fit ) return pose;
    const radius = Math.min( Math.max( fit.radius, viewer.controls.minDistance ), viewer.controls.maxDistance );
    const out = { theta: pose.theta, phi: pose.phi, radius, target: fit.target };
    // (one end of the region: not under the bars there, nor out of the picture where the camera cannot go far enough back)
    const ball = this.pins.ballAround( ( this.byCard.get( entry.card.id ) || [] ).map( ( e ) => e.id ) );
    if ( ball ) ( this.seer ||= new ReviewModel( this.app, this.host ) ).clearOfBars( out, ball );
    return out;
  }

  // a landmark's "Show on model": turn to it and leave only it coloured on the bone (shown even
  // with the colours switched off); pressed again, the bone's other landmarks come back, and the parts that stepped aside
  showOnModel( id, soon = false ) {
    if ( this.solo && this.active === id ) {
      this.solo = false;
      this.release();
      this.host.refreshCard();
      this.sync();
    } else {
      this.solo = true;
      if ( ! this.select( id, { source: 'show', soon } ) ) this.solo = false;
    }
    this.panel.querySelector( '.landmark-show' )?.focus( { preventScroll: true } );
  }

  clearSelection() {
    if ( ! this.active ) return false;
    this.active = null;
    this.solo = false;
    this.viewer.placed = null;
    this.release();
    if ( this.addressed ) {
      this.addressed = null;
      this.refreshTree();
    }
    this.markTreeSelection();
    return true;
  }

  closeLandmark() {
    if ( this.card.active !== 'landmarks' || this.card.group || this.card.card.hidden || ! this.beforePartPick() ) return false;
    // back to the same place of the list; opened from the model or from a search, to the start of the list
    if ( this.listAt ) { this.card.endTail(); scrollCard( this.listAt ); } else this.card.scrollToTab( 'landmarks' );
    return true;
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

  // the rows under a bone in the Parts panel (a part has one row there, so all its landmarks)
  treeRows( { part } ) {
    return this.sorted( this.byPart.get( part ) || [] )
      .map( ( entry ) => ( {
        id: entry.id, kind: entry.kind, names: entry.card.names,
        // an item over several bones (a curve, the canal, a joint): the search lists it once (js/tree.js)
        whole: entry.card.whole === true ? entry.card.id : null,
        visible: () => this.entitled( entry ),
        aliases: () => this.content.attachmentNames( entry.card, this.depth ),
        pick: ( e ) => this.select( entry.id, { source: 'tree', soon: e?.isTrusted } ),
        render: ( button ) => {
          this.fillRow( button, entry, 'landmark-tree-row' );
          // the panel's one row form: the name, in the page language only
          const names = button.lastElementChild, name = element( 'span', 'nm' );
          name.append( ...names.childNodes );
          names.className = 'names';
          names.append( name );
          button.setAttribute( 'aria-current', String( this.active === entry.id ) );
        },
      } ) );
  }

  sorted( entries ) {
    return entries.slice().sort( ( a, b ) => Number( a.card.depth !== 'core' ) - Number( b.card.depth !== 'core' ) );
  }

  // every bone lists its own landmarks and no other bone's
  cardRows( part ) {
    return part ? this.sorted( this.byPart.get( part.id ) || [] ) : [];
  }

  fillRow( button, entry, className ) {
    button.classList.add( className );
    button.dataset.landmarkId = entry.id;
    button.dataset.kind = entry.kind;
    button.dataset.depth = entry.card.depth;
    const name = element( 'span' );
    appendName( name, entry.card.names );
    button.replaceChildren( kindIcon( entry.kind, this.regions.colourOf( entry.id ), entry.card.depth !== 'core' ), name );
  }

  render( panel, { part } ) {
    const selected = this.byId.get( this.active );
    const own = this.cardRows( part );
    const core = own.filter( ( entry ) => entry.card.depth === 'core' ).length;
    // One landmark's card: a single row stands above it, the way back to the list and how much the card says, so
    // that its text is in view at once. (The switch for every landmark's colour is the list's: the card has its own
    // "Show on model".)
    const open = selected && selected.part === part?.id && this.entitled( selected );
    // the Core | All switch is only there when the bone has extra landmarks; with none, Core is All
    const tools = element( 'div', 'landmark-tools' );
    if ( open ) tools.append( action( t( 'back_to_landmarks' ), 'landmark-action landmark-back', () => this.closeLandmark() ) );
    if ( core < own.length ) tools.append( this.depthControl( open ? null : { core, all: own.length } ) );
    if ( ! open ) tools.append( this.onModelSwitch() );
    panel.replaceChildren( tools );
    if ( open ) { panel.append( this.landmarkCard( selected ) ); return; }
    const flash = this.flash && this.depth === 'all';
    this.flash = false;
    const rows = own.filter( ( entry ) => this.entitled( entry ) );
    const list = element( 'div', 'landmark-list' );
    const grouped = rows.some( ( entry ) => entry.group );   // a tooth: five small headings, each a family
    const shown = grouped ? this.toothFamily( part?.id ) : null;
    const ordered = grouped ? FAMILIES.flatMap( ( g ) => rows.filter( ( entry ) => entry.group === g ) ) : rows;
    let heading = null;
    for ( const entry of ordered ) {
      if ( grouped && entry.group !== heading ) {
        heading = entry.group;
        const head = action( t( 'lmgroup_' + heading ), 'landmark-group', ( ( g ) => () => this.showFamily( g ) )( heading ) );
        head.dataset.group = heading;
        head.setAttribute( 'aria-pressed', String( heading === shown ) );
        list.append( head );
      }
      const button = action( '', 'landmark-row', ( e ) => this.select( entry.id, { soon: e.isTrusted } ) );
      this.fillRow( button, entry, 'landmark-row' );
      if ( flash && entry.card.depth !== 'core' ) button.classList.add( 'lm-new' );
      list.append( button );
    }
    // say why a list is short or empty, instead of "nothing found"
    const line0 = ! own.length ? 'landmark_none' : ! rows.length ? 'landmark_none_core' : null;
    // (2026-12-22: a muscle, ligament, nerve or cartilage is not "this bone": only a part of the bone layer is told so)
    const line = line0 && wordsFor( line0, this.viewer.parts.get( this.viewer.selected )?.def );
    if ( line ) {
      const note = element( 'p', 'muted landmark-note', t( line ) );
      note.dataset.note = line;
      list.append( note );
    }
    panel.append( list );
  }

  // the tab's "Show on model" switch (as on the Relations tab): every landmark's colour on the
  // model on or off; the same setting as Display: Show landmarks
  onModelSwitch() {
    const show = action( '', 'menu-toggle landmark-onmodel', () => {
      this.setGlobal( ! this.app.state.landmarks );
      $( 'landmark-onmodel' )?.focus( { preventScroll: true } );
    } );
    show.id = 'landmark-onmodel';
    show.setAttribute( 'aria-pressed', String( this.app.state.landmarks === true ) );
    const sw = element( 'span', 'switch' );
    sw.setAttribute( 'aria-hidden', 'true' );
    show.append( element( 'span', null, t( 'rel_on_model' ) ), sw );
    return show;
  }

  // counts: how many landmarks of this bone each choice lists (none over one landmark's card)
  depthControl( counts ) {
    const control = element( 'div', 'seg landmark-depth' );
    control.id = 'landmark-depth';
    control.setAttribute( 'role', 'group' );
    control.setAttribute( 'aria-label', t( 'depth_label' ) );
    for ( const value of [ 'core', 'all' ] ) {
      const button = action( t( 'depth_' + value ), null, ( e ) => {
        if ( this.depth === value ) return;
        this.setDepth( value, e.isTrusted );
        this.panel.querySelector( `#landmark-depth [data-depth="${ value }"]` )?.focus( { preventScroll: true } );
      } );
      if ( counts ) {
        const count = element( 'span', 'landmark-count', String( counts[ value ] ) );
        button.append( ' ', count );
      }
      button.dataset.depth = value;
      button.setAttribute( 'aria-pressed', String( value === this.depth ) );
      control.append( button );
    }
    return control;
  }

  // a typical area's note (its place varies from person to person), in the page language only
  noteOf( entry ) {
    const note = entry?.typical_area === true ? entry.note : null;
    return note && typeof note[ getLang() ] === 'string' ? note[ getLang() ] : null;
  }

  landmarkCard( entry ) {
    const card = element( 'article', 'landmark-card' );
    card.dataset.landmarkId = entry.id;
    const title = element( 'h3', 'landmark-title' );
    const name = element( 'span' );
    appendName( name, entry.card.names );
    title.append( kindIcon( entry.kind, this.regions.colourOf( entry.id ), entry.card.depth !== 'core' ), name );
    const metadata = this.metadata( entry );
    // other names of the landmark in the page language ("còn gọi: …" / "also called: …")
    const aka = element( 'p', 'landmark-aka muted' );
    renderAka( aka, entry.card.id || entry.id, t( 'aka' ) ); // (a mirrored landmark, id@part, has its card's names)
    const latin = element( 'p', 'landmark-latin latin-line muted' );
    renderLatin( latin, entry.card.id || entry.id );
    card.append( title, ...( aka.hidden ? [] : [ aka ] ), ...( latin.hidden ? [] : [ latin ] ), metadata );
    const note = this.noteOf( entry );
    if ( note ) {
      const line = element( 'p', 'landmark-description landmark-typical', note );
      line.dataset.typicalArea = 'true';
      card.append( line );
    }
    // a drawn opening (spec 2.3): the model has no hole there, the ring only marks the place
    if ( entry.card.drawn ) card.append( element( 'p', 'landmark-description landmark-drawn', t( 'landmark_drawn' ) ) );
    // how the model shows it (tooth surface anatomy): not coloured yet, not on this model, or a place only marked
    const painted = this.regions.byId.has( entry.id );
    const onModel = [ 'later', 'absent', 'placed' ].includes( entry.card.on_model ) ? entry.card.on_model : null;
    if ( onModel && ( onModel === 'placed' ) === painted ) {
      const line = element( 'p', 'landmark-description landmark-onmodel muted', t( 'landmark_onmodel_' + onModel ) );
      line.dataset.onModel = onModel;
      card.append( line );
    }
    // what the landmark is comes first (the leading tip goes after it); a fact a sentence
    // already says is not printed again as a bullet
    const said = new Set();
    let last = metadata;
    for ( const sentence of this.content.sentences( entry.card, this.depth ) ) {
      for ( const id of sentence.facts_in_text || [] ) said.add( id );
      last = element( 'p', 'landmark-description', nameOf( sentence ) );
      card.append( last );
    }
    const facts = this.content.factLines( entry.card, this.depth ).filter( ( fact ) => ! said.has( fact.id ) );
    const sites = this.content.containedAttachments( entry.card, this.depth );
    // nothing checked to say yet: name what it is and where, never an empty block
    if ( last === metadata && ! facts.length && ! sites.length ) {
      const regions = this.app.tree.ui.groups;
      const region = entry.card.regions.map( ( id ) => nameOf( regions.get( id )?.names ) || t( 'region_' + id ) )
        .join( ', ' ).toLocaleLowerCase( getLang() );
      const line = fill( t( region ? 'landmark_plain' : 'landmark_plain_bone' ), {
        name: nameOf( entry.card.names ), region,
        bone: nameOf( this.viewer.parts.get( entry.part )?.def ).toLocaleLowerCase( getLang() ),
      } );
      last = element( 'p', 'landmark-description landmark-plain', line.charAt( 0 ).toLocaleUpperCase( getLang() ) + line.slice( 1 ) );
      card.append( last );
    }
    // then the memory tip, in the gold box
    const lang = getLang();
    const box = tipBox( {
      key: entry.id, facts: this.content.facts, tips: this.content.tipLines( entry.card, this.app.state.crude !== false, lang ).tips,
      all: this.content.tipLines( entry.card, true, lang ).tips,
      crude: this.app.state.crude, crudeId: 'landmark-crude', sources: this.content.sources,
      className: 'landmark-leading-tip',
      onCrude: () => {
        this.host.setSetting( 'crude', this.app.state.crude === false );
        this.host.refreshCard();
        $( 'landmark-crude' )?.focus( { preventScroll: true } );
      },
      onLayout: () => this.host.layout?.( false, false ),
    } );
    if ( box ) card.append( box );
    if ( facts.length ) card.append( this.factList( facts ) );
    if ( sites.length ) card.append( this.attachmentGroups( sites ) );
    // a joint's movements (js/joint_motion.js): buttons that play them on the model
    try { window.skullApp?.joints?.row( entry, card, () => { if ( this.active === entry.id ) this.host.refreshCard(); } ); } catch ( e ) { /* the card as it is */ }
    const solo = this.solo && this.active === entry.id;
    // "Show on model" only for a landmark that has a region to show
    if ( entry.region !== false ) {
      const show = action( t( solo ? 'show_all_landmarks' : 'show_on_model' ), 'landmark-action landmark-show', ( e ) => this.showOnModel( entry.id, e.isTrusted ) );
      show.setAttribute( 'aria-pressed', String( solo ) );
      card.append( show );
    }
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
      const mark = factBadge( fact.status );
      if ( mark ) line.append( ' ', mark );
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
    // (a group with no name in this view's list is left out: its id is no name)
    const word = ( id ) => { const key = 'region_' + id; return t( key ) === key ? '' : t( key ); };
    const regionNames = entry.card.regions.map( ( id ) => nameOf( regions.get( id )?.names ) || word( id ) || nameOf( this.content.cards.get( id )?.names ) ).filter( Boolean );
    list.append( element( 'dt', null, t( 'kind_' + entry.kind ) ), element( 'dd', null, nameCap( bone ) ) );
    if ( regionNames.length ) list.append( element( 'dt', null, t( 'group' ) ), element( 'dd', null, regionNames.join( '\u00A0· ' ) ) );
    return list;
  }
}
