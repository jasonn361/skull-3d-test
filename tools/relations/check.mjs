// The Relations check (coordinator, 2026-12-22: "Add a check that no Relations row says 'not in 3D' for a part the
// app has"). A row of the Relations tab leads to its far end with an arrow, or says "Chưa có 3D". This goes through
// every row of every card, with the app's own reading of the files (js/content.js RelationIndex, js/find_index.js)
// and no page. It fails when:
//   - a row's far end is in 3D in the app and the page cannot know it: a part of a model, or a place on one, that
//     the part search's list lacks (content/index.json, content/textbook_regions.json). In a view that has not
//     loaded that model, the row would say "not in 3D"
//   - a row's far end is not in the app under its id, but a thing of the app has its name (Vietnamese, English,
//     "còn gọi" or Latin): the same thing under another id. Give the row the app's id, or list the end under
//     "wholes" in content/relation_types.json
//   - "wholes" is not true: a whole no row names, a part the app does not have, a card that is not a group of the
//     parts list with just these parts (and those the entry names under "without"), a card with another name than the
//     row, or a group card that is not used
//   - a row names bones it is not about: a joint row that would list every bone of a joint that many share ("rib V
//     articulates with rib I"), its own bone, or a bone the pack has no name for; a muscle, a joint or a neighbour
//     said of a whole group, which then stands on the card of every bone of it ("inserts on" all five metatarsals)
//   - a row is left out without a word: its pack has no name for one of its ends, so a view with that pack and
//     without the one that has the thing does not list it (tools/relations/names.py writes the names)
//   - a part is filed under another layer than its own, so its rows stand under the wrong heading
//   - a muscle or a ligament leaves one of its own attachments, or a muscle its nerve, to "Đầy đủ": on its own card they
//     are Core
//   - a joint that is Core on a bone's card names a bone it joins only under "Đầy đủ" (T8 with rib IX, without rib VIII)
//   - a joint is on the card of one of its bones only: the first metacarpal meets the trapezium, whose card says nothing
//     of it (rows that only one vertebra of a kind had, as a model for the others, left the others without)
//   - a joint that is painted on a bone is not on that bone's card (23 were not: the joint of a rib with its cartilage,
//     the joints within the wrist, those of the toes, seven in the skull)
//   - a row's ends are not of the layers its type is for (content/relation_types.json), or a row says "each" of a thing
//     that is no whole with parts there
//   - a muscle has a checked origin, insertion or nerve and no row for it, or stands on other vertebrae and ribs than the
//     table says (muscles.py --check); a ligament has a checked attachment and no row; a bone's checked fact says a muscle
//     arises there, and no row stands on it
//   - a practice question "Which bone does ... arise from?" has a right answer that no row gives, or a wrong choice that a
//     row says is right too (tools/soft_questions/build.py makes them from the rows: run it for the muscle's pack)
//   - a card names itself as the far end of one of its rows ("linea alba: insertion of linea alba", which was the
//     pyramidalis' row: js/content.js relationsFor chose the wrong end where both are parts of one group)
//   - a card lists the same two things twice, or painted.py --check or names.py --check finds something to write
//   - any of it in one language only: every card is read in Vietnamese and in English (a row may be there for one of them)
//   - a card's rows depend on what the view shows (a muscle without its nerve while the nerves are off): read as the
//     page reads them (js/content.js loadRelations), each view of each region must give a card the rows that the
//     whole app has for it; content/relations_across.json is what across.mjs makes of the packs
//     node tools/relations/check.mjs        exit 0 pass / 1 fail; last line "RELATIONS: PASS|FAIL"
//     node tools/relations/check.mjs -v     also lists what the app does not have in 3D yet, by layer
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { RelationIndex, contentPartId, langOk, loadRelations, loadSectionContent } from '../../js/content.js';
import { FindIndex } from '../../js/find_index.js';
import { ROOT, read, has, reg, regionOf, defs, parts, cards, facts, groups, packs, painted, paintedOn, types, index, languages } from './app.mjs';
import { FILE, across, bases, membersOf, saidWith, textOf } from './across.mjs';

const problems = [];
const bad = ( s ) => problems.push( s );

// Two different things that share a name, by the far end's id: the thing of the app with that name, and why it is
// not the same.
const NOT_THE_SAME = {
};

// A painted joint that a bone's card names in another way: joint -> bone -> the joint of its row. The first metacarpal's
// joint with the wrist is the thumb's own; the first sacral vertebra meets L5 at the lumbosacral joint (its disc and its
// two facet joints).
const CALLED = {
  'joint.carpometacarpal': { metacarpal_1: 'joint.carpometacarpal_thumb' },
  'joint.intervertebral': { sacrum: 'joint.lumbosacral' },
  'joint.facet': { sacrum: 'joint.lumbosacral' },
};
// A ligament that is part of the muscles' model: the lower edge of the external oblique's aponeurosis.
const FILED = { 'muscle.inguinal_ligament': 'ligament' };
// A ligament that ends on nothing: a ring of the hip capsule's own fibres.
const NO_END = new Set( [ 'lig.zona_orbicularis' ] );
// Painted as the joints are, and none: the cleft between the petrous part of the temporal bone and the occipital bone.
const NO_JOINT = new Set( [ 'joint.petro_occipital_fissure' ] );

// ---- what the page knows of the parts it has not loaded: the part search's list
const tableOf = ( file ) => new Map( Object.entries( read( file ).names || {} ) );
const files = { index: () => read( 'content/index.json' ), book: () => read( 'content/textbook_regions.json' ),
  alt: () => tableOf( 'content/alt_names.json' ), latin: () => tableOf( 'content/latin_names.json' ), short: () => null };
const find = new FindIndex( { registry: reg, read: ( what ) => files[ what ]() } );
await find.load();
const NOWHERE = { packs: new Set(), regions: [] };
const listed = ( id ) => !! find.hit( id, NOWHERE );

// ---- a far end, as js/feat_relations.js asks about it: itself, the part a place is on, a whole's parts
const wholes = types.wholes || {};
const wholeParts = ( id, on = new Set() ) => {
  if ( on.has( id ) ) return [];
  on.add( id );
  const list = wholes[ id ]?.parts || index.entity( id )?.members || [];
  return list.length ? list.flatMap( ( x ) => wholeParts( x, on ) ) : [ id ];
};
// (a joint or a space painted on the bones is in the app: its landmark card opens; the list must have it under a
// region that paints it)
const homes = ( id ) => [ id, index.entity( id ) ? index.boneOf( id ) : null ].filter( Boolean );
const things = ( id ) => [ ...new Set( [ id, ...wholeParts( id ) ].flatMap( homes ) ) ];
const shown = ( x ) => parts.has( x ) || painted.has( x );
const inApp = ( id ) => things( id ).some( shown );
const inList = ( id ) => things( id ).some( ( x ) => listed( x ) && ( parts.has( x ) || painted.get( x )?.has( find.hit( x, NOWHERE ).pack ) ) );

// ---- every name of what the app shows
const norm = ( s ) => String( s || '' ).normalize( 'NFC' ).toLocaleLowerCase( 'vi' ).replace( /[\s.,;:()'’–—-]+/g, ' ' ).trim();
const names = new Map();   // name -> [ ids ]
const call = ( name, id ) => { const key = norm( name ); if ( key ) names.set( key, [ ...( names.get( key ) || [] ), id ] ); };
const alt = files.alt(), latin = files.latin();
const namesOf = ( id, row ) => [ row?.vi, row?.en, row?.la, ...( row?.vi_alt || [] ), ...( row?.en_alt || [] ), ...( alt.get( id )?.vi || [] ), ...( alt.get( id )?.en || [] ),
  typeof latin.get( id ) === 'string' ? latin.get( id ) : latin.get( id )?.la ].filter( ( x ) => typeof x === 'string' );
for ( const e of find.entries ) for ( const name of namesOf( e.id, e ) ) call( name, e.id );
for ( const [ id, group ] of groups ) if ( group.parts.size ) for ( const name of namesOf( id, { ...group.names, ...( cards.get( id )?.names || {} ) } ) ) call( name, id );

// ---- every row of every card
const facing = ( view ) => new Set( view.others.flatMap( ( id ) => wholeParts( id ) ).map( ( id ) => index.boneOf( id ) || id ) );
const missing = new Map();   // a far end the app does not have in 3D -> the number of rows that say so
let listedOnce;   // (of the language that is read)
let asked = 0, arrows = 0;
const unlisted = new Map(), counted = new Set();   // (a row that both languages have counts once)
for ( const lang of languages() ) for ( const part of parts.keys() ) {
  if ( part === parts.keys().next().value ) listedOnce = new Map();
  if ( ! index.entity( part ) ) continue;
  if ( [ 'muscle', 'ligament' ].includes( index.entity( part ).layer ) ) {
    const own = ( view ) => view.group === 'attachments' || ( view.side === 'a' && view.rel.type === 'innervated_by' );
    const at = ( depth ) => index.relationsFor( part, depth ).filter( own ).length;
    if ( at( 'core' ) !== at( 'all' ) ) bad( lang + ': the card of ' + part + ' shows ' + at( 'core' ) + ' of its ' + at( 'all' ) + ' attachments and nerves before "Đầy đủ" is asked for' );
  }
  for ( const view of index.relationsFor( part, 'all' ) ) {
    if ( view.rel.type === 'clinical' ) continue;
    if ( view.rel.type === 'articulates_at' && view.side === 'a' ) {
      const core = index.relationsFor( part, 'core' ).find( ( one ) => one.rel.type === 'articulates_at' && one.side === 'a' && one.other === view.other );
      const on = ( one ) => new Set( one.others.map( ( id ) => index.boneOf( id ) || id ) );
      const lacks = core ? [ ...on( view ) ].filter( ( id ) => ! on( core ).has( id ) ) : [];
      if ( lacks.length ) bad( lang + ': the card of ' + part + ': ' + view.other + ' is Core without ' + lacks.join( ', ' ) + ', which only "Đầy đủ" shows: give those rows depth core too' );
      // (the bone, or the bones of a whole that the row names: the upper teeth)
      for ( const far of facing( view ) ) {
        if ( far === part || ! parts.has( far ) ) continue;
        const back = index.relationsFor( far, 'all' ).filter( ( one ) => one.rel.type === 'articulates_at' && one.side === 'a' && one.other === view.other );
        if ( ! back.some( ( one ) => facing( one ).has( part ) ) ) bad( lang + ': the card of ' + part + ' has ' + view.other + ' with ' + far + ', whose own card ' + ( back.length ? 'faces other bones there' : 'has no row for that joint' ) );
      }
    }
    const same = [ part, view.group, view.rel.type, view.side, view.own, view.other ].join( ' ' );
    if ( listedOnce.has( same ) ) bad( lang + ': the card of ' + part + ' lists ' + view.other + ' twice (' + view.rel.type + '): ' + listedOnce.get( same ) + ', ' + view.rel.id );
    listedOnce.set( same, view.rel.id );
    if ( counted.has( same + ' ' + view.rel.id ) ) continue;
    counted.add( same + ' ' + view.rel.id );
    const ends = view.others.length ? view.others : [ view.other ];   // (js/feat_relations.js farEnds)
    asked ++;
    if ( ends.some( inApp ) ) {
      arrows ++;
      if ( ! ends.some( inList ) ) for ( const id of ends.filter( inApp ) ) unlisted.set( id, ( unlisted.get( id ) || 0 ) + 1 );
      continue;
    }
    for ( const id of ends ) missing.set( id, ( missing.get( id ) || 0 ) + 1 );
  }
}
if ( asked < 1000 ) bad( 'only ' + asked + ' rows read (are the packs and their relations found?)' );
// (the joints painted on the bones)
for ( const [ joint, bones ] of paintedOn ) {
  if ( ! joint.startsWith( 'joint.' ) || NO_JOINT.has( joint ) ) continue;
  const off = [];
  for ( const lang of languages() ) off.push( ...[ ...bones ].filter( ( bone ) => ! index.relationsFor( bone, 'all' ).some( ( view ) => view.rel.type === 'articulates_at' && view.other === ( CALLED[ joint ]?.[ bone ] || joint ) ) ).map( ( bone ) => bone + ' (' + lang + ')' ) );
  if ( off.length ) bad( joint + ' is painted on ' + bones.size + ' bone(s), and it is not on the card of ' + off.join( ', ' ) );
}
for ( const joint of [ ...NO_JOINT, ...Object.keys( CALLED ) ] ) if ( ! paintedOn.has( joint ) ) bad( joint + ': listed as painted in this check, and no region paints it any more' );
for ( const [ id, n ] of unlisted ) {
  const on = things( id ).filter( shown ), paint = on.some( ( x ) => ! parts.has( x ) );
  bad( id + ' is in 3D (' + ( paint ? 'painted in: ' + [ ...new Set( on.flatMap( ( x ) => [ ...( painted.get( x ) || [] ) ] ) ) ].join( ', ' ) : on.join( ', ' ) ) + ') but not in content/index.json'
    + ( paint ? ' under that region (run tools/relations/painted.py)' : ' or content/textbook_regions.json' ) + ': ' + n + ' row(s) say "not in 3D" in the views that have not loaded it' );
}

// the same thing under another id
for ( const [ id, n ] of missing ) {
  const same = new Set( namesOf( id, index.entity( id )?.names ).flatMap( ( name ) => names.get( norm( name ) ) || [] ) );
  same.delete( id );
  for ( const other of NOT_THE_SAME[ id ]?.is_not || [] ) same.delete( other );
  if ( same.size ) bad( id + ' ("' + index.name( id, 'vi' ) + '", ' + index.name( id, 'en' ) + ') says "not in 3D" on ' + n + ' row(s), but the app has a thing of that name: ' + [ ...same ].slice( 0, 6 ).join( ', ' ) );
}
for ( const id of Object.keys( NOT_THE_SAME ) ) if ( ! missing.has( id ) ) bad( 'NOT_THE_SAME: ' + id + ' is no far end that the app lacks any more; take it out' );

// ---- the wholes
const ends = new Set( index.rows.flatMap( ( r ) => [ r.a, r.b ] ) );
// (a row says "the intercostal nerve", the card "the intercostal nerves": one thing)
const one = ( s ) => norm( s ).replace( /^(các|những) /, '' ).replace( /s$/, '' );
const sameSet = ( a, b ) => a.size === b.size && [ ...a ].every( ( x ) => b.has( x ) );
const usedAsWhole = new Set();
for ( const [ id, whole ] of Object.entries( wholes ) ) {
  const at = 'wholes: ' + id, entity = index.entity( id );
  if ( ! entity || ( ! ends.has( id ) && ! entity.members ) ) bad( at + ': no row names it' );
  const list = wholeParts( id );
  if ( whole.parts && ! whole.parts.length ) bad( at + ': "parts" is empty' );
  for ( const x of list ) if ( ! parts.has( x ) ) bad( at + ': the app has no part ' + x );
  for ( const x of whole.without || [] ) if ( ! whole.card || list.includes( x ) ) bad( at + ': "without" names ' + x + ( whole.card ? ', which is one of its parts' : ', and it opens no card' ) );
  const names_ = [ entity?.names?.vi, entity?.names?.en ];
  if ( whole.card ) {
    usedAsWhole.add( whole.card );
    const group = groups.get( whole.card ), card = cards.get( whole.card );
    if ( ! group ) bad( at + ': ' + whole.card + ' is no group of a parts list' );
    else if ( ! sameSet( group.parts, new Set( [ ...list, ...whole.without || [] ].map( contentPartId ) ) ) ) bad( at + ': its parts are not those of ' + whole.card + ' in the parts list (there: ' + [ ...group.parts ].join( ', ' ) + ')' );
    if ( ! card || ( card.type !== 'group' && card.type !== 'region' ) ) bad( at + ': ' + whole.card + ' has no group card to open' );
    const said = card?.names || group?.names || {};
    for ( const [ i, lang ] of [ 'vi', 'en' ].entries() ) if ( names_[ i ] && said[ lang ] && one( names_[ i ] ) !== one( said[ lang ] ) ) bad( at + ': the row says "' + names_[ i ] + '", the card it opens "' + said[ lang ] + '"' );
  } else {
    const card = names_.filter( Boolean ).flatMap( ( name ) => [ ...groups ].filter( ( [ key, g ] ) => one( cards.get( key )?.names?.vi || g.names?.vi ) === one( name ) || one( cards.get( key )?.names?.en || g.names?.en ) === one( name ) ) );
    if ( card.length ) bad( at + ': the parts list has a group of that name, ' + card[ 0 ][ 0 ] + ': name it as "card"' );
  }
}
// a far end with members, or a group card, opens by its own id: nothing to list, but a group of that name under
// another id is
for ( const id of ends ) {
  const entity = index.entity( id );
  if ( ! entity?.members?.length || wholes[ id ] || parts.has( id ) || groups.has( id ) ) continue;
  const same = [ ...groups ].filter( ( [ key, g ] ) => g.parts.size && one( cards.get( key )?.names?.vi || g.names?.vi ) === one( entity.names?.vi ) );
  if ( same.length ) bad( id + ' ("' + entity.names?.vi + '") goes to its first part, but the parts list has it as the group ' + same[ 0 ][ 0 ] + ': list it under "wholes"' );
}

// ---- the bones a row names. Every pack by itself: its rows, with the names it has
const sides = new Set( defs.filter( ( def ) => /_r$/.test( def.id ) && defs.some( ( d ) => d.id === def.id.replace( /_r$/, '_l' ) ) ).map( ( def ) => contentPartId( def.id ) ) );
const home = ( id ) => index.boneOf( id ) || id;
const LAYER = { muscle: 'muscle', lig: 'ligament', nerve: 'nerve', artery: 'vessel', vein: 'vessel' };   // by the first word of a part's id
const ONE_BONE = new Set( [ 'origin', 'insertion', 'attaches_to', 'articulates_at', 'borders' ] );
for ( const pack of packs ) {
  const mine = new RelationIndex( { types, cards: new Map( pack.cards.map( ( card ) => [ card.id, card ] ) ), facts: new Map( pack.facts.map( ( fact ) => [ fact.id, fact ] ) ), parts: pack.defs,
    entities: { entities: pack.entities }, relations: { relations: pack.relations } } );
  const kept = new Set( mine.rows.map( ( row ) => row.id ) ), fact = new Map( pack.facts.map( ( x ) => [ x.id, x ] ) );
  for ( const def of pack.defs ) {
    const id = contentPartId( def.id ), is = FILED[ id ] || LAYER[ id.split( '.' )[ 0 ] ] || 'bone', filed = mine.entity( id )?.layer;
    if ( pack.relations.length && filed !== is ) bad( pack.id + ': ' + id + ' is filed as ' + filed + ', not as ' + is + ': its rows stand under the wrong heading (run tools/relations/names.py)' );
  }
  for ( const row of pack.relations ) {
    const at = pack.id + ': ' + row.id;
    // (a row whose fact is not cross-checked is hidden on purpose)
    if ( ! kept.has( row.id ) && ( row.fact ? fact.get( row.fact )?.status : row.status ) === 'cross_checked' ) {
      bad( at + ': left out: ' + ( types.types[ row.type ] ? 'the pack has no name for ' + [ row.a, row.b ].filter( ( end ) => ! mine.entity( end ) ).join( ', ' ) + ' (run tools/relations/names.py)' : 'no such type of row: ' + row.type ) );
    }
    for ( const side of kept.has( row.id ) ? [ 'a', 'b' ] : [] ) {
      const layer = mine.entity( row[ side ] ).layer;
      if ( ! types.types[ row.type ][ side ].includes( layer ) ) bad( at + ': ' + row[ side ] + ' is of the layer ' + layer + ', which "' + row.type + '" does not have as its ' + side + ' (content/relation_types.json)' );
    }
    if ( row.each !== undefined && ( row.each !== true || ! [ row.a, row.b ].some( ( end ) => wholes[ end ]?.parts?.length ) ) ) bad( at + ': says "each", and neither end is a whole with parts (content/relation_types.json "wholes")' );
    if ( ONE_BONE.has( row.type ) ) for ( const end of [ row.a, row.b ] ) {
      if ( groups.has( end ) && cards.get( end )?.type === 'group' && groups.get( end ).parts.size > 1 && index.entity( end )?.group ) {
        bad( at + ': says it of ' + end + ' as a whole, so it stands on the card of each of its ' + groups.get( end ).parts.size + ' parts: name the bones it is true of' );
      }
    }
    if ( row.type !== 'articulates_at' ) continue;
    const bones = new Set( pack.relations.filter( ( x ) => x.type === row.type && x.b === row.b ).map( ( x ) => home( x.a ) ) );
    const paired = mine.entity( row.b )?.paired === true;
    const faces = Array.isArray( row.with ) ? row.with : [ ...bones ].filter( ( id ) => id !== home( row.a ) );
    if ( ! Array.isArray( row.with ) && bones.size > 2 ) bad( at + ': ' + bones.size + ' bones share this joint and the row does not say which it faces ("with"): its card would name all of them' );
    if ( ! faces.length && ! paired ) bad( at + ': faces nothing (give "with", or "paired" on the joint when it joins a bone with the one of the other side)' );
    if ( ! faces.length && paired && ! sides.has( home( row.a ) ) ) bad( at + ': the joint is "paired", but ' + home( row.a ) + ' has no bone of the other side' );
    for ( const id of row.with || [] ) {
      if ( home( id ) === home( row.a ) ) bad( at + ': faces its own bone (' + id + ')' );
      for ( const lang of [ 'vi', 'en' ] ) if ( ! mine.entity( id ) || ! mine.name( id, lang ) ) { bad( at + ': the pack has no ' + lang + ' name for ' + id + ', which it faces' ); break; }
    }
  }
}

// ---- what the checked facts say has its row, and the questions made of the rows are fair
for ( const lang of languages() ) for ( const id of index.entities.keys() ) for ( const view of index.relationsFor( id, 'all' ) ) if ( view.other === id ) bad( lang + ': ' + id + ': its own card names it as the far end of ' + view.rel.id );
const rowsOn = ( id, type ) => index.relationsFor( id, 'all' ).filter( ( view ) => view.side === 'a' && view.rel.type === type );
const checked = [ ...facts.values() ].filter( ( fact ) => fact.kind === 'attachment' && fact.status === 'cross_checked' );
for ( const lang of languages() ) for ( const id of new Set( checked.filter( ( fact ) => langOk( fact, lang ) ).map( ( fact ) => fact.about ) ) ) {
  if ( ! id.startsWith( 'lig.' ) || ! parts.has( id ) ) continue;
  const row = rowsOn( id, 'attaches_to' ).length > 0;
  if ( row === NO_END.has( id ) ) bad( id + ( row ? ' has a row now: take it out of NO_END' : ' has a checked attachment and no row that says where it attaches' ) );
}
const stoodOn = new Set( packs.flatMap( ( pack ) => pack.relations ).flatMap( ( row ) => [ row.fact, ...( row.more_facts || [] ) ] ) );
const rowsAt = new Map();   // "origin <place>" -> the names of the muscles there; a run of neighbours is each of them
for ( const row of index.rows ) for ( const id of index.membersOf( row.b ) ) rowsAt.set( row.type + ' ' + id, [ ...( rowsAt.get( row.type + ' ' + id ) || [] ), norm( index.name( row.a, 'en' ) ) ] );
for ( const fact of checked ) {
  if ( ( fact.relation !== 'origin' && fact.relation !== 'insertion' ) || fact.about.startsWith( 'muscle.' ) || stoodOn.has( fact.id ) ) continue;
  if ( ! ( rowsAt.get( fact.relation + ' ' + fact.about ) || [] ).includes( norm( fact.object?.en ) ) ) bad( fact.id + ': no row says what this checked fact says (' + fact.text.en + ')' );
}
let choices = 0;
for ( const pack of packs ) {
  const file = path.posix.dirname( regionOf( pack.id ).pack ) + '/questions.json';
  for ( const lang of languages() ) for ( const q of has( file ) ? read( file ).questions : [] ) {
    if ( ! langOk( q, lang ) || q.kind !== 'mcq' || ! q.item.startsWith( 'muscle.' ) || ( q.template !== 'origin' && q.template !== 'insertion' ) ) continue;
    // (a costal cartilage counts as its rib)
    const bones = new Set( rowsOn( q.item, q.template ).flatMap( ( view ) => index.membersOf( view.other ) ).map( ( id ) => home( id ).replace( /^cartilage\.costal_/, 'rib_' ) ) );
    const [ right, ...wrong ] = q.options, too = wrong.filter( ( id ) => bones.has( id ) );
    if ( lang === ( q.langs || [ 'vi' ] )[ 0 ] ) choices ++;
    if ( ! bones.has( right ) ) bad( lang + ': ' + pack.id + ': ' + q.id + ' takes ' + right + ' as the right answer, the rows say ' + [ ...bones ].join( ', ' ) + ' (run tools/soft_questions/build.py)' );
    if ( too.length ) bad( lang + ': ' + pack.id + ': ' + q.id + ' has ' + too.join( ', ' ) + ' as a wrong choice, and it is right too (run tools/soft_questions/build.py)' );
  }
}
if ( choices < 100 ) bad( 'only ' + choices + ' questions about the bone of a muscle read' );

// ---- the same rows in every view: the page's own reading (js/content.js loadRelations), with the files from here,
// against the whole app. What a row says of its thing: its names, what it faces (a bone is not named beside a place on
// it, as js/feat_relations.js says it), the places it is about, the other ends in its details, its tips.
if ( textOf( across() ) !== ( has( FILE ) ? fs.readFileSync( path.join( ROOT, FILE ), 'utf8' ) : '' ) ) bad( FILE + ' is not what the packs say (run node tools/relations/across.mjs)' );
const rowsOf = ( from, part ) => from.relationsFor( part, 'all' ).map( ( view ) => {
  const called = ( id ) => [ from.name( id, 'vi' ), from.name( id, 'en' ), from.name( from.boneOf( id ), 'vi' ), from.name( from.boneOf( id ), 'en' ) ].join( '/' );
  const faces = view.others.filter( ( id ) => ! view.others.some( ( x ) => x !== id && from.boneOf( x ) === id ) );
  return [ view.group, view.rel.type, view.side, view.places.length ? '' : view.own, view.other, called( view.other ), faces.map( ( id ) => id + ' ' + called( id ) ).sort(), [ ...view.places ].sort(), view.depth,
    [ ...new Set( saidWith( from, view ).map( ( rel ) => rel.id ) ) ].sort(), from.tipsForView( view, null, true ).map( ( tip ) => tip.id ).sort() ].join( ' | ' );
} ).sort();
const whole = {};
for ( const lang of languages() ) whole[ lang ] = new Map( [ ...parts.keys() ].filter( ( part ) => index.entity( part ) ).map( ( part ) => [ part, rowsOf( index, part ) ] ) );
globalThis.fetch = async ( url ) => { const there = has( url ); return { ok: there, status: there ? 200 : 404, json: async () => read( url ) }; };
let views = 0;
for ( const base of bases ) {
  const near = membersOf( base );
  for ( const members of [ near, ...near.map( ( id ) => [ id ] ) ] ) {   // (all of it, and each layer by itself)
    const files = members.map( ( id ) => ( { id, dir: path.posix.dirname( regionOf( id ).pack ) + '/' } ) );
    const content = await loadSectionContent( { cardsUrl: files.map( ( x ) => x.dir + 'cards.json' ), factsUrl: files.map( ( x ) => x.dir + 'facts.json' ), tipsUrl: files.map( ( x ) => x.dir + 'tips.json' ), sourcesUrl: 'content/sources.json' } );
    const shown = packs.filter( ( pack ) => members.includes( pack.id ) ).flatMap( ( pack ) => pack.defs );
    const page = await loadRelations( members.length > 1 ? { id: 'view', members: files, label: {} } : { id: members[ 0 ] }, { content, parts: shown, near } );
    const off = [];
    views ++;
    for ( const lang of languages() ) for ( const part of new Set( shown.map( ( def ) => contentPartId( def.id ) ) ) ) {
      const here = page ? rowsOf( page, part ) : [], all = whole[ lang ].get( part ) || [];
      const other = [ ...all.filter( ( x ) => ! here.includes( x ) ).map( ( x ) => 'without ' + x ), ...here.filter( ( x ) => ! all.includes( x ) ).map( ( x ) => 'with ' + x ) ];
      if ( other.length ) off.push( lang + ' ' + part + ' (' + here.length + ' rows of ' + all.length + ', ' + other[ 0 ] + ')' );
    }
    if ( off.length ) bad( 'the view of ' + members.join( ' + ' ) + ' gives ' + off.length + ' card(s) other rows than the whole app has: ' + off.slice( 0, 3 ).join( '; ' ) );
  }
}

// ---- the tools that keep the names and the muscles' rows true
for ( const tool of [ 'painted.py', 'names.py', 'muscles.py' ] ) {
  const run = spawnSync( 'python3', [ path.join( ROOT, 'tools/relations', tool ), '--check' ], { encoding: 'utf8' } );
  if ( run.status !== 0 ) bad( 'tools/relations/' + tool + ' --check: ' + ( run.error?.message || ( run.stdout + run.stderr ).trim().split( '\n' ).slice( 0, 6 ).join( ' | ' ).slice( 0, 600 ) ) );
}

if ( process.argv.includes( '-v' ) ) {
  const by = new Map();
  for ( const [ id, n ] of missing ) { const layer = index.entity( id )?.layer || '?'; by.set( layer, [ ...( by.get( layer ) || [] ), index.name( id, 'en' ) + ' [' + id + '] x' + n ] ); }
  for ( const [ layer, list ] of by ) console.log( 'not in 3D yet, ' + layer + ' (' + list.length + '): ' + list.sort().join( '; ' ) );
}
for ( const p of problems ) console.log( 'x ' + p );
console.log( `${ asked } rows on ${ parts.size } parts: ${ arrows } lead somewhere, ${ asked - arrows } name something the app does not have in 3D (${ missing.size } things); ${ Object.keys( wholes ).length } wholes listed; the same rows in ${ views } views` );
console.log( 'RELATIONS: ' + ( problems.length ? 'FAIL' : 'PASS' ) );
process.exit( problems.length ? 1 : 0 );
