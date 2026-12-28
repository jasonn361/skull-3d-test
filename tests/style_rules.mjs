// A style rule that asks what an element holds ( :has( ... ) ) and then goes on to another element, as ".head:has(.step[hidden]) .fold",
// is very dear in Safari, on every iPad: whenever anything the question names changes anywhere in the page (above all the "hidden" of some
// element), the engine goes through every element there is. With the whole body on that is 24,000: 6 to 30 ms for each thing shown or put
// away, and a search in the parts list changes 1,370 of them: it held the page for 9 to 30 seconds (2026-12-28, live up to 11.9.0; in
// Chrome nothing was seen).
// Fine is a question about the very element that is styled: ".head:has(.step.gone)", ".fold:has(~ .step.gone)". Else: an element
// that comes before it in the page (".step.gone ~ .fold"), or a class that the code sets.
// Never "hidden" in a question about ANOTHER element, in whatever form (":has(.step[hidden])", ".step[hidden] ~ .fold",
// ":nth-child(odd of :not([hidden]))"): it is asked at every single thing the page shows or puts away. 21 such rules made the rows of
// the parts list six times as dear (1,081 rows: 30 ms, without the rules 5 ms; 2026-12-28). A class of its own on the element that is
// styled, set where the other one comes or goes (js/ui.js showAction), costs nothing.
// And: the stage's edges (--stage-l ...) stand at the root and end at the few elements that read them (css/app.css, "end at the few that stand by them").
// A rule somewhere else that reads one would get nothing: it is named here.
// And no blur of what lies behind an element (backdrop-filter): over the model Safari works it out anew in every frame for as long as the element is
// there. The two cards that had one were 97 % solid: nobody saw it (2026-12-28).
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

// does a selector ask whether ANOTHER element is hidden: in a :has( ... ) or an :nth-...( of ... ), or of one that stands before it ( ~ + )?
export function asksHidden( selector ) {
  const open = []; // what each open bracket belongs to
  let here = false; // the element read just now is asked for its "hidden"
  const s = selector.trim();
  for ( let i = 0; i < s.length; i ++ ) {
    const c = s[ i ];
    if ( s.startsWith( '[hidden', i ) ) { if ( open.some( ( x ) => x ) ) return true; here = true; }
    if ( c === '(' ) open.push( /:(has|nth-[\w-]+)$/.test( s.slice( 0, i ) ) ); else if ( c === ')' ) open.pop();
    else if ( c === '[' ) while ( s[ i ] !== ']' ) i ++;
    else if ( ( c === '~' || c === '+' ) && here && ! open.some( ( x ) => x ) ) return true;
    else if ( ( c === '>' || c === ',' || ( /\s/.test( c ) && ! /^\s*[~+]/.test( s.slice( i ) ) ) ) && ! open.length ) here = false;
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
  const look = ( file, css, first = 0 ) => {
    for ( const { selector, line } of selectorsOf( css ) ) {
      const has = selector.includes( ':has(' );
      if ( has ) asked ++;
      if ( has && goesOn( selector ) ) dear.push( `${ file }:${ first + line } ${ selector }   goes on to another element after :has` );
      else if ( asksHidden( selector ) ) dear.push( `${ file }:${ first + line } ${ selector }   asks whether another element is hidden` );
    }
  };
  for ( const f of fs.readdirSync( path.join( root, 'css' ) ).filter( ( f ) => f.endsWith( '.css' ) ).sort() ) look( 'css/' + f, fs.readFileSync( path.join( root, 'css', f ), 'utf8' ) );
  for ( const f of fs.readdirSync( path.join( root, 'js' ) ).filter( ( f ) => f.endsWith( '.js' ) ).sort() ) {
    const js = fs.readFileSync( path.join( root, 'js', f ), 'utf8' );
    if ( ! js.includes( ':has(' ) && ! js.includes( '[hidden]' ) ) continue;
    for ( const m of js.matchAll( /`[^`]*`/g ) ) if ( /:has\(|\[hidden\]/.test( m[ 0 ] ) && /\{[^{}$]*:[^{}]*\}/.test( m[ 0 ] ) ) look( 'js/' + f, m[ 0 ].slice( 1, - 1 ), js.slice( 0, m.index ).split( '\n' ).length - 1 );
  }
  for ( const f of [ 'index.html' ] ) { const html = fs.readFileSync( path.join( root, f ), 'utf8' ); for ( const m of html.matchAll( /<style[^>]*>([^]*?)<\/style>/g ) ) look( f, m[ 1 ], html.slice( 0, m.index ).split( '\n' ).length - 1 ); }
  return { dear, asked };
}

// every rule of a style text that reads or writes one of these names: its selectors, the line it begins in, its text
export function* rulesOf( css ) {
  const text = css.replace( /\/\*[^]*?\*\//g, ( c ) => c.replace( /[^\n]/g, ' ' ) );
  for ( const m of text.matchAll( /([^{};]+)\{([^{}]*)\}/g ) ) yield { selectors: parts( m[ 1 ] ).map( ( x ) => x.trim().replace( /\s+/g, ' ' ) ), body: m[ 2 ], line: text.slice( 0, m.index + m[ 1 ].search( /\S/ ) ).split( '\n' ).length };
}

// the rules that read an edge of the stage without being named where the edges end (css/app.css)
export function lostEdges( root = ROOT ) {
  const files = [ ...fs.readdirSync( path.join( root, 'css' ) ).filter( ( f ) => f.endsWith( '.css' ) && f !== 'test.css' ).map( ( f ) => 'css/' + f ), ...fs.readdirSync( path.join( root, 'js' ) ).filter( ( f ) => f.endsWith( '.js' ) ).map( ( f ) => 'js/' + f ) ];
  const texts = files.map( ( f ) => { const t = fs.readFileSync( path.join( root, f ), 'utf8' ); return [ f, f.endsWith( '.css' ) ? [ [ t, 0 ] ] : [ ...t.matchAll( /`[^`]*`/g ) ].filter( ( m ) => m[ 0 ].includes( 'var(--' ) && m[ 0 ].includes( '{' ) ).map( ( m ) => [ m[ 0 ].slice( 1, - 1 ), t.slice( 0, m.index ).split( '\n' ).length - 1 ] ) ]; } );
  let end = null;
  for ( const [ f, list ] of texts ) if ( f === 'css/app.css' ) for ( const [ css ] of list ) for ( const r of rulesOf( css ) ) if ( /--stage-l:\s*initial/.test( r.body ) ) end = r;
  if ( ! end ) return [ 'css/app.css: the rule where the edges of the stage end (--stage-l: initial ...) is gone' ];
  const names = [ ...end.body.matchAll( /(--[\w-]+):\s*initial/g ) ].map( ( m ) => m[ 1 ] );
  const own = ( end.selectors.find( ( s ) => s.startsWith( '#app > :not(' ) ) || '' ).match( /#[\w-]+/g )?.slice( 1 ) || []; // (the first is #app itself)
  const lost = [], reads = new RegExp( 'var\\(\\s*(' + names.join( '|' ) + ')\\b' );
  for ( const id of own ) if ( ! end.selectors.some( ( s ) => s.startsWith( id + ' > ' ) ) ) lost.push( 'css/app.css:' + end.line + ' ' + id + ' reads the edges, but its own elements are not named in the second list' );
  for ( const [ f, list ] of texts ) for ( const [ css, first ] of list ) for ( const r of rulesOf( css ) ) {
    const read = r.body.match( reads )?.[ 1 ];
    if ( ! read ) continue;
    for ( const s of r.selectors ) {
      const last = s.split( /[\s>+~]+(?![^(\[]*[)\]])/ ).pop(); // (the element that is styled)
      if ( /^(:root|html|body)/.test( last ) || own.some( ( id ) => new RegExp( id + '(?![\\w-])' ).test( last ) ) || last === '.loading' || /^[.#]np-full(?![\w-])/.test( last ) ) continue;
      lost.push( `${ f }:${ first + r.line } ${ s } reads ${ read }, which ends before it (css/app.css:${ end.line })` );
    }
  }
  return lost;
}

// the elements that blur what lies behind them
export function blurs( root = ROOT ) {
  const files = [ 'index.html', ...[ 'css', 'js' ].flatMap( ( d ) => fs.readdirSync( path.join( root, d ) ).filter( ( f ) => /\.(css|js)$/.test( f ) ).sort().map( ( f ) => d + '/' + f ) ) ];
  return files.flatMap( ( f ) => fs.readFileSync( path.join( root, f ), 'utf8' ).split( '\n' ).flatMap( ( l, i ) => ( /backdrop-filter:\s*(?!none)\w/.test( l ) ? [ `${ f }:${ i + 1 } blurs what lies behind it (backdrop-filter)` ] : [] ) ) );
}

if ( process.argv[ 1 ] === fileURLToPath( import.meta.url ) ) {
  // (the reader itself first: it must know the two kinds apart)
  const known = [ [ '.a:has(.b[hidden]) .c', true ], [ '.a:not(:has(.b)) > .c', true ], [ 'body:is(.x, :has(#c:not([hidden]))) #d', true ], [ '.a:has(.b) ~ .c:has(.d)', true ],
    [ '.a .c:has(~ .b[hidden])', false ], [ '.a:has(> button:nth-child(5))', false ], [ '#a:not(:empty):has(+ #b > :not([hidden]))::after', false ], [ '.a[hidden] ~ .c', false ] ];
  const hides = [ [ '.a:has(.b[hidden])', true ], [ '.a:has(> .b:not([hidden]) .c)', true ], [ '.b[hidden] ~ .a', true ], [ '.b:not([hidden]) + .a', true ], [ '#x .b[hidden]+.a', true ], [ '.a:nth-child(odd of :not([hidden]))', true ],
    [ '.a[hidden]', false ], [ '.a:not([hidden]) > .b ~ .c', false ], [ '.a[hidden] .b + .c', false ], [ '.a:not([hidden]):has(~ .c)', false ], [ '.a ~ .b[hidden]', false ], [ '.a:nth-child(2):not([hidden]) .b', false ] ];
  const wrong = [ ...known.filter( ( [ s, on ] ) => goesOn( s ) !== on ), ...hides.filter( ( [ s, on ] ) => asksHidden( s ) !== on ) ];
  for ( const [ s ] of wrong ) console.log( 'read wrongly: ' + s );
  const { dear, asked } = dearRules( process.argv[ 2 ] ? path.resolve( process.argv[ 2 ] ) : ROOT );
  for ( const d of dear ) console.log( d );
  const lost = lostEdges( process.argv[ 2 ] ? path.resolve( process.argv[ 2 ] ) : ROOT );
  for ( const d of lost ) console.log( d );
  const blur = blurs( process.argv[ 2 ] ? path.resolve( process.argv[ 2 ] ) : ROOT );
  for ( const d of blur ) console.log( d );
  const pass = ! dear.length && ! wrong.length && ! lost.length && ! blur.length;
  console.log( `STYLE RULES: ${ pass ? 'PASS' : 'FAIL' } (${ asked } rules ask with :has; ${ dear.length } rules are dear in Safari; ${ lost.length } read an edge of the stage that does not reach them; ${ blur.length } blur what lies behind them)` );
  process.exit( pass ? 0 : 1 );
}
