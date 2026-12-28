// The whole app as one region: every model, every pack, read with the app's own code (js/content.js) and no page.
// Used by check.mjs and across.mjs.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { RelationIndex, contentPartId, joinPacks } from '../../js/content.js';
import { setLang } from '../../js/i18n.js';

export const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
export const read = ( p ) => JSON.parse( fs.readFileSync( path.join( ROOT, p ), 'utf8' ) );
export const has = ( p ) => fs.existsSync( path.join( ROOT, p ) );
export const listOf = ( doc, key ) => ( Array.isArray( doc?.[ key ] ) ? doc[ key ] : Object.values( doc?.[ key ] || {} ) );

export const reg = JSON.parse( fs.readFileSync( path.join( ROOT, 'index.html' ), 'utf8' ).match( /var REG = (\{.*?\}); \/\/ registry/ )[ 1 ] );
export const regionOf = ( id ) => reg.regions.find( ( region ) => region.id === id );
export const defs = [], parts = new Map();   // part id without its side -> the regions whose model has it
export const cards = new Map(), facts = new Map(), groups = new Map();   // group card id -> { region, names, parts }
// { id, entities, relations, cards, facts, tips, defs }: one of each region with rows, as js/content.js reads them
export const packs = [];
export const painted = new Map();   // a landmark card (a place, a joint, a space) -> the regions whose bones it is painted on
export const paintedOn = new Map();   // the same card -> the parts it is painted on (ids without their side)
// (in the order of content/packs.json, as the page reads them: of two rows that say the same, the first one leads)
const order = read( 'content/packs.json' ).packs.map( ( entry ) => entry.id );
const place = ( id ) => ( order.includes( id ) ? order.indexOf( id ) : order.length );
for ( const region of [ ...reg.regions ].sort( ( a, b ) => place( a.id ) - place( b.id ) ) ) {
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
      if ( ! painted.has( id ) ) { painted.set( id, new Set() ); paintedOn.set( id, new Set() ); }
      painted.get( id ).add( region.id );
      paintedOn.get( id ).add( contentPartId( row.part ) );
    }
  }
  if ( pack.features?.relations === true ) {
    const named = listOf( file( 'entities' ), 'entities' ), rows = listOf( file( 'relations' ), 'relations' );
    packs.push( { id: region.id, entities: named, relations: rows, cards: own, facts: said, tips: file( 'tips' )?.parts || {}, defs: manifest.parts.filter( ( def ) => ! def.aux ) } );
  }
  // the groups of the parts list, with their parts (a group that both languages' lists have, each with parts of its own: all)
  const walk = ( node ) => {
    const ids = ( node.children || [] ).flatMap( ( child ) => ( typeof child === 'string' ? [ contentPartId( child ) ] : child.part ? [ contentPartId( child.part ) ] : walk( child ) ) );
    const card = node.card || node.id;
    const held = groups.get( card );
    if ( node.kind !== 'layer' && node.id && ! held ) groups.set( card, { region: region.id, names: node.label || node.names || {}, parts: new Set( ids ) } );
    else if ( node.langs && held?.region === region.id ) for ( const id of ids ) held.parts.add( id );
    return ids;
  };
  const tree = file( 'tree' );
  for ( const node of tree?.nodes || [] ) walk( node );
}
// The page's language, one after the other: a row or a sentence may be there for one of them only ("langs"; 2026-12-28:
// rectus abdominis arises from the pubis in English books, from the xiphoid process in Vietnamese ones), so what a card
// lists is asked in each. for ( const lang of languages() ) { ... }
globalThis.document ??= { documentElement: {} };
export function * languages() {
  for ( const lang of [ 'vi', 'en' ] ) { setLang( lang ); yield lang; }
  setLang( 'vi' );
}
export const types = read( 'content/relation_types.json' );
export const index = new RelationIndex( { types, cards, facts, parts: defs, ...joinPacks( packs ), tips: packs.map( ( pack ) => pack.tips ) } );
