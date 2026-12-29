// Ink outlines drawn from what is on screen (2026-12-14), in place of the inverted-hull outline.
//
// The hull outline of a part was depth-tested, so it went missing wherever another part touched
// or overlapped it (a joint, a tooth in its socket, two bones side by side): the line lay inside
// the neighbour. Here the parts are first drawn into a small off-screen picture that holds, per
// pixel, WHICH part is nearest and HOW FAR it is; one full-screen pass then inks every pixel that
// lies next to another part, next to the background, or behind a nearer fold of the same part.
// So a line is there wherever two parts meet on screen, whatever touches what.
//
// The same pass draws the creases inside a part (grooves and ridges: where its surface bends
// sharply), as fine lines along the middle of the bend; teeth, whose models are fine, from a
// gentler bend than bones, whose coarse facets would otherwise show. Seen from far away these
// lines fade out.
//
// The line is drawn like a pen line, not a constant-width stroke:
//   - outer contours and edges with a real gap behind them are heavy, contact lines between two
//     parts are medium, a fold of a part over itself is fine and tapers out where the fold ends;
//   - a line is heavier on the side away from the light (the classic inking rule);
//   - its weight swells and thins a little along its length (noise fixed to the model, so it
//     does not crawl while the model turns).
// The line lies on the farther side of an edge, as the hull's did, with a soft edge of about one
// pixel on both sides.
//
// Nerves and vessels (2026-12-22, asked: the thin branches looked nearly black, "red and blue
// should stay readable"): the line of a part is up to 1.2 mm of the model wide, and most of these
// are thinner than that, so the line beside a thin branch and the soft edge on it left nothing of
// its colour. Their line now follows how wide the strand is on screen where the line would lie:
// a strand a few lines wide is drawn as every other part is, a thinner one takes a finer line,
// and under about one and a half lines it takes none and keeps its colour. Nothing else changes:
// the strands are told from the other parts by a number of their own in the off-screen picture
// (ID_FRAG_STRAND), and while no strand is on screen the shaders are the ones every view had
// before, to the letter; the strands' own are made from them (fit) and used only while one is shown.
//
// Cost: the parts are drawn once more with a trivial shader (the hulls, which this replaces,
// cost the same), plus one full-screen pass of 8 to 16 texture reads per pixel.
import * as THREE from 'three';
import { shared, PLACE_GLSL, posed, POSE } from './cel-material.js';
import { InkMask } from './ink-mask.js';

export const HULL_LAYER = 1; // the hull outlines: drawn only while the ink pass is off
export const ID_LAYER = 2;   // the parts' surfaces, for the off-screen picture
// the bend (groove, ridge) from which a tooth's surface takes an on-screen crease line
const TOOTH_CREASE = [ 0.3, 0.8 ];
const CREASE_OFF = 99;   // the bend at which none is wanted

const ID_VERT = /* glsl */`
varying float vZ;
void main() {
  vec4 mv = modelViewMatrix * vec4( position, 1.0 );
  vZ = - mv.z;
  gl_Position = projectionMatrix * mv;
}`;

// the same for the parts drawn as one batch (2026-12-21, see _makeBatch): the part's number and
// its place come from the batch's own tables; the place is the part's model-view matrix, made on
// the CPU as three makes it for a part drawn on its own, so the picture is the same to the pixel
const ID_VERT_BATCH = /* glsl */`
varying float vZ;
#include <batching_pars_vertex>
varying float vId;
void main() {
  #include <batching_vertex>
  vId = getBatchingColor( getIndirectIndex( gl_DrawID ) ).r;
  vec4 mv = batchingMatrix * vec4( position, 1.0 );
  vZ = - mv.z;
  gl_Position = projectionMatrix * mv;
}`;

// r: the part (its number / 255, 128 added on a tooth; 1 = background), gba: the distance from the camera / uFar, 24 bits
const ID_FRAG = /* glsl */`
// edge-ink
uniform float uId;
uniform float uFar;
varying float vZ;
void main() {
  float v = clamp( vZ / uFar, 0.0, 0.999999 );
  vec3 e = fract( v * vec3( 1.0, 255.0, 65025.0 ) );
  e.xy -= e.yz / 255.0;
  gl_FragColor = vec4( uId, e );
}`;
const ID_FRAG_BATCH = ID_FRAG.replace( '// edge-ink', '// ink-batch' ).replace( 'uniform float uId;', 'varying float vId;' ).replace( 'vec4( uId, e )', 'vec4( vId, e )' );

// A nerve or a vessel (a strand). r: 127 / 255, the one number no other part has (the others have
// 0 to 126, and 128 to 254 on a tooth), so the ink pass knows a strand wherever it reads one and
// the other parts' pixels stay as they were. g: the strand's own number (0 to 126) and, above it,
// the top bit of its distance; ba: the rest of the distance. The distance is written as its
// logarithm, 17 bits over STRAND_OCT octaves from STRAND_Z0: a step of 0.007 % of the distance
// at any distance (the 24 bits of the others' reach further than the 16 left here would).
const STRAND_Z0 = 0.002, STRAND_OCT = 13.5;
const STRAND_GLSL = /* glsl */`
vec4 strandOut( float num, float z ) {
  float q = floor( clamp( log2( max( z, ${ STRAND_Z0.toFixed( 4 ) } ) / ${ STRAND_Z0.toFixed( 4 ) } ) / ${ STRAND_OCT.toFixed( 2 ) }, 0.0, 1.0 ) * 131071.0 + 0.5 );
  float hi = floor( q / 65536.0 ), mid = floor( ( q - hi * 65536.0 ) / 256.0 );
  return vec4( 127.0, num + hi * 128.0, mid, q - hi * 65536.0 - mid * 256.0 ) / 255.0;
}`;
// The same, for a shader that draws the parts' colours and this map in one go (js/once.js): id and num as the parts' materials for the map have them, z: how far
export const MAP_GLSL = /* glsl */`
uniform float uFar;
${ STRAND_GLSL }
vec4 mapOut( float id, float num, float z ) {
  if ( abs( id - 127.0 / 255.0 ) < 0.002 ) return strandOut( floor( num + 0.5 ), z );
  float v = clamp( z / uFar, 0.0, 0.999999 );
  vec3 e = fract( v * vec3( 1.0, 255.0, 65025.0 ) );
  e.xy -= e.yz / 255.0;
  return vec4( id, e );
}
`;
const ID_FRAG_STRAND = /* glsl */`
// edge-ink
uniform float uNum;
varying float vZ;
${ STRAND_GLSL }
void main() {
  gl_FragColor = strandOut( uNum, vZ );
}`;
// the batch draws every part with one shader: with a strand among them, it knows one by its
// number there too (the strand's own number comes beside it in the batch's table)
const ID_VERT_BATCH_STRAND = fit( 'batch', ID_VERT_BATCH, [
  [ 'varying float vId;\n', 'varying float vId;\nvarying float vNum;\n' ],
  [ '  vId = getBatchingColor( getIndirectIndex( gl_DrawID ) ).r;\n', '  vec4 idOf = getBatchingColor( getIndirectIndex( gl_DrawID ) );\n  vId = idOf.r;\n  vNum = idOf.g;\n' ],
] );
const ID_FRAG_BATCH_STRAND = fit( 'batch', ID_FRAG_BATCH, [
  [ 'varying float vId;\n', 'varying float vId;\nvarying float vNum;\n' + STRAND_GLSL + '\n' ],
  [ 'void main() {\n', 'void main() {\n  if ( abs( vId - 127.0 / 255.0 ) < 0.002 ) { gl_FragColor = strandOut( floor( vNum + 0.5 ), vZ ); return; }\n' ],
] );

// the same for the parts drawn together (js/together.js): the part's number and its place come from the table of places,
// the number after the matrix. (Never as a "flat varying": js/together.js, its rules for shaders.)
const ID_VERT_TOGETHER = /* glsl */`
attribute vec4 color;
varying float vZ;
${ PLACE_GLSL }
varying float vId;
void main() {
  ivec2 at = partAt( color.r );
  vec4 numbers = texelFetch( uPlaces, at + ivec2( 3, 0 ), 0 );
  vId = numbers.x;
  vec4 mv = placeOf( at ) * vec4( position, 1.0 );
  vZ = - mv.z;
  gl_Position = projectionMatrix * mv;
}`;
const ID_FRAG_TOGETHER = ID_FRAG_BATCH.replace( '// ink-batch', '// drawn-together' );
const ID_VERT_TOGETHER_STRAND = fit( 'together', ID_VERT_TOGETHER, [
  [ 'varying float vId;\n', 'varying float vId;\nvarying float vNum;\n' ],
  [ '  vId = numbers.x;\n', '  vId = numbers.x;\n  vNum = numbers.y;\n' ],
] );
const ID_FRAG_TOGETHER_STRAND = ID_FRAG_BATCH_STRAND && ID_FRAG_BATCH_STRAND.replace( '// ink-batch', '// drawn-together' );

// a shader made from another by putting new text for old: null when a piece is no longer there
// (the shader it is made from was changed), and the strands are then drawn as any other part
function fit( what, src, swaps ) {
  if ( src === null ) return null;
  for ( const [ a, b ] of swaps ) {
    if ( src.split( a ).length !== 2 ) { console.error( 'edge-ink: the strands\' ' + what + ' shader no longer fits the one it is made from: ' + a.trim().slice( 0, 60 ) ); return null; }
    src = src.replace( a, () => b );
  }
  return src;
}

// (2026-12-21) from this many parts on, the off-screen picture draws them as one batch: one draw
// for all of them in place of one per part (the whole body, every layer: 833 parts, which cost
// about as much again as the frame itself in the browser's own work)
const BATCH_FROM = 64;
// a part that came, went or changed its level of detail: the batch is made again once the
// parts have stayed the same this long (until then, the parts not in it are drawn one by one)
const BATCH_WAIT_MS = 600;
const noRaycast = () => {};

// (2026-12-23, speed) The ink pass is drawn only where a line can be: on the squares of a grid that
// lie within the line's reach of a part on screen (ink-mask.js), not on every pixel of the picture.
const MASK_TILE = 16;        // the side of a square, device pixels
const MASK_WHOLE = 0.92;     // from this share of the squares on: the whole screen, as before
const MASK_REST = 6;         // and the squares are not worked out again for this many frames

const INK_VERT = /* glsl */`
void main() {
  gl_Position = vec4( position.xy, 0.0, 1.0 );
}`;

// the eight directions of a ring; the last four are opposite the first four
const RING = [ [ 1, 0 ], [ 0.7071, 0.7071 ], [ 0, 1 ], [ - 0.7071, 0.7071 ], [ - 1, 0 ], [ - 0.7071, - 0.7071 ], [ 0, - 1 ], [ 0.7071, - 0.7071 ] ];

// What a point of the map says of a strand (ID_FRAG_STRAND)
const STRAND_READ = /* glsl */`
bool strand( vec4 s ) { return abs( s.r - 127.0 / 255.0 ) < 0.002; }
// which part it is: its number, and for a strand (they all share one number) 2 + its own number among them, so a strand is known by 2 and more
float partOf( vec4 s ) { return strand( s ) ? 2.0 + mod( floor( s.g * 255.0 + 0.5 ), 128.0 ) : s.r; }
uniform vec4 uStrandW;    // xy: a read at radius r draws the line of a strand from x * r wide (none) to y * r wide (in full); zw: the same for the ink on the strand itself, times the inner radius
float capOf( float rOut, float rIn ) { return max( uStrandW.y * rOut, uStrandW.w * rIn ); }   // (a width over this one is as good as any)
`;

// Written so that a phone's or tablet's graphics chip is quick with it (2026-12-29, speed): no lists of its own ("vec4 s[ 8 ]") and none of numbers
// that never change ("const vec2 D[ 8 ]"), for such a chip may keep them in its slow memory, for every point of the picture anew. The eight reads of a
// ring stand in two packs of four, a read and the one opposite it in the same place of each; what depends on the ring alone comes from the page (_rings).
// STRANDS (INK_FRAG_STRAND): while a nerve or a vessel (a strand) is on screen. They are read by their own number and distance (ID_FRAG_STRAND),
// and their line is weighed by their width (WIDE_FRAG): a strand takes part with a weight that follows its width on screen, the line it draws on what
// lies behind or beside it by the width of the strand where the read met it; the ink it takes on itself, from what it lies on or in front of, by its
// own width at the pixel. The line of a nearer part across a strand is drawn in full, as on any part, unless that part is only what the strand lies
// on, rising on one side of it (a vessel on the slope of a bone).
const INK_FRAG = /* glsl */`
// edge-ink
uniform sampler2D tId;
uniform vec2 uTexel;      // 1 / size of the picture, device pixels
uniform float uPx;        // device pixels per CSS pixel
uniform float uFar;
uniform float uTanPx;     // size of one device pixel at distance 1
uniform float uReach;     // reach of a heavy line, CSS pixels (uR, less when zoomed far out)
uniform vec4 uRing[ 16 ]; // the reads of the outer ring and of the inner one. xy: the step, device pixels, z: its length, w: how heavy a line is towards it
uniform vec2 uLeast;      // the shortest step of each ring
uniform float uK;         // strength (alpha) of the ink
uniform vec3 uInk;
uniform mat4 uProjInv;
uniform mat4 uCamWorld;
uniform float uWobble;    // how much a line's weight varies along its length (0 = none)
uniform float uCreaseR;   // span over which the bend of a surface is measured, CSS pixels
uniform vec2 uGroove;     // bend (tangent) from which a groove inside a part takes a line (x: bones, y: teeth)
uniform vec2 uRidge;      // the same for a ridge
uniform vec2 uCreaseMm;   // and at most this much of the model, millimetres (x: bones, y: teeth)
uniform float uCrease;    // strength of those lines (0 = none)
uniform float uFine;      // how narrow they are (share of the groove's width)

vec4 tap( vec2 uv ) { return textureLod( tId, uv, 0.0 ); }
// a read of any part but a strand: how far it is
float dist( vec4 s ) { return dot( s.gba, vec3( 1.0, 1.0 / 255.0, 1.0 / 65025.0 ) ) * uFar; }
float most4( vec4 v ) { return max( max( v.x, v.y ), max( v.z, v.w ) ); }
float least4( vec4 v ) { return min( min( v.x, v.y ), min( v.z, v.w ) ); }

float hash( vec3 p ) {
  p = fract( p * 0.3183099 + vec3( 0.71, 0.113, 0.419 ) );
  p *= 17.0;
  return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) );
}
float vnoise( vec3 x ) {
  vec3 i = floor( x ), f = fract( x );
  f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( mix( hash( i ), hash( i + vec3( 1, 0, 0 ) ), f.x ), mix( hash( i + vec3( 0, 1, 0 ) ), hash( i + vec3( 1, 1, 0 ) ), f.x ), f.y ),
    mix( mix( hash( i + vec3( 0, 0, 1 ) ), hash( i + vec3( 1, 0, 1 ) ), f.x ), mix( hash( i + vec3( 0, 1, 1 ) ), hash( i + vec3( 1, 1, 1 ) ), f.x ), f.y ), f.z );
}

#ifdef STRANDS
uniform float uStrand;    // 1: the line of a strand follows its width on screen, 0: as any other part's
uniform sampler2D tWide;  // how wide each strand is on screen (WIDE_FRAG)
uniform bool uFour;       // a number for every four points of the picture
${ STRAND_READ }
// a read of a strand: how far it is
float distStrand( vec4 s ) {
  vec3 b = floor( s.gba * 255.0 + 0.5 );
  return ${ STRAND_Z0.toFixed( 4 ) } * exp2( ( floor( b.x / 128.0 ) * 65536.0 + b.y * 256.0 + b.z ) * ${ ( STRAND_OCT / 131071 ).toExponential( 9 ) } );
}
float gCap;
vec2 gInW;                // the widths between which a strand takes ink on itself
float gWC = 0.0;          // the width of the strand at the pixel
// How wide the strand p is at uv, a point of it. (Where two strands meet, the four points that share a number may be of both: then what the points
// beside them say of this one; it is but a point wide where they do not know it either)
float wideAt( ivec2 at, float p ) {
  vec2 w = texelFetch( tWide, clamp( at, ivec2( 0 ), textureSize( tWide, 0 ) - 1 ), 0 ).rg;
  return abs( w.g * 255.0 + 2.0 - p ) < 0.5 ? w.r * gCap : 0.0;
}
float wide( vec2 uv, float p ) {
  if ( ! uFour ) return textureLod( tWide, uv, 0.0 ).r * gCap;
  ivec2 at = ivec2( uv / uTexel ), four = at >> 1, by = 2 * ( at & 1 ) - 1;
  float w = wideAt( four, p );
  return w > 0.0 ? w : max( max( wideAt( four + ivec2( by.x, 0 ), p ), wideAt( four + ivec2( 0, by.y ), p ) ), wideAt( four + by, p ) );
}
#endif

// One ring of 8 reads at radius r (device pixels) round the pixel uv (part idc, distance zc); from: where its steps begin in uRing.
// x: ink from edges whose near side is elsewhere (this pixel is the farther side, or level with
// it), each read weighted by w; y: reads that found a farther part (this pixel is the near side);
// z: 1 when every read is the same part. near: the nearest surface found (xy: its place on
// screen, z: its distance). za, zb: the distances read, the first four and those opposite them.
vec3 ring( vec2 uv, float idc, float zc, int from, float r, float least, float heavyK, inout vec3 near, out vec4 za, out vec4 zb ) {
  vec4 s0 = tap( uv + uRing[ from ].xy * uTexel ), s1 = tap( uv + uRing[ from + 1 ].xy * uTexel ), s2 = tap( uv + uRing[ from + 2 ].xy * uTexel ), s3 = tap( uv + uRing[ from + 3 ].xy * uTexel ),
    s4 = tap( uv + uRing[ from + 4 ].xy * uTexel ), s5 = tap( uv + uRing[ from + 5 ].xy * uTexel ), s6 = tap( uv + uRing[ from + 6 ].xy * uTexel ), s7 = tap( uv + uRing[ from + 7 ].xy * uTexel );
  vec4 pa = vec4( s0.r, s1.r, s2.r, s3.r ), pb = vec4( s4.r, s5.r, s6.r, s7.r );
  za = vec4( dist( s0 ), dist( s1 ), dist( s2 ), dist( s3 ) ); zb = vec4( dist( s4 ), dist( s5 ), dist( s6 ), dist( s7 ) );
#ifdef STRANDS
  // (read as any other part first: most pixels have no strand near them)
  vec4 ma = abs( pa - 127.0 / 255.0 ), mb = abs( pb - 127.0 / 255.0 );
  if ( least4( min( ma, mb ) ) < 0.002 ) {
    if ( ma.x < 0.002 ) { pa.x = partOf( s0 ); za.x = distStrand( s0 ); }
    if ( ma.y < 0.002 ) { pa.y = partOf( s1 ); za.y = distStrand( s1 ); }
    if ( ma.z < 0.002 ) { pa.z = partOf( s2 ); za.z = distStrand( s2 ); }
    if ( ma.w < 0.002 ) { pa.w = partOf( s3 ); za.w = distStrand( s3 ); }
    if ( mb.x < 0.002 ) { pb.x = partOf( s4 ); zb.x = distStrand( s4 ); }
    if ( mb.y < 0.002 ) { pb.y = partOf( s5 ); zb.y = distStrand( s5 ); }
    if ( mb.z < 0.002 ) { pb.z = partOf( s6 ); zb.z = distStrand( s6 ); }
    if ( mb.w < 0.002 ) { pb.w = partOf( s7 ); zb.w = distStrand( s7 ); }
  }
#endif
  // (most pixels by far: the same part all round, and nothing of it stands so much as a step before this one)
  float front = min( zc, least4( min( za, zb ) ) );
  if ( most4( max( abs( pa - idc ), abs( pb - idc ) ) ) <= 0.002 && zc - front <= 1.6 * front * uTanPx * least ) return vec3( 0.0, 0.0, 1.0 );
  float ink = 0.0, nearSide = 0.0, same = 1.0;
#ifdef STRANDS
  bool sc = uStrand > 0.0 && idc >= 2.0;
#endif
  vec4 qa = pa, qb = pb, ya = za, yb = zb;
  for ( int i = 0; i < 8; i ++ ) {
    // this read and the one opposite it; then the packs move on by one
    float p = qa.x, z = ya.x, pj = qb.x, zj = yb.x;
    qa = vec4( qa.yzw, pj ); qb = vec4( qb.yzw, p ); ya = vec4( ya.yzw, zj ); yb = vec4( yb.yzw, z );
    vec4 way = uRing[ from + i ];
    float dz = zc - z;                                 // > 0: that surface is nearer than this pixel
    float foot = min( zc, z ) * uTanPx * way.z;        // what the step spans on the model
    float h = 0.0, heavy = 0.0;
#ifdef STRANDS
    bool st = uStrand > 0.0 && p >= 2.0;
    float nearK = 1.0;
#endif
    if ( abs( p - idc ) > 0.002 ) {
      same = 0.0;
      // another part (or the background): the far side takes the line; level with each other
      // (two parts in contact), both sides take a lighter one
      float farSide = smoothstep( 0.6 * foot, 1.4 * foot, dz );
      float level = 1.0 - smoothstep( 0.6 * foot, 1.4 * foot, abs( dz ) );
#ifdef STRANDS
      if ( st || sc ) {
        float kT = 1.0, kC = 1.0;
        if ( st ) kT = smoothstep( uStrandW.x * r, uStrandW.y * r, wide( uv + way.xy * uTexel, p ) );
        if ( sc && dz < 1.4 * foot ) kC = smoothstep( gInW.x, gInW.y, gWC );   // (level with it or in front of it)
        if ( sc && farSide > 0.0 ) {
          // the edge of something in front of the strand, or only what the strand lies on, rising
          // on this side? The second when the same part shows again right across the strand and
          // the strand is in front of the line between the two
          vec2 b = floor( - way.xy / way.z * ( 1.5 * gWC + 2.0 ) + 0.5 );
          vec4 sb = tap( uv + b * uTexel );
          if ( abs( partOf( sb ) - p ) <= 0.002 ) {
            float lb = length( b ), zb2 = strand( sb ) ? distStrand( sb ) : dist( sb );
            farSide *= 1.0 - smoothstep( - 0.6 * foot, - 0.2 * foot, ( z * lb + zb2 * way.z ) / ( way.z + lb ) - zc );
          }
        }
        farSide *= kT;
        level *= min( kT, kC );
        nearK = min( kT, kC );
      }
      nearSide += smoothstep( 0.6 * foot, 1.4 * foot, - dz ) * nearK;
#else
      nearSide += smoothstep( 0.6 * foot, 1.4 * foot, - dz );
#endif
      h = max( farSide, 0.62 * level );
      heavy = farSide * smoothstep( 2.0 * foot, 8.0 * foot, dz );
    } else {
      // the same part: a real step (a fold in front of this pixel), not a slope and not a
      // valley: the surface goes on smoothly on the other side of the pixel
      float step_ = smoothstep( 1.6 * foot, 3.2 * foot, dz );
      float goesOn = abs( pj - idc ) > 0.002 ? 0.0 : 1.0 - smoothstep( 0.35 * dz, 0.6 * dz, abs( zj - zc ) );
      h = step_ * goesOn;
#ifdef STRANDS
      // (a strand that passes in front of itself: by the width of the nearer stretch)
      if ( st && h > 0.0 ) h *= smoothstep( uStrandW.x * r, uStrandW.y * r, wide( uv + way.xy * uTexel, p ) );
#endif
      heavy = h * smoothstep( 6.0 * foot, 20.0 * foot, dz ) * 0.6;
    }
    // (heavier on the side away from the light)
    ink += h * mix( 1.0, mix( 0.3, 1.0, heavy ) * way.w, heavyK );
    if ( h > 0.01 && z < near.z ) near = vec3( uv + way.xy * uTexel, z );
  }
  return vec3( ink, nearSide, same );
}

// How much the surface bends across the pixel along d, from the reads rc away on both sides (a: its slope towards the one, b: its slope away from the
// other, as tangents; t: the tangent of the bend between them, > 0 in a groove, < 0 on a ridge). A flat or evenly sloping surface does not bend,
// however steep. x: how much of a line that gives, y: the slope from the one to the other, z: the bend
vec3 bendAt( vec2 uv, float idc, float zc, vec2 d, float rc, float groove, float ridge ) {
  vec2 st = floor( d * rc + 0.5 );
  vec4 s1 = tap( uv + st * uTexel ), s2 = tap( uv + floor( - d * rc + 0.5 ) * uTexel );
  if ( abs( s1.r - idc ) > 0.002 || abs( s2.r - idc ) > 0.002 ) return vec3( 0.0, 0.0, 1.0 );
  float foot = zc * uTanPx * length( st ), z1 = dist( s1 ), z2 = dist( s2 );
  float a = ( zc - z1 ) / foot, b = ( z2 - zc ) / foot, t = ( a - b ) / max( 1.0 + a * b, 0.08 );
  return vec3( max( smoothstep( groove, groove * 1.8, t ), 0.85 * smoothstep( ridge, ridge * 1.8, - t ) ), ( z2 - z1 ) / ( 2.0 * foot ), max( abs( a - b ), 1e-4 ) );
}

void main() {
  vec2 uv = gl_FragCoord.xy * uTexel;
  vec4 c = tap( uv );
  float idc = c.r, zc = dist( c ), pc = idc;           // (pc: the part's number again, but a strand's own)
  float rOut = max( uReach * uPx, 1.0 ), rIn = max( rOut * 0.5, 1.0 );
#ifdef STRANDS
  gInW = uStrandW.zw * rIn; gCap = capOf( rOut, rIn );
  if ( strand( c ) ) { pc = partOf( c ); zc = distStrand( c ); gWC = wide( uv, pc ); }
#endif
  vec3 near = vec3( uv, zc );
  vec4 za, zb;
  vec3 o = ring( uv, pc, zc, 0, rOut, uLeast.x, 1.0, near, za, zb );
  // Creases inside the part: how much the surface bends across this pixel, measured over a wider span (bendAt).
  // (A strand is a smooth tube: none on it)
  vec4 cr = vec4( 0.0 ), sOut = vec4( 0.0 ), bend = vec4( 1.0 );
  float crMax = 0.0;
  bool part = idc < 0.999 && uCrease > 0.0 && pc < 2.0;
  // (Such lines are off for all but detailed teeth, and then only a wall still takes one: the bottom of a cleft between two of them, or a fold.
  // Everywhere else these eight reads were in vain, half of what the pass cost on a part that fills the screen: 2 of 10 ms on an M1)
  if ( part && ( idc > 0.5 ? uGroove.y : uGroove.x ) >= ${ CREASE_OFF.toFixed( 1 ) } ) part = most4( max( abs( zc - za ), abs( zc - zb ) ) ) > 1.5 * zc * uTanPx * rOut;
  if ( part ) {
    // the span is never more than a few millimetres on the model: seen from far away a small
    // part bends as a whole across it, and its crease lines fade out (they come back zooming in)
    float rcCss = min( uCreaseR, ( idc > 0.5 ? uCreaseMm.y : uCreaseMm.x ) * 0.001 / ( zc * uTanPx * uPx ) );
    float fade = smoothstep( 1.8, 3.6, rcCss );
    float rc = max( rcCss * uPx, 2.0 );
    // (teeth, whose models are fine and smooth, take a line from a gentler bend than bones,
    // whose coarse facets would show)
    float groove = idc > 0.5 ? uGroove.y : uGroove.x, ridge = idc > 0.5 ? uRidge.y : uRidge.x;
    vec3 b0 = bendAt( uv, idc, zc, vec2( 1.0, 0.0 ), rc, groove, ridge ), b1 = bendAt( uv, idc, zc, vec2( 0.7071, 0.7071 ), rc, groove, ridge ),
      b2 = bendAt( uv, idc, zc, vec2( 0.0, 1.0 ), rc, groove, ridge ), b3 = bendAt( uv, idc, zc, vec2( - 0.7071, 0.7071 ), rc, groove, ridge );
    cr = fade * vec4( b0.x, b1.x, b2.x, b3.x ); sOut = vec4( b0.y, b1.y, b2.y, b3.y ); bend = vec4( b0.z, b1.z, b2.z, b3.z );
    crMax = most4( cr );
  }
  if ( o.z > 0.5 && crMax < 0.02 ) discard;            // nothing near: most pixels end here
  vec3 n = ring( uv, pc, zc, 8, rIn, uLeast.y, 0.0, near, za, zb );
  // the crease's line is drawn only along its middle: where the surface right at the pixel runs
  // parallel to the chord of the wide span (the bottom of the groove, the top of the ridge)
  float crease = 0.0;
  if ( crMax >= 0.02 && n.z > 0.5 ) {
    vec4 sIn = ( zb - za ) / ( 2.0 * zc * uTanPx * vec4( uRing[ 8 ].z, uRing[ 9 ].z, uRing[ 10 ].z, uRing[ 11 ].z ) );
    crease = max( 0.0, most4( cr * ( 1.0 - smoothstep( uFine, 2.0 * uFine, abs( sIn - sOut ) / bend ) ) ) );
  }
  // the weight along the line: noise fixed to the model, its grain following the zoom
  // (only the farther side of an edge and a crease take ink that goes by it)
  float swell = 1.0;
  if ( uWobble > 0.0 && near.z < uFar * 0.99 && ( o.x > 0.0 || crease > 0.0 ) ) {
    vec4 p = uProjInv * vec4( near.xy * 2.0 - 1.0, - 1.0, 1.0 );
    vec3 view = p.xyz / p.w;
    view *= near.z / max( - view.z, 1e-6 );
    vec3 world = ( uCamWorld * vec4( view, 1.0 ) ).xyz;
    float lambda = near.z * uTanPx * uPx * 46.0;       // one swell every 46 CSS pixels or so
    float lv = log2( max( lambda, 1e-6 ) ), lo = exp2( floor( lv ) );
    float v = mix( vnoise( world / lo ), vnoise( world / ( 2.0 * lo ) ), fract( lv ) );
    swell = 1.0 + uWobble * ( smoothstep( 0.2, 0.8, v ) * 2.0 - 1.0 );
  }
  float far = smoothstep( 0.55, 2.4, n.x + o.x * swell * 0.9 );
  float nearA = 0.8 * smoothstep( 0.4, 3.4, n.y );
  float a = max( max( far, nearA ), crease * uCrease * mix( 0.75, 1.0, swell * 0.5 ) ) * uK;
  if ( a < 0.004 ) discard;
  vec3 col = linearToOutputTexel( vec4( uInk, 1.0 ) ).rgb;
  gl_FragColor = vec4( col * a, a );
}`;
const INK_FRAG_STRAND = '#define STRANDS\n' + INK_FRAG;

// How wide each strand is on screen, at every point of it (a share of capOf; no strand: 0): a picture of its own beside the map, drawn on the ink
// pass's squares before that pass reads it (2026-12-28, speed). The ink pass measured this itself, for every read that met a strand anew: up to a
// hundred reads and more at a point beside one. On an Apple M1 with the whole body and every layer on that was 4 of the 14.5 ms a picture took, and
// zoomed in 22 of 34; measured once for every point it was still 2.
// uFour: in the pictures of a movement four points share a number, and beside it stands which strand's it is. (No line depends on it before a strand
// is seven points wide, close up on an iPad; the fringe of its line is up to a quarter lighter or darker here and there than in the picture that stays.)
const WIDE_FRAG = /* glsl */`
// edge-ink widths
uniform sampler2D tId;
uniform vec2 uTexel;
uniform float uPx;
uniform float uReach;
uniform bool uFour;
${ STRAND_READ }
float tap( vec2 uv ) { return partOf( textureLod( tId, uv, 0.0 ) ); }
// the four directions to look in (and their opposite ones)
vec2 way( int k ) { return k == 0 ? vec2( 1.0, 0.0 ) : k == 1 ? vec2( 0.7071, 0.7071 ) : k == 2 ? vec2( 0.0, 1.0 ) : vec2( - 0.7071, 0.7071 ); }
// Read along the eight directions from a point of it, as far as gCap, in steps of half the inner radius and then a whole one.
float gUnit, gCap, gThin;
// how far it goes on from uv in direction d (enough: no need to read further)
float along( vec2 uv, float p, vec2 d, float enough ) {
  vec2 was = vec2( 0.0 );
  float run = 0.0;
  for ( int m = 1; m <= 10; m ++ ) {
    vec2 st = floor( d * gUnit * ( m <= 6 ? 0.5 * float( m ) : float( m ) - 3.0 ) + 0.5 );
    if ( st == was ) continue;
    if ( abs( tap( uv + st * uTexel ) - p ) > 0.002 ) break;
    was = st; run = length( st );
    if ( run >= enough ) break;
  }
  return run;
}
// straight across through uv in direction d and the opposite one (most: no need to read further)
float across( vec2 uv, float p, vec2 d, float most ) {
  float len = 1.0 + along( uv, p, d, most - 1.0 );
  return len >= most ? len : len + along( uv, p, - d, most - len );
}
bool same( vec2 uv, float p, vec2 st ) { return abs( tap( uv + st * uTexel ) - p ) <= 0.002; }
// The shortest of the four ways across, evened out with the same one a point further along the strand on either side (a strand two points
// wide is one, two or three wide point by point). Under gThin it takes no line whatever the rest says: no more reads.
void main() {
  vec2 at = ( uFour ? 2.0 * floor( gl_FragCoord.xy ) + 0.5 : gl_FragCoord.xy ) * uTexel, uv = at;
  gl_FragColor = vec4( 0.0 );
  float p = tap( uv );
  // (of four: the first that is a strand's)
  if ( uFour ) {
    if ( p < 2.0 ) { uv = at + vec2( uTexel.x, 0.0 ); p = tap( uv ); }
    if ( p < 2.0 ) { uv = at + vec2( 0.0, uTexel.y ); p = tap( uv ); }
    if ( p < 2.0 ) { uv = at + uTexel; p = tap( uv ); }
  }
  if ( p < 2.0 ) return;
  float rOut = max( uReach * uPx, 1.0 ), rIn = max( rOut * 0.5, 1.0 ), whose = ( p - 2.0 ) / 255.0;
  gUnit = rIn; gCap = capOf( rOut, rIn ); gThin = min( uStrandW.x, uStrandW.z ) * rIn;
  // (well inside a wide one: no line reaches here, so nobody asks)
  if ( uFour ) {
    float r = rOut + 2.0;
    vec2 a = floor( vec2( r, - r ) + 0.5 ), b = floor( vec2( 0.7071 * r, - 0.7071 * r ) + 0.5 );
    if ( same( uv, p, vec2( a.x, 0.0 ) ) && same( uv, p, vec2( a.y, 0.0 ) ) && same( uv, p, vec2( 0.0, a.x ) ) && same( uv, p, vec2( 0.0, a.y ) )
      && same( uv, p, b.xx ) && same( uv, p, b.yy ) && same( uv, p, b.xy ) && same( uv, p, b.yx ) ) { gl_FragColor = vec4( 1.0, whose, 0.0, 1.0 ); return; }
  }
  float w = gCap; vec2 best = way( 0 );
  for ( int k = 0; k < 4; k ++ ) {
    vec2 d = way( k );
    float len = across( uv, p, d, w );
    if ( len < w ) { w = len; best = d; }
    if ( w <= gThin ) break;
  }
  if ( w > gThin && w < gCap ) {
    vec2 on = floor( vec2( - best.y, best.x ) + 0.5 );   // (a point further along the strand)
    float sum = w, n = 1.0;
    if ( same( uv, p, on ) ) { sum += across( uv + on * uTexel, p, best, gCap ); n += 1.0; }
    if ( same( uv, p, - on ) ) { sum += across( uv - on * uTexel, p, best, gCap ); n += 1.0; }
    w = sum / n;
  }
  gl_FragColor = vec4( w / gCap, whose, 0.0, 1.0 );
}`;

// the strands have their own number and line only where all three of their shaders could be made
const STRANDS = !! ( ID_VERT_BATCH_STRAND && ID_FRAG_BATCH_STRAND );

// the same sixteen numbers?
function sameNumbers( a, b ) {
  if ( a === b ) return true;
  for ( let i = 0; i < 16; i ++ ) if ( a[ i ] !== b[ i ] ) return false;
  return true;
}

export class EdgeInk {

  constructor( viewer ) {
    this.viewer = viewer;
    this.enabled = viewer.opts.ink !== false; // ink=0 in the address: the old hull outlines
    this.failed = false;
    this.far = { value: viewer.camera.far };
    this.target = this._newTarget();
    this._kept = [];   // the off-screen pictures in the sizes in use, the one used last at the end (_sized)
    this._restored = 0;
    const inkMaterial = ( fragmentShader, uniforms ) => new THREE.ShaderMaterial( {
      name: 'edgeink',
      vertexShader: INK_VERT,
      fragmentShader,
      depthTest: false,
      depthWrite: false,
      // premultiplied ink over the frame; the canvas's own alpha is written too (a line lies on
      // the page's background at the outer contour)
      blending: THREE.CustomBlending,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneMinusSrcAlphaFactor,
      uniforms,
    } );
    this.material = inkMaterial( INK_FRAG, {
      tId: { value: this.target.texture },
      uTexel: { value: new THREE.Vector2( 1, 1 ) },
      uPx: shared.uPx,
      uFar: this.far,
      uTanPx: { value: 0.001 },
      uReach: { value: 2.3 },
      uRing: { value: new Float32Array( 64 ) },
      uLeast: { value: new THREE.Vector2( 1, 1 ) },
      uCreaseR: { value: 5 },
      uGroove: { value: new THREE.Vector2( CREASE_OFF, TOOTH_CREASE[ 0 ] ) },   // bones: off, the model facets drew stray strokes
      uRidge: { value: new THREE.Vector2( CREASE_OFF, TOOTH_CREASE[ 1 ] ) },
      uCreaseMm: { value: new THREE.Vector2( 3, 1.3 ) },
      uCrease: { value: 0.9 },
      uFine: { value: 0.12 },
      uK: { value: 0.96 },
      uInk: { value: new THREE.Color() },
      uProjInv: { value: new THREE.Matrix4() },
      uCamWorld: { value: new THREE.Matrix4() },
      uWobble: { value: 0.45 },
    } );
    const g = new THREE.BufferGeometry();
    g.setAttribute( 'position', new THREE.Float32BufferAttribute( [ - 1, - 1, 0, 3, - 1, 0, - 1, 3, 0 ], 3 ) );
    // the same pass while a nerve or a vessel is on screen (the same settings: one set of uniforms)
    this.strandMaterial = this._wide = null;
    if ( STRANDS ) {
      const u = this.material.uniforms, uStrandW = { value: new THREE.Vector4( 1.5, 3.5, 4, 7 ) }, uFour = { value: false };
      this.strandMaterial = inkMaterial( INK_FRAG_STRAND, { ...u, uStrand: { value: 1 }, uStrandW, tWide: { value: null }, uFour } );
      // (how wide the strands are, drawn before that)
      const m = this._wide = new THREE.Mesh( g, new THREE.ShaderMaterial( { name: 'edgeink-widths', vertexShader: INK_VERT, fragmentShader: WIDE_FRAG, depthTest: false, depthWrite: false, blending: THREE.NoBlending,
        uniforms: { tId: u.tId, uTexel: u.uTexel, uPx: u.uPx, uReach: u.uReach, uStrandW, uFour } } ) );
      m.frustumCulled = m.matrixAutoUpdate = false;
      m.raycast = noRaycast;
      this._wideScene = new THREE.Scene(); this._wideScene.matrixWorldAutoUpdate = false; this._wideScene.add( m );
    }
    this.mesh = new THREE.Mesh( g, this.material );
    // drawn only where a line can be (inkmask=0 in the address: on the whole screen, as before)
    this.masked = viewer.opts.inkMask !== false;
    this.maskTile = MASK_TILE;
    this._whole = g;
    this._none = new THREE.BufferGeometry();   // (a triangle of no size: no point of the picture)
    this._none.setAttribute( 'position', new THREE.BufferAttribute( new Float32Array( 9 ), 3 ) );
    this._boxes = new WeakMap();
    this._maskRest = 0;
    this.lastMask = null;
    this.mesh.frustumCulled = false;
    this.mesh.raycast = () => {};
    this.mesh.renderOrder = 1; // where the hulls were: after the surfaces, before the inner lines
    this.mesh.matrixAutoUpdate = false;
    this.mesh.visible = false;
    viewer.scene.add( this.mesh );
    this._size = new THREE.Vector2();
    this._clear = new THREE.Color();
    this._swapped = [];
    // reach of a heavy line: R CSS pixels, but never more than maxMm on the model (zoomed far
    // out, the lines of small parts would run together), and never under minR
    // 2026-12-17 (asked: outlines too thick, inner lines lost zoomed out): 2.7 / 2.2 / 1.5 drew a
    // contour so heavy that, zoomed out, it ran over the thin inner lines; now it thins with the zoom (2.0 close up was a bit too thin)
    this.R = 2.4; this.maxMm = 1.2; this.minR = 1.0;
    this.thin = 0.25;                                // weight of a heavy line on its lit side (1 = the same all round)
    this._light = new THREE.Vector2( - 0.66, 0.75 ); // towards the light, on screen
    // the line of a nerve or vessel follows its width on screen (false: as any other part's, for the tests)
    this.strandLines = true;
    this.lastCalls = 0;
    this.lastTriangles = 0;
  }

  _newTarget() {
    return new THREE.WebGLRenderTarget( 1, 1, {
      minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true, stencilBuffer: false,
      generateMipmaps: false, type: THREE.UnsignedByteType, format: THREE.RGBAFormat, colorSpace: THREE.NoColorSpace,
    } );
  }

  // The reads of the ink pass's two rings (INK_FRAG: uRing), for this picture's size and light. A read lands on a whole pixel
  _rings() {
    const u = this.material.uniforms, a = u.uRing.value, f = Math.fround, out = Math.max( f( f( u.uReach.value ) * f( u.uPx.value ) ), 1 );
    let at = 0;
    for ( const r of [ out, Math.max( f( out * 0.5 ), 1 ) ] ) {
      let least = Infinity;
      for ( const [ x, y ] of RING ) {
        const sx = Math.floor( f( f( f( x ) * r ) + 0.5 ) ), sy = Math.floor( f( f( f( y ) * r ) + 0.5 ) ), long = Math.hypot( sx, sy );
        const t = Math.min( 1, Math.max( 0, x * this._light.x + y * this._light.y + 0.35 ) );   // (0: on the lit side, 1: away from the light)
        a[ at ] = sx; a[ at + 1 ] = sy; a[ at + 2 ] = long; a[ at + 3 ] = this.thin + ( 1 - this.thin ) * t * t * ( 3 - 2 * t );
        least = Math.min( least, long ); at += 4;
      }
      if ( at === 32 ) u.uLeast.value.x = least; else u.uLeast.value.y = least;
    }
  }

  // The off-screen picture in this size. Two are kept, the one at rest and the one of a movement: a change of size makes
  // such a picture anew, and every movement began and ended with one (js/picture.js, which also asks for the next
  // movement's ahead and gives back what is not needed).
  _sized( w, h ) {
    const K = this._kept, i = K.findIndex( ( t ) => t.width === w && t.height === h );
    const t = i >= 0 ? K.splice( i, 1 )[ 0 ] : K.length > 1 ? K.shift() : this._newTarget();
    if ( i < 0 ) { t.setSize( w, h ); t.wide?.setSize( w, h ); t.fours?.setSize( ( w + 1 ) >> 1, ( h + 1 ) >> 1 ); }
    K.push( t );
    return t;
  }
  // beside one of them: how wide each nerve and vessel is (made when there are some on screen). A byte for every point; four: two for every four
  _wideOf( t, four ) {
    const of = ( n ) => ( four ? ( n + 1 ) >> 1 : n );
    return t[ four ? 'fours' : 'wide' ] ||= new THREE.WebGLRenderTarget( of( t.width ), of( t.height ), {
      minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, stencilBuffer: false,
      generateMipmaps: false, type: THREE.UnsignedByteType, format: four ? THREE.RGFormat : THREE.RedFormat, colorSpace: THREE.NoColorSpace,
    } );
  }
  // the chip's texture of the map in this size (js/once.js draws into it itself)
  mapFor( w, h ) { this.sized( w, h ); return this.viewer.renderer.properties.get( this._kept.find( ( t ) => t.width === w && t.height === h ).texture ).__webglTexture; }
  sized( w, h ) {
    if ( ! this.active || this._kept.some( ( t ) => t.width === w && t.height === h ) ) return;
    if ( this._restored !== this.viewer.contextRestored ) return;   // (made again by the next picture first)
    const t = this._sized( w, h );
    this.viewer.renderer.initRenderTarget( t );
    if ( this.lastStrands ) this.viewer.renderer.initRenderTarget( this._wideOf( t, true ) );   // (asked for ahead of a movement: js/picture.js)
    if ( this._kept.includes( this.target ) ) this._sized( this.target.width, this.target.height );   // (still the one used last)
  }
  unsized( w, h ) {
    const i = this._kept.findIndex( ( t ) => t.width === w && t.height === h );
    if ( i < 0 ) return;
    const t = this._kept.splice( i, 1 )[ 0 ];
    t.dispose(); t.wide?.dispose(); t.fours?.dispose();
    if ( t === this.target ) this.target = this._newTarget();   // (nothing is drawn from it before the next picture asks for its size)
  }

  // the material that writes a part's number and distance (a part drawn on its own);
  // fine: a tooth, strand: a nerve or a vessel
  idMaterial( slot, fine, strand ) {
    if ( strand && STRANDS ) return new THREE.ShaderMaterial( {
      name: 'partid',
      vertexShader: ID_VERT,
      fragmentShader: ID_FRAG_STRAND,
      side: THREE.DoubleSide,
      uniforms: { uId: { value: 127 / 255 }, uNum: { value: slot % 127 } },
    } );
    return new THREE.ShaderMaterial( {
      name: 'partid',
      vertexShader: ID_VERT,
      fragmentShader: ID_FRAG,
      side: THREE.DoubleSide,
      uniforms: { uId: { value: ( ( slot % 127 ) + ( fine ? 128 : 0 ) ) / 255 }, uFar: this.far },
    } );
  }

  // what the parts drawn together are drawn with into the off-screen picture (js/together.js); places: their table;
  // inPoses: those that a Play bends, whose points come in poses (js/play_poses.js)
  togetherMaterial( places, inPoses = false ) {
    if ( inPoses && ! this._posedMat ) {
      const m = this._posedMat = this.togetherMaterial( places ).clone();
      m.name = 'partid-together-posed';
      m.vertexShader = posed( m.vertexShader );
      m.uniforms = { ...this._togetherMat.uniforms, uPose: POSE };
    }
    if ( ! this._togetherMat ) {
      const strands = STRANDS && ID_VERT_TOGETHER_STRAND && [ ...this.viewer.parts.values() ].some( ( p ) => p.def.layer === 'nerve' || p.def.layer === 'vessel' );   // (asked for before any part is there)
      this._togetherMat = new THREE.ShaderMaterial( {
        name: 'partid-together',
        vertexShader: strands ? ID_VERT_TOGETHER_STRAND : ID_VERT_TOGETHER,
        fragmentShader: strands ? ID_FRAG_TOGETHER_STRAND : ID_FRAG_TOGETHER,
        side: THREE.DoubleSide,
        uniforms: { uFar: this.far, uPlaces: places },
      } );
    }
    return inPoses ? this._posedMat : this._togetherMat;
  }

  // the parts as one batch (a copy of their shapes), made when there are many of them
  _makeBatch( meshes ) {
    this._dropBatch();
    let nv = 0, ni = 0;
    const list = [], skip = new Set();
    this._batchTried = meshes.length;
    for ( const m of meshes ) {
      const g = m.geometry, pos = g && g.getAttribute( 'position' );
      if ( ! pos || pos.itemSize !== 3 || pos.isInterleavedBufferAttribute ) { skip.add( m ); continue; }
      list.push( m );
      nv += pos.count; ni += g.index ? g.index.count : pos.count;
    }
    if ( list.length < BATCH_FROM ) return;
    // (with a strand among the parts, the shaders that know one)
    const strands = list.some( ( m ) => m.userData.idMat.uniforms.uNum );
    // (kept from batch to batch: a new one meant a new program at every layer switched on or off)
    const mat = ( this._batchMats ||= {} )[ strands ] ||= new THREE.ShaderMaterial( {
      name: 'partid-batch',
      vertexShader: strands ? ID_VERT_BATCH_STRAND : ID_VERT_BATCH,
      fragmentShader: strands ? ID_FRAG_BATCH_STRAND : ID_FRAG_BATCH,
      side: THREE.DoubleSide,
      uniforms: { uFar: this.far },
    } );
    const b = new THREE.BatchedMesh( list.length, nv, ni, mat );
    b.raycast = noRaycast;
    b.layers.set( ID_LAYER );
    // each part is culled and put in order here (_sortBatch) as three does for a part drawn on its
    // own: the batch's matrices are model-view ones, which three's own culling cannot read
    b.frustumCulled = false;
    b.perObjectFrustumCulled = false;
    // (three's order for parts drawn on their own: the render order, the material, the depth, the part)
    const key = { z: new Float64Array( list.length ), order: new Float64Array( list.length ), mat: new Float64Array( list.length ), id: new Float64Array( list.length ) };
    b.setCustomSort( ( items ) => items.sort( ( a, c ) => key.order[ a.index ] - key.order[ c.index ] || key.mat[ a.index ] - key.mat[ c.index ] || key.z[ a.index ] - key.z[ c.index ] || key.id[ a.index ] - key.id[ c.index ] ) );
    const byGeo = new Map(), slot = new Map(), col = new THREE.Color();
    for ( const m of list ) {
      const g = m.geometry;
      let G = byGeo.get( g );
      if ( G === undefined ) {
        const pos = g.getAttribute( 'position' );
        const c = new THREE.BufferGeometry();
        c.setAttribute( 'position', new THREE.BufferAttribute( pos.array, 3 ) );
        if ( g.index ) c.setIndex( g.index );
        else { const ix = new Uint32Array( pos.count ); for ( let i = 0; i < ix.length; i ++ ) ix[ i ] = i; c.setIndex( new THREE.BufferAttribute( ix, 1 ) ); }
        const gid = b.addGeometry( c );
        // where its points are in the batch: a shape bent by a muscle's motion is copied there
        // again whenever it changes (muscle_motion.js)
        G = { gid, pos, ver: pos.version, start: b.getGeometryRangeAt( gid ).vertexStart };
        byGeo.set( g, G );
      }
      const gid = G.gid;
      const i = b.addInstance( gid );
      // (g: a strand's own number)
      b.setColorAt( i, col.setRGB( m.userData.idMat.uniforms.uId.value, m.userData.idMat.uniforms.uNum ? m.userData.idMat.uniforms.uNum.value : 0, 0 ) );
      key.mat[ i ] = m.userData.idMat.id;
      key.id[ i ] = m.id;
      slot.set( m, { i, g, M: new THREE.Matrix4().set( 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 ), on: true } );
    }
    this._idScene = new THREE.Scene();
    this._idScene.matrixWorldAutoUpdate = false;
    this._idScene.add( b );
    b.updateMatrixWorld( true );
    this._batch = { mesh: b, slot, skip, key, byGeo, restored: this.viewer.contextRestored };
  }

  _dropBatch() {
    const B = this._batch;
    if ( ! B ) return;
    this._batch = null;
    // (not after a lost context: deleting its buffers there only draws warnings)
    if ( B.restored === this.viewer.contextRestored && ! ( this.viewer.contextLost > this.viewer.contextRestored ) ) {
      B.mesh.geometry.dispose(); B.mesh.dispose();
    }
    this._idScene = null;
  }

  // the parts to draw one by one this frame (not in the batch yet); the batch's
  // own parts are set to where and whether they are drawn
  _sortBatch( list, alone, cam ) {
    const B = this._batch, now = performance.now();
    let missing = 0;
    if ( B && B.restored !== this.viewer.contextRestored ) this._dropBatch();
    const batch = this._batch;
    const T = this._t || ( this._t = { mv: new THREE.Matrix4(), ps: new THREE.Matrix4(), fr: new THREE.Frustum(), c: new THREE.Vector4() } );
    if ( batch ) {
      for ( const s of batch.slot.values() ) s.seen = false;
      // as three's projectObject: the frustum, and the place of a part's middle on screen for the order
      T.ps.multiplyMatrices( cam.projectionMatrix, cam.matrixWorldInverse );
      T.fr.setFromProjectionMatrix( T.ps, cam.coordinateSystem, cam.reversedDepth );
    }
    for ( const m of list ) {
      const s = batch && batch.slot.get( m );
      if ( ! s && batch && batch.skip.has( m ) ) { alone.push( m ); continue; }
      if ( ! s || s.g !== m.geometry ) { missing ++; alone.push( m ); continue; }
      const G = batch.byGeo.get( s.g ), pos = s.g.getAttribute( 'position' );
      if ( pos !== G.pos || pos.count !== G.pos.count ) { missing ++; alone.push( m ); continue; }
      s.seen = true;
      if ( pos.version !== G.ver ) {
        // a muscle's motion bent it (or put it back): its points again
        G.ver = pos.version;
        const dst = batch.mesh.geometry.getAttribute( 'position' );
        dst.array.set( pos.array, G.start * 3 );
        dst.addUpdateRange( G.start * 3, pos.count * 3 );
        dst.needsUpdate = true;
      }
      if ( m.frustumCulled && ! m.intersectsFrustum( T.fr ) ) continue;
      s.seen = 2;
      T.mv.multiplyMatrices( cam.matrixWorldInverse, m.matrixWorld );
      if ( ! s.M.equals( T.mv ) ) { s.M.copy( T.mv ); batch.mesh.setMatrixAt( s.i, s.M ); }
      const g = m.geometry;
      if ( g.boundingSphere === null ) g.computeBoundingSphere();
      batch.key.z[ s.i ] = T.c.copy( g.boundingSphere.center ).applyMatrix4( m.matrixWorld ).applyMatrix4( T.ps ).z;
      batch.key.order[ s.i ] = m.renderOrder;
    }
    if ( batch ) for ( const s of batch.slot.values() ) {
      const on = s.seen === 2;
      if ( on !== s.on ) { s.on = on; batch.mesh.setVisibleAt( s.i, on ); }
      if ( ! s.seen ) missing ++; // a part that went (its copy is only kept until the batch is made again)
    }
    // the parts changed: a new batch once they have stayed the same a while
    const key = missing ? list.length + ':' + missing : '';
    if ( key !== this._batchKey ) { this._batchKey = key; this._batchSince = now; }
    // (2026-12-22: with no batch every part counted as missing, so a view under BATCH_FROM parts asked
    // for a batch, got none and asked again: a draw every 0.65 s for ever. A part is missing only from
    // a batch that exists; with none, one is wanted only for enough parts, and tried once per count.)
    const want = batch ? missing > 0 : list.length >= BATCH_FROM && this._batchTried !== list.length;
    if ( want && now - this._batchSince > BATCH_WAIT_MS && ! this._batchSoon ) {
      this._batchSoon = setTimeout( () => {
        this._batchSoon = 0;
        if ( this.failed ) return;
        try { this._makeBatch( this._live() ); }
        catch ( e ) { this._dropBatch(); this.noBatch = true; console.error( 'ink outline batch failed, drawing the parts one by one: ' + ( e && e.message ) ); }
        this._batchKey = null;
        this.viewer.requestRender();
      }, 0 );
    } else if ( want && ! this._batchSoon && ! this._batchLater ) {
      // check again after the wait, even if nothing is drawn meanwhile
      this._batchLater = setTimeout( () => { this._batchLater = 0; this.viewer.requestRender(); }, BATCH_WAIT_MS + 50 );
    }
  }

  // the parts of the off-screen picture: shown, not faded (the ID layer), all their groups shown
  _live( meshes = this._lastMeshes || [] ) {
    const out = [];
    for ( const m of meshes ) {
      if ( ! m.userData.idMat || ! m.layers.isEnabled( ID_LAYER ) ) continue;
      let on = true;
      for ( let o = m; o; o = o.parent ) if ( ! o.visible ) { on = false; break; }
      if ( on ) out.push( m );
    }
    return out;
  }

  // The box round a part's points as they are now: [ min x, y, z, max x, y, z ]. A muscle's motion
  // bends the points themselves (muscle_motion.js) and the shape's own boundingBox is not kept up
  // with that, so the box is found here, again whenever the points changed (their version, which
  // the batch above goes by too).
  _boxOf( g ) {
    const pos = g.getAttribute( 'position' );
    if ( ! pos ) return null;
    let B = this._boxes.get( g );
    if ( B === undefined ) { B = { pos: null, ver: - 1, box: new Float64Array( 6 ) }; this._boxes.set( g, B ); }
    if ( B.pos !== pos || B.ver !== pos.version ) {
      B.pos = pos; B.ver = pos.version;
      const b = B.box, a = pos.array;
      let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = - Infinity, y1 = - Infinity, z1 = - Infinity;
      if ( pos.itemSize === 3 && ! pos.isInterleavedBufferAttribute && ! pos.normalized && a instanceof Float32Array ) {
        for ( let i = 0, n = pos.count * 3; i < n; i += 3 ) {
          const x = a[ i ], y = a[ i + 1 ], z = a[ i + 2 ];
          if ( x < x0 ) x0 = x; if ( x > x1 ) x1 = x;
          if ( y < y0 ) y0 = y; if ( y > y1 ) y1 = y;
          if ( z < z0 ) z0 = z; if ( z > z1 ) z1 = z;
        }
      } else {
        for ( let i = 0; i < pos.count; i ++ ) {
          const x = pos.getX( i ), y = pos.getY( i ), z = pos.getZ( i );
          if ( x < x0 ) x0 = x; if ( x > x1 ) x1 = x;
          if ( y < y0 ) y0 = y; if ( y > y1 ) y1 = y;
          if ( z < z0 ) z0 = z; if ( z > z1 ) z1 = z;
        }
      }
      b[ 0 ] = x0; b[ 1 ] = y0; b[ 2 ] = z0; b[ 3 ] = x1; b[ 4 ] = y1; b[ 5 ] = z1;
    }
    return B.box;
  }

  // The squares the ink pass is drawn on this frame (ink-mask.js). live: the parts drawn into the
  // off-screen picture; w, h: its size. Returns how many numbers of the squares' triangles are
  // used, or - 1 for the whole screen (nearly every square taken).
  // together: the parts' order of this picture (js/together.js), order: the same one as long as nothing but the view changes (else null)
  _maskSquares( live, cam, w, h, together = null, order = null ) {
    let K = this._maskK;
    if ( ! K ) K = this._maskK = { mask: new InkMask(), pos: null, geo: null, attr: null, ps: new THREE.Matrix4(), m: new THREE.Matrix4(), restored: - 1, of: null, n: 0, box: null, at: [], who: null };
    const M = K.mask, u = this.material.uniforms;
    // how far from its pixel a read can be: the outer ring's radius, rounded to whole pixels along
    // each axis (stepOf), and one pixel more for a part's edge between the middles of two pixels
    const reach = Math.ceil( Math.max( u.uReach.value * u.uPx.value, 1 ) + 0.5 ) + 1;
    K.ps.multiplyMatrices( cam.projectionMatrix, cam.matrixWorldInverse );
    M.begin( w, h, this.maskTile, reach );
    // (the boxes and the places, side by side: 1,100 parts, and in a turn they stay the same from picture to picture)
    if ( ! order || K.of !== order ) this._maskBoxes( K, live );
    K.of = order;
    // (what is known to lie hidden behind other parts while the model moves has no line that shows)
    const none = together?.hides || null, least = none && together.seen.misses;
    let e = null;
    for ( let i = 0, k = 0; i < K.n; i ++, k += 6 ) {
      // (most parts stand where the one before stands: projection x view x that place is worked out again only for a part that stands elsewhere)
      if ( K.at[ i ] !== null ) e = K.m.multiplyMatrices( K.ps, K.at[ i ] ).elements;
      if ( none !== null && none[ K.who[ i ] ] >= least ) continue;
      M.box( e, K.box, k );
    }
    const n = M.end();
    this.lastMask = { on: M.on, all: M.all };
    // (zoomed in, the model fills the screen: the squares are then worked out only now and then)
    if ( M.on >= M.all * MASK_WHOLE ) { this._maskRest = MASK_REST; return - 1; }
    if ( K.pos !== M.pos || K.restored !== this.viewer.contextRestored ) {
      // (a geometry of the lost context is not disposed of: deleting its buffers only draws warnings)
      if ( K.geo && K.restored === this.viewer.contextRestored && ! ( this.viewer.contextLost > this.viewer.contextRestored ) ) K.geo.dispose();
      K.restored = this.viewer.contextRestored;
      K.pos = M.pos;
      K.attr = new THREE.BufferAttribute( K.pos, 3 );
      K.attr.setUsage( THREE.DynamicDrawUsage );
      K.geo = new THREE.BufferGeometry();
      K.geo.setAttribute( 'position', K.attr );
    }
    // (only the numbers used are sent to the graphics card; with no square taken, none)
    if ( n > 0 ) { K.attr.clearUpdateRanges(); K.attr.addUpdateRange( 0, n ); K.attr.needsUpdate = true; }
    K.geo.setDrawRange( 0, n / 3 );
    return n;
  }

  // The box round the points of each of these parts, its number, and where it stands (null: where the one before it stands)
  _maskBoxes( K, live ) {
    const v = this.viewer, poses = v._motionPoses;   // (a Play put together on the graphics chip: the page has the bent parts' boxes only)
    if ( ! K.box || K.box.length < live.length * 6 ) { K.box = new Float64Array( live.length * 6 ); K.who = new Uint16Array( live.length ); }
    let at = null;
    K.n = K.at.length = 0;
    for ( const mesh of live ) {
      const id = mesh.userData.partId, b = poses?.box( id ) || this._boxOf( mesh.geometry );
      if ( b === null ) continue;
      const q = mesh.matrixWorld.elements, there = at !== null && sameNumbers( q, at );
      K.box.set( b, K.n * 6 ); K.who[ K.n ] = v._slots.get( id );
      K.at.push( there ? null : mesh.matrixWorld );
      at = q; K.n ++;
    }
  }

  // the ink pass's own shape for this frame: the squares a line can be on, or the whole screen
  _setMask( live, cam, w, h, together, order ) {
    let n = - 1;
    this.lastMask = null;
    if ( this.masked && this._maskRest > 0 ) this._maskRest --;
    else if ( this.masked ) {
      try { n = this._maskSquares( live, cam, w, h, together, order ); }
      catch ( e ) { this.masked = false; console.error( 'ink outlines: drawn on the whole screen from now on: ' + ( e && e.message ) ); }
    }
    this.mesh.geometry = n < 0 ? this._whole : this._maskK.geo;
  }

  // drawn this frame? (with the Outlines setting; never with the fallback look)
  get active() {
    const v = this.viewer;
    return this.enabled && ! this.failed && v.outlines && ! v.fallback && ! ( v.contextLost > v.contextRestored );
  }

  // Before the frame itself: the off-screen picture of the parts. meshes: every surface mesh
  // drawn ([ mesh, idMaterial ] pairs are read from mesh.userData.idMat). together: the parts that are drawn together
  // this frame (js/together.js, sorted for this camera already), or null. (While only the view changes their order is the same one from
  // picture to picture, viewer._order, and so is all that follows from it here.) once( texture ): draws the parts into the map and into the
  // picture in one go (js/once.js), and returns how many draws and triangles that took
  prepass( meshes, together = null, once = null ) {
    const v = this.viewer, r = v.renderer, cam = v.camera;
    r.getDrawingBufferSize( this._size );
    const w = Math.max( 1, this._size.x ), h = Math.max( 1, this._size.y );
    // after a lost WebGL context the old picture's buffers are gone with it: a new one (the old
    // one is not disposed of: deleting buffers of the lost context only draws warnings)
    if ( this._restored !== v.contextRestored ) {
      this._restored = v.contextRestored;
      this._kept.length = 0;
      this.target = null;
    }
    if ( this.target?.width !== w || this.target.height !== h ) {
      this.target = this._sized( w, h );
      this.material.uniforms.tId.value = this.target.texture;
    }
    const u = this.material.uniforms;
    u.uTexel.value.set( 1 / w, 1 / h );
    u.uTanPx.value = 2 / ( cam.projectionMatrix.elements[ 5 ] * h );
    const px = r.getPixelRatio(), d = cam.position.distanceTo( v.controls.target );
    u.uReach.value = Math.min( this.R, Math.max( this.minR, this.maxMm * 0.001 / ( d * u.uTanPx.value * px ) ) );
    // the teeth's on-screen creases only on the detailed level (2026-12-17): on a light tooth its
    // facets drew stray strokes; there the teeth's lines are the detailed teeth's, baked (inner-lines.js)
    const fineTeeth = v.level === 'full' || ! v.section.bakedLinesUrl;
    u.uGroove.value.y = fineTeeth ? TOOTH_CREASE[ 0 ] : CREASE_OFF;
    u.uRidge.value.y = fineTeeth ? TOOTH_CREASE[ 1 ] : CREASE_OFF;
    cam.updateMatrixWorld();
    u.uProjInv.value.copy( cam.projectionMatrixInverse );
    u.uCamWorld.value.copy( cam.matrixWorld );
    const l = shared.uLightDir.value;
    this._light.set( l.x, l.y ).normalize();
    this._rings();
    this.far.value = cam.far;
    const swapped = this._swapped;
    swapped.length = 0;
    this._lastMeshes = meshes;
    if ( ! together ) v.scene.updateMatrixWorld();
    const order = together ? v._order : null, same = !! order && order === this._of, alone = this._alone || ( this._alone = [] );
    this._of = order;
    const live = same ? this._liveNow : this._liveNow = this._live( meshes );
    // a nerve or a vessel on screen: the ink pass that knows one (the same pass as ever otherwise)
    const strands = same ? this.lastStrands : this.strandMaterial !== null && live.some( ( m ) => m.userData.idMat.uniforms.uNum );
    if ( strands ) this.strandMaterial.uniforms.uStrand.value = this.strandLines && this._wide ? 1 : 0;
    this.mesh.material = strands ? this.strandMaterial : this.material;
    if ( strands && ! this._plainAhead ) { this._plainAhead = true; this.viewer.ahead?.add( this.material, {}, true ); } // (needed once she switches the nerves and vessels off: js/ahead.js)
    this.lastStrands = strands;
    if ( together?.sparing ) { this.mesh.geometry = this._none; this.lastMask = null; }   // (nobody will see it: js/awake.js)
    else this._setMask( live, cam, w, h, together, order );
    if ( ! same ) alone.length = 0;
    if ( same ) { /* (alone: those of the picture before) */ }
    else if ( together ) { this._dropBatch(); for ( const m of live ) if ( ! together.inMap.has( m ) ) alone.push( m ); }
    else if ( this.noBatch || v.stressGroups && v.stressGroups.length ) { this._dropBatch(); for ( const m of live ) alone.push( m ); }
    else this._sortBatch( live, alone, cam );
    // (oneByOne: for the tests, the same picture drawn the old way, the batch kept)
    // a part not in the batch yet (it just came, or changed its level of detail): until the batch
    // is made again, every part on its own as before, so the order the parts are drawn in, which
    // decides between two surfaces at the very same depth, never changes
    const one = this.oneByOne || alone.length > 0;
    if ( one && ! together ) { alone.length = 0; for ( const m of live ) alone.push( m ); }
    const batch = one || together ? null : this._batch;
    if ( ! batch && once === null ) for ( const m of alone ) { swapped.push( m, m.material ); m.material = m.userData.idMat; }
    const mask = cam.layers.mask, alpha = r.getClearAlpha(), prev = r.getRenderTarget();
    r.getClearColor( this._clear );
    try {
      let calls = 0, tris = 0;
      let drawn = false;
      if ( once !== null ) {
        r.initRenderTarget( this.target );   // (it may be new)
        [ calls, tris ] = once( r.properties.get( this.target.texture ).__webglTexture );
      } else {
        cam.layers.set( ID_LAYER );
        r.setRenderTarget( this.target );
        r.setClearColor( 0xffffff, 1 );
      }
      if ( batch ) {
        try { r.render( this._idScene, cam ); drawn = true; }
        catch ( e ) {
          // the batch could not be drawn here: the parts one by one as before, from now on
          this.noBatch = true;
          console.error( 'ink outline batch failed, drawing the parts one by one: ' + ( e && e.message ) );
          for ( const m of live ) { swapped.push( m, m.material ); m.material = m.userData.idMat; }
        }
      }
      if ( once === null ) {
        if ( together ) together.forMap( () => r.render( v.scene, cam ) );
        else if ( ! drawn ) r.render( v.scene, cam );
        calls += r.info.render.calls; tris += r.info.render.triangles;
      }
      this.lastCalls = calls;
      this.lastTriangles = tris;
      this.lastBatched = together ? live.length - alone.length : drawn ? live.length : 0;
      if ( strands && this.strandLines ) this._drawWidths( r, cam );
    } finally {
      r.setRenderTarget( prev );
      r.setClearColor( this._clear, alpha );
      cam.layers.mask = mask;
      for ( let i = 0; i < swapped.length; i += 2 ) swapped[ i ].material = swapped[ i + 1 ];
      swapped.length = 0;
    }
  }

  // How wide the strands of the map are, on the same squares as the ink pass (every point of every part lies in one of them)
  _drawWidths( r, cam ) {
    const m = this._wide, u = this.strandMaterial.uniforms, four = u.uFour.value = !! this.viewer.together.onTheMove, t = this._wideOf( this.target, four );
    u.tWide.value = t.texture;
    if ( this.lastMask && ! this.lastMask.on ) return;   // (no square, no ink)
    m.geometry = this.mesh.geometry;
    cam.layers.set( 0 );
    r.setRenderTarget( t );
    r.setClearColor( 0, 0 );
    r.render( this._wideScene, cam );
    this.lastCalls += r.info.render.calls; this.lastTriangles += r.info.render.triangles;
  }

  facts() {
    return { active: this.active, enabled: this.enabled, failed: this.failed, w: this.target.width, h: this.target.height, calls: this.lastCalls, batched: this.lastBatched || 0, strands: !! this.lastStrands };
  }
}
