#!/usr/bin/env node
// Release number helper (VERSIONING.md). Every release that goes to main (= live) runs this once.
//
//   node tools/bump_version.mjs patch    9.0.0 -> 9.0.1   a fix, wording, data correction
//   node tools/bump_version.mjs minor    9.0.1 -> 9.1.0   a new feature, landmarks, a new view or region
//   node tools/bump_version.mjs major    9.1.0 -> 10.0.0  a milestone: a new body system or layer, a big redesign
//   node tools/bump_version.mjs 9.4.0                     set an exact number (only upward)
//   node tools/bump_version.mjs --show                    print the current number
//   node tools/bump_version.mjs --check                   exit 1 when the files disagree
//
// It writes, in one go: index.html <meta name="app-version">, the old-style stamp
// <meta name="skull-version"> (kept so iPads on builds before 9.0.0 still see the new build as newer),
// every ?v= cache-busting reference in index.html, and VERSION in test.html.
// Several threads release at once: run it AFTER merging the newest origin/main into your branch, and
// check the number is still above main's right before merging.
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join( dirname( fileURLToPath( import.meta.url ) ), '..' );
const INDEX = join( ROOT, 'index.html' ), TEST = join( ROOT, 'test.html' );
const SEMVER = /^(\d+)\.(\d+)\.(\d+)$/;

const parse = ( v ) => { const m = SEMVER.exec( v ); if ( ! m ) throw new Error( `not a version: ${ v }` ); return m.slice( 1 ).map( Number ); };
const cmp = ( a, b ) => { for ( let i = 0; i < 3; i ++ ) if ( a[ i ] !== b[ i ] ) return a[ i ] - b[ i ]; return 0; };
// the old "YYYY-MM-DD.N" stamp for a version: the day after the last old series, N grows with the version
export const legacyStamp = ( v ) => { const [ a, b, c ] = parse( v ); if ( b > 999 || c > 999 ) throw new Error( 'minor and patch must stay below 1000' ); return `2026-12-09.${ a * 1e6 + b * 1e3 + c }`; };

function read() {
  const index = readFileSync( INDEX, 'utf8' ), test = readFileSync( TEST, 'utf8' );
  const app = /<meta name="app-version" content="([^"]*)">/.exec( index )?.[ 1 ];
  const legacy = /<meta name="skull-version" content="([^"]*)">/.exec( index )?.[ 1 ];
  const refs = [ ...index.matchAll( /\?v=([^"'\s)]+)/g ) ].map( ( m ) => m[ 1 ] );
  const testV = /var VERSION = '([^']*)'/.exec( test )?.[ 1 ];
  return { index, test, app, legacy, refs, testV };
}
function problems( s ) {
  const out = [];
  if ( ! s.app || ! SEMVER.test( s.app ) ) out.push( `index.html app-version is "${ s.app }"` );
  else {
    if ( s.legacy !== legacyStamp( s.app ) ) out.push( `skull-version is "${ s.legacy }", want "${ legacyStamp( s.app ) }"` );
    const bad = [ ...new Set( s.refs.filter( ( r ) => r !== s.app ) ) ];
    if ( bad.length ) out.push( `?v= references not at ${ s.app }: ${ bad.join( ', ' ) }` );
    if ( ! s.refs.length ) out.push( 'no ?v= references found in index.html' );
    if ( s.testV !== s.app ) out.push( `test.html VERSION is "${ s.testV }"` );
  }
  return out;
}

const arg = process.argv[ 2 ];
const s = read();
if ( arg === '--show' ) { console.log( s.app ); process.exit( 0 ); }
if ( arg === '--check' ) {
  const p = problems( s );
  if ( p.length ) { console.error( 'version mismatch:\n  ' + p.join( '\n  ' ) ); process.exit( 1 ); }
  console.log( `ok ${ s.app }` ); process.exit( 0 );
}
if ( ! arg ) { console.error( 'usage: node tools/bump_version.mjs patch|minor|major|X.Y.Z|--show|--check' ); process.exit( 2 ); }

const cur = parse( s.app );
let next;
if ( arg === 'patch' ) next = [ cur[ 0 ], cur[ 1 ], cur[ 2 ] + 1 ];
else if ( arg === 'minor' ) next = [ cur[ 0 ], cur[ 1 ] + 1, 0 ];
else if ( arg === 'major' ) next = [ cur[ 0 ] + 1, 0, 0 ];
else next = parse( arg.replace( /^v/, '' ) );
if ( cmp( next, cur ) <= 0 ) { console.error( `refused: ${ next.join( '.' ) } is not above ${ s.app }` ); process.exit( 1 ); }
const v = next.join( '.' );

let index = s.index
  .replace( /<meta name="app-version" content="[^"]*">/, `<meta name="app-version" content="${ v }">` )
  .replace( /<meta name="skull-version" content="[^"]*">/, `<meta name="skull-version" content="${ legacyStamp( v ) }">` )
  .replace( /\?v=[^"'\s)]+/g, `?v=${ v }` );
const test = s.test.replace( /var VERSION = '[^']*'/, `var VERSION = '${ v }'` );
writeFileSync( INDEX, index );
writeFileSync( TEST, test );
const p = problems( read() );
if ( p.length ) { console.error( 'written, but:\n  ' + p.join( '\n  ' ) ); process.exit( 1 ); }
console.log( `${ s.app } -> ${ v }` );
