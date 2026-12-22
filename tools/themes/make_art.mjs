// Writes the cats pictures of the "Mèo" (Cats) background: themes/cats_day.svg and themes/cats_night.svg.
// The pictures are this app's own drawings (shapes made here from a few numbers), not copies of
// anyone's artwork. Same numbers, same files: run it again after changing a colour or a shape.
//   node tools/themes/make_art.mjs
//
// A picture is drawn on a 1600 x 1600 board and shown "cover", anchored bottom centre (css/themes.css).
// An upright iPad shows x 200..1400, a sideways one y 400..1600, a phone x 430..1170, a laptop
// y 600..1600: the cats sit along the bottom edge, and whatever flanks the model keeps to x 230..480 and
// 1120..1370 so both ways of holding the iPad show it. The middle stays calm: the model stands there.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const OUT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '../../themes' );
const S = 1600;
const f = ( n ) => String( Math.round( n * 10 ) / 10 );
const svg = ( body ) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${ S } ${ S }" width="${ S }" height="${ S }" preserveAspectRatio="xMidYMax slice">${ body }</svg>\n`;

// The cats are this app's own: plain house cats (a ginger tabby, a black-and-white one, a grey-blue kitten,
// a three-coloured one, a cream one with dark points) built here from ovals, triangles and a few lines.
// The picture has no fill of its own, so the page's two colours show through and the app's colours stay
// as they are. The far left of the bottom edge is left free: on a wide screen the credits link stands there.
const g3 = ( n ) => String( Math.round( n * 1000 ) / 1000 );
const place = ( x, y, s, body, flip = false ) => `<g transform="translate(${ f( x ) } ${ f( y ) }) scale(${ g3( flip ? - s : s ) } ${ g3( s ) })">${ body }</g>`;
const rimmed = ( P ) => P.rim ? ` stroke="${ P.rim }" stroke-width="4" stroke-linejoin="round"` : '';
// a tail: one thick round line, with the outline under it
const tailLine = ( P, d, w, colour ) => ( P.rim ? `<path d="${ d }" fill="none" stroke="${ P.rim }" stroke-width="${ w + 8 }" stroke-linecap="round"/>` : '' )
  + `<path d="${ d }" fill="none" stroke="${ colour || P.tail || P.coat }" stroke-width="${ w }" stroke-linecap="round"/>`;
// the two ears of a head at (0, hy)
function catEars( P, hy, rx, ry, inner = true ) {
  let b = '';
  for ( const k of [ - 1, 1 ] ) {
    const d = `M${ f( k * rx * 0.92 ) } ${ f( hy - ry * 0.42 ) }L${ f( k * rx * 0.8 ) } ${ f( hy - ry * 1.5 ) }L${ f( k * rx * 0.2 ) } ${ f( hy - ry * 0.9 ) }Z`;
    if ( P.rim ) b += `<path d="${ d }" fill="${ P.rim }" stroke="${ P.rim }" stroke-width="18" stroke-linejoin="round"/>`;
    b += `<path d="${ d }" fill="${ P.ear || P.coat }" stroke="${ P.ear || P.coat }" stroke-width="10" stroke-linejoin="round"/>`;
    if ( inner ) b += `<path d="M${ f( k * rx * 0.76 ) } ${ f( hy - ry * 0.68 ) }L${ f( k * rx * 0.73 ) } ${ f( hy - ry * 1.24 ) }L${ f( k * rx * 0.42 ) } ${ f( hy - ry * 0.92 ) }Z" fill="${ P.earIn }"/>`;
  }
  return b;
}
// eyes, nose, mouth and whiskers around (0, y)
function catFace( P, y, closed ) {
  const w = 31;
  let b = closed
    ? `<path d="M${ - w - 12 } ${ y - 2 }q12 10 24 0M${ w - 12 } ${ y - 2 }q12 10 24 0" fill="none" stroke="${ P.line }" stroke-width="4" stroke-linecap="round"/>`
    : [ - w, w ].map( ( x ) => `<ellipse cx="${ x }" cy="${ y }" rx="11" ry="12.5" fill="${ P.eye }"/><ellipse cx="${ x }" cy="${ y }" rx="4.2" ry="10.5" fill="${ P.pupil }"/>` + ( P.glint ? `<circle cx="${ x + 3.5 }" cy="${ y - 5.5 }" r="2.4" fill="#fff" opacity="${ P.glint }"/>` : '' ) ).join( '' );
  b += `<path d="M-7 ${ y + 15 }h14l-7 9z" fill="${ P.nose }" stroke="${ P.nose }" stroke-width="2.5" stroke-linejoin="round"/>`
    + `<path d="M0 ${ y + 26 }q-8 10 -17 3M0 ${ y + 26 }q8 10 17 3" fill="none" stroke="${ P.line }" stroke-width="3.2" stroke-linecap="round"/>`;
  for ( const k of [ - 1, 1 ] ) b += `<path d="M${ k * ( w + 14 ) } ${ y + 20 }l${ k * 50 } -9M${ k * ( w + 14 ) } ${ y + 27 }l${ k * 53 } 2M${ k * ( w + 14 ) } ${ y + 34 }l${ k * 48 } 12" fill="none" stroke="${ P.whisker }" stroke-width="2.4" stroke-linecap="round" opacity="0.8"/>`;
  return b;
}
// a head seen from the front, centred on (0, -215)
function catHead( P, closed = false ) {
  let b = catEars( P, - 215, 78, 64 ) + `<ellipse cx="0" cy="-215" rx="78" ry="64" fill="${ P.coat }"${ rimmed( P ) }/>`;
  if ( P.mark ) b += P.mark;
  if ( P.muzzle ) b += `<ellipse cx="0" cy="-192" rx="43" ry="30" fill="${ P.muzzle }"/>`;
  if ( P.stripe ) b += `<path d="M-17 -273l4 21M0 -277v23M17 -273l-4 21" fill="none" stroke="${ P.stripe }" stroke-width="8" stroke-linecap="round"/>`;
  return b + catFace( P, - 222, closed );
}
// a cat sitting, seen from the front (about 310 high, its feet on y = 0)
function catSitting( P ) {
  let b = tailLine( P, 'M58 -26C128 -8 172 -62 148 -130', 30 );
  if ( P.tip ) b += `<path d="M157 -98C159 -110 155 -121 148 -130" fill="none" stroke="${ P.tip }" stroke-width="30" stroke-linecap="round"/>`;
  b += `<path d="M-82 0C-98 -72 -72 -152 -40 -178L40 -178C72 -152 98 -72 82 0Z" fill="${ P.coat }"${ rimmed( P ) }/>`;
  if ( P.belly ) b += `<path d="M-38 -4C-52 -64 -40 -126 0 -166C40 -126 52 -64 38 -4Z" fill="${ P.belly }"/>`;
  if ( P.stripe ) for ( const k of [ - 1, 1 ] ) b += `<path d="M${ k * 86 } -44q${ - k * 20 } -4 ${ - k * 30 } -15M${ k * 88 } -78q${ - k * 20 } -5 ${ - k * 29 } -17M${ k * 82 } -112q${ - k * 16 } -5 ${ - k * 24 } -15" fill="none" stroke="${ P.stripe }" stroke-width="9" stroke-linecap="round"/>`;
  b += `<path d="M0 -84V-10" stroke="${ P.shade }" stroke-width="3.5" stroke-linecap="round" opacity="0.55"/>`;
  for ( const k of [ - 1, 1 ] ) b += `<ellipse cx="${ k * 27 }" cy="-10" rx="24" ry="13" fill="${ P.paw || P.belly || P.coat }" stroke="${ P.rim || P.shade }" stroke-width="3"/>`;
  return b + catHead( P );
}
// a cat sitting with its back to us (about 265 high)
function catBack( P ) {
  let b = tailLine( P, 'M40 -24C112 -2 168 -10 186 -54', 27 );
  b += `<path d="M-76 0C-92 -70 -66 -146 -36 -170L36 -170C66 -146 92 -70 76 0Z" fill="${ P.coat }"${ rimmed( P ) }/>`;
  b += `<path d="M0 -146V-22" stroke="${ P.shade }" stroke-width="5" stroke-linecap="round" opacity="0.55"/>`;
  return b + catEars( P, - 204, 68, 56, false ) + `<ellipse cx="0" cy="-204" rx="68" ry="56" fill="${ P.coat }"${ rimmed( P ) }/>`;
}
// a cat lying like a loaf, asleep, its head to the left (about 300 wide, 150 high)
function catLoaf( P ) {
  let b = `<path d="M-150 0C-168 -72 -122 -124 -40 -126L64 -126C134 -120 166 -70 152 0Z" fill="${ P.coat }"${ rimmed( P ) }/>`;
  if ( P.patch ) b += `<path d="M34 -124C70 -120 118 -116 140 -90C156 -66 160 -40 156 -14C128 -48 76 -70 34 -124Z" fill="${ P.patch[ 0 ] }"/><path d="M-8 -125L44 -125C40 -98 16 -84 -6 -92Z" fill="${ P.patch[ 1 ] }"/>`;
  b += tailLine( P, 'M146 -20C106 6 46 2 14 -15', 24, P.patch ? P.patch[ 0 ] : null );
  for ( const k of [ - 1, 1 ] ) b += `<ellipse cx="${ - 96 + k * 26 }" cy="-9" rx="22" ry="11" fill="${ P.paw || P.coat }" stroke="${ P.rim || P.shade }" stroke-width="3"/>`;
  return b + place( - 96, 112, 0.82, catHead( P, true ) );
}
// a cat looking over the bottom edge: the top of its head and two paws
function catPeeking( P ) {
  let b = place( 0, 186, 1, catHead( P ) );
  for ( const k of [ - 1, 1 ] ) b += `<ellipse cx="${ k * 66 }" cy="-7" rx="27" ry="16" fill="${ P.paw || P.coat }" stroke="${ P.rim || P.shade }" stroke-width="3"/><path d="M${ k * 66 - 9 } -3v-9M${ k * 66 + 9 } -3v-9" stroke="${ P.rim || P.shade }" stroke-width="3" stroke-linecap="round"/>`;
  return b;
}
// a ball of wool with its loose end on the floor
const wool = ( c, shade, rim ) => `<path d="M-40 -8C-104 12 -146 -20 -200 -6C-236 4 -258 -10 -288 -4" fill="none" stroke="${ c }" stroke-width="6" stroke-linecap="round"/>`
  + `<circle cx="0" cy="-46" r="46" fill="${ c }" stroke="${ rim }" stroke-width="4"/>`
  + `<path d="M-40 -64C-14 -84 22 -84 42 -62M-46 -44C-16 -70 24 -70 46 -42M-40 -24C-12 -50 22 -50 40 -22M-18 -88C-34 -60 -30 -24 -10 -2M10 -92C-8 -62 -4 -24 18 -4" fill="none" stroke="${ shade }" stroke-width="3.5" stroke-linecap="round" opacity="0.85"/>`;
// one paw print
const pawPrint = ( x, y, s, turn, fill, opacity ) => `<g transform="translate(${ f( x ) } ${ f( y ) }) rotate(${ f( turn ) }) scale(${ g3( s ) })" fill="${ fill }" opacity="${ opacity }"><path d="M0 -4C16 -6 28 8 24 22C20 32 8 30 0 26C-8 30 -20 32 -24 22C-28 8 -16 -6 0 -4Z"/><ellipse cx="-27" cy="-14" rx="9" ry="12" transform="rotate(-22 -27 -14)"/><ellipse cx="-10" cy="-28" rx="9" ry="12.5" transform="rotate(-7 -10 -28)"/><ellipse cx="10" cy="-28" rx="9" ry="12.5" transform="rotate(7 10 -28)"/><ellipse cx="27" cy="-14" rx="9" ry="12" transform="rotate(22 27 -14)"/></g>`;
// a trail of paw prints from (x0, y0) to (x1, y1), left and right feet in turn
function pawTrail( x0, y0, x1, y1, n, fill, opacity ) {
  const dx = x1 - x0, dy = y1 - y0, len = Math.hypot( dx, dy ), turn = Math.atan2( dx, - dy ) * 180 / Math.PI;
  let b = '';
  for ( let i = 0; i < n; i ++ ) { const k = i / ( n - 1 ), side = i % 2 ? 19 : - 19; b += pawPrint( x0 + dx * k - dy / len * side, y0 + dy * k + dx / len * side, 0.62, turn, fill, opacity ); }
  return b;
}
function cats( night ) {
  const C = night
    ? { ginger: { coat: '#9C693E', rim: '#5B3B21', shade: '#6F4728', stripe: '#77491F', belly: '#BCA587', paw: '#BCA587', earIn: '#8C5F55', nose: '#A7625F', line: '#2A1C10', whisker: '#E9DCC8', eye: '#F0D774', pupil: '#231A10', tip: '#77491F' },
      tux: { coat: '#141820', rim: '#46526A', shade: '#46526A', belly: '#AEB5C0', paw: '#AEB5C0', muzzle: '#AEB5C0', earIn: '#3A3440', nose: '#A7625F', line: '#141820', whisker: '#C9D0DB', eye: '#B9D56C', pupil: '#10130F' },
      blue: { coat: '#4E596D', rim: '#2E3644', shade: '#394253' },
      calico: { coat: '#A9ADB3', rim: '#5A6170', shade: '#7F858F', patch: [ '#96633A', '#23262C' ], earIn: '#8C5F55', nose: '#A7625F', line: '#2B2E35', whisker: '#E3E6EA', eye: '#F0D774', pupil: '#231A10' },
      cream: { coat: '#A99C88', rim: '#5E5446', shade: '#7F7464', ear: '#4E4238', earIn: '#3A302A', nose: '#4E4238', line: '#3A302A', whisker: '#E6DDCC', eye: '#86B8EA', pupil: '#101820', mark: '<ellipse cx="0" cy="-200" rx="46" ry="36" fill="#6A5A4C" opacity="0.75"/>' },
      wool: [ '#7C6FA8', '#5B4F86', '#3D3460' ], print: '#AEBBD2', printOpacity: 0.085 }
    : { ginger: { coat: '#EDAC6A', rim: '#B9743A', shade: '#C98846', stripe: '#D38A45', belly: '#FBEAD2', paw: '#FBEAD2', earIn: '#F3BBA4', nose: '#D9837F', line: '#5E4027', whisker: '#7A5A3E', eye: '#6E9A4C', pupil: '#2B2A22', glint: 0.9, tip: '#D38A45' },
      tux: { coat: '#434852', rim: '#2A2E36', shade: '#2A2E36', belly: '#F6F6F3', paw: '#F6F6F3', muzzle: '#F6F6F3', earIn: '#8E828A', nose: '#D9837F', line: '#2A2E36', whisker: '#9A9FA8', eye: '#B4CC5E', pupil: '#22251E', glint: 0.9 },
      blue: { coat: '#93A0B4', rim: '#6C788C', shade: '#75829A' },
      calico: { coat: '#FAF6EE', rim: '#B9B3A8', shade: '#CFC8BB', patch: [ '#E59C58', '#514D49' ], earIn: '#F3BBA4', nose: '#D9837F', line: '#6A6258', whisker: '#A49C90', eye: '#6E9A4C', pupil: '#2B2A22' },
      cream: { coat: '#F1E5D0', rim: '#B5A58C', shade: '#CDBFA6', ear: '#8A7361', earIn: '#6E5A4B', nose: '#6E5A4B', line: '#6E5A4B', whisker: '#A39480', eye: '#5E96D2', pupil: '#1F2A36', glint: 0.9, mark: '<ellipse cx="0" cy="-200" rx="46" ry="36" fill="#A58D78" opacity="0.7"/>' },
      wool: [ '#B7A6E0', '#8F7CC4', '#7462A8' ], print: '#6F7F99', printOpacity: 0.1 };
  let b = '';
  // paw prints up both sides of the model, faint
  b += pawTrail( 262, 1236, 418, 700, 8, C.print, C.printOpacity ) + pawTrail( 1352, 1180, 1196, 620, 8, C.print, C.printOpacity );
  // along the bottom, left to right: the ginger tabby, a kitten with its back to us, the wool, the sleeping
  // three-coloured cat, the black-and-white cat, and (on a wide screen only) one looking over the edge
  b += place( 352, 1604, 1.05, catSitting( C.ginger ) );
  b += place( 566, 1603, 0.7, catBack( C.blue ) );
  b += place( 742, 1602, 0.78, wool( ...C.wool ) );
  b += place( 962, 1603, 0.9, catLoaf( C.calico ) );
  b += place( 1276, 1604, 1.1, catSitting( C.tux ), true );
  b += place( 1496, 1601, 1, catPeeking( C.cream ) );
  return svg( b );
}

fs.mkdirSync( OUT, { recursive: true } );
for ( const night of [ false, true ] ) {
  const file = path.join( OUT, 'cats' + ( night ? '_night' : '_day' ) + '.svg' ), text = cats( night );
  fs.writeFileSync( file, text );
  console.log( path.basename( file ), text.length, 'bytes' );
}
