import { getLang, t } from './i18n.js';
import { readJson } from './joined.js';
import { fetchRetry } from './net.js';

// A row, fact or tip with a langs list is shown only on a page in one of those languages (none = both).
export const langOk = ( row, lang = getLang() ) => ! row?.langs || ! lang || row.langs.includes( lang );

// Optional section content is loaded after the model's first frame.
// (a list of addresses: a region made of other regions, brief 64; its members' files joined)
async function read( url ) {
  if ( ! url ) return null;
  try {
    if ( Array.isArray( url ) ) return await readJson( url );
    const response = await fetchRetry( url, { cache: 'no-cache' } );
    return response.ok ? await response.json() : null;
  } catch { return null; }
}

// ---- renames (tools/ID-RULES.md, brief 06 B2) ----
// content/renames.json maps a retired or corrected id to the id now in use, also a landmark's whose card was
// joined to another's (tools/landmark_levels/one_card.py). Every reader of a stored id passes it through mapId:
// her notes (notes_store.js), her progress (store.js setRenames), the saved selection and select= links
// (main.js); or through nowId, below: label pages, marked pages, 3D pictures, the list of tests.
const isPlainObj = ( v ) => !! v && typeof v === 'object' && ! Array.isArray( v ) && ! ( v instanceof Uint8Array );
// { v: 1, renames: { old: new } } -> the table (an object), or null for anything else
export function parseRenames( d ) {
  if ( ! isPlainObj( d ) || d.v !== 1 || ! isPlainObj( d.renames ) ) return null;
  const t = {};
  for ( const k of Object.keys( d.renames ) ) if ( typeof d.renames[ k ] === 'string' && d.renames[ k ] ) t[ k ] = d.renames[ k ];
  return t;
}
// a part id through the table, chains followed; a chain longer than 20 steps (or a loop) leaves
// the id as it is
export function mapId( id, table ) {
  if ( ! isPlainObj( table ) ) return id;
  let x = id;
  for ( let i = 0; i < 20; i ++ ) {
    if ( ! Object.prototype.hasOwnProperty.call( table, x ) ) return x;
    x = table[ x ];
  }
  return Object.prototype.hasOwnProperty.call( table, x ) ? id : x;
}
// the table, fetched once per page; null when it could not be loaded (then nothing is renamed)
let renamesLoad = null;
export function loadRenames( url = 'content/renames.json' ) {
  if ( ! renamesLoad ) {
    renamesLoad = fetch( url, { cache: 'no-cache' } ).then( ( r ) => r.ok ? r.json() : null ).then( parseRenames, () => null );
    loaded.renames = undefined;
    renamesLoad.then( ( table ) => { loaded.renames = table; } );
  }
  return renamesLoad;
}
// the table once loaded (undefined before, null when it could not be loaded)
export const loaded = { renames: undefined, altNames: undefined, latin: undefined };
// an id that was stored on this device, as it is now. A question's id names its item after a colon
// ("mcq.identity:femur.head"), so each piece is looked up. What was stored stays as it was written.
export const nowId = ( id ) => ( typeof id === 'string' && loaded.renames ? id.split( ':' ).map( ( x ) => mapId( x, loaded.renames ) ).join( ':' ) : id );

export const contentPartId = ( id ) => id.replace( /_[rl]$/, '' );

// ---- alternate names ("còn gọi: …" / "also called: …", owner's rule 2026-12-16) ----
// content/alt_names.json: { v: 1, names: { id: { vi: [ names ], en: [ names ] } } } (the research file's
// { show, en_show } rows are read too). Each page shows only its own language's names under the main
// name, so nothing is mixed: the Vietnamese page "còn gọi: …", the English page "also called: …".
// A held name (a code, a Latin or eponym form, a disputed or one-source name) is not in the file.
const nameList = ( list ) => ( Array.isArray( list ) ? list : [] )
  .map( ( x ) => typeof x === 'string' ? x : x?.name ).filter( ( x ) => typeof x === 'string' && x.trim() );
// id -> { vi: [ names ], en: [ names ] }, or null for anything else
export function parseAltNames( d ) {
  if ( ! isPlainObj( d ) || d.v !== 1 || ! isPlainObj( d.names ) ) return null;
  const table = new Map();
  for ( const [ id, row ] of Object.entries( d.names ) ) {
    const vi = nameList( Array.isArray( row ) ? row : row?.show || row?.vi );
    const en = nameList( Array.isArray( row ) ? [] : row?.en_show || row?.en );
    if ( vi.length || en.length ) table.set( id, { vi: [ ...new Set( vi ) ], en: [ ...new Set( en ) ] } );
  }
  return table;
}
// the table, fetched once per page; null when it could not be loaded (then no card shows the line)
let altLoad = null;
export function loadAltNames( url = 'content/alt_names.json' ) {
  if ( ! altLoad ) {
    altLoad = fetch( url, { cache: 'no-cache' } ).then( ( r ) => r.ok ? r.json() : null ).then( parseAltNames, () => null );
    altLoad.then( ( table ) => { loaded.altNames = table; } );
  }
  return altLoad;
}
// the alternate names a card shows on this page: only the page language's own
export function akaOf( id, lang = getLang() ) {
  if ( ! id || ! loaded.altNames || ( lang !== 'vi' && lang !== 'en' ) ) return [];
  const row = loaded.altNames.get( id ) || loaded.altNames.get( contentPartId( id ) );
  return row?.[ lang ] || [];
}
// fills (or empties and hides) a "còn gọi: …" line for id
export function renderAka( el, id, label ) {
  if ( ! el ) return;
  const names = akaOf( id );
  el.textContent = names.length ? label + ': ' + names.join( '; ' ) : '';
  el.hidden = ! names.length;
  el.dataset.aka = names.length ? id : '';
}

// ---- the official Latin name ("Tên Latin: …", person 2026-12-17) ----
// content/latin_names.json (BUILT by tools/latin_names/build.py from Terminologia Anatomica 1998):
// { v: 1, names: { id: 'Foramen magnum' } }. Shown on both pages as its own labelled line ("Tên Latin: …"
// / "Latin: …"; person 2026-12-17 for Vietnamese, 2026-12-18 for English): the one place Latin stands
// in a page's view (the person's deliberate exception to the one-language rule). An id with no TA98
// term has no line.
export function parseLatinNames( d ) {
  if ( ! isPlainObj( d ) || d.v !== 1 || ! isPlainObj( d.names ) ) return null;
  const table = new Map();
  for ( const [ id, name ] of Object.entries( d.names ) ) if ( typeof name === 'string' && name.trim() ) table.set( id, name.trim() );
  return table;
}
let latinLoad = null;
export function loadLatinNames( url = 'content/latin_names.json' ) {
  if ( ! latinLoad ) {
    latinLoad = fetch( url, { cache: 'no-cache' } ).then( ( r ) => r.ok ? r.json() : null ).then( parseLatinNames, () => null );
    latinLoad.then( ( table ) => { loaded.latin = table; } );
  }
  return latinLoad;
}
// the Latin name of id on this page (Vietnamese or English); a mirrored landmark (id@part) and a sided
// part (femur_r) take their card's name
export function latinOf( id, lang = getLang() ) {
  if ( ! id || ( lang !== 'vi' && lang !== 'en' ) || ! loaded.latin ) return '';
  const base = String( id ).split( '@' )[ 0 ];
  return loaded.latin.get( base ) || loaded.latin.get( contentPartId( base ) ) || '';
}
// fills (or empties and hides) a "Tên Latin: …" / "Latin: …" line for id; the name itself is in italics
export function renderLatin( el, id ) {
  if ( ! el ) return;
  const name = latinOf( id );
  el.textContent = '';
  el.hidden = ! name;
  el.dataset.latin = name ? id : '';
  if ( ! name ) return;
  const i = document.createElement( 'i' );
  i.lang = 'la';
  i.textContent = name;
  el.append( t( 'latin_name' ) + ': ', i );
}

export function modelPartId( id, parts ) {
  if ( parts.has( id ) ) return id;
  return [ id + '_r', id + '_l' ].find( ( candidate ) => parts.has( candidate ) );
}

const allowedFact = ( fact ) => fact?.status === 'cross_checked';
// Vietnamese page: a mnemonic that only works in English (an English acronym or phrase) is not shown
const worksIn = ( tip, lang ) => ! ( lang === 'vi' && tip.origin?.type === 'circulating-en' );
const tipOrder = [ 'rule', 'name', 'analogy', 'do-it', 'clinical' ];
const indexById = ( rows ) => new Map( Array.isArray( rows ) ? rows.map( ( row ) => [ row.id, row ] ) : [] );

export class SectionContent {
  constructor( cards, facts, tips, sources ) {
    this.cards = indexById( cards?.cards );
    this.sources = indexById( sources?.sources );
    this.facts = indexById( facts?.facts );
    this.tips = tips?.parts || {};
    const muscles = Array.isArray( facts?.muscles ) ? facts.muscles : [];
    // (brief 57: a muscle's "disputed" note is never carried to the page)
    this.muscles = new Map( muscles.map( ( { disputed, ...muscle } ) => [ muscle.en, muscle ] ) );
    this.landmarksByPart = new Map();
    for ( const card of this.cards.values() ) {
      if ( card.type !== 'landmark' ) continue;
      if ( ! this.landmarksByPart.has( card.part ) ) this.landmarksByPart.set( card.part, [] );
      this.landmarksByPart.get( card.part ).push( card );
    }
  }

  cardForPart( id, groupCards ) {
    return this.cards.get( id ) || this.cards.get( contentPartId( id ) ) || this.cards.get( groupCards?.get( id ) );
  }

  draftName( id, groupCards ) {
    const card = this.cardForPart( id, groupCards );
    return card?.type === 'group' ? card.names?.members_vi_draft === true : card?.names?.vi_draft === true;
  }

  sentences( card, depth, lang = getLang() ) {
    const { core = [], extra = [] } = card?.text || {};
    return ( depth === 'all' ? [ ...core, ...extra ] : core ).filter( ( row ) => langOk( row, lang ) &&
      row.facts_in_text?.length && row.facts_in_text.every( ( id ) => allowedFact( this.facts.get( id ) ) && langOk( this.facts.get( id ), lang ) ) );
  }

  factLines( card, depth, lang = getLang() ) {
    return ( card?.facts || [] ).map( ( id ) => this.facts.get( id ) ).filter( ( fact ) =>
      allowedFact( fact ) && langOk( fact, lang ) && ( depth === 'all' || fact.depth === 'core' ) );
  }

  attachmentFacts( card, depth ) {
    return this.factLines( card, depth ).filter( ( fact ) => fact.kind === 'attachment' );
  }

  attachmentNames( card, depth ) {
    const names = new Set();
    for ( const { object } of this.attachmentFacts( card, depth ) ) {
      if ( ! object ) continue;
      const muscle = this.muscles.get( object.en );
      for ( const name of [ object.vi, object.en, muscle?.vi, ...( muscle?.vi_alt || [] ) ] ) {
        if ( name ) names.add( name );
      }
    }
    return [ ...names ];
  }

  // Keep each verified claim with the named site where it is filed.
  attachmentSites( cards, depth ) {
    return cards.filter( ( card ) => depth === 'all' || card.depth !== 'all' )
      .map( ( card ) => ( { card, facts: this.attachmentFacts( card, depth ) } ) )
      .filter( ( site ) => site.facts.length );
  }

  boneAttachments( part, depth ) {
    const sites = this.landmarksByPart.get( part ) || this.landmarksByPart.get( contentPartId( part ) ) || [];
    return this.attachmentSites( sites, depth );
  }

  containedAttachments( card, depth ) {
    const sites = [], seen = new Set( [ card.id ] );
    const visit = ( parent ) => {
      for ( const id of parent.contains || [] ) {
        if ( seen.has( id ) ) continue;
        seen.add( id );
        const child = this.cards.get( id );
        if ( ! child || ( child.depth === 'all' && depth !== 'all' ) ) continue;
        sites.push( child );
        visit( child );
      }
    };
    visit( card );
    return this.attachmentSites( sites, depth );
  }

  tipLines( card, crude, lang ) {
    const entry = card && this.tips[ card.id ];
    const checked = ( entry?.tips || [] ).filter( ( tip ) => tip.checked?.status === 'checked' && ! tip.fixed_line && worksIn( tip, lang ) &&
      ( ! lang || ( ( ! tip.langs || tip.langs.includes( lang ) ) && tip.text?.[ lang ]?.trim() ) ) );
    const clean = checked.filter( ( tip ) => tip.rating === 'clean' );
    clean.sort( ( a, b ) => tipOrder.indexOf( a.kind ) - tipOrder.indexOf( b.kind ) );
    const twins = new Set( clean.map( ( tip ) => tip.id ) );
    // a rude tip shows with the crude switch on: beside its clean twin, or alone when it has none
    // (a real rude tip with no clean version)
    const rated = crude ? checked.filter( ( tip ) =>
      ( tip.rating === 'crude' || tip.rating === 'cheeky' ) && ( tip.twin ? twins.has( tip.twin ) : true ) ) : [];
    return { noRule: entry?.no_rule_line === true, tips: [ ...clean, ...rated ] };
  }
}

export async function loadSectionContent( section ) {
  // the tips' sources sit beside the section folder (content/sources.json)
  const sourcesUrl = section.sourcesUrl || section.tipsUrl?.replace( /[^/]+\/[^/]+$/, 'sources.json' );
  const files = await Promise.all( [ section.cardsUrl, section.factsUrl, section.tipsUrl, sourcesUrl ].map( read ) );
  return new SectionContent( ...files );
}

// ---- Relations ("Liên quan"): every part's links to the other layers of the body ----
// A pack's entities.json and relations.json (content/<pack>/), read after the first frame. One
// stored row a -> b is filed under both ends and under each end's parents (a landmark's bone, a
// bone's group), so it shows on both cards. A row lifted from a fact takes the fact's text and
// status; only cross-checked rows are ever listed (disputed ones are hidden, brief 57).
export const RELATION_GROUPS = [ 'attachments', 'joints', 'ligaments', 'muscles', 'beneath', 'nerves', 'vessels', 'spaces', 'clinical' ];
// (a place on the body surface, "Sờ trên cơ thể", is listed with the clinical rows: it is applied anatomy)
const GROUP_OF_LAYER = { bone: 'joints', joint: 'joints', ligament: 'ligaments', muscle: 'muscles', nerve: 'nerves',
  vessel: 'vessels', space: 'spaces', organ: 'spaces', surface: 'clinical', clinical: 'clinical' };
// the groups whose rows come with a layer of their own; joints, spaces and clinical rows are written with the bones
const LAYER_OF_GROUP = { ligaments: 'ligament', muscles: 'muscle', nerves: 'nerve', vessels: 'vessel' };
const shownStatus = ( status ) => status === 'cross_checked';

// The group a row stands in on a card: that of the far end's layer; where the card's muscle or ligament is attached
// (a bone, or the pubic symphysis) is its attachments. The bone it only runs on or lies next to is not. What runs
// beneath a retinaculum has a heading of its own on both cards: it is not attached there, and the median nerve does
// not supply the strap over it.
const ATTACHED = new Set( [ 'origin', 'insertion', 'attaches_to' ] );
const groupOn = ( type, side, far ) => ( type === 'passes_under' ? 'beneath' : side === 'a' && ATTACHED.has( type ) ? 'attachments' : GROUP_OF_LAYER[ far ] );

export class RelationIndex {
  // types: relation_types.json; entities, relations: the pack's files; cards, facts: Maps of the
  // section's content (may be empty); tips: its tips by part, or a list of such tables (one of each pack);
  // parts: the model's part defs (manifest.parts)
  constructor( { types, entities, relations, cards = new Map(), facts = new Map(), tips = {}, parts = [], packId = null } ) {
    this.types = types?.types || {};
    this.layers = types?.layers || [];
    // a far end that names a whole the app shows as several parts or under another id: id -> { card, parts }
    // (relation_types.json "wholes"; js/feat_relations.js wholeOf)
    this.wholes = types?.wholes || {};
    this.packId = packId;
    this.facts = facts;
    this.entities = new Map();
    this.parents = new Map(); // id -> [ parent ids ] (a landmark's bone, a member's group)
    const put = ( id, row ) => { this.entities.set( id, { id, ...row } ); };
    for ( const def of parts ) {
      const id = contentPartId( def.id );
      if ( ! this.entities.has( id ) ) put( id, { layer: 'bone', names: { vi: def.vi, en: def.en }, model: true } );
    }
    for ( const card of cards.values() ) {
      if ( card.type === 'bone' || card.type === 'group' ) {
        put( card.id, { layer: 'bone', names: card.names, model: this.entities.get( card.id )?.model === true, group: card.type === 'group' } );
      } else if ( card.type === 'landmark' ) {
        // (a joint and a space are painted as a landmark of a bone, tools/joint_marks, but are no place of that bone)
        const kind = /^(joint|space)\./.exec( card.id )?.[ 1 ];
        put( card.id, kind ? { layer: kind, names: card.names } : { layer: 'bone', names: card.names, part: card.part, landmark: true, depth: card.depth } );
      }
    }
    // (a row that names a thing of another pack, "external", tools/relations/names.py: where that pack is loaded too,
    // its card says it)
    const carded = new Set( [ ...cards.values() ].filter( ( card ) => [ 'bone', 'group', 'landmark' ].includes( card.type ) ).map( ( card ) => card.id ) );
    for ( const row of entities?.entities || [] ) {
      if ( row.external === true && carded.has( row.id ) ) continue;
      if ( row.card ) {
        const known = this.entities.get( row.id );
        if ( known ) Object.assign( known, { layer: row.layer || known.layer, members: row.members || known.members } );
        continue;
      }
      put( row.id, { ...row, part: row.part || row.part_of || null, names: row.names || {} } );
    }
    for ( const entity of this.entities.values() ) {
      if ( entity.part ) this.parents.set( entity.id, [ entity.part ] );
    }
    for ( const entity of this.entities.values() ) {
      for ( const member of entity.members || [] ) {
        this.parents.set( member, [ ...( this.parents.get( member ) || [] ), entity.id ] );
      }
    }
    // What is said of several things together stands on the card of each of them:
    //   a set that is not a card: its members (two processes of two bones make the zygomatic arch; the spinous
    //   processes of T2 to T5, where the rhomboid major arises; the intercostal nerves 7 to 11)
    //   a whole that the app shows as several parts (types.wholes: the quadriceps): only a row that says so ("each":
    //   true), for not all that is said of a whole is true of each part (the sacroiliac ligaments)
    // On the card of a part it stands at the member that is on that part. part id -> [ { set, member, each } ]
    this.sets = new Map();
    const add = ( part, row ) => {
      const list = this.sets.get( part ) || [];
      if ( ! list.some( ( one ) => one.set === row.set ) ) list.push( row );
      this.sets.set( part, list );
    };
    for ( const entity of this.entities.values() ) {
      if ( ! this.isSet( entity.id ) ) continue;
      for ( const member of this.membersOf( entity.id ) ) add( this.entities.get( member )?.part || member, { set: entity.id, member } );
    }
    for ( const [ id, { parts: list } ] of Object.entries( this.wholes ) ) for ( const part of list || [] ) add( part, { set: id, member: part, each: true } );
    // tips that cover a relation: a tip's refers_to names the relation or the fact it came from
    this.tipsByRef = new Map();
    for ( const [ key, entry ] of [ tips ].flat().flatMap( ( table ) => Object.entries( table || {} ) ) ) {
      for ( const tip of entry?.tips || [] ) {
        if ( tip.checked?.status !== 'checked' || tip.fixed_line ) continue;
        for ( const ref of tip.refers_to || [] ) {
          if ( ! this.tipsByRef.has( ref ) ) this.tipsByRef.set( ref, [] );
          this.tipsByRef.get( ref ).push( { ...tip, home: key } );
        }
      }
    }
    this.rows = [];
    this.byEntity = new Map();
    this.byJoint = new Map();
    for ( const row of relations?.relations || [] ) {
      const type = this.types[ row.type ];
      const fact = row.fact ? facts.get( row.fact ) : null;
      const status = row.fact ? fact?.status : row.status;
      if ( ! type || ! shownStatus( status ) || ! this.entities.has( row.a ) || ! this.entities.has( row.b ) ) continue;
      const rel = { ...row, status, text: row.fact ? fact.text : row.text, depth: row.depth === 'core' ? 'core' : 'extra' };
      // a row lifted from an English-only (or Vietnamese-only) fact is shown on that page only
      if ( row.fact && fact?.langs && ! row.langs ) rel.langs = fact.langs;
      this.rows.push( rel );
      const filed = new Set();
      for ( const end of [ row.a, row.b ] ) {
        for ( const id of this.chain( end ) ) {
          if ( filed.has( id ) ) continue;
          filed.add( id );
          if ( ! this.byEntity.has( id ) ) this.byEntity.set( id, [] );
          this.byEntity.get( id ).push( rel );
        }
      }
      if ( row.type === 'articulates_at' ) {
        if ( ! this.byJoint.has( row.b ) ) this.byJoint.set( row.b, [] );
        this.byJoint.get( row.b ).push( rel );
      }
    }
    this.cache = new Map();
  }

  // an entity and everything it belongs to (a landmark, its bone, the bone's group)
  chain( id ) {
    const out = [ id ];
    for ( let i = 0; i < out.length; i++ ) {
      for ( const parent of this.parents.get( out[ i ] ) || [] ) if ( ! out.includes( parent ) ) out.push( parent );
    }
    return out;
  }

  entity( id ) { return this.entities.get( id ) || null; }

  // a set of things that has no card of its own, and what it is made of (a set can hold a set: the upper teeth)
  isSet( id ) { const entity = this.entities.get( id ); return !! entity?.members && ! entity.group; }

  membersOf( id, seen = new Set() ) {
    if ( seen.has( id ) ) return [];
    seen.add( id );
    return this.isSet( id ) ? this.entities.get( id ).members.flatMap( ( member ) => this.membersOf( member, seen ) ) : [ id ];
  }

  // of rows of one muscle (ligament, ...): true when another one of the same kind names a set that holds this one's far
  // end ("T7 to T12" and the spinous process of T8): the place is not told twice
  within( rel, others ) {
    return others.some( ( one ) => one !== rel && one.type === rel.type && one.a === rel.a && one.b !== rel.b && this.isSet( one.b ) && this.membersOf( one.b ).includes( rel.b ) );
  }

  // the bone (a part of some model) an entity sits on: itself, or the bone of a landmark
  boneOf( id ) {
    const entity = this.entities.get( id );
    if ( ! entity || entity.layer === 'joint' ) return null;
    return entity.part || ( entity.layer === 'bone' || entity.landmark ? id : null );
  }

  name( id, lang ) {
    const names = this.entities.get( id )?.names || {};
    return names[ lang ] || names.en || '';
  }

  // The other members of a joint for one row: the bones the fact names (with), else every
  // other bone that points at the same joint.
  others( rel ) {
    if ( rel.type !== 'articulates_at' ) return [];
    if ( Array.isArray( rel.with ) ) return rel.with.slice();
    const mine = this.boneOf( rel.a );
    const out = [];
    for ( const other of this.byJoint.get( rel.b ) || [] ) {
      if ( langOk( other ) && this.boneOf( other.a ) !== mine && ! out.includes( other.a ) ) out.push( other.a );
    }
    return out;
  }

  // The rows of a card (a bone, a landmark, a group, a muscle ...), one view per stored row:
  // { rel, side ('a' | 'b'), own (the row's end on this side), at (own, or its member on this card
  //   when own is a set or a whole), place (at, when it is a part of the card and not the card
  //   itself), other (the far end), others (for a joint: the facing bones), group, depth (of the
  //   row on THIS card) }. depth 'core' lists core rows only.
  relationsFor( id, depth = 'all' ) {
    const lang = getLang();
    const key = id + '|' + depth + '|' + lang;
    if ( this.cache.has( key ) ) return this.cache.get( key );
    const views = [];
    // a member of a group also lists what is said of the whole group (a fracture of "the toes"),
    // and a part what is said of a set it is part of (the zygomatic arch, the ribs 5 to 12)
    const sets = this.sets.get( id ) || [];
    const groups = [ ...( this.parents.get( id ) || [] ).filter( ( parent ) => this.entities.get( parent )?.group ),
      ...sets.map( ( row ) => row.set ) ];
    const rows = [ ...( this.byEntity.get( id ) || [] ) ];
    for ( const group of groups ) {
      const each = sets.find( ( row ) => row.set === group )?.each;
      for ( const rel of this.byEntity.get( group ) || [] ) {
        if ( ( rel.a === group || rel.b === group ) && ( ! each || rel.each === true ) && ! rows.includes( rel ) ) rows.push( rel );
      }
    }
    for ( const rel of rows ) {
      if ( ! langOk( rel, lang ) ) continue;
      // an end is on this card when it is the card's thing or a place on it, or the very group or set the card is a part
      // of. Another member of that group is not (2026-12-22: the pyramidalis and the linea alba are both parts of the
      // abdominal wall, so the linea alba's card said "insertion: linea alba" in place of "pyramidalis")
      const here = ( end ) => groups.includes( end ) || this.chain( end ).includes( id );
      const onA = here( rel.a ), onB = here( rel.b );
      if ( ! onA && ! onB ) continue;
      // a row inside one card (both ends on it) is listed once, from its a end; so is what forms a space that is on this
      // bone (the tarsal sinus of the calcaneus): "tarsal sinus: helps form · talar sulcus (talus)", not the other way
      const side = onA || ( rel.type === 'forms' && rel.b !== id ) ? 'a' : 'b';
      const own = rel[ side ], other = rel[ side === 'a' ? 'b' : 'a' ];
      const group = groupOn( rel.type, side, this.entities.get( other ).layer );
      if ( ! group ) continue;
      const at = sets.find( ( row ) => row.set === own )?.member || own;
      // What a muscle or a ligament is itself attached to is the first thing the textbook teaches about it: Core on its
      // own card, whatever depth the same row has on the bone's card or on a group's (coordinator, 2026-12-22).
      const itself = group === 'attachments' && ( at === id || this.entities.get( at ).part === id );
      const deep = itself ? 'core' : rel.depth;
      if ( depth !== 'all' && deep !== 'core' ) continue;
      // a place is a landmark of this card; a member of a group card is a place too; a set's
      // place is its member on this bone
      const place = at !== id && ! groups.includes( at ) ? at : null;
      // (on a group's own card its members do not face it: the finger bones' joints lie between them)
      const others = side === 'a' ? this.others( rel ).filter( ( far ) => ! this.chain( far ).includes( id ) ) : [];
      views.push( { rel, side, own, at, place, other, others, group, depth: deep } );
    }
    const merged = this.merge( views, this.entities.get( id )?.group === true );
    // where a muscle arises, then where it inserts, as the textbook tells it (the rows come in the order of the packs);
    // and on a retinaculum's card what runs beneath it from one side to the other (the rows say their place)
    const last = ( view ) => view.group === 'beneath' && view.side === 'b' ? view.rel.order || 0 : Number( view.group === 'attachments' && view.rel.type === 'insertion' );
    merged.sort( ( one, two ) => last( one ) - last( two ) );
    this.cache.set( key, merged );
    return merged;
  }

  // One row per thing on a card: a joint reached through several surfaces of the bone is ONE row
  // that lists the surfaces (places); the same checked sentence (one fact, or one clinical text)
  // is never shown twice; one clinical heading (place) is one row; two packs that each say how the same two things
  // are related (the clavicle's own row and the conoid ligament's) are one row with both sentences, also when one of
  // them says it of a set (the psoas arises from the transverse processes of L1 to L5: on L3's card one row, and on
  // the muscle's card the row of L3 alone goes with the set's). On a group's card a muscle that reaches
  // several of its bones (the four smaller toes) is one row that lists them. view.rels holds every stored
  // row the view stands for (the first is view.rel); view.places every place.
  merge( views, onGroup = false ) {
    const out = [], byKey = new Map();
    for ( const view of views ) {
      view.rels = [ view.rel ];
      view.places = view.place ? [ view.place ] : [];
      const { rel } = view;
      const key = rel.type === 'articulates_at' && view.side === 'a' ? 'joint|' + rel.b
        : rel.type === 'clinical' ? 'clinical|' + view.other + '|' + ( rel.fact || rel.text?.en || rel.id )
        : onGroup ? [ rel.type, view.side, view.other, rel.fact || rel.id ].join( '|' )
        : [ rel.type, view.side, view.at, view.other ].join( '|' );
      const first = key ? byKey.get( key ) : null;
      if ( ! first ) {
        if ( key ) byKey.set( key, view );
        out.push( view );
        continue;
      }
      first.rels.push( rel );
      if ( first.rel.depth !== 'core' && rel.depth === 'core' ) first.rel = rel; // (core when one of its stored rows is)
      if ( view.depth === 'core' ) first.depth = 'core';
      if ( view.place && ! first.places.includes( view.place ) ) first.places.push( view.place );
      for ( const other of view.others ) if ( ! first.others.includes( other ) ) first.others.push( other );
      if ( ! first.place && first.places.length ) first.place = first.places[ 0 ];
    }
    for ( const view of onGroup ? [] : [ ...out ] ) {
      const range = view.side === 'a' && out.find( ( one ) => one !== view && one.side === 'a' && one.at === view.at && view.rels.every( ( rel ) => this.within( rel, one.rels ) ) );
      if ( ! range ) continue;
      range.rels.push( ...view.rels );
      if ( view.depth === 'core' ) range.depth = 'core';
      out.splice( out.indexOf( view ), 1 );
    }
    // one heading once: the clinical rows on a card are headed by their place, so every clinical
    // note at one place (a fracture of the neck of the femur, and the same in the elderly) is ONE
    // row under that place's name; each note is kept as its own checked sentence (view.rels)
    const rows = [], byPlace = new Map();
    for ( const view of out ) {
      const key = view.rel.type === 'clinical' && view.side === 'b' ? view.place || view.own : null;
      const first = key ? byPlace.get( key ) : null;
      if ( ! first ) {
        if ( key ) byPlace.set( key, view );
        rows.push( view );
        continue;
      }
      for ( const rel of view.rels ) if ( ! first.rels.includes( rel ) ) first.rels.push( rel );
      if ( first.rel.depth !== 'core' && view.rel.depth === 'core' ) first.rel = view.rel;
      if ( view.depth === 'core' ) first.depth = 'core';
      for ( const place of view.places ) if ( ! first.places.includes( place ) ) first.places.push( place );
      for ( const other of view.others ) if ( ! first.others.includes( other ) ) first.others.push( other );
    }
    return rows;
  }

  // the tips of every stored row a view stands for
  tipsForView( view, lang, crude ) {
    const seen = new Set(), out = [];
    for ( const rel of view.rels || [ view.rel ] ) {
      for ( const tip of this.tipsFor( rel, lang, crude ) ) if ( ! seen.has( tip.id ) ) { seen.add( tip.id ); out.push( tip ); }
    }
    return out;
  }

  // The groups a card can have rows in at all, by the closed list of relation types (relation_types.json: the
  // layers each end may have). Only a muscle or a ligament is attached somewhere: an artery's card has no
  // "Attachments" to come later (coordinator, 2026-12-22).
  groupsFor( id ) {
    const layer = this.entities.get( id )?.layer, out = new Set();
    for ( const [ type, { a = [], b = [] } ] of Object.entries( this.types ) ) {
      if ( a.includes( layer ) ) for ( const far of b ) out.add( groupOn( type, 'a', far ) );
      if ( b.includes( layer ) ) for ( const far of a ) out.add( groupOn( type, 'b', far ) );
    }
    out.delete( 'beneath' ); // (most muscles run beneath no strap: nothing "comes later" there)
    const has = this.counts( id, 'all' );
    // A heading without rows "comes later" only while the part's region has no such layer yet (coordinator, 2026-12-28):
    // the talus said that of its nerves with the nerves of the leg in the app, and every bone of its attachments.
    const live = this.layersAt( id );
    return RELATION_GROUPS.filter( ( group ) => has[ group ] || ( ( ! out.size || out.has( group ) ) && ( ! live || ( LAYER_OF_GROUP[ group ] && ! live.has( LAYER_OF_GROUP[ group ] ) ) ) ) );
  }
  // the layers that the region of a card's part has in the app (a group of parts: those of its first part); null: not known
  layersAt( id ) {
    if ( ! this.live ) return null;
    const own = this.live.get( id ) || this.live.get( this.entities.get( id )?.part );
    if ( own ) return own;
    for ( const [ part, layers ] of this.live ) if ( ( this.parents.get( part ) || [] ).includes( id ) ) return layers;
    return new Set( [ ...this.live.values() ].flatMap( ( layers ) => [ ...layers ] ) ); // (a group of groups, the teeth of a jaw)
  }

  // { joints: n, ... } and total, for the current depth
  counts( id, depth ) {
    const out = { total: 0 };
    for ( const group of RELATION_GROUPS ) out[ group ] = 0;
    for ( const view of this.relationsFor( id, depth ) ) { out[ view.group ] ++; out.total ++; }
    return out;
  }

  // the bones (content ids) that share a joint with this card
  articulating( id, depth = 'all' ) {
    const out = new Set();
    for ( const view of this.relationsFor( id, depth ) ) {
      if ( view.rel.type !== 'articulates_at' ) continue;
      for ( const other of view.side === 'a' ? view.others : [ view.rel.a ] ) {
        const bone = this.boneOf( other );
        if ( bone && bone !== id ) out.add( bone );
      }
    }
    return [ ...out ];
  }

  // every other shown row of the same hub (a muscle's or ligament's other ends, a joint's other bones), in the page's
  // language (2026-12-28: rectus abdominis arises from the pubis in English books, from the xiphoid process in Vietnamese ones)
  siblings( view ) {
    const hub = view.side === 'b' ? view.rel.a : view.rel.type === 'articulates_at' ? view.rel.b : null;
    if ( ! hub ) return [];
    const said = view.rels || [ view.rel ], rows = ( this.byEntity.get( hub ) || [] ).filter( ( rel ) => ( rel.a === hub || rel.b === hub ) && langOk( rel ) );
    return rows.filter( ( rel ) => ! said.includes( rel ) && ! this.within( rel, rows ) );
  }

  tipsFor( rel, lang, crude ) {
    const seen = new Set(), tips = [];
    for ( const ref of [ rel.id, rel.fact, ...( rel.more_facts || [] ) ] ) {
      for ( const tip of this.tipsByRef.get( ref ) || [] ) {
        if ( seen.has( tip.id ) ) continue;
        if ( ! worksIn( tip, lang ) ) continue;
        if ( lang && ! ( ( ! tip.langs || tip.langs.includes( lang ) ) && tip.text?.[ lang ]?.trim() ) ) continue;
        seen.add( tip.id );
        tips.push( tip );
      }
    }
    const clean = tips.filter( ( tip ) => tip.rating === 'clean' );
    const ids = new Set( clean.map( ( tip ) => tip.id ) );
    const rated = crude ? tips.filter( ( tip ) => tip.rating !== 'clean' && ids.has( tip.twin ) ) : [];
    return [ ...clean, ...rated ];
  }
}

// The names and rows of several packs together (each { entities, relations }: lists). A thing one pack names as another
// pack's (external: true, the ribcage's costovertebral joints owned by the spine) yields to that pack's own row. A
// row that two packs hold is listed once: the first one's, and as a core row when it is one in either (a muscle's
// origin, which the pack of the bone calls a detail of the bone).
export function joinPacks( packs ) {
  const held = new Set( packs.flatMap( ( pack ) => pack.entities ).filter( ( e ) => e.external !== true ).map( ( e ) => e.id ) );
  const entities = new Map(), relations = new Map();
  for ( const e of packs.flatMap( ( pack ) => pack.entities ) ) if ( ! ( e.external === true && held.has( e.id ) ) && ! entities.has( e.id ) ) entities.set( e.id, e );
  for ( const r of packs.flatMap( ( pack ) => pack.relations ) ) {
    const known = relations.get( r.id );
    if ( ! known ) relations.set( r.id, r );
    else if ( r.depth === 'core' && known.depth !== 'core' ) relations.set( r.id, { ...known, depth: 'core' } );
  }
  return { entities: { entities: [ ...entities.values() ] }, relations: { relations: [ ...relations.values() ] } };
}

// packs.json lists the packs; a section whose id is listed has relations. Null when it has none (or a file is
// missing): the page then works as before.
// The rows of a card are the same whatever the view shows (2026-12-22). A muscle's nerve is said by the nerves' pack:
// while the nerves were off, the muscle's card left the row out and called the heading "coming later". So the packs
// of the view's regions are read whatever layers of them are on, and content/relations_across.json for the few rows
// that packs of other regions have (tools/relations/across.mjs: the muscle's origin on the sacrum). What a row leads
// to opens with its layer or its region (js/feat_relations.js reach).
// Brief 64: a region made of other regions has its members' relations together.
// near: the ids of the packs of the view's regions, every layer of them (js/mix.js membersOf)
// layersOf( part id ): the layers that the part's region has in the app (js/mix.js layersOf)
export async function loadRelations( section, { content = null, parts = [], near = [], layersOf = null } = {} ) {
  const list = await read( section.packsUrl || 'content/packs.json' );
  const own = section.members ? section.members.map( ( member ) => member.id ) : [ section.id ];
  const wanted = ( list?.packs || [] ).filter( ( entry ) => entry.url && ( own.includes( entry.id ) || near.includes( entry.id ) ) );
  if ( ! wanted.some( ( entry ) => own.includes( entry.id ) ) ) return null;
  const load = async ( entry ) => {
    const pack = await read( entry.url );
    if ( ! pack?.files?.relations || pack.features?.relations !== true ) return null;
    const want = ( name ) => pack.files[ name ] ? read( entry.url.replace( /[^/]+$/, '' ) + pack.files[ name ] ) : null;
    // a section with its own card content has the cards, facts and tips of its own packs already
    const mine = own.includes( entry.id ), had = mine && !! content;
    const [ relations, entities, facts, tips ] = await Promise.all( [ want( 'relations' ), want( 'entities' ), had ? null : want( 'facts' ), had ? null : want( 'tips' ) ] );
    if ( ! relations ) return null;
    // (the packs of the bones name their own bones and places on their cards alone)
    const named = new Set( ( entities?.entities || [] ).filter( ( row ) => ! row.card ).map( ( row ) => row.id ) );
    const cards = ! mine && relations.relations?.some( ( row ) => [ row.a, row.b, ...( row.with || [] ) ].some( ( id ) => ! named.has( id ) ) ) ? await want( 'cards' ) : null;
    return { ...tables( { relations, entities, facts, tips, cards } ), id: entry.id, pack };
  };
  const tables = ( { relations, entities, facts, tips, cards } ) => ( { relations: relations?.relations || [], entities: entities?.entities || [], facts: facts?.facts || [], tips: tips?.parts, cards: cards?.cards || [] } );
  const [ types, sources, across, ...packs ] = await Promise.all( [ read( section.relationTypesUrl || 'content/relation_types.json' ), content ? null : read( 'content/sources.json' ),
    near.length ? read( 'content/relations_across.json' ) : null, ...wanted.map( load ) ] );
  const loaded = packs.filter( Boolean );
  const first = own.map( ( id ) => loaded.find( ( row ) => row.id === id ) ).find( Boolean );
  if ( ! first || ! types ) return null;
  if ( across ) loaded.push( tables( { relations: across, entities: across, facts: across, tips: across.tips } ) );
  // (what the view itself holds counts before what another pack says of the same thing)
  const cards = new Map( content?.cards || [] ), facts = new Map( content?.facts || [] );
  for ( const card of loaded.flatMap( ( row ) => row.cards ) ) if ( ! cards.has( card.id ) ) cards.set( card.id, card );
  for ( const fact of loaded.flatMap( ( row ) => row.facts ) ) if ( ! facts.has( fact.id ) ) facts.set( fact.id, fact );
  const index = new RelationIndex( { types, cards, facts, parts, packId: section.id, ...joinPacks( loaded ), tips: [ content?.tips, ...loaded.map( ( row ) => row.tips ) ] } );
  if ( layersOf ) index.live = new Map( parts.map( ( def ) => [ contentPartId( def.id ), new Set( layersOf( def.id ) ) ] ) );
  index.sources = content?.sources || indexById( sources?.sources );
  index.pack = section.members ? { ...first.pack, id: section.id, section: section.id, label: section.label } : first.pack;
  return index;
}
