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
//     parts list with just these parts, a card with another name than the row, or a group card that is not used
//   - a row names bones it is not about: a joint row that would list every bone of a joint that many share ("rib V
//     articulates with rib I"), its own bone, or a bone the pack has no name for; a muscle, a joint or a neighbour
//     said of a whole group, which then stands on the card of every bone of it ("inserts on" all five metatarsals)
//   - a row is left out without a word: its pack has no name for one of its ends, so a view with that pack and
//     without the one that has the thing does not list it (tools/relations/names.py writes the names)
//   - a part is filed under another layer than its own, so its rows stand under the wrong heading
//   - a card lists the same two things twice, or painted.py --check or names.py --check finds something to write
//     node tools/relations/check.mjs        exit 0 pass / 1 fail; last line "RELATIONS: PASS|FAIL"
//     node tools/relations/check.mjs -v     also lists what the app does not have in 3D yet, by layer
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { RelationIndex, contentPartId, langOk } from '../../js/content.js';
import { FindIndex } from '../../js/find_index.js';

const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
const read = ( p ) => JSON.parse( fs.readFileSync( path.join( ROOT, p ), 'utf8' ) );
const has = ( p ) => fs.existsSync( path.join( ROOT, p ) );
const problems = [];
const bad = ( s ) => problems.push( s );
const listOf = ( doc, key ) => ( Array.isArray( doc?.[ key ] ) ? doc[ key ] : Object.values( doc?.[ key ] || {} ) );

// Two different things that share a name, by the far end's id: the thing of the app with that name, and why it is
// not the same.
const NOT_THE_SAME = {
};

// ---- the whole app as one region: every model, every pack
const reg = JSON.parse( fs.readFileSync( path.join( ROOT, 'index.html' ), 'utf8' ).match( /var REG = (\{.*?\}); \/\/ registry/ )[ 1 ] );
const defs = [], parts = new Map();   // part id without its side -> the regions whose model has it
const cards = new Map(), facts = new Map(), groups = new Map();   // group card id -> { region, names, parts }
const entities = [], relations = [], packs = [];
const painted = new Map();   // a landmark card (a place, a joint, a space) -> the regions whose bones it is painted on
for ( const region of reg.regions ) {
  if ( region.members || ! region.pack || ! has( region.pack ) ) continue;
  const pack = read( region.pack ), dir = path.posix.dirname( region.pack ) + '/';
  const file = ( name ) => ( pack.files?.[ name ] && has( dir + pack.files[ name ] ) ? read( dir + pack.files[ name ] ) : null );
  const manifest = read( region.manifest || pack.models?.manifest );
  for ( const def of manifest.parts ) {
    if ( def.aux ) continue;   // (another region's bones, shown only while a motion plays)
    defs.push( def );
    const id = contentPartId( def.id );
    if ( ! parts.has( id ) ) parts.set( id, new Set() );
    parts.get( id ).add( region.id );
  }
  const own = listOf( file( 'cards' ), 'cards' ), said = listOf( file( 'facts' ), 'facts' );
  for ( const card of own ) if ( ! cards.has( card.id ) ) cards.set( card.id, card );
  for ( const fact of said ) facts.set( fact.id, fact );
  if ( pack.models?.landmarks && has( pack.models.landmarks ) ) {
    const drawn = new Set( manifest.parts.filter( ( def ) => ! def.aux ).map( ( def ) => def.id ) );
    for ( const row of read( pack.models.landmarks ).landmarks ) {
      if ( ! drawn.has( row.part ) ) continue;
      const id = row.card || row.id;
      if ( ! painted.has( id ) ) painted.set( id, new Set() );
      painted.get( id ).add( region.id );
    }
  }
  if ( pack.features?.relations === true ) {
    const named = listOf( file( 'entities' ), 'entities' ), rows = listOf( file( 'relations' ), 'relations' );
    entities.push( ...named );
    relations.push( ...rows );
    packs.push( { id: region.id, rows, own, named, said, defs: manifest.parts.filter( ( def ) => ! def.aux ) } );
  }
  // the groups of the parts list, with their parts
  const walk = ( node ) => {
    const ids = ( node.children || [] ).flatMap( ( child ) => ( typeof child === 'string' ? [ contentPartId( child ) ] : child.part ? [ contentPartId( child.part ) ] : walk( child ) ) );
    const card = node.card || node.id;
    if ( node.kind !== 'layer' && node.id && ! groups.has( card ) ) groups.set( card, { region: region.id, names: node.label || node.names || {}, parts: new Set( ids ) } );
    return ids;
  };
  const tree = file( 'tree' );
  for ( const node of tree?.nodes || [] ) walk( node );
}
// (as js/content.js loadJoinedRelations: a row that another pack names as external yields to its own pack's row)
const own = new Set( entities.filter( ( e ) => e.external !== true ).map( ( e ) => e.id ) ), seen = new Set(), seenRow = new Set();
const types = read( 'content/relation_types.json' );
const index = new RelationIndex( { types, cards, facts, parts: defs,
  entities: { entities: entities.filter( ( e ) => ! ( e.external === true && own.has( e.id ) ) && ! seen.has( e.id ) && seen.add( e.id ) ) },
  relations: { relations: relations.filter( ( r ) => ! seenRow.has( r.id ) && seenRow.add( r.id ) ) } } );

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
const missing = new Map();   // a far end the app does not have in 3D -> the number of rows that say so
const listedOnce = new Map();
let asked = 0, arrows = 0;
const unlisted = new Map();
for ( const part of parts.keys() ) {
  if ( ! index.entity( part ) ) continue;
  for ( const view of index.relationsFor( part, 'all' ) ) {
    if ( view.rel.type === 'clinical' ) continue;
    const same = [ part, view.group, view.rel.type, view.side, view.own, view.other ].join( ' ' );
    if ( listedOnce.has( same ) ) bad( 'the card of ' + part + ' lists ' + view.other + ' twice (' + view.rel.type + '): ' + listedOnce.get( same ) + ', ' + view.rel.id );
    listedOnce.set( same, view.rel.id );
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
  const names_ = [ entity?.names?.vi, entity?.names?.en ];
  if ( whole.card ) {
    usedAsWhole.add( whole.card );
    const group = groups.get( whole.card ), card = cards.get( whole.card );
    if ( ! group ) bad( at + ': ' + whole.card + ' is no group of a parts list' );
    else if ( ! sameSet( group.parts, new Set( list.map( contentPartId ) ) ) ) bad( at + ': its parts are not those of ' + whole.card + ' in the parts list (there: ' + [ ...group.parts ].join( ', ' ) + ')' );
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
  const mine = new RelationIndex( { types, cards: new Map( pack.own.map( ( card ) => [ card.id, card ] ) ), facts: new Map( pack.said.map( ( fact ) => [ fact.id, fact ] ) ), parts: pack.defs,
    entities: { entities: pack.named }, relations: { relations: pack.rows } } );
  const kept = new Set( mine.rows.map( ( row ) => row.id ) ), fact = new Map( pack.said.map( ( x ) => [ x.id, x ] ) );
  for ( const def of pack.defs ) {
    const id = contentPartId( def.id ), is = LAYER[ id.split( '.' )[ 0 ] ] || 'bone', filed = mine.entity( id )?.layer;
    if ( pack.rows.length && filed !== is ) bad( pack.id + ': ' + id + ' is filed as ' + filed + ', not as ' + is + ': its rows stand under the wrong heading (run tools/relations/names.py)' );
  }
  for ( const row of pack.rows ) {
    const at = pack.id + ': ' + row.id;
    // (a row whose fact is not cross-checked is hidden on purpose)
    if ( ! kept.has( row.id ) && ( row.fact ? fact.get( row.fact )?.status : row.status ) === 'cross_checked' ) {
      bad( at + ': left out: ' + ( types.types[ row.type ] ? 'the pack has no name for ' + [ row.a, row.b ].filter( ( end ) => ! mine.entity( end ) ).join( ', ' ) + ' (run tools/relations/names.py)' : 'no such type of row: ' + row.type ) );
    }
    if ( ONE_BONE.has( row.type ) ) for ( const end of [ row.a, row.b ] ) {
      if ( groups.has( end ) && cards.get( end )?.type === 'group' && groups.get( end ).parts.size > 1 && index.entity( end )?.group ) {
        bad( at + ': says it of ' + end + ' as a whole, so it stands on the card of each of its ' + groups.get( end ).parts.size + ' parts: name the bones it is true of' );
      }
    }
    if ( row.type !== 'articulates_at' ) continue;
    const bones = new Set( pack.rows.filter( ( x ) => x.type === row.type && x.b === row.b ).map( ( x ) => home( x.a ) ) );
    const paired = mine.entity( row.b )?.paired === true;
    const faces = Array.isArray( row.with ) ? row.with : [ ...bones ].filter( ( id ) => id !== home( row.a ) );
    if ( ! Array.isArray( row.with ) && bones.size > 2 ) bad( at + ': ' + bones.size + ' bones share this joint and the row does not say which it faces ("with"): its card would name all of them' );
    if ( ! faces.length && ! paired ) bad( at + ': faces nothing (give "with", or "paired" on the joint when it joins a bone with the one of the other side)' );
    if ( ! faces.length && paired && ! sides.has( home( row.a ) ) ) bad( at + ': the joint is "paired", but ' + home( row.a ) + ' has no bone of the other side' );
    for ( const id of row.with || [] ) {
      if ( home( id ) === home( row.a ) ) bad( at + ': faces its own bone (' + id + ')' );
      for ( const lang of [ 'vi', 'en' ] ) if ( ! mine.entity( id ) || ! mine.name( id, lang ) ) { bad( at + ': the pack has no ' + lang + ' name for ' + id + ', which it faces' ); break; }
      // the other bone's own rows at this joint face back
      const back = index.rows.filter( ( x ) => x.type === row.type && x.b === row.b && home( x.a ) === home( id ) );
      if ( back.length && ! back.some( ( x ) => index.others( x ).some( ( y ) => home( y ) === home( row.a ) ) ) ) bad( at + ': faces ' + id + ', whose own row at this joint does not face ' + home( row.a ) );
    }
  }
}

// ---- the two tools that keep the names true
for ( const tool of [ 'painted.py', 'names.py' ] ) {
  const run = spawnSync( 'python3', [ path.join( ROOT, 'tools/relations', tool ), '--check' ], { encoding: 'utf8' } );
  if ( run.status !== 0 ) bad( 'tools/relations/' + tool + ' --check: ' + ( run.error?.message || ( run.stdout + run.stderr ).trim().split( '\n' ).slice( 0, 6 ).join( ' | ' ).slice( 0, 600 ) ) );
}

if ( process.argv.includes( '-v' ) ) {
  const by = new Map();
  for ( const [ id, n ] of missing ) { const layer = index.entity( id )?.layer || '?'; by.set( layer, [ ...( by.get( layer ) || [] ), index.name( id, 'en' ) + ' [' + id + '] x' + n ] ); }
  for ( const [ layer, list ] of by ) console.log( 'not in 3D yet, ' + layer + ' (' + list.length + '): ' + list.sort().join( '; ' ) );
}
for ( const p of problems ) console.log( 'x ' + p );
console.log( `${ asked } rows on ${ parts.size } parts: ${ arrows } lead somewhere, ${ asked - arrows } name something the app does not have in 3D (${ missing.size } things); ${ Object.keys( wholes ).length } wholes listed` );
console.log( 'RELATIONS: ' + ( problems.length ? 'FAIL' : 'PASS' ) );
process.exit( problems.length ? 1 : 0 );
