// Cartilage and ligaments are told apart by their colour (2026-12-23, the person: "Make ligament and cartilage different
// colors"), and cartilage never looks like a picked part (2026-12-28: "Dont make the color of cartilage blue like the
// highlight"): every model list of the app is read, without a browser (1 s).
//   - whatever is called a cartilage, a meniscus, a labrum or a disc is filed as cartilage (js/tissue.js isCartilage), and
//     nothing else is; so the app gives it the one colour of all cartilage, and its card does not call it a bone or a ligament
//   - that colour is far from the blue of the highlight (js/viewer.js SEL_COLOR)
//   - no bone, ligament or capsule comes near it, neither in its natural colour nor in "Colour by bone", and nothing in the
//     cut view of a bone
//   - a ligament stands out on a joint capsule in both looks, and both on bone
//   - no landmark is painted in a blue like the highlight's (tools/landmark_levels/colours.py PALETTE): round a picked part
//     with a blue suture at its edge, or a muscle head painted blue, the highlight cannot be made out
// node tests/tissue_colours.mjs [site folder]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve( process.argv[ 2 ] || path.join( path.dirname( fileURLToPath( import.meta.url ) ), '..' ) );
const { CARTILAGE_COLOUR, isCartilage } = await import( pathToFileURL( path.join( root, 'js/tissue.js' ) ) );
const BONE = '#F0E4CB', CAPSULE = '#A8A49E';     // the natural bone colour (js/viewer.js naturalTones), a joint capsule (tools/ligaments/tones.py)
const APART = 15, ON = 7, PICKED = 30, PAINTED = 20;     // colour differences (CIEDE2000): cartilage from everything beside it; ligament, capsule and bone from each other; cartilage from the highlight; a landmark's paint from the highlight
// what its name says it is: "Articular disc of the acromioclavicular joint", "Costal cartilage 1 (right)", "Intervertebral disc C2–C3"
const NAMED = /\b(cartilages?|menisc(us|i)|labr(um|a)|discs?|epiglottis)( [\dC-T–]+)?$/i, named = ( en ) => NAMED.test( en.split( /[,(]| of / )[ 0 ].trim() );

const lin = ( h ) => [ 1, 3, 5 ].map( ( i ) => parseInt( h.slice( i, i + 2 ), 16 ) / 255 ).map( ( c ) => ( c <= 0.04045 ? c / 12.92 : ( ( c + 0.055 ) / 1.055 ) ** 2.4 ) );
const lab = ( h ) => {
  const [ r, g, b ] = lin( h ), f = ( x ) => ( x > 216 / 24389 ? Math.cbrt( x ) : ( 24389 / 27 * x + 16 ) / 116 );
  const x = f( ( 0.4124564 * r + 0.3575761 * g + 0.1804375 * b ) / 0.95047 ), y = f( 0.2126729 * r + 0.7151522 * g + 0.072175 * b ), z = f( ( 0.0193339 * r + 0.119192 * g + 0.9503041 * b ) / 1.08883 );
  return [ 116 * y - 16, 500 * ( x - y ), 200 * ( y - z ) ];
};
// CIEDE2000 (Sharma, Wu, Dalal 2005)
function apart( p, q ) {
  const rad = Math.PI / 180, [ L1, a1, b1 ] = lab( p ), [ L2, a2, b2 ] = lab( q ), c7 = ( ( Math.hypot( a1, b1 ) + Math.hypot( a2, b2 ) ) / 2 ) ** 7, G = 0.5 * ( 1 - Math.sqrt( c7 / ( c7 + 25 ** 7 ) ) );
  const A1 = a1 * ( 1 + G ), A2 = a2 * ( 1 + G ), C1 = Math.hypot( A1, b1 ), C2 = Math.hypot( A2, b2 ), h = ( a, b ) => ( Math.atan2( b, a ) / rad + 360 ) % 360, h1 = h( A1, b1 ), h2 = h( A2, b2 );
  let d = h2 - h1; if ( d > 180 ) d -= 360; else if ( d < - 180 ) d += 360;
  const dH = 2 * Math.sqrt( C1 * C2 ) * Math.sin( d / 2 * rad ), L = ( L1 + L2 ) / 2, C = ( C1 + C2 ) / 2, m = Math.abs( h1 - h2 ) <= 180 ? ( h1 + h2 ) / 2 : ( h1 + h2 + 360 ) / 2;
  const T = 1 - 0.17 * Math.cos( ( m - 30 ) * rad ) + 0.24 * Math.cos( 2 * m * rad ) + 0.32 * Math.cos( ( 3 * m + 6 ) * rad ) - 0.2 * Math.cos( ( 4 * m - 63 ) * rad );
  const SL = 1 + 0.015 * ( L - 50 ) ** 2 / Math.sqrt( 20 + ( L - 50 ) ** 2 ), SC = 1 + 0.045 * C, SH = 1 + 0.015 * C * T, C7 = C ** 7;
  const RT = - 2 * Math.sqrt( C7 / ( C7 + 25 ** 7 ) ) * Math.sin( 60 * Math.exp( - ( ( ( m - 275 ) / 25 ) ** 2 ) ) * rad ), x = ( L2 - L1 ) / SL, y = ( C2 - C1 ) / SC, z = dH / SH;
  return Math.sqrt( x * x + y * y + z * z + RT * y * z );
}

const bad = [], kinds = { cartilage: 0, ligament: 0, bone: 0 }, seen = new Map();
const from = ( file, what ) => what.exec( fs.readFileSync( path.join( root, file ), 'utf8' ) )[ 1 ];
const highlight = from( 'js/viewer.js', /SEL_COLOR = new THREE\.Color\( '(#\w{6})'/ ), picked = apart( highlight, CARTILAGE_COLOUR );
if ( picked < PICKED ) bad.push( `cartilage ${ CARTILAGE_COLOUR } is only ${ picked.toFixed( 1 ) } from the highlight's ${ highlight }` );
const skull = Object.fromEntries( [ ...from( 'js/sections.js', /const PALETTE = \{(.*?)\n\};/s ).matchAll( /(\w+): '(#\w{6})'/g ) ].map( ( m ) => [ m[ 1 ], m[ 2 ] ] ) );     // (the skull's bones have their colours there)
const clear = ( at, look, c ) => {
  const k = look + ' ' + c; if ( ! seen.has( k ) ) seen.set( k, apart( c, CARTILAGE_COLOUR ) );
  if ( seen.get( k ) < APART ) bad.push( `${ at }: ${ look } ${ c } is only ${ seen.get( k ).toFixed( 1 ) } from the cartilage's ${ CARTILAGE_COLOUR }` );
};
for ( const [ , kind, c ] of from( 'js/sections.js', /const TOOTH_PALETTE = \{(.*?)\}/s ).matchAll( /(\w+): '(#\w{6})'/g ) ) clear( `skull ${ kind }`, 'Colour by bone', c );
const registry = JSON.parse( /var REG = (\{.*?\}); \/\/ registry/s.exec( fs.readFileSync( path.join( root, 'index.html' ), 'utf8' ) )[ 1 ] );
for ( const r of registry.regions ) {
  const file = path.join( root, r.manifest || `models/${ r.id }/manifest.json` ); if ( ! fs.existsSync( file ) ) continue;
  const m = JSON.parse( fs.readFileSync( file, 'utf8' ) );
  for ( const p of m.parts || [] ) {
    const cart = isCartilage( p ), says = named( p.en || '' ), at = r.id + ' ' + p.id;
    if ( cart !== says ) bad.push( `${ at } ("${ p.en }") ${ cart ? 'is filed as cartilage' : 'is not filed as cartilage' }` );
    const called = m.classes?.[ p.class ]?.en;
    if ( cart && p.id !== 'bc_articular_cartilage' && ! /cartilage/i.test( called || '' ) ) bad.push( `${ at }: its card says "${ called }"` );
    if ( cart ) { kinds.cartilage ++; continue; }
    if ( r.id.startsWith( 'cut_' ) ) for ( const c of [ p.natural, p.color ] ) clear( at, 'cut view', c );
    if ( ( p.layer || 'bone' ) === 'bone' && p.material !== 'tooth' && ! p.id.startsWith( 'bc_' ) ) { kinds.bone ++; clear( at, 'Colour by bone', skull[ p.id ] || skull[ p.id.replace( /_[lr]$/, '' ) ] || p.color ); continue; }
    if ( p.layer !== 'ligament' ) continue;
    kinds.ligament ++;
    clear( at, 'natural', p.natural ); clear( at, 'Colour by bone', p.color );
    if ( p.id.includes( 'capsule' ) ? p.color !== p.natural : apart( p.color, CAPSULE ) < ON ) bad.push( `${ at }: "Colour by bone" ${ p.color } does not stand out on a capsule (tools/ligaments/tones.py)` );
    if ( apart( p.natural, BONE ) < ON ) bad.push( `${ at }: ${ p.natural } is only ${ apart( p.natural, BONE ).toFixed( 1 ) } from bone` );
  }
}
const paint = new Set(), models = path.join( root, 'models' );
for ( const f of fs.readdirSync( models, { recursive: true } ) ) {
  if ( ! /\/landmark_regions[^/]*\.json$/.test( f ) ) continue;
  const colours = JSON.parse( /"palette": ?(\[[^\]]*\])/.exec( fs.readFileSync( path.join( models, f ), 'utf8' ) )[ 1 ] ), near = colours.filter( ( c ) => apart( c, highlight ) < PAINTED );
  for ( const c of colours ) paint.add( c );
  if ( near.length ) bad.push( `models/${ f }: landmarks in ${ near.join( ', ' ) }, like the highlight's ${ highlight } (run tools/landmark_levels/colours.py)` );
}
const own = [ ...seen.keys() ].filter( ( k ) => k.startsWith( 'natural' ) ).map( ( k ) => k.slice( 8 ) );
for ( const a of own ) for ( const b of own ) if ( a < b && apart( a, b ) < ON ) bad.push( `two colours of the ligament layer are only ${ apart( a, b ).toFixed( 1 ) } apart: ${ a } and ${ b }` );
console.log( `${ kinds.cartilage } cartilages, ${ kinds.ligament } ligaments and capsules, ${ kinds.bone } bones; cartilage ${ CARTILAGE_COLOUR } against the highlight ${ picked.toFixed( 0 ) }, the nearest of ${ paint.size } landmark colours ${ Math.min( ...[ ...paint ].map( ( c ) => apart( c, highlight ) ) ).toFixed( 0 ) }; cartilage against ${ [ ...seen ].map( ( [ k, d ] ) => k.replace( 'natural ', '' ) + ' ' + d.toFixed( 0 ) ).join( ', ' ) }` );
for ( const b of bad.slice( 0, 40 ) ) console.log( '  ' + b );
console.log( bad.length ? `TISSUE COLOURS: FAIL (${ bad.length })` : 'TISSUE COLOURS: PASS' );
process.exit( bad.length ? 1 : 0 );
