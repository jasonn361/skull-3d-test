#!/usr/bin/env node
// Capitalization check for every name, label and sentence of the app's content and UI text, in both
// languages (person, 2026-12-17/18: "not all titles and headers and text follow proper capitalization").
// Rules (sentence case, VI and EN alike):
//  - a NAME (a part, landmark, joint ... as stored) is lower case: the UI capitalises it where it stands alone
//    and it reads right inside a sentence. Only proper names (eponyms, places, systems), acronyms, Roman
//    numerals and letters keep capitals.
//  - a LABEL (a title, group, region, layer, button, tab) starts with a capital; the rest is lower case
//    except proper names.
//  - a SENTENCE starts with a capital, so does every sentence after . ! ?; capitals inside only for proper names.
//  - a FRAGMENT (a phrase glued to a name in the page) may start lower case; no capitals inside.
// Every field holding {vi, en} text must have a rule here: a new kind of field fails until it is listed.
// In every kind of text: no id or key where words should stand ("... vào cartilage.costal 5", "show_all"), and one
// way to write the dash: "khớp cùng – cụt" with spaces between two names (Vietnamese), "II–IV" without in a run.
// Run: node tools/caps/check.mjs [--json]; exit 1 when anything is wrong. Part of the release gate.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '../..' );
const PROPER = new Set( JSON.parse( fs.readFileSync( path.join( ROOT, 'tools/caps/proper_words.json' ), 'utf8' ) ).words );

// the rule of a field, from the file kind and the keys above the {vi, en} pair (ids folded to <id>)
const RULES = [
  [ /^alt_names\.json:names\/.+$/, 'name' ],
  [ /^cards\.json:cards\/names$/, 'name' ], // group cards: label (below, by type)
  [ /^cards\.json:cards\/scale_note$/, 'sentence' ],
  [ /^cards\.json:text\/(core|extra)$/, 'sentence' ],
  [ /^entities\.json:entities\/names$/, 'name' ],
  [ /^entities\.json:names\/short$/, 'name' ],
  [ /^index\.json:entities\/.+$/, 'name' ],
  [ /^facts\.json:facts\/object$/, 'name' ],
  [ /^facts\.json:facts\/text$/, 'sentence' ],
  [ /^facts\.json:muscles$/, 'name' ],
  [ /^facts\.json:muscles\/disputed$/, 'sentence' ],
  [ /^facts\.json:.*disputed$/, 'sentence' ],
  [ /^(joints|motions)\.json:.+\/(name|kind_name)$/, 'name' ],
  [ /^motions\.json:labels\/.+$/, 'fragment' ],
  [ /^muscle_roles\.json:roles\/.+$/, 'sentence' ], // why a muscle matters (tools/motions/roles.py)
  [ /^layers\.json:layers(\/short)?$/, 'label' ], // (short: the name on a layer's button)
  [ /^manifest\.json:.+$/, 'label' ],
  [ /^pack\.json:label$/, 'label' ],
  [ /^questions\.json:<id>\/<id>$/, 'name' ],
  [ /^questions\.json:item_names\/.+$/, 'name' ], // a part of another view, named as an answer (the femur in the pelvis view)
  [ /^questions\.json:option_names\/.+$/, 'option' ],
  [ /^questions\.json:questions\/prompt$/, 'sentence' ],
  [ /^questions\.json:questions\/text$/, 'sentence' ],
  [ /^questions\.json:why_text\/.+$/, 'why' ],
  [ /^relation_types\.json:layers$/, 'label' ],
  [ /^relation_types\.json:.+$/, 'fragment' ],
  [ /^relations\.json:(notes|relations)\/text$/, 'sentence' ],
  [ /^relations\.json:relations\/(action|detail)$/, 'fragment' ],
  [ /^subparts\.json:<id>$/, 'name' ],
  [ /^tips\.json:.+\/names$/, 'name' ],
  [ /^tips\.json:tips\/(text|why)$/, 'mnemonic' ],
  [ /^tips\.json:tips\/caveat$/, 'sentence' ],
  [ /^tree\.json:(children\/label|children\/short|children\/full|label|nodes\/label)$/, 'label' ],
  [ /^i18n:.+$/, 'ui' ],
];
const KEEP = new Set( [ 'vi_alt', 'why_text', 'option_names', 'scale_note', 'item_names', 'kind_name' ] );
const IDK = /[._\s]|^[a-z]+\d/;
const fold = ( k ) => ( IDK.test( k ) && ! KEEP.has( k ) ) ? '<id>' : k;
const LANGS = new Set( [ 'vi', 'en', 'vi_alt' ] );

const WORD = /[\p{L}][\p{L}\p{M}'’]*/gu;
const ROMAN = /^(?=[IVXLC])M*(C[MD]|D?C{0,3})(X[CL]|L?X{0,3})(I[XV]|V?I{0,3})$/;
// a capital that is fine anywhere: acronyms (TMJ, ACL, MB2), single letters (point A, chữ Y), Roman
// numerals, words with a capital inside (ADduct, ISchium: mnemonic letters), known proper names
const okCap = ( w ) => w.length === 1 || w === w.toUpperCase() || ROMAN.test( w ) || /\p{Lu}.*\p{Lu}/u.test( w ) || PROPER.has( w ) || PROPER.has( w.replace( /['’]s$/, '' ) );
const startsUpper = ( s ) => { const m = s.match( /\p{L}/u ); return m ? m[ 0 ] !== m[ 0 ].toLowerCase() : null; };
const firstWord = ( s ) => ( s.match( WORD ) || [ '' ] )[ 0 ];
// capitals after the start that are not at a sentence start, after a colon, a quote, a bracket, a dash list
function midCaps( s ) {
  const bad = [];
  for ( const m of s.matchAll( WORD ) ) {
    const w = m[ 0 ];
    if ( w[ 0 ] === w[ 0 ].toLowerCase() || okCap( w ) ) continue;
    const pre = s.slice( 0, m.index ).replace( /[\s ]+$/, '' );
    if ( ! pre || /[.!?:;“"'‘(\[«—–\-•·/…>+=\n]$/.test( pre ) || /\{[a-z_]+\}$/.test( pre ) ) continue;
    bad.push( w );
  }
  return bad;
}
const ABBR = /\b(e\.g|i\.e|vs|cf|St|approx|Fig|No|ca|etc|tr|TS|ThS|GS|PGS)\.$/;
function sentenceStarts( s ) {
  const bad = [];
  for ( const m of s.matchAll( /([.!?])[\s ]+(\p{Ll}[\p{L}]*)/gu ) ) {
    const pre = s.slice( 0, m.index + 1 );
    if ( ABBR.test( pre ) || /\d\.$/.test( pre ) && /^\d/.test( s.slice( m.index - 1 ) ) ) continue;
    if ( /\.\.\.$|…$/.test( pre ) ) continue;
    if ( ( pre.match( /\(/g ) || [] ).length > ( pre.match( /\)/g ) || [] ).length ) continue; // an aside in brackets
    bad.push( m[ 2 ] );
  }
  return bad;
}

// An id or a key where words should stand: lower-case words joined by a dot or an underscore, with no space
// ("chỗ bám bao cơ thẳng bụng vào cartilage.costal 5", "show_all"). 2026-12-22: a builder named 22 landmarks
// after the id of a part it had no name for, they went live, and nothing here looked for it. The page's own
// placeholders ({name}, ${ ... }) are not text; a few abbreviations are written with a dot.
const ID_DOT = /(?<![\p{L}\p{N}_.])[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*(?![\p{L}\p{N}])/gu;
const ID_UNDERSCORE = /(?<![\p{L}\p{N}_])[a-z][a-z0-9]*_[a-z0-9_]*[a-z0-9]/gu;
const NOT_ID = new Set( [ 'e.g', 'i.e', 'v.v', 'a.m', 'p.m' ] );
function rawIds( s ) {
  const t = s.replace( /\$\{[^}]*\}|\{[a-z_0-9]+\}/g, ' ' );
  return [ ...new Set( [ ...t.matchAll( ID_DOT ), ...t.matchAll( ID_UNDERSCORE ) ].map( ( m ) => m[ 0 ] ).filter( ( x ) => ! NOT_ID.has( x ) ) ) ];
}

// The dash between two names stands between spaces in Vietnamese: "khớp cùng – cụt", as the textbook (VTT) writes it.
// Until 2026-12-22 14 names had none ("khớp cùng–cụt"), beside about 250 that did. A run of numbers has the dash
// without spaces and no hyphen, in both languages: "II–IV", "C2–C3", "toes 2–4". tools/caps/fix.py corrects both.
const NUMBER = /^([CTLS]?\d+|[IVX]+)$/;
function dashes( s, vi ) {
  const bad = [];
  if ( vi ) for ( const m of s.matchAll( /(?<=([\p{L}\p{N}]+))–(?=([\p{L}\p{N}]+))/gu ) ) if ( ! ( NUMBER.test( m[ 1 ] ) && NUMBER.test( m[ 2 ] ) ) ) bad.push( 'the dash between two names has a space on each side: "' + m[ 1 ] + ' – ' + m[ 2 ] + '"' );
  for ( const m of s.matchAll( /(?<![\p{L}\p{N}_-])([CTLS]?\d+|[IVX]+)-([CTLS]?\d+|[IVX]+)(?![\p{L}\p{N}_-])/gu ) ) bad.push( 'a run of numbers has a dash, not a hyphen: "' + m[ 1 ] + '–' + m[ 2 ] + '"' );
  return bad;
}

// A vertebra's code is written with a capital in both languages: "the C3 vertebra", "đốt sống T4". 2026-12-22: a
// builder wrote the first letter of every bone's name small, 232 English landmark names said "c3 vertebra", and
// nothing here looked for it.
const VERTEBRA = /(?<![\p{L}\p{N}_.])[ctls]\d{1,2}(?![\p{L}\p{N}_])/gu;

function judge( rule, s, extra ) {
  const out = dashes( s, extra?.lang !== 'en' );
  // (a text of the code that is one word with no space is a key of its own, not something shown: 'origin_app')
  const ids = rule === 'ui' && ! /\s/.test( s.trim() ) ? [] : rawIds( s );
  if ( ids.length ) out.push( 'an id or a key where words should stand: ' + ids.join( ', ' ) + ' (give the part its real name; a builder must stop when it has none)' );
  const codes = rule === 'ui' && ! /\s/.test( s.trim() ) ? [] : [ ...new Set( s.match( VERTEBRA ) || [] ) ];
  if ( codes.length ) out.push( 'a vertebra\'s code has a capital letter: ' + codes.map( ( c ) => c.toUpperCase() ).join( ', ' ) );
  const up = startsUpper( s );
  const fw = firstWord( s );
  const starts = s.trimStart();
  const blankStart = /^_{2,}/.test( starts ) || /^[\d+\-–(«“"'‘[{]/.test( starts );
  switch ( rule ) {
    case 'name':
      if ( up && ! okCap( fw ) ) out.push( 'a name starts with a capital: store it lower case (the page capitalises it)' );
      break;
    case 'label':
      if ( up === false && ! blankStart ) out.push( 'a title or label must start with a capital' );
      break;
    case 'sentence':
      if ( up === false && ! blankStart ) out.push( 'a sentence must start with a capital' );
      break;
    case 'why':
      if ( up === false && ! /^(là|is|are|was|has|have)(?=\s)/u.test( starts ) ) out.push( 'a sentence must start with a capital' );
      break;
    case 'title': case 'option': case 'fragment': case 'mnemonic': case 'ui': break;
  }
  // "Chỗ bám: dây chằng ...": after a short label and a colon the text goes on lower case (as "Nguyên ủy: mạc ...")
  if ( rule === 'sentence' || rule === 'why' ) {
    const m = s.match( /^([^:.!?\n]{2,40}):[ \u00a0]+([\p{L}][\p{L}\p{M}'’]*)/u );
    if ( m && m[ 1 ].trim().split( /\s+/ ).length <= 5 && m[ 2 ][ 0 ] !== m[ 2 ][ 0 ].toLowerCase() && ! okCap( m[ 2 ] ) ) out.push( 'after "' + m[ 1 ] + ':" the text goes on lower case' );
  }
  if ( rule === 'sentence' || rule === 'why' || rule === 'ui' ) for ( const w of sentenceStarts( s ) ) out.push( 'a sentence after . ! ? starts lower case: "' + w + '"' );
  if ( rule !== 'mnemonic' && rule !== 'ui' ) {
    const words = midCaps( s );
    if ( ( rule === 'name' || rule === 'fragment' ) && up && ! okCap( fw ) ) words.unshift();
    if ( words.length ) out.push( 'capital inside: ' + [ ...new Set( words ) ].join( ', ' ) + ' (only proper names keep a capital; add a real proper name to tools/caps/proper_words.json)' );
  } else if ( rule === 'ui' ) {
    // UI text names other buttons ("Tap Share", "chọn Đầy đủ"): capitals inside are allowed there, but
    // English Title Case of the whole label is not (two or more capitalised ordinary words in a row)
    const ws = s.replace( /\{[a-z_]+\}/g, '' ).match( WORD ) || [];
    // only a short label can be Title Case; a longer hint names buttons ("Choose Add to Home Screen")
    if ( ws.length > 6 || /[:>]/.test( s ) ) return out;
    let run = 0;
    for ( let i = 1; i < ws.length; i ++ ) { run = ( ws[ i ][ 0 ] !== ws[ i ][ 0 ].toLowerCase() && ! okCap( ws[ i ] ) ) ? run + 1 : 0; if ( run >= 2 && extra?.lang === 'en' && ! extra.buttons ) { out.push( 'Title Case: write it in sentence case' ); break; } }
    const up2 = startsUpper( s );
    if ( up2 === false && extra?.standalone ) out.push( 'a label must start with a capital' );
  }
  return out;
}

function* strings( o, p ) {
  if ( Array.isArray( o ) ) { for ( const v of o ) yield* strings( v, p.concat( '[]' ) ); return; }
  if ( o && typeof o === 'object' ) { for ( const [ k, v ] of Object.entries( o ) ) yield* strings( v, p.concat( k ), o ); return; }
  if ( typeof o === 'string' ) yield { s: o, p };
}

const findings = [];
const unknown = new Map();
function scanFile( file ) {
  const data = JSON.parse( fs.readFileSync( file, 'utf8' ) );
  const base = path.basename( file );
  const rel = path.relative( ROOT, file );
  const walk = ( o, p, parent ) => {
    if ( Array.isArray( o ) ) { o.forEach( ( v ) => walk( v, p.concat( '[]' ), parent ) ); return; }
    if ( o && typeof o === 'object' ) { for ( const [ k, v ] of Object.entries( o ) ) walk( v, p.concat( k ), o ); return; }
    if ( typeof o !== 'string' || ! o.trim() ) return;
    const q = p.filter( ( x ) => x !== '[]' ).map( fold );
    const li = q.slice( -2 ).some( ( x ) => LANGS.has( x ) ) ? q.map( ( x, i ) => LANGS.has( x ) ? i : -1 ).filter( ( i ) => i >= 0 ).pop() : -1;
    if ( li < 0 ) return;
    const lang = q[ li ] === 'en' ? 'en' : 'vi';
    const ctx = base + ':' + q.slice( Math.max( 0, li - 2 ), li ).join( '/' );
    let rule = RULES.find( ( [ re ] ) => re.test( ctx ) )?.[ 1 ];
    // a group card's name is its title
    if ( rule === 'name' && base === 'cards.json' && card( p, data )?.type === 'group' ) rule = 'label';
    if ( ! rule ) { unknown.set( ctx, ( unknown.get( ctx ) || 0 ) + 1 ); return; }
    for ( const why of judge( rule, o, { lang } ) ) findings.push( { file: rel, at: p.join( '/' ).replace( /\/\[\]/g, '[]' ), lang, rule, text: o.slice( 0, 160 ), why } );
  };
  walk( data, [] );
}
function card( p, data ) { const i = p.indexOf( 'cards' ); if ( i < 0 ) return null; let o = data; for ( const k of p.slice( 0, i + 1 ) ) o = o?.[ k ]; return null; }

// cards: the index of the card is lost by the '[]' path; walk them with their type instead
function scanCards( file ) {
  const data = JSON.parse( fs.readFileSync( file, 'utf8' ) );
  const rel = path.relative( ROOT, file );
  for ( const c of data.cards || [] ) {
    // a group card's name is a title (Sọ não, Khớp gối): either case is fine, the page capitalises it
    const nameRule = c.type === 'group' ? 'title' : 'name';
    for ( const l of [ 'vi', 'en' ] ) if ( c.names?.[ l ] ) for ( const why of judge( nameRule, c.names[ l ], { lang: l } ) ) findings.push( { file: rel, at: c.id + '/names/' + l, lang: l, rule: nameRule, text: c.names[ l ], why } );
    for ( const a of c.names?.vi_alt || [] ) for ( const why of judge( 'name', a, { lang: 'vi' } ) ) findings.push( { file: rel, at: c.id + '/names/vi_alt', lang: 'vi', rule: 'name', text: a, why } );
    const rest = { ...c, names: undefined };
    const sub = { cards: [ rest ] };
    const tmp = path.join( ROOT, '.caps-tmp-' + process.pid + '.json' );
    fs.writeFileSync( tmp, JSON.stringify( sub ) );
    try { scanFileAs( tmp, 'cards.json', rel, c.id ); } finally { fs.unlinkSync( tmp ); }
  }
}
function scanFileAs( tmp, base, rel, id ) {
  const data = JSON.parse( fs.readFileSync( tmp, 'utf8' ) );
  const walk = ( o, p ) => {
    if ( Array.isArray( o ) ) { o.forEach( ( v ) => walk( v, p.concat( '[]' ) ) ); return; }
    if ( o && typeof o === 'object' ) { for ( const [ k, v ] of Object.entries( o ) ) walk( v, p.concat( k ) ); return; }
    if ( typeof o !== 'string' || ! o.trim() ) return;
    const q = p.filter( ( x ) => x !== '[]' ).map( fold );
    const idx = q.map( ( x, i ) => LANGS.has( x ) ? i : -1 ).filter( ( i ) => i >= 0 && i >= q.length - 2 ).pop();
    if ( idx === undefined ) return;
    const lang = q[ idx ] === 'en' ? 'en' : 'vi';
    const ctx = base + ':' + q.slice( Math.max( 0, idx - 2 ), idx ).join( '/' );
    const rule = RULES.find( ( [ re ] ) => re.test( ctx ) )?.[ 1 ];
    if ( ! rule ) { unknown.set( ctx, ( unknown.get( ctx ) || 0 ) + 1 ); return; }
    for ( const why of judge( rule, o, { lang } ) ) findings.push( { file: rel, at: id + '/' + p.slice( 2 ).join( '/' ).replace( /\/\[\]/g, '[]' ), lang, rule, text: o.slice( 0, 160 ), why } );
  };
  walk( data, [] );
}

const files = [];
const list = ( d ) => { for ( const e of fs.readdirSync( d, { withFileTypes: true } ) ) { const f = path.join( d, e.name ); if ( e.isDirectory() ) list( f ); else if ( e.name.endsWith( '.json' ) ) files.push( f ); } };
list( path.join( ROOT, 'content' ) );
for ( const e of fs.readdirSync( path.join( ROOT, 'models' ), { withFileTypes: true } ) ) {
  const f = e.isDirectory() ? path.join( ROOT, 'models', e.name, 'manifest.json' ) : e.name === 'manifest.json' ? path.join( ROOT, 'models', e.name ) : null;
  if ( f && fs.existsSync( f ) ) files.push( f );
}
for ( const f of files ) {
  // (relations_across.json: copies of what the packs say, which are read here: tools/relations/across.mjs)
  if ( /_spread\.json$|sources\.json$|renames\.json$|latin_names\.json$|relations_across\.json$/.test( f ) ) continue;
  if ( path.basename( f ) === 'cards.json' ) scanCards( f ); else scanFile( f );
}

// UI text in the code: every { vi: '…', en: '…' } pair of js/*.js (button names inside a hint are fine)
const PAIR = /["']?\b(en|vi)["']?\s*:\s*(['"`])((?:\\.|(?!\2).)*)\2/g;
for ( const f of fs.readdirSync( path.join( ROOT, 'js' ) ) ) {
  if ( ! f.endsWith( '.js' ) || /cases|selftest|devicetest|speedtest/.test( f ) ) continue;
  const src = fs.readFileSync( path.join( ROOT, 'js', f ), 'utf8' );
  for ( const m of src.matchAll( PAIR ) ) {
    const line = src.slice( 0, m.index ).split( '\n' ).length;
    for ( const why of judge( 'ui', m[ 3 ], { lang: m[ 1 ] } ) ) findings.push( { file: 'js/' + f, at: 'line ' + line, lang: m[ 1 ], rule: 'ui', text: m[ 3 ].slice( 0, 160 ), why } );
  }
}
for ( const [ ctx, n ] of unknown ) findings.push( { file: ctx.split( ':' )[ 0 ], at: ctx, lang: '-', rule: '?', text: n + ' strings', why: 'a kind of text field with no capitalization rule: add it to RULES in tools/caps/check.mjs' } );

if ( process.argv.includes( '--json' ) ) console.log( JSON.stringify( findings, null, 1 ) );
else {
  for ( const x of findings.slice( 0, 400 ) ) console.log( `${ x.file } ${ x.at } [${ x.lang } ${ x.rule }] ${ x.why }\n    ${ JSON.stringify( x.text ) }` );
  console.log( findings.length ? `CAPS CHECK: FAIL (${ findings.length })` : 'CAPS CHECK: PASS' );
}
process.exit( findings.length ? 1 : 0 );
