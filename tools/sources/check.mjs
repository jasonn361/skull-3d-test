#!/usr/bin/env node
// The list of sources (content/sources.json) and the lists of cards and facts name every id once, and what a card
// cites is in the list.
// The app reads each of these lists into a table by id (js/content.js, indexById): of two entries with one id it
// shows the later one and says nothing. Since the hand's ligaments and the arm's vessels went out together (11.8.0),
// 18 sources stood in the list twice, two of them under two titles ("The Cubital Fossa" and "The cubital fossa
// (TeachMeAnatomy)"): two branches had each added them, and the join kept both. So after joining branches, and
// before every release:
//  - content/sources.json names every id once;
//  - cards.json and facts.json of every content folder name every id once (the same join can double those);
//  - every source that a fact or a memory tip cites ("sources": [{ "ref": id }]) is in the list, so that no entry
//    is taken out of it that a card still shows.
//  - what the English page shows stands on English books (the person, 2026-12-28: "For the English why are we
//    referring to Vietnamese textbooks? There are plenty of English sources"): a row of the relations that names
//    sources of its own has two English ones from two publishers, a memory tip has one. (The same for the facts:
//    tests/person_rules.mjs. A second English source for a fact or a row: tools/sources/second.py.)
// Run: node tools/sources/check.mjs; exit 1 when anything is wrong. Part of the release gate (iPad check "card").
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '../..' );
const read = ( p ) => JSON.parse( fs.readFileSync( path.join( ROOT, p ), 'utf8' ) );
const findings = [];

// the ids of a list that stand in it more than once, each with what differs between its entries
function twice( rows ) {
  const by = new Map();
  for ( const row of rows || [] ) by.set( row.id, [ ...( by.get( row.id ) || [] ), row ] );
  return [ ...by ].filter( ( [ , all ] ) => all.length > 1 ).map( ( [ id, all ] ) => {
    const keys = [ ...new Set( all.flatMap( ( row ) => Object.keys( row ) ) ) ];
    const other = keys.filter( ( k ) => all.some( ( row ) => JSON.stringify( row[ k ] ) !== JSON.stringify( all[ 0 ][ k ] ) ) );
    return `${ JSON.stringify( id ) } ${ all.length } times` + ( other.length ? `, with another ${ other.join( ', ' ) }: ${ all.map( ( row ) => JSON.stringify( row[ other[ 0 ] ] ) ).join( ' and ' ) }` : ', the same each time' );
  } );
}

const sources = read( 'content/sources.json' ).sources;
for ( const row of sources ) if ( typeof row.id !== 'string' || ! row.id ) findings.push( 'content/sources.json: an entry without an id: ' + JSON.stringify( row ).slice( 0, 120 ) );
for ( const x of twice( sources ) ) findings.push( 'content/sources.json lists ' + x );
const known = new Set( sources.map( ( row ) => row.id ) );

// every "sources": [ { "ref": id } ] of a file
function cited( x, out ) {
  if ( Array.isArray( x ) ) for ( const v of x ) cited( v, out );
  else if ( x && typeof x === 'object' ) for ( const [ k, v ] of Object.entries( x ) ) {
    if ( k === 'sources' && Array.isArray( v ) ) for ( const s of v ) if ( s && typeof s.ref === 'string' ) out.push( s.ref );
    cited( v, out );
  }
  return out;
}

let folders = 0, cards = 0, facts = 0, cites = 0;
for ( const dir of fs.readdirSync( path.join( ROOT, 'content' ), { withFileTypes: true } ).filter( ( d ) => d.isDirectory() ).map( ( d ) => d.name ).sort() ) {
  let any = false;
  for ( const [ file, key ] of [ [ 'cards.json', 'cards' ], [ 'facts.json', 'facts' ], [ 'tips.json', null ] ] ) {
    const p = `content/${ dir }/${ file }`;
    if ( ! fs.existsSync( path.join( ROOT, p ) ) ) continue;
    const data = read( p );
    any = true;
    if ( key ) {
      for ( const x of twice( data[ key ] ) ) findings.push( `${ p } lists ${ x }` );
      if ( key === 'cards' ) cards += ( data.cards || [] ).length; else facts += ( data.facts || [] ).length;
    }
    if ( file === 'cards.json' ) continue;
    const refs = cited( data, [] ), lost = [ ...new Set( refs.filter( ( id ) => ! known.has( id ) ) ) ];
    cites += refs.length;
    if ( lost.length ) findings.push( `${ p } cites ${ lost.length } source${ lost.length > 1 ? 's' : '' } that content/sources.json does not have: ${ lost.slice( 0, 8 ).join( ', ' ) }` );
  }
  if ( any ) folders ++;
}

// the English page's own books
const byId = new Map( sources.map( ( row ) => [ row.id, row ] ) );
const house = ( s ) => { const p = ( s.publisher || s.id ).toLowerCase(); return /gray|hithera|theodora/.test( p ) ? 'gray' : p.replace( /^wikipedia.*/, 'wikipedia' ); }; // (three sites print Gray's old text)
const english = ( refs ) => new Set( refs.map( ( s ) => byId.get( s.ref ) ).filter( ( s ) => s && ( s.lang || 'en' ) === 'en' ).map( house ) ).size;
let rows = 0, tips = 0;
for ( const dir of fs.readdirSync( path.join( ROOT, 'content' ), { withFileTypes: true } ).filter( ( d ) => d.isDirectory() ).map( ( d ) => d.name ).sort() ) {
  const file = ( f ) => { const p = `content/${ dir }/${ f }`; return fs.existsSync( path.join( ROOT, p ) ) ? read( p ) : null; };
  const inEnglish = ( x ) => ! x.langs || x.langs.includes( 'en' );
  for ( const r of file( 'relations.json' )?.relations || [] ) if ( r.sources?.length && ! r.fact && r.status !== 'disputed' && inEnglish( r ) && ( r.text?.en || r.detail?.en ) ) {
    rows ++;
    if ( english( r.sources ) < 2 ) findings.push( `content/${ dir }/relations.json ${ r.id }: the English page shows this row on fewer than two English sources: ${ r.sources.map( ( s ) => s.ref ).join( ', ' ) }` );
  }
  for ( const part of Object.values( file( 'tips.json' )?.parts || {} ) ) for ( const tip of part.tips || [] ) if ( tip.checked?.status === 'checked' && inEnglish( tip ) && tip.text?.en ) {
    tips ++;
    if ( english( tip.origin?.sources || [] ) < 1 ) findings.push( `content/${ dir }/tips.json ${ tip.id }: the English page shows this tip without an English source` );
  }
}

for ( const x of findings.slice( 0, 200 ) ) console.log( x );
console.log( findings.length ? `SOURCES: FAIL (${ findings.length })`
  : `SOURCES: PASS (${ sources.length } sources, each id once; ${ cards } cards and ${ facts } facts of ${ folders } folders, each id once in its list; ${ cites } citations of facts and tips all lead to a source; ${ rows } rows and ${ tips } tips of the English page stand on English ones)` );
process.exit( findings.length ? 1 : 0 );
