// The part search check (person, 2026-12-22: "I want to be able to search for acl without having to type
// everything out"). It asks the search's own matching (js/search_match.js) and its list of everything that can
// be opened (js/find_index.js) about the content files, with no page. Fails when:
//   - content/search_abbr.json is not in order: a short form twice, one with fewer than two sources from two
//     different sites, a source with no address or no words, or a short form that finds nothing to open
//   - a text that must find a part does not find it first ("acl", "dcct", "pcl", "tmj", "cn vii" ...), or a
//     part that must stay out comes up ("pcl" is not every plantar c… ligament, "asis" not every Latin "basis")
//   - a part of a layer that is off is not offered as near, or a part the view holds is offered again
//   - a short form typed on the English page also brings up parts by the first letters of their Vietnamese names
//   - a name typed as before is not found any more: every name's own words, the start and the inside of each
//     word still fit surely (the old search looked for the letters anywhere in a name)
//     node tools/search/check.mjs        exit 0 pass / 1 fail; last line "PART SEARCH: PASS|FAIL"
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { fold, plain, wordsOf, shortForms, plan, score, weakest, FIT } from '../../js/search_match.js';
import { FindIndex } from '../../js/find_index.js';

const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
const read = ( p ) => JSON.parse( fs.readFileSync( path.join( ROOT, p ), 'utf8' ) );
const html = fs.readFileSync( path.join( ROOT, 'index.html' ), 'utf8' );
const reg = JSON.parse( html.match( /var REG = (\{.*?\}); \/\/ registry/ )[ 1 ] );
const problems = [];
const bad = ( s ) => problems.push( s );

// ---- the short forms file
const abbr = read( 'content/search_abbr.json' );
const rows = Array.isArray( abbr.short ) ? abbr.short : [];
if ( abbr.v !== 1 ) bad( 'content/search_abbr.json: "v" is not 1' );
if ( ! rows.length ) bad( 'content/search_abbr.json: no short forms' );
const seenShort = new Map();
for ( const [ i, row ] of rows.entries() ) {
  const at = 'content/search_abbr.json short[' + i + '] ' + JSON.stringify( row?.a );
  if ( typeof row?.a !== 'string' || ! /^[A-Z0-9]+( [A-Z0-9]+)?$/.test( row.a ) ) { bad( at + ': "a" must be capital letters or digits, one or two words' ); continue; }
  if ( seenShort.has( row.a ) ) bad( at + ': given twice (also short[' + seenShort.get( row.a ) + '])' );
  seenShort.set( row.a, i );
  if ( ! Array.isArray( row.for ) || ! row.for.length || row.for.some( ( l ) => typeof l !== 'string' || ! plain( l ) ) ) bad( at + ': "for" must list what it stands for' );
  const src = Array.isArray( row.sources ) ? row.sources : [];
  for ( const s of src ) {
    if ( ! /^https:\/\/[^\s/]+\/\S*$/.test( s?.url || '' ) ) bad( at + ': a source without an https address' );
    if ( typeof s?.says !== 'string' || s.says.trim().length < 3 ) bad( at + ': a source without the words it uses ("says")' );
  }
  // two sources that agree: two different sites (the last two labels of the host)
  const site = ( u ) => { try { return new URL( u ).hostname.split( '.' ).slice( -2 ).join( '.' ); } catch { return ''; } };
  const sites = new Set( src.map( ( s ) => site( s?.url ) ).filter( Boolean ) );
  if ( sites.size < 2 ) bad( at + ': needs two sources from two different sites (has ' + sites.size + ')' );
}

// ---- everything the search can open, read as the page reads it
const tableOf = ( file ) => new Map( Object.entries( read( file ).names || {} ) );
const files = { index: () => read( 'content/index.json' ), book: () => read( 'content/textbook_regions.json' ),
  alt: () => tableOf( 'content/alt_names.json' ), latin: () => tableOf( 'content/latin_names.json' ), short: () => shortForms( abbr ) };
const index = new FindIndex( { registry: reg, read: ( what ) => files[ what ]() } );
await index.load();
const byId = new Map( index.entries.map( ( e ) => [ e.id, e ] ) );
if ( index.entries.length < 1000 ) bad( 'only ' + index.entries.length + ' things to open (content/index.json or content/textbook_regions.json not read?)' );
const nowhere = { packs: new Set(), regions: [] };   // a view that holds nothing: every hit is "far"
const all = ( text, sureOnly = false ) => index.find( text, nowhere, { limit: 1e6, sureOnly } );

// every short form finds something, by its long form
for ( const row of rows ) {
  if ( typeof row?.a !== 'string' ) continue;
  const r = all( row.a, true );
  if ( ! r.far.some( ( h ) => weakest( h.score ) >= FIT.SHORT ) ) bad( 'short form ' + row.a + ': no name the search can open holds ' + JSON.stringify( row.for ) + ' (word it as the app\'s English names do)' );
}

// ---- texts that must find their part
// first: the first hit; has: among the hits; not: not among them; max: no more hits than this; sure: false =
// found by a guess only; none: nothing found
const GOLD = [
  [ 'acl', { first: 'lig.anterior_cruciate', max: 3 } ],            // the person's example
  [ 'ACL', { first: 'lig.anterior_cruciate', max: 3 } ],
  [ 'dcct', { first: 'lig.anterior_cruciate' } ],                   // first letters of the Vietnamese name
  [ 'pcl', { first: 'lig.posterior_cruciate', not: [ 'lig.plantar_calcaneonavicular', 'lig.palmar_carpometacarpal' ] } ],
  [ 'dccs', { first: 'lig.posterior_cruciate' } ],
  [ 'mcl', { first: 'lig.tibial_collateral', has: [ 'femur.greater_trochanter' ], not: [ 'lig.median_cricothyroid' ] } ],   // and mấu chuyển lớn
  [ 'lcl', { first: 'lig.fibular_collateral', not: [ 'lig.lateral_costotransverse' ] } ],
  [ 'atfl', { first: 'lig.anterior_talofibular' } ],
  [ 'tmj', { first: 'joint.temporomandibular' } ],
  [ 'scm', { first: 'muscle.sternocleidomastoid' } ],
  [ 'mcp', { first: 'joint.metacarpophalangeal' } ],
  [ 'cn vii', { first: 'nerve.facial' } ],
  [ 'v3', { first: 'nerve.mandibular' } ],
  [ 'asis', { first: 'hip_bone.anterior_superior_iliac_spine', max: 3 } ],   // not every Latin "basis …"
  [ 'xhd', { first: 'mandible' } ],                                 // xương hàm dưới
  [ 'cruciate ant', { first: 'lig.anterior_cruciate' } ],           // the start of words, in any order
  [ 'day chang cheo truoc', { first: 'lig.anterior_cruciate' } ],   // no tone marks
  [ 'Dây chằng chéo trước', { first: 'lig.anterior_cruciate' } ],
  [ 'ligamentum cruciatum anterius', { first: 'lig.anterior_cruciate' } ],   // the Latin name
  [ 'tk giua', { sure: false, has: [ 'nerve.median' ] } ],          // a guess: "tk" as the start of first letters
  [ 'zzzz', { none: true } ],
];
for ( const [ text, want ] of GOLD ) {
  const ids = [ want.first, ...( want.has || [] ), ...( want.not || [] ) ].filter( Boolean );
  const gone = ids.filter( ( id ) => ! byId.has( id ) );
  if ( gone.length ) { bad( '"' + text + '": the check names ' + gone.join( ', ' ) + ', which the search cannot open (renamed? update tools/search/check.mjs)' ); continue; }
  const r = all( text ), got = r.far.map( ( h ) => h.id );
  const say = () => ' (got ' + ( got.slice( 0, 6 ).join( ', ' ) || 'nothing' ) + ( got.length > 6 ? ', … ' + got.length + ' in all' : '' ) + ')';
  if ( want.none ) { if ( got.length ) bad( '"' + text + '": should find nothing' + say() ); continue; }
  if ( want.first && got[ 0 ] !== want.first ) bad( '"' + text + '": ' + want.first + ' should come first' + say() );
  for ( const id of want.has || [] ) if ( ! got.includes( id ) ) bad( '"' + text + '": ' + id + ' should be found' + say() );
  for ( const id of want.not || [] ) if ( got.includes( id ) ) bad( '"' + text + '": ' + id + ' should not be found' + say() );
  if ( want.max && got.length > want.max ) bad( '"' + text + '": more than ' + want.max + ' hits' + say() );
  if ( ( want.sure ?? true ) !== r.sure ) bad( '"' + text + '": should be found ' + ( want.sure === false ? 'by a guess only' : 'surely, not by a guess' ) + say() );
}

// ---- where a hit is offered: near (a layer of the view's region that is off), far (another region), or not
// at all (the view holds it)
{
  const acl = 'lig.anterior_cruciate';
  const bones = index.find( 'acl', { packs: new Set( [ 'lower_limb' ] ), regions: [ 'lower_limb' ] } );
  const hit = bones.near.find( ( h ) => h.id === acl );
  if ( ! hit ) bad( 'leg bones only, "acl": the ligament should be offered under "in other layers"' );
  else if ( hit.layer !== 'ligament' || hit.region !== 'lower_limb' || hit.pack === 'lower_limb' ) bad( 'leg bones only, "acl": offered with region ' + hit.region + ', layer ' + hit.layer + ', pack ' + hit.pack );
  if ( bones.far.some( ( h ) => h.id === acl ) ) bad( 'leg bones only, "acl": also listed under "in other regions"' );
  const skull = index.find( 'acl', { packs: new Set( [ 'skull' ] ), regions: [ 'skull' ] } );
  if ( skull.far[ 0 ]?.id !== acl || skull.near.length ) bad( 'skull, "acl": the ligament should be the first hit under "in other regions" and nothing under "in other layers"' );
  const held = index.find( 'acl', { packs: new Set( [ 'lower_limb', byId.get( acl )?.pack ] ), regions: [ 'lower_limb' ] } );
  if ( [ ...held.near, ...held.far ].some( ( h ) => h.id === acl ) ) bad( 'leg with ligaments, "acl": offered again although the view holds it' );
  const many = index.find( 'a', nowhere );
  if ( many.far.length > 8 ) bad( 'a list is longer than 8 hits (' + many.far.length + ')' );
  // a short form on the English page: not the first letters of a Vietnamese name as well (its row would show
  // "greater trochanter" for "mcl"); words typed in Vietnamese still find the part there
  const en = ( text ) => index.find( text, nowhere, { limit: 1e6, vi: false } ).far.map( ( h ) => h.id );
  if ( en( 'mcl' ).join() !== 'lig.tibial_collateral' ) bad( 'English page, "mcl": only the tibial collateral ligament should be found (got ' + en( 'mcl' ).join( ', ' ) + ')' );
  if ( en( 'dcct' )[ 0 ] !== acl || en( 'day chang cheo truoc' )[ 0 ] !== acl ) bad( 'English page: "dcct" and "day chang cheo truoc" should still find the ligament' );
}

// ---- nothing that was found before is lost: the old search wanted every typed word somewhere in a name
// (letters anywhere), so each name, the first half of each of its words and each word without its first letter
// must still fit the thing surely
{
  const short = shortForms( abbr );
  let asked = 0;
  const lost = [];
  for ( const e of index.entries ) {
    for ( const name of [ e.vi, e.en ] ) {
      const words = wordsOf( name );
      if ( ! words.length ) continue;
      const tries = [ words.join( ' ' ) ];
      for ( const w of words ) { if ( w.length >= 4 ) tries.push( w.slice( 0, Math.ceil( w.length / 2 ) ), w.slice( 1 ) ); }
      for ( const text of tries ) {
        asked ++;
        if ( ! score( plan( text, short ), e.rec, true ) && lost.length < 12 ) lost.push( e.id + ' by "' + text + '"' );
      }
    }
  }
  if ( lost.length ) bad( 'found before, not now: ' + lost.join( '; ' ) );
  if ( asked < 5000 ) bad( 'only ' + asked + ' names tried' );
  // tone marks and case never matter
  if ( fold( 'Đốt SỐNG cổ' ) !== 'dot song co' || plain( 'facet (zygapophyseal) joint' ) !== 'facet zygapophyseal joint' ) bad( 'fold() or plain() changed' );
}

for ( const p of problems ) console.log( 'x ' + p );
console.log( `${ rows.length } short forms, ${ index.entries.length } things to open, ${ GOLD.length } texts tried` );
console.log( 'PART SEARCH: ' + ( problems.length ? 'FAIL' : 'PASS' ) );
process.exit( problems.length ? 1 : 0 );
