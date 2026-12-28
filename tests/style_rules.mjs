// A style rule that asks what an element holds ( :has( ... ) ) and then goes on to another element, as ".head:has(.step[hidden]) .fold",
// is very dear in Safari, on every iPad: whenever anything the question names changes anywhere in the page (above all the "hidden" of some
// element), the engine goes through every element there is. With the whole body on that is 24,000: 6 to 30 ms for each thing shown or put
// away, and a search in the parts list changes 1,370 of them: it held the page for 9 to 30 seconds (2026-12-28, live up to 11.9.0; in
// Chrome nothing was seen).
// Fine is a question about the very element that is styled: ".fold:has(~ .step[hidden])", ".head:has(.step[hidden])". Else: an element
// that comes before it in the page (".step[hidden] ~ .fold"), or a class that the code sets.
// usage: node tests/style_rules.mjs   -> one line per rule, then "STYLE RULES: PASS|FAIL"
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.join( path.dirname( fileURLToPath( import.meta.url ) ), '..' );

// the pieces of a text between the commas that stand in no bracket
const parts = ( s ) => { const out = [ '' ]; let deep = 0; for ( const c of s ) { if ( c === '(' || c === '[' ) deep ++; else if ( c === ')' || c === ']' ) deep --; if ( c === ',' && ! deep ) out.push( '' ); else out[ out.length - 1 ] += c; } return out.map( ( x ) => x.trim() ).filter( Boolean ); };

// does a selector go on to another element after a :has( ... )?
export function goesOn( selector ) {
  let deep = 0, asked = false;
  const s = selector.trim();
  for ( let i = 0; i < s.length; i ++ ) {
    if ( s.startsWith( ':has(', i ) ) asked = true;
    if ( s[ i ] === '(' || s[ i ] === '[' ) deep ++; else if ( s[ i ] === ')' || s[ i ] === ']' ) deep --;
    else if ( asked && ! deep && /[\s>+~]/.test( s[ i ] ) ) return true;
  }
  return false;
}

// every selector of a style text, with the line it begins in
export function* selectorsOf( css ) {
  const text = css.replace( /\/\*[^]*?\*\//g, ( c ) => c.replace( /[^\n]/g, ' ' ) );
  let from = 0;
  for ( let i = 0; i < text.length; i ++ ) {
    const c = text[ i ];
    if ( c === '{' ) {
      const head = text.slice( from, i ), at = from + head.search( /\S|$/ );
      if ( ! head.trim().startsWith( '@' ) ) for ( const s of parts( head ) ) yield { selector: s.replace( /\s+/g, ' ' ), line: text.slice( 0, at ).split( '\n' ).length };
      from = i + 1;
    } else if ( c === '}' || c === ';' ) from = i + 1;
  }
}

// the dear rules of the app: css/*.css, and the styles some of js/*.js bring along
export function dearRules( root = ROOT ) {
  const dear = [];
  let asked = 0;
  const look = ( file, css, first = 0 ) => { for ( const { selector, line } of selectorsOf( css ) ) if ( selector.includes( ':has(' ) ) { asked ++; if ( goesOn( selector ) ) dear.push( `${ file }:${ first + line } ${ selector }` ); } };
  for ( const f of fs.readdirSync( path.join( root, 'css' ) ).filter( ( f ) => f.endsWith( '.css' ) ).sort() ) look( 'css/' + f, fs.readFileSync( path.join( root, 'css', f ), 'utf8' ) );
  for ( const f of fs.readdirSync( path.join( root, 'js' ) ).filter( ( f ) => f.endsWith( '.js' ) ).sort() ) {
    const js = fs.readFileSync( path.join( root, 'js', f ), 'utf8' );
    if ( ! js.includes( ':has(' ) ) continue;
    for ( const m of js.matchAll( /`[^`]*`/g ) ) if ( m[ 0 ].includes( ':has(' ) && m[ 0 ].includes( '{' ) ) look( 'js/' + f, m[ 0 ].slice( 1, - 1 ), js.slice( 0, m.index ).split( '\n' ).length - 1 );
  }
  for ( const f of [ 'index.html' ] ) { const html = fs.readFileSync( path.join( root, f ), 'utf8' ); for ( const m of html.matchAll( /<style[^>]*>([^]*?)<\/style>/g ) ) look( f, m[ 1 ], html.slice( 0, m.index ).split( '\n' ).length - 1 ); }
  return { dear, asked };
}

if ( process.argv[ 1 ] === fileURLToPath( import.meta.url ) ) {
  // (the reader itself first: it must know the two kinds apart)
  const known = [ [ '.a:has(.b[hidden]) .c', true ], [ '.a:not(:has(.b)) > .c', true ], [ 'body:is(.x, :has(#c:not([hidden]))) #d', true ], [ '.a:has(.b) ~ .c:has(.d)', true ],
    [ '.a .c:has(~ .b[hidden])', false ], [ '.a:has(> button:nth-child(5))', false ], [ '#a:not(:empty):has(+ #b > :not([hidden]))::after', false ], [ '.a[hidden] ~ .c', false ] ];
  const wrong = known.filter( ( [ s, on ] ) => goesOn( s ) !== on );
  for ( const [ s ] of wrong ) console.log( 'read wrongly: ' + s );
  const { dear, asked } = dearRules( process.argv[ 2 ] ? path.resolve( process.argv[ 2 ] ) : ROOT );
  for ( const d of dear ) console.log( d );
  const pass = ! dear.length && ! wrong.length;
  console.log( `STYLE RULES: ${ pass ? 'PASS' : 'FAIL' } (${ asked } rules ask with :has, ${ dear.length } of them go on to another element)` );
  process.exit( pass ? 0 : 1 );
}
