// Two methods of one name in one class: the page loads, nothing is said, and the later one is used for both. That is what
// two branches make when each adds a method and happens to call it the same (2026-12-23: the tendon sheets' `_onBones` and
// the cartilage's, joined without a clash; every Play of a leg or arm muscle under a strap then failed).
// usage: node tests/one_name.mjs   -> one line per name, then "ONE NAME: PASS|FAIL"
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const JS = path.join( path.dirname( fileURLToPath( import.meta.url ) ), '..', 'js' );
const WORDS = new Set( [ 'if', 'for', 'while', 'switch', 'catch', 'function', 'return' ] );
const METHOD = /^(?:  |\t)(?:(static) )?(?:async )?(?:(get|set) )?([\w$#]+)\s*\(.*\{/;   // (one step in: the class's own)
let classes = 0, methods = 0, twice = 0;
for ( const file of fs.readdirSync( JS ).filter( ( f ) => f.endsWith( '.js' ) ).sort() ) {
  let name = null, seen = null;
  fs.readFileSync( path.join( JS, file ), 'utf8' ).split( '\n' ).forEach( ( line, i ) => {
    const c = /^(?:export )?(?:default )?class (\w+)/.exec( line );
    if ( c ) { name = c[ 1 ]; seen = new Map(); classes ++; return; }
    if ( ! name ) return;
    if ( line.startsWith( '}' ) ) { name = null; return; }
    const m = METHOD.exec( line );
    if ( ! m || WORDS.has( m[ 3 ] ) ) return;
    const key = [ m[ 1 ], m[ 2 ], m[ 3 ] ].filter( Boolean ).join( ' ' );
    methods ++;
    if ( seen.has( key ) ) { twice ++; console.log( `js/${ file }:${ i + 1 } ${ name }.${ key } is there already, at line ${ seen.get( key ) }` ); }
    else seen.set( key, i + 1 );
  } );
}
const pass = classes > 10 && methods > 100 && ! twice;
console.log( `ONE NAME: ${ pass ? 'PASS' : 'FAIL' } (${ methods } methods in ${ classes } classes, ${ twice } names twice)` );
process.exit( pass ? 0 : 1 );
