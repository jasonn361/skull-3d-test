// Cartilage and ligaments are told apart by their colour (2026-12-23, the person: "Make ligament and cartilage different
// colors"): every model list of the app is read, without a browser (1 s).
//   - whatever is called a cartilage, a meniscus, a labrum or a disc is filed as cartilage (js/tissue.js isCartilage), and
//     nothing else is; so the app gives it the one light blue, and its card does not call it a bone or a ligament
//   - no bone, ligament or capsule comes near that blue, neither in its natural colour nor in "Colour by bone"
//   - a ligament stands out on a joint capsule, and both on bone
//   - in a cut view ("See inside") the two kinds of cartilage, that blue and its paler one of fibrocartilage, stand apart, and
//     where a view shows cartilage nothing else in it comes near that blue
// node tests/tissue_colours.mjs [site folder]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve( process.argv[ 2 ] || path.join( path.dirname( fileURLToPath( import.meta.url ) ), '..' ) );
const { CARTILAGE_COLOUR, FIBROCARTILAGE_COLOUR, isCartilage } = await import( pathToFileURL( path.join( root, 'js/tissue.js' ) ) );
const BONE = '#F0E4CB';           // the natural bone colour (js/viewer.js naturalTones)
const APART = 15, ON = 7;         // colour differences (CIEDE2000): cartilage from everything beside it; ligament, capsule and bone from each other
// (in a cut also "Anulus fibrosus", "Cartilage end plate", "Fibrocartilage of the manubriosternal joint")
const INSIDE = /cartilage|anulus fibrosus|remains of the intervertebral discs/i;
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

const bad = [], kinds = { cartilage: 0, ligament: 0 }, seen = new Map();
const registry = JSON.parse( /var REG = (\{.*?\}); \/\/ registry/s.exec( fs.readFileSync( path.join( root, 'index.html' ), 'utf8' ) )[ 1 ] );
for ( const r of registry.regions ) {
  const file = path.join( root, r.manifest || `models/${ r.id }/manifest.json` ); if ( ! fs.existsSync( file ) ) continue;
  const m = JSON.parse( fs.readFileSync( file, 'utf8' ) );
  for ( const p of m.parts || [] ) {
    const cart = isCartilage( p ), says = named( p.en || '' ) || !! r.cut_of && INSIDE.test( p.en ), at = r.id + ' ' + p.id;
    if ( cart !== says ) bad.push( `${ at } ("${ p.en }") ${ cart ? 'is filed as cartilage' : 'is not filed as cartilage' }` );
    const called = m.classes?.[ p.class ]?.en;
    if ( cart && ! r.cut_of && ! /cartilage/i.test( called || '' ) ) bad.push( `${ at }: its card says "${ called }"` );      // (a cut view's classes name joints and compartments)
    if ( cart ) { kinds.cartilage ++; continue; }
    if ( r.cut_of && m.parts.some( isCartilage ) ) for ( const [ look, c ] of [ [ 'natural', p.natural ], [ 'Colour by bone', p.color ] ] )
      if ( apart( c, CARTILAGE_COLOUR ) < APART ) bad.push( `${ at }: ${ look } ${ c } is only ${ apart( c, CARTILAGE_COLOUR ).toFixed( 1 ) } from the cartilage's ${ CARTILAGE_COLOUR }` );
    if ( p.layer !== 'ligament' ) continue;
    kinds.ligament ++;
    for ( const [ look, c ] of [ [ 'natural', p.natural ], [ 'Colour by bone', p.color ] ] ) {
      const k = look + ' ' + c; if ( ! seen.has( k ) ) seen.set( k, apart( c, CARTILAGE_COLOUR ) );
      if ( seen.get( k ) < APART ) bad.push( `${ at }: ${ look } ${ c } is only ${ seen.get( k ).toFixed( 1 ) } from the cartilage's ${ CARTILAGE_COLOUR }` );
    }
    if ( apart( p.natural, BONE ) < ON ) bad.push( `${ at }: ${ p.natural } is only ${ apart( p.natural, BONE ).toFixed( 1 ) } from bone` );
  }
}
if ( apart( FIBROCARTILAGE_COLOUR, CARTILAGE_COLOUR ) < ON ) bad.push( 'the two kinds of cartilage in a cut are too alike' );
const own = [ ...seen.keys() ].filter( ( k ) => k.startsWith( 'natural' ) ).map( ( k ) => k.slice( 8 ) );
for ( const a of own ) for ( const b of own ) if ( a < b && apart( a, b ) < ON ) bad.push( `two colours of the ligament layer are only ${ apart( a, b ).toFixed( 1 ) } apart: ${ a } and ${ b }` );
console.log( `${ kinds.cartilage } cartilages, ${ kinds.ligament } ligaments and capsules; cartilage ${ CARTILAGE_COLOUR } against ${ [ ...seen ].map( ( [ k, d ] ) => k.replace( 'natural ', '' ) + ' ' + d.toFixed( 0 ) ).join( ', ' ) }` );
for ( const b of bad.slice( 0, 40 ) ) console.log( '  ' + b );
console.log( bad.length ? `TISSUE COLOURS: FAIL (${ bad.length })` : 'TISSUE COLOURS: PASS' );
process.exit( bad.length ? 1 : 0 );
