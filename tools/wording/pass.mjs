#!/usr/bin/env node
// Has every text of the app been through the wording pass? The person's rule (2026-12-28): "Any new material should go
// through the english and Vietnamese wording and grammar pass". The steps for a new text are in README.md beside this
// file ("A new or changed text").
//   node tools/wording/pass.mjs                 the release check: exit 1 while a text of the app has not been read
//   node tools/wording/pass.mjs sheet OUT       writes the texts that nobody has read yet, both languages side by side:
//                                               OUT.md for a reader who did not write them, OUT.json for "record"
//   node tools/wording/pass.mjs record OUT.json ANSWERS NAME "who read"      enters what the reader has read
// A text is a sentence, a memory tip, a practice question, a name, a button or a line of a page (shown.mjs). It counts
// as read when its id stands in a file of read/: one file for each reading, so that two releases never write in the
// same one. A text that is changed later has another id and is read again. Only "record" writes there, and only what
// the reader has answered for. read/waiting.txt lists the texts of the inside views, which are written anew by their
// own release and go through the pass there; it only gets shorter.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { id, shown } from './shown.mjs';

const HERE = path.dirname( fileURLToPath( import.meta.url ) );
const ROOT = path.resolve( HERE, '../..' );
const READ = path.join( HERE, 'read' );
const [ command, ...args ] = process.argv.slice( 2 );

// ---- what has been read ---------------------------------------------------------------------------------------------
const idsOf = ( file ) => fs.readFileSync( path.join( READ, file ), 'utf8' ).split( '\n' ).filter( ( l ) => ! l.startsWith( '#' ) ).join( ' ' ).split( /\s+/ ).filter( Boolean );
export function writeReading( file, head, ids ) {
  const all = [ ...new Set( ids ) ].sort(), lines = [];
  for ( let i = 0; i < all.length; i += 12 ) lines.push( all.slice( i, i + 12 ).join( ' ' ) );
  fs.writeFileSync( path.join( READ, file ), head.map( ( l ) => '# ' + l + '\n' ).join( '' ) + lines.join( '\n' ) + '\n' );
}
const files = fs.readdirSync( READ ).filter( ( f ) => f.endsWith( '.txt' ) );
const read = new Set( files.filter( ( f ) => f !== 'waiting.txt' ).flatMap( idsOf ) );
const waiting = new Set( files.includes( 'waiting.txt' ) ? idsOf( 'waiting.txt' ) : [] );

// every text once, with its partner in the other language: { kind, file, at, near, times, vi, en, unread: [ 'vi', 'en' ] }
function entries() {
  const pairs = new Map();
  for ( const t of shown( ROOT ) ) {
    if ( ! pairs.has( t.pair ) ) pairs.set( t.pair, { kind: t.kind, file: t.file, at: t.at, near: t.near, times: 1 } );
    const p = pairs.get( t.pair );
    if ( p[ t.lang ] === undefined ) p[ t.lang ] = t.text;
  }
  const out = new Map();
  for ( const p of pairs.values() ) {
    p.unread = [ 'vi', 'en' ].filter( ( l ) => p[ l ] !== undefined && ! read.has( id( l, p[ l ] ) ) && ! waiting.has( id( l, p[ l ] ) ) );
    const key = JSON.stringify( [ p.vi, p.en ] );
    if ( out.has( key ) ) out.get( key ).times ++; else out.set( key, p );
  }
  return [ ...out.values() ];
}

const place = ( p ) => p.file + ( p.near ? ' ' + p.near : ' ' + p.at ) + ( p.times > 1 ? ` (${ p.times } places)` : '' );
const lines = ( p, before = '    ' ) => [ 'vi', 'en' ].filter( ( l ) => p[ l ] !== undefined ).map( ( l ) => `${ before }${ l.toUpperCase() }${ p.unread.includes( l ) ? '*' : ' ' } ${ p[ l ] }` ).join( '\n' );
const styleCheck = () => { const r = spawnSync( process.execPath, [ path.join( HERE, 'check.mjs' ) ], { encoding: 'utf8' } ); if ( r.status !== 0 ) console.log( r.stdout.trim() ); return r.status === 0; };
const stop = ( why ) => { console.log( why ); process.exitCode = 1; };

// ---- the release check ----------------------------------------------------------------------------------------------
function check() {
  const all = entries(), open = all.filter( ( p ) => p.unread.length );
  const texts = new Set( all.flatMap( ( p ) => [ 'vi', 'en' ].filter( ( l ) => p[ l ] !== undefined ).map( ( l ) => id( l, p[ l ] ) ) ) );
  const wait = [ ...texts ].filter( ( k ) => waiting.has( k ) && ! read.has( k ) ).length;
  const n = open.reduce( ( s, p ) => s + p.unread.length, 0 );
  if ( ! n ) { console.log( `WORDING PASS: PASS (${ texts.size - wait } texts have been read${ wait ? `; ${ wait } of the inside views wait for their own release` : '' })` ); return; }
  for ( const p of open.slice( 0, 40 ) ) console.log( place( p ) + '\n' + lines( p ) );
  if ( open.length > 40 ) console.log( `… and ${ open.length - 40 } more` );
  stop( `WORDING PASS: FAIL (${ n } texts have not been through the wording pass, marked * above; the steps: tools/wording/README.md, "A new or changed text")` );
}

// ---- the sheet for the reader ---------------------------------------------------------------------------------------
const BRIEF = `# Texts to read

You did not write these texts, and that is the point: read them as a stranger. They come from a 3D anatomy study app
that a Vietnamese medical student uses; the student said of its Vietnamese that the "grammar and language sucks", and
the same was asked for its English. You are the last reader before the student is.

Read the Vietnamese as a Vietnamese anatomy teacher and the English as the editor of an anatomy textbook (Gray's,
Moore; British spelling; terms after Terminologia Anatomica). The style rules are in tools/wording/README.md. A star
marks a new text; one without a star has been read before and stands there as its partner. Look for:

1. grammar, word choice and word order; a sentence that sounds translated ("nó" for a bone, a stiff passive, a word
   for word turn of the other language); a sentence that is hard to follow or can be read in two ways;
2. a wrong or unusual term, one thing with two names, the two languages mixed;
3. a slip in a side, a direction or a number. The two languages are two versions, each after its own books, and
   neither is a translation of the other: they may name different things (another attachment, another order of the
   bones). Put a "?" only where one of them looks wrong;
4. in a question: a blank (____) that hides the wrong words, an article or a number that does not fit, a prompt that
   gives the answer away;
5. in a name: is it the term that Vietnamese anatomy books (the VTT book first) and Terminologia Anatomica use? Names
   that the app has already are not to be changed: say it, the writer decides;
6. a sentence that says that books or sources differ: the app never shows one;
7. English that speaks of Vietnam, of a Vietnamese word or a Vietnamese book; a Vietnamese memory tip that quotes,
   translates or explains an English one, or that does not help a Vietnamese student to remember (a tip on where a Latin
   or Greek name comes from is good when its meaning leads to the part).

You do not check the anatomy against books, that was done elsewhere, but say so when something looks wrong.

Answer for every number, one line each, in a plain text file:

    1 ok
    2-9 ok
    10 vi: the whole new Vietnamese text, as it should stand
    10 en: the whole new English text
    11 ? your question or doubt

`;
function sheet( out ) {
  if ( ! styleCheck() ) return stop( 'No sheet: first correct what the style rules find.' );
  const open = entries().filter( ( p ) => p.unread.length );
  if ( ! open.length ) { console.log( 'Every text has been read.' ); return; }
  // questions made from one sentence with a name put in: read once, with three examples
  const names = [ ...new Set( [ ...shown( ROOT ) ].filter( ( t ) => t.kind === 'name' && t.text.length > 3 ).map( ( t ) => t.text.toLowerCase() ) ) ].sort( ( a, b ) => b.length - a.length );
  const shape = ( text = '' ) => { let s = text.toLowerCase(); for ( const n of names ) if ( s.includes( n ) ) s = s.split( n ).join( '·' ); return s.replace( /\d+|\b[ivx]+\b/g, '#' ); };
  const kinds = new Map(), list = [];
  for ( const p of open ) {
    const key = p.file.endsWith( '/questions.json' ) ? shape( p.vi ) + '|' + shape( p.en ) : null;
    if ( key && ! kinds.has( key ) ) kinds.set( key, [] );
    if ( key ) kinds.get( key ).push( p ); else list.push( { of: [ p ] } );
  }
  for ( const group of kinds.values() ) if ( group.length > 3 ) list.push( { of: group } ); else list.push( ...group.map( ( p ) => ( { of: [ p ] } ) ) );
  const order = [ 'content', 'tip', 'name', 'ui', 'word', 'page' ];
  list.sort( ( a, b ) => order.indexOf( a.of[ 0 ].kind ) - order.indexOf( b.of[ 0 ].kind ) || place( a.of[ 0 ] ).localeCompare( place( b.of[ 0 ] ) ) );
  let md = BRIEF;
  list.forEach( ( e, i ) => {
    e.n = i + 1;
    md += e.of.length === 1 ? `${ e.n }  ${ place( e.of[ 0 ] ) }\n${ lines( e.of[ 0 ] ) }\n\n`
      : `${ e.n }  ${ e.of.length } questions of one kind; the first three (a correction: write it for the first)\n${ e.of.slice( 0, 3 ).map( ( p ) => lines( p ) ).join( '\n' ) }\n\n`;
  } );
  fs.writeFileSync( out + '.md', md );
  fs.writeFileSync( out + '.json', JSON.stringify( list.map( ( e ) => ( { n: e.n, of: e.of.map( ( { vi, en, unread } ) => ( { vi, en, unread } ) ) } ) ) ) );
  console.log( `${ list.length } numbers, ${ open.reduce( ( s, p ) => s + p.unread.length, 0 ) } texts: ${ out }.md for the reader, ${ out }.json for "record"` );
}

// ---- entering a reading ---------------------------------------------------------------------------------------------
function record( sheetFile, answersFile, name, who ) {
  if ( ! who ) return stop( 'node tools/wording/pass.mjs record OUT.json ANSWERS NAME "who read"' );
  const list = JSON.parse( fs.readFileSync( sheetFile, 'utf8' ) ), answers = new Map(), wrong = [];
  for ( const line of fs.readFileSync( answersFile, 'utf8' ).split( '\n' ) ) {
    const m = /^\s*(\d+)(?:\s*[-–]\s*(\d+))?\s*:?\s*(ok|vi:|en:|kept:|\?)\s*(.*?)\s*$/i.exec( line );
    if ( ! m ) { if ( line.trim() ) wrong.push( 'not an answer: ' + line.trim().slice( 0, 160 ) ); continue; }
    for ( let n = + m[ 1 ]; n <= + ( m[ 2 ] || m[ 1 ] ); n ++ ) answers.set( n, { ...answers.get( n ), [ m[ 3 ].toLowerCase().replace( ':', '' ) ]: m[ 4 ] || true } );
  }
  const today = new Set( [ ...shown( ROOT ) ].map( ( t ) => id( t.lang, t.text ) ) ), ids = [];
  let corrected = 0, kept = 0;
  for ( const e of list ) {
    const a = answers.get( e.n );
    if ( ! a ) { wrong.push( `${ e.n }: no answer` ); continue; }
    if ( a[ '?' ] && ! a.kept ) { wrong.push( `${ e.n }: a question is open. Correct the text and have it read again, or write "${ e.n } kept: why it stays"` ); continue; }
    if ( a.kept ) kept ++;
    for ( const [ i, p ] of e.of.entries() ) for ( const l of p.unread ) {
      const now = id( l, i === 0 && typeof a[ l ] === 'string' ? a[ l ] : p[ l ] );
      if ( i === 0 && typeof a[ l ] === 'string' && ! today.has( now ) ) {
        if ( ! a.kept ) { wrong.push( `${ e.n } ${ l }: the reader wrote "${ a[ l ] }", the app does not say so. Put it in, or write "${ e.n } kept: why the text stays"` ); continue; }
        if ( today.has( id( l, p[ l ] ) ) ) ids.push( id( l, p[ l ] ) );
      } else if ( today.has( now ) ) { ids.push( now ); if ( now !== id( l, p[ l ] ) ) corrected ++; }
    }
  }
  if ( wrong.length ) { wrong.slice( 0, 60 ).forEach( ( w ) => console.log( w ) ); return stop( `Nothing entered: ${ wrong.length } answers are missing or open.` ); }
  if ( ! styleCheck() ) return stop( 'Nothing entered: first correct what the style rules find.' );
  const file = new Date().toISOString().slice( 0, 10 ) + '-' + name.toLowerCase().replace( /[^a-z0-9]+/g, '-' ) + '.txt';
  if ( fs.existsSync( path.join( READ, file ) ) ) return stop( `Nothing entered: tools/wording/read/${ file } is there already, take another name.` );
  writeReading( file, [ `${ name }: read by ${ who }`, `${ ids.length } texts, ${ corrected } corrected by the reader, ${ kept } kept as they were after a question` ], ids );
  ids.forEach( ( k ) => read.add( k ) );
  console.log( `tools/wording/read/${ file }: ${ ids.length } texts entered` );
  check();
}

if ( ! command ) check();
else if ( command === 'sheet' && args[ 0 ] ) sheet( args[ 0 ] );
else if ( command === 'record' ) record( ...args );
else stop( 'node tools/wording/pass.mjs [ sheet OUT | record OUT.json ANSWERS NAME "who read" ]' );
