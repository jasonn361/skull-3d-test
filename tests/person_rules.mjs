// The rules the person has set, asked of every text, question and colour the app shows (2026-12-28: "i set rules in place
// and your constantly bypassing it"). No browser, a few seconds. The rules by number: tests/rules/README.md.
//   1  English texts never speak of Vietnamese or of a Vietnamese book, and rest on two English sources
//   2  a Vietnamese memory tip never quotes or explains an English phrase
//   3  a text holds the words of its own language only
//   5  a shown fact has two sources that do not come from the same publisher; no shown text says that sources differ
//   6  a tooth is never called a bone
//  10  every landmark that has a card stands on the model
//  11  a Play shows one movement
//  12  cartilage is green, and the blue edge of a picked part stands out on the colour of every kind of part
//  13  no view turns its other parts gray when one is picked
//  21  a landmark is not asked as a written answer, only a whole part or a main part (js/main_parts.js)
// What was already wrong on the day a rule got its check is listed in tests/rules/known.json. A case that is not on the
// list fails. A case on the list that is right by now fails too, until the list is made shorter:
//   node tests/person_rules.mjs [site folder] [--trim]     --trim takes out what is right by now; nothing ever adds to the list
// ( --cases FILE: every case with its text). What needs the screen (13, 15) is the iPad check "rules".
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname( fileURLToPath( import.meta.url ) ), args = process.argv.slice( 2 );
const root = path.resolve( args.find( ( a, i ) => ! a.startsWith( '--' ) && args[ i - 1 ] !== '--cases' ) || path.join( HERE, '..' ) );
const LIST = path.join( HERE, 'rules', 'known.json' );
const json = ( f ) => JSON.parse( fs.readFileSync( path.join( root, f ), 'utf8' ) );
const js = ( f ) => import( pathToFileURL( path.join( root, 'js', f ) ) );

// the app's own code says what is shown: it needs a page to stand on
globalThis.document ??= { documentElement: { lang: 'vi' }, addEventListener() {}, querySelector: () => null, querySelectorAll: () => [], getElementById: () => null, createElement: () => ( { append() {}, classList: { add() {} } } ) };
globalThis.window ??= globalThis;
globalThis.localStorage ??= { getItem: () => null, setItem() {} };
globalThis.location ??= { search: '', href: 'http://x/' };
globalThis.addEventListener ??= () => {};

const found = [], case_ = ( rule, key, text ) => { if ( ! found.some( ( c ) => c.rule === rule && c.key === key ) ) found.push( { rule, key, text } ); };

// ---- every text that is shown: { lang, key, kind, text, facts }
const { SectionContent } = await js( 'content.js' );
const sources = json( 'content/sources.json' ), source = new Map( sources.sources.map( ( s ) => [ s.id, s ] ) );
const texts = [], facts = new Map(), landmarks = new Set(), written = [];
const say = ( lang, kind, key, text, ids, name = false ) => { if ( typeof text === 'string' && text.trim() ) texts.push( { lang, kind, key, text, facts: ids || [], name } ); };
for ( const pack of json( 'content/packs.json' ).packs ) {
  const dir = pack.url.replace( 'pack.json', '' ), read = ( f ) => ( fs.existsSync( path.join( root, dir + f ) ) ? json( dir + f ) : null );
  const c = new SectionContent( read( 'cards.json' ), read( 'facts.json' ), read( 'tips.json' ), sources );
  for ( const card of c.cards.values() ) if ( card.type === 'landmark' ) landmarks.add( card.id );
  for ( const lang of [ 'vi', 'en' ] ) {
    for ( const card of c.cards.values() ) {
      for ( const s of c.sentences( card, 'all', lang ) ) say( lang, 'card', card.id, s[ lang ], s.facts_in_text );
      for ( const f of c.factLines( card, 'all', lang ) ) say( lang, 'fact', f.id, f.text?.[ lang ], [ f.id ] );
    }
    for ( const id of Object.keys( c.tips ) ) for ( const tip of c.tipLines( { id }, true, lang ).tips )
      say( lang, 'tip', tip.id, [ tip.text, tip.why, tip.caveat ].map( ( x ) => x?.[ lang ] ).filter( Boolean ).join( ' ' ), [], tip.kind === 'name' );
  }
  for ( const r of read( 'relations.json' )?.relations || [] ) if ( r.detail && r.status !== 'disputed' && c.facts.get( r.fact )?.status !== 'disputed' )
    for ( const lang of [ 'vi', 'en' ] ) if ( ! r.langs || r.langs.includes( lang ) ) say( lang, 'relation', r.id, r.detail[ lang ] );
  for ( const q of read( 'questions.json' )?.questions || [] ) {
    if ( q.kind === 'fill' && c.cards.get( q.item )?.type === 'landmark' ) written.push( q );
    if ( ( q.facts || [] ).some( ( f ) => [ 'disputed', 'sources_differ' ].includes( c.facts.get( f )?.status ) ) ) continue;
    const walk = ( o ) => { for ( const [ k, v ] of Object.entries( o || {} ) ) if ( ( k === 'vi' || k === 'en' ) && typeof v === 'string' ) { if ( ! q.langs || q.langs.includes( k ) ) say( k, 'question', q.id, v ); } else if ( v && typeof v === 'object' ) walk( v ); };
    walk( q );
  }
  for ( const f of c.facts.values() ) facts.set( f.id, f );
}
for ( const r of json( 'content/relations_across.json' ).relations || [] ) for ( const lang of [ 'vi', 'en' ] ) say( lang, 'relation', r.id, r.detail?.[ lang ] );
const I = await js( 'i18n.js' );
I.initText( {}, true );   // (then what single models add)
for ( const d of fs.readdirSync( path.join( root, 'models' ) ) ) { const f = 'models/' + d + '/manifest.json'; if ( fs.existsSync( path.join( root, f ) ) ) for ( const [ k, e ] of Object.entries( json( f ).ui_text || {} ) ) I.addSectionText( k, e ); }
const FINE = new Set( [ 'lang_vi', 'origin_vi_students', 'guide_title' ] );   // (the language's own button, where a tip comes from, and the app's name)
for ( const k of I.textKeys() ) if ( ! FINE.has( k ) ) for ( const lang of [ 'vi', 'en' ] ) say( lang, 'button', k, I.textIn( k, lang ) );

// ---- 1, 3: each language for itself
const VI_LETTER = /[ăâđêôơưĂÂĐÊÔƠƯạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]/;
const EN_WORD = /(?<![\p{L}“"'-])(the|of|and|with|is|are|between|from|which|that|for|this|by|add|home|screen|skip|bone|muscle|nerve|ligament|artery|vein|called)(?![\p{L}-])/iu;
const EN_FACT = new Set();
for ( const t of texts ) {
  if ( t.lang === 'en' && /vietnam/i.test( t.text ) ) case_( 1, t.kind + ' ' + t.key, t.text );
  if ( t.lang === 'en' && VI_LETTER.test( t.text ) ) case_( 3, 'en ' + t.kind + ' ' + t.key, t.text );
  if ( t.lang === 'vi' && EN_WORD.test( t.text.replace( /\{\w+\}/g, '' ) ) ) case_( 3, 'vi ' + t.kind + ' ' + t.key, t.text );
  if ( t.lang === 'en' ) for ( const f of t.facts ) EN_FACT.add( f );
}
// ---- 2: a tip in Vietnamese is made of Vietnamese: no quoted words without a Vietnamese one among them, no talk of English
const LATIN_TIP = /Latin|Hy Lạp/i;
for ( const t of texts ) if ( t.lang === 'vi' && ( t.kind === 'tip' || t.kind === 'relation' ) ) {
  const quoted = [ ...t.text.matchAll( /“([^”]+)”/g ) ].map( ( m ) => m[ 1 ] ).filter( ( q ) => ! VI_LETTER.test( q ) && ! /[àáãèéìíòóùúý]/i.test( q ) );
  // (a tip on where a name comes from may name the foreign word and explain it: the person's own example of a good one,
  // 2026-12-29, is the clavicle's, the little key that turns in its lock)
  if ( t.name ) continue;
  if ( /tiếng Anh|tên Anh|Anh ngữ|English/i.test( t.text ) || ( quoted.some( ( q ) => /[a-z]{2}.* .*[a-z]{2}/i.test( q ) || /^[A-Z]{3,}$/.test( q ) ) && ! LATIN_TIP.test( t.text ) ) ) case_( 2, t.kind + ' ' + t.key, t.text );
}
// ---- 1, 5: what a shown fact rests on
const house = ( s ) => ( s.publisher || s.id ).toLowerCase().replace( /^wikipedia.*/, 'wikipedia' );
const shown = new Set( texts.flatMap( ( t ) => t.facts ) );
for ( const id of shown ) {
  const from = ( facts.get( id )?.sources || [] ).map( ( s ) => source.get( s.ref ) || { id: s.ref } );
  if ( new Set( from.map( house ) ).size < 2 ) case_( 5, 'fact ' + id, facts.get( id )?.text?.en || '' );
  const en = new Set( from.filter( ( s ) => ( s.lang || 'en' ) === 'en' ).map( house ) ).size;
  if ( EN_FACT.has( id ) && en < 2 ) case_( 1, ( en ? 'one English source ' : 'no English source ' ) + id, facts.get( id )?.text?.en || '' );
}
for ( const t of texts ) if ( /sources (differ|disagree)|textbooks (differ|disagree)|các sách ghi khác nhau|các nguồn (không thống nhất|khác nhau)/i.test( t.text ) ) case_( 5, t.kind + ' ' + t.key, t.text );
// ---- 6
for ( const t of texts ) if ( /\b(tooth|teeth|molars?|incisors?|canines?) (is|are) (an? )?(\w+ )?bones?\b|\btooth bone|răng là (một )?xương|xương răng(?! (hàm|giả))/i.test( t.text ) && ! /cementum|xê măng|cement/i.test( t.text ) ) case_( 6, t.kind + ' ' + t.key, t.text );
// ---- 10
const onModel = new Set();
for ( const d of fs.readdirSync( path.join( root, 'models' ) ) ) {
  const f = 'models/' + d + '/landmarks.json';
  if ( fs.existsSync( path.join( root, f ) ) ) for ( const m of json( f ).landmarks || [] ) { onModel.add( m.card ); onModel.add( m.id.split( '@' )[ 0 ] ); }
}
if ( fs.existsSync( path.join( root, 'models/landmarks.json' ) ) ) for ( const m of json( 'models/landmarks.json' ).landmarks || [] ) { onModel.add( m.card ); onModel.add( m.id.split( '@' )[ 0 ] ); }
for ( const id of landmarks ) if ( ! onModel.has( id ) ) case_( 10, 'landmark ' + id, 'has a card and no place on the model' );
// ---- 11: one movement in a Play. What a joint does is the end of a motion's id ("ankle_plantarflexion"); two different
// ones in one Play are a second movement, unless the two are one act by the textbook (known.json, "fine")
const MOVES = /(?:^|_)(lateral_flexion|plantarflexion|dorsiflexion|flexion|extension|abduction|adduction|medial_rotation|lateral_rotation|rotation|elevation|depression|protraction|retraction|inversion|eversion|supination|pronation)(?=_|$)/;
for ( const d of fs.readdirSync( path.join( root, 'content' ) ) ) {
  const f = 'content/' + d + '/motions.json';
  if ( ! fs.existsSync( path.join( root, f ) ) ) continue;
  const m = json( f );
  for ( const [ id, plays ] of Object.entries( m.muscles || {} ) ) {
    const kinds = new Set( plays.map( ( x ) => MOVES.exec( x )?.[ 1 ] ).filter( Boolean ) );
    if ( kinds.size > 1 ) case_( 11, 'play ' + id.replace( /_[rl]$/, '' ), 'more than one movement in its Play: ' + [ ...kinds ].join( ', ' ) );
  }
}
// ---- 12
const { CARTILAGE_COLOUR } = await js( 'tissue.js' );
const lin = ( h ) => [ 1, 3, 5 ].map( ( i ) => parseInt( h.slice( i, i + 2 ), 16 ) / 255 ).map( ( c ) => ( c <= 0.04045 ? c / 12.92 : ( ( c + 0.055 ) / 1.055 ) ** 2.4 ) );
const lab = ( h ) => { const [ r, g, b ] = lin( h ), f = ( x ) => ( x > 0.008856 ? Math.cbrt( x ) : 7.787 * x + 16 / 116 ), x = f( ( 0.4124 * r + 0.3576 * g + 0.1805 * b ) / 0.9505 ), y = f( 0.2126 * r + 0.7152 * g + 0.0722 * b ), z = f( ( 0.0193 * r + 0.1192 * g + 0.9505 * b ) / 1.089 ); return [ 116 * y - 16, 500 * ( x - y ), 200 * ( y - z ) ]; };
const apart = ( a, b ) => { const p = lab( a ), q = lab( b ); return Math.hypot( p[ 0 ] - q[ 0 ], p[ 1 ] - q[ 1 ], p[ 2 ] - q[ 2 ] ); };
const BLUE = /SEL_COLOR = new THREE\.Color\( '(#[0-9a-f]{6})'/i.exec( fs.readFileSync( path.join( root, 'js/viewer.js' ), 'utf8' ) )?.[ 1 ];
const [ cr, cg, cb ] = [ 1, 3, 5 ].map( ( i ) => parseInt( CARTILAGE_COLOUR.slice( i, i + 2 ), 16 ) );
if ( ! ( cg > cr && cg > cb ) ) case_( 12, 'cartilage colour', CARTILAGE_COLOUR + ' is not green' );
const EDGE = 25;   // (a vein, 28, was looked at on 2026-12-28 and is seen; the old blue of cartilage, 20, is not)
const colours = new Map( [ [ CARTILAGE_COLOUR.toLowerCase(), 'cartilage' ] ] );
for ( const d of fs.readdirSync( path.join( root, 'models' ) ) ) { const f = 'models/' + d + '/manifest.json'; if ( fs.existsSync( path.join( root, f ) ) ) for ( const p of json( f ).parts || [] ) if ( [ 'vessel', 'nerve' ].includes( p.layer ) && /^#[0-9a-f]{6}$/i.test( p.color || '' ) ) colours.set( p.color.toLowerCase(), p.layer ); }
if ( ! BLUE ) case_( 12, 'highlight colour', 'the blue of a picked part was not found in js/viewer.js' );
else for ( const [ c, what ] of colours ) if ( apart( c, BLUE ) < EDGE ) case_( 12, 'highlight on ' + what + ' ' + c, 'the blue edge ' + BLUE + ' is ' + apart( c, BLUE ).toFixed( 0 ) + ' away from it (at least ' + EDGE + ')' );
// ---- 13
const REG = JSON.parse( /var REG = (\{.*\});/.exec( fs.readFileSync( path.join( root, 'index.html' ), 'utf8' ) )[ 1 ] );
for ( const r of REG.regions ) if ( r.select_focus ) case_( 13, 'view ' + r.id, 'picking a part turns every other part gray (select_focus)' );
// ---- 21
// What may be typed is said by js/main_parts.js and js/questions.js. Their own check builds every question of every view as the
// page does; a line of it is a case here. A site from before those files has only the order of the kinds to be asked.
const WRITTEN = path.join( root, 'tools/written_answers/check.mjs' );
if ( fs.existsSync( path.join( root, 'js/main_parts.js' ) ) ) {
  const run = fs.existsSync( WRITTEN ) ? spawnSync( process.execPath, [ WRITTEN, root ], { encoding: 'utf8', maxBuffer: 1 << 26 } ) : { status: 1, stdout: '', stderr: 'tools/written_answers/check.mjs is missing' };
  const lines = run.stdout.trim().split( '\n' ).filter( Boolean );
  if ( run.status !== 0 || ! /^WRITTEN ANSWERS: PASS/.test( lines.at( -1 ) || '' ) ) {
    const said = lines.filter( ( l ) => ! /^WRITTEN ANSWERS|^\d+ views: /.test( l ) );
    for ( const l of said.length ? said : [ 'the check did not run: ' + ( run.stderr || run.error || '' ).toString().trim().split( '\n' ).at( -1 ) ] ) case_( 21, 'written answers: ' + l, l );
  }
} else {
  const { KIND_ORDER } = await js( 'review.js' );
  if ( KIND_ORDER.landmark.includes( 'fill' ) ) { case_( 21, 'daily review', 'a landmark may be asked as a written answer (KIND_ORDER of js/review.js)' ); for ( const q of written ) case_( 21, 'question ' + q.id, 'a landmark with a written answer' ); }
}

// ---- against the list
const list = fs.existsSync( LIST ) ? JSON.parse( fs.readFileSync( LIST, 'utf8' ) ) : { cases: {} };
if ( args.includes( '--cases' ) ) { fs.writeFileSync( args[ args.indexOf( '--cases' ) + 1 ], JSON.stringify( found, null, 1 ) ); }
for ( const c of [ ...found ] ) if ( ( list.fine?.[ c.rule ] || [] ).includes( c.key ) ) found.splice( found.indexOf( c ), 1 );
const RULES = [ 1, 2, 3, 5, 6, 10, 11, 12, 13, 21 ], keys = ( r ) => new Set( found.filter( ( c ) => c.rule === r ).map( ( c ) => c.key ) );
let fresh = 0, gone = 0;
for ( const r of RULES ) {
  const now = keys( r ), old = new Set( list.cases[ r ] || [] );
  for ( const c of found ) if ( c.rule === r && ! old.has( c.key ) ) { fresh ++; console.log( `rule ${ r }, new: ${ c.key }: ${ c.text.slice( 0, 160 ) }` ); }
  const right = [ ...old ].filter( ( k ) => ! now.has( k ) );
  if ( right.length && args.includes( '--trim' ) ) list.cases[ r ] = [ ...old ].filter( ( k ) => now.has( k ) );
  else if ( right.length ) { gone += right.length; console.log( `rule ${ r }: ${ right.length } on the list are right by now, for example ${ right[ 0 ] }: run node tests/person_rules.mjs --trim` ); }
}
if ( args.includes( '--trim' ) ) fs.writeFileSync( LIST, JSON.stringify( list, null, 1 ) + '\n' );
const some = texts.length > 10000 && facts.size > 3000 && landmarks.size > 2000;
if ( ! some ) console.log( `too little was read: ${ texts.length } texts, ${ facts.size } facts, ${ landmarks.size } landmarks` );
const pass = some && ! fresh && ! gone;
console.log( `PERSON RULES: ${ pass ? 'PASS' : 'FAIL' } (${ texts.length } texts read; still wrong from before: ${ RULES.map( ( r ) => r + ': ' + keys( r ).size ).join( ', ' ) }; new: ${ fresh })` );
process.exit( pass ? 0 : 1 );
