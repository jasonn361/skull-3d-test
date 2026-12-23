// Writes the cats pictures of the "Mèo" (Cats) background: themes/cats_day.svg and themes/cats_night.svg.
// The pictures are this app's own drawings (shapes made here from a few numbers), not copies of
// anyone's artwork. Same numbers, same files: run it again after changing a colour or a shape.
//   node tools/themes/make_art.mjs [DIR]      (DIR: write them somewhere else, to look at them first)
//
// A picture is drawn on a 1600 x 1600 board and shown "cover" (css/themes.css): 0.675 of a screen pixel a
// unit on an iPad, either way up. Its middle stands in the middle of the stage, its lower edge a little
// above the stage's, so the row of view buttons does not cover the cats. An iPad's stage shows about
// x 240..1360 beside the open parts list and upright, 310..1290 beside an open card, 500..1100 between the
// two, 50..1550 with neither; a phone 430..1170. So the group keeps to x 310..1290, the cat in its box comes
// with a wide stage, and the middle stays calm above the cats: the model stands there.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const OUT = process.argv[ 2 ] ? path.resolve( process.argv[ 2 ] ) : path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '../../themes' );
const S = 1600;
const f = ( n ) => String( Math.round( n * 10 ) / 10 );
const g3 = ( n ) => String( Math.round( n * 1000 ) / 1000 );

// The cats are this app's own: plain house cats (a ginger tabby, a black-and-white one, a grey-blue kitten
// with a ball of wool, a three-coloured one asleep, a cream one with dark points) built here from curves.
// The picture has no fill of its own, so the page's two colours show through and the app's colours stay
// as they are: a soft shadow under each cat is all the floor there is.

// ---- the pieces a picture is put together from ---------------------------------------------------------
let defs = '', made = 0; // the picture's gradients and clips, gathered while it is drawn
const id = ( p ) => p + ( ++ made );
const stops = ( list ) => list.map( ( [ at, colour, alpha ] ) => `<stop offset="${ at }" stop-color="${ colour }"${ alpha === undefined ? '' : ` stop-opacity="${ alpha }"` }/>` ).join( '' );
// a colour that runs from the top of a shape to its bottom, or from a point of it outwards
const down = ( list ) => { const i = id( 'g' ); defs += `<linearGradient id="${ i }" x1="0" y1="0" x2="0" y2="1">${ stops( list ) }</linearGradient>`; return `url(#${ i })`; };
const round = ( list, cx = 0.5, cy = 0.5, r = 0.5 ) => { const i = id( 'g' ); defs += `<radialGradient id="${ i }" cx="${ cx }" cy="${ cy }" r="${ r }">${ stops( list ) }</radialGradient>`; return `url(#${ i })`; };
const hex = ( c ) => [ 1, 3, 5 ].map( ( i ) => parseInt( c.slice( i, i + 2 ), 16 ) );
const mix = ( a, b, k ) => { const A = hex( a ), B = hex( b ); return '#' + A.map( ( v, i ) => Math.round( v + ( B[ i ] - v ) * k ).toString( 16 ).padStart( 2, '0' ) ).join( '' ); };
const place = ( x, y, s, body, flip = false ) => `<g transform="translate(${ f( x ) } ${ f( y ) }) scale(${ g3( flip ? - s : s ) } ${ g3( s ) })">${ body }</g>`;
// a filled shape, what is drawn inside it (cut to its edge), and its outline on top
function part( d, fill, line, inside = '', w = 4.5 ) {
  let b = `<path d="${ d }" fill="${ fill }"/>`;
  if ( inside ) { const i = id( 'c' ); defs += `<clipPath id="${ i }"><path d="${ d }"/></clipPath>`; b += `<g clip-path="url(#${ i })">${ inside }</g>`; }
  return b + ( line ? `<path d="${ d }" fill="none" stroke="${ line }" stroke-width="${ w }" stroke-linejoin="round" stroke-linecap="round"/>` : '' );
}
const oval = ( cx, cy, rx, ry ) => `M${ f( cx - rx ) } ${ f( cy ) }a${ f( rx ) } ${ f( ry ) } 0 1 0 ${ f( rx * 2 ) } 0a${ f( rx ) } ${ f( ry ) } 0 1 0 ${ f( - rx * 2 ) } 0Z`;
// how long a path of M and C steps is (for a tail's rings and tip)
function lengthOf( d ) {
  const n = d.match( /-?\d+(\.\d+)?/g ).map( Number );
  let len = 0, x = n[ 0 ], y = n[ 1 ];
  for ( let i = 2; i + 5 < n.length; i += 6 ) {
    let px = x, py = y;
    for ( let k = 1; k <= 40; k ++ ) {
      const t = k / 40, u = 1 - t;
      const qx = u * u * u * x + 3 * u * u * t * n[ i ] + 3 * u * t * t * n[ i + 2 ] + t * t * t * n[ i + 4 ], qy = u * u * u * y + 3 * u * u * t * n[ i + 1 ] + 3 * u * t * t * n[ i + 3 ] + t * t * t * n[ i + 5 ];
      len += Math.hypot( qx - px, qy - py ); px = qx; py = qy;
    }
    x = n[ i + 4 ]; y = n[ i + 5 ];
  }
  return len;
}
// a tail: one thick round line with its outline under it, rings for a tabby, another colour at its tip
function tail( P, d, w ) {
  const len = lengthOf( d );
  let b = `<path d="${ d }" fill="none" stroke="${ P.line }" stroke-width="${ w + 9 }" stroke-linecap="round"/><path d="${ d }" fill="none" stroke="${ P.tail || P.coat }" stroke-width="${ w }" stroke-linecap="round"/>`;
  if ( P.stripe ) b += `<path d="${ d }" fill="none" stroke="${ P.stripe }" stroke-width="${ w }" stroke-dasharray="9 20" stroke-dashoffset="-16"/>`;
  if ( P.tip ) b += `<path d="${ d }" fill="none" stroke="${ P.tip }" stroke-width="${ w }" stroke-linecap="round" stroke-dasharray="${ f( len * 0.2 ) } ${ f( len * 2 ) }" stroke-dashoffset="${ f( - len * 0.8 ) }"/>`;
  return b;
}

// ---- a cat's head, seen from the front, centred on (0, 0): about 196 wide with its cheek tufts, 136 high
const HEAD = 'M0 -68C42 -68 78 -46 84 -8l13 5l-10 7l11 7l-14 5C76 46 44 66 0 66C-44 66 -76 46 -84 16l-14 -5l11 -7l-10 -7l13 -5C-78 -46 -42 -68 0 -68Z';
function eye( P, x, y, gaze ) {
  const r = 18, px = x + gaze[ 0 ], py = y + gaze[ 1 ];
  return `<circle cx="${ x }" cy="${ f( y - 1.5 ) }" r="${ r + 3 }" fill="${ P.eyeLine || P.line }"/>`
    + `<circle cx="${ x }" cy="${ y }" r="${ r }" fill="${ down( [ [ 0, P.eye ], [ 1, P.eye2 ] ] ) }"/>`
    + `<ellipse cx="${ f( px ) }" cy="${ f( py ) }" rx="10.5" ry="12.5" fill="${ P.pupil }"/>`
    + `<circle cx="${ f( px - 5.5 ) }" cy="${ f( py - 6.5 ) }" r="5.4" fill="#fff" opacity="0.95"/><circle cx="${ f( px + 6 ) }" cy="${ f( py + 6.5 ) }" r="2.6" fill="#fff" opacity="0.8"/>`;
}
// o.gaze: where it looks ( x, y, a few units ); o.closed: 'sleep' or 'smile'
function head( P, o = {} ) {
  const gaze = o.gaze || [ 0, 0 ];
  let b = '';
  [ - 1, 1 ].forEach( ( k, i ) => {
    const d = `M${ k * 80 } -22C${ k * 87 } -60 ${ k * 83 } -92 ${ k * 72 } -117C${ k * 52 } -104 ${ k * 30 } -84 ${ k * 14 } -60Z`;
    b += part( d, ( P.ears && P.ears[ i ] ) || P.ear || P.coat, P.line, `<path d="M${ k * 70 } -34C${ k * 75 } -62 ${ k * 73 } -84 ${ k * 67 } -101C${ k * 52 } -90 ${ k * 38 } -76 ${ k * 27 } -58Z" fill="${ P.earIn }"/>` );
  } );
  let inside = P.marks || '';
  if ( P.muzzle ) inside += `<ellipse cx="0" cy="34" rx="37" ry="26" fill="${ P.muzzle }"/>`;
  if ( P.stripe ) {
    inside += `<path d="M-18 -70l5 26M0 -72v28M18 -70l-5 26" fill="none" stroke="${ P.stripe }" stroke-width="7.5" stroke-linecap="round"/>`;
    for ( const k of [ - 1, 1 ] ) inside += `<path d="M${ k * 100 } -4l${ - k * 26 } 5M${ k * 100 } 12l${ - k * 22 } 0" fill="none" stroke="${ P.stripe }" stroke-width="7" stroke-linecap="round"/>`;
  }
  for ( const k of [ - 1, 1 ] ) inside += `<ellipse cx="${ k * 58 }" cy="29" rx="13" ry="7.5" fill="${ P.blush }" opacity="${ P.blushOpacity }"/>`;
  b += part( HEAD, round( [ [ 0, P.light ], [ 0.75, P.coat ], [ 1, P.coat ] ], 0.4, 0.3, 0.8 ), P.line, inside );
  if ( o.closed === 'sleep' ) b += `<path d="M-49 5q14 12 28 0M21 5q14 12 28 0" fill="none" stroke="${ P.face }" stroke-width="4" stroke-linecap="round"/>`;
  else if ( o.closed === 'smile' ) b += `<path d="M-49 9q14 -15 28 0M21 9q14 -15 28 0" fill="none" stroke="${ P.face }" stroke-width="4" stroke-linecap="round"/>`;
  else b += eye( P, - 35, 3, gaze ) + eye( P, 35, 3, gaze );
  b += `<path d="M-7 21Q0 18.5 7 21Q5 28 0 30Q-5 28 -7 21Z" fill="${ P.nose }"/>`
    + `<path d="M0 30V35M0 35Q-7 44 -15 38M0 35Q7 44 15 38" fill="none" stroke="${ P.face }" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`;
  for ( const k of [ - 1, 1 ] ) b += `<path d="M${ k * 52 } 25L${ k * 108 } 15M${ k * 54 } 32L${ k * 113 } 33M${ k * 52 } 39L${ k * 107 } 50" fill="none" stroke="${ P.whisker }" stroke-width="2.2" stroke-linecap="round" opacity="0.85"/>`;
  return b;
}
const headAt = ( P, x, y, o = {} ) => `<g transform="translate(${ x } ${ y }) rotate(${ o.tilt || 0 }) scale(${ o.size || 1 })">${ head( P, o ) }</g>`;

// ---- a cat sitting, seen from the front: about 330 high with its ears, its feet on y = 0
// o.tail: 'up' (behind it, curled at the tip) or 'round' (lying beside it, curled forward); o.tilt, o.gaze: its head;
// o.toy: something it holds under one raised paw, drawn at (70, 0)
function sitting( P, o = {} ) {
  const coat = down( [ [ 0, P.coat ], [ 1, P.shade ] ] );
  let b = o.tail === 'round' ? '' : tail( P, 'M60 -20C118 -6 156 -48 142 -98C134 -126 150 -150 170 -142', 30 );
  let inside = '';
  if ( P.bib ) inside += `<path d="M-36 -172C-56 -122 -40 -86 -17 -71L0 -56L17 -71C40 -86 56 -122 36 -172Z" fill="${ P.bib }"/>`;
  if ( P.stripe ) for ( const k of [ - 1, 1 ] ) inside += `<path d="M${ k * 104 } -46q${ - k * 26 } -2 ${ - k * 38 } -15M${ k * 106 } -80q${ - k * 26 } -4 ${ - k * 37 } -18M${ k * 98 } -114q${ - k * 20 } -5 ${ - k * 30 } -17" fill="none" stroke="${ P.stripe }" stroke-width="8.5" stroke-linecap="round"/>`;
  inside += `<ellipse cx="0" cy="-160" rx="74" ry="24" fill="${ P.line }" opacity="0.16"/>`; // the head's shadow
  b += part( 'M-40 -160C-76 -128 -102 -70 -93 -26C-88 0 -62 5 -30 5L30 5C62 5 88 0 93 -26C102 -70 76 -128 40 -160Z', coat, P.line, inside );
  for ( const k of [ - 1, 1 ] ) b += `<path d="M${ k * 93 } -30C${ k * 98 } -66 ${ k * 72 } -86 ${ k * 50 } -72" fill="none" stroke="${ P.line }" stroke-width="3.2" stroke-linecap="round" opacity="0.5"/>`;
  for ( const k of [ - 1, 1 ] ) b += part( oval( k * 66, - 4, 27, 12 ), P.sock || P.coat, P.line, '', 4 );
  // the front legs: both down, or one down and one resting on a toy
  const leg = ( k ) => {
    const d = `M${ k * 38 } -116C${ k * 41 } -72 ${ k * 42 } -38 ${ k * 42 } -13C${ k * 42 } 9 ${ k * 1.5 } 9 ${ k * 1.5 } -13C${ k * 1.5 } -42 ${ k * 1.5 } -74 ${ k * 1 } -104`;
    return `<path d="${ d }" fill="${ P.coat }"/>` + ( P.sock ? `<path d="M${ k * 42 } -30Q${ k * 22 } -39 ${ k * 1.5 } -30L${ k * 1.5 } -13C${ k * 1.5 } 9 ${ k * 42 } 9 ${ k * 42 } -13Z" fill="${ P.sock }"/>` : '' )
      + `<path d="${ d }" fill="none" stroke="${ P.line }" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>`
      + `<path d="M${ k * 15 } -1v-8M${ k * 28 } -1v-8" stroke="${ P.line }" stroke-width="2.6" stroke-linecap="round" opacity="0.7"/>`;
  };
  b += leg( - 1 );
  if ( o.toy ) {
    b += `<g transform="translate(70 0)">${ o.toy }</g>`;
    b += `<path d="M22 -112Q40 -112 60 -92" fill="none" stroke="${ P.line }" stroke-width="37" stroke-linecap="round"/><path d="M22 -112Q40 -112 60 -92" fill="none" stroke="${ P.coat }" stroke-width="28" stroke-linecap="round"/>`
      + `<path d="M62 -79l5 -8M72 -85l4 -8" stroke="${ P.line }" stroke-width="2.6" stroke-linecap="round" opacity="0.7"/>`;
  } else b += leg( 1 );
  // a little fur on its chest
  b += `<path d="M-10 -120l6 9l4 -8l4 8l6 -9" fill="none" stroke="${ P.line }" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" opacity="0.45"/>`;
  if ( o.tail === 'round' ) b += tail( P, 'M80 -24C124 -36 150 -8 116 -5C100 -4 88 -6 79 -10', 25 );
  return b + headAt( P, 0, - 212, o );
}
// ---- a cat lying like a loaf, asleep, its head to the left: about 330 wide, 190 high with its ears
function loaf( P ) {
  let inside = P.patches || '';
  inside += `<ellipse cx="-96" cy="-66" rx="84" ry="40" fill="${ P.line }" opacity="0.14"/>`; // the head's shadow
  let b = part( 'M-152 4C-176 -58 -142 -122 -62 -130L52 -132C132 -128 172 -70 154 4Z', down( [ [ 0, P.coat ], [ 1, P.shade ] ] ), P.line, inside );
  b += `<path d="M92 4C88 -42 118 -72 150 -54" fill="none" stroke="${ P.line }" stroke-width="3.2" stroke-linecap="round" opacity="0.5"/>`;
  b += tail( P, 'M150 -20C116 12 58 10 18 -8', 24 );
  for ( const k of [ - 1, 1 ] ) b += part( oval( - 94 + k * 25, - 4, 21, 10 ), P.sock || P.coat, P.line, '', 4 );
  return b + headAt( P, - 94, - 86, { closed: 'sleep', tilt: - 5, size: 0.84 } );
}
// ---- a cat looking over the bottom edge: its head and two paws
function peeking( P, o = {} ) {
  let b = headAt( P, 0, - 46, o );
  for ( const k of [ - 1, 1 ] ) b += part( oval( k * 86, - 9, 25, 14 ), P.sock || P.coat, P.line, '', 4 ) + `<path d="M${ k * 86 - 8 } -4v-9M${ k * 86 + 8 } -4v-9" stroke="${ P.line }" stroke-width="2.6" stroke-linecap="round" opacity="0.7"/>`;
  return b;
}
// ---- a cardboard box with a cat looking out of it: 208 wide at its foot, about 224 high with the cat's ears
function boxed( P, [ card, shade, line, deep ], o = {} ) {
  const H = 96; // the front's height
  let b = part( `M-100 ${ - H }L-86 ${ - H - 24 }H86L100 ${ - H }Z`, deep, line, '', 4 ); // the box's inside, seen over the front's edge
  for ( const k of [ - 1, 1 ] ) b += part( `M${ k * 100 } ${ - H }L${ k * 86 } ${ - H - 24 }L${ k * 122 } ${ - H - 8 }L${ k * 138 } ${ - H + 20 }Z`, down( [ [ 0, card ], [ 1, shade ] ] ), line, '', 4 ); // its open flaps
  b += part( `M-100 ${ - H }H100L96 0H-96Z`, down( [ [ 0, card ], [ 1, shade ] ] ), line, `<ellipse cx="0" cy="${ - H }" rx="104" ry="16" fill="${ line }" opacity="0.18"/>` + pawPrint( 0, - 34, 0.8, 0, line, 0.35 ), 4 );
  return b + `<g transform="translate(0 ${ - H })">${ peeking( P, o ) }</g>`;
}
// ---- a food bowl, its foot on y = 0: about 120 wide, 52 high
const bowl = ( [ c, shade, line ], food, inner ) => part( oval( 0, - 44, 58, 13 ), inner, line, '', 4 )
  + `<path d="M-42 -46a13 9 0 0 1 24 -6a14 9 0 0 1 25 -2a13 9 0 0 1 24 4a9 7 0 0 1 10 5Q0 -34 -42 -46Z" fill="${ food }"/>`
  + part( 'M-58 -44C-40 -30 40 -30 58 -44L49 -7C47 1 42 3 36 3H-36C-42 3 -47 1 -49 -7Z', down( [ [ 0, c ], [ 1, shade ] ] ), line, '<path d="M-16 -13C-8 -23 8 -23 14 -13C8 -4 -8 -4 -16 -13ZM12 -13L23 -21V-5Z" fill="#fff" opacity="0.55"/>', 4 );
// ---- a ball of wool (its middle on (0, -44)) with its loose end running off along the floor
function wool( [ c, shade, line ], strand ) {
  let b = strand ? `<path d="${ strand }" fill="none" stroke="${ line }" stroke-width="9" stroke-linecap="round"/><path d="${ strand }" fill="none" stroke="${ c }" stroke-width="5" stroke-linecap="round"/>` : '';
  const lines = `<path d="M-52 -66C-22 -92 22 -92 50 -64M-56 -44C-22 -74 26 -74 56 -40M-50 -22C-18 -52 22 -52 48 -18M-22 -96C-40 -64 -36 -24 -12 6M10 -98C-10 -64 -6 -22 22 4M36 -90C22 -62 26 -28 46 -8" fill="none" stroke="${ shade }" stroke-width="3.4" stroke-linecap="round" opacity="0.8"/>`;
  return b + part( oval( 0, - 44, 46, 46 ), round( [ [ 0, mix( c, '#ffffff', 0.35 ) ], [ 0.6, c ], [ 1, shade ] ], 0.36, 0.3, 0.8 ), line, lines, 4 );
}
// one paw print
const pawPrint = ( x, y, s, turn, fill, opacity ) => `<g transform="translate(${ f( x ) } ${ f( y ) }) rotate(${ f( turn ) }) scale(${ g3( s ) })" fill="${ fill }" opacity="${ opacity }"><path d="M0 -4C16 -6 28 8 24 22C20 32 8 30 0 26C-8 30 -20 32 -24 22C-28 8 -16 -6 0 -4Z"/><ellipse cx="-27" cy="-14" rx="9" ry="12" transform="rotate(-22 -27 -14)"/><ellipse cx="-10" cy="-28" rx="9" ry="12.5" transform="rotate(-7 -10 -28)"/><ellipse cx="10" cy="-28" rx="9" ry="12.5" transform="rotate(7 10 -28)"/><ellipse cx="27" cy="-14" rx="9" ry="12" transform="rotate(22 27 -14)"/></g>`;
// a trail of paw prints from (x0, y0) to (x1, y1), left and right feet in turn
function pawTrail( x0, y0, x1, y1, n, fill, opacity ) {
  const dx = x1 - x0, dy = y1 - y0, len = Math.hypot( dx, dy ), turn = Math.atan2( dx, - dy ) * 180 / Math.PI;
  let b = '';
  for ( let i = 0; i < n; i ++ ) { const k = i / ( n - 1 ), side = i % 2 ? 19 : - 19; b += pawPrint( x0 + dx * k - dy / len * side, y0 + dy * k + dx / len * side, 0.62, turn, fill, opacity ); }
  return b;
}

// ---- the picture -------------------------------------------------------------------------------------
// a cat's colours: its coat (light = where the light falls, shade = its underside, line = its outline),
// face = the lines of its mouth and closed eyes
const coat = ( c, line, more ) => ( { coat: c, light: mix( c, '#ffffff', 0.22 ), shade: mix( c, line, 0.3 ), line, face: line, ...more } );
function cats( night ) {
  defs = ''; made = 0;
  const C = night ? {
    ginger: coat( '#A9713F', '#5A3A20', { stripe: '#82512A', tip: '#82512A', bib: '#C9AE8A', sock: '#C9AE8A', muzzle: '#C9AE8A', earIn: '#96665C', nose: '#B86E69', face: '#3A2414', whisker: '#EADDC9', eye: '#C9B84E', eye2: '#F3E88E', pupil: '#231A10', blush: '#C0736C', blushOpacity: 0.3 } ),
    tux: coat( '#1D222C', '#4C5870', { light: '#2C3444', shade: '#151920', bib: '#B9C0CB', sock: '#B9C0CB', tip: '#B9C0CB', earIn: '#4A4250', nose: '#B86E69', face: '#2A303C', whisker: '#CBD2DD', eye: '#A9C456', eye2: '#E4F59A', pupil: '#10130F', eyeLine: '#0C0F14', blush: '#B86E69', blushOpacity: 0.22,
      marks: '<path d="M0 -40C9 -28 9 -6 15 8C42 14 48 42 32 64L-32 64C-48 42 -42 14 -15 8C-9 -6 -9 -28 0 -40Z" fill="#B9C0CB"/>' } ),
    kitten: coat( '#5A667E', '#2C3443', { bib: '#7E8AA0', muzzle: '#7E8AA0', earIn: '#80626C', nose: '#B07882', face: '#232A36', whisker: '#C8D0DE', eye: '#D9963E', eye2: '#FFD88E', pupil: '#1E1A14', blush: '#B07882', blushOpacity: 0.3 } ),
    calico: coat( '#B7BBC1', '#596070', { shade: '#8D929B', ears: [ '#9C683C', '#2A2E36' ], tail: '#9C683C', earIn: '#96665C', nose: '#B86E69', face: '#3A3E48', whisker: '#E4E7EB', blush: '#B86E69', blushOpacity: 0.3,
      marks: '<ellipse cx="-56" cy="-40" rx="56" ry="48" fill="#9C683C"/><ellipse cx="60" cy="-52" rx="48" ry="36" fill="#2A2E36"/>',
      patches: '<path d="M30 -140C78 -138 140 -120 170 -70L176 10L120 10C110 -50 70 -80 30 -140Z" fill="#9C683C"/><path d="M-30 -140L36 -140C40 -108 14 -86 -14 -94C-28 -104 -34 -122 -30 -140Z" fill="#2A2E36"/>' } ),
    cream: coat( '#B4A791', '#5C5244', { ear: '#56493E', sock: '#56493E', earIn: '#3F342D', nose: '#4A3E35', face: '#3F342D', whisker: '#E8DFCE', eye: '#6FA9E0', eye2: '#C6E3FF', pupil: '#101820', blush: '#A8766C', blushOpacity: 0.25 } ),
    creamMask: [ '#5E5044', 0.85 ], wool: [ '#8677B6', '#5F5390', '#3C3360' ], print: '#AEBBD2', printOpacity: 0.085,
    box: [ '#8C6A47', '#6C4F33', '#3F2D1D', '#33261A' ], food: '#7A5434', bowlIn: '#3C3360', shadow: '#05070B', shadowOpacity: 0.5,
  } : {
    ginger: coat( '#F4B46C', '#A8642E', { stripe: '#DB8A42', tip: '#DB8A42', bib: '#FFF2DE', sock: '#FFF2DE', muzzle: '#FFF2DE', earIn: '#F8C0B0', nose: '#E8837F', face: '#6A4426', whisker: '#8A6A4A', eye: '#5E9440', eye2: '#B5DA78', pupil: '#26301C', blush: '#F28E84', blushOpacity: 0.5 } ),
    tux: coat( '#4C525E', '#23272F', { light: '#6A717F', shade: '#363B45', bib: '#FBFBF8', sock: '#FBFBF8', tip: '#FBFBF8', earIn: '#A4959F', nose: '#E8837F', face: '#3A3F49', whisker: '#7C828E', eye: '#C9B338', eye2: '#F2E78C', pupil: '#22251E', eyeLine: '#1B1E24', blush: '#F28E84', blushOpacity: 0.4,
      marks: '<path d="M0 -40C9 -28 9 -6 15 8C42 14 48 42 32 64L-32 64C-48 42 -42 14 -15 8C-9 -6 -9 -28 0 -40Z" fill="#FBFBF8"/>' } ),
    kitten: coat( '#A2B0C5', '#5C6A82', { bib: '#DCE3EE', muzzle: '#DCE3EE', earIn: '#EBC0C8', nose: '#DE8A96', face: '#4C5A72', whisker: '#6E7C92', eye: '#D98E36', eye2: '#F7CD80', pupil: '#2A241C', blush: '#F09AA2', blushOpacity: 0.5 } ),
    calico: coat( '#FCF9F2', '#A29989', { shade: '#E2DBCD', ears: [ '#F0A65E', '#5A5551' ], tail: '#F0A65E', earIn: '#F8C0B0', nose: '#E8837F', face: '#6E665C', whisker: '#A49C90', blush: '#F28E84', blushOpacity: 0.45,
      marks: '<ellipse cx="-56" cy="-40" rx="56" ry="48" fill="#F0A65E"/><ellipse cx="60" cy="-52" rx="48" ry="36" fill="#5A5551"/>',
      patches: '<path d="M30 -140C78 -138 140 -120 170 -70L176 10L120 10C110 -50 70 -80 30 -140Z" fill="#F0A65E"/><path d="M-30 -140L36 -140C40 -108 14 -86 -14 -94C-28 -104 -34 -122 -30 -140Z" fill="#5A5551"/>' } ),
    cream: coat( '#F4EAD7', '#9A8870', { ear: '#8C7563', sock: '#8C7563', earIn: '#6E5A4B', nose: '#6E5A4B', face: '#6E5A4B', whisker: '#A39480', eye: '#4E8FD6', eye2: '#A9D0F5', pupil: '#1F2A36', blush: '#F0A090', blushOpacity: 0.4 } ),
    creamMask: [ '#9A826E', 0.8 ], wool: [ '#BBAAE8', '#9683CE', '#7462A8' ], print: '#6F7F99', printOpacity: 0.1,
    box: [ '#E6C59B', '#CDA474', '#8E6A43', '#8F6B45' ], food: '#B07C4F', bowlIn: '#7462A8', shadow: '#5A6A84', shadowOpacity: 0.3,
  };
  // the cream cat's dark face: strongest round its nose, fading into its coat
  C.cream.marks = `<ellipse cx="0" cy="18" rx="62" ry="52" fill="${ round( [ [ 0, C.creamMask[ 0 ], C.creamMask[ 1 ] ], [ 0.55, C.creamMask[ 0 ], C.creamMask[ 1 ] * 0.6 ], [ 1, C.creamMask[ 0 ], 0 ] ] ) }"/>`;
  let b = '';
  // paw prints up both sides of the model, faint
  b += pawTrail( 262, 1226, 418, 690, 8, C.print, C.printOpacity ) + pawTrail( 1352, 1170, 1196, 610, 8, C.print, C.printOpacity );
  // on the floor, left to right: a bowl (a wide stage only), the ginger tabby looking up at the model, the kitten
  // with its paw on the wool, the three-coloured cat asleep, the black-and-white cat, and (a wide stage only) the
  // cream one looking out of a cardboard box. Each on its own soft shadow
  const F = 1580;
  const on = ( x, s, shadow, body, flip = false ) => {
    b += shadow.map( ( [ at, half ] ) => `<ellipse cx="${ f( x + at * s ) }" cy="${ F }" rx="${ f( half * s ) }" ry="${ f( Math.min( 17, half * 0.15 ) * s + 3 ) }" fill="${ shade }"/>` ).join( '' ) + place( x, F, s, body, flip );
  };
  const shade = round( [ [ 0, C.shadow, C.shadowOpacity ], [ 0.6, C.shadow, C.shadowOpacity * 0.7 ], [ 1, C.shadow, 0 ] ] );
  on( 150, 0.8, [ [ 0, 78 ] ], bowl( C.wool, C.food, C.bowlIn ) );
  on( 410, 0.84, [ [ 20, 150 ] ], sitting( C.ginger, { tail: 'up', tilt: 5, gaze: [ 3.5, - 3.5 ] } ) );
  on( 640, 0.6, [ [ 26, 176 ] ], sitting( C.kitten, { tail: 'up', tilt: 9, gaze: [ 3, 4 ], toy: wool( C.wool, 'M30 -6C62 10 92 -12 122 -2C134 2 142 0 150 -3' ) } ) );
  on( 922, 0.74, [ [ - 4, 196 ] ], loaf( C.calico ) );
  on( 1192, 0.87, [ [ - 18, 152 ] ], sitting( C.tux, { tail: 'round', tilt: 5, gaze: [ 3.5, - 3.5 ] } ), true );
  on( 1470, 0.62, [ [ 0, 142 ] ], boxed( C.cream, C.box, { gaze: [ - 3, - 2 ] } ) );
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${ S } ${ S }" width="${ S }" height="${ S }" preserveAspectRatio="xMidYMax slice"><defs>${ defs }</defs>${ b }</svg>\n`;
}

fs.mkdirSync( OUT, { recursive: true } );
for ( const night of [ false, true ] ) {
  const file = path.join( OUT, 'cats' + ( night ? '_night' : '_day' ) + '.svg' ), text = cats( night );
  fs.writeFileSync( file, text );
  console.log( path.basename( file ), text.length, 'bytes' );
}
