// content/relations_across.json: the rows that stand on the cards of another region than the one whose pack has them
// (the sternocleidomastoid arises from the manubrium: the neck muscles' pack says it, a card of the ribcage lists it),
// with the names, the sentences and the memory tips they need. A page reads the packs of its own regions, whatever
// layers of them are on, and this one file for the rest (js/content.js loadRelations): so a card lists the same rows
// in every view, and no page reads the packs of the whole body for a few of their rows.
//     node tools/relations/across.mjs           writes the file
//     node tools/relations/across.mjs --check   exit 1 when it is not what the packs say (check.mjs asks this too)
// Run it after any tool that writes relations.json, entities.json, facts.json, tips.json or cards.json of a pack.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { contentPartId, joinPacks } from '../../js/content.js';
import '../../js/mix.js';
import { ROOT, reg, regionOf, packs, index, languages } from './app.mjs';

export const FILE = 'content/relations_across.json';
const { SkullMix } = globalThis;

// the regions of the picker that have rows, and the packs a view of one reads: its bones and every layer it has
export const bases = reg.regions.map( ( region ) => region.id ).filter( ( id ) => packs.some( ( pack ) => pack.id === id ) && SkullMix.isBase( regionOf( id ) ) );
export const membersOf = ( base ) => SkullMix.membersOf( reg, [ base ], SkullMix.LAYERS );

// what a card says with a row: the stored rows it stands for and, in its details, the other ends of the thing it leads
// to (js/feat_relations.js detail)
const ENDS = new Set( [ 'origin', 'insertion', 'attaches_to' ] );
export const saidWith = ( from, view ) => [ ...view.rels, ...from.siblings( view ).filter( ( rel ) => ENDS.has( rel.type ) ) ];
const refsOf = ( rel ) => [ rel.id, rel.fact, ...( rel.more_facts || [] ) ].filter( Boolean );

export function across() {
  const rows = new Set(), tips = new Map();   // the ids of the rows; tip id -> the tip, with the part it is filed under
  for ( const base of bases ) {
    const own = packs.filter( ( pack ) => membersOf( base ).includes( pack.id ) );
    const depth = new Map( joinPacks( own ).relations.relations.map( ( row ) => [ row.id, row.depth ] ) );
    const told = new Set( own.flatMap( ( pack ) => Object.values( pack.tips ).flatMap( ( entry ) => ( entry.tips || [] ).map( ( tip ) => tip.id ) ) ) );
    const mine = new Set( own.flatMap( ( pack ) => pack.defs.map( ( def ) => contentPartId( def.id ) ) ) );
    for ( const _ of languages() ) for ( const part of mine ) {
      if ( ! index.entity( part ) ) continue;
      for ( const view of index.relationsFor( part, 'all' ) ) {
        // (a row its own packs call a detail and another pack a core one is needed too: js/content.js joinPacks)
        for ( const rel of saidWith( index, view ) ) if ( ! depth.has( rel.id ) || ( rel.depth === 'core' && depth.get( rel.id ) !== 'core' ) ) rows.add( rel.id );
        for ( const tip of view.rels.flatMap( refsOf ).flatMap( ( ref ) => index.tipsByRef.get( ref ) || [] ) ) if ( ! told.has( tip.id ) ) tips.set( tip.id, tip );
      }
    }
  }
  const relations = joinPacks( packs ).relations.relations.filter( ( row ) => rows.has( row.id ) );
  // the sentences: what the page reads of a fact (js/content.js RelationIndex, js/tips_view.js aboutPart)
  const facts = new Map(), wanted = new Set( relations.flatMap( ( row ) => [ row.fact, ...( row.more_facts || [] ) ] ).filter( Boolean ) );
  for ( const { id, about, text, depth, status, langs } of packs.flatMap( ( pack ) => pack.facts ) ) if ( wanted.has( id ) && ! facts.has( id ) ) facts.set( id, { id, about, text, depth, status, langs } );
  // the names: of both ends and of what a joint row faces, of the bone a place is on, of what a whole is made of
  const names = new Map();
  const name = ( id ) => {
    const entity = index.entity( id );
    if ( ! entity || names.has( id ) ) return;
    const { layer, part, members, group, paired, unnamed, vi_status, names: { vi, en, vi_draft } } = entity;
    names.set( id, { id, layer, names: { vi, en, vi_draft }, part: part || undefined, members, group: group || undefined, paired, unnamed, vi_status: vi_status === 'to_check' ? vi_status : undefined, external: true } );
    for ( const other of [ part, ...( members || [] ) ] ) if ( other ) name( other );
  };
  for ( const row of relations ) for ( const id of [ row.a, row.b, ...( row.with || [] ) ] ) name( id );
  const parts = {};
  for ( const { home, ...tip } of tips.values() ) ( parts[ home ] = parts[ home ] || { tips: [] } ).tips.push( tip );
  return { relations, entities: [ ...names.values() ], facts: [ ...facts.values() ], tips: { parts } };
}

// one thing a line, so that a change shows as a few lines
export function textOf( { relations, entities, facts, tips } ) {
  const list = ( rows ) => '[\n' + rows.map( ( row ) => '  ' + JSON.stringify( row ) ).join( ',\n' ) + '\n ]';
  const table = '{ "parts": {\n' + Object.entries( tips.parts ).map( ( [ id, entry ] ) => '  ' + JSON.stringify( id ) + ': ' + JSON.stringify( entry ) ).join( ',\n' ) + '\n } }';
  return '{\n "v": 1,\n "about": "BUILT by tools/relations/across.mjs from the packs: do not edit. The rows of the Relations tab that stand on cards of another region than their pack\'s, with their names, sentences and tips.",\n'
    + ' "relations": ' + list( relations ) + ',\n "entities": ' + list( entities ) + ',\n "facts": ' + list( facts ) + ',\n "tips": ' + table + '\n}\n';
}

if ( process.argv[ 1 ] && import.meta.url === pathToFileURL( process.argv[ 1 ] ).href ) {
  const made = across(), text = textOf( made ), file = path.join( ROOT, FILE );
  const now = fs.existsSync( file ) ? fs.readFileSync( file, 'utf8' ) : null;
  const says = made.relations.length + ' rows, ' + made.entities.length + ' names, ' + made.facts.length + ' sentences, ' + Object.values( made.tips.parts ).reduce( ( n, entry ) => n + entry.tips.length, 0 ) + ' tips';
  if ( text === now ) console.log( FILE + ' is up to date: ' + says );
  else if ( process.argv.includes( '--check' ) ) { console.log( FILE + ' is not what the packs say (' + says + '): run node tools/relations/across.mjs' ); process.exit( 1 ); }
  else { fs.writeFileSync( file, text ); console.log( FILE + ' written: ' + says ); }
}
