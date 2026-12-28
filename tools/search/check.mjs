// The part search check (person, 2026-12-22: "I want to be able to search for acl without having to type
// everything out"). It asks the search's own matching (js/search_match.js) and its list of everything that can
// be opened (js/find_index.js) about the content files, with no page. Fails when:
//   - content/search_abbr.json is not in order: a short form twice, one with fewer than two sources from two
//     different sites, a source with no address or no words, or a short form that finds nothing to open
//   - a text that must find a part does not find it first ("acl", "dcct", "pcl", "tmj", "cn vii" ...), or a
//     part that must stay out comes up ("pcl" is not every plantar c… ligament, "asis" not every Latin "basis")
//   - a part of a layer that is off is not offered as near, or a part the view holds is offered again
//   - a short form typed on the English page also brings up parts by the first letters of their Vietnamese names
//   - a short form that is also the first letters of a Vietnamese name ("mcl": mấu chuyển lớn) does not find
//     both on the Vietnamese page, or what the short form itself stands for does not come first
//   - a name typed as before is not found any more: every name's own words, the start and the inside of each
//     word still fit surely (the old search looked for the letters anywhere in a name)
//   - a Vietnamese name with a dash ("khớp quay – trụ dưới") is not found when the dash is typed without spaces,
//     as a hyphen, or left out
//   - an English name with a hyphen inside a word ("sacro-iliac joint") is not found when the hyphen is left out
//     ("sacroiliac") or typed as a space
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
  // what the page has loaded but turned off (view.rows, js/tree.js offRows): offered near, in the region of the view
  // that shows it, never a second time in the region its file belongs to, and not cut short; a row with rules of its
  // own is found by them
  const row = ( id, card, rec ) => ( { id, part: id, card, landmark: false, vi: id, en: id, rec, pick: () => {}, pack: 'pelvis', layer: 'bone' } );
  const hip = [ 'hip_bone_r', 'hip_bone_l' ].map( ( id ) => row( id, 'hip_bone', byId.get( 'hip_bone' ).rec ) );
  const turned = index.find( 'xuong chau', { packs: new Set( [ 'pelvis' ] ), regions: [ 'pelvis' ], rows: hip } );
  // (after them what else in the pelvis has those words in its name: the cartilage of the hip bone's joint surface)
  if ( turned.near.slice( 0, 2 ).map( ( h ) => h.id ).join() !== 'hip_bone_r,hip_bone_l' || turned.near.some( ( h, i ) => h.region !== 'pelvis' || !! h.here !== i < 2 ) || [ ...turned.near, ...turned.far ].some( ( h ) => h.id === 'hip_bone' ) )
    bad( 'pelvis, bones off, "xuong chau": both hip bones near and first, in the pelvis, and not again in another layer or region (got ' + JSON.stringify( [ turned.near.map( ( h ) => h.id + ' ' + h.region ), turned.far.map( ( h ) => h.id ) ] ) + ')' );
  const own = Array.from( { length: 20 }, ( _, i ) => row( 'x' + i, 'x' + i, { score: ( p ) => ( p.words[ 0 ] === '36' ? 9000 : 0 ) } ) );
  const rowsOnly = { packs: new Set( [ 'pelvis' ] ), regions: [ 'pelvis' ], rows: own };
  if ( index.find( '36', rowsOnly ).near.length !== 20 || index.find( 'xuong chau', rowsOnly ).near.some( ( h ) => h.here ) ) bad( 'parts that are turned off: all of them that fit by their own rule should be offered, and no others' );
  // places that share a name say what they are on; one on several parts takes the name of what these are; a thing
  // named as typed comes first, and nothing that is not loaded takes the place of what is
  const place = ( id, card, on, of ) => ( { ...row( id, card, byId.get( id )?.rec ), landmark: true, on, of } );
  const leg = { packs: new Set( [ 'lower_limb' ] ), regions: [ 'lower_limb' ], rows: [ { ...row( 'femur_r', 'femur', byId.get( 'femur' ).rec ), pack: 'lower_limb' },
    { ...place( 'femur.neck', 'femur.neck', 'Xương đùi', 'femur' ), pack: 'lower_limb' }, { ...place( 'femur.head', 'femur.head', '', 'femur' ), pack: 'lower_limb' }, { ...place( 'joint.knee', 'joint.knee', '', 'joint' ), pack: 'lower_limb' } ] };
  const thigh = index.find( 'dui', leg ).near, knee = index.find( 'khop goi', leg ).near;
  if ( thigh.slice( 0, 3 ).map( ( h ) => h.id + ' ' + h.on.toLowerCase() ).join() !== 'femur_r ,femur.neck xương đùi,femur.head xương đùi' || thigh.length !== 11 ) bad( 'leg, bones off, "dui": the femur and its places first, each with its bone, then eight things that are not loaded (got ' + JSON.stringify( thigh.map( ( h ) => h.id + ' ' + ( h.on || '' ) ) ) + ')' );
  if ( knee[ 0 ]?.id !== 'joint.knee' ) bad( 'leg, bones off, "khop goi": the knee joint should come first' );
  if ( index.find( 'd', leg, { hereOnly: true } ).far.length || ! index.find( 'd', leg, { hereOnly: true } ).near.every( ( h ) => h.here ) ) bad( 'one character: only what is in the page' );
  const many = index.find( 'a', nowhere );
  if ( many.far.length > 8 ) bad( 'a list is longer than 8 hits (' + many.far.length + ')' );
  // a short form on the English page: not the first letters of a Vietnamese name as well (its row would show
  // "greater trochanter" for "mcl"); words typed in Vietnamese still find the part there
  const en = ( text ) => index.find( text, nowhere, { limit: 1e6, vi: false } ).far.map( ( h ) => h.id );
  if ( en( 'mcl' ).join() !== 'lig.tibial_collateral' ) bad( 'English page, "mcl": only the tibial collateral ligament should be found (got ' + en( 'mcl' ).join( ', ' ) + ')' );
  if ( en( 'dcct' )[ 0 ] !== acl || en( 'day chang cheo truoc' )[ 0 ] !== acl ) bad( 'English page: "dcct" and "day chang cheo truoc" should still find the ligament' );
}

// ---- a short form that is also the first letters of a Vietnamese name: on the Vietnamese page both are found,
// and what the short form itself stands for leads (coordinator, 2026-12-22, on "mcl": "keep both results with
// the ligament first"). A hit says which it is (lead); a list never has a hit that leads after one that follows.
{
  const MCL = 'lig.tibial_collateral', SAME = [ 'femur.greater_trochanter', 'humerus.crest_of_greater_tubercle' ];   // mấu chuyển lớn, mào củ lớn
  const mcl = all( 'mcl', true ).far;
  const at = ( id ) => mcl.find( ( h ) => h.id === id );
  if ( at( MCL )?.lead !== true ) bad( 'Vietnamese page, "mcl": the tibial collateral ligament should lead (it is what the short form stands for)' );
  for ( const id of SAME ) if ( at( id )?.lead !== false ) bad( 'Vietnamese page, "mcl": ' + id + ' should be found and follow the ligament (found by its first letters alone); got ' + JSON.stringify( at( id )?.lead ) );
  let follows = 0;
  for ( const row of rows ) {
    if ( typeof row?.a !== 'string' ) continue;
    const r = all( row.a, true ).far, cut = r.findIndex( ( h ) => ! h.lead );
    if ( cut < 0 ) continue;
    follows ++;
    if ( cut === 0 ) bad( 'Vietnamese page, "' + row.a + '": nothing the short form stands for comes first (first: ' + r[ 0 ].id + ')' );
    const late = r.slice( cut ).find( ( h ) => h.lead );
    if ( late ) bad( 'Vietnamese page, "' + row.a + '": ' + late.id + ' leads but stands after ' + r[ cut ].id + ', which only shares the first letters' );
  }
  if ( ! follows ) bad( 'no short form is also the first letters of a Vietnamese name any more ("mcl" was): this part of the check tests nothing, look at it again' );
  // a view of the leg's bones: the ligament under "in other layers" leads, mào củ lớn of the arm follows
  const leg = index.find( 'mcl', { packs: new Set( [ 'lower_limb' ] ), regions: [ 'lower_limb' ] }, { sureOnly: true } );
  if ( leg.near[ 0 ]?.id !== MCL || leg.near[ 0 ].lead !== true ) bad( 'leg bones only, "mcl": the ligament should lead the hits "in other layers"' );
  if ( ! leg.far.some( ( h ) => h.id === SAME[ 1 ] ) || leg.far.some( ( h ) => h.lead ) ) bad( 'leg bones only, "mcl": mào củ lớn of the arm should follow under "in other regions" (got ' + leg.far.map( ( h ) => h.id + ':' + h.lead ).join( ', ' ) + ')' );
  // nothing follows where no short form was typed, nor on the English page
  for ( const text of [ 'dcct', 'xuong chay', 'mau chuyen lon', 'trochanter' ] ) {
    const r = all( text ).far;
    if ( ! r.length || r.some( ( h ) => h.lead !== true ) ) bad( '"' + text + '": every hit should lead (no short form was typed); got ' + r.filter( ( h ) => h.lead !== true ).length + ' of ' + r.length + ' that do not' );
  }
  const enHits = index.find( 'mcl', nowhere, { limit: 1e6, vi: false } ).far;
  if ( enHits.some( ( h ) => h.lead !== true ) ) bad( 'English page, "mcl": a hit that follows (the first letters of Vietnamese names are not read there)' );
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
  // the dash, however it is typed, and the same with no tone marks
  const dashed = index.entries.filter( ( e ) => / – /.test( e.vi || '' ) ), dropped = [];
  for ( const e of dashed ) for ( const dash of [ ' – ', '–', '-', ' - ', ' ' ] ) for ( const name of [ e.vi, fold( e.vi ) ] ) {
    const text = name.replaceAll( ' – ', dash );
    if ( ! score( plan( text, short ), e.rec, true ) && dropped.length < 12 ) dropped.push( e.id + ' by "' + text + '"' );
  }
  if ( dropped.length ) bad( 'a name with a dash is not found however it is typed: ' + dropped.join( '; ' ) );
  if ( dashed.length < 50 ) bad( 'only ' + dashed.length + ' names with a dash tried' );
  // the hyphen inside an English word: as the name has it, left out, or typed as a space
  const inWord = /([a-z])-(?=[a-z])/gi, hyphened = index.entries.filter( ( e ) => ( e.en || '' ).search( inWord ) >= 0 ), missed = [];
  for ( const e of hyphened ) for ( const between of [ '-', '', ' ' ] ) {
    const text = e.en.replace( inWord, '$1' + between );
    if ( ! score( plan( text, short ), e.rec, true ) && missed.length < 12 ) missed.push( e.id + ' by "' + text + '"' );
  }
  if ( missed.length ) bad( 'a name with a hyphen is not found however it is typed: ' + missed.join( '; ' ) );
  if ( hyphened.length < 20 ) bad( 'only ' + hyphened.length + ' names with a hyphen tried' );
  // tone marks and case never matter
  if ( fold( 'Đốt SỐNG cổ' ) !== 'dot song co' || plain( 'facet (zygapophyseal) joint' ) !== 'facet zygapophyseal joint' ) bad( 'fold() or plain() changed' );
}

for ( const p of problems ) console.log( 'x ' + p );
console.log( `${ rows.length } short forms, ${ index.entries.length } things to open, ${ GOLD.length } texts tried` );
console.log( 'PART SEARCH: ' + ( problems.length ? 'FAIL' : 'PASS' ) );
process.exit( problems.length ? 1 : 0 );
