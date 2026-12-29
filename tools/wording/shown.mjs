// Every text that the app shows, with its place: one list for the style rules (check.mjs) and for the question
// whether somebody has read it (pass.mjs). The data files and fields are the same as in texts.py (fix.py, review.py).
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

export const id = ( lang, text ) => crypto.createHash( 'sha1' ).update( lang + '\0' + text ).digest( 'hex' ).slice( 0, 10 );

// no text of the app: where the muscles are cut, the list of sources, how far parts spread, Latin names, search words
const SKIP = /(^|\/)content\/(drape\/|sources\.json$)|_spread\.json$|(^|\/)(latin_names|search_abbr)\.json$/;
const NAME_FILES = /(^|\/)(content\/index|entities|subparts|alt_names)\.json$/;   // names only
// a text under one of these keys is a name or a heading, not a sentence (tools/names and tools/caps look after those)
const NAME_KEYS = new Set( [ 'names', 'name', 'label', 'short', 'kind_name', 'object', 'title', 'accept_text', 'find', 'muscles',
  'item_names', 'parts', 'la', 'vi_alt', 'en_alt', 'aka' ] );
const NEVER_SHOWN = [ 'accept_text', 'find', 'la' ];   // answers that are taken when typed, search words, Latin
const LANG = { vi: 'vi', en: 'en', vi_alt: 'vi', en_alt: 'en' };
const TEST_CODE = /cases|selftest|devicetest|speedtest/;
const VIETNAMESE = /[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]/i;
const WORD = /\p{L}{2}/u;

function dataFiles( root ) {
  const out = [];
  const walk = ( d ) => { for ( const e of fs.readdirSync( d, { withFileTypes: true } ) ) { const f = path.join( d, e.name ); if ( e.isDirectory() ) walk( f ); else if ( e.name.endsWith( '.json' ) ) out.push( f ); } };
  walk( path.join( root, 'content' ) );
  const models = path.join( root, 'models' );
  const lists = [ path.join( models, 'manifest.json' ) ];
  for ( const e of fs.readdirSync( models, { withFileTypes: true } ) ) if ( e.isDirectory() ) lists.push( path.join( models, e.name, 'landmarks.json' ), path.join( models, e.name, 'manifest.json' ) );
  return out.concat( lists.filter( ( f ) => fs.existsSync( f ) ) ).map( ( f ) => path.relative( root, f ).split( path.sep ).join( '/' ) ).filter( ( f ) => ! SKIP.test( f ) ).sort();
}

// What the page of a language never shows is no text to read (js/content.js, js/progress.js): a row for the other
// language ("langs"), a fact that is not cross-checked, a line or a question that tells such a fact, a tip that nobody
// has checked. A name and a heading of the parts list stay: a note made on one page is read on the other. told: "id lang" of every fact that is shown.
function factsTold( files, read ) {
  const told = new Set(), known = new Set();
  for ( const file of files ) if ( path.basename( file ) === 'facts.json' ) for ( const f of read( file ).facts || [] ) {
    known.add( f.id );
    if ( f.status === 'cross_checked' ) for ( const l of f.langs || [ 'vi', 'en' ] ) told.add( f.id + ' ' + l );
  }
  return ( ids, l ) => ids.every( ( i ) => ! known.has( i ) || told.has( i + ' ' + l ) );
}
const tells = ( o, base ) => base === 'facts.json' && o.text && o.id ? [ o.id ] : base === 'questions.json' && o.kind
  ? [ o.fact, ...( o.kind === 'reveal' && o.template === 'identity' ? [] : o.facts || [] ), ...Object.values( o.why || {} ) ].filter( ( i ) => typeof i === 'string' ) : o.facts_in_text || [];

function* dataTexts( root ) {
  const files = dataFiles( root ), read = ( file ) => JSON.parse( fs.readFileSync( path.join( root, file ), 'utf8' ) ), told = factsTold( files, read );
  for ( const file of files ) {
    const names = NAME_FILES.test( file ), json = path.basename( file ), base = json === 'tips.json' ? 'tip' : 'content';
    const stack = [ [ read( file ), [], null, [ 'vi', 'en' ] ] ];
    while ( stack.length ) {
      const [ o, p, near, on ] = stack.pop();
      if ( typeof o === 'string' ) {
        const keys = p.filter( ( k ) => typeof k === 'string' ), key = keys[ keys.length - 1 ], lang = LANG[ key ];
        if ( ! lang || ! o.trim() || keys.some( ( k ) => NEVER_SHOWN.includes( k ) ) ) continue;
        const named = keys.filter( ( k ) => NAME_KEYS.has( k ) );
        const isName = names || ( named.length && ! ( named.length === 1 && named[ 0 ] === 'parts' && keys.includes( 'tips' ) ) ); // (tips.json keeps its tips under "parts": no names)
        const kind = isName ? 'name' : keys.includes( 'ui_text' ) ? ( /\s/.test( o.trim() ) ? 'ui' : 'word' ) : base;
        if ( kind !== 'name' && ! on.includes( lang ) ) continue;
        yield { file, at: p.join( '/' ), where: file + '#' + ( near || p.slice( 0, -1 ).join( '/' ) ) + '#' + lang, near, lang, kind, text: o,
          pair: file + '#' + ( key === lang ? p.filter( ( k ) => k !== lang ) : p ).join( '/' ) };
      } else if ( Array.isArray( o ) ) o.forEach( ( v, i ) => stack.push( [ v, p.concat( i ), near, on ] ) );
      else if ( o && typeof o === 'object' ) {
        const here = typeof o.id === 'string' ? o.id : near, ids = tells( o, json );
        const still = on.filter( ( l ) => ( ! Array.isArray( o.langs ) || json === 'tree.json' || o.langs.includes( l ) ) && told( ids, l ) && ! ( base === 'tip' && o.text && ( o.checked?.status !== 'checked' || o.fixed_line || ( l === 'vi' && o.origin?.type === 'circulating-en' ) ) ) );
        for ( const [ k, v ] of Object.entries( o ) ) stack.push( [ v, p.concat( k ), here, still ] );
      }
    }
  }
}

// the words in a piece of code: every { vi: '…', en: '…' }, then any other string with Vietnamese letters
const PAIR = /(?<![-\w])["']?\b(en|vi)["']?\s*:\s*(['"`])((?:\\.|(?!\2).)*)\2/g;
const plain = ( s ) => { try { return JSON.parse( '"' + s.replace( /\\'/g, "'" ).replace( /(?<!\\)"/g, '\\"' ) + '"' ); } catch { return s; } };
function* codeTexts( file, src ) {
  const line = ( i ) => 'line ' + src.slice( 0, i ).split( '\n' ).length;
  const made = ( lang, raw, i, pair ) => { const text = plain( raw ); return { file, at: line( i ), where: file + '#' + id( lang, text ), near: null, lang, kind: /\s/.test( text.trim() ) ? 'ui' : 'word', text, pair: file + '#' + pair }; };
  const taken = [];
  let last = null;
  for ( const m of src.matchAll( PAIR ) ) {
    const end = m.index + m[ 0 ].length;
    taken.push( [ m.index, end ] );
    const second = last && last.lang !== m[ 1 ] && m.index - last.end < 20;
    const pair = second ? last.pair : m.index;
    last = second ? null : { lang: m[ 1 ], end, pair };
    if ( m[ 3 ].trim() ) yield made( m[ 1 ], m[ 3 ], m.index, pair );
  }
  let at = 0;
  for ( const l of src.split( '\n' ) ) {
    const code = l.replace( /(^|\s)\/\/.*$/, '$1' );
    if ( ! /^\s*(\/?\*|\/\/)/.test( l ) ) for ( const m of code.matchAll( /(['"`])((?:\\.|(?!\1).)*)\1/g ) ) {
      const i = at + m.index;
      if ( VIETNAMESE.test( m[ 2 ] ) && ! taken.some( ( [ a, b ] ) => i >= a && i < b ) ) yield made( 'vi', m[ 2 ], i, i );
    }
    at += l.length + 1;
  }
}

const SIGNS = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', ldquo: '“', rdquo: '”', lsquo: '‘', rsquo: '’', ndash: '–', mdash: '—', hellip: '…', times: '×', copy: '©', larr: '←', rarr: '→', middot: '·' };
const unescape = ( s ) => s.replace( /&(?:#x([0-9a-f]+)|#(\d+)|(\w+));/gi, ( all, hex, dec, word ) => ( hex ? String.fromCodePoint( parseInt( hex, 16 ) ) : dec ? String.fromCodePoint( + dec ) : SIGNS[ word ] ?? all ) );
function* pageTexts( root ) {
  for ( const file of fs.readdirSync( root ).filter( ( f ) => f.endsWith( '.html' ) ).sort() ) {
    const src = fs.readFileSync( path.join( root, file ), 'utf8' );
    for ( const m of src.matchAll( /<script\b[^>]*>([^]*?)<\/script>/g ) ) yield* codeTexts( file, m[ 1 ] );
    const body = src.replace( /<!--[^]*?-->/g, '' ).replace( /<(script|style|svg)\b[^]*?<\/\1>/g, '' );
    const said = [ ...body.matchAll( /\s(?:aria-label|title|placeholder|alt)="([^"]*)"/g ) ].map( ( m ) => m[ 1 ] )
      .concat( body.replace( /<\/?(a|b|strong|em|i|u|code|cite|small|sup|sub)\b[^>]*>/g, '' ).split( /<[^>]+>/ ) );
    for ( const raw of said ) {
      const text = unescape( raw ).replace( /\s+/g, ' ' ).trim();
      if ( ! WORD.test( text ) ) continue;
      const lang = VIETNAMESE.test( text ) ? 'vi' : 'en';
      yield { file, at: 'page', where: file + '#' + id( lang, text ), near: null, lang, kind: 'page', text, pair: file + '#' + id( lang, text ) };
    }
  }
}

// { file, at, where, near, lang, kind, text, pair }. kind: 'content' (a sentence of a card, fact, question …), 'tip'
// (memory tips speak to the student), 'ui' (the page's own words, two words or more), 'word' (one word on a button),
// 'page' (written into a page), 'name'. near: the id of the card, fact or question the text belongs to. where: the
// same with its file, and the same when the text itself is corrected: known.json lists the old texts by it. pair: the
// same for a text in the two languages.
export function* shown( root ) {
  yield* dataTexts( root );
  for ( const f of fs.readdirSync( path.join( root, 'js' ) ).sort() ) if ( f.endsWith( '.js' ) && ! TEST_CODE.test( f ) ) yield* codeTexts( 'js/' + f, fs.readFileSync( path.join( root, 'js', f ), 'utf8' ) );
  yield* pageTexts( root );
}
