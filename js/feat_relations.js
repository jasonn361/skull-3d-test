// The Relations tab ("Liên quan"): how the selected part relates to the other layers of the body.
// One group per layer, always in the same order, closed until tapped; a row = the other part's
// name, the relation in two or three words, the place on this bone. A tap on a row lights its
// place and opens its checked sentence with its memory tip; the arrow jumps to the other part.
// The content is a pack's entities.json and relations.json (js/content.js, RelationIndex); a
// section gets the tab when content/packs.json lists it, with no code of its own.
import { fill, getLang, t, textIn } from './i18n.js';
import { $, cardScroll, scrollCard } from './ui.js';
import { RELATION_GROUPS, contentPartId, modelPartId } from './content.js';
import { draftBadge, factBadge, tipBox } from './tips_view.js';
import { BLUE, ReviewModel } from './review_model.js'; // a whole is shown as the review shows a group of parts

// "Show on model": dark, saturated tones that read on the cream cel bone and are not in the
// landmark palette (its twelve colours are all light and bright): a navy for insertions, a deep
// red for origins (the colours of atlas attachment maps), a violet where a site has both; the
// bones that join the selected one take a warm gold.
export const RELATION_COLOURS = { insertion: '#1E4FB5', origin: '#B3261E', both: '#6A2C91', joins: '#E9B949' };
const GROUP_DOT = { attachments: '#9C7A4B', joints: '#B7791F', ligaments: '#2F8F6B', muscles: '#C2483D', nerves: '#A98600', vessels: '#C0392B', organs: '#A8487E', spaces: '#6B5BD2', clinical: '#51606F' };
const LAYER_OF_GROUP = { joints: 'joint', ligaments: 'ligament', muscles: 'muscle', nerves: 'nerve', vessels: 'vessel', organs: 'organ', spaces: 'space', clinical: 'clinical' };
// The heading of a group on a card of a given layer (the i18n key). "Cơ bám" (muscles attached) is said of a
// bone. The muscles on a nerve's or a vessel's card are the ones it supplies, so there the heading says so in the
// textbook's words (coordinator, 2026-12-22; VTT: "các cơ ... do thần kinh bịt chi phối" p.119, "ĐM ngực trên:
// cấp máu cho các cơ ngực" p.168). An organ has none attached: they are its neighbours (the diaphragm under the heart).
export const groupKey = ( group, layer ) => 'rel_group_' + group + ( group === 'muscles' && [ 'nerve', 'vessel', 'organ' ].includes( layer ) ? '_' + layer : '' );
// the relations that name an end of the far thing: a muscle's origin and insertion, a ligament's attachments
const END_TYPES = new Set( [ 'origin', 'insertion', 'attaches_to' ] );
const TWO_COLUMN_MIN = 700; // CSS px: an upright iPad's sheet; a phone keeps one accordion
const MANY = 4; // a far end of more parts than this gets a button for its first and its last one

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

const capital = ( text, lang ) => text ? text.charAt( 0 ).toLocaleUpperCase( lang ) + text.slice( 1 ) : '';
// the side a part of the model is on: '_r', '_l', or '' for a part in the middle
const sideOf = ( part ) => /_[rl]$/.exec( part || '' )?.[ 0 ] || '';

function bulb() {
  const icon = document.getElementById( 'card-tip' )?.querySelector( '.bulb' );
  const copy = icon ? icon.cloneNode( true ) : element( 'span' );
  copy.classList?.add( 'rel-bulb' );
  return copy;
}

export function mountRelations( app, host, index ) {
  const feature = new RelationsFeature( app, host, index );
  feature.mount();
  app.relations = feature;
  return feature;
}

class RelationsFeature {
  constructor( app, host, index ) {
    this.app = app;
    this.host = host;
    this.index = index;
    this.viewer = app.viewer;
    this.card = app.sectionCard || null;
    this.open = null;      // the group that is open (null: none; two columns then show the first that has rows)
    this.row = null;       // the id of the row whose detail is open
    this.active = false;   // plain card only: the Relations tab is the one shown
    this.painted = '';
    this.lastPart = null;
    this.finding = false;  // the list of what the page has not loaded was asked for (foundOf)
    this.lit = null;       // a whole that a row opened: { card, parts }, lit while its card is the one shown (sync)
    this.seer = null;      // the review's framing of a tinted part from a side where it is seen (openWhole)
  }

  get depth() { return this.app.state.depth === 'all' ? 'all' : 'core'; }
  get onModel() { return this.app.state.relOnModel !== false; }
  get landmarks() { return this.app.landmarks || null; }

  mount() {
    const { params, savedSettings } = this.host;
    const css = element( 'link' );
    css.rel = 'stylesheet';
    css.href = new URL( 'css/relations.css' + new URL( import.meta.url ).search, document.baseURI ).href;
    css.addEventListener( 'load', () => this.host.layout( false, false ), { once: true } );
    document.head.append( css );

    this.app.state.relOnModel = params.get( 'rshow' ) === '1' || ( params.get( 'rshow' ) !== '0' && savedSettings.relOnModel !== false );
    if ( this.card ) {
      this.card.addTab( 'relations', 'tab_relations', ( panel, context ) => this.render( panel, context.part ),
        { count: ( { part } ) => part ? this.index.counts( contentPartId( part.id ), 'core' ).total : null } );
      this.card.relationSummary = ( part, depth ) => this.summary( part, depth );
      this.panel = this.card.tabs.get( 'relations' ).panel;
    } else this.mountPlain();
    this.viewer.on( 'select', ( id ) => {
      if ( id !== this.lastPart ) { this.lastPart = id; this.row = null; }
      this.sync();
    } );
    let two = this.twoColumns();
    addEventListener( 'resize', () => {
      if ( two === this.twoColumns() ) return;
      two = this.twoColumns();
      if ( this.shown() ) this.host.refreshCard();
    } );

    // the address can open the tab, a group and a row (links, pictures, the self-test)
    if ( RELATION_GROUPS.includes( params.get( 'rg' ) ) ) this.open = params.get( 'rg' );
    if ( params.get( 'rrow' ) ) this.row = params.get( 'rrow' );
    this.lastPart = this.viewer.selected;
    if ( params.get( 'tab' ) === 'relations' ) this.showTab();
    this.host.refreshCard();
    this.openAsked( params.get( 'whole' ) );
  }

  // whole=<id>: a row of another view led to a whole whose parts are here (jump, the page's openFound). It opens as
  // a row of this view opens it; when it cannot, its first part stays selected (select=).
  openAsked( id ) {
    const at = id && this.index.entity( id ) ? this.reach( id ) : null;
    if ( at?.card ) this.openWhole( { card: at.card, parts: at.parts }, false );
  }

  // ---- a section without the section card (the skull today): two tabs on the plain card ----
  mountPlain() {
    const card = $( 'card' ), body = $( 'card-body' );
    this.tabList = element( 'div' );
    this.tabList.id = 'card-tabs';
    this.tabList.setAttribute( 'role', 'tablist' );
    this.tabList.hidden = true;
    this.plainTabs = {};
    for ( const id of [ 'overview', 'relations' ] ) {
      const tab = button( '', null, () => { this.active = id === 'relations'; this.host.refreshCard(); } );
      tab.id = 'card-tab-' + id;
      tab.setAttribute( 'role', 'tab' );
      this.plainTabs[ id ] = tab;
      this.tabList.append( tab );
    }
    body.before( this.tabList );
    this.panel = element( 'section' );
    this.panel.id = 'card-panel-relations';
    this.panel.setAttribute( 'role', 'tabpanel' );
    this.panel.hidden = true;
    body.append( this.panel );
    card.classList.add( 'rel-plain' );
  }

  // called by the page after every draw of the card (plain card only)
  afterCard( part ) {
    if ( this.card ) return;
    const card = $( 'card' );
    const total = part ? this.index.counts( contentPartId( part.id ), 'core' ).total : 0;
    this.tabList.hidden = ! total;
    const on = !! total && this.active;
    card.classList.toggle( 'rel-active', on );
    this.panel.hidden = ! on;
    this.tabList.setAttribute( 'aria-label', t( 'tab_relations' ) );
    for ( const [ id, tab ] of Object.entries( this.plainTabs ) ) {
      tab.textContent = t( id === 'relations' ? 'tab_relations' : 'tab_overview' );
      if ( id === 'relations' && part ) tab.append( ' ', element( 'span', 'tab-count', String( this.index.counts( contentPartId( part.id ), 'core' ).total ) ) );
      tab.setAttribute( 'aria-selected', String( ( id === 'relations' ) === on ) );
    }
    if ( on ) this.render( this.panel, part );
    else this.panel.replaceChildren();
    this.sync();
  }

  showTab() {
    if ( this.card ) this.card.showTab( 'relations' );
    else { this.active = true; this.host.refreshCard(); }
  }

  // the tab is the one on screen
  shown() {
    const box = $( 'card' );
    if ( ! this.panel || this.panel.hidden || box.hidden || box.style.visibility === 'hidden' ) return false;
    if ( box.classList.contains( 'folded' ) || box.classList.contains( 'peek' ) ) return false;
    return this.card ? this.card.active === 'relations' && ! this.card.group : this.active;
  }

  twoColumns() {
    return ! matchMedia( this.app.WIDE ).matches && $( 'app' ).clientWidth >= TWO_COLUMN_MIN;
  }

  // ---- what a row says ----
  entityName( id, lang = getLang() ) { return this.index.name( id, lang ); }

  draft( id ) {
    const entity = this.index.entity( id );
    if ( getLang() !== 'vi' || ! entity ) return null;
    return entity.vi_status === 'to_check' || entity.names?.vi_draft === true ? draftBadge() : null;
  }

  // The model part an entity is, or sits on, when the page has it in 3D now: a bone, a landmark's bone, or a
  // part of any other layer the view has loaded (a muscle, a ligament, a nerve, a vessel).
  // (2026-12-22: the rule knew bones only, from the time when only bones were in 3D. Every row that led to a
  // muscle, a ligament, a nerve or a vessel said "not in 3D yet" beside a part that was drawn, and had no arrow.)
  partOf( id ) {
    const entity = this.index.entity( id );
    if ( ! entity || entity.layer === 'joint' ) return null;
    return this.inModel( this.index.boneOf( id ) || id );
  }

  // a part of the model she can see. Not one that failed to load, nor a bone of another region that is there for
  // the movements alone (viewer aux: the vertebrae in the view of the trunk muscles)
  drawn( key ) {
    const part = this.viewer.parts.get( key );
    return !! part && ! part.missing && ! part.aux;
  }

  // The part of the model with this id, or its right or left one: the one on the side of the selected part (the left
  // parietal bone joins the left temporal bone, a muscle of the left side reaches the left ribs), else the right one.
  // (2026-12-22: the right one always, so the rows and the tints of every left part led across the body.)
  inModel( id ) {
    const own = id + sideOf( this.viewer.selected );
    const key = own !== id && ! this.viewer.parts.has( id ) && this.drawn( own ) ? own : modelPartId( id, this.viewer.parts );
    return this.drawn( key ) ? key : null;
  }

  // the name of what a row's arrow opens: a whole by its card's name, a part by its own name (the bone a place is
  // on; the first part of a whole that has no card), a thing found in a layer or a region that is not loaded
  targetName( target, lang = getLang() ) {
    if ( target.mark ) return this.entityName( target.id, lang ) || target.mark.card.names?.[ lang ] || '';
    if ( target.found ) return ( target.whole ? '' : lang === 'en' ? target.found.en : target.found.vi ) || this.entityName( target.id, lang );
    if ( target.card ) return ( this.index.entity( target.card ) ? this.entityName( target.card, lang ) : this.card?.content?.cards.get( target.card )?.names?.[ lang ] ) || this.entityName( target.id, lang );
    return this.partOf( target.id ) === target.part ? this.partName( target.id, lang ) : this.entityName( contentPartId( target.part ), lang );
  }

  // a group's heading on the card that is drawn
  groupName( group ) { return t( groupKey( group, this.index.entity( this.cardId )?.layer ) ); }

  // the name of the part a row leads to: a landmark's row leads to its bone
  partName( id, lang = getLang() ) { return this.entityName( this.index.boneOf( id ) || id, lang ); }

  // The painted region of a place on the selected bone: the place itself (the lower limb: one
  // model entry per card), or its card's entry on that bone (the skull: a suture or a point lies
  // on several bones, each with its own entry).
  regionOf( id ) {
    const lm = this.landmarks;
    if ( ! id || ! lm ) return null;
    return lm.regionFor ? lm.regionFor( id, this.viewer.selected ) : lm.regions.byId.has( id ) ? id : null;
  }

  hasRegion( id ) { return !! this.regionOf( id ); }

  // the place a row lights: its own place, or for a joint row of the bone itself the joint's band
  // on this bone (a skull suture is a card with a region on each bone it joins)
  placeOf( view ) {
    if ( view.place ) return view.place;
    return view.rel.type === 'articulates_at' && this.hasRegion( view.rel.b ) ? view.rel.b : null;
  }

  // A place's name and its bone's, unless the place's own name says it: [ 'ổ cối', 'xương chậu' ], but
  // [ 'nền xương bàn tay II', '' ] ("second metacarpal (base of the second metacarpal)" says it twice)
  placeOnBone( id, lang = getLang() ) {
    const bone = this.index.boneOf( id ), name = this.entityName( id, lang ), of = bone && bone !== id ? this.entityName( bone, lang ) : '';
    return [ name, name.toLocaleLowerCase( lang ).includes( of.toLocaleLowerCase( lang ) ) ? '' : of ];
  }

  // "xương chậu (ổ cối)": a facing landmark is named after its bone
  boneLabel( id, lang = getLang() ) {
    const [ name, bone ] = this.placeOnBone( id, lang );
    return bone ? bone + ' (' + name + ')' : name;
  }

  title( view, lang = getLang() ) {
    const { rel, other, side } = view;
    const entity = this.index.entity( other );
    if ( rel.type === 'clinical' ) return capital( this.entityName( view.place || view.own, lang ), lang );
    if ( entity.unnamed || ! this.entityName( other, lang ) ) {
      // a joint with no checked name of its own is called by the bones on its other side
      const others = side === 'a' ? view.others : [ rel.a ];
      // a joint of a bone with its mirror bone (the two nasal bones): named by that bone
      if ( ! others.length && entity.paired ) return capital( this.entityName( this.index.boneOf( rel.a ) || rel.a, lang ), lang );
      const names = others.map( ( id ) => this.entityName( this.index.boneOf( id ) || id, lang ) ).filter( ( name, i, all ) => name && all.indexOf( name ) === i );
      // (on the card of a group whose own bones it joins, nothing is on its other side: the name of its painted place)
      return capital( names.join( ', ' ) || this.card?.content?.cards.get( other )?.names?.[ lang ] || '', lang );
    }
    // (where a muscle or a ligament is attached: the place with its bone, "medial border (scapula)", for its card says
    // no bone; 2026-12-22, "Bờ trong" alone on the rhomboid's card)
    return capital( view.group === 'attachments' ? this.boneLabelReverse( other, lang ) : this.entityName( other, lang ), lang );
  }

  phrase( view, lang = getLang() ) {
    const { rel, side } = view;
    const type = this.index.types[ rel.type ];
    let text = type?.[ side === 'a' ? 'phrase_a' : 'phrase_b' ]?.[ lang ] || '';
    if ( rel.type === 'articulates_at' && side === 'a' ) {
      const joint = this.index.entity( rel.b );
      // (a bone is not named again beside a place on it: "the sacrum (auricular surface)", not "the sacrum, the sacrum (...)")
      const placed = new Set( view.others.filter( ( id ) => this.index.boneOf( id ) !== id ).map( ( id ) => this.index.boneOf( id ) ) );
      const names = view.others.filter( ( id ) => ! placed.has( id ) ).map( ( id ) => this.boneLabel( id, lang ) );
      if ( ! names.length && joint.paired ) names.push( fill( textOf( 'rel_other_side', lang ), { name: this.entityName( this.index.boneOf( rel.a ), lang ) } ) );
      // (a joint between the bones of a group, on the group's own card: its name says it)
      return names.length ? fill( text, { others: names.join( ', ' ) } ).trim() : '';
    }
    if ( rel.action?.[ lang ] ) text = fill( text, { action: rel.action[ lang ] } );
    // the far end is the row's own title: its slot is left out of the phrase
    text = text.replace( /\{\w+\}/g, '' ).replace( /\s+/g, ' ' ).replace( /[:\s]+$/, '' ).trim();
    // what the row is about more closely, where the far end is no more than the whole thing: the belly of a muscle,
    // the branch of a nerve ("nerve supply · cervical branch" of the platysma, whose far end is the facial nerve)
    const details = ( view.rels || [ rel ] ).map( ( one ) => one.detail?.[ lang ] ).filter( ( one, i, all ) => one && all.indexOf( one ) === i );
    return [ text, ...details ].filter( Boolean ).join( ' · ' );
  }

  // A far end that the app has in 3D but the page has not loaded: a part of a layer of the view's regions that
  // is not in the view, or a part of another region. It is the thing as the part search lists it (the page's
  // findUnloaded, js/find_index.js) and opens the way a hit of the search opens: the view with its layer added,
  // or its region, with the thing selected (coordinator, 2026-12-22: such a row does not say "not in 3D").
  // The far end itself where the search lists it (a place on a bone opens selected on its bone), else the part
  // it is on. Null: the app has no such thing. Undefined: not known (the list is being read: the card is drawn
  // again, once, when it is in; or it cannot be read).
  foundOf( id ) {
    const entity = this.index.entity( id );
    if ( ! this.host.findUnloaded ) return null;
    const on = entity ? this.index.boneOf( id ) : null;
    for ( const key of on && on !== id ? [ id, on ] : [ id ] ) {
      const hit = this.host.findUnloaded( key, this.finding ? null : () => { if ( this.shown() ) this.host.refreshCard(); } );
      if ( hit === undefined ) { this.finding = true; return undefined; }
      if ( hit ) return hit;
    }
    return null;
  }

  // A far end that names a whole which the app shows as several parts, or under another id: { card, parts }.
  // parts: the ids of its parts in the app's order (relation_types.json "wholes": the quadriceps' four heads, the
  // three sacroiliac ligaments; else the members of a bone group or of a set: the carpal bones, the upper
  // molars, the two processes of the zygomatic arch). card: the card of that whole when this page holds one (a
  // group of the parts list: the carpal bones, the upper teeth, the iliopsoas), else null. named: the table says
  // that the app has such a card, in the view that holds the parts. Null: not a whole.
  wholeOf( id ) {
    const entity = this.index.entity( id );
    if ( ! entity ) return null;
    const said = this.index.wholes?.[ id ] || null;
    const flat = ( x, seen ) => {
      if ( seen.has( x ) ) return [];
      seen.add( x );
      const members = this.index.entity( x )?.members;
      return members?.length ? members.flatMap( ( member ) => flat( member, seen ) ) : [ x ];
    };
    const parts = said?.parts || ( entity.members?.length ? flat( id, new Set() ) : null );
    if ( ! parts?.length ) return null;
    const card = said?.card || id, type = this.card?.content?.cards.get( card )?.type;
    return { card: type === 'group' || type === 'region' ? card : null, parts, named: !! said?.card };
  }

  // the parts of the page's model that a thing is: itself, or both sides of a pair
  modelParts( id ) { return [ id, id + '_r', id + '_l' ].filter( ( key ) => this.drawn( key ) ); }

  // A space or a joint is painted on the bones it lies on (tools/joint_marks: one landmark card, a piece on each
  // bone): the landmark that opens it, on the card's own bone where it has a piece there, else on a bone of the
  // same side. Null: the page's model does not show it.
  markOf( id ) {
    const own = this.viewer.selected || '', side = sideOf( own );
    const list = ( this.landmarks?.byCard.get( id ) || [] ).filter( ( { part } ) => this.drawn( part ) );
    return list.find( ( { part } ) => part === own ) || list.find( ( { part } ) => side && part.endsWith( side ) ) || list[ 0 ] || null;
  }

  // Where a far end can be reached:
  //   { parts }        parts of the page's model: the far end itself (the bone a place is on), or the parts of a
  //                    whole that has no card of its own (the first one is where the arrow goes)
  //   { mark }         a space or a joint painted on the page's bones (markOf): its landmark card opens
  //   { card, parts }  a whole with its card in this page: the card opens and all its parts are lit
  //   { found }        a thing of a layer or a region that is not loaded (foundOf). A whole: its first part there,
  //                    with whole: true when that view opens the whole itself (openAsked)
  //   null             nowhere: the app does not have it in 3D
  //   undefined        not known yet
  reach( id ) {
    const part = this.partOf( id );
    if ( part ) return { parts: [ part ] };
    const mark = this.markOf( id );
    if ( mark ) return { mark };
    const whole = this.wholeOf( id );
    if ( whole ) {
      const here = whole.parts.map( ( key ) => this.partOf( key ) ).filter( Boolean );
      if ( here.length && whole.card ) {
        const all = [ ...new Set( here.flatMap( ( key ) => this.modelParts( contentPartId( key ) ) ) ) ];
        return { card: whole.card, parts: all.length ? all : here };
      }
      if ( here.length ) return { parts: [ ...new Set( here ) ] };
      for ( const key of whole.parts ) {
        const found = this.foundOf( key );
        if ( found === undefined ) return undefined;
        if ( found && ! found.held ) return { found, whole: whole.named };
      }
      return null;
    }
    const found = this.foundOf( id );
    if ( ! found ) return found;
    // (a bone that two regions hold, the hip bone of the pelvis and of the lower limb: the one of this view)
    const here = this.inModel( found.part || found.id );
    if ( here ) return { parts: [ here ] };
    return found.held ? null : { found };
  }

  // the far ends a row can lead to: the far end itself, for a joint row of a bone the bones that face it (a joint
  // with the bone of the other side, or between the bones of the card's own group: the joint, as it is painted)
  farEnds( view ) { return view.others.length ? view.others : [ view.other ]; }

  // What a row's arrow goes to (for a joint: by its first facing bone that can be reached in the page):
  //   { id, part }         a part the page has loaded: a jump inside the page
  //   { id, mark }         a space or a joint painted on the bones: its landmark card opens
  //   { id, card, parts }  a whole with its card: the card opens and the whole is lit
  //   { id, found, whole } a thing the app has in a layer or a region that is not loaded (whole: see reach)
  target( view ) {
    let far = null;
    for ( const id of this.farEnds( view ) ) {
      const at = this.reach( id );
      if ( ! at ) continue;
      if ( at.mark ) return { id, mark: at.mark };
      if ( at.card ) return { id, card: at.card, parts: at.parts };
      const part = at.parts?.find( ( key ) => contentPartId( key ) !== this.cardId );
      if ( part ) return { id, part };
      if ( at.found && ! far ) far = { id, found: at.found, whole: !! at.whole };
    }
    return far;
  }

  // a row whose far end the app does not have in 3D (a nerve or a vessel that is not drawn yet). Not said while it
  // is not known yet.
  notIn3d( view ) { return view.rel.type !== 'clinical' && this.farEnds( view ).every( ( id ) => this.reach( id ) === null ); }

  // ---- drawing ----
  render( panel, part ) {
    panel.replaceChildren();
    if ( ! part ) return;
    const id = this.cardId = contentPartId( part.id );
    const lang = getLang();
    const all = this.index.relationsFor( id, 'all' );
    const views = this.depth === 'all' ? all : all.filter( ( view ) => view.depth === 'core' );
    const two = this.twoColumns();
    const root = element( 'div', 'rel ' + ( two ? 'rel-two' : 'rel-one' ) );
    root.dataset.card = id;
    root.dataset.layout = two ? 'two' : 'one';
    const left = element( 'div', 'rel-left' );
    root.append( left );

    const by = ( list, group ) => list.filter( ( view ) => view.group === group );
    let current = this.open;
    if ( two && ( ! current || ! by( views, current ).length ) ) current = RELATION_GROUPS.find( ( group ) => by( views, group ).length ) || current;
    this.current = current;
    if ( this.row && ! views.some( ( view ) => view.rel.id === this.row && view.group === current ) ) this.row = null;

    left.append( this.tools( { core: all.filter( ( view ) => view.depth === 'core' ).length, all: all.length } ) );
    const regions = this.regionsLine( part );
    if ( regions ) left.append( regions );
    const legend = this.legend( id, current );
    if ( legend ) left.append( legend );
    const groups = element( 'div', 'rel-groups' );
    left.append( groups );
    // (a group this kind of card can never have rows in is left out: it does not "come later")
    for ( const group of this.index.groupsFor( id ) ) {
      const rows = by( views, group ), total = by( all, group ).length;
      const box = element( 'div', 'rel-grp' );
      box.dataset.group = group;
      const isOpen = current === group && rows.length > 0;
      if ( ! rows.length ) box.classList.add( 'empty' );
      if ( isOpen ) box.classList.add( two ? 'cur' : 'open' );
      const head = button( '', 'rel-grp-head', () => this.toggleGroup( group ) );
      head.setAttribute( 'aria-expanded', String( isOpen ) );
      head.disabled = ! rows.length;
      const dot = element( 'span', 'rel-dot' );
      dot.style.background = GROUP_DOT[ group ];
      const chev = element( 'span', 'rel-chev' );
      chev.setAttribute( 'aria-hidden', 'true' );
      head.append( chev, dot, element( 'span', 'rel-grp-name', this.groupName( group ) ) );
      const more = ! total ? t( 'rel_later' ) : total > rows.length ? fill( t( 'rel_more_in_all' ), { n: total - rows.length } ) : '';
      if ( more ) head.append( element( 'span', 'rel-more', more ) );
      // 0 under Core with more under All: the "+n in All" hint says it; no misleading "0"
      const count = element( 'span', 'rel-count', String( rows.length ) );
      if ( ! rows.length && total ) count.hidden = true;
      head.append( count );
      box.append( head );
      if ( isOpen && ! two ) box.append( this.rowList( rows, group ) );
      groups.append( box );
    }
    if ( two ) {
      const right = element( 'div', 'rel-right' );
      const rows = current ? by( views, current ) : [];
      if ( rows.length ) {
        const title = element( 'p', 'rel-title' );
        const dot = element( 'span', 'rel-dot' );
        dot.style.background = GROUP_DOT[ current ];
        title.append( dot, this.groupName( current ) + ' · ' + rows.length );
        right.append( title, this.rowList( rows, current ) );
      }
      root.append( right );
    }
    panel.append( root );
    panel.lang = lang;
  }

  tools( counts ) {
    const tools = element( 'div', 'rel-tools' );
    const seg = element( 'div', 'seg rel-depth' );
    seg.id = 'rel-depth';
    seg.setAttribute( 'role', 'group' );
    seg.setAttribute( 'aria-label', t( 'depth_label' ) );
    for ( const value of [ 'core', 'all' ] ) {
      const control = button( t( 'depth_' + value ) + ' · ' + counts[ value ], null, () => {
        if ( this.depth === value ) return;
        this.host.setSetting( 'depth', value );
        this.host.refreshCard();
        this.panel.querySelector( `#rel-depth [data-depth="${ value }"]` )?.focus( { preventScroll: true } );
      } );
      control.dataset.depth = value;
      control.dataset.count = counts[ value ];
      control.setAttribute( 'aria-pressed', String( this.depth === value ) );
      seg.append( control );
    }
    const show = button( '', 'menu-toggle rel-onmodel', () => {
      this.host.setSetting( 'relOnModel', ! this.onModel );
      this.host.refreshCard();
      $( 'rel-onmodel' )?.focus( { preventScroll: true } );
    } );
    show.id = 'rel-onmodel';
    show.setAttribute( 'aria-pressed', String( this.onModel ) );
    const sw = element( 'span', 'switch' );
    sw.setAttribute( 'aria-hidden', 'true' );
    show.append( element( 'span', null, t( 'rel_on_model' ) ), sw );
    tools.append( ...( counts.core < counts.all ? [ seg ] : [] ), show );
    return tools;
  }

  // The regions the bone takes part in: its main region, then the others (the card's "home" and
  // "also" in cards.json; the parts tree lists a bone once, under its main region).
  regionsLine( part ) {
    const card = this.card?.content?.cardForPart( part.id, this.card.groups );
    if ( ! card?.home ) return null;
    // a region's name: the page's own word, else the parts tree's region name (the spine's vertebrae,
    // the ribcage's thoracic cage, the arm's regions), else the region card's name (the skull's cranial,
    // facial, teeth). Never the raw id: a region with no name is left out (brief 64 fix).
    const regionName = ( id ) => {
      const key = 'region_' + id, word = t( key );
      if ( word !== key ) return word;
      let names = null;
      // (in a view of a layer without the bones the heading is that layer's own: "m_hip" of the leg's muscles)
      const heads = this.app.tree?.ui?.groups, own = ( [ key, row ] ) => row.node?.kind === 'region' && key.replace( /^[a-z]+_/, '' ) === id;
      try { names = ( heads?.get( id ) || [ ...( heads || [] ) ].find( own )?.[ 1 ] )?.names || null; } catch { names = null; }
      names = names || this.card.content.cards.get( id )?.names || null;
      const name = names?.[ getLang() ] || names?.en || '';
      // (with its capital, as the page's own region words have it: "Main region: Facial skeleton")
      return name ? capital( name, getLang() ) : null;
    };
    const home = regionName( card.home );
    if ( ! home ) return null;
    const line = element( 'p', 'rel-regions' );
    line.dataset.home = card.home;
    line.dataset.also = ( card.also || [] ).join( ' ' );
    line.append( element( 'span', 'rel-region-home', fill( t( 'home_region' ), { region: home } ) ) );
    for ( const id of card.also || [] ) {
      const name = regionName( id );
      if ( ! name ) continue;
      const chip = element( 'span', 'rel-region', '+ ' + name );
      chip.dataset.region = id;
      line.append( ' ', chip );
    }
    return line;
  }

  // what the colours on the model mean (only while they are drawn)
  legend( id, group ) {
    if ( ! this.onModel || ( group !== 'joints' && group !== 'muscles' ) ) return null;
    // (the two attachment colours are explained where a card has attachment sites to paint: a nerve's or a
    // vessel's card lists the muscles it supplies, with nothing painted, and showed the legend all the same)
    const sites = group === 'muscles' && this.index.relationsFor( id, this.depth ).some( ( view ) => view.group === 'muscles' && ( view.rel.type === 'origin' || view.rel.type === 'insertion' ) );
    const rows = group === 'joints' ? ( this.joining( id ).size ? [ [ RELATION_COLOURS.joins, fill( t( 'rel_legend_joins' ), { name: this.entityName( id ) } ) ] ] : [] )
      : this.landmarks && sites ? [ [ RELATION_COLOURS.insertion, t( 'rel_legend_insertion' ) ], [ RELATION_COLOURS.origin, t( 'rel_legend_origin' ) ] ] : [];
    if ( ! rows.length ) return null;
    const legend = element( 'p', 'rel-legend' );
    legend.dataset.legend = group;
    for ( const [ colour, text ] of rows ) {
      const item = element( 'span', 'rel-legend-item' );
      const swatch = element( 'i' );
      swatch.style.background = colour;
      item.append( swatch, capital( text, getLang() ) ); // sentence case (2026-12-17)
      legend.append( item );
    }
    return legend;
  }

  rowList( views, group ) {
    const wrap = element( 'div', 'rel-list' );
    const lists = group === 'muscles'
      ? [ [ 'insertion', 'rel_insertions' ], [ 'origin', 'rel_origins' ], [ null, null ] ].map( ( [ type, label ] ) =>
        [ type, label, views.filter( ( view ) => type ? view.rel.type === type : view.rel.type !== 'insertion' && view.rel.type !== 'origin' ) ] )
      : [ [ null, null, views ] ];
    for ( const [ type, label, rows ] of lists ) {
      if ( ! rows.length ) continue;
      if ( label ) {
        const sub = element( 'p', 'rel-sub rel-sub-' + type, t( label ) + ' · ' + rows.length );
        wrap.append( sub );
      }
      const list = element( 'ul', 'rel-rows' );
      for ( const view of rows ) {
        list.append( this.rowItem( view ) );
        if ( view.rel.id === this.row ) {
          const holder = element( 'li', 'rel-detail-holder' );
          holder.append( this.detail( view ) );
          list.append( holder );
        }
      }
      wrap.append( list );
    }
    return wrap;
  }

  placeMark( id, first = false ) {
    const place = element( 'span', 'rel-place' + ( this.hasRegion( id ) ? '' : ' notyet' ) );
    place.dataset.place = id;
    // (a place on another bone, which helps form a space of this one, is named with its bone)
    const bone = this.index.boneOf( id ), away = bone && bone !== this.cardId && this.index.entity( this.cardId )?.layer === 'bone' && ! this.index.entity( this.cardId ).group;
    const name = away ? this.boneLabelReverse( id ) : this.entityName( id );
    // the first word of the line gets its capital (sentence case, 2026-12-18)
    place.append( first ? capital( name, getLang() ) : name );
    return place;
  }

  rowItem( view ) {
    const { rel } = view;
    const lang = getLang();
    const item = element( 'li', 'rel-row' + ( rel.id === this.row ? ' sel' : '' ) );
    item.dataset.rel = rel.id;
    item.dataset.type = rel.type;
    item.dataset.depth = view.depth;
    item.dataset.other = view.other;
    const place = this.placeOf( view );
    if ( place ) item.dataset.place = place;
    const main = button( '', 'rel-row-main', () => this.selectRow( rel.id ) );
    main.setAttribute( 'aria-expanded', String( rel.id === this.row ) );
    const first = element( 'span', 'rel-row-name', this.title( view ) );
    const mark = rel.type !== 'clinical' && this.draft( view.other );
    if ( mark ) first.append( ' ', mark );
    if ( this.index.tipsForView( view, lang, false ).length ) { first.append( ' ', bulb() ); item.dataset.tip = '1'; }
    const badge = factBadge( rel.status );
    if ( badge && rel.status === 'disputed' ) first.append( ' ', badge );
    const second = element( 'span', 'rel-row-line' );
    // a clinical row: the start of its notes (one row may hold several notes at one place)
    if ( rel.type === 'clinical' ) second.append( element( 'span', 'rel-row-phrase rel-clip', ( view.rels || [ rel ] ).map( ( one ) => one.text?.[ lang ] || one.text?.en || '' ).filter( ( text, i, all ) => text && all.indexOf( text ) === i ).join( ' ' ) ) );
    else {
      const phrase = this.phrase( view );
      const places = view.places || ( view.place ? [ view.place ] : [] );
      if ( phrase ) second.append( element( 'span', 'rel-row-phrase', capital( phrase, lang ) + ( places.length ? ' · ' : '' ) ) );
      // one joint through several surfaces: one row that names them all
      places.forEach( ( place, i ) => { if ( i ) second.append( ', ' ); second.append( this.placeMark( place, ! i && ! phrase ) ); } );
    }
    main.append( first, second );
    item.append( main );
    const target = this.target( view );
    if ( target ) {
      const name = this.targetName( target );
      const go = button( '→', 'rel-go', () => this.jump( view, target ) );
      go.setAttribute( 'aria-label', fill( t( 'rel_go' ), { name } ) );
      go.title = go.getAttribute( 'aria-label' );
      this.mark( go, target );
      item.append( go );
    } else if ( this.notIn3d( view ) ) {
      item.dataset.no3d = '1';
      item.append( element( 'span', 'rel-no3d', t( 'rel_no3d' ) ) );
    }
    return item;
  }

  sentence( fact, id, status, text ) {
    const line = element( 'p', 'rel-sentence', text );
    if ( id ) line.dataset.factId = id;
    line.dataset.factStatus = status;
    const badge = factBadge( status );
    if ( badge ) line.append( ' ', badge );
    return line;
  }

  detail( view ) {
    const { rel } = view;
    const lang = getLang();
    const box = element( 'div', 'rel-detail' );
    box.dataset.rel = rel.id;
    if ( rel.type !== 'clinical' ) {
      const head = element( 'h3', null, this.title( view ) );
      box.append( head );
    }
    const facts = element( 'dl', 'rel-kv' );
    const pair = ( key, value ) => { if ( value ) facts.append( element( 'dt', null, t( key ) ), element( 'dd', null, value ) ); };
    const places = view.places?.length ? view.places : [ view.place || view.at ];
    const where = places.map( ( id ) => this.entityName( id ) ).join( ', ' );
    // (a row of a nerve's, a vessel's or a muscle's card that has no place of its own is about the whole part:
    // "where" would only repeat the card's own name, "Where: femoral artery" on the femoral artery's card)
    const whole = ! view.places?.length && ! view.place && this.index.entity( this.cardId )?.layer !== 'bone';
    if ( ! whole ) pair( 'rel_where', where.charAt( 0 ).toLocaleUpperCase( lang ) + where.slice( 1 ) ); // a name that opens the line starts with a capital
    const ends = [];
    const jumps = new Map(); // what the buttons open: a part of the page's model, 'mark:<id>' (a painted space or joint), 'card:<id>' (a whole's card) or 'found:<id>' (a thing not loaded)
    const far = new Set(); // the ones that are the row's far end itself (the rest are that thing's other ends)
    const note = ( id, own = false ) => {
      const at = this.reach( id );
      if ( ! at ) return;
      // a whole with its card: one button; else one for each part of the page's model (not the card's own), but for a
      // long row of them (the spinous processes of C7 to T12) its two ends
      const others = ( at.parts || [] ).filter( ( part ) => contentPartId( part ) !== this.cardId );
      const list = at.mark ? [ [ 'mark:' + id, { id, mark: at.mark } ] ]
        : at.card ? [ [ 'card:' + at.card, { id, card: at.card, parts: at.parts } ] ]
        : at.found ? [ [ 'found:' + at.found.id, { id, found: at.found, whole: !! at.whole } ] ]
          : ( others.length > MANY ? [ others[ 0 ], others.at( -1 ) ] : others ).map( ( part ) => [ part, { id, part } ] );
      for ( const [ key, target ] of list ) {
        if ( ! jumps.has( key ) ) jumps.set( key, target );
        if ( own ) far.add( key );
      }
    };
    if ( rel.type === 'articulates_at' && view.side === 'a' ) for ( const id of view.others ) note( id );
    else if ( rel.type !== 'clinical' ) {
      note( view.other, true );
      // the hub's other ends: a muscle's origin when this is its insertion, a ligament's far end
      // (2026-12-22: only what names an end. Every other relation of the far thing was listed here too, in the
      // words its own card uses, which read the wrong way round under "other end": "supplies: superior gluteal
      // nerve" of a muscle, "branch of: medial plantar nerve" of the tibial nerve. They are on that thing's card.)
      for ( const sibling of this.index.siblings( view ) ) {
        if ( ! END_TYPES.has( sibling.type ) ) continue;
        if ( this.depth !== 'all' && sibling.depth !== 'core' ) continue;
        const end = sibling.a === view.other ? sibling.b : sibling.a;
        const kind = this.index.types[ sibling.type ]?.[ sibling.a === view.other ? 'phrase_b' : 'phrase_a' ]?.[ lang ] || '';
        const label = kind.replace( /\{\w+\}/g, '' ).replace( /\s+/g, ' ' ).replace( /[:\s]+$/, '' ).trim();
        const text = ( label ? label + ': ' : '' ) + this.boneLabelReverse( end );
        if ( ! ends.includes( text ) ) ends.push( text );
        note( end );
      }
    }
    pair( 'rel_other_end', ends.join( '; ' ) );
    if ( rel.action?.[ lang ] ) pair( 'rel_action', rel.action[ lang ] );
    if ( facts.childNodes.length ) box.append( facts );
    // the checked sentences of every stored row this one stands for, each once (by fact, else by text)
    const said = new Set();
    const say = ( fact, id, status, text ) => {
      const key = id || text;
      if ( ! text || said.has( key ) ) return;
      said.add( key );
      box.append( this.sentence( fact, id, status, text ) );
    };
    for ( const one of view.rels || [ rel ] ) {
      say( null, one.fact || null, one.status, one.text?.[ lang ] || one.text?.en || '' );
      for ( const id of one.more_facts || [] ) {
        const fact = this.index.facts.get( id );
        if ( ! fact || fact.status !== 'cross_checked' ) continue;
        if ( this.depth !== 'all' && fact.depth !== 'core' ) continue;
        say( fact, id, fact.status, fact.text?.[ lang ] || fact.text?.en || '' );
      }
    }
    const crude = this.app.state.crude;
    const tip = tipBox( {
      key: 'rel:' + rel.id, partId: null, facts: this.index.facts,
      tips: this.index.tipsForView( view, lang, crude !== false ), all: this.index.tipsForView( view, lang, true ),
      crude, crudeId: 'rel-crude', sources: this.index.sources, className: 'rel-tip',
      onCrude: () => {
        this.host.setSetting( 'crude', this.app.state.crude === false );
        this.host.refreshCard();
        $( 'rel-crude' )?.focus( { preventScroll: true } );
      },
      onLayout: () => this.host.layout?.( false, false ),
    } );
    if ( tip ) box.append( tip );
    const actions = element( 'div', 'rel-actions' );
    const shown = this.placeOf( view );
    if ( this.hasRegion( shown ) ) {
      const show = button( fill( t( /^(tooth|teeth)[._]/.test( shown ) ? 'rel_show_place_tooth' : 'rel_show_place' ), { name: this.entityName( shown ) } ), 'rel-action primary', () => this.lightPlace( shown, true ) );
      show.dataset.show = shown;
      actions.append( show );
    }
    for ( const [ key, target ] of jumps ) {
      const name = capital( this.targetName( target, lang ), lang );
      // "(other end)" is said of the far thing's other ends only (a muscle's origin when this is its insertion),
      // never of the far thing itself (the muscle, now that it is a part of the model)
      const label = rel.type === 'articulates_at' || rel.type === 'clinical' || far.has( key ) ? 'rel_jump' : 'rel_jump_other';
      const go = button( fill( t( label ), { name } ), 'rel-action rel-jump', () => this.jump( view, target ) );
      this.mark( go, target );
      actions.append( go );
    }
    if ( actions.childNodes.length ) box.append( actions );
    return box;
  }

  // "mặt ngoài ... (xương chậu)": a far end is named with its bone after it
  boneLabelReverse( id, lang = getLang() ) {
    const [ name, bone ] = this.placeOnBone( id, lang );
    return bone ? name + ' (' + bone + ')' : name;
  }

  // the Overview's one line: "Liên quan: 3 khớp · 8 cơ · 5 dây chằng →"
  summary( part, depth ) {
    const counts = this.index.counts( contentPartId( part.id ), depth );
    if ( ! counts.total ) return null;
    const lang = getLang();
    const layers = new Map( ( this.index.layers || [] ).map( ( layer ) => [ layer.id, layer ] ) );
    const bits = [];
    for ( const group of RELATION_GROUPS ) {
      if ( ! counts[ group ] ) continue;
      const word = ( layers.get( LAYER_OF_GROUP[ group ] )?.[ lang ] || t( 'rel_group_' + group ) ).toLocaleLowerCase( lang );
      bits.push( lang === 'vi' ? counts[ group ] + ' ' + word : word + ' ' + counts[ group ] );
    }
    const line = button( '', 'rel-summary', () => this.showTab() );
    line.id = 'relations-summary';
    line.dataset.total = counts.total;
    line.append( element( 'b', null, t( 'tab_relations' ) + ': ' ), bits.join( ' · ' ) + ' →' );
    return line;
  }

  // ---- actions ----
  toggleGroup( group ) {
    const two = this.twoColumns();
    this.open = ! two && this.current === group ? null : group;
    this.row = null;
    this.host.refreshCard();
    this.panel.querySelector( `.rel-grp[data-group="${ group }"] .rel-grp-head` )?.focus( { preventScroll: true } );
    this.host.layout?.( false, false );
  }

  selectRow( id ) {
    this.row = this.row === id ? null : id;
    this.host.refreshCard();
    const item = this.rowNode( this.row || id );
    item?.querySelector( '.rel-row-main' )?.focus( { preventScroll: true } );
    if ( this.row && item?.dataset.place ) this.lightPlace( item.dataset.place, false );
    this.host.layout?.( false, false );
  }

  rowNode( id ) {
    return [ ...this.panel.querySelectorAll( '.rel-row' ) ].find( ( node ) => node.dataset.rel === id ) || null;
  }

  // turn the bone so the place faces the user (the region itself is lit by sync)
  lightPlace( id, always ) {
    const lm = this.landmarks;
    const region = this.regionOf( id );
    if ( ! lm || ! region ) return false;
    this.sync();
    const pose = lm.pins.focusPose( region );
    if ( pose && ( always || ! matchMedia( '(prefers-reduced-motion: reduce)' ).matches ) ) {
      this.viewer.focusId = null;
      this.viewer.flyTo( pose, matchMedia( '(prefers-reduced-motion: reduce)' ).matches ? 0 : 350 );
    }
    return true;
  }

  // the state a "back" returns to
  snapshot() { return { open: this.open, row: this.row, shown: this.shown(), scroll: cardScroll() }; }

  restore( state ) {
    this.open = state?.open || null;
    this.row = state?.row || null;
    this.lastPart = this.viewer.selected;
    if ( state?.shown ) this.showTab();
    this.host.refreshCard();
    if ( state?.scroll ) scrollCard( state.scroll );
    this.rowNode( this.row )?.scrollIntoView( { block: 'nearest' } );
  }

  // what an arrow or a jump button leads to, written on it (the tests read it): to = a part of the page's model;
  // mark = the landmark of a space or a joint painted on the bones;
  // whole = the card of a whole that is opened and lit; found = a thing in a layer ("layer") or a region
  // ("region") that is not loaded (opens = the whole that the other view opens, of which found is the first part)
  mark( go, target ) {
    if ( target.part ) go.dataset.to = target.part;
    else if ( target.mark ) go.dataset.mark = target.mark.id;
    else if ( target.card ) go.dataset.whole = target.card;
    else {
      go.dataset.found = target.found.id;
      go.dataset.where = target.found.near ? 'layer' : 'region';
      if ( target.whole ) go.dataset.opens = target.id;
    }
  }

  // A whole that has its own card (the carpal bones, the upper teeth, the iliopsoas): the card is opened, as its
  // row in the parts list opens it, and all its parts are lit and brought into view, the way the review shows
  // a group of parts: nothing selected, the parts in the selection blue, from a side they are seen from
  // (js/review_model.js); the other layers are faded as for a picked part. The card's back button leads back to
  // this row (coordinator, 2026-12-22). A layer of its parts that is switched off comes back on.
  // back: false for a whole opened from another view's row (openAsked): the way back is the browser's.
  openWhole( target, back = true ) {
    for ( const part of target.parts ) for ( const layer of this.viewer.layersOffOf?.( part ) || [] ) this.viewer.setLayerOff( layer, false );
    if ( ! this.host.openWhole?.( target.card, target.parts, back ) ) return false;
    this.lit = { card: target.card, parts: target.parts };
    this.sync();
    if ( ! this.seer ) this.seer = new ReviewModel( this.app, this.host );
    this.seer.deselect(); // the pivot's glide back to the model's middle would undo the framing
    this.host.startFraming?.();
    this.seer.frameWhole( target.parts );
    return true;
  }

  // go to the other part and open its Relations tab on the matching row
  jump( view, target ) {
    const from = this.cardId;
    // a thing the page has not loaded: the view that shows it is opened with it selected, as the part search does
    // (the one of this part's side, where that view has both)
    if ( target.found ) {
      const hit = { ...target.found, side: sideOf( this.viewer.selected ) };
      this.host.openFound?.( target.whole ? { ...hit, whole: target.id } : hit );
      return !! this.host.openFound;
    }
    if ( target.card ) return this.openWhole( target );
    if ( target.mark ) {
      // (a place that Core leaves out: All shows it, as for a row that Core leaves out below)
      if ( target.mark.card.depth !== 'core' && this.depth !== 'all' ) this.host.setSetting( 'depth', 'all' );
      return !! this.host.jumpToMark?.( target.mark.id );
    }
    // a part of a layer that is turned off: its layer comes back on with it, as the layer's own button would do
    // (coordinator, 2026-12-22: such a row has the arrow like any other, it does not say "not in 3D")
    for ( const layer of this.viewer.layersOffOf?.( target.part ) || [] ) this.viewer.setLayerOff( layer, false );
    if ( ! this.host.jumpTo( target.part ) ) return false;
    const id = contentPartId( target.part );
    const rows = this.index.relationsFor( id, 'all' );
    const hub = view.rel.type === 'articulates_at' ? view.rel.b : view.other;
    const facing = ( row ) => ( row.side === 'a' ? row.others : [ row.rel.a ] ).some( ( end ) => this.index.chain( end ).includes( from ) );
    // (the same stored row, seen from the other end; one row can stand for several stored ones)
    const match = rows.find( ( row ) => row.own !== view.own && row.rels.some( ( rel ) => view.rels.includes( rel ) ) )
      || rows.find( ( row ) => ( row.other === hub || row.rel.b === hub ) && row.own === target.id && facing( row ) )
      || rows.find( ( row ) => ( row.other === hub || row.rel.b === hub ) && facing( row ) )
      || rows.find( ( row ) => row.other === hub || row.rel.b === hub ) || null;
    this.lastPart = this.viewer.selected;
    this.open = match ? match.group : view.group;
    this.row = match ? match.rel.id : null;
    if ( match && match.depth !== 'core' && this.depth !== 'all' ) this.host.setSetting( 'depth', 'all' );
    this.showTab();
    this.host.refreshCard();
    const node = this.rowNode( this.row );
    node?.scrollIntoView( { block: 'nearest' } );
    node?.querySelector( '.rel-row-main' )?.focus( { preventScroll: true } );
    this.sync();
    return true;
  }

  // The model parts that share a joint with this card. A part of one side joins the parts of its own side, and at a
  // joint between the two the one of the other side (the parietal bones at the sagittal suture); a part in the middle
  // joins both of a pair (the fifth thoracic vertebra, the ribs of both sides).
  joining( id ) {
    const out = new Map(), own = this.viewer.selected, side = sideOf( own );
    const pair = side && this.index.relationsFor( id, this.depth ).some( ( { rel } ) => rel.type === 'articulates_at' && this.index.entity( rel.b )?.paired );
    for ( const bone of [ ...this.index.articulating( id, this.depth ), ...( pair ? [ id ] : [] ) ] ) {
      for ( const part of this.modelParts( bone ) ) {
        if ( part === own || ( side && bone !== id && sideOf( part ) && sideOf( part ) !== side ) ) continue;
        out.set( part, RELATION_COLOURS.joins );
      }
    }
    return out;
  }

  // Draw the open group on the model: the joining bones tinted, the attachment sites painted by
  // kind; the open row's place is always lit. Runs when something changed, never per frame.
  sync() {
    const part = this.shown() ? this.viewer.selected : null;
    let tints = null, paint = null;
    // a whole that a row opened is lit as long as its card is the one shown
    // (not under a review, which has the model for its questions; it is lit again when the review closes)
    if ( this.lit && this.card?.group !== this.lit.card ) this.lit = null;
    const lit = this.lit && ! document.body.classList.contains( 'reviewing' ) ? this.lit.parts : null;
    if ( lit ) tints = new Map( lit.map( ( id ) => [ id, BLUE ] ) );
    this.viewer.setLit?.( this.viewer._motionParts ? null : lit ); // (its Play shows the bones it moves: js/motion_ui.js)
    if ( part ) {
      const id = contentPartId( part );
      const views = this.index.relationsFor( id, this.depth );
      const open = views.find( ( view ) => view.rel.id === this.row && view.group === this.current );
      const place = open ? this.regionOf( this.placeOf( open ) ) : null;
      if ( this.onModel && this.current === 'joints' ) tints = this.joining( id );
      if ( this.onModel && this.current === 'muscles' && this.landmarks ) {
        const kinds = new Map();
        for ( const view of views ) {
          const region = view.group === 'muscles' ? this.regionOf( view.place ) : null;
          if ( ! region ) continue;
          if ( view.rel.type !== 'origin' && view.rel.type !== 'insertion' ) continue;
          const had = kinds.get( region );
          kinds.set( region, had && had !== view.rel.type ? 'both' : view.rel.type );
        }
        if ( kinds.size ) {
          const colours = new Map( [ ...kinds ].map( ( [ key, kind ] ) => [ key, RELATION_COLOURS[ kind ] ] ) );
          const ids = [ ...kinds.keys() ];
          if ( place && ! kinds.has( place ) ) ids.push( place );
          paint = { part, ids, colours, selected: place, kinds };
        }
      }
      if ( ! paint && place ) paint = { part, ids: [ place ], colours: null, selected: place, kinds: null };
    }
    const key = JSON.stringify( [ part, tints ? [ ...tints.keys() ] : null, paint ? [ paint.ids, paint.selected, paint.colours ? [ ...paint.colours.values() ] : null ] : null ] );
    // (a whole whose light Play took for its own colours is lit again when the motion is over)
    if ( key === this.painted && ! ( lit && ! this.viewer.tinted?.length ) ) return;
    this.painted = key;
    // (only what it tinted itself is cleared: its first call, a moment after the page opens, took the red and amber off
    // a muscle whose Play was already on)
    if ( tints || this.tinting ) this.viewer.setTints( tints );
    this.tinting = !! tints;
    this.paint = paint;
    const lm = this.landmarks;
    if ( lm ) { lm.relationPaint = paint; lm.sync(); }
  }
}

// a label in a given language (a row's title is also drawn in the other language)
function textOf( key, lang ) {
  return textIn( key, lang ) || t( key );
}
