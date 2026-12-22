// Writes the background pictures of the app's themes: themes/<skin>_<day|night>.svg.
// The pictures are this app's own drawings (shapes made here from a few numbers), not copies of
// anyone's artwork. Same numbers, same files: run it again after changing a palette or a shape.
//   node tools/themes/make_art.mjs
//
// Every picture is drawn on a 1600 x 1600 board and shown "cover", anchored bottom centre
// (css/themes.css). An upright iPad shows x 200..1400, a sideways one y 400..1600, a phone x 430..1170,
// a laptop y 600..1600: scenery sits along the bottom, and whatever flanks the model keeps to
// x 230..480 and 1120..1370 so both ways of holding the iPad show it. The middle stays calm: the
// model stands there (the page lays a soft pale patch over it, --bg-spot).
// Colours: a day picture keeps to cool pale tones wherever the model can stand (sky, paper): bone is a
// warm cream, and on cream or pale yellow it would be lost (tests/themes.mjs measures this).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const OUT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '../../themes' );
const S = 1600;

function rng( seed ) { // mulberry32
  let a = seed >>> 0;
  return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul( a ^ a >>> 15, 1 | a ); t = t + Math.imul( t ^ t >>> 7, 61 | t ) ^ t; return ( ( t ^ t >>> 14 ) >>> 0 ) / 4294967296; };
}
const f = ( n ) => String( Math.round( n * 10 ) / 10 );
// a smooth line through points (Catmull-Rom as cubic Béziers)
function smooth( pts ) {
  let d = 'M' + f( pts[ 0 ][ 0 ] ) + ' ' + f( pts[ 0 ][ 1 ] );
  for ( let i = 0; i < pts.length - 1; i ++ ) {
    const p0 = pts[ Math.max( 0, i - 1 ) ], p1 = pts[ i ], p2 = pts[ i + 1 ], p3 = pts[ Math.min( pts.length - 1, i + 2 ) ];
    d += 'C' + f( p1[ 0 ] + ( p2[ 0 ] - p0[ 0 ] ) / 6 ) + ' ' + f( p1[ 1 ] + ( p2[ 1 ] - p0[ 1 ] ) / 6 ) + ' '
      + f( p2[ 0 ] - ( p3[ 0 ] - p1[ 0 ] ) / 6 ) + ' ' + f( p2[ 1 ] - ( p3[ 1 ] - p1[ 1 ] ) / 6 ) + ' ' + f( p2[ 0 ] ) + ' ' + f( p2[ 1 ] );
  }
  return d;
}
// the top line of a hill: a base height with a few slow waves
function ridge( y, waves, step = 40 ) {
  const pts = [];
  for ( let x = - 80; x <= S + 80; x += step ) {
    let h = 0;
    for ( const [ amp, len, shift ] of waves ) h += amp * Math.sin( ( x + shift ) / len * Math.PI * 2 );
    pts.push( [ x, y - h ] );
  }
  return pts;
}
const ridgeY = ( pts, x ) => { // the ridge's height at x (straight between its points)
  for ( let i = 0; i < pts.length - 1; i ++ ) if ( x >= pts[ i ][ 0 ] && x <= pts[ i + 1 ][ 0 ] ) { const k = ( x - pts[ i ][ 0 ] ) / ( pts[ i + 1 ][ 0 ] - pts[ i ][ 0 ] ); return pts[ i ][ 1 ] + k * ( pts[ i + 1 ][ 1 ] - pts[ i ][ 1 ] ); }
  return pts[ 0 ][ 1 ];
};
const hill = ( pts, fill, extra = '' ) => `<path d="${ smooth( pts ) }L${ S + 80 } ${ S + 20 }L-80 ${ S + 20 }Z" fill="${ fill }"${ extra }/>`;

let uid = 0;
// a heap cloud with a flat base: puffs along the base and smaller ones piled on top, lit from above
function cloud( r, cx, base, w, h, top, shade, opacity = 1 ) {
  const id = 'c' + ( ++ uid ), puffs = [];
  const n = Math.max( 4, Math.round( w / ( h * 0.42 ) ) );
  for ( let i = 0; i < n; i ++ ) {
    const k = i / ( n - 1 ), x = cx - w / 2 + k * w;
    const dome = Math.sin( k * Math.PI ); // tall in the middle
    const rad = h * ( 0.26 + 0.2 * dome ) * ( 0.85 + r() * 0.3 );
    puffs.push( [ x, base - rad * 0.55, rad ] );
    if ( dome > 0.35 ) puffs.push( [ x + ( r() - 0.5 ) * rad * 0.8, base - rad * 0.9 - h * 0.38 * dome * ( 0.7 + r() * 0.5 ), rad * ( 0.7 + r() * 0.35 ) ] );
  }
  const circles = puffs.map( ( [ x, y, q ] ) => `<circle cx="${ f( x ) }" cy="${ f( y ) }" r="${ f( q ) }"/>` ).join( '' );
  return `<linearGradient id="${ id }g" gradientUnits="userSpaceOnUse" x1="0" y1="${ f( base - h ) }" x2="0" y2="${ f( base ) }"><stop offset="0.25" stop-color="${ top }"/><stop offset="1" stop-color="${ shade }"/></linearGradient>`
    + `<clipPath id="${ id }"><rect x="${ f( cx - w ) }" y="${ f( base - h * 2 ) }" width="${ f( w * 2 ) }" height="${ f( h * 2 ) }"/></clipPath>`
    + `<g clip-path="url(#${ id })" fill="url(#${ id }g)" opacity="${ opacity }">${ circles }<rect x="${ f( cx - w / 2 ) }" y="${ f( base - h * 0.2 ) }" width="${ f( w ) }" height="${ f( h * 0.2 ) }"/></g>`;
}
// a four-point sparkle
const sparkle = ( x, y, q, fill, opacity = 1 ) => `<path d="M${ f( x ) } ${ f( y - q ) }Q${ f( x ) } ${ f( y ) } ${ f( x + q ) } ${ f( y ) }Q${ f( x ) } ${ f( y ) } ${ f( x ) } ${ f( y + q ) }Q${ f( x ) } ${ f( y ) } ${ f( x - q ) } ${ f( y ) }Q${ f( x ) } ${ f( y ) } ${ f( x ) } ${ f( y - q ) }Z" fill="${ fill }" opacity="${ opacity }"/>`;
const svg = ( body ) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${ S } ${ S }" width="${ S }" height="${ S }" preserveAspectRatio="xMidYMax slice">${ body }</svg>\n`;
// where things that flank the model may stand (x), left or right of the middle
const flank = ( r, left ) => left ? 240 + r() * 230 : 1130 + r() * 230;

// ---------------------------------------------------------------- Meadow (Đồng cỏ): hills under a wide sky
function meadow( night ) {
  uid = 0;
  const r = rng( 11 );
  const P = night
    ? { sky: [ '#0E1A33', '#1A2E4C', '#2A4A63' ], cloudTop: '#3C5A7C', cloudShade: '#22395A', far: '#1F4250', mid: '#18363E', near: '#132C30', front: [ '#15332F', '#0E2422' ],
      tree: '#0E2428', treeLit: '#17383A', trunk: '#0B1B1E', blade: [ '#1F4A40', '#0C1F1D' ], flower: [ '#FFE08A', '#FFF3C4' ] }
    : { sky: [ '#8FC8EC', '#C4E3F4', '#E3F1F2' ], cloudTop: '#FFFFFF', cloudShade: '#D3E4F1', far: '#A8CDB9', mid: '#8AC187', near: '#6DB26B', front: [ '#7FC265', '#55A04E' ],
      tree: '#4A9455', treeLit: '#6FB56C', trunk: '#6A5843', blade: [ '#8FD070', '#3F8A45' ], flower: [ '#FFFFFF', '#FFE27A', '#F7B4C6' ] };
  let b = `<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${ P.sky[ 0 ] }"/><stop offset="0.55" stop-color="${ P.sky[ 1 ] }"/><stop offset="0.84" stop-color="${ P.sky[ 2 ] }"/></linearGradient>`
    + `<linearGradient id="front" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${ P.front[ 0 ] }"/><stop offset="1" stop-color="${ P.front[ 1 ] }"/></linearGradient>`
    + `<radialGradient id="moon"><stop offset="0" stop-color="#FFF6D6" stop-opacity="0.9"/><stop offset="0.25" stop-color="#FFF1C2" stop-opacity="0.35"/><stop offset="1" stop-color="#FFF1C2" stop-opacity="0"/></radialGradient></defs>`;
  b += `<rect width="${ S }" height="${ S }" fill="url(#sky)"/>`;
  if ( night ) {
    for ( let i = 0; i < 150; i ++ ) { const x = r() * S, y = r() * 1150, q = 0.8 + r() * 1.8; b += `<circle cx="${ f( x ) }" cy="${ f( y ) }" r="${ f( q ) }" fill="#fff" opacity="${ f( 0.25 + r() * 0.6 ) }"/>`; }
    b += `<circle cx="1255" cy="560" r="150" fill="url(#moon)"/><circle cx="1255" cy="560" r="34" fill="#FFF6D6"/>`;
  }
  // heaps of cloud low on the horizon, left and right of the model, and a few small ones higher up
  // (their flat bases stand behind the far hills, so they rise from the horizon)
  b += cloud( r, 300, 1345, 520, 250, P.cloudTop, P.cloudShade );
  b += cloud( r, 1330, 1350, 560, 300, P.cloudTop, P.cloudShade );
  b += cloud( r, 800, 1340, 380, 110, P.cloudTop, P.cloudShade, 0.9 );
  b += cloud( r, 380, 720, 250, 96, P.cloudTop, P.cloudShade, 0.85 );
  b += cloud( r, 1235, 870, 210, 80, P.cloudTop, P.cloudShade, 0.8 );
  b += cloud( r, 1120, 520, 170, 60, P.cloudTop, P.cloudShade, 0.6 );
  // hills, far to near
  const far = ridge( 1322, [ [ 34, 900, 120 ], [ 12, 330, 40 ] ] ), mid = ridge( 1392, [ [ 42, 1250, 700 ], [ 14, 420, 90 ] ] ), near = ridge( 1462, [ [ 36, 1000, 260 ], [ 10, 300, 0 ] ] ), front = ridge( 1528, [ [ 20, 1400, 900 ], [ 6, 260, 30 ] ] );
  b += hill( far, P.far ) + hill( mid, P.mid );
  // round trees along the middle hill, kept to the sides
  const tree = ( x, q ) => { const y = ridgeY( mid, x ); return `<rect x="${ f( x - q * 0.09 ) }" y="${ f( y - q * 0.75 ) }" width="${ f( q * 0.18 ) }" height="${ f( q * 0.85 ) }" fill="${ P.trunk }"/><circle cx="${ f( x ) }" cy="${ f( y - q * 1.25 ) }" r="${ f( q ) }" fill="${ P.tree }"/><circle cx="${ f( x - q * 0.3 ) }" cy="${ f( y - q * 1.5 ) }" r="${ f( q * 0.55 ) }" fill="${ P.treeLit }"/><circle cx="${ f( x + q * 0.62 ) }" cy="${ f( y - q * 0.85 ) }" r="${ f( q * 0.6 ) }" fill="${ P.tree }"/>`; };
  for ( const [ x, q ] of [ [ 262, 46 ], [ 338, 34 ], [ 420, 26 ], [ 1196, 30 ], [ 1272, 44 ], [ 1356, 30 ] ] ) b += tree( x, q );
  b += hill( near, P.near ) + hill( front, 'url(#front)' );
  // grass and small flowers in front
  for ( let i = 0; i < 230; i ++ ) {
    const x = r() * S, y0 = ridgeY( front, x ) + 6 + r() * 70, len = 12 + r() * 20, lean = ( r() - 0.5 ) * 12;
    b += `<path d="M${ f( x ) } ${ f( y0 ) }q${ f( lean * 0.3 ) } ${ f( - len * 0.6 ) } ${ f( lean ) } ${ f( - len ) }" stroke="${ P.blade[ r() < 0.55 ? 0 : 1 ] }" stroke-width="${ f( 2 + r() * 1.6 ) }" stroke-linecap="round" fill="none" opacity="0.8"/>`;
  }
  for ( let i = 0; i < ( night ? 40 : 70 ); i ++ ) {
    const x = r() * S, y = ridgeY( front, x ) + ( night ? - 60 + r() * 120 : 4 + r() * 66 ), c = P.flower[ Math.floor( r() * P.flower.length ) ];
    b += night ? `<circle cx="${ f( x ) }" cy="${ f( y ) }" r="${ f( 5 + r() * 4 ) }" fill="${ c }" opacity="0.14"/><circle cx="${ f( x ) }" cy="${ f( y ) }" r="${ f( 1.6 + r() ) }" fill="${ c }" opacity="0.95"/>`
      : `<circle cx="${ f( x ) }" cy="${ f( y ) }" r="${ f( 2.4 + r() * 2 ) }" fill="${ c }"/>`;
  }
  return svg( b );
}

// ---------------------------------------------------------------- Blue sky (Trời xanh): above a sea of cloud
function sky( night ) {
  uid = 0;
  const r = rng( 23 );
  const P = night
    ? { sky: [ '#0F1C40', '#1A2E60', '#2A447F' ], back: '#2C4580', mid: '#38559A', front: '#4767B0', cloudTop: '#4767B0', cloudShade: '#2F4A8C', star: '#FFD866', plane: [ '#C9D6FF', '#8EA3E0' ], trail: '#C9D6FF', dot: '#FF9C8A' }
    : { sky: [ '#6FBDF0', '#B4DEF8', '#E6F5FF' ], back: '#CFE9FA', mid: '#E6F4FD', front: '#FFFFFF', cloudTop: '#FFFFFF', cloudShade: '#D5EBFA', star: '#FFD24A', plane: [ '#FFFFFF', '#CFE4F5' ], trail: '#FFFFFF', dot: '#FF8E78' };
  let b = `<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${ P.sky[ 0 ] }"/><stop offset="0.6" stop-color="${ P.sky[ 1 ] }"/><stop offset="0.92" stop-color="${ P.sky[ 2 ] }"/></linearGradient></defs>`;
  b += `<rect width="${ S }" height="${ S }" fill="url(#sky)"/>`;
  if ( night ) {
    for ( let i = 0; i < 120; i ++ ) { const x = r() * S, y = r() * 1250; b += `<circle cx="${ f( x ) }" cy="${ f( y ) }" r="${ f( 0.8 + r() * 1.6 ) }" fill="#fff" opacity="${ f( 0.25 + r() * 0.55 ) }"/>`; }
    // a thin moon: a pale disc with a sky-coloured disc over it
    b += `<circle cx="1262" cy="560" r="46" fill="#FFF3C4"/><circle cx="1282" cy="546" r="42" fill="${ P.sky[ 1 ] }"/>`;
  }
  // round clouds left and right of the model
  b += cloud( r, 330, 1010, 300, 130, P.cloudTop, P.cloudShade, 0.95 );
  b += cloud( r, 1270, 880, 270, 118, P.cloudTop, P.cloudShade, 0.95 );
  b += cloud( r, 1210, 1180, 200, 84, P.cloudTop, P.cloudShade, 0.85 );
  b += cloud( r, 420, 640, 200, 80, P.cloudTop, P.cloudShade, 0.8 );
  b += cloud( r, 1150, 500, 150, 56, P.cloudTop, P.cloudShade, 0.6 );
  // sparkles and small dots
  for ( const [ x, y, q, o ] of [ [ 262, 820, 20, 1 ], [ 470, 880, 11, 0.9 ], [ 1345, 700, 17, 1 ], [ 1130, 760, 10, 0.9 ], [ 300, 520, 12, 0.8 ], [ 1300, 450, 13, 0.8 ], [ 520, 1190, 13, 0.9 ], [ 1090, 1290, 15, 1 ] ] ) b += sparkle( x, y, q, P.star, o );
  for ( const [ x, y, q ] of [ [ 250, 1120, 6 ], [ 452, 760, 5 ], [ 1362, 1040, 6 ], [ 1150, 640, 5 ] ] ) b += `<circle cx="${ x }" cy="${ y }" r="${ q }" fill="${ P.dot }" opacity="0.85"/>`;
  // a folded paper plane with its looping path
  const plane = ( x, y, k, turn ) => `<g transform="translate(${ x } ${ y }) rotate(${ turn }) scale(${ k })"><path d="M-46 -6L46 -22L-6 26Z" fill="${ P.plane[ 0 ] }"/><path d="M-6 26L46 -22L2 6Z" fill="${ P.plane[ 1 ] }"/><path d="M-6 26L2 6L-20 12Z" fill="${ P.plane[ 1 ] }" opacity="0.7"/></g>`;
  b += `<path d="M236 1260C300 1180 380 1190 390 1236C398 1276 340 1284 338 1246C336 1196 420 1150 470 1120" fill="none" stroke="${ P.trail }" stroke-width="4" stroke-linecap="round" stroke-dasharray="2 13" opacity="0.9"/>` + plane( 498, 1104, 0.9, - 12 );
  b += `<path d="M1368 590C1320 560 1262 580 1228 628" fill="none" stroke="${ P.trail }" stroke-width="3.4" stroke-linecap="round" stroke-dasharray="2 12" opacity="0.85"/>` + plane( 1208, 646, 0.62, 152 );
  // the sea of cloud along the bottom: three rows of round tops
  const row = ( y, q, fill, seed ) => { const rr = rng( seed ); let s = `<rect x="-80" y="${ y }" width="${ S + 160 }" height="${ S - y + 40 }" fill="${ fill }"/>`; for ( let x = - 60; x < S + 80; ) { const q2 = q * ( 0.7 + rr() * 0.6 ); s += `<circle cx="${ f( x ) }" cy="${ f( y + q2 * 0.25 ) }" r="${ f( q2 ) }" fill="${ fill }"/>`; x += q2 * ( 1.05 + rr() * 0.5 ); } return s; };
  b += row( 1392, 70, P.back, 5 ) + row( 1462, 78, P.mid, 6 ) + row( 1536, 84, P.front, 7 );
  return svg( b );
}

// ---------------------------------------------------------------- Comic strip (Truyện tranh): ink on paper, printer's dots
function comic( night ) {
  uid = 0;
  const r = rng( 37 );
  const P = night
    ? { paper: [ '#1C2234', '#141927' ], ink: '#E9E6DC', fill: '#232A40', dotA: '#D9756A', dotB: '#6F8FD0', dotC: '#E0B44E', oa: 0.34, ground: '#1F2638' }
    : { paper: [ '#E9EDF2', '#DFE5EC' ], ink: '#23262B', fill: '#FFFFFF', dotA: '#E5675A', dotB: '#5C9BD8', dotC: '#F0BC3D', oa: 0.4, ground: '#D3DAE3' };
  let b = `<defs><linearGradient id="paper" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${ P.paper[ 0 ] }"/><stop offset="1" stop-color="${ P.paper[ 1 ] }"/></linearGradient></defs>`;
  b += `<rect width="${ S }" height="${ S }" fill="url(#paper)"/>`;
  // printer's dots: a fan from a corner, large near it and fading out
  const dots = ( cx, cy, reach, colour, step = 26 ) => {
    let s = '';
    for ( let j = 0, y = cy - reach; y <= cy + reach; y += step * 0.866, j ++ ) for ( let x = cx - reach + ( j % 2 ) * step / 2; x <= cx + reach; x += step ) {
      const d = Math.hypot( x - cx, y - cy ) / reach;
      if ( d >= 1 || x < - 20 || x > S + 20 || y < - 20 || y > S + 20 ) continue;
      const q = step * 0.44 * ( 1 - d ) ** 0.8;
      if ( q > 0.9 ) s += `<circle cx="${ f( x ) }" cy="${ f( y ) }" r="${ f( q ) }"/>`;
    }
    return `<g fill="${ colour }" opacity="${ P.oa }">${ s }</g>`;
  };
  b += dots( 150, 430, 520, P.dotB ) + dots( 1470, 520, 480, P.dotA ) + dots( 250, 1500, 420, P.dotC ) + dots( 1400, 1560, 460, P.dotB );
  // a hand-drawn line: the points shaken a little
  const wob = ( pts, k = 2.2 ) => smooth( pts.map( ( [ x, y ] ) => [ x + ( r() - 0.5 ) * k, y + ( r() - 0.5 ) * k ] ) );
  const ink = ( d, w = 5, fill = 'none' ) => `<path d="${ d }" fill="${ fill }" stroke="${ P.ink }" stroke-width="${ w }" stroke-linecap="round" stroke-linejoin="round"/>`;
  // an outlined cloud: bumps along the top, a flat base
  const puff = ( cx, base, w, h ) => {
    const n = Math.max( 3, Math.round( w / 70 ) ), pts = [ [ cx - w / 2, base ] ];
    for ( let i = 0; i < n; i ++ ) { const x0 = cx - w / 2 + i * w / n, x1 = x0 + w / n, top = base - h * ( 0.45 + 0.55 * Math.sin( ( i + 0.5 ) / n * Math.PI ) ); pts.push( [ x0 + ( x1 - x0 ) * 0.12, top + h * 0.2 ], [ ( x0 + x1 ) / 2, top ], [ x1 - ( x1 - x0 ) * 0.12, top + h * 0.2 ] ); }
    pts.push( [ cx + w / 2, base ] );
    return ink( wob( pts, 3 ) + 'Z', 5, P.fill );
  };
  b += puff( 350, 760, 250, 96 ) + puff( 1250, 900, 230, 88 ) + puff( 1180, 560, 170, 62 ) + puff( 420, 1080, 180, 66 );
  // short strokes of wind beside the clouds
  for ( const [ x, y, len ] of [ [ 250, 850, 90 ], [ 300, 880, 60 ], [ 1300, 990, 80 ], [ 1250, 1018, 52 ], [ 1100, 640, 60 ] ] ) b += ink( wob( [ [ x, y ], [ x + len / 2, y - 3 ], [ x + len, y ] ], 2 ), 4 );
  // small ink stars
  const star = ( x, y, q ) => { const pts = []; for ( let i = 0; i < 10; i ++ ) { const a = - Math.PI / 2 + i * Math.PI / 5, k = i % 2 ? q * 0.45 : q; pts.push( [ x + Math.cos( a ) * k, y + Math.sin( a ) * k ] ); } return `<path d="M${ pts.map( ( p ) => f( p[ 0 ] ) + ' ' + f( p[ 1 ] ) ).join( 'L' ) }Z" fill="${ P.dotC }" stroke="${ P.ink }" stroke-width="4" stroke-linejoin="round"/>`; };
  for ( const [ x, y, q ] of [ [ 270, 600, 22 ], [ 470, 900, 14 ], [ 1340, 720, 20 ], [ 1140, 1100, 15 ], [ 1360, 1180, 12 ], [ 250, 1180, 13 ] ] ) b += star( x, y, q );
  // the ground: a pale band under an ink line, with tufts of grass and a few flowers
  const g = ridge( 1486, [ [ 16, 1500, 300 ], [ 5, 340, 60 ] ], 50 );
  b += hill( g, P.ground ) + ink( wob( g, 3 ), 6 );
  for ( let i = 0; i < 46; i ++ ) {
    const x = 20 + r() * ( S - 40 ), y = ridgeY( g, x ) + ( r() < 0.5 ? 0 : 26 + r() * 60 );
    for ( let k = - 1; k <= 1; k ++ ) b += ink( `M${ f( x + k * 7 ) } ${ f( y ) }q${ f( k * 4 ) } ${ f( - 14 ) } ${ f( k * 11 ) } ${ f( - 22 - r() * 8 ) }`, 4 );
  }
  for ( const x of [ 236, 392, 520, 1090, 1232, 1372, 760 ] ) {
    const y = ridgeY( g, x ) + 48 + r() * 30;
    b += ink( `M${ x } ${ f( y ) }q3 -20 0 -38`, 4 ) + `<circle cx="${ x }" cy="${ f( y - 48 ) }" r="11" fill="${ r() < 0.5 ? P.dotA : P.dotC }" stroke="${ P.ink }" stroke-width="4"/>`;
  }
  return svg( b );
}

fs.mkdirSync( OUT, { recursive: true } );
for ( const [ name, make ] of [ [ 'meadow', meadow ], [ 'sky', sky ], [ 'comic', comic ] ] ) for ( const night of [ false, true ] ) {
  const file = path.join( OUT, name + ( night ? '_night' : '_day' ) + '.svg' ), text = make( night );
  fs.writeFileSync( file, text );
  console.log( path.basename( file ), text.length, 'bytes' );
}
